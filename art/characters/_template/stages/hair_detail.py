"""Short, messy hair for the bare head (template 1.5): tapered locks growing out of the cropped hair
shell of stage 03. They are opaque geometry (no alpha cards to sort or shimmer) and belong to the
`hair` mesh, which is hidden while the helmet is worn; `hair_helmet` keeps the plain pressed shell.

Each lock is a bent, tapered strip of 3 triangles (the skin material is double-sided). Its UVs sit in the shell's own island next to
its root, so the texture layout and the shared hair cell do not change (stage 05 colours hair by
position)."""
from __future__ import annotations

import math
import random

import bmesh
from mathutils import Quaternion, Vector

LOCKS = 520
Z = Vector((0, 0, 1))


def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def add_locks(hair, over, report, seed=8):
    """over(p): height of world point p above the hairline (m)."""
    rng = random.Random(seed)
    me, mw = hair.data, hair.matrix_world
    inv = mw.inverted()
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    tops = max((mw @ v.co).z for v in bm.verts)
    faces, weights = [], []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        o = over(c)
        if o < 0.004:
            continue
        crown = _smooth(tops - 0.085, tops - 0.02, c.z)
        if crown < 0.06:
            continue                       # the cropped sides and back stay a plain shell
        faces.append((f, c, (mw.to_3x3() @ f.normal).normalized(), crown, o))
        weights.append(f.calc_area() * (0.55 + 1.2 * crown))
    picks = rng.choices(range(len(faces)), weights=weights, k=LOCKS)
    for i in picks:
        f, c, n, crown, o = faces[i]
        ls = f.loops
        w = [rng.random() + 0.05 for _ in ls]
        s = sum(w)
        root = sum((l.vert.co * k for l, k in zip(ls, w)), Vector()) / s
        uv0 = Vector((sum(l[uvl].uv.x * k for l, k in zip(ls, w)) / s, sum(l[uvl].uv.y * k for l, k in zip(ls, w)) / s))
        root = mw @ root
        front = _smooth(0.0, -0.07, root.y + 0.02) * crown
        # Growth: forward and across on top, swept up off the forehead at the front, down at the sides and back.
        flow = Vector((0.45, -0.8, 0.0)) * crown * (1 - front) + Vector((0.85, -0.35, 0.30)) * front + Vector((0.0, 0.25, -1.0)) * (1 - crown)
        flow = Quaternion(n, math.radians(rng.gauss(0, 21))) @ flow
        t = flow - n * flow.dot(n)
        t = t.normalized() if t.length > 1e-4 else n.orthogonal().normalized()
        lift = 0.13 + 0.13 * crown + 0.16 * front + rng.uniform(-0.08, 0.10)   # 10-20 deg off the skull (review 05c-2: spikes)
        length = (0.018 + 0.027 * crown) * rng.uniform(0.7, 1.35) * (0.45 + 0.55 * _smooth(0.0, 0.03, o))
        width = (0.0034 + 0.0020 * crown) * rng.uniform(0.8, 1.25)
        d0 = (t + n * lift).normalized()
        d1 = (t - n * 0.22 - Z * 0.10).normalized()                 # the tip bends over with its own weight
        side = d0.cross(n).normalized()
        up = side.cross(d0).normalized()
        p0, p1 = root - n * 0.002, root + d0 * length * 0.5
        tip = p1 + (d0 * 0.35 + d1 * 0.65) * length * 0.5

        def ring(p, k):
            return [bm.verts.new(inv @ (p + v * width * k)) for v in (side + up * 0.25, -side + up * 0.25)]
        a, b, e = ring(p0, 1.0), ring(p1, 0.72), bm.verts.new(inv @ tip)
        new = [bm.faces.new((a[1], a[0], b[0], b[1])), bm.faces.new((b[1], b[0], e))]
        for nf in new:
            nf.normal_update()
            if nf.normal.dot(inv.to_3x3() @ (n + up)) < 0:
                nf.normal_flip()
        along = {**{v: 0.0 for v in a}, **{v: 0.5 for v in b}, e: 1.0}
        across = {a[0]: 0.0, a[1]: 1.0, b[0]: 0.1, b[1]: 0.9, e: 0.5}
        for nf in new:
            nf.smooth = True
            nf.material_index = f.material_index
            for l in nf.loops:
                l[uvl].uv = uv0 + Vector((across[l.vert] * 0.006, along[l.vert] * 0.010))
    bm.faces.ensure_lookup_table()
    bm.to_mesh(me)
    bm.free()
    report["hair"]["locks"] = LOCKS
    report["hair"]["triangles"] = sum(len(p.vertices) - 2 for p in me.polygons)
