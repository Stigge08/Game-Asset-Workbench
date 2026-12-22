"""Shared helpers for the generic weapon blockouts (run inside headless Blender).

Weapon space (asset contract sections 1 and 4): the origin is the `grip` node; the bore points
forward. In Blender that is forward = -Y, up = +Z, left = +X, so the glTF export gives
+Z forward, +Y up, +X left. Every helper here takes weapon-space coordinates as
(fwd, up, left) in metres.

Blockouts: plain shapes with bevels and two flat materials (metal, polymer). They fix the
interaction geometry (grip, support hand, stock, magazine, muzzle, moving parts) for the
pairing; final art can replace the meshes later without moving any node.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[3]


def W(f: float, u: float, l: float = 0.0) -> Vector:
    """Weapon-space (fwd, up, left) to a Blender vector."""
    return Vector((l, -f, u))


FWD, UP, LEFT = W(1, 0, 0), W(0, 1, 0), W(0, 0, 1)


class Weapon:
    def __init__(self, name: str, asset_dir: Path):
        self.name = name
        self.dir = asset_dir
        self.renders = asset_dir / "renders"
        self.source = asset_dir / "source"
        self.export = asset_dir / "export"
        for d in (self.renders, self.source, self.export):
            d.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        self.nodes: dict[str, bpy.types.Object] = {}
        self.mats: dict[str, bpy.types.Material] = {}
        self.node("grip", (0, 0, 0))

    # ---------------------------------------------------------------- materials
    def material(self, key: str, colour, rough=0.6, metal=0.0):
        if key in self.mats:
            return self.mats[key]
        m = bpy.data.materials.new(f"M_{self.name}_{key}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*colour, 1.0)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        self.mats[key] = m
        return m

    # ---------------------------------------------------------------- nodes
    def node(self, name: str, pos, fwd=(1, 0, 0), up=(0, 1, 0), parent=None) -> bpy.types.Object:
        """Attachment frame in contract axes: its local +Z (glTF) is `fwd`, +Y is `up`."""
        f = W(*fwd).normalized()
        u = W(*up)
        u = (u - u.project(f)).normalized()
        l = u.cross(f)
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.03
        bpy.context.scene.collection.objects.link(e)
        m = Matrix((l, -f, u)).transposed().to_4x4()   # Blender local X, Y, Z = left, -fwd, up
        m.translation = W(*pos)
        par = self.nodes.get(parent) if parent else self.root
        e.parent = par
        e.matrix_world = m
        self.nodes[name] = e
        return e

    # ---------------------------------------------------------------- shapes
    def _finish(self, name, bm, mat, parent, bevel, smooth_angle=35):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(self.material(*mat) if isinstance(mat, tuple) else self.mats[mat])
        if bevel:
            mod = o.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
            mod.angle_limit = math.radians(40)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=mod.name)
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(smooth_angle))
        par = self.nodes.get(parent) if parent else self.root
        mw = o.matrix_world.copy()
        o.parent = par
        o.matrix_world = mw
        return o

    def box(self, name, centre, size, mat="metal", parent=None, bevel=0.002, taper=None, tilt_deg=0.0):
        """Box of size (length fwd, height up, width left); optional taper (top width, top length
        factors) and a tilt about the left axis (positive leans the top forward)."""
        bm = bmesh.new()
        L, H, Wd = size
        for z in (-0.5, 0.5):
            for y in (-0.5, 0.5):
                for x in (-0.5, 0.5):
                    tl = taper[1] if (taper and z > 0) else 1.0
                    tw = taper[0] if (taper and z > 0) else 1.0
                    bm.verts.new((x * Wd * tw, y * L * tl, z * H))
        bm.verts.ensure_lookup_table()
        v = bm.verts
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            bm.faces.new([v[i] for i in q])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        R = Matrix.Rotation(math.radians(tilt_deg), 4, "X")      # +X is left: tilts the top forward (-Y)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(W(*centre)) @ R, verts=bm.verts)
        return self._finish(name, bm, mat, parent, bevel)

    def cyl(self, name, a, b, r, mat="metal", parent=None, segs=16, r2=None, bevel=0.0, cap=True):
        """Cylinder (or cone, with r2) from weapon point a to b."""
        A, B = W(*a), W(*b)
        d = B - A
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=cap, segments=segs, radius1=r, radius2=r if r2 is None else r2,
                              depth=d.length)
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation((A + B) / 2) @ rot, verts=bm.verts)
        return self._finish(name, bm, mat, parent, bevel, smooth_angle=50)

    def tube(self, name, a, b, r_out, r_in, mat="metal", parent=None, segs=20):
        """Open tube (launcher body, muzzle) with a wall."""
        o = self.cyl(name, a, b, r_out, mat, parent, segs, cap=False)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=r_out - r_in)
        bm.to_mesh(o.data)
        bm.free()
        return o

    def sphere(self, name, centre, r, scale=(1, 1, 1), mat="metal", parent=None, segs=16):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(6, segs // 2), radius=r)
        S = Matrix.Diagonal((scale[2], scale[0], scale[1], 1))    # (left, fwd, up)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(W(*centre)) @ S, verts=bm.verts)
        return self._finish(name, bm, mat, parent, 0.0, smooth_angle=80)

    # ---------------------------------------------------------------- output
    def triangles(self) -> int:
        dg = bpy.context.evaluated_depsgraph_get()
        n = 0
        for o in bpy.data.objects:
            if o.type == "MESH":
                me = o.evaluated_get(dg).to_mesh()
                n += sum(len(p.vertices) - 2 for p in me.polygons)
                o.evaluated_get(dg).to_mesh_clear()
        return n

    def bounds(self):
        pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
        f = [-p.y for p in pts]
        u = [p.z for p in pts]
        l = [p.x for p in pts]
        return {"fwd_m": [round(min(f), 3), round(max(f), 3)], "up_m": [round(min(u), 3), round(max(u), 3)],
                "left_m": [round(min(l), 3), round(max(l), 3)],
                "length_m": round(max(f) - min(f), 3), "height_m": round(max(u) - min(u), 3),
                "width_m": round(max(l) - min(l), 3)}

    def node_frames(self):
        out = {}
        for n, e in self.nodes.items():
            m = e.matrix_world
            out[n] = {"origin_fwd_up_left_m": [round(-m.translation.y, 4), round(m.translation.z, 4),
                                                round(m.translation.x, 4)],
                      # Node matrix columns are (left, -forward, up) in Blender axes; weapon axes
                      # are (fwd, up, left) = (-y, z, x).
                      "forward": [round(m.col[1].y, 3), round(-m.col[1].z, 3), round(-m.col[1].x, 3)],
                      "up": [round(-m.col[2].y, 3), round(m.col[2].z, 3), round(m.col[2].x, 3)]}
        return out

    def render(self, tag: str):
        """Orthographic left side, top and three-quarter views on a grey background."""
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x, scene.render.resolution_y = 1200, 600
        scene.render.film_transparent = False
        world = bpy.data.worlds.new("w") if not scene.world else scene.world
        scene.world = world
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.43, 0.45, 1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
        if "sun" not in bpy.data.objects:
            sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
            sun.data.energy = 3.0
            sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
            scene.collection.objects.link(sun)
        b = self.bounds()
        c = W((b["fwd_m"][0] + b["fwd_m"][1]) / 2, (b["up_m"][0] + b["up_m"][1]) / 2, 0)
        span = max(b["length_m"], 2 * b["height_m"]) * 1.15
        cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        if cam.name not in scene.collection.objects:
            scene.collection.objects.link(cam)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = span
        scene.camera = cam
        paths = []
        for view, d, hint in (("left", LEFT, UP), ("right", -LEFT, UP), ("top", UP, LEFT),
                              ("three_quarter", (LEFT - FWD * 0.6 + UP * 0.5).normalized(), UP)):
            cam.location = c + d * 5
            x = hint.cross(d).normalized()
            y = d.cross(x)
            cam.matrix_world = Matrix((x, y, d)).transposed().to_4x4()
            cam.location = c + d * 5
            p = self.renders / f"{tag}_{view}.png"
            scene.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
            paths.append(p)
        sheet = self.renders / f"{tag}.png"
        _sheet(paths, sheet)
        print(f"[{self.name}] rendered {sheet}", flush=True)
        return sheet

    def save(self):
        bpy.ops.wm.save_as_mainfile(filepath=str(self.source / f"{self.name}.blend"))

    def export_glb(self, tex=1024) -> Path:
        raw = self.source / f"{self.name}_raw.glb"
        for o in bpy.data.objects:
            o.select_set(o == self.root or self.root in _ancestors(o))
        bpy.ops.export_scene.gltf(filepath=str(raw), export_format="GLB", use_selection=True, export_yup=True,
                                  export_apply=True, export_animations=True, export_extras=False,
                                  export_cameras=False, export_lights=False)
        out = self.export / f"{self.name}.glb"
        subprocess.run(["npx", "tsx", "scripts/optimize.ts", str(raw), str(out), "--tex", str(tex)], cwd=REPO, check=True)
        return out

    def manifest(self, wid: str, version: str, slot: str, extra: dict):
        m = {"manifestVersion": 1, "id": wid, "type": "weapon", "version": version, "slot": slot,
             "files": {"model": f"{self.name}.glb"}, "nodes": sorted(n for n in self.nodes if n != "grip"),
             **extra,
             "provenance": {"sources": ["Authored in this repo by script (art/weapons/" + self.dir.name + "/scripts)"],
                            "license": "Project-owned", "authoredWith": f"Blender {bpy.app.version_string}",
                            "notes": ["Generic, unbranded blockout. Final art may replace meshes; node names and "
                                      "frames are the stable interface."]}}
        (self.export / "manifest.json").write_text(json.dumps(m, indent=2) + "\n")
        return m


def _ancestors(o):
    out = []
    while o.parent:
        o = o.parent
        out.append(o)
    return out


def _sheet(paths, out):
    imgs = [bpy.data.images.load(str(p)) for p in paths]
    w, h = imgs[0].size
    cols = 2
    rows = (len(imgs) + 1) // 2
    sheet = bpy.data.images.new("sheet", w * cols, h * rows)
    px = [0.0] * (w * cols * h * rows * 4)
    for k, im in enumerate(imgs):
        src = list(im.pixels)
        cx, cy = k % cols, rows - 1 - k // cols
        for y in range(h):
            row = (cy * h + y) * w * cols + cx * w
            px[row * 4:(row + w) * 4] = src[y * w * 4:(y + 1) * w * 4]
    sheet.pixels = px
    sheet.filepath_raw = str(out)
    sheet.file_format = "PNG"
    sheet.save()
