"""Double-wishbone kinematics in the axle plane (up, left), for the left wheel. Pure Python, no Blender.

table() moves the wheel through its travel and returns what the runtime needs to pose the corner:
angles of both arms, sideways shift of the hub (outboard +) and camber (top inboard +).
"""
import math


def _hit(a, ra, b, rb, near):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    t = (ra * ra - rb * rb + d * d) / (2 * d)
    h = math.sqrt(max(0.0, ra * ra - t * t))
    mx, my = a[0] + dx * t / d, a[1] + dy * t / d
    c = [(mx - dy * h / d, my + dx * h / d), (mx + dy * h / d, my - dx * h / d)]
    return min(c, key=lambda p: math.dist(p, near))


def solve(s, hub_up, ang):
    """Lower arm turned by ang (rad, outboard end up +). Points are (left, up)."""
    lp, up = (s["lowerPivot"][1], s["lowerPivot"][0]), (s["upperPivot"][1], s["upperPivot"][0])
    k = s["kingpinLeft"]
    lb0, ub0 = (k, s["lowerBallUp"]), (k, s["upperBallUp"])
    c, n = math.cos(ang), math.sin(ang)
    x, y = lb0[0] - lp[0], lb0[1] - lp[1]
    lb = (lp[0] + x * c - y * n, lp[1] + x * n + y * c)
    ub = _hit(up, math.dist(up, ub0), lb, math.dist(lb0, ub0), (ub0[0], ub0[1] + lb[1] - lb0[1]))
    camber = -math.atan2(ub[0] - lb[0], ub[1] - lb[1])          # top toward the centre line = +
    h = hub_up - lb0[1]
    hub = (lb[0] - math.sin(camber) * h, lb[1] + math.cos(camber) * h)
    a0 = math.atan2(ub0[1] - up[1], ub0[0] - up[0])
    return {"travel": hub[1] - hub_up, "lateral": hub[0] - k, "camber": camber, "lower": ang,
            "upper": math.atan2(ub[1] - up[1], ub[0] - up[0]) - a0}


def table(s, hub_up, n=13):
    rows = []
    for i in range(n):
        want = -s["droop"] + (s["bump"] + s["droop"]) * i / (n - 1)
        lo, hi = -0.8, 0.8
        for _ in range(60):
            mid = (lo + hi) / 2
            if solve(s, hub_up, mid)["travel"] < want:
                lo = mid
            else:
                hi = mid
        rows.append(solve(s, hub_up, (lo + hi) / 2))
    d = math.degrees
    return {"travel": [round(r["travel"], 4) for r in rows], "lateral": [round(r["lateral"], 5) for r in rows],
            "camberDeg": [round(d(r["camber"]), 3) for r in rows], "lowerDeg": [round(d(r["lower"]), 3) for r in rows],
            "upperDeg": [round(d(r["upper"]), 3) for r in rows]}


if __name__ == "__main__":
    import json
    import sys
    spec = json.load(open(sys.argv[1]))
    for k, v in table(spec["suspension"], spec["wheel"]["radius"]).items():
        print(k, v)
