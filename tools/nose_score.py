"""nose_score.py: print a ForeverTAS scripted-target score for the car's nose direction (from car.yaw, car.pitch).
Usage: py -3.10 -I tools/nose_score.py YAWDEG PITCHDEG WEIGHT [x y z posweight]
       (YAWDEG/PITCHDEG in sampler/telemetry convention, as state_dump.py prints them)
Term = WEIGHT*(1 - n.t), n = (sinY cosP, sinP, cosY cosP), P = -car.pitch; sin/cos by 10th-order series
(error < 0.03 at pi). The score scripts have no sin/cos, and Euler terms trade yaw against pitch near pitch 80.
Written by W1114-214518 (agents/W1114-214518/a2-a7). Pass the output as --score to tools/ftas_search.py.
Only about one extra short term (e.g. a roll term) fits under the 256-instruction limit of a score."""
import math, sys
def cos_(x):
    q = f"({x}*{x})"
    return f"(1-{q}/2*(1-{q}/12*(1-{q}/30*(1-{q}/56*(1-{q}/90)))))"
def sin_(x):
    q = f"({x}*{x})"
    return f"({x}*(1-{q}/6*(1-{q}/20*(1-{q}/42*(1-{q}/72)))))"
Y, P, W = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
y, p = math.radians(Y), math.radians(P)
t = (math.sin(y)*math.cos(p), math.sin(p), math.cos(y)*math.cos(p))
cy, sy, cp = cos_("car.yaw"), sin_("car.yaw"), cos_("car.pitch")
sp = "(0-" + sin_("car.pitch") + ")"
dot = f"{t[0]:.4f}*{sy}*{cp} + {t[1]:.4f}*{sp} + {t[2]:.4f}*{cy}*{cp}"
s = f"{W}*(1-({dot}))"
if len(sys.argv) > 4:
    x, yy, z, pw = sys.argv[4:8]
    s = f"{pw}*distance(car.position,({x},{yy},{z})) + " + s
print("min " + s)
