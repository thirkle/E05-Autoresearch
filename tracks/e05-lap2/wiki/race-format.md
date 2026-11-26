# Race format and scoring

## The race

E05-Endurance is a **60-lap** race. Each lap needs all **7 checkpoints** (any order), then the start/finish line, which the team calls the **multilap**. ForeverTAS reports it as `laps: 3/60` after three laps.

## The block-and-respawn construction

TASing 60 laps is not practical, so the run is a **block** of N TAS laps played 60/N times:

1. Drive laps 1..N.
2. **Respawn** (`press enter`) on the tick the car crosses the multilap at the end of lap N. No checkpoint of the new lap has been taken yet, so the respawn puts the car back on the **start block in its exact race-start state**: (483.7, 73.57, 80), yaw 90°, 1.08 km/h.
3. Replay the block's inputs shifted by **respawn tick + 0.01 s**. Also reset the steering to 0 and release the brake at the respawn, because input state carries over.

**Verified in ForeverTAS** (`data/inputs/two_blocks_respawn_demo_forevertas.txt`):

- respawn at 55.47 with the inputs replayed from 55.48 → all 24 checkpoint times of block 2 equal block 1's + 55.48, and the run reaches 6/60 laps;
- respawn at 55.48 with the inputs from 55.49 also works;
- inputs shifted by 0.01 s more or less (e.g. respawn 55.47, inputs from 55.49) do **not** repeat: the car is one tick out of step and takes no checkpoints.

So each respawn costs **0.01 s**.

## Total-time formula

With N laps per block, cumulative block times T(1) ... T(N), and B = ⌊60/N⌋, r = 60 − B·N:

> **Total = B · T(N) + (r > 0 ? T(r) : 0) + 0.01 · (number of respawns)**
> where respawns = B − 1 if r = 0, else B.

Checks:

| Run | Block | Formula | Total |
|---|---|---|---|
| Old TAS (2023) | 5 laps: 30.69 + 18.66 + 18.37 + 17.96 + 16.81 = 102.49 | 12 × 102.49 + 0.11 | **20:29.99** (matches the replay name `E05-Endurance_TAS_202999`) |
| Team spreadsheet, 15 Apr | 3 laps, 55.45 | 20 × 55.45 + 0.19 | 18:29.19 (as shown in the sheet) |
| Final (submitted) | 3 laps: 27.67 + 14.51 + 13.29 = 55.47 | 20 × 55.47 + 0.19 | **18:29.59** (−120.40 s) |

The team's sheet listed the old laps' cumulative totals (30:41.99 with lap 1 only, 24:40.79 with two laps, and so on), which is the same formula with N = 1, 2, ...

## What an extra lap is worth

Assuming every new lap takes 13.29 s like lap 3 (`data/total_time_by_laps.json`, figure `figures/total_time_by_laps.png`):

| N | Total | Gain over N−1 |
|---|---|---|
| 3 | 18:29.59 | |
| **4** | **17:11.54** | **−78.0 s** |
| 5 | 16:24.71 | −46.8 s |
| 6 | 15:53.49 | −31.2 s |
| 7 | 15:37.88 | −15.6 s |
| 8 | 15:22.27 | −15.6 s |
| 9 | 15:06.66 | −15.6 s |
| 10 | 14:51.05 | −15.6 s |
| 12 | 14:35.44 | |
| 15 | 14:19.83 | |
| 20 | 14:04.22 | |
| 30 | 13:48.61 | |
| 60 | 13:33.00 | |

(For a lap-4 block built on the 55.48 lap-3 ending, add 0.15 s: 17:11.69.)

Takeaways:

- **Each lap added removes repeats of lap 1** (27.67 s), so the first extra laps are worth the most.
- Block lengths that divide 60 use every lap. Past 6, gains come in 15.6 s steps until the next divisor.
- **Time anywhere in the block is multiplied by B** (20 now, 15 with four laps). But changing lap k changes the car's state for every later lap, so changes before the end of the block mean re-TASing everything after them.
- **Break-even for lap 4:** any lap 4 shorter than about 18.48 s beats the current 3-lap block.

## The 2025 competition (context)

Announced 8 April 2025 by achepta, closing 17 May 2025 22:00:

- prize pool 300 €; 3 € per full second of improvement over 20:29.99, capped at 250 €; only first place is paid;
- 50 € for the first run submitted that saves 72.13 s;
- the current TAS could not be used as a base; group TASes were allowed.

The team reached the cap with lap 3, told the organiser on 15 April, kept improving privately, and submitted on 17 May. Each of the four who accepted a share received 75 €.
