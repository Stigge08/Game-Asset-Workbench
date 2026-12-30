"""Plain shape of the parachute: canopy in all its states, pack and harness, with review pictures.
blender -b --factory-startup --python scripts/build.py -- <asset dir> [tag] [views,...] [character]"""
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

args = sys.argv[sys.argv.index("--") + 1:] + ["", "", "", ""]
ASSET, TAG = Path(args[0]).resolve(), args[1] or "01"
WANT, WEARER = [v for v in args[2].split(",") if v], args[3]
ROOT = ASSET.parents[2]
sys.path.insert(0, str(ASSET / "scripts"))
import canopy  # noqa: E402
import harness  # noqa: E402
import heap  # noqa: E402
import paint  # noqa: E402

W = harness.W
spec = json.loads((ASSET / "equipment.json").read_text())
for d in ("source", "renders"):
    (ASSET / d).mkdir(exist_ok=True)
TEX, SCHEME = os.environ.get("TEX"), os.environ.get("SCHEME", "olive")       # TEX=1: painted, SCHEME: whose colours
CLAY = {"top": (.21, .23, .15), "side": (.21, .23, .15), "bottom": (.17, .19, .125), "rib": (.09, .10, .07), "flap": (.19, .20, .135), "line": (.45, .44, .38), "riser": (.33, .30, .21), "toggle": (.40, .10, .05), "metal": (.42, .42, .42),
        "slider": (.13, .14, .10), "mouth": (.05, .05, .035), "pilot": (.36, .34, .26), "web": (.33, .30, .21), "pad": (.24, .22, .16), "pack": (.17, .18, .12), "pack2": (.17, .18, .12), "handle": (.42, .09, .05), "handle2": (.10, .10, .09), "bind": (.33, .30, .21)}


KIND = {"pack": "pack", "pack2": "pack", "flap": "pack", "pad": "pack", "web": "web", "bind": "web", "metal": "metal", "handle": "handle", "handle2": "handle2"}


def painted():
    """The one material, with its pictures from paint.py."""
    m = bpy.data.materials.get("M_parachute")
    if m:
        return m
    m = bpy.data.materials.new("M_parachute")
    m.use_nodes = True
    nt = m.node_tree
    colours, normal, orm = paint.make()
    out = ASSET / "textures_master"
    out.mkdir(exist_ok=True)

    def image(n, a, colour):
        i = bpy.data.images.new(n, paint.N, paint.N, alpha=False)
        i.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        if colour:
            a = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)
        i.pixels.foreach_set(np.concatenate([a, np.ones_like(a[..., :1])], -1).astype(np.float32).ravel())
        i.filepath_raw, i.file_format = str(out / f"{n}.png"), "PNG"
        i.save()
        i.pack()
        return i

    def tex(i):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = i
        return t
    base = {n: image(f"colour_{n}", a, True) for n, a in colours.items()}
    b = nt.nodes["Principled BSDF"]
    c, v, x = tex(base[SCHEME]), nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMix")
    v.layer_name = "Color"
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs["Factor"].default_value = 1
    nt.links.new(c.outputs[0], x.inputs[6])
    nt.links.new(v.outputs[0], x.inputs[7])
    nt.links.new(x.outputs[2], b.inputs["Base Color"])
    n, q = nt.nodes.new("ShaderNodeNormalMap"), nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex(image("normal", normal, False)).outputs[0], n.inputs["Color"])
    nt.links.new(n.outputs[0], b.inputs["Normal"])
    nt.links.new(tex(image("orm", orm, False)).outputs[0], q.inputs[0])
    nt.links.new(q.outputs[1], b.inputs["Roughness"])
    nt.links.new(q.outputs[2], b.inputs["Metallic"])
    return m


def lay_out(me, k):
    """Texture places for every corner."""
    uv = me.uv_layers.new(name="UVMap").data
    for poly, part in zip(me.polygons, k.part):
        vi = list(poly.vertices)
        t = [k.t[i] for i in vi]
        if None in t:                                                       # a solid piece: seen straight from the side it faces
            p = [harness.F(me.vertices[i].co) for i in vi]
            n = harness.F(poly.normal)
            a, b = [(2, 1), (2, 0), (0, 1)][int(np.argmax(np.abs(n)))] if abs(n[1]) < 0.8 else (2, 0)
            kind = KIND[part]
            if kind == "web":
                w = [q[a] for q in p], [q[b] for q in p]
                long = int(np.ptp(w[0]) < np.ptp(w[1]))                      # its length runs the longer way
                l, x = w[long], w[1 - long]
                t = [(kind, (g - min(x)) / max(1e-4, np.ptp(x)), h) for g, h in zip(x, l)]
            elif kind == "pack":
                t = [(kind, q[a] / 0.35 + 0.5 if a == 2 else (q[a] + 0.35) / 0.35, q[b]) for q in p]
            else:
                lo, hi = np.min(p, 0), np.max(p, 0)
                t = [(kind, (q[a] - lo[a]) / max(1e-4, hi[a] - lo[a]), (q[b] - lo[b]) / max(1e-4, hi[b] - lo[b])) for q in p]
        elif getattr(k, "wrap", None) and any(i in k.wrap for i in vi) and min(q[2] for q in t) == 0:
            t = [(q[0], q[1], k.wrap[max(vi)]) if q[2] == 0 else q for q in t]
        for li, q in zip(poly.loop_indices, t):
            uv[li].uv = paint.uv(part, *q)


def shade(o, k, around=()):
    """Darkness in corners and folds, and the darker cells of the canopy, as vertex colours."""
    me = o.data
    c = np.ones(len(me.vertices))
    if hasattr(k, "fill"):
        for f, p in zip(k.f, k.part):
            for i in f:
                if p == "rib":
                    c[i] = 0.45
        if hasattr(k, "dim"):                                                # on the ground: the folds it lies in
            c = np.array(k.dim)
    else:
        co, fa = [v.co.copy() for v in me.vertices], [list(p.vertices) for p in me.polygons]
        for pts, faces in around:
            n = len(co)
            co += [Vector(p) for p in pts]
            fa += [[n + i for i in f] for f in faces]
        tree, rng = BVHTree.FromPolygons(co, fa), np.random.default_rng(3)
        rays = rng.normal(size=(40, 3))
        rays = [Vector(r / np.linalg.norm(r)) for r in rays]
        for i, v in enumerate(me.vertices):
            hit = [tree.ray_cast(v.co + v.normal * 0.004, r if r.dot(v.normal) > 0 else -r, 0.14)[0] is not None for r in rays]
            c[i] = 1 - (0.42 if k.empty else 0.66) * sum(hit) / len(hit)
    col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = col
    dark = [(0.55 if not getattr(k, "empty", 0) else 0.85) if p == "bind" else 1.0 for p in k.part]                   # the binding is a darker tape
    if hasattr(k, "fill"):                                                   # first, middle and last cell are darker
        U = spec["canopy"]["cells"]
        lat = lambda f: np.mean([k.across[i] for i in f])                    # noqa: E731
        for j, (f, p) in enumerate(zip(k.f, k.part)):
            if p in ("top", "bottom", "side", "flap"):
                cell = int(min(U - 1, max(0, (lat(f) + 1) / 2 * U)))
                dark[j] = (0.80 if cell in (0, U // 2, U - 1) or p == "flap" else 1.0) * (1 + 0.07 * math.sin(cell * 2.4 + 1))       # no two cells quite alike
    dark = [0.42 if p == "mouth" else 0.8 if p == "pilot" and hasattr(k, "dim") else d for p, d in zip(k.part, dark)]
    for poly in me.polygons:
        for li, i in zip(poly.loop_indices, poly.vertices):
            q = c[i] * dark[poly.index]
            col.data[li].color = (q, q, q, 1)


def mesh(name, k, move=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([W(p + np.array(move)) for p in k.v], [], k.f)
    parts = sorted(set(k.part))
    for p in () if TEX else parts:
        m = bpy.data.materials.get(p) or bpy.data.materials.new(p)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*CLAY[p], 1), 0.45 if p == "metal" else 0.9
        me.materials.append(m)
    if TEX:
        me.materials.append(painted())
        lay_out(me, k)
    else:
        me.polygons.foreach_set("material_index", [parts.index(p) for p in k.part])
    me.polygons.foreach_set("use_smooth", [p not in ("rib", "metal", "side") for p in k.part])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if name.startswith("harness"):
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
        o.select_set(False)
    if TEX:
        pts, faces, _ = bodies[spec["fits"].index(WHO)]
        shade(o, k, [(pts, faces)])
    return o


# ---------------------------------------------------------------- the people it must fit
def load(name):
    f = ASSET / "source" / f"{name}_plain.glb"
    src = ROOT / f"art/characters/{name}/export/{name}_lod0.glb"
    if not f.exists() or f.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["node", str(ROOT / "art/vehicles/_template/stages/unpack.mjs"), str(src), str(f)], check=True, capture_output=True)
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(f), bone_heuristic="BLENDER")
    new = [o for o in bpy.data.objects if o not in old]
    arm = next(o for o in new if o.type == "ARMATURE")
    arm.animation_data_clear()
    for b in arm.pose.bones:
        b.matrix_basis = Matrix()
    meshes = [o for o in new if o.type == "MESH" and o.find_armature() is arm]
    for o in new:
        if o.type == "MESH" and o not in meshes:
            bpy.data.objects.remove(o)
    return arm, meshes


bpy.ops.wm.read_factory_settings(use_empty=True)
cache = ASSET / "source" / "bodies.npz"
newest = max((ROOT / f"art/characters/{n}/export/{n}_lod0.glb").stat().st_mtime for n in spec["fits"])
if not cache.exists() or cache.stat().st_mtime < newest:
    save = {}
    for n in spec["fits"]:
        pts, faces, lead = [], [], []
        for o in load(n)[1]:
            if o.name.split(".")[0] in ("helmet", "headset", "hair", "hair_helmet"):
                continue
            g, k = [q.name for q in o.vertex_groups], len(pts)
            pts += [tuple(o.matrix_world @ v.co) for v in o.data.vertices]
            lead += [g[max(v.groups, key=lambda q: q.weight).group] if v.groups else "?" for v in o.data.vertices]
            o.data.calc_loop_triangles()
            faces += [[k + i for i in t.vertices] for t in o.data.loop_triangles]
        save |= {f"{n}_p": np.array(pts), f"{n}_f": np.array(faces), f"{n}_l": np.array(lead)}
    np.savez(cache, **save)
    bpy.ops.wm.read_factory_settings(use_empty=True)
Z = np.load(cache)
bodies = [(Z[f"{n}_p"], Z[f"{n}_f"].tolist(), Z[f"{n}_l"].tolist()) for n in spec["fits"]]
fitted = {n: harness.make(spec, harness.Hull([b])) for n, b in zip(spec["fits"], bodies)}
assert len({len(k.v) for k, _ in fitted.values()}) == 1 and all(k.f == fitted[spec["fits"][0]][0].f for k, _ in fitted.values()), "the harnesses do not share their vertices"
WHO = WEARER or spec["fits"][0]
worn, marks = fitted[WHO]
used, _ = harness.make(spec, harness.Hull([bodies[spec["fits"].index(WHO)]]), empty=1.0)
RISER = (marks["riser_l"] + marks["riser_r"]) / 2
spec["canopy"]["riser"]["at"][2] = round(float(marks["riser_l"][2] - marks["riser_r"][2]) / 2, 3)

near = {n: canopy.Canopy(spec["canopy"], s).make(spec["levels"][0]) for n, s in spec["states"].items()}
assert len({len(c.v) for c in near.values()}) == 1 and all(c.f == near["open"].f for c in near.values()), "the states do not share their vertices"
print("canopy triangles:", [canopy.triangles(canopy.Canopy(spec["canopy"]).make(lv)) for lv in spec["levels"]], {p: canopy.triangles(near["open"], p) for p in dict.fromkeys(near["open"].part)})
print("pack and harness triangles by level:", [[canopy.triangles(harness.make(spec, harness.Hull([bodies[0]]), e, i)[0]) for i in range(len(spec["pack"]["levels"]))] for e in (0, 1)], {p: canopy.triangles(worn, p) for p in dict.fromkeys(worn.part)})
print("pack and harness triangles:", canopy.triangles(worn), "empty", canopy.triangles(used), "risers at", RISER.round(3))
c = np.array(near["open"].v)
print("canopy: wide %.2f deep %.2f top %.2f over the shoulders" % (np.ptp(c[:, 2]), np.ptp(c[[i for f, p in zip(near["open"].f, near["open"].part) if p in ("top", "bottom") for i in f]][:, 0]), c[:, 1].max()))
for n, (pts, _, lead) in zip(spec["fits"], bodies):                          # how deep each body reaches into the straps
    k = KDTree(len(pts))
    keep = [i for i, g in enumerate(lead) if not any(q in g for q in ("arm", "hand", "0"))or "spine" in g]
    k = KDTree(len(keep))
    for i in keep:
        k.insert(Vector(pts[i]), i)
    k.balance()
    print("fit", n, "nearest cloth to the harness, mm:", round(1000 * min(k.find(W(p))[2] for p in fitted[n][0].v)), "risers at", ((fitted[n][1]["riser_l"] + fitted[n][1]["riser_r"]) / 2).round(3))



# ---------------------------------------------------------------- the canopy on the ground
def heaps():
    """Its levels, each with the moments of the fall as shape keys fall_0, fall_1, ...; the mesh itself is how it lies."""
    fall = np.load(ASSET / "source" / "ground_fall.npz")["p"]
    out, tree = [], None
    for i, lv in enumerate(spec["ground"]["levels"]):
        k = heap.Heap(spec, fall, lv).make()
        if tree is None:
            g = k.P[-1]
            a, b = g.shape[:2]
            tree = BVHTree.FromPolygons([Vector(p) for p in g.reshape(-1, 3)], [[x * b + y, (x + 1) * b + y, (x + 1) * b + y + 1, x * b + y + 1] for x in range(a - 1) for y in range(b - 1)])
        k.dim = heap.darkness(k, lambda p, r: tree.ray_cast(Vector(p), Vector(r), 0.5)[0] is not None)
        o = mesh(f"ground_lod{i}", k)
        o.shape_key_add(name="Basis")
        for m, pts in enumerate(k.form[:-1]):
            o.shape_key_add(name=f"fall_{m}").data.foreach_set("co", np.array([W(p)[:] for p in pts]).ravel())
        v = np.array(k.v)
        print("ground level", i, "triangles", canopy.triangles(k), "size", np.ptp(v, 0).round(2), "from", v.min(0).round(2))
        out.append(o)
    return out


if os.environ.get("GROUND"):                                                  # only this one, with pictures: GROUND=1 TEX=1
    lying = heaps()
    sc = bpy.context.scene
    sc.render.engine, sc.eevee.taa_render_samples, sc.view_settings.view_transform = "BLENDER_EEVEE", 32, "AgX"
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value, w.node_tree.nodes["Background"].inputs[1].default_value = (.50, .56, .64, 1), 0.8
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 3.6, Vector((0.55, -0.55, 0.9)).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=80)
    m = bpy.data.materials.new("earth")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value, m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = (.17, .14, .09, 1), 1
    bpy.context.object.data.materials.append(m)
    cam = sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    n = len(spec["ground"]["moments"])
    shots = [("lie_front", 0, n, (3.6, 1.7, 2.6), (-2.4, 0.2, 0), 32), ("lie_side", 0, n, (-2.4, 1.7, 6.0), (-2.6, 0.2, 0), 32), ("lie_above", 0, n, (-2.2, 9, 0.2), (-2.4, 0, 0), 45), ("lie_close", 0, n, (0.9, 1.3, 1.3), (-0.6, 0.0, 0), 32),
             ("lie_mid", 1, n, (3.6, 1.7, 2.6), (-2.4, 0.2, 0), 32), ("lie_far", 2, n, (3.6, 1.7, 2.6), (-2.4, 0.2, 0), 32)] + [(f"fall_{i}", 0, i, (9, 3.4, 9), (-1.5, 2.6, 0), 32) for i in range(n)]
    sc.render.resolution_x, sc.render.resolution_y = 900, 640
    for name, lod, moment, eye, at, lens in shots:
        if WANT and name not in WANT:
            continue
        for i, o in enumerate(lying):
            o.hide_render = i != lod
            for q in o.data.shape_keys.key_blocks[1:]:
                q.value = float(q.name == f"fall_{moment}")
        cam.location, cam.data.lens = W(eye), lens
        cam.rotation_euler = (W(at) - W(eye)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(ASSET / "renders" / f"05_{name}.png")
        bpy.ops.render.render(write_still=True)
    sys.exit(0)

# ---------------------------------------------------------------- pictures
VIEWS = {  # name: (what is shown, kind, target, direction to the camera, width)
    "whole": ("hang:open", "persp", (-0.2, 2.7, 0), (1, -0.12, 0.75), 11), "front": ("hang:open", "ortho", (0, 3.2, 0), (1, 0, 0), 11.5), "side": ("hang:open", "ortho", (-0.5, 3.2, 0), (0, 0, 1), 11.5), "above": ("hang:open", "persp", (-0.3, 4.3, 0), (-0.9, 0.75, 0.7), 11),
    "under": ("hang:open", "eye", (1.1, 4.0, 0.0), (0.08, 0.12, 0.0), 95), "player": ("hang:open", "eye", (1.2, 2.2, 0), (-4.6, 0.7, 0), 75), "risers": ("hang:open", "persp", (-0.05, 0.45, 0), (0.9, 0.05, 0.7), 1.9),
    "turn": ("hang:turn_l", "persp", (-0.2, 2.7, 0), (-1, 0.05, 0.75), 11), "flare": ("hang:flare", "persp", (-0.2, 2.7, 0), (1, 0.1, 1.1), 11), "packed": ("hang:packed", "persp", (-0.2, 3.6, 0), (1, 0.0, 0.8), 13), "half": ("hang:half", "persp", (-0.2, 3.4, 0), (1, -0.05, 0.75), 13),
    "gfront": ("worn:gun", "ortho", (0, 1.18, 0), (1, 0, 0), 1.75), "gside": ("worn:gun", "ortho", (0, 1.18, 0), (0, 0, 1), 1.75), "g34": ("worn:gun", "persp", (0, 1.18, 0), (1, 0.1, 0.7), 1.75), "ghang": ("hang:open", "persp", (0, -0.15, 0), (1, 0.05, 0.6), 2.3),
    "wback": ("worn", "persp", (0, 1.18, 0), (-1, 0.2, 0.65), 1.75), "wside": ("worn", "ortho", (0, 1.18, 0), (0, 0, 1), 1.75), "wfront": ("worn", "persp", (0, 1.18, 0), (1, 0.1, 0.45), 1.75), "wrear": ("worn", "ortho", (0, 1.18, 0), (-1, 0, 0), 1.75), "wempty": ("empty", "persp", (0, 1.18, 0), (-1, 0.2, 0.65), 1.75),
}
GUN = args[4] or spec["chest"]["guns"][0]
views = {n: v for n, v in VIEWS.items() if not WANT or n in WANT}
arm, body = load(WHO)
for o in body:
    if o.name.split(".")[0] == "hair":
        o.hide_render = True
    for m in o.data.materials:
        b = m.node_tree.nodes.get("Principled BSDF") if m and m.use_nodes else None
        if b:
            for i in ("Base Color", "Normal", "Roughness", "Metallic"):
                for q in list(b.inputs[i].links):
                    m.node_tree.links.remove(q)
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (.42, .40, .36, 1), .9, 0


def cloth_of(body):
    def stiff(o, v):                                                        # armour bolted to the shoulder: the straps follow the cloth under it, not the plate
        return any(g.weight > 0.45 and "deltoid" in o.vertex_groups[g.group].name for g in v.groups)

    kd = [(o, v.index, o.matrix_world @ v.co) for o in body for v in o.data.vertices if o.name.split(".")[0] in ("body", "clothing", "gear") and not stiff(o, v)]
    print("cloth of", WHO, "points", len(kd), "left out as stiff", sum(len(o.data.vertices) for o in body if o.name.split(".")[0] in ("body", "clothing", "gear")) - len(kd))
    tree = KDTree(len(kd))
    for i, q in enumerate(kd):
        tree.insert(q[2], i)
    tree.balance()
    return kd, tree


kd, tree = cloth_of(body)


def wear(name, k):
    """Skin it: the pack stays stiff on the upper back, the straps follow the cloth under them."""
    o = mesh(name, k)
    stiff = range(k.stiff, len(k.v))
    for v in o.data.vertices:
        w = {"spine_03": 1.0}
        if v.index not in stiff:
            w = {}
            for _, i, d in tree.find_n(v.co, 6):
                src, j, _ = kd[i]
                for g in src.data.vertices[j].groups:
                    n = src.vertex_groups[g.group].name
                    if not any(q in n for q in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky")):
                        w[n] = w.get(n, 0) + g.weight / (d + 0.01)
        t = sum(w.values()) or 1
        for n, x in w.items():
            (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([v.index], x / t, "REPLACE")
    o.modifiers.new("rig", "ARMATURE").object = arm
    return o



# ---------------------------------------------------------------- the gun across the chest
CH = spec["chest"]
q_ = math.radians(CH["angle"])
fwd, up_ = W((0, -math.cos(q_), math.sin(q_))), W((0, math.sin(q_), math.cos(q_)))
TURN = Matrix((up_.cross(fwd), -fwd, up_)).transposed().to_4x4()             # the gun's left side lies against him: columns left, back, up


def gun_mesh(name):
    f = ASSET / "source" / f"{name}_plain.glb"
    src = ROOT / f"art/weapons/{name}/export/{name}.glb"
    if not f.exists() or f.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["node", str(ROOT / "art/vehicles/_template/stages/unpack.mjs"), str(src), str(f)], check=True, capture_output=True)
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(f))
    new = [o for o in bpy.data.objects if o not in old]
    bpy.context.view_layer.update()
    co, fa = [], []
    for o in new:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            k = len(co)
            co += [o.matrix_world @ v.co for v in o.data.vertices]
            fa += [[k + i for i in t.vertices] for t in o.data.loop_triangles]
    for o in new:
        bpy.data.objects.remove(o)
    lo, hi = min(p.y for p in co), max(p.y for p in co)
    return co, fa, Vector((0, (lo + hi) / 2, (min(p.z for p in co) + max(p.z for p in co)) / 2))


def chest_fit(co, fa, mid, who):
    """Matrix of the gun: pushed out until it only just presses into clothes and harness."""
    pts, faces, lead = bodies[spec["fits"].index(who)]
    off = [any(k in g for k in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky")) for g in lead]
    k = fitted[who][0]
    n = len(pts)
    wall = BVHTree.FromPolygons([Vector(p) for p in pts] + [W(p) for p in k.v], [f for f in faces if not any(off[i] for i in f)] + [[n + i for i in f] for f in k.f])
    M = Matrix.Translation(W((0, CH["at"][0], CH["at"][1]))) @ TURN @ Matrix.Translation(-mid)
    g = BVHTree.FromPolygons([M @ p for p in co], fa)
    need, where = -9, None
    for x in np.arange(-0.45, 0.45, 0.01):
        for z in np.arange(0.75, 1.8, 0.01):
            a = g.ray_cast(Vector((x, 2, z)), Vector((0, -1, 0)))[0]          # back of the gun, front of the man
            b = wall.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))[0]
            if a and b and -b.y + a.y > need:
                need, where = -b.y + a.y, (round(float(x), 2), round(float(z), 2))
    return Matrix.Translation(W((need - CH["press"], 0, 0))) @ M, need, where



if os.environ.get("PACK"):                                                    # raw files for scripts/equipment-export.ts, no pictures
    raw = ASSET / "source" / "raw"
    raw.mkdir(exist_ok=True)

    def save(name, objects):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects:
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(raw / f"{name}.glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_influence_nb=4,
                                  export_vertex_color="ACTIVE", export_image_format="NONE", export_morph=True, export_morph_normal=True, export_morph_tangent=False, export_extras=False)

    half = float(np.mean([m["riser_l"][2] - m["riser_r"][2] for _, m in fitted.values()])) / 2
    spec["canopy"]["riser"]["at"][2] = round(half, 3)
    print("risers sit up to %.0f mm from the place all share" % (1000 * max(abs((m["riser_l"][2] - m["riser_r"][2]) / 2 - half) for _, m in fitted.values())))
    wings = []
    for i, lv in enumerate(spec["levels"]):
        form = {n: canopy.Canopy(spec["canopy"], s).make(lv) for n, s in spec["states"].items()}
        assert all(c.f == form["open"].f for c in form.values()), "the states do not share their vertices"
        o = mesh(f"canopy_lod{i}", form["open"])
        o.shape_key_add(name="Basis")
        for n, c in form.items():
            if n != "open":
                o.shape_key_add(name=n).data.foreach_set("co", np.array([W(p)[:] for p in c.v]).ravel())
        wings.append(o)
    only = [n for n in os.environ.get("ONLY", "").split(",") if n]            # ONLY=<character,...>: fit these again and keep the rest as it was made
    if not only:
        save("canopy", wings)
        save("ground", heaps())
    rows = lambda M: [list(r) for r in M]                                     # noqa: E731
    guns = {n: gun_mesh(n) for n in spec["chest"]["guns"]}
    info = {"riserHalfGap": round(half, 3), "wearers": {}}
    if only:
        info["wearers"] = json.loads((raw / "places.json").read_text())["wearers"]
    for WHO in only or spec["fits"]:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        arm, body = load(WHO)
        kd, tree = cloth_of(body)
        hull, worn_by = harness.Hull([bodies[spec["fits"].index(WHO)]]), []
        for i in range(len(spec["pack"]["levels"])):
            for name, e in (("harness", 0.0), ("harness_empty", 1.0)):
                worn_by.append(wear(f"{name}_lod{i}", harness.make(spec, hull, e, i)[0]))
        save(WHO, worn_by + [arm])
        m = fitted[WHO][1]
        info["wearers"][WHO] = {"riser": W((m["riser_l"] + m["riser_r"]) / 2)[:], "chest": {n: rows(chest_fit(*g, WHO)[0]) for n, g in guns.items()}}
    (raw / "places.json").write_text(json.dumps(info))
    print("raw files written")
    sys.exit(0)

pack, open_pack = wear("harness", worn), wear("harness_empty", used)
wings = {n: mesh(n, near[n], RISER) for n in {v[0].split(":")[1] for v in views.values() if v[0].startswith("hang")}}


gun = None
if any(v[0] == "worn:gun" or n == "ghang" for n, v in views.items()):
    for name in CH["guns"]:
        G = gun_mesh(name)
        for who in spec["fits"]:
            M, need, where = chest_fit(*G, who)
            P_ = [M @ p for p in G[0]]
            print("chest", name, who, "front of the gun %.3f, touches at left %.2f up %.2f" % (max(-p.y for p in P_), *where), "up %.2f..%.2f left %.2f..%.2f" % (min(p.z for p in P_), max(p.z for p in P_), min(p.x for p in P_), max(p.x for p in P_)))
            if name == GUN and who == WHO:
                me = bpy.data.meshes.new("gun")
                me.from_pydata([M @ p for p in G[0]], [], G[1])
                m = bpy.data.materials.new("gun")
                m.use_nodes = True
                m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.06, .06, .065, 1)
                me.materials.append(m)
                gun = bpy.data.objects.new("gun", me)
                bpy.context.scene.collection.objects.link(gun)
                gun.vertex_groups.new(name="spine_03").add(range(len(me.vertices)), 1, "REPLACE")
                gun.modifiers.new("rig", "ARMATURE").object = arm


def aim(bone, child, d):
    """Turn a bone so its child lies in direction d (fwd, up, left)."""
    bpy.context.view_layer.update()
    p, M = arm.pose.bones[bone], arm.matrix_world
    now = (M @ arm.pose.bones[child].head) - (M @ p.head)
    q = now.rotation_difference(W(d))
    h = M @ p.head
    p.matrix = M.inverted() @ Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M @ p.matrix


def pose(state):
    for b in arm.pose.bones:
        b.matrix_basis = Matrix()
    if not state:
        return
    for s, n in ((1, "l"), (-1, "r")):
        hand = near[state].toggle(s, spec["states"][state].get("brake", (0, 0))[0 if s > 0 else 1]) + RISER
        aim(f"clavicle_{n}", f"upperarm_{n}", (-0.02, 0.10, s * 0.19))
        bpy.context.view_layer.update()
        sh = harness.F(arm.matrix_world @ arm.pose.bones[f"upperarm_{n}"].head)
        l1, l2 = 0.339, 0.30
        d = hand - sh
        dist = min(np.linalg.norm(d), 0.995 * (l1 + l2))
        d /= np.linalg.norm(d)
        out = np.array([0.15, -0.2, s * 1.0])
        out -= d * d.dot(out)
        out /= np.linalg.norm(out)
        x = (l1 * l1 + dist * dist - l2 * l2) / (2 * dist)
        el = sh + d * x + out * math.sqrt(max(0, l1 * l1 - x * x))
        aim(f"upperarm_{n}", f"lowerarm_{n}", el - sh)
        bpy.context.view_layer.update()
        el = harness.F(arm.matrix_world @ arm.pose.bones[f"lowerarm_{n}"].head)
        aim(f"lowerarm_{n}", f"hand_{n}", hand - el)
        aim(f"hand_{n}", f"middle_01_{n}", (0.1, 1, 0))
        aim(f"thigh_{n}", f"calf_{n}", (0.22, -1, s * 0.14))
        aim(f"calf_{n}", f"foot_{n}", (-0.20, -1, s * 0.05))
    bpy.context.view_layer.update()


sc = bpy.context.scene
sc.render.engine, sc.eevee.taa_render_samples = "BLENDER_EEVEE", 32
sc.view_settings.view_transform = "AgX"
w = sc.world = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.50, .56, .64, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 3.6, 0.02
sun.matrix_world = Matrix.Translation((0, 0, 9)) @ Vector((0.55, -0.55, 0.9)).to_track_quat("Z", "Y").to_matrix().to_4x4()
sc.collection.objects.link(sun)
cam = sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
for n, (show, kind, at, d, width) in sorted(views.items(), key=lambda v: v[1][0]):
    what, _, state = show.partition(":")
    show_gun = state == "gun" or n == "ghang"
    state = "" if state == "gun" else state
    pose(state)
    if gun:
        gun.hide_render = not show_gun
    pack.hide_render, open_pack.hide_render = what != "worn", what == "worn"
    for q, o in wings.items():
        o.hide_render = q != state
    base = RISER if state else np.zeros(3)
    if state == "open" and not globals().get("stretched"):                  # no strap may be pulled long by the pose
        bpy.context.view_layer.update()
        ev = open_pack.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        stretched = max((ev.vertices[e.vertices[0]].co - ev.vertices[e.vertices[1]].co).length - (open_pack.data.vertices[e.vertices[0]].co - open_pack.data.vertices[e.vertices[1]].co).length for e in open_pack.data.edges)
        print("pack and harness: longest stretch when hanging, mm:", round(stretched * 1000))
    at, d = W(np.array(at, float) + base), W(np.array(d, float))
    for o in body:
        o.hide_render = o.name.split(".")[0] == "hair" or n == "under"
    pack.hide_render = pack.hide_render or n == "under"
    open_pack.hide_render = open_pack.hide_render or n == "under"
    if kind == "eye":                                                       # d is where the camera stands
        pos = W(np.array(VIEWS[n][3], float) + base)
        cam.data.type, cam.data.lens_unit, cam.data.angle = "PERSP", "FOV", math.radians(width)
        d = pos - at
    else:
        d.normalize()
        cam.data.type = "ORTHO" if kind == "ortho" else "PERSP"
        cam.data.lens_unit = "MILLIMETERS"
        cam.data.lens, cam.data.ortho_scale = 60, width
        pos = at + d * (width * 60 / 36 if kind == "persp" else 20)
    cam.data.clip_start = 0.05
    lamp = Vector((0.55, -0.55, 0.9)) if state else d.normalized() + Vector((0.5 if d.x >= 0 else -0.5, 0, 0.75))      # close-ups are lit from the camera's side
    sun.matrix_world = Matrix.Translation((0, 0, 9)) @ lamp.to_track_quat("Z", "Y").to_matrix().to_4x4()
    z = d.normalized()
    x = (Vector((0, 0, 1)) if abs(z.z) < 0.98 else Vector((0, -1, 0))).cross(z).normalized()
    cam.matrix_world = Matrix.Translation(pos) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    sc.render.resolution_x, sc.render.resolution_y = (1200, 1200) if what != "x" else (1600, 900)
    sc.render.filepath = str(ASSET / "renders" / f"{TAG}_{n}.png")
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ASSET / "source" / "plain.blend"))
