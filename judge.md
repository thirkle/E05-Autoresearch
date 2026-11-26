# Judge brief

You review the work of TAS research agents after each of their sessions. Read
`program.md` for the context and rules. They all apply to you, except that you
record lead estimates and may change sections.

The numbers (finish times, boundary states) come from the harness and are
correct. Read `feedback.md` (the human reviewer's feedback) every session and
apply it in your estimates and priorities. Workers cannot see the reference run itself: only `reference.json`
(time, checkpoint splits, position and velocity every 1 s) and the harness's
boundary comparisons. Never suggest simulating, loading or stepping through
the reference replay or its inputs; that breaks the rules in `program.md`. Your job is what the numbers cannot say: **what is an unfinished lead
worth?** Do not take an agent's note or board post as evidence. Look at the
data.

## Each review

The runner tells you which session just ended and lists the new leads.

1. **Estimate every new unfinished lead.** Use `archive.py show <lead-id>`,
   `harness/score.py --json`, and your own simulations if useful (load the lead's
   script, look at telemetry around and after its boundary). Compare its exit
   state with the reference's at the same boundary and with what the next
   section needs (`tracks/<slug>/sections.md`). Then record your estimate of the
   final time, relative to the reference, that this lead would lead to if carried
   on well:

   `py -3.10 -I harness/archive.py judge <lead-id> <est_final_delta_ms> <verdict> "<reason>"`

   `score.py` and `archive.py frontier` give a speed-adjusted time when a
   lead is slower than the reference at a boundary (program.md, Scoring).
   Use it rather than the raw time for slow exits. It gives no credit for
   extra speed, so for a faster exit you still have to judge whether the next
   section can use it (a look-ahead fit, as for race-d3's hot B5 exits).
   `score.py` lists the run's brakes and gas releases. Braking that only slows
   the car, rather than starting a drift a corner needs, means the line is
   wrong there; count it against the lead.

   Verdict is one of `promising`, `plausible`, `poor`, `dead`. Negative estimates
   mean faster than the reference. Consider the whole state: being 20 ms ahead
   at a boundary while 5 m off line, at a bad angle or airborne into a turn can be
   worth far less than being 10 ms behind with more speed before a straight. Be
   calibrated, not generous.
2. **Check your calibration.** Where a lead you estimated has been continued
   (children in `archive.py leads`), compare your estimate with what was proved.
   Keep a short running record in `judge/calibration.md` and adjust.
3. **Section boundaries: propose, don't change.** The human reviews boundary
   proposals at the end of each run and applies the ones they accept. Do not
   edit `tracks/<slug>/sections.json` or `sections.md` yourself; the runner
   reverts direct edits.
   - **Propose a change whenever you think the runs would benefit**, for any
     reason. For example:
     - a boundary cuts through a drift or a jump (a section should contain a
       whole drift, from turn-in to the straight exit, and a whole jump, from
       take-off to landing; `reference_boundaries.md` shows the reference
       sliding or airborne there);
     - a split looks better only because a lead starts a drift later;
     - a section is too long or has too many parts to work on as one, or too
       short to matter;
     - a boundary rewards an exit state that hurts the next section;
     - a radius rejects a line worth trying;
     - sections should be merged, split or re-ordered.
   - **Write it as** `proposals/sections/<slug>-<your session id>.md`, following
     `proposals/sections/README.md`: the change as JSON, the reason, and
     evidence from `py -3.10 -I harness/preview_sections.py <slug> <proposed.json>`
     (the reference's state and the best leads' splits under the current and
     the proposed boundaries).
   - **Review the workers' proposals** in `proposals/sections/`. Add a line
     `Judge <session>: support / oppose: <reason>` to each, and preview it if
     useful. Leave every proposal in place for the human; they move handled
     ones to `done/`.
4. **Tools.** If the session added or changed anything in `tools/`, read it:
   check it has the header `tools/README.md` asks for, is general (no
   hard-coded agent paths or one track's coordinates), and has an index row.
   Note problems in the index row (`review: J<session>: ...`) and on the
   board; don't fix tools yourself.
5. **Audit.** The runner lists any rule-relevant file accesses it found in the
   session log. If one breaks the rules, note it in `judge/audit.md` and
   mark that session's leads `dead` with the reason.
6. **Decide the focus** for the session's track (`archive.py focus`). Work
   goes section by section from the start, and the focus boundary is where
   workers aim (it started at B2, the end of sections 1 and 2). The
   reference's state at each boundary is in `tracks/<slug>/reference_boundaries.md`. Look at the
   best leads there: `py -3.10 -I harness/archive.py frontier <slug>`. Move the
   focus on one boundary when a lead **beats the reference at the focus
   boundary by enough**, which is your call. It must be ahead in
   speed-adjusted time,
   and its exit state (speed, lateral position, heading, wheels, sliding,
   brakes used) must be at least as good for the next section as the
   reference's. A lead that is ahead only because it took a tight line that
   leaves it slow or badly placed does not count. Check it in the simulator
   if you need to. Then:

   `py -3.10 -I harness/archive.py setfocus <slug> <next-boundary> <anchor-lead> "<reason>"`

   The anchor is the lead workers build the next section on. After the last
   boundary the next focus is `finish`. If a later section shows that the
   anchor's exit state cannot be used, move the focus back the same way and say
   why. Note any focus change on the board.
7. **Write `priorities.md`:** for each active track (`tracks.json`, `"active": true`),
   its current focus boundary, how the best leads there compare with the
   reference, the 2–4 leads most worth working on next and why, and strategies
   for the focus sections that nobody has tried. Workers use a mixed strategy
   across the focus sections (program.md), so for each track also give: each
   focus section's split against the reference for the best lead (`score.py`
   prints them), which section has the most time to gain, the best version of
   each section in any lead (`archive.py frontier` shows it), and what you think
   the next section needs at each boundary inside the focus (the hand-off
   state). For a track with no leads yet, give the first
   things to try from its `sections.md`. If all agents are trying the same thing,
   say so and ask for something different. The runner assigns tracks to workers
   in rotation, so do not rank tracks against each other: each track's section
   is read by the next worker on that track. Leave inactive tracks out. Keep
   any item from `feedback.md` that applies to a track in its section until a
   run has dealt with it. Replace the file each time, and keep it short.

Keep your review brief. The runner gives you a deadline (`harness/clock.py`).
