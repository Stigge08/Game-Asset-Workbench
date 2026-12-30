"""Vehicle stage 07a: UV atlases (exterior, interior) and the data bakes the painter works from.

blender -b source/<name>.blend --python scripts/uv_bake.py -- <asset dir> [size]
Writes source/<name>_uv.blend and bake/<atlas>.npz: position, normal, ids, occlusion, edges per texel.
Identical parts (wheels, bolts, left and right hardware) share one place in the atlas.
"""
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import vehicle_lib as VL

args = sys.argv[sys.argv.index("--") + 1:]
ASSET, SIZE = Path(args[0]).resolve(), int(args[1]) if len(args) > 1 else 2048
NAME = ASSET.name
SPEC = VL.load_spec(ASSET)
WRECK = "wreck" in SPEC
TX = SPEC.get("texture", {})                                                               # sheets: names; mirror: parts whose right half reuses the left; apart: copies that differ in their picture; weights: more or less space by part name; bend: degrees one flat piece may cover; tiny: below this size (m) a piece gets one even colour; sight: how far a face must see to count as visible (m); own: copies that each get a place of their own; lift: bones whose parts must not shade what they stand on; reach: longest piece along the vehicle, from its middle (m)
SHEETS = TX.get("sheets", ["ext"] if WRECK else ["ext", "int"])
ONE = len(SHEETS) == 1                                                                     # one sheet for everything
TEXELS = SIZE // 2 if WRECK else SIZE                                                      # a wreck is painted at twice its final size
BAKE = ASSET / "bake"
BAKE.mkdir(exist_ok=True)
T0 = time.time()
log = lambda *a: print(f"[uv {time.time() - T0:5.1f}s]", *a, flush=True)                    # noqa: E731
o = bpy.data.objects[NAME]
me = o.data
parts, zones, keys = list(me["parts"]), list(me["zones"]), list(me["keys"])                # per part: name, zone, colour key
atlas_zones = ["ext" if ONE else z for z in zones]
KEYS = sorted(set(keys))
nv, nf, nl = len(me.vertices), len(me.polygons), len(me.loops)
co = np.empty(nv * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
pid = np.empty(nf, int)
me.attributes["part"].data.foreach_get("value", pid)
fnorm, area = np.empty(nf * 3), np.empty(nf)
me.polygons.foreach_get("normal", fnorm)
me.polygons.foreach_get("area", area)
fnorm = fnorm.reshape(-1, 3)
start, total = np.empty(nf, int), np.empty(nf, int)
me.polygons.foreach_get("loop_start", start)
me.polygons.foreach_get("loop_total", total)
lv = np.empty(nl, int)
me.loops.foreach_get("vertex_index", lv)
lf = np.repeat(np.arange(nf), total)
faces = [lv[s:s + n].tolist() for s, n in zip(start, total)]
bones = [g.name for g in o.vertex_groups]
vbone = np.array([v.groups[0].group for v in me.vertices])
glass = np.array([p.material_index for p in me.polygons]) != 0
of = defaultdict(list)
for f in range(nf):
    if not glass[f]:
        of[pid[f]].append(f)

# ---------------------------------------------------------------- parts that are copies of each other
FLAT = [n for n in parts if "bolts" in n or "nuts" in n or (WRECK and n.startswith(("cord_", "seat_wire", "radiator_fin")))]                                    # too small for texels: one swatch per colour
leader, info = {}, {}
groups = defaultdict(list)
def look(n):
    """Copies that carry a different picture must not share: tell them apart by name, whatever seat they belong to."""
    if not n.startswith(tuple(TX.get("apart", ()))):
        return ""
    for s in SPEC.get("seats", {}):
        n = n.replace(f"_{s}", "")
    return n


left_first = (lambda q: co[[v for f in q[1] for v in faces[f]], 0].mean() < -0.005) if "mirror" in TX else (lambda q: 0)
for p, fs in sorted(of.items(), key=left_first):
    vs = sorted({v for f in fs for v in faces[f]})
    at = {v: i for i, v in enumerate(vs)}
    X = co[vs]
    d = np.stack([np.linalg.norm(X - X[k], axis=1) for k in (0, len(vs) // 3, 2 * len(vs) // 3)], 1)
    b = bones[vbone[vs[0]]]
    panel = parts[p].startswith(tuple(TX.get("own", ["\0"]))) or b.startswith("spare") or "mirror" not in TX and (keys[p] == "paint" and area[fs].sum() > 0.003 and not b.startswith("wheel_"))    # panels keep their own paint
    info[p] = (d, [tuple(sorted(at[v] for v in faces[f])) for f in fs], at)
    for q in ([] if panel else groups[(len(vs), len(fs), keys[p], zones[p], look(parts[p]))]):
        if info[q][1] == info[p][1] and np.abs(info[q][0] - d).max() < 1.5e-3:
            leader[p] = q
            break
    else:
        leader[p] = p
        if not panel:
            groups[(len(vs), len(fs), keys[p], zones[p], look(parts[p]))].append(p)
log(f"{len(of)} parts, {sum(1 for p in of if leader[p] == p)} unique")

# ---------------------------------------------------------------- right-hand surfaces that mirror a left-hand one
fold = {}
if "mirror" in TX:
    flip, points = np.array([-1.0, 1, 1]), [Vector(c) for c in co]
    span = {p: (lambda X: (X.min(0), X.max(0)))(co[[v for f in of[p] for v in faces[f]]]) for p in of if leader[p] == p and "bolts" not in parts[p]}
    cen = np.array([co[f].mean(0) for f in faces])
    for p, (lo, hi) in span.items():
        if parts[p] in TX["mirror"]:
            q, right = p, [f for f in of[p] if cen[f][0] < 0]
        elif hi[0] < 0 and not look(parts[p]):
            want = (np.array([-hi[0], *lo[1:]]), np.array([-lo[0], *hi[1:]]))
            q = next((q for q, (a, b) in span.items() if q != p and keys[q] == keys[p] and np.abs(a - want[0]).max() < 2e-3 and np.abs(b - want[1]).max() < 2e-3), None)
            right = of[p]
        else:
            continue
        if q is None:
            continue
        left = [f for f in of[q] if cen[f][0] >= 0]
        tree = BVHTree.FromPolygons(points, [faces[f] for f in left])
        for f in right:
            hit = tree.find_nearest_range(Vector(cen[f] * flip), 0.025)
            hit = [h for h in hit if h[1].dot(Vector(fnorm[f] * flip)) > 0.9]
            if hit:
                fold[f] = left[min(hit, key=lambda h: h[3])[2]]
    log(f"{len(fold)} faces reuse the other side")

# ---------------------------------------------------------------- how much of each part can be seen
solid = BVHTree.FromPolygons([Vector(c) for c in co], [faces[f] for p in of for f in of[p]])
rng = np.random.default_rng(3)
dirs = rng.normal(size=(14, 3))
dirs /= np.linalg.norm(dirs, axis=1)[:, None]
centre = np.array([co[f].mean(0) for f in faces])


def seen(f):
    """Share of outward rays that travel 0.6 m without hitting anything."""
    n = fnorm[f]
    c = Vector(centre[f] + n * 0.002)
    hit = 0
    for d in dirs:
        w = d if d @ n > 0 else -d
        hit += solid.ray_cast(c, Vector(w), TX.get("sight", 0.6))[0] is None
    return hit / len(dirs)


def b_in(f):
    """Does this face look into the vehicle (something solid ahead within 2.2 m)?"""
    return solid.ray_cast(Vector(centre[f] + fnorm[f] * 0.07), Vector(fnorm[f]), 2.2)[0] is not None


# ---------------------------------------------------------------- charts: flat projections of smooth regions
uv = np.zeros((nl, 2))
uvs_of = {}
LIMIT = math.cos(math.radians(TX.get("bend", 64 if WRECK else 42)))                                          # bent metal: bigger pieces, a little stretch does not show
REACH = TX.get("reach", 1e9)                                                                # one very long piece would set the scale of the whole sheet
charts = {"ext": [], "int": []}
edge_faces = defaultdict(list)
for p in of:
    if leader[p] == p and parts[p] not in FLAT:
        for f in of[p]:
            v = faces[f]
            for a, b in zip(v, v[1:] + v[:1]):
                edge_faces[(a, b) if a < b else (b, a)].append(f)
done, stat = np.zeros(nf, bool), []
done[list(fold)] = True
chart_of = {}
for p in of:
    if leader[p] != p or parts[p] in FLAT:
        continue
    for seed in sorted(of[p], key=lambda f: -area[f]):
        if done[seed]:
            continue
        chart, stack, N = [seed], [seed], fnorm[seed]
        done[seed] = True
        while stack:
            v = faces[stack.pop()]
            for a, b in zip(v, v[1:] + v[:1]):
                for g in edge_faces[(a, b) if a < b else (b, a)]:
                    if not done[g] and fnorm[g] @ N > LIMIT and abs(centre[g][1] - centre[seed][1]) < REACH:
                        done[g] = True
                        chart.append(g)
                        stack.append(g)
        n = (fnorm[chart] * area[chart][:, None]).sum(0)
        n = n / np.linalg.norm(n) if np.linalg.norm(n) > 1e-12 else np.array([0, 0, 1.0])
        up = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([0, 1.0, 0])
        x = np.cross(up, n)
        x /= np.linalg.norm(x)
        y = np.cross(n, x)
        ls = np.concatenate([np.arange(start[f], start[f] + total[f]) for f in chart])
        P = co[lv[ls]]
        q = np.stack([P @ x, P @ y], 1)
        big = sorted(chart, key=lambda f: -area[f])[:4]
        if TX.get("tiny") and math.sqrt(area[chart].sum()) < TX["tiny"]:                    # slivers of a few pixels: one even colour from the swatches
            for f in chart:
                uv[start[f]:start[f] + total[f]] = np.nan
            continue
        vis = float(np.average([seen(f) for f in big], weights=area[big] + 1e-9))
        u = centre[chart][:, 2].mean()
        w = 1.0 if vis > 0.12 else 0.55 if vis > 0.02 else 0.22                          # close quarters, and faces nobody sees
        if zones[p] == "ext" and u < 0.72 and keys[p] in ("dark", "steel", "shaft", "rubber") and not parts[p].startswith(("wheel", "spare", "board", "flare", "winch", "lug")):
            w *= 0.55                                                                    # underbody
        if zones[p] == "ext" and keys[p] == "paint" and "mirror" not in TX and b_in(big[0]):
            w = min(w, 0.36 if WRECK else 0.45)                                                             # the inside of the bodywork
        if WRECK and zones[p] == "int":
            w *= 0.75
        if zones[p] == "engine":
            w *= 0.6
        if ONE and not WRECK and zones[p] == "int":
            w *= 0.45                                                                        # seen through dark glass
        if not WRECK and zones[p] == "int" and parts[p].startswith(("speedo", "revs", "gauge", "tell", "radio", "switch", "binnacle", "steering", "stalk", "screen_", "dash_dial_face_")):
            w *= 2.0                                                                     # right in front of the driver's eyes
        m = next((m for n, m in TX.get("weights", {}).items() if parts[p].startswith(n)), 1.0)
        w = m if parts[p].startswith(tuple(TX.get("apart", ["\0"]))) else w * m              # pictures get their space however deep they sit
        # turn the chart so its box is smallest
        best = None
        Q = q - q.mean(0)
        for k in range(12):
            a = math.pi / 2 * k / 12
            r = Q @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
            s = np.ptp(r, axis=0)
            if best is None or s[0] * s[1] < best[0]:
                best = (s[0] * s[1], r)
        r = best[1]
        r = r - r.min(0)
        if np.ptp(r[:, 1]) > np.ptp(r[:, 0]):
            r = np.stack([r[:, 1].max() - r[:, 1], r[:, 0]], 1)
        charts[atlas_zones[p] if atlas_zones[p] == "int" else "ext"].append((ls, r * w))
        chart_of.update((f, ls) for f in chart)
        stat.append((atlas_zones[p] == "int", parts[p], w, area[chart].sum() * w * w, np.prod(np.ptp(r, axis=0)) * w * w))
for z in (False, True):
    by = defaultdict(float)
    for i, k, w, a_, b_ in stat:
        if i == z:
            by[k] += b_
    log("int" if z else "ext", "area %.1f box %.1f" % (sum(x[3] for x in stat if x[0] == z), sum(by.values())), ", ".join(f"{k} {a_:.2f}" for k, a_ in sorted(by.items(), key=lambda x: -x[1])[:22]))
log(f"charts ext {len(charts['ext'])} int {len(charts['int'])}")


# ---------------------------------------------------------------- packing: Blender's concave packer, one sheet at a time
SW = 16
if "stat" in args:
    sys.exit()
for atlas, L in charts.items():
    if not L:
        continue
    tmp, verts, polys = bpy.data.meshes.new("pack"), [], []
    for k, (ls, r) in enumerate(L):                                                        # a flat copy: one loose piece per chart
        at, i = {}, 0
        for f in dict.fromkeys(lf[ls].tolist()):
            ring = []
            for l in range(start[f], start[f] + total[f]):
                if lv[l] not in at:
                    at[lv[l]] = len(verts)
                    verts.append((*(r[i] * 0.02), k * 1e-4))
                ring.append(at[lv[l]])
                i += 1
            polys.append(ring)
    tmp.from_pydata(verts, [], polys)
    x = bpy.data.objects.new("pack", tmp)
    bpy.context.scene.collection.objects.link(x)
    bpy.ops.object.select_all(action="DESELECT")
    x.select_set(True)
    bpy.context.view_layer.objects.active = x
    order = np.concatenate([ls for ls, _ in L])
    flat = np.concatenate([r for _, r in L]) * 0.02
    tmp.uv_layers.new(name="u").data.foreach_set("uv", flat.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="FRACTION", margin=2.6 / TEXELS, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    got = np.empty(len(order) * 2)
    tmp.uv_layers["u"].data.foreach_get("uv", got)
    got = got.reshape(-1, 2) * (1 - SW / SIZE)
    uv[order] = got
    dens = np.linalg.norm(got[0] - got[1]) / max(1e-9, np.linalg.norm(flat[0] - flat[1]) / 0.02) * SIZE
    bpy.data.objects.remove(x)
    log(f"{atlas}: {dens:.0f} texels per metre")
maps = {}
for f, g in fold.items():
    if g not in chart_of:                                                                  # mirrors a sliver
        uv[start[f]:start[f] + total[f]] = np.nan
        continue
    # charts are flat projections: find the projection again and use it on the mirrored points
    ls = chart_of[g]
    if id(ls) not in maps:
        P = co[lv[ls]]
        maps[id(ls)] = (P.mean(0), uv[ls].mean(0), np.linalg.lstsq(P - P.mean(0), uv[ls] - uv[ls].mean(0), rcond=1e-5)[0])
    c, t, M = maps[id(ls)]
    at = slice(start[f], start[f] + total[f])
    uv[at] = (co[lv[at]] * (-1, 1, 1) - c) @ M + t
sw = {k: ((i + 0.5) * SW / SIZE, 1 - SW / 2 / SIZE) for i, k in enumerate(KEYS)}
for l in np.flatnonzero(np.isnan(uv[:, 0])):
    uv[l] = sw[keys[pid[lf[l]]]]
slivers = {f for f in range(nf) if not glass[f] and leader.get(pid[f]) == pid[f] and f not in fold and parts[pid[f]] not in FLAT and f not in chart_of}
for p in of:
    if parts[p] in FLAT:
        for f in of[p]:
            uv[start[f]:start[f] + total[f]] = sw[keys[p]]
    elif leader[p] != p:
        q, back = leader[p], {i: v for v, i in info[p][2].items()}
        for f, g in zip(of[p], of[q]):
            at = {info[q][2][faces[g][k]]: uv[start[g] + k] for k in range(total[g])}
            for k in range(total[f]):
                uv[start[f] + k] = at[info[p][2][faces[f][k]]]
discs = [p for p in range(len(parts)) if keys[p] == "blur"]
for p in discs:                                                                            # rotor discs: round pictures side by side, rim to rim, in part order
    fs = np.flatnonzero(pid == p)
    ls = np.concatenate([np.arange(start[f], start[f] + total[f]) for f in fs])
    X = co[lv[ls]]
    ax = np.argsort(-np.ptp(X, axis=0))[:2]
    mid = (X.max(0) + X.min(0)) / 2
    uv[ls] = (0.5 + (X - mid)[:, ax] / np.ptp(X, axis=0)[ax].max() + (discs.index(p), 0)) / (len(discs), 1)
layer = me.uv_layers.new(name="UVMap")
layer.data.foreach_set("uv", uv.ravel())

# materials: glass stays, the body splits in two
me.materials[0].name = "build"
mats = {k: bpy.data.materials.new(f"M_{NAME}_{k}") for k in SHEETS}
me.materials[0] = mats[SHEETS[0]]
if TX.get("cull", "mirror" in TX):
    mats[SHEETS[0]].use_backface_culling = True
if "int" in mats:
    me.materials.append(mats["int"])
mi = np.empty(nf, int)
me.polygons.foreach_get("material_index", mi)
for p in of:
    if atlas_zones[p] == "int":
        mi[of[p]] = len(me.materials) - 1
me.polygons.foreach_set("material_index", mi)
me["key_names"] = KEYS
bpy.ops.wm.save_as_mainfile(filepath=str(ASSET / "source" / f"{NAME}_uv.blend"))

# ---------------------------------------------------------------- data bakes
move = np.zeros((nv, 3))                                                                   # moving parts do not shade what they uncover
for i, b in enumerate(bones):
    if b == "hood":
        move[vbone == i] = (0, 0, 6)
    elif b.endswith("_flat"):                                                              # lies where the round tyre is: apart from it
        move[vbone == i] = (24, 0, 3)
    elif b.startswith(("wheel_", "spare")):
        move[vbone == i] = (12, 0, 3)
    elif WRECK and (b.startswith("door_") or b in SPEC["wreck"]["loose"]):
        move[vbone == i] = (0, 9 + 3 * i, 0)
for p, n in enumerate(parts):                                                              # copies of a seat share its shading: keep the belts out of it
    if n.startswith(("belt_front", "belt_tongue", "belt_over", "belt_driver", "belt_pass", "belt_rear")):
        move[list({v for f in of[p] for v in faces[f]})] = (0, 0, -9)
lift = TX.get("lift", [])                                                                  # turrets, hatches and the like: each stands clear, with everything it carries
if lift:
    B, chain = bpy.data.objects[f"{NAME}_rig"].data.bones, {}
    for n in bones:
        b, up = B.get(n), []
        while b:
            up.append(b.name)
            b = b.parent
        chain[n] = [x for x in lift if x in up]
    for i, n in enumerate(bones):
        for x in chain[n]:
            move[vbone == i] += (0, 0, 7.0 * (lift.index(x) + 1))
base = me.copy()
if base.shape_keys:                                                                        # rolling tracks: bake them at rest
    x = bpy.data.objects.new("rest", base)
    x.shape_key_clear()
    base = x.data
a = base.attributes.new("opos", "FLOAT_VECTOR", "POINT")
a.data.foreach_set("vector", co.ravel())
c = base.attributes.new("ids", "FLOAT_VECTOR", "FACE")
kid = np.array([KEYS.index(k) for k in keys])
ids = np.stack([pid, kid[pid], np.zeros(nf)], 1).astype(float)
c.data.foreach_set("vector", ids.ravel())
base.vertices.foreach_set("co", (co + move).ravel())


def subset(name, keep):
    m = base.copy()
    bm = bmesh.new()
    bm.from_mesh(m)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.index]], context="FACES")
    bm.to_mesh(m)
    bm.free()
    x = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(x)
    return x


o.hide_render = True
uniq = np.array([not glass[f] and f not in fold and f not in slivers and leader.get(pid[f]) == pid[f] and parts[pid[f]] not in FLAT for f in range(nf)])
wheel = np.array([b.startswith(("wheel_", "spare")) for b in bones])[vbone[lv[start]]]
is_int = np.array([atlas_zones[p] == "int" for p in pid])
subset("others", ~uniq & ~glass & ~wheel)
targets = {SHEETS[0]: subset("t_ext", uniq & ~is_int), **({} if ONE else {"int": subset("t_int", uniq & is_int)})}

sc = bpy.context.scene
sc.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
for kind in ("CUDA", "OPTIX"):                                                             # OptiX first compiles for minutes
    try:
        pref.compute_device_type = kind
        pref.get_devices()
        for d in pref.devices:
            d.use = d.type == kind
        if any(d.use for d in pref.devices):
            sc.cycles.device = "GPU"
            log("baking on", kind)
            break
    except TypeError:
        pass
sc.render.bake.margin = 6
sc.render.bake.margin_type = "EXTEND"
sc.world = sc.world or bpy.data.worlds.new("w")

for atlas, t in targets.items():
    mat = bpy.data.materials.new(f"bake_{atlas}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, em, tex = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeTexImage"))
    nt.links.new(em.outputs[0], out.inputs[0])
    nt.nodes.active = tex
    pos, idn, geo, ao = (nt.nodes.new(k) for k in ("ShaderNodeAttribute", "ShaderNodeAttribute", "ShaderNodeNewGeometry", "ShaderNodeAmbientOcclusion"))
    pos.attribute_name, idn.attribute_name = "opos", "ids"
    ao.inputs["Distance"].default_value, ao.samples = 0.35 if atlas == "int" else 0.55, 16
    bev, dot = nt.nodes.new("ShaderNodeBevel"), nt.nodes.new("ShaderNodeVectorMath")
    bev.samples, bev.inputs["Radius"].default_value = 8, 0.010
    dot.operation = "DOT_PRODUCT"
    nt.links.new(bev.outputs[0], dot.inputs[0])
    nt.links.new(geo.outputs["Normal"], dot.inputs[1])
    t.data.materials.clear()
    t.data.materials.append(mat)
    t.data.polygons.foreach_set("material_index", [0] * len(t.data.polygons))
    t.data.uv_layers.active = t.data.uv_layers["UVMap"]
    bpy.ops.object.select_all(action="DESELECT")
    t.select_set(True)
    bpy.context.view_layer.objects.active = t
    res = {}
    for pas, sock, n in (("pos", pos.outputs["Vector"], 1), ("ids", idn.outputs["Vector"], 1), ("nrm", geo.outputs["Normal"], 1), ("ao", ao.outputs["AO"], 6), ("edge", dot.outputs["Value"], 4)):
        img = bpy.data.images.new(f"{atlas}_{pas}", SIZE, SIZE, float_buffer=True, alpha=True, is_data=True)
        img.generated_color = (0, 0, 0, 0)
        tex.image = img
        nt.links.new(sock, em.inputs[0])
        sc.cycles.samples = n
        bpy.ops.object.bake(type="EMIT", use_clear=True)
        px = np.empty(SIZE * SIZE * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(SIZE, SIZE, 4)
        res[pas] = px[..., :3] if pas in ("pos", "ids", "nrm") else px[..., 0]
        if pas == "pos":
            res["mask"] = px[..., 3] > 0
        log(atlas, pas)
    np.savez(BAKE / f"{atlas}.npz", **res)
    log(f"{atlas}: {res['mask'].mean() * 100:.0f} % of the sheet used")
