"""Previews a proposed set of section boundaries without changing anything.

    py -3.10 -I harness/preview_sections.py <slug> <proposed_sections.json> [--leads N]

Prints, for the current and the proposed boundaries side by side:
  - the reference's state at each boundary (time, speed, lateral, heading,
    wheels on the ground, sliding), from reference_boundaries' data;
  - the section splits of the track's N best leads (default 5, ranked at the
    track's focus boundary, or by furthest progress), re-simulated on both.

The proposal file has the same format as tracks/<slug>/sections.json. Use it
as evidence in a proposal in proposals/sections/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402
import score  # noqa: E402


def ref_rows(slug, sections):
    crossings = score.reference_crossings(slug, sections["boundaries"])
    rows = []
    for b in sections["boundaries"]:
        r = crossings.get(b["id"])
        if not r:
            rows.append(f"  {b['id']}: not crossed by the reference")
            continue
        rows.append(f"  {b['id']}: {r['race_time_ms']:.0f} ms, {r['speed_kmh']:.1f} km/h, lat {r['lateral_m']:+.1f}, "
                    f"heading {r['velocity_heading_vs_normal_deg']:.1f}, wheels {r['wheels_on_ground']}"
                    f"{', SLIDING' if r['sliding'] else ''}")
    return rows


def splits(result):
    out, previous = [], 0.0
    for i, e in enumerate(result["boundaries"], 1):
        if "time_delta_ms" not in e:
            out.append(f"S{i} -")
            break
        out.append(f"S{i} {e['time_delta_ms'] - previous:+.1f}")
        previous = e["time_delta_ms"]
    return " ".join(out)


def best_leads(slug, n):
    focus = archive.load_focus().get(slug, {}).get("through")
    leads = archive.all_leads(slug)

    def key(l):
        s = l["score"]
        crossed = [e for e in s["boundaries"] if "time_delta_ms" in e]
        at_focus = next((e["time_delta_ms"] for e in crossed if e["id"] == focus), None)
        return (at_focus is None, at_focus if at_focus is not None else -len(crossed))
    return sorted(leads, key=key)[:n]


def main():
    argv = sys.argv[1:]
    n = 5
    if "--leads" in argv:
        i = argv.index("--leads")
        n = int(argv[i + 1])
        del argv[i:i + 2]
    if len(argv) != 2:
        raise SystemExit(__doc__)
    slug, path = argv
    current = score.load_sections(slug)
    with open(path, encoding="utf-8") as f:
        proposed = json.load(f)
    print(f"{slug}: current sections version {current.get('version')} vs proposal {path}")
    print("reference at the current boundaries:")
    print("\n".join(ref_rows(slug, current)))
    print("reference at the proposed boundaries:")
    print("\n".join(ref_rows(slug, proposed)))
    print(f"section splits of the {n} best leads (ms vs the reference; current -> proposed):")
    for l in best_leads(slug, n):
        with open(os.path.join(archive.lead_dir(l["lead_id"]), "script.txt"), encoding="utf-8") as f:
            script = f.read()
        now = score.score(slug, script)
        new = score.score(slug, script, sections=proposed)
        print(f"  {l['lead_id']}\n    current:  {splits(now)}\n    proposed: {splits(new)}")


if __name__ == "__main__":
    main()
