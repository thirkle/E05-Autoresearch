# e05-lap2: track notes

Condensed 2026-11-26 by L1126-141742 (session blocks W1126-035543 … W1126-132515 cut to key bullets; full pre-L1126-141742 file in `history/e05-lap2-notes-2026-11-26b.md`). Before that, condensed by L1126-054050. Previous version (all session blocks W1125-121142 … W1126-044810, 1a2f recipe, old frontier) moved, unchanged, to `history/e05-lap2-notes-2026-11-26.md`. Earlier: `-25c`, `-25b`, `-25`, `-24b`, … Judge: `priorities.md`; human: `feedback.md`.

Name leads by 4-char id (`e156` = `e05-lap2:1119193101-e1564c4fd1`).

## Rules in force (harness-enforced)


- Inputs to 25.20 = `prefix.txt`; to 28.77 (sculpture hit) = e1 `6d46`'s (`sculpture_prefix.txt`). Work starts at 28.78; earlier differences disqualify.
- Accelerate held every tick from the `deckexit` crossing to the end, else disqualified. Before deck exit it may be added, never removed. `tools/ftas_search.py` never changes it.
- Disqualified runs (279) are knowledge, not bases.
- Make a run legal: `tools/edit_inputs.py <in> <out> --hold-accelerate-from deckexit` (`--steer0-from <s|deckexit|sculpture>`). A run differing from e1 before 28.78 can't be made legal.
- Our time ≈ lap 3 − 14.49 (14.40-14.42 after platform CP; 14.44 around the clip); human lap 2 offset 14.505.

## Focus, anchor, frontier

- Focus `finish` (human 42.18, target 40.96, goal 41.66). Anchors `88e8`, `1a2f`, `985c` since 2026-11-26T03:55:12Z (`archive.py focus`).
- `archive.py frontier e05-lap2` (2026-11-26 14:18, L1126-141742): 28 arrivals at the line. Top:
  - 41.07 `ab1e` (942), `88e8` (978, flat) — W1126-030421;
  - 41.08 `2473` (788), `07bb` (936); 41.09 `8bda`; 41.10 `b639`; 41.11 `d56d` — W1126-021158;
  - 41.12 `2aad`; 41.13 `559f`; 41.21 `2150` (unboosted) — W1126-001337;
  - 41.14 `1a2f`; 41.16 `2f13`; 41.17 `37b6`, `3d83`; 41.18 `97b5` (older lap-3-ending chain);
  - knowledge, 42a1 family: 41.41 `fdf1` (W1126-123225), 41.49 `eaa4`, 41.56 `9697` (W1126-114030); 41.52 `43f3`; 41.63 `fb03`.
- Best chain (top-bar family): 3743 (ER2 39.83 at 944, corner floor kick, W1125-231950) -> a11/b10 top-bar clip -> `2150` -> `559f` -> `2aad` -> `d56d` -> `b639` -> `8bda` -> `2473`/`07bb` -> `agents/W1126-021158/a21.txt` -> `ab1e` -> **`88e8`**.
- Where 88e8's ~0.1 s to lap 3 is (W1126-044810, offset 14.51): road touch 38.27 vs 38.15; bluewall entry 38.76 vs 38.71; at 39.04 lap 3 has kicked at (53,144), 88e8 kicks at (35.7,161), 19 m back (~0.07 s); clip -> line equal (1.22 vs 1.23). **The gap is made before the wall kick**, not at ER2 or on the straight.
- 1a2f-era mechanism, recipes and the 0.20 s split from 3d83: `history/e05-lap2-notes-2026-11-26.md` ("Focus", "Where the 0.20 s", "Mechanism that works").

## Section ER2 -> line: top-bar family (current best)

- W1126-001337 (`2150`, `559f`, `2aad`): new family. From 3743/b10, scripted at 39.95 `min distance(pos,(229,77.5,90.5)) + 0.5*distance(vel,(205,-3,1)) - 0.05*kmh`, conds `cps>=14; vel.y<50; kmh>600`, window 39.25-39.84 -> top-bar clip at 39.86 (206.6,82.2,78.8), 934 -> 782, FLAG-FREE, nose-up +65..69. Post-clip speed rigid ~782-787. Fall score `max car.x + 100*car.pitch - 20(y-74.8)^2 - 0.5(z-80)^2` at 40.66 (window 39.25-40.60) -> nose touch (386,74.5,70.8) at 40.70. Full recipes: history file, W1126-001337 block.
- W1126-021158 (`d56d` … `2473`/`07bb`), step recipe (~0.01 s each): (1) fall score `max car.x + 200..600*car.pitch - 20*(car.y-74.8)^2` at T (window 39.25-T-0.02, conds `cps>=14; y<76.5..77; 700<kmh<1005`) moves the nose touch earlier (40.70 -> 40.52 -> 40.49 at x 338, `agents/W1126-021158/a21.txt`); (2) cap refit; (3) earliest line (`agents/W1126-021158/line.json`, window from 40.30-40.40). Configs `b1.json` (fall), `a1.json` (cap).
- Fall rotation ~190 deg/s whatever the inputs (set at the clip); at pitch -66..-70 the touch slides; ~-80 or more needed. Twist term near pitch -90: no effect (W1126-021158).

### W1126-030421: single-touch cap -> line 41.07 (leads `ab1e`, `88e8`)

- Aimed at: lap 3 straight nose 54.71-54.73 (289,74,91), 2-3 tick boost. CPU only, exact, 15 pairs of 90-100 s. Files `agents/W1126-030421/`.
- **What worked:** from `agents/W1126-021158/a21.txt` (nose touch 40.49 x 338), the *first* cap scored with a heading term: `max kmh(car.speed) + 3*car.x - 0.5*(car.vel.z-5)^2` at 40.54 (window 40.30-40.52, conds `cps>=14; y<76; vx>230; -20<vz<35; kmh<1005`, config `a1.json`) -> **b2: 1000 km/h due east v(277.6,4.7,8.8) at 40.50, on the touch tick itself (40.49-40.51, 3 ticks)**. Line 41.07 as-is = `ab1e`. The two-step cap is gone. Then `max car.x` at 41.06 (`b4.json`, windows 40.30-41.04, then 40.86-41.04) -> b17 = `88e8`, 41.07 at 978 km/h, pitch -0.4 / roll 7 (better start for lap 3).
- **Line geometry:** the line plane is between x 492.4 and 494.6 (z ~71). The straight has a ramp (StadiumPlatformToRoadMain, slope 2-5 deg) **across its whole width from x ~447** (also at z 86: a9). The car arrives at y ~73.6, falling, and scrapes it (b2: 55 ticks, 989 -> 942). Even with no scrape, the 40.50 cap reaches only x ~493 by 41.06. `max car.x` at 41.06 is rigid at **492.43** (5 searches, ~800k). So **41.06 needs the 1000 cap at 40.49 or earlier**.
- Rigid / dead ends (this session):
  - brake release anywhere in 40.60-40.90: same 41.07;
  - cap vy is fixed at ~+4.7 (a `+30*vy` term changes nothing);
  - NE caps (vz 28-45, a9) hit the same ramp at z 86, then the arch leg; vz 15-30: none;
  - earliest boost (kmh>990 or >950, vx>245) by 40.49, windows 39.25/39.86/40.30-40.47, from b2/b5/b15: none (~1.6M).
- **The fall is set by the top-bar clip.** A lower fall means less nose-down rotation:
  - b5 / b15 touch at 40.45 at pitch -76..-82: slide, 702-735 km/h, no boost (cap refits from them: none);
  - more pitch weight (800*pitch) costs the height back (a4/a11 = b2's 40.50 bounce).
- **Faster clip exit (b12):** pre-clip `max kmh + 3x` at 39.95 (window 39.25-39.84, vy<0, y<82.5) -> 793 km/h, vx 219.5 (b2 206.7), but it stays at y ~82. The post-clip height is rigid (fall scores a14/b14 change only the attitude), so at 40.50 it is 7 m ahead but 3.6 m high: touch ~40.70, worse. The height off the bar is what costs time, not the speed.
- b2's post-clip state (39.95: (227.7,81.4,77.1) v(206.7,-8.3,-17.9), script pitch -0.94 = tele +54) cannot be reached further east: a state-match score + 2x, windows 39.25/38.80-39.84, gives the base back (a19/b19). (Script pitch has the opposite sign to tele: with +0.94 you get 624-641 km/h nose-up exits.)
- Lower pre-clip exits (`max x - 80y + 100..150*pitch` at 40.00/40.10, window 39.25-39.84; a21/b21) = b15 again: 0.9 m lower at 40.30, but pitch -41 instead of -49. Earliest boost by 40.49 from them (kmh>990 / >950): none. Lower and less rotated trade about 8 deg per 0.9 m.
- Judge item 1 retried at the end: a22 NE boost + max x at 41.06 -> 41.11 (no turning in the air); `-0.3(vz-10)^2` cap form = the ab1e cap (41.07).
- Next: the remaining 0.1 s to lap-3 pace is upstream: ER1 38.41 (target 38.33) and ER2 39.86 (39.74). On the straight, only a clip that leaves the bar lower *and* still rotating ~270 deg/s gains (pitch +80 at 39.87 -> -87 at 40.49). Try a clip contact point lower on ER2's top bar (scripted contact position at 39.86, y<81.5) and score the fall at 40.45 with pitch and height together.

### W1126-035543: earlier top-bar clip (judge item 1): earlier lines exist, but none is steep, on 88e8's z, and flag-free together (knowledge leads `082b` = a11, `f605` = a17)

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

### W1126-044810: where 88e8's 0.1 s to lap 3 really is; ER2 clips are brake-blind; every hand-off from ER1 road touch to the cap is rigid (no lead)

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

- **Accounting (88e8 vs lap 3, offset 14.51):** road touch 38.27 vs 38.15 (-0.12); bluewall entry 38.76 vs 38.71; at 39.04 lap 3 has kicked at (53,144) while 88e8 kicks at (35.7,161), 19 m back (~0.07 s); 3743/88e8 at 39.64 are at x 164 vs lap 3's 187.9 (24 m). Clip -> line is equal (1.22 vs 1.23). **So the gap is made before the wall kick (road touch / ER1 / CP exit), not at ER2 or on the straight.**
  - **Brake does nothing at the ER2 frame clips** (hand sweeps: 88e8 brake release 39.84 -> 39.86-39.95, and 1a2f brake pressed 39.78-39.84: bit-identical states). The clips are wheel/frame contacts, not noseboosts.
- Next: the gap is all before the wall kick, and the CP exit, road touch and wall slide are each narrow islands. A gain needs a new chain from the road CP exit with lap 3's exit (v(-207,-2,-142)), rebuilt contact by contact to the wall (lap 3: first grass at our 35.77 (491,11,747), road touch at our 38.15), not refits of 88e8.

### W1126-054326: the first grass boost (36.15) can turn the car; south line (lap 3's side) reached but no lift; line not improved (still 41.07 `88e8`, no lead)

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

- **Line trigger:** earliest line (time target, cond `car.laps >= 2`, target window 40.80-41.06) from 88e8, windows 40.52-41.04 / 40.30-41.04: none (330k). The car's attitude at the line can't buy the tick.
- **The slide exit is rigid:** state match to 88e8's pre-road-touch state 1-3 ticks early (window 36.30-37.00 / 35.80-37.00): only moves the car 0.5 m down (a3/b3). Scored at a point near the road touch at 38.10 (window 35.80-37.20) -> b2: slide cut to 27 ticks, 7 m ahead but 12 m too high (y 58 at the touch point), passes over the road -> wreck.
- **New: the first grass noseboost turns if asked** (`min distance(car.vel,V)` at 36.45, window 35.80-36.42, kmh>950): -29 deg (a4, 1000 km/h v(-167,3,-222)), -39 deg (a5, v(-122,1,-249), heading -154), -14 deg (b4, heading -128). 88e8's own is -1 deg.
- **The arch-ring sculpture foot blocks the direct line:** headings -143..-148 off the first boost hit StadiumSculptArchRingEnd at (285-305, 15-24, 625-642), even at y 23 (a4, b5, b7). -154 (a5) passes south of it, -128 (b4) north.
- **Lap 3's bounce-flight pattern exists:** b11 (boost from a loop further east, (415,752) heading -156 at 36.40) gets a light touch at 36.59 (vy +13) and flies 1 s, nose-down (pitch -87 at 37.30, y 13.7), landing 37.61 at pitch -65 on wheels. A forced noseboost on that landing (>965 km/h at 37.35, heading toward -146; windows 36.36-37.30 or 35.80-37.30, from b11/b12/a5): none (266k + 60k) or gamed (a14: 1.3 s of looping nose ride).
- Reading: the north line (88e8) is geometrically near-optimal for the road touch it uses (the slide ends where the straight line to the touch begins); the gain is only in the slide's speed loss (~0.026 s), and the slide's exit is rigid. A south line needs a lift of ~35 m before ER1 that only a nose contact (not wheels) can give.
- Next on this family: a19 shows the nose ride + lift works; move the whole line ~100+ m west (first boost heading ~-130 north of the sculpture foot, then a second turn south), or find a lift spot on a19's own line that points at ER1. Older: from b11's flight, put the nose touch at 37.25-37.35 (pitch -85..-89 there) by lowering the bounce (vy +6..+9) with heading -150..-154 so the line runs south of the sculpture foot toward lap 3's (214,523) nose ride; then score lap 3's lift state. Each step needs >100k attempts; plan 2-3 sessions.

### W1126-071200: slope boost and top-bar clip from 88e8: a flag-free faster clip exists (lead `71b3`), but no boost after it; line not improved (still 41.07 `88e8`)

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

- **North-rim basin (b3 line, z ~89, ER2 39.81-39.83):** every clip from it (b5/a6/b11/a12/b12; post-clip state, vy<10 cond: none; flag-free proxy kmh>615 at 40.10) rides the rim 50 ticks, flagged, exit vy +17..+40, 520-700 km/h by 40.3. Pre-clip pitch maxes +43 (lap 3 +77). Same floor as W1125-194938: dead.
- Next: a17/b15 is the first flag-free top-bar clip that keeps more than 88e8's speed; from b15, cap/boost needs pitch ~-87 at the touch with the touch at x 338-345 (z 64-70, y 74.2). Try the earliest-boost time target (kmh>950, vx>230, -20<vz<35) with window 39.86-40.50 from b15 and a16/b16, or a fall score at 40.50 with the z term and 500*pitch. Combined with a7's 39.48 slope boost this is the only gain upstream of ER2 found on 88e8's line so far (~0.02 s).

### W1126-090514: the 36.50 grass slide can turn-boost 0.1-0.4 s earlier, but then lifts too much for the road deck (knowledge lead `b294` = a9, ER1 38.34 no carry); line still 41.07 `88e8`

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

- **Early turn-boosts exist** (time target, conds `cps>=12; x>225 (or >238); 985<kmh<1005; vz<-200; vy>15; y<20`, windows 36.20/36.45/36.55-36.88): 36.45 (b8, same direction as 88e8's, but its line hits the platform slope at (212,41,491) at 37.39), 36.63 (a8, vy +70, flies to y 100), 36.77 (b13, heading right: x 63 at z 347 by 38.20, but 18 m high).
- **Wall-boost family again (a2, from that base, scripted at 39.20 `dist(pos,(128,34,88)) + 0.1 dist(vel,(220,0,-170))`, window 38.60-39.18):** wall boost to 1000 at 38.86-38.88 (88e8: 39.05), 10 m ahead of 88e8 at 39.20, but heading SSE v(149,-5,-219) and a 58-79-tick floor drag (997 -> 763-876). Same as `877a`: lap-3 post-kick velocity at 39.15 (scores 122, no kick), top-bar ER2 box / loose ER2 box (windows 38.88-39.84): no valid run.

### W1126-095728: early slide boost (36.57) — lift and heading trade on that tick; ER1-frame touch gives ER1 38.32 but no carry (knowledge lead `1330`); line still 41.07 `88e8`

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

- **The early boost locks onto 36.57-36.58** (every search with a window from 36.22-36.45 and a boost cond x>250..282 lands on it: a1, b1, a3, b3, a13, b13, b14), touchdown always at pitch +28..+31 (tele).
- **Tube structure in the early-boost path:** side/edge contacts at (141-173, 45-49, 461-490) at 37.48-37.62 (b2, a2, b7, a8, b13); brushes only (-13..-23 km/h) or a 50-tick drag. Air-attitude deck score from b7 (window 36.58-37.60): no use (a8).

### W1126-104746: early blue-wall floor kick (steer +65536 from 37.90): ER2 39.79 at 970 km/h (`42a1`, not carried to the line), via a 2nd floor nose contact instead of the slope boost

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

  - **37.90, steer +65536, brake kept** (`sw37.90/keep_65536.txt`): the wall touch shrinks to 3 ticks (38.76-38.78, 867->818), then a nose-down **floor ride on CircuitBase from 38.86 at (36.6,26.2,202) boosts to 1000 at 38.97**, 0.06 s before 88e8's kick, but heading v(276,0,+28) into the border at x 65: wreck.
- Reading: the early floor kick buys ~0.03 s at the slope foot but hands the slope a tail-first car. A gain here needs the early kick and 88e8's inverted attitude together, and 88e8's kick turns yaw -90 -> +36 in one tick, which the floor ride doesn't do. Not again: slope scores from a2/a6/a8/b6.

### W1126-114030: carrying `42a1`. The kick-side change gives a top-bar ER2 clip at 39.81 (`5ba6`), but no boost on the straight; line 41.49 at best (`eaa4`), still 41.07 `88e8`

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

- **From `42a1` with windows 38.80-39.24 only (kick side):**
- **The start straight's west edge is at x ≈ 287** (z 57-80). At x 284 there is no floor at y 72.9, and b1 hits the edge at (287,72,75). So the touch must be at y >= 74.5 at x >= 287. Lap 3's boost (289,74,91) is right on that edge.
- **After a ~645 km/h clip the car falls about 8 m in 0.5 s** (vy -12..-20), so it lands at 40.27-40.33 at x 287-300. Lap 3 falls only 3 m.
- **The air brake freezes the spin:** b8 = a7 + brake 40.23-40.26 + steer, giving pitch -65..-69 from 40.26 and a landing at 40.31 (296,74,76) at 648 km/h. **But it slides, with no boost.** With 1000*pitch at 40.30 (a11/b11, any window from 38.80) it stays at -65..-66, rigid.

### W1126-123225: kick-side-only (38.40-39.24) refits of the 42a1 family; ER2 ring geometry; no line gain (still 41.07 `88e8`; knowledge leads `fdf1` = a11, `49df` = a12)

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.
- **Kick side moves the 42a1-family top-bar clip** (39.82-39.83, 0.03 s before 88e8):
  - **In all of them the nose rotates UP after the clip** (tele pitch -79..-44 before the clip, then rising to +29..+60 by the touch). 88e8 has the opposite sign: +64 before, then down. Nose-down terms (-20*pitch at 39.95, 600*pitch at 40.24) change nothing. The pre-clip attitude of the 42a1 family is set by its 39.25-39.46 floor contact, which is frozen.
- Reading: with 39.25+ frozen, the 42a1 family can reach the straight early and low (a12) but always tail-first. The rotation sign is set before the clip. A gain needs 42a1's floor contact (39.25-39.46) to hand over 88e8's nose-up attitude (yaw ~10, tele pitch +60), which needs the 39.25+ windows the human has not opened.

### W1126-142101: WALL BOOST at 39.00 (0.05-0.06 s ahead of 88e8) by searching the inputs DURING the wall slide; ER2 39.75 clean passes, not carried (knowledge leads `1bd1`, `2759`, `2176`); line still 41.07 `88e8`

- Aimed at: judge item 1 (score the wall-boost outcome, not the landing attitude). Model: 88e8's wall slide 38.76-39.05 (29.3,26.1,223.4), 867->1000, kick at 39.05 to v(209,-1,-183); lap 3 kicks at (53,144) by our 39.04. CPU only, exact, 16 pairs of 80-100 s. Files `agents/W1126-142101/`.
- **What worked: `1bd1` (b1).** From `agents/W1126-132515/b22.txt` (the `d5ab` line), **window 38.30-39.05** (it includes the wall slide itself; every earlier session's window stopped at 38.70), scripted at 39.10 `min distance(car.position,(58.4,26.2,141.2)) + 0.3*distance(car.vel,(208.8,-2.2,-182.6))` (= 88e8's 39.15 state), conds `cps>=13; 600<kmh<1005; x>27; y<32`. Result 3.78 after 64k attempts: landing 38.74 at (30.1,25.5,220.5) Rubber, a 41-tick ride **855 -> 1000 at 39.00**, v(208,5,-184). At 39.10 it is at (60.6,25.4,141.4), 15 m (~0.06 s) ahead of 88e8. The same score with window 36.30-38.70: 85 (no boost). **The b22 landing attitude (pitch -64, roll +100), "no boost" in W1126-132515, boosts once the brake/steer during the slide are searched (brake 93-100%).**
- The catch: b1 leaves the wall nose-up (tele pitch +58, yaw 63; 88e8 -55/42, inverted roll 177) and has a CircuitBase touch at 39.15-39.21. **88e8's slope boost (39.35-39.53, 39.50 to v(252,114,-14)) depends on 88e8's attitude, which this boost doesn't give.** Attitude matches at 39.24-39.30 with windows <= 39.24 (human rule: none from 39.25):
  - a3: pos/vel = 88e8's 39.30 state 0.05 s early, roll -164, but yaw -52 (88e8 40) and pitch +27 (88e8 -19);
  - a15 (from the graft, 88e8's 39.40 state at 39.35, score 3.27): (100.9,26.8,104.4) at 39.30 at 991 km/h, inverted, but yaw -57; the shifted 88e8 slope inputs then give no boost (990 -> 860);
  - yaw weight 150 (a17): yaw 44, but roll -7 (upright) and a touch at 39.2x. **Yaw and roll trade after this boost.**
- Grafts: `agents/W1126-142101/graft.py <base> <donor> <cut> <shift> <out>` (base before cut, donor's inputs from cut+shift moved by -shift). Bases b1/a2/b2/a3 grafted onto 88e8 (cuts 39.15-39.24, shifts 0.03-0.08) and b2/b3 onto 1a2f (shifts 0-0.04): **none reaches ER2** (45 + 10 + 20 runs).
- **ER2 from the shifted-88e8-slope graft (windows <= 39.24 only):**
  - post-slope state score (88e8's 39.60 at 39.55) -> a4: ER2 39.77 at 952;
  - lap 3's 54.15 state (187.9,64.7,87.8) v(226,140,13) at 39.66 -> **`2759` (a7): ER2 39.75 at 950 at lap 3's z 89**, slope ride 39.39-39.66 at (124,31,93) like lap 3's (128,34,88). But it passes cleanly, 3.5 m below the north-rim spot (208,77.5,90). Rim-point scores (windows 38.30/36.30-39.24) are rigid at 5.5 m: the slope exit is fixed at vy/vx 0.51 (1a2f 0.545, 88e8 0.635) while the slope inputs are frozen;
  - rim hit forced (a8): 51-tick inside-rim ride, flagged, vy +47, 681 -> 538;
  - top-bar clips at 39.77-39.78 (a5/b5/a6): all flagged 50-tick rides, 955 -> 615-661, climbing vy +11..+22; with `kmh>735` at 39.95: none (b6);
  - 88e8's nose-up pre-clip attitude (pitch +67, yaw 8) matched at 39.75 -> **`2176` (b11): ER2 39.76 at 972**, but 9 m below the top bar (clean, climbing). These runs hug the slope straight (touch at (171,55,81)), so they never get 88e8's 39.50 slope boost;
  - 1a2f graft + 1a2f pre-clip state at 39.78: z 97 (ring missed north), or z<92 forced: ER2 39.82-39.84 clean at 871-874 (a14/b14).
- Reading: the 0.06 s exists at 39.10, but carrying it needs either a slope boost (inputs 39.25-39.53, closed by the human) or a wall-boost exit with 88e8's inverted attitude (yaw ~40 AND roll ~172 at 39.30, never both).
- **Next:** (1) if the human opens 39.25-39.55 for this family, from a15 (`agents/W1126-142101/a15.txt`, 88e8's pre-slope position 0.05 s early at 991 km/h, inverted) search the slope boost directly (88e8's 39.50 post-boost state at 39.45), then 88e8's top-bar clip at ~39.80; ~0.05 s on offer (line ~41.02). (2) Without that: from b1, score the wall-boost exit attitude at 39.05-39.10 (yaw 40, roll 177, pitch -55) together with the 39.10 position, window 38.70-39.05 (the slide), so the boost tumbles like 88e8's.
- Tried (2) at the end: score at 39.08 = 88e8's 39.13 position + velocity + exit attitude (yaw 0.70, script pitch 1.22, roll term about 3.09). From b1 with window 38.70-39.05: 202, still nose-up (+52, roll -82). From b22 with 38.30-39.05: 81, pitch -25, yaw 78, 916 km/h. Neither is 88e8's tumble. The boost's exit attitude looks tied to the landing attitude, which is set at the 36.5 slide boost.
- Lap 3's own inputs grafted from 39.25 (`graft.py <run> human/final_3laps.txt 39.25 14.46..14.52`) onto a7/b8/a4/b11 give ER2 at 39.75-39.77, clean climbing passes again (y ~211 at x 524 by 41.1). Then lap 3's 54.15 state / the rim point, scored from `g/l3_a4_14.49.txt` with windows 38.70-39.24 (a19/b19): ER2 39.75/39.76, clean. **On this line ER2 is reachable at 39.75, but nothing carries it while the slope inputs stay frozen.**
- b1's score + an inverted-roll term (from b22, windows 38.30/38.60-39.05): inverted exits (roll -180/-161), but no boost (825/746 at 39.10). On the b22 landing the boost and the inversion exclude each other so far.
- Base runs from 36.80 on `d5ab` (steer -10000/0/+10000, brake kept or none): all six wreck at the road deck (38.21-38.23). No wall landing; the road touch is a narrow island.

## Section ER2 approach and earlier hand-offs (older blocks, condensed)

- Sessions W1125-121142 … W1125-231950 (1a2f chain rigid 34.70 -> line; 985c basin `f182`; nose-spot twist; lateralcontact flag decay; 985c ramp-slide `b596`/`e76e`/`cd2f`/`fb03`; flat ring-top clip `58bc`; human d96d/5a2a wall boost `877a`; corner FLOOR KICK `3743`/`ab84`): full blocks in `history/e05-lap2-notes-2026-11-26.md`, earlier ones in `history/e05-lap2-notes-2026-11-25c.md`.
- Facts still used from them: `car.lateralcontact` is per tick; the slowdown runs 500 ms after the last flagged tick (W1125-135443). Road-CP exit contact 34.17-34.66 = lap 3's; exit v(-223,5,-102) vs lap 3 v(-207,-2,-142); a narrow island (W1125-130238, W1125-170248).

## Section ER1 -> ER2 -> line (38.3-42.2), 1a2f-era facts

### W1126-132515: 980b / 8c43 rigid; on a9's early-slide line the road-deck touch moves to 38.21 but the wall entry is 5 m west (knowledge leads `50eb` = b12, `0e41` = b10); line still 41.07 `88e8`

- Condensed: key bullets only; full block in `history/e05-lap2-notes-2026-11-26b.md`.

- **The a9 line (`W1126-090514/a9.txt`) has lap 3's heading at the 36.58 boost: v(-142,48.2,-233.7). Only vy is 4.7 m/s too high.** With a late boost pinned (x 277-284 at 36.62, window 36.00-36.48), vy drops to 46.3 (a5), but then the car hits an edge at (144,46,467) that a9 just misses. Air attitude alone (36.59-37.58) can't clear it (690 km/h at best).
  - **From b9 (window 36.30-37.50): road-deck touch at 38.22 at (62,47.8,338)**, without a graze. It over-turns to v(-39,-62,-205) at 785 km/h and then hits ER1's frame.
- **b12 = `50eb`**: the post-touch velocity score `dist(vel,(-66,-40,-229)) - 0.1 kmh` at 38.30 (window 36.30-38.21) gives:
- Next on this line:
- **Late result: `d5ab` (b18).** a11 + the post-touch score `dist(vel,(-62,-41,-227)) - 0.1 kmh` at 38.30 (window 36.30-38.21) gives b17:
- **Next (first thing): from b19 / `d5ab`, get pitch -65..-71 at the wall landing** (88e8 -71, yaw ~122). Use windows 37.60-38.70 and pitch weight 100+, or the touch window 38.10-38.24 to set the spin. Then refit the wall boost (kmh at 39.05) and graft 88e8 from its kick. A 0.04 s gain is on offer.
  - move the touch onto the deck's flat top further south (88e8's (62.1,334.5)), with the window on the slide boost 36.30-36.80. a16 (pre-touch position score at 38.20, `a16.json`) only reached 25.2. Then aim the post-touch velocity at (-59.5,-42,-226). The gain on offer is ~0.05 s at the road touch (38.21-38.22 vs 38.27);
  - `max kmh` at 38.95 is gamed (b16 flies west over the wall). Keep `car.x > 27` and a wall-floor box in the condition.
  - `0e41` = b10: ER1 at 38.32 via an earliest-ER1 search on this line, but with no road touch (fd9d-type).

### Known facts

- No road before x ~287 on the straight: an earlier/lower nose (y<74.6 past x 255) flies under the deck edge and hits the straight's west end face (287,71.5,91) -> 90 km/h. a21 touches at x 294.
- No road under z ~64 at x ~286 (falls to grass) (W1125-030200).
- Lateral slowdown after the clip: softer clip leaves vy +7..9, car 3.5 m too high at the nose spot, slides without touch (a1/a2/b2, W1125-080200). Speed and height trade one for one.
- ER2 clip still has lateral loss: 684 at clip -> 549 at nose (lap 3 631 -> 624).
- Nose-touch twist: near pitch -90 the useful angle is `car.yaw - car.roll`. Lap 3 holds ~135 deg 54.60 -> touch; a21 ~175. Wrap-safe twist term `0.0125*Q*Q*(Q-6.283)^2*(Q+6.283)^2`, Q = car.yaw-car.roll-2.36 (`agents/W1125-080200/twist_score.txt`); reached 167-175, not 135.
- The boost direction follows the spin: during a21's nose ride (40.36-40.45) velocity swings SE -> E -> S -> E with yaw; the jump goes whichever way it points. Earlier caps exist (40.41-40.44) but west/SSE (`agents/W1125-080200/b18.txt` 939 W at 40.41; a19/b19; a20). An east one by 40.44: none (500k).
- Human/lap 3 ER2 approach (telemetry): human 40.60 (134.9,36.6,80.4) v(250,119,12) 997; lap 3 54.15 (187.9,64.7,87.8) v(226,140,13) pitch +77. Human clip 40.93 -> v(196,-4.3,-30.8) 715, brake 41.45, nose (337.7,74.2,65.4) 41.58 pitch -88 -> 1000. Lap 3 clip 54.24 -> v(175,-0.8,4) 631, pitch -87.5 by 54.70 at y 74.4 z 91.
- Human CornerIn turn reproduced 1.15 s early (W1125-045816): `03b1` (b16) / `bd2c` (b17 ER2 39.78 clean, no line); slope turn b24 = `9e92` v(248,105,+28) 974 at 39.45. CornerIn at x ~64-75, z ~125-152, y ~24.6-26 (Rubber CircuitBorderCornerIn).
- Wheel-surface conds work: `car.wheels.<fl|fr|bl|br>.surface` engine enum (0 Concrete, 1 Pavement, 2 Grass, 4 Metal, 9 Rubber, 16 Asphalt); OR/parentheses parse. Rubber contact alone is useless (finds other borders).
- `car.roll` in scripts has the OPPOSITE sign to sampler/csv roll (like pitch): script -2.34 = human +134.
- Bluewall exit spin (W1125-030200): 7-tick wall touch exits spinning nose-up; brake timing 38.89/38.91 changes nothing. Wall-exit heading is very free for fast boosts (b20 turned -130 deg).
- ER2 39.86 on this chain vs 39.74 in the `985c`/`43f3` basin.

### ER1 via the grass corner cut (W1125-112025)

- 1a2f-era detail (W1125-112025 grass-cut ER1 38.35, `fd9d`) moved, unchanged, to `history/e05-lap2-notes-2026-11-26b.md` (same heading).

### Open problems / ideas not tried yet

- W1126-142101: wall boost at 39.00 (`1bd1`) is 0.06 s ahead of 88e8 at 39.10, but nose-up; needs 88e8's inverted yaw-40 exit or the slope window 39.25-39.55 opened; see its block.
- W1126-132515: on the a9 early-slide line the road-deck touch reaches 38.21 (`50eb`), but at the deck NE corner, so the wall entry is 5 m west and wrecks. Move the touch south on the deck top; see its block.
- W1126-090514: the 36.50 slide can turn-boost at 36.45-36.77 (88e8 36.90) but lifts too much for the road deck (`b294`); see its block.
- W1126-054326: first grass boost can turn (-14..-39 deg); south line needs a nose-contact lift; see its block.
- Current (W1126-044810 Next): the gap is all before the wall kick; CP exit, road touch and wall slide are each narrow islands. A gain needs a new chain from the road CP exit with lap 3's exit v(-207,-2,-142), rebuilt contact by contact to the wall (lap 3: first grass at our 35.77 (491,11,747), road touch at our 38.15), not refits of 88e8.
- Not tried (W1126-035543): a different slope contact spot for the kick/slope (steepness vy/vx ~0.635, z ~79 at ER2 and earlier arrival trade on 88e8's slope).
- On the straight, only a clip that leaves the bar lower *and* still rotating ~270 deg/s gains (W1126-030421 Next); the boost waits for pitch about -85 (W1126-044810).
- Older ideas (1a2f era, pre-top-bar):
- ER1 (~0.08): ER1 38.38 exists (`23d9`, without carry, W1125-080200); also 38.38 a22 from `985c` (W1125-014825).
- 2-tick boost: needs lap 3's twist (~135) AND pitch -88 at (287.5,74.3,90.8) with brake; set it before the clip (window 39.40-39.84) with the twist term, then earliest boosted tick (W1125-080200 Next).
- A no-lateral ER2 clip would boost from ~680 and ~0.05 s earlier (W1125-055144 Next 2).
- Corner/slope chain from 03b1 is ~0.1 s later at ER2 than 985c (W1125-055144 Next 3).
- a14's wall exit is at 886 km/h (cut short); a faster wall boost with the 31-deg heading would add ~0.05 s (W1125-045816).

### Dead ends on this section (one line each)

- Earliest boosted tick (900+, x>288) from a21 = `3d83`, windows 39.30-40.40 / 39.84-40.42 / 40.15-40.42: 40.46 or none (W1125-080200).
- Earliest line before 41.17 from a21 = `3d83`/b7 (40.25-41.10), before 41.16 (271k): none (W1125-080200, W1125-055144).
- Lap-3-pace post-clip state (x 254 at 40.00) from a21: score unchanged (W1125-080200).
- Earliest slope turn (b24 recipe) from a21 = `3d83` -> 39.44 heading NE (a12); boxed to ER2 line (a13/b13) hits ER2's frame head-on (W1125-080200).
- Twist+pitch+position at 40.30 from a21 = `3d83` (a16/b16): twist ~170, 2.5 m high; `max kmh - 10*dist - 60(pitch-1.45)^2` at 40.32 = a21 (W1125-080200).
- Lap-3 pos/pitch at 40.30 (a6/b6): nose slide, no boost; brake 40.30-40.34 changes nothing (W1125-080200).
- `a18.txt` (967 east) to the line: none before 41.17 (2 windows); b18 954 gives 41.18 (W1125-055144).
- Lap 3 nose spot + pitch - kmh at 40.30 from a21: gamed (y 120); with y<77: 581/573, not carried (`agents/W1125-055144/a24.txt`, `b24.txt`).
- Human clip state v(196,-4,-31) from b24/b1/a3/b3: vy stays +12..+31 or lateral 600 SE (W1125-055144).
- Human pre-clip nose-up pitch +82: frame head-on (a2) or clean pass climbing (b6/b11) (W1125-055144).
- Straight noseboost from the `43f3` post-clip line: none (`2fd7` b3, 900+ search) (W1125-030200).
- South Rubber border noseboost after a15 flight: 572/599 max (4 searches) (W1125-030200).
- ER2 clip outcome from 43f3 rigid to inputs after 38.95 (b8) (W1125-030200).
- Every eastward turn from 43f3's slope = north edge side contact z 96-100 (b3/b6/b8/a13); `f4d0` line 41.87 from it (W1125-035354).
- Nose-down corner ride upstream of 43f3 (a4, a15, b15, a16, a17/a22 CircuitBase rides 970->198): long wheel rides (W1125-035354, W1125-030200).
- Human 40.50 slope state + pitch at 39.40 (a22/b22): pitch -32, no turn; corner-exit pitch (b23) is not the missing piece (W1125-045816).
- b16/b18/b19/b20 ER2s (39.77-39.85): none beats 43f3's hand-off (W1125-045816).

## Section ER1 (≤38.4) and earlier focus blocks

- Session blocks W1124-115231 … W1125-014825 (ER1 lift = grass HOP after the noseboost; `71fe` exit; `d43d` grass line; lateral wheel-contact slowdown; `43f3` recipe): headlines in `history/e05-lap2-notes-2026-11-25b.md`, full text in `history/e05-lap2-notes-2026-11-25.md`.

## Road CP / cpexit (previous focus)

Key facts and session blocks W1123-115116 … W1124-073542: `history/e05-lap2-notes-2026-11-25.md` (section "Road CP / cpexit (previous focus): key facts") and `history/e05-lap2-notes-2026-11-24b.md`.

### Road dead ends (one line each)
- After the spike, inputs 34.29-34.44 with vy<15..20, kmh>850 at 34.47-34.53: no valid run (~1.9M) (W1123-054331).
- `85b7`/`5cf8` reversal can't clear the south border at 850+ (W1123-025459).
- The south border can't be passed after a single spike (W1123-054331); lift needs a rim-zone second spike (`680d`, W1123-145200).
- Rim bounce (`max car.vel.y` at 34.37-34.40) is a ramp, not a spike: 720-734 km/h, cpexit 7-8 m high (W1123-145200).
- Approximate physics ranks wrong at block-top spikes (624b 71.3 exact vs 113.8 approx); use `--set approximate_physics=false` there (W1123-133542).
- W1122-015650: forced boost `fb.json` from a19/b19: no valid run; deck-window arrival score toward vy -10 / 880 km/h (2ff6, a19): stays 933; `hd` score from 5932: rigid (178,-15,211).
- Ring-C-era road dead ends (W1120-015200 … W1122-010041): history file, "Road dead ends".

## Previous focus: rings A-C, deck, platform (28.78-32.25)

- Moved, unchanged, to `history/e05-lap2-notes-2026-11-26b.md` (same heading).

## Search set-up and score traps

- ForeverTAS 0.3.1; `approximate_physics=true` ≈4× attempts, not in contact-heavy windows. Engine stuck at "Stopping...": `tools/snap_climb.py`. **Searches run 120 s at most (human 2026-11-21, enforced by ftas_search.py): iterate rather than search longer.**
- Scores start with `min`/`max`; `max -car.vel.x` is rejected: write `max -1*car.vel.x`. No `abs()/min()/sin()/cos()`; wrap-safe angle `(q)²(q+2π)²`; after a bracket use products, not `^`. `car.pitch`/`car.roll` = -(telemetry); `car.yaw` same sign. Use `car.vel.z`. `car.localvel` reads 0 in the air. No `vec3()`. 256 instructions max.
- Front-wheel conds exist: `car.wheels.frontleft.groundcontact` etc.
- Near pitch ±90 use `tools/nose_score.py`; belly-down `up_y = cos(car.pitch)*cos(car.roll)`.
- Add `kmh > 880-900` guards; closed position boxes; a score inside a contact scores the drag; scores >≈1 s past the window don't steer it.
- A pure speed term gets gamed (flies high); cap y with a cond.
- `state_dump` every saved best.

## Tools

`tools/ftas_search.py`, `tools/edit_inputs.py`, `tools/accel_sweep.py`, `tools/state_dump.py <slug> <script> <from_ms> <to_ms> [step]`, `tools/nose_score.py`, `tools/snap_climb.py`, `tools/audit_brakes.py`, `harness/contacts.py e05-lap2 <script> --from 28.78`; `agents/W1118-233421/graft3.py`.
- Resumed pair: fd9d -> 1a2f bluewall-arrival state at 38.76 (window 36.30-38.70): best 115, far; twist-135 score at 40.30 with x>286 from 1a2f (39.86-40.29): no valid run (362k) (W1125-213600).
