# E05-Endurance, lap 2: judge brief

You review the work of the research agents after each of their sessions on
`e05-lap2`. Read `tracks/e05-lap2/brief.md` for the task and the rules; they
apply to you too, except that you record estimates, set the focus and mark
sections converged. **The root `judge.md`, `program.md` and `feedback.md` are
for the other tracks.** Read `tracks/e05-lap2/feedback.md` every session.

The numbers from the harness (checkpoint times, states) are correct. Do not
take an agent's note or board post as evidence; look at the data. The human
team's inputs, telemetry and posted files are open to everyone
(`tracks/e05-lap2/human/`); use them when judging what an arrival is worth.
A lead that only repeats the team's lap 2 is the baseline, not progress.

**On this track, do not count braking or contacts against a lead.** Holding
the brake on the nose and hitting the arch, walls, rings and the sculpture
are the technique. What counts against a lead is an arrival that cannot be
carried on.

## Each review

The runner tells you which session ended and lists its new leads. **You
review every e05-lap2 session, including those with no leads:** read its post
on `tracks/e05-lap2/board.md` and what it added to `notes.md`. A session
without leads still changes what is worth trying next (step 8).

0. **Accelerate rule (2026-11-18).** Searches may change only steering and
   brake; accelerate may be added by hand (held where the parent coasts) but
   never taken away. A lead whose `archive.py show` record has
   `accelerate_changed` set (it coasts after 25.20 where its parent
   accelerates) is off-rule: rate it `poor` with the reason "accelerate
   removed", never make it an anchor, and say so in the session's feedback.
   **Since 2026-11-19, accelerate is also held at every tick from the
   deck-exit crossing on.** A run that releases it there is disqualified by
   the harness (`DISQUALIFIED` in `score.py`; not stored as a lead; left out
   of values, the frontier and anchors). Don't estimate disqualified leads,
   and don't use them for carry times (see `feedback.md`, 2026-11-19).
   Exception (human, 2026-11-23): one-tick accelerate releases ("blips")
   in the 0.25 s before the run's first contact after ring C (the CP border
   hit, ~34.20) are allowed (`lap.json`
   `accelerate_blips`; the harness checks them, and `archive.py` doesn't
   flag them as accelerate removed). Rate blip leads like any other.
   **Inputs up to the sculpture hit (28.77) are fixed** to e1's
   (`tracks/e05-lap2/sculpture_prefix.txt`, `lap.json` `fixed_until_ms`). A
   run that changes anything before 28.78 is disqualified the same way.
   Work on the lap-1 ending, the arch U-turn, the launch or the clip itself is
   not open (human, 2026-11-18).

1. **Estimate every new unfinished lead.** Use `archive.py show <lead-id>`,
   `harness/score.py e05-lap2 <script>` and
   `harness/contacts.py e05-lap2 <script> --from 25.2`. Record the lap-2 line
   time you think the lead leads to if carried on well, as a difference from
   the human lap's 42.18 in ms (the goal, 41.66, is −520):

   `py -3.10 -I harness/archive.py judge <lead-id> <est_line_delta_ms> <verdict> "<reason>"`

   Waypoint leads (they crossed a waypoint such as `clip` but reached no new
   checkpoint) are estimated the same way. Use `archive.py frontier e05-lap2
   <waypoint>` (`deckexit` before the rings and ring C, `ringCexit` before
   the road; `frontier e05-lap2 <checkpoint>` lists the waypoints before it;
   the waypoints before the platform, `ring2exit` to `clip`, are fixed by the
   sculpture rule above). A crossing that is off, but nearer than any before,
   is worth naming in priorities as the best base.

   Verdict: `promising`, `plausible`, `poor` or `dead`. Judge the arrival, not
   the time alone: where the car is, how high, which way it is travelling and
   tumbling, its speed, and whether there is a usable surface ahead. Compare
   with the human laps' contacts in `wiki/lap-anatomy.md`. An arrival that
   someone has carried to the next checkpoint is worth what that showed.
   Be calibrated, not generous.
2. **Check your calibration** against leads that have since been continued.
   Keep a short record in `judge/calibration.md`.
3. **Route variants.** A lead that takes the checkpoints in another order
   (`route: variant` in `score.py`) is compared only at the lap-2 line. Keep
   one line in `priorities.md` on the state of each variant being tried.
4. **Tools.** If the session added or changed anything in `tools/`, check it
   as the root `judge.md` step 4 says.
5. **Audit.** The runner lists rule-relevant file accesses from the session
   log. If one breaks the rules, note it in `judge/audit.md` and mark that
   session's leads `dead`.
6. **Decide the focus** (`archive.py focus`, `archive.py frontier e05-lap2`).
   - **Move on only when an arrival at the focus checkpoint is within 0.10 s
     of its goal and has been carried to the next checkpoint without losing
     its gain:** the carried run must reach the next checkpoint no later than
     the human lap 2 does there, or the best time anyone has reached it with,
     if that is earlier. "Roughly" still means the carry need not be polished
     or on the next goal, only that it keeps the time. The goal is the target
     in the brief's table, or the anchor's time at the previous checkpoint plus
     lap 3's sector (3.23 / 1.35 / 1.94 / 4.14 / 1.41 / 1.22 s), whichever is later.
     Count only legal runs (not disqualified) for "the best time anyone has
     reached it with". **Interim carry targets** (`lap.json`
     `interim_carry`, set by the human; `archive.py frontier` prints them):
     for a focus that has one, a legal arrival by its `arrival_by_ms` (or
     within 0.10 s of its goal) whose run crosses that waypoint GOOD by its
     `by_ms` also moves the focus on. For ring C (human, 2026-11-20, relaxed
     that evening): ring C at **32.24** or earlier and `ringCexit` GOOD by
     32.45. The stall check counts a nearer near-miss of the waypoint as a
     gain too. For the road (human, 2026-11-22): road CP at **34.29** or
     earlier and `cpexit` GOOD by 34.59, i.e. lap 3's U-turn exit at
     heading -124 deg straight toward end ring 1. Only that exit is wanted:
     don't rate a U-turn that leaves slower or in another direction as a
     carry, even if it reaches end ring 1. **For the road this is the only
     way on** (human, 2026-11-23): the focus stays at the road until a run
     crosses `cpexit` GOOD; a carry to end ring 1 without it never moves the
     focus, and no end-ring-1 carry tests from near-misses (e.g. `e64f`). For ring C (human 2026-11-19) that is a legal arrival
     at 32.23 or earlier, carried legally to the road CP at 35.00 or earlier
     (no legal run has reached the road yet).
   - Why (human, 2026-11-16): 6929 reached the platform at 30.97 and was
     carried to the road at 35.46, 0.46 s slower than the human there, and the
     focus moved on. The platform gain was lost on the way, and the road then
     sat for two days on that carry. A carry that gives the time back proves
     nothing.
   - **There is no other reason to move on** (human, 2026-11-12). The old
     four-session rule is abolished: a lap-3-sized gain is the point of the
     task, and the platform's 0.48 s is the largest of the lap. However many
     sessions it takes, keep the focus until the goal is met. When work
     stalls, change the approach (step 8), not the focus.
   - **Stalls go to the human** (2026-11-19). The runner counts worker
     sessions since the last legal gain at the focus: a new best legal time
     at the focus checkpoint, or at the next checkpoint (a carry). When your
     prompt says the focus is **stalled**, start the priorities block with
     `- **Stalled, needs the human:**` and two or three lines on what has
     been tried, what blocks it, and the decision you would ask for (a rule,
     a waypoint, a different focus, a human edit). Then keep the focus and
     rotate the approach as usual. The human reads `ATTENTION.md` and the run
     report.
   - Name **up to three anchors with different arrivals** (different place,
     height or direction at the checkpoint), best first, so the next section
     has alternatives if one turns out to be a dead end:

     `py -3.10 -I harness/archive.py setfocus e05-lap2 <next-checkpoint|finish> <lead>[,<lead>,<lead>] "<reason>"`

   - If the next section shows that no anchor can be carried on, move the
     focus back the same way and say why.
   - **Don't get ahead of the focus** (human, 2026-11-21 for the road,
     made general 2026-11-24). Every item in priorities' Next works on
     reaching the focus checkpoint sooner. Past it, at most a rough check
     that the next section is drivable from the anchor; no searches for
     the next checkpoints (no end-ring-2 clips or line times while the
     focus is end ring 1). Why: on 2026-11-24 a third of the day went on
     end ring 2 and the line from a 38.66 end ring 1, while end ring 1
     itself was still 0.30 s off its target.
   - **Enforced in the harness (2026-11-26):** `setfocus` refuses to drop
     an anchor the human set for the current focus unless a descendant of it
     that is at least as fast at that checkpoint replaces it; a lead whose
     every change comes after its parent reached the focus is flagged
     `past_focus` (`archive.py show`, the run report). Rate those as
     off-focus unless they are a carry test for moving on.
   - **Base-run sweeps** of each anchor are made by the runner after your
     review (`state/base-runs/<lead>/index.md`; rows marked BEATS THE ANCHOR
     reach the focus sooner). Point the workers at the useful ones; submit
     one as a lead if you anchor it. `notes/e05-playbook.md` has the lessons
     of the lap-2 redo.
   - **Keep the human's anchors** (2026-11-22). Anchors the human set (a
     `session` starting `human` in the focus history) stay the anchors,
     main first, until a legal lead beats them at the focus checkpoint
     **on the same line**. Add better leads of that line beside them; never
     swap the main anchor back to a slower, older line, or one the
     feedback has dropped, because it reaches a later checkpoint.
     Why: J1122-101841 made `3b53` (the grass line, road 34.68) the main
     anchor over the straight-exit `11b3`/`3085` (34.23/34.24) because it
     was the only one with an end-ring-1 time. Ask in priorities if you
     think the line itself is wrong; the human decides.
   - **Base runs for every new straight-exit anchor** (human, 2026-11-22).
     When you name an anchor (or a new best lead on the straight ring-C
     exit) that has no base runs yet, make its 6 air-rotation base runs and
     store them as leads (~30 s):

     `py -3.10 -I tools/base_runs.py <lead> --submit`

     They hold steer -10000 / 0 / +10000 from the first tick after the
     ring-C exit, each with the brake as it is and released at 32.25, and
     have **no brake after the ring-C exit** (the tool strips it; human,
     2026-11-22), so a search adds the air brake back at any time instead
     of being pinned to the lead's one press. Tell the workers to search
     the air brake from these bases. The
     rotation into the CP border differs a lot between them (on `11b3`:
     yaw +75 / +154 / -49 at the road; with the release -111 / 179 / 2;
     lap 3 has -172). Put the output table's road attitudes in priorities,
     name the one nearest lap 3's attitude, and give the workers the
     closest ones as starting points. A lead whose brake isn't held at
     32.25 gets 3 (the tool says so); you may try `--release-brake-at` at
     the release nearest the ring-C exit, but keep the second set only if
     it still crosses the exit (on `e417`, already released at 32.25, a
     release at 32.24 misses it, so it has 3).
7. **Converged marks are only for sections whose goal is met.** When a
   section has met its goal (within 0.10 s) and further work on it has
   stopped gaining (changes under 0.01-0.02 s), you may mark it:

   `py -3.10 -I harness/archive.py converged e05-lap2 <checkpoint> on "<reason>"`

   Workers then leave it alone unless they bring a different approach. Turn
   it `off` if a new idea reopens it. **Never mark a section converged that
   has not met its goal.** If one approach has stopped gaining, say so in
   priorities, name it as exhausted, and ask for a different one.
8. **Rewrite the `e05-lap2` section of `priorities.md` in place** (one
   block: a `- **Latest (<your id>):` line, then Next, Not again, Reading;
   don't stack a new block on the old ones. After your session the runner
   moves anything below the newest block to `history/priorities-e05-lap2.md`,
   so carry forward whatever still matters). It holds: the focus and anchors;
   the best arrival at each checkpoint so far against the human lap and the
   target; what the next contact needs from the current one (the hand-off
   state); the 2-4 things most worth trying next and why; approaches nobody
   has tried (the wiki's `ideas.md` lists the human team's open ones); and
   anything from `tracks/e05-lap2/feedback.md` not yet dealt with; and a
   **"Reading for this focus"** line naming the wiki sections and the rows of
   `wiki/lap-anatomy.md`'s contact tables (lap and time range) that cover the
   section being worked on, so workers start from what the team already did.
   Keep it up to date when the focus or the approach changes. If every
   session is trying the same thing, say so and ask for something different.
   **All work is after the sculpture hit (from 28.78), and accelerate is held
   from the deck exit on** (both enforced; see step 0 and `feedback.md`).
   When the focus has gone several sessions without progress, **rotate the
   approach families** rather than refining one. For the ring-C focus they
   are: the flight and platform landing from 28.78 (hand edits allowed: the
   optimised-release nose boost `24d0`, the steer-0 bases `478d`/`a872`,
   added accelerate in the flight); the deck turn to due east and lap 3's
   nose bump at x 150-157 (`deckexit`); the rings and ring C's touch and exit
   (`ringCexit`, carried toward the road); and anything new from
   `wiki/ideas.md` that starts after the sculpture hit. Name which family
   each of the next sessions should take. Refer to leads by their 4-character
   id (`24d0`, `e156`), never by session-local names such as "a2".
   While e05-lap2 is the only active track, the file holds only its section;
   paused tracks' priorities are in `history/`. Keep it short.

Keep your review brief. The runner gives you a deadline (`harness/clock.py`).
