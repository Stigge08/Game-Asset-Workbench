"""Shared tools for burnt-out variants: strip, cut, bend and thin the finished parts of an intact build.

A vehicle's own wreck.py subclasses Wreck: `move` is its displacement field, `run` removes, tears and adds parts and
ends with finish(). BODYWORK matches the bones whose parts bend, SHELLS the parts that are cut fine enough to bend smoothly.
"""
import math
import random
import re

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import vehicle_lib as VL


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Wreck:
    BODYWORK = SHELLS = re.compile("$^")
    WIRE = ()                                                                          # name starts of parts too thin to simplify

    def __init__(self, v, spec):
        self.v, self.spec, self.w = v, spec, spec["wreck"]
        self.rnd = random.Random(self.w["seed"])
        self.off = Vector((self.w["seed"] * 13.7, 5.1, 9.3))

    def move(self, p, bone):
        """Where a point (fwd, up, left) of a part on this bone ends up."""
        return p

    @staticmethod
    def near(f, u, a, b):
        """Distance from (f, u) to the segment a b."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = min(1, max(0, ((f - a[0]) * dx + (u - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
        return math.hypot(f - a[0] - t * dx, u - a[1] - t * dy)

    # ------------------------------------------------------------ mesh work
    def refine(self, o, step):
        """Cut a part along a lattice so that its flat faces can bend."""
        me = o.data
        for n in ("custom_normal",):
            if n in me.attributes:
                me.attributes.remove(me.attributes[n])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        if step:
            for ax in range(3):
                lo, hi = min(p.co[ax] for p in bm.verts), max(p.co[ax] for p in bm.verts)
                n = int((hi - lo) / step)
                for i in range(1, n + 1):
                    no = Vector((0, 0, 0))
                    no[ax] = 1
                    co = Vector((0, 0, 0))
                    co[ax] = lo + (hi - lo) * i / (n + 1)
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=0.004)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY", ngon_method="BEAUTY")
        bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges[:])
        bm.to_mesh(me)
        bm.free()

    def largest(self, o):
        """Drop the scraps a cut has left hanging in the air."""
        bm = bmesh.new()
        bm.from_mesh(o.data)
        left, groups = set(bm.verts), []
        while left:
            todo, g = [left.pop()], []
            while todo:
                q = todo.pop()
                g.append(q)
                for e in q.link_edges:
                    n = e.other_vert(q)
                    if n in left:
                        left.remove(n)
                        todo.append(n)
            groups.append(g)
        groups.sort(key=len)
        bmesh.ops.delete(bm, geom=[q for g in groups[:-1] for q in g], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()

    def jag(self, pts, amp, step=0.07):
        """Torn outline: teeth along every side of a polygon."""
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            a, b = Vector(a), Vector(b)
            n = max(1, round((b - a).length / step))
            nrm = Vector((-(b - a).y, (b - a).x)).normalized()
            for i in range(n):
                k = 0 if i == 0 else (1 if i % 2 else -1) * self.rnd.uniform(0.25, 1.0) * amp
                out.append(tuple(a + (b - a) * (i + (self.rnd.uniform(-.25, .25) if i else 0)) / n + nrm * k))
        return out

    def cut(self, names, solid):
        for o in self.v.parts:
            if o.name in names:
                self.v.boolean(o, solid, keep=True)
        bpy.data.objects.remove(solid)

    def strip(self, patterns):
        """Remove the parts whose whole name matches one of the patterns."""
        gone = re.compile("|".join(f"(?:{g})$" for g in patterns))
        keep = []
        for o in self.v.parts:
            if gone.match(o.name):
                bpy.data.objects.remove(o)
            else:
                keep.append(o)
        self.v.parts[:] = keep

    def flap(self, name, root, side, run, L, Wd, turn, skin, out, bone="body"):
        """Strip of torn skin held by one edge: rooted at the skin point nearest root, side runs along that edge, run is the way
        the strip leaves it, and it curls by turn degrees towards out."""
        bm = bmesh.new()
        sd, d = VL.W(*side).normalized(), VL.W(*run).normalized()
        up = d.cross(sd).normalized()
        if up.dot(VL.W(*out)) < 0:
            up = -up
        edge = min(skin, key=lambda q: (q - Vector(root)).length)                    # rooted on the torn edge itself
        p, rows, n = VL.W(*edge) - d * 0.05, [], 6
        for j in range(n + 1):
            a = math.radians(turn) * (j / n) ** 1.3
            w2 = Wd / 2 * (1 - 0.62 * (j / n)) * (1 + self.rnd.uniform(-.22, .22) * (j > 0))
            off = sd * self.rnd.uniform(-.02, .02) * j / n
            nrm = (up * math.cos(a) - d * math.sin(a)) * 0.0035
            rows.append([bm.verts.new(p + off + sd * w2 * e + nrm * g) for e in (-1, 1) for g in (1, -1)])
            p = p + (d * math.cos(a) + up * math.sin(a)) * L / n
        for a, b in zip(rows, rows[1:]):
            for q, r in ((0, 2), (2, 3), (3, 1), (1, 0)):
                bm.faces.new((a[q], a[r], b[r], b[q]))
        bm.faces.new([rows[0][i] for i in (0, 1, 3, 2)])
        bm.faces.new([rows[-1][i] for i in (0, 2, 3, 1)])
        return self.v._add(name, bm, bone, "paint")

    def petals(self, hole, skin, reach=.42, name="flap"):
        """Torn skin bent out of a hole: every strip grows from a piece of its edge, runs to a point and curls its own way.
        hole: its outline as (fwd, up). skin(f, u, d): the place on the bodywork, d metres outside it."""
        rnd, n, i, k = self.rnd, len(hole), 0, 0
        mid = Vector((sum(p[0] for p in hole) / n, sum(p[1] for p in hole) / n, 0))
        while i < n - 1:
            step = 1 if rnd.random() < .45 else 2
            a, b = Vector((*hole[i], 0)), Vector((*hole[min(i + step, n - 1)], 0))
            i += step + (1 if rnd.random() < .30 else 0)
            wide = (b - a).length
            if wide < .05:
                continue
            c = (a + b) / 2
            inward, along = (mid - c).normalized(), (b - a).normalized()
            turn, long, skew = math.radians(rnd.uniform(55, 150)), min(reach, wide * rnd.uniform(.9, 1.9)), rnd.uniform(-.35, .35)
            rows, p, h, m = [], c - inward * .012, .003, 5
            for j in range(m + 1):
                t = j / m
                side = along * (wide / 2 * (1 - t ** 1.25) * (1 + rnd.uniform(-.18, .18) * (0 < j < m)) + .004)
                q = p + along * skew * long * t * t
                twist = rnd.uniform(-.018, .018) * t
                rows.append([(q - side, h - twist), (q + side, h + twist)])
                ang = turn * min(1, .25 + t)
                p = p + inward * math.cos(ang) * long / m
                h += math.sin(ang) * long / m
            verts = [skin(x.x + e * inward.x * .003, x.y + e * inward.y * .003, d - e * .003) for r in rows for x, d in r for e in (-1, 1)]
            faces = []
            for j in range(m):
                o, u = 4 * j, 4 * j + 4
                faces += [[o, o + 2, u + 2, u], [o + 1, u + 1, u + 3, o + 3], [o, u, u + 1, o + 1], [o + 2, o + 3, u + 3, u + 2]]
            faces += [[0, 1, 3, 2], [4 * m, 4 * m + 2, 4 * m + 3, 4 * m + 1]]
            self.v.solid(f"{name}_{k}", verts, faces, "body", "paint")
            k += 1

    # ------------------------------------------------------------ helpers
    def named(self, name):
        return next(o for o in self.v.parts if o.name == name)

    def pick(self, pattern):
        return [o for o in self.v.parts if re.match(pattern, o.name)]

    @staticmethod
    def shift(parts, M, at=(0, 0, 0)):
        """Move finished parts by a Blender matrix about a point (fwd, up, left)."""
        at = VL.W(*at)
        for o in parts:
            o.data.transform(Matrix.Translation(at) @ M @ Matrix.Translation(-at))

    def split(self, bone, parts):
        """Give parts a bone of their own in the middle of the first one, so that they can come loose."""
        pts = [(-p.co.y, p.co.z, p.co.x) for p in parts[0].data.vertices]
        self.v.bone(bone, tuple(float(min(c) + max(c)) / 2 for c in zip(*pts)))
        for o in parts:
            for g in o.vertex_groups:
                g.name = bone

    def finish(self):
        self.bend(self.v.parts)
        self.number()

    def bend(self, parts):
        """Bend, thin and shade parts."""
        v = self.v
        w = self.w
        ajar = w.get("ajar", {})
        for o in parts:
            bone, self.part = o.vertex_groups[0].name, o.name
            size = max(o.dimensions)
            if not self.BODYWORK.match(bone):
                if bone.startswith("wheel_") or bone == "spare_wheel":
                    self.refine(o, 0)
                self.thin(o)
                self.shade(o)
                continue
            self.refine(o, w["step"] if self.SHELLS.match(o.name) else 0.26 if size > 0.4 else 0)
            for p in o.data.vertices:
                m = self.move((-p.co.y, p.co.z, p.co.x), bone)
                p.co = VL.W(*m)
            self.thin(o)
            if bone in ajar:
                h = VL.W(*v.bones[bone]["pos"])
                o.data.transform(Matrix.Translation(h) @ Matrix.Rotation(math.radians(ajar[bone]), 4, "Z") @ Matrix.Translation(-h))
            self.shade(o)

    def number(self):
        """Parts were removed and added: colour them and number them again."""
        for i, o in enumerate(self.v.parts):
            self.colour(o)
            at = o.data.attributes.get("part") or o.data.attributes.new("part", "INT", "FACE")
            at.data.foreach_set("value", [i] * len(o.data.polygons))

    def thin(self, o):
        """Bent metal needs far fewer triangles than clean metal: drop the ones that carry least shape."""
        n = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if n < 60 or o.name.startswith(self.WIRE):
            return
        m = o.modifiers.new("thin", "DECIMATE")
        m.ratio = self.w["keep"]["shell" if self.SHELLS.match(o.name) else "wheel" if o.name.startswith(("wheel_", "spare")) else "part"]
        self.v._focus(o)
        bpy.ops.object.modifier_apply(modifier=m.name)
        self.v._park(o)

    def shade(self, o):
        for q in list(o.vertex_groups):                                                # booleans and cuts leave new vertices without a bone
            q.add(range(len(o.data.vertices)), 1.0, "REPLACE")
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(33))

    def colour(self, o):
        """Shape-stage colours: bare grey, rust, soot. The texture stage replaces them."""
        me = o.data
        at = me.color_attributes["Color"]
        key = self.v.meta[o.name][1]
        steel = key in ("steel", "shaft", "spring", "chrome")
        for lp in me.loops:
            c = me.vertices[lp.vertex_index].co
            q = Vector((c.x, c.y, c.z))
            n = noise.fractal(q * 2.6 + self.off, 1.0, 2.0, 4)
            m = noise.fractal(q * 1.3 - self.off, 1.0, 2.0, 3)
            ash, rust, soot = Vector((0.30, 0.285, 0.27)), Vector((0.20, 0.095, 0.045)), Vector((0.022, 0.020, 0.019))
            x = ash.lerp(rust, smooth((n + 0.28) / 0.5))
            x = x.lerp(soot, smooth((m + 0.20 + 0.30 * (c.z - 1.0)) / 0.45) * 0.94)
            if key in ("dark", "interior", "rubber"):
                x = x.lerp(soot, 0.45)
            if steel:
                x = x.lerp(rust, 0.45)
            at.data[lp.index].color = (*x, 1)


def manifest(base, spec, co, bone_of, heads):
    """Replace the driving record with what a wreck needs: how it settles, what comes loose, where fire sits. glTF axes."""
    import numpy as np
    import wreck_settle as WS
    w, bone_of = spec["wreck"], np.array(bone_of)
    fwd = np.stack([-co[:, 1], co[:, 2], co[:, 0]], 1)

    def pose(points):
        drop, p, r = WS.settle(points, w["com"], w.get("settleSteps", 400))
        a, b = p / 2, r / 2                                                             # turn about X (nose down), after a turn about Z (lean right)
        q = [math.sin(a) * math.cos(b), -math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(a) * math.cos(b)]
        return {"position": [0, round(-drop, 4), 0], "quaternion": [round(x, 5) for x in q], "noseDownDeg": round(math.degrees(p), 2), "leanRightDeg": round(math.degrees(r), 2)}

    loose = []
    for b, kg in w["loose"].items():
        h, turn = heads[b], math.radians({**w.get("heading", {}), **w.get("ajar", {})}.get(b, 0))
        p = co[bone_of == b] - np.array(h)
        c, s = math.cos(-turn), math.sin(-turn)                                          # measured square to the part, then turned back with it
        p = np.stack([c * p[:, 0] - s * p[:, 1], s * p[:, 0] + c * p[:, 1], p[:, 2]], 1)
        lo, hi = p.min(0), p.max(0)
        m, c, s = (lo + hi) / 2, math.cos(turn), math.sin(turn)
        m = (c * m[0] - s * m[1], s * m[0] + c * m[1], m[2])
        d = hi - lo
        loose.append({"bone": b, "massKg": kg, "box": {"centre": [round(float(x), 4) for x in (m[0], m[2], -m[1])], "size": [round(float(x), 4) for x in (d[0], d[2], d[1])],
                                                      "yawDeg": round(math.degrees(turn), 1)}})
    carried = [c for cs in w.get("carries", {}).values() for c in cs]                    # a turret takes its gun along
    gone, hang = np.isin(bone_of, list(w["loose"]) + carried), np.isin(bone_of, w.get("hang", []))              # hanging parts rest on the ground but carry nothing
    full = base["vehicle"]
    base["nodes"] = []
    base["provenance"]["sources"] = [f"Authored in this repo by script (art/vehicles/{w['of'].split('.')[1]}/scripts, wreck pass)"]
    base["vehicle"] = {k: full[k] for k in ("body", "wheelbase", "track", "bounds", "collision") if k in full}
    base["wreck"] = {"of": w["of"], "settle": {"whole": pose(fwd[~hang]), "partsGone": pose(fwd[~gone & ~hang])}, "loose": loose,
                     "effects": [{"name": n, "at": VL.gltf(p)} for n, p in w["effects"].items()]}
