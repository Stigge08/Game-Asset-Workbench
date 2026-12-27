"""Parts shared by the fixed guns. Sizes in centimetres from the middle of the foot, on the floor: (forward, up, left).

The weapon kit is used at a tenth of the real size, so one of its millimetres is one centimetre here.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from kit import curve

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


def console(k, back=0.0):
    """Behind the mast at chest height: screen, two grips with triggers, a hood against the sun. back: how much further from the middle than on a slim mast."""
    had = set(k.parts)
    k.prism("console_arm", [(-14, 96, 2), (-28, 106, 2), (-28, 116, 2), (-14, 116, 2)], 7, "paint", ch=0.8)
    k.prism("console", [(-22, 104, 2), (-36, 104, 2), (-40, 112, 2), (-31, 137, 2), (-22, 137, 2)], 19, "paint", ch=1.0)
    n = (math.cos(math.radians(20)), math.sin(math.radians(20)))        # the slope of its face, towards the gunner's eyes
    a, b = (-40, 112), (-31, 137)
    at = lambda t, out: (a[0] + (b[0] - a[0]) * t - n[0] * out, a[1] + (b[1] - a[1]) * t + n[1] * out)      # noqa: E731
    k.prism("screen_frame", [at(0.24, -0.5), at(0.24, 1.0), at(0.92, 1.0), at(0.92, -0.5)], 13.5, "metal", ch=0.35)
    k.prism("screen", [at(0.30, 0.2), at(0.30, 1.25), at(0.86, 1.25), at(0.86, 0.2)], 12.0, "screen")
    for i, (t0, t1, half, l) in enumerate(((0.572, 0.588, 5.0, 6.2), (0.572, 0.588, 5.0, -6.2)) if k.hi else ()):          # aiming mark and readings on the screen
        k.prism(f"glow{i}", [at(t0, 1.0), at(t1, 1.0), at(t1, 1.45), at(t0, 1.45)], half - 1.6, "glow", left=l)
    for i, (t0, t1, half, l) in enumerate(((0.40, 0.53, 0.18, 0), (0.63, 0.76, 0.18, 0), (0.79, 0.82, 2.6, 8.4), (0.34, 0.37, 1.8, 9.2), (0.34, 0.37, 3.4, -7.4)) if k.hi else ()):
        k.prism(f"glow_{i}", [at(t0, 1.0), at(t1, 1.0), at(t1, 1.45), at(t0, 1.45)], half, "glow", left=l)
    k.prism("hood", [(-22, 136), (-22, 139), (-43, 144.5), (-43, 143.2)], 19.5, "paint", ch=0.3)
    for s in (-1, 1):
        k.prism(f"hood_side{s}", [(-24, 136), (-24, 139), (-43, 144), (-34, 128)], 0.6, "paint", left=s * 19.2, ch=0.2)
        tube(k, f"grip_bar{s}", curve([(-36, 108, s * 17), (-43, 108, s * 19), (-48, 111, s * 21), (-49.5, 116, s * 21)], 3), 1.3, "metal", n=(12, 6))
        k.lathe(f"grip{s}", [(0, 2.0), (1, 2.3), (6, 2.0), (11, 2.3), (13, 1.8)], "rubber", 113, s * 21, segs=(20, 8), d=(0.1, 1, 0), at=-49.2)
        k.box(f"trigger{s}", -47.2, -46.0, 120, 123.4, 0.8, "red", left=s * 21, ch=0.2)
    if k.hi:
        for i in range(5):
            k.lathe(f"button{i}", [(-0.2, 0.9), (0.9, 0.9), (1.1, 0.6)], "red" if i == 0 else "metal", at(0.12, 0)[1], -9 + i * 4.5, segs=(14, 6), d=(-n[0], n[1], 0), at=at(0.12, 0)[0])
    k.box("key_box", -33, -23, 108, 126, 2.4, "metal", left=20.6, ch=0.5, r=1)
    if back:
        for o in k.parts:
            if o not in had:
                o.data.transform(Matrix.Translation((0, back * 0.001, 0)))


def shell(k, name, a0, a1, l0, l1, rad, out=0.0, thick=8.0, mat="paint", node="turn", pivot=0.0, ch=0.8, step=(4.5, 11.0)):
    """A curved armour plate: the piece between a0 and a1 degrees (0 forward, 90 up) and l0..l1 left of a drum round the tilt axis. rad(l) is the drum's radius; out lifts the plate off it."""
    n = max(1, math.ceil((a1 - a0) / k.seg(*step)))
    ls = [l0, *[x for x in rad.breaks if l0 + 0.5 < x < l1 - 0.5], l1]
    bm, P = bmesh.new(), lambda a, r, l: bm.verts.new((l * 0.001, -r * math.cos(a) * 0.001, (pivot + r * math.sin(a)) * 0.001))          # noqa: E731
    rows = [[[P(math.radians(a0 + (a1 - a0) * i / n), rad(l) + out - d, l) for l in ls] for i in range(n + 1)] for d in (0, thick)]
    for g, flip in ((rows[0], False), (rows[1], True)):
        for i in range(n):
            for j in range(len(ls) - 1):
                q = (g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j])
                bm.faces.new(q[::-1] if flip else q)
    rim = lambda g: [*g[0], *[r[-1] for r in g[1:]], *g[-1][-2::-1], *[r[0] for r in g[-2:0:-1]]]                                    # noqa: E731
    A, B = rim(rows[0]), rim(rows[1])
    for i in range(len(A)):
        m = (i + 1) % len(A)
        bm.faces.new((A[i], B[i], B[m], A[m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return k.add(name, bm, mat, node, ch)


def drum_bolts(k, name, places, rad, pivot, out, r=1.6, h=1.6, mat="steel", node="turn"):
    """Bolt heads on a drum's plates: places are (degrees, left)."""
    if k.hi:
        for i, (a, l) in enumerate(places):
            t = math.radians(a)
            q = rad(l) + out
            k.lathe(f"{name}{i}", [(-0.6, r), (h * 0.7, r), (h, r * 0.75)], mat, pivot + q * math.sin(t), l, node, (6, 6), d=(math.cos(t), math.sin(t), 0), at=q * math.cos(t), smooth=20)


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

