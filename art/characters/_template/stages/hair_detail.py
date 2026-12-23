"""Short, messy hair for the bare head, and the brows (template 1.6): bent strips with painted
strands (alpha-cut from the strand sheet that stage 05 draws in the skin atlas, skin_detail.py).

The strips grow out of the cropped hair shell of stage 03 and belong to the `hair` mesh, which is
hidden while the helmet is worn; `hair_helmet` keeps the plain pressed shell. They follow the scalp
away from the whorl, lie in layers from the nape up to the crown and carry normals blended with the
head's own, so the hair shades as one soft volume. `look.hair` in character.json sets the cut."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import skin_layout as SL

DEFAULT = {
    "strips": 400, "seed": 8, "volume": 14,         # mm the hair stands off the crown
    "shell_triangles": 440,
    "whorl": [12, 118, 100],                 # where the hair turns, mm in the face frame
    "length": {"top": 54, "front": 34, "side": 36, "nape": 30, "sideburn": 14},
    "lift": {"top": 0.46, "side": 0.22}, "mess": 38, "lined": 120,
    "part": 0.25,                            # the fringe falls to the left (+) or right (-)
}
SHEET_COLS = 8
COLS = {"dense": (0, 5), "wisp": (5, 7), "brow": (7, 8)}


def _ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def settings(look):
    s = {**DEFAULT, **look.get("hair", {})}
    for k in ("length", "lift"):
        s[k] = {**DEFAULT[k], **s[k]}
    return s


def flow(P, N, s):
    """Growth direction at scalp points P (mm, face frame) with normals N: away from the whorl,
    forwards over the brow, back and down behind the temples."""
    d = P - np.array(s["whorl"], np.float32)
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    top = _ss(60, 95, P[:, 2])
    front = _ss(40, -5, P[:, 1]) * top
    side = _ss(40, 62, np.abs(P[:, 0])) * (1 - top)
    d[:, 0] += s["part"] * front
    d[:, 2] -= 0.9 * (1 - top) + 0.25 * front
    d[:, 1] += 0.75 * side * _ss(75, 30, P[:, 1])               # temples: swept back towards the ear
    d = d - N * (d * N).sum(1, keepdims=True)
    return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)


def _strip(bm, uvl, inv, pts, side, widths, col, mat, normals, nrm, under=False):
    """One strip through pts (world); records the custom normal of every loop in `normals`."""
    rows = []
    for p, sd, w in zip(pts, side, widths):
        rows.append((bm.verts.new(inv @ (p - sd * w / 2)), bm.verts.new(inv @ (p + sd * w / 2))))
    k = len(rows) - 1
    u0, u1 = (col + 0.02) / SHEET_COLS, (col + 0.98) / SHEET_COLS
    out = []
    for i in range(k):
        a, b = rows[i], rows[i + 1]
        f = bm.faces.new((a[0], a[1], b[1], b[0]))
        f.normal_update()
        mean = nrm[i] + nrm[i + 1]
        uv = [(u0, i / k), (u1, i / k), (u1, (i + 1) / k), (u0, (i + 1) / k)]
        if f.normal.dot(inv.to_3x3() @ mean) * (-1 if under else 1) < 0:
            f.normal_flip()
        f.smooth = True
        f.material_index = mat
        look = {a[0]: (uv[0], nrm[i]), a[1]: (uv[1], nrm[i]), b[1]: (uv[2], nrm[i + 1]), b[0]: (uv[3], nrm[i + 1])}
        for l in f.loops:
            (u, v), n = look[l.vert]
            l[uvl].uv = (SL.STRIP_U + u, v)
            normals[l.vert.index if l.vert.index >= 0 else id(l.vert)] = n
        out.append((f, look))
    return out


def add_locks(hair, over, report, look=None):
    """over(p): height of world point p above the hairline (m)."""
    s = settings(look or {})
    rng = np.random.default_rng(s["seed"])
    org = SL.face_frame()
    _thin_shell(hair, s["shell_triangles"])                        # the strips carry the shape now
    me, mw = hair.data, hair.matrix_world
    inv = mw.inverted()
    vol = s["volume"] / 1000.0                                     # the hair's body: the shell itself stands off
    nr = [v.normal.copy() for v in me.vertices]
    for v, n in zip(me.vertices, nr):
        w_ = mw @ v.co
        up_ = float(_ss(60, 105, (w_.z - org[2]) * 1000.0))
        v.co = v.co + n * vol * (0.18 + 0.82 * up_) * float(_ss(0.004, 0.045, over(w_)))
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    shell = [f for f in bm.faces]
    shell_tris = sum(len(f.verts) - 2 for f in shell)
    tree = BVHTree.FromBMesh(bm)
    uvl = bm.loops.layers.uv.active
    cen = np.array([tuple(mw @ f.calc_center_median()) for f in shell])
    nrm = np.array([tuple((mw.to_3x3() @ f.normal).normalized()) for f in shell])
    area = np.array([f.calc_area() for f in shell])
    P = (cen - org) * 1000.0
    ov = np.array([over(Vector(c)) for c in cen]) * 1000.0
    top = _ss(55, 95, P[:, 2])
    front = _ss(45, 5, P[:, 1]) * top
    side_edge = (1 - top) * _ss(18, 6, ov)                              # cover the shell's rim
    dens = 0.80 + 0.45 * top + 0.8 * front + 0.7 * side_edge
    w = area * (ov > 1.0) * dens
    # even spread: draw many candidates, keep the ones farthest apart
    cand = rng.choice(len(shell), size=s["strips"] * 8, p=w / w.sum())
    pts = []
    for i in cand:
        k = rng.dirichlet(np.ones(len(shell[i].verts)))
        pts.append(sum((np.array(tuple(mw @ v.co)) * q for v, q in zip(shell[i].verts, k)), np.zeros(3)))
    pts = np.array(pts)
    need = np.sqrt(area.sum() / s["strips"]) * 1.02
    keep = []
    while len(keep) < s["strips"] and need > 0.001:
        for j in range(len(pts)):
            if len(keep) >= s["strips"]:
                break
            r = need / math.sqrt(dens[cand[j]])
            if not keep or np.linalg.norm(pts[keep] - pts[j], axis=1).min() > r:
                keep.append(j)
        need *= 0.85
    keep.sort(key=lambda j: pts[j][2])                             # layered from the nape up
    centre = Vector(org + np.array([0.0, 85.0, 25.0]) / 1000.0)
    L_, H_ = s["length"], s["lift"]
    custom = {}
    made, under = [], []
    nrm_out = lambda p, c: (p - c).normalized()  # noqa: E731
    for j in keep:
        i = cand[j]
        root = Vector(pts[j])
        n = Vector(nrm[i])
        p = (pts[j] - org) * 1000.0
        o = over(root) * 1000.0
        if o < 1.0:
            continue
        tp, fr = float(_ss(55, 95, p[2])), float(_ss(40, -5, p[1]) * _ss(55, 85, p[2]))
        burn = float(_ss(18, -8, p[2]) * _ss(62, 45, p[1]))
        nape = float(_ss(20, -30, p[2]) * _ss(90, 110, p[1]))
        length = L_["side"] * (1 - tp) + L_["top"] * tp
        length = length * (1 - fr) + L_["front"] * fr
        length = length * (1 - nape) + L_["nape"] * nape
        length = length * (1 - burn) + L_["sideburn"] * burn
        length *= rng.uniform(0.75, 1.25) if fr < 0.4 else rng.uniform(0.55, 1.40)      # a staggered fringe, not a cut line
        if fr < 0.4 and p[1] < 55 and p[2] < 70:                   # around the temple: do not cover the face
            length *= 0.75 + 0.25 * float(_ss(0, 22, o))
        f0 = Vector(flow(p[None].astype(np.float32), np.array([tuple(n)], np.float32), s)[0])
        ang = math.radians(rng.normal(0, s["mess"] * (0.45 + 0.75 * tp)))
        c_, s_ = math.cos(ang), math.sin(ang)
        d = (f0 * c_ + n.cross(f0) * s_).normalized()
        wild = tp > 0.3 and rng.random() < 0.09
        lift = (H_["side"] + (H_["top"] - H_["side"]) * tp) * rng.uniform(0.5, 1.4) * (1.3 if wild else 1.0) * (1 - 0.7 * burn)
        lift *= 1 - 0.60 * max(0.0, -d.y) * tp                     # a lock that rises towards the viewer shows its dark underside
        segs = 3 if (tp > 0.15 or length > 26) else 2
        kind = "wisp" if (wild or rng.random() < 0.34) else "dense"
        col = int(rng.integers(*COLS[kind]))
        width = (rng.uniform(10, 16) if kind == "dense" else rng.uniform(10, 17)) * (0.72 + 0.28 * tp) * (1 - 0.45 * burn)
        width = min(width, 7 + 0.55 * length)
        step = length / segs / 1000.0
        q = root - n * 0.0012
        path, nn = [q], [n]
        dirn = (d + n * lift * 1.5).normalized()
        turn = rng.normal(0, 0.17) * (0.6 + 0.6 * tp)
        for k in range(segs):
            q = q + dirn * step
            hit, hn, _, dist = tree.find_nearest(inv @ q)
            hitw, hnw = mw @ hit, (mw.to_3x3() @ hn).normalized()
            clear = (0.0045 + 0.0035 * tp) * (k + 1) / segs + 0.0008
            h = (q - hitw).dot(hnw)
            if h < clear and (q - hitw).length < 0.03:
                q = q + hnw * (clear - h)
            roof = (0.006 + 0.006 * tp + (0.004 if wild else 0.0)) * (0.5 + 0.5 * (k + 1) / segs)      # tousled, never on end
            if h > roof:
                q = q - hnw * (h - roof)
            if nape > 0.2 and (q - hitw).length > 0.012:            # past the rim of the shell: no loose thread down the neck
                q = hitw + (q - hitw).normalized() * 0.012
            e_ = (np.array(q) - org) * 1000.0
            if abs(e_[0]) > 58 and 62 < e_[1] < 92 and e_[2] < 5:   # rests on the ear, never runs through it
                q = q + Vector((0, 0, (5 - e_[2]) / 1000.0)) + hnw * 0.002
            path.append(q)
            nn.append((hnw * 0.5 + (q - centre).normalized() * 0.5).normalized())
            tang = Vector(flow(((np.array(q) - org) * 1000.0)[None].astype(np.float32), np.array([tuple(hnw)], np.float32), s)[0])
            ca, sa = math.cos(ang + turn * (k + 1)), math.sin(ang + turn * (k + 1))
            tang = tang * ca + hnw.cross(tang) * sa
            sag = Vector((0, 0, -0.35 - 0.25 * fr))
            dirn = (dirn * 0.45 + tang * 0.75 + hnw * lift * (0.5 - 0.6 * (k + 1) / segs) + sag * (0.4 if tp > 0.2 else 0.2)).normalized()
        side = []
        for k in range(len(path)):
            t = (path[min(k + 1, segs)] - path[max(k - 1, 0)]).normalized()
            sd = t.cross(nn[k]).normalized()
            side.append((sd + nn[k] * math.sin(rng.normal(0, 0.22) if k == 0 else 0)).normalized())
        roll = rng.normal(0, 0.12) * tp
        side = [(sd * math.cos(roll) + nv * math.sin(roll)).normalized() for sd, nv in zip(side, nn)]
        W = [width / 1000.0 * v for v in ((0.72, 1.0, 1.0, 0.86) if segs == 3 else (0.8, 1.0, 0.9))]
        made += _strip(bm, uvl, inv, path, side, W, col, shell[0].material_index, custom, nn)
        rise = (path[-1] - path[-2]).normalized().dot(nrm_out(path[-1], centre))
        under.append((tp ** 0.5 * (rise + 0.6 + 0.5 * max(0.0, (path[-1] - centre).normalized().y)), path, side, W, col, nn))
    # Lifted locks on top show their underside, whose flipped normal would shade black: the ones that
    # rise most get a second face just below, lit like the upper side.
    under.sort(key=lambda u: -u[0])
    for _, path, side, W, col, nn in under[:s["lined"]]:
        low = []
        for k in range(1, len(path)):
            t = (path[k] - path[k - 1]).normalized()
            m = side[k].cross(t).normalized()
            low.append(m if m.dot(nn[k]) > 0 else -m)
        low = [low[0]] + low
        off = [p - m * 0.0005 for p, m in zip(path, low)]
        made += _strip(bm, uvl, inv, off[-3:], side[-3:], W[-3:], col, shell[0].material_index, custom, nn[-3:], under=True)
    strip_normals = {}
    bm.verts.index_update()
    for f, lk in made:
        for v, (_, n) in lk.items():
            strip_normals[v.index] = n
    nstrip = sum(len(f.verts) - 2 for f, _ in made)
    bm.to_mesh(me)
    bm.free()
    _set_normals(hair, strip_normals)
    report["hair"].update({"strips": len(keep), "strip_triangles": nstrip, "shell_triangles": shell_tris,
                           "triangles": nstrip + shell_tris})


def _thin_shell(o, target):
    now = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if now <= target:
        return
    m = o.modifiers.new("thin", "DECIMATE")
    m.ratio = target / now
    dg = bpy.context.evaluated_depsgraph_get()
    others = [x for x in o.modifiers if x != m and x.show_viewport]
    for x in others:
        x.show_viewport = False
    dg.update()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for x in others:
        x.show_viewport = True
    o.modifiers.remove(m)
    old, name = o.data, o.data.name
    o.data = new
    bpy.data.meshes.remove(old)
    new.name = name


def _set_normals(o, world):
    me = o.data
    me.update()
    base = [tuple(n.vector) for n in me.corner_normals]
    inv = o.matrix_world.inverted().to_3x3()
    out = []
    for l, b in zip(me.loops, base):
        n = world.get(l.vertex_index)
        out.append(tuple((inv @ n).normalized()) if n is not None else b)
    me.normals_split_custom_set(out)


def build_brows(obj, skin, spec, report, seed=3):
    """Replace the MakeHuman brow card by short strips standing off the painted brows. obj keeps its
    name, parent and material; skin: the body mesh object they grow on."""
    import skin_detail as SD
    K = {**SD.DEFAULT_SKIN, **spec.get("skin", {})}
    bw = np.array(K["brow"], float)
    org = SL.face_frame()
    tree = BVHTree.FromObject(skin, bpy.context.evaluated_depsgraph_get())
    smw, sinv = skin.matrix_world, skin.matrix_world.inverted()
    rng = np.random.default_rng(seed)
    inv = obj.matrix_world.inverted()
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    made = []
    for sx in (1, -1):
        for t in np.linspace(0.02, 0.86, 13):
            for row in (-0.35, 0.35):
                if row < 0 and rng.random() < 0.25:
                    continue
                tt = np.clip(t + rng.normal(0, 0.02), 0, 0.92)
                x = bw[0, 0] + (bw[-1, 0] - bw[0, 0]) * tt
                th = np.interp(x, bw[:, 0], bw[:, 2])
                z = np.interp(x, bw[:, 0], bw[:, 1]) + row * th
                o = Vector(org + np.array([sx * x, -80.0, z]) / 1000.0)
                hit, hn, _, _ = tree.ray_cast(sinv @ o, sinv.to_3x3() @ Vector((0, 1, 0)))
                if hit is None:
                    continue
                p, n = smw @ hit, (smw.to_3x3() @ hn).normalized()
                up = np.interp(tt, [0, 0.12, 0.35, 0.7, 1.0], [2.0, 0.9, 0.35, -0.12, -0.45]) - 0.25 * row
                d = Vector((sx, 0, up)).normalized()
                d = (d - n * d.dot(n)).normalized()
                L = 0.0085 * rng.uniform(0.8, 1.15) * (1 - 0.25 * tt)
                w = 0.0052 * rng.uniform(0.85, 1.2)
                a = p + n * 0.0001
                b = a + (d + n * 0.14).normalized() * L * 0.5
                c = b + (d - n * 0.04).normalized() * L * 0.5
                h2, n2, _, _ = tree.find_nearest(sinv @ c)
                c2, n2 = smw @ h2, (smw.to_3x3() @ n2).normalized()
                if (c - c2).dot(n2) < 0.0006:
                    c = c2 + n2 * 0.0006
                sd = d.cross(n).normalized()
                made += _strip(bm, uvl, inv, [a, b, c], [sd] * 3, [w, w, w * 0.8], COLS["brow"][0], 0, {}, [n, n, n2])
    bm.verts.index_update()
    nr = {v.index: n for f, lk in made for v, (_, n) in lk.items()}
    mat = obj.data.materials[0] if obj.data.materials else None
    me = bpy.data.meshes.new(obj.data.name)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    if obj.data.shape_keys:
        obj.shape_key_clear()
    obj.data = me
    obj.vertex_groups.clear()
    _set_normals(obj, nr)
    report["brows"] = {"triangles": sum(len(p.vertices) - 2 for p in me.polygons)}
