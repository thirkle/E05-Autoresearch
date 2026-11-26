"""snap_climb: batch-simulate hill-climb from a snapshot (for when the search engine is stuck).
Usage: snap_climb.py <base.txt> <out.txt> <seconds> <lo> <hi> [vyw]
Snapshot at lo-0.01; mutates events in [lo,hi] (new steer, steer value changes, time shifts,
deletions, gas/brake toggles). Score: min over 32.30-32.50 of |v-(170,-16,219)| + vyw*(vy+16)^2
- 0.2*kmh, with cps>=11, y<106, kmh>700. Lower is better. Based on W1117-144237/sim_climb.py."""
import os, sys, math, random, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "harness")]
from ftas_client import call
base_p, out_p, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
lo, hi = float(sys.argv[4]), float(sys.argv[5])
vyw = float(sys.argv[6]) if len(sys.argv) > 6 else 0.05
mode = sys.argv[7] if len(sys.argv) > 7 else "out"
def wrap(a): return (a + 180) % 360 - 180
def att_score(d):
    da = (wrap(d["yaw"] - 0) ** 2 + 9 * wrap(d["pitch"] + 74) ** 2 + wrap(d["roll"] - 144) ** 2) ** 0.5
    return 0.3 * da + 6 * math.dist((d["x"], d["y"], d["z"]), (461.5, 100.9, 526.0)) + 0.3 * abs(d["vy"] + 11) - 0.05 * d["speed_kmh"]
mp = os.path.join(ROOT, "tracks", "e05-lap2", "map.Challenge.Gbx")
def parse(t): return [l.strip() for l in t.splitlines() if l.strip()]
def key(l): return float(l.split()[0])
best = parse(open(base_p, encoding="utf-8").read())
snap_ms = int(round(lo * 100)) * 10 - 10
r = call("simulate", {"script": "\n".join(best) + "\n", "replay_path": mp, "horizon_ms": snap_ms + 10,
                      "snapshot_at_ms": snap_ms, "sample_interval_ms": 0})
sid = r["snapshot_id"]
def score_batch(scripts):
    r = call("simulate", {"scripts": ["\n".join(s) + "\n" for s in scripts], "replay_path": mp, "horizon_ms": 32510,
                          "from_snapshot": sid, "include_samples": True, "sample_interval_ms": 10,
                          "from_ms": 32300 if mode == "out" else 32160, "to_ms": 32500 if mode == "out" else 32260})
    res = []
    for x in (r.get("results") or [r]):
        if "sample_fields" not in x: res.append(1e9); continue
        f = x["sample_fields"].split(","); b = 1e9
        for smp in x["samples"]:
            d = dict(zip(f, smp))
            if mode == "att":
                if d["checkpoints"] >= 10 and d["vx"] > 180 and 455 <= d["x"] <= 463: b = min(b, att_score(d))
                continue
            if 32300 <= d["t_ms"] <= 32500 and d["checkpoints"] >= 11 and d["y"] < 106 and d["speed_kmh"] > 700 and d["vz"] > 40:
                b = min(b, math.dist((d["vx"], d["vy"], d["vz"]), (170, -16, 219)) + vyw * (d["vy"] + 16) ** 2
                        - 0.2 * d["speed_kmh"])
        res.append(b)
    return res
def mutate(s):
    s = list(s)
    idx = [i for i, l in enumerate(s) if lo <= key(l) <= hi]
    for _ in range(random.randint(1, 3)):
        k = random.random()
        if k < 0.35 or not idx:
            t = round(random.uniform(lo, hi), 2)
            s.append("%.2f steer %d" % (t, random.randint(-65536, 65536)))
        elif k < 0.6:
            i = random.choice(idx); p = s[i].split()
            if p[1] == "steer":
                p[2] = str(max(-65536, min(65536, int(p[2]) + random.randint(-20000, 20000))))
            s[i] = " ".join(p)
        elif k < 0.75:
            i = random.choice(idx); p = s[i].split()
            p[0] = "%.2f" % min(hi, max(lo, float(p[0]) + random.choice([-3, -2, -1, 1, 2, 3]) * 0.01))
            s[i] = " ".join(p)
        elif k < 0.85:
            i = random.choice(idx); s[i] = None
        else:
            t = round(random.uniform(lo, hi), 2)
            s.append("%.2f %s %s" % (t, random.choice(["press", "rel"]), random.choice(["down", "up"])))
        s = [l for l in s if l]; idx = [i for i, l in enumerate(s) if lo <= key(l) <= hi]
    return sorted(s, key=key)
bs = score_batch([best])[0]
print("base", round(bs, 3), "snap", snap_ms, flush=True); t0 = time.time(); n = 0
while time.time() - t0 < secs:
    cands = [mutate(best) for _ in range(128)]
    sc = score_batch(cands); n += len(cands)
    i = min(range(len(sc)), key=lambda j: sc[j])
    if sc[i] < bs - 1e-6:
        bs, best = sc[i], cands[i]
        open(out_p, "w", encoding="utf-8").write("\n".join(best) + "\n")
        print("%5.0fs %6d  %.3f" % (time.time() - t0, n, bs), flush=True)
print("done", n, "runs, best", round(bs, 3))




