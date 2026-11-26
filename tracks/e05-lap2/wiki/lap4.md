# Lap 4: the starting point

## Goal

Add a fourth lap to the block. With 4 laps the race is 15 blocks instead of 20:

- lap 4 at lap-3 pace (13.29 s) → **17:11.69** from the 55.48 base, about 78 s faster than 18:29.59;
- every 0.1 s of lap 4 is worth 1.5 s of race time;
- **break-even:** lap 4 must be under about 18.48 s to beat the 3-lap block.

A finished lap 4 must end on the multilap, and a respawn on that tick must repeat the block (see `race-format.md`). How lap 4 ends also decides how a lap 5 could begin.

## Two ways lap 3 can end

| | **55.47 ending** (submitted) | **55.48 ending** (lap-4 base) |
|---|---|---|
| File | `data/inputs/final_3laps_55.47_tmi.txt` | `data/inputs/lap4_opening_mufasa_2025-05-16_0919_tmi.txt` (shares lap 3 with `lap3_end_55.48_*`) |
| Same path as the final until | (it is the final) | 54.78 |
| At 55.46 | (493.7, 75.1, 85.0), 980 km/h, velocity (271.8, 13.8, −2.0) m/s, yaw 80°, pitch 7°, roll −11° | (491.6, 77.3, 85.5), 961 km/h, velocity (266.8, 7.5, −4.1) m/s, yaw 53°, pitch −7°, roll 43° |
| At the line | In the air, climbing slightly, **no contact with the arch**; flies on east at 979 km/h | **Hits the arch on the line tick**: 961 → 857 km/h, velocity turns downward (vy −22 m/s) |
| Next | Nothing prepared | U-turn nosebug on the arch (lap 4: 55.47-56.01, 961 → 970 km/h, about 150°) |
| Race cost | — | +0.01 s per block (+0.15 s over 15 blocks) |

The 55.48 ending repeats the opening of laps 2 and 3: a U-turn on the arch, then the sculpture clip. That opening saved 0.45 s in lap 3. The 55.47 ending would need a new way to turn round further east. Nobody has looked for one, and it is an open option.

## The ten lap-4 attempts (simulated)

Contacts after 54.9 s (`data/lap4_attempts/*.csv`, `scripts/contacts.py`):

| File (posted) | Line | Arch contact | Then | Notes |
|---|---|---|---|---|
| **mufasa 2025-05-16 09:19** ("grinBusiness") | 55.48 | 55.47-56.01, 961 → 970, −151° | **56.55 sculpture clip at (401, 100, 153), 947 → 851** | **Best so far:** sculpture clip 1.08 s after the line, the same as lap 3 (42.18 → 43.26), but 38 km/h slower out of it (lap 3: 889). Inputs end at 56.44 |
| mufasa 2025-05-16 09:00 ("good noseplug") | 55.48 | 55.47-55.96, 961 → 947, −163° | flies west and far off the map (x −135 at 58.7) | Good speed, wrong direction or height |
| thoman 2025-05-16 12:18 ("tweaked the nosebug a bit to be more right") | 55.48 | 55.47-55.96, 961 → 963, −160° | 56.06-56.57 second arch contact, 959 → 221 | Nosepos at 55.95 (pitch 86°, 935 km/h, screenshot) |
| mufasa 2025-05-15 19:00 ("noseplug") | 55.48 | 55.47-56.06, 961 → 590, −163° | | Too much speed lost |
| mufasa 2025-05-15 17:22 ("right facing nosepos after multilap") | 55.48 | 55.47-56.42, 961 → 826, +180° | collects **end ring 2 first** (57.38, 789 km/h) | Right-facing nosepos. The ring is collected on the way back west, an unusual checkpoint order |
| Skycrafter 2025-04-16 11:26 ("tsak nosebug on wall") | 55.49 | 55.47-55.56, 935 → 972 | 55.63-56.12 downhill (PlatformToRoadMain), 971 → 953, −40° | Keeps speed through two contacts |
| Skycrafter 2025-04-16 11:08 | 55.49 | 55.47-55.93, 935 → 199 | 56.20 blue wall, 180 → 160 | "should be able to get this to do what we want, which would be .2 faster" |
| Skycrafter 2025-04-15 23:44 | 55.49 | 55.47-56.05, 934 → 186, −165° | | Nose stand on the arch |
| mufasa 2025-04-16 00:06 | 55.48 | 55.47-56.33, 944 → 107, −177° | | Nose stand on the arch |
| charlie 2025-04-15 22:29 ("nosepos" on the multilap block) | 55.48 | 55.47-55.97, 944 → 199 | | Late nosepos, "we can do earlier" |

Most of them start the arch contact on the line tick (55.47) and cross at 55.48-55.49.

## Targets at lap-3 pace (from the 55.48 line)

| Checkpoint | Lap 3 after its line | Lap-4 target | Sector best |
|---|---|---|---|
| Sculpture clip (not a CP) | +1.08 | 56.56 | |
| Platform CP | +3.23 | **58.71** | 3.23 |
| Rings A/B/C | +4.32 / +4.45 / +4.58 | 59.80 / 59.93 / 60.06 | |
| Road CP | +6.52 | **62.00** | 3.29 |
| End ring 1 | +10.66 | **66.14** | 4.14 |
| End ring 2 | +12.07 | **67.55** | 1.41 |
| Multilap | +13.29 | **68.77** | 1.22 |

The team's habit was a goal of current checkpoint + best sector, with **+0.1 accepted** to keep moving.

## What carries over from lap 3

From the platform onwards, lap 4 can aim for the same contact spots as lap 3: the platform turn at about (87, 90, 508), the ring-C touch, the road-CP border U-turn, the grass diagonal, the blue wall at (27, 27, 221), the slope and the start straight. The positions, speeds and turns of each are in `lap-anatomy.md`. Lap 4 will arrive at each in a slightly different state, so the inputs must be re-found, but the targets are known.

## Open questions

1. **Can lap 4 reach the platform by 58.71 from mufasa's 09:19 opening**, given 38 km/h less after the sculpture clip? Lap 3 hit the sculpture higher; "higher probably better".
2. **Is there a turn-round for the 55.47 ending** (979 km/h heading east, no arch contact)? It would save 0.15 s over 15 blocks and might suit a lap 5 better.
3. **End ring 2:** laps 2 and 3 both clip the ring and lose 230-320 km/h. A line through it cleanly could save time in every lap.
4. **Road-CP bugcp facing forwards** (igntuL's idea) and losing less than 70 km/h after a noseboost (Skycrafter's note).
5. **Checkpoint order.** Any order is legal. mufasa's 15 May 17:22 file collects end ring 2 first by flying back west. Nobody evaluated a different order for a flying lap.

## Checklist for a lap-4 candidate

- Simulate the whole block in ForeverTAS and check all 32 checkpoints, with laps 1-3 identical to the base (same path until 55.47).
- Record the time at each lap-4 checkpoint against the targets above.
- Before calling lap 4 done, append a respawn on the lap-4 line tick plus the block shifted by (tick + 0.01 s), and check that block 2 repeats (8/60 laps).
- Note the state at the lap-4 line: speed, heading, arch contact or not. It is lap 5's starting point.
