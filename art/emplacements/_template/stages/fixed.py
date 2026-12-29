"""Parts shared by the fixed guns. Sizes in centimetres from the middle of the foot, on the floor: (forward, up, left).

The weapon kit is used at a tenth of the real size, so one of its millimetres is one centimetre here.
"""
import math

import bmesh
import bpy
from mathutils import Vector

UP = (0, 1, 0)


def ring_at(n, r, turn=0.0):
    return [(r * math.cos(2 * math.pi * i / n + turn), r * math.sin(2 * math.pi * i / n + turn)) for i in range(n)]


def bolts(k, name, places, up, r, h, mat="steel", node=None, real=False):
    """Hexagon heads standing on a level face; only the fine model has them, unless real."""
    if k.hi or real:
        for i, (f, l) in enumerate(places):
            k.lathe(f"{name}{i}", [(-0.3, r), (h * 0.8, r), (h, r * 0.8)], mat, up, l, node, (6, 6), d=UP, at=f, smooth=20)


def side_bolts(k, name, places, face, r, h, side=1, mat="steel", node=None):
    if k.hi:
        for i, (f, u) in enumerate(places):
            k.lathe(f"{name}{i}", [(-0.3, r), (h * 0.8, r), (h, r * 0.8)], mat, u, face, node, (6, 6), d=(0, 0, side), at=f, smooth=20)


def tube(k, name, path, r, mat, node=None, n=(12, 6), up=None):
    """up: a direction the path never runs along (default straight up), or the tube folds over itself."""
    return k.sweep(name, path, k.ring(r, n), mat, node, smooth=50, up=up)


def foot(k, plate=42.0):
    """The round foot plate, bolted to the floor."""
    k.lathe("foot_plate", [(0, plate), (3.4, plate), (4.6, plate - 1.2), (4.6, 0)], "paint", 0, 0, segs=(64, 24), d=UP)
    bolts(k, "foot_bolt", ring_at(12, plate - 5), 4.6, 2.0, 2.2, real=True)


def gusset(k, name, r0, r1, u0, u1, yaw, half=1.0, mat="paint"):
    """A web plate between foot and column, standing out from the axis at yaw degrees."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    o = k.prism(name, [(r0 - 2, u0), (r1, u0), (r1, u0 + (3 if u1 > u0 else -3)), (r0 + 1.0, u1), (r0 - 2, u1)], half, mat, ch=0.25, segs=1)
    for v in o.data.vertices:                                       # forward = -Y, left = +X
        f, l = -v.co.y, v.co.x
        v.co.x, v.co.y = f * s + l * c, -(f * c - l * s)
    o.data.update()
    return o


# ------------------------------------------------------------------ damage
def warp(k, names, move):
    """Move the points of the named parts: move(f, u, l) -> (f, u, l) in cm. Turned parts lose their neat UV layout."""
    for o in k.parts:
        if not o.name.startswith(names):
            continue
        for v in o.data.vertices:
            f, u, l = move(-v.co.y * 1000, v.co.z * 1000, v.co.x * 1000)
            v.co = Vector((l * 0.001, -f * 0.001, u * 0.001))
        o.data.update()
        k.turned.pop(o.name, None)


def split(k, names, every):
    """More points along long parts, so that they can bend."""
    for o in k.parts:
        if o.name.startswith(names):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            lo, hi = (fn(v.co.y for v in bm.verts) for fn in (min, max))
            n = int((hi - lo) * 1000 / every)
            for i in range(1, n):
                bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, lo + (hi - lo) * i / n, 0), plane_no=(0, 1, 0))
            bm.to_mesh(o.data)
            bm.free()


def drop(k, names):
    """Leave the named parts out."""
    for o in [o for o in k.parts if o.name.startswith(names)]:
        k.parts.remove(o)
        k.turned.pop(o.name, None)
        bpy.data.objects.remove(o, do_unlink=True)


def shards(k, name, c, r, out, d, node, mat="paint", n=7, w=0.2, seed=0):
    """The torn edge of a hole round c (f, u, l), pushed out by out along d (f, u, l): n tongues bent away from the plate."""
    d = Vector(d).normalized()
    x = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
    y = d.cross(x)
    for i in range(n):
        a = 2 * math.pi * (i + 0.35 * math.sin(i * 2.3 + seed)) / n
        way, side = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        far, half = out * (0.45 + 0.55 * abs(math.sin(i * 1.7 + 1 + seed))), r * (0.24 + 0.16 * abs(math.sin(i * 2.9 + seed)))
        at = lambda g, h: tuple(Vector(c) + way * g + d * h)                                                      # noqa: E731, B023
        k.sweep(f"{name}{i}", [at(r * 1.14, 0), at(r * 0.96, far * 0.45), at(r * 1.02, far)], [(-w, -half), (w, -half), (w, half * 0.7), (-w, half)], mat, node, up=tuple(side))


def hole(k, name, f, u, l, r, depth, seed=0, d=(1, 0, 0)):
    """A ragged hole through a part."""

    o = next((o for o in k.parts if o.name == name), None)
    if o is None:
        return
    n = 15
    turn = [2 * math.pi * i / n + 0.16 * math.sin(i * 5.1 + seed) for i in range(n)]
    size = [r * (1 + 0.24 * math.sin(2 * a + seed) + 0.16 * math.sin(3 * a + 2.3 * seed) + 0.13 * math.sin(i * 4.4 + seed)) for i, a in enumerate(turn)]
    pts = [(math.cos(a) * s, math.sin(a) * s) for a, s in zip(turn, size)]
    along = Vector((d[2], -d[0], d[1])).normalized()
    side = along.cross(Vector((0, 0, 1)) if abs(along.z) < 0.9 else Vector((1, 0, 0))).normalized()
    top = side.cross(along)
    c = Vector((l, -f, u)) * 0.001
    bm = bmesh.new()
    rows = [[bm.verts.new(c + along * q * depth * 0.001 + side * x * 0.001 + top * y * 0.001) for x, y in pts] for q in (-1, 1)]
    bm.faces.new(rows[0]), bm.faces.new(rows[1][::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rows[0][i], rows[0][j], rows[1][j], rows[1][i]))
    k.cut(o, [k.add("cutter", bm, None)])
    k.turned.pop(name, None)

