"""audit_brakes: remove each brake interval in a time range, one at a time, and re-score the run at one boundary.

Usage: py -3.10 -I tools/audit_brakes.py <slug> <script.txt> <lo_s> <hi_s> [boundary=B6] [workdir=.]
Cost:  none (a diagnostic). It prints, for the base and for each brake interval starting in [lo, hi]:
       (raw delta ms vs the reference, adjusted delta ms, speed km/h, wheels) at the boundary,
       or None if the variant never reaches it. An interval whose removal leaves the line unchanged does nothing.
Limits: an interval is the span from a "press down" to the next "rel down". Removing it deletes every
       "press down" line inside it, so overlapping presses go too. Writes tmp_audit.txt in workdir.
       About 0.5 s per variant through harness/score.py --json.
Session: W1109-174700. On g5 (bonus-a8:1109174535-5036450052) it found 4 of 7 air brakes with exactly zero
       effect. The h3/h4 leads were built on the cleaned base.
"""
import sys, os, subprocess, json, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
slug, path, lo, hi = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
bid = sys.argv[5] if len(sys.argv) > 5 else 'B6'
wd = sys.argv[6] if len(sys.argv) > 6 else '.'
src = open(path).read().splitlines()

def score(lines):
    p = os.path.join(wd, 'tmp_audit.txt')
    open(p, 'w').write('\n'.join(lines) + '\n')
    o = subprocess.run(['py', '-3.10', '-I', os.path.join(ROOT, 'harness', 'score.py'), slug, p, '--json'],
                       capture_output=True, text=True).stdout
    for b in json.loads(o).get('boundaries', []):
        if b.get('id') == bid and b.get('run'):
            r = b['run']
            return (round(r['t_ms'] - b['reference']['t_ms'], 2), b.get('adjusted_delta_ms'), r['speed_kmh'], r['wheels_on_ground'])
    return None

iv, on = [], None
for l in src:
    m = re.match(r'([\d.]+) (press|rel) down', l)
    if not m:
        continue
    t = float(m.group(1))
    if m.group(2) == 'press' and on is None:
        on = t
    elif m.group(2) == 'rel' and on is not None:
        iv.append((on, t)); on = None
print('base', score(src))
for a, b in iv:
    if lo <= a <= hi:
        new = [l for l in src if not (re.match(r'([\d.]+) press down', l) and a <= float(l.split()[0]) < b)]
        print(a, b, score(new))
