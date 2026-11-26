# surface-probe: raycast the static collision mesh and dump trigger boxes

- **Problem:** on race-g2 (W1029-012603) the whole remaining gap (+240 ms) depends on block geometry I could only guess from car samples: the profile of the StadiumRamp top (pitch rises to 24° at the lip, giving a vy 17 launch), where the north ramp's usable surface ends in z (cars at z ~517-518 roll off an edge, not at the block edge z 513), the shape of the StadiumPlatformLoopStart tops at the z 512 ridge, and the finish triggers. It took a 132-script sweep to learn that the finish triggers don't cover |z-512| < ~10. `get_map_layout` gives only block centres and sizes.
- **Proposal:** two read-only MCP tools on the loaded scenario:
  1. `probe_surface {"points":[[x,z],...], "y_from":60, "y_to":0}` -> for each point, the first static-mesh hit going down: `y`, surface normal, material/surface id and block name. A `grid` variant (`x0,x1,z0,z1,step`) would map a ramp lip or a ridge in one call. It would use the same static triangle mesh query the physics uses (`optimized_cpu_static_triangle_mesh_query.cpp`).
  2. `list_triggers` -> for each checkpoint/finish block, its trigger mobil's world-space bounding box or triangles (`CGameCtnBlock::TriggerMobil()`, used in `trackmania_race.cpp:184`).
- **Expected gain:** replaces hundreds of exploratory simulations per track with one call, and tells agents where the edges and kickers actually are before they design a line.

## Implemented (2026-10-29)

Built as two tools:
- `probe_surface`: `points` (vertical rays at [x, z]), `rays` (any direction) and `grid` (height map). It reads the physics collision triangles directly, so each hit's surface material is the one the physics uses. Trigger volumes are skipped.
- `list_triggers`: each checkpoint and finish trigger's block, kind, bounding box and, with `include_triangles`, its exact triangles.

See the tool descriptions (`list_components`) for arguments.
