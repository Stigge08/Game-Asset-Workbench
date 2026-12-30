"""Stage 04 - UV layout and bakes for a humanoid character.

    npm run char -- <character> --stage 04

Three texture sets (asset contract section 7: 3 materials):
  skin  - body, eyes, eyebrows, eyelashes, hair and hair_helmet. MakeHuman's own UV layouts are
          kept and placed in fixed cells of the atlas; stage 05 copies their colour and alpha in.
  cloth - shirt, trousers, cuffs and pockets. Shirt and trousers keep the body-derived seams;
          pockets and cuffs are unwrapped. All islands are repacked at one texel density.
  gear  - all hard and soft gear (boots, gloves, pads, belt, pouches, carrier, helmet, headset,
          holster). Unwrapped by angle, repacked at one texel density.

Every game mesh gets a UV map named "atlas" (active and used for rendering and export).

Bakes (4K masters in textures_master/, gitignored; stage 09 downsizes to 2K KTX2):
  <set>_normal.png      tangent-space normal, high -> low (MikkTSpace, as glTF)
  <set>_ao.png          ambient occlusion on the game meshes, the whole character occluding
  <set>_curvature.png   edge sharpness from the high mesh (cloth and gear; drives wear in 05)

High -> low uses joined copies per set with a short ray distance: low and high differ only by
bevels, subdivision and cloth folds, so a tight cage keeps neighbouring parts from bleeding in.

Output: source/04_uv_bake.blend, textures_master/*.png, renders/04_*.png,
renders/04_uv_bake_report.json
"""
import math
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import skin_layout as SL  # noqa: E402
import common as C  # noqa: E402

PASS = "04c"
RES = 4096
MASTERS = C.ASSET_DIR / "textures_master"
UV = "atlas"
# Island spacing at 4K: 4 px at the 2K export, the usual minimum before mip seams show. 16 px
# left 65 % of the gear atlas empty (hundreds of small box faces, each wrapped in margin).
MARGIN_PX = 8

# Skin atlas: the cells and the face-first body layout are in skin_layout.py.
SKIN_PARTS = ("body_game", "eyes", "eyebrows", "eyelashes") if C.REBEL else ("body_game", "hair", "hair_helmet", "eyes", "eyebrows", "eyelashes")

# Parts seen up close (first person, close cameras) get more texels than the rest of the gear.
CLOSE_UP = ("gloves", "knuckle_guard", "glove_strap", "helmet", "headset", "holster",
            "shoulder_strap")       # review 04-1: straps were 2x coarser than the shirt beside them
if C.REBEL:
    CLOSE_UP = ("gloves", "knuckle_guard", "glove_strap", "helmet", "rag_wrist", "rag_scarf")
if C.IRON:
    CLOSE_UP = ("gloves", "knuckle_guard", "glove_strap", "helmet", "kit_", "bag_front")
IRON_LONG = ("bag_strap", "shoulder_strap", "helmet_band", "helmet_chinstrap", "helmet_shell")   # long pieces: few low segments lie further from the fine ones
CLOSE_UP_SCALE = 1.25 if C.TWO_SETS else 1.6                # linear UV scale before packing (2.6x the texels)

# Ray settings per set (metres): extrusion pushes the low surface out, max distance limits reach.
RAYS = {"skin": (0.004, 0.012), "cloth": (0.010, 0.030), "gear": (0.004, 0.012)}


# ------------------------------------------------------------------ sets
def sets():
    game_low = [o for o in bpy.data.collections["game_low"].objects if o.type == "MESH"]
    gear_low = [o for o in bpy.data.collections["gear_low"].objects if o.type == "MESH"]
    skin = [bpy.data.objects[n] for n in SKIN_PARTS if n != "hair_helmet" or C.OUTFIT.get("head") != "bare"]
    cloth = [o for o in game_low if o.name != "body_game"]
    gear = [o for o in gear_low if o.name != "hair_helmet"]
    if C.TWO_SETS:                                   # one set for everything worn
        return {"skin": skin, "gear": cloth + gear}
    return {"skin": skin, "cloth": cloth, "gear": gear}


def soft(o):
    """Cloth: low and high lie further apart than on hard gear, so its rays reach further."""
    if C.IRON and o.name.startswith(IRON_LONG):
        return True
    return o.name.startswith(("shirt_", "pants_", "cuffs_", "pocket_", "rag_", "rig_belt", "rig_strap", "rig_bandolier"))


def high_of(o):
    """The bake source for a game mesh (None when it has no high copy)."""
    if o.name == "body_game":
        return bpy.data.objects.get("body_baked")
    base = o.name[:-4] if o.name.endswith("_low") else o.name
    return bpy.data.objects.get(base + "_high")


# ------------------------------------------------------------------ UVs
def ensure_atlas_layer(o, copy_from=None):
    uvs = o.data.uv_layers
    lay = uvs.get(UV) or uvs.new(name=UV)
    if copy_from and copy_from in uvs and copy_from != UV:
        src = uvs[copy_from].data
        for i, d in enumerate(lay.data):
            d.uv = src[i].uv
    uvs.active = lay
    lay.active_render = True
    return lay


def edit_mode(objs):
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.object and bpy.context.object.mode != "OBJECT" else None
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")


def object_mode():
    bpy.ops.object.mode_set(mode="OBJECT")


def pin_source_uvs(objs, src="UVMap"):
    """MakeHuman textures must keep reading their own layout once "atlas" renders: give every
    unlinked image node an explicit UV Map node (review 04a: the forearm turned red, the eyes
    white, from textures sampled through the atlas)."""
    done = set()
    for o in objs:
        for m in o.data.materials:
            if not m or m.name in done or not m.node_tree:
                continue
            done.add(m.name)
            trees = [m.node_tree] + [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]
            for nt in trees:
                for n in [n for n in nt.nodes if n.type == "TEX_IMAGE" and not n.inputs["Vector"].links]:
                    uvn = nt.nodes.new("ShaderNodeUVMap")
                    uvn.uv_map = src
                    nt.links.new(uvn.outputs["UV"], n.inputs["Vector"])


def layout_skin(objs):
    """Lay out the skin set (skin_layout.py); stage 05 bakes colour and alpha across from UVMap."""
    pin_source_uvs(objs)
    info = {}
    for o in objs:
        src = o.data.uv_layers.active.name if o.data.uv_layers.active.name != UV else "UVMap"
        lay = ensure_atlas_layer(o, copy_from=src)
        if o.name == "body_game":
            info = SL.layout_body(o, UV)
        elif o.name in ("hair", "hair_helmet", "eyebrows"):
            SL.place_strips(o, UV, SL.HAIR)
        else:
            SL.place(o, UV, SL.EYES if o.name == "eyes" else SL.LASHES)
        o.data.uv_layers[src].active_render = False
        lay = o.data.uv_layers[UV]
        o.data.uv_layers.active = lay
        lay.active_render = True
    return info


def scale_uvs(o, f):
    lay = o.data.uv_layers[UV].data
    for d in lay:
        d.uv = d.uv * f


def layout_unwrapped(objs, keep_seams=(), boost=()):
    """Unwrap (except keep_seams objects, which keep their own islands), then repack all islands
    of the set at one texel density."""
    margin = MARGIN_PX / RES
    fresh = [o for o in objs if o.name not in keep_seams]
    for o in objs:
        ensure_atlas_layer(o, copy_from=None if o.name not in keep_seams else o.data.uv_layers[0].name)
    keep = [o for o in objs if o.name in keep_seams]
    if keep:
        # Review 04-1: MakeHuman's layout is uneven inside one island (sleeves and collar coarse)
        # and the two big islands packed poorly. Keep its seams, split at the centre line, and
        # re-unwrap angle-based so every island has one density.
        for o in keep:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            uv = bm.loops.layers.uv[UV]
            for e in bm.edges:
                if not e.is_manifold:
                    continue
                f0, f1 = e.link_faces
                if f0.calc_center_median().x * f1.calc_center_median().x < 0:
                    e.seam = True                       # centre front and back
                    continue
                for v in e.verts:                       # existing UV island boundary
                    l0 = next(l for l in f0.loops if l.vert == v)
                    l1 = next(l for l in f1.loops if l.vert == v)
                    if (l0[uv].uv - l1[uv].uv).length > 1e-5:
                        e.seam = True
            bm.to_mesh(o.data)
            bm.free()
        edit_mode(keep)
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=margin)
        object_mode()
    if fresh:
        edit_mode(fresh)
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
        object_mode()
    edit_mode(objs)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    object_mode()
    for o in objs:
        if o.name.startswith(boost):
            scale_uvs(o, CLOSE_UP_SCALE * (2.0 if o.name.startswith("helmet_packtop") else 1.0))       # small print
    edit_mode(objs)
    bpy.ops.uv.select_all(action="SELECT")
    # Concave packing fills the gaps between irregular islands (bounding boxes left 65 % empty).
    bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method="CONCAVE")
    object_mode()


def uv_stats(objs):
    """UV coverage of 0..1 and texel density at the 2K export (pixels per metre)."""
    uv_area = surf = 0.0
    for o in objs:
        me = o.data
        lay = me.uv_layers[UV].data
        mw = o.matrix_world
        for p in me.polygons:
            pts = [lay[li].uv for li in p.loop_indices]
            a = 0.0
            for i in range(1, len(pts) - 1):
                e1, e2 = pts[i] - pts[0], pts[i + 1] - pts[0]
                a += abs(e1.x * e2.y - e1.y * e2.x) / 2
            uv_area += a
            surf += p.area * (mw.to_scale().x ** 2)
    density = 2048 * math.sqrt(uv_area / surf) if surf else 0.0
    return {"uv_coverage": round(uv_area, 3), "surface_m2": round(surf, 3), "px_per_m_at_2k": round(density)}


def density_of(objs, prefix):
    sel = [o for o in objs if o.name.startswith(prefix)]
    return uv_stats(sel)["px_per_m_at_2k"] if sel else None


# ------------------------------------------------------------------ bake helpers
def setup_cycles():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        types = [i[0] for i in prefs.get_device_types(bpy.context)]
        prefs.compute_device_type = next(t for t in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI") if t in types)
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != "CPU"
        if not any(d.use for d in prefs.devices):
            raise RuntimeError("no GPU device")
        scene.cycles.device = "GPU"
    except Exception as e:  # noqa: BLE001  (CPU fallback is fine, only slower)
        C.log("GPU setup failed, baking on CPU:", e)
    scene.cycles.samples = 64
    scene.render.bake.margin = MARGIN_PX // 2
    scene.render.bake.margin_type = "EXTEND"
    # Per-part bakes add into one shared image: never clear it between bakes.
    scene.render.bake.use_clear = False


def evaluated_copy(o, name):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(o.matrix_world)
    for lay in [l for l in me.uv_layers if l.name != UV]:
        me.uv_layers.remove(lay)
    cp = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(cp)
    return cp


def joined(objs, name, keep_uv=True):
    """One temporary mesh from evaluated copies (world space)."""
    bm = bmesh.new()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(o.matrix_world)
        if keep_uv:
            for lay in [l for l in me.uv_layers if l.name != UV]:
                me.uv_layers.remove(lay)
        else:
            while me.uv_layers:
                me.uv_layers.remove(me.uv_layers[0])
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if keep_uv and me.uv_layers:
        me.uv_layers[0].name = UV
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def bake_material(name, image, emit_from=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    nt.nodes.active = tex
    if emit_from == "pointiness":
        bsdf = nt.nodes.get("Principled BSDF")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.40, 0.60
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(geo.outputs["Pointiness"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], em.inputs["Color"])
        out = nt.nodes.get("Material Output")
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        if bsdf:
            nt.nodes.remove(bsdf)
    return m


# Template 1.5: which high-poly detail a texel shows (webbing, hardware, hook-and-loop), so stage 05
# can colour straps, zips and patches that exist only in the bake source.
DETAIL_ID = {"M_webbing": 0.25, "M_hardware": 0.50, "M_patch": 0.75}


def id_materials(obj, image):
    for sl in obj.material_slots:
        key = f"_bake_id_{DETAIL_ID.get(sl.material.name if sl.material else '', 0.0)}"
        m = bpy.data.materials.get(key)
        if m is None:
            m = bpy.data.materials.new(key)
            m.use_nodes = True
            nt = m.node_tree
            em = nt.nodes.new("ShaderNodeEmission")
            v = float(key.rsplit("_", 1)[1])
            em.inputs["Color"].default_value = (v, v, v, 1.0)
            nt.links.new(em.outputs["Emission"], nt.nodes.get("Material Output").inputs["Surface"])
        sl.material = m


def new_image(name, colour=(0.5, 0.5, 1.0, 1.0), non_color=True):
    """A file-backed image. A generated image is regenerated blank between bakes, so per-part
    bakes into one image erased each other (first 04a run); a file image keeps its buffer."""
    img = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=False)
    img.generated_color = colour
    path = save_image(img, name)
    img.filepath = str(path)
    img.source = "FILE"
    img.reload()
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    return img


def save_image(img, name):
    MASTERS.mkdir(parents=True, exist_ok=True)
    path = MASTERS / f"{name}.png"
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    return path


def check_filled(img, name):
    """Share of pixels that differ from the blank fill: catches bakes that wrote nothing."""
    import numpy as np
    px = np.array(img.pixels[:], dtype=np.float32).reshape(-1, 4)[:, :3]
    blank = np.array(img.generated_color[:3], dtype=np.float32)
    return round(float((np.abs(px - blank).max(axis=1) > 0.02).mean()), 3)


def fill_misses(normal, curvature=None):
    """Texels whose ray found no surface are black or face inwards: they show as dark blotches. Make them
    flat, with neutral curvature. Returns their share."""
    import numpy as np
    px = np.array(normal.pixels[:], dtype=np.float32).reshape(-1, 4)
    n = px[:, :3] * 2 - 1
    bad = (n[:, 2] < 0.05) | (np.abs(np.linalg.norm(n, axis=1) - 1) > 0.2)
    px[bad, :3] = (0.5, 0.5, 1.0)
    normal.pixels.foreach_set(px.ravel())
    if curvature is not None:
        cv = np.array(curvature.pixels[:], dtype=np.float32).reshape(-1, 4)
        cv[bad, :3] = 0.5
        curvature.pixels.foreach_set(cv.ravel())
    return round(float(bad.mean()), 4)


def only_visible(objs):
    keep = set(objs)
    for o in bpy.context.scene.objects:
        o.hide_render = o not in keep
        o.hide_set(o not in keep)


def bake(kind, target, sources=(), extrusion=0.0, max_ray=0.0):
    bpy.ops.object.select_all(action="DESELECT")
    for s in sources:
        s.select_set(True)
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    b = bpy.context.scene.render.bake
    b.use_selected_to_active = bool(sources)
    b.cage_extrusion = extrusion
    b.max_ray_distance = max_ray
    if kind == "NORMAL":
        b.normal_space = "TANGENT"
        bpy.context.scene.cycles.samples = 4
    elif kind == "AO":
        bpy.context.scene.cycles.samples = 64
    else:
        bpy.context.scene.cycles.samples = 4
    t = time.time()
    bpy.ops.object.bake(type=kind)
    return round(time.time() - t, 1)


# ------------------------------------------------------------------ previews
def preview_materials(images_by_set, set_objs):
    """Add the baked normal and AO to every preview material of a set (atlas UVs)."""
    done = set()
    for set_name, objs in set_objs.items():
        imgs = images_by_set.get(set_name, {})
        for o in objs:
            for m in o.data.materials:
                if not m or m.name in done or not m.use_nodes:
                    continue
                done.add(m.name)
                nt = m.node_tree
                bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf is None:
                    continue
                uvn = nt.nodes.new("ShaderNodeUVMap")
                uvn.uv_map = UV
                if "normal" in imgs and not bsdf.inputs["Normal"].links:
                    tex = nt.nodes.new("ShaderNodeTexImage")
                    tex.image = imgs["normal"]
                    nm = nt.nodes.new("ShaderNodeNormalMap")
                    nm.uv_map = UV
                    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
                    nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
                    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
                if "ao" in imgs:
                    tex = nt.nodes.new("ShaderNodeTexImage")
                    tex.image = imgs["ao"]
                    mul = nt.nodes.new("ShaderNodeMix")
                    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
                    mul.inputs["Factor"].default_value = 1.0
                    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
                    base = bsdf.inputs["Base Color"]
                    if base.links:
                        nt.links.new(base.links[0].from_socket, mul.inputs[6])
                    else:
                        mul.inputs[6].default_value = base.default_value
                    nt.links.new(tex.outputs["Color"], mul.inputs[7])
                    nt.links.new(mul.outputs[2], base)


def checker_render(all_objs):
    grid = bpy.data.images.new("uv_grid", 1024, 1024)
    grid.generated_type = "COLOR_GRID"
    m = bpy.data.materials.new("M_uv_check")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = UV
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = grid
    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    saved = {o.name: [s.material for s in o.material_slots] for o in all_objs}
    for o in all_objs:
        for s in o.material_slots:
            s.material = m
    paths = C.render_views(f"{PASS}_uv_check", views=("front", "three_quarter", "back"), res=(960, 1080))
    C.contact_sheet(paths, f"{PASS}_uv_check_turnaround")
    paths = C.render_views(f"{PASS}_uv_check_head", views=("front", "three_quarter"), res=(700, 700),
                           frame=(1.48, 1.94))
    C.contact_sheet(paths, f"{PASS}_uv_check_head")
    for o in all_objs:
        for s, mat in zip(o.material_slots, saved[o.name]):
            s.material = mat


def atlas_sheet(paths, out_name):
    """1K previews of the baked masters side by side."""
    small = []
    for p in paths:
        img = bpy.data.images.load(str(p))
        img.scale(1024, 1024)
        sp = C.RENDERS / f"{p.stem}_1k.png"
        img.filepath_raw = str(sp)
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)
        small.append(sp)
    C.contact_sheet(small, out_name)


def far_apart(pairs, reach):
    """Group the parts so that no bake ray of one can reach another part of its group. Each bake into
    a 4K image has a fixed cost, so a group bakes in the time of one part, with the same result."""
    def bounds(*objs):
        pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        return [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
    gap = 2 * reach + 0.005
    groups = []
    for pair in sorted(pairs, key=lambda p: -max(p[0].dimensions)):
        lo, hi = bounds(*pair)
        for g in groups:
            if all(any(lo[k] > b[k] + gap or hi[k] < a[k] - gap for k in range(3)) for a, b in g[1]):
                break
        else:
            g = ([], [])
            groups.append(g)
        g[0].append(pair)
        g[1].append((lo, hi))
    return [g[0] for g in groups]


def merged(objs):
    if len(objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.hide_set(False)
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
    return objs[0]


def bake_ao(set_name, objs, lows, character_low, img):
    """AO on the game mesh, with the rest of the character as occluders. A rebel's helmet comes off in play: it is moved
    away for the bake, so it shades itself but leaves no shadow of its straps on the scarf and head."""
    off = [o for o in character_low if C.REBEL and o.name.startswith("helmet_")]
    for o in off:
        o.matrix_world.translation.x += 5.0
    bpy.context.view_layer.update()
    low_j = joined(lows, f"_bake_low_{set_name}")
    low_j.data.materials.clear()
    low_j.data.materials.append(bake_material(f"_bake_ao_{set_name}", img))
    only_visible([low_j] + [o for o in character_low if o not in objs])
    seconds = bake("AO", low_j)
    save_image(img, f"{set_name}_ao")
    me = low_j.data
    bpy.data.objects.remove(low_j)
    bpy.data.meshes.remove(me)
    for o in off:
        o.matrix_world.translation.x -= 5.0
    return seconds


NO_BAKE = ("hair", "hair_helmet", "eyes", "eyebrows", "eyelashes")


def ao_only():
    """AO_ONLY=1: bake just the AO again on the saved stage. Its UVs, normals and curvature stay as they are."""
    C.load_stage("04_uv_bake")
    S = sets()
    setup_cycles()
    character_low = S["skin"][:1] + S.get("cloth", []) + S["gear"]
    for set_name, objs in S.items():
        img = new_image(f"{set_name}_ao", (1.0, 1.0, 1.0, 1.0))
        C.log("AO", set_name, bake_ao(set_name, objs, [o for o in objs if o.name not in NO_BAKE], character_low, img), "s")
        img.buffers_free()


# ------------------------------------------------------------------ main
def main():
    if os.environ.get("AO_ONLY"):
        return ao_only()
    C.load_stage("03_gear")
    report = {"stage": "04_uv_bake", "pass": PASS, "resolution_master": RES}
    S = sets()

    # --- UVs
    layout_skin(S["skin"])
    if C.TWO_SETS:
        layout_unwrapped(S["gear"], keep_seams=("shirt_low", "pants_low"), boost=CLOSE_UP)
    else:
        layout_unwrapped(S["cloth"], keep_seams=("shirt_low", "pants_low"))
        layout_unwrapped(S["gear"], boost=CLOSE_UP)
    report["uv"] = {k: {"objects": len(v), **uv_stats(v)} for k, v in S.items()}
    report["uv"]["gear_close_up_px_per_m_at_2k"] = {p: density_of(S["gear"], p) for p in CLOSE_UP}
    C.log("uv", report["uv"])

    # --- bakes: joined copies per set
    setup_cycles()
    character_low = S["skin"][:1] + S.get("cloth", []) + S["gear"]   # occluders for AO (one hair variant)
    images = {}
    timings = {}
    for set_name, objs in S.items():
        if C.SKIN_FROM and set_name == "skin":                # the reference character's files, copied as they are
            images[set_name] = C.shared_skin()
            continue
        imgs = {}
        lows = [o for o in objs if o.name not in NO_BAKE]
        pairs = [(o, high_of(o)) for o in lows if high_of(o) is not None]
        ext, ray = RAYS[set_name]
        report.setdefault("bake_pairs", {})[set_name] = {"low": len(lows), "with_high": len(pairs)}

        # Review of the first 04a bake: a joined bake let parts pick up their neighbours (pockets
        # took the trousers' folds, pouch backs took the belt). Bake each part against its own
        # high copy instead, into the shared image (islands are spaced wider than the margin).
        if pairs:
            imgs["normal"] = new_image(f"{set_name}_normal")
            m_n = bake_material(f"_bake_n_{set_name}", imgs["normal"])
            kinds = [("NORMAL", "normal", m_n, None)]
            if set_name != "skin":
                imgs["curvature"] = new_image(f"{set_name}_curvature", (0.5, 0.5, 0.5, 1.0))
                kinds.append(("EMIT", "curvature", bake_material(f"_bake_c_t_{set_name}", imgs["curvature"]),
                              bake_material(f"_bake_c_{set_name}", imgs["curvature"], emit_from="pointiness")))
            if set_name == "gear":
                imgs["detailid"] = new_image("gear_detailid", (0.0, 0.0, 0.0, 1.0))
                m_id = bake_material("_bake_id_t", imgs["detailid"])
            t0 = time.time()
            if C.TWO_SETS and set_name == "gear":
                e2, r2 = RAYS["cloth"]
                long_ = [p for p in pairs if C.IRON and p[0].name.startswith(IRON_LONG)]      # apart from the cloth, which is smoothed
                batches = [(b, e2, r2) for b in far_apart([p for p in pairs if soft(p[0]) and p not in long_], e2 + r2)]
                batches += [(b, e2, r2) for b in far_apart(long_, e2 + r2)] if long_ else []
                batches += [(b, ext, ray) for b in far_apart([p for p in pairs if not soft(p[0])], ext + ray)]
            else:
                batches = [(b, ext, ray) for b in (far_apart(pairs, ext + ray) if set_name == "gear" else [[p] for p in pairs])]
            report.setdefault("bake_batches", {})[set_name] = len(batches)
            for k, (batch, ext, ray) in enumerate(batches):
                C.log(f"baking {set_name} {k + 1}/{len(batches)}", len(batch), "parts", round(time.time() - t0), "s")
                lo_c = merged([evaluated_copy(lo, f"_bl_{lo.name}") for lo, _ in batch])
                hi_c = merged([evaluated_copy(hi, f"_bh_{hi.name}") for _, hi in batch])
                if set_name == "cloth" or C.IRON and (ext, ray) == RAYS["cloth"] and not batch[0][0].name.startswith(IRON_LONG):
                    # Review 04-1: the sim left fine ripples and pole pinches; bake broad folds only.
                    sm = hi_c.modifiers.new("smooth", "SMOOTH")
                    sm.factor, sm.iterations = 0.5, 2        # template 1.5: 4 erased the folds of cloth_detail
                only_visible([lo_c, hi_c])
                if set_name == "gear" and any(m and m.name in DETAIL_ID for m in hi_c.data.materials):   # else it stays blank
                    id_materials(hi_c, imgs["detailid"])
                    lo_c.data.materials.clear()
                    lo_c.data.materials.append(m_id)
                    bake("EMIT", lo_c, [hi_c], ext, ray)
                for kind, _, m_target, m_source in kinds:
                    lo_c.data.materials.clear()
                    lo_c.data.materials.append(m_target)
                    if m_source is not None:
                        hi_c.data.materials.clear()
                        hi_c.data.materials.append(m_source)
                    bake(kind, lo_c, [hi_c], ext, ray)
                for ob in (lo_c, hi_c):
                    me = ob.data
                    bpy.data.objects.remove(ob)
                    bpy.data.meshes.remove(me)
            if set_name == "gear":
                save_image(imgs["detailid"], "gear_detailid")
            timings[f"{set_name}_normal_curvature"] = round(time.time() - t0, 1)
            if C.REBEL:
                report.setdefault("missed_rays", {})[set_name] = fill_misses(imgs["normal"], imgs.get("curvature"))
            for _, key, _, _ in kinds:
                report.setdefault("filled", {})[f"{set_name}_{key}"] = check_filled(imgs[key], key)
                save_image(imgs[key], f"{set_name}_{key}")
        imgs["ao"] = new_image(f"{set_name}_ao", (1.0, 1.0, 1.0, 1.0))
        timings[f"{set_name}_ao"] = bake_ao(set_name, objs, lows, character_low, imgs["ao"])
        # Free the 4K buffers once saved: nine resident masters pushed 8 GB into swap (the gear
        # AO took 18 min instead of 1.5). The previews reload them from disk.
        for img in imgs.values():
            img.buffers_free()
        images[set_name] = imgs
        C.log("baked", set_name, {k: v for k, v in timings.items() if k.startswith(set_name)})
    report["bake_seconds"] = timings

    for m in [m for m in bpy.data.materials if m.name.startswith("_bake_")]:
        bpy.data.materials.remove(m)

    # --- restore visibility: the game set with the helmet (hair_helmet), as in stage 03
    for o in bpy.context.scene.objects:
        o.hide_set(False)
    for o in bpy.context.scene.objects:
        o.hide_render = True
    shown = [o for o in character_low + S["skin"] if o.name != "hair" or "hair_helmet" not in bpy.data.objects]
    for o in shown:
        o.hide_render = False

    C.write_report("04_uv_bake_report", report)
    C.save_stage("04_uv_bake")

    # --- review renders: checker, then the bakes on the preview materials, then the atlases
    bpy.context.scene.render.engine = "BLENDER_EEVEE"
    checker_render(shown)
    # Review 04-1: close-ups of the torso, with and without the bakes, to judge their effect.
    paths = C.render_views(f"{PASS}_torso_plain", views=("front", "three_quarter"), res=(800, 800),
                           frame=(0.95, 1.65))
    C.contact_sheet(paths, f"{PASS}_torso_plain")
    preview_materials(images, S)
    paths = C.render_views(f"{PASS}_torso_baked", views=("front", "three_quarter"), res=(800, 800),
                           frame=(0.95, 1.65))
    C.contact_sheet(paths, f"{PASS}_torso_baked")
    paths = C.render_views(f"{PASS}_baked", views=("front", "three_quarter", "back"), res=(960, 1080))
    C.contact_sheet(paths, f"{PASS}_baked_turnaround")
    paths = C.render_views(f"{PASS}_baked_head", views=("front", "three_quarter"), res=(700, 700), frame=(1.48, 1.94))
    C.contact_sheet(paths, f"{PASS}_baked_head")
    for set_name in C.SETS:
        atlas_sheet([MASTERS / f"{set_name}_{k}.png" for k in ("normal", "ao", "curvature")
                     if (MASTERS / f"{set_name}_{k}.png").exists()], f"{PASS}_atlas_{set_name}")


if __name__ == "__main__":
    main()
