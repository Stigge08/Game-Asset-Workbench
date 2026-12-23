"""Vehicle stage 08: materials, LODs and the runtime package.

blender -b source/<name>_uv.blend --python scripts/export.py -- <asset dir> [preview]
Writes source/<name>_final.blend, export/<name>_lod0..2.glb, export/<name>_<scheme>.glb (paint schemes) and the
manifest. LODs drop parts too small to see, then simplify on the same rig and the same texture sheets.
`preview` stops after the .blend, for renders.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh
import bpy
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
import numpy as np
import vehicle_lib as VL

args = sys.argv[sys.argv.index("--") + 1:]
ASSET = Path(args[0]).resolve()
SPEC = VL.load_spec(ASSET)
NAME, REPO = SPEC["name"], ASSET.parents[2]
TEX, EXP, SRC = ASSET / "textures_master", ASSET / "export", ASSET / "source"
o, arm = bpy.data.objects[NAME], bpy.data.objects[f"{NAME}_rig"]
me = o.data
parts, zones, keys = list(me["parts"]), list(me["zones"]), list(me["keys"])
schemes = list(SPEC["schemes"])
GLTF = "glTF Material Output"
if GLTF not in bpy.data.node_groups:
    g = bpy.data.node_groups.new(GLTF, "ShaderNodeTree")
    g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")


def image(name, colour):
    im = bpy.data.images.load(str(TEX / f"{name}.png"), check_existing=True)
    im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    return im


def surface(m, atlas, scheme, normal=True):
    """Base colour, packed ORM and normal map on one material."""
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, b, col, orm, sep, occ = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexImage", "ShaderNodeTexImage", "ShaderNodeSeparateColor", "ShaderNodeGroup"))
    nt.links.new(b.outputs[0], out.inputs[0])
    col.name, col.image, orm.image = "base", image(f"{atlas}_{scheme}", True), image(f"{atlas}_orm", False)
    occ.node_tree = bpy.data.node_groups[GLTF]
    nt.links.new(col.outputs[0], b.inputs["Base Color"])
    nt.links.new(orm.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], b.inputs["Roughness"])
    nt.links.new(sep.outputs[2], b.inputs["Metallic"])
    nt.links.new(sep.outputs[0], occ.inputs["Occlusion"])
    if normal:
        t, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap")
        t.image = image(f"{atlas}_normal", False)
        nt.links.new(t.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    return m


WRECK = SPEC.get("wreck")
while WRECK and len(me.materials) > 1:                                                     # empty slots where the glass was
    me.materials.pop(index=len(me.materials) - 1)
if not WRECK:
    bpy.data.materials[f"M_{NAME}_glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.95
mats = {k: bpy.data.materials[f"M_{NAME}_{k}"] for k in (("ext",) if WRECK else ("ext", "int"))}
for k, m in mats.items():
    surface(m, k, schemes[0])
if "Color" in me.color_attributes:
    me.color_attributes.remove(me.color_attributes["Color"])
if "preview" in args:
    bpy.ops.wm.save_as_mainfile(filepath=str(SRC / f"{NAME}_final.blend"))
    sys.exit()

bones = [g.name for g in o.vertex_groups]
pid = np.empty(len(me.polygons), int)
me.attributes["part"].data.foreach_get("value", pid)
co = np.array([v.co for v in me.vertices])
size = {}
for p in range(len(parts)):
    vs = {v for f in np.flatnonzero(pid == p) for v in me.polygons[f].vertices}
    size[p] = float(np.linalg.norm(np.ptp(co[list(vs)], axis=0))) if vs else 0.0
many = ("bolts", "nuts", "ring_bolts", "_ticks", "_needle", "board_rib", "mat_rib", "tell_", "switch_label")
UNDER = ("drum_", "lower_", "upper_", "damper", "coil", "boot", "tie", "stub", "knuckle", "steer_arm", "caliper", "cross_", "sub_", "tank_strap", "muffler_band", "ujoint", "rack", "diff_cover", "gearbox", "transfer_out", "well_top")
FAR_DROP = ("windscreen_seal", "hood_vent", "hood_latch", "cowl", "wiper", "grille_post", "can_x", "can_handle", "can_cap", "lamp_guard", "lamp_bezel", "lamp_bowl", "spot_rim", "roof_rail_post", "roof_rail_foot", "roof_rail_end",
            "winch", "lug", "bumper_stud", "bull_bar_foot", "cargo_strap", "cargo_bag_zip", "cargo_bag_grip", "cargo_box_catch", "shield_", "mount", "snorkel_slot", "snorkel_clamp", "jamb", "hood_gutter", "skid", "antenna_mount", "antenna_plate",
            "turret_ring_fixed", "bed_rail_foot", "bed_rail_mid", "board_arm", "hood_bulge", "mirror_arm", "mirror_mount", "shackle", "can_strap", "can_buckle", "can_tray", "cargo_box_rib", "cargo_box_lid", "spot_foot", "indicator_base", "marker",
            "exhaust", "propshaft", "fuel", "muffler", "brake_disc", "shaft", "spare_back", "spare_bracket", "well_f", "lamp_box", "door_fl_frame", "windscreen_frame", "grille_frame", "bed_plate", "spot", "shield_sill", "roof_rail", "bed_rail", "board_rib", "rail_", "diff", "transfer", "cargo_pad_")


def keep(p, lod):
    n = parts[p]
    if lod == 0:
        return True
    if WRECK:                                                                              # thin leftovers go first; far away only what makes the outline
        thin = ("cord_", "seat_wire", "radiator_fin", "coil_", "engine_rib", "_arm", "_post", "_hub", "_hinge", "_handle", "roof_rail_", "bed_rail_foot", "steering_spoke", "manifold", "gearbox", "rack_", "seat_joint")
        far = ("body_shell", "bed_shell", "hood_lid", "bumper_f", "bumper_r", "flare_", "well_", "cab_floor", "pillar_b", "dash", "seat_pan", "engine_block", "engine_head", "grille_frame", "grille_back", "bull_bar", "rail_", "turret_ring",
               "jerrycan", "can_r", "cargo_box_m", "brake_disc", "spare_rim", "spare_dish", "board_l", "board_r", "bulkhead", "arm_ball", "lower_fr", "flap_", "bed_rail_l", "bed_rail_r")
        if lod == 1:
            return size[p] > 0.13 and not any(k in n for k in thin)
        return n.startswith(far) or n.endswith(("_rim", "_dish")) or (n.startswith("shield_") and size[p] > 0.40) or (n.startswith("door_") and n[7:] in ("", "_plate"))
    if any(k in n for k in many) or size[p] < (0.055 if lod == 1 else 0.16):
        return False
    if lod == 1:
        small = {"engine": 0.60, "int": 0.13}.get(zones[p], 0)
        return size[p] > small and not any(k in n for k in ("seam", "vent_fin", "lamp_bowl", "bezel", "winch_drum", "board_arm", "roof_rail_foot", "bed_rail_foot", "_valve", "radio_guard", "handset_cord", "seat_rail", "belt_over", "can_handle", "can_x"))
    if zones[p] != "ext" or n.startswith(UNDER) or any(k in n for k in ("_seal", "_hinge", "_handle_post", "_handle_cup", "_valve", "_lugs", "_hub", "_cap", "_plate", "_dish_out", "_rim", "_frame")):
        return False
    return not (n.startswith(FAR_DROP) and not (n.startswith("shield_") and size[p] > 0.40))


def run(raw, out, *extra):
    r = subprocess.run(["node", str(REPO / "node_modules/tsx/dist/cli.mjs"), "scripts/optimize.ts", str(raw), str(out), *map(str, extra)], cwd=REPO, capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.returncode == 0 else r.stdout + r.stderr, flush=True)
    assert r.returncode == 0


def export(ob, path, rig=True):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    if rig:
        arm.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_def_bones=False,
                              export_influence_nb=4, export_vertex_color="NONE", export_image_format="AUTO")


BUD = [(1.0, 0, 2048), (None, 0.0056, 1024), (None, 0.03, 512)]
TARGET = (None, 32000, 6500)
if WRECK:
    BUD, TARGET = [tuple(x) for x in SPEC["lods"]["simplify"]], SPEC["lods"]["triangles"]
only = [int(a) for a in args[1:] if a.isdigit()]
if not only and "manifest" not in args:
    only = [0, 1, 2]
for lod in only:
    ob = o.copy()
    ob.data = me.copy()
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    ok = {p: keep(p, lod) for p in range(len(parts))}
    pid_of = {f: pid[f.index] for f in bm.faces}
    if lod:
        inner = {i for i, m in enumerate(me.materials) if m.name.endswith("glass_in")} if lod == 2 else set()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not ok[pid[f.index]] or f.material_index in inner], context="FACES")
    if WRECK and lod:                                                                      # the skin behind a door panel is black and would poke through once simplified: cut it out, lift the panel
        for d in ("fl", "fr", "rl", "rr"):
            panel = [f for f in bm.faces if parts[pid_of[f]] == f"door_{d}_plate"]
            vs = list({v for f in panel for v in f.verts})
            at = {v: i for i, v in enumerate(vs)}
            tree = BVHTree.FromPolygons([v.co.copy() for v in vs], [[at[v] for v in f.verts] for f in panel])
            out = Vector((1.0 if d[1] == "l" else -1.0, 0.0, 0.0))
            behind = lambda p: tree.ray_cast(p - out * 0.03, out, 0.09)[0] is not None    # noqa: E731
            gone = [f for f in bm.faces if parts[pid_of[f]] == f"door_{d}" and f.normal.dot(out) > 0.3 and behind(f.calc_center_median()) and all(behind(v.co) for v in f.verts)]
            gone += [f for f in panel if f.normal.dot(out) < -0.3]                         # and the panel's own back
            for v in vs:
                v.co += out * (0.012 if lod == 1 else 0.022)
            bmesh.ops.delete(bm, geom=gone, context="FACES")
    if lod == 2:                                                                           # no tread blocks far away: grow the plain tyre to their size
        fix = {bones[b]: co[[v.index for v in me.vertices if v.groups[0].group == b]].mean(0) for b in range(len(bones)) if bones[b].startswith("wheel_") or bones[b] == "spare_wheel"}
        dl = bm.verts.layers.deform.active
        R = SPEC["wheel"]["radius"]
        for v in bm.verts:
            n = bones[next(iter(v[dl].keys()))]
            if n in fix:
                c = fix[n]
                ax = [1, 2] if n != "spare_wheel" else [0, 2]
                d = np.array([v.co[i] for i in ax]) - c[ax]
                r = np.linalg.norm(d)
                if r > R - 0.05:
                    for i, k in zip(ax, d * min(R - 0.004, r * 1.045) / r + c[ax]):
                        v.co[i] = k
    bm.to_mesh(ob.data)
    bm.free()
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if WRECK and lod == 2:                                                                 # sheet seams stop the optimizer early, so collapse edges here first
        bpy.context.view_layer.objects.active = ob
        mod = ob.modifiers.new("far", "DECIMATE")
        mod.ratio = min(1.0, SPEC["lods"]["collapse"] / tris)
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_move_to_index(modifier="far", index=0)
            bpy.ops.object.modifier_apply(modifier="far")
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    renamed = []
    if lod:                                                                                 # own materials: smaller sheets, no normal maps
        for i, m in enumerate(ob.data.materials):
            c = m.copy()
            hold_m, m.name = m.name, f"{m.name}_source{lod}"
            c.name = hold_m                                                                 # same material names in every LOD
            renamed.append((m, c, hold_m))
            ob.data.materials[i] = c
            if m in mats.values():
                surface(c, "ext" if m is mats["ext"] else "int", schemes[0], normal=False)
            elif lod == 2:
                c.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 1.0
                c.surface_render_method = "DITHERED"
    hold = o.name
    o.name, ob.name = "hidden", NAME
    raw = SRC / f"{NAME}_lod{lod}_raw.glb"
    export(ob, raw)
    ob.name, o.name = "used", hold
    ratio = 1.0 if not lod else min(1.0, TARGET[lod] / tris)
    print(f"[lod{lod}] {tris} triangles before simplifying", flush=True)
    run(raw, EXP / f"{NAME}_lod{lod}.glb", "--tex", BUD[lod][2], "--ao-tex", BUD[lod][2] // 2, "--normal-rdo", 2, *(["--color-quality", 240, "--orm-quality", 230] if not lod else []), *(["--simplify", f"{ratio:.4f}", "--simplify-error", BUD[lod][1]] if ratio < 1 else []))
    bpy.data.objects.remove(ob)
    for m, c, n in renamed:
        c.name = f"done{lod}"
        m.name = n

# ---------------------------------------------------------------- manifest: rig record from the build, files from here
if "manifest" in args:
    import re
    base = json.loads((SRC / "manifest_base.json").read_text())
    log = (SRC / "lods.txt").read_text() if (SRC / "lods.txt").exists() else ""
    tri = {int(a): int(b) for a, b in re.findall(r"_lod(\d)\.glb .*?→ (\d+)$", log, re.M)}
    base["files"] = {"lods": [{"level": 0, "file": f"{NAME}_lod0.glb", "screenHeightMin": 0.30}, {"level": 1, "file": f"{NAME}_lod1.glb", "screenHeightMin": 0.09}, {"level": 2, "file": f"{NAME}_lod2.glb"}],
                     "paintSchemes": [{"name": schemes[0], "default": True}] + [{"name": s, "baseColor": {f"M_{NAME}_{k}": f"{NAME}_{s}_{k}.ktx2" for k in mats}} for s in schemes[1:]]}
    base["triangles"] = [tri.get(i) for i in range(3)]
    if WRECK:
        import wreck
        wreck.manifest(base, SPEC, co, [bones[v.groups[0].group] for v in me.vertices], {b.name: b.head_local.copy() for b in arm.data.bones})
    (EXP / "manifest.json").write_text(json.dumps(base, indent=2) + "\n")
    print("[manifest]", base["version"], base["triangles"], flush=True)
