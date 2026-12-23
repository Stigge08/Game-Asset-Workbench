"""Key interpolation shared by the clip stages (08b, 08c, 08d).

Easing every segment with a smoothstep stops the whole body at every key, which reads as robotic.
Here each value runs through its keys on a monotone cubic (Fritsch-Carlson / PCHIP):
- a value that keeps going in the same direction passes the key without stopping;
- a value that turns round or holds has zero speed there, so holds, contacts and planted feet stay put;
- no value ever leaves the range of its two neighbouring keys, so joint limits and clearances
  checked at the keys are not overshot.
Key times and poses are unchanged."""
from __future__ import annotations

from mathutils import Matrix, Quaternion, Vector


def _tangent(h0, d0, h1, d1):
    if d0 * d1 <= 0.0:
        return 0.0
    w1, w2 = 2 * h1 + h0, h1 + 2 * h0
    return (w1 + w2) / (w1 / d0 + w2 / d1)


def segment(ts, t):
    """Index i of the segment [i, i + 1] holding t (clamped)."""
    i = 0
    while i < len(ts) - 2 and t > ts[i + 1] + 1e-9:
        i += 1
    return i


def value(ts, vs, t, i, loop=False, open_ends=False):
    """Scalar at t in segment i. loop: slopes wrap round; open_ends: the clip starts and ends in
    motion (one-sided slope); otherwise it starts and ends at rest."""
    n = len(ts)
    if n == 1 or t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    h = lambda j: max(1e-6, ts[j + 1] - ts[j])                     # noqa: E731
    d = lambda j: (vs[j + 1] - vs[j]) / h(j)                        # noqa: E731

    def slope(j):
        if 0 < j < n - 1:
            return _tangent(h(j - 1), d(j - 1), h(j), d(j))
        if loop:
            return _tangent(h(n - 2), d(n - 2), h(0), d(0))
        return (d(0) if j == 0 else d(n - 2)) if open_ends else 0.0
    H = h(i)
    u = (t - ts[i]) / H
    u2, u3 = u * u, u * u * u
    return ((2 * u3 - 3 * u2 + 1) * vs[i] + (u3 - 2 * u2 + u) * H * slope(i)
            + (3 * u2 - 2 * u3) * vs[i + 1] + (u3 - u2) * H * slope(i + 1))


def params(ts, bodies, t, i, **kw):
    """Parameter dict (numbers or tuples of numbers) at t; a parameter a key leaves out is 0 there."""
    names = {}
    for b in bodies:
        for k, v in b.items():
            names.setdefault(k, v)
    out = {}
    for k, v0 in names.items():
        zero = tuple(0.0 for _ in v0) if isinstance(v0, tuple) else 0.0
        vals = [b.get(k, zero) for b in bodies]
        if isinstance(v0, tuple):
            out[k] = tuple(value(ts, [v[c] for v in vals], t, i, **kw) for c in range(len(v0)))
        else:
            out[k] = value(ts, vals, t, i, **kw)
    return out


def tuple_track(ts, vals, t, i, **kw):
    return tuple(value(ts, [v[c] for v in vals], t, i, **kw) for c in range(len(vals[0])))


def frame(ts, mats, t, i):
    """Rigid frame at t. mats may hold None where a key has no frame; the motion starts and ends at
    rest next to a gap."""
    lo, hi = i, i + 1
    while lo > 0 and mats[lo - 1] is not None and lo > i - 1:
        lo -= 1
    while hi < len(ts) - 1 and mats[hi + 1] is not None and hi < i + 2:
        hi += 1
    tt = ts[lo:hi + 1]
    pos, rot = [], []
    for m in mats[lo:hi + 1]:
        p, q, _ = m.decompose()
        if rot and q.dot(rot[-1]) < 0.0:
            q = -q
        pos.append(p)
        rot.append(q)
    j = i - lo
    p = Vector([value(tt, [v[c] for v in pos], t, j) for c in range(3)])
    q = Quaternion([value(tt, [v[c] for v in rot], t, j) for c in range(4)]).normalized()
    return Matrix.LocRotScale(p, q, None)
