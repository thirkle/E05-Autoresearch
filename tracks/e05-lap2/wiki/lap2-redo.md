# Lap 2 redo: the starting point

The task: drive lap 2 again from the end of lap 1 and bring it from the team's **14.51 s** to **13.xx**, the pace of their lap 3 (13.29).

## Why lap 2 is a good target

- **There is a like-for-like human run.** The team's lap 2 starts from the same lap-1 state, so every checkpoint time compares exactly.
- **The time is known to exist.** Lap 3 drove the same route 1.22 s faster from a similar flying start.
- **It pays.** In the 3-lap block, each 0.1 s on lap 2 is 2 s of race time. A 13.3 s lap 2 would save about 24 s (18:29.59 → about 18:05), provided lap 3 is then redone at its old pace.

A new lap 2 ends in a different state, so **the team's lap-3 inputs will not replay after it**. Lap 3 would have to be driven again from the new lap-2 ending.

## The bar and the target

Race times (absolute). "Lap-3 pace" is lap 3's splits added to lap 1's line time, 27.67.

| Checkpoint | Slot | Human lap 2 | After the line | Lap-3 pace | After the line |
|---|---|---|---|---|---|
| Lap 1 line | finish | 27.67 | 0 | 27.67 | 0 |
| Sculpture clip (not a CP) | | 29.20 | +1.53 | 28.75 | +1.08 |
| Platform CP | 3 | 31.38 | +3.71 | **30.90** | +3.23 |
| Ring A | 0 | 32.62 | +4.95 | 31.99 | +4.32 |
| Ring B | 2 | 32.77 | +5.10 | 32.12 | +4.45 |
| Ring C | 1 | 32.92 | +5.25 | 32.25 | +4.58 |
| Road CP | 5 | 35.00 | +7.33 | **34.19** | +6.52 |
| End ring 1 | 6 | 39.52 | +11.85 | **38.33** | +10.66 |
| End ring 2 | 4 | 40.93 | +13.26 | **39.74** | +12.07 |
| **Lap 2 line** | finish | **42.18** | +14.51 | **40.96** | +13.29 |

**"13.xx" means the lap-2 line at 41.66 or earlier** (while lap 1's line stays at 27.67).

Where the 1.22 s is:

| Sector | Human lap 2 | Lap 3 | Gap |
|---|---|---|---|
| Line → platform CP | 3.71 | 3.23 | 0.48 |
| Platform → road CP | 3.62 | 3.29 | 0.33 |
| Road CP → end ring 1 | 4.52 | 4.14 | 0.38 |
| End ring 1 → end ring 2 | 1.41 | 1.41 | 0.00 |
| End ring 2 → line | 1.25 | 1.22 | 0.03 |

Details of what lap 3 did differently in each sector are in `lap-anatomy.md` ("Lap 2 vs lap 3").

## How lap 1 hands over

The end of lap 1 in the final run (`data/final_3laps_telemetry.csv`, `data/final_3laps_contacts.json`):

| Time | What | State |
|---|---|---|
| 25.20 | In the air after end ring 1 (the freeze) | (37.2, 31.2, 238.9), 755 km/h, velocity (−41.7, −34.2, −202.7) m/s, yaw 126°, pitch −76°, roll 57° |
| 25.30 | In the air, steering sets the attitude for the bluewall | (33.1, 27.6, 218.6), 754 km/h, velocity (−41.6, −36.6, −202.1) m/s, yaw 168°, roll 15° |
| 25.35-25.68 | Bluewall touch (Rubber, CircuitBorderStraight) | 754 → 929 km/h |
| 26.00-26.15 | Uphill slope contact | 917 → 962 km/h |
| 26.20 | In the air before end ring 2 | (171.3, 55.6, 76.1), 959 km/h, velocity (232.6, 125.6, −32.9) m/s |
| 26.37 | Clips end ring 2 (checkpoint) | 948 → 779 km/h |
| 27.25-27.55 | Last noseboost, start straight at (398, 74, 86) | 760 → 995 km/h |
| 27.66 | One tick before the line | (495.8, 75.2, 71.8), 991 km/h, velocity (263.9, 9.7, −77.9), yaw 137°, pitch 28°, roll 42° |
| **27.67** | **Line, and first contact with the arch** (Rubber, slope 44°) | 937 km/h after the hit |
| 27.67-28.63 | U-turn on the arch | out at 968 km/h, 163° |

For comparison, the end of the human lap 2, which set up lap 3's fast start:

| Time | What | State |
|---|---|---|
| 40.93 | Clips end ring 2 | 939 → 715 km/h |
| 41.58 | Noseboost, start straight at (336, 74, 65) | 705 → 1000 km/h |
| 41.75, 41.99 | Two light touches on the straight | 996 → 961 km/h |
| 42.16 | One tick before the arch | (491.7, 76.7, 71.9), 956 km/h, velocity (264.1, 9.8, 26.0), yaw −146°, pitch −21°, roll −150° |
| 42.17-42.72 | U-turn on the arch (Metal, slope 25°); line at 42.18 | out at 999 km/h, 142° |

Both laps hit the arch at almost the same place (x ≈ 494-498, z ≈ 72), but lap 2 arrives 1.5 m higher, drifting the other way across the track (vz +26 against −78 m/s) and in a different attitude. Its U-turn takes 0.55 s instead of 0.96 s and leaves 31 km/h faster. **How the car arrives at the arch is decided in the last second of the previous lap**, so the largest single gain of the lap-2 redo (0.48 s) probably needs lap 1's last second to change too.

## Where to freeze lap 1

| Freeze the inputs up to | What stays fixed | What can change |
|---|---|---|
| 27.66 (the line) | Lap 1 = 27.67 exactly | Only what happens after the first arch contact; the arrival at the arch is fixed |
| 27.14 | Lap 1 through end ring 2 | The last noseboost on the straight and the arrival at the arch |
| 26.20 (used until 2026-11-11) | Lap 1 through the uphill slope | Also the end-ring-2 clip (which costs 170 km/h) and everything after |
| **25.20** (the one in use: `tracks/e05-lap2/prefix.txt`; 25.30 on 2026-11-11/12 was nearly the same) | Lap 1 through end ring 1 | Also the bluewall touch (25.39) and the uphill slope (26.09), which decide which way the car leaves end ring 2 and so how it arrives at the arch |

With a freeze before the line, lap 1's own time can move by a few hundredths, so the score has to be the **absolute race time** at lap-2 checkpoints and at the lap-2 line, not the lap time.

## Checkpoint order is free, and a search will use that

A 20-second ForeverTAS search asked only to "collect the 8th checkpoint as early as possible" from the human lap 2 found one at **29.83** (against 31.38). It did that by flying back west through **end ring 2** instead of going to the platform. Two lessons:

- A score must name the checkpoint it means (by slot, or with a position condition), or it will be gamed.
- Taking end ring 2 first is a real alternative route nobody evaluated: the lap would then end end ring 1 → line directly, skipping the uphill and the ring clip. The start is about 150 m longer and the end about 60 m shorter. Only the lap-2 line time can judge it.

## Search speed on lap 2 (ForeverTAS 0.2.7, this machine, 8 CPU workers)

| Method | Speed |
|---|---|
| Search with the **`checkpoint-time`** target | about 45 attempts/s, whatever the window: it re-simulates from 0:00 on every attempt |
| Search with the **`time`** target ("earliest") and a condition such as `car.cps >= 8` | 1,300 attempts/s for a 1 s window (30.5-31.6), 570/s for a 4 s window (27.7-31.6): it restarts from the first mutated input |
| Search with a `point-target` or `scripted-target` | 1,180/s (1 s window), 300/s (3.8 s window), 760/s (1.3 s window) |
| Batch `simulate` of whole lap-2 runs | 26 runs/s from 0:00; **50 runs/s `from_snapshot`** taken at 26.30 |

So: use `time` + conditions (with a position condition to pin the checkpoint) or point/scripted targets for searching, and keep `checkpoint-time` and `simulate` for checking. `car.cps` counts ordinary checkpoints only: 7 at the lap-1 line, 8 after the first checkpoint of lap 2, 14 at the lap-2 line.

## Checklist for a lap-2 candidate

- Inputs identical to the final run up to the freeze time (the path must match until then).
- All seven lap-2 checkpoints collected, then the line: `laps` reads 2/60.
- Report the absolute time at each checkpoint against both columns above.
- Describe the state at the lap-2 line (speed, attitude, arch contact or not): it is lap 3's starting point.
