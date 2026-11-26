"""lap_setup: draft a lap's waypoints and interim carry targets from a reference lap, before the first worker.

Usage: py -3.10 -I tools/lap_setup.py <track> (--script FILE | --telemetry CSV) --from T0 --to T1
                                      [--shift S] [--after 0.10] [--min-air 0.15] [--min-speed 700]
                                      [--radius 6] [--max-error 50] [--speed-margin 20]
                                      [--out draft.json] [--check LEAD_ID]

The reference is a script simulated on <track>'s map (--script; e.g. our best
lap) or a telemetry CSV (--telemetry; e.g. tracks/e05-lap2/human/
final_3laps_telemetry.csv for the human laps). T0..T1 is the reference lap on
its own clock, and --shift S is added to its times to put them on the new
lap's clock (lap 3 -> lap 2 redo: -14.51).
1. It lists every contact (harness/contacts.py: when, where, km/h in and out,
   turn, brake, wheels).
2. After each contact followed by a flight of at least --min-air s, left at
   --min-speed km/h or more, it drafts a waypoint --after s after the contact:
   a plane through the reference's position facing its horizontal direction,
   with the human's tolerances from lap 2 (2026-11-23/24: "strict speed,
   loose line"): within --radius m and --max-error m/s of the reference, at
   (reference km/h - --speed-margin) or more. "before" is the next checkpoint
   of <track>'s lap.json after it.
3. It drafts lap.json "interim_carry": for each checkpoint, its first waypoint
   after it (GOOD by the waypoint's target + 0.10, arrival by the
   checkpoint's target + 0.10).
4. It prints a checklist of the rules to settle before the first worker
   (fixed inputs, accelerate rule, blip window, lap/line targets).
--out writes {"waypoints": [...], "interim_carry": {...}} for review; nothing
in lap.json changes (merge by hand, then bump sections.json if checkpoints
move). --check LEAD scores a lead against the draft waypoints (GOOD / off).
Why (human, 2026-11-26): on lap 2 the rules and waypoints came 9 days in,
and the gates were loosened four times; each lap should start with them.
Written by the human's Claude session, 2026-11-26.
Changes:
"""
import argparse
import copy
import csv
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "harness")]
import archive  # noqa: E402
import contacts  # noqa: E402
import lap  # noqa: E402

NUMERIC = ("t_ms", "x", "y", "z", "speed_kmh", "vx", "vy", "vz", "yaw", "pitch", "roll", "steer", "gas",
           "brake", "wheels_on_ground", "sliding", "checkpoints", "lateral_contact")


def read_telemetry(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: float(row[k]) for k in NUMERIC if row.get(k) not in (None, "")} for row in csv.DictReader(f)]


def state_at(ticks, t_ms):
    return min(ticks, key=lambda t: abs(t["t_ms"] - t_ms))


def airborne_until(ticks, t_ms):
    """ms the car stays without contact from t_ms."""
    for t in ticks:
        if t["t_ms"] >= t_ms and (t.get("wheels_on_ground", 0) > 0 or t.get("lateral_contact", 0) > 0):
            return t["t_ms"] - t_ms
    return ticks[-1]["t_ms"] - t_ms


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("track")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--script")
    src.add_argument("--telemetry")
    ap.add_argument("--from", dest="t0", type=float, required=True)
    ap.add_argument("--to", dest="t1", type=float, required=True)
    ap.add_argument("--shift", type=float, default=0.0)
    ap.add_argument("--after", type=float, default=0.10)
    ap.add_argument("--min-air", type=float, default=0.15)
    ap.add_argument("--min-speed", type=float, default=700)
    ap.add_argument("--radius", type=float, default=6)
    ap.add_argument("--max-error", type=float, default=50)
    ap.add_argument("--speed-margin", type=float, default=20)
    ap.add_argument("--out")
    ap.add_argument("--check")
    a = ap.parse_args()
    cfg = lap.load(a.track)
    if a.script:
        with open(a.script, encoding="utf-8-sig") as f:
            ticks = contacts.ticks_for(a.track, f.read())
    else:
        ticks = read_telemetry(a.telemetry)
    events = contacts.find(ticks, a.t0, a.t1)
    shift = round(a.shift * 1000)
    cps = sorted(cfg["checkpoints"], key=lambda c: c["target_ms"])
    print(f"Contacts {a.t0:.2f}-{a.t1:.2f} (reference clock; +{a.shift:+.2f} s on the lap's clock):")
    print("  time         ticks  position              km/h in->out  turn  brake  wheels")
    waypoints = []
    for e in events:
        print(f"  {e['t0']:6.2f}-{e['t1']:6.2f}  {e['ticks']:4d}  ({e['pos'][0]:.0f},{e['pos'][1]:.0f},{e['pos'][2]:.0f})"
              f"{'':>8} {e['v_in']:4d}->{e['v_out']:4d}  {e['turn_deg']:+5d}  {e['brake']:.2f}   {e['wheels']}")
        t_wp = round((e["t1"] + a.after) * 1000 / 10) * 10
        if t_wp > a.t1 * 1000 or airborne_until(ticks, e["t1"] * 1000 + 10) < a.min_air * 1000:
            continue
        s = state_at(ticks, t_wp)
        kmh = 3.6 * math.sqrt(s["vx"] ** 2 + s["vy"] ** 2 + s["vz"] ** 2)
        if kmh < a.min_speed:
            continue
        target = t_wp + shift
        before = next((c["id"] for c in cps if c["target_ms"] > target), "line")
        heading = math.degrees(math.atan2(s["vx"], s["vz"]))
        wid = f"x{len(waypoints) + 1}"
        waypoints.append({
            "id": wid, "name": f"after the contact at {e['t0'] + a.shift:.2f} ({e['pos'][0]:.0f},{e['pos'][2]:.0f})",
            "before": before,
            "point": [round(s["x"], 1), round(s["y"], 1), round(s["z"], 1)],
            "normal": [round(s["vx"]), round(s["vz"])],
            "human_velocity": [round(s["vx"]), round(s["vy"]), round(s["vz"])],
            "human_ms": target, "target_ms": target,
            "radius_m": a.radius, "max_velocity_error": a.max_error,
            "min_speed_kmh": round(kmh - a.speed_margin), "capture_m": 40,
            "note": (f"Drafted by tools/lap_setup.py from the reference at {t_wp / 1000:.2f} (lap clock "
                     f"{target / 1000:.2f}): {a.after:.2f} s after its contact {e['t0']:.2f}-{e['t1']:.2f} at "
                     f"({e['pos'][0]:.0f},{e['pos'][1]:.0f},{e['pos'][2]:.0f}), {e['v_in']} -> {e['v_out']} km/h, "
                     f"turn {e['turn_deg']:+d}; heading {heading:.0f}, {kmh:.0f} km/h. GOOD: within {a.radius:g} m and "
                     f"{a.max_error:g} m/s, at {kmh - a.speed_margin:.0f}+ km/h (speed strict, line loose).")})
    carry = {}
    for c in cps:
        first = next((w for w in waypoints if w["target_ms"] > c["target_ms"]), None)
        if first and first["before"] != c["id"]:
            carry[c["id"]] = {"waypoint": first["id"], "by_ms": first["target_ms"] + 100,
                              "arrival_by_ms": c["target_ms"] + 100,
                              "note": f"Drafted: {c['id']} by {(c['target_ms'] + 100) / 1000:.2f} and {first['id']} "
                                      f"GOOD by {(first['target_ms'] + 100) / 1000:.2f} moves the focus on."}
    print(f"\nDrafted {len(waypoints)} waypoint(s):")
    for w in waypoints:
        print(f"  {w['id']}: {w['target_ms'] / 1000:.2f} (before {w['before']}) at "
              f"({w['point'][0]:.0f},{w['point'][1]:.0f},{w['point'][2]:.0f}), v {tuple(w['human_velocity'])}, "
              f"{w['min_speed_kmh']}+ km/h")
    pairs = ", ".join(f"{k} -> {v['waypoint']}" for k, v in carry.items())
    print(f"Interim carry targets: {pairs or 'none'}")
    print("\nChecklist before the first worker (lap.json / brief.md):")
    for item in ("lap, horizon_ms, human_line_ms, goal_line_ms, lap_start_ms: this lap's numbers",
                 "fixed_until_ms + fixed_inputs: what is frozen (lap 2: up to the sculpture hit)",
                 "hold_accelerate_after + accelerate_blips: the accelerate rule and its blip window",
                 "checkpoints: target_ms on the lap's clock (reference + shift)",
                 "waypoints + interim_carry: merge the draft, check each against the best lead (--check)",
                 "sections.json: bump the version if a boundary moves; focus.json: first focus + anchor",
                 "brief.md / judge.md / feedback.md: rules and focus order; link notes/e05-playbook.md"):
        print(f"  [ ] {item}")
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"waypoints": waypoints, "interim_carry": carry}, f, indent=1)
        print(f"\nwrote {a.out}")
    if a.check:
        lead = archive.load_lead(a.check)
        with open(os.path.join(archive.lead_dir(lead["lead_id"]), "script.txt"), encoding="utf-8") as f:
            script = f.read()
        test = copy.deepcopy(cfg)
        test["waypoints"] = waypoints
        run, ticks2 = lap.simulate(a.track, script, test)
        result = lap.score_run(a.track, script, test, run, ticks2)
        print(f"\n{a.check} against the draft:")
        for w in result["waypoints"]:
            r = w["run"]
            print(f"  {w['id']}: " + ("not crossed nearby" if not r else
                  f"{r['t_ms'] / 1000:.3f} {'GOOD' if r.get('good') else 'off'}: miss {r['miss_m']:.1f} m, "
                  f"err {r['velocity_error_ms']:.0f} m/s, {r['speed_kmh']:.0f} km/h"))


if __name__ == "__main__":
    main()
