"""edit_inputs: hand edits that searches cannot make: hold accelerate, hold one steering value, or release the brake, from a point on.

Usage: py -3.10 -I tools/edit_inputs.py <script.txt> <out.txt> [--track e05-lap2]
                                        [--hold-accelerate-from WHEN] [--steer0-from WHEN]
                                        [--steer-from WHEN --steer VALUE] [--release-brake-at WHEN]
                                        [--no-brake-from WHEN]
WHEN is a time in seconds (e.g. 31.26), or a named point of the run being edited:
  deckexit (or any waypoint id in tracks/<track>/lap.json): the first tick after
            the run's crossing of that waypoint;
  sculpture: the first tick after the sculpture-clip contact (the `clip`
            waypoint's contact, 28.77 on the e1 line).
--steer0-from: from WHEN to the end, every steering input is removed and the car
  steers 0 (`steer 0`, and `rel left`/`rel right` if a key was held).
  Gas, brake and everything before WHEN are kept.
--steer-from WHEN --steer VALUE: the same, holding `steer VALUE` (-65536..65536)
  instead of 0 (e.g. -10000 / 0 / 10000 after the ring-C exit to change the air
  rotation; tools/base_runs.py builds that set).
--release-brake-at WHEN: if the brake is held at WHEN, it is released there and
  stays released until the script's next brake press (e.g. 32.25 on the
  11b3/3085 line, where the brake is held 32.24-32.28). Applied before the
  steering edit, so a named WHEN for the steering is measured after it.
--no-brake-from WHEN: every brake input from WHEN to the end is removed (the
  brake is off from WHEN; gas is kept). Applied after --release-brake-at.
--hold-accelerate-from: accelerate is applied at every tick from WHEN to the end
  (brake is kept). `deckexit` here is measured on the run AFTER the steering edit,
  so `--steer0-from sculpture --hold-accelerate-from deckexit` makes a legal base
  (tracks/e05-lap2/lap.json "hold_accelerate_after": accelerate held from the
  deck-exit crossing on, human 2026-11-19).
Analog `gas` lines are rewritten as key presses first (harness/digital_gas.py),
as archive.py submit does. The output's score is printed (harness/score.py).
Then submit it with `archive.py submit <track> <out.txt> --parent <lead> --note "..."`.
Cost: one or two simulations (~1 s).
Limits/traps: a named point the run never reaches is an error. Steering zeroed
in the air still changes the path (air steering turns the car).
Written by the human's Claude session, 2026-11-19 (ea09 steer-0 variants,
the accelerate-after-ring-C leads made legal).
Changes:
- 2026-11-22 (human's Claude session): --steer-from/--steer (hold any steering
  value) and --release-brake-at, for the base runs of tools/base_runs.py.
  Later: --no-brake-from (base runs have no brake after the ring-C exit).
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "harness")]
import digital_gas  # noqa: E402
import lap  # noqa: E402
import score as scoring  # noqa: E402

TICK = 10


def when_ms(spec, slug, script):
    """WHEN as ms (a tick), measured on `script` for a named point."""
    try:
        return round(float(spec) * 1000 / TICK) * TICK
    except ValueError:
        pass
    result = scoring.score(slug, script)
    wps = {w["id"]: w["run"] for w in result.get("waypoints", [])}
    if spec == "sculpture":
        clip = wps.get("clip")
        contact = clip and clip.get("contact")
        if not isinstance(contact, dict):
            raise SystemExit("the run has no sculpture-clip contact (clip waypoint)")
        return int(contact["t_ms"]) + TICK
    if spec not in wps:
        raise SystemExit(f"{spec} is not a waypoint of {slug} ({', '.join(wps)}, or sculpture)")
    if not wps[spec]:
        raise SystemExit(f"the run does not cross {spec}")
    return (int(wps[spec]["t_ms"] // TICK) + 1) * TICK


def hold_accelerate(script, from_ms):
    lines = digital_gas.parse(None, script)
    last = max(t for t, _, _ in lines) + 1
    applied = digital_gas.controls(lines, last)
    start = from_ms // TICK
    applied = [(True if t >= start else g, b) for t, (g, b) in enumerate(applied)]
    if start > last:   # (past the last line: the held state goes on)
        applied += [(True, applied[-1][1])] * (start - last)
    return digital_gas._rebuild(lines, applied)


def release_brake(script, at_ms):
    """Ends the brake hold that is on at `at_ms` (until the next brake press);
    returns (script, changed)."""
    lines = digital_gas.parse(None, script)
    last = max(t for t, _, _ in lines) + 1
    applied = digital_gas.controls(lines, last)
    t = at_ms // TICK
    if t >= len(applied) or not applied[t][1]:
        return script, False
    while t < len(applied) and applied[t][1]:
        applied[t] = (applied[t][0], False)
        t += 1
    return digital_gas._rebuild(lines, applied), True


def brake_off(script, from_ms):
    """No brake from `from_ms` to the end (gas kept); returns (script, changed)."""
    lines = digital_gas.parse(None, script)
    last = max(t for t, _, _ in lines) + 1
    applied = digital_gas.controls(lines, last)
    start = from_ms // TICK
    if not any(b for _, b in applied[start:]):
        return script, False
    applied = [(g, b if t < start else False) for t, (g, b) in enumerate(applied)]
    return digital_gas._rebuild(lines, applied), True


def steer_zero(script, from_ms, value=0):
    start = from_ms // TICK
    keep, held = [], {"left": False, "right": False}
    for raw in script.splitlines():
        text = raw.split("#")[0].split("//")[0].strip()
        if not text:
            continue
        t, *rest = text.split()
        tick = round(float(t) * 100)
        steering = rest[0] == "steer" or (rest[0] in ("press", "rel") and rest[1] in ("left", "right"))
        if steering and tick >= start:
            continue
        if steering and rest[0] in ("press", "rel"):
            held[rest[1]] = rest[0] == "press"
        keep.append((tick, text))
    at = f"{start / 100:.2f}"
    new = [(start, f"{at} rel {k}") for k in ("left", "right") if held[k]] + [(start, f"{at} steer {int(value)}")]
    merged = sorted(keep + new, key=lambda item: item[0])
    return "\n".join(text for _, text in merged) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("script")
    ap.add_argument("out")
    ap.add_argument("--track", default="e05-lap2")
    ap.add_argument("--hold-accelerate-from")
    ap.add_argument("--steer0-from")
    ap.add_argument("--steer-from")
    ap.add_argument("--steer", type=int, default=0)
    ap.add_argument("--release-brake-at")
    ap.add_argument("--no-brake-from")
    a = ap.parse_args()
    with open(a.script, encoding="utf-8-sig") as f:
        script, _ = digital_gas.keys_only(f.read())
    if a.release_brake_at:
        t = when_ms(a.release_brake_at, a.track, script)
        script, changed = release_brake(script, t)
        print(f"brake released at {t / 1000:.2f}" if changed else
              f"no brake held at {t / 1000:.2f}: nothing to release")
    if a.no_brake_from:
        t = when_ms(a.no_brake_from, a.track, script)
        script, changed = brake_off(script, t)
        print(f"no brake from {t / 1000:.2f}" if changed else f"no brake after {t / 1000:.2f} already")
    if a.steer0_from or a.steer_from:
        value = a.steer if a.steer_from else 0
        t = when_ms(a.steer_from or a.steer0_from, a.track, script)
        script = steer_zero(script, t, value)
        print(f"steer {value} from {t / 1000:.2f}")
    if a.hold_accelerate_from:
        t = when_ms(a.hold_accelerate_from, a.track, script)
        script = hold_accelerate(script, t)
        print(f"accelerate held from {t / 1000:.2f}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(script)
    print(scoring.summary(scoring.score(a.track, script)))
    print(f"saved {a.out}")


if __name__ == "__main__":
    main()
