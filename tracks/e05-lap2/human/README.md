# The human team's runs

Everything the team posted while building these laps, converted to the
ForeverTAS script format (one event per line, seconds).

| File | What |
|---|---|
| `human_lap2.txt` | **The run to beat:** the team's inputs from 0:00 to the lap-2 line (42.18). It starts with `../prefix.txt` and is a valid starting point for `score.py` and searches |
| `final_3laps.txt` | The submitted three laps (27.67 / 42.18 / 55.47). Lap 3 (42.18-55.47) is the worked example of the faster lap |
| `final_3laps_telemetry.csv` | Every 10 ms of that run: position, velocity, speed, yaw/pitch/roll, inputs, wheels, checkpoints |
| `final_3laps_contacts.json` | Its contacts with the map (the tables in `../wiki/lap-anatomy.md`) |
| `posted/` | All 127 input files the team posted, March-May 2025, each a whole run from 0:00 to where the poster stopped. Names are `<author>_<date>_<time>.txt` |
| `posted_index.csv` | For each posted file: when, who, what they said, how far it gets, and until when it follows the final run's path |

Lap 3's inputs do not replay from lap 2's start (the car arrives differently),
but they show what the inputs of each contact look like. The posted files
before 2025-04-10 23:24 are lap-2 work; the later ones are mostly lap 3 with
the final lap 2 in front.

The original files, the chat transcript and the analysis scripts are in
`~\Downloads\E05 export\` (see `../wiki/files.md`). Paths in
the wiki that start with `data/`, `scripts/` or `figures/` are relative to
`~\Downloads\E05 export\research\`.
