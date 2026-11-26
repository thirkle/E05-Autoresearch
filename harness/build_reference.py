"""Builds the per-track reference data from the reference TAS replays.

    py -3.10 -I harness/build_reference.py            # every track in tracks.json
    py -3.10 -I harness/build_reference.py race-a0    # one track

Public, in tracks/<slug>/ (agents read it):
    map.Challenge.Gbx   the map, extracted from the replay (no inputs)
    reference.json      reference time, checkpoint splits, position and
                        velocity every 1 s, map layout
Private, in ../Autoresearch_private/<slug>/ (agents must not read it):
    reference_inputs.txt, reference_ticks.csv (every tick, for scoring)

A track entry with "map" (a .Challenge.Gbx next to the replays) uses that file
as the track map instead of the replay's embedded one, for a reference driven
on a different version of the map. The reference is then simulated on its own
embedded map (kept privately as reference_map.Challenge.Gbx), and the layout
in reference.json is the track map's.
"""
import shutil
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftas_client as ftas  # noqa: E402
from extract_challenge import embedded_challenge  # noqa: E402

ROOT = ftas.ROOT
PRIVATE = os.path.join(os.path.dirname(ROOT), "Autoresearch_private")
REPLAYS = os.path.dirname(ROOT)
SAMPLE_MS = 1000


def load_tracks():
    with open(os.path.join(ROOT, "tracks.json"), encoding="utf-8") as f:
        return json.load(f)


def build(track):
    slug = track["slug"]
    replay = os.path.join(REPLAYS, track["replay"])
    public = os.path.join(ROOT, "tracks", slug)
    private = os.path.join(PRIVATE, slug)
    os.makedirs(public, exist_ok=True)
    os.makedirs(private, exist_ok=True)

    map_path = os.path.join(public, "map.Challenge.Gbx")
    if track.get("map"):
        shutil.copyfile(os.path.join(REPLAYS, track["map"]), map_path)
        ref_map = os.path.join(private, "reference_map.Challenge.Gbx")
    else:
        ref_map = map_path
    with open(ref_map, "wb") as f:
        f.write(embedded_challenge(replay))

    loaded = ftas.call("load_scenario", {"path": replay, "extract_inputs": True}, timeout=180)
    script = loaded["base_script"]
    with open(os.path.join(private, "reference_inputs.txt"), "w", encoding="utf-8") as f:
        f.write(script)

    # Simulate on the extracted map, as agents will, so the reference is
    # measured on exactly the scenario they get.
    ftas.call("load_scenario", {"path": ref_map})
    ticks_csv = os.path.join(private, "reference_ticks.csv")
    run = ftas.call("simulate", {"script": script, "sample_interval_ms": SAMPLE_MS,
                                 "csv_path": ticks_csv}, timeout=300)
    if not run.get("finished"):
        raise SystemExit(f"{slug}: reference does not finish on the extracted map")
    finish = [c for c in run["checkpoint_times"] if c["finish"]][-1]
    if finish["race_time_ms"] != track["reference_time_ms"]:
        raise SystemExit(f"{slug}: reference simulates to {finish['race_time_ms']} ms, "
                         f"expected {track['reference_time_ms']} ms")

    fields = run["sample_fields"].split(",")
    keep = ["t_ms", "x", "y", "z", "vx", "vy", "vz", "speed_kmh"]
    by_time = {}
    for row in run["samples"]:  # the pre-race tick shares t_ms 0; keep the last
        by_time[row[fields.index("t_ms")]] = {k: row[fields.index(k)] for k in keep}
    samples = list(by_time.values())
    if ref_map != map_path:
        ftas.call("load_scenario", {"path": map_path})
    layout = ftas.call("get_map_layout", {"include_blocks": True, "max_blocks": 5000})

    reference = {
        "track": track["name"],
        "map_name": loaded.get("map_name"),
        "map_file": "map.Challenge.Gbx",
        **({"map_note": track["map_note"]} if track.get("map_note") else {}),
        "reference": {
            "author": track["author"],
            "time_ms": finish["race_time_ms"],
            "precise_time_ms": run.get("finish_time_precise_ms"),
            "checkpoints": [{"number": c["number"], "finish": c["finish"],
                             "race_time_ms": c["race_time_ms"], "speed_kmh": c["speed_kmh"]}
                            for c in run["checkpoint_times"]],
            "max_speed_kmh": run.get("max_speed_kmh"),
            "airborne_ms": run.get("airborne_ms"),
            "sample_interval_ms": SAMPLE_MS,
            "samples_note": "t_ms is on the input-script clock (0 = first input tick). "
                            "Units: metres, m/s, km/h. Y is up.",
            "samples": samples,
        },
        "layout": layout,
    }
    with open(os.path.join(public, "reference.json"), "w", encoding="utf-8") as f:
        json.dump(reference, f, indent=1)

    # Leave nothing of the reference in the application state.
    ftas.call("set_input_script", {"script": "0.00 press up\n"})
    print(f"{slug}: {finish['race_time_ms']} ms, {len(samples)} samples, "
          f"{sum(1 for _ in open(ticks_csv)) - 1} ticks")


if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    for track in load_tracks():
        if not wanted or track["slug"] in wanted:
            build(track)
