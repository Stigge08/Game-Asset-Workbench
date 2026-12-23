"""Stage 02: the close-up runtime mesh. Builds the `lo` model, removes faces nobody can see,
lays out one UV atlas and joins the parts to one mesh per moving node.

  env: WEAPON=<asset folder name>
Lens nodes (spec "glass": [...]) stay outside the atlas and get a 0..1 UV each.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

k = C.build(False)
print(f"[02] built {k.triangles()} tris; open edges {k.report() or 'none'}")
GLASS = C.spec.get("glass", [])
DENS = C.spec.get("texel", {})                       # part name prefix -> texel density factor
groups = {}
for o in k.parts:
    groups.setdefault(o["node"] or "body", []).append(o)

# ---------------------------------------------------------------- hidden faces
N_DIR = 96
DIRS = []
for i in range(N_DIR):
    z = 1 - 2 * (i + 0.5) / N_DIR
    a = i * math.pi * (3 - math.sqrt(5))
    DIRS.append(Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z)))
G = 5
BARY = [((i + 0.12) / (G + 0.36), (j + 0.12) / (G + 0.36)) for i in range(G + 1) for j in range(G + 1 - i)]


def hidden(objs):
    verts, tris = [], []
    for o in objs:
        base = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        o.data.calc_loop_triangles()
        tris += [tuple(base + v for v in t.vertices) for t in o.data.loop_triangles]
    bvh = BVHTree.FromPolygons(verts, tris)
    removed = 0
    for o in objs:
        mw = o.matrix_world
        co = [mw @ v.co for v in o.data.vertices]
        seen = set()
        for t in o.data.loop_triangles:
            if t.polygon_index in seen:
                continue
            a, b, c = (co[i] for i in t.vertices)
            n = (b - a).cross(c - a)
            if n.length < 1e-14:
                continue
            n.normalize()
            ds = [d for d in DIRS if d.dot(n) > 0.05]
            for s, r in BARY:
                p = a + (b - a) * s + (c - a) * r + n * 4e-5
                if any(bvh.ray_cast(p, d, 2.0)[0] is None for d in ds):
                    seen.add(t.polygon_index)
                    break
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        dead = [f for f in bm.faces if f.index not in seen]
        removed += sum(len(f.verts) - 2 for f in dead)
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    return removed


# ---------------------------------------------------------------- UV per part
def uv_turned(o, T):
    """Unroll a turned part: around its axis by length along its profile; ends and cuts lie flat."""
    prof, mw = T["prof"], o.matrix_world
    P2 = [Vector((a * 0.001, max(r, 0) * 0.001)) for a, r in prof]
    if T["closed"]:
        P2.append(P2[0])
    arc, strip = [0.0], []
    for A, B in zip(P2, P2[1:]):
        arc.append(arc[-1] + (B - A).length)
        lo, hi = sorted((A.y, B.y))
        strip.append(-1 if lo < hi * 0.55 else 0)                            # closing discs lie flat
    sid = 0
    for i in range(len(strip)):
        if strip[i] == 0:
            if i and strip[i - 1] < 0:
                sid += 1
            strip[i] = sid + 1
    me = o.data
    uv = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    isl = me.attributes.new("isl", "INT", "FACE")
    q = [mw @ v.co - T["o"] for v in me.vertices]
    al = [p.dot(T["ax"]) for p in q]
    x, y = [p.dot(T["side"]) for p in q], [p.dot(T["top"]) / T["squash"] for p in q]
    rad = [math.hypot(a, b) for a, b in zip(x, y)]
    ang = [math.atan2(b, a) for a, b in zip(x, y)]

    def on(i, s):                                                           # distance from profile segment s, and arc length there
        A, B = P2[s], P2[s + 1]
        p, d = Vector((al[i], rad[i])), B - A
        t = max(0, min(1, (p - A).dot(d) / max(d.length_squared, 1e-16)))
        return (A + d * t - p).length, arc[s] + d.length * t
    tol = 3e-5
    for f in me.polygons:
        vs = list(f.vertices)
        best = min(range(len(P2) - 1), key=lambda s: max(on(i, s)[0] for i in vs))
        cap = max(al[i] for i in vs) - min(al[i] for i in vs) < tol and max(rad[i] for i in vs) - min(rad[i] for i in vs) < tol
        flat = cap or max(on(i, best)[0] for i in vs) > tol or strip[best] < 0
        if flat:
            n = f.normal
            isl.data[f.index].value = 1000 + (best if max(on(i, best)[0] for i in vs) <= tol else 500 + round(math.atan2(n.dot(T["side"]), n.dot(T["top"])) * 2) + (50 if n.dot(T["ax"]) > 0.7 else 0))
            e1 = n.orthogonal().normalized() if abs(n.dot(T["ax"])) < 0.9 else T["side"]
            e2 = n.cross(e1)
            for li, vi in zip(f.loop_indices, vs):
                uv.data[li].uv = (q[vi].dot(e1), q[vi].dot(e2))
            continue
        isl.data[f.index].value = strip[best]
        R = T["rmean"]
        a = [ang[i] % (2 * math.pi) for i in vs]
        if max(a) - min(a) > math.pi:
            a = [t if t > math.pi else t + 2 * math.pi for t in a]
        if sum(a) / len(a) > 2 * math.pi:
            a = [t - 2 * math.pi for t in a]
        for li, vi, t in zip(f.loop_indices, vs, a):
            uv.data[li].uv = (t * R, on(vi, best)[1])


def uv_flat(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    if not o.data.uv_layers:
        o.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0.01, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def true_scale(o):
    """Scale the part's UVs evenly to 20 units per metre (UV tools merge points closer than 0.0001), times its texel factor."""
    uv, me = o.data.uv_layers[0].data, o.data
    me.calc_loop_triangles()
    ua = wa = 0.0
    for t in me.loop_triangles:
        a, b, c = (uv[i].uv for i in t.loops)
        ua += abs((b - a).cross(c - a)) / 2
        wa += t.area
    s = 20 * math.sqrt(wa / max(ua, 1e-16)) * next((f for p, f in DENS.items() if o.name.startswith(p)), 1.0)
    for l in uv:
        l.uv = l.uv * s
    x = [l.uv.x for l in uv]
    y = [l.uv.y for l in uv]
    if max(max(x) - min(x), max(y) - min(y)) > 14:
        print(f"[02] wide UV: {o.name} {(max(x) - min(x)) / 20:.3f} x {(max(y) - min(y)) / 20:.3f} m")


for g, objs in groups.items():
    r = hidden(objs) if g not in GLASS else 0
    print(f"[02] {g}: {r} hidden triangles removed", flush=True)
pid = {}
for g, objs in groups.items():
    if g in GLASS:
        continue
    for o in objs:
        if not len(o.data.polygons):
            continue
        pid[o.name] = len(pid)
        T = k.turned.get(o.name)
        uv_turned(o, T) if T else uv_flat(o)
        true_scale(o)
        a = o.data.attributes.new("part", "INT", "FACE")
        for d in a.data:
            d.value = pid[o.name]


def join(objs, name):
    objs = [o for o in objs if len(o.data.polygons)]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


meshes = {}
for g, objs in groups.items():
    o = join(objs, f"{g}_mesh")
    node = k.nodes.get(g)
    if node:                                                                # geometry relative to its node
        mw = o.matrix_world.copy()
        o.parent = node
        o.matrix_world = mw
        bpy.context.view_layer.update()
        o.data.transform(node.matrix_world.inverted() @ mw)
        o.matrix_world = node.matrix_world
        bpy.context.view_layer.update()
    meshes[g] = o

# ---------------------------------------------------------------- one atlas
atlas = [o for g, o in meshes.items() if g not in GLASS]
bpy.ops.object.select_all(action="DESELECT")
for o in atlas:
    o.select_set(True)
bpy.context.view_layer.objects.active = atlas[0]
bpy.context.scene.tool_settings.use_uv_select_sync = True
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=0.0022, shape_method="CONCAVE")
bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------- shading: hard edges only on UV borders
def shade(o):
    me = o.data
    uv = me.uv_layers[0].data
    ed = {}
    for f in me.polygons:
        f.use_smooth = True
        L = list(f.loop_indices)
        for i, li in enumerate(L):
            l2 = L[(i + 1) % len(L)]
            a, b = me.loops[li].vertex_index, me.loops[l2].vertex_index
            key = (min(a, b), max(a, b))
            ed.setdefault(key, []).append((tuple(uv[li].uv), tuple(uv[l2].uv)) if a < b else (tuple(uv[l2].uv), tuple(uv[li].uv)))
    at = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    for e in me.edges:
        u = ed.get(tuple(sorted(e.vertices)), [])
        same = len(u) == 2 and all(abs(u[0][i][j] - u[1][i][j]) < 1e-5 for i in (0, 1) for j in (0, 1))
        at.data[e.index].value = not same
    m = o.modifiers.new("wn", "WEIGHTED_NORMAL")
    m.keep_sharp, m.weight = True, 60
    k._apply(o, m)


for o in atlas:
    shade(o)
    m = o.modifiers.new("tri", "TRIANGULATE")
    m.keep_custom_normals = True
    k._apply(o, m)
for g in GLASS:                                                             # 0..1 across the lens, for a scope picture
    o = meshes[g]
    me = o.data
    uv = me.uv_layers.new(name="UVMap")
    x, z = [v.co.x for v in me.vertices], [v.co.z for v in me.vertices]
    R = max(max(x), -min(x), max(z), -min(z))
    fl = -1 if g.endswith("rear") else 1                                    # upright and unmirrored for the viewer
    for l in me.loops:
        uv.data[l.index].uv = (0.5 + fl * x[l.vertex_index] / R / 2, 0.5 + z[l.vertex_index] / R / 2)

tri = {g: sum(len(p.vertices) - 2 for p in o.data.polygons) for g, o in meshes.items()}
used = area = 0.0
for o in atlas:
    uv = o.data.uv_layers[0].data
    for p in o.data.polygons:
        a, b, c = (uv[i].uv for i in p.loop_indices)
        used += abs((b - a).cross(c - a)) / 2
        area += p.area
print(f"[02] triangles {sum(tri.values())} {tri}; atlas used {used:.0%}, {math.sqrt(used / area) * 2048 / 1000:.2f} px/mm at 2048")
bpy.ops.wm.save_as_mainfile(filepath=str(C.SOURCE / "02_runtime.blend"))
