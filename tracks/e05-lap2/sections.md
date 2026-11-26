# e05-lap2: focus checkpoints

The focus moves along the lap's checkpoints in the standard order:

| Focus id | Checkpoint | Map slot | Human lap 2 | Target |
|---|---|---|---|---|
| `platform` | Platform CP (112, 89, 528) | 3 | 31.38 | 30.90 |
| `ringC` | Ring C (x 464), after the deck exit and rings A, B (added 2026-11-19, version 2) | 1 | 32.92 | 32.25 (human goal: low 32.2x, 32.23 or earlier) |
| `road` | Road CP (784, 28, 944) | 5 | 35.00 | 34.19 |
| `endring1` | End ring 1 (48, 48, 304) | 6 | 39.52 | 38.33 |
| `endring2` | End ring 2 (208, 72, 80) | 4 | 40.93 | 39.74 |
| `finish` | Lap-2 line (496, 76, 80) | finish | 42.18 | 40.96 (goal 41.66) |

`score.py` also reports the three rings. Each checkpoint is found by its map
slot within lap 2, so the order they are collected in does not matter to the
scoring. The inputs are frozen up to 25.20 s (26.20 until 2026-11-11, then 25.30 until 2026-11-12) (`prefix.txt`, `lap.json`).

To propose another focus checkpoint or an intermediate gate, write to
`proposals/sections/`.
