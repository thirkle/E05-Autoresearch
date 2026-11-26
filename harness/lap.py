"""Scoring for lap tracks: a lap driven in the middle of a longer run.

A lap track has tracks/<slug>/lap.json:
  freeze_ms    the run's inputs up to and including this time are fixed
               (tracks/<slug>/prefix.txt); a script that differs is rejected
  checkpoints  the lap's checkpoints by map slot, with the human run's time
               there and the target time; the last one is the lap's line
  goal_line_ms the race time at the lap's line that the task asks for
  waypoints    optional hand-off states between checkpoints (see waypoint())

Scores are absolute race times at named checkpoints of that lap. Checkpoints
may be collected in any order; each is found by its slot, so collecting a
different checkpoint first does not count as the one being scored.
score.py and archive.py call this for tracks whose sections.json has
"kind": "lap". The result has the same shape as score.score()'s.
"""
import json
import os

import ftas_client as ftas

ROOT = ftas.ROOT
TICK_MS = 10
FIELDS = ("t_ms", "x", "y", "z", "speed_kmh", "vx", "vy", "vz", "yaw", "pitch", "roll",
          "steer", "gas", "brake", "wheels_on_ground", "sliding", "checkpoints", "lateral_contact")


def track_dir(slug):
    return os.path.join(ROOT, "tracks", slug)


def is_lap(slug):
    return os.path.exists(os.path.join(track_dir(slug), "lap.json"))


def load(slug):
    with open(os.path.join(track_dir(slug), "lap.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["_dir"] = track_dir(slug)   # (for files the config names)
    return cfg


def events(script):
    out = []
    for n, raw in enumerate(script.splitlines(), 1):
        line = raw.split("#")[0].strip()
        if not line:
            continue
        parts = line.split()
        try:
            out.append((round(float(parts[0]) * 100), " ".join(parts[1:])))
        except ValueError:
            raise SystemExit(f"line {n}: cannot read the time in {raw!r} (use seconds, e.g. 27.67)")
    return out


def held_state(evs, until_tick):
    """Input state after every tick up to until_tick: (up, down, left, right, steer, enter)."""
    state = {"up": 0, "down": 0, "left": 0, "right": 0, "steer": 0}
    by_tick = {}
    for t, cmd in evs:
        by_tick.setdefault(t, []).append(cmd)
    out = []
    for t in range(until_tick + 1):
        enter = 0
        for cmd in by_tick.get(t, []):
            c = cmd.split()
            if c[0] == "press" and c[1] == "enter":
                enter = 1
            elif c[0] in ("press", "rel") and c[1] in state:
                state[c[1]] = 1 if c[0] == "press" else 0
            elif c[0] == "steer":
                state["steer"] = int(float(c[1]))
            elif c[0] == "gas":
                state["up"] = 1 if float(c[1]) > 0 else 0
        out.append((state["up"], state["down"], state["left"], state["right"], state["steer"], enter))
    return out


def check_prefix(slug, script, cfg=None):
    """None if the script's inputs equal the frozen prefix up to freeze_ms, else
    a message naming the first time they differ."""
    cfg = cfg or load(slug)
    with open(os.path.join(track_dir(slug), cfg["prefix"]), encoding="utf-8") as f:
        want = held_state(events(f.read()), cfg["freeze_ms"] // TICK_MS)
    got = held_state(events(script), cfg["freeze_ms"] // TICK_MS)
    for tick, (a, b) in enumerate(zip(want, got)):
        if a != b:
            return (f"inputs differ from tracks/{slug}/{cfg['prefix']} at {tick / 100:.2f} s "
                    f"(frozen until {cfg['freeze_ms'] / 1000:.2f} s): "
                    f"prefix (up, down, left, right, steer, respawn) = {a}, script = {b}")
    return None


def simulate(slug, script, cfg=None):
    cfg = cfg or load(slug)
    reply = ftas.call("simulate", {"scripts": [script],
                                   "replay_path": os.path.join(track_dir(slug), "map.Challenge.Gbx"),
                                   "include_samples": True, "sample_interval_ms": TICK_MS,
                                   "horizon_ms": cfg.get("horizon_ms", 47000)}, timeout=300)
    run = reply["results"][0]
    if run.get("error"):
        raise ftas.ToolError(run["error"])
    fields = run["sample_fields"].split(",")
    ticks = [{k: float(v) for k, v in zip(fields, row) if k in FIELDS} for row in run["samples"]]
    return run, ticks


def state_at(ticks, t_ms):
    """The car's state on the tick a checkpoint was accepted."""
    best = None
    for tick in ticks:
        if tick["t_ms"] <= t_ms:
            best = tick
        else:
            break
    if not best:
        return {}
    return {"position": [round(best["x"], 2), round(best["y"], 2), round(best["z"], 2)],
            "velocity_ms": [round(best["vx"], 2), round(best["vy"], 2), round(best["vz"], 2)],
            "yaw_deg": round(best["yaw"], 1), "pitch_deg": round(best["pitch"], 1),
            "roll_deg": round(best["roll"], 1), "wheels_on_ground": int(best["wheels_on_ground"]),
            "brake": int(best["brake"])}


def waypoint(ticks, wp, after_ms, until_ms=None):
    """Where and when the run crosses a waypoint: a vertical plane through the
    human run's point, facing the human's horizontal direction of travel.
    The first forward crossing after after_ms (and before until_ms, if given)
    within capture_m of the point counts; its time is interpolated between
    ticks. The crossing is 'good' when it is within radius_m of the point and
    its velocity within max_velocity_error (m/s) of the human's, and, if the
    waypoint names a "contact" ({"near": [x, y, z], "within_m",
    "min_drop_kmh", "before_ms"}), the car hit something there first: a
    one-tick speed drop of at least min_drop_kmh within within_m of "near",
    in the before_ms before the crossing (the sculpture clip costs 50-65 km/h;
    free flight about 1). max_velocity_error may be null (any direction),
    and min_speed_kmh asks for a speed at the crossing."""
    px, py, pz = wp["point"]
    nx, nz = wp["normal"]
    norm = (nx * nx + nz * nz) ** 0.5
    nx, nz = nx / norm, nz / norm
    prev = None
    for tk in ticks:
        if tk["t_ms"] <= after_ms:
            continue
        if until_ms is not None and tk["t_ms"] > until_ms:
            break
        d = (tk["x"] - px) * nx + (tk["z"] - pz) * nz
        if prev is not None and prev[0] < 0 <= d:
            a = prev[1]
            f = -prev[0] / (d - prev[0])

            def lerp(k):
                return a[k] + (tk[k] - a[k]) * f

            x, y, z = lerp("x"), lerp("y"), lerp("z")
            side = (x - px) * nz - (z - pz) * nx
            up = y - py
            miss = (side * side + up * up) ** 0.5
            if miss <= wp.get("capture_m", 15):
                hv = wp["human_velocity"]
                v = (lerp("vx"), lerp("vy"), lerp("vz"))
                verr = sum((v[i] - hv[i]) ** 2 for i in range(3)) ** 0.5
                t = a["t_ms"] + (tk["t_ms"] - a["t_ms"]) * f
                contact, need = None, wp.get("contact")
                if need:
                    cx, cy, cz = need["near"]
                    for p0, p1 in zip(ticks, ticks[1:]):
                        if not (t - need.get("before_ms", 500) <= p1["t_ms"] <= t):
                            continue
                        drop = p0["speed_kmh"] - p1["speed_kmh"]
                        dist = ((p1["x"] - cx) ** 2 + (p1["y"] - cy) ** 2 + (p1["z"] - cz) ** 2) ** 0.5
                        if drop >= need["min_drop_kmh"] and dist <= need["within_m"] and (
                                contact is None or drop > contact["drop_kmh"]):
                            contact = {"t_ms": p1["t_ms"], "drop_kmh": round(drop, 1),
                                       "position": [round(p1["x"], 1), round(p1["y"], 1), round(p1["z"], 1)]}
                return {"t_ms": round(t, 1), "position": [round(x, 2), round(y, 2), round(z, 2)],
                        "miss_m": round(miss, 2), "side_m": round(side, 2), "up_m": round(up, 2),
                        "velocity_ms": [round(c, 1) for c in v], "velocity_error_ms": round(verr, 1),
                        "speed_kmh": round(lerp("speed_kmh"), 1),
                        "yaw_deg": round(a["yaw"], 1), "pitch_deg": round(a["pitch"], 1),
                        "roll_deg": round(a["roll"], 1),
                        "contact": contact if need else "not required",
                        "good": (miss <= wp["radius_m"]
                                 and (wp.get("max_velocity_error") is None or verr <= wp["max_velocity_error"])
                                 and lerp("speed_kmh") >= wp.get("min_speed_kmh", 0)
                                 and (not need or contact is not None))}
        prev = (d, tk)
    return None


def simulate_many(slug, scripts, cfg=None, chunk=32):
    """[(run, ticks)] for many scripts, simulated in batches of `chunk` (one
    ForeverTAS call each: 32 runs in ~2.6 s against ~0.4 s for one)."""
    cfg = cfg or load(slug)
    out = []
    for i in range(0, len(scripts), chunk):
        reply = ftas.call("simulate", {"scripts": scripts[i:i + chunk],
                                       "replay_path": os.path.join(track_dir(slug), "map.Challenge.Gbx"),
                                       "include_samples": True, "sample_interval_ms": TICK_MS,
                                       "horizon_ms": cfg.get("horizon_ms", 47000)}, timeout=600)
        for run in reply["results"]:
            if run.get("error"):
                out.append((run, []))
                continue
            fields = run["sample_fields"].split(",")
            out.append((run, [{k: float(v) for k, v in zip(fields, row) if k in FIELDS} for row in run["samples"]]))
    return out


def score_many(slug, scripts, sections=None, chunk=32):
    """[(result, ticks)] like score() for each script, simulated in batches.
    A script whose fixed inputs are wrong or that fails to simulate gets
    {"rejected": reason} as its result and no ticks."""
    cfg = load(slug)
    keep, out = [], [None] * len(scripts)
    for i, text in enumerate(scripts):
        problem = check_prefix(slug, text, cfg)
        if problem:
            out[i] = ({"rejected": problem}, [])
        else:
            keep.append(i)
    for i, (run, ticks) in zip(keep, simulate_many(slug, [scripts[i] for i in keep], cfg, chunk)):
        out[i] = (({"rejected": run["error"]}, []) if run.get("error")
                  else (score_run(slug, scripts[i], cfg, run, ticks, sections), ticks))
    return out


def score(slug, script, sections=None):
    cfg = load(slug)
    problem = check_prefix(slug, script, cfg)
    if problem:
        raise SystemExit("REJECTED: " + problem)
    run, ticks = simulate(slug, script, cfg)
    return score_run(slug, script, cfg, run, ticks, sections)


def score_run(slug, script, cfg, run, ticks, sections=None):
    """The score of an already simulated run (score() and score_many())."""
    lap_no = cfg["lap"]
    cps = cfg["checkpoints"]
    in_lap = [c for c in run.get("checkpoint_times", []) if c.get("lap") == lap_no]
    by_slot = {c["slot"]: c for c in in_lap if not c.get("finish")}
    line = next((c for c in in_lap if c.get("finish")), None)
    prev_line = next((c for c in run.get("checkpoint_times", [])
                      if c.get("finish") and c.get("lap") == lap_no - 1), None)
    order, entries = [], {}
    for cp in cps:
        hit = line if cp.get("finish") else by_slot.get(cp["slot"])
        entry = {"id": cp["id"], "name": cp["name"], "run": None,
                 "reference": {"t_ms": cp["human_ms"], "target_ms": cp["target_ms"]}}
        if hit:
            t = hit["race_time_ms"]
            entry["run"] = dict(state_at(ticks, hit.get("t_ms", t)), t_ms=t, race_time_ms=t,
                                speed_kmh=round(hit["speed_kmh"], 1))
            entry["time_delta_ms"] = t - cp["human_ms"]
            entry["vs_target_ms"] = t - cp["target_ms"]
        entries[cp["id"]] = entry
    for c in sorted(in_lap, key=lambda c: c["event_index"]):
        cid = next((cp["id"] for cp in cps if (cp.get("finish") and c.get("finish"))
                    or (not c.get("finish") and cp.get("slot") == c["slot"])), "?")
        order.append(cid)
    standard = [cp["id"] for cp in cps]
    focus_ids = [b["id"] for b in (sections or load_sections(slug))["boundaries"]]
    finished = bool(line)
    result = {
        "track": slug, "kind": "lap", "lap": lap_no,
        "finished": finished,
        "race_time_ms": line["race_time_ms"] if line else None,
        "precise_time_ms": float(line["race_time_ms"]) if line else None,
        "reference_time_ms": cfg["human_line_ms"],
        "reference_precise_ms": float(cfg["human_line_ms"]),
        "goal_line_ms": cfg["goal_line_ms"],
        "previous_line_ms": prev_line["race_time_ms"] if prev_line else None,
        "respawns": run.get("respawns"),
        "order": order,
        "route": "standard" if order == standard[:len(order)] else "variant: " + " > ".join(order),
        "checkpoints": [entries[cp["id"]] for cp in cps],
        "sections_version": (sections or load_sections(slug)).get("version", 0),
        "boundaries": [entries[i] for i in focus_ids if i in entries],
        "pedals": None,
    }
    if finished:
        result["delta_vs_reference_ms"] = result["race_time_ms"] - cfg["human_line_ms"]
        result["precise_delta_ms"] = float(result["delta_vs_reference_ms"])
        if prev_line:
            result["lap_time_ms"] = result["race_time_ms"] - prev_line["race_time_ms"]
    else:
        result["end_position"] = run.get("end_position")
        result["end_speed_kmh"] = run.get("end_speed_kmh")
        result["simulated_until_ms"] = run.get("simulated_until_ms")
    if run.get("respawns"):
        result["finished"] = False  # a respawn inside the lap is not a lap
    reached = [e["id"] for e in result["boundaries"] if e["run"]]
    result["furthest_boundary"] = reached[-1] if reached else None
    after = prev_line["race_time_ms"] if prev_line else cfg["freeze_ms"]
    result["waypoints"] = []
    for wp in cfg.get("waypoints", []):
        if wp.get("in_lap") == lap_no - 1:  # a hand-off at the end of the previous lap
            hit = waypoint(ticks, wp, cfg["freeze_ms"], prev_line["race_time_ms"] if prev_line else None)
        else:
            hit = waypoint(ticks, wp, after)
        entry = {"id": wp["id"], "name": wp["name"], "before": wp["before"], "run": hit,
                 "reference": {"t_ms": wp["human_ms"], "target_ms": wp["target_ms"]}}
        if hit:
            entry["time_delta_ms"] = round(hit["t_ms"] - wp["human_ms"], 1)
            entry["vs_target_ms"] = round(hit["t_ms"] - wp["target_ms"], 1)
            if prev_line and wp.get("in_lap") != lap_no - 1:
                hit["since_line_ms"] = round(hit["t_ms"] - prev_line["race_time_ms"], 1)
            need_cp = wp.get("after_checkpoint")
            if need_cp:
                cp_run = entries.get(need_cp, {}).get("run")
                if not cp_run or cp_run["t_ms"] > hit["t_ms"]:
                    hit["good"] = False
                    hit["missing"] = f"{need_cp} not collected before it"
        result["waypoints"].append(entry)
    result["accelerate_blips"] = blip_window(cfg, ticks)
    result["disqualified"] = disqualification(cfg, script, result)
    return result


def blip_window(cfg, ticks):
    """lap.json "accelerate_blips": {"contact_after_ms", "before_contact_ms",
    "max_ticks"}: brief accelerate releases (at most max_ticks ticks each) are
    allowed in the before_contact_ms before the run's first contact after
    contact_after_ms (wheels on the ground or a side contact: the CP border
    hit on the road line, ~34.20; contact_after_ms skips the ring-C touch).
    Returns {"from_ms", "until_ms", "max_ticks"} (until_ms: that contact tick,
    not itself allowed), or None without the setting or without a contact."""
    b = cfg.get("accelerate_blips")
    if not b:
        return None
    until = next((int(t["t_ms"]) for t in ticks if t["t_ms"] >= b["contact_after_ms"]
                  and (t.get("wheels_on_ground", 0) > 0 or t.get("lateral_contact", 0) > 0)), None)
    if until is None:
        return None
    return {"from_ms": max(b["contact_after_ms"], until - b["before_contact_ms"]), "until_ms": until,
            "max_ticks": b.get("max_ticks", 1)}


def allowed_blip_ticks(applied, window):
    """Ticks of `applied` ((gas, brake) per tick) whose accelerate release is
    an allowed blip: inside the window and part of a release no longer than
    max_ticks."""
    if not window:
        return set()
    lo = window["from_ms"] // TICK_MS
    hi = window["until_ms"] // TICK_MS if window["until_ms"] is not None else len(applied)
    out, tick = set(), lo
    while tick < min(hi, len(applied)):
        if applied[tick][0]:
            tick += 1
            continue
        end = tick
        while end < len(applied) and not applied[end][0]:
            end += 1
        if end - tick <= window["max_ticks"] and end <= hi:
            out.update(range(tick, end))
        tick = end
    return out


def accelerate_release_ms(cfg, script, result):
    """lap.json "hold_accelerate_after": <waypoint id>: the first tick (ms) at
    or after the run's crossing of that waypoint where accelerate is not
    applied (by the game's key/gas rule, harness/digital_gas.py), up to the
    end of the script; None if it is held throughout or the run never
    crosses the waypoint. Allowed blips ("accelerate_blips") don't count."""
    wid = cfg.get("hold_accelerate_after")
    if not wid:
        return None
    hit = next((w["run"] for w in result.get("waypoints", []) if w["id"] == wid and w.get("run")), None)
    if not hit:
        return None
    import digital_gas  # noqa: E402
    lines = digital_gas.parse(None, script)
    if not lines:
        return None
    last = max(t for t, _, _ in lines) + 1   # the state after the last line holds to the end
    applied = digital_gas.controls(lines, last)
    start = int(hit["t_ms"] // TICK_MS) + 1   # the first whole tick past the crossing
    allowed = allowed_blip_ticks(applied, result.get("accelerate_blips"))
    return next((tick * TICK_MS for tick in range(start, last + 1)
                 if not applied[tick][0] and tick not in allowed), None)


def fixed_inputs_differ_ms(cfg, script):
    """lap.json "fixed_until_ms" + "fixed_inputs" (a script in the track folder):
    the first tick (ms) at or before fixed_until_ms where the script's held
    inputs differ from that script's, or None."""
    until, path = cfg.get("fixed_until_ms"), cfg.get("fixed_inputs")
    if until is None or not path:
        return None
    slug_dir = cfg.get("_dir")
    with open(os.path.join(slug_dir, path), encoding="utf-8-sig") as f:
        want = held_state(events(f.read()), until // TICK_MS)
    got = held_state(events(script), until // TICK_MS)
    return next((tick * TICK_MS for tick, (a, b) in enumerate(zip(want, got)) if a != b), None)


def disqualification(cfg, script, result):
    """Why the run is disqualified (a string), or None."""
    t = fixed_inputs_differ_ms(cfg, script)
    if t is not None:
        return (f"inputs differ from {cfg['fixed_inputs']} at {t / 1000:.2f} s; they are fixed up to "
                f"{cfg['fixed_until_ms'] / 1000:.2f} s, the sculpture hit (work starts after it: human rule "
                f"2026-11-18)")
    t = accelerate_release_ms(cfg, script, result)
    if t is None:
        return None
    wid = cfg["hold_accelerate_after"]
    crossing = next(w["run"]["t_ms"] for w in result["waypoints"] if w["id"] == wid)
    b = result.get("accelerate_blips")
    blips = ""
    if b:
        until = "none" if b["until_ms"] is None else f"{b['until_ms'] / 1000:.2f}"
        blips = (f"; only releases of {b['max_ticks'] * TICK_MS} ms from {b['from_ms'] / 1000:.2f} "
                 f"until the first contact ({until}) are allowed")
    return (f"accelerate released at {t / 1000:.2f} s, after the {wid} crossing at {crossing / 1000:.3f} "
            f"(accelerate must be held from there on: human rule 2026-11-19{blips})")


def contact_text(r):
    if r.get("missing"):
        return f"{r['missing'].upper()}, "
    c = r.get("contact")
    if c is None:
        return "NO CONTACT, "
    if isinstance(c, dict):
        return f"contact {c['t_ms'] / 1000:.2f} (-{c['drop_kmh']:.0f} km/h), "
    return ""


def waypoint_line(w):
    ref = w["reference"]
    if not w["run"]:
        return (f"  ({w['id']})    not crossed nearby ({w['name']}: "
                f"human {fmt(ref['t_ms'])}, target {fmt(ref['target_ms'])})")
    r = w["run"]
    v = r["velocity_ms"]
    return (f"  ({w['id']})    {r['t_ms'] / 1000:.3f}  {w['time_delta_ms'] / 1000:+.3f} vs human "
            f"{fmt(ref['t_ms'])}, {w['vs_target_ms'] / 1000:+.3f} vs target {fmt(ref['target_ms'])}; "
            f"{'GOOD' if r['good'] else 'off'}: {contact_text(r)}miss {r['miss_m']} m (side {r['side_m']}, up {r['up_m']}), "
            f"v ({v[0]:.0f}, {v[1]:.0f}, {v[2]:.0f}) err {r['velocity_error_ms']} m/s, "
            f"{r['speed_kmh']:.0f} km/h, pitch {r['pitch_deg']}, roll {r['roll_deg']}"
            + (f"; lap-1 line +{r['since_line_ms'] / 1000:.3f}" if r.get("since_line_ms") is not None else ""))


def load_sections(slug):
    with open(os.path.join(track_dir(slug), "sections.json"), encoding="utf-8") as f:
        return json.load(f)


def fmt(ms):
    return f"{ms / 1000:.2f}"


def summary(result):
    lines = []
    if result.get("disqualified"):
        lines.append(f"DISQUALIFIED: {result['disqualified']}. Not a lead and not a result.")
    if result["finished"]:
        lap =f", lap {fmt(result['lap_time_ms'])}" if result.get("lap_time_ms") else ""
        goal = result["race_time_ms"] - result["goal_line_ms"]
        lines.append(f"{result['track']}: LAP {result['lap']} DONE, line at {fmt(result['race_time_ms'])}{lap} "
                     f"({result['delta_vs_reference_ms'] / 1000:+.2f} s vs the human lap; "
                     f"{goal / 1000:+.2f} s vs the goal {fmt(result['goal_line_ms'])})")
    else:
        lines.append(f"{result['track']}: lap {result['lap']} not completed (stopped at "
                     f"{result.get('simulated_until_ms')} ms, {result.get('end_speed_kmh')} km/h, "
                     f"at {result.get('end_position')})")
    if result.get("previous_line_ms") is not None:
        lines.append(f"  lap {result['lap'] - 1} line: {fmt(result['previous_line_ms'])}")
    lines.append(f"  route: {result['route']}")
    wps = {}
    for w in result.get("waypoints", []):
        wps.setdefault(w["before"], []).append(w)
    for e in result["checkpoints"]:
        for w in wps.get(e["id"], []):
            lines.append(waypoint_line(w))
        ref = e["reference"]
        if not e["run"]:
            lines.append(f"  {e['id']:9s} not collected (human {fmt(ref['t_ms'])}, target {fmt(ref['target_ms'])})")
            continue
        r = e["run"]
        lines.append(f"  {e['id']:9s} {fmt(r['t_ms'])}  {e['time_delta_ms'] / 1000:+.2f} vs human {fmt(ref['t_ms'])}, "
                     f"{e['vs_target_ms'] / 1000:+.2f} vs target {fmt(ref['target_ms'])}; "
                     f"{r['speed_kmh']:.0f} km/h at {tuple(r.get('position', []))}, "
                     f"pitch {r.get('pitch_deg')}, roll {r.get('roll_deg')}")
    return "\n".join(lines)
