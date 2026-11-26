"""Writes the reference run's state at each section boundary to
tracks/<slug>/reference_boundaries.json and .md, for the agents.

    py -3.10 -I harness/reference_boundaries.py [<slug> ...]   (default: every track with sections)

Only the car's state is written (time, position, speed, line, heading,
attitude, wheels), never its inputs. Re-run whenever sections.json changes;
archive.py rescore and the runner do this automatically.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score  # noqa: E402

ROOT = score.ROOT


def write(slug):
    sections = score.load_sections(slug)
    if not sections["boundaries"]:
        return False
    tdir = os.path.join(ROOT, "tracks", slug)
    with open(os.path.join(tdir, "reference.json"), encoding="utf-8") as f:
        ref = json.load(f)["reference"]
    crossings = score.reference_crossings(slug, sections["boundaries"])
    out = {"track": slug, "sections_version": sections.get("version", 0),
           "reference_time_ms": ref["time_ms"], "reference_precise_ms": ref["precise_time_ms"],
           "boundaries": [{"id": b["id"], "plane": {k: b[k] for k in ("point", "normal", "radius") if k in b},
                           "reference": crossings.get(b["id"])} for b in sections["boundaries"]]}
    with open(os.path.join(tdir, "reference_boundaries.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    rows = ["# Reference state at each section boundary", "",
            f"Track {slug}, sections version {out['sections_version']}. The reference finishes in "
            f"{ref['time_ms']} ms (precise {ref['precise_time_ms']}). Interpolated at the moment the "
            "reference crosses each boundary plane (`sections.json`). Full values in "
            "`reference_boundaries.json`; `score.py` prints your run's state at the same planes.", "",
            "Lateral is the signed offset along the plane (right of the normal is +); heading is the "
            "angle between the velocity and the plane's normal; yaw, pitch and roll are the car body's.", "",
            "| Boundary | Race time (ms) | Speed (km/h) | Along normal (km/h) | Lateral (m) | Height (m) "
            "| Heading (deg) | Yaw / pitch / roll (deg) | Position | Velocity (m/s) | Wheels | Sliding |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for b in out["boundaries"]:
        r = b["reference"]
        if not r:
            rows.append(f"| {b['id']} | not crossed by the reference |  |  |  |  |  |  |  |  |  |  |")
            continue
        rows.append(f"| {b['id']} | {r['race_time_ms']} | {r['speed_kmh']} | {r['speed_along_normal_kmh']} | "
                    f"{r['lateral_m']} | {r['height_m']} | {r['velocity_heading_vs_normal_deg']} | "
                    f"{r['car_yaw_deg']} / {r['pitch_deg']} / {r['roll_deg']} | {r['position']} | "
                    f"{r['velocity_ms']} | {r['wheels_on_ground']} | {'yes' if r['sliding'] else 'no'} |")
    with open(os.path.join(tdir, "reference_boundaries.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rows) + "\n")
    return True


if __name__ == "__main__":
    slugs = sys.argv[1:] or sorted(os.listdir(os.path.join(ROOT, "tracks")))
    for slug in slugs:
        if os.path.exists(os.path.join(ROOT, "tracks", slug, "sections.json")):
            print(slug, "written" if write(slug) else "no boundaries")
