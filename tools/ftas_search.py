"""ftas_search: run one ForeverTAS search from a base script and a saved configuration, and save the best script.

Usage: py -3.10 -I tools/ftas_search.py <base.txt> <config.json> <seconds> <out.txt> [overrides] [--quiet]
       py -3.10 -I tools/ftas_search.py pair <search A args> -- <search B args>   (pair mode only: two searches
       at once, one per ForeverTAS window and Kaggle T4; lines prefixed A| and B|, then "PAIR FINAL")
       py -3.10 -I tools/ftas_search.py call <tool> ['<json args>']   (one ForeverTAS call; an args key
       "script_file" is replaced by "script" with that file's contents)
config.json is the argument of configure_search: {"target": {...}, "modifiers": [...], "condition_script": "...",
       "algorithm": {...}, ...}. Start from one in a previous session's agents/<session>/*.json and change it with
       overrides, instead of writing a new file or pasting JSON into the command. Times are in seconds.
Overrides (applied in this order):
       --window LO HI     the time window of every modifier (what the search may change)
       --at T             scripted/point target at a fixed time T (target min = max = T)
       --target-window LO HI   target time window (e.g. a "time" target's search range)
       --score "EXPR"     the scripted target's script (scripted-target)
       --cond "A; B"      the condition script; "; " separates lines
       --horizon T        simulation horizon (default after --at/--target-window: the target's end + 0.01 s)
       --amp X            steering amplitude/delta of the modifiers (+-X)
       --set KEY=VALUE    any other setting: "target.goal=earliest", "smooth-steering.radiusMs=50" (by modifier
                          id; the value is kept as text), or a top-level key ("cpu_workers=8"). Repeatable.
       --save FILE        also write the resulting configuration to FILE (so the next search can start from it)
       --show             print the resulting configuration and exit without searching
       --quiet            print only the configuration check and the final "BEST"/"FINAL" lines, not progress
       --blips            also search brief accelerate releases (e05-lap2, lap.json "accelerate_blips": one tick
                          each, in the 0.25 s before the base's first contact after ring C: the CP border hit,
                          ~33.95-34.19 on 4e1a). The base
                          gets a `press up` on every tick of that window and one extra modifier toggles them
                          (a toggled press is a 0.01 s release); steering/brake modifiers are unchanged. Two
                          toggles on neighbouring ticks make a 2-tick release, which disqualifies the run: the
                          result's releases are listed after BEST.
Cost:  whatever the configuration's target says. It prints progress every <= 45 s (seconds, attempts, rate, best),
       then "BEST <summary>", "SCORE <harness/score.py summary of the saved result>" and "FINAL"
       (no separate score.py call is needed after a search). Run it in the foreground with a Bash timeout longer than <seconds>.
Limits/traps: the search always stops when the time is up, on Ctrl-C, or on an error (stop_search in a finally),
       but kill the process only with harness/kill.py --match ftas_search. If the configuration does not validate,
       it prints the validation message and exits without starting. The best script is written only when the search
       found one. ForeverTAS is shared: one search at a time.
Written by W1111-020815 (as agents/W1111-020815/run.py + ft.py); used by every e05-lap2 worker on 2026-11-11
       (W1111-020815 ... W1111-043113, e.g. b2-b9, d1-d7, f1-f6, g1-g12; lead e05-lap2:1111050445-26835ffb73).
Changes: 2026-11-11 (human): promoted; one file; stops the search on any exit; exits if the configuration
       does not validate.
       2026-11-21 (human): a search runs at most runner.json "max_search_seconds" (120 s); a longer
       <seconds> is capped with a note. Iterate rather than search longer.
       2026-11-26 (human): prints the saved result's score after BEST (one tool call less per search).
       2026-11-23 (human): --blips (0.01 s accelerate releases in the 0.25 s before the border hit).
       2026-11-11 (human): overrides, --save, --show and --quiet, to keep commands and output short. Without
       them it behaves as before.
"""
import json
import re
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness"))
from ftas_client import FTAS_PY as FT  # noqa: E402  (ForeverTAS's ftas.py, from runner.json "forevertas_dir")
import kaggle_gpu  # noqa: E402  (stops a search whose stop hangs on the room's machines)
import digital_gas  # noqa: E402  (results without analog gas lines)
import public_pool  # noqa: E402  (runner.json "search_group": a ForeverTAS group searches with us)
STEER_KEYS = ("amplitudeMax", "amplitudeMin", "steerDeltaMax", "steerDeltaMin")


def call(tool, args):
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(args, f)
        r = subprocess.run(["py", "-3.10", "-I", FT, tool, "@" + path], capture_output=True, text=True)
    finally:
        os.remove(path)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return r.stdout + r.stderr


def ms(seconds):
    return str(int(round(float(seconds) * 1000)))


def apply_overrides(cfg, args):
    """Applies the override options in args (a list of strings) to cfg. Returns
    (cfg, flags) where flags are the options that are not overrides."""
    flags, i = [], 0
    target = cfg.setdefault("target", {}).setdefault("settings", {})
    horizon_from_target = None
    while i < len(args):
        a = args[i]
        if a == "--window":
            lo, hi = ms(args[i + 1]), ms(args[i + 2])
            for m in cfg.get("modifiers", []):
                m.setdefault("settings", {}).update({"minTimeMs": lo, "maxTimeMs": hi, "maxTimeMode": "fixed"})
            i += 3
        elif a == "--at":
            target.update({"minTimeMs": ms(args[i + 1]), "maxTimeMs": ms(args[i + 1]), "maxTimeMode": "fixed"})
            horizon_from_target = int(ms(args[i + 1])) + 10
            i += 2
        elif a == "--target-window":
            target.update({"minTimeMs": ms(args[i + 1]), "maxTimeMs": ms(args[i + 2]), "maxTimeMode": "fixed"})
            horizon_from_target = int(ms(args[i + 2])) + 10
            i += 3
        elif a == "--score":
            target["script"] = args[i + 1]
            i += 2
        elif a == "--cond":
            cfg["condition_script"] = "\n".join(p.strip() for p in args[i + 1].split(";") if p.strip())
            i += 2
        elif a == "--horizon":
            cfg["simulation_horizon_ms"] = int(ms(args[i + 1]))
            horizon_from_target = None
            i += 2
        elif a == "--amp":
            x = abs(float(args[i + 1]))
            for m in cfg.get("modifiers", []):
                s = m.setdefault("settings", {})
                for k in STEER_KEYS:
                    if k in s:
                        s[k] = str(x if k.endswith("Max") else -x)
            i += 2
        elif a == "--set":
            key, _, value = args[i + 1].partition("=")
            head, _, rest = key.partition(".")
            if head == "target" and rest:
                if rest == "id":
                    cfg["target"]["id"] = value
                else:
                    target[rest] = value
            elif rest:
                mods = [m for m in cfg.get("modifiers", []) if m.get("id") == head]
                if not mods:
                    raise SystemExit(f"--set {key}: no modifier with id {head!r} in the configuration")
                for m in mods:
                    if rest == "enabled":
                        m["enabled"] = value.lower() == "true"
                    else:
                        m.setdefault("settings", {})[rest] = value
            else:
                try:
                    cfg[key] = json.loads(value)
                except ValueError:
                    cfg[key] = value
            i += 2
        else:
            flags.append(a)
            if a == "--save":
                flags.append(args[i + 1])
                i += 1
            i += 1
    if horizon_from_target is not None:
        cfg["simulation_horizon_ms"] = horizon_from_target
    return cfg, flags


# Searches may change only steering and brake (human, 2026-11-18): accelerate
# stays as the base has it. These are every modifier option that adds, removes,
# moves or toggles accelerate/gas events (list_components, ForeverTAS 0.3.1).
ACCELERATE_OFF = {"existing-event-perturbation": {"toggleAccelerate": "false"},
                  "input-insertion": {"accelerateEnabled": "false"},
                  "input-deletion": {"accelerateEnabled": "false"}}


NUM = r"-?\d+(?:\.\d*)?"
VECTOR = re.compile(rf"\(\s*({NUM})\s*,\s*({NUM})\s*,\s*({NUM})\s*\)")
DECIMAL = re.compile(r"(-\s*)?(?<![\w.])(\d+)\.(\d+)(?![\w.])")
NUM_COMMA = re.compile(r"(\d)\s*,")


def locale_safe(text):
    """Rewrites a score or condition so a machine whose system reads numbers
    with a decimal comma parses it as this PC does (2026-11-18: Skycrafter's
    GPU in the group failed every search, "vector literal must contain three
    numbers": ForeverTAS parses numbers with strtod, which follows the
    locale, so "9.8" stops at the ".", "264,10" reads as 264.10 and "264,"
    as 264). Vector literals become whole numbers with a space before each
    comma ("(264 ,10 ,26)"; a vector takes only plain numbers, so 9.8 is
    rounded to 10); other decimals become exact fractions ("0.37" ->
    "(37/100)"); any number directly before a comma gets a space. The same
    text then runs here and on the group's machines. Remove once the
    lenders' ForeverTAS parses numbers locale-independently."""
    def vec(m):
        return "(" + " ,".join(str(round(float(g))) for g in m.groups()) + ")"
    text = VECTOR.sub(vec, text)
    def dec(m):
        frac = f"{int(m.group(2) + m.group(3))}/{10 ** len(m.group(3))}"
        if not m.group(1):
            return f"({frac})"
        before = text[:m.start()].rstrip()
        unary = not before or before[-1] in "(,<>=!+-*/" or before.lower().endswith(("and", "or", "not", "min", "max"))
        # the parser has no unary minus on a bracket: a negative literal goes inside
        return f"(-{frac})" if unary else f"-({frac})"
    text = DECIMAL.sub(dec, text)
    return NUM_COMMA.sub(r"\1 ,", text)


def locale_safe_config(cfg):
    """locale_safe() on every score/condition script in a configure_search
    config, in place; returns how many numbers changed (0: nothing to do)."""
    changed = 0
    def walk(o):
        nonlocal changed
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("script", "condition_script") and isinstance(v, str):
                    new = locale_safe(v)
                    if new != v:
                        changed += len(re.findall(NUM, v)) - sum(1 for a, b in zip(re.findall(NUM, v), re.findall(NUM, new)) if a == b)
                        o[k] = new
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(cfg)
    return changed


BLIP_MODIFIER = "existing-event-perturbation"
BLIP_TAG = "blips"   # (settings["note"] of the modifier --blips adds)


def blip_window(base_text, track="e05-lap2"):
    """{"from_ms", "until_ms", "max_ticks"} for the base (harness/lap.py), or None."""
    import lap  # noqa: E402
    cfg = lap.load(track)
    if not cfg.get("accelerate_blips"):
        return None
    _, ticks = lap.simulate(track, base_text, cfg)
    return lap.blip_window(cfg, ticks)


def add_blips(cfg, window):
    """The blip modifier: toggles accelerate events in [from, until) only, nothing else."""
    cfg["modifiers"] = [m for m in cfg.get("modifiers") or []
                        if (m.get("settings") or {}).get("note") != BLIP_TAG]
    cfg["modifiers"].append({"enabled": True, "id": BLIP_MODIFIER, "settings": {
        "note": BLIP_TAG, "maxTimeMode": "fixed", "minTimeMs": str(window["from_ms"]),
        "maxTimeMs": str(window["until_ms"] - 10), "minCount": "1", "maxCount": "2", "maxTimeShiftMs": "0",
        "steerMode": "delta", "steerDeltaMin": "0", "steerDeltaMax": "0",
        "toggleBrake": "false", "toggleAccelerate": "true"}})


def dense_presses(text, window):
    """The script with a `press up` on every tick of the window (no change to the run while
    accelerate is held; a toggled one becomes a one-tick release)."""
    lines = [l for l in text.splitlines() if l.strip()]
    have = {l.split()[0] for l in lines if l.split()[1:3] == ["press", "up"]}
    for tick in range(window["from_ms"] // 10, window["until_ms"] // 10):
        t = f"{tick / 100:.2f}"
        if t not in have:
            lines.append(f"{t} press up")

    def key(line):
        try:
            return float(line.split()[0])
        except (ValueError, IndexError):
            return -1.0
    return "\n".join(sorted(lines, key=key)) + "\n"


def releases(text, from_ms):
    """[(start s, ticks)] of accelerate releases from from_ms."""
    lines = digital_gas.parse(None, text)
    applied = digital_gas.controls(lines, max(t for t, _, _ in lines) + 1)
    out, tick = [], from_ms // 10
    while tick < len(applied):
        if applied[tick][0]:
            tick += 1
            continue
        end = tick
        while end < len(applied) and not applied[end][0]:
            end += 1
        out.append((tick / 100, end - tick))
        tick = end
    return out


def lock_accelerate(cfg):
    changed = []
    for m in cfg.get("modifiers") or []:
        if (m.get("settings") or {}).get("note") == BLIP_TAG:
            continue   # (--blips: the one modifier that may toggle accelerate)
        for key, value in ACCELERATE_OFF.get(m.get("id"), {}).items():
            settings = m.setdefault("settings", {})
            if str(settings.get(key, "")).lower() != value:
                settings[key] = value
                if m.get("enabled", True):
                    changed.append(f"{m['id']}.{key}")
    if changed:
        print(f"note: accelerate is not searched (only steer and brake): set {', '.join(changed)} = false",
              flush=True)


def max_seconds():
    """runner.json "max_search_seconds" (default 120): the longest a search may run (human, 2026-11-21:
    short searches and more iterations, not longer searches)."""
    try:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "runner.json"), encoding="utf-8") as f:
            return float(json.load(f).get("max_search_seconds", 120))
    except (OSError, ValueError):
        return 120.0


def search(base, cfg, seconds, out, quiet=False, blips=False):
    cap = max_seconds()
    if seconds > cap:
        print(f"note: searches run at most {cap:g} s (runner.json max_search_seconds); "
              f"{seconds:g} s asked, running {cap:g} s. Iterate: read the result, change the window, "
              f"score or base, and search again.", flush=True)
        seconds = cap
    # A search left running (e.g. one whose stop hung) blocks every new one.
    s = call("stop_search", {"wait_seconds": 1})
    if isinstance(s, dict) and (s.get("search", {}).get("running") or s.get("search", {}).get("stopping")):
        kaggle_gpu.stop_search(abort=True, log=lambda *a: print(*a, flush=True), call=call)
    # Kaggle dropped mid-session: bring the GPUs back before this search.
    # (In a pair, run_pair does it while both windows are idle.)
    if not os.environ.get("AUTORESEARCH_PAIR"):
        kaggle_gpu.revive(log=lambda *a: print(*a, flush=True))
    with open(base, encoding="utf-8") as f:
        base_text = f.read()
    window = None
    if blips:
        window = blip_window(base_text)
        if not window or window["until_ms"] is None or window["until_ms"] <= window["from_ms"]:
            raise SystemExit(f"--blips: no blip window on this base ({window}); search without it")
        add_blips(cfg, window)
        base_text = dense_presses(base_text, window)
        print(f"note: --blips: 0.01 s accelerate releases searched {window['from_ms'] / 1000:.2f}-"
              f"{(window['until_ms'] - 10) / 1000:.2f} (first contact {window['until_ms'] / 1000:.2f})", flush=True)
    lock_accelerate(cfg)
    r = call("set_input_script", {"script": base_text})
    if not quiet:
        print("set", str(r)[:200], flush=True)
    # A GPU in the Remote room (the runner's Kaggle T4) only helps exact
    # searches: measured 2026-11-17, 64 s, same search: approximate with the
    # room 611k attempts, 5 improvements, -82.20; exact 587k, 83, -89.56.
    try:
        room = call("remote", {})
        gpus = [m["name"] for m in room.get("machines") or [] if m.get("backend") != "cpu"]
        # A group searched with (runner.json "public_pool": the public pool)
        # with machines in it: its machines search for us too.
        for g in room.get("groups") or []:
            n = g.get("machines")
            n = len(n) if isinstance(n, list) else (n or 0)
            if g.get("search") and n:
                gpus.append(f"{n} machine(s) in group '{g.get('id')}'")
    except Exception:
        gpus = []
    if gpus and cfg.get("approximate_physics") is not False:
        cfg["approximate_physics"] = False
        print(f"note: {', '.join(gpus)} in the room: searching on exact physics (approximate_physics=false)",
              flush=True)
    # Off since Skycrafter's fix (2026-11-18); runner.json
    # "locale_safe_scores": true turns it back on for a lender that needs it.
    if public_pool.group_id() and public_pool.config().get("locale_safe_scores"):
        changed = locale_safe_config(cfg)
        if changed:
            print(f"note: {changed} score/condition number(s) rewritten for the group's machines "
                  "(vectors rounded to whole numbers, decimals as fractions; see locale_safe)", flush=True)
    r = call("configure_search", cfg)
    ok = r.get("can_start") if isinstance(r, dict) else False
    print("cfg", r.get("validation_message") if isinstance(r, dict) else str(r)[:500], ok, flush=True)
    if not ok:
        raise SystemExit("configuration not accepted; search not started")
    b = call("evaluate_base", {})
    if not quiet:
        print("base", str(b)[-300:], flush=True)
    r = call("start_search", {})
    if not quiet:
        print("start", str(r)[:300], flush=True)
    t0 = time.time()
    try:
        while time.time() - t0 < seconds:
            w = call("wait_for_search", {"timeout_seconds": min(45, max(1, seconds - (time.time() - t0)))})
            if not isinstance(w, dict):
                print(str(w)[:300], flush=True)
                continue
            if not quiet:
                best = str(w.get("best_summary") or w.get("best"))[-70:].replace("\n", " ")
                print(int(time.time() - t0), w.get("attempts"), w.get("rate"), best, flush=True)
            if str(w.get("state", "")).lower() in ("finished", "idle", "stopped"):
                break
    finally:
        kaggle_gpu.stop_search(log=lambda *a: print(*a, flush=True), call=call)
    g = call("get_best_result", {"simulate": False})
    script = (g.get("script") or g.get("best_script") or g.get("input_script")) if isinstance(g, dict) else None
    if script:
        # GPU searches sometimes write analog `gas` lines, which some in-game
        # tools drop (2026-11-18: a run that reached the road in ForeverTAS
        # missed it in game). Same gas/brake at every tick, as up/down only.
        script, n_gas = digital_gas.keys_only(script)
        if n_gas:
            print(f"note: {n_gas} analog gas line(s) rewritten as up/down presses (same inputs)", flush=True)
        if window:
            # the per-tick presses back to one press after each release (same inputs)
            lines = digital_gas.parse(None, script)
            script = digital_gas._rebuild(lines, digital_gas.controls(lines, max(t for t, _, _ in lines) + 1))
            rel = releases(script, window["from_ms"])
            bad = [r for r in rel if r[1] > 1 or r[0] * 1000 >= window["until_ms"]]
            print(f"blips: {len(rel)} release(s) " + ", ".join(f"{t:.2f}x{n}" for t, n in rel)
                  + ("; NOT allowed (longer than 0.01 s or after the contact): "
                     + ", ".join(f"{t:.2f}x{n}" for t, n in bad) + " -> the run is disqualified" if bad else ""),
                  flush=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(script)
    summary = (g.get("best_summary") or g.get("summary")) if isinstance(g, dict) else g
    attempts = g.get("attempts") if isinstance(g, dict) else None
    print("BEST", str(summary).replace("\n", " ")[-200:], f"| {attempts} attempts in {time.time() - t0:.0f} s",
          "(saved)" if script else "(nothing saved)", flush=True)
    if script and not os.environ.get("FTAS_SEARCH_NO_SCORE"):
        print_score(script)
    print("FINAL", flush=True)


def print_score(script):
    """The saved result's score (harness/score.py), so no separate score call
    is needed (human, 2026-11-26: each extra tool call re-reads the whole
    session; workers made ~22 score calls a session after their searches).
    Lap tracks leave out the waypoints inside the fixed inputs."""
    track = os.environ.get("AUTORESEARCH_TRACK") or "e05-lap2"
    try:
        import score as scoring  # noqa: E402
        result = scoring.score(track, script)
        lines = scoring.summary(result).splitlines()
        if scoring.laptrack.is_lap(track):
            fixed = scoring.laptrack.load(track).get("fixed_until_ms", 0) / 1000
            keep = []
            for line in lines:
                parts = line.split()
                if len(parts) > 1 and parts[0].startswith("(") and parts[1].replace(".", "", 1).isdigit() \
                        and float(parts[1]) <= fixed + 0.1:
                    continue
                keep.append(line)
            lines = keep
        print("SCORE " + "\n".join(lines), flush=True)
    except BaseException as e:  # (scoring must never lose the saved result)
        print(f"SCORE unavailable ({str(e)[:100]}); run harness/score.py on the saved file", flush=True)


def run_pair(argv):
    """Two searches at once, one per ForeverTAS window (each with its own room
    and Kaggle T4; runner.json "kaggle_pair": true). argv is two normal
    argument lists separated by "--". Output lines are prefixed A| and B|."""
    if "--" not in argv:
        raise SystemExit("pair: give two searches separated by --\n\n" + __doc__)
    cut = argv.index("--")
    specs = [argv[:cut], argv[cut + 1:]]
    if any(len(spec) < 4 for spec in specs):
        raise SystemExit("pair: each search needs <base.txt> <config.json> <seconds> <out.txt> [overrides]")
    if not kaggle_gpu.config().get("kaggle_pair"):
        raise SystemExit("pair: pair mode is off (runner.json \"kaggle_pair\": false); run one search at a time")
    # Both windows idle now: bring both rooms' GPUs back if one was lost
    # (a stop that hung closes only its own window's room, mid-pair; or
    # Kaggle dropped off the relay).
    kaggle_gpu.revive(log=lambda *a: print(*a, flush=True))
    for socket in kaggle_gpu.WINDOWS:
        kaggle_gpu.ftas.ensure_running(socket)
    procs = []
    for label, socket, spec in zip("AB", kaggle_gpu.WINDOWS, specs):
        # Two windows share this PC's 8 threads: 4 CPU workers each.
        extra = [] if any(a.startswith("cpu_workers=") for a in spec) else ["--set", "cpu_workers=4"]
        env = dict(os.environ, FOREVERTAS_MCP_SOCKET=socket, AUTORESEARCH_PAIR="1")
        procs.append((label, subprocess.Popen(
            [sys.executable, "-I", os.path.abspath(__file__)] + spec + extra, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")))
    import threading

    def relay(label, proc):
        for line in proc.stdout:
            print(f"{label}| {line.rstrip()}", flush=True)
    threads = [threading.Thread(target=relay, args=item) for item in procs]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    codes = [proc.wait() for _, proc in procs]
    print("PAIR FINAL", " ".join(f"{label}={code}" for (label, _), code in zip(procs, codes)), flush=True)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "call":
        args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        if "script_file" in args:
            with open(args.pop("script_file"), encoding="utf-8") as f:
                args["script"] = f.read()
        print(json.dumps(call(sys.argv[2], args), indent=1)[:4000])
    elif len(sys.argv) >= 2 and sys.argv[1] == "pair":
        run_pair(sys.argv[2:])
    elif len(sys.argv) >= 5:
        base_path, config_path, secs, out_path = sys.argv[1:5]
        with open(config_path, encoding="utf-8") as f:
            config = json.load(f)
        config, rest = apply_overrides(config, sys.argv[5:])
        lock_accelerate(config)  # (so --save/--show show it too)
        if "--save" in rest:
            with open(rest[rest.index("--save") + 1], "w", encoding="utf-8") as f:
                json.dump(config, f, indent=1)
        unknown = [a for a in rest if a.startswith("--") and a not in ("--save", "--show", "--quiet", "--blips")]
        if unknown:
            raise SystemExit(f"unknown option(s): {' '.join(unknown)}\n\n{__doc__}")
        if "--show" in rest:
            print(json.dumps(config, indent=1))
        else:
            search(base_path, config, float(secs), out_path, quiet="--quiet" in rest, blips="--blips" in rest)
    else:
        raise SystemExit(__doc__)
