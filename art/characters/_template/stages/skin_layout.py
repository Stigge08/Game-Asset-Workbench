"""UV layout of the skin texture set (template 1.6).

MakeHuman's body layout gives the whole face about 350 of the 2048 texels, with the eyes, nose and
mouth squeezed most, and leaves half of the map empty because the clothed body is cut away. Here the
face is cut from the head island along the front of the ears and the jaw, unwrapped with
the least stretch and given the largest cell (about 0.2 mm per texel); scalp, neck, forearms and the
inside of the mouth share a small one. Hair strips read a painted strand sheet from their own cell."""
from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np

# (u0, v0, width, height)
FACE = (0.004, 0.374, 0.622, 0.622)
REST = (0.004, 0.004, 0.622, 0.362)
HAIR = (0.636, 0.636, 0.360, 0.360)          # shell of hair and hair_helmet
STRANDS = (0.636, 0.372, 0.360, 0.256)       # strand sheet of the hair and brow strips
EYES = (0.636, 0.170, 0.194, 0.194)
LASHES = (0.836, 0.204, 0.160, 0.160)
STRIP_U = 2.0                                # strips store their sheet coordinates shifted by this in U


def floor_lift():
    """Metres stage 06 has raised the character so far (0 before it ran)."""
    lift = bpy.context.scene.get("floor_lift")
    if lift is None:                                    # built before stage 06 recorded it: 06 renames Root to root
        rig = bpy.data.objects.get("rig")
        lift = 0.020 if rig is not None and "root" in rig.data.bones else 0.0
    return float(lift)


def face_frame():
    """Origin of the face frame in world metres (midway between the unsculpted eye centres)."""
    f = bpy.context.scene.get("face_frame")
    if f is not None:
        return np.array(list(f), float) + np.array([0.0, 0.0, floor_lift()])
    e = bpy.data.objects["eyes"]
    v = np.array([tuple(e.matrix_world @ x.co) for x in e.data.vertices])
    return np.array([0.0, v[:, 1].mean(), v[:, 2].mean()])


def is_face(c):
    """c: a face centre in the face frame (mm)."""
    x, y, z = c
    az = math.degrees(math.atan2(abs(x), 62.0 - y))      # around the vertical axis through the ear canals
    if z > 86 or az > 96 or is_ear(c):
        return False
    return z > -124 + 0.30 * max(0.0, y)                  # ends under the jaw


def is_ear(c):
    x, y, z = c
    return abs(x) > 60.0 and 63 < y < 110 and -57 < z < 8


def place(o, uvname, cell):
    u0, v0, w, h = cell
    for d in o.data.uv_layers[uvname].data:
        u, v = d.uv
        d.uv = (u0 + min(max(u, 0.0), 1.0) * w, v0 + min(max(v, 0.0), 1.0) * h)


def place_strips(o, uvname, shell_cell):
    """Hair mesh: shell faces into shell_cell, strips (U >= STRIP_U) into the strand sheet."""
    lay = o.data.uv_layers[uvname].data
    for p in o.data.polygons:
        strip = all(lay[li].uv.x >= STRIP_U - 0.5 for li in p.loop_indices)
        u0, v0, w, h = STRANDS if strip else shell_cell
        for li in p.loop_indices:
            u, v = lay[li].uv
            if strip:
                u -= STRIP_U
            lay[li].uv = (u0 + min(max(u, 0.0), 1.0) * w, v0 + min(max(v, 0.0), 1.0) * h)


def _ops(o, fn):
    bpy.ops.object.select_all(action="DESELECT")
    o.hide_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    fn()
    bpy.ops.object.mode_set(mode="OBJECT")


def layout_body(o, uvname="atlas"):
    """o carries a copy of the MakeHuman layout in `uvname`; rewrites it as described above."""
    org = face_frame()
    me, mw = o.data, o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv[uvname]
    bm.faces.ensure_lookup_table()
    # MakeHuman's own islands
    split = set()
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        f0, f1 = e.link_faces
        for v in e.verts:
            l0 = next(l for l in f0.loops if l.vert == v)
            l1 = next(l for l in f1.loops if l.vert == v)
            if (l0[uv].uv - l1[uv].uv).length > 1e-5:
                split.add(e)
                break
    cen = {f: (np.array(mw @ f.calc_center_median()) - org) * 1000.0 for f in bm.faces}
    seed = min((f for f in bm.faces if abs(cen[f][0]) < 8 and -60 < cen[f][2] < 0), key=lambda f: cen[f][1])
    island, todo = {seed}, [seed]
    while todo:
        f = todo.pop()
        for e in f.edges:
            if e not in split:
                for g in e.link_faces:
                    if g not in island:
                        island.add(g)
                        todo.append(g)
    want = {f for f in island if is_face(cen[f])}
    face, todo = {seed}, [seed]                            # connected part only
    while todo:
        f = todo.pop()
        for e in f.edges:
            for g in e.link_faces:
                if g in want and g not in face:
                    face.add(g)
                    todo.append(g)
    part = {f: "face" if f in face else "ear" if f in island and is_ear(cen[f]) else ("scalp_l" if cen[f][0] > 0 else "scalp_r") if f in island else "rest"
            for f in bm.faces}
    for e in bm.edges:
        e.seam = e in split or (len(e.link_faces) == 2 and part[e.link_faces[0]] != part[e.link_faces[1]])
    ear = {f.index for f in bm.faces if part[f] == "ear"}
    # never seen: the sockets behind the eyes, and the mouth's inside
    unseen = {f.index for f in bm.faces if part[f] == "rest" and cen[f][2] > -115 and cen[f][1] < 60}
    for f in bm.faces:
        f.select_set(f in face)
    ids = {f.index for f in face}
    scalp = {f.index for f in island if f not in face}      # scalp, ears and neck: MakeHuman squeezes the ears to a dot
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.active = me.uv_layers[uvname]

    _ops(o, lambda: bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=0.0, iterations=60, fill_holes=False))
    lay = me.uv_layers[uvname].data
    co = np.array([tuple(mw @ v.co) for v in me.vertices])
    loops = [(li, me.loops[li].vertex_index) for p in me.polygons if p.index in ids for li in p.loop_indices]
    li, vi = np.array(loops).T
    q = np.array([tuple(lay[i].uv) for i in li])
    # upright: +V follows +Z, +U follows +X (mirrored islands are flipped back)
    a = np.linalg.lstsq(np.c_[q - q.mean(0), np.ones(len(q))], co[vi][:, [0, 2]], rcond=None)[0][:2]
    r = a / np.linalg.norm(a, axis=0, keepdims=True)
    q2 = np.c_[(q - q.mean(0)) @ r[:, 0], (q - q.mean(0)) @ r[:, 1]]
    lo, hi = q2.min(0), q2.max(0)
    s = min(FACE[2] / (hi - lo)[0], FACE[3] / (hi - lo)[1])
    q2 = (q2 - lo) * s + [FACE[0] + (FACE[2] - (hi - lo)[0] * s) / 2, FACE[1]]
    for p in me.polygons:
        p.select = p.index in scalp
    if scalp:
        _ops(o, lambda: bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=0.0, iterations=150, fill_holes=False))
    # the rest: even scale, packed without rotation into its strip
    asp = REST[3] / REST[2]
    others = [p.index for p in me.polygons if p.index not in ids]
    for p in me.polygons:
        p.select = p.index not in ids

    def rest():
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
    bpy.context.scene.tool_settings.use_uv_select_sync = False
    if others:
        _ops(o, rest)
        lay = me.uv_layers[uvname].data
        idx = [i for k in others for i in me.polygons[k].loop_indices]
        for k in others:
            f = 1.6 if k in ear else 0.25 if k in unseen else 1.0
            for i in me.polygons[k].loop_indices:
                lay[i].uv = (lay[i].uv.x * asp * f, lay[i].uv.y * f)

        def pack():
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.pack_islands(rotate=False, margin=0.012, shape_method="CONCAVE")
        _ops(o, pack)
        lay = me.uv_layers[uvname].data
        for i in idx:
            u, v = lay[i].uv
            lay[i].uv = (REST[0] + u * REST[2], REST[1] + v * REST[3])
    lay = me.uv_layers[uvname].data
    for i, w in zip(li, q2):
        lay[i].uv = tuple(w)
    return {"face_faces": len(ids), "rest_faces": len(others), "face_px_per_mm": round(float(_density(me, ids, uvname, mw)), 2)}


def _density(me, ids, uvname, mw):
    lay = me.uv_layers[uvname].data
    ua = sa = 0.0
    for p in me.polygons:
        if p.index in ids:
            t = [lay[i].uv for i in p.loop_indices]
            ua += abs(sum(t[i].x * t[(i + 1) % len(t)].y - t[(i + 1) % len(t)].x * t[i].y for i in range(len(t)))) / 2
            sa += p.area
    return 2048 * math.sqrt(ua / sa) / 1000.0
