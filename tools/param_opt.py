"""param_opt: search a few named parameters of hand edits (switch ticks, steer values, brake/blip times) by batched simulation.

Usage: py -3.10 -I tools/param_opt.py <spec.json> [--budget N] [--out DIR] [--top 8] [--submit-best]

Searches like the base runs, not like ForeverTAS's search: a handful of
parameters (when to switch, which steer, when the brake goes on or off, where
a blip goes) instead of perturbing hundreds of input events. Every candidate
is scored on the real simulator, 32 a batch (~0.1 s a run on the CPU).

spec.json:
  {"track": "e05-lap2",
   "base": "<lead id or script file>",
   "params": {"t_turn": {"time": [39.10, 39.30]},             (ticks, both ends included)
              "s1":     {"choice": [-10000, 0, 10000]},
              "v":      {"range": [-65536, 65536], "step": 8192}},
   "edits": [["steer_hold", 39.10, "{s1}"],       steering removed from 39.10 on, steer {s1} held
             ["steer_at", "{t_turn}", 65536],     one steering event at {t_turn}
             ["brake_off", 39.10],                no brake from 39.10 on
             ["brake", "{t_b}", "{t_b2}"],        brake on from t_b to t_b2 (exclusive)
             ["release_brake_at", "{t_r}"],       end the brake hold that is on at t_r
             ["blip", "{t_blip}"]],               accelerate off for one tick (lap.json blip window)
   "objective": "cp('endring2') - 0.0001 * at(39.60)['kmh']",
   "budget": 400}
Times are seconds; "{name}" is replaced by the parameter's value (a whole
string "{name}" keeps its type). Edits apply in order.
The objective is a Python expression to MINIMISE, with:
  cp(id)        time (s) at a checkpoint ("line"/"finish" for the line), 1e9 if not reached
  wp(id)        waypoint nearness: max(miss/radius, error/max error), +10 if under its min speed;
                <= 1 is GOOD; 1e9 if not crossed
  good(id)      True if the waypoint is crossed GOOD
  at(t)         the car at time t: dict x y z vx vy vz kmh yaw pitch roll wheels
  contact(t)    the first contact after t (same dict, plus t), or None
  dist(a, b)    distance between two 3-vectors; math, min, max, abs
Disqualified or rejected runs score 1e12. Without a full grid in the budget,
it samples half the budget at random, then improves the best ones one
parameter step at a time.
Output: the top runs (parameters, score, checkpoints), their scripts and
results.csv in --out (default agents/<session>/opt-<spec name>/); --submit-best
stores the best as a lead (note lists the parameters).
Written by the human's Claude session, 2026-11-26 (human: "a small optimiser
over a handful of parameters").
Changes:
"""
import argparse
import csv
import itertools
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "harness")]
import archive  # noqa: E402
import digital_gas  # noqa: E402
import edit_inputs  # noqa: E402
import lap  # noqa: E402

TICK = 10
BAD = 1e12


def values_of(spec):
    if "time" in spec:
        lo, hi = (round(float(x) * 100) for x in spec["time"])
        return [t / 100 for t in range(lo, hi + 1)]
    if "choice" in spec:
        return list(spec["choice"])
    if "range" in spec:
        lo, hi = spec["range"]
        step = spec.get("step", 1)
        out, v = [], lo
        while v <= hi:
            out.append(v)
            v += step
        return out
    raise SystemExit(f"parameter {spec}: give time, choice or range")


def fill(x, p):
    if isinstance(x, str):
        if x.startswith("{") and x.endswith("}") and x[1:-1] in p:
            return p[x[1:-1]]
        return x.format(**p)
    return x


def ms(x):
    return round(float(x) * 1000 / TICK) * TICK


def set_controls(text, change):
    lines = digital_gas.parse(None, text)
    applied = digital_gas.controls(lines, max(t for t, _, _ in lines) + 1)
    return digital_gas._rebuild(lines, change(list(applied)))


def apply(text, edits, p):
    for edit in edits:
        op, args = edit[0], [fill(x, p) for x in edit[1:]]
        if op == "steer_hold":
            text = edit_inputs.steer_zero(text, ms(args[0]), int(float(args[1])))
        elif op == "steer_at":
            lines = [l for l in text.splitlines() if l.strip()] + [f"{ms(args[0]) / 1000:.2f} steer {int(float(args[1]))}"]
            text = "\n".join(sorted(lines, key=lambda l: float(l.split()[0]))) + "\n"
        elif op == "brake_off":
            text = edit_inputs.brake_off(text, ms(args[0]))[0]
        elif op == "release_brake_at":
            text = edit_inputs.release_brake(text, ms(args[0]))[0]
        elif op == "brake":
            a, b = ms(args[0]) // TICK, ms(args[1]) // TICK

            def change(ap, a=a, b=b):
                ap += [ap[-1]] * max(0, b + 1 - len(ap))
                return [(g, True if a <= t < b else br) for t, (g, br) in enumerate(ap)]
            text = set_controls(text, change)
        elif op == "blip":
            k = ms(args[0]) // TICK

            def change(ap, k=k):
                ap += [ap[-1]] * max(0, k + 2 - len(ap))
                return [(False if t == k else g, br) for t, (g, br) in enumerate(ap)]
            text = set_controls(text, change)
        else:
            raise SystemExit(f"unknown edit {op!r} (steer_hold, steer_at, brake_off, release_brake_at, brake, blip)")
    return text


def evaluator(cfg, result, ticks):
    wps = {w["id"]: w for w in cfg.get("waypoints", [])}
    runs = {w["id"]: w["run"] for w in result.get("waypoints", [])}
    cps = {c["id"]: c["run"]["t_ms"] / 1000 for c in result.get("checkpoints", []) if c.get("run")}

    def state(t):
        d = {"x": t["x"], "y": t["y"], "z": t["z"], "vx": t["vx"], "vy": t["vy"], "vz": t["vz"],
             "kmh": 3.6 * math.sqrt(t["vx"] ** 2 + t["vy"] ** 2 + t["vz"] ** 2), "yaw": t["yaw"],
             "pitch": t["pitch"], "roll": t["roll"], "wheels": t.get("wheels_on_ground", 0), "t": t["t_ms"] / 1000}
        return d

    def at(t):
        return state(min(ticks, key=lambda k: abs(k["t_ms"] - t * 1000)))

    def contact(t):
        hit = next((k for k in ticks if k["t_ms"] > t * 1000
                    and (k.get("wheels_on_ground", 0) > 0 or k.get("lateral_contact", 0) > 0)), None)
        return state(hit) if hit else None

    def cp(cid):
        return cps.get("line" if cid == "finish" else cid, 1e9)

    def wp(wid):
        r, d = runs.get(wid), wps.get(wid)
        if not r or not d:
            return 1e9
        near = r["miss_m"] / d["radius_m"]
        if d.get("max_velocity_error"):
            near = max(near, r["velocity_error_ms"] / d["max_velocity_error"])
        if r.get("speed_kmh", 0) < d.get("min_speed_kmh", 0):
            near += 10
        return near

    def good(wid):
        return wp(wid) <= 1

    def dist(a, b):
        return math.dist(a, b)
    return {"cp": cp, "wp": wp, "good": good, "at": at, "contact": contact, "dist": dist,
            "math": math, "min": min, "max": max, "abs": abs}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec")
    ap.add_argument("--budget", type=int)
    ap.add_argument("--out")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--submit-best", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    track = spec.get("track", "e05-lap2")
    cfg = lap.load(track)
    base_ref = spec["base"]
    if os.path.exists(base_ref):
        parent = None
        with open(base_ref, encoding="utf-8-sig") as f:
            base = f.read()
    else:
        parent = archive.load_lead(base_ref)["lead_id"]
        with open(os.path.join(archive.lead_dir(parent), "script.txt"), encoding="utf-8-sig") as f:
            base = f.read()
    base, _ = digital_gas.keys_only(base)
    names = list(spec["params"])
    space = [values_of(spec["params"][n]) for n in names]
    budget = a.budget or spec.get("budget", 300)
    out = a.out or os.path.join(ROOT, "agents", archive.session(),
                                "opt-" + os.path.splitext(os.path.basename(a.spec))[0])
    os.makedirs(out, exist_ok=True)
    rng = random.Random(a.seed)
    seen = {}

    def run_batch(points):
        points = [pt for pt in dict.fromkeys(points) if pt not in seen]
        if not points:
            return
        texts = []
        for pt in points:
            try:
                texts.append(apply(base, spec["edits"], dict(zip(names, pt))))
            except Exception as e:  # (a bad combination, e.g. a brake that ends before it starts)
                texts.append(None)
                print(f"note: {dict(zip(names, pt))}: {str(e)[:80]}")
        ok = [i for i, t in enumerate(texts) if t]
        scored = lap.score_many(track, [texts[i] for i in ok])
        for i, (result, ticks) in zip(ok, scored):
            if result.get("rejected") or result.get("disqualified") or not ticks:
                seen[points[i]] = (BAD, texts[i], result)
                continue
            try:
                value = float(eval(spec["objective"], {"__builtins__": {}}, evaluator(cfg, result, ticks)))
            except Exception as e:
                print(f"note: objective failed for {dict(zip(names, points[i]))}: {str(e)[:80]}")
                value = BAD
            seen[points[i]] = (value, texts[i], result)
        for i, t in enumerate(texts):
            if t is None:
                seen[points[i]] = (BAD, None, {})

    total = math.prod(len(v) for v in space)
    if total <= budget:
        print(f"{total} combinations: trying them all")
        grid = list(itertools.product(*space))
        for i in range(0, len(grid), 64):
            run_batch(grid[i:i + 64])
    else:
        print(f"{total} combinations, budget {budget}: {budget // 2} at random, then local steps")
        while len(seen) < budget // 2:
            run_batch([tuple(rng.choice(v) for v in space) for _ in range(min(64, budget // 2 - len(seen)))])
        while len(seen) < budget:
            best = sorted(seen, key=lambda k: seen[k][0])[:4]
            moves = []
            for pt in best:
                for j, vals in enumerate(space):
                    k = vals.index(pt[j])
                    for d in (-3, -2, -1, 1, 2, 3):
                        if 0 <= k + d < len(vals):
                            moves.append(pt[:j] + (vals[k + d],) + pt[j + 1:])
            moves = [m for m in dict.fromkeys(moves) if m not in seen][:budget - len(seen)]
            if not moves:   # (the best ones' neighbours are all tried: sample afresh)
                before = len(seen)
                run_batch([tuple(rng.choice(v) for v in space) for _ in range(min(32, budget - len(seen)))])
                if len(seen) == before:
                    break
                continue
            run_batch(moves)
    ranked = sorted(seen.items(), key=lambda kv: kv[1][0])
    with open(os.path.join(out, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(names + ["objective", "checkpoints"])
        for pt, (value, _, result) in ranked:
            cps = " ".join(f"{c['id']}:{c['run']['t_ms'] / 1000:.2f}" for c in result.get("checkpoints", []) if c.get("run"))
            w.writerow(list(pt) + [value, cps])
    print(f"\n{len(seen)} runs. Best (lower is better):")
    for n, (pt, (value, text, result)) in enumerate(ranked[:a.top], 1):
        if value >= BAD:
            break
        cps = ", ".join(f"{c['id']} {c['run']['t_ms'] / 1000:.2f}" for c in result.get("checkpoints", [])
                        if c.get("run") and c["id"] in ("road", "endring1", "endring2", "line"))
        name = f"best{n}.txt"
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print(f"  {n}. {value:.4f}  " + ", ".join(f"{k}={v}" for k, v in zip(names, pt)) + f"  [{cps}]  {name}")
    print(f"scripts and results.csv in {os.path.relpath(out, ROOT)}")
    if a.submit_best and ranked and ranked[0][1][0] < BAD:
        pt = ranked[0][0]
        archive.submit(track, os.path.join(out, "best1.txt"), parent=parent,
                       note=f"param_opt {os.path.basename(a.spec)}: " + ", ".join(f"{k}={v}" for k, v in zip(names, pt))
                       + f"; objective {spec['objective']} = {ranked[0][1][0]:.4f}")


if __name__ == "__main__":
    main()
