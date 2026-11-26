"""state_dump: print a script's car state (position, speed, velocity, yaw/pitch/roll, checkpoints) over a time range.

Usage: py -3.10 -I tools/state_dump.py <slug> <script.txt> <from_ms> <to_ms> [step_ms=50]
Cost:  one batch `simulate` from 0:00 to <to_ms> with 10 ms samples (well under a second for a 27 s run).
Output: one line per sample: t_ms (x y z) km/h v(vx vy vz) ypr(yaw pitch roll in degrees) cp<checkpoints>.
Limits/traps: angles are the sampler's degrees. In scripted scores `car.yaw/pitch/roll` are radians, and
       `car.pitch` has the OPPOSITE sign to the pitch printed here (notes/tools.md). <step_ms> must be a
       multiple of 10. Map = tracks/<slug>/map.Challenge.Gbx.
Written by W1111-155850 (as agents/W1111-155850/st.py); used for every hand-off check of h1-h26 on e05-lap2
       (no lead).
Changes:
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "harness")]
from ftas_client import call  # noqa: E402


def main():
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    slug, script, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    step = int(sys.argv[5]) if len(sys.argv) > 5 else 50
    mp = os.path.join(ROOT, "tracks", slug, "map.Challenge.Gbx")
    with open(script, encoding="utf-8") as f:
        s = f.read()
    r = call("simulate", {"scripts": [s], "replay_path": mp, "horizon_ms": b + 10,
                          "include_samples": True, "sample_interval_ms": 10})
    x = (r.get("results") or [r])[0]
    fields = x["sample_fields"].split(",")
    for smp in x.get("samples", []):
        d = dict(zip(fields, smp))
        t = d["t_ms"]
        if a <= t <= b and t % step == 0:
            print("%5d (%6.1f %5.1f %6.1f) %4.0f v(%6.1f %6.1f %6.1f) ypr(%5.0f %4.0f %5.0f) cp%d" % (
                t, d["x"], d["y"], d["z"], d["speed_kmh"], d["vx"], d["vy"], d["vz"],
                d["yaw"], d["pitch"], d["roll"], d["checkpoints"]))


if __name__ == "__main__":
    main()
