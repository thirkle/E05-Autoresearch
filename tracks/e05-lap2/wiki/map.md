# Map and route

Source: `data/e05_layout.json` (1,461 blocks), `data/e05_triggers.json` (trigger boxes) and surface probes, all from ForeverTAS on `data/E05-Endurance.Challenge.Gbx`. The map is extracted from the team's replays. Axes: **y is up**, units are metres, and a Stadium block is 32 × 8 × 32. Ground (grass) is at y ≈ 9.

## Checkpoints

| Name (here) | Team's name | Block | Trigger box min → max | Slot |
|---|---|---|---|---|
| Ring A | rings / "ring cp" | StadiumCheckpointRingV | (399.7, 98.9, 514.7) → (400.1, 125.1, 541.3) | 0 |
| Ring C | | StadiumCheckpointRingV | (463.9, 98.9, 514.7) → (464.3, 125.1, 541.3) | 1 |
| Ring B | | StadiumCheckpointRingV | (431.9, 98.9, 514.7) → (432.3, 125.1, 541.3) | 2 |
| Platform CP | "platform cp", cp1 of laps 2+ | StadiumPlatformCheckpoint | (111.9, 87.9, 513.8) → (112.3, 93.5, 542.2) | 3 |
| End ring 2 | "end ring 2", "ring cp" before the line | StadiumCheckpointRingV | (207.7, 58.9, 66.7) → (208.1, 85.1, 93.3) | 4 |
| Road CP | "road cp", "bugcp" | StadiumRoadMainCheckpoint | (783.8, 25.0, 931.0) → (784.2, 31.8, 958.0) | 5 |
| End ring 1 | "end ring 1" | StadiumCheckpointRingV (faces z) | (34.7, 34.9, 303.9) → (61.3, 61.1, 304.3) | 6 |
| Multilap | "multilap", "fin" | StadiumRoadMainStartFinishLine | (495.8, 73.0, 66.0) → (496.2, 79.8, 93.0) | |

The trigger boxes are thin planes. A checkpoint counts when **any of the car's collision shapes touches the trigger mesh**; a ring's mesh is the ring shape, not the whole box. The slot is the index ForeverTAS reports in `checkpoint_times`.

Start: (483.7, 73.57, 80), yaw 90° (facing +x), on the start/finish block just before the line.

## Named places

| Team's word | What it is | Where |
|---|---|---|
| **multilap**, "the arch" | The start/finish block and its arch. The arch's legs (Metal/Rubber, sloped 16-44°) are what laps 2-4 nosebug on to turn round | (496, 74-80, 66-93) |
| downhill off the multilap | StadiumPlatformToRoadMain slopes either side of the line | (464, 69, 80) and (528, 69, 80) |
| start straight | Platform road at y ≈ 72 from x ≈ 280 to 640; turbo pad at x 592 | z ≈ 59-101 |
| **sculp(t)** | The suspended sculpture bridge over the north of the map (StadiumSculptBridge*); laps 2-4 clip its lower slope in flight | lower ends (358, 109, 144) and (358, 109, 16), contact point ≈ (400, 101, 154) |
| arch ring sculpture | StadiumSculptArchRingEnd decoration | (332, 62, 607) and (532, 62, 449) |
| **platform** | Raised circuit platform (CircuitBase, top surface y = 88) carrying the platform CP | x 40-200, z 440-560 |
| slope (at the platform) | Circuit slope from y 24 up to the platform | (240, 24, 464) → (112, 80, 464) |
| rings | Three vertical rings in a row over a road, on stacks of tube pillars | x 400 / 432 / 464, z 528, y 99-125 |
| **pole** | StadiumTubePillar stacks (77 blocks), e.g. under rings A and C | (400 or 464, 12-84, 528), (688, 12, 944), ... |
| uphill jump / ramp (lap 1) | StadiumRoadMainBiSlopeStart, the lap-1 launch onto the rings | (640, 77, 528) |
| turbos (lap 1) | StadiumPlatformTurbo | (592, 68, 80) on the start straight; (976, 68, 272 / 304 / 336) on the east side |
| **road cp** area | Road checkpoint with RoadMain BiSlope (736, 29, 944) and TurboUp (688, 38, 944) behind it, GT curves at (847, 25, 817/911) | around (784, 28, 944) |
| **grass** | Most of the map's floor, y ≈ 9, surface Grass | |
| **bluewall** | Blue circuit borders (StadiumCircuitBorder*, surface Rubber), e.g. the corner by the lower circuit | (27, 27, 221), (80, 24, 144) |
| road border | RoadMain edges (Rubber), e.g. near end ring 1 | (48-61, 47-50, 338-343) |
| sloped platform / uphill to end ring 2 | CircuitSlopeStart/Straight from (112, 24, 80) up to (176, 52, 80) | z 48-112 |

Uncertain terms: "turbine" (as in "turbine bounce", 12 April, after the road CP) is probably one of the tube or pillar structures near the road CP. "Statue" (2023) probably means the sculpture.

## Surfaces met in the final run

Asphalt (start block, platform, circuit), Metal (the BiSlope ramp, the ring frames, parts of the multilap block and the road CP block), Rubber (blue walls, road borders, the multilap arch legs, the road CP border), Grass. A noseboost works on all of them: the run noseboosts on Asphalt (54.71), Grass (50.26), Rubber (53.22) and Metal (46.74).

## Routes

**Lap 1** (from the standing start): start straight east (turbo) → right turn at x ≈ 985 → north along x ≈ 984 (three turbos) → full-lock sliding right turn west → BiSlope ramp (640, 77, 528) → flight over **rings C, B, A** → **platform CP** (noseboost turn on the platform) → east, over the grass → **road CP** → west over the grass → **end ring 1** → blue wall → uphill → **end ring 2** → start straight → multilap.

**Laps 2 and 3** (flying start at 950-990 km/h): multilap → U-turn on the arch → sculpture clip → **platform CP** → turn on the platform → east through **rings A, B, C** (ring-C touch) → **road CP** (U-turn on its border) → diagonally west-north-west over the grass → **end ring 1** → blue wall → uphill → **end ring 2** → start straight → multilap.

The order differs because laps 2+ start at speed heading east and turn round on the arch. The platform is then the nearest checkpoint, and the rings are on the way back east to the road CP. See `figures/route_map.png`.
