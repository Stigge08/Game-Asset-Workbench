"""How a wreck comes to rest: the drop and lean of its body, and where its loose parts lie.

settle(co, bone_of, wheels, gone) works on plain numbers: vertices (fwd, up, left) with the bone of each.
The body tips until it stands on three points; no springs. Used by the renders, the ground checks and the manifest.
"""
import numpy as np


def rot(pitch, roll):
    """Pitch: nose down is positive. Roll: leaning right (negative left) is positive. Radians, about the vehicle origin."""
    cp, sp, cr, sr = np.cos(pitch), np.sin(pitch), np.cos(roll), np.sin(roll)
    P = np.array([[cp, sp, 0], [-sp, cp, 0], [0, 0, 1]])                               # (fwd, up, left)
    R = np.array([[1, 0, 0], [0, cr, sr], [0, -sr, cr]])
    return P @ R


def settle(co):
    """Drop (m, down), pitch and roll (rad) that stand the points on flat ground."""
    # Walk the supporting plane of the lower hull that holds the centre of mass .
    low = co[co[:, 1] < np.percentile(co[:, 1], 40)]
    com = np.array([0.28, -0.15])                                                      # the engine is ahead of the middle
    p = r = 0.0
    for _ in range(400):
        q = low @ rot(p, r).T
        h = q[:, 1] - q[:, 1].min()
        s = q[h < 0.0015][:, [0, 2]]
        # tip towards the side of the contact patch where the centre of mass hangs over
        d = com - s.mean(0)
        if len(s) >= 3 and inside(com, s):
            break
        n = nearest(com, s)
        d = com - n
        L = np.linalg.norm(d)
        if L < 1e-4:
            break
        p += 0.0006 * d[0] / L
        r += 0.0006 * -d[1] / L
    return float((low @ rot(p, r).T)[:, 1].min()), p, r


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def hull(s):
    s = sorted(map(tuple, s))
    out = []
    for seq in (s, s[::-1]):
        part = []
        for q in seq:
            while len(part) > 1 and cross(part[-2], part[-1], q) <= 0:
                part.pop()
            part.append(q)
        out += part[:-1]
    return out


def inside(c, s):
    h = hull(s)
    return len(h) > 2 and all(cross(a, b, c) >= 0 for a, b in zip(h, h[1:] + h[:1]))


def nearest(c, s):
    h = [np.array(x) for x in hull(s)] or [s.mean(0)]
    best = None
    for a, b in zip(h, h[1:] + h[:1]):
        t = np.clip(np.dot(c - a, b - a) / max(1e-9, np.dot(b - a, b - a)), 0, 1)
        q = a + (b - a) * t
        if best is None or np.linalg.norm(c - q) < np.linalg.norm(c - best):
            best = q
    return best
