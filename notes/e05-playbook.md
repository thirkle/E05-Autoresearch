# E05 playbook: what the lap-2 redo taught

The lap-2 redo (10-26 Nov 2026, 328 worker sessions) went from the human's
14.49 s lap to 13.38 s (line 41.07, `ab1e`/`88e8`). Read this before working on
any later lap. Each point names where it was found; details are in
`tracks/e05-lap2/notes.md`, `feedback.md` and the leads' notes.

## Physics

- **Air steering acts by sign only.** Steer -1500 and -6000 give the same run;
  so do -6000 and -10000 (W1122-131540; param_opt 2026-11-26). Search air
  steering as left / none / right and *when* it changes, not its size.
- **One brake press in the air sets the roll; a steering segment sets the
  pitch.** On `fb89` one press at 33.00-33.19 took roll at 34.20 from 70 to
  48 (release time irrelevant); a left-steer segment from 32.36 lasting
  0.5-0.8 s took pitch to +1..-12. Together: full attitude control in a long
  flight (W1122-131540). A brake held through a flight can also do nothing:
  test each air brake by deleting it.
- **Air inputs don't change height** (< 0.1 m). Height at a target comes from
  the take-off: the exit vy of the last contact (~1.8 m per m/s of vy at the
  road-CP border, W1122-155036). To change height, change the contact.
- **Each contact family fixes its exit vy.** A different exit needs a
  different touch, not a refit of the same one (ring C, 20-22 Nov: the
  straight exit came from a new touch at lap 3's spot, 3085/11b3).
- **A brake release just before a take-off changes the rotation a lot**
  (the 32.25 release after ring C; the human's base runs 2026-11-22).
- **Gas releases in the air cost speed** (~90 km/h over 0.3 s of coasting).
  Short blips (one tick) cost little and add variance before a contact; they
  are allowed only where the lap's rules say (`accelerate_blips`).
- **Some contacts are chaotic.** At the road-CP border, matching lap 3's
  arrival within 2 m/s and 10 deg of roll still gave 27-88 km/h exits, and
  lap 3's in-contact inputs grafted on collapsed it. Search such contacts
  with the approach and the contact windows open together, scored after the
  contact, or pick a different contact. Single-window refits plateau.
- **Lap 3's spike off the CP block is a wheel contact**: one wheel sliding with
  the brake held, then a two-wheel tick that lifts the car (vy +35)
  (W1123-154513). Rim spikes set their heading by the rim edge instead.
- **Noseboosts need the nose to arrive first**: a nose-first grass landing at
  pitch <= -85 gives 853 -> 1000 (d43d, 36.15); the blue-wall boost needs
  pitch about -71, roll +37 (88e8) and is a narrow island; a slide that meets a
  slope nose-up (+20..+60) gets no boost where lap 3 arrived nose-down (-41)
  and rolled (the 985c ramp family, 25 Nov).
- **The grass landing can redirect a line; speed lost is not recovered.**
  Hence the gates: speed strict, direction loose (human, 23-24 Nov).

## Search

- **"Rigid" usually means "nothing nearby".** Several CPU verdicts were
  overturned on the T4s (e.g. a2f0 "rigid at 970" -> 986-991 km/h exits,
  W1122-155036). Re-test a rigid verdict with more compute or a new base.
- **Base runs find new families; searches refine them.** The big gains came
  from hand-made base runs at take-offs: steering held -10000 / 0 / +10000,
  brake as is or none (ring C 22 Nov -> `e417` -> `4e1a`; 36.90 on 25 Nov ->
  `d96d` -> `ab1e` 41.07). `tools/base_sweep.py` makes them; the runner runs
  it for every new anchor (`state/base-runs/<lead>/index.md`).
- **Few-parameter questions go to `tools/param_opt.py`**: switch ticks, steer
  signs, brake and blip times, scored on the real simulator in batches
  (~0.1 s a run). It answers "which tick?" in a minute.
- **Score in stages**: first a state at a waypoint (position + velocity, then
  attitude), then the earliest time. Earliest-time scores on a bad state game
  the score.
- **Exact physics for anything kept**: approximate searches drift (d3ec).

## Process

- **Set the lap up before the first worker** (`tools/lap_setup.py`): rules
  (fixed inputs, accelerate rule, blip window), checkpoint targets, a
  waypoint after each contact of the reference lap, interim carry targets.
  On lap 2 these came 9 days in and the gates were loosened four times.
- **Gates: speed within ~20 km/h of the reference, line within ~6 m / 50 m/s.**
- **Don't get ahead of the focus**; keep the human's anchors; only GOOD
  waypoint crossings move the focus (enforced in the harness since 26 Nov).
- **Rules that matter go in code.** Rules written only in briefs drifted
  (anchor swaps, carries from near-misses); rules the harness checks held.
