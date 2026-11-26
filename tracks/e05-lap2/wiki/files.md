# Files and data

All paths are relative to `~\Downloads\E05 export\`.

## Source material (unchanged)

| Path | What |
|---|---|
| `TAS HQ - laps - e05 [1117333138213978144].html` | DiscordChatExporter export of the channel: 1,923 messages (June 2023 - May 2026; 1,549 from 2025 on) |
| `E05 attachments 2025+/` | 243 attachments from 2025 on, named `<author>_<date>_<time>[_n].<ext>`: 127 input `.txt`, 9 replay `.Gbx`, 2 `.as`, 90 `.png`, 2 `.jpg`, 13 `.mp4` |
| `download_attachments.ps1` | The download script; it maps each local file to its original Discord name and URL (e.g. `Mike from stranger dings_2025-04-10_23-23-06.Gbx` = `E05_Faster_sub_17_lap.Replay.Gbx`) |

Attachments from before 2025 were not downloaded (they show as `-> None` in the transcript).

## Research outputs (`research/`)

| Path | What |
|---|---|
| `E05_TAS_study.md` / `.pdf` / `.html` | The 10-page summary |
| `wiki/` | These pages |
| `figures/` | `route_map.png`, `speed_laps23.png`, `total_time_by_laps.png`, `lap3_assembly.png` |

### `research/data/`

| Path | What |
|---|---|
| `E05-Endurance.Challenge.Gbx` | The map, extracted from igntuL's replay (`scripts`: Autoresearch `harness/extract_challenge.py`). 60 laps, 7 CPs |
| `e05_layout.json`, `e05_triggers.json` | ForeverTAS `get_map_layout` (all 1,461 blocks) and `list_triggers` |
| `inputs/final_3laps_55.47_tmi.txt` | **The final 3-lap inputs** (mufasa 15 Apr 21:47) in TMInterface format; `_forevertas.txt` is the converted copy |
| `inputs/lap4_opening_mufasa_2025-05-16_0919_*` | **The best lap-4 opening** (55.48 ending + arch U-turn + sculpture clip) |
| `inputs/lap3_end_55.48_*` | The two 55.48 lap-3 endings that lead into lap 4 (Skycrafter 15 Apr 20:59, mufasa 16 Apr 00:06) |
| `inputs/two_blocks_respawn_demo_forevertas.txt` | Final block + respawn at 55.48 + the block again from 55.49: shows the 60-lap construction (6/60 laps) |
| `final_3laps_telemetry.csv` | Every 10 ms of the final run: position, velocity, speed, yaw/pitch/roll, inputs, wheels, sliding, turbo, checkpoints |
| `final_3laps_contacts.json`, `contact_tables.md` | The run's contacts with the map (`scripts/contacts.py`) |
| `final_3laps_phases.txt` | A coarse nose/air/ground split (pitch-based; superseded by the contacts) |
| `input_sims.json` | Every posted input file simulated: checkpoints, laps, speed, state at the last input, `phys_div_s` (where it leaves the final's path) |
| `evolution.csv`, `evolution.md` | The chronological table of all 127 files (also `wiki/evolution.md`) |
| `total_time_by_laps.json` | 60-lap totals for N = 1-60 laps per block |
| `lap4_attempts/` | The ten post-lap-3 files: converted inputs and 10 ms telemetry CSVs |
| `replays/` | The posted replays renamed `.Replay.Gbx`, plus `*.inputs.txt` extracted by ForeverTAS for the seven it could decode |
| `discord_2025_transcript.txt`, `discord_full_transcript.txt`, `discord_messages.json` | Plain-text and JSON transcripts of the export, with each attachment mapped to its local file |

### `research/scripts/`

Run from `research/scripts/` with `py -3.10 -I <script>`. They import `ftas_client` from `~/Downloads/TMN_TAS/Autoresearch/harness` (the ForeverTAS named-pipe bridge). ForeverTAS starts automatically if it isn't running.

| Script | Does |
|---|---|
| `parse_chat.py <html> <ps1> <all.txt> <2025.txt> <out.json>` | Discord HTML → transcripts and JSON |
| `tmi_convert.py <in.txt> <out.txt>` | TMInterface script → ForeverTAS format (splits `a-b press key` ranges into press/rel, m:ss times to seconds). Also importable: `to_forevertas(text)` |
| `analyze_inputs.py <attachments> <chat.json> <map> <out.json>` | Simulates every posted input file; checkpoints, speed, input divergence |
| `trace_lineage.py <attachments> <map> <input_sims.json>` | Adds `phys_div_s`: where each file's car leaves the final's path by more than 5 cm |
| `evolution_table.py <input_sims.json> <out.csv> <out.md>` | The chronological table |
| `contacts.py <telemetry.csv> [out.json]` | Finds contacts and names the surface (needs the E05 map loaded in ForeverTAS: `load_scenario`) |
| `phases.py <telemetry.csv> [t0 t1]` | Pitch-based nose/air/ground segments |
| `make_figures.py` | The four figures |
| `md_to_pdf.py <in.md> <out.html> [out.pdf]` | Markdown → HTML → PDF with headless Edge |

## Not analysed

- The 13 videos (`.mp4`): no video tools on this machine. Their messages are in the transcript.
- The old 20:29.99 replay (`E05-Endurance_TAS_202999`, posted twice): ForeverTAS reports "sandbox scenario could not be decoded". Its lap times come from the team's spreadsheet screenshot (`igntuL_2025-04-08_20-58-51.png`).
- Most screenshots: the informative ones (spreadsheet, competition rules, CP goal, in-game nosepos shots) were read; the rest are memes and chat.
