"""Stall check: how many worker sessions a track's focus has gone without a legal gain.

    py -3.10 -I harness/stall.py [<slug>]     prints the check (default: every focus in focus.json)

A gain is a new best time at the focus checkpoint, or at the checkpoint after
it (a carry, counted only from an arrival within 0.10 s of the focus target, and,
with an interim carry target, only from a run that crossed its waypoint GOOD), by a lead that is not disqualified; with an interim carry
target for the focus (lap.json "interim_carry"), a new best GOOD crossing of
its waypoint too, and a nearer near-miss of it (NEAR_STEP). Written for lap tracks
(e05-lap2); other tracks' boundary times are not read, so for them only the
session count since the focus was set means anything. The count starts again when the focus moves
to another boundary or the human sets it. Worker sessions are counted from
state/assignments.tsv (sessions cut short by the usage limit don't count).
When the count reaches runner.json "stall_sessions" (default 8) the focus is
stalled: the runner writes ATTENTION.md, tells the judge, and the run report
puts it at the top (human, 2026-11-19).
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402

ROOT = archive.ROOT
ASSIGNMENTS = os.path.join(ROOT, "state", "assignments.tsv")
ATTENTION = os.path.join(ROOT, "ATTENTION.md")
DEFAULT_LIMIT = 8
NEAR_STEP = 0.10   # (a near-miss must beat the best by this much, in units of the GOOD limit, to count as a gain;
                   # runner.json "stall_near_step". Was 0.02: 2.64 -> 2.61 reset the count on 2026-11-23)


def near_step():
    try:
        with open(os.path.join(ROOT, "runner.json"), encoding="utf-8") as f:
            return float(json.load(f).get("stall_near_step", NEAR_STEP))
    except (OSError, ValueError):
        return NEAR_STEP


def limit():
    try:
        with open(os.path.join(ROOT, "runner.json"), encoding="utf-8") as f:
            return int(json.load(f).get("stall_sessions", DEFAULT_LIMIT))
    except (OSError, ValueError):
        return DEFAULT_LIMIT


def focus_start(entry):
    """utc of the last time the focus moved to another boundary, or was set by the human."""
    start = entry.get("since", "")
    for h in entry.get("history", []):
        if h.get("from") != h.get("to") or str(h.get("session", "")).startswith("human"):
            start = h["utc"]
    return start


def times_at(lead, cid):
    s = lead["score"]
    for c in s.get("checkpoints") or s.get("boundaries") or []:
        if c.get("id") == cid and c.get("run"):
            return c["run"].get("t_ms")
    return None


def check(slug):
    entry = archive.load_focus().get(slug)
    if not entry:
        return None
    through = entry["through"]
    ids = archive.boundary_ids(slug) + ["finish"]
    nxt = ids[ids.index(through) + 1] if through in ids and through != "finish" else None
    leads = sorted(archive.eligible_leads(slug)[0], key=lambda l: l["utc"])
    start = focus_start(entry)
    best = {through: None, nxt: None}
    last_gain, gain_text = start, "the focus was set"
    # A carry to the next checkpoint is progress only from an arrival that
    # already meets the focus goal (lap tracks: within 0.10 s of its target;
    # human 2026-11-21: an end-ring-1 gain from a slow road arrival is not
    # road progress).
    goal = None
    lap = archive.scoring.laptrack
    if lap.is_lap(slug):
        cp = next((c for c in lap.load(slug)["checkpoints"] if c["id"] == through), None)
        goal = cp["target_ms"] + 100 if cp else None
    # With an interim carry target for the focus (lap.json "interim_carry"),
    # a next-checkpoint time counts only from a run that crossed its waypoint
    # GOOD (human, 2026-11-23: cpexit GOOD before moving on; W1123-204309's
    # end-ring-1 38.82 from a cpexit near-miss reset the count).
    interim = interim_carry(slug, through)
    wdef = (next(w for w in lap.load(slug)["waypoints"] if w["id"] == interim["waypoint"])
            if interim else None)
    for l in leads:
        for cid in (through, nxt):
            if not cid:
                continue
            t = times_at(l, "line" if cid == "finish" else cid)
            if t is None:
                continue
            if cid == nxt and goal is not None:
                arrive = times_at(l, through)
                if arrive is None or arrive > goal:
                    continue
            if cid == nxt and interim:
                w = waypoint_run(l, interim["waypoint"])
                if not (w and good_now(w, wdef) and w["t_ms"] <= interim["by_ms"]):
                    continue
            if best[cid] is None or t < best[cid]:
                improved = best[cid] is not None or l["utc"] > start
                best[cid] = t
                if l["utc"] > start and improved and l["utc"] >= last_gain:
                    last_gain = l["utc"]
                    gain_text = f"{cid} {t / 1000:.2f} in {l['lead_id']}"
    # An interim carry target for this focus (lap.json "interim_carry"): a new
    # best GOOD crossing of its waypoint is a gain, and so is a nearer
    # near-miss (human, 2026-11-20): nearness = the larger of miss/radius and
    # velocity error/max error (GOOD needs <= 1 and the speed), and a crossing
    # that beats the best so far by NEAR_STEP counts. Only runs whose focus
    # arrival meets the target's "arrival_by_ms" (if set) count.
    best_wp = best_near = None
    near_lead = None
    step = near_step()
    if interim:
        for l in leads:
            arrive = times_at(l, through)
            if arrive is None or (interim.get("arrival_by_ms") and arrive > interim["arrival_by_ms"]):
                continue
            w = waypoint_run(l, interim["waypoint"])
            if not w:
                continue
            new = l["utc"] > start and l["utc"] >= last_gain
            if good_now(w, wdef) and (best_wp is None or w["t_ms"] < best_wp):
                best_wp = w["t_ms"]
                if new:
                    last_gain = l["utc"]
                    gain_text = f"{interim['waypoint']} GOOD {w['t_ms'] / 1000:.3f} in {l['lead_id']}"
            if w.get("speed_kmh", 0) < wdef.get("min_speed_kmh", 0):
                continue
            near = max(w["miss_m"] / wdef["radius_m"],
                       w["velocity_error_ms"] / wdef["max_velocity_error"] if wdef.get("max_velocity_error") else 0)
            if best_near is None or near < best_near - step:
                if new and best_near is not None:
                    last_gain = l["utc"]
                    gain_text = (f"{interim['waypoint']} near-miss {best_near:.2f} -> {near:.2f} "
                                 f"in {l['lead_id']}")
                best_near, near_lead = near, l["lead_id"]
            elif near < best_near:
                best_near, near_lead = near, l["lead_id"]
    sessions = []
    if os.path.exists(ASSIGNMENTS):
        with open(ASSIGNMENTS, newline="", encoding="utf-8") as f:
            sessions = [r["session"] for r in csv.DictReader(f, delimiter="\t")
                        if r["track"] == slug and r["outcome"] == "ok" and r["utc"] > last_gain]
    n = len(sessions)
    # A focus the human marked converged (e.g. the finish, accepted) is done, not stalled.
    done = through in (entry.get("converged") or {})
    return {"slug": slug, "focus": through, "next": nxt, "since_utc": last_gain, "last_gain": gain_text,
            "sessions": n, "limit": limit(), "stalled": n >= limit() and not done, "converged": done,
            "best_focus_ms": best[through], "best_next_ms": best.get(nxt) if nxt else None,
            "interim": interim, "best_interim_ms": best_wp, "best_near": best_near, "near_lead": near_lead,
            "session_ids": sessions}


def waypoint_run(lead, wid):
    return next((w["run"] for w in lead["score"].get("waypoints", [])
                 if w["id"] == wid and w.get("run")), None)


def good_now(run, wdef):
    """GOOD under the waypoint's current limits (a stored "good" flag uses the
    limits of the day the lead was scored; cpexit's changed 2026-11-23)."""
    if run.get("missing"):
        return False
    return (run["miss_m"] <= wdef["radius_m"]
            and (not wdef.get("max_velocity_error") or run["velocity_error_ms"] <= wdef["max_velocity_error"])
            and run.get("speed_kmh", 0) >= wdef.get("min_speed_kmh", 0))


def interim_carry(slug, focus):
    """lap.json "interim_carry"[focus]: {"waypoint", "by_ms", "note"}, or None."""
    lap = archive.scoring.laptrack
    if not lap.is_lap(slug):
        return None
    return (lap.load(slug).get("interim_carry") or {}).get(focus)


def text(c):
    fmt = lambda ms: "none" if ms is None else f"{ms / 1000:.2f}"  # noqa: E731
    head = (f"{c['slug']}: {c['sessions']} worker session(s) since the last legal gain at the focus "
            f"`{c['focus']}` ({c['last_gain']}, {c['since_utc']}); the limit is {c['limit']}. "
            f"Best legal: {c['focus']} {fmt(c['best_focus_ms'])}"
            + (f", {c['next']} {fmt(c['best_next_ms'])}" if c["next"] else "")
            + (f", {c['interim']['waypoint']} GOOD "
               + ("none" if c["best_interim_ms"] is None else f"{c['best_interim_ms'] / 1000:.3f}")
               + (f", nearest {c['best_near']:.2f} in {c['near_lead']} (GOOD <= 1.00)"
                  if c.get("best_near") is not None else "")
               + f" (interim carry target: GOOD by {c['interim']['by_ms'] / 1000:.2f}"
               + (f", arrival by {c['interim']['arrival_by_ms'] / 1000:.2f}"
                  if c["interim"].get("arrival_by_ms") else "") + ")"
               if c.get("interim") else "") + ".")
    return ("STALLED. " if c["stalled"] else "") + head


def write_attention(checks, stamp):
    """ATTENTION.md lists the stalled foci; it is removed when none is stalled."""
    stalled = [c for c in checks if c and c["stalled"]]
    if not stalled:
        if os.path.exists(ATTENTION):
            os.remove(ATTENTION)
        return False
    lines = ["# Needs the human", "",
             f"Written by the runner at {stamp}. A focus has gone {stalled[0]['limit']} or more worker "
             "sessions without a legal gain (harness/stall.py). The judge's view and the decision it "
             "asks for are at the top of the track's block in priorities.md "
             "(`- **Stalled, needs the human:**`). This file goes away by itself once there is a gain "
             "or the focus moves.", ""]
    for c in stalled:
        lines += [f"- {text(c)}", f"  Sessions: {', '.join(c['session_ids'])}"]
    with open(ATTENTION, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return True


if __name__ == "__main__":
    slugs = sys.argv[1:] or list(archive.load_focus())
    for s in slugs:
        c = check(s)
        if c:
            print(text(c))
