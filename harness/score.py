"""Scores an input script on a track: finish time and the car's state at each
section boundary, next to the reference TAS's state at the same boundary.

    py -3.10 -I harness/score.py <track-slug> <script.txt> [--json]

Agents may run this freely; it is the same scoring the runner uses.
Boundaries come from tracks/<slug>/sections.json (see program.md). A
boundary is a plane: the car crosses it when it passes `point` moving
along `normal`, within `radius` metres of the point.

At each boundary the summary also gives a speed-adjusted time when the run is
slower than the reference there: the time delta plus the estimated cost of
that speed deficit over the next second of the reference's run (the
boundary's `lookahead_ms`, default 1000). Being faster earns no credit.
"""
import csv
import json
import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftas_client as ftas  # noqa: E402
import lap as laptrack  # noqa: E402

ROOT = ftas.ROOT
PRIVATE = os.path.join(os.path.dirname(ROOT), "Autoresearch_private")
TICK_MS = 10
NUMERIC = ("t_ms", "x", "y", "z", "speed_kmh", "vx", "vy", "vz", "fwd_speed",
           "side_speed", "yaw", "pitch", "roll", "wheels_on_ground", "sliding",
           "lateral_contact", "respawns", "gas", "brake")


def track_dir(slug):
    path = os.path.join(ROOT, "tracks", slug)
    if not os.path.isdir(path):
        raise SystemExit(f"unknown track '{slug}'")
    return path


def load_sections(slug):
    path = os.path.join(track_dir(slug), "sections.json")
    if not os.path.exists(path):
        return {"version": 0, "boundaries": []}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_ticks(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: float(row[k]) for k in NUMERIC if k in row} for row in csv.DictReader(f)]


def _unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return [c / n for c in v]


def crossing(ticks, boundary):
    """First crossing of a boundary plane, interpolated between ticks."""
    p = boundary["point"]
    n = _unit(boundary["normal"])
    radius = boundary.get("radius", 32.0)
    up = [0.0, 1.0, 0.0]
    # Horizontal 'right' axis of the plane, for a signed lateral offset.
    right = _unit([n[1] * up[2] - n[2] * up[1], n[2] * up[0] - n[0] * up[2],
                   n[0] * up[1] - n[1] * up[0]]) if abs(n[1]) < 0.99 else [1.0, 0.0, 0.0]
    side = lambda r: sum((r[a] - p[i]) * n[i] for i, a in enumerate("xyz"))  # noqa: E731
    for a, b in zip(ticks, ticks[1:]):
        da, db = side(a), side(b)
        if not (da < 0.0 <= db):
            continue
        f = da / (da - db)
        s = {k: a[k] + (b[k] - a[k]) * f for k in a}
        offset = [s["x"] - p[0], s["y"] - p[1], s["z"] - p[2]]
        if math.sqrt(sum(c * c for c in offset)) > radius:
            continue
        v = [s["vx"], s["vy"], s["vz"]]
        speed_along = sum(v[i] * n[i] for i in range(3))
        horiz = math.hypot(v[0], v[2]) or 1e-9
        heading_err = math.degrees(math.acos(max(-1.0, min(1.0,
                       (v[0] * n[0] + v[2] * n[2]) / (horiz * (math.hypot(n[0], n[2]) or 1e-9))))))
        return {
            "t_ms": round(s["t_ms"], 2),
            "race_time_ms": round(s["t_ms"] + TICK_MS, 2),
            "speed_kmh": round(s["speed_kmh"], 2),
            "speed_along_normal_kmh": round(speed_along * 3.6, 2),
            "lateral_m": round(sum(offset[i] * right[i] for i in range(3)), 3),
            "height_m": round(offset[1], 3),
            "velocity_heading_vs_normal_deg": round(heading_err, 2),
            "car_yaw_deg": round(s["yaw"], 2),
            "pitch_deg": round(s["pitch"], 2),
            "roll_deg": round(s["roll"], 2),
            "position": [round(s["x"], 3), round(s["y"], 3), round(s["z"], 3)],
            "velocity_ms": [round(s["vx"], 3), round(s["vy"], 3), round(s["vz"], 3)],
            "side_speed": round(s["side_speed"], 3),
            "wheels_on_ground": int(round(b["wheels_on_ground"])),
            "sliding": bool(round(b["sliding"])),
            "lateral_contact": bool(round(b["lateral_contact"])),
            "respawns": int(b["respawns"]),
        }
    return None


_REFERENCE_TICKS = {}
DEFAULT_LOOKAHEAD_MS = 1000


def reference_ticks(slug):
    if slug not in _REFERENCE_TICKS:
        _REFERENCE_TICKS[slug] = read_ticks(os.path.join(PRIVATE, slug, "reference_ticks.csv"))
    return _REFERENCE_TICKS[slug]


def reference_crossings(slug, boundaries):
    ticks = reference_ticks(slug)
    return {b["id"]: crossing(ticks, b) for b in boundaries}


def speed_cost_ms(slug, boundary, ref_t_ms, speed_delta_kmh):
    """Estimated time a speed deficit at a boundary costs afterwards.

    The deficit is assumed to persist for the boundary's `lookahead_ms`
    (default 1000 ms) of the reference's run after the boundary; each moment
    of that costs dt * deficit / the reference's speed then. Being faster than
    the reference earns nothing: whether extra speed helps depends on what
    comes next (a hot exit can lose it all in the next corner)."""
    deficit = max(0.0, -speed_delta_kmh)
    if deficit <= 0.0:
        return 0.0
    horizon = boundary.get("lookahead_ms", DEFAULT_LOOKAHEAD_MS)
    ticks = reference_ticks(slug)
    cost = 0.0
    for a, b in zip(ticks, ticks[1:]):
        if a["t_ms"] < ref_t_ms or a["t_ms"] >= ref_t_ms + horizon:
            continue
        cost += (b["t_ms"] - a["t_ms"]) * deficit / max(a["speed_kmh"], 1.0)
    return round(cost, 2)


def pedal_use(ticks, end_ms):
    """Intervals (s) where the brake is pressed, and where the gas is released
    without braking, between the start and end_ms."""
    def intervals(active):
        out, start = [], None
        for tick in ticks:
            t = tick["t_ms"]
            if t < 0 or t > end_ms:
                continue
            if active(tick) and start is None:
                start = t
            elif not active(tick) and start is not None:
                if t - start > 0:  # ignore the first tick before the gas is pressed
                    out.append([round(start / 1000, 2), round(t / 1000, 2)])
                start = None
        if start is not None:
            out.append([round(start / 1000, 2), round(end_ms / 1000, 2)])
        return out
    brakes = intervals(lambda k: k.get("brake", 0) > 0)
    lifts = intervals(lambda k: k.get("gas", 1) <= 0 and k.get("brake", 0) <= 0)
    return {"brakes": brakes, "brake_s": round(sum(b - a for a, b in brakes), 2),
            "gas_releases": lifts, "gas_release_s": round(sum(b - a for a, b in lifts), 2)}


def _batch_run(script_text, map_path):
    """Simulates one script through the batch call (every 10 ms tick)."""
    reply = ftas.call("simulate", {"scripts": [script_text], "replay_path": map_path,
                                   "include_samples": True, "sample_interval_ms": TICK_MS,
                                   "horizon_ms": 120000}, timeout=300)
    run = reply["results"][0]
    fields = run["sample_fields"].split(",")
    ticks = []
    for row in run["samples"]:
        tick = {k: float(v) for k, v in zip(fields, row) if k in NUMERIC}
        tick.setdefault("respawns", float(run.get("respawns") or 0))
        ticks.append(tick)
    return run, ticks


def score(slug, script_text, sections=None):
    """Simulates a script and scores it at the track's boundaries (or at the
    boundaries in `sections`, e.g. a proposal being previewed)."""
    if laptrack.is_lap(slug):  # a lap inside a longer run: scored at named checkpoints
        return laptrack.score(slug, script_text, sections)
    tdir = track_dir(slug)
    with open(os.path.join(tdir, "reference.json"), encoding="utf-8") as f:
        ref = json.load(f)["reference"]
    sections = sections or load_sections(slug)
    boundaries = sections["boundaries"]

    map_path = os.path.join(tdir, "map.Challenge.Gbx")
    try:
        ftas.call("load_scenario", {"path": map_path})
    except ftas.ToolError as error:
        if "running search" not in str(error):
            raise
        # A search is running (ours or another session's): score through a
        # batch simulate, which takes the map per call and leaves the search
        # and the loaded scenario alone. Same ticks, same result.
        run, ticks = _batch_run(script_text, map_path)
    else:
        fd, csv_path = tempfile.mkstemp(suffix=".csv", prefix=f"score-{slug}-")
        os.close(fd)
        try:
            run = ftas.call("simulate", {"script": script_text, "sample_interval_ms": 0,
                                         "csv_path": csv_path, "horizon_ms": 120000}, timeout=300)
            ticks = read_ticks(csv_path)
        finally:
            os.remove(csv_path)

    finish = [c for c in run.get("checkpoint_times", []) if c.get("finish")]
    result = {
        "track": slug,
        "finished": bool(run.get("finished")),
        "race_time_ms": finish[-1]["race_time_ms"] if finish else None,
        "precise_time_ms": run.get("finish_time_precise_ms"),
        "reference_time_ms": ref["time_ms"],
        "reference_precise_ms": ref["precise_time_ms"],
        "respawns": run.get("respawns"),
        "checkpoints": [{"number": c["number"], "finish": c["finish"],
                         "race_time_ms": c["race_time_ms"], "speed_kmh": c["speed_kmh"]}
                        for c in run.get("checkpoint_times", [])],
        "sections_version": sections.get("version", 0),
        "boundaries": [],
    }
    if result["finished"]:
        result["delta_vs_reference_ms"] = result["race_time_ms"] - ref["time_ms"]
        result["precise_delta_ms"] = round(result["precise_time_ms"] - ref["precise_time_ms"], 3)
    else:
        result["end_position"] = run.get("end_position")
        result["end_speed_kmh"] = run.get("end_speed_kmh")
        result["simulated_until_ms"] = run.get("simulated_until_ms")
    refs = reference_crossings(slug, boundaries) if boundaries else {}
    for b in boundaries:
        mine = crossing(ticks, b)
        theirs = refs.get(b["id"])
        entry = {"id": b["id"], "run": mine, "reference": theirs}
        if mine and theirs:
            entry["time_delta_ms"] = round(mine["t_ms"] - theirs["t_ms"], 2)
            entry["speed_delta_kmh"] = round(mine["speed_kmh"] - theirs["speed_kmh"], 2)
            entry["speed_cost_ms"] = speed_cost_ms(slug, b, theirs["t_ms"], entry["speed_delta_kmh"])
            entry["adjusted_delta_ms"] = round(entry["time_delta_ms"] + entry["speed_cost_ms"], 2)
        result["boundaries"].append(entry)
    end_ms = result["race_time_ms"] if result["finished"] else (ticks[-1]["t_ms"] if ticks else 0)
    result["pedals"] = pedal_use(ticks, end_ms)
    # Each section's own gain or loss vs the reference (section k ends at boundary k).
    previous = 0.0
    for e in result["boundaries"]:
        if "time_delta_ms" not in e:
            break
        e["section_delta_ms"] = round(e["time_delta_ms"] - previous, 2)
        previous = e["time_delta_ms"]
    reached = [e["id"] for e in result["boundaries"] if e["run"]]
    result["furthest_boundary"] = reached[-1] if reached else None
    return result


def summary(result):
    if result.get("kind") == "lap":
        return laptrack.summary(result)
    lines = [f"{result['track']}: " + (
        f"FINISHED {result['race_time_ms']} ms (precise {result['precise_time_ms']:.3f}), "
        f"{result['delta_vs_reference_ms']:+d} ms vs reference {result['reference_time_ms']}"
        if result["finished"] else
        f"did not finish (stopped at {result.get('simulated_until_ms')} ms, "
        f"{result.get('end_speed_kmh')} km/h)")]
    pedals = result.get("pedals")
    if pedals:
        def fmt(spans):
            return ", ".join(f"{a:.2f}-{b:.2f}" for a, b in spans) or "none"
        lines.append(f"  brakes: {len(pedals['brakes'])} ({pedals['brake_s']} s): {fmt(pedals['brakes'])}")
        lines.append(f"  gas released: {len(pedals['gas_releases'])} ({pedals['gas_release_s']} s): "
                     f"{fmt(pedals['gas_releases'])}")
    for e in result["boundaries"]:
        if not e["run"]:
            lines.append(f"  {e['id']}: not crossed")
            continue
        r, ref = e["run"], e["reference"]
        split = (f"; section {e['section_delta_ms']:+.2f}" if "section_delta_ms" in e else "")
        if e.get("speed_cost_ms"):
            split += f"; speed-adjusted {e['adjusted_delta_ms']:+.2f}"
        lines.append(f"  {e['id']}: t={r['t_ms']} ({e.get('time_delta_ms', 0):+.2f} ms{split}), "
                     f"{r['speed_kmh']} km/h ({e.get('speed_delta_kmh', 0):+.2f}), "
                     f"lat {r['lateral_m']} m (ref {ref['lateral_m'] if ref else '?'}), "
                     f"heading {r['velocity_heading_vs_normal_deg']} deg, "
                     f"wheels {r['wheels_on_ground']}")
    return "\n".join(lines)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    with open(args[1], encoding="utf-8-sig") as f:
        try:
            res = score(args[0], f.read())
        except ftas.ToolError as error:
            raise SystemExit(f"ForeverTAS error: {error}")
    print(json.dumps(res, indent=1) if "--json" in sys.argv else summary(res))
