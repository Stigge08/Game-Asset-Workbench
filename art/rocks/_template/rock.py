"""Shared rock template: models fractured, bedded rock as a distance field and turns it into game meshes.

  blender -b --factory-startup --python art/rocks/<name>/scripts/build.py -- art/rocks/<name>/rock.json [--only a,b]

A build.py does `from rock import *`, defines one distance function per kind and calls build(). Rocks carry no texture
of their own: the game colours them with ground.rock, projected in world space, so they match the cliffs around them.
Metres, Z up here and Y up in the exported file. Writes <name>/source/rock_raw.glb and rock.json (gitignored).
"""
import json, math, os, sys, time
import bpy, bmesh, openvdb
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
SPEC_PATH = os.path.abspath(argv[0]); SPEC = json.load(open(SPEC_PATH))
ONLY = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
OUT = os.path.join(os.path.dirname(SPEC_PATH), "source"); os.makedirs(OUT, exist_ok=True)


def noise(p, scale, seed):
    """Smooth noise from about -1 to 1; `scale` is the size of a lump in metres, one number or one per axis."""
    q = [c / s for c, s in zip(p, np.broadcast_to(scale, 3))]; g = np.random.default_rng(seed).uniform(-1, 1, (32, 32, 32)).astype(np.float32)
    i = [np.floor(c).astype(np.int32) for c in q]; f = [c - k for c, k in zip(q, i)]; f = [c * c * (3 - 2 * c) for c in f]; i = [k & 31 for k in i]; j = [(k + 1) & 31 for k in i]
    mix = lambda a, b, t: a + (b - a) * t
    row = lambda y, z: mix(g[i[0], y, z], g[j[0], y, z], f[0])
    return mix(mix(row(i[1], i[2]), row(j[1], i[2]), f[1]), mix(row(i[1], j[2]), row(j[1], j[2]), f[1]), f[2]) * 1.5


def smax(a, b, k):
    """Maximum with a rounded edge k metres wide."""
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)


def cuts(p, planes, k):
    """Solid left after cutting along planes given as (direction, distance from the centre)."""
    d = None
    for n, r in planes:
        n = np.array(n, float); n /= np.linalg.norm(n); e = p[0] * n[0] + p[1] * n[1] + p[2] * n[2] - r
        d = e if d is None else smax(d, e, k)
    return d


def turned(rx, ry, rz):
    """Rotation from world to rock axes for a rock that lies tilted by these degrees."""
    from mathutils import Euler
    return [list(m) for m in Euler([math.radians(a) for a in (rx, ry, rz)]).to_matrix().transposed()]


def beds(p, thick, depth, seed, groove=.35, tilt=(.10, .05)):
    """Layers of uneven thickness that stand out or lie back by up to `depth`, with a groove at each joint. Add it to a distance."""
    r = np.random.default_rng(seed); h = p[2] + p[0] * tilt[0] + p[1] * tilt[1] + noise(p, (thick * 9, thick * 9, thick * 6), seed + 1) * thick * .35
    edge = np.cumsum(r.uniform(.45, 1.6, 400)) * thick; edge -= edge[200]; i = np.searchsorted(edge, h); i = np.clip(i, 1, 399)
    near = np.minimum(h - edge[i - 1], edge[i] - h) / thick
    return r.uniform(0, 1, 401)[i] ** 1.4 * depth + np.exp(-(near / .09) ** 2) * depth * groove, i


def blocks(p, size, depth, seed, layer, groove=.5):
    """Upright joints: splits the plan into cells, and sets every cell of every layer back by its own amount."""
    r = np.random.default_rng(seed); x, y = p[0] / size, p[1] / size; x = x + noise(p, size * 2.2, seed + 2) * .13; y = y + noise(p, size * 2.2, seed + 3) * .13
    i, j = np.floor(x).astype(int), np.floor(y).astype(int); best = np.full(x.shape, 9., np.float32); second = best.copy(); cell = np.zeros(x.shape, int)
    jx, jy = r.uniform(.12, .88, (2, 64, 64))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            u, v = (i + a) & 63, (j + b) & 63; d = np.maximum(abs(i + a + jx[u, v] - x), abs(j + b + jy[u, v] - y) * .9)      # square distance: blocks, not bubbles
            new = d < best; second = np.where(new, best, np.minimum(second, d)); cell = np.where(new, u * 64 + v, cell); best = np.where(new, d, best)
    back = r.uniform(0, 1, (4096, 41))[cell, layer % 41] ** 1.8
    return back * depth + np.exp(-((second - best) / .10) ** 2) * depth * groove


def mesh_of(f, lo, hi, cells, wear=0):
    """Mesh of the surface where f is zero inside the box lo..hi. wear (m) rounds edges and removes slivers."""
    h = max(b - a for a, b in zip(lo, hi)) / cells; ax = [np.arange(a - 2 * h, b + 3 * h, h, dtype=np.float32) for a, b in zip(lo, hi)]
    d = np.clip(f(np.meshgrid(*ax, indexing="ij", sparse=False)).astype(np.float32), -8 * h, 8 * h)
    for _ in range(round((wear / h) ** 2)):
        for a in range(3):
            d = (np.roll(d, 1, a) + d * 2 + np.roll(d, -1, a)) / 4
    g = openvdb.FloatGrid(1.0); g.copyFromArray(np.clip(d / h, -4, 4))
    v, q = g.convertToQuads(0.0); v = v * h + np.array([a[0] for a in ax]); me = bpy.data.meshes.new("high"); me.from_pydata(v.tolist(), [], q[:, ::-1].tolist()); me.update()
    return me


def largest(me, floor):
    """Keep the biggest connected part and drop the flat underside, which is never seen."""
    b = bmesh.new(); b.from_mesh(me); left, best = set(b.verts), []
    while left:
        s = [left.pop()]; part = list(s)
        while s:
            for e in s.pop().link_edges:
                for w in e.verts:
                    if w in left:
                        left.discard(w); s.append(w); part.append(w)
        best = part if len(part) > len(best) else best
    keep = set(best); bmesh.ops.delete(b, geom=[v for v in b.verts if v not in keep], context="VERTS")
    b.normal_update(); bmesh.ops.delete(b, geom=[x for x in b.faces if x.normal.z < -.8 and x.calc_center_median().z < floor + .02 * SIZE], context="FACES")
    if sum(x.normal.dot(x.calc_center_median() - Vector((0, 0, floor))) for x in b.faces) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    b.to_mesh(me); b.free(); return me


def reduce(o, tris, name):
    c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); c.name = c.data.name = name
    bpy.context.view_layer.objects.active = c; m = c.modifiers.new("t", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=m.name)
    for _ in range(3):
        n = len(c.data.polygons)
        if n <= tris:
            break
        m = c.modifiers.new("d", "DECIMATE"); m.ratio = tris / n * .998; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier=m.name)
    return c


def shade(c, tree, kd, normal, size):
    """Normals and occlusion come from the full-detail rock, so every level is lit alike."""
    me = c.data; edge = float(np.median([(me.vertices[a].co - me.vertices[b].co).length for a, b in (e.vertices for e in me.edges)])); ao = []
    r = np.random.default_rng(1); dirs = r.normal(size=(72, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    loops, corner = [None] * len(me.loops), [[] for _ in me.vertices]
    for p in me.polygons:
        for l in p.loop_indices:
            corner[me.loops[l].vertex_index].append((l, np.array(p.normal), p.area))
    for v in me.vertices:
        near = normal[[i for _, i, _ in (kd.find_range(v.co, edge * .30) or [kd.find(v.co)])]]; sides = []
        for l, n, a in sorted(corner[v.index], key=lambda c: -c[2]):                  # faces that meet at a sharp edge keep their own normal: crisp breaks, and no smeared texture
            for g in sides:
                if n @ g[0] > .80:
                    g[1].append(l); break
            else:
                sides.append((n, [l]))
        for g, ls in sides:
            part = near[near @ g > .7]; n = part.sum(0) + g * max(len(part), 1) * .5; n = Vector(n / np.linalg.norm(n))
            for l in ls:
                loops[l] = n
        n = v.normal; s = v.co + n * size * .012; hit = tot = 0.
        for d in dirs:
            w = float(d[0] * n.x + d[1] * n.y + d[2] * n.z)
            if w <= .05:
                continue
            tot += w; h = tree.ray_cast(s, Vector(d), size * .7)[3]
            if h is not None:
                hit += w * (1 - h / (size * .7)) ** .5
        ao.append(1 - .85 * hit / max(tot, 1e-6))
    me.normals_split_custom_set(loops); a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.repeat(np.array(ao)[:, None], 4, 1).astype(np.float32).ravel())


def hull(points, most=28):
    """Convex hull with few corners, in glTF axes."""
    b = bmesh.new(); [b.verts.new(p) for p in points]; r = bmesh.ops.convex_hull(b, input=b.verts); bmesh.ops.delete(b, geom=[x for x in set(r["geom_interior"] + r["geom_unused"]) if isinstance(x, bmesh.types.BMVert)], context="VERTS")
    v = [x.co.copy() for x in b.verts]; b.free()
    while len(v) > most:                                                         # drop the corner whose loss changes the hull least
        i = min(range(len(v)), key=lambda k: min((v[k] - w).length for w in v if w is not v[k])); v.pop(i)
    return [[round(p.x, 3), round(p.z, 3), round(-p.y, 3)] for p in v]


SIZE = 1.0


def build(kinds):
    global SIZE
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mat = bpy.data.materials.new(SPEC["name"] + "_rock"); info = []; keep = []
    for v in SPEC["variants"]:
        if ONLY and v["id"] not in ONLY:
            continue
        t = time.time(); w, d, h = v["size"]; SIZE = max(w, d, h); base = v["baseDepth"]
        field = kinds[v["kind"]](v); grow = v.get("room", .12) * SIZE
        solid = lambda p: np.maximum(field(p), -base - p[2]); box = (-w / 2 - grow, -d / 2 - grow, -base), (w / 2 + grow, d / 2 + grow, h + grow)
        me = mesh_of(solid, *box, v.get("cells", 170), v.get("wear", 0))
        largest(me, -base); high = bpy.data.objects.new("high", me); bpy.context.collection.objects.link(high)
        tree = BVHTree.FromObject(high, bpy.context.evaluated_depsgraph_get()); kd = KDTree(len(me.vertices)); [kd.insert(x.co, i) for i, x in enumerate(me.vertices)]; kd.balance()
        normal = np.zeros(len(me.vertices) * 3); me.vertex_normals.foreach_get("vector", normal); normal = normal.reshape(-1, 3)
        src, lods, wide = high, [], None
        for i, n in enumerate(v["triangles"]):
            name = f"{SPEC['name']}_{v['id']}_lod{i}"
            if i == len(v["triangles"]) - 1 and hasattr(field, "far"):                  # simple bodies keep the skyline better than a collapsed mesh
                fm = bpy.data.meshes.new(name); fm.from_pydata(*field.far()); fm.update(); src = bpy.data.objects.new(name, fm); bpy.context.collection.objects.link(src)
                bpy.context.view_layer.objects.active = src; tm = src.modifiers.new("t", "TRIANGULATE"); bpy.ops.object.modifier_apply(modifier=tm.name)
            else:
                src = reduce(src, n, name)
            if len(src.data.polygons) > n:                                       # collapsing got stuck in cracks: start from a coarse mesh instead
                bpy.data.objects.remove(src); rough = bpy.data.objects.new("rough", largest(mesh_of(solid, *box, 22), -base)); bpy.context.collection.objects.link(rough); src = reduce(rough, n, name); src.name = name; bpy.data.objects.remove(rough)
            shade(src, tree, kd, normal, SIZE); src.data.materials.clear(); src.data.materials.append(mat); keep.append(src)
            q = np.array([x.co for x in src.data.vertices]); ext = np.concatenate([[np.ptp(q @ np.array([math.cos(a), math.sin(a), 0])) for a in np.linspace(0, math.pi, 8, endpoint=False)], [q[:, 2].max()]]); wide = ext if wide is None else wide
            lods.append({"outline": round(float(np.abs(ext / wide - 1).max()), 3), "node": src.name, "triangles": len(src.data.polygons)})
        co = np.array([x.co for x in keep[-len(lods)].data.vertices]); k = v.get("hulls", 1); q = np.linspace(co[:, 0].min(), co[:, 0].max(), k + 1)
        col = [{"shape": "hull", "points": hull(co[(co[:, 0] >= q[i] - .02 * w) & (co[:, 0] <= q[i + 1] + .02 * w)])} for i in range(k)]
        lo, up = co.min(0), co.max(0)
        info.append({"id": v["id"], "kind": v["kind"], "height": round(float(up[2]), 3), "radius": round(float(np.hypot(co[:, 0], co[:, 1]).max()), 3), "baseDepth": base,
                     "bounds": {"min": [round(float(x), 3) for x in (lo[0], lo[2], -up[1])], "max": [round(float(x), 3) for x in (up[0], up[2], -lo[1])]}, "lods": lods, "collision": col})
        bpy.data.objects.remove(high); print("ROCK", v["id"], [(l["triangles"], l["outline"]) for l in lods], info[-1]["bounds"], f"{time.time() - t:.0f}s", flush=True)
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in keep]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "rock_raw.glb"), use_selection=True, export_yup=True, export_apply=True, export_texcoords=False, export_normals=True, export_vertex_color="ACTIVE", export_all_vertex_colors=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "rock.blend")); json.dump({"variants": info}, open(os.path.join(OUT, "rock.json"), "w"), indent=1)
