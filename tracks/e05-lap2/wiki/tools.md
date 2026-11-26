# Tools and bruteforce

## What the team used (2025)

**Game and TAS tool:** TrackMania Modded Forever 2.12.0 with TMInterface 2.1.1 and CoreMod 1.0.3/1.0.4; thoman also had TMUnlimiter 2.0.3 and Kim Mod. Inputs were exchanged as TMInterface scripts (`.txt`). Clips went through gyazo, streamable and screen recordings.

**TMInterface plugins visible in screenshots:** Properties (position, velocity, yaw/pitch/roll, real speed, race time, checkpoints, with click-to-copy), Trigger placing (place point 1 / point 2), Live Speed Comparing, SD Quali, Default actions, TSP Solver. The team asked for a feature to recover lost bruteforce results after someone overwrote a good one.

## Bruteforce methods

### Target-point / checkpoint bruteforce (Skycrafter's plugin)

Used for most set-ups: minimise the car's distance to a target point or to a checkpoint. The plugin was `SkycrafterBf.as`, and the target could be "cp number 5". Notes from the chat:

- the "copy coordinates" button for a TMI point copied the **camera** position, not the car's, so targets had to be fixed by hand;
- asking for a target that does not exist returned a score of 1,000,000;
- results are reported as distances ("I'm 3m away from bugcp", "the closest I could get to the bugfin, 0.48m away").

### Bazooka bruteforce (Jsap, 13 April 2025)

`E05 attachments 2025+/Jsap_2025-04-13_11-27-37.as` (v1.0.0; the earlier upload is missing a variable registration). It is a TMInterface bruteforce evaluation:

- **Settings:** an evaluation window (`bazooka_min_eval` to `bazooka_max_eval`), a minimum speed (`bf_condition_speed`, km/h), a minimum checkpoint count (`bazooka_min_cp`), and an optional trigger the car must be in (`jsap_trigger_index`).
- **Score:** inside the window, take the car's angular velocity about the world x axis (`state.AngularSpeed[0]`) and accept the attempt if it is **lower than the best so far**, i.e. a faster spin in that direction, subject to the speed, checkpoint and trigger conditions. In the initial pass it prints the best value and its time.
- **Use:** "bazooka bf and y velo bf combined" produced Jsap's spinning noseboost (video `Jsap_2025-04-13_11-16-45.mp4`). Skycrafter combined Jsap's inputs with a noseboost of their own on 15 April (02:15); that is where the final's grass section comes from.

### Angle + speed score (igntuL)

igntuL's bruteforce printed lines like `base at 49960: angle=2.2362, Speed=82.5092`, scoring a nosepos by how far the car is from the ideal angle and how much speed it keeps. This is how the "insane nosepos" at 49.96 was judged.

### Many 999s

igntuL, 12 April: "getting multiple 999s and then bfing all of them for whatever i need to do out of it is how i always make noseboosts". igntuL posted six replays at once (`E05-Endurance_igntuL0052xxcp21_999_N.Replay.Gbx`). The extracted inputs and their checkpoint times are in `data/replays/`. All six share the run up to the road CP at 48.70 and differ afterwards.

### Simulated annealing (Jsap, 2023)

`bf_wheel_height.py` for the TMInterface 1.x Python client bruteforced the height of one chosen wheel (index 0-3; "3 2 are backwheels"), using annealing. Jsap recommended a temperature of about 0.03: "anything above 0.1 is already questionable", and best values will fluctuate. It was used to reproduce a "midroad bug" on a ramp.


## ForeverTAS equivalents

ForeverTAS (the user's build, 0.2.7) exposes the same ideas through its MCP tools (`list_components`):

| Team's method | ForeverTAS |
|---|---|
| Distance to a point | target `point-target` (or `pose-target` to include orientation) |
| Checkpoint time / bugcp | target `checkpoint-time`, or `volume-entry-time` / `custom-volume-entry-time` for a box |
| Angle + speed score, bazooka spin, "y velocity" | target `scripted-target` (custom expression), plus `condition_script` for constraints like minimum speed, checkpoint count or a box. See `get_documentation` topic `conditions` |
| Max speed (999) | target `velocity` |
| Mutating inputs | modifiers `existing-event-perturbation`, `smooth-steering`, `random-steering`, `input-insertion`, `input-deletion` (times in ms on the input timeline) |
| Search loop | algorithms `basic-brute-force`, `tree-search`, `adaptive-escalation`; autorestart cycles are saved in `get_search_history` |
| Quick test of a script | `simulate` (does not change app state; several `scripts` at once; `csv_path` for full telemetry with a single `script`) |

See `forevertas.md` for the practical details, including converting the team's TMInterface scripts.
