"""accel_sweep: add accelerate to a run where it coasts, and score every variant.

Usage: py -3.10 -I tools/accel_sweep.py <script.txt> [--from 29.3] [--to 31.0] [--max 3]
                                        [--target road] [--out agents/<session>/sweep] [--keep 10]
                                        [--track e05-lap2] [--procs 6]
Searches cannot add accelerate (they change only steering and brake), so this is
how to try it. A coasting gap is a "rel up" followed by a "press up"; filling it
removes both lines, so accelerate stays held across it. The sweep scores:
  - every gap whose release lies in [from, to], filled alone;
  - every combination of up to --max of those gaps;
  - "hold from": every gap from one release onwards filled, up to --to;
  - "hold to end": accelerate held from each release in the window to the end.
Each variant is scored with harness/score.py (in process, ~0.5 s each, --procs at
once). Variants are ranked by the furthest checkpoint reached, then by its time;
the best --keep that still reach --target (default: the furthest checkpoint the
input reaches) are saved to --out with a name saying what was filled, ready to
search steering and brake from (tools/ftas_search.py) or to submit with --parent.
The input's own result is printed first for comparison. Analog gas lines are
rewritten as key presses first (harness/digital_gas.py), as archive.py does.
Cost: no ForeverTAS search, CPU only; a few minutes for ~500 variants.
Measured (human, 2026-11-18, on e1 6d46): no gap between 29.31 and 30.80 filled
alone keeps the platform (the car is in contact for most of that flight); 67 of
520 combinations do, at 30.89-30.94, and holding from 29.31 to the end lands at
30.89 but at 862 km/h (e1 969). Added accelerate usually needs steering and
brake searched again after it.
"""
import argparse
import itertools
import os
import re
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
import score as scoring  # noqa: E402
import digital_gas  # noqa: E402

UP = re.compile(r"^\s*(\d+(?:\.\d+)?)\s+(press|rel)\s+up\s*$")


def gaps_of(lines):
    ups = [(i, float(m.group(1)), m.group(2)) for i, l in enumerate(lines) if (m := UP.match(l))]
    gaps = [(t0, t1, i, j) for (i, t0, a), (j, t1, b) in zip(ups, ups[1:]) if a == "rel" and b == "press"]
    last = ups[-1] if ups else None
    if last and last[2] == "rel":  # coasting to the end of the script
        gaps.append((last[1], float("inf"), last[0], None))
    return gaps


def fill(lines, chosen):
    drop = {k for g in chosen for k in (g[2], g[3]) if k is not None}
    return [l for k, l in enumerate(lines) if k not in drop]


def hold_to_end(lines, t):
    return [l for l in lines if not ((m := UP.match(l)) and float(m.group(1)) >= t)] + [f"{t:.2f} press up"]


def result(args):
    track, name, text = args
    r = scoring.score(track, text)
    cps = [(c["id"], c["run"]["t_ms"], c["run"]["speed_kmh"]) for c in r["checkpoints"] if c.get("run")]
    return name, text, cps


def describe(cps):
    return "  ".join(f"{cid} {t / 1000:.2f} ({kmh:.0f})" for cid, t, kmh in cps) or "no checkpoint"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--from", dest="lo", type=float, default=0.0)
    ap.add_argument("--to", dest="hi", type=float, default=1e9)
    ap.add_argument("--max", type=int, default=3, help="largest combination of gaps")
    ap.add_argument("--target", help="checkpoint a kept variant must reach (default: the input's furthest)")
    ap.add_argument("--out", help="folder for kept variants (default: none saved)")
    ap.add_argument("--keep", type=int, default=10)
    ap.add_argument("--track", default=os.environ.get("AUTORESEARCH_TRACK") or "e05-lap2")
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()

    with open(a.script, encoding="utf-8") as f:
        text, _ = digital_gas.keys_only(f.read())
    lines = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    gaps = [g for g in gaps_of(lines) if a.lo <= g[0] <= a.hi]
    print(f"{len(gaps)} coasting gap(s) with the release in [{a.lo}, {a.hi}]: "
          + ", ".join(f"{g[0]:.2f}-{'end' if g[1] == float('inf') else f'{g[1]:.2f}'}" for g in gaps))
    if not gaps:
        return

    variants = {}
    for n in range(1, min(a.max, len(gaps)) + 1):
        for c in itertools.combinations(gaps, n):
            variants["fill " + "+".join(f"{g[0]:.2f}" for g in c)] = fill(lines, c)
    for k, g in enumerate(gaps):
        variants[f"fill all from {g[0]:.2f}"] = fill(lines, gaps[k:])
        variants[f"hold {g[0]:.2f}-end"] = hold_to_end(lines, g[0])
    jobs = [(a.track, "input", "\n".join(lines) + "\n")] + \
           [(a.track, name, "\n".join(v) + "\n") for name, v in variants.items()]
    print(f"scoring {len(jobs)} variants on {a.procs} processes...", flush=True)
    with Pool(a.procs) as pool:
        res = pool.map(result, jobs, chunksize=4)

    base = res[0]
    order = [cid for cid, _, _ in base[2]]
    target = a.target or (order[-1] if order else None)
    print(f"input: {describe(base[2])}")

    def rank(r):
        cps = r[2]
        return (-len(cps), cps[-1][1] if cps else 0)
    ranked = sorted(res[1:], key=rank)
    reach = [r for r in ranked if target and any(cid == target for cid, _, _ in r[2])]
    print(f"{len(reach)} of {len(ranked)} variants reach {target}. Best by furthest checkpoint, then time:")
    for name, _, cps in ranked[:max(a.keep, 15)]:
        print(f"  {name:32s} {describe(cps)}")
    if a.out and reach:
        os.makedirs(a.out, exist_ok=True)
        for name, t, cps in reach[:a.keep]:
            path = os.path.join(a.out, re.sub(r"[^\w.+-]+", "_", name) + ".txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# accel_sweep from {a.script}: {name}; {describe(cps)}\n" + t)
            print(f"saved {path}")


if __name__ == "__main__":
    main()
