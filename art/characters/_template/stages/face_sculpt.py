"""Landmark-based face sculpt for the humanoid template: moulds the MakeHuman face to a character.

MakeHuman's face targets are broad; they cannot place brow, lids, nose base, lips and jaw where a
design sheet has them. This step warps the head so that named landmark vertices (fixed vertex ids of
the MakeHuman base mesh, topology and vertex order untouched) land on the positions the character
asks for, then presses folds and muscles into the surface.

`face.sculpt` in character.json, all in millimetres in the face frame: origin midway between the
unsculpted eye centres, x to the character's left, y backwards (negative = forward), z up.
  eye.centre [x, y, z], eye.scale     where the left eyeball goes (the right mirrors it) and its size
  eye.widen                           sideways stretch of the ball, so it still fills the corners of a wide
                                      eye (there are no eye bones: the ball never turns)
  eye.lid_up, lid_low, inner, outer   lid opening (mm added above and below) and the eye corners
  landmarks {name: [x, y, z]}         target of a LANDMARKS vertex; names not given are left free
  ears [x, y, z], ear_scale           translation and size of the ears
  brushes [{path: [[x, z], ...], radius, depth, side?}]
                                      stroke on the front of the face; depth > 0 raises, < 0 presses in
  neck_cords                          millimetres the sternomastoid muscles stand out

The cranium, nape and neck base are pinned, and the joint helpers never move, so the skeleton of the
body class and the helmet fit stay as they were.
"""
from __future__ import annotations

import numpy as np

# Left-side and midline vertex ids on the MakeHuman base mesh.
LANDMARKS = {
    "forehead": 5192, "forehead_low": 5320, "glabella": 227, "nasion": 132, "bridge": 5063, "supratip": 291,
    "tip": 294, "tip_low": 302, "columella": 312, "subnasale": 343, "philtrum": 5342, "lip_top": 362,
    "upper_lip": 466, "lip_line_up": 468, "lip_line_low": 493, "lower_lip": 495, "lip_bottom": 492,
    "mentolabial": 491, "chin_up": 733, "chin": 5162, "chin_low": 5171, "menton": 732, "submental": 780,
    "cupid": 7117, "lip_top_mid": 11938, "lip_top_side": 11966, "lip_top_out": 7135, "mouth_corner": 7185,
    "line_up_mid": 7213, "line_low_mid": 7236, "lower_lip_near": 7244, "lower_lip_mid": 7238,
    "lip_bottom_near": 7241, "lip_bottom_mid": 7239, "lip_bottom_side": 7166,
    "ala": 7099, "ala_low": 7088, "ala_front": 7056, "ala_top": 7051, "tip_side": 11674, "nostril_rim": 7107,
}
# Landmarks picked by position on the unsculpted front surface: name -> (x, z) mm.
SURFACE = {
    "bridge_side": (8, -20), "nasion_side": (9, 0), "nose_cheek": (21, -48), "brow_in": (15, 17), "brow_mid": (31, 17),
    "brow_out": (47, 15), "brow_tail": (56, 8), "forehead_side": (20, 35), "forehead_out": (40, 35), "under_eye": (31, -15),
    "cheek_in": (32, -28), "cheekbone": (47, -20), "zygoma": (61, -20), "zygoma_back": (71, -20), "hollow": (47, -50),
    "hollow_back": (59, -50), "fold_mid": (27, -61), "mouth_side": (36, -73), "chin_side": (14, -103), "chin_side_low": (14, -114),
    "jaw_front": (30, -108), "jaw_mid": (45, -100), "jaw_low": (40, -112), "jaw_back": (57, -94), "jaw_angle": (65, -76),
    "jowl": (36, -90), "masseter": (62, -62),
}
LID_UP = ((31.2, 0.5), (34.8, 0.4), (27.2, -0.2), (38.5, -0.2), (23.8, -1.2))    # margin of the upper lid (x, z)


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _solve(src, dst, pts, chunk=4000):
    """Biharmonic (thin-plate) warp with an affine part, exact at the landmarks."""
    n = len(src)
    k = np.linalg.norm(src[:, None] - src[None], axis=2) + np.eye(n) * 0.35      # a little slack: no wrinkles
    a = np.hstack([np.ones((n, 1)), src])
    m = np.block([[k, a], [a.T, np.zeros((4, 4))]])
    w = np.linalg.solve(m, np.vstack([dst - src, np.zeros((4, 3))]))
    out = np.empty_like(pts)
    for i in range(0, len(pts), chunk):
        p = pts[i:i + chunk]
        out[i:i + chunk] = np.linalg.norm(p[:, None] - src[None], axis=2) @ w[:n] + np.hstack([np.ones((len(p), 1)), p]) @ w[n:]
    return out


def _spread(idx, p, gap):
    """Greedy subset of idx whose points are at least gap apart."""
    keep = []
    for i in idx:
        if all(np.linalg.norm(p[i] - p[j]) > gap for j in keep):
            keep.append(i)
    return keep


def _normals(p, faces):
    n = np.zeros_like(p)
    for f in faces:
        q = p[list(f)]
        c = np.cross(q[2] - q[0], q[-1] - q[1])
        for i in f:
            n[i] += c
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def sculpt(co, groups, faces, spec):
    """co: (N, 3) world metres of the whole base mesh. groups: name -> vertex ids. faces: tuples of ids.
    Returns (new coordinates, report)."""
    body = np.array(sorted(groups["body"]))
    is_body = np.zeros(len(co), bool)
    is_body[body] = True
    eye_l = np.array(groups["helper-l-eye"])
    ball = (co[eye_l].min(0) + co[eye_l].max(0)) / 2
    eye_c0 = np.array([ball[0], co[eye_l][:, 1].min() + (np.ptp(co[eye_l][:, 0]) / 2), ball[2]])
    origin = np.array([0.0, eye_c0[1], eye_c0[2]])
    p = (co - origin) * 1000.0
    c0 = (eye_c0 - origin) * 1000.0
    ears = np.array(sorted(set(groups["ears"]) & set(body.tolist())))
    not_ear = np.ones(len(co), bool)
    not_ear[ears] = False

    head = body[(p[body, 2] > -140)]
    front = body[(p[body, 2] > -125) & (p[body, 1] < 60) & not_ear[body]]

    def on_front(x, z):
        q = front[np.hypot(p[front, 0] - x, p[front, 2] - z) < 5.0]
        if not len(q):
            q = front[np.argsort(np.hypot(p[front, 0] - x, p[front, 2] - z))[:4]]
        surf = q[p[q, 1] < p[q, 1].min() + 4.5]                # the outer skin, not the mouth or socket behind it
        return int(surf[np.argmin(np.hypot(p[surf, 0] - x, p[surf, 2] - z))])

    def twin(i):
        m = p[i] * [-1, 1, 1]
        return int(body[np.argmin(np.linalg.norm(p[body] - m, axis=1))])

    src, dst, used = [], [], {}

    def pair(i, target):
        i = int(i)
        src.append(p[i]); dst.append(np.asarray(target, float))
        if abs(p[i, 0]) > 0.5:
            j = twin(i)
            src.append(p[j]); dst.append(np.asarray(target, float) * [-1, 1, 1])

    for name, target in spec.get("landmarks", {}).items():
        i = LANDMARKS[name] if name in LANDMARKS else on_front(*SURFACE[name])
        used[name] = [i, [round(float(v), 1) for v in p[i]], target]
        pair(i, target)

    # Eyes: the ball moves as a rigid, scaled whole; the lid margins follow it, opened as asked.
    eye = spec.get("eye", {})
    c1 = np.array(eye.get("centre", c0), float)
    k = float(eye.get("scale", 1.0))
    r0 = np.ptp(p[eye_l][:, 0]) / 2
    socket = body[np.linalg.norm(p[body] - c0, axis=1) < r0 + 1.3]
    up, low = float(eye.get("lid_up", 0.0)), float(eye.get("lid_low", 0.0))
    inner, outer = eye.get("inner"), eye.get("outer")
    for i in _spread(socket[np.argsort(p[socket, 1])], p, 2.6):
        q = c1 + (p[i] - c0) * k
        if p[i, 1] < 4:                                         # lid rows: raise or lower with the margin
            above = _smooth(-4.0, 0.0, p[i, 2] - c0[2])
            q[2] += up * above - low * (1 - above)
            if inner is not None and p[i, 0] < c0[0]:
                q += (np.array(inner) - (c1 + (np.array([21.5, -8.6, -4.0]) - c0) * k)) * _smooth(0.3, 1.0, (c0[0] - p[i, 0]) / 9.0)
            if outer is not None and p[i, 0] > c0[0]:
                q += (np.array(outer) - (c1 + (np.array([43.2, -4.6, -1.6]) - c0) * k)) * _smooth(0.3, 1.0, (p[i, 0] - c0[0]) / 12.8)
            for corner, side in ((inner, -1), (outer, 1)):          # lids meet in the corners, not in a square end
                if corner is not None and (q[0] - c1[0]) * side > 0:
                    t = (q[0] - c1[0]) / (corner[0] - c1[0])
                    q[2] += (corner[2] - q[2]) * 0.80 * _smooth(0.60, 1.02, t)
            w = np.array([float(eye.get("widen", 1.0)), 1.0, 1.0])
            d = (q - c1) / w                                    # stay just outside the (stretched) ball
            r, rmin = np.linalg.norm(d), max(np.linalg.norm(p[i] - c0), r0 + 0.35) * k
            if r < rmin:
                q = c1 + d * rmin / r * w
        pair(i, q)

    ear_t = np.array(spec.get("ears", [0, 0, 0]), float)
    left = [i for i in ears if p[i, 0] > 0]
    mid = p[left].mean(0)
    mid[0] = p[left][:, 0].min()
    for i in _spread(left, p, 9.0):
        pair(i, mid + (p[i] - mid) * float(spec.get("ear_scale", 1.0)) + ear_t)

    # Pins: cranium, nape, neck base.
    pins = [i for i in head if p[i, 0] >= -0.1 and not_ear[i] and
            (p[i, 2] > 66 or (p[i, 1] > 92) or (p[i, 1] > 62 and p[i, 2] > 26))]
    pins += [i for i in body if p[i, 0] >= -0.1 and -190 < p[i, 2] < -150]
    for i in _spread(pins, p, 17.0):
        pair(i, p[i])

    src, dst = np.array(src), np.array(dst)
    _, first = np.unique(np.round(src, 3), axis=0, return_index=True)
    src, dst = src[np.sort(first)], dst[np.sort(first)]
    near = np.where((p[:, 2] > -190) & (np.abs(p[:, 0]) < 130))[0]
    off = _solve(src, dst, p[near])
    mask = _smooth(-178, -140, p[near, 2]) * (1 - _smooth(66, 82, p[near, 2]))
    ear_near = ~not_ear[near]
    mask *= np.where(ear_near, 1.0, 1 - _smooth(84, 104, p[near, 1]))
    q = p.copy()
    q[near] += off * mask[:, None]
    # The eye helpers (the eye mesh is fitted to them) move rigidly.
    for side, sx in (("l", 1), ("r", -1)):
        ids = np.array(groups[f"helper-{side}-eye"])
        m = np.array([sx, 1, 1])
        q[ids] = c1 * m + (p[ids] - c0 * m) * k * np.array([float(eye.get("widen", 1.0)), 1, 1])

    # Strokes on the finished surface, along the vertex normals.
    bf = [f for f in faces if is_body[f[0]] and p[f[0], 2] > -200]
    nrm = _normals(q, bf)
    h = np.zeros(len(q))
    skin = is_body & not_ear & (q[:, 2] > -150)
    for b in spec.get("brushes", []):
        path = np.array(b["path"], float)
        for sx in ((1, -1) if b.get("mirror", True) else (1,)):
            pa = path * [sx, 1]
            d = np.full(len(q), 1e9)
            for s0, s1 in zip(pa[:-1], pa[1:]):
                e = s1 - s0
                t = np.clip(((q[:, [0, 2]] - s0) @ e) / max(e @ e, 1e-9), 0, 1)
                d = np.minimum(d, np.linalg.norm(q[:, [0, 2]] - s0 - t[:, None] * e, axis=1))
            fall = np.exp(-(d / b["radius"]) ** 2)
            facing = _smooth(0.05, 0.45, -nrm[:, 1]) if b.get("front", True) else _smooth(0.0, 0.3, np.abs(nrm[:, 0]))
            depth_ok = 1 - _smooth(b.get("back", 45), b.get("back", 45) + 12, q[:, 1])
            h += fall * facing * depth_ok * b["depth"] * skin
    # the mouth's inside and the lid margins keep their shape
    lids = np.minimum(np.linalg.norm(q - c1, axis=1), np.linalg.norm(q - c1 * [-1, 1, 1], axis=1))
    h *= _smooth(r0 * k + 0.8, r0 * k + 3.5, lids)
    cord = float(spec.get("neck_cords", 0.0))
    if cord:
        neck = is_body & not_ear & (q[:, 2] < -60) & (q[:, 2] > -205)
        for sx in (1, -1):
            a, bb = np.array([sx * 66.0, 88.0, -58.0]), np.array([sx * 15.0, 48.0, -205.0])    # mastoid to breastbone
            e = bb - a
            t = np.clip(((q - a) @ e) / (e @ e), 0, 1)
            d = np.linalg.norm((q - a - t[:, None] * e)[:, [0, 2]], axis=1)
            h += neck * np.exp(-(d / 9.0) ** 2) * cord * _smooth(0.0, 0.2, t) * _smooth(-60, -80, q[:, 2])
    q += nrm * h[:, None]

    joints = np.zeros(len(co), bool)
    for name, ids in groups.items():
        if name.startswith("joint-") or name == "JointCubes":
            joints[ids] = True
    q[joints] = p[joints]
    out = origin + q / 1000.0
    moved = np.linalg.norm(out - co, axis=1) * 1000
    report = {"landmarks": used, "origin_m": [round(float(v), 6) for v in origin], "constraints": len(src), "max_move_mm": round(float(moved.max()), 1),
              "cranium_top_change_mm": round(float((out[body, 2].max() - co[body, 2].max()) * 1000), 2),
              "eye_centre_m": [round(float(v), 4) for v in origin + c1 / 1000]}
    return out, report
