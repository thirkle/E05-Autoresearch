# Shared tools

Optimisers, sweeps and analysis scripts that agents have built and proved,
kept here so that later sessions use them instead of writing their own again.
The tools are the agents' own work: promote yours when it has earned it.

## Index

| Tool | What it does | Promoted by | Proved on |
|---|---|---|---|
| `ftas_search.py` | Runs one ForeverTAS search from a base script and a saved `configure_search` JSON for N seconds, always stops it, and saves the best script. Options change the saved configuration (`--window`, `--at`, `--score`, `--cond`, `--amp`, `--set`, `--save`, `--show`); `--quiet` prints only the result; `call <tool> '<json>'` makes one ForeverTAS call | W1111-020815 (promoted by the human) `--blips` also searches 0.01 s accelerate releases in the 0.25 s before the first contact (the CP border hit) (e05-lap2, human 2026-11-23). | every e05-lap2 worker on 2026-11-11 (b2-b9, d1-d7, f1-f6, g1-g12; lead e05-lap2:1111050445-26835ffb73) |
| `state_dump.py` | Prints a script's state (pos, km/h, velocity, yaw/pitch/roll, CPs) every N ms over a time range; for checking hand-off states against the human telemetry | W1111-155850 | e05-lap2 h1-h26 (no lead); reproduces `agents/W1111-155850/st.py` on h14b |
| `nose_score.py` | Prints a scripted-target score `W*(1 - nose·target)` for the nose direction vector (polynomial sin/cos of `car.yaw`/`car.pitch`), plus an optional position term; avoids the yaw/pitch trade-off of separate Euler terms near pitch 80 | W1114-214518 | e05-lap2 a2, a3, a5, a7 (no lead; moved r3's ring-C nose from south to north) |
| `snap_climb.py` | Fallback when the ForeverTAS search engine is stuck: hill-climb with batch `simulate` from a snapshot at the window start (about 120 runs/s, 128 per batch). Mutates steer/gas/brake events in [lo,hi]. Mode `out` = ring-C outcome (dist to v (170,-16,219) + vy term - 0.2*kmh over 32.30-32.50, guard vz>40); mode `att` = pre-touch attitude/position toward the human's ring-C touch. Edit the constants for other spots | W1117-152329 | e05-lap2 a1-a4, o1 (lead e05-lap2:1117154644-750c1f93ed) |
| `accel_sweep.py` | Fills a run's coasting gaps (rel up → press up) in a time window, alone, in combinations, and held to the end; scores every variant in parallel (~0.5 s each, CPU only) and saves the best that still reach a target checkpoint. The way to add accelerate, which searches cannot | human (2026-11-18) | e1 6d46: 520 flight variants (none alone keeps the platform); deck 30.5-32.3: holding from 31.18 reaches ring C at 32.24 (e1 32.31) |
| `edit_inputs.py` | Hand edits searches cannot make: `--hold-accelerate-from <s|deckexit>` (accelerate held to the end; how to make a run legal under the e05 deck-exit rule) and `--steer0-from <s|deckexit|sculpture>` (steering removed, steer 0 to the end), `--steer-from <when> --steer <v>` (hold any steering value), `--release-brake-at <when>` (end the brake hold there), `--no-brake-from <when>` (brake removed from there); named points are measured on the run; prints the new score | human (2026-11-19) | 40 leads that released accelerate after ring C made legal (ea09 → e156, ring C 32.20 kept); ea09 steer-0 bases 470e (from deck exit) and 478d (from the sculpture hit) |
| `base_runs.py` | The 6 air-rotation base runs from a lead: steer -10000 / 0 / +10000 held from the ring-C exit, brake as is and released at 32.25, no brake after the exit (`--keep-brake` keeps it); prints road time and yaw/pitch/roll vs lap 3's CP-border attitude; `--submit` stores them as leads (the judge runs it for every new straight-exit anchor) | human (2026-11-22) | 12 base runs from 11b3/3085, all road 34.23-34.24; `fb89`/`985c` reach the road at yaw ±179 (lap 3: -172) |
| `base_sweep.py` | Base runs at a lead's take-offs: steer -10000 / 0 / +10000 held from each take-off, brake as is or none; by default the 3 longest flights from the fixed inputs to the focus checkpoint; writes the scripts and `state/base-runs/<lead>/index.md` (checkpoints after the take-off, first contact, BEATS THE ANCHOR); batched (~0.1 s a run). The runner runs it after each judge for every anchor without one | human (2026-11-26) | 1a2f: finds 32.25, 34.35, 36.90 (the human's hand-picked points); 18 runs in 3.5 s |
| `param_opt.py` | Few-parameter search over hand edits (steer_hold, steer_at, brake_off, brake, release_brake_at, blip) with "{name}" parameters (time / choice / range), a Python objective to minimise (cp, wp, good, at, contact), full grid if it fits the budget else random then local steps; batched simulation | human (2026-11-26) | 985c ramp: 63 runs in 12 s, reproduces r39.15 (ER2 39.76) |
| `lap_setup.py` | Drafts a lap's waypoints (a plane after each contact of a reference lap that is followed by a flight; speed strict, line loose) and interim carry targets from a script or telemetry CSV, prints a set-up checklist, `--check` scores a lead against the draft | human (2026-11-26) | human lap 3 -> 14 waypoints incl. ringCexit/cpexit-like ones; 88e8 checked against them |
| `audit_brakes.py` | Removes each brake interval in a time range, one at a time, and prints the boundary time/speed for each (finds brakes that do nothing) | W1109-174700 | bonus-a8 g5: 4 of 7 air brakes did nothing |

## Using a tool

- Check this index before writing a new optimiser or sweep. If a tool almost
  fits, extend it (below) rather than starting from scratch.
- Run tools from the repo root: `py -3.10 -I tools/<name>.py ...`. `-I` drops
  the script's folder from `sys.path`, so every tool adds `tools/` and
  `harness/` to `sys.path` itself before importing (see the header below).
- Write each run's output to your own `agents/<session>/` folder, never into
  `tools/`.

## Promoting a tool

Promote a script from your `agents/<session>/` folder when it has produced a
lead, or found something a later session will need (a measurement, a
boundary's hand-off state). Before you promote it:

1. **Make it general.** Track slug, input script and output path are
   arguments (or documented environment variables), with no hard-coded
   `agents/...` paths or one track's coordinates. Shared helpers go in
   `tools/common.py`.
2. **Give it a header docstring** with: what it does; usage (arguments and
   environment variables, with defaults); what its cost/score is; known limits
   and traps (for example "drops events before T0", "snaps events to the DT
   grid"); the session that wrote it; and the leads it produced.
3. **Check it reproduces**: run it once on a lead it produced, or on its
   seed, and confirm the seed's score comes back unchanged.
4. **Add a row to the index** above.

## Changing a tool

- A fix that keeps the arguments and behaviour (a bug fix, a new optional
  argument with a default that changes nothing) can be made in place. Add a
  line to the tool's docstring under "Changes": session, what, why.
- Anything that changes what existing usage does goes in a new file
  (`ev2.py`), with its own index row. Other sessions may be running the old one.
- Never edit a tool while one of your own searches is running it.

The judge reviews tools added or changed in each session. The librarian keeps
this index in step with the folder.

## Header template

```python
"""<name>: <one line>.

Usage: py -3.10 -I tools/<name>.py <slug> <seed.txt> <seconds> <out-prefix>
Env:   T0 (s, default 0) ...
Cost:  ...
Limits/traps: ...
Written by <session>; produced <lead ids>.
Changes:
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "harness")]
import ftas_client as ftas  # noqa: E402
```
