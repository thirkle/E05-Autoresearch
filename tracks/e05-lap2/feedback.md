# Reviewer feedback: E05-Endurance, lap 2

Feedback from the human reviewing the runs. Workers and the judge read this
every session. Newest first; new entries go above "Rules in force", which the
human's Claude session folds them into when this file grows. The root
`feedback.md` is for the other tracks and does not apply here.

## 2026-11-26 (afternoon): 41.07 accepted, lap 2 done

- **41.07 is accepted** (`ab1e`/`88e8`; lap 2 in 13.38 s against the
  human's 14.49). The finish is marked converged and the lap-2 redo is
  finished: no more sessions on it. It is the blueprint for the remaining
  noseboosted laps (target: sub-13.5 s each).

## Rules in force (summary of the human's feedback, 10-26 Nov)

The dated entries are in `history/e05-lap2-feedback-2026-11-26.md`, word for
word. This list is what still holds; read the history only for the reasons.

**Legality (enforced by the harness):**
- Inputs up to the sculpture hit (28.77) equal e1's (`sculpture_prefix.txt`).
- Accelerate held at every tick from the deck-exit crossing on, except
  one-tick blips in the 0.25 s before the first contact after ring C (the CP
  border hit; `--blips`).
- Accelerate may be added by hand, never removed (searches change only
  steering and brake).

**Moving on:**
- An arrival within 0.10 s of its goal moves the focus on only when carried
  to the next checkpoint without losing the gain (no later than the human
  lap, or the best time so far there).
- Where `lap.json` has an interim carry target, only a GOOD crossing of its
  waypoint moves the focus on (road: `cpexit`, 6 m / 50 m/s, 924+ km/h).
  Gates: speed strict (within ~20 km/h of lap 3), direction loose.
- Don't get ahead of the focus: past the focus checkpoint, only a rough
  check that the next section is drivable (leads flagged `past_focus`).
- The human's anchors stay unless a faster descendant replaces them
  (enforced by `setfocus`). When an approach stalls, change the approach,
  not the section; the four-session rule is gone; stalls go to the human.

**How to work:**
- Braking and contacts (arch, walls, rings, sculpture) are the technique
  here; don't count them against a lead. Judge an arrival by what it leads
  to.
- Lap 3's line is the model: the straight ring-C exit into the road trigger,
  lap 3's U-turn exit heading ~-124 toward end ring 1; grass-landing exits
  and human lap 2's grass lines are not wanted.
- Searches run at most 2 minutes: iterate (look, change one thing, search
  again). The score of the saved result is printed after BEST.
- New families come from base runs at take-offs (steer -10000/0/+10000 held,
  brake as is or none): the runner's sweeps in `state/base-runs/`,
  `tools/base_sweep.py`, `tools/param_opt.py` for "which tick" questions.
  Physics and search lessons: `notes/e05-playbook.md`.
- Refer to leads by their 4-character id; give the full id when two share it
  (two `985c`s).

