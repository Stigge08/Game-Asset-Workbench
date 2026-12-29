"""Weapon modelling kit (headless Blender). All sizes in millimetres.

Weapon space is the asset contract's: (forward, up, left) from the `grip` node. In Blender that
is forward = -Y, up = +Z, left = +X, so the glTF export gives +Z forward, +Y up, +X left.

A weapon's model.py builds its parts twice through this kit: `hi=True` for the bake source
(round, bevelled, every small part) and `hi=False` for the runtime mesh.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

MM = 0.001


def P(f, u, l=0.0):
    return Vector((l * MM, -f * MM, u * MM))


def fillet(pts, n):
    """(f, u, radius) corners to a rounded outline; a plain (f, u) corner stays sharp."""
    out, N = [], len(pts)
    for i, p in enumerate(pts):
        r = p[2] if len(p) > 2 else 0
        c = Vector(p[:2])
        if not r:
            out.append(tuple(c))
            continue
        a, b = Vector(pts[i - 1][:2]) - c, Vector(pts[(i + 1) % N][:2]) - c
        ang = a.angle(b)
        t = min(r / math.tan(ang / 2), a.length * 0.49, b.length * 0.49)
        r = t * math.tan(ang / 2)
        a.normalize(), b.normalize()
        o = c + (a + b).normalized() * (r / math.sin(ang / 2))
        s, e = c + a * t - o, c + b * t - o
        sweep = s.angle_signed(e)
        for k in range(n + 1):
            v = s.copy()
            v.rotate(Matrix.Rotation(-sweep * k / n, 2))
            out.append(tuple(o + v))
    return out


def curve(p, n):
    """Smooth path through the points, n steps between each pair."""
    q = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for j in range(n):
            t = j / n
            q.append(tuple(0.5 * (2 * b[x] + (c[x] - a[x]) * t + (2 * a[x] - 5 * b[x] + 4 * c[x] - d[x]) * t * t + (3 * b[x] - a[x] - 3 * c[x] + d[x]) * t ** 3)
                           for x in range(3)))
    return [*q, p[-1]]


class Kit:
    def __init__(self, hi: bool):
        self.hi = hi
        self.parts: list[bpy.types.Object] = []
        self.nodes: dict[str, bpy.types.Object] = {}
        self.turned: dict[str, dict] = {}            # turned parts keep their profile for the UV layout
        self.mats: dict[str, bpy.types.Material] = {}
        self.root = self._link(bpy.data.objects.new("weapon", None))
        self.node("grip", (0, 0, 0))

    def _link(self, o):
        bpy.context.scene.collection.objects.link(o)
        return o

    def seg(self, hi, lo):
        return hi if self.hi else lo

    # ---- nodes and materials
    def node(self, name, pos, fwd=(1, 0, 0), up=(0, 1, 0)):
        f, u = P(*fwd).normalized(), P(*up).normalized()
        u = (u - u.project(f)).normalized()
        m = Matrix((u.cross(f), -f, u)).transposed().to_4x4()
        m.translation = P(*pos)
        e = self._link(bpy.data.objects.new(name, None))
        e.empty_display_size = 0.02
        e.parent, e.matrix_world = self.root, m
        self.nodes[name] = e
        return e

    def material(self, key, colour, rough, metal):
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*colour, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if self.hi:                                 # rounds the tight edges in the shading, for renders and the bake
            bv = nt.nodes.new("ShaderNodeBevel")
            bv.samples, bv.inputs["Radius"].default_value = 6, 0.0005
            nt.links.new(bv.outputs[0], b.inputs["Normal"])
        self.mats[key] = m

    # ---- finishing
    def add(self, name, bm, mat, node=None, ch=0.0, segs=2, smooth=32):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = self._link(bpy.data.objects.new(name, me))
        if mat:
            me.materials.append(self.mats[mat])
        o["node"], o["smooth"] = node or "", smooth
        if ch:
            self.chamfer(o, ch, segs)
        if mat:
            self.parts.append(o)
        return o

    def _apply(self, o, mod):
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)

    def chamfer(self, o, width, segs=2, angle=30):
        m = o.modifiers.new("ch", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = width * MM, segs if self.hi else 2 if width >= 6 else 1, "ANGLE", math.radians(angle)
        m.use_clamp_overlap = True
        self._apply(o, m)

    def cut(self, o, cutters, op="DIFFERENCE"):
        for c in cutters:
            m = o.modifiers.new("cut", "BOOLEAN")
            m.operation, m.solver, m.object = op, "EXACT", c
            self._apply(o, m)
            if c in self.parts:
                self.parts.remove(c)
            bpy.data.objects.remove(c, do_unlink=True)
        return o

    # ---- shapes (mat=None makes a cutter)
    def prism(self, name, outline, half, mat, node=None, ch=0.0, left=0.0, n=6, segs=2, taper=None):
        """Side outline [(f, u[, radius])] extruded to left ± half. taper(f, u) scales the half width."""
        pts = fillet(outline, self.seg(n, max(1, n // 3)))
        bm = bmesh.new()
        rows = [[bm.verts.new(P(f, u, left + s * half * (taper(f, u) if taper else 1))) for f, u in pts] for s in (-1, 1)]
        bm.faces.new(rows[0])
        bm.faces.new(rows[1][::-1])
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((rows[0][i], rows[0][j], rows[1][j], rows[1][i]))
        return self.add(name, bm, mat, node, ch, segs)

    def box(self, name, f0, f1, u0, u1, half, mat, node=None, ch=0.0, left=0.0, r=0.0, segs=2):
        c = (r,) if r else ()
        return self.prism(name, [(f0, u0, *c), (f1, u0, *c), (f1, u1, *c), (f0, u1, *c)], half, mat, node, ch, left, segs=segs)

    def lathe(self, name, prof, mat, up=0.0, left=0.0, node=None, segs=(48, 16), closed=False, ch=0.0, squash=1.0, d=(1, 0, 0), at=0.0, smooth=32):
        """Turned part: prof [(along, radius)] about an axis through (at, up, left) along d.
        Ends at radius 0 or with closed=True join up; other ends get flat caps."""
        S = self.seg(*segs)
        ax = P(*d).normalized()
        side = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
        top = side.cross(ax)
        o0 = P(at, up, left)
        bm = bmesh.new()
        rings = []
        for a, r in prof:
            c = o0 + ax * a * MM
            if r <= 0:
                rings.append([bm.verts.new(c)])
            else:
                rings.append([bm.verts.new(c + (side * math.cos(t) + top * math.sin(t) * squash) * r * MM)
                              for t in (2 * math.pi * (k + 0.5) / S for k in range(S))])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
        for A, B in pairs:
            for k in range(S):
                q = [A[k % len(A)], A[(k + 1) % S % len(A)], B[(k + 1) % S % len(B)], B[k % len(B)]]
                q = list(dict.fromkeys(q))
                if len(q) > 2:
                    bm.faces.new(q)
        if not closed:
            for R in (rings[0], rings[-1]):
                if len(R) > 1:
                    bm.faces.new(R)
        o = self.add(name, bm, mat, node, ch, smooth=smooth)
        if mat:
            R = [r for _, r in prof if r > 0]
            full = [(prof[0][0], 0), *prof, (prof[-1][0], 0)] if not closed else prof
            self.turned[o.name] = dict(prof=full, o=o0, ax=ax, side=side, top=top, squash=squash, closed=closed, rmean=sum(R) / len(R) * MM)
        return o

    def text(self, body, f, u, side, face, size, mat="paint", node=None, bold=0.045):
        """Printed text centred on a side face (bake source only)."""
        if not self.hi:
            return None
        c = bpy.data.curves.new("text", "FONT")
        c.body, c.size, c.align_x, c.align_y = body, size * MM / 0.72, "CENTER", "CENTER"
        c.extrude, c.resolution_u, c.offset = 0.00004, 3, size * MM * bold       # a heavier stroke
        t = self._link(bpy.data.objects.new("text_" + body, c))
        x = Vector((0, side, 0))                     # reads left to right from outside
        z = Vector((side, 0, 0))
        t.matrix_world = Matrix.Translation(P(f, u, side * face)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(t)
        me.transform(t.matrix_world)
        bpy.data.objects.remove(t)
        o = self._link(bpy.data.objects.new("text_" + body, me))
        me.materials.clear()
        me.materials.append(self.mats[mat])
        o["node"], o["smooth"] = node or "", 30
        self.parts.append(o)
        return o

    def top_text(self, body, f, l, u, size, mat="paint", bold=0.045):
        """Printed text centred on a level face at height u, read with forward up (bake source only)."""
        o = self.text(body, 0, 0, 1, 0, size, mat, bold=bold)
        if o:                                            # text() makes it for the left side: reads towards the back, up is up
            for v in o.data.vertices:
                along, high, out = v.co.y, v.co.z, v.co.x
                v.co = Vector((l * MM + along * -1, -(f * MM) - high, u * MM + out))
            o.data.update()
        return o

    def pin(self, name, f, u, side, r, face, proud, mat="steel", node=None, slot=False):
        """Pin or screw head on the side face at |left| = face (side +1 left, -1 right)."""
        e = min(0.5, proud * 0.4)
        o = self.lathe(name, [(-2, r), (proud - e, r), (proud, r - e)], mat, u, side * face, node, (24, 12), d=(0, 0, side), at=f)
        if slot and self.hi:
            self.cut(o, [self.box("c", f - r * 0.16, f + r * 0.16, u - r * 2, u + r * 2, 0.6, None, left=side * (face + proud))])
        return o

    def sweep(self, name, path, section, mat, node=None, ch=0.0, closed=False, smooth=32, up=None):
        """Section [(a, b)] carried along a (f, u, l) path; a runs along the path's side, b along its up."""
        pts = [P(*p) for p in path]
        bm, rings, N = bmesh.new(), [], len(pts)
        ref = P(*(up or (0, 1, 0)))
        for i, p in enumerate(pts):
            t = (pts[(i + 1) % N] - pts[i - 1]) if closed else (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)])
            t.normalize()
            s = t.cross(ref).normalized()
            b = s.cross(t)
            rings.append([bm.verts.new(p + s * x * MM + b * y * MM) for x, y in (section(i / (N - 1)) if callable(section) else section)])
        M = len(rings[0])
        for A, B in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
            for k in range(M):
                bm.faces.new((A[k], A[(k + 1) % M], B[(k + 1) % M], B[k]))
        if not closed:
            bm.faces.new(rings[0])
            bm.faces.new(rings[-1])
        return self.add(name, bm, mat, node, ch, smooth=smooth)

    def loft(self, name, levels, mat, angle=18, node=None, segs=(40, 20), square=0.62, smooth=55):
        """Handle: rounded-rectangle rings [(height along the axis, back, front, half width)], the axis raked forward by angle."""
        s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        bm, rings, S = bmesh.new(), [], self.seg(*segs)
        for h, back, front, half in levels:
            ring = []
            for i in range(S):
                a = 2 * math.pi * (i + 0.5) / S
                x, y = (math.copysign(abs(t) ** square, t) for t in (math.cos(a), math.sin(a)))
                d = (front + back) / 2 + (front - back) / 2 * x
                ring.append(bm.verts.new(P(h * s + d * c, h * c - d * s, half * y)))
            rings.append(ring)
        for A, B in zip(rings, rings[1:]):
            for i in range(S):
                bm.faces.new((A[i], A[(i + 1) % S], B[(i + 1) % S], B[i]))
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
        o = self.add(name, bm, mat, node, smooth=smooth)
        if self.hi:
            m = o.modifiers.new("ss", "SUBSURF")
            m.levels = 2
            self._apply(o, m)
        return o

    def ring(self, r, n=(12, 6)):
        S = self.seg(*n)
        return [(r * math.cos(2 * math.pi * k / S), r * math.sin(2 * math.pi * k / S)) for k in range(S)]

    # ---- output
    def finish(self):
        """Shade every part and parent it to its node."""
        for o in self.parts:
            for p in o.data.polygons:
                p.use_smooth = True
            o.data.set_sharp_from_angle(angle=math.radians(o["smooth"]))
            m = o.modifiers.new("wn", "WEIGHTED_NORMAL")                    # flat faces stay flat beside their chamfers
            m.keep_sharp, m.weight = True, 60
            self._apply(o, m)
            mw = o.matrix_world.copy()
            o.parent = self.nodes.get(o["node"]) or self.root
            o.matrix_world = mw

    def triangles(self):
        return sum(len(p.vertices) - 2 for o in self.parts for p in o.data.polygons)

    def bounds(self):
        v = [o.matrix_world @ x.co for o in self.parts for x in o.data.vertices]
        ax = {"fwd_m": [-p.y for p in v], "up_m": [p.z for p in v], "left_m": [p.x for p in v]}
        return {k: [round(min(a), 3), round(max(a), 3)] for k, a in ax.items()}

    def report(self):
        """Open or tangled edges per part: a clean part has none."""
        bad = {}
        for o in self.parts:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            n = sum(1 for e in bm.edges if len(e.link_faces) != 2)
            bm.free()
            if n:
                bad[o.name] = n
        return bad
