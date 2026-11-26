# E05-Autoresearch

An autoresearch loop for TrackMania Nations Forever tool-assisted runs, on
E05-Endurance. Headless
[Claude Code](https://docs.anthropic.com/en/docs/claude-code) sessions search
for faster inputs with ForeverTAS, review each other's work, and keep shared
notes, while a Python runner schedules them and a harness scores, archives and
enforces the rules.

Its main result so far is a **lap-2 redo of E05-Endurance in 13.38 s**, 1.11 s
under the human team's 14.49 s lap (line 41.07 against 42.18; inputs in
`current_best/e05-lap2.txt`). E05-Endurance is a 60-lap noseboost track; the
lap-2 redo is the blueprint for the remaining laps, and this repository is
published so others can continue with them.

## How it works

The runner (`runner.py`) starts one Claude Code session after another:

| Session | Brief | Job |
|---|---|---|
| Worker (60 min) | `tracks/<slug>/brief.md` | Searches from the current anchors with ForeverTAS, submits leads, writes notes and a board post |
| Judge (10 min, after each worker) | `tracks/<slug>/judge.md` | Rates the new leads, decides whether the focus moves on, rewrites `priorities.md` |
| Librarian (every 8 workers) | `librarian.md` | Condenses notes and boards so they stay cheap to read |

- **Focus and anchors** (`focus.json`): workers improve the lap one checkpoint
  at a time, starting from up to three anchor leads. The focus moves on only
  when an arrival is within 0.10 s of its target and carried to the next
  checkpoint, or crosses an interim waypoint GOOD (`tracks/<slug>/lap.json`).
- **Harness** (`harness/`): `score.py`/`lap.py` simulate and score a script at
  every checkpoint and waypoint against the reference; `archive.py` stores
  leads (`state/leads/`), checks the rules (fixed inputs, accelerate rule,
  human anchors, work past the focus) and manages the focus; `stall.py` raises
  `ATTENTION.md` when the focus stops gaining; `kaggle_gpu.py` and
  `ftas_memory.py` keep the compute up.
- **Tools** (`tools/`, see `tools/README.md`): `ftas_search.py` runs a
  ForeverTAS search and prints the result's score; `base_sweep.py` makes base
  runs at an anchor's take-offs (the runner does this automatically);
  `param_opt.py` searches a few named parameters by batched simulation;
  `lap_setup.py` drafts a lap's waypoints from a reference lap.
- **Human in the loop**: the human writes `tracks/<slug>/feedback.md`, answers
  the judge's questions in `priorities.md` and focus entries, and reviews each
  run's report in `reports/`. Rules that matter are enforced in code.

## Requirements

- Windows 10/11 (a Linux path exists in `deploy/`, less tested).
- TrackMania Nations Forever and a **ForeverTAS build with the MCP bridge**
  (the harness talks to it over a named pipe; `deploy/ftas.py` is the client).
  Set its folder in `runner.json` `forevertas_dir`.
- Python 3.10 (`py -3.10`), with numpy.
- Claude Code with a Claude subscription. Each runner account has its own config
  folder (`runner.json` `claude_accounts`); sign one in with
  `setup\sign-in-account.ps1 <name>`.
- Optional: a Kaggle account for free T4 GPUs (`harness/kaggle_gpu.py`; set
  `kaggle_kernel` / `kaggle_packs` to your own notebook and dataset).

Then: `py -3.10 -I runner.py --until 07:00` (or `--dry-run` first).
`RUNNING.md` has the operator's notes (usage limits, accounts, unattended
running); `setup/README.md` covers a separate Windows user.

## Continuing with the next laps

1. Read `notes/e05-playbook.md`: what the lap-2 redo taught about the physics,
   the search and the process.
2. Make a track folder for the lap (copy `tracks/e05-lap2/`, add it to
   `tracks.json`), with the lap's prefix (the runs before it) and the human
   lap as reference.
3. Run `tools/lap_setup.py` on a reference lap (a script, or the human
   telemetry in `tracks/e05-lap2/human/`) to draft the waypoints and interim
   carry targets, and settle the rules in `lap.json` before the first worker
   (its checklist lists them).
4. Set the first focus and anchor (`harness/archive.py setfocus`), start the
   runner, and steer it through `feedback.md`.

## Layout

| Path | What |
|---|---|
| `runner.py`, `runner.json` | The scheduler and its settings |
| `program.md`, `judge.md`, `librarian.md`, `planner.md` | Generic briefs (track briefs override them) |
| `harness/`, `tools/` | Scoring, archive, rules, compute; shared search tools |
| `tracks/<slug>/` | Each track: map, reference, lap rules, briefs, notes, wiki, feedback |
| `state/leads/` | Every stored lead: script and score |
| `focus.json`, `priorities.md`, `attempts.tsv` | Focus history, the judge's plan, every submission |
| `reports/`, `history/` | One report per run; older notes, boards and priorities |
| `current_best/` | Best inputs per track |
| `agents/human-*` | Hand-made base runs; the session scratch folders are not published |
| `notes/` | The E05 playbook, and general ForeverTAS physics and tool facts |

## Credits

The human E05-Endurance laps are by thoman, mufasa, Skycrafter, igntuL,
charlie, vogtek and Jsap (DELETE_CLUB). The method follows igntuL's TAS
tutorial (`reference/igntuL-tas-tutorial.txt`) and the autoresearch idea of
karpathy/autoresearch. Map files are Nadeo's, from TrackMania Nations Forever.

## Licence

MIT (`LICENSE`), for the code and documents of this repository. Map and replay
files remain their owners'.
