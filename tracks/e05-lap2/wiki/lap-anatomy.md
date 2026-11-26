# Lap anatomy: the final run, contact by contact

Run: `data/inputs/final_3laps_55.47_tmi.txt` (mufasa, 15 Apr 2025 21:47, "a slightly better .47"). Telemetry: `data/final_3laps_telemetry.csv` (every 10 ms). Contacts: `data/final_3laps_contacts.json`, made by `scripts/contacts.py`.

**How contacts are found:** in the air the car's velocity changes only by gravity and a little drag. Any tick where it changes by more than 0.35 m/s beyond that, or a wheel is on the ground, is a contact. Neighbouring contact ticks (gaps ≤ 60 ms) form one event. The surface is the first triangle hit by a ray straight down from the car. "Side/edge contact" means nothing lies within 4 m below, so the car touched a wall, a ring frame or the edge of a structure. **Turn** is the signed change in the direction of travel across the event, with heading = atan2(vx, vz); compare the signs within these tables only.

## Checkpoint times and sectors

| Lap | Platform CP | Rings (A/B/C or C/B/A) | Road CP | End ring 1 | End ring 2 | Multilap | Lap |
|---|---|---|---|---|---|---|---|
| 1 | 16.55 | 14.12 / 14.34 / 14.57 (C, B, A, before the platform) | 20.73 | 24.90 | 26.37 | **27.67** | 27.67 |
| 2 | 31.38 | 32.62 / 32.77 / 32.92 | 35.00 | 39.52 | 40.93 | **42.18** | 14.51 |
| 3 | 45.41 | 46.50 / 46.63 / 46.76 | 48.70 | 52.84 | 54.25 | **55.47** | 13.29 |

| Sector | Lap 1 | Lap 2 | Lap 3 | Best |
|---|---|---|---|---|
| Start/multilap → platform CP | 16.55 | 3.71 | 3.23 | 3.23 |
| Platform → road CP | 4.18 | 3.62 | 3.29 | 3.29 |
| Road CP → end ring 1 | 4.17 | 4.52 | 4.14 | 4.14 |
| End ring 1 → end ring 2 | 1.47 | 1.41 | 1.41 | 1.41 |
| End ring 2 → multilap | 1.30 | 1.25 | 1.22 | 1.22 |

Speed at the multilap: 991 km/h (lap 1), 950 (lap 2), 980 (lap 3). The car is airborne for 35.9 s of the 56 s, and its wheels are on the ground only in lap 1's road section and briefly near each line.

## Lap 1 on the road (0-12.65 s)

Full gas, no brake, wheels down: 0 → 177 km/h at 3.7 s; the turbo pad at x 592 to 297 km/h by 4.5 s; 343 km/h at the turn (6.5 s); a right turn from +x to +z (6.5-9.0 s, partial steer). Then three turbos at x 976 (9.3-10.2 s, 411 → 516 km/h) and a full-lock sliding right turn (10.5-11.6 s, sliding, about 530-545 km/h). The car reaches the BiSlope ramp at 12.9 s (Metal), launches at 13.37 s at 547 km/h and flies over the rings. The first noseboost comes on the platform at 16.18.

The team mentioned improving lap 1's start with the "booster trick" (bruteforcing speed on straight-line turbo pads, worth 0.01-0.02 s). charlie and vogtek's own lap 1 used an "s4d" before the jump and a wider first turn, which made it slower to the noseboost.

## Contact tables

#### Lap 1 contacts

| Time (s) | Ticks | Position (x, y, z) | Surface, block | km/h in→out | Turn | Brake | Steer | CPs after |
|---|---|---|---|---|---|---|---|---|
| 0.02-12.65 (road driving) | 1264 | (484, 74, 80) | Asphalt, RoadMainStartFinishLine | 3→563 | -90° | 0% | 0.32 | 0 |
| 12.90-13.36 | 46 | (644, 75, 539) | Metal, RoadMainBiSlopeStart | 558→547 | -3° | 0% | 0.68 | 0 |
| 16.18-16.55 | 35 | (176, 90, 521) | Asphalt, CircuitBase | 505→1000 | +166° | 77% | 0.48 | 4 |
| 16.64-17.06 | 41 | (140, 90, 541) | Asphalt, CircuitBase | 998→1000 | +8° | 29% | 0.71 | 4 |
| 17.31-17.34 | 4 | (313, 89, 518) | Asphalt, CircuitBase | 993→990 | +0° | 50% | 0.25 | 4 |
| 17.63 | 1 | (400, 86, 532) | side/edge contact (no surface below) | 983→867 | -18° | 0% | 0.83 | 4 |
| 19.71-19.96 | 25 | (834, 10, 749) | Grass, Grass | 843→999 | -65° | 72% | 0.82 | 4 |
| 20.07-20.32 | 26 | (873, 10, 817) | Grass, Grass | 997→999 | -42° | 100% | 0.96 | 4 |
| 20.41-20.57 | 17 | (851, 10, 901) | Grass, Grass | 997→999 | -44° | 100% | 0.88 | 4 |
| 20.72 | 1 | (781, 23, 932) | Metal, RoadMainCheckpoint | 992→881 | -2° | 100% | 1.00 | 5 |
| 21.45-21.60 | 16 | (605, 11, 935) | Grass, Grass | 866→939 | -30° | 100% | 0.77 | 5 |
| 23.01-23.19 | 19 | (256, 11, 739) | Grass, Grass | 901→999 | -37° | 53% | 0.72 | 5 |
| 24.63-25.14 | 52 | (63, 48, 364) | side/edge contact (no surface below) | 945→756 | -12° | 31% | 0.49 | 6 |
| 25.35-25.68 | 32 | (31, 26, 209) | Rubber, CircuitBorderStraight | 754→929 | -65° | 100% | 0.44 | 6 |
| 26.00-26.15 | 16 | (131, 35, 95) | Asphalt, CircuitSlopeStraight | 917→962 | -28° | 100% | 0.41 | 6 |
| 26.37 | 1 | (211, 77, 71) | side/edge contact (no surface below) | 948→779 | -13° | 100% | 1.00 | 7 |
| 27.25-27.55 | 29 | (398, 74, 86) | Asphalt, CircuitBase | 760→995 | +21° | 100% | 0.59 | 7 |

#### Lap 2 contacts

| Time (s) | Ticks | Position (x, y, z) | Surface, block | km/h in→out | Turn | Brake | Steer | CPs after |
|---|---|---|---|---|---|---|---|---|
| 27.67-28.63 | 95 | (498, 75, 71) | Rubber, RoadMainStartFinishLine | 991→968 | -163° | 36% | 0.60 | 7 |
| 29.20 | 1 | (401, 100, 153) | side/edge contact (no surface below) | 944→879 | +13° | 0% | 0.00 | 7 |
| 31.15-31.69 | 49 | (83, 90, 487) | Asphalt, CircuitBase | 834→839 | +138° | 98% | 0.48 | 8 |
| 32.39-32.53 | 15 | (352, 104, 536) | side/edge contact (no surface below) | 819→779 | +0° | 100% | 0.18 | 8 |
| 32.91-32.93 | 3 | (464, 102, 527) | Metal, CheckpointRingV | 771→950 | -58° | 100% | 0.36 | 11 |
| 34.89-35.38 | 50 | (769, 27, 931) | Rubber, RoadMainCheckpoint | 921→821 | -139° | 32% | 0.26 | 12 |
| 36.52-36.55 | 4 | (465, 11, 865) | Grass, Grass | 800→1000 | -27° | 100% | 0.32 | 12 |
| 36.73-36.75 | 3 | (420, 11, 828) | Grass, Grass | 995→990 | +0° | 100% | 0.53 | 12 |
| 37.10-37.74 | 64 | (342, 11, 764) | Grass, Grass | 980→1000 | +6° | 47% | 0.48 | 12 |
| 37.98-38.09 | 12 | (130, 10, 691) | Grass, Grass | 993→999 | -47° | 100% | 0.66 | 12 |
| 39.03-39.04 | 2 | (63, 39, 424) | side/edge contact (no surface below) | 963→931 | -7° | 0% | 0.01 | 12 |
| 39.37 | 1 | (59, 47, 338) | Metal, RoadMain | 920→850 | -1° | 100% | 0.68 | 12 |
| 39.53 | 1 | (58, 43, 300) | side/edge contact (no surface below) | 848→838 | +3° | 0% | 0.35 | 13 |
| 40.07-40.09 | 3 | (49, 26, 176) | Asphalt, CircuitBase | 831→939 | -36° | 100% | 0.51 | 13 |
| 40.21-40.57 | 37 | (68, 26, 145) | Rubber, CircuitBorderCornerIn | 936→999 | -61° | 100% | 0.57 | 13 |
| 40.64-40.68 | 5 | (145, 41, 81) | Asphalt, CircuitSlopeStraight | 995→957 | -1° | 100% | 0.23 | 13 |
| 40.93 | 1 | (210, 81, 85) | Metal, CheckpointRingV | 939→715 | +12° | 0% | 0.90 | 14 |
| 41.58-41.61 | 4 | (336, 74, 65) | Asphalt, CircuitBase | 705→1000 | -11° | 100% | 0.39 | 14 |
| 41.75-41.77 | 3 | (381, 74, 64) | Asphalt, CircuitBase | 996→989 | +0° | 100% | 0.71 | 14 |
| 41.99 | 1 | (447, 74, 67) | Asphalt, CircuitBase | 983→961 | -3° | 100% | 0.53 | 14 |

#### Lap 3 contacts

| Time (s) | Ticks | Position (x, y, z) | Surface, block | km/h in→out | Turn | Brake | Steer | CPs after |
|---|---|---|---|---|---|---|---|---|
| 42.17-42.72 | 56 | (494, 77, 72) | Metal, RoadMainStartFinishLine | 956→999 | -142° | 84% | 0.57 | 14 |
| 43.26 | 1 | (400, 101, 154) | side/edge contact (no surface below) | 976→889 | +16° | 0% | 0.46 | 14 |
| 45.24-45.56 | 28 | (87, 90, 508) | Asphalt, CircuitBase | 842→955 | +131° | 29% | 0.46 | 15 |
| 46.74 | 1 | (463, 102, 525) | Metal, CheckpointRingV | 918→1000 | -52° | 100% | 0.09 | 17 |
| 48.67-49.16 | 50 | (782, 29, 936) | Rubber, RoadMainCheckpoint | 968→899 | -162° | 22% | 0.13 | 19 |
| 50.26-50.32 | 7 | (491, 11, 747) | Grass, Grass | 876→1000 | -5° | 100% | 0.81 | 19 |
| 50.80 | 1 | (375, 10, 655) | Grass, Grass | 987→965 | +0° | 0% | 0.00 | 19 |
| 51.59-52.12 | 51 | (214, 11, 523) | Grass, Grass | 943→922 | -29° | 55% | 0.55 | 19 |
| 52.66-52.69 | 4 | (61, 47, 342) | Rubber, RoadMain | 896→815 | -6° | 0% | 0.41 | 19 |
| 53.22-53.55 | 32 | (27, 27, 221) | Rubber, CircuitBorderStraight | 811→1000 | -69° | 97% | 0.31 | 20 |
| 53.63 | 1 | (71, 26, 131) | Asphalt, CircuitBorderCornerIn | 998→964 | +0° | 100% | 0.00 | 20 |
| 53.90-53.93 | 4 | (128, 34, 88) | Asphalt, CircuitSlopeStraight | 954→999 | -38° | 100% | 0.77 | 20 |
| 54.01-54.11 | 7 | (155, 46, 86) | Asphalt, CircuitSlopeStraight | 995→959 | -1° | 14% | 0.45 | 20 |
| 54.24 | 1 | (208, 77, 89) | side/edge contact (no surface below) | 950→631 | +2° | 0% | 0.72 | 21 |
| 54.71-54.73 | 3 | (289, 74, 91) | Asphalt, CircuitBase | 624→1000 | +3° | 100% | 0.16 | 21 |
| 54.93-55.37 | 45 | (348, 73, 88) | Asphalt, CircuitBase | 995→982 | -1° | 0% | 0.78 | 21 |

## Lap 2 vs lap 3

- **The arch U-turn.** Lap 2: 0.96 s on the arch, 991 → 968 km/h, a 163° turn, brake 36%. Lap 3: 0.55 s, 956 → 999 km/h, 142°, brake 84%. Both then clip the sculpture bridge at the same spot, (400-401, 100-101, 153-154): lap 2 at 29.20 (944 → 879 km/h), lap 3 at 43.26 (976 → 889). Lap 3 arrives 0.45 s sooner after its line. This was the biggest single gain (the team: "its a big timesave spot").
- **Platform.** Lap 2 lands at (83, 90, 487) and turns 138° (834 → 839 km/h). Lap 3 lands at (87, 90, 508) and turns 131° (842 → 955 km/h): it keeps speed and leaves sooner.
- **Rings.** Lap 2 has a side contact at (352, 104, 536) before ring A and then touches ring C (771 → 950 km/h). Lap 3 flies clean through A and B and touches ring C (918 → 1000).
- **Road CP.** Both U-turn on the checkpoint block's sloped border (Rubber, 44-48°): lap 2 from 921 to 821 km/h over 0.49 s, lap 3 from 968 to 899.
- **Grass.** Lap 2 bounces four times along a southern line (x 465 → 130, z 865 → 691). Lap 3 crosses diagonally with one noseboost (50.26) and one long nose contact (51.59-52.12). That is 0.38 s faster.
- **End ring 2.** Both laps clip the ring and drop to 630-715 km/h, then noseboost back to the cap on the start straight. The clip is not avoided in either lap; it may be worth questioning.

## What the speed trace shows

`figures/speed_laps23.png`: the speed sits between 800 and 1000 km/h almost all the time. Each contact produces a near-vertical step back to 1000 km/h, followed by a slow decay in the air (about 20-50 km/h per second). Three dips stand out:

- the road CP U-turn: down to about 610-650 km/h in both laps (lap 3 at 6.5 s after its line, lap 2 at 7.3 s) before the noseboost;
- the end-ring-2 clip: down to 630 km/h (lap 3) and 715 km/h (lap 2);
- around the rings, lap 2 drops to about 770 km/h where lap 3 stays above 900.

Brief spikes above 1000 km/h (up to 4,930 km/h in one tick at 48.8 s) are artefacts of the contact solver, not real speed.
