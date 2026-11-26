"""base_runs: the 6 air-rotation base runs from a lead (fixed steering after the ring-C exit, brake as is or released).

Usage: py -3.10 -I tools/base_runs.py <lead_id> [--track e05-lap2] [--from ringCexit]
                                     [--steers -10000,0,10000] [--release-brake-at 32.25]
                                     [--at 33.0,33.5,34.0,34.2] [--out-dir DIR] [--keep-brake] [--submit]

For each steering value S in --steers, and with the brake as the lead has it and
then released at --release-brake-at: the lead's inputs, with every steering input
from the first tick after the run's --from crossing removed and `steer S` held
to the end, and every brake input from that tick removed (tools/edit_inputs.py;
--keep-brake keeps the lead's brake after the exit). With 3 values that is 6
runs. The brake release is applied first and the --from crossing is measured
on that run. No brake after the exit (human, 2026-11-22): a search can then
add the air brake back at any time instead of being pinned to the lead's one
press.
If no brake is held at --release-brake-at, the released runs equal the others
and are skipped (said in the output).
Prints each run's road / ring C times and the car's attitude (yaw, pitch, roll)
and speed at the --at times, next to lap 3's attitude at the CP border
(48.66: yaw -172, pitch -5, roll +65), so the rotations can be compared.
--submit stores each run as a lead (archive.py submit, parent = the lead, note
"base run ..."), which is how the judge hands them to the workers; without it
the scripts are only written to --out-dir (default agents/<session>/base-<id>).

Why (human, 2026-11-22): the straight-exit leads (11b3 road 34.23, 3085 34.24)
meet lap 3's border spot with the wrong attitude, and air steering after the
ring-C exit and the 32.25 brake release change the rotation a lot; searches had
concluded steering had no effect. Every new straight-exit anchor gets these 6
base runs (tracks/e05-lap2/judge.md).
Cost: about 2 simulations per run (~1 s each), plus one per submit.
Written by the human's Claude session, 2026-11-22.
Changes:
- 2026-11-22 (human): brake removed after the --from crossing (--keep-brake for
  the old behaviour); e417's base runs made this way.
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "harness")]
import archive  # noqa: E402
import digital_gas  # noqa: E402
import edit_inputs  # noqa: E402
import lap  # noqa: E402
import score as scoring  # noqa: E402

LAP3 = "lap 3 at the CP border (48.66): yaw -172, pitch -5, roll +65, 968 km/h"


def attitude(ticks, t_ms):
    s = lap.state_at(ticks, t_ms)
    if not s:
        return "-"
    kmh = 3.6 * sum(c * c for c in s["velocity_ms"]) ** 0.5
    return f"{s['yaw_deg']:.0f}/{s['pitch_deg']:.0f}/{s['roll_deg']:.0f} {kmh:.0f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("lead")
    ap.add_argument("--track", default="e05-lap2")
    ap.add_argument("--from", dest="start", default="ringCexit")
    ap.add_argument("--steers", default="-10000,0,10000")
    ap.add_argument("--release-brake-at", default="32.25")
    ap.add_argument("--at", default="33.0,33.5,34.0,34.2")
    ap.add_argument("--out-dir")
    ap.add_argument("--keep-brake", action="store_true")
    ap.add_argument("--submit", action="store_true")
    a = ap.parse_args()
    lead = archive.load_lead(a.lead)
    lead_id = lead["lead_id"]
    short = lead_id.split("-")[-1][:4]
    with open(os.path.join(archive.lead_dir(lead_id), "script.txt"), encoding="utf-8-sig") as f:
        base, _ = digital_gas.keys_only(f.read())
    out = a.out_dir or os.path.join(ROOT, "agents", archive.session(), f"base-{short}")
    os.makedirs(out, exist_ok=True)
    steers = [int(v) for v in a.steers.split(",")]
    at = [round(float(v) * 1000) for v in a.at.split(",")]
    released, changed = edit_inputs.release_brake(
        base, edit_inputs.when_ms(a.release_brake_at, a.track, base))
    variants = [("brake as is", base)]
    if changed:
        variants.append((f"brake released {a.release_brake_at}", released))
    else:
        print(f"no brake held at {a.release_brake_at} in {short}: the released runs are skipped")
    print(f"base runs from {short} ({lead_id}); steering held from the first tick after {a.start}"
          + ("" if a.keep_brake else ", no brake from there"))
    print(LAP3)
    head = ["run", "steer from", "ringC", "road", "road attitude y/p/r km/h"] + [f"{t / 1000:.2f} y/p/r km/h" for t in at]
    rows = []
    for label, script in variants:
        t0 = edit_inputs.when_ms(a.start, a.track, script)
        for v in steers:
            name = f"{short}-s{v:+d}" + ("-rel" if label != "brake as is" else "")
            text = script if a.keep_brake else edit_inputs.brake_off(script, t0)[0]
            text = edit_inputs.steer_zero(text, t0, v)
            path = os.path.join(out, name + ".txt")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            result = scoring.score(a.track, text)
            _, ticks = lap.simulate(a.track, text)
            cps = {c["id"]: c["run"] for c in result.get("checkpoints", []) if c.get("run")}
            road = cps.get("road")
            ring_c = cps.get("ringC")
            rows.append([name, f"{t0 / 1000:.2f}",
                         f"{ring_c['t_ms'] / 1000:.2f}" if ring_c else "-",
                         f"{road['t_ms'] / 1000:.2f}" if road else "-",
                         (f"{road['yaw_deg']:.0f}/{road['pitch_deg']:.0f}/{road['roll_deg']:.0f} "
                          f"{road['speed_kmh']:.0f}") if road else "-"]
                        + [attitude(ticks, t) for t in at])
            if result.get("disqualified"):
                rows[-1][0] += " (DISQUALIFIED)"
            if a.submit and not result.get("disqualified"):
                note = (f"base run (tools/base_runs.py): {short} with steer {v} held "
                        f"from {t0 / 1000:.2f} (after {a.start}), {label}"
                        + ("" if a.keep_brake else f", no brake from {t0 / 1000:.2f}"))
                archive.submit(a.track, path, parent=lead_id, note=note)
    widths = [max(len(str(r[i])) for r in rows + [head]) for i in range(len(head))]
    for r in [head] + rows:
        print("  ".join(str(c).ljust(w) for c, w in zip(r, widths)))
    print(f"scripts in {out}")


if __name__ == "__main__":
    main()
