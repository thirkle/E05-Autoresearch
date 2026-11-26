"""Writes a report of one runner run: progress, leads, GPU use, sessions.

    py -3.10 -I harness/run_report.py            # the last run in state/runner.log
    py -3.10 -I harness/run_report.py --run 3    # the third-last run

runner.py calls it when a run ends and commits reports/run-<start>.md. It
collects what the human otherwise asks for after each run (2026-11-18):
best time at each checkpoint before and after, the leads with the judge's
verdicts, search attempts per worker session, GPU drops, stuck stops and
refused Kaggle starts, early stops, 5-hour usage, and Kaggle GPU hours.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
import archive  # noqa: E402
import kaggle_gpu  # noqa: E402

STATE = os.path.join(ROOT, "state")
SESSION = re.compile(r"\[(\d\d):(\d\d)\] (\w+) (\w\d{4}-\d{6}) \((\d+) min(?:, ([^,)]+))?")


def runs():
    """[(start datetime, args, [log lines])] for every run in runner.log."""
    out = []
    with open(os.path.join(STATE, "runner.log"), encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"=== runner started (\d{4}-\d\d-\d\d \d\d:\d\d) with: (.*)", line.strip())
            if m:
                out.append((dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M"), m.group(2), []))
            elif out:
                out[-1][2].append(line.rstrip("\n"))
    return out


def sessions(start, lines):
    """Parses the run's session lines and what the runner printed under each."""
    out, day, last = [], start.date(), start
    for line in lines:
        m = SESSION.match(line)
        if m:
            t = dt.datetime.combine(day, dt.time(int(m.group(1)), int(m.group(2))))
            if t < last - dt.timedelta(hours=1):
                day += dt.timedelta(days=1)
                t += dt.timedelta(days=1)
            last = t
            out.append({"time": t, "role": m.group(3), "id": m.group(4), "minutes": int(m.group(5)),
                        "model": m.group(6) or "", "outcome": "", "usage": "", "notes": []})
        elif out and line.startswith("  "):
            text = line.strip()
            u = re.match(r"(.*?), 5-hour usage ([\d.]+) -> ([\d.]+)$", text)
            if "stopped with" in text:
                out[-1]["notes"].append(text)
            elif u and not out[-1]["outcome"]:
                out[-1]["outcome"], out[-1]["usage"] = u.group(1), f"{u.group(2)} → {u.group(3)}"
            elif re.match(r"(ok|error|usage|over time|interrupted)", text) and not out[-1]["outcome"]:
                out[-1]["outcome"] = text
    return out


def worker_stats(sid):
    """Searches, pair runs, attempts and GPU events from a session's log."""
    path = os.path.join(STATE, "logs", f"{sid}.jsonl")
    st = {"searches": 0, "pairs": 0, "attempts": 0, "stuck": 0, "revives": 0, "refused": 0,
          "first": None, "last": None}
    if not os.path.exists(path):
        return st
    pending = set()
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ts = e.get("timestamp")
            if ts:
                st["first"] = st["first"] or ts
                st["last"] = ts
            msg = e.get("message") or {}
            if e.get("type") == "assistant":
                for c in msg.get("content") or []:
                    if c.get("type") == "tool_use" and "ftas_search.py" in json.dumps(c.get("input")):
                        pending.add(c["id"])
                        st["searches"] += 1
                        st["pairs"] += " pair " in json.dumps(c.get("input"))
            elif e.get("type") == "user" and isinstance(msg.get("content"), list):
                for c in msg["content"]:
                    if isinstance(c, dict) and c.get("tool_use_id") in pending:
                        t = c.get("content")
                        t = t if isinstance(t, str) else json.dumps(t)
                        st["attempts"] += sum(int(x.replace(",", "")) for x in re.findall(r"([\d,]{4,}) attempts", t))
                        st["stuck"] += t.count("did not stop within 45")
                        st["revives"] += t.count("starting them again")
                        st["refused"] += t.lower().count("session count of 2")
    return st


def leads_since(start_utc):
    """All leads (any track) and those submitted since start_utc."""
    allleads = []
    for p in glob.glob(os.path.join(STATE, "leads", "*", "*", "lead.json")):
        try:
            with open(p, encoding="utf-8") as f:
                allleads.append(json.load(f))
        except (OSError, ValueError):
            pass
    new = [l for l in allleads if l.get("utc", "") >= start_utc]
    return allleads, new


def checkpoint_times(lead):
    sc = lead.get("score") or {}
    return {c["id"]: c["run"]["t_ms"] for c in sc.get("checkpoints") or [] if c.get("run")}


def best_by_checkpoint(leads, track):
    best = {}
    for l in leads:
        if l.get("track") != track or (l.get("score") or {}).get("route", "standard") != "standard":
            continue
        if archive.disqualified(l):   # (tracks/<slug>/lap.json "hold_accelerate_after")
            continue
        for cid, t in checkpoint_times(l).items():
            if cid not in best or t < best[cid][0]:
                best[cid] = (t, l["lead_id"])
    return best


def short(lead_id):
    return lead_id.split("-")[-1][:4]


def report(index=1):
    allruns = runs()
    start, args, lines = allruns[-index]
    start_utc = start.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sess = sessions(start, lines)
    end = sess[-1]["time"] + dt.timedelta(minutes=sess[-1]["minutes"]) if sess else start
    if index > 1:  # a run ends no later than the next one starts (e.g. one cancelled mid-session)
        end = min(end, allruns[-index + 1][0])
    end_utc = end.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    allleads, new = leads_since(start_utc)
    if index > 1:  # an older run: only what existed by its end
        allleads = [l for l in allleads if l.get("utc", "") <= end_utc]
        new = [l for l in new if l.get("utc", "") <= end_utc]
    before = [l for l in allleads if l.get("utc", "") < start_utc]
    tracks = sorted({l["track"] for l in new}) or ["e05-lap2"]
    out = [f"# Run report: {start:%Y-%m-%d %H:%M} – {end:%H:%M}", "",
           f"Runner options: `{args}`. Sessions: "
           + ", ".join(f"{sum(s['role'] == r for s in sess)} {r}" for r in ("worker", "judge", "librarian")
                       if any(s['role'] == r for s in sess)) + "."]
    tail = [l.strip() for l in lines[-6:] if l.strip() and not l.startswith("[")]
    if tail:
        out.append(f"How it ended: {tail[-1]}")
    if index == 1:   # (the stall check is about now, not an older run)
        try:
            import stall  # noqa: E402
            checks = [stall.check(t) for t in tracks]
            stalled = [c for c in checks if c and c["stalled"]]
            if stalled:
                out += ["", "## Needs your attention", ""] + [f"- {stall.text(c)} See ATTENTION.md and the "
                                                              f"'Stalled' lines in priorities.md."
                                                              for c in stalled]
            else:
                out += [""] + [f"Stall check: {stall.text(c)}" for c in checks if c]
        except Exception as e:
            out += ["", f"(stall check failed: {e})"]

    for track in tracks:
        b0, b1 = best_by_checkpoint(before, track), best_by_checkpoint(allleads, track)
        out += ["", f"## {track}: best time at each checkpoint", "",
                "| Checkpoint | Before the run | After | Change |", "|---|---|---|---|"]
        for cid in sorted(b1, key=lambda c: b1[c][0]):
            t0 = b0.get(cid)
            t1 = b1[cid]
            change = "new" if not t0 else (f"**{(t1[0] - t0[0]) / 1000:+.2f} s** ({short(t1[1])})"
                                           if t1[0] < t0[0] else "–")
            out.append(f"| {cid} | {t0[0] / 1000:.2f} ({short(t0[1])}) | {t1[0] / 1000:.2f} | {change} |"
                       if t0 else f"| {cid} | – | {t1[0] / 1000:.2f} ({short(t1[1])}) | new |")
        try:
            with open(os.path.join(ROOT, "focus.json"), encoding="utf-8") as f:
                fj = json.load(f).get(track, {})
            out.append("")
            out.append(f"Focus at the end: **{fj.get('through')}**, anchors "
                       + ", ".join(f"`{short(a)}`" for a in fj.get("anchors") or []) + ".")
        except (OSError, ValueError):
            pass

        judge_path = os.path.join(STATE, "judge", f"{track}.json")
        view = json.load(open(judge_path, encoding="utf-8")) if os.path.exists(judge_path) else {}
        tl = sorted((l for l in new if l["track"] == track), key=lambda l: l["utc"])
        out += ["", f"## {track}: leads ({len(tl)})", ""]
        if tl:
            out += ["| Session | Lead | Checkpoints reached | Judge |", "|---|---|---|---|"]
            for l in tl:
                cps = checkpoint_times(l)
                reach = ", ".join(f"{c} {t / 1000:.2f}" for c, t in cps.items())
                if not reach:
                    wps = [w for w in (l.get("score") or {}).get("waypoints") or [] if w.get("run")]
                    reach = (f"waypoint {wps[-1]['id']} {wps[-1]['run']['t_ms'] / 1000:.2f}"
                             f"{'' if wps[-1]['run'].get('good') else ' (off)'}") if wps else "none"
                j = view.get(l["lead_id"])
                verdict = f"{j['est_final_delta_ms']:+.0f} {j['verdict']}" if j else "not judged"
                flag = (" (accelerate removed)" if l.get("accelerate_changed") else "") + (
                    f" (past the focus `{l['past_focus']['focus']}`)" if l.get("past_focus") else "")
                out.append(f"| {l['session']} | `{short(l['lead_id'])}`{flag} | {reach} | {verdict} |")

    workers = [s for s in sess if s["role"] == "worker"]
    if workers:
        out += ["", "## Worker sessions", "",
                "| Session | Model | Ran | Searches (pairs) | Attempts | Stuck stops | GPU restarts | Refused starts | Outcome | 5-hour usage |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for s in workers:
            st = worker_stats(s["id"])
            ran = ""
            if st["first"] and st["last"]:
                a = dt.datetime.fromisoformat(st["first"].replace("Z", "+00:00"))
                b = dt.datetime.fromisoformat(st["last"].replace("Z", "+00:00"))
                ran = f"{(b - a).total_seconds() / 60:.0f} of {s['minutes']} min"
            outcome = s["outcome"] + ("; " + "; ".join(s["notes"]) if s["notes"] else "")
            out.append(f"| {s['id']} | {s['model']} | {ran} | {st['searches']} ({st['pairs']}) | "
                       f"{st['attempts'] / 1e6:.1f}M | {st['stuck']} | {st['revives']} | {st['refused']} | "
                       f"{outcome} | {s['usage']} |")
    others = [s for s in sess if s["role"] != "worker"]
    if others:
        out += ["", "Other sessions: " + "; ".join(f"{s['id']} {s['outcome']}" for s in others) + "."]

    kaggle_lines = [l.strip() for l in lines if "kaggle:" in l and ("not every" in l or "failed" in l
                                                                   or "not starting" in l)]
    cfg = kaggle_gpu.config()
    if cfg.get("kaggle"):
        used_run = kaggle_gpu.gpu_hours(start.timestamp(), end.timestamp())
        used_week = kaggle_gpu.gpu_hours(kaggle_gpu.week_start(cfg))
        reset = dt.datetime.fromtimestamp(kaggle_gpu.week_start(cfg), dt.timezone.utc) + dt.timedelta(days=7)
        out += ["", "## Kaggle GPU", "",
                f"About {used_run:.1f} GPU hours this run; {used_week:.1f} of {cfg['kaggle_weekly_hours']} "
                f"this quota week (resets {reset:%a %d %b %H:%M} UTC). Estimated from state/kaggle-usage.jsonl."]
        if kaggle_lines:
            out += ["", "Problems starting the GPUs:", ""] + [f"- {l}" for l in kaggle_lines[:10]]
    return start, "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=int, default=1, help="1 = the last run, 2 = the one before, ...")
    ap.add_argument("--print", action="store_true", help="print instead of writing reports/")
    a = ap.parse_args()
    start, text = report(a.run)
    if a.print:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)
        return
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    path = os.path.join(ROOT, "reports", f"run-{start:%Y-%m-%d-%H%M}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(path)


if __name__ == "__main__":
    main()
