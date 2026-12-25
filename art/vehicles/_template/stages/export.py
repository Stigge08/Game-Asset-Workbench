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
SHEETS = SPEC.get("texture", {}).get("sheets", ["ext"] if WRECK else ["ext", "int"])
mats = {k: bpy.data.materials[f"M_{NAME}_{k}"] for k in SHEETS}
for k, m in mats.items():
    surface(m, k, schemes[0])
blur = bpy.data.materials.get(f"M_{NAME}_blur")
if blur and (TEX / "blur.png").exists():                                                   # spinning rotor: one round picture with its own transparency
    nt, t = blur.node_tree, blur.node_tree.nodes.new("ShaderNodeTexImage")
    b = nt.nodes["Principled BSDF"]
    t.image = image("blur", True)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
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
keep = VL.own(SPEC, "lods").keep
names = list(me["key_names"]) if "key_names" in me else []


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
if "lods" in SPEC:
    BUD, TARGET = [tuple(x) for x in SPEC["lods"]["simplify"]], SPEC["lods"]["triangles"]
only = [int(a) for a in args[1:] if a.isdigit()]
if not only and "manifest" not in args:
    only = list(range(len(BUD)))
for lod in only:
    ob = o.copy()
    ob.data = me.copy()
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    ok = {p: keep(parts[p], zones[p], size[p], lod, WRECK) for p in range(len(parts))}
    pid_of = {f: pid[f.index] for f in bm.faces}
    if lod:
        inner = {i for i, m in enumerate(me.materials) if m.name.endswith("glass_in")} if lod >= 2 else set()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not ok[pid[f.index]] or f.material_index in inner], context="FACES")
    if WRECK and lod:                                                                      # the skin behind a door panel is black and would poke through once simplified: cut it out, lift the panel
        for d, side in WRECK.get("panels", {}).items():                                    # part name: 1 left, -1 right
            panel = [f for f in bm.faces if parts[pid_of[f]] == f"{d}_plate"]
            vs = list({v for f in panel for v in f.verts})
            at = {v: i for i, v in enumerate(vs)}
            tree = BVHTree.FromPolygons([v.co.copy() for v in vs], [[at[v] for v in f.verts] for f in panel])
            out = Vector((float(side), 0.0, 0.0))
            behind = lambda p: tree.ray_cast(p - out * 0.03, out, 0.09)[0] is not None    # noqa: E731
            gone = [f for f in bm.faces if parts[pid_of[f]] == d and f.normal.dot(out) > 0.3 and behind(f.calc_center_median()) and all(behind(v.co) for v in f.verts)]
            gone += [f for f in panel if f.normal.dot(out) < -0.3]                         # and the panel's own back
            for v in vs:
                v.co += out * (0.012 if lod == 1 else 0.022)
            bmesh.ops.delete(bm, geom=gone, context="FACES")
    if lod == 2 and "wheel" in SPEC:                                                       # no tread blocks far away: grow the plain tyre to their size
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
    if lod >= 3 and len(SHEETS) == 1 and not WRECK and "glass" in names:                    # panes in the distance take a dark glossy spot on the body sheet: one draw call less
        uvl, at = bm.loops.layers.uv.active, names.index("glass")
        body = next(i for i, m in enumerate(me.materials) if m is mats[SHEETS[0]])
        for f in bm.faces:
            if me.materials[f.material_index].name.endswith("_glass"):
                f.material_index = body
                for l in f.loops:
                    l[uvl].uv = ((at + 0.5) * 16 / 2048, 1 - 8 / 2048)
    bm.to_mesh(ob.data)
    bm.free()
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    collapse = SPEC.get("lods", {}).get("collapse")
    collapse = collapse[lod] if isinstance(collapse, list) else collapse if WRECK and lod == 2 else None
    if collapse and tris > collapse:                                                       # sheet seams stop the optimizer early, so collapse edges here first
        bpy.context.view_layer.objects.active = ob
        mod = ob.modifiers.new("far", "DECIMATE")
        mod.ratio = min(1.0, collapse / tris)
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_move_to_index(modifier="far", index=0)
            bpy.ops.object.modifier_apply(modifier="far")
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if collapse and "part" in ob.data.attributes:                                          # merging edges bends the shading of flat panes: make them flat again
        q = ob.data
        nor, at = np.empty(len(q.loops) * 3, np.float32), np.empty(len(q.polygons), int)
        q.corner_normals.foreach_get("vector", nor)
        q.attributes["part"].data.foreach_get("value", at)
        nor = nor.reshape(-1, 3)
        for p in q.polygons:
            if parts[at[p.index]].endswith("_glass"):
                nor[p.loop_start:p.loop_start + p.loop_total] = p.normal
        q.normals_split_custom_set(nor.tolist())
    renamed = []
    if lod:                                                                                 # own materials: smaller sheets, no normal maps
        for i, m in enumerate(ob.data.materials):
            c = m.copy()
            hold_m, m.name = m.name, f"{m.name}_source{lod}"
            c.name = hold_m                                                                 # same material names in every LOD
            renamed.append((m, c, hold_m))
            ob.data.materials[i] = c
            if m in mats.values():
                surface(c, next(k for k in mats if m is mats[k]), schemes[0], normal=False)
            elif lod >= 2 and m is not blur:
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
    if "screenHeightMin" in SPEC.get("lods", {}):
        cut = SPEC["lods"]["screenHeightMin"]
        base["files"]["lods"] = [{"level": i, "file": f"{NAME}_lod{i}.glb", **({"screenHeightMin": cut[i]} if i < len(cut) else {})} for i in range(len(BUD))]
    base["triangles"] = [tri.get(i) for i in range(len(BUD))]
    if WRECK:
        VL.own(SPEC, "wreck").manifest(base, SPEC, co, [bones[v.groups[0].group] for v in me.vertices], {b.name: b.head_local.copy() for b in arm.data.bones})
    (EXP / "manifest.json").write_text(json.dumps(base, indent=2) + "\n")
    print("[manifest]", base["version"], base["triangles"], flush=True)
