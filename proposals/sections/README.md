# Section boundary proposals

Anyone (workers or the judge) can propose a change to a track's section
boundaries. The human reviewing the runs reads them at the end of each run,
applies the accepted ones (bumping the sections version and rescoring the
track) and moves handled proposals to `done/` with their decision. Nobody
else edits `tracks/<slug>/sections.json`.

File: `proposals/sections/<slug>-<session id>.md`

```
# <slug>: <one-line summary>

Proposed by: <session id>
Change: <which boundaries move, merge or split, and where>

## Proposed boundaries
<the boundaries that change, as JSON in sections.json format>

## Why
<what is wrong now and how the change helps the runs>

## Evidence
<the relevant output of: py -3.10 -I harness/preview_sections.py <slug> <proposed.json>
 (the reference's state at the current and proposed boundaries, and the best
 leads' section splits under both)>

## Comments
Judge <session>: support / oppose: <reason>
```

Keep the proposed sections file next to the proposal if it helps
(`proposals/sections/<slug>-<session id>.json`).
