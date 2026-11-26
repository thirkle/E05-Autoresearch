# Section planner brief

You are planning the sections of one TrackMania track for a group of research
agents trying to beat its reference TAS. Read `program.md` for the context and
rules. They all apply to you, except that you write the track's sections files.

**If `tracks/<slug>/map_differences.md` exists, read it first.** The
reference was then driven on a different version of the map: its samples and
boundary states are only a fair target where the two maps match. Put
boundaries on geometry both maps share (shared checkpoint blocks, or points on
a shared stretch of road), so that the reference's state there means the same
thing as yours. Where the maps differ, find a drivable route on this map with
your own simulations and describe it in `sections.md`; a crude run that
finishes is very useful to the first workers. Note in `sections.md` which
sections can be compared with the reference like for like and which cannot.

## Dividing a track into sections

Following igntuL's tutorial (Step 3, in `reference/igntuL-tas-tutorial.txt`):

- Make each section **as short as possible**, but it must **contain something
  to optimise**: a turn, a transition, a trick. A plain straight with nothing to
  improve is not a section on its own.
- Make each section **as independent of its neighbours as possible**. If how
  one part is driven strongly changes how the next must be driven, they are
  one section.
- Boundaries are where the outcome of one manoeuvre stops mattering much to
  how the next one is driven.

Use the map layout (`get_map_layout`, including blocks), the reference
trajectory in `reference.json`, and short simulations of your own to understand
the track. Think about routes other than the reference's too: a boundary must
be one a faster alternative line would also cross. A boundary must not cut through a drift or a jump: a section should
contain a whole drift, from turn-in to the straight exit, and a whole jump,
from take-off to landing. Put boundaries where the car is straight, on the
ground and steady. After writing
`sections.json`, run `py -3.10 -I harness/reference_boundaries.py <slug>` and
check `tracks/<slug>/reference_boundaries.md`: if the reference is sliding or
not on all four wheels at a boundary, move the boundary.

## What to write

`tracks/<slug>/sections.json`:

```json
{"version": 1, "boundaries": [
  {"id": "B1", "point": [x, y, z], "normal": [nx, ny, nz], "radius": 24}
]}
```

Each boundary is a plane through `point` facing `normal` (the direction of
travel). A run crosses it when it passes from behind to in front of the plane
within `radius` metres of `point`. Do not add a boundary at the finish; the
finish time covers it. Check with `harness/score.py <slug> <any script>` that
the reference crosses every boundary (its `reference` entry is not null) and
that the radius would admit plausible alternative lines.

`tracks/<slug>/sections.md`: for each section, where it starts and ends, why
the boundary is there, what the section contains, and what a good exit state
looks like for the section after it (speed, position, heading, on the ground
or not). Also list ideas you noticed for beating the reference, and what is
uncertain.

Finish with a short post on `board.md`.
