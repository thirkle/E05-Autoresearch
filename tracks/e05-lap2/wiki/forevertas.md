# ForeverTAS notes for E05

Practical notes from replaying the team's inputs in ForeverTAS 0.2.7 (the user's build, through the named-pipe bridge `\\.\pipe\ForeverTAS-Claude`).

## Map

- Load the map with `load_scenario {"path": ".../research/data/E05-Endurance.Challenge.Gbx"}`: 60 laps, 7 checkpoints, start (483.7, 73.57, 80), yaw 90°.
- `simulate` can also take the map as `replay_path` (a challenge or a replay path) without changing the app's loaded scenario. That is how all the batch replays here were run.
- `load_scenario` with `extract_inputs: true` needs the file to end in `.Replay.Gbx`; with any other name it reports "standalone challenges have no inputs". The old 20:29.99 replay fails with "sandbox scenario could not be decoded"; the team's 50-70 s replays decode fine.

## Input format

The team's files are TMInterface scripts. ForeverTAS wants **one event per line** with times in seconds on the 10 ms grid:

| TMInterface | ForeverTAS |
|---|---|
| `0.00-32.39 press up` | `0.00 press up` and `32.39 rel up` |
| `41.22-41.30 press down` | `41.22 press down` and `41.30 rel down` |
| `1:00.01 press enter` | `60.01 press enter` |
| `6.22 steer -64028` | unchanged |

`scripts/tmi_convert.py` does this (`to_forevertas(text)`). Without it, `simulate` fails with "time must be non-negative and 10 ms-aligned".

## Checking a run

- `simulate {"scripts": [...], "replay_path": map}` returns, per script: `checkpoint_times` (each with `race_time_ms`, `lap`, `number`, `slot`, `speed_kmh`), `laps` ("3/60"), `respawns`, `airborne_ms`, `max_speed_kmh`, end position and speed. `include_samples` with `sample_interval_ms` adds telemetry rows (fields: t_ms, x, y, z, speed_kmh, vx, vy, vz, yaw, pitch, roll, steer, gas, brake, gear, rpm, wheels_on_ground, sliding, turbo, checkpoints, lateral_contact).
- `csv_path` (full 10 ms telemetry to a file) works with a single `script`, not with `scripts`.
- Slots: 0 = ring A (x 400), 1 = ring C (x 464), 2 = ring B (x 432), 3 = platform CP, 4 = end ring 2, 5 = road CP, 6 = end ring 1; the multilap is the finish (slot 7).
- The final run reproduces exactly: 27.67 / 42.18 / 55.47 and every checkpoint time in the team's spreadsheet.
- `max_speed_kmh` can show one-tick spikes (4,929 km/h at 48.80) during nose contacts. Ignore them; the real cap is 1000 km/h.

## Respawn and the repeated block

- `press enter` right on the multilap tick (55.47 or 55.48) puts the car back on the start block in its race-start state. Replaying the block from (respawn tick + 0.01 s) repeats it exactly. Shifting by another 0.01 s does not work: the car is out of step.
- Reset the input state at the respawn (`steer 0`, `rel down`, ...). Inputs hold their last value through a respawn, and lap 1 assumes steer 0 until 6.22.
- A respawn costs 0.01 s. `data/inputs/two_blocks_respawn_demo_forevertas.txt` is a working two-block example.
- **Idle runs stop early:** a script that idles at the start for 60 s (mufasa's March 2025 offset trick for comparing ghosts) ends before the respawn, with no checkpoints. Use a short idle or none.

## Finding contacts and surfaces

- `probe_surface {"points": [[x, z]], "y_from": y+4, "y_to": y-6}` returns the surface material (Asphalt, Grass, Rubber, Metal, ResonantMetal) and the block under a point. `scripts/contacts.py` uses it for each contact found in the telemetry.
- Contacts in the air are easiest to find from the velocity: any tick where the change in velocity differs from gravity by more than about 0.35 m/s. Wheel counts miss nose contacts, which often have 0-2 wheels down.

## Search set-up ideas (mapping the team's methods)

- **Next contact at a place:** target `point-target` (or `pose-target` to include the car's attitude) at the next contact spot from `lap-anatomy.md`. Add a `condition_script` such as `car.speed > 900` so a slow car doesn't win.
- **Checkpoint by time:** target `checkpoint-time` for the platform, road CP or multilap goals in `lap4.md`.
- **Noseboost to the cap:** target `velocity`, with a condition on position or pitch.
- **Nosepos quality** (igntuL's angle + speed, Jsap's spin rate): target `scripted-target` with an expression over pitch, angular velocity or speed. Read `get_documentation {"topic": "conditions"}` for the property names.
- **Keep variants:** each autorestart cycle is saved (`get_search_history`). Keep several good "999" contacts and continue from each, as igntuL did.
