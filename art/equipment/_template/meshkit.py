"""Points, faces and picture strips for small equipment, shared by the build scripts of this family.

STRIP names the strips of the one picture: (from, to) across, metres for one repeat upwards. Set it before building."""
import math

import bpy
from mathutils import Matrix, Vector

V, TAU = Vector, 2 * math.pi
STRIP = {}


class Mesh:
    """Points and faces with a strip of the picture for each face."""

    def __init__(self):
        self.v, self.f, self.uv, self.kind, self.dark = [], [], [], [], []

    def grid(self, rows, uvs, kind, shut=False, dark=None):
        """rows of points, one after the other; shut: the last point of a row joins the first (uvs then has one more)."""
        n, at = len(rows[0]), len(self.v)
        for i, r in enumerate(rows):
            self.v += r
            self.dark += [1.0 if dark is None else dark[i]] * n
        for i in range(len(rows) - 1):
            for j in range(n if shut else n - 1):
                k = (j + 1) % n
                self.f.append((at + i * n + j, at + i * n + k, at + (i + 1) * n + k, at + (i + 1) * n + j))
                self.uv.append((uvs[i][j], uvs[i][j + 1], uvs[i + 1][j + 1], uvs[i + 1][j]))
                self.kind.append(kind)

    def tube(self, path, r, sides, kind, closed=False, caps=False, up=None, dark=None, flat=None, turn=0.0):
        """A round bar along `path`; r a number or one for each point; flat=(a, b): a flat strap of these half measures, a across."""
        n, path = len(path), [V(p) for p in path]
        rs = r if isinstance(r, (list, tuple)) else [r] * n
        lo, hi, rep = STRIP[kind]
        t = [((path[(i + 1) % n] - path[i - 1]) if closed else (path[min(n - 1, i + 1)] - path[max(0, i - 1)])).normalized() for i in range(n)]
        a = V(up) if up else (V((0, 0, 1)) if abs(t[0].z) < 0.9 else V((1, 0, 0)))
        rows, uvs, run = [], [], 0.0
        band = sum((path[i + 1] - path[i]).length for i in range(n - 1)) if kind == "web" and not flat else 0      # a strap laid round: its length runs round the bar
        for i in range(n + (1 if closed else 0)):
            k = i % n
            a = (V(up) if up else a)
            a = (a - t[k] * a.dot(t[k])).normalized()
            b = t[k].cross(a)
            if flat:
                w, h = flat
                ring = [(w, h * .6), (w * .85, h), (-w * .85, h), (-w, h * .6), (-w, -h * .6), (-w * .85, -h), (w * .85, -h), (w, -h * .6)] if sides > 4 else [(w, h), (-w, h), (-w, -h), (w, -h)]
                rows.append([path[k] + a * x + b * y for x, y in ring])
                us = [(x / w * .5 + .5) for x, _ in ring]
                us = us + us[:1]
            else:
                rows.append([path[k] + (a * math.cos(TAU * (j + turn) / sides) + b * math.sin(TAU * (j + turn) / sides)) * rs[k] for j in range(sides)])
                us = [j / sides for j in range(sides + 1)]
            if i:
                run += (path[k] - path[i - 1]).length
            uvs.append([(lo + (hi - lo) * (.02 + .96 * min(1, run / band)), u * TAU * max(rs) / rep) for u in us] if band else [(lo + (hi - lo) * u, run / rep) for u in us])
        dk = dark if not dark or not closed else dark + dark[:1]
        self.grid(rows, uvs, kind, shut=True, dark=dk)
        if caps:
            for row, uvr, flip in ((rows[0], uvs[0], True), (rows[-1], uvs[-1], False)):
                at = len(self.v)
                self.v += row
                self.dark += [0.7] * len(row)
                ix, m = list(range(len(row))), sum(row, V()) / len(row)
                big = max((p - m).length for p in row)
                uv = [(lo + (hi - lo) * (.5 + .4 * (p - m).dot(a) / big), .5 * (p - m).dot(b) / rep) for p in row]
                self.f.append(tuple(at + q for q in (ix[::-1] if flip else ix)))
                self.uv.append(tuple(uv[::-1] if flip else uv))
                self.kind.append(kind)

    def moved(self, m):
        self.v = [m @ p for p in self.v]
        return self

    def add(self, o):
        at = len(self.v)
        self.v += o.v
        self.dark += o.dark
        self.f += [tuple(at + i for i in f) for f in o.f]
        self.uv += o.uv
        self.kind += o.kind
        return self

    def block(self, rings, kind, dark=None):
        """A closed body with flat ends from rings of points (each ring the same count, in turn round the body)."""
        lo, hi, rep = STRIP[kind]
        run, uvs = 0.0, []
        for i, r in enumerate(rings):
            if i:
                run += (sum(r, V()) / len(r) - sum(rings[i - 1], V()) / len(r)).length
            uvs.append([(lo + (hi - lo) * j / len(r), run / rep) for j in range(len(r) + 1)])
        self.grid(rings, uvs, kind, shut=True, dark=dark)
        for r, flip in ((rings[0], True), (rings[-1], False)):
            at = len(self.v)
            self.v += r
            self.dark += [1.0] * len(r)
            c = sum(r, V()) / len(r)
            a = (r[1] - r[0]).normalized()
            n = (r[1] - r[0]).cross(r[2] - r[0]).normalized()
            b, big = n.cross(a), max((p - c).length for p in r)
            f = tuple(range(at, at + len(r)))
            uv = tuple((lo + (hi - lo) * (.5 + .45 * (p - c).dot(a) / big), .5 * (p - c).dot(b) / rep) for p in r)
            self.f.append(f[::-1] if flip else f)
            self.uv.append(uv[::-1] if flip else uv)
            self.kind.append(kind)
        return self

    def build(self, name, material, shape=None):
        """material: kind -> bpy material (the same one for all kinds, once painted). shape: (name, other points)."""
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uv = me.uv_layers.new(name="UVMap")
        mats = []
        for k in self.kind:
            m = material(k)
            if m not in mats:
                mats.append(m)
                me.materials.append(m)
        col = me.color_attributes.new("dark", "FLOAT_COLOR", "POINT")
        for j, d in enumerate(self.dark):
            col.data[j].color = (d, d, d, 1)
        i = 0
        for p, us, k in zip(me.polygons, self.uv, self.kind):
            p.use_smooth, p.material_index = True, mats.index(material(k))
            for q in us:
                uv.data[i].uv = q
                i += 1
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        me.set_sharp_from_angle(angle=math.radians(40))
        if shape:
            o.shape_key_add(name="Basis")
            k = o.shape_key_add(name=shape[0])
            k.value = 0.0
            for j, p in enumerate(shape[1]):
                k.data[j].co = p
        return o
