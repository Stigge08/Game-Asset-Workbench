"""Shared helpers for vehicle builds (run inside headless Blender).

Vehicle space: (fwd, up, left) in metres from the ground at the wheelbase centre. In Blender that is
forward = -Y, up = +Z, left = +X, so the glTF export gives +Z forward, +Y up, +X left.

Every part is a mesh skinned 100 % to one bone, and all parts are joined into one skinned mesh: a
vehicle draws in one call per material however many parts move. Bones carry the asset-root axes
(contract section 4) unless a bone is given an axis (springs: local +Y runs along the coil).

Nothing here names an asset. What makes a vehicle different is in its vehicle.json and its own scripts/ folder.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

REPO = Path(__file__).resolve().parents[4]


def W(f, u, l=0.0) -> Vector:
    return Vector((l, -f, u))


def gltf(p) -> list[float]:
    """Vehicle-space (fwd, up, left) to glTF [x, y, z] = [left, up, fwd]."""
    return [round(p[2], 4), round(p[1], 4), round(p[0], 4)]


def load_spec(asset_dir: Path) -> dict:
    """vehicle.json, on top of the one it names in `extends` (a variant states only what differs)."""
    spec = json.loads((asset_dir / "vehicle.json").read_text())
    base = spec.pop("extends", None)
    return {**load_spec((asset_dir / base).resolve().parent), **spec} if base else {"modelDir": str(asset_dir / "scripts"), **spec}


def own(spec: dict, module: str):
    """Import a module from the vehicle's own scripts folder (its shape, painter and part lists)."""
    import importlib
    if spec["modelDir"] not in sys.path:
        sys.path.append(spec["modelDir"])
    return importlib.import_module(module)


class Vehicle:
    def __init__(self, spec: dict, asset_dir: Path):
        self.spec, self.name, self.dir = spec, spec["name"], asset_dir
        self.renders, self.source, self.export = (asset_dir / d for d in ("renders", "source", "export"))
        for d in (self.renders, self.source, self.export):
            d.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.bones: dict[str, dict] = {}
        self.parts: list[bpy.types.Object] = []
        self.mats = {"body": self._material("body"), "glass": self._material("glass"), "glass_in": self._material("glass_in")}
        self.mesh = self.arm = None
        self.zone = "ext"             # "int" while building the cab, "engine" under the bonnet: picks the texture sheet
        self.meta: dict[str, tuple[str, str]] = {}

    # ------------------------------------------------------------ materials
    def _material(self, key):
        m = bpy.data.materials.new(f"M_{self.name}_{key}")
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        if key.startswith("glass"):       # one-sided: dark from outside, clear for the people inside
            b.inputs["Base Color"].default_value = (0.016, 0.024, 0.030, 1)
            b.inputs["Roughness"].default_value = 0.08
            b.inputs["Alpha"].default_value = 0.95 if key == "glass" else 0.16
            m.use_backface_culling = True
            m.surface_render_method = "BLENDED"
        else:                      # blockout: one opaque material, part colours in the vertices
            c = nt.nodes.new("ShaderNodeVertexColor")
            c.layer_name = "Color"
            nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
            b.inputs["Roughness"].default_value = 0.62
        return m

    # ------------------------------------------------------------ bones
    def bone(self, name, pos, parent="body", axis=None):
        assert name not in self.bones, name
        self.bones[name] = {"pos": tuple(pos), "parent": parent, "axis": axis}
        return name

    # ------------------------------------------------------------ part assembly
    def _park(self, o):
        """Take a finished part out of the scene until assembly: every operator updates all objects in it."""
        for c in list(o.users_collection):
            c.objects.unlink(o)

    def _focus(self, o):
        if not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o

    def _add(self, name, bm, bone, colour, bevel=0.0, smooth=35, segments=2, recalc=True):
        assert bone in self.bones, f"{name}: unknown bone {bone}"
        me = bpy.data.meshes.new(name)
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        self.meta[o.name] = (self.zone, colour)
        bpy.context.scene.collection.objects.link(o)
        glass = colour in ("glass", "blur")
        if colour == "blur" and colour not in self.mats:                                 # spinning rotors: see-through from both sides
            m = self.mats[colour] = self._material("glass_blur")
            m.name, m.use_backface_culling = f"M_{self.name}_blur", False
            m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
        me.materials.append(self.mats[colour if colour in ("glass", "blur") else "body"])
        small = bevel and bevel < 0.009                         # one flat facet, shaded as a rounded edge
        if small:
            segments, smooth = 1, max(smooth, 50)
        if bevel:
            mod = o.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments, mod.limit_method = bevel, segments, "ANGLE"
            mod.angle_limit = math.radians(35)
            mod.use_clamp_overlap = True
            self._focus(o)
            bpy.ops.object.modifier_apply(modifier=mod.name)
        me = o.data
        c = (0, 0, 0) if glass else self.spec["colours"][colour]
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        attr.data.foreach_set("color", [*c, 1.0] * len(me.loops))
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(smooth))
        o.vertex_groups.new(name=bone).add(range(len(me.vertices)), 1.0, "REPLACE")
        part = me.attributes.new("part", "INT", "FACE")          # lets the checks name what they hit
        part.data.foreach_set("value", [len(self.parts)] * len(me.polygons))
        if self.parts:
            self._park(self.parts[-1])
        self.parts.append(o)
        return self.weighted(o) if small else o

    # ------------------------------------------------------------ shapes
    def box(self, name, c, size, bone="body", colour="paint", bevel=0.006, rot=(0, 0, 0), top=(1, 1)):
        """size (length fwd, height up, width left); rot degrees (roll about fwd, pitch about left, yaw
        about up); top scales the upper face (length, width)."""
        L, H, Wd = size
        bm = bmesh.new()
        v = [bm.verts.new((x * Wd * (top[1] if z > 0 else 1), y * L * (top[0] if z > 0 else 1), z * H))
             for z in (-.5, .5) for y in (-.5, .5) for x in (-.5, .5)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([v[i] for i in q])
        r = [math.radians(a) for a in rot]
        R = Matrix.Rotation(r[2], 4, "Z") @ Matrix.Rotation(r[1], 4, "X") @ Matrix.Rotation(-r[0], 4, "Y")
        bmesh.ops.transform(bm, matrix=Matrix.Translation(W(*c)) @ R, verts=bm.verts)
        return self._add(name, bm, bone, colour, bevel)

    def solid(self, name, verts, faces, bone="body", colour="dark", smooth=30):
        """Part from points (vehicle space) and faces."""
        bm = bmesh.new()
        vs = [bm.verts.new(W(*p)) for p in verts]
        for f in faces:
            bm.faces.new([vs[i] for i in f])
        return self._add(name, bm, bone, colour, 0, smooth)

    def cyl(self, name, a, b, r, bone="body", colour="dark", segs=16, r2=None, bevel=0.0, smooth=50):
        A, B = W(*a), W(*b)
        d = B - A
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation((A + B) / 2) @ rot, verts=bm.verts)
        return self._add(name, bm, bone, colour, bevel, smooth)

    def pipe(self, name, pts, r, bone="body", colour="dark", segs=10, closed=False):
        """Round bar through points, with mitred joints."""
        P = [W(*p) for p in pts]
        n = len(P)
        bm = bmesh.new()
        rings = []
        up = None
        for i, p in enumerate(P):
            prev = P[i - 1] if (i > 0 or closed) else None
            nxt = P[(i + 1) % n] if (i < n - 1 or closed) else None
            d0 = (p - prev).normalized() if prev is not None else None
            d1 = (nxt - p).normalized() if nxt is not None else None
            t = (d0 + d1).normalized() if d0 is not None and d1 is not None else (d0 if d1 is None else d1)
            if up is None:
                up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            x = up.cross(t).normalized()
            y = t.cross(x).normalized()
            up = y
            stretch = 1 / max(0.5, math.sqrt((1 + d0.dot(d1)) / 2)) if d0 is not None and d1 is not None else 1.0
            bend = (d1 - d0) if d0 is not None and d1 is not None else None
            ring = []
            for k in range(segs):
                a = 2 * math.pi * k / segs
                o = x * math.cos(a) * r + y * math.sin(a) * r
                if bend is not None and bend.length > 1e-4:
                    b = bend.normalized()
                    o += b * o.dot(b) * (stretch - 1)
                ring.append(bm.verts.new(p + o))
            rings.append(ring)
        for i in range(n if closed else n - 1):
            a, b = rings[i], rings[(i + 1) % n]
            for k in range(segs):
                bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
        if not closed:
            bm.faces.new(rings[0])
            bm.faces.new(rings[-1])
        return self._add(name, bm, bone, colour, 0, 60)

    def ring(self, name, c, R, r, axis, bone, colour, segs=20, tube=8):
        """Torus about an axis ('fwd', 'up' or 'left')."""
        pts = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            s, q = R * math.sin(a), R * math.cos(a)
            d = {"fwd": (0, s, q), "up": (s, 0, q), "left": (s, q, 0)}[axis]
            pts.append(tuple(c[i] + d[i] for i in range(3)))
        return self.pipe(name, pts, r, bone, colour, tube, closed=True)

    def lathe(self, name, c, profile, bone, colour, segs=32, sign=1, smooth=40, closed=False):
        """Revolve (radius, offset along left x sign) about the left axis through c."""
        bm = bmesh.new()
        rows = []
        for r, x in profile:
            rows.append([bm.verts.new(W(c[0] + r * math.sin(2 * math.pi * k / segs), c[1] + r * math.cos(2 * math.pi * k / segs),
                                        c[2] + sign * x)) for k in range(segs)] if r > 1e-6 else [bm.verts.new(W(c[0], c[1], c[2] + sign * x))])
        pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else [])
        for a, b in pairs:
            for k in range(segs):
                q = (k + 1) % segs
                if len(a) == 1:
                    bm.faces.new((a[0], b[k], b[q]))
                elif len(b) == 1:
                    bm.faces.new((a[k], a[q], b[0]))
                else:
                    bm.faces.new((a[k], a[q], b[q], b[k]))
        return self._add(name, bm, bone, colour, 0, smooth)

    def sheet(self, name, outer, to3d, inward, thick, bone="body", colour="paint", holes=(), cuts=(), bevel=0.004, clear_inside=True):
        """Flat outline (2D loops, with holes) mapped to 3D and thickened along `inward`.
        to3d(a, b) returns vehicle space; cuts are b values where the surface may bend."""
        loops = [list(outer)] + [list(h) for h in holes]
        flat = [p for lp in loops for p in lp]
        bm = bmesh.new()
        vs = [bm.verts.new((a, b, 0)) for a, b in flat]
        for t in tessellate_polygon([[Vector((a, b, 0)) for a, b in lp] for lp in loops]):
            try:
                bm.faces.new([vs[i] for i in t])
            except ValueError:
                pass
        for b in cuts:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, b, 0), plane_no=(0, 1, 0))
        bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts[:], edges=[
            e for e in bm.edges if not any(abs(e.verts[0].co.y - c) < 1e-6 and abs(e.verts[1].co.y - c) < 1e-6 for c in cuts)
            and len(e.link_faces) == 2])
        inv = W(*inward).normalized() * thick
        front = list(bm.faces)
        boundary = [e for e in bm.edges if len(e.link_faces) == 1]
        back = {}
        for v in list(bm.verts):
            p = W(*to3d(v.co.x, v.co.y))
            v.co = p
            back[v] = bm.verts.new(p + inv)
        for f in front:
            bm.faces.new([back[v] for v in reversed(f.verts)])
        for e in boundary:
            a, b = e.verts
            bm.faces.new((a, b, back[b], back[a]))
        bm.normal_update()
        if sum(f.normal.dot(inv) * f.calc_area() for f in front) > 0:                      # to3d mirrors the outline: turn the faces the right way out
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        o = self._add(name, bm, bone, colour, bevel)
        if colour == "glass":
            o.data.materials.append(self.mats["glass_in"])
            for p in o.data.polygons:
                p.material_index = 1 if clear_inside and p.normal.dot(inv) > 0 else 0
        return o

    # ------------------------------------------------------------ assembly and output
    def assemble(self):
        ad = bpy.data.armatures.new(f"{self.name}_rig")
        self.arm = bpy.data.objects.new(f"{self.name}_rig", ad)
        bpy.context.scene.collection.objects.link(self.arm)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode="EDIT")
        for n, b in self.bones.items():
            e = ad.edit_bones.new(n)
            e.head = W(*b["pos"])
            d = W(*b["axis"]).normalized() if b["axis"] else Vector((0, 0, 1))
            e.tail = e.head + d * 0.1
            e.align_roll(Vector((0, -1, 0)))
            e.use_deform = True
            if b["parent"]:
                e.parent = ad.edit_bones[b["parent"]]
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in self.parts:
            self._park(o)
            bpy.context.scene.collection.objects.link(o)
        names = [o.name for o in self.parts]
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = next(o for o in self.parts if o.data.materials[0] == self.mats["body"])      # the body is material 0, whatever was built first
        bpy.ops.object.join()
        self.mesh = bpy.context.view_layer.objects.active
        self.mesh.name = self.mesh.data.name = self.name
        self.mesh.data["parts"] = self.mesh["parts"] = names
        self.mesh.data["zones"], self.mesh.data["keys"] = [self.meta[n][0] for n in names], [self.meta[n][1] for n in names]
        self.mesh.parent = self.arm
        self.mesh.modifiers.new("rig", "ARMATURE").object = self.arm

    def triangles(self):
        return sum(len(p.vertices) - 2 for p in self.mesh.data.polygons)

    def bounds(self):
        co = [v.co for v in self.mesh.data.vertices]
        return {"fwd": [round(min(-c.y for c in co), 3), round(max(-c.y for c in co), 3)],
                "up": [round(min(c.z for c in co), 3), round(max(c.z for c in co), 3)],
                "left": [round(min(c.x for c in co), 3), round(max(c.x for c in co), 3)]}

    def save(self):
        bpy.ops.wm.save_as_mainfile(filepath=str(self.source / f"{self.name}.blend"))

    def export_glb(self, out_name, tex=2048):
        raw = self.source / f"{self.name}_raw.glb"
        bpy.ops.object.select_all(action="DESELECT")
        self.arm.select_set(True)
        self.mesh.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(raw), export_format="GLB", use_selection=True, export_yup=True,
                                  export_animations=False, export_def_bones=False, export_influence_nb=4,
                                  export_cameras=False, export_lights=False)
        out = self.export / out_name
        subprocess.run(["node", str(REPO / "node_modules/tsx/dist/cli.mjs"), "scripts/optimize.ts", str(raw), str(out), "--tex", str(tex)],
                       cwd=REPO, check=True)
        return out

    def render_views(self, tag, views, size=(1600, 1000), hood=True, pose=None):
        """views: name -> (kind, target, direction, distance or ortho width[, turns]). pose(turns) sets the rig before each view.
        Kind "eye" looks from a point at a point: ("eye", from, to, view angle in degrees[, turns])."""
        sc = bpy.context.scene
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = 24                                                 # plenty for review views, and much faster than the default
        sc.render.resolution_x, sc.render.resolution_y = size
        sc.view_settings.view_transform = "AgX"
        w = bpy.data.worlds.new("w")
        sc.world = w
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.64, 0.66, 1)
        w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.angle = 4.2, 0.05
        sun.rotation_euler = (math.radians(46), 0, math.radians(-38))
        sc.collection.objects.link(sun)
        fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
        fill.data.energy, fill.data.angle, fill.data.use_shadow = 1.5, 0.5, False
        fill.rotation_euler = (math.radians(62), 0, math.radians(140))
        sc.collection.objects.link(fill)
        gm = bpy.data.meshes.new("ground")
        gm.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
        g = bpy.data.objects.new("ground", gm)
        mat = bpy.data.materials.new("ground")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
        gm.materials.append(mat)
        sc.collection.objects.link(g)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        for n, (kind, tgt, d, dist, *turns) in views.items():
            if pose:
                pose(turns[0] if turns else {})
            z = (W(*tgt) - W(*d) if kind == "eye" else W(*d)).normalized()
            hint = Vector((0, 0, 1)) if abs(z.z) < 0.95 else Vector((1, 0, 0))
            x = hint.cross(z).normalized()
            cam.matrix_world = Matrix((x, z.cross(x), z)).transposed().to_4x4()
            g.hide_render = z.z < -0.05
            rig = next(o for o in bpy.data.objects if o.type == "ARMATURE") if hood else None
            if rig and "hood" in rig.pose.bones:                                                                    # opened for the engine view
                pb = rig.pose.bones["hood"]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler[0] = math.radians(-55 if kind == "hood" else 0)
            if kind == "eye":
                cam.data.type, cam.data.angle, cam.data.clip_start = "PERSP", math.radians(dist), 0.02
                cam.location = W(*tgt)
            elif kind == "ortho":
                cam.data.type, cam.data.ortho_scale = "ORTHO", dist
                cam.location = W(*tgt) + z * 20
            else:
                cam.data.type, cam.data.lens, cam.data.clip_start = "PERSP", 20 if kind == "wide" else 50, 0.02
                cam.location = W(*tgt) + z * dist
            sc.render.filepath = str(self.renders / f"{tag}_{n}.png")
            bpy.ops.render.render(write_still=True)

    # ------------------------------------------------------------ solid bodywork: hulls, booleans, rounded edges
    def _temp(self, bm):
        me = bpy.data.meshes.new("tmp")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("tmp", me)
        bpy.context.scene.collection.objects.link(o)
        return o

    def hull(self, pts, mirror=False):
        """Convex solid through points (temporary object, not yet a part)."""
        bm = bmesh.new()
        for p in pts:
            for q in ([p, (p[0], p[1], -p[2])] if mirror else [p]):
                bm.verts.new(W(*q))
        res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        junk = {g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)}
        bmesh.ops.delete(bm, geom=list(junk), context="VERTS")
        bmesh.ops.dissolve_limit(bm, angle_limit=0.002, verts=bm.verts[:], edges=bm.edges[:])
        return self._temp(bm)

    def prism(self, poly, near, far):
        """Solid between two mappings of one 2D outline: near(a, b) and far(a, b) return vehicle space."""
        bm = bmesh.new()
        a, b = ([bm.verts.new(W(*fn(*p))) for p in poly] for fn in (near, far))
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], b[i], b[j], a[j]))
        return self._temp(bm)

    def loft(self, rings):
        """Solid through closed rings of equal length (vehicle space), capped at both ends."""
        bm = bmesh.new()
        rows = [[bm.verts.new(W(*p)) for p in ring] for ring in rings]
        n = len(rows[0])
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(rows[0])
        bm.faces.new(list(reversed(rows[-1])))
        return self._temp(bm)

    def drum(self, c, r, u0, u1, segs=48):
        """Upright cylinder solid."""
        return self.prism([(r * math.sin(2 * math.pi * i / segs), r * math.cos(2 * math.pi * i / segs)) for i in range(segs)],
                          lambda a, b: (c[0] + a, u0, c[1] + b), lambda a, b: (c[0] + a, u1, c[1] + b))

    def copy(self, o):
        n = o.copy()
        n.data = o.data.copy()
        bpy.context.scene.collection.objects.link(n)
        return n

    def boolean(self, o, others, op="DIFFERENCE", keep=False):
        for c in others if isinstance(others, (list, tuple)) else [others]:
            m = o.modifiers.new("b", "BOOLEAN")
            m.object, m.operation, m.solver = c, op, "EXACT"
            self._focus(o)
            bpy.ops.object.modifier_apply(modifier=m.name)
            if not keep:
                bpy.data.objects.remove(c)
        assert len(o.data.polygons), "boolean left nothing"
        return o

    def halve(self, o):
        """Cut a part along the middle, so its right half can share the left half's place on the texture sheet."""
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0))
        bm.to_mesh(o.data)
        bm.free()
        return o

    def slice(self, o, fwds, half=True):
        """Cut a long solid into lengths (and down the middle), so its flat pieces fit the texture sheet and the sides can share it."""
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for co, no in [*((W(f, 0, 0), (0, 1, 0)) for f in fwds), *([((0, 0, 0), (1, 0, 0))] if half else [])]:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=co, plane_no=no)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])            # walls with holes: every piece has its middle on the wall, so the two sides find each other
        bm.to_mesh(o.data)
        bm.free()
        return o

    def round_edges(self, o, width, segments=3, where=lambda f, u, l: True, min_deg=24, clamp=True):
        """Round the convex edges whose midpoint passes where(fwd, up, |left|)."""
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bmesh.ops.dissolve_limit(bm, angle_limit=0.002, verts=bm.verts[:], edges=bm.edges[:])
        pick = []
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle_signed(0) > math.radians(min_deg):
                m = (e.verts[0].co + e.verts[1].co) / 2
                if where(-m.y, m.z, abs(m.x)):
                    pick.append(e)
        bmesh.ops.bevel(bm, geom=pick, offset=width, segments=segments, profile=0.5, affect="EDGES", clamp_overlap=clamp)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        return o

    def part(self, name, o, bone="body", colour="paint", bevel=0.003, smooth=38):
        """Turn a temporary solid into a vehicle part."""
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bpy.data.objects.remove(o)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
        if bevel:
            pick = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle_signed(0) > math.radians(50)]
            bmesh.ops.bevel(bm, geom=pick, offset=bevel, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
        return self.weighted(self._add(name, bm, bone, colour, 0, smooth))

    def weighted(self, o):
        """Flat panels stay flat and only the rounded edges turn."""
        m = o.modifiers.new("wn", "WEIGHTED_NORMAL")
        m.keep_sharp, m.weight = True, 90
        self._focus(o)
        bpy.ops.object.modifier_apply(modifier=m.name)
        return o

    def bolts(self, name, spots, r=0.009, h=0.006, bone="body", colour="steel", segs=7):
        """Domed bolt heads: spots are (point, outward normal) in vehicle space."""
        bm = bmesh.new()
        for p, n in spots:
            q = Vector((0, 0, 1)).rotation_difference(W(*n).normalized())
            rings = []
            for k, z in ((1.0, 0.0), (0.92, 0.6), (0.5, 1.0)) if r > 0.0102 else ((1.0, 0.0), (0.80, 1.0)):
                rings.append([bm.verts.new(W(*p) + q @ Vector((r * k * math.cos(2 * math.pi * i / segs), r * k * math.sin(2 * math.pi * i / segs), h * z))) for i in range(segs)])
            for a, b in zip(rings, rings[1:]):
                for i in range(segs):
                    bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
            bm.faces.new(rings[-1])
        return self._add(name, bm, bone, colour, 0, 80, recalc=False)

    def turned(self, name, c, profile, direction, bone="body", colour="dark", segs=28, closed=False, smooth=40):
        """Revolve (radius, offset along direction) about an axis through c."""
        d = W(*direction).normalized()
        q = Vector((1, 0, 0)).rotation_difference(d).to_matrix().to_4x4()
        o = self.lathe(name, (0, 0, 0), profile, bone, colour, segs, 1, smooth, closed)
        o.data.transform(Matrix.Translation(W(*c)) @ q)
        return o


def rounded(poly, r, n=4):
    """Round the corners of a 2D outline."""
    out = []
    V2 = Vector
    pts = [V2(p) for p in poly]
    for i, p in enumerate(pts):
        a, b = (pts[i - 1] - p), (pts[(i + 1) % len(pts)] - p)
        half_angle = a.angle(b) / 2
        d = min(r / math.tan(half_angle), a.length * 0.45, b.length * 0.45)
        rr = d * math.tan(half_angle)
        p0, p1 = p + a.normalized() * d, p + b.normalized() * d
        c = p + (a.normalized() + b.normalized()).normalized() * (rr / math.sin(half_angle))
        v0, v1 = p0 - c, p1 - c
        turn = math.atan2(v0.x * v1.y - v0.y * v1.x, v0.dot(v1))
        for k in range(n + 1):
            t = turn * k / n
            out.append((c.x + v0.x * math.cos(t) - v0.y * math.sin(t), c.y + v0.x * math.sin(t) + v0.y * math.cos(t)))
    return out


def grow(poly, d):
    """Offset a convex polygon outward by d (negative shrinks it)."""
    V = Vector
    pts = [V(p) for p in poly]
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))
    sg = 1 if area > 0 else -1
    out = []
    for i, p in enumerate(pts):
        a, b = (p - pts[i - 1]).normalized(), (pts[(i + 1) % len(pts)] - p).normalized()
        na, nb = V((a.y, -a.x)) * sg, V((b.y, -b.x)) * sg
        m = (na + nb).normalized()
        q = p + m * d / m.dot(na)
        out.append((q.x, q.y))
    return out


def rect(a0, b0, a1, b1):
    return [(a0, b1), (a1, b1), (a1, b0), (a0, b0)]


def between(p, q, n, pad=0.0):
    """n points from p to q, pad in from the ends."""
    return [tuple(x + (y - x) * (pad + (1 - 2 * pad) * i / (n - 1)) for x, y in zip(p, q)) for i in range(n)]


def spline(pts, per=5):
    """Smooth path through points (Catmull-Rom)."""
    P = [Vector(p) for p in pts]
    P = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(P[-2])]
