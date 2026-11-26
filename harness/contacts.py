"""Lists where a run touches the map: a measuring tool for runs that fly.

    py -3.10 -I harness/contacts.py <track-slug> <script.txt> [--from 26.2] [--to 43] [--json]

In the air the car's velocity changes only by gravity and a little drag. A
tick where it changes by more than 0.35 m/s beyond gravity, or a wheel is on
the ground, is a contact; contact ticks less than 60 ms apart form one event.
For each event: when, where, speed in and out, how far the direction of
travel turned (signed, heading = atan2(vx, vz); compare signs within one
report), brake and steer use during it, the car's pitch and roll on arrival,
and the surface under the car (material and block; "side/edge" when nothing
is within 4 m below, e.g. a wall, a ring or the edge of a structure).

Surfaces need the track's map loaded in ForeverTAS; if a search is running on
another map they are left out. Checkpoints collected during the event are
listed by the count before and after.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftas_client as ftas  # noqa: E402
import score as scoring  # noqa: E402

THRESH = 0.35
GAP_MS = 60


def ticks_for(slug, script):
    if scoring.laptrack.is_lap(slug):
        problem = scoring.laptrack.check_prefix(slug, script)
        if problem:
            print("note:", problem)
        return scoring.laptrack.simulate(slug, script)[1]
    reply = ftas.call("simulate", {"scripts": [script],
                                   "replay_path": os.path.join(scoring.track_dir(slug), "map.Challenge.Gbx"),
                                   "include_samples": True, "sample_interval_ms": 10,
                                   "horizon_ms": 120000}, timeout=300)
    run = reply["results"][0]
    fields = run["sample_fields"].split(",")
    return [{k: float(v) for k, v in zip(fields, row)} for row in run["samples"]]


def map_loaded(slug):
    path = os.path.join(scoring.track_dir(slug), "map.Challenge.Gbx").replace("\\", "/")
    try:
        if (ftas.call("get_status", {}).get("scenario_path") or "").replace("\\", "/").lower() == path.lower():
            return True
        ftas.call("load_scenario", {"path": path})
        return True
    except ftas.ToolError:
        return False


def heading(r):
    return math.degrees(math.atan2(r["vx"], r["vz"]))


def find(ticks, t_from=0.0, t_to=1e9):
    events = []
    for a, b in zip(ticks, ticks[1:]):
        if not (t_from * 1000 <= b["t_ms"] <= t_to * 1000):
            continue
        dv = math.hypot(b["vx"] - a["vx"], b["vy"] - a["vy"] + 9.81 * 0.01, b["vz"] - a["vz"])
        if dv > THRESH or b.get("wheels_on_ground", 0) > 0:
            if events and b["t_ms"] - events[-1][-1]["t_ms"] <= GAP_MS:
                events[-1].append(b)
            else:
                events.append([b])
    by_t = {t["t_ms"]: t for t in ticks}
    out = []
    for rows in events:
        a, b = rows[0], rows[-1]
        before, after = by_t.get(a["t_ms"] - 10, a), by_t.get(b["t_ms"] + 10, b)
        n = len(rows)
        out.append({
            "t0": a["t_ms"] / 1000, "t1": b["t_ms"] / 1000, "ticks": n,
            "pos": [round(a["x"], 1), round(a["y"], 1), round(a["z"], 1)],
            "v_in": round(before["speed_kmh"]), "v_out": round(after["speed_kmh"]),
            "turn_deg": round((heading(after) - heading(before) + 180) % 360 - 180),
            "brake": round(sum(r.get("brake", 0) > 0 for r in rows) / n, 2),
            "steer": round(sum(abs(r.get("steer", 0)) for r in rows) / n / 65536, 2),
            "wheels": int(max(r.get("wheels_on_ground", 0) for r in rows)),
            "pitch": round(a["pitch"]), "roll": round(a["roll"]),
            "cps": [int(before.get("checkpoints", 0)), int(after.get("checkpoints", 0))],
        })
    return out


def add_surfaces(events):
    for e in events:
        x, y, z = e["pos"]
        try:
            hit = ftas.call("probe_surface", {"points": [[x, z]], "y_from": y + 4, "y_to": y - 6,
                                              "max_hits": 1})["points"][0]["hits"][0]
            e["surface"] = f"{hit.get('surface')} on {hit.get('block')} (slope {hit.get('slope_deg', 0):.0f} deg)"
        except (ftas.ToolError, IndexError, KeyError):
            e["surface"] = "side/edge (nothing within 4 m below)"


def option(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        value = float(sys.argv[i + 1])
        del sys.argv[i:i + 2]
        return value
    return default


if __name__ == "__main__":
    t_from, t_to = option("--from", 0.0), option("--to", 1e9)
    as_json = "--json" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    with open(args[1], encoding="utf-8-sig") as f:
        text = f.read()
    try:
        found = find(ticks_for(args[0], text), t_from, t_to)
        if map_loaded(args[0]):
            add_surfaces(found)
    except ftas.ToolError as error:
        raise SystemExit(f"ForeverTAS error: {error}")
    if as_json:
        print(json.dumps(found, indent=1))
    else:
        for e in found:
            span = f"{e['t0']:.2f}" + (f"-{e['t1']:.2f}" if e["t1"] > e["t0"] else "")
            cps = f" cps {e['cps'][0]}->{e['cps'][1]}" if e["cps"][0] != e["cps"][1] else ""
            print(f"{span:13s} {e['ticks']:4d} ticks at {tuple(e['pos'])}: {e['v_in']}->{e['v_out']} km/h, "
                  f"turn {e['turn_deg']:+d}, brake {e['brake']:.0%}, steer {e['steer']:.2f}, "
                  f"wheels {e['wheels']}, pitch {e['pitch']:+d}, roll {e['roll']:+d}{cps} | "
                  f"{e.get('surface', 'surface not probed (map not loaded)')}")
