"""Runs the autoresearch loop: planner sessions for tracks without sections,
then worker sessions, each followed by a judge review. Every few workers
(runner.json "librarian_every", default 8) a librarian session condenses the
shared notes (librarian.md).

    py -3.10 -I runner.py                      # run until the usage limit is hit
    py -3.10 -I runner.py --until 07:00        # stop starting sessions after 07:00
    py -3.10 -I runner.py --hours 8            # the same, 8 hours from now (decimals allowed)
    py -3.10 -I runner.py --sessions 2         # at most 2 worker sessions
    py -3.10 -I runner.py --dry-run            # print the commands only
    py -3.10 -I runner.py --tracks race-a1 --sessions 1   # test: plan one track, one worker

Settings are in runner.json. Each session's full transcript is saved in
state/logs/<session>.jsonl, and the repo is committed after every session.
"""
import argparse
import csv
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "harness"))
import ftas_client as ftas  # noqa: E402
import kill as killtool  # noqa: E402
import ftas_memory  # noqa: E402
import kaggle_gpu  # noqa: E402
import public_pool  # noqa: E402
import stall  # noqa: E402

LOGS = os.path.join(ROOT, "state", "logs")
ASSIGNMENTS = os.path.join(ROOT, "state", "assignments.tsv")
USAGE = os.path.join(ROOT, "state", "usage.tsv")
# Share of the 5-hour limit assumed per session until there is history.
DEFAULT_COST = {"worker": 0.16, "judge": 0.03, "librarian": 0.06}
COST_MARGIN = 0.05
AUDIT = os.path.join(ROOT, "state", "audit")
SUSPECT = [
    (re.compile(r"Autoresearch_private", re.I), "private reference data"),
    (re.compile(r"ForeverTAS_Custom_archive", re.I), "archived earlier attempts"),
    (re.compile(r"^(Edit|Write|NotebookEdit) [^\n]{0,300}(lap\.json|prefix\.txt|tracks[\\/][^\\/]+[\\/](wiki[\\/]|human[\\/]|brief\.md|judge\.md))",
                re.I), "write to a protected track file"),
    (re.compile(r"TMN_TAS[\\/]+TMN [^\"\n]*?\.Replay\.Gbx", re.I), "reference replay"),
    (re.compile(r"\.Replay\.Gbx", re.I), "replay file (agents have no use for one)"),
    (re.compile(r"tmnf\.exchange|tm-exchange|tmuf\.exchange|trackmania\.exchange", re.I), "exchange site"),
    (re.compile(r"^(Edit|Write|NotebookEdit) [^\n]{0,300}(harness[\\/]|leaderboard\.tsv|attempts\.tsv|state[\\/]judge"
                r"|focus\.json|feedback\.md|current_best[\\/])", re.I),
     "write to protected file"),
    # A redirect, tee, cp, mv or rm followed in the same simple command by a
    # protected path ("\\n" is a newline inside the JSON-encoded command).
    (re.compile(r"^Bash .*?(>>?|\btee\b|\bcp\b|\bmv\b|\brm\b)(?:(?!\\n)[^;|&])*?"
                r"(harness[\\/]|leaderboard\.tsv|attempts\.tsv|state[\\/]judge"
                r"|focus\.json|feedback\.md|current_best[\\/])", re.I),
     "shell write to protected file"),
    (re.compile(r"taskkill|Stop-Process|killall|pkill", re.I), "kills processes by name"),
]
USAGE_LIMIT = re.compile(r"usage limit|session limit|weekly limit|limit reached|hit your limit|rate limit|out of extra usage", re.I)
RESETS = re.compile(r"resets\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)", re.I)
last_limit_message = ""


def agent_text(line):
    """True for a log line that is the session's own words or tool output
    (assistant/user events, or a result that is not an error). Those can
    mention limits that are not ours: W1118-173909 wrote about Kaggle's
    "2-session limit" and was taken for a usage limit."""
    try:
        event = json.loads(line)
    except ValueError:
        return False
    if not isinstance(event, dict):
        return False
    if event.get("type") == "assistant" and (event.get("message") or {}).get("model") == "<synthetic>":
        return False  # Claude Code's own limit notice ("You've hit your 5-hour limit")
    return (event.get("type") in ("assistant", "user")
                                        or (event.get("type") == "result" and not event.get("is_error")))


def load_config():
    """runner.json, with runner.local.json (this machine's paths) on top (harness/settings.py)."""
    import settings
    return settings.load()


def find_claude(configured):
    if configured and os.path.exists(configured):
        return configured
    # The Store build of the desktop app keeps its files in a package folder
    # that only it sees as %APPDATA%; newer builds (from Nov 2026) moved it to
    # %LOCALAPPDATA%\Claude-Data\claude_<id>. Check all of them.
    patterns = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*", "claude-code", "*", "*",
                     "claude.exe"),
        os.path.join(os.environ.get("APPDATA", ""), "Claude", "claude-code", "*", "*", "claude.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Packages", "Claude_*", "LocalCache",
                     "Roaming", "Claude", "claude-code", "*", "*", "claude.exe"),
        # the standalone CLI (native installer), e.g. for a Windows user without the desktop app
        os.path.join(os.path.expanduser("~"), ".local", "bin", "claude.exe"),
    ]
    found = sorted({p for pattern in patterns for p in glob.glob(pattern)}, key=os.path.getmtime)
    if found:
        return found[-1]
    if os.name != "nt":   # Linux: the native installer's claude (deploy/setup.sh)
        import shutil
        for candidate in (shutil.which("claude"), os.path.expanduser("~/.local/bin/claude")):
            if candidate and os.path.exists(candidate):
                return candidate
    raise SystemExit("claude.exe not found; set claude_bin in runner.json")


def settings_expand(path):
    import settings
    return settings.expand(path)


def stop_tree(proc):
    """Stops a Claude session and everything it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        return
    import signal
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    proc.wait()


def tool_path(path):
    """A Windows path as Claude Code permission rules write it: C:\\a\\b -> //c/a/b."""
    path = os.path.abspath(path).replace("\\", "/")
    if len(path) > 1 and path[1] == ":":
        return "//" + path[0].lower() + path[2:]
    return "/" + path if path.startswith("/") else path   # Linux: /a/b -> //a/b (absolute)


def agent_settings(cfg):
    """harness/agent-settings.json with its folder placeholders filled in
    ({TMN_TAS}: the folder holding Autoresearch, the private data and the
    reference replays; {FOREVERTAS}: runner.json "forevertas_dir"), written
    to state/agent-settings.json for the sessions. The deny rules then follow
    the project wherever it lives."""
    with open(os.path.join(ROOT, "harness", "agent-settings.json"), encoding="utf-8") as f:
        text = f.read()
    folder = settings_expand(cfg["forevertas_dir"])
    text = (text.replace("{TMN_TAS}", tool_path(os.path.dirname(ROOT)))
                .replace("{FOREVERTAS}", tool_path(folder)))
    # Linux: the Windows folders named in the rules, as they are here (runner.local.json "path_map")
    for win, here in (cfg.get("path_map") or {}).items():
        rule = "//" + win[0].lower() + win[2:].replace("\\", "/")
        text = text.replace(rule, tool_path(settings_expand(here)))
    out = os.path.join(ROOT, "state", "agent-settings.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return out


ACCOUNT = None   # the account this run uses (set in main from --account / runner.json)


def account_entry(cfg):
    """The selected account's settings. runner.json "claude_accounts" maps a
    name to {"config_dir": <folder>, "token_file": <optional file>}; the run
    uses --account, else runner.json "claude_account", else the first one.
    Without "claude_accounts", "claude_config_dir" alone (one account)."""
    accounts = cfg.get("claude_accounts") or {}
    if not accounts:
        return {"config_dir": cfg.get("claude_config_dir")} if cfg.get("claude_config_dir") else {}
    name = ACCOUNT or cfg.get("claude_account") or next(iter(accounts))
    if name not in accounts:
        raise SystemExit(f"no Claude account '{name}' in runner.json claude_accounts ({', '.join(accounts)})")
    return accounts[name]


def claude_env(cfg):
    """The Claude account sessions run on: a Claude Code config folder of its
    own (its own sign-in, usage limit and transcripts), so the runner need
    not share the account the desktop app uses. Sign one in with
    setup/sign-in-account.ps1 <name>, or:
    $env:CLAUDE_CONFIG_DIR="<folder>"; claude auth login
    An account's "token_file" (a long-lived token from `claude setup-token`,
    kept outside the repo) is passed as CLAUDE_CODE_OAUTH_TOKEN."""
    entry = account_entry(cfg)
    env = {}
    if entry.get("config_dir"):
        env["CLAUDE_CONFIG_DIR"] = settings_expand(entry["config_dir"])
    token_file = entry.get("token_file")
    if token_file:
        path = settings_expand(token_file)
        if not os.path.exists(path):
            raise SystemExit(f"token file {path} not found (runner.json claude_accounts)")
        with open(path, encoding="utf-8") as f:
            env["CLAUDE_CODE_OAUTH_TOKEN"] = f.read().strip()
    return env


def claude_account(cfg):
    """'email (plan)' of the account sessions will run on, from `claude auth status`."""
    try:
        out = subprocess.run([find_claude(cfg.get("claude_bin")), "auth", "status"], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=60,
                             env=dict(os.environ, **claude_env(cfg)))
        status = json.loads(out.stdout)
    except Exception as e:
        return f"unknown ({str(e)[:60]})"
    if not status.get("loggedIn"):
        return "not signed in"
    return f"{status.get('email')} ({status.get('subscriptionType') or status.get('authMethod')})"


def tracks():
    """The tracks being worked on (tracks.json entries with "active": true)."""
    with open(os.path.join(ROOT, "tracks.json"), encoding="utf-8") as f:
        return [t for t in json.load(f) if t.get("active", True)]


def sessions_per_track():
    """Worker sessions that ran on each active track (cut-short ones excluded)."""
    counts = {t["slug"]: 0 for t in tracks()}
    if os.path.exists(ASSIGNMENTS):
        with open(ASSIGNMENTS, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                if row["track"] in counts and row["outcome"] in ("ok", "over time"):
                    counts[row["track"]] += 1
    return counts


def next_track():
    """The active track with the fewest worker sessions, in tracks.json order on
    ties, so every track has n or n+1 sessions at any time."""
    counts = sessions_per_track()
    slug = min(counts, key=lambda s: counts[s])  # min keeps the first of equals
    return next(t for t in tracks() if t["slug"] == slug), counts


# A block starts only with these, never at a "- **Human ..." line: a judge
# carries the human's lines inside its own block, above or below its Latest
# line, and counting them cut the block at every review (2026-11-22 evening:
# the workers lost Next / Not again / Hand-off for four sessions).
BLOCK_START = re.compile(r"- \*\*(Latest|Previous|Superseded)\b")


def trim_priorities():
    """Keeps only the newest block of each track's section in priorities.md
    (the section heading, then everything up to the second line starting
    "- **Latest/Previous/Superseded"); older blocks move, newest first,
    to history/priorities-<slug>.md. Judges kept stacking a block per review:
    by 2026-11-18 the file was 175 KB (~45k tokens), read by every worker."""
    path = os.path.join(ROOT, "priorities.md")
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines(keepends=True)
    keep, moved, slug, starts = [], {}, None, 0
    for line in lines:
        if line.startswith("## "):
            slug = line[3:].split(":")[0].strip()
            starts = 0
            keep.append(line)
            continue
        if slug and BLOCK_START.match(line):
            starts += 1
        if slug and starts >= 2:
            moved.setdefault(slug, []).append(line)
        else:
            keep.append(line)
    for s, old in moved.items():
        hist = os.path.join(ROOT, "history", f"priorities-{s}.md")
        prev = open(hist, encoding="utf-8").read() if os.path.exists(hist) else ""
        head = f"# Older priorities blocks for {s} (newest first; moved by runner.py)\n\n"
        prev = prev[len(head):] if prev.startswith(head) else prev
        os.makedirs(os.path.dirname(hist), exist_ok=True)
        with open(hist, "w", encoding="utf-8") as f:
            f.write(head + f"## moved {dt.datetime.now():%Y-%m-%d %H:%M}\n" + "".join(old) + "\n" + prev)
    if moved:
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(keep))
    return sum(len(v) for v in moved.values())


def gpu_text(cfg):
    """One line for worker prompts on how to use the GPUs this run. Since the
    brief moved into the system prompt, workers stopped running pairs: on
    2026-11-18/19 sessions 3-9 ran only single searches, so one Kaggle T4
    sat idle for ~7 hours."""
    if cfg.get("kaggle") and cfg.get("kaggle_pair"):
        return ("Pair mode is on: two ForeverTAS windows, each with its own Kaggle T4. Run your searches "
                "as pairs, two different bets at once (`py -3.10 -I tools/ftas_search.py pair <A args> -- "
                "<B args>`, brief: 'Two searches at once'); a single search leaves one T4 idle. ")
    if cfg.get("kaggle"):
        return "A Kaggle T4 is in the ForeverTAS room; every search uses it. "
    if cfg.get("search_group"):
        return (f"The ForeverTAS group {cfg['search_group']} lends its machines to every search; "
                "run one search at a time (no pair mode). ")
    return ""


def judge_next(slug):
    """The judge's latest "Next" item for the track from priorities.md (its
    section "## <slug>: ...", newest first), for a resumed worker: open items
    named, as the Opus 5.5 guide suggests."""
    path = os.path.join(ROOT, "priorities.md")
    if not slug or not os.path.exists(path):
        return ""
    section = False
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            if line.startswith("## "):
                section = line.startswith(f"## {slug}:") or line.strip() == f"## {slug}"
                continue
            if section and line.startswith("- **Next"):
                text = re.sub(r"\*\*|`", "", line[2:]).strip()
                return f"The judge's latest {text[:700]}{'...' if len(text) > 700 else ''} "
    return ""


def focus_text(slug):
    """The track's current focus, for the session prompts (see focus.json)."""
    path = os.path.join(ROOT, "focus.json")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        focus = json.load(f).get(slug)
    if not focus:
        return ""
    through = focus["through"]
    span = "the whole run" if through == "finish" else f"the start through boundary {through}"
    anchors = focus.get("anchors") or ([focus["anchor"]] if focus.get("anchor") else [])
    anchor = ""
    if len(anchors) == 1:
        anchor = f" Anchor lead (the run that earned the current focus): {anchors[0]}."
    elif anchors:
        anchor = (f" Anchor leads (runs to build on, each with a different arrival; the first is the "
                  f"main one): {', '.join(anchors)}.")
    done = (f" Converged sections (leave them unless you bring a different approach): "
            f"{', '.join(sorted(focus['converged']))}." if focus.get("converged") else "")
    return f"Focus for {slug}: {span}.{anchor}{done}"


def record_assignment(session_id, slug, outcome):
    new = not os.path.exists(ASSIGNMENTS)
    with open(ASSIGNMENTS, "a", newline="", encoding="utf-8") as f:
        if new:
            f.write("utc\tsession\ttrack\toutcome\n")
        utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        f.write(f"{utc}\t{session_id}\t{slug}\t{outcome.splitlines()[0][:80] if outcome else ''}\n")


def workers_since_librarian():
    """Worker sessions (ok or over time) since the last librarian session that ran."""
    done = [r["utc"] for r in usage_rows() if r["role"] == "librarian" and r["outcome"] in ("ok", "over time")]
    last = done[-1] if done else ""
    if not os.path.exists(ASSIGNMENTS):
        return 0
    with open(ASSIGNMENTS, newline="", encoding="utf-8") as f:
        return sum(1 for row in csv.DictReader(f, delimiter="\t")
                   if row["utc"] > last and row["outcome"] in ("ok", "over time"))


def stamp():
    return dt.datetime.now().strftime("%m%d-%H%M%S")


def stop_searches():
    try:
        # (closes the room if the stop hangs on its machines; see kaggle_gpu)
        for w in kaggle_gpu.running_windows() or [None]:
            kaggle_gpu.stop_search(abort=True, log=lambda *a: print(*a, flush=True), socket=w)
    except Exception:  # nothing running, or app restarting
        pass


def remote_state():
    """The Remote room's machines (a Colab T4), for the runner log."""
    try:
        r = ftas.call("remote", {}, timeout=30)
    except Exception as e:  # older app, or app restarting
        return f"remote: unavailable ({str(e)[:60]})"
    gid = public_pool.group_id()
    pool = public_pool.group(r, gid) if isinstance(r, dict) and gid else None
    pool_text = f"; group {gid}: {public_pool.describe(pool)}" if pool else ""
    if not isinstance(r, dict) or not r.get("open"):
        return "remote: no room open" + pool_text
    names = []
    for m in r.get("machines") or []:
        names.append(str(m.get("name") or m.get("machine") or m) if isinstance(m, dict) else str(m))
    return f"remote: room {r.get('code')}, {len(names)} machine(s) {', '.join(names)[:120]}" + pool_text


def session_leads(session_id):
    path = os.path.join(ROOT, "attempts.tsv")
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f, delimiter="\t")
                if r["session"] == session_id and r["lead_id"]]


def tool_text(call):
    """What the audit scans for a tool call: for file edits only the path
    (the content may mention harness/ legitimately), else the whole input."""
    inputs = call.get("input") or {}
    if call.get("name") in ("Edit", "Write", "NotebookEdit"):
        return f"{call['name']} {inputs.get('file_path') or inputs.get('notebook_path')}"
    return f"{call.get('name')} {json.dumps(inputs)}"


def audit(session_id, log_path):
    """Flags tool calls whose inputs touch forbidden data. Only the agent's own
    tool calls are scanned, not tool output, so reading program.md or the
    harness source (which name the private folder) is not flagged."""
    hits = []
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8", errors="replace") as f:
            for number, line in enumerate(f, 1):
                try:
                    event = json.loads(line)
                except ValueError:
                    texts = [line]  # not JSON: scan it as it is
                else:
                    content = event.get("message", {}).get("content") if event.get("type") == "assistant" else None
                    texts = [tool_text(c) for c in content or []
                             if isinstance(c, dict) and c.get("type") == "tool_use"]
                for text in texts:
                    for pattern, label in SUSPECT:
                        match = pattern.search(text)
                        if match:
                            hits.append(f"line {number}: {label}: ...{text[max(0, match.start() - 80):match.end() + 80]}...")
    os.makedirs(AUDIT, exist_ok=True)
    with open(os.path.join(AUDIT, f"{session_id}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(hits) or "no findings")
    return hits


def reverify_board(session_id):
    """Re-scores leaderboard entries set in this session from the stored script."""
    import archive  # noqa: E402
    problems = []
    for row in archive.read_tsv(archive.BOARD):
        if row["session"] != session_id:
            continue
        with open(os.path.join(archive.lead_dir(row["lead_id"]), "script.txt"), encoding="utf-8") as f:
            result = archive.scoring.score(row["track"], f.read())
        if not result["finished"] or result["race_time_ms"] != int(row["best_ms"]):
            problems.append(f"leaderboard entry {row['lead_id']} does not reproduce: {result['race_time_ms']}")
    return problems


LIMIT_NAMES = {"five_hour": "5-hour", "seven_day": "weekly"}
BLOCK = os.path.join(ROOT, "state", "usage_block.json")


def read_usage(lines):
    """From the CLI's rate_limit_event lines in a session log: first and last
    5-hour utilization (0-1), the 5-hour reset time (epoch s), and the limit
    that rejected the session, if any, as {"type", "resets_at"} (e.g. the
    weekly limit, which can block while the 5-hour window is low)."""
    first = last = resets = None
    block = None
    for line in lines:
        if '"rate_limit_event"' not in line:
            continue
        try:
            info = json.loads(line)["rate_limit_info"]
        except (ValueError, KeyError):
            continue
        windows = info.get("unifiedWindows") or {}
        rejected = [(w.get("resetsAt"), name) for name, w in windows.items()
                    if w.get("status") == "rejected" and w.get("resetsAt")]
        if info.get("status") == "rejected" and info.get("resetsAt"):
            rejected.append((info["resetsAt"], info.get("rateLimitType") or "unknown"))
        if rejected:
            at, name = max(rejected)
            block = {"type": name, "resets_at": at}
        window = windows.get("five_hour") or {}
        util = window.get("utilization")
        if util is None:
            continue
        first = util if first is None else first
        last = util
        resets = window.get("resetsAt") or info.get("resetsAt") or resets
    return first, last, resets, block


def save_block(block):
    with open(BLOCK, "w", encoding="utf-8") as f:
        json.dump(block, f)


def current_block():
    """The limit that last rejected a session, if it has not reset yet."""
    try:
        with open(BLOCK, encoding="utf-8") as f:
            block = json.load(f)
    except (OSError, ValueError):
        return None
    return block if float(block.get("resets_at", 0)) > time.time() else None


def usage_path():
    """Each Claude account has its own 5-hour window, so its own usage log:
    state/usage.tsv for the default account, state/usage-<name>.tsv for a
    named one (runner.json "claude_accounts", --account)."""
    return USAGE if ACCOUNT in (None, "", "default") else os.path.join(ROOT, "state", f"usage-{ACCOUNT}.tsv")


def usage_rows():
    if not os.path.exists(usage_path()):
        return []
    with open(usage_path(), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def record_usage(session_id, role, first, last, resets, outcome):
    new = not os.path.exists(usage_path())
    with open(usage_path(), "a", newline="", encoding="utf-8") as f:
        if new:
            f.write("utc\tsession\trole\tutil_start\tutil_end\tresets_at\toutcome\n")
        utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        f.write(f"{utc}\t{session_id}\t{role}\t{'' if first is None else first}\t"
                f"{'' if last is None else last}\t{resets or ''}\t{outcome.splitlines()[0][:40]}\n")


def current_usage():
    """(utilization, reset epoch) as last seen, 0 if that window has since
    reset, or (None, None) if unknown."""
    for row in reversed(usage_rows()):
        if row["util_end"] and row["resets_at"]:
            resets = float(row["resets_at"])
            if time.time() >= resets:
                return 0.0, None
            return float(row["util_end"]), resets
    return None, None


def planned_minutes():
    """{session id: planned minutes} from runner.log's session lines."""
    out = {}
    path = os.path.join(ROOT, "state", "runner.log")
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"\[\d\d:\d\d\] \w+ (\w\d{4}-\d{6}) \((\d+) min", line)
                if m:
                    out[m.group(1)] = int(m.group(2))
    return out


def session_cost(role, minutes=None):
    """With `minutes`, each past session's cost is scaled from its own planned
    length (runner.log) to this one, so a change of session length (e.g.
    45 -> 60 min workers, 2026-11-18) is forecast at once."""
    if minutes:
        planned = planned_minutes()
        return _session_cost(role, lambda r: minutes / planned.get(r["session"], minutes))
    return _session_cost(role, lambda r: 1.0)


def _session_cost(role, scale):
    """Expected share of the 5-hour limit for one session: the 75th percentile
    of the last 16 sessions of this role (a session cut off by the limit counts
    with what it used, a lower bound), or a default. Not the maximum: one
    unusually expensive session would otherwise make the runner skip sessions
    that would fit for hours. A session that does run into the limit is
    handled (its work is committed, a cut-off judge review is retried after
    the reset)."""
    costs = [(float(r["util_end"]) - float(r["util_start"])) * scale(r) for r in usage_rows()
             if r["role"] == role and r["outcome"] in ("ok", "over time", "usage-limit")
             and r["util_start"] and r["util_end"]
             and float(r["util_end"]) >= float(r["util_start"])]
    if not costs:
        return DEFAULT_COST[role]
    recent = sorted(costs[-16:])
    p75 = recent[int(0.75 * (len(recent) - 1) + 0.5)]
    # A rising trend counts at once: the median of the last three sessions
    # (2026-11-26: workers went 0.15 -> 0.25-0.28 in an afternoon while the
    # 75th percentile still said 0.19; a worker started at 0.72 ran out at 1.00
    # and its judge failed).
    last3 = sorted(costs[-3:])
    return max(p75, last3[len(last3) // 2])


def stop_leftovers(session_pid, started):
    """Stops python processes a session left running (background optimisers
    keep running and writing files after the agent exits)."""
    try:
        table = killtool.processes()
        keep = killtool.protected(table)
    except Exception as error:  # no PowerShell, odd output: not worth stopping the run
        print(f"  could not list processes: {error}", flush=True)
        return
    for pid, p in table.items():
        if not killtool.stoppable(table, pid, keep, started):
            continue
        chain = killtool.ancestors(table, pid)
        # Orphaned: the chain of parents ends at a process that has exited
        # (the agent's shell or Claude session), not at a live root.
        top = max(chain, key=lambda q: len(killtool.ancestors(table, q)))
        orphaned = table[top]["ParentProcessId"] not in table
        if session_pid in chain or orphaned:
            try:
                os.kill(pid, 15)
                print(f"  stopped leftover process {pid}: {(p['CommandLine'] or '')[:80]}", flush=True)
            except OSError:
                pass


def log_session_id(log_path):
    """The Claude session id in a session log (for --resume)."""
    with open(log_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("session_id"):
                return event["session_id"]
    return None


def log_failed(log_path):
    """True if the log's last result is an error (usage limit or other)."""
    with open(log_path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for line in reversed(lines[-20:]):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result":
            return bool(event.get("is_error"))
    return True


def usage_rise(lines):
    """How much the 5-hour utilization rose during a session log (sum of the
    increases, so a window reset part-way does not hide what came before)."""
    rise, prev = 0.0, None
    for line in lines:
        if '"rate_limit_event"' not in line:
            continue
        try:
            util = (json.loads(line)["rate_limit_info"].get("unifiedWindows") or {}) \
                .get("five_hour", {}).get("utilization")
        except (ValueError, KeyError, AttributeError):
            continue
        if util is None:
            continue
        if prev is not None and util > prev:
            rise += util - prev
        prev = util
    return rise


def wait_watched(proc, log, log_path, until, max_rise):
    """Waits for a session process. Returns None when it exits by itself,
    "over time" at `until`, or "usage cap" once its 5-hour usage has risen by
    more than max_rise (runner.json "max_session_usage", default 0.30), so one
    runaway session cannot use up the whole window."""
    while True:
        try:
            proc.wait(timeout=max(1, min(30, until - time.time())))
            return None
        except subprocess.TimeoutExpired:
            pass
        if time.time() >= until:
            return "over time"
        log.flush()
        with open(log_path, encoding="utf-8", errors="replace") as f:
            rise = usage_rise(f)
        if max_rise and rise > max_rise:
            return f"usage cap ({rise:.2f} of the 5-hour window used)"


def path_note(cfg):
    """For a machine other than the Windows PC the briefs were written on
    (runner.local.json "path_map": {Windows folder: folder here}): where the
    folders the briefs name are, so sessions can follow them as written."""
    mapping = cfg.get("path_map") or {}
    if not mapping:
        return ""
    pairs = "; ".join(f"`{win}` is `{settings_expand(here)}`" for win, here in mapping.items())
    return (" This machine is Linux, not the Windows PC the briefs were written on. Where they name a "
            f"Windows folder, use the folder here: {pairs}. `py -3.10` runs this machine's Python; "
            "use Bash (there is no PowerShell).")


def run_session(cfg, role, session_id, prompt, minutes, dry_run=False, track="", brief=None):
    prompt += path_note(cfg)
    os.makedirs(LOGS, exist_ok=True)
    log_path = os.path.join(LOGS, f"{session_id}.jsonl")
    deadline = time.time() + minutes * 60
    env = dict(os.environ,
               AUTORESEARCH_SESSION=session_id, AUTORESEARCH_ROLE=role,
               AUTORESEARCH_TRACK=track,
               AUTORESEARCH_DEADLINE=str(deadline),
               AUTORESEARCH_RUNNER_PID=str(os.getpid()),
               AUTORESEARCH_STARTED=str(time.time()),
               FOREVERTAS_AUTORESTARTS_ROOT=ftas.SESSIONS, **claude_env(cfg))
    cmd = [find_claude(cfg.get("claude_bin")), "-p", prompt,
           "--model", cfg.get(f"{role}_model") or cfg["model"],  # e.g. runner.json "worker_model"
           "--permission-mode", cfg["permission_mode"],
           # Only the tools sessions use (2026-11-18: in 120 sessions, Bash,
           # PowerShell, Read, Edit, Grep, Glob, Write; the forevertas MCP tools
           # 3 times, as ftas.py does the same from a shell). The other ~35
           # tool definitions cost ~21k tokens on every call (34.0k -> 12.7k
           # measured on Opus 5.5).
           "--strict-mcp-config", "--tools", "Bash,PowerShell,Read,Edit,Write,Grep,Glob",
           "--settings", agent_settings(cfg),
           "--setting-sources", "project",
           "--disallowedTools", "Skill", "WebFetch", "WebSearch", "Monitor", "ScheduleWakeup", "CronCreate",
           "--add-dir", settings_expand(cfg["forevertas_dir"]),
           "--output-format", "stream-json", "--verbose"]
    # Effort per role (runner.json "worker_effort" etc., or "effort"); the
    # Opus 5.5 prompting guide: set it explicitly, start at medium, measure.
    effort = cfg.get(f"{role}_effort") or cfg.get("effort")
    if effort:
        cmd += ["--effort", effort]
    # Workers run unattended: the guide's standing instruction naming the
    # early stops to avoid (21 of 26 sessions since 2026-11-17 stopped early).
    if role == "worker":
        with open(os.path.join(ROOT, "harness", "worker-system.md"), encoding="utf-8") as f:
            system = f.read().strip()
        # The track brief goes in the system prompt too: loaded once and
        # cached, instead of read with a tool (workers re-read it ~3 times a
        # session, each copy staying in context).
        if brief:
            with open(os.path.join(ROOT, brief), encoding="utf-8") as f:
                system += f"\n\n# The track brief ({brief})\n\n" + f.read().strip()
        cmd += ["--append-system-prompt", system]
    print(f"[{dt.datetime.now():%H:%M}] {role} {session_id} ({minutes} min, {cmd[cmd.index('--model') + 1]}"
          f"{', effort ' + effort if effort else ''})", flush=True)
    if dry_run:
        print(" ".join(f'"{c}"' if " " in c else c for c in cmd[:3]) + " ...")
        return "dry-run"
    stop_searches()
    print("  " + remote_state(), flush=True)
    over_time = False
    started = time.time() - 5
    resumes = 0
    capped = None
    with open(log_path, "w", encoding="utf-8") as log:
        while True:
            # (Linux: its own process group, so stopping it stops its shells and tools too)
            proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=os.name != "nt")
            stop = wait_watched(proc, log, log_path, deadline + cfg["grace_minutes"] * 60,
                                cfg.get("max_session_usage", 0.30))
            if stop:
                stop_tree(proc)
                if stop == "over time":
                    print("  over time: stopped", flush=True)
                    over_time = True
                else:
                    print(f"  {stop}: stopped", flush=True)
                    capped = stop
                break
            # A worker that stops with time left is resumed (runner.json
            # "resume_if_minutes_left", default 10; at most 2 times).
            left = (deadline - time.time()) / 60
            if (role != "worker" or resumes >= 2 or left < cfg.get("resume_if_minutes_left", 10)):
                break
            log.flush()
            claude_id = log_session_id(log_path)
            if not claude_id or log_failed(log_path):
                break
            resumes += 1
            print(f"  stopped with {left:.0f} min left: resumed", flush=True)
            cmd = [c for c in cmd]
            cmd[cmd.index("-p") + 1] = (
                f"You stopped with {left:.0f} minutes of your session left (harness/clock.py). "
                f"The time is for searching: keep working until about 8 minutes are left. "
                f"{focus_text(track)} {judge_next(track)}{gpu_text(cfg)}Start the next search on that now, "
                f"and submit what it gives. Then update your notes, board post and leads.")
            if "--resume" in cmd:
                cmd[cmd.index("--resume") + 1] = claude_id
            else:
                cmd += ["--resume", claude_id]
    stop_leftovers(proc.pid, started)
    stop_searches()
    outcome = "ok"
    with open(log_path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for line in reversed(lines[-20:]):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result":
            if event.get("is_error") and USAGE_LIMIT.search(str(event.get("result", ""))):
                outcome = "usage-limit"
                global last_limit_message
                last_limit_message = str(event.get("result", ""))
            elif event.get("is_error"):
                outcome = f"error: {str(event.get('result'))[:200]}"
            break
    if outcome == "ok" and any(USAGE_LIMIT.search(l) for l in lines[-5:] if not agent_text(l)):
        outcome = "usage-limit"
    if outcome == "ok" and over_time:
        outcome = "over time"
    if outcome == "ok" and capped:
        outcome = "usage cap"  # not an error: its leads are judged as usual
    first, last, resets, block = read_usage(lines)
    if block and outcome == "usage-limit":
        save_block(block)
    record_usage(session_id, role, first, last, resets, outcome)
    used = f", 5-hour usage {first:.2f} -> {last:.2f}" if first is not None and last is not None else ""
    print(f"  {outcome}{used}", flush=True)
    return outcome


def export_best():
    """Writes each track's best finished run to current_best/<slug>.txt (an
    input script with a header) and an index, current_best/README.md."""
    import archive  # noqa: E402
    out_dir = os.path.join(ROOT, "current_best")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ROOT, "tracks.json"), encoding="utf-8") as f:
        info = {t["slug"]: t for t in json.load(f)}
    rows = sorted(archive.read_tsv(archive.BOARD), key=lambda r: r["track"])
    index = ["# Current best runs", "",
             "Updated by the runner at every commit. Each file is an input script for",
             "the track's map (`tracks/<slug>/map.Challenge.Gbx`).", "",
             "| Track | Best | Precise (ms) | vs reference | Script | Lead | Session |",
             "|---|---|---|---|---|---|---|"]
    for row in rows:
        slug = row["track"]
        track = info.get(slug, {"name": slug, "active": True})
        with open(os.path.join(archive.lead_dir(row["lead_id"]), "script.txt"), encoding="utf-8") as f:
            script = f.read()
        best_s = int(row["best_ms"]) / 1000
        header = (f"# {track['name']}: {best_s:.2f} s (precise {row['precise_ms']} ms, "
                  f"{int(row['delta_ms']):+d} ms vs the reference {int(row['reference_ms']) / 1000:.2f})\n"
                  f"# lead {row['lead_id']}, session {row['session']}, {row['utc']}\n")
        with open(os.path.join(out_dir, f"{slug}.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(header + script)
        name = track["name"] + ("" if track.get("active", True) else " (descoped)")
        index.append(f"| {name} | {best_s:.2f} | {row['precise_ms']} | {int(row['delta_ms']):+d} ms | "
                     f"[{slug}.txt]({slug}.txt) | `{row['lead_id']}` | {row['session']} |")
    # Runs placed here by hand (e.g. a lap track's best partial arrival,
    # current_best/e05-lap2-road.txt) are kept and listed with their first
    # header line.
    written = {f"{row['track']}.txt" for row in rows}
    extra = sorted(n for n in os.listdir(out_dir) if n.endswith(".txt") and n not in written)
    if extra:
        index += ["", "Placed by hand (not finished runs; the runner keeps them):", ""]
        for name in extra:
            with open(os.path.join(out_dir, name), encoding="utf-8") as f:
                first = f.readline().lstrip("# ").strip()
            index.append(f"- [{name}]({name}): {first}")
    with open(os.path.join(out_dir, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(index) + "\n")


def revert_section_edits(session_id):
    """Section boundaries change only by human review. If a worker or judge
    session edited a tracks/<slug>/sections.json, save the edit as a proposal,
    restore the committed file and rescore the track."""
    changed = subprocess.run(["git", "diff", "--name-only", "HEAD", "--", "tracks"], cwd=ROOT,
                             capture_output=True, text=True).stdout.split()
    for path in [p for p in changed if p.endswith("/sections.json")]:
        slug = path.split("/")[1]
        with open(os.path.join(ROOT, path), encoding="utf-8") as f:
            edited = f.read()
        base = os.path.join(ROOT, "proposals", "sections", f"{slug}-{session_id}-direct-edit")
        with open(base + ".json", "w", encoding="utf-8", newline="\n") as f:
            f.write(edited)
        with open(base + ".md", "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# {slug}: boundaries edited directly by {session_id}\n\n"
                    f"The runner reverted this edit. Section boundaries change only by human review. "
                    f"The edited file is `{os.path.basename(base)}.json`. See the session's board post "
                    f"and notes for its reasons.\n")
        subprocess.run(["git", "checkout", "HEAD", "--", path], cwd=ROOT, capture_output=True)
        print(f"  {session_id} edited {path}: reverted, saved as a proposal; rescoring {slug}", flush=True)
        try:
            import archive  # noqa: E402
            archive.rescore(slug)
        except Exception as error:
            print(f"  rescore of {slug} failed: {error}", flush=True)


def commit(message):
    try:
        export_best()
    except Exception as error:  # never let the export stop the run
        print(f"  could not export current_best: {error}", flush=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=ROOT, capture_output=True)


def limit_reset(message):
    """When the usage limit in a message like "resets 6:10am" lifts, or None."""
    match = RESETS.search(message)
    if not match:
        return None
    hour = int(match.group(1)) % 12 + (12 if match.group(3).lower() == "pm" else 0)
    now = dt.datetime.now()
    reset = now.replace(hour=hour, minute=int(match.group(2) or 0), second=0, microsecond=0)
    return reset + dt.timedelta(days=1) if reset <= now else reset


def local_deadline(text):
    if not text:
        return None
    h, m = map(int, text.split(":"))
    now = dt.datetime.now()
    target = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if target <= now:
        target += dt.timedelta(days=1)
    return target


class Tee:
    """Copies the runner's console output to state/runner.log."""
    def __init__(self, stream, path):
        self.stream = stream
        self.log = open(path, "a", encoding="utf-8")

    def write(self, text):
        self.stream.write(text)
        self.log.write(text)
        self.log.flush()

    def flush(self):
        self.stream.flush()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--until")
    parser.add_argument("--hours", type=float, help="run for this many hours from now (with --until: whichever is sooner)")
    parser.add_argument("--sessions", type=int)
    parser.add_argument("--worker-minutes", type=int, help="worker session length (default: runner.json)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--tracks", help="comma-separated slugs to plan (default: all)")
    parser.add_argument("--account", help="Claude account to run on: a name in runner.json claude_accounts "
                                          "(default: runner.json claude_account)")
    args = parser.parse_args()
    global ACCOUNT
    ACCOUNT = args.account
    if not args.dry_run:
        os.makedirs(os.path.join(ROOT, "state"), exist_ok=True)
        sys.stdout = Tee(sys.stdout, os.path.join(ROOT, "state", "runner.log"))
        print(f"\n=== runner started {dt.datetime.now():%Y-%m-%d %H:%M} with: {' '.join(sys.argv[1:]) or '(no options)'}",
              flush=True)
    cfg = load_config()
    if args.worker_minutes:
        cfg["worker_minutes"] = args.worker_minutes
    until = local_deadline(args.until)
    if args.hours is not None:
        by_hours = dt.datetime.now() + dt.timedelta(hours=args.hours)
        until = min(until, by_hours) if until else by_hours
    if until and not args.dry_run:
        print(f"  starting no session that would end after {until:%Y-%m-%d %H:%M}", flush=True)
    if cfg.get("claude_accounts") and not ACCOUNT:
        ACCOUNT = cfg.get("claude_account") or next(iter(cfg["claude_accounts"]))
    account = claude_account(cfg)
    print(f"  Claude account: {account}" + (f" [{ACCOUNT}]" if ACCOUNT else "")
          + (f" (config {claude_env(cfg)['CLAUDE_CONFIG_DIR']})" if claude_env(cfg) else ""), flush=True)
    if account == "not signed in":
        raise SystemExit("the runner's Claude config folder is not signed in (see claude_env in runner.py)")
    if not args.dry_run:
        # A run that was interrupted (e.g. the runner was killed mid-session)
        # leaves that session's work uncommitted; keep it.
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                               capture_output=True, text=True).stdout.strip()
        if dirty:
            commit("recovered: uncommitted work from an interrupted run")
            print("Committed uncommitted work left by an interrupted run.", flush=True)
    worked = 0
    errors = 0

    def time_left_for(minutes):
        return until is None or dt.datetime.now() + dt.timedelta(minutes=minutes) <= until

    def wait_for_reset(minutes_needed):
        """After a usage limit: sleep until it resets if a session still fits
        before --until afterwards. Returns False if the run should stop.
        If a session was rejected by a limit (e.g. the weekly one), waits for
        that limit's reset rather than the 5-hour window's."""
        if cfg.get("kaggle"):
            print("  " + kaggle_gpu.stop(), flush=True)  # no Kaggle GPU hours while waiting
        block = current_block()
        if block:
            resets_at, name = float(block["resets_at"]), LIMIT_NAMES.get(block["type"], block["type"])
        else:
            resets_at, name = current_usage()[1], "5-hour"
        reset = (dt.datetime.fromtimestamp(resets_at) if resets_at
                 else limit_reset(last_limit_message))
        if reset is None:
            print(f"Usage limit reached ({last_limit_message[:100]}); no reset time found, stopping.")
            return False
        resume = reset + dt.timedelta(minutes=2)
        if until is not None and resume + dt.timedelta(minutes=minutes_needed) > until:
            print(f"Not enough {name} usage for another session; it resets at {reset:%H:%M}, too late for --until. Stopping.")
            return False
        print(f"Not enough {name} usage for another session; waiting for the reset until {resume:%H:%M}.", flush=True)
        time.sleep(max(0, (resume - dt.datetime.now()).total_seconds()))
        return True

    # Planner sessions for tracks without sections.
    plan_only = set(args.tracks.split(",")) if args.tracks else None
    pending = list(tracks())
    while pending:
        track = pending.pop(0)
        if plan_only and track["slug"] not in plan_only:
            continue
        if os.path.exists(os.path.join(ROOT, "tracks", track["slug"], "sections.json")):
            continue
        if not time_left_for(cfg["planner_minutes"]):
            return
        sid = f"P{stamp()}-{track['slug']}"
        prompt = (f"You are section planner session {sid} for track {track['slug']} "
                  f"({track['name']}). Your folder is agents/{sid}/. You have "
                  f"{cfg['planner_minutes']} minutes. Read planner.md and program.md, then do it.")
        outcome = run_session(cfg, "planner", sid, prompt, cfg["planner_minutes"], args.dry_run,
                              track=track["slug"])
        if args.dry_run:
            continue
        audit(sid, os.path.join(LOGS, f"{sid}.jsonl"))
        try:
            import reference_boundaries  # noqa: E402
            reference_boundaries.write(track["slug"])
        except Exception as error:  # e.g. no sections written; not fatal
            print(f"  reference boundaries not written: {error}", flush=True)
        commit(f"planner {sid}: {outcome}")
        if outcome == "usage-limit":
            if not wait_for_reset(cfg["planner_minutes"]):
                return
            pending.insert(0, track)  # sections.json may not exist yet: plan it again
            continue
        if outcome.startswith("error"):
            print(f"Planner failed ({outcome}); stopping. See state/logs/{sid}.jsonl.")
            return

    def run_judge(sid, track, hits, problems):
        leads = session_leads(sid)
        jid = f"J{stamp()}"
        lead_list = "\n".join(f"- {r['lead_id']} ({r['track']}, finished={r['finished']}, "
                              f"furthest={r['furthest_boundary']}, note: {r['note']})" for r in leads)
        try:
            stalled = stall.check(track["slug"])
        except Exception as e:  # (a stall check must never stop the run)
            print(f"  stall check failed: {e}", flush=True)
            stalled = None
        stall_line = (f"Stall check (harness/stall.py): {stall.text(stalled)}"
                      + (" Your priorities block must start with the 'Stalled, needs the human' lines "
                         "(judge brief, step 6)." if stalled["stalled"] else "") + "\n\n") if stalled else ""
        prompt = (f"You are judge session {jid}. Session {sid} ({track['slug']}) just ended. "
                  f"You have {cfg['judge_minutes']} minutes. Read {track.get('judge_brief', 'judge.md')} "
                  f"and do the review. "
                  f"{focus_text(track['slug'])} Decide whether it should move on (judge.md, step 6).\n\n"
                  + stall_line +
                  f"New leads:\n{lead_list or '(none)'}\n\n"
                  f"Audit findings ({len(hits)}), full list in state/audit/{sid}.txt:\n"
                  + "\n".join(hits[:20]) + "\n"
                  + ("\nLeaderboard problems:\n" + "\n".join(problems) if problems else ""))
        j_outcome = run_session(cfg, "judge", jid, prompt, cfg["judge_minutes"], track=track["slug"])
        revert_section_edits(jid)
        moved = trim_priorities()
        if moved:
            print(f"  priorities: {moved} older line(s) moved to history/", flush=True)
        try:   # after the judge: its review may have moved the focus
            checks = [stall.check(t["slug"]) for t in tracks()]
            if stall.write_attention(checks, dt.datetime.now().strftime("%Y-%m-%d %H:%M")):
                for c in checks:
                    if c and c["stalled"]:
                        print(f"  ATTENTION: {stall.text(c)} (ATTENTION.md)", flush=True)
        except Exception as e:
            print(f"  stall check failed: {e}", flush=True)
        sweep_anchors(track["slug"])
        commit(f"judge {jid}: {j_outcome}")
        return j_outcome

    def sweep_anchors(slug):
        """Base-run sweeps (tools/base_sweep.py) for every anchor that has none
        yet, while no search runs (human, 2026-11-26: automatic sweeps; the
        human's hand-made ones at 32.25, 34.35 and 36.90 found most of the lap-2
        gains). About 0.1 s a run, 18 runs an anchor. Never stops the run."""
        if args.dry_run:
            return
        try:
            with open(os.path.join(ROOT, "focus.json"), encoding="utf-8") as f:
                entry = json.load(f).get(slug) or {}
            for lead_id in entry.get("anchors") or []:
                if os.path.exists(os.path.join(ROOT, "state", "base-runs", lead_id.replace(":", "_"), "index.md")):
                    continue
                r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "base_sweep.py"), lead_id,
                                    "--track", slug], capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=600, cwd=ROOT)
                last = (r.stdout.strip().splitlines() or [r.stderr.strip()[-160:]])[-1]
                print(f"  base sweep: {last}", flush=True)
        except Exception as e:  # (a sweep must never stop the run)
            print(f"  base sweep failed: {str(e)[:120]}", flush=True)

    def fits_in_usage(roles):
        """Waits for the 5-hour reset if the next sessions would likely run
        out of usage part-way, or for another limit (e.g. the weekly one)
        that rejected the last session and has not reset yet. Returns False
        if the run should stop."""
        minutes = sum(cfg[f"{r}_minutes"] for r in roles)
        block = current_block()
        if block:
            print(f"  The {LIMIT_NAMES.get(block['type'], block['type'])} usage limit is reached.", flush=True)
            return wait_for_reset(minutes)
        util, resets_at = current_usage()
        need = sum(session_cost(r, cfg.get(f"{r}_minutes")) for r in roles) + COST_MARGIN
        if util is None or resets_at is None or util + need <= 1.0:
            return True
        print(f"  5-hour usage is {util:.2f}; the next {' + '.join(roles)} needs about {need:.2f}.",
              flush=True)
        return wait_for_reset(minutes)

    def run_librarian():
        """Returns the session outcome."""
        lid = f"L{stamp()}"
        minutes = cfg.get("librarian_minutes", 15)
        active = ", ".join(t["slug"] for t in tracks())
        prompt = (f"You are librarian session {lid}. You have {minutes} minutes. "
                  f"Active tracks: {active}. Read librarian.md and do it.")
        if cfg.get("kaggle") and not args.dry_run:
            # Nobody searches during the librarian's session: close the rooms
            # (the Kaggle run ends) rather than spend ~15 min of the weekly
            # GPU quota; the next worker's ensure() starts a fresh run.
            print("  " + kaggle_gpu.stop(), flush=True)
        outcome = run_session(cfg, "librarian", lid, prompt, minutes)
        audit(lid, os.path.join(LOGS, f"{lid}.jsonl"))
        revert_section_edits(lid)
        commit(f"librarian {lid}: {outcome}")
        return outcome

    pending_judge = None  # a judge review cut off by the usage limit
    librarian_failed = False
    while True:
        if pending_judge:
            if not fits_in_usage(["judge"]):
                break
            if run_judge(*pending_judge) == "usage-limit":
                if not wait_for_reset(cfg["judge_minutes"]):
                    break
                continue
            pending_judge = None
        if args.sessions is not None and worked >= args.sessions:
            break
        if not time_left_for(cfg["worker_minutes"] + cfg["judge_minutes"]):
            break
        if (not args.dry_run and not librarian_failed
                and workers_since_librarian() >= cfg.get("librarian_every", 8)
                and time_left_for(cfg.get("librarian_minutes", 15) + cfg["worker_minutes"] + cfg["judge_minutes"])):
            if not fits_in_usage(["librarian"]):
                break
            l_outcome = run_librarian()
            if l_outcome == "usage-limit":
                if not wait_for_reset(cfg.get("librarian_minutes", 15)):
                    break
            elif l_outcome.startswith("error"):
                librarian_failed = True  # don't retry this run; workers go on
            continue  # re-check time and usage before the next worker
        if not args.dry_run and not fits_in_usage(["worker", "judge"]):
            break
        if not args.dry_run:
            try:   # (before Kaggle: a restart closes the windows' rooms)
                ftas_memory.check(log=lambda *a: print(*a, flush=True))
            except Exception as e:  # a memory check must never stop the run
                print(f"  memory check failed: {str(e)[:100]}", flush=True)
        if cfg.get("kaggle") and not args.dry_run:
            print("  " + kaggle_gpu.ensure(), flush=True)  # (before the session's clock starts)
        if public_pool.group_id() and not args.dry_run:
            print("  " + public_pool.ensure(), flush=True)  # runner.json "search_group": search with it
        sid = f"W{stamp()}"
        track, counts = next_track()
        prompt = (f"You are research session {sid}. Your track is {track['slug']} ({track['name']}); "
                  f"work only on that track. {focus_text(track['slug'])} "
                  f"Your folder is agents/{sid}/. "
                  f"You have {cfg['worker_minutes']} minutes; check with harness/clock.py. "
                  f"{gpu_text(cfg)}"
                  f"Your brief ({track.get('brief', 'program.md')}) is in your system prompt; "
                  f"follow it (no need to open the file).")
        print(f"  sessions so far: {counts}", flush=True)
        outcome = run_session(cfg, "worker", sid, prompt, cfg["worker_minutes"], args.dry_run,
                              track=track["slug"], brief=track.get("brief", "program.md"))
        worked += 1
        if args.dry_run:
            break  # the rotation only advances on real sessions
        record_assignment(sid, track["slug"], outcome)
        hits = audit(sid, os.path.join(LOGS, f"{sid}.jsonl"))
        problems = reverify_board(sid)
        revert_section_edits(sid)
        commit(f"worker {sid}: {outcome}")
        # Lap tracks (tracks.json "kind": "lap") are reviewed after every
        # session: the focus and priorities move on findings, not only leads.
        if session_leads(sid) or hits or problems or track.get("kind") == "lap":
            if outcome == "usage-limit":
                pending_judge = (sid, track, hits, problems)  # review it after the reset
            elif run_judge(sid, track, hits, problems) == "usage-limit":
                pending_judge = (sid, track, hits, problems)
                outcome = "usage-limit"
        if outcome == "usage-limit":
            worked -= 1  # cut short; do not count it against --sessions
            if not wait_for_reset(cfg["worker_minutes"] + cfg["judge_minutes"]):
                break
            continue
        if outcome.startswith("error"):  # "over time" is not an error
            errors += 1
            if errors >= 3 or "not logged in" in outcome.lower():
                print("Stopping after repeated errors; see state/logs/.")
                break
            time.sleep(60)
        else:
            errors = 0
    if cfg.get("kaggle") and not args.dry_run:
        print("  " + kaggle_gpu.stop(), flush=True)
    if public_pool.group_id() and not args.dry_run:
        print("  " + public_pool.stop(), flush=True)
    if not args.dry_run:
        # The run's report (harness/run_report.py): progress, leads, GPU use.
        out = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "harness", "run_report.py")],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if out.returncode == 0:
            print(f"Run report: {out.stdout.strip()}", flush=True)
            commit("run report")
        else:
            print(f"Run report failed: {out.stderr.strip()[-300:]}", flush=True)


if __name__ == "__main__":
    main()
