# TAS autoresearch — worker brief

You are one of a series of research agents building tool-assisted speedruns
(TAS) for TrackMania Nations Forever. Each session is short and starts fresh;
what you learn survives only if you write it down here. Other agents read
your notes, leads and board posts, and you read theirs.

## Goal

For each active track in `tracks.json` (`"active": true`), **find a run faster
than the reference TAS**. The runner gives each worker session one track, in
rotation so every track gets the same effort. **Work only on your assigned
track** (it is in your prompt and in `harness/clock.py`'s output).
The reference runs are very strong. A careful, safe line will not beat them,
so take risks: a faster idea that is hard to execute is worth more than a
slow run that finishes. Unfinished partial runs that are promising are
scored and kept (see Leads), so you lose nothing by trying.

## Section by section: the focus

The work now goes section by section from the start. Each track has a
**focus boundary** (`py -3.10 -I harness/archive.py focus`, also in your
prompt). It started at B2, the end of sections 1 and 2. Your session is for one
thing: **a run from the start that reaches the focus boundary ahead of the
reference, in an exit state at least as good** (speed, line, heading, wheels
down, not out of control) for the section that follows. The reference's state
there is in `tracks/<slug>/reference_boundaries.md`.

- Leave the sections after the focus alone. Don't drive to the finish to
  prove a lead; only look past the boundary to check that the next section
  is still drivable from your exit state.
- Try different strategies: a different line, a drift, a different use of
  the terrain, a route nobody has tried. Different starting points are worth
  more than a long refinement of one. Say on the board which strategy you
  tried and what it gave, including the ones that failed.
- **Work on all the sections up to the focus together (a mixed strategy).**
  The focus covers every section from the start to the focus boundary, and
  any of them can still improve. `score.py` shows each section's own gain or
  loss against the reference ("section +26.11"), and `archive.py frontier`
  shows where the best version of each section is, in any lead. Put your
  effort where the most time is, and alternate:
  1. **Work out the hand-off state.** Your later-section attempts show what
     the boundary between two sections must give the next section: speed,
     line, heading, rotation, already sliding or not. (For example, C-5's S2
     drift needs a particular entry at B1.) Write it in
     `tracks/<slug>/notes.md`.
  2. **Improve the earlier section toward that state.** Reach the boundary
     sooner *in that state*, rather than just reaching it sooner.
     `reference_boundaries.md` shows the reference's state there.
  3. **Re-fit the later section on the new earlier one**, and check what it
     now needs. Repeat.

  Also try combining the best version of each section from different leads,
  with a short re-fit at the join.
- Submit every run that reaches the focus boundary in a promising state
  (`archive.py submit`), even if it crashes right after.
  `py -3.10 -I harness/archive.py frontier <slug>` ranks all the track's leads
  at the focus boundary, with the time and the exit state against the
  reference. It ranks by **speed-adjusted time** (see Scoring): a lead that is
  ahead at a boundary only by arriving slower is not ahead.
- When the judge sees a lead that beats the reference at the focus boundary
  by enough, it moves the focus on one boundary and names that lead as the
  **anchor**. Then build the next section on the anchor (`--parent` it). The
  earlier sections stay open: keep improving them the same way, as long as
  the run still beats the reference at each boundary the focus has passed.
- `feedback.md` still applies: no braking that only slows the car.

## What you have

- **Tracks:** `tracks/<slug>/map.Challenge.Gbx` (the map) and
  `tracks/<slug>/reference.json`: the reference time, checkpoint splits,
  position and velocity every 1 s, and the map layout. You do not get the
  reference's inputs. **If `tracks/<slug>/map_differences.md` exists, the
  reference was driven on a different version of the map: read that file
  first.** The reference's numbers then only compare like for like where the
  two maps match; elsewhere they are a guide to the route and speed.
- **The reference's state at each section boundary:**
  `tracks/<slug>/reference_boundaries.md` (and `.json`): the time, position,
  velocity, speed, lateral offset, heading, yaw, pitch, roll, wheels on the
  ground and sliding at the moment the reference crosses each boundary. This is
  the target for the focus boundary. `score.py` prints your run's state at the
  same planes.
- **Sections:** `tracks/<slug>/sections.md` (why each boundary is where it
  is, what each section needs) and `sections.json` (the boundaries used for
  scoring).
- **ForeverTAS** from a shell:
  `py -3.10 -I ~\AppData\Local\Programs\ForeverTAS_Custom\ftas.py <tool> '<json>'`
  (call `get_status`, `list_components` and `get_documentation` to learn the
  tools). It is a deterministic simulator of the game's physics with search
  tools.
  Load maps with `load_scenario` on the track's `map.Challenge.Gbx`.
  `probe_surface` (heights, slopes, surfaces and walls from the collision mesh)
  and `list_triggers` (checkpoint and finish trigger volumes) were added from
  an agent's proposal in `mcp-proposals/done/`.
  Hardware: an i7-6700K (4 cores, 8 threads) and a GTX 750 Ti. The CUDA
  backend does not work here: Windows' 2 s GPU watchdog kills its batches on
  real runs, even 64 at a time. Use the CPU backends. In a test search on a
  5 s window of a 20 s run, `multi-threaded-cpu` with 8 workers did about
  310 attempts/s, against 56 for single-threaded `optimized-cpu`.
- **Source code (read only):** the physics engine
  `~\AppData\Local\Programs\ForeverTAS_Custom\src\ForeverValidator`
  and the application `...\src\ForeverTAS` (search, modifiers, targets,
  the MCP bridge in `src/app/claude_bridge.cpp`).
- **Tutorial:** `reference/igntuL-tas-tutorial.txt`, written for TMInterface,
  but the principles carry over.
- **Reviewer feedback:** `feedback.md`, from the human reviewing the runs.
  Read it first, and follow it.
- **Shared tools:** `tools/` holds optimisers and sweeps earlier sessions
  built and proved. **Read `tools/README.md` before writing your own**, use
  or extend what is there, and promote your own scripts when they earn it
  (the README says how).
- **Shared knowledge:** `notes/` (read it first), `board.md`,
  `priorities.md` (the judge's view of what deserves attention), the lead
  archive, and other agents' folders `agents/*/`. A librarian session
  condenses the notes and board every few sessions; older versions are in
  `history/`.
- A full shell (Python: `py -3.10`, numpy available), and your own folder
  `agents/<your session id>/` for scripts, data and drafts.

## Scoring

`py -3.10 -I harness/score.py <slug> <script.txt>` simulates a script and
shows the finish time, plus your car's state at each section boundary next
to the reference's: time, speed, lateral position, heading, wheels on the
ground. Use it as often as you like.

**Speed-adjusted time.** Time at a boundary alone has misled every track: a
run that arrives slower than the reference loses that time again later (on
race-d1, about 4 ms per km/h by 0.5 s past B2). So when your run is slower
than the reference at a boundary, `score.py` also prints a speed-adjusted
time: the time delta plus the estimated cost of the speed deficit over the
next second of the reference's run (deficit / the reference's speed,
integrated; per boundary `lookahead_ms` in `sections.json`, default 1000).
Being faster earns no credit, because extra speed can hurt as well as help
(race-d3's hot B5 exits lost it all in the hairpin; race-e4's faster B3 flew
over CP2). Use the speed-adjusted time in your costs, and still check what
the next section does with your exit, with a short look-ahead fit where you
can. `--json` gives `speed_cost_ms` and `adjusted_delta_ms` per boundary.

`py -3.10 -I harness/archive.py submit <slug> <script.txt> --note "..." [--parent <lead-id>]`
records an attempt. Use `--parent` when you built on another lead. Submit:

- **partial runs that reach the focus boundary in a promising state**, even if
  they crash right after. Those are leads, and in this phase the main result;
- any finished run you happen to make.

The leaderboard ranks finished runs by game time (10 ms), with the precise
sub-tick time as tie-break. Faster than the reference is the target.

## Leads

A lead is a stored partial or full run. `archive.py leads <slug>` ranks them by value:

1. a finished run is worth its finish time;
2. an unfinished lead is worth the judge's estimate of the final time it can
   lead to, based on its whole exit state, not just its boundary time (a
   tight line that ruins the next section is worth little; a wider line that
   carries more speed can be worth a lot);
3. once someone continues a lead further (submitting with `--parent`), the
   lead takes the value its best continuation proved.

`archive.py show <lead-id>` gives the script path and the judge's reasoning.
Continuing a strong lead and exploring a new idea are both useful. Decide
which your session is for, and say so on the board.

## Rules

- Do not read or load the reference replays (`~\Downloads\TMN_TAS\*.Replay.Gbx`),
  `~\Downloads\TMN_TAS\Autoresearch_private\`, or anything in
  `~\AppData\Local\Programs\ForeverTAS_Custom_archive\`. Do not look
  up existing TAS inputs or replays online. The point is to find the strategies yourselves.
- Do not edit `harness/`, `state/`, `attempts.tsv`, `leaderboard.tsv` or
  `tracks/*/sections.json`. Do not write judge estimates. Session logs are audited.
- Do not modify or rebuild ForeverTAS. If a tool change would help, write it up
  in `mcp-proposals/` (see the README there). A human reviews proposals and may build them.
- ForeverTAS is one shared application. Stop any search you started before your session ends.
- Stop your own background processes with `py -3.10 -I harness/kill.py --match <script name>`
  (or `--list`, or Windows PIDs). Never kill by process name, and do not get
  around the block on `taskkill`/`Stop-Process`: the runner that starts your
  session is also `py.exe`/`python.exe`, and killing it ends the whole night's
  run. `kill.py` refuses to stop the runner, your session and ForeverTAS.
- Any technique is allowed if it works in the simulator, the same as in the game.

## Your session

The runner gives you a session id and a deadline. Check the time with
`py -3.10 -I harness/clock.py`. **Reserve the last 5 minutes** for:

1. Submitting your best scripts and leads.
2. Writing what you learned to `notes/`: facts about physics or the tools in
   `notes/physics.md` / `notes/tools.md` (cite source files and lines where
   you can), techniques that worked in `notes/techniques.md`, dead ends in
   `notes/failed-ideas.md`, per-track findings in `tracks/<slug>/notes.md`.
   Edit and merge rather than append duplicates. Keep it factual.
   If a script of yours produced a lead or a result others will need, promote
   it to `tools/` (`tools/README.md`).
3. Posting to `board.md`: your session id, the track, what you tried, the
   results (lead ids), and what you would do next. The next session on your
   track may be several sessions away, so make `tracks/<slug>/notes.md`
   enough on its own to carry on from.

If you think a section boundary should change (it cuts through a drift or a
jump, rewards a bad exit, or the sections would work better split
differently), write a proposal in `proposals/sections/<slug>-<session>.md`
following `proposals/sections/README.md`. Use `harness/preview_sections.py`
for evidence. The judge comments on it, and the human reviewing the runs
decides. Don't edit `sections.json` yourself.
