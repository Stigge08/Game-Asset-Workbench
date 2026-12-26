"""Shared crawler tracks: a chain of separate links around idler, road wheels and sprocket.

The chain rolls with one shape key per side: at 1 every link stands where the next one stood at 0, so the game runs the
value from 0 to 1 and starts over. Each road wheel has a `track_<side><n>` bone that moves straight up and down with it;
the links on the ground share their weight between the two nearest ones, so the chain follows the ground.
All positions are (fwd, up) of the pin line, seen from the side.
"""
import math

import bmesh
from mathutils import Vector

from vehicle_lib import W

V2 = lambda f, u: Vector((f, u))                                                         # noqa: E731
left = lambda t: V2(-t.y, t.x)                                                           # noqa: E731


class Path:
    """Tight belt around circles [(fwd, up, radius)] in the order front, ground front to rear, rear."""

    def __init__(self, circles):
        n, legs = len(circles), []
        for i in range(n):
            a, b = circles[i], circles[(i + 1) % n]
            d = V2(*b[:2]) - V2(*a[:2])
            e, s = d.normalized(), (a[2] - b[2]) / d.length
            o = left(e) * math.sqrt(1 - s * s) + e * s                                    # outward direction on this straight
            legs.append((V2(*a[:2]) + o * a[2], V2(*b[:2]) + o * b[2], o))
        self.parts, self.length, self.arcs = [], 0.0, {}
        for i in range(n):
            p, q, o = legs[i]
            self._put(("line", p, (q - p).normalized(), (q - p).length))
            c, nxt = circles[(i + 1) % n], legs[(i + 1) % n][2]
            turn = (math.atan2(o.y, o.x) - math.atan2(nxt.y, nxt.x)) % (2 * math.pi)      # clockwise
            self.arcs[(i + 1) % n] = (self.length, self.length + turn * c[2])
            self._put(("arc", V2(*c[:2]), math.atan2(o.y, o.x), turn * c[2], c[2]))

    def _put(self, x):
        self.parts.append((self.length, x))
        self.length += x[3]

    def at(self, s):
        """Point, direction of travel and outward normal at length s."""
        s %= self.length
        for s0, x in reversed(self.parts):
            if s >= s0:
                if x[0] == "line":
                    return x[1] + x[2] * (s - s0), x[2], left(x[2])
                a = x[2] - (s - s0) / x[4]
                o = V2(math.cos(a), math.sin(a))
                return x[1] + o * x[4], V2(o.y, -o.x), o


def fit(circles, sprocket, teeth, pitch):
    """Give the sprocket the radius at which its teeth meet a whole number of links: returns circles, path and link count."""
    circles = [tuple(c) for c in circles]
    count = round(Path(circles).length / pitch)
    for _ in range(30):
        p = Path(circles)
        c = circles[sprocket]
        circles[sprocket] = (c[0], c[1], p.length / count * teeth / (2 * math.pi))
    return circles, Path(circles), count


def solid(boxes):
    """Boxes with cut corners: (t0, t1, n0, n1, l0, l1, taper along t at n0, the same at n1, taper across at n1) in link space (travel, outward, left)."""
    verts, faces = [], []
    for t0, t1, n0, n1, l0, l1, a, b, c in boxes:
        k = len(verts)
        verts += [(t, n, l) for n, d, e in ((n0, a, 0), (n1, b, c)) for t, l in ((t0 + d, l0 + e), (t1 - d, l0 + e), (t1 - d, l1 - e), (t0 + d, l1 - e))]
        faces += [[k + i for i in q] for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    return verts, faces


def shoe(pitch):
    """One link, 60 cm wide: steel shoe with end connectors, guide horn, two rubber pads. name -> (colour, solid)."""
    h = pitch / 2
    link = solid([(-.066, .066, -.022, .024, a * .046 if a > 0 else -.250, .250 if a > 0 else -.046, .012, .006, 0) for a in (1, -1)]
                    + [(h - .052, h + .052, -.030, .030, a * .258 if a > 0 else -.300, .300 if a > 0 else -.258, .012, .012, .004) for a in (1, -1)]
                    + [(-.056, .056, -.026, .026, -.048, .048, .008, .008, 0), (h - .030, h + .030, -.018, .018, -.262, .262, .008, .008, 0)])
    horn = solid([(-.045, .045, -.118, -.020, -.026, .026, .026, 0, 0)])
    pad = solid([(-.058, .058, .022, .055, a * .062 if a > 0 else -.238, .238 if a > 0 else -.062, 0, .012, .012) for a in (1, -1)])
    return {"link": ("track", link), "horn": ("track", horn), "pad": ("rubber", pad)}


def lay(v, side, sign, centre_left, path, count, shapes, wheels, blend):
    """Lay the chain. shapes: name -> (colour, solid). wheels: [(fwd, bone)] front to rear. blend: how far the ramps in front and behind follow the outer wheels (m)."""
    pitch = path.length / count
    for i in range(count):
        for name, (colour, (verts, faces)) in shapes.items():
            def place(s):
                out = []
                for t, n, l in verts:
                    p, d, o = path.at(s)
                    q = p + d * t + o * n
                    out.append(W(q.x, q.y, sign * (centre_left + l)))
                return out
            here, there = place(i * pitch), place((i + 1) * pitch)
            bm = bmesh.new()
            vs = [bm.verts.new(p) for p in here]
            for f in faces:
                bm.faces.new([vs[k] for k in f])
            o = v._add(f"track_{name}_{side}_{i}", bm, "body", colour, 0, 30)
            roll = o.data.attributes.new("roll", "FLOAT_VECTOR", "POINT")
            roll.data.foreach_set("vector", [x for a, b in zip(here, there) for x in b - a])
            sid = o.data.attributes.new("roll_side", "INT", "POINT")
            sid.data.foreach_set("value", [1 if sign > 0 else 2] * len(here))
            groups = {}
            for k, p in enumerate(here):
                for b, w in follow(-p.y, p.z, wheels, blend):
                    groups.setdefault(b, []).append((k, w))
            o.vertex_groups.clear()
            for b, members in groups.items():
                g = o.vertex_groups.new(name=b)
                for k, w in members:
                    g.add([k], w, "REPLACE")
    return pitch


def follow(f, u, wheels, blend):
    """Which bones a point of the chain follows: the ground run and its two ramps go with the road wheels, the rest with the body."""
    first, last = wheels[0], wheels[-1]
    if u > 0.62:
        return [("body", 1.0)]
    if f >= first[0] or f <= last[0]:
        end = first if f >= first[0] else last
        w = max(0.0, 1 - abs(f - end[0]) / blend)
        return [(b, x) for b, x in ((end[1], w), ("body", 1 - w)) if x > 1e-3]
    for (fa, a), (fb, b) in zip(wheels, wheels[1:]):
        if fb <= f <= fa:
            w = (f - fb) / (fa - fb)
            return [(n, x) for n, x in ((a, w), (b, 1 - w)) if x > 1e-3]


def shape_keys(v):
    """After assemble(): the rolling chain as shape keys track_l and track_r."""
    me = v.mesh.data
    n = len(me.vertices)
    roll, side, co = [0.0] * (3 * n), [0] * n, [0.0] * (3 * n)
    me.attributes["roll"].data.foreach_get("vector", roll)
    me.attributes["roll_side"].data.foreach_get("value", side)
    me.vertices.foreach_get("co", co)
    v.mesh.shape_key_add(name="Basis")
    for name, s in (("track_l", 1), ("track_r", 2)):
        k = v.mesh.shape_key_add(name=name)
        k.data.foreach_set("co", [c + (roll[i] if side[i // 3] == s else 0.0) for i, c in enumerate(co)])
        k.value = 0
    me.attributes.remove(me.attributes["roll"])
    me.attributes.remove(me.attributes["roll_side"])


def toothed(teeth, root, tip, width_root, width_tip, start):
    """Side outline of a sprocket ring (fwd, up); start: angle of one tooth."""
    out = []
    for i in range(teeth):
        a = start + 2 * math.pi * i / teeth
        for r, d in ((root, -width_root / root), (tip, -width_tip / tip), (tip, width_tip / tip), (root, width_root / root)):
            out.append((r * math.cos(a + d), r * math.sin(a + d)))
    return out


# ---------------------------------------------------------------- detail levels (used by export.py)


def thin(bm, parts):
    """LOD1: of each link only the two shoes stay; their ends and the hinge are too small to see."""
    pl, count = bm.faces.layers.int["part"], {}
    gone = []
    for f in bm.faces:
        p = f[pl]
        if parts[p].startswith("track_link"):
            count[p] = count.get(p, 0) + 1
            if count[p] > 12:                                                              # six faces per box, shoes first
                gone.append(f)
        elif parts[p].startswith("track_pad"):                                             # the side of a pad that lies on its shoe
            count[p] = count.get(p, 0) + 1
            if count[p] % 6 == 1:
                gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")


def belt(bm, parts, every, spots):
    """Far levels: a closed belt through every n-th link in place of the chain. spots: two places on the texture sheet, taken in turn."""
    pl, dl, uvl = bm.faces.layers.int["part"], bm.verts.layers.deform.active, bm.loops.layers.uv.active
    rings, chain = {}, [f for f in bm.faces if parts[f[pl]].startswith("track_")]
    links = {}
    for f in chain:
        if parts[f[pl]].startswith("track_link"):
            links.setdefault(f[pl], set()).update(v.index for v in f.verts)
    bm.verts.ensure_lookup_table()
    for p, vs in links.items():
        side, i = parts[p].split("_")[2:4]
        a, b, c, d = (bm.verts[sorted(vs)[k]] for k in (3, 7, 12, 8))                       # inner left, outer left, outer right, inner right
        if int(i) % every == 0:
            pts = [a.co + (a.co - d.co) * .09, b.co + (b.co - c.co) * .09 + (b.co - a.co) * .65, c.co + (c.co - b.co) * .09 + (c.co - d.co) * .65, d.co + (d.co - a.co) * .09]
            rings.setdefault(side, []).append((int(i), p, pts, [dict(q[dl].items()) for q in (a, b, c, d)]))
    new = []
    for side, rs in rings.items():
        rs.sort(key=lambda r: r[0])
        vs = []
        for _, p, pts, weights in rs:
            row = [bm.verts.new(q) for q in pts]
            for q, w in zip(row, weights):
                for g, x in w.items():
                    q[dl][g] = x
            vs.append((p, row))
        for i, ((p, r), (_, s)) in enumerate(zip(vs, vs[1:] + vs[:1])):
            for k in range(4):
                f = bm.faces.new((r[k], r[(k + 1) % 4], s[(k + 1) % 4], s[k]))
                f[pl], f.smooth = p, False
                for l in f.loops:
                    l[uvl].uv = spots[i % 2]
                new.append(f)
    bmesh.ops.delete(bm, geom=chain, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in new if f.is_valid])


def split(ob, parts):
    """Near levels: the chains become a mesh of their own, so that only they carry the shape keys. Returns it."""
    import bpy
    out = ob.copy()
    out.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(out)
    for x, mine in ((ob, False), (out, True)):
        bm = bmesh.new()
        bm.from_mesh(x.data)
        pl = bm.faces.layers.int["part"]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if parts[f[pl]].startswith("track_") != mine], context="FACES")
        bm.to_mesh(x.data)
        bm.free()
    ob.shape_key_clear()
    return out
