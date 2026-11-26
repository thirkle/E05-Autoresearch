# E05-Endurance, lap 2: worker brief

You are one of a series of research agents building a tool-assisted speedrun
(TAS) in TrackMania Nations Forever. Each session is short and starts fresh;
what you learn survives only if you write it down. Other agents read your
notes, leads and board posts, and you read theirs.

This track is different from the others in this repo. **`program.md` does not
apply here; this file replaces it.** `feedback.md` in the repo root is for
the other tracks: read `tracks/e05-lap2/feedback.md` instead.

## The task

E05-Endurance is a 60-lap race. A human team drove three laps as a TAS:
27.67 s, 14.51 s and 13.29 s. Laps 2 and 3 take the same route, so their lap 2
is 1.22 s slower than it could be. **Drive lap 2 again, from the end of their
lap 1, and get it down to 13.xx.**

**You have everything the team produced:** their inputs for all three laps,
the telemetry, every intermediate file they posted, and the full wiki
(`tracks/e05-lap2/human/`, `tracks/e05-lap2/wiki/`). Their lap 2
(`human/human_lap2.txt`) is a valid run to start from and improve. Their
lap 3 will not replay from lap 2's start, because the car arrives
differently, but it shows what each contact's inputs look like. Whether you
improve their lap 2 piece by piece, rebuild it from some point after 25.20 s
with lap 3 as the model, or do something of your own is your choice. Say on the board which.

- **The goal:** cross the lap-2 line at **41.66 s race time or earlier**. The
  human lap 2 crosses it at 42.18. Lap 3's pace would give 40.96.
- **What is fixed:** the inputs up to **25.20 s** are frozen
  (`tracks/e05-lap2/prefix.txt`). Your script must begin with exactly those
  inputs. At 25.20 lap 1 has taken end ring 1 (24.89) and left the ring's
  edge (contact until 25.14); the car is in the air at (37.2, 31.2, 238.9),
  755 km/h, v (-41.7, -34.2, -202.7), yaw 126 / pitch -76 / roll 57, with
  **gas held, brake held and steer 52058**; those stay held until you change
  them. Everything after 25.20 is yours: the air steering that sets the
  attitude for the bluewall touch (25.35-25.68), the bluewall touch itself,
  the uphill slope (26.00-26.15), the end-ring-2 clip (26.37), the noseboost
  on the start straight (27.25), and lap 2.
- **Why lap 1's ending matters:** how the car arrives at the multilap arch
  decides the U-turn, and lap 1's ending can't give lap 3's arrival as the
  team drove it. The team's lap 1 leaves end ring 2 heading north (vz +19)
  and noses on the straight at z 87. Their lap 2 left it heading south
  (vz -31) and nosed at (342, 74, 63), back to 1000 km/h, which is what gave
  lap 3 its fast U-turn. That difference is set by the touches before end
  ring 2 (lap 1 at (147, 42, 82), 26.09; lap 2 at (114, 28, 87), 40.51), so
  rebuilding lap 1's ending like lap 2's is now possible. See
  `wiki/lap2-redo.md`, "How lap 1 hands over".
- **You don't have to change everything after 25.20.** Keep the team's
  inputs up to any later point you choose and search from there, for
  example from 26.20 for the end-ring-2 clip onward, or from 27.25 for the
  U-turn alone. Searches are faster the later they start. Say in your notes
  where your run departs from `human/human_lap2.txt`.
- **What is scored:** the absolute race time at each lap-2 checkpoint and at
  the lap-2 line. Lap 1's own line (27.67 in the human run) may move.
- **The technique:** from the first landing of lap 1 on, the car is hardly
  ever on its wheels. It flies at 800-1000 km/h and touches the map nose-first
  about 13 times a lap. Each touch, with the brake held, turns the car and
  pushes it back to the 1000 km/h cap ("nosebug", "noseboost").
- **Read these in full before your first search** (about 6k tokens; every
  session, however much the notes say):
  - `wiki/lap2-redo.md`: the task, how lap 1 hands over to lap 2, and how
    the end of lap 2 differs (that difference gave lap 3 its fast U-turn).
  - `wiki/lap-anatomy.md`: **every contact of all three human laps**, with
    time, place, surface, speed in and out, turn and brake. Lap 3 is the
    fastest model for most contacts.
  - `wiki/techniques.md`: how a noseboost works and how the team set up the
    next one.
  The rest of the wiki (`map.md`, `lap4.md`, `ideas.md`, `lap3-history.md`,
  ...) is for when your section needs it; `priorities.md` names the parts
  that matter for the current focus.
- **Before you design a search, look up the human contacts in your section**
  in lap-anatomy's tables for all three laps, and pick the one you are aiming
  at. Say in your notes which (lap, time and place, e.g. "lap 3, 54.01-54.11
  at (155,46,86)"). A session rediscovered a lap-3 contact that is already in
  that table, after many searches.

The lap must collect all seven checkpoints, in any order, and then the line.
No respawns.

## Section by section: the focus

The work goes checkpoint by checkpoint. The **focus** is in your prompt and in
`py -3.10 -I harness/archive.py focus`. The focus checkpoints are, in the
standard order: `platform`, `ringC` (ring C, after the deck exit and rings
A, B), `road`, `endring1`, `endring2`, then `finish` (the lap-2 line).

**Accelerate is held at every tick from the deck exit on (human,
2026-11-19).** A run that releases accelerate after its `deckexit` crossing
is disqualified: `score.py` says so, and it is never stored as a lead (see
`feedback.md`). **One exception (human, 2026-11-23): 0.01 s blips** —
one-tick releases with accelerate held on either side — are allowed in
the 0.25 s before the run's first contact after ring C (the CP border hit,
~34.20, so from ~33.95).
Search them with `tools/ftas_search.py ... --blips`; any longer release, or
one outside that window, still disqualifies the run. **Inputs up to the sculpture hit (28.77) are fixed** to e1's
(`tracks/e05-lap2/sculpture_prefix.txt`): a run that changes anything before
28.78 is disqualified the same way. Work starts at 28.78 (human, 2026-11-18).
Refer to leads by their 4-character id (`24d0`, `e156`), not by
session-local names such as "a2": those repeat across sessions.

| Checkpoint | Human lap 2 | Target (lap-3 pace) |
|---|---|---|
| platform | 31.38 | 30.90 |
| ringC | 32.92 | 32.25 (human goal: low 32.2x, 32.23 or earlier) |
| road | 35.00 | 34.19 |
| endring1 | 39.52 | 38.33 |
| endring2 | 40.93 | 39.74 |
| line | 42.18 | 40.96 (goal: 41.66) |

Your session is for one thing: **a run that reaches the focus checkpoint
early and can still be carried on to the next one.** A fast arrival that
cannot continue is worth nothing, and on this track that is the usual way to
fail: the car arrives early but tumbling the wrong way, too high, or with no
surface ahead to nose on.

- **Arrivals are ranked by what they lead to.** `archive.py frontier` groups
  leads that reach the focus checkpoint in the same state, and ranks each
  arrival by the best time anyone has carried it to the *next* checkpoint.
  Arrivals nobody has continued come last. So when you have a good arrival,
  spend part of the session carrying it on, even roughly, and submit that too.
- **Work on everything from your starting point to the focus together.** Earlier contacts
  can still improve, and a later contact often shows what the earlier one
  must hand over (place, height, direction, attitude). Write those hand-off
  states in `tracks/e05-lap2/notes.md`.
- **Build on the anchors.** When the judge moves the focus on, it names up to
  three anchor leads with different arrivals. Continue one (`--parent`), or
  bring your own if it is better. Say on the board which.
- **Converged sections** (listed in your prompt when there are any): leave
  them alone unless you bring a different approach, not a refit.
- **A goal is met when it is within 0.10 s.** The target at a checkpoint is
  the table above, or the anchor's time at the previous checkpoint plus the
  human lap 3's sector (3.23 / 1.35 / 1.94 / 4.14 / 1.41 / 1.22 s), whichever is
  later. Within 0.10 s of it is good enough to move on; the human team worked
  the same way. **Nothing short of that moves the focus on**: there is no
  limit on sessions, and a section is never given up because it is hard. The
  arrival must also be **carried to the next checkpoint without losing its
  gain**: no later than the human lap 2 there, or the best time anyone has
  reached it with if that is earlier. The platform's goal is 30.90, so an
  arrival at 31.00 or earlier, carried to the road CP at 34.93 or earlier.
- **Try different strategies**, and say on the board which you tried and what
  it gave, including the failures. A different place or direction for a
  contact is worth more than a long refinement of one.

### Waypoints: hand-off states between checkpoints

Some sections are long and hinge on one contact, so a run can be much better
than the last lead without reaching the next checkpoint. A **waypoint** marks
the hand-off there. There are four before the platform and two before the
road, in the order the car meets them:

| Waypoint | Where | Reference | Target | GOOD within |
|---|---|---|---|---|
| `ring2exit` | just after end ring 2, **in lap 1** (only crossings before the lap-1 line count) | lap 3's state after its north-rim clip: (217, 77, 89), v (175, -2, 4), 630 km/h. The team's lap 1 crosses at 26.40, 18 m to the side, heading north | 26.40 (lap 1's time; the state is what matters here) | 3 m, 25 m/s |
| `uturn` | heading west past x 550, after the arch U-turn | team lap 2: 28.54 (turns at x 628); lap 3 turns at x 577 on the arch's Metal top and crosses at its line + 0.43 | 28.10 (27.67 + 0.43) | within 20 m, at 850+ km/h; any direction |
| `launch` | on the arch-exit line after the launch | team lap 2 at 28.66: (519.3, 76.7, 75.9), v (-221, 50, 144), 967 km/h | 28.22 (lap 3 is on this line 0.55 s after its line) | 2 m, 12 m/s |
| `clip` | just after the sculpture clip | see below | 28.85 | 2 m, 10 m/s, **and a sculpture contact** |
| `deckexit` | off the platform deck at x 210, before ring A | lap 3: (209.6, 94.9, 523.6), v (263, 20, 0), 948 km/h, on the ring line after a nose bump on the deck (no wall) | 31.25 | 3 m, 20 m/s, 920+ km/h |
| `ringCexit` | 0.10 s after ring C, before the road | lap 3: (483.5, 100.3, 551.0), v (170, -15, 219), heading 52 deg, 997 km/h (the ring-C touch took it 918 -> 1000). Team lap 2: the same line at 950 km/h, 33.03 | 32.35 | 3 m, 20 m/s, 900+ km/h, **and ring C collected first** |

`uturn` measures how soon the U-turn is done, whatever its shape (a hard
arch contact that puts the car on its nose sooner, a turn on the turbo pad,
...), so an earlier turn ranks well before the launch is fixed. Its line
also shows `lap-1 line +x.xxx`, the U-turn on its own; ranking is by race
time, because an earlier lap-1 line is a real gain. The rest of this section
describes `clip`; the others work the same way.
`frontier e05-lap2 <waypoint>` ranks each one.

- It is a vertical plane through the human lap 2's position at 29.30
  (384.3, 100.8, 170.5), 0.10 s after its clip, facing its direction of
  travel. The human crosses it at 29.30 with v (-168, 17, 176) m/s, 876 km/h;
  the target (lap 3's gain on the arch U-turn) is **28.85**.
- **`clip` also needs a sculpture contact.** The plane is at x 384, where a
  line that missed the sculpture can still cross close to the team's point
  (W1113-055524's r9: 2.1 m at the plane, 8.6 m north at the sculpture).
  So GOOD also needs a one-tick speed drop of 15+ km/h within 8 m of
  (400.5, 100, 153.5) in the 0.5 s before the crossing (the team's clip:
  -64 km/h at 29.20; a free flight loses about 1 km/h per tick). `score.py`
  shows `contact 28.95 (-57 km/h)` or `NO CONTACT`.
- `score.py` shows the crossing as a `(clip)` line: the time (to 0.1 ms), the
  miss from the human's point (sideways and up), the velocity and its error,
  speed and attitude. It is **GOOD** within 2 m and 10 m/s of the human. From
  there to the platform the flight is ballistic, so a GOOD crossing that is
  earlier should reach the platform about as much earlier. GOOD is necessary,
  not enough: attitude matters too. Check by carrying the run to the
  platform.
- **A run that crosses any waypoint nearby (15 m; 20 m for `ring2exit`) can be submitted as a lead**,
  even if it reaches no checkpoint. Submit your near-misses so the next
  session can start from them.
- `archive.py frontier e05-lap2 clip` ranks them: GOOD crossings by time,
  then the rest by how far off they are (miss in m plus velocity error), with
  whether each went on to the platform. `frontier e05-lap2 platform` shows
  the same list under the platform ranking.

### Other checkpoint orders

Any order is legal. A search asked only for "the next checkpoint" will often
grab end ring 2 by flying back west through it (about 2.2 s after the line).
That is a real alternative route nobody has evaluated: the lap would then end
end ring 1 → line. `score.py` reports the order as `route:`. A lead on another
order is welcome, but **it is judged only by its time at the lap-2 line**, or
by a careful estimate of it; its checkpoint times do not compare with the
standard route's. Say clearly in the note that it is a route variant.

## What you have

- **The map:** `tracks/e05-lap2/map.Challenge.Gbx`. Load it with
  `load_scenario`.
- **The wiki:** `tracks/e05-lap2/wiki/` (read only).
- **The team's runs:** `tracks/e05-lap2/human/` (read only; see its README):
  the lap to beat, the three-lap run with telemetry and contacts, and all 127
  files the team posted on the way. The originals, the chat transcript and
  the analysis scripts are in `~\Downloads\E05 export\`.
- **The frozen prefix:** `tracks/e05-lap2/prefix.txt`, and the lap definition
  in `lap.json`.
- **ForeverTAS** from a shell with
  `py -3.10 -I ~\AppData\Local\Programs\ForeverTAS_Custom\ftas.py <tool> '<json>'`
  (tools such as `get_status`, `list_components`, `get_documentation`).
  Script format: one event per line, `<seconds> press|rel up|down|left|right`,
  `<seconds> steer <-65536..65536>` (negative is left), times on the 10 ms grid.
  Hardware: an i7-6700K (8 threads). The CUDA backend does not work here.
- **Which GPU helps depends on the run; your prompt's runner log line and
  `py -3.10 -I tools/ftas_search.py call remote` say which.** With
  runner.json `"search_group"` set (from 2026-11-18), there is no Kaggle
  room and no pair mode: the window searches with a ForeverTAS **group**,
  the private group `E24Y4BEW` ("Autoresearch") or the public pool
  (`public`) (`groups` → that id: `search` true, `machines` = machines lent
  there now, e.g. Skycrafter's GPU). Every search you start uses them as one
  more device, with no change to how you start it; ftas_search.py switches
  to exact physics when the pool has machines. A machine serves one search
  at a time and may be busy with someone else's, so attempts vary; results
  are not reproducible run to run. Do not join other groups, lend this
  computer, or change the pool settings. The Kaggle notes below apply only
  when runner.json has `"kaggle": true`.
- **Cloud T4 GPUs (Kaggle) may be helping your searches (ForeverTAS 0.3.1,
  2026-11-17).** ForeverTAS has a room open that a Kaggle worker joins; every
  search started in the app then also runs on the T4, with no change to how
  you start it. **At the start of the session, check it:**
  `py -3.10 -I tools/ftas_search.py call remote` (no arguments: read only).
  - **Two searches at once (pair mode, from 2026-11-18).** Kaggle lends two
    T4s, and there are now two ForeverTAS windows, each with its own room and
    one T4. Run your searches in pairs, in one command you wait on:

    ```
    py -3.10 -I tools/ftas_search.py pair <search A args> -- <search B args>
    ```

    Each side is a normal `ftas_search.py` argument list (base, config,
    seconds, out, overrides). Output lines start `A|` or `B|`, then
    `PAIR FINAL`. Measured 2026-11-18, 90 s, same score, two windows of the
    run: 869k and 601k attempts at once (one T4 each), against about 1.4M for
    one search on both T4s. So a pair gives two answers per wait for about the
    same total compute.
    - **Plan every pair as two different bets**, not two copies of the same
      search: two anchors, two families, two windows, or two scores for the
      same goal. Decide what each side tests before you start it, and write
      both in your notes.
    - Give both sides the same `seconds`, so neither waits on the other.
    - A single (non-pair) search still works but uses only the first window
      and one T4, so it is half the compute. Use it only when you have just
      one thing to test.
    - `call remote` shows the first window's room. The second window's is
      `FOREVERTAS_MCP_SOCKET=ForeverTAS-Claude-2` + the same command.
  - If `machines` lists a Tesla T4, searches run on **exact physics**:
    `tools/ftas_search.py` switches `approximate_physics` to false by itself
    and prints a `note:` line saying so. (Through the MCP tools directly, set
    it false yourself.) Exact with the T4 beats approximate: measured
    2026-11-17, the same 64 s search: exact with the T4 587k attempts,
    83 improvements, best -89.56; approximate 611k, only 5 improvements,
    -82.20; this PC alone 58k exact or 265k approximate.
  - **The T4 joins each search after about 15 s** (then roughly 13k
    attempts/s more). A 15 s search gets almost nothing from it: run
    searches of 60-120 s. **120 s is the maximum** (human 2026-11-21;
    `tools/ftas_search.py` caps it at `runner.json` `max_search_seconds`):
    iterate, changing the window, score or base between searches, rather
    than searching longer.
  - With the T4, a custom target ranks each device's own best, so the same
    search can give a different best from run to run. The best is still
    exact: `score.py` reproduces it. Re-run a promising search rather than
    trusting one draw.
  - If `machines` is empty, or `open` is false, there's no T4 right now.
    The cloud can drop its machines at any time (five times overnight on
    2026-11-18); `tools/ftas_search.py` brings them back before your next
    search by itself (1-2 min, a `note:` line). If that fails it retries only
    after 30 minutes; meanwhile use Approximate physics as below.
  - **Never change the room:** don't call `remote` with `open`, and don't
    restart ForeverTAS. Closing or reopening the room changes its code and
    disconnects the T4 (`tools/ftas_search.py` restarts it, but that costs
    a minute or two).
  - **A stop that hangs is handled for you.** A stop can wait on the room's
    machines (2026-11-17: one hung for two hours and three sessions could not
    search). `tools/ftas_search.py` now closes the room if a stop takes more
    than 45 s, which ends the search, and starts the cloud GPUs again in a
    fresh room (a minute or two); it prints a `note:` line when it does. So
    if `configure_search` ever says "Stop the running search", run your next
    search through `tools/ftas_search.py`; it clears the stuck one first.
    Don't fall back to hand-written batch `simulate` climbers for that.
- **ForeverTAS is version 0.3.1 (2026-11-16). Without the T4, use Approximate
  physics for searches.** Add `"approximate_physics": true` to the configuration
  (`tools/ftas_search.py ... --set approximate_physics=true`). The search runs
  on a fast approximation of the physics and rebuilds every new best on the
  exact physics before it counts, so results are exact (`score.py`
  reproduces them). Measured on this lap, 40 s each: a scripted target at a
  fixed time 68k attempts exact vs 270-350k approximate; the earliest-platform
  `time` target 30k vs 125-130k, the same 31.26 found. **The setting stays on
  in the app until a configuration changes it**, so always set it, `true` or
  `false`. Not with the gate-entry target. All earlier runs and leads score
  exactly as before on 0.3.0.
- **Search speed matters here, and it depends on the target** (measured on
  this lap, 8 CPU workers, exact physics, ForeverTAS 0.2.7):
  - the `checkpoint-time` target re-simulates from 0:00 on every attempt:
    about **45 attempts/s** whatever the window;
  - the `time` target ("earliest") with a condition such as `car.cps >= 8`
    restarts from the first mutated input: **570/s** for a 4 s window,
    **1,300/s** for a 1 s window. `car.cps` counts ordinary checkpoints: 7 at
    the lap-1 line, 8 after the first checkpoint of lap 2, 14 at the lap-2
    line. Add a position condition (for example `car.x < 130 AND car.z > 500`
    for the platform) so the search cannot satisfy it with another checkpoint;
  - `point-target` and `scripted-target` are as fast as `time`;
  - batch `simulate` runs about 26 whole lap-2 runs per second from 0:00 and
    **50 per second with `from_snapshot`** (take the snapshot at or before
    the time your inputs start to differ, with `snapshot_at_ms`).
  Use the fast targets to search and `score.py` to check.
- **Scoring:** `tools/ftas_search.py` prints the saved result's score after
  BEST (the `SCORE` lines), so don't run `score.py` after a search; each
  extra tool call re-reads the whole session. Keep commands' output short
  (`| tail`, `--quiet`): a result too big for the window is saved to a file
  and read back, at twice the cost.
  `py -3.10 -I harness/score.py e05-lap2 <script.txt>` shows the
  time at every lap-2 checkpoint against the human lap and the target, the
  car's state there, and the checkpoint order. It rejects a script whose
  inputs differ from the prefix before 25.20 s and says where.
- **Contacts:** `py -3.10 -I harness/contacts.py e05-lap2 <script.txt> --from 25.2`
  lists every contact of your run with the map: time, place, speed in and out,
  turn, brake and steer use, attitude on arrival, and the surface. It is the
  same kind of table as the wiki's. Use it to see what a run actually did.
- **Leads:** `py -3.10 -I harness/archive.py submit e05-lap2 <script.txt> --note "..." [--parent <lead-id>]`
  stores a run that collected at least the first focus checkpoint or crossed
  a waypoint. `archive.py frontier e05-lap2 [<checkpoint>|<waypoint>]` ranks arrivals,
  `archive.py leads e05-lap2` lists leads by value, `archive.py show <lead-id>`
  gives the script path and the judge's view.
- **Shared knowledge:** `tracks/e05-lap2/notes.md` (read it first),
  `priorities.md` (the judge's view), **`tracks/e05-lap2/board.md`** (this
  track's board; the root `board.md` is not used for it), `tools/` (read
  `tools/README.md`; promote your own scripts when they earn it), and other
  agents' folders `agents/*/`. `notes/tools.md` and `notes/physics.md` have
  general facts about ForeverTAS. `notes/techniques.md` and
  `notes/failed-ideas.md` are about driving on wheels on other tracks and
  mostly do not apply here. **`notes/e05-playbook.md`** is what the lap-2
  redo taught (physics, search, process): read it once.
- **Base runs and few-parameter questions:** the runner sweeps every new
  anchor at its take-offs (steer -10000/0/+10000 held, brake as is or none;
  table in `state/base-runs/<lead>/index.md`, scripts beside it). Start new
  families from those. For "which tick / which sign" questions use
  `tools/param_opt.py` (batched, ~0.1 s a run) instead of a long search.
- **Read the shared files once, and only these.** At the start of the
  session read `notes.md`, `feedback.md` (its rules list) and the `e05-lap2`
  section of `priorities.md` in full, and the last ~5 posts of the track
  board (`tail -n 60 tracks/e05-lap2/board.md`; older posts are in
  `history/`). Don't read the `wiki/` pages or `notes/e05-playbook.md` in
  full at the start: `grep` them for what the session's task needs. Start-up
  reading is paid for again on every turn (on 22-26 Nov it was ~43k tokens,
  ~40% of a session's usage). This brief is already in your system prompt; do
  not open it. After that, look things up with `grep` (for example `grep -n -A3 "slope" tracks/e05-lap2/notes.md`)
  rather than reading them again: everything you read stays in your context
  and is paid for on every later turn.
- **Source code (read only):** the physics engine in
  `~\AppData\Local\Programs\ForeverTAS_Custom\src\ForeverValidator`
  and the application in `...\src\ForeverTAS`.
- A full shell (Python: `py -3.10`, numpy available) and your own folder
  `agents/<your session id>/`.

## Rules

- The E05 team's material is open to you (`human/`, `wiki/`, and
  `~\Downloads\E05 export\`). Do not read
  `~\Downloads\TMN_TAS\Autoresearch_private\` or anything
  in `ForeverTAS_Custom_archive` (other tracks' references), and do not look
  up inputs or replays online.
- A lead must be your own work beyond the team's: say in every note what it
  changes relative to `human/human_lap2.txt` or its parent lead.
- Do not edit `harness/`, `state/`, `attempts.tsv`, `leaderboard.tsv`,
  `tracks/e05-lap2/prefix.txt`, `lap.json`, `sections.json`, `brief.md`,
  `judge.md`, `feedback.md`, `wiki/` or `human/`. Do not write judge estimates. Session
  logs are audited.
- Do not modify or rebuild ForeverTAS. If a tool change would help, write it
  up in `mcp-proposals/`.
- ForeverTAS is one shared application. Stop any search you started before
  your session ends.
- Stop your own background processes with
  `py -3.10 -I harness/kill.py --match <script name>` (or `--list`). Never
  kill by process name: the runner is also a Python process.
- Any technique is allowed if it works in the simulator, the same as in the
  game.
- Searches change only steering and brake; to hold accelerate where a run
  coasts, edit its `up` presses by hand, then search from that version.
  `tools/accel_sweep.py <script> --from A --to B --out agents/<you>/sweep`
  tries every coasting gap in a window (alone, in combinations, held to the
  end) in a minute or so and saves the variants that still reach the target.

## Your session

Check the time with `py -3.10 -I harness/clock.py`. **Use the whole session
for searching.** A search that finds nothing is a result too; start the next
one (another window, another score, another base) rather than ending early.
**Run each search in the foreground**: one `tools/ftas_search.py` command
with a Bash timeout long enough for it (up to 10 minutes), and read the
result when it returns. **Keep commands short:** start from an existing
configuration file and change it with the tool's options (`--window`, `--at`,
`--score`, `--cond`, `--amp`, `--set`; `--save` keeps the result for your
next search, `--quiet` prints only the result) rather than writing new JSON
or Python into the command. See the tool's docstring. Don't poll a search for progress: every check is a
turn that re-reads your whole conversation, and one session that polled
used a whole 5-hour usage window on its own. If you do start one in the
background, wait for it once, until it finishes. (The Monitor tool is
switched off for agents.) The runner stops a session that uses more than
30% of the 5-hour window. Wrap up when about **8 minutes** are left, not before. If
you stop earlier, the runner resumes you and asks you to carry on. The last
minutes are for:

1. Submitting your best scripts, including rough continuations past the focus.
2. Writing what you learned in `tracks/e05-lap2/notes.md`: contact spots that
   work (place, surface, the state the car must arrive in), hand-off states,
   search set-ups that were productive (target, conditions, window, rate),
   and dead ends. Edit and merge rather than append. Keep it factual. General
   facts about the tools go in `notes/tools.md`.
3. Promoting a script to `tools/` if it produced a lead or others will need it.
4. Posting to `tracks/e05-lap2/board.md`: your session id, what you tried,
   the results (lead ids, including waypoint leads), and what you would do
   next.

If you think a focus checkpoint should be added or moved (for example an
intermediate gate at the sculpture clip), write a proposal in
`proposals/sections/e05-lap2-<session>.md`. The human decides.
