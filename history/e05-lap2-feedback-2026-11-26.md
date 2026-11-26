# Reviewer feedback: E05-Endurance, lap 2

Feedback from the human reviewing the runs. Workers and the judge read this
every session. Newest first. The root `feedback.md` is for the other tracks
and does not apply here.

## 2026-11-26 (afternoon): 41.07 accepted, lap 2 done

- **41.07 is accepted** (`ab1e`/`88e8`; lap 2 in 13.38 s against the
  human's 14.49). The finish is marked converged and the lap-2 redo is
  finished: no more sessions on it. It is the blueprint for the remaining
  noseboosted laps (target: sub-13.5 s each).

## 2026-11-26: work earlier in the lap, around 36.90 and the blue wall

- The 36.90 base runs paid off: `d96d` (steer +10000, no brake from 36.90)
  led to `ab1e`/`88e8`, line 41.07 (from 41.14). **Keep working earlier in
  the lap: the 36.90 grass exit, the flight past end ring 1, the blue-wall
  landing and noseboost, and the corner kick after it.** The slope and
  end-ring-2 clip from 39.25 on are exhausted on 88e8's line.
- More base runs like the 36.90 ones (fixed steering and brake variants
  from a point where the car leaves the ground) are a good way to find new
  landings; workers and the judge may make them with
  `tools/edit_inputs.py --steer-from T --steer V` and `--no-brake-from T`.

## 2026-11-25 (night): base runs from 36.90 for the platform landing

- **Answer to the finish stall: keep going** (not done; no upstream
  rebuild or hand edit for now). The best base is **`1a2f` from ~36.90,
  where it leaves the grass for end ring 1** (airborne 36.90-38.78 at
  ~999 km/h; lands on the blue wall at 38.78 (28,26,219), 841 km/h, then
  noseboost). Lap 3 touches the road at (61,47,342) at 38.15 on our clock,
  passes end ring 1 at 38.33, and lands on the blue wall at (27,27,221) at
  38.71 (811 -> 1000).
- **6 base runs** like the ring-C ones (`agents/human-1125/base-1a2f/`,
  stored as leads): steer -10000 / 0 / +10000 held from 36.90, brake as is
  or none from 36.90:
  - -10000, brake (`88b8`): ER1 38.40, overshoots the wall, lands 39.61 at
    (-78,11,24);
  - -10000, no brake (`1a74`): misses ER1; lands low at (55,11,299);
  - 0 / +10000, brake (`9e18` / `079c`): ER1 38.48, land on the road at
    38.48 (~52,38,303), 546-559 km/h;
  - **0 / +10000, no brake (`5a2a` / `d96d`): ER1 38.40, land on the blue
    wall at 38.85 (32,26,198), 865-867 km/h** (21 m further along than
    1a2f, 25 km/h faster).
- Search from these (steering and brake after 36.90) for the platform
  landing that sets up the best blue-wall boost, corner and end-ring-2
  clip, toward a line before 41.14.

## 2026-11-25: 985c is the base for the end of the lap; slide up the ramp

- **I really like `985c`** (`e05-lap2:1125021056-985cdefcbe`, W1125-014825:
  ER2 39.74, clean climbing pass; not the 22 Nov base run with the same
  short id). The idea: **delay its bugslide by ~0.10-0.15 s so the car
  slides up the ramp like lap 3** (slope touches at 39.39 and 39.54 on our
  clock, z 86-88, heading east, ~980 km/h, ER2 39.74), instead of going
  direct.
- **Base runs** (`agents/human-1125/base-985c/`, stored as leads): `985c`
  with steer -6000 held from 39.10 (brake kept, held from 39.10), then
  steer 65536 from 39.10 ... 39.29 (one run per tick); `fadc` is -6000 only.
  - turn at 39.10-39.14 (`2dda`, `260c`, `43ee`, `3157`, `4ced`): same
    path as 985c, just miss ER2;
  - 39.15 (`b750`): ER2 39.76;
  - **39.16-39.19 (`99ca`, `162d`, `248a`, `e2b7`): slide on the ramp
    ~39.49-39.67 heading east at z 96-98** (lap 3 z 86), 770-870 km/h at
    39.60, no ER2 yet;
  - 39.20-39.21 (`a5b7`, `4a3a`): ER2 39.84 at 708 km/h for 39.21;
  - **39.24 (`3ad6`): one long slide 39.31-39.68 at lap 3's height and z
    ((143,40,81) at 39.50)** but drifting south (vz -102);
  - 39.22-39.29 otherwise: 20-40 m south.
- Search from these (steering and brake after 39.10, and the turn time)
  toward lap 3's ramp line and an earlier ER2, then the line.

## 2026-11-24 (evening): earlier grass landings welcome; don't get ahead of the focus

- **`d43d` is a good direction**: its U-turn exit reaches the grass earlier
  (lands 36.15, 0.23 s before `2d71`, nose-first noseboost 853 -> 1000,
  0.15 s ahead at 37.60). To allow exits like it, **`cpexit` GOOD is now
  within 6 m and 50 m/s of lap 3** (was 43), still at 924+ km/h. `d43d`
  passes (0.65 m, err 45.9, 929 km/h) and is an anchor, with `2d71` (end
  ring 1 38.63) and `71fe`.
- What `d43d` lacks is the lift into end ring 1: it passes south of the
  tube. Work on that, and on reaching the grass earlier still while
  keeping `cpexit` GOOD.
- **Don't get ahead of the focus.** While the focus is end ring 1, work
  only on reaching end ring 1 sooner: no end-ring-2 clips or line times
  (beyond a rough check that the next section is drivable). The finished
  `e400` (line 42.24) is good to have, but end ring 1 is still 0.30 s off
  its 38.33 target.

## 2026-11-24: cpexit error limit 43; the focus moves to end ring 1 from 71fe

- **`cpexit` GOOD is now within 6 m and 43 m/s of lap 3 (was 40), at
  924+ km/h** (proposal W1124-010801, accepted in its "err 43" form). The
  speed limit is unchanged.
- **`71fe` passes** (road 34.20; `cpexit` 34.501, 1.76 m, err 42.4, 932
  km/h), so the road's interim carry is met: **the focus is end ring 1,
  anchored on `71fe`**. Target 38.33, human 39.52.
- Carry it along lap 3's line: the straight flight at ~-124 to the grass
  noseboost at 35.75 on our clock ((491,11,747), 876 -> 1000 km/h), then
  lap 3's touches at 36.29 and 37.08-37.61, to end ring 1 at 38.33.
  `71fe` leaves at heading ~-115.5 with vy +14, so bring it onto that line
  by the first grass touch (the landing can redirect).
- Work only from a `cpexit` GOOD exit (`71fe` or better). `a70f`'s 38.82
  (from the non-GOOD `624b`, on human lap 2's grass slide with a hop) is
  still the best legal end-ring-1 time, so a carry counts as a gain once
  it beats 38.82; its line is not wanted.

## 2026-11-23 (night): accelerate blips for variance into the border

- **Brief 0.01 s accelerate releases are now allowed in the 0.25 s before
  the run's first contact after ring C** (the CP border hit, ~34.17-34.20,
  so from ~33.92-33.95): each
  one tick, accelerate held on either side (`lap.json` `accelerate_blips`).
  They add variance to the flight into the border; the speed they cost
  should come back with the boost on landing. Longer releases, or any
  outside the window, still disqualify the run.
- **Search them with `--blips`** (`tools/ftas_search.py <base> <config>
  <s> <out> ... --blips`). The tool finds the base's first contact,
  re-presses accelerate on every tick of the 0.25 s before it, and adds one
  modifier that toggles those presses (steering/brake modifiers unchanged).
  After BEST it lists the releases and says if one isn't allowed (two
  neighbouring toggles make a 2-tick release). Each run is checked against
  its own contact, which blips can move by a tick or two. Tested on `4e1a`:
  30 s, two blips (33.99, 34.06), contact 34.17, road 34.19, legal.
- Use it alongside the usual steering/brake searches on the U-turn approach
  (e.g. from `7ece`, `680d`, `4e1a`), scored on `cpexit` or lap 3's
  pre-hit state.
- **No carries past the road without `cpexit` GOOD** (W1123-204309 carried
  `624b` to end ring 1 anyway; don't). The stall check no longer counts a
  later checkpoint unless its run crossed `cpexit` GOOD.

## 2026-11-23 (evening): cpexit GOOD loosened in trajectory, not in speed

- **`cpexit` GOOD is now within 6 m and 40 m/s of lap 3 (was 3 m / 20
  m/s), at 924+ km/h (was 900+).** The trajectory may be a little off
  (about 9 deg of heading), because the grass landing can redirect it. **The
  speed must be within 20 km/h of lap 3's 944 km/h** at the plane.
- So the near-misses split two ways, and neither passes yet:
  - fast but off-line: `cd1c` 967 km/h, 6.7 m, err 114; `3c3e` 928, 8.0 m,
    err 106; `fcaf` 926, 8.5 m, err 100;
  - on-line but slow: `957e` 920 km/h, 1.5 m, err 70; `624b` 914; `680d`
    905; `d3ec` 871 (err 38).
- Speed is the hard part: bring an on-line exit up to 924+, or turn a fast
  one onto the line, without trading one for the other. Stall count
  restarted (human answer to the 14:32 stall; (b) GPU waits for Kaggle's
  Saturday reset, (c) no hand edit for now).

## 2026-11-23: cpexit GOOD before moving on

- **Good to hear we're getting close** (`e64f` 7.9 m off at 904 km/h;
  `6292`'s spike heading -126.6 vs lap 3's -124.5), **but `cpexit` must be
  GOOD before moving onwards.** No end-ring-1 carry or carry test until
  then: the answer to J1123-091023's question about carrying `e64f` is no.
  Keep working the first Rubber hit and the spike until a run crosses
  `cpexit` within 3 m and 20 m/s at 900+ km/h (loosened that evening: see
  above).
- ForeverTAS ran out of memory overnight (WinError 1455). The runner now
  restarts the windows before a worker when free commit memory is below
  8 GB (`harness/ftas_memory.py`), so workers needn't work around it.

## 2026-11-22 (late): the U-turn takes lap 3's exit, straight toward end ring 1

- **`4e1a` (road 34.19 = target) is great.** Next is the U-turn on the CP
  border, and it **must take lap 3's exit trajectory, as directly toward
  end ring 1 as possible**. That keeps it optimal. Any U-turn that comes
  out slower or in another direction (the slow SW block U-turn, `ea32`'s
  grass drive, human lap 2's -102 deg exit) is not the goal.
- **Lap 3's U-turn** (telemetry, our clock = lap 3 - 14.51):
  - meets the Rubber border at 48.65 (34.14): (778.8,29.7,932.0), v
    (161,-61,207), yaw/pitch/roll -172/-5/66, 968 km/h;
  - U-turns on it 48.67-48.85 and leaves at 48.85 (34.34): (779.7,27.9,945.9),
    v (-226,6,-155), **986 km/h, heading -124 deg**;
  - then one straight flight at -124 deg, no contact for 1.4 s, to its grass
    noseboost at 50.26 (491,11,747) (876 -> 1000) and on to end ring 1.
- **New waypoint `cpexit`** (lap.json) on that line at lap 3's 49.00:
  (747.1,28.2,923.0), v (-216,2,-148), 944 km/h, target **34.49**. GOOD =
  within 3 m and 20 m/s at 900+ km/h, after the road CP. Every score now
  shows it (capture 40 m: `ea32` crosses 13.6 m off at 529 km/h, v
  (-92,3,-114); `4e1a`/`5043`/`11b3` go east and don't cross).
- **Interim carry for the road** (lap.json `interim_carry.road`): a legal
  road CP by 34.29 whose run crosses `cpexit` GOOD by 34.59 moves the focus
  on to end ring 1. The stall check counts a new best GOOD crossing, or a
  nearer near-miss, as a gain.
- **Score the U-turn on the exit, not only "westward":** position and
  velocity at the `cpexit` plane (or lap 3's 48.85 state at 34.34), with the
  road CP collected as a condition.

## 2026-11-22 (evening): e417 is really good; base runs have no brake after the exit

- **`e417` is really good** (W1122-155036): lap 3's border attitude
  (-169/-3/80 vs -172/-5/66) at 960 km/h, onto the Rubber border, only
  0.9 m high.
- **Base runs from new leads have every brake input after the ring-C exit
  removed** (`tools/base_runs.py` does this now). The search can then add
  the first air brake back at any time, rather than being pinned to the
  lead's single air-brake press. Search the air brake (and steering) from
  these bases.
- `e417`'s base runs (no brake from 32.35; its brake is already released
  at 32.25, and a release at 32.24 misses the exit, so 3): attitude
  yaw/pitch/roll at 34.15, all 960 km/h, none reaching the road CP without
  the brake:
  `c8ce` steer -10000: -45/-38/-75; `e929` steer 0: -99/-59/-66;
  `9007` steer +10000: 37/42/-117.

## 2026-11-22: the straight-exit leads are the anchors; air steering does change the rotation

- **`11b3` (road 34.23) and `3085` (34.24) are very good and are the main
  anchors.** The road CP comes first: no going back to `3b53`'s grass line
  (34.68) because it has an end-ring-1 time. The judge keeps the human's
  anchors (judge.md, step 6).
- **The next job is the rotation into the CP border**, toward lap 3's
  backwards attitude there (48.66: yaw -172, pitch -5, roll +65, 968 km/h).
- **Steering after the ring-C exit has a big effect on the air rotation**,
  and so does the brake release at 32.25 (the earlier conclusion that air
  inputs can't change the attitude was wrong). The 12 base runs
  (`tools/base_runs.py`: steer -10000 / 0 / +10000 held from 32.35, with
  the brake as it is or released at 32.25) all reach the road at
  34.23-34.24, and their road attitudes (yaw/pitch/roll) are:

  | from | -10000 | 0 | +10000 | -10000, rel 32.25 | 0, rel 32.25 | +10000, rel 32.25 |
  |---|---|---|---|---|---|---|
  | `11b3` | 154/-16/6 `a3f0` | 75/-19/15 `dfc3` | -49/-7/-52 `4049` | -111/-21/20 `c372` | **179/11/14 `fb89`** | 2/10/-120 `f06f` |
  | `3085` | 156/-18/9 `2aff` | 78/-18/13 `26de` | -47/-4/-50 `3b23` | -111/-21/21 `4c90` | **-179/13/17 `985c`** | 3/12/-121 `1d2d` |

  `fb89`/`985c` are within ~10 deg of lap 3's yaw; pitch and roll still
  differ (roll 14-17 vs 65). Start from these: steering values between
  the base runs, steering changes during the flight, the brake-release
  time, and searches on the window after the ring-C exit.
- **Every new straight-exit anchor gets these 6 base runs** (the judge
  makes them with `tools/base_runs.py <lead> --submit`).

## 2026-11-21 (late): short searches, more iterations

- **A search runs at most 2 minutes.** `tools/ftas_search.py` caps
  `<seconds>` at `runner.json` `max_search_seconds` (120) and says so;
  pairs too. Earlier advice to run 240 s, 400 s or 600 s searches no longer
  applies.
- **Iterate rather than search longer:** after each search, look at what it
  found (`state_dump`, `score.py`), then change one thing (the window, the
  score or its weights, the condition box, the base) and search again. A
  line is "rigid" only after several different short searches, not one long
  one.

## 2026-11-21 (evening): the road CP first, by a straight ring-C exit into the trigger only

- **Only one exit is wanted: straight from ring C into the road CP's
  trigger, like lap 3.** Do not aim for exits that land on the grass (lap
  1's grass-slide kick is dropped, as are grass touches under the gate).
- **Don't get ahead of the road CP.** `3b53` (road 34.68 → end ring 1
  39.33) is a fine carry, but the road CP is still 0.49 s behind lap 3's
  pace (target 34.19), and its grass route is capped near 34.6.
  - No work past the road CP beyond a rough check that the next section is
    drivable: no end-ring-1 or end-ring-2 polishing while the focus is the
    road.
  - The stall check counts an end-ring-1 gain only from a road arrival
    within 0.10 s of 34.19.
- **Anchors (human):** the three nearest straight flights through x 784 at
  ~960 km/h, each missing the trigger (y 25-31.8, z 931-958) a different
  way:
  1. `2ff6` (main): in the trigger's z (945.8) but 7.6 m high (y 39.4),
     at 34.150.
  2. `8e2f`: the trigger's height (y 26.7) but 12 m north (z 969.9), at
     34.224.
  3. `c50b`: 9 m south (z 922.1) and 5 m high (y 36.8), at 34.146.
  
  `3b53`, `fa27` and `280c` are not anchors (grass lines).
- **The target exit:**
  - v ≈ (167,-18,219), heading 37-38° (`atan2(vx,vz)`), as lap 3's
    (170,-15,219).
  - It crosses x 784 inside the trigger in the air at ~34.1, still at
    ~960 km/h.
  - Then lap 3's U-turn on the block's south border at (782,29,936)
    (48.67-49.16 in lap 3, out SW v (-226,6,-155)), so aim low and to that
    side of the trigger.
- **The way in is a new ring-C touch.** Every exit family so far keeps its
  exit vy whatever the score or window (-11 / -22 / -30). Change the touch
  itself: the spot on the frame, the nose angle, the arrival attitude.
  - Score the predicted x-784 crossing (closed box on y and z) with
    `kmh>900`.
  - Use a window from 28.78; the touch sets the exit.
  - Use **short searches (2 minutes at most, enforced) and iterate**: read the
    result, change the window, score or base, and search again. Exact physics
    through the touch.

## 2026-11-21: aim the ring-C exit straight at the road CP; try lap 1's grass-slide kick

(Later the same day: only line (1) is wanted; line (2), the grass kick, is dropped. See the evening entry above.)

- **(1) A ring-C exit aimed straight into the road CP.**
  - The straight line from ring C's touch (463.5,102,525) to the CP
    trigger (x 784, y 25-31.8, z 931-958; centre (784,28,944)) heads 37.4°
    (`atan2(vx,vz)`); lap 3's exit (170,-15,219) heads 37.8°.
  - **`2ff6`** stays within 1 m of that line in plan view the whole way,
    but it is **about 10 m too high**: it crosses x 784 at y ≈40 and lands
    ≈70 m past the CP. Its exit vy is -11, lap 3's -15; about -16 would
    bring it down into the trigger (in the air at ~34.15-34.2).
  - The others leave the line: `8e2f` 15 m to one side and `fa27` 7 m to
    the same side by the gate; `280c` (heading 40°) 25 m to the other side.
  - Score the predicted crossing of x 784 (y 25-31.8, z 931-958) with
    `kmh>900`, window from 28.78 (the touch sets the exit), and keep the
    heading at 37-38°.
  - After the CP, lap 3 U-turns on the block's south border at
    (782,29,936) (48.67-49.16, out SW v (-226,6,-155)): aim the crossing
    low and to that side of the trigger.
- **(2) Lap 1's grass-slide kick into the CP, taken westbound** (frozen lap
  1, `sculpture_prefix.txt`, `tools/state_dump.py ... 20200 20800 40`):
  1. North on the grass at (872,10,853-874), v (-11,-1,265), 940-955 km/h,
     gas and brake held.
  2. At 20.30 a grass nose boost turns it **north-west**, 1000 km/h,
     v (-192,-2,200).
  3. 20.32-20.56: it slides NW on the grass from (869,884) to (823,930),
     the nose rising from pitch -21 to +48, steer mostly hard right
     (+50k..+65k).
  4. At 20.58, ≈(818,11,931), **a one-tick kick to v (-264,+85,12)** sends
     it west and up into the CP block's east face.
  5. Road CP at 20.72 at (781,23,932), 881 km/h, **heading west**. That is
     already toward end ring 1 (48,48,304), so there is no U-turn to make.
  - From ring C this needs a landing on the grass south-east of the block
    (around (872,10,850); straight line from ring C ≈51°, more east than
    our 37-40° exits), then the turn north/north-west on the grass.
  - `280c` already reaches (811,15,939) at 34.2 at 970 km/h, at the kick
    spot, but moving NE rather than NW.

## 2026-11-20 (evening): ring C at 32.24 is enough for the interim target; GPUs back

- **The interim target is relaxed: ring C at 32.24 or earlier** (was 32.23),
  with `ringCexit` GOOD by 32.45 as before. A boost touch at lap 3's spot
  costs the tick that would make 32.23, and lap 3's own touch ends about
  32.25 on our clock, so 32.24 is still ahead of lap 3.
- **`e240` (`e05-lap2:1120155516-e240dcc71a`) is the line to finish:** ring
  C 32.24 with the boost touch at lap 3's spot, `ringCexit` 32.343 at
  1.99 m with a velocity error of 20.4 m/s (GOOD needs 20): 1.02 of the
  GOOD limit. Its exit is v (185,-11,206); lap 3's is (170,-15,219), so it
  needs about 4° more to the north.
- The stall check now counts a nearer `ringCexit` near-miss as a gain
  (nearness = the larger of miss/3 m and velocity error/20 m/s; GOOD is
  1.00 or less).
- **Kaggle GPUs are back from tonight** (the weekly quota resets at
  00:00 UTC). With 20-65M attempts per session instead of 2-5M on the CPU,
  re-try what CPU searches called rigid on `e240`, longer.

## 2026-11-20: the stall answered: `ringCexit` is the interim carry target

- Ring C's own goal (32.23) is met (32.20 in `e156`, `a6ed`, `8195`), but 10
  sessions overnight got no legal run to the road CP. **From now on, while
  the focus is ring C, the carry that moves it on is `ringCexit`:** a legal
  ring C at 32.23 or earlier whose run crosses `ringCexit` **GOOD** (within
  3 m and 20 m/s of lap 3's exit (483.5,100.3,551.0) v (170,-15,219), at
  900+ km/h) **by 32.45**. The focus then moves to the road, where the work
  is the rest of the carry.
- It is set in `lap.json` `interim_carry`; `archive.py frontier e05-lap2`
  lists the `ringCexit` crossings, and a new best GOOD crossing counts as a
  gain for the stall check.
- Nobody crosses it GOOD yet. The nearest: `f3fc` (32.338, 2.1 m but 33 m/s
  off: it exits at 45°, lap 3 at 52°), `9c89`, `877a`, `58c3`, `21dc`
  (4-5.6 m off, 36-40 m/s). So the work is lap 3's ring-C touch: nose-down
  (pitch ~57) on the south slope at ~997 km/h, out at 52°.
- The rules stand: inputs fixed up to 28.77, accelerate held from the deck
  exit on.

## 2026-11-19 (later): ea09 is back; free hand edits after the sculpture hit

- **Leads that released accelerate only after ring C are legal again** in a
  new form. Each was resubmitted with accelerate held from its own deck exit
  to the end (session `human-1119`, `--parent` = the original). The run is
  the same through ring C, so the ring times are unchanged. There are 40,
  noted "made legal".
  - Best: **ea09 → `e05-lap2:1119193101-e1564c4fd1` and 1b79 →
    `...1119193102-a822e214e6`, ring C 32.20 at 958 km/h**.
  - (d8b9 → `2113` and 949d → `7eea`, 32.23, were disqualified later the same day: their inputs differ from e1 before the sculpture hit.)
  - The originals stay disqualified.
- **New anchors:**
  1. `e156` (ea09 made legal, main).
  2. **`e05-lap2:1119193136-470ef444e1`**: e156 with **steer 0 and
     accelerate held from the deck exit (31.25) to the end**. It still makes
     rings 31.96/32.08/32.20 at 958 km/h, as a clean pass with no steering
     after the deck. Use it as a plain base for the rings and ring C's exit.
  3. a2 `58c3`: ring C 32.24 with a touch.
- **Ring C at 32.20 meets the goal.** What is open now: a ring-C arrival
  that can be carried on to the road (legally, by 35.00), and an earlier
  platform landing and deck exit.
- **You are free to edit the inputs by hand from just after the sculpture
  hit (28.78) on, to produce new platform landings:** steering and brake
  any way you like, not only by search. Accelerate may still only be added
  before the deck exit, and must be held after it.
  - A neutral start: **`e05-lap2:1119193136-478dbcd173`** is e156 with
    **steer 0 from 28.78 to the end** (gas and brake kept). The flight
    from the sculpture is nearly ballistic, so it follows almost the same
    path. It lands on the deck around 30.8 while tumbling and has no
    platform CP: it is a start for new landings, not a result.
  - **Optimised-release lead `e05-lap2:1119193907-24d025cc00`** (the
    human's edit of e156): accelerate released for 28.80-28.85
    (`28.80 rel up`, `28.86 press up`), then held from 28.86 to the end.
    Every later release is removed, and the other inputs are e156's.
    - As it stands, the flight changes. The landing becomes a **nose boost
      at 30.79: 827 → 995 km/h, v (213, 1, 176), heading north-east**.
      The car then stops dead near (118, 91, 522) by 31.0 (198 km/h): the
      platform CP's gate, with no CP.
    - Search steering and brake from 28.78 on to take that boost through
      the gate and east along the deck (accelerate stays as it is).
    - It has no `--parent` on purpose: its 28.80 release is the human's
      edit, not a worker removing accelerate.
    - Steer-0 variant: **`e05-lap2:1119194036-a872c8ecdf`**, the same with steer 0 from 28.78
      (gas and brake unchanged). **It has no nose boost.** It lands about
      30.8 at 780 km/h heading north-west and hits the deck's north border
      by 31.2. So 24d0's boost comes from e156's air steering together
      with the release. Use it as a neutral base for a landing search from
      28.78.
  - **Accelerate: add only (confirmed by the human 2026-11-19).** Workers may
    add accelerate before the deck exit, never remove it. The release at
    28.80-28.85 in the lead above is the human's.
  - `tools/edit_inputs.py` makes these edits:
    - `--steer0-from <s|deckexit|sculpture>`
    - `--hold-accelerate-from <s|deckexit>`

## 2026-11-19 (evening): back to the platform and deck exit; ring C at low 32.2x, accelerate held

- **The focus is now ring C (ring 3), not the road.** `sections.json` has a
  `ringC` boundary (version 2), and the focus is `ringC`: the platform
  landing, the deck exit and the rings. **Goal: ring C at low 32.2x (32.23 or
  earlier).** (Later the same day: 32.20 legal in e156, see above.)
- **No releases of accelerate after the deck exit.** From the moment the run
  crosses the `deckexit` waypoint (x 210) to the end of the script,
  accelerate is applied at every tick. Brake and steering are free.
  A run that releases it there is **disqualified**:
  - `score.py` prints `DISQUALIFIED`, `archive.py submit` stores it only as
    an attempt (not a lead), and the frontier, lead values and anchors leave
    it out (`tracks/e05-lap2/lap.json` `hold_accelerate_after`).
  - On 2026-11-19 this took out 139 of the 157 leads that leave the deck,
    including e1 `6d46`, every road arrival (34.49 family) and the road
    anchors `adf7`, `1ebb` and `12bf`.
  - The road work of 2026-11-18/19 is not a result. What it found about the
    road-CP block, the border slide and the grass is still worth reading
    in `notes.md`.
- **Anchors** (legal; replaced later the same day, see above):
  - a2 `58c3` (main): ring C 32.24 with a touch, out at about 996 km/h.
  - 488c: the human base, e1 with accelerate pressed from 30.92 and held;
    a clean ring-C pass at 32.24, 872 km/h.
  - d1cf: deck exit GOOD at 2.5 m, rings A 31.99 and B 32.23, no ring C.
- **Building on a disqualified lead:** hold accelerate from its deck exit
  on first (`tools/edit_inputs.py --hold-accelerate-from deckexit`), then search
  steering and brake again. Searches never change accelerate
  (`tools/ftas_search.py`), so a search from a legal base stays legal.
- **Moving on to the road:** a legal ring C at 32.23 or earlier, carried
  legally to the road CP no later than the human lap 2 (35.00). No legal
  run has reached the road yet.
- The 2026-11-18 rules below still hold: the work is after the sculpture
  hit (28.77), and accelerate may be added but never taken away.

## 2026-11-18 (evening): stay after the sculpture hit, on the 34.49 family

- **The base is the 34.49 family:** e1 `6d46`, f63c `f63c` (same road time,
  835 km/h) and 77d4 `77d4`. Their arch U-turn, launch and sculpture clip
  (28.87, contact 28.77) are on target, and the platform at 30.89 meets its
  goal. Keep everything before the sculpture hit as it is in e1.
- **The work is from the sculpture hit on:** the platform landing, the deck
  exit (e1 crosses `deckexit` at 31.26, on time but 3.38 m off; see the
  2026-11-16 note below for the lap-3 way off the deck) and ring C to the
  road. e1 reaches the road at 34.49, 0.30 s behind lap-3 pace. Nearly all
  of that is ring C to the road (2.18 s, lap 3 1.94 s; ring C itself is only
  0.06 late).
- **No rotation to earlier families while the focus is road.** The lap-1
  ending, the arch U-turn and the launch are not to be reworked. When an
  approach stalls, change the approach after the sculpture hit (a different
  landing, deck line, ring line or score), not the section.
- **Try extra accelerate during the flight and on the deck.** Searches cannot
  add accelerate, so edit the `up` presses by hand, then search steering and
  brake from that version. Measured today from e1 (one gap filled at a
  time): every added press between 29.31 and 30.80 alone misses the
  platform, because the car is in contact for most of the flight and
  accelerate changes the path. Holding accelerate from 29.31 to the end
  (lead `cd2c`) still reaches the platform at 30.89, but at 862 km/h, pitch
  -67 (e1 969 km/h, -46), and the deck exit is 24 m off. So added accelerate
  needs the steering and brake after it searched again. Try short additions
  late in the flight (30.54-30.92) and on the deck, each followed by a
  search.

## 2026-11-16 (later): off the platform the lap-3 way, with a nose bump, not a wall

- **Follow lap 3 off the platform deck.** Lap 3 lands (45.24 at
  (86.8, 90.3, 508.4)), turns on its nose to **due east**, v (278, 1, -7) at
  1000 km/h, and slides along the deck **on the ring line (z 523.5)**. At
  x 150-157 (45.52-45.56) **a bump off the nose gives the height** for the
  rings: vy 0 -> +25 for only ~30 km/h (987 -> 955). It then flies straight
  through rings A and B with no contact, at ~945 km/h, to the ring-C touch
  (918 -> 1000).
- **Don't crash into the wall for height.** a2 (and the team's lap 2) turn
  north-east on the deck, v (246, 0, 128), hit the deck's north border at
  31.12 (971 -> 856 km/h) to get up and turn east, and then sit 24 m north of
  the ring line at ~830 km/h, down to 740 km/h by ring C.
- **What to aim at:** the deck turn should leave the car heading due east on
  z ~523.5 at ~1000 km/h, staying on the deck; then the nose bump near x 150;
  then the new `deckexit` waypoint (x 210, lap 3's state, target 31.25).
  Rings A/B/C and `ringCexit` should then follow lap 3's line.
- This applies to the current work from a2/k8 (platform 30.89): keep
  everything up to the platform landing (30.76) and redo the deck turn and
  what follows.

## 2026-11-16: a carry must keep its gain

- **Moving on needs the gain kept to the next checkpoint.** An arrival within
  0.10 s of its goal moves the focus on only when a run from it reaches the
  next checkpoint no later than the human lap 2 does (or the best time so far
  there, if earlier). On 14 November 6929 reached the platform at 30.97 but
  the road at 35.46, 0.46 s slower than the human, and the focus moved on
  anyway; the gain was lost.
- **The road focus stays where it is.** The platform arrival a2/k8 (30.89)
  meets its goal but has not reached the road yet. Carrying it there at 34.93
  or earlier is the road focus's work in any case, and it is also what makes
  the platform count. The `ringCexit` waypoint shows where it is lost now:
  a2 leaves ring C 15 m off lap 3's line, heading 28 deg at 740 km/h
  (lap 3: 52 deg at 997).

## 2026-11-12: the platform is reopened; no giving up on a section

- **The 0.48 s at the platform can't be given up.** It is the largest gain of
  the lap and most of the gap to the goal. The focus is back on the platform
  and its set-up: lap 1's ending, the arch U-turn and launch, the sculpture
  clip, and the flight to the platform.
- **The four-session rule is abolished.** The focus moves on only when the
  arrival is within 0.10 s of lap 3's pace (platform 31.00 or earlier) and
  has been carried to the next checkpoint. Keep trying until then.
- **When an approach stalls, change the approach, not the section.** Rotate
  between rebuilding lap 1's ending toward lap 3's arch arrival, the U-turn and
  launch (lap 3's or lap 4's model), and the clip and the flight to the
  platform. Yesterday's on-target launches (28.63) and clips (29.28) are only
  0.02-0.03 s ahead: lap 3 is 0.44 s ahead at the launch, and the arrival at
  the arch decides most of that.

## 2026-11-10: starting notes

- **Braking and contacts are the technique on this track.** The earlier
  feedback about unnecessary braking, and about wall contacts used to slow the
  car, was written for tracks driven on wheels. Here the car is on its nose
  with the brake held for most contacts, and it uses the arch, walls, rings
  and the sculpture on purpose. Do not avoid them, and do not count them
  against a lead.
- **Judge an arrival by what it leads to.** A checkpoint reached early in a
  state that cannot be carried on is not progress. Carry good arrivals to the
  next checkpoint, even roughly, before polishing them.
- **Within 0.10 s of a goal is good enough to move on.** The human team that
  drove these laps used the same rule so that nobody got stuck polishing.
- **Name the checkpoint you are searching for.** Checkpoints can be taken in
  any order, so a search for "the next checkpoint" will take the nearest ring.
  That may even be a route worth trying, but then say so and judge it at the
  lap-2 line.
- **The first milestone** is the platform checkpoint by about 31.0 s (human
  31.38, lap-3 pace 30.90). Most of that gap is the U-turn on the multilap
  arch, and how the car arrives at the arch is set in the last second of
  lap 1, which is yours to change.
