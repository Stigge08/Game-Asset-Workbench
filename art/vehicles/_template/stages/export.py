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
import tracks as TK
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
HIDE = [b.name for b in arm.data.bones if b.name.endswith("_flat")]                        # shown only once a tyre has lost its air
CLEAR = SPEC.get("glassAlpha")                                                             # clear panes: one sees the people inside
while WRECK and len(me.materials) > 1:                                                     # empty slots where the glass was
    me.materials.pop(index=len(me.materials) - 1)
if not WRECK and "glass" in keys:
    bpy.data.materials[f"M_{NAME}_glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = CLEAR or 0.95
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


def export(ob, path, rig=True, also=None):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    if also:
        also.select_set(True)
    if rig:
        arm.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_def_bones=False,
                              export_influence_nb=4, export_vertex_color="NONE", export_image_format="AUTO", export_attributes="_LOCK" in ob.data.attributes)


def boxed(bm, part):
    """Swap a thin or small part for its bounding box, with the texture of its largest face. Returns the new corners."""
    pl, dl, uvl = bm.faces.layers.int["part"], bm.verts.layers.deform.active, bm.loops.layers.uv.active
    fs = [f for f in bm.faces if f[pl] == part]
    most, side = max(f.calc_area() for f in fs), np.sign(np.mean([v.co.x for f in fs for v in f.verts]))
    big = max((f for f in fs if f.calc_area() > 0.6 * most), key=lambda f: round(f.normal.x * side, 2) + 0.01 * f.calc_area() / most)      # the side that faces outwards
    n, w, mat = big.normal.copy(), dict(big.verts[0][dl].items()), big.material_index
    loops = [l for f in fs if f.normal.dot(n) > 0.95 for l in f.loops]
    P, T = np.array([l.vert.co for l in loops]), np.array([l[uvl].uv for l in loops])
    M = np.linalg.lstsq(P - P.mean(0), T - T.mean(0), rcond=1e-4)[0]
    lo, hi = T.min(0), T.max(0)
    X = np.array([v.co for f in fs for v in f.verts])
    a, b = X.min(0), X.max(0)
    bmesh.ops.delete(bm, geom=fs, context="FACES")
    vs = [bm.verts.new([(a, b)[i >> k & 1][k] for k in range(3)]) for i in range(8)]
    for v in vs:
        for g, x in w.items():
            v[dl][g] = x
    for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        f = bm.faces.new([vs[i] for i in q])
        f[pl], f.smooth, f.material_index = part, False, mat
        for l in f.loops:
            l[uvl].uv = np.clip((np.array(l.vert.co) - P.mean(0)) @ M + T.mean(0), lo, hi)
    return vs


def plain(bm, part, kind):
    """Swap a part for the simplest thing that looks the same from far off: a blade for a flat strip that shows from both sides ("strips"), a wheel for an eight-sided disc ("discs"). Returns the new corners."""
    pl, dl, uvl = bm.faces.layers.int["part"], bm.verts.layers.deform.active, bm.loops.layers.uv.active
    fs = [f for f in bm.faces if f[pl] == part]
    big = max(fs, key=lambda f: f.calc_area())
    w, mat = dict(big.verts[0][dl].items()), big.material_index
    X = np.array([v.co for v in {v for f in fs for v in f.verts}])
    mid = (X.min(0) + X.max(0)) / 2
    if kind == "strips":
        ax = np.linalg.svd(X - X.mean(0), full_matrices=False)[2]                          # along, across, thickness
        t = (X - X.mean(0)) @ ax.T
        lo, hi = t.min(0), t.max(0)
        P = [X.mean(0) + ax[0] * a + ax[1] * b for a, b in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
        flat = [f for f in fs if abs(np.dot(f.normal, ax[2])) > 0.8] or [big]
        flat = [f for f in flat if np.dot(f.normal, ax[2]) * np.dot(flat[0].normal, ax[2]) > 0]
        rings = [(0, 1, 2, 3), (3, 2, 1, 0)]
    else:
        r = (X.max(0) - X.min(0))[1:].max() / 2
        P = [np.array((x, mid[1] + r * np.cos(a), mid[2] + r * np.sin(a))) for x in (X[:, 0].min(), X[:, 0].max()) for a in np.arange(8) * np.pi / 4 + np.pi / 8]
        flat = [big]
        rings = [tuple(range(8)), tuple(range(15, 7, -1))] + [(i, i + 8, (i + 1) % 8 + 8, (i + 1) % 8) for i in range(8)]
    L = [l for f in flat for l in f.loops]
    A, T = np.array([l.vert.co for l in L]), np.array([l[uvl].uv for l in L])
    M = np.linalg.lstsq(A - A.mean(0), T - T.mean(0), rcond=1e-3)[0] * (kind == "strips")
    lo, hi, ca, ct = T.min(0), T.max(0), A.mean(0), T.mean(0)
    bmesh.ops.delete(bm, geom=fs, context="FACES")
    out = []
    for k, ring in enumerate(rings):                                                       # corners of their own: every face stays flat
        vs = [bm.verts.new(P[i]) for i in ring]
        for v in vs:
            for g, x in w.items():
                v[dl][g] = x
        f = bm.faces.new(vs)
        f.normal_update()
        if kind == "discs" and np.dot(f.normal, np.array(f.calc_center_median()) - mid) < 0:
            f.normal_flip()
        f[pl], f.smooth, f.material_index = part, False, mat
        for l in f.loops:
            l[uvl].uv = np.clip((np.array(l.vert.co) - ca) @ M + ct, lo, hi)
        out += vs
    return out


def heal(data):
    """Merging edges drags the texture across seams. Give every stretched face the picture of the nearest original surface again."""
    uvs = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uvs)
    uvs = uvs.reshape(-1, 2)
    top = uvs[:, 1]
    good = [p for p in me.polygons if p.area > 4e-4 and top[p.loop_start] < 1 - 17 / 2048 and p.material_index == 0]
    own, now, mine, trees = np.empty(len(me.polygons), int), np.empty(len(data.polygons), int), {}, {}
    me.attributes["part"].data.foreach_get("value", own)
    data.attributes["part"].data.foreach_get("value", now)
    for p in good:
        mine.setdefault(own[p.index], []).append(p)
    points = [v.co.copy() for v in me.vertices]
    size = lambda p, uv: max(np.linalg.norm(uv[a] - uv[p.loop_start]) for a in range(p.loop_start + 1, p.loop_start + p.loop_total)) / max(1e-4, max((data.vertices[a].co - data.vertices[p.vertices[0]].co).length for a in p.vertices[1:]))     # noqa: E731
    usual = np.median([np.linalg.norm(uvs[p.loop_start + 1] - uvs[p.loop_start]) / max(1e-4, (me.vertices[p.vertices[1]].co - me.vertices[p.vertices[0]].co).length) for p in good])
    new = np.empty(len(data.loops) * 2)
    data.uv_layers.active.data.foreach_get("uv", new)
    new, fixed = new.reshape(-1, 2), 0
    for p in data.polygons:
        ls = range(p.loop_start, p.loop_start + p.loop_total)
        if p.material_index or p.area < 1e-6 or all(new[a][1] > 1 - 17 / 2048 for a in ls) or size(p, new) < 1.7 * usual:
            continue
        k = now[p.index]
        if k not in mine:
            continue
        if k not in trees:
            trees[k] = BVHTree.FromPolygons(points, [tuple(q.vertices) for q in mine[k]])
        hits = [h for h in trees[k].find_nearest_range(p.center, 0.15) if h[1].dot(p.normal) > 0.8] or [trees[k].find_nearest(p.center)]
        g = mine[k][max(hits, key=lambda h: mine[k][h[2]].area / (0.02 + h[3]))[2]]
        P, T = np.array([me.vertices[i].co for i in g.vertices]), uvs[g.loop_start:g.loop_start + g.loop_total]
        M = np.linalg.lstsq(P - P.mean(0), T - T.mean(0), rcond=1e-3)[0]
        for a in ls:
            new[a] = (np.array(data.vertices[data.loops[a].vertex_index].co) - P.mean(0)) @ M + T.mean(0)
        fixed += 1
    data.uv_layers.active.data.foreach_set("uv", np.clip(new, 0, 1).ravel())
    print(f"[heal] {fixed} of {len(data.polygons)} faces", flush=True)


def rematch(q, px):
    """A merged face can reach across a texture seam into the picture of another part. Compare its colours with those of the original surface; where they differ, put its corners on the nearest places within one connected piece of the picture, the piece that fits best."""
    pix, small = {}, {}
    for i, m in enumerate(me.materials):
        if m in mats.values():
            im = m.node_tree.nodes["base"].image
            full = np.array(im.pixels[:], np.float32).reshape(im.size[1], im.size[0], 4)[..., :3]
            pix[i], k = full[::4, ::4], im.size[0] // px
            small[i] = full.reshape(px, k, px, k, 3).mean((1, 3))                          # as it ships at this level, with what bleeds in
    def colour(i, uv, src=pix):
        a = src[i]
        k = np.clip((np.atleast_2d(uv) * (a.shape[1], a.shape[0])).astype(int), 0, (a.shape[1] - 1, a.shape[0] - 1))
        return a[k[:, 1], k[:, 0]]
    uvs, new = np.empty(len(me.loops) * 2), np.empty(len(q.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uvs), q.uv_layers.active.data.foreach_get("uv", new)
    uvs, new, now = uvs.reshape(-1, 2), new.reshape(-1, 2), np.empty(len(q.polygons), int)
    q.attributes["part"].data.foreach_get("value", now)
    mine, trees, maps, points, fixed, left = {}, {}, {}, [v.co.copy() for v in me.vertices], 0, 0
    for p in me.polygons:
        if p.material_index in pix and p.area > 1e-6:
            mine.setdefault((pid[p.index], p.material_index), []).append(p)
    def flat(p):                                                                            # place in the vehicle -> place in the picture, for one original face
        if p.index not in maps:
            P, T = np.array([points[i] for i in p.vertices]), uvs[p.loop_start:p.loop_start + p.loop_total]
            maps[p.index] = P.mean(0), T.mean(0), np.linalg.lstsq(P - P.mean(0), T - T.mean(0), rcond=1e-3)[0]
        c, t, M = maps[p.index]
        return lambda x: (np.asarray(x) - c) @ M + t
    lead = list(range(len(me.polygons)))                                                    # connected pieces of the picture
    def root(i):
        while lead[i] != i:
            lead[i] = i = lead[lead[i]]
        return i
    seen = {}
    for p in me.polygons:
        for a in p.loop_indices:
            key = (me.loops[a].vertex_index, round(uvs[a][0] * 8192), round(uvs[a][1] * 8192))
            lead[root(p.index)] = root(seen.setdefault(key, p.index))
    pieces, ptrees = {}, {}
    for (part, mat), fs in mine.items():
        for g in fs:
            pieces.setdefault((part, mat, root(g.index)), []).append(g)
    def placed(k, V):
        if k not in ptrees:
            ptrees[k] = BVHTree.FromPolygons(points, [tuple(g.vertices) for g in pieces[k]])
        out = []
        for x in V:
            h = ptrees[k].find_nearest(Vector(x))
            out.append(flat(pieces[k][h[2]])(h[0]))
        return np.array(out)
    W3 = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4), (3, 3, 1), (1, 3, 3), (3, 1, 3)], float)
    W3 /= W3.sum(1, keepdims=True)
    def dense(V, T):                                                                       # pixels per metre, as a share of the sheet
        x, y = V[1] - V[0], V[2] - V[0]
        a, b = T[1] - T[0], T[2] - T[0]
        return (abs(a[0] * b[1] - a[1] * b[0]) / max(1e-9, np.linalg.norm(np.cross(x, y)))) ** 0.5
    usual = {i: np.median([dense(np.array([points[v] for v in g.vertices[:3]]), uvs[g.loop_start:g.loop_start + 3]) for g in me.polygons if g.material_index == i and g.area > 0.01]) for i in pix}
    still = tuple(x for x in SPEC["lods"].get("lock", ()) if x in SPEC["lods"].get("hold", ())) or ("\0",)    # not merged, so nothing to mend
    for p in q.polygons:
        k = (now[p.index], p.material_index)
        if p.area < 0.004 or k not in mine or parts[now[p.index]].startswith(still):
            continue
        if k not in trees:
            trees[k] = BVHTree.FromPolygons(points, [tuple(g.vertices) for g in mine[k]])
        ls = list(p.loop_indices)[:3]
        V = np.array([q.vertices[q.loops[a].vertex_index].co for a in ls])
        at = W3 @ V
        hits = [trees[k].find_nearest(Vector(x)) for x in at]
        near = [mine[k][h[2]] for h in hits]
        want = np.concatenate([colour(k[1], flat(g)(h[0])) for g, h in zip(near, hits)])
        # a scrap of picture made for a hidden spot must not be drawn out over a face that shows: its neighbours on the sheet bleed in
        off = lambda uv: float(np.abs(colour(k[1], W3 @ uv, small) - want).max(1).mean()) + 0.2 * (dense(V, uv) < 0.35 * usual[k[1]])          # noqa: E731
        have = off(new[ls])
        if have < 0.035:
            continue
        tries = [(j, placed((*k, j), V)) for j in sorted({root(g.index) for g in near + [mine[k][h[2]] for h in trees[k].find_nearest_range(p.center, 0.5) if h[1].dot(p.normal) > 0.6]})]
        best, j = min((off(uv), j) for j, uv in tries)
        left += min(best, have) > 0.10
        if best < 0.75 * have:
            fixed += 1
            new[list(p.loop_indices)] = placed((*k, j), [q.vertices[q.loops[a].vertex_index].co for a in p.loop_indices])
    q.uv_layers.active.data.foreach_set("uv", new.ravel())
    print(f"[match] {fixed} changed, {left} still off, of {len(q.polygons)} faces", flush=True)


def reshade(q, deg):
    """Shading worked out anew from the simplified faces: smooth across edges below deg degrees, within one part. What came along from the detailed mesh leaves light patches on big panels."""
    at, limit = np.empty(len(q.polygons), int), np.cos(np.radians(deg))
    q.attributes["part"].data.foreach_get("value", at)
    around = {}
    for p in q.polygons:
        for i in p.vertices:
            around.setdefault((at[p.index], tuple(round(x, 4) for x in q.vertices[i].co)), []).append(p)
    nor = np.empty((len(q.loops), 3), np.float32)
    for p in q.polygons:
        for a in p.loop_indices:
            near = around[(at[p.index], tuple(round(x, 4) for x in q.vertices[q.loops[a].vertex_index].co))]
            n = sum((f.normal * f.area for f in near if f.normal.dot(p.normal) >= limit), Vector())
            nor[a] = n.normalized() if n.length > 1e-9 else p.normal
    q.normals_split_custom_set(nor.tolist())


def patches(shades, px):
    """Places on the body sheet that still show an even tone after it is shrunk to px and compressed: one for each shade of the chain's colour swatch."""
    k = 2048 // px
    read = lambda s: np.array(mats[SHEETS[0]].node_tree.nodes[s].image.pixels[:], np.float32).reshape(2048, 2048, 4)[..., :3]     # noqa: E731
    orm = next(n.name for n in mats[SHEETS[0]].node_tree.nodes if n.type == "TEX_IMAGE" and n.image.name.endswith("orm.png"))
    col, orm = read("base"), read(orm)
    at = names.index("track")
    tone = col[-10:-6, at * 16 + 6:at * 16 + 10].reshape(-1, 3).mean(0) ** 2.2
    small = lambda a, n: a.reshape(2048 // n, n, 2048 // n, n, 3).mean((1, 3))             # noqa: E731
    c, o_ = small(col, k), small(orm, k)
    pad = lambda a, f: f(np.stack([np.roll(a, (y, x), (0, 1)) for y in range(-3, 4) for x in range(-3, 4)]), 0)     # noqa: E731
    lo, hi, out = pad(c, np.min), pad(c, np.max), []
    for s in shades:
        want = (tone * s) ** (1 / 2.2)
        cost = 4 * np.abs(c - want).sum(2) + 4 * np.abs((c - c.mean(2, keepdims=True)) - (want - want.mean())).sum(2) + (hi - lo).sum(2) + 0.5 * np.maximum(0, 0.75 - o_[..., 1]) + 0.7 * o_[..., 2]
        cost[:4] = cost[-4:] = cost[:, :4] = cost[:, -4:] = 9
        y, x = np.unravel_index(cost.argmin(), cost.shape)
        print(f"[belt] want {np.round(want, 3)} got {np.round(c[y, x], 3)} rough {o_[y, x, 1]:.2f}", flush=True)
        out.append(((x + 0.5) / px, (y + 0.5) / px))
    return out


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
    tracked, chain = bool(me.shape_keys), None
    if tracked and lod >= 2:                                                               # a plain belt does not show that it rolls
        ob.shape_key_clear()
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
    held = []
    for p in range(len(parts)) if lod >= 2 else ():
        if ok[p] and parts[p].startswith(tuple(SPEC.get("lods", {}).get("hold", ["\0"]))):  # flat plates whose edges must stay straight
            fs = [f for f in bm.faces if f[bm.faces.layers.int["part"]] == p]
            if lod >= 3:                                                                    # further off only the face that shows
                most, mid = max(f.calc_area() for f in fs), Vector((0, 0, 1))
                gone = [f for f in fs if f.calc_area() < 0.5 * most or f.normal.dot(f.calc_center_median() - mid) < 0]
                fs = [f for f in fs if f not in gone]
                bmesh.ops.delete(bm, geom=gone, context="FACES")
            held += list({v for f in fs for v in f.verts})
            continue
        if ok[p] and parts[p].startswith(tuple(SPEC.get("lods", {}).get("boxes", ["\0"]))) and "bolts" not in parts[p]:
            held += boxed(bm, p)
        for kind in ("strips", "discs") if lod >= 3 else ():
            if ok[p] and any(k in parts[p] for k in SPEC.get("lods", {}).get(kind, ())):
                held += plain(bm, p, kind)
    if tracked and lod == 1:
        TK.thin(bm, parts)
    elif tracked and lod >= 2:
        TK.belt(bm, parts, 2 if lod == 2 else 6, patches((0.22, 0.50) if lod == 2 else (0.32, 0.45), BUD[lod][2]))
    bm.verts.index_update()
    held = {v.index for v in held if v.is_valid}
    if tracked and lod >= 2:
        held |= {v.index for f in bm.faces if parts[f[bm.faces.layers.int["part"]]].startswith("track_") for v in f.verts}
    bm.to_mesh(ob.data)
    bm.free()
    if tracked and lod < 2:
        chain = TK.split(ob, parts)
    tris = sum(len(p.vertices) - 2 for x in (ob, chain) if x for p in x.data.polygons)
    collapse = SPEC.get("lods", {}).get("collapse")
    collapse = collapse[lod] if isinstance(collapse, list) else collapse if WRECK and lod == 2 else None
    if collapse and tris > collapse:                                                       # sheet seams stop the optimizer early, so collapse edges here first
        bpy.context.view_layer.objects.active = ob
        mod = ob.modifiers.new("far", "DECIMATE")
        mod.ratio = min(1.0, collapse / tris)
        if held:                                                                           # boxes and belts are as simple as they get
            fixed = sum(1 for p in ob.data.polygons for _ in range(len(p.vertices) - 2) if p.vertices[0] in held)
            mod.ratio = min(1.0, collapse / tris)
            ob.vertex_groups.new(name="soft").add([i for i in range(len(ob.data.vertices)) if i not in held], 1.0, "REPLACE")
            mod.vertex_group = "soft"
            print(f"[lod{lod}] {fixed} triangles held", flush=True)
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_move_to_index(modifier="far", index=0)
            bpy.ops.object.modifier_apply(modifier="far")
        if "soft" in ob.vertex_groups:
            ob.vertex_groups.remove(ob.vertex_groups["soft"])
        if tracked:
            heal(ob.data)
        elif SPEC.get("lods", {}).get("reshade"):
            rematch(ob.data, BUD[lod][2])
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if collapse and SPEC.get("lods", {}).get("reshade"):
        deg = SPEC["lods"]["reshade"]
        reshade(ob.data, deg[lod] if isinstance(deg, list) else deg)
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
            if chain:
                chain.data.materials[i] = c
            if m in mats.values():
                surface(c, next(k for k in mats if m is mats[k]), schemes[0], normal=False)
            elif lod >= 2 and m is not blur and not CLEAR:
                c.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 1.0
                c.surface_render_method = "DITHERED"
    lock = tuple(SPEC.get("lods", {}).get("lock", ())) if lod else ()                       # large flat shapes with paint on them: the optimizer leaves their corners alone
    if lock:
        q = ob.data
        mark = np.zeros(len(q.vertices), np.float32)
        for p, a in zip(q.polygons, q.attributes["part"].data):
            if parts[a.value].startswith(lock):
                mark[list(p.vertices)] = 1
        q.attributes.new("_LOCK", "FLOAT", "POINT").data.foreach_set("value", mark)
    hold = o.name
    o.name, ob.name = "hidden", NAME
    raw = SRC / f"{NAME}_lod{lod}_raw.glb"
    if chain:
        chain.name = f"{NAME}_tracks"
    export(ob, raw, also=chain)
    ob.name, o.name = "used", hold
    ratio = 1.0 if not lod else min(1.0, TARGET[lod] / tris)
    print(f"[lod{lod}] {tris} triangles before simplifying", flush=True)
    run(raw, EXP / f"{NAME}_lod{lod}.glb", "--tex", BUD[lod][2], "--ao-tex", BUD[lod][2] // 2, "--normal-rdo", 2, *(["--hide", ",".join(HIDE)] if HIDE else []), *(["--color-quality", 240, "--orm-quality", 230] if not lod else []), *(["--simplify", f"{ratio:.4f}", "--simplify-error", BUD[lod][1]] if ratio < 1 else []))
    bpy.data.objects.remove(ob)
    if chain:
        bpy.data.objects.remove(chain)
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
