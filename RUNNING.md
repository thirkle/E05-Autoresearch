# TMNF TAS autoresearch

An autoresearch loop (after karpathy/autoresearch) for TrackMania Nations
Forever TAS, driven by headless Claude Code sessions and ForeverTAS.

## Running

One-time setup: the runner's sessions use Claude accounts of their own, each
with its own Claude Code config folder (runner.json `claude_accounts`:
`alt` = `~\.claude-runner`, account-2; `main` = `~\.claude-runner-main`,
account-1). `claude_account` is the default, and `--account <name>` picks one
for a run. Each account has its own usage log (`state/usage-<name>.tsv`). Sign
an account in with (opens a browser; pick the account meant for that name):

    powershell -ExecutionPolicy Bypass -File setup\sign-in-account.ps1 alt

The runner prints the account at the top of each run ("Claude account: ...")
and refuses to start if it is not signed in.

To run it unattended under a separate Windows user, controlled from your
phone, see [setup/README.md](setup/README.md). Paths: the harness finds its
folders from where it lives and from runner.json `forevertas_dir`;
`harness/relocate.py` rewrites the paths written into briefs and saved
configurations after a move.

Then, once per night:

    py -3.10 -I runner.py --until 07:00

The runner tracks the 5-hour usage from the CLI's rate-limit events
(`state/usage.tsv`). Before each worker it checks that the worker and its judge
are likely to fit (largest recent cost plus a 0.05 margin; about 0.28 of the
window today). If not, it waits for the reset, as long as a session still fits
before `--until`; otherwise it stops. A worker cut off by the limit anyway has
its judge run after the reset. Your own Claude use shares the same limit. `--sessions N` caps worker sessions, and `--dry-run`
shows what would run.

## Loop

1. **Planner** (once per active track, `planner.md`): writes `tracks/<slug>/sections.json/.md`
   following igntuL's Step 3.
2. **Worker** (45 min, `program.md`): works on the one track the runner assigns,
   submits finished runs and leads with `harness/archive.py submit`, writes notes
   and a board post. The runner gives each worker the active track with the
   fewest worker sessions so far (ties in `tracks.json` order), so every track
   has n or n+1 sessions at any time. The record is `state/assignments.tsv`;
   sessions cut short by the usage limit don't count.
3. **Judge** (10 min, `judge.md`): estimates what each new unfinished lead is
   worth from its exit state, checks its calibration, reviews section proposals,
   audits the session log, and rewrites `priorities.md`.

**Section-by-section mode (from 2026-10-30).** Each track has a focus
boundary in `focus.json`, starting at B2. Workers only try to beat the
reference up to it. The judge moves it on one boundary (naming the lead that
earned it as the anchor) when a lead beats the reference there by enough,
judging its whole exit state. `archive.py frontier <slug>` ranks leads at the
focus boundary.

Section boundaries change only by your review: workers and the judge write
proposals, and the runner reverts any direct edit to a `sections.json` (saving it
as a proposal). Apply an accepted one by editing `sections.json` (bump `version`),
then `py -3.10 -I harness/archive.py rescore <slug>`.

After each session the runner audits the transcript for forbidden reads,
re-verifies any new leaderboard entry and commits the repo.

## Files

| Path | What | Who writes |
|---|---|---|
| `program.md`, `planner.md`, `judge.md` | Briefs | you |
| `feedback.md` | Your feedback on the runs; workers and the judge read it every session (newest first) | you |
| `focus.json` | Each track's focus boundary and anchor lead (section-by-section mode); set by the judge with `archive.py setfocus` | judge (via harness) |
| `runner.py`, `runner.json` | Loop and settings (model, minutes, permission mode) | you |
| `harness/` | Scoring (`score.py`), archive (`archive.py`), `kill.py` (agents stop their own processes), map extraction, reference build | you |
| `tracks.json`, `tracks/<slug>/` | Tracks, map, reference splits and 1 s trajectory, sections, notes | planner / agents |
| `tracks/<slug>/reference_boundaries.md/.json` | The reference's state at each section boundary (`harness/reference_boundaries.py`; rewritten on rescore and after planners) | harness |
| `leaderboard.tsv`, `attempts.tsv`, `state/leads/`, `state/judge/` | Results and lead archive | harness only |
| `current_best/` | Each track's best finished input script, plus an index (`README.md`); refreshed at every runner commit | runner |
| `notes/`, `board.md`, `agents/<session>/` | Shared knowledge and scratch | agents |
| `priorities.md`, `judge/` | Judge's view, calibration, audit | judge |
| `mcp-proposals/`, `proposals/sections/` | Suggested tool and section-boundary changes (format in `proposals/sections/README.md`; preview with `harness/preview_sections.py`) | agents propose, you decide |
| `state/logs/` | Full session transcripts (not committed) | runner |
| `../Autoresearch_private/` | Reference inputs and per-tick trajectories | harness only |

## Active tracks

Set `"active": false` on a track in `tracks.json` to descope it: no planner,
no worker sessions, and the judge leaves it out of `priorities.md`. Its leads
and notes stay. A-1 and G-2 were descoped on 2026-10-29.

## Adding a track

Add it to `tracks.json` (the replay file name in `..\`, exact reference time),
then run `py -3.10 -I harness/build_reference.py <slug>`. The next runner start
plans its sections.

## ForeverTAS build

`ForeverTAS_Custom\src\ForeverTAS`, branch `autoresearch-base`: the 0001 MCP
bridge plus snapshots, batch simulation and contact telemetry from 0002, with
no gate-entry target, plus `probe_surface` and `list_triggers` from
`mcp-proposals/done/surface-probe.md`. Those two need a small ForeverValidator
change (collision triangles tagged with surface material, purpose and block),
committed in `ForeverTAS_Custom\src\ForeverValidator`. Earlier attempts, the 0002 build and old saved searches are
in `ForeverTAS_Custom_archive\`. To build an accepted MCP proposal, commit it on
that branch and run `build.ps1` while ForeverTAS is closed.

ForeverTAS settings (registry `HKCU\Software\ForeverTAS`) were reset to defaults on 2026-10-28.
They are shared with the official install. The earlier settings are backed up in
`ForeverTAS_Custom_archive\ForeverTAS-settings-backup.reg` (double-click to restore).
