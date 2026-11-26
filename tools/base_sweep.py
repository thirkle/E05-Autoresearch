"""base_sweep: base runs at an anchor's take-offs (fixed steering, brake as is or none), with a table of where each lands.

Usage: py -3.10 -I tools/base_sweep.py <lead_id> [--track e05-lap2] [--at T[,T...]] [--between LO HI]
                                       [--min-air 0.30] [--max-takeoffs 3] [--steers -10000,0,10000]
                                       [--out DIR] [--submit] [--force]

At each take-off T (the first airborne tick after a ground or side contact),
6 runs: steering held at each of --steers from T to the end, each with the
lead's brake as it is and with no brake from T (tools/edit_inputs.py). This
is the recipe of the human's ring-C (2026-11-22) and 36.90 (2026-11-25) base
runs, which found most of the lap-2 gains: air steering acts by sign only, so
-10000 / 0 / +10000 cover left / none / right, and the brake in the air sets
the rotation.
Take-offs: --at gives them; otherwise the --max-takeoffs longest flights of at
least --min-air seconds between LO and HI. Default window: from lap.json
"fixed_until_ms" to the lead's time at the focus checkpoint (focus.json; the
line for "finish"), so upstream flights such as 36.90 are included.
Writes the scripts and index.md to --out (default state/base-runs/<lead id>/):
per run, the checkpoints it reaches, its first contact after T (time,
position, km/h, yaw/pitch/roll), and "BEATS THE ANCHOR" when it reaches the
focus checkpoint sooner than the lead. Scored in batches (~0.1 s a run).
--submit also stores each run as a lead (parent = the lead); without it the
scripts are bases a worker can search from directly (ftas_search.py takes a
file) and submit when they improve.
The runner calls this after each judge for every anchor that has no
state/base-runs/<lead id>/index.md yet (human, 2026-11-26: automatic sweeps).
--force remakes an existing sweep.
Written by the human's Claude session, 2026-11-26.
Changes:
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "harness")]
import archive  # noqa: E402
import digital_gas  # noqa: E402
import edit_inputs  # noqa: E402
import lap  # noqa: E402

TICK = 10


def contact(t):
    return t.get("wheels_on_ground", 0) > 0 or t.get("lateral_contact", 0) > 0


def takeoffs(ticks, lo, hi, min_air):
    """[(t_ms, airtime_ms)] of flights that start in [lo, hi): the first airborne
    tick after a contact, with how long the car stays airborne."""
    out, prev, start = [], None, None
    for t in ticks:
        c = contact(t)
        if prev is True and not c:
            start = int(t["t_ms"])
        if c and start is not None:
            if lo <= start < hi and t["t_ms"] - start >= min_air:
                out.append((start, int(t["t_ms"] - start)))
            start = None
        prev = c
    if start is not None and lo <= start < hi:
        out.append((start, int(ticks[-1]["t_ms"] - start)))
    return out


def summary(result, ticks, t0):
    cps = {c["id"]: c["run"]["t_ms"] for c in result.get("checkpoints", []) if c.get("run")}
    land = next((t for t in ticks if t["t_ms"] > t0 + 30 and contact(t)), None)
    land_text = (f"{land['t_ms'] / 1000:.2f} ({land['x']:.0f},{land['y']:.0f},{land['z']:.0f}) "
                 f"{land['speed_kmh']:.0f} km/h, ypr {land['yaw']:.0f}/{land['pitch']:.0f}/{land['roll']:.0f}"
                 if land else "none")
    return cps, land_text


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("lead")
    ap.add_argument("--track", default="e05-lap2")
    ap.add_argument("--at")
    ap.add_argument("--between", nargs=2, type=float)
    ap.add_argument("--min-air", type=float, default=0.30)
    ap.add_argument("--max-takeoffs", type=int, default=3)
    ap.add_argument("--steers", default="-10000,0,10000")
    ap.add_argument("--out")
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    lead = archive.load_lead(a.lead)
    lead_id = lead["lead_id"]
    short = lead_id.split("-")[-1][:4]
    out = a.out or os.path.join(ROOT, "state", "base-runs", lead_id.replace(":", "_"))
    index = os.path.join(out, "index.md")
    if os.path.exists(index) and not a.force:
        print(f"{short}: sweep exists ({os.path.relpath(index, ROOT)}); --force to remake")
        return
    with open(os.path.join(archive.lead_dir(lead_id), "script.txt"), encoding="utf-8-sig") as f:
        base, _ = digital_gas.keys_only(f.read())
    cfg = lap.load(a.track)
    focus = (archive.load_focus().get(a.track) or {}).get("through", "finish")
    focus_ms = archive.checkpoint_ms(lead, focus)
    (base_result, base_ticks), = lap.score_many(a.track, [base])
    if a.at:
        points = [(round(float(x) * 1000 / TICK) * TICK, None) for x in a.at.split(",")]
    else:
        lo = a.between[0] * 1000 if a.between else cfg.get("fixed_until_ms", 0)
        hi = a.between[1] * 1000 if a.between else (focus_ms or base_ticks[-1]["t_ms"])
        flights = takeoffs(base_ticks, lo, hi, a.min_air * 1000)
        points = sorted(sorted(flights, key=lambda f: -f[1])[:a.max_takeoffs])
    if not points:
        print(f"{short}: no take-off found; nothing to sweep")
        return
    steers = [int(v) for v in a.steers.split(",")]
    names, scripts = [], []
    for t0, _ in points:
        for v in steers:
            for label, text in (("brake", base), ("nobrake", edit_inputs.brake_off(base, t0)[0])):
                names.append((t0, v, label))
                scripts.append(edit_inputs.steer_zero(text, t0, v))
    scored = lap.score_many(a.track, scripts)
    os.makedirs(out, exist_ok=True)
    b_cps, b_land = summary(base_result, base_ticks, points[0][0])
    lines = [f"# Base-run sweep of `{short}` ({lead_id})", "",
             f"Made by tools/base_sweep.py; focus `{focus}` (the lead: "
             f"{'none' if focus_ms is None else f'{focus_ms / 1000:.2f}'}). Steering held from the take-off "
             f"to the end; brake as is or none from the take-off. Scripts are in this folder.", "",
             "| take-off (air) | steer | brake | file | checkpoints after the take-off | first contact | note |",
             "|---|---|---|---|---|---|---|"]
    best = []
    for (t0, v, label), text, (result, ticks) in zip(names, scripts, scored):
        name = f"{short}-{t0 / 1000:.2f}-s{v:+d}-{label}.txt"
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        if result.get("rejected"):
            lines.append(f"| {t0 / 1000:.2f} | {v:+d} | {label} | `{name}` | rejected: {result['rejected'][:60]} | | |")
            continue
        cps, land = summary(result, ticks, t0)
        after = ", ".join(f"{k} {ms / 1000:.2f}" for k, ms in cps.items() if ms > t0) or "none"
        air = next((f[1] for f in points if f[0] == t0), None)
        note = "DISQUALIFIED" if result.get("disqualified") else ""
        f_ms = archive.checkpoint_ms({"score": result}, focus)
        if not note and f_ms is not None and (focus_ms is None or f_ms < focus_ms):
            note = f"BEATS THE ANCHOR at {focus} ({f_ms / 1000:.2f})"
            best.append((f_ms, name))
        lines.append(f"| {t0 / 1000:.2f}{f' ({air / 1000:.2f} s)' if air else ''} | {v:+d} | {label} | `{name}` "
                     f"| {after} | {land} | {note} |")
        if a.submit and not result.get("disqualified"):
            archive.submit(a.track, os.path.join(out, name), parent=lead_id,
                           note=f"base sweep of {short}: steer {v} held from {t0 / 1000:.2f}, brake {label}")
    lines += ["", f"The lead itself: {', '.join(f'{k} {ms / 1000:.2f}' for k, ms in b_cps.items())}."]
    with open(index, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    takeoff_text = ", ".join(f"{t / 1000:.2f}" for t, _ in points)
    print(f"{short}: {len(scripts)} base runs at take-offs {takeoff_text}; "
          + (f"{len(best)} beat it at {focus} (best {min(best)[0] / 1000:.2f}); " if best else "")
          + f"table {os.path.relpath(index, ROOT)}")


if __name__ == "__main__":
    main()
