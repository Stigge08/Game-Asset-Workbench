"""Stage 09 - runtime package for a humanoid character (LOD0, LOD1, manifest) and, for the body class's
reference character, the class animation package (art/animations/<class>/export/).

    npm run char -- <character> --stage 09

Pass 09a (first export; stage 05 maps are used once textures_master/*_basecolor.png and *_orm.png exist):
  1. Base colour per texture set (skin, cloth, gear) baked at 2K from the current materials onto
     the shared "atlas" UVs, with the skin set's alpha (eyebrows, eyelashes, hair cards). Stage 05
     replaces these with the final painted maps. Normal and AO come from the stage 04 masters.
  2. Three export materials (asset contract section 7): M_skin (alpha mask, double-sided), M_cloth
     (double-sided) and M_gear. Roughness and metalness are constants until stage 05.
  3. The rig keeps only the deform skeleton, the 9 sockets and `root`: ctrl_*/mch_* bones,
     constraints and drivers are removed (every clip is already baked onto the deform bones).
  4. Mesh nodes by role, so the game can toggle them (contract section 3, removable gear):
       body (skin, eyes, brows, lashes) · hair (bare head, hidden by default) · hair_helmet ·
       clothing · gear · helmet · headset
  5. Raw GLBs to source/export_raw/ (Blender export), then scripts/optimize.ts:
       LOD0  2K textures (AO 1K), KTX2, quantized, meshopt
       LOD1  meshoptimizer simplify to <= 12k triangles on the same skeleton, 512 textures (AO 256)
     Package budget 6 MB: AO is low-frequency so it ships at half size; normal maps use UASTC RDO 2.
       anims skeleton plus idle, walk, run; no meshes
  6. export/manifest.json (meshes, sockets, pairings; names the class animation package) and, for the
     reference character, art/animations/<class>/export/manifest.json from the 08 reports (clips,
     reference speeds, markers), then `npm run validate`.
  7. Review renders of the exported files re-imported into an empty scene: LOD0 and LOD1 side by
     side, rest and walk.

Output: source/09_lod_export.blend, source/export_raw/*.glb, export/*, renders/09a_*.png,
renders/09_lod_export_report.json
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.geometry import barycentric_transform  # noqa: E402

import common as C  # noqa: E402

PASS = "09a"
NAME = C.NAME
VERSION = C.CHARACTER["package"]["version"]   # character.json; changelog there too
# Shared clips (contract 0.9): one animation package per body class, built by the class's reference
# character. Other characters of the class name it in their manifest and export no clips.
CLASS = C.CHARACTER["body_class"]
IS_REFERENCE = C.IS_REFERENCE
ANIM_ID = f"animations.{CLASS}"
ANIM_VERSION = C.BODY["animations"]["version"]
ANIM_EXPORT = C.REPO / "art" / "animations" / CLASS / "export"
ANIM_FILE = f"{CLASS}_anims.glb"
ANIM_LATER_FILE = f"{CLASS}_anims_later.glb"             # contract 5, "Two clip files": loaded in the background
ANIM_FILES = {"animations": ANIM_FILE, "animationsLater": ANIM_LATER_FILE}
TEX = 2048
LOD1_TRIS = 12_000
LOD1_TEX = 512          # LOD1 shows below 1/4 screen height (~270 px at 1080p): 512 is ~1 texel per pixel
RAW = C.SOURCE / "export_raw"
WORK = C.SOURCE / "export_work"

SKIN = ["body_game", "eyes", "eyebrows", "eyelashes", "hair", "hair_helmet"]
CLOTH_RE = re.compile(r"^(shirt_low|pants_low|cuffs_low|pocket_.*_low)$")
NODES = {                                   # export node -> members (by rule, see shipped())
    "body": lambda n: n in ("body_game", "eyes", "eyebrows", "eyelashes"),
    "hair": lambda n: n == "hair",
    "hair_helmet": lambda n: n == "hair_helmet",
    "clothing": lambda n: bool(CLOTH_RE.match(n)),
    "helmet": lambda n: n.startswith("helmet_"),
    "headset": lambda n: n.startswith("headset_"),
}
SURFACE = {"skin": (0.55, 0.0), "cloth": (0.85, 0.0), "gear": (0.65, 0.0)}   # roughness, metalness


def tex_set(n):
    if C.TWO_SETS:
        return "skin" if n in SKIN else "gear"
    return "skin" if n in SKIN else "cloth" if CLOTH_RE.match(n) else "gear"


def node_of(n):
    for node, rule in NODES.items():
        if rule(n):
            return node
    return "clothing" if C.TWO_SETS else "gear"     # rebel and iron: one mesh for all they wear, the helmet apart


def shipped():
    """Every mesh that the rig deforms and that is not a bake source or a work copy."""
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.endswith("_high") or o.name in ("body", "pants_sim", "shirt_sim"):
            continue
        if C.REBEL and o.name in ("hair", "hair_helmet"):      # always covered
            continue
        if any(m.type == "ARMATURE" for m in o.modifiers) and (not o.hide_render or o.name == "hair"):
            out.append(o)
    return out


# ------------------------------------------------------------------ 1. base colour bake
def dilate(px, filled, steps=24):
    """Push colour out of the islands into empty texels so mips and filtering do not pull in black."""
    px, filled = px.copy(), filled.copy()
    for _ in range(steps):
        acc = np.zeros_like(px)
        cnt = np.zeros(filled.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            f = np.roll(filled, (dy, dx), (0, 1))
            acc += np.roll(px, (dy, dx), (0, 1)) * f[..., None]
            cnt += f
        grow = (~filled) & (cnt > 0)
        px[grow] = acc[grow] / cnt[grow][:, None]
        filled = filled | grow
    return px


def bake_set(name, objs):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.device = "CPU"
    img = bpy.data.images.new(f"{name}_basecolor", TEX, TEX, alpha=True)
    img.generated_color = (0, 0, 0, 0)
    mats = {s.material for o in objs for s in o.material_slots if s.material}
    added = []
    for m in mats:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = img
        m.node_tree.nodes.active = n
        added.append((m, n))
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers["atlas"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=0, use_clear=True, target="IMAGE_TEXTURES")
    px = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)
    filled = px[..., 3] > 0.5
    rgb = px[..., :3]
    alpha = np.ones((TEX, TEX), np.float32)
    if name == "skin":
        # Alpha: each material's alpha source as emission, baked into a second image.
        aimg = bpy.data.images.new(f"{name}_alpha", TEX, TEX, alpha=True)
        restore = []
        for m, n in added:
            n.image = aimg
            nt = m.node_tree
            bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
            out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
            em = nt.nodes.new("ShaderNodeEmission")
            a = bsdf.inputs["Alpha"]
            if a.is_linked:
                nt.links.new(a.links[0].from_socket, em.inputs["Color"])
            else:
                em.inputs["Color"].default_value = (a.default_value,) * 3 + (1,)
            old = out.inputs["Surface"].links[0].from_socket
            nt.links.new(em.outputs[0], out.inputs["Surface"])
            restore.append((nt, out, old, em))
        bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True, target="IMAGE_TEXTURES")
        alpha = np.array(aimg.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., 0]
        for nt, out, old, em in restore:
            nt.links.new(old, out.inputs["Surface"])
            nt.nodes.remove(em)
        bpy.data.images.remove(aimg)
    rgba = np.concatenate([rgb, alpha[..., None]], axis=2)
    rgba = dilate(rgba, filled)
    img.pixels[:] = rgba.ravel()
    WORK.mkdir(parents=True, exist_ok=True)
    img.filepath_raw = str(WORK / f"{name}_basecolor.png")
    img.file_format = "PNG"
    img.save()
    for m, n in added:
        m.node_tree.nodes.remove(n)
    return img, round(float(filled.mean()), 3)


def master(name, kind):
    """Stage 04 4K master, downsized to the shipping size into export_work/ (masters untouched)."""
    src = bpy.data.images.load(str(C.ASSET_DIR / "textures_master" / f"{name}_{kind}.png"))
    src.colorspace_settings.name = "Non-Color"
    src.scale(TEX, TEX)
    src.filepath_raw = str(WORK / f"{name}_{kind}.png")
    src.file_format = "PNG"
    src.save()
    return src


# ------------------------------------------------------------------ 2. export materials
def gltf_output_group():
    g = bpy.data.node_groups.get("glTF Material Output")
    if g is None:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return g


def stage05(name):
    """Stage 05 maps (base colour, ORM) downsized to the shipping size, or None before stage 05 has run."""
    d = C.ASSET_DIR / "textures_master"
    if not (d / f"{name}_basecolor.png").exists() or not (d / f"{name}_orm.png").exists():
        return None
    out = {}
    for kind in ("basecolor", "orm"):
        im = bpy.data.images.load(str(d / f"{name}_{kind}.png"))
        im.colorspace_settings.name = "sRGB" if kind == "basecolor" else "Non-Color"
        if im.size[0] != TEX:
            im.scale(TEX, TEX)
        im.filepath_raw = str(WORK / f"{name}_{kind}.png")
        im.file_format = "PNG"
        WORK.mkdir(parents=True, exist_ok=True)
        im.save()
        out[kind] = im
    return out


def export_material(name, base, orm=None):
    m = bpy.data.materials.new(f"M_{name}")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    rough, metal = SURFACE[name]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "atlas"
    tb = nt.nodes.new("ShaderNodeTexImage")
    tb.image = base
    nt.links.new(uv.outputs[0], tb.inputs["Vector"])
    nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
    if name == "skin":                       # alpha mask: the exporter writes MASK for a Round node
        rnd = nt.nodes.new("ShaderNodeMath")
        rnd.operation = "ROUND"
        nt.links.new(tb.outputs["Alpha"], rnd.inputs[0])
        nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = master(name, "normal_detail" if (C.ASSET_DIR / "textures_master" / f"{name}_normal_detail.png").exists() else "normal")
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "atlas"
    nt.links.new(uv.outputs[0], tn.inputs["Vector"])
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = orm if orm is not None else master(name, "ao")
    nt.links.new(uv.outputs[0], ta.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ta.outputs["Color"], sep.inputs[0])
    if orm is not None:                      # stage 05: R = AO, G = roughness, B = metalness (one texture)
        nt.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.node_tree = gltf_output_group()
    nt.links.new(sep.outputs[0], grp.inputs["Occlusion"])
    m.use_backface_culling = name == "gear" and not C.TWO_SETS
    return m


# ------------------------------------------------------------------ 3. rig cleanup
def strip_rig(rig):
    if rig.animation_data:
        for d in list(rig.animation_data.drivers):
            rig.animation_data.drivers.remove(d)
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        for c in list(pb.constraints):
            pb.constraints.remove(c)
        pb.matrix_basis.identity()
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    E = rig.data.edit_bones
    gone = [b.name for b in E if b.name.startswith(("ctrl_", "mch_"))]
    for n in gone:
        E.remove(E[n])
    bpy.ops.object.mode_set(mode="OBJECT")
    return gone


# ------------------------------------------------------------------ 3b. draft ragdoll profile
# Bodies (asset contract §6, `ragdoll`): body bone, bones merged into it, shape, Winter/Dempster
# mass fraction (character-realism-reference §2; trunk split pelvis 0.142, abdomen 0.139, thorax 0.216).
RAG_BODIES = [
    ("pelvis", ["pelvis"], "box", 0.142, None),
    ("spine_01", ["spine_01", "spine_02"], "box", 0.139, "pelvis"),
    ("spine_03", ["spine_03"], "box", 0.216, "spine_01"),
    ("neck_01", ["neck_01", "head"], "capsule", 0.081, "spine_03"),
] + [b for s in ("l", "r") for b in (
    (f"upperarm_{s}", [f"upperarm_{s}"], "capsule", 0.028, "spine_03"),
    (f"lowerarm_{s}", [f"lowerarm_{s}"], "capsule", 0.016, f"upperarm_{s}"),
    (f"hand_{s}", [f"hand_{s}"], "box", 0.006, f"lowerarm_{s}"),
    (f"thigh_{s}", [f"thigh_{s}"], "capsule", 0.100, "pelvis"),
    (f"calf_{s}", [f"calf_{s}"], "capsule", 0.0465, f"thigh_{s}"),
    (f"foot_{s}", [f"foot_{s}"], "box", 0.0145, f"calf_{s}"))]
HINGES = ("lowerarm_", "calf_")
BODY_MASS = float(C.SPEC["mass_kg"])


def ragdoll(rig):
    """Draft collider and joint profile from the rest pose: shapes fitted to the body mesh,
    joint limits from the rig (06_rig_report). For inspection only; the game verifies physics."""
    from mathutils import Vector
    B = rig.data.bones
    body_of = {}
    for bone in B:                                   # every deform bone belongs to the nearest body up its chain
        b = bone
        while b and not any(b.name in m for _, m, *_ in RAG_BODIES):
            b = b.parent
        if b:
            body_of[bone.name] = next(n for n, m, *_ in RAG_BODIES if b.name in m)
    pts = {n: [] for n, *_ in RAG_BODIES}
    skinned = [o for c in ("game_low", "gear_low") for o in bpy.data.collections[c].objects   # skinned meshes:
               if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]          # body, clothing, gloves, boots, carrier
    for o in skinned:
        names = {g.index: g.name for g in o.vertex_groups}
        mw = rig.matrix_world.inverted() @ o.matrix_world
        for v in o.data.vertices:
            if not v.groups:
                continue
            g = max(v.groups, key=lambda x: x.weight)
            n = body_of.get(names.get(g.group, ""))
            if n:
                pts[n].append(mw @ v.co)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rr["limits_local_xyz_deg"], rr["limit_euler_order"]
    out_b, out_j = [], []
    for n, members, shape, frac, parent in RAG_BODIES:
        bone = B[n]
        inv = bone.matrix_local.inverted()
        loc = np.array([tuple(inv @ p) for p in pts[n]]) if pts[n] else np.zeros((1, 3))
        head = Vector((0, 0, 0))
        tail = inv @ B[members[-1]].tail_local
        lo, hi = np.percentile(loc, 3, axis=0), np.percentile(loc, 97, axis=0)
        b = {"name": n, "bone": n, "bones": members, "mass": round(frac * BODY_MASS, 2), "shape": shape}
        if shape == "box":
            b["center"] = [round(float(x), 4) for x in (lo + hi) / 2]
            b["halfExtents"] = [round(float(x), 4) for x in (hi - lo) / 2]
        else:                                        # capsule along the bone (+Y), fitted radius
            y0, y1 = 0.0, max(float(tail.y), float(hi[1]) if n == "neck_01" else float(tail.y))
            r = float(np.percentile(np.hypot(loc[:, 0], loc[:, 2]), 70))
            b["center"] = [0.0, round((y0 + y1) / 2, 4), 0.0]
            b["radius"] = round(r, 4)
            b["halfHeight"] = round(max(0.0, (y1 - y0) / 2 - r), 4)   # cylinder part; caps add the radius
        out_b.append(b)
        if parent:
            lim = [[0, 0], [0, 0], [0, 0]]
            for mbr in members:                       # merged bones add their ranges
                for k in range(3):
                    lim[k] = [lim[k][0] + limits.get(mbr, [[0, 0]] * 3)[k][0], lim[k][1] + limits.get(mbr, [[0, 0]] * 3)[k][1]]
            out_j.append({"child": n, "parent": parent, "anchor": n,
                          "type": "hinge" if n.startswith(HINGES) else "ball",
                          "limitsDeg": {"x": lim[0], "y": lim[1], "z": lim[2]}, "eulerOrder": orders.get(n, "YZX")})
    return {"version": 1, "draft": True,
            "frame": "Shapes in the local frame of their bone (the glTF bone node; +Y runs along the bone). "
                     "Joint anchors are the child bone's origin; limits are the child bone's local Euler ranges in "
                     "degrees (x: flex/extend, y: twist, z: side), from the rig's limit constraints.",
            "bodyMass": BODY_MASS,
            "note": "Draft from the rest pose for overlay inspection. Gear (about 15-20 kg, mostly on the trunk) is "
                    "not included. Verify masses, shapes and limits in the game's physics engine.",
            "bodies": out_b, "joints": out_j}


# ------------------------------------------------------------------ 4. mesh nodes
def build_nodes(objs, mats):
    groups = {}
    for o in objs:
        groups.setdefault(node_of(o.name), []).append(o)
    nodes = {}
    for node, members in groups.items():
        sets = {tex_set(o.name) for o in members}
        assert len(sets) == 1, (node, sets)
        mat = mats[sets.pop()]
        for o in members:
            for uv in [u for u in o.data.uv_layers if u.name != "atlas"]:
                o.data.uv_layers.remove(uv)
            o.data.materials.clear()
            o.data.materials.append(mat)
            o.hide_render = False
        bpy.ops.object.select_all(action="DESELECT")
        for o in members:
            o.select_set(True)
        bpy.context.view_layer.objects.active = members[0]
        if len(members) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        for clash in (bpy.data.objects.get(node), bpy.data.meshes.get(node)):
            if clash is not None and clash not in (ob, ob.data):
                clash.name = f"{node}_source"           # e.g. the MPFB `body`: the node must be exactly `body`
        ob.name = ob.data.name = node
        assert ob.name == node, ob.name
        bm = bmesh.new()                            # triangles, so the exporter can write tangents
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.to_mesh(ob.data)
        bm.free()
        nodes[node] = ob
    return nodes


# ------------------------------------------------------------------ 5. export and optimize
def gltf(path, objs, animations):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_tangents=True, export_materials="EXPORT",
        export_skins=True, export_def_bones=False, export_all_influences=False, export_morph=False,
        export_cameras=False, export_lights=False, export_extras=False,
        export_animations=animations, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_frame_step=1, export_reset_pose_bones=True, export_optimize_animation_size=True)


def node_run(*args):
    # tsx through node itself: the .bin entry is a shell script, which Windows cannot start directly
    tsx = C.REPO / "node_modules" / "tsx" / "dist" / "cli.mjs"
    r = subprocess.run([shutil.which("node") or "node", str(tsx), *map(str, args)], cwd=C.REPO, capture_output=True,
                       text=True, encoding="utf-8")
    C.log(r.stdout.strip() or r.stderr.strip()[-2000:])
    if r.returncode != 0 and "validate" not in str(args[0]):
        raise RuntimeError(f"{args[0]} failed: {r.stderr[-2000:]}")
    return r


def tris_of(stdout):
    m = re.search(r"tris (\d+) → (\d+)", stdout)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


HIDE_IN = ("belt_", "bag_", "cummerbund", "holster_thigh_strap", "holster_buckle", "kneepad_strap", "shoulder_strap", "plate_", "kit_", "pouch_", "hold_", "helmet_band", "helmet_nape", "helmet_rib", "helmet_shield", "helmet_side", "helmet_lip")


def drop_hidden(objs, reach=0.009):
    """Faces of straps, plates and pouches that lie against what they are worn on: no camera sees them. The outfits
    of the Iron classes are over the triangle budget with them. The clothes and the body under them stay whole."""
    verts, polys, owner = [], [], []
    for k, o in enumerate(objs):
        n0 = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        polys += [tuple(n0 + i for i in p.vertices) for p in o.data.polygons]
        owner += [k] * len(o.data.polygons)
    tree, gone = BVHTree.FromPolygons(verts, polys), 0
    for k, o in enumerate(objs):
        inside = o.name == "hair_helmet"                                       # worn only with the helmet: what is up in it goes
        if not inside and not o.name.startswith(HIDE_IN):
            continue
        mw, turn, bad = o.matrix_world, o.matrix_world.to_3x3(), []
        for p in o.data.polygons:
            n = (turn @ p.normal).normalized()
            c = mw @ p.center
            pts = [c] + [c.lerp(mw @ o.data.vertices[i].co, 0.88) for i in p.vertices]
            def shut(q):
                if inside:                                                     # away from the middle of the head, whichever way the strand faces
                    d = (q - Vector((0, -0.02, 1.74))).normalized()
                    hit = tree.ray_cast(q + d * 4e-4, d, 0.09)
                    while hit[0] is not None and objs[owner[hit[2]]].name.startswith("hair"):      # past the loose hair, which is hidden under a helmet
                        hit = tree.ray_cast(hit[0] + d * 4e-4, d, 0.09)
                    return hit[0] is not None and objs[owner[hit[2]]].name.startswith("helmet_")
                hit = tree.ray_cast(q + n * 2e-4, n, reach)
                return hit[0] is not None and owner[hit[2]] != k
            if all(shut(q) for q in pts):
                bad.append(p.index)
        if bad:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.faces.ensure_lookup_table()
            faces = [bm.faces[i] for i in bad]
            gone += sum(len(f.verts) - 2 for f in faces)
            bmesh.ops.delete(bm, geom=faces, context="FACES")
            bm.to_mesh(o.data)
            bm.free()
    return gone


def mark_linings(objs):
    """Thick cloth has an outer and an inner face. The far mesh keeps only the outer one: simplified,
    the inner one breaks through as dark holes. Marked on the parts, before they are joined."""
    img = bpy.data.images.load(str(C.ASSET_DIR / "textures_master" / "gear_ao.png"), check_existing=True)
    w = img.size[0]
    ao = np.array(img.pixels[:], np.float32).reshape(w, w, 4)[..., 0]
    count = 0
    smock = C.OUTFIT["body"] == "smock"
    skirt = next((o for o in objs if o.name.startswith("rag_hem")), None) if smock else None
    over = skirt and BVHTree.FromPolygons([skirt.matrix_world @ v.co for v in skirt.data.vertices], [tuple(p.vertices) for p in skirt.data.polygons])
    for o in objs:
        me = o.data
        flag = np.zeros(len(me.polygons), np.int32)
        if o.name.startswith(("rag_", "helmet_shell", "helmet_band")):
            uv = me.uv_layers["atlas"].data
            tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

            def light(p):
                q = [uv[i].uv for i in p.loop_indices]
                pts = [sum(c, Vector((0, 0))) / len(q) for c in (q,)] + [(a + sum(q, Vector((0, 0))) / len(q)) / 2 for a in q]
                return float(np.mean([ao[min(w - 1, int(c.y * w)), min(w - 1, int(c.x * w))] for c in pts]))
            bright = [light(p) for p in me.polygons]
            for p in me.polygons:
                if o.name.startswith("rag_hem"):     # a closed skirt: all that clearly faces the legs is lining
                    r = Vector((p.center.x, p.center.y + 0.03, 0)).normalized()
                    flag[p.index] = p.normal.dot(r) < -0.25
                    continue
                hit = tree.ray_cast(p.center - p.normal * 2e-4, -p.normal, 0.020)
                if hit[0] is None or hit[1].dot(p.normal) > -0.5:
                    continue
                if o.name.startswith("rag_hood_low"):      # round the head: the face that looks at its axis
                    up = p.center.z - min(p.center.z - 0.05, 1.70)
                    flag[p.index] = p.normal.dot(Vector((p.center.x, p.center.y + 0.04, up))) < 0
                elif bright[p.index] < bright[hit[2]] - 0.02:
                    flag[p.index] = 1
            beside = [[] for _ in me.polygons]       # a single face that differs from those round it is a misreading: a hole
            by_edge = {}
            for p in me.polygons:
                for k in p.edge_keys:
                    by_edge.setdefault(k, []).append(p.index)
            for fs in by_edge.values():
                if len(fs) == 2:
                    beside[fs[0]].append(fs[1])
                    beside[fs[1]].append(fs[0])
            for _ in range(3):
                flag = np.array([f if not b or 2 * sum(flag[j] for j in b) == len(b) else 2 * sum(flag[j] for j in b) > len(b)
                                 for f, b in zip(flag, beside)], np.int32)
        if smock and o.name.startswith(("holster_buckle_", "holster_thigh_strap", "pocket_thigh")):       # under the long skirt
            flag[:] = 1
        if over and o.name.startswith("pants"):      # 2: covered by the skirt; the far mesh draws it in
            mw, turn = o.matrix_world, o.matrix_world.to_3x3()
            for p in me.polygons:
                n = (turn @ p.normal).normalized()
                if over.ray_cast(mw @ p.center + n * 1e-4, n, 0.045)[0] is not None:
                    flag[p.index] = 2
        me.attributes.new("lining", "INT", "FACE").data.foreach_set("value", flag)
        count += int((flag == 1).sum())
    return count


def tuck_under_hood(objs, reach=0.030, depth=0.012):
    """The smock's shoulders lie right under the hood and break through it when an arm is lifted: what the hood covers goes further in."""
    hood = next((o for o in objs if o.name.startswith("rag_hood_low")), None)
    o = next((o for o in objs if o.name == "shirt_low"), None)
    if hood is None or o is None:
        return 0
    over = BVHTree.FromPolygons([hood.matrix_world @ v.co for v in hood.data.vertices], [tuple(p.vertices) for p in hood.data.polygons])
    mw, turn, back = o.matrix_world, o.matrix_world.to_3x3(), o.matrix_world.inverted()
    move = {}
    for v in o.data.vertices:
        p, n = mw @ v.co, (turn @ v.normal).normalized()
        if over.ray_cast(p - n * 2e-3, n, reach)[0] is not None:
            move[v.index] = back @ (p - n * depth)
    # The scarf's windings at the sides of the neck lie inside the hood, where nobody sees them, and come out through its folds.
    scarf = next(o for o in objs if o.name.startswith("rag_scarf_low"))
    bm = bmesh.new()
    bm.from_mesh(scarf.data)
    gone = []
    for p in bm.faces:
        at = scarf.matrix_world @ p.calc_center_median()
        if abs(at.x) > 0.098 and over.ray_cast(at, Vector((math.copysign(1, at.x), 0, 0)), 0.070)[0] is not None:
            gone.append(p)
    hidden = len(gone)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(scarf.data)
    bm.free()
    # What lies under the cape of the hood is painted black by the baked shadow. It takes the hood's outer colour, so that a deep fold shows no hole.
    me, hw = hood.data, hood.matrix_world
    uv, lined = me.uv_layers["atlas"].data, me.attributes["lining"].data
    pts = [hw @ v.co for v in me.vertices]
    def inside(p):                                   # also where the layers lie too far apart for mark_linings
        c, n = hw @ p.center, hw.to_3x3() @ p.normal
        return lined[p.index].value or n.dot(Vector((c.x, c.y + 0.03, 0)).normalized()) < -0.15
    outer = [p for p in me.polygons if not inside(p)]
    tree = BVHTree.FromPolygons(pts, [tuple(p.vertices) for p in outer])
    painted = 0
    for ob, faces in ((hood, [p for p in me.polygons if inside(p) and (hw @ p.center).z < 1.68]),
                      (o, [p for p in o.data.polygons if all(i in move for i in p.vertices)])):
        layer, new = ob.data.uv_layers["atlas"].data, {}
        for p in faces:
            at, _, k, _ = tree.find_nearest(ob.matrix_world @ p.center, 0.060)
            if at is None:
                continue
            q = outer[k]
            a, b, c = (pts[i] for i in q.vertices[:3])
            ua, ub, uc = (uv[i].uv.to_3d() for i in q.loop_indices[:3])
            mid = barycentric_transform(at, a, b, c, ua, ub, uc)
            for i in p.loop_indices:                 # a small patch of the outer face, whatever the size of this one
                new[i] = (mid + ((uv[q.loop_indices[(i - p.loop_start) % len(q.vertices)]].uv.to_3d() - mid) * 0.5)).to_2d()
            painted += 1
        for i, w in new.items():
            layer[i].uv = w
    for i, co in move.items():
        o.data.vertices[i].co = co
    o.data.update()
    return {"vertices": len(move), "scarf_faces_removed": hidden, "faces_with_outer_colour": painted}


def strip_linings(nodes):
    for ob in nodes:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        lay = bm.faces.layers.int.get("lining")
        if lay is not None:
            bm.normal_update()
            inner = {v: v.normal.copy() for v in bm.verts if v.link_faces and all(f[lay] == 2 for f in v.link_faces)}
            for v, n in inner.items():
                v.co -= n * 0.008
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] == 1], context="FACES")
            bm.to_mesh(ob.data)
        bm.free()


def optimize_clips():
    """Both clip files from the raw export; the manifest (written first) says which clip is in which."""
    for key, f in ANIM_FILES.items():
        node_run("scripts/optimize.ts", RAW / f"{NAME}_anims.glb", ANIM_EXPORT / f, "--anim-quantize", "--keep-keys",
                 "--clips-of", f"{ANIM_EXPORT / 'manifest.json'}:{key}")


def optimize_all(report):
    exp = C.EXPORT
    exp.mkdir(parents=True, exist_ok=True)
    opt = "scripts/optimize.ts"
    r0 = node_run(opt, RAW / f"{NAME}_lod0.glb", exp / f"{NAME}_lod0.glb", "--tex", "2048", "--normal-rdo", 5,
                  *((() if C.OUTFIT.get("class") else ("--set-tex", "skin=1024")) if C.REBEL else ("--normal-tex", "gear=1024" if C.IRON else "cloth=1024,gear=1024")),   # a covered face
                 
                  "--color-quality", 135, "--orm-quality", 140)   # 0.8.0: colour and the face at 2K, cloth and gear relief at 1K: first download under 6.5 MB
    # LOD1: find the ratio that lands under the budget, on the plain (--raw) variant first.
    ratio, err, lod1 = 0.34, 0.01, None
    src = RAW / f"{NAME}_{'far' if C.REBEL else 'lod0'}.glb"
    for _ in range(6):
        r = node_run(opt, src, RAW / f"{NAME}_lod1_review.glb", "--raw", "--tex", LOD1_TEX,
                     "--simplify", ratio, "--simplify-error", err)
        lod1 = tris_of(r.stdout)[1]
        if lod1 is not None and lod1 <= LOD1_TRIS:
            break
        ratio, err = ratio * 0.8, err * 1.4
    # 0.5.0: LOD1 has no normal maps (below ~270 px they add little); that pays for the stage 05 maps
    node_run(opt, src, exp / f"{NAME}_lod1.glb", "--tex", LOD1_TEX, "--drop-normals",
             "--simplify", ratio, "--simplify-error", err)
    (exp / f"{NAME}_anims.glb").unlink(missing_ok=True)       # before contract 0.9 the clips shipped here
    if IS_REFERENCE:
        optimize_clips()
    report["lod_triangles"] = {"lod0": tris_of(r0.stdout)[1], "lod1": lod1}
    report["lod1_simplify"] = {"ratio": round(ratio, 3), "error": round(err, 4)}
    report["files_kb"] = {p.name: round(p.stat().st_size / 1024) for p in sorted(exp.glob("*.glb"))}
    if IS_REFERENCE:
        report["files_kb"].update({f: round((ANIM_EXPORT / f).stat().st_size / 1024) for f in ANIM_FILES.values()})


# ------------------------------------------------------------------ 6. manifest
def class_clips():
    """Clip fields and weapon pairings from the 08 to 08p reports (reference character only)."""
    anim = json.loads((C.RENDERS / "08_anim_report.json").read_text())["clips"]
    clips = []
    for name in ("idle", "walk", "run"):
        c = {"name": name, "loop": True}
        if "reference_speed" in anim[name]:
            c["referenceSpeed"] = anim[name]["reference_speed"]
            c["markers"] = anim[name]["markers"]
        clips.append(c)
    wpath = C.RENDERS / "08b_weapon_anim_report.json"
    weapon = json.loads(wpath.read_text()) if wpath.exists() else {"clips": {}, "pairings": []}
    for name, w in weapon["clips"].items():
        c = {"name": name, "loop": w["loop"]}
        if w["markers"]:
            c["markers"] = [{"name": n, "time": round(t, 3)} for n, t in sorted(w["markers"].items(), key=lambda x: x[1])]
        clips.append(c)
    motion = {}
    for stage in ("08c_motion", "08d_motion", "08e_locomotion", "08f_vehicle", "08g_revive", "08h_prone", "08i_getup", "08j_launchers", "08k_pistol_prone", "08l_tools", "08m_prone_throw", "08n_parachute", "08o_pack_throw", "08p_grenade_take", "08r_rappel", "08s_downed_pistol", "08u_leg_take", "08t_grapple", "08w_swim", "08v_window_vault", "08x_prone_tools"):   # 08c: turns, jump/fall/land, downed, hits;
        # 08d: traversal, crouch; 08e: sprint, backward, sideways, ready_light; 08f: vehicle; 08g: revive; 08h: prone; 08i: getting up; 08j: launchers; 08k: pistol prone; 08l: tools; 08m: grenade throw lying down; 08n: parachute; 08o: pack throw; 08p: grenade_throw again, in place of 08b's; 08r: down a rope; 08s: pistol when downed; 08u: tools from the leg; 08t: up a rope; 08w: swimming; 08v: in through a window; 08x: tools, stowing and binoculars lying down
        mpath = C.RENDERS / f"{stage}_report.json"
        if not mpath.exists():
            raise SystemExit(f"{mpath.name} is missing: without it the clips of that stage would be left out of the package. Run the stage, or copy the report from where it was run.")
        rep = json.loads(mpath.read_text())
        motion.update(rep["clips"])
        weapon["pairings"] += rep.get("pairings", [])
        for pr in weapon["pairings"]:
            pr["versions"] = rep.get("versions", {}).get(pr["with"], pr["versions"])
    clips = [c for c in clips if c["name"] not in motion]      # a later stage made it again
    for name, d in motion.items():
        c = {"name": name, "loop": d["loop"]}
        meta = d.get("meta", {})
        if meta.get("additive"):
            c["additive"] = True
            c["referenceFrame"] = meta.get("referenceFrame", 0)
        if "turnDeg" in meta:
            c["turnDeg"] = meta["turnDeg"]
        if meta.get("holdLastFrame"):
            c["holdLastFrame"] = True
        for k in ("referenceSpeed", "moveDirection", "travel", "traversal", "stairs", "startPose", "blendIn", "vehicle", "workPoint", "nodeTracks", "handItem", "placed", "held", "surface", "pivot", "edge", "canopy", "rootPath", "ropeAhead", "ropeLeft", "ropePull", "ropeGrip", "wallAhead", "climbSpeed", "sideSpeed", "aimDirection", "sillAbove", "windowLeft", "edgeAbove", "edgeAhead"):   # contract section 8
            if k in meta:
                c[k] = meta[k]
        if meta.get("pairedWith"):                 # a motion clip played with a weapon in hand
            for pr in weapon["pairings"]:
                if pr["with"] in (meta["pairedWith"], *meta.get("alsoWith", [])) and name not in pr["clips"]:
                    pr["clips"].append(name)
        if d["markers"]:
            c["markers"] = [{"name": mk["name"], "time": round(mk["time"], 3)} for mk in d["markers"]]
        clips.append(c)
    later = tuple(C.BODY["animations"]["laterClips"])        # by the start of the name
    for i, c in enumerate(clips):
        clips[i] = {"name": c["name"], "file": "animationsLater" if c["name"].startswith(later) else "animations", **c}
    return clips, weapon["pairings"]


def manifest(rig, report, nodes):
    bones = [b.name for b in rig.data.bones]
    sockets = [b for b in bones if b.startswith("socket_")]
    side = lambda s, pre: [b for b in bones if b.endswith(f"_{s}") and b.startswith(pre)]  # noqa: E731
    arm = ("clavicle", "upperarm", "lowerarm", "hand", "helper_deltoid", "helper_elbow", "thumb", "index",
           "middle", "ring", "pinky")
    leg = ("thigh", "calf", "foot", "ball", "helper_glute", "helper_knee")
    if IS_REFERENCE:
        clips, pairings = class_clips()
    else:
        # The class clips and sockets are the reference character's: so are the tested pairings.
        ref = C.REPO / "art" / "characters" / C.BODY["reference_character"] / "export" / "manifest.json"
        if not ref.exists():
            raise SystemExit(f"export the {CLASS} reference character first: {ref.relative_to(C.REPO)} is missing")
        clips, pairings = [], json.loads(ref.read_text())["pairings"]
    m = {
        "manifestVersion": 1,
        "id": f"character.{NAME}",
        "type": "character",
        "version": VERSION,
        "bodyClass": CLASS,
        "template": C.TEMPLATE_REF,
        "animations": {"id": ANIM_ID, "versions": f"^{ANIM_VERSION}"},
        "files": {"lods": [{"level": 0, "file": f"{NAME}_lod0.glb", "screenHeightMin": 0.25},
                           {"level": 1, "file": f"{NAME}_lod1.glb"}],
                  "ragdoll": f"{NAME}_ragdoll.json"},
        "skeleton": {"root": "root", "boneCount": len(bones)},
        "sockets": sockets,
        "meshNodes": [n for n in ("body", "hair", "hair_helmet", "clothing", "gear", "helmet", "headset") if n in nodes],
        "defaultHidden": [n for n in ("hair",) if n in nodes and "hair_helmet" in nodes],      # a bare head shows its hair
        "removable": [{"node": n, "bone": "head", "socket": "socket_head",
                       **({"hairWhenWorn": "hair_helmet", "hairWhenRemoved": "hair"} if n == "helmet" and "hair" in nodes else {})}
                      for n in ("helmet", "headset") if n in nodes],
        "hitRegions": {
            "head": ["head", "neck_01"],
            "torso": ["pelvis", "spine_01", "spine_02", "spine_03"],
            **{f"arm_{s}": [b for p in arm for b in side(s, p)] for s in ("l", "r")},
            **{f"leg_{s}": [b for p in leg for b in side(s, p)] for s in ("l", "r")},
        },
        "pairings": pairings,
        "provenance": {
            "sources": ["MPFB 2.0.18 / MakeHuman system assets (CC0): base body, eyes, eyebrows, eyelashes, "
                        "hair, skin texture", "Everything else authored in this repo by script"],
            "license": "Original work of this project; MakeHuman-derived data is CC0",
            "authoredWith": f"Blender {bpy.app.version_string}",
        },
        "notes": " ".join(f'{e["version"]}: {e["notes"]}' for e in C.CHARACTER["package"]["changelog"]),
    }
    (C.EXPORT / "manifest.json").write_text(json.dumps(m, indent=2) + "\n")
    if IS_REFERENCE:
        animations_manifest(bones, clips)
    report["clips"] = len(clips)
    report["bone_count"] = len(bones)
    report["deform_bones"] = sum(1 for b in rig.data.bones if b.use_deform)
    report["sockets"] = sockets


def animations_manifest(bones, clips):
    a = {
        "manifestVersion": 1,
        "id": ANIM_ID,
        "type": "animations",
        "version": ANIM_VERSION,
        "bodyClass": CLASS,
        "template": C.TEMPLATE_REF,
        "builtFrom": f"character.{NAME}@{VERSION}",
        "files": ANIM_FILES,
        "skeleton": {"root": "root", "boneCount": len(bones)},
        "clips": clips,
        "provenance": {
            "sources": ["Keyframed and solved in this repo by script (humanoid template stages 08 to 08w) "
                        f"on the {CLASS} skeleton"],
            "license": "Original work of this project",
            "authoredWith": f"Blender {bpy.app.version_string}",
        },
        "notes": " ".join(f'{e["version"]}: {e["notes"]}' for e in C.BODY["animations"]["changelog"]),
    }
    ANIM_EXPORT.mkdir(parents=True, exist_ok=True)
    (ANIM_EXPORT / "manifest.json").write_text(json.dumps(a, indent=2) + "\n")


def repair(path, m, pairings):
    """Bring a published manifest's pairings up to date; everything else in it stays."""
    old = {p["with"]: p for p in m["pairings"]}
    changed = [p["with"] for p in pairings if p["with"] not in old or p["versions"] != old[p["with"]]["versions"]
               or set(p["clips"]) != set(old[p["with"]]["clips"])]
    if not changed:
        return
    if m["version"] == VERSION:
        raise SystemExit(f"CLIPS_ONLY: the pairings of {changed} change: raise the package version in character.json")
    m["pairings"] = [{**old.get(p["with"], {}), **p} for p in pairings]
    m["version"] = VERSION
    m["animations"]["versions"] = f"^{ANIM_VERSION}"
    m["notes"] = " ".join(f'{e["version"]}: {e["notes"]}' for e in C.CHARACTER["package"]["changelog"])
    path.write_text(json.dumps(m, indent=2) + "\n")
    C.log("character manifest", VERSION, "pairings of", changed)


def clips_only():
    """CLIPS_ONLY=1 (reference character): export the class animation package and nothing else. The
    character's meshes, textures and manifest stay as they are, so its other sources need not be here.
    Only the pairings' clip lists follow in the character's manifest, with the version and changelog of
    character.json, when a clip is played with a weapon: give the character a new version there first.
    A character that is not the reference only takes over the reference's pairings, in the same way."""
    now = C.EXPORT / "manifest.json"
    m = json.loads(now.read_text())
    if not IS_REFERENCE:
        ref = C.REPO / "art" / "characters" / C.BODY["reference_character"] / "export" / "manifest.json"
        repair(now, m, json.loads(ref.read_text())["pairings"])
        return
    C.load_stage(C.animated_stage())
    rig = bpy.data.objects["rig"]
    strip_rig(rig)
    RAW.mkdir(parents=True, exist_ok=True)
    gltf(RAW / f"{NAME}_anims.glb", [rig], animations=True)
    clips, pairings = class_clips()
    repair(now, m, pairings)
    animations_manifest([b.name for b in rig.data.bones], clips)
    optimize_clips()
    C.log("clips only:", len(clips), "clips,", {f: round((ANIM_EXPORT / f).stat().st_size / 1024) for f in ANIM_FILES.values()}, "KB")


# ------------------------------------------------------------------ 7. review renders
def review_renders(report):
    C.empty_scene()
    bpy.ops.import_scene.gltf(filepath=str(RAW / f"{NAME}_lod0.glb"))
    lod0 = list(bpy.context.selected_objects)
    bpy.ops.import_scene.gltf(filepath=str(RAW / f"{NAME}_lod1_review.glb"))
    lod1 = list(bpy.context.selected_objects)
    ref = C.BODY["reference_character"]
    raw_anims = RAW / f"{NAME}_anims.glb" if IS_REFERENCE else \
        C.REPO / "art" / "characters" / ref / "source" / "export_raw" / f"{ref}_anims.glb"
    anim_objs = []
    if raw_anims.exists():                          # absent for a non-reference character until the reference is built
        bpy.ops.import_scene.gltf(filepath=str(raw_anims))
        anim_objs = list(bpy.context.selected_objects)
    acts = {a.name: a for a in bpy.data.actions}
    report["reimport"] = {"lod0_objects": sorted(o.name for o in lod0 if o.type == "MESH"),
                          "lod1_objects": sorted(o.name for o in lod1 if o.type == "MESH"),
                          "actions": sorted(acts)}
    for o in anim_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    rigs = []
    for objs, x in ((lod0, -0.6), (lod1, 0.6)):
        root = next(o for o in objs if o.parent is None)
        root.location.x += x
        rigs.append(next(o for o in objs if o.type == "ARMATURE"))
        for o in objs:
            if o.type == "MESH" and C.OUTFIT.get("head") != "bare" and o.name.startswith("hair") and "helmet" not in o.name:
                o.hide_render = True
    paths = C.render_views(f"{PASS}_lods_rest", views=("front", "back"), res=(1200, 1080))
    paths += C.render_views(f"{PASS}_lods_rest", views=("three_quarter",), res=(1200, 1080))
    walk = next((a for n, a in acts.items() if n.startswith("walk")), None)
    if walk:
        for r in rigs:
            r.animation_data_create()
            r.animation_data.action = walk
            if getattr(walk, "slots", None):
                r.animation_data.action_slot = walk.slots[0]
        bpy.context.scene.frame_set(8)
        paths += C.render_views(f"{PASS}_lods_walk_f8", views=("front", "three_quarter"), res=(1200, 1080))
    C.contact_sheet(paths, f"{PASS}_lods")
    for p in paths:
        p.unlink()
    # Triangles per node in each LOD: nothing may vanish in LOD1 (e.g. the headset boom).
    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)  # noqa: E731
    report["node_triangles"] = {
        lod: {o.name.split(".")[0]: tri(o) for o in objs if o.type == "MESH"} for lod, objs in (("lod0", lod0), ("lod1", lod1))}
    # Detail renders at a readable size: LOD1 alone (walk), then head close-ups of both LODs.
    def only(objs):
        for o in lod0 + lod1:
            if o.type == "MESH" and not (C.OUTFIT.get("head") != "bare" and o.name.startswith("hair") and "helmet" not in o.name):
                o.hide_render = o not in objs
    only(lod1)
    detail = C.render_views(f"{PASS}_lod1_walk_f8", views=("front", "three_quarter", "left"), res=(700, 1080),
                            target_x=0.6)
    for objs, x, tag in ((lod0, -0.6, "lod0"), (lod1, 0.6, "lod1")):
        only(objs)
        detail += C.render_views(f"{PASS}_{tag}_head", views=("front", "three_quarter"), res=(700, 700),
                                 frame=(1.42, 1.98), target_x=x)
        detail += C.render_views(f"{PASS}_{tag}_hands", views=("front",), res=(1000, 700),
                                 frame=(0.62, 1.12), target_x=x)
    C.contact_sheet(detail, f"{PASS}_detail")
    for p in detail:
        p.unlink()


# ------------------------------------------------------------------ main
def main():
    if os.environ.get("CLIPS_ONLY"):
        clips_only()
        return
    # The last animation stage: 08b adds the weapon clips to 08's locomotion, 08c and 08d the motion clips.
    C.load_stage(C.animated_stage())
    report = {"stage": "09_lod_export", "pass": PASS, "version": VERSION}
    rig = bpy.data.objects["rig"]
    objs = shipped()
    report["shipped_meshes"] = len(objs)
    for o in objs:
        o.hide_render = False                       # the bake and the exporter see every variant
    imgs, orms, cover = {}, {}, {}
    for s in C.SETS:
        st = stage05(s)
        if st:
            imgs[s], orms[s] = st["basecolor"], st["orm"]
            C.log("stage 05 maps", s)
        else:
            imgs[s], cover[s] = bake_set(s, [o for o in objs if tex_set(o.name) == s])
            orms[s] = None
            C.log("baked placeholder", s, "coverage", cover[s])
    report["basecolor_uv_coverage"] = cover
    report["textures"] = "stage 05" if all(orms.values()) else "placeholder"
    mats = {s: export_material(s, imgs[s], orms[s]) for s in imgs}
    report["removed_control_bones"] = len(strip_rig(rig))
    rag = ragdoll(rig)
    C.EXPORT.mkdir(parents=True, exist_ok=True)
    (C.EXPORT / f"{NAME}_ragdoll.json").write_text(json.dumps(rag, indent=1) + "\n")
    report["ragdoll"] = {"bodies": len(rag["bodies"]), "joints": len(rag["joints"]),
                         "shapes": {b["name"]: b.get("radius", b.get("halfExtents")) for b in rag["bodies"]}}
    if C.REBEL:
        report["lining_faces"] = mark_linings(objs)
        report["tucked_under_hood"] = tuck_under_hood(objs)
    elif C.OUTFIT.get("class") in ("support", "engineer", "recon"):
        report["hidden_triangles_removed"] = drop_hidden(objs)
    nodes = build_nodes(objs, mats)
    report["mesh_nodes"] = {n: o.data.materials[0].name for n, o in nodes.items()}
    RAW.mkdir(parents=True, exist_ok=True)
    gltf(RAW / f"{NAME}_lod0.glb", [rig, *nodes.values()], animations=False)
    if IS_REFERENCE:
        gltf(RAW / f"{NAME}_anims.glb", [rig], animations=True)
    C.save_stage("09_lod_export")
    manifest(rig, report, nodes)
    if C.REBEL:
        strip_linings(nodes.values())
        gltf(RAW / f"{NAME}_far.glb", [rig, *nodes.values()], animations=False)
    optimize_all(report)
    v = node_run("scripts/validate.ts")
    report["validate"] = v.stdout.strip().splitlines()[-1] if v.stdout.strip() else v.stderr[-500:]
    report["validate_issues"] = [ln for ln in v.stdout.splitlines() if ln.startswith(("\x1b[31mERROR", "\x1b[33mWARN"))]
    C.write_report("09_lod_export_report", report)
    review_renders(report)
    C.write_report("09_lod_export_report", report)


if __name__ == "__main__":
    main()
