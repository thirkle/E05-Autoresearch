"""Rewrites a script's analog `gas` lines as up/down presses with the same effect.

    py -3.10 -I harness/digital_gas.py <in.txt> <out.txt>

Some in-game TAS tools drop `<t> gas <value>` lines. In TrackMania (and
ForeverTAS, which copies it: ForeverValidator src/twin/race/tw_controls.cpp)
the analog gas axis and the up/down keys share one rule: whichever changed
last decides; at the same time the keys win if one is held. A `gas` value at
or below -19661 accelerates, at or above 19661 brakes, in between does
neither. So `gas 0` after the keys means "coast" until the next key change.
Without those lines the car keeps the keys' gas/brake, and the run diverges
(2026-11-18: e1 6d46 reached the road at 34.49 in ForeverTAS but missed it
in game, rings 32.02/32.15/32.28, because its 12 `gas 0` lines were lost).

This works out the gas/brake actually applied at every tick and writes them as
press/rel up/down only; steering and every other line is kept as it was.
"""
import collections
import sys

DEAD = 19661


def parse(path, text=None):
    lines = []
    source = text.splitlines() if text is not None else open(path, encoding="utf-8-sig")
    for raw in source:
        text = raw.split("#")[0].split("//")[0].strip()
        if not text:
            continue
        t, *rest = text.split()
        lines.append((round(float(t) * 100), rest, raw.rstrip("\n")))
    return lines


def controls(lines, last_tick):
    """(gas, brake) applied at each tick, by the game's rule."""
    by_tick = collections.defaultdict(list)
    for tick, rest, _ in lines:
        by_tick[tick].append(rest)
    acc = brk = False
    acc_t = brk_t = gas_t = -1
    gas_v = 0
    out = []
    for tick in range(last_tick + 1):
        for rest in by_tick.get(tick, []):
            if rest[0] in ("press", "rel") and rest[1] == "up":
                acc, acc_t = rest[0] == "press", tick
            elif rest[0] in ("press", "rel") and rest[1] == "down":
                brk, brk_t = rest[0] == "press", tick
            elif rest[0] == "gas":
                gas_v, gas_t = int(rest[1]), tick
        gate = max(acc_t, brk_t)
        analog = gas_t > gate or (gas_t == gate and gas_t >= 0 and not acc and not brk)
        if analog:
            out.append((gas_v <= -DEAD, gas_v >= DEAD))
        else:
            out.append((acc, brk))
    return out


def accelerate_removed(parent_text, text, from_ms=0, allowed=()):
    """First time (s) from from_ms at which `text` does not accelerate although
    `parent_text` does, or None. Adding accelerate where the parent coasts is
    allowed; brake and steering are not compared. Ticks in `allowed` (allowed
    blips, harness/lap.py allowed_blip_ticks) don't count."""
    a, b = parse(None, parent_text), parse(None, text)
    if not a or not b:
        return None
    last = max(max(t for t, _, _ in a), max(t for t, _, _ in b)) + 1
    ca, cb = controls(a, last), controls(b, last)
    for tick in range(from_ms // 10, last + 1):
        if ca[tick][0] and not cb[tick][0] and tick not in allowed:
            return tick / 100
    return None


def keys_only(text):
    """Returns (script, gas lines replaced). A script without `gas` lines
    comes back unchanged; otherwise comment lines are dropped."""
    lines = parse(None, text)
    n = sum(1 for _, rest, _ in lines if rest[0] == "gas")
    if n == 0:
        return text, 0
    last = max(tick for tick, _, _ in lines) + 1
    applied = controls(lines, last)
    out = _rebuild(lines, applied)
    assert controls(parse(None, out), last) == applied, "conversion changed the applied gas/brake"
    return out, n


def _rebuild(lines, applied):
    keep = [(tick, raw.strip()) for tick, rest, raw in lines
            if not (rest[0] == "gas" or (rest[0] in ("press", "rel") and rest[1] in ("up", "down")))]
    new = []
    prev = (False, False)
    for tick, (gas, brake) in enumerate(applied):
        if gas != prev[0]:
            new.append((tick, f"{tick / 100:.2f} {'press' if gas else 'rel'} up"))
        if brake != prev[1]:
            new.append((tick, f"{tick / 100:.2f} {'press' if brake else 'rel'} down"))
        prev = (gas, brake)
    merged = sorted(keep + new, key=lambda item: item[0])  # stable: kept lines first at a tick
    return "\n".join(text for _, text in merged) + "\n"


def convert(src, dst):
    with open(src, encoding="utf-8-sig") as f:
        out, n = keys_only(f.read())
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    return n


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    n = convert(sys.argv[1], sys.argv[2])
    print(f"{n} gas line(s) replaced; same gas/brake at every tick")
