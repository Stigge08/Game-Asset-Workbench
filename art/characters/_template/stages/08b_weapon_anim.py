"""Stage 08b: weapon clips for the standard loadout (Phase C).

    npm run char -- <character> --stage 08b
    PROBE=1 ...   only report how far each hand reaches the stowed grips

Loads 08_anim (idle, walk, run) and adds the loadout clips named by the asset contract
(section 3, standard loadout): draw_<slot>, stow_<slot>, the held loops ready_medium, aim_medium,
aim_light, aim_heavy, the reloads reload_medium and reload_light, and grenade_throw.

Method. A clip is a list of keys. Each key sets body parameters (stance, trunk, head), the
weapon's world frame W (or none while it is stowed) and a target for each hand: "grip" (the right
hand holds W through socket_hand_r), "support" (the left hand on W's support_hand node), a
named frame (a stowed grip, the magazine, a pouch) or "hang" (the relaxed idle arm). Frames are
eased between keys; when both keys hold the weapon, the hands follow the interpolated W so grip
and support stay exact. The arms reach their targets through the rig's arm IK; the pose is
captured on the deform bones and baked, as in 08.

Weapon axes (contract section 4): in Blender a socket's +Y is weapon up and +Z the bore; a weapon
root's -Y is the bore and +Z up, so root = socket @ ATTACH, ATTACH = Rx(-90).
"""
import importlib
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import common as C  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")

PASS = "08b-2"
FPS = 30
SIDES = (("l", 1), ("r", -1))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ATTACH = Matrix.Rotation(math.radians(-90), 4, "X")
WEAPONS = C.REPO / "art" / "weapons"
LOADOUT = {"medium": "rifle_generic", "light": "pistol_generic", "heavy": "launcher_generic",
           "grenade": "grenade_generic"}
STOW = {"medium": "socket_back", "light": "socket_holster_r", "heavy": "socket_back_heavy",
        "grenade": "socket_grenade_r"}


# ------------------------------------------------------------------ weapon data
class Weapon:
    """Node frames from the weapon manifest, as matrices in the weapon root's Blender space."""

    def __init__(self, wid):
        m = json.loads((WEAPONS / wid / "export" / "manifest.json").read_text())
        self.id, self.version, self.slot = m["id"], m["version"], m.get("slot", "medium")
        self.nodes = {}
        for n, fr in m["nodeFrames"].items():
            f, u, l = fr["origin_fwd_up_left_m"]
            fwd = Vector(self.blender(*fr["forward"]))
            up = Vector(self.blender(*fr["up"]))
            left = (-fwd).cross(up)        # columns (left, -fwd, up) are right-handed: X = Y x Z
            M = Matrix((left, -fwd, up)).transposed().to_4x4()
            M.translation = Vector(self.blender(f, u, l))
            self.nodes[n] = M

    @staticmethod
    def blender(f, u, l):
        return (l, -f, u)


# ------------------------------------------------------------------ rig helpers
def qangle(a, b):
    """Rotation between two matrices in degrees, 0..180 (quaternion angles wrap at 360)."""
    d = math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle)
    return min(d, 360.0 - d)


def socket_world(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].matrix


def hand_from_socket(rig, s, sock):
    """IK control matrix that puts socket_hand_<s> on the world frame sock."""
    B = rig.data.bones
    return sock @ B[f"socket_hand_{s}"].matrix_local.inverted() @ B[f"hand_{s}"].matrix_local


def grip_target(rig, W):
    """Right hand holding a weapon whose root is at W."""
    return hand_from_socket(rig, "r", W @ ATTACH.inverted())


def node_target(rig, s, W, node):
    """Hand s on a weapon node (the node frame uses the root's axis convention)."""
    return hand_from_socket(rig, s, W @ node @ ATTACH.inverted())


def stowed(rig, slot):
    """World frame of a stowed weapon's root (rest pose)."""
    return socket_world(rig, STOW[slot]) @ ATTACH


def reach_report(rig, targets):
    """Set the arm IK to targets {side: matrix} and measure reach and wrist-frame errors and
    the joint limits the constraints clamped."""
    P = rig.pose.bones
    for s, M in targets.items():
        rig[f"ik_arm_{s}"] = 1.0
        P[f"ctrl_hand_ik_{s}"].matrix = M
    bpy.context.view_layer.update()
    out = {}
    for s, M in targets.items():
        h = P[f"hand_{s}"].matrix
        out[s] = {"reach_err_mm": round((h.translation - M.translation).length * 1000, 1),
                  "frame_err_deg": round(qangle(h, M), 1)}
    return out


def setup(rig):
    gear = json.loads((C.RENDERS / "03_gear_report.json").read_text())
    for s, _ in SIDES:
        A.PALM[s] = -Vector(gear[f"hand_back_{s}"]).normalized()
        A.FEET[s] = A.Foot(rig, s)
        bu, bl = rig.data.bones[f"upperarm_{s}"], rig.data.bones[f"lowerarm_{s}"]
        A.REST_ELBOW[s] = math.degrees((bu.tail_local - bu.head_local).angle(bl.tail_local - bl.head_local))


def place_poles(rig, poles):
    for s, p in poles.items():
        R.move_to(rig, f"ctrl_elbow_pole_{s}", pos=p)


def best_pole(rig, s, M, candidates):
    """Pick the elbow pole giving the smallest reach plus wrist error for target M."""
    best = None
    for p in candidates:
        place_poles(rig, {s: p})
        e = reach_report(rig, {s: M})[s]
        score = e["reach_err_mm"] + 2.0 * e["frame_err_deg"]
        if best is None or score < best[0]:
            best = (score, p, e)
    place_poles(rig, {s: best[1]})
    return best


def pole_grid(sx):
    return [Vector((sx * px, py, pz)) for px in (0.0, 0.3, 0.6, 0.9) for py in (-0.4, 0.0, 0.4, 0.8)
            for pz in (0.6, 1.0, 1.4, 1.8)]


LIMITS = {}     # bone -> ((lo, hi) x3), and "_orders"; set in main from the 06 rig report


def arm_overshoot(rig, s):
    out = 0.0
    for b in (f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"):
        if b in LIMITS:
            for k, v in enumerate(R.local_angles(rig, b, LIMITS["_orders"][b], LIMITS[b])):
                lo, hi = LIMITS[b][k]
                out = max(out, lo - v, v - hi)
    return out


def auto_pole(rig, s, M, cands, prev=None):
    best = None
    for p in cands:
        place_poles(rig, {s: p})
        e = reach_report(rig, {s: M})[s]
        score = e["reach_err_mm"] + 2.0 * e["frame_err_deg"] + 3.0 * arm_overshoot(rig, s)
        if prev is not None:
            score += 20.0 * (p - prev).length
        if best is None or score < best[0]:
            best = (score, p)
    rig[f"ik_arm_{s}"] = 0.0
    return best[1]


def probe(rig):
    """How well each hand reaches each stowed grip from the relaxed idle stance."""
    W = {slot: Weapon(wid) for slot, wid in LOADOUT.items()}
    out = {}
    cases = [("medium_grip_r", "r", lambda: grip_target(rig, stowed(rig, "medium"))),
             ("heavy_grip_r", "r", lambda: grip_target(rig, stowed(rig, "heavy"))),
             ("heavy_support_l", "l", lambda: node_target(rig, "l", stowed(rig, "heavy"), W["heavy"].nodes["support_hand"])),
             ("heavy_muzzle_l", "l", lambda: node_target(rig, "l", stowed(rig, "heavy"), W["heavy"].nodes["muzzle"])),
             ("medium_muzzle_r", "r", lambda: node_target(rig, "r", stowed(rig, "medium"), W["medium"].nodes["muzzle"])),
             ("light_grip_r", "r", lambda: grip_target(rig, stowed(rig, "light"))),
             ("grenade_r", "r", lambda: grip_target(rig, stowed(rig, "grenade")))]
    for name, s, target in cases:
        A.pose_idle(rig, 0, 200)
        M = target()
        score, pole, e = best_pole(rig, s, M, pole_grid(1 if s == "l" else -1))
        e["pole"] = [round(x, 2) for x in pole]
        e["target_m"] = [round(x, 3) for x in M.translation]
        out[name] = e
        C.log("probe", name, e)
    R.reset_pose(rig)
    return out


# ------------------------------------------------------------------ body
def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# Body parameters. feet: (dx out, dy back, yaw toe-out deg) from the rest heel; pelvis: (dx, dy,
# dz, yaw, roll); twist and flex are spread over the three spine bones; clav: elevation deg.
RELAX = {"foot_l": (0.0, 0.0, 8.0), "foot_r": (0.0, 0.0, 8.0), "pelvis": (0.0, 0.0, -0.006, 0.0, 0.0),
         "twist": 0.0, "flex": 5.0, "lean": 0.0, "neck": 2.0, "neck_y": 0.0, "head_x": 0.0, "head_y": 0.0, "head_z": 0.0,
         "clav_r": -2.0, "clav_l": -2.0, "curl_r": 1.1, "curl_l": 1.1, "breath": 1.0, "hinge": 0.0}
# Combat stance for a right-handed shooter: left foot forward, the body bladed to the right, knees
# soft, the trunk forward over the front foot (realism reference: loaded stance).
READY = dict(RELAX, foot_l=(0.03, -0.13, 10.0), foot_r=(-0.02, 0.11, 28.0), pelvis=(0.0, -0.015, -0.035, -22.0, 0.0),
             twist=14.0, flex=9.0, head_z=8.0, curl_r=2.6, curl_l=2.2, breath=0.6)
# Square stance for the pistol (isosceles): feet even, knees soft, trunk forward.
SQUARE = dict(READY, foot_l=(0.03, -0.04, 10.0), foot_r=(-0.03, 0.04, 14.0), pelvis=(0.0, -0.015, -0.035, -4.0, 0.0),
              twist=4.0, head_z=0.0)


# Pistol (light) aim body and elbow poles; 08e's ready_light starts from them.
AIM_LIGHT = dict(SQUARE, neck=4.0, head_x=4.0, flex=14.0, clav_r=4.0, clav_l=4.0, curl_l=2.4)   # aggressive, shoulders forward
POLES_LIGHT = {"r": Vector((-0.55, 0.20, 0.70)), "l": Vector((0.55, 0.20, 0.70))}


def mix(a, b, e):
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        out[k] = tuple(x + (y - x) * e for x, y in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * e
    return out


def pose_body(rig, b, w):
    """Stance, trunk and head from the parameter set b; w is the loop phase (radians) for breathing."""
    R.reset_pose(rig)
    P = rig.pose.bones
    for s, sx in SIDES:
        foot = A.FEET[s]
        dx, dy, yaw = b[f"foot_{s}"]
        M = foot.matrix(foot.heel, foot.heel + Vector((sx * dx, dy, 0.0)), 0.0, sx * yaw)
        P[f"ctrl_foot_ik_{s}"].matrix = M
    bpy.context.view_layer.update()
    px, py, pz, yaw, roll = b["pelvis"]
    br = math.sin(w) * b["breath"]
    R.move_to(rig, "pelvis", pos=P["pelvis"].matrix.translation + Vector((px, py, pz)),
              rot=Quaternion(Z, math.radians(yaw)) @ Quaternion(Y, math.radians(roll)) @ Quaternion(X, math.radians(b["hinge"])))
    for n, k in (("spine_01", 0.3), ("spine_02", 0.35), ("spine_03", 0.35)):
        R.rotate(rig, n, Z, b["twist"] * k)          # + turns the chest to its left (+X)
        R.rotate(rig, n, X, b["flex"] * k)
        R.rotate(rig, n, Y, b["lean"] * k)
    R.rotate(rig, "spine_03", X, -1.5 * br)
    R.rotate(rig, "clavicle_r", Y, b["clav_r"])      # + raises the shoulder (as in 08's idle)
    R.rotate(rig, "clavicle_l", -Y, b["clav_l"])
    R.rotate(rig, "neck_01", X, b["neck"])
    R.rotate(rig, "neck_01", Y, b["neck_y"])         # lateral bend (- toward the right shoulder)
    R.rotate(rig, "head", X, b["head_x"])
    R.rotate(rig, "head", Y, b["head_y"])
    R.rotate(rig, "head", Z, b["head_z"])
    bpy.context.view_layer.update()


def hang_targets(rig, b, w):
    """Hand frames of the relaxed idle arm hang at the current body pose (FK, then read)."""
    A.arms_hang(rig, math.sin(w) * b["breath"], w)
    P = rig.pose.bones
    out = {s: P[f"hand_{s}"].matrix.copy() for s, _ in SIDES}
    for s, _ in SIDES:
        for n in (f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"):
            P[n].rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    return out


def grip_hand(rig, s, curl, thumb=0.5):
    """Fingers closed around a handle: drawn together, curled, thumb wrapped."""
    sx = 1 if s == "l" else -1
    m = R.bdir(rig, f"middle_01_{s}")
    for f in ("index", "ring", "pinky", "thumb"):
        n = f"{f}_01_{s}" if f != "thumb" else f"thumb_02_{s}"
        d = R.bdir(rig, n)
        ref = m if f != "thumb" else R.bdir(rig, f"index_01_{s}")
        ax = d.cross(ref)
        if ax.length > 1e-4:
            k = 0.6 if f != "thumb" else thumb * min(1.0, curl / 2.5)
            R.rotate(rig, n, ax.normalized(), k * math.degrees(d.angle(ref)))
    palm = A.PALM[s]
    for f in ("index", "middle", "ring", "pinky"):
        for i, a in ((1, 14), (2, 22), (3, 14)):
            n = f"{f}_0{i}_{s}"
            d = R.bdir(rig, n)
            R.rotate(rig, n, R.orth(d.cross(palm), d), a * curl * (1 + 0.1 * ("ring", "pinky").count(f)))
    for n, a in ((f"thumb_02_{s}", 10), (f"thumb_03_{s}", 10)):
        d = R.bdir(rig, n)
        R.rotate(rig, n, R.orth(d.cross(palm), d), a * curl)


# ------------------------------------------------------------------ geometry on the body
class Body:
    """Points on the character that the weapon poses use, in rest space with their bone."""

    def __init__(self, rig):
        self.rig = rig
        eyes = bpy.data.objects["eyes"]
        pts = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
        right = [p for p in pts if p.x < 0]
        self.eye_r = sum(right, Vector()) / len(right)
        B = rig.data.bones
        cl = B["clavicle_r"]
        objs = [o for c in ("game_low", "gear_low") for o in bpy.data.collections[c].objects
                if o.type == "MESH" and not o.name.startswith(("hair", "eye"))]
        from mathutils.bvhtree import BVHTree
        dg = bpy.context.evaluated_depsgraph_get()
        verts, polys = [], []
        for o in objs:
            me = o.evaluated_get(dg).to_mesh()
            off = len(verts)
            verts += [o.matrix_world @ v.co for v in me.vertices]
            polys += [[off + i for i in p.vertices] for p in me.polygons]
            o.evaluated_get(dg).to_mesh_clear()
        tree = BVHTree.FromPolygons(verts, polys)
        # Shoulder pocket: the front of the chest inside the shoulder joint (between the pectoral
        # and the deltoid), 4 cm under the end of the collarbone and 13 cm from the midline.
        z = cl.tail_local.z - 0.04
        hit = tree.ray_cast(Vector((-0.130, -0.6, z)), Vector((0, 1, 0)), 1.0)[0]
        self.pocket = hit + Vector((0, -0.005, 0))
        # Squared stance: the butt may sit anywhere from the inner pectoral to the pocket.
        hit_in = tree.ray_cast(Vector((-0.070, -0.6, z)), Vector((0, 1, 0)), 1.0)[0]
        self.pocket_in = hit_in + Vector((0, -0.005, 0))
        # Top of the right shoulder (a launcher rests here), over the joint.
        hit = tree.ray_cast(Vector((cl.tail_local.x - 0.020, cl.tail_local.y, 2.2)), Vector((0, 0, -1)), 1.0)[0]
        self.shoulder_top = hit + Vector((0, 0, 0.004))
        # Magazine pouch (front placard, middle) and the left front belt pouch, tops.
        self.mag_pouch = self.top_of("mag_pouch_1_low")
        self.belt_pouch = self.top_of("pouch_front_l_low")

    @staticmethod
    def top_of(name):
        o = bpy.data.objects[name]
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        top = max(p.z for p in pts)
        up = [p for p in pts if p.z > top - 0.01]
        return sum(up, Vector()) / len(up)

    def follow(self, bone, p):
        B, P = self.rig.data.bones, self.rig.pose.bones
        return P[bone].matrix @ B[bone].matrix_local.inverted() @ p

    def eye(self):
        return self.follow("head", self.eye_r)


def frame(pos, fwd, up=Z):
    """A node-style frame (columns left, -fwd, up) at pos."""
    fwd = fwd.normalized()
    up = (up - fwd * up.dot(fwd)).normalized()
    M = Matrix(((-fwd).cross(up), -fwd, up)).transposed().to_4x4()
    M.translation = pos
    return M


def aim_frame(body, wpn, mode, pitch=0.0, relief=0.55, butt=None):
    """Weapon root frame for a held pose, bore straight ahead.
    medium: the butt pad pinned on the shoulder contact (between the shoulder pocket and the inner
    pectoral); heavy: the shoulder rest pinned on top of the right shoulder; light: arms out, the
    sight `relief` in front of the eye. Returns (W, miss): miss is how far the eye is off the sight
    line (medium, heavy), zero for light. pitch tilts the muzzle down about the butt (low ready)."""
    D = Vector((0, -1, 0))
    rot = frame(Vector(), D)
    R3 = rot.to_3x3()
    s_loc = wpn.nodes["sight"].translation
    E = body.eye()
    W = rot.copy()
    if mode == "light":
        W.translation = E + D * relief - R3 @ s_loc
        miss = Vector()
    else:
        if mode == "medium":
            S = body.follow("clavicle_r", body.pocket).lerp(body.follow("spine_03", body.pocket_in), 0.5)
        else:
            S = body.follow("clavicle_r", body.shoulder_top)
        if butt is not None:                 # (inboard, up) slide of the contact over the chest
            ch = body.rig.pose.bones["spine_03"].matrix.to_3x3() @ body.rig.data.bones["spine_03"].matrix_local.to_3x3().inverted()
            S = S + ch @ Vector((butt[0], 0.0, butt[1]))
        W.translation = S - R3 @ wpn.nodes["stock_butt"].translation
        sight = W @ s_loc
        miss = (E - sight) - D * (E - sight).dot(D)
    if pitch:
        pivot = W @ wpn.nodes["stock_butt"].translation if mode != "light" else W.translation
        r = Matrix.Rotation(math.radians(pitch), 4, (-D).cross(Z))     # + dips the muzzle
        W = Matrix.Translation(pivot) @ r @ Matrix.Translation(-pivot) @ W
    return W, miss


def head_pitch(rig):
    """Forward pitch of the head bone from its rest direction, degrees (+ = face down)."""
    d = rig.pose.bones["head"].matrix.col[1].xyz
    d0 = rig.data.bones["head"].matrix_local.col[1].xyz
    return math.degrees(math.atan2(-d.y, d.z) - math.atan2(-d0.y, d0.z))


def level_head(rig, b, target):
    """Head and neck lifted so the head pitch is `target` (gaze a little below level, 08d review):
    the neck takes up to its share, the head the rest."""
    out = dict(b)
    for _ in range(3):
        pose_body(rig, out, 0.0)
        err = head_pitch(rig) - target
        if abs(err) < 0.3:
            break
        dn = max(-6.0 - out["neck"], -0.4 * err)        # neck flexion kept small (<= 10 deg)
        out = dict(out, neck=out["neck"] + dn, head_x=out["head_x"] - (err + dn))
    return out


def solve_aim(rig, body, wpn, mode, base, ranges, butt_ranges=None, wrist_poles=None, face_max=None):
    """Head, neck, trunk and shoulder posture that closes the butt-to-shoulder gap of a held pose:
    coordinate descent over ranges {param: (lo, hi)} from base, with a small cost on each change.
    face_max: head pitch (deg) above which each degree costs like 2 mm of eye miss, so the cheek
    comes down to the stock by neck protraction and a raised butt, not by bowing the head."""
    b = dict(base)

    B = rig.data.bones
    reach_l = 0.97 * ((B["upperarm_l"].tail_local - B["upperarm_l"].head_local).length +
                      (B["lowerarm_l"].tail_local - B["lowerarm_l"].head_local).length +
                      (B["socket_hand_l"].head_local - B["hand_l"].head_local).length)

    bu = [0.0, 0.0]
    BW = 0.25                                   # cost per metre of butt slide
    PW = 0.0006                                 # cost per degree of posture change

    def cost(bb, bt=None):
        bt = bt or bu
        pose_body(rig, bb, 0.0)
        W_, res = aim_frame(body, wpn, mode, butt=bt if butt_ranges else None)
        short = 0.0
        if "support_hand" in wpn.nodes:          # the support arm must reach the support node
            d = ((W_ @ wpn.nodes["support_hand"]).translation - rig.pose.bones["upperarm_l"].head).length
            short = max(0.0, d - reach_l)
        wr = 0.0
        if wrist_poles:                         # the firing hand must also reach its grip square
            G = grip_target(rig, W_)
            errs = []
            for pl in wrist_poles:
                place_poles(rig, {"r": pl})
                e = reach_report(rig, {"r": G})["r"]
                errs.append(e["reach_err_mm"] / 1000.0 + 0.001 * e["frame_err_deg"])
            rig["ik_arm_r"] = 0.0
            wr = min(errs)
        face = 0.002 * max(0.0, head_pitch(rig) - face_max) if face_max is not None else 0.0
        return (res.length + 2.0 * short + wr + face + PW * sum(abs(bb[k] - base[k]) for k in ranges)
                + BW * (abs(bt[0]) + abs(bt[1])), res.length)
    best = cost(b)
    for step in (8.0, 4.0, 2.0, 1.0):
        for _ in range(12):
            improved = False
            for k, (lo, hi) in ranges.items():
                for d in (-step, step):
                    v = max(lo, min(hi, b[k] + d))
                    c = cost(dict(b, **{k: v}))
                    if c[0] < best[0] - 1e-6:
                        best, b, improved = c, dict(b, **{k: v}), True
            for i, (lo, hi) in enumerate(butt_ranges or ()):
                for d in (-step * 0.002, step * 0.002):
                    t = list(bu)
                    t[i] = max(lo, min(hi, t[i] + d))
                    c = cost(b, t)
                    if c[0] < best[0] - 1e-6:
                        best, bu[:], improved = c, t, True
            if not improved:
                break
    pose_body(rig, b, 0.0)
    Wb, res = aim_frame(body, wpn, mode, butt=bu if butt_ranges else None)
    C.log("aim solve", wpn.id, mode, {k: round(b[k], 1) for k in ranges}, "butt", [round(c, 3) for c in bu],
          "eye miss mm", round(best[1] * 1000, 1),
          "eye", [round(c, 3) for c in body.eye()], "miss", [round(c, 3) for c in res])
    return b, (tuple(bu) if butt_ranges else None), best[1]


# ------------------------------------------------------------------ clips
class Key:
    def __init__(self, t, body, W=None, r="hang", l="hang", poles=None):
        self.t, self.body, self.W, self.r, self.l = t, body, W, r, l
        self.poles = dict(poles or {})      # own copy: auto poles are written per key


def chest(rig):
    return rig.matrix_world @ rig.pose.bones["spine_03"].matrix


def to_chest(rig, M):
    return chest(rig).inverted() @ M


def lerp_m(a, b, e):
    q = a.to_quaternion().slerp(b.to_quaternion(), e)
    M = q.to_matrix().to_4x4()
    M.translation = a.translation.lerp(b.translation, e)
    return M


DEFAULT_POLES = {"r": Vector((-0.55, 0.45, 0.85)), "l": Vector((0.55, 0.45, 0.85))}


def is_carry(spec):
    return isinstance(spec, tuple) and spec[0] == "carry"


class Clip:
    def __init__(self, name, wpn, keys, loop=False, markers=(), mag=None, carry=None, follow=False):
        self.name, self.wpn, self.keys, self.loop = name, wpn, keys, loop
        self.follow = follow               # while the right hand holds the grip the weapon follows that hand
        self.markers = list(markers)       # (name, time s)
        self.N = int(round(keys[-1].t * FPS))
        self.mag = mag                     # (mag_out s, mag_in s) for reload renders
        self.carry = carry                 # socket_hand_l frame in weapon root space while the left hand carries it

    def grip_weapon(self, rig):
        """The weapon where the game puts it while it is in the right hand: grip-aligned to socket_hand_r."""
        return socket_world(rig, "socket_hand_r") @ ATTACH

    def driver(self, a, b):
        """Which hand carries the weapon between keys a and b: 'l' (carry), 'r' (follow) or None."""
        if is_carry(a.l) and is_carry(b.l):
            return "l"
        if self.follow and a.r == "grip" and b.r == "grip":
            return "r"
        return None

    def carry_weapon(self, rig):
        """While the left hand carries the weapon (between attach_hand_l and the next attach
        marker) the weapon follows the hand as the game parents it: root = socket_hand_l @ carry^-1."""
        return socket_world(rig, "socket_hand_l") @ self.carry.inverted()

    def prepare(self, rig, body):
        """Evaluate each key's weapon frame and hand frames in chest space at that key's pose, and
        choose each held hand's elbow pole (smallest reach, wrist and joint-limit error, kept near
        the previous key's so the elbow does not flip between keys). A carry key's weapon frame is
        then re-read from where the left hand actually got to."""
        prev = {}
        for k in self.keys:
            pose_body(rig, k.body, 0.0)
            W = k.W(rig, body) if callable(k.W) else k.W
            k.Wc = to_chest(rig, W) if W is not None else None
            for side in ("r", "l"):
                spec = getattr(k, side)
                if isinstance(spec, tuple) and spec[0] == "frame":
                    setattr(k, f"{side}_c", to_chest(rig, spec[1](rig, body)))
            hang = hang_targets(rig, k.body, 0.0)
            drv = self.driver(k, k)
            for side, sx in (SIDES if drv == "l" else tuple(reversed(SIDES))):
                if getattr(k, side) == "hang":
                    continue
                spec = getattr(k, side)
                if isinstance(spec, tuple) and spec[0] == "grab" and "rel" not in spec[2]:
                    spec[2]["rel"] = self.find_grab(rig, side, chest(rig) @ k.Wc, spec[1], k.poles.get(side))
                M = self.hand_end(rig, k, side, k.Wc, hang)
                if not k.poles.get(f"_auto_{side}"):     # a stow shares its draw's keys and keeps their poles
                    cands = pole_grid(sx) + ([k.poles[side]] if side in k.poles else [])
                    k.poles[side] = auto_pole(rig, side, M, cands, prev.get(side))
                    k.poles[f"_auto_{side}"] = True
                prev[side] = k.poles[side]
                if os.environ.get("DIAG") == self.name:
                    C.log("pole", self.name, k.t, side, [round(c, 2) for c in k.poles[side]])
                if side == drv:
                    place_poles(rig, {side: k.poles[side]})
                    reach_report(rig, {side: M})
                    k.Wc = to_chest(rig, self.carry_weapon(rig) if side == "l" else self.grip_weapon(rig))
                    rig[f"ik_arm_{side}"] = 0.0
                    bpy.context.view_layer.update()

    def find_grab(self, rig, side, W, along, pole=None, rad=0.055):
        """A hand closed round the tube `along` metres up the bore from the grip: the roll round the
        tube and the hand direction that the arm reaches best (hand socket in weapon root space)."""
        sx = 1 if side == "l" else -1
        a3 = W.to_3x3()
        axis = (a3 @ Vector((0, -1, 0))).normalized()
        c = W @ Vector((0, -along, self.wpn.nodes["muzzle"].translation.z))
        best = None
        cands = pole_grid(sx) + ([pole] if pole is not None else [])
        for sign in (1, -1):
            for rdeg in range(0, 360, 30):
                perp = Quaternion(axis, math.radians(rdeg)) @ (a3 @ Z)
                S = frame(c + perp * (rad - 0.012), -perp, axis * sign)
                M = hand_from_socket(rig, side, S)
                for p in cands:
                    place_poles(rig, {side: p})
                    e = reach_report(rig, {side: M})[side]
                    sc = e["reach_err_mm"] + 2.0 * e["frame_err_deg"] + 3.0 * arm_overshoot(rig, side)
                    if best is None or sc < best[0]:
                        best = (sc, W.inverted() @ S, rdeg, sign)
        rig[f"ik_arm_{side}"] = 0.0
        bpy.context.view_layer.update()
        C.log("grab", self.name, side, "along", along, "score", round(best[0], 1), "roll", best[2], "dir", best[3])
        return best[1]

    def hand_end(self, rig, k, side, Wc, hang):
        spec = getattr(k, side)
        if spec == "hang":
            return hang[side]
        if isinstance(spec, tuple) and spec[0] == "frame":
            return chest(rig) @ getattr(k, f"{side}_c")
        W = chest(rig) @ Wc
        if spec == "grip":
            return grip_target(rig, W)
        if spec == "support":
            return node_target(rig, "l", W, self.wpn.nodes["support_hand"])
        if is_carry(spec):
            return hand_from_socket(rig, side, W @ spec[1])
        if isinstance(spec, tuple) and spec[0] == "grab":
            return hand_from_socket(rig, side, W @ spec[2]["rel"])
        if isinstance(spec, tuple) and spec[0] == "node":
            off = spec[2] if len(spec) > 2 else Matrix.Identity(4)
            return node_target(rig, side, W, self.wpn.nodes[spec[1]] @ off)
        raise ValueError(spec)

    def pose(self, rig, f):
        t = f / FPS
        ks = self.keys
        i = max(j for j in range(len(ks)) if ks[j].t <= t + 1e-9) if t < ks[-1].t else len(ks) - 2
        a, b = ks[i], ks[min(i + 1, len(ks) - 1)]
        e = smooth((t - a.t) / (b.t - a.t)) if b.t > a.t else 0.0
        w = 2 * math.pi * t / ks[-1].t if self.loop else 2 * math.pi * t / 4.0
        bd = mix(a.body, b.body, e)
        pose_body(rig, bd, w)
        hang = hang_targets(rig, bd, w)
        Wc = None
        if a.Wc is not None and b.Wc is not None:
            Wc = lerp_m(a.Wc, b.Wc, e)
        P = rig.pose.bones
        drv = self.driver(a, b)
        for side, sx in (SIDES if drv == "l" else tuple(reversed(SIDES))):
            same = getattr(a, side) == getattr(b, side) and Wc is not None and getattr(a, side) != "hang" \
                and not (isinstance(getattr(a, side), tuple) and getattr(a, side)[0] == "frame")
            if same:
                M = self.hand_end(rig, a, side, Wc, hang)
            else:
                Ma = self.hand_end(rig, a, side, a.Wc, hang) if a.Wc is not None or getattr(a, side) == "hang" \
                    or getattr(a, side)[0] == "frame" else None
                Mb = self.hand_end(rig, b, side, b.Wc, hang) if b.Wc is not None or getattr(b, side) == "hang" \
                    or getattr(b, side)[0] == "frame" else None
                M = lerp_m(Ma, Mb, e)
            pa, pb = a.poles.get(side, DEFAULT_POLES[side]), b.poles.get(side, DEFAULT_POLES[side])
            R.move_to(rig, f"ctrl_elbow_pole_{side}", pos=pa.lerp(pb, e))
            rig[f"ik_arm_{side}"] = 1.0
            P[f"ctrl_hand_ik_{side}"].matrix = M
            if side == drv:
                bpy.context.view_layer.update()            # the weapon goes where the hand got to
                Wc = to_chest(rig, self.carry_weapon(rig) if side == "l" else self.grip_weapon(rig))
        bpy.context.view_layer.update()
        grip_hand(rig, "r", bd["curl_r"])
        grip_hand(rig, "l", bd["curl_l"])
        bpy.context.view_layer.update()
        return (chest(rig) @ Wc) if Wc is not None else None


def hand_at(rig, s, pos, fwd, up=Z):
    """Hand IK target with the hand socket on a frame at pos: fingers along fwd, pinky->index up."""
    return hand_from_socket(rig, s, frame(pos, fwd, up) @ ATTACH.inverted())


def reverse(clip_keys, T):
    """Time-reverse keys (a stow is its draw played backwards, with its own marker)."""
    out = []
    for k in reversed(clip_keys):
        kk = Key(T - k.t, k.body, k.W, k.r, k.l)
        kk.poles = k.poles                  # shared on purpose: the stow keeps the draw's elbow poles
        out.append(kk)
    return out


def roll_w(W, deg, axis_z):
    """Weapon frame W rolled about its own tube axis (the bore line axis_z above the root)."""
    c = W @ Vector((0, 0, axis_z))
    a = (W.to_3x3() @ Vector((0, -1, 0))).normalized()
    return Matrix.Translation(c) @ Quaternion(a, math.radians(deg)).to_matrix().to_4x4() @ Matrix.Translation(-c) @ W


def tube_frame(body, grip, bore, up):
    """Weapon root frame from a grip position in rest space (riding with the chest) and world
    bore and up directions (up is made square to the bore)."""
    bore = Vector(bore).normalized()
    up = Vector(up)
    return frame(body.follow("spine_03", Vector(grip)), bore, (up - bore * up.dot(bore)).normalized())


def heavy_draw(rig, body, launcher, aim_h, W_aim_h, poles_h):
    """Launcher draw and stow (08d, user request and review note 4; keys searched with the reach and
    clearance probes, scratch hv14/hv15). The stowed tube runs from the right hip to over the left
    shoulder, so the right hand cannot hold its grip where it lies.

    0-0.36 s the left hand rises in front of the shoulder, reaches over it and closes on the tube
    0.30 m up from the grip (head turned away from the hand); attach_hand_l: the weapon goes to the
    left hand keeping its world transform. 0.36-0.82 s the left hand draws it down until it lies
    across the lower back, muzzle left, grip at the right lower back, where the right hand takes it
    (attach_hand). The right hand brings it down beside the right leg, muzzle down, sweeping it
    well behind the thigh, then swings it up into a low carry across the front (muzzle forward-left,
    rear end outside the right hip), where the left hand closes round the tube; both hands lift it
    onto the shoulder and the left hand moves to the front grip. While a hand carries it, the weapon
    follows that hand's actual frame, as the game parents it. stow_heavy is the same path reversed."""
    AXZ = launcher.nodes["muzzle"].translation.z           # tube axis height over the grip
    RAD = 0.055                                             # tube radius
    head_r = dict(RELAX, head_z=-15.0, head_y=-8.0, clav_l=18.0, curl_l=0.8, breath=0.3)
    pose_body(rig, head_r, 0.0)
    S = stowed(rig, "heavy")
    a3 = S.to_3x3()
    axis = (a3 @ Vector((0, -1, 0))).normalized()
    perp = Quaternion(axis, math.radians(60.0)) @ (a3 @ Z)      # palm side of the tube (probe: roll 60)
    grab = frame(S @ Vector((0, -0.30, AXZ)) + perp * (RAD - 0.012), -perp, -axis)
    rel = S.inverted() @ grab                                   # socket_hand_l in weapon root space
    carry = ("carry", rel)
    W1 = lambda r, b: stowed(r, "heavy")                       # noqa: E731

    def W3(r, b):                                               # across the lower back, muzzle left
        ch = chest(r).to_3x3()
        al = math.radians(88.0)
        bore = (ch @ Vector((math.sin(al), 0.12, math.cos(al)))).normalized()
        up = ch @ Vector((-math.cos(al), 0.0, math.sin(al)))
        return roll_w(frame(body.follow("spine_03", Vector((-0.10, 0.40, 1.15))), bore, up), -30.0, AXZ)
    W_mid = lambda r, b: Matrix.Translation(Vector((0.0, 0.06, 0.02))) @ lerp_m(W1(r, b), W3(r, b), 0.5)  # noqa: E731
    W_mid1 = lambda r, b: Matrix.Translation(Vector((0.0, 0.06, 0.04))) @ lerp_m(W1(r, b), W_mid(r, b), 0.5)  # noqa: E731
    W3b = lambda r, b: Matrix.Translation(Vector((-0.10, 0.05, 0.06))) @ W3(r, b)                      # noqa: E731
    # The right hand brings it down beside the right leg, muzzle down, rear end up outside the
    # shoulder (as the carbine draw), swinging it well behind the thigh on the way; then forward
    # into a diagonal in front (muzzle forward-left, rear end by the right hip) where the left hand
    # takes the front grip; both hands lift it onto the shoulder (probe hv15: clearance 59 and 26 mm).
    W_side = lambda r, b: tube_frame(body, (-0.50, 0.15, 1.00), (0.0, 0.2, -0.98), (-0.5, -0.849, -0.173))   # noqa: E731
    W_sweep = lambda r, b: Matrix.Translation(chest(r).to_3x3() @ Vector((0.0, 0.30, 0.06))) \
        @ lerp_m(W3b(r, b), W_side(r, b), 0.5)                                                           # noqa: E731
    W_front = lambda r, b: tube_frame(body, (-0.26, -0.40, 1.18), (0.6428, -0.7660, 0.06), (-0.12, 0.17, 0.978))  # noqa: E731
    # Lifting onto the shoulder: the rear end rises outside the right upper arm.
    W_lift = lambda r, b: Matrix.Translation(chest(r).to_3x3() @ Vector((0.0, 0.0, 0.08))) \
        @ lerp_m(W_front(r, b), W_aim_h(r, b), 0.6)                                                     # noqa: E731
    pre_grab = ("frame", lambda r, b: hand_from_socket(r, "l", Matrix.Translation(Vector((0.04, -0.06, 0.10)))
                                                       @ stowed(r, "heavy") @ rel))
    pre_grip = ("frame", lambda r, b: Matrix.Translation(Vector((-0.05, 0.05, -0.06))) @ grip_target(r, W3(r, b)))
    # In front the left hand closes round the tube (the roll that the arm reaches best is searched),
    # and moves to the front grip as it comes to the aim.
    hold_l = ("grab", 0.12, {})                                 # 0.12 m up the bore from the grip
    pre_sup = ("frame", lambda r, b: Matrix.Translation(Vector((0.0, 0.0, -0.07)))
               @ node_target(r, "l", W_front(r, b), launcher.nodes["support_hand"]))
    back = dict(RELAX, twist=-6.0, pelvis=(0.0, 0.0, -0.01, -6.0, 0.0), head_z=-4.0, curl_l=2.0, curl_r=0.8, breath=0.3)
    b3b = dict(RELAX, head_z=4.0, head_y=6.0, twist=-6.0, pelvis=(0.0, 0.0, -0.01, -6.0, 0.0), curl_r=2.6, breath=0.3)
    b_side = dict(RELAX, twist=-4.0, head_z=6.0, curl_r=2.6, breath=0.3)
    b_front = dict(RELAX, flex=12.0, twist=12.0, clav_l=4.0, head_z=-2.0, curl_r=2.6, curl_l=2.2, breath=0.3)
    pl = lambda *v: Vector(v)                                   # noqa: E731
    # The hand rises in front of the shoulder first (a straight path from the hip to behind the
    # shoulder runs through the shoulder), palm back, fingers up.
    raise_l = ("frame", lambda r, b: hand_at(r, "l", body.follow("spine_03", Vector((0.28, -0.30, 1.78))),
                                             Vector((0.05, 0.25, 1.0)), Vector((-1.0, 0.0, 0.1))))
    keys = [Key(0.00, RELAX),
            Key(0.09, dict(RELAX, head_z=-6.0, head_y=-3.0, clav_l=4.0, breath=0.3), None, "hang", raise_l, {"l": pl(0.6, 0.0, 1.0)}),
            Key(0.20, head_r, None, "hang", pre_grab, {"l": pl(0.3, -0.4, 2.3)}),
            Key(0.36, dict(head_r, curl_l=2.0), W1, "hang", carry, {"l": pl(0.2, -0.4, 2.3)}),
            Key(0.46, dict(head_r, head_z=-12.0, head_y=-6.0, curl_l=2.0, clav_l=16.0), W_mid1, "hang", carry, {"l": pl(0.3, -0.4, 1.4)}),
            Key(0.58, dict(RELAX, head_z=-8.0, head_y=-4.0, twist=-4.0, curl_l=2.0, curl_r=0.8, clav_l=8.0, breath=0.3), W_mid, "hang", carry,
                {"l": pl(0.6, 0.0, 1.8)}),
            Key(0.70, back, W3, pre_grip, carry, {"l": pl(0.6, 0.4, 1.0), "r": pl(-0.3, 0.8, 0.6)}),
            Key(0.82, dict(back, curl_r=2.6), W3, "grip", carry, {"l": pl(0.6, 0.4, 1.0), "r": pl(-0.3, 0.8, 0.6)}),
            Key(0.94, dict(b3b, curl_l=1.1), W3b, "grip", "hang", {"r": pl(-0.3, 0.8, 0.6)}),
            Key(1.08, mix(b3b, b_side, 0.5), W_sweep, "grip", "hang", {"r": pl(-0.3, 0.4, 1.8)}),
            Key(1.24, b_side, W_side, "grip", "hang", {"r": pl(-0.3, 0.4, 1.8)}),
            Key(1.44, b_front, W_front, "grip", "hang", {"r": pl(0.0, 0.0, 0.6)}),
            Key(1.56, b_front, W_front, "grip", hold_l, {"r": pl(0.0, 0.0, 0.6), "l": pl(0.9, -0.4, 0.6)}),
            Key(1.74, mix(b_front, aim_h, 0.7), W_lift, "grip", hold_l, {"r": pl(-0.6, 0.4, 1.0)}),
            Key(1.84, aim_h, W_aim_h, "grip", "support", poles_h),
            Key(2.05, aim_h, W_aim_h, "grip", "support", poles_h)]
    T = 2.05
    return [Clip("draw_heavy", launcher, keys, markers=[("attach_hand_l", 0.36), ("attach_hand", 0.82)], carry=rel, follow=True),
            Clip("stow_heavy", launcher, reverse(keys, T), markers=[("attach_hand_l", round(T - 0.82, 3)),
                                                                     ("attach_stow", round(T - 0.36, 3))], carry=rel, follow=True)]


def define_clips(rig, body, W):
    rifle, pistol, launcher, grenade = W["medium"], W["light"], W["heavy"], W["grenade"]
    clips = []

    # --- medium (carbine) ------------------------------------------------------------
    aim_m, res_m, miss_m = solve_aim(rig, body, rifle, "medium", dict(SQUARE, foot_l=(0.03, -0.10, 10.0), foot_r=(-0.02, 0.08, 20.0),
                                                              pelvis=(0.0, -0.015, -0.035, -20.0, 0.0), flex=10.0),
                             {"neck": (-5, 16), "neck_y": (-12, 5), "head_x": (-10, 14), "head_y": (-20, 10),
                              "head_z": (-10, 25), "lean": (-10, 4), "clav_r": (-4, 20), "twist": (-30, 25),
                              "flex": (0, 12), "hinge": (0, 10)}, butt_ranges=((0.0, 0.04), (0.0, 0.10)), face_max=15.0)
    # Low ready scans: face near vertical, gaze a little below level (08d review: was bowed 35-40 deg).
    ready_m = level_head(rig, aim_m, 7.0)
    W_aim_m = lambda r, b: aim_frame(b, rifle, "medium", butt=res_m)[0]           # noqa: E731
    W_low_m = lambda r, b: aim_frame(b, rifle, "medium", pitch=35, butt=res_m)[0]  # noqa: E731
    poles_m = {"r": Vector((-0.75, 0.30, 0.95)), "l": Vector((0.35, -0.05, 0.80))}
    clips.append(Clip("ready_medium", rifle, [Key(0, ready_m, W_low_m, "grip", "support", poles_m),
                                              Key(3.0, ready_m, W_low_m, "grip", "support", poles_m)], loop=True))
    clips.append(Clip("aim_medium", rifle, [Key(0, aim_m, W_aim_m, "grip", "support", poles_m),
                                            Key(3.0, aim_m, W_aim_m, "grip", "support", poles_m)], loop=True))
    # Draw from the back (muzzle-down carry): the right hand reaches back by the hip, takes the
    # grip, swings the carbine out to the right side muzzle up, and brings it to low ready.
    reach = dict(RELAX, pelvis=(0.0, 0.0, -0.02, -15.0, 0.0), twist=-10.0, flex=8.0, curl_r=0.8, breath=0.3)
    back_pole = {"r": Vector((-0.3, 0.4, 1.0))}
    grasp_m = ("frame", lambda r, b: grip_target(r, stowed(r, "medium")))
    pre_m = ("frame", lambda r, b: Matrix.Translation(Vector((-0.08, 0.0, -0.10))) @ grip_target(r, stowed(r, "medium")))
    # Out beside the right hip, still muzzle down, then forward and up to low ready.
    side_m = lambda r, b: frame(body.follow("spine_03", Vector((-0.43, 0.17, 1.04))), Vector((0.05, -0.30, -0.95)),  # noqa: E731
                                Vector((0.95, 0.0, 0.05)))
    front_m = lambda r, b: frame(body.follow("spine_03", Vector((-0.26, -0.32, 1.12))), Vector((0.05, -0.9, -0.4)),  # noqa: E731
                                 Vector((0.4, -0.5, 0.75)))
    keys = [Key(0.00, RELAX),
            Key(0.30, reach, None, pre_m, "hang", back_pole),
            Key(0.45, reach, None, grasp_m, "hang", back_pole),
            Key(0.55, reach, lambda r, b: stowed(r, "medium"), "grip", "hang", back_pole),
            Key(0.95, mix(reach, ready_m, 0.5), side_m, "grip", "hang", {"r": Vector((-0.8, 0.3, 0.9))}),
            Key(1.12, mix(reach, ready_m, 0.8), front_m, "grip", "hang"),
            Key(1.30, ready_m, W_low_m, "grip", "support", poles_m),
            Key(1.50, ready_m, W_low_m, "grip", "support", poles_m)]
    clips.append(Clip("draw_medium", rifle, keys, markers=[("attach_hand", 0.55)]))
    clips.append(Clip("stow_medium", rifle, reverse(keys, 1.50), markers=[("attach_stow", 0.95)]))
    # Reload: weapon brought in and canted, the left hand strips the magazine, swaps it at the
    # chest pouch and seats it again (the game swaps the actual magazine; markers only).
    W_in_m = lambda r, b: aim_frame(b, rifle, "medium", pitch=20, butt=res_m)[0] @ Matrix.Rotation(math.radians(-15), 4, "Y")  # noqa: E731
    mag_down = Matrix.Translation(Vector((0.05, 0.03, -0.22)))      # well clear of the well (reads at game distance)
    reload_m = dict(level_head(rig, ready_m, 26.0), neck_y=ready_m["neck_y"] * 0.4)     # eyes on the magazine well
    pouch = ("frame", lambda r, b: hand_from_socket(r, "l", frame(body.follow("spine_03", body.mag_pouch + Vector((0, -0.03, 0.03))),
                                                                     Vector((0, -1, 0))) @ ATTACH.inverted()))
    keys = [Key(0.00, ready_m, W_low_m, "grip", "support", poles_m),
            Key(0.35, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(0.50, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(0.80, reload_m, W_in_m, "grip", ("node", "magazine", mag_down), poles_m),
            Key(1.20, reload_m, W_in_m, "grip", pouch, poles_m),
            Key(1.45, reload_m, W_in_m, "grip", pouch, poles_m),
            Key(1.85, reload_m, W_in_m, "grip", ("node", "magazine", mag_down), poles_m),
            Key(2.05, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(2.20, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(2.55, ready_m, W_low_m, "grip", "support", poles_m),
            Key(2.70, ready_m, W_low_m, "grip", "support", poles_m)]
    clips.append(Clip("reload_medium", rifle, keys, markers=[("mag_out", 0.50), ("mag_in", 2.05)], mag=(0.50, 2.05)))

    # --- light (pistol) --------------------------------------------------------------
    aim_l = AIM_LIGHT
    W_aim_l = lambda r, b: aim_frame(b, pistol, "light", relief=0.40)[0]  # noqa: E731   arms' reach
    poles_l = POLES_LIGHT
    clips.append(Clip("aim_light", pistol, [Key(0, aim_l, W_aim_l, "grip", "support", poles_l),
                                            Key(3.0, aim_l, W_aim_l, "grip", "support", poles_l)], loop=True))
    grasp_l = ("frame", lambda r, b: grip_target(r, stowed(r, "light")))
    lift_l = lambda r, b: Matrix.Translation(Vector((0, 0, 0.16))) @ stowed(r, "light")   # noqa: E731
    chest_l = lambda r, b: frame(body.follow("spine_03", Vector((-0.12, -0.34, 1.22))), Vector((0, -1, -0.15)))  # noqa: E731
    reach_l = dict(RELAX, curl_r=0.8, flex=6.0, lean=-3.0)
    keys = [Key(0.00, RELAX),
            Key(0.35, reach_l, None, grasp_l, "hang"),
            Key(0.45, reach_l, lambda r, b: stowed(r, "light"), "grip", "hang"),
            Key(0.62, mix(reach_l, aim_l, 0.3), lift_l, "grip", "hang"),
            Key(0.85, mix(reach_l, aim_l, 0.7), chest_l, "grip", "hang", {"r": Vector((-0.6, 0.3, 0.8))}),
            Key(1.15, aim_l, W_aim_l, "grip", "support", poles_l),
            Key(1.30, aim_l, W_aim_l, "grip", "support", poles_l)]
    clips.append(Clip("draw_light", pistol, keys, markers=[("attach_hand", 0.45)]))
    clips.append(Clip("stow_light", pistol, reverse(keys, 1.30), markers=[("attach_stow", 0.85)]))
    W_in_l = lambda r, b: frame(body.follow("spine_03", Vector((-0.06, -0.32, 1.30))), Vector((0, -1, 0.25)))  # noqa: E731
    mag_dn_l = Matrix.Translation(Vector((0, 0, -0.10)))
    bpouch = ("frame", lambda r, b: hand_from_socket(r, "l", frame(body.belt_pouch + Vector((0, -0.03, 0.03)), Vector((0, -1, 0)))
                                                     @ ATTACH.inverted()))
    keys = [Key(0.00, aim_l, W_aim_l, "grip", "support", poles_l),
            Key(0.30, aim_l, W_in_l, "grip", ("node", "magazine"), poles_l),
            Key(0.40, aim_l, W_in_l, "grip", ("node", "magazine"), poles_l),
            Key(0.65, aim_l, W_in_l, "grip", ("node", "magazine", mag_dn_l), poles_l),
            Key(1.00, aim_l, W_in_l, "grip", bpouch, {"r": poles_l["r"], "l": Vector((0.6, 0.4, 0.8))}),
            Key(1.20, aim_l, W_in_l, "grip", bpouch, {"r": poles_l["r"], "l": Vector((0.6, 0.4, 0.8))}),
            Key(1.50, aim_l, W_in_l, "grip", ("node", "magazine", mag_dn_l), poles_l),
            Key(1.65, aim_l, W_in_l, "grip", ("node", "magazine"), poles_l),
            Key(1.95, aim_l, W_aim_l, "grip", "support", poles_l),
            Key(2.10, aim_l, W_aim_l, "grip", "support", poles_l)]
    clips.append(Clip("reload_light", pistol, keys, markers=[("mag_out", 0.40), ("mag_in", 1.65)], mag=(0.40, 1.65)))

    # --- heavy (launcher) ------------------------------------------------------------
    aim_h, _, miss_h = solve_aim(rig, body, launcher, "heavy", READY,
                             {"neck": (-5, 25), "neck_y": (-20, 10), "head_x": (-10, 25), "head_y": (-25, 10),
                              "head_z": (-10, 25), "lean": (-10, 6), "clav_r": (-4, 16), "twist": (-10, 30), "hinge": (0, 12)},
                                 wrist_poles=[Vector((-0.70, 0.30, 1.05)), Vector((-0.85, 0.0, 1.0)), Vector((-0.6, 0.5, 0.9)),
                                              Vector((-0.9, 0.3, 1.3))])
    W_aim_h = lambda r, b: aim_frame(b, launcher, "heavy")[0]  # noqa: E731
    poles_h = {"r": Vector((-0.70, 0.30, 1.05)), "l": Vector((0.30, -0.10, 0.70))}
    clips.append(Clip("aim_heavy", launcher, [Key(0, aim_h, W_aim_h, "grip", "support", poles_h),
                                              Key(3.0, aim_h, W_aim_h, "grip", "support", poles_h)], loop=True))
    clips += heavy_draw(rig, body, launcher, aim_h, W_aim_h, poles_h)

    # --- grenade throw (overhand, in place) ------------------------------------------
    # 08d review: pin pulled with both hands at the sternum, the twist loaded into the hips and
    # trunk, the cocked hand well behind and above the shoulder (elbow at shoulder height).
    grasp_g = ("frame", lambda r, b: grip_target(r, stowed(r, "grenade")))
    wind = dict(RELAX, foot_l=(0.03, -0.16, 12.0), foot_r=(-0.02, 0.12, 20.0), pelvis=(0.0, 0.02, -0.04, -30.0, 4.0),
                twist=-20.0, flex=-4.0, lean=6.0, head_z=40.0, curl_r=2.2, curl_l=0.4)
    throw = dict(wind, pelvis=(0.0, -0.04, -0.05, 15.0, -3.0), twist=22.0, flex=16.0, lean=-4.0, head_z=-10.0)
    follow = dict(throw, pelvis=(0.0, -0.05, -0.06, 16.0, -4.0), flex=24.0, head_z=-18.0)
    pin = dict(RELAX, foot_l=(0.02, -0.08, 10.0), foot_r=(-0.02, 0.06, 16.0), flex=9.0, neck=6.0, head_x=12.0,
               curl_r=2.2, curl_l=1.6, breath=0.3)
    # Cocked and release: palm forward, so pinky->index (grip up) points to the body's left.
    # Placed from the right shoulder joint at each key's pose: cocked behind and above it (elbow
    # at shoulder height), released forward and up of it with the arm nearly straight.
    sh = lambda r: r.matrix_world @ r.pose.bones["upperarm_r"].head                       # noqa: E731
    W_wind = lambda r, b: frame(sh(r) + Vector((-0.20, 0.27, 0.17)), Vector((0, 0.3, 0.95)), X)   # noqa: E731
    W_rel = lambda r, b: frame(sh(r) + Vector((-0.04, -0.46, 0.22)), Vector((0, -0.9, 0.4)), Vector((0.7, 0, 0.7)))  # noqa: E731
    W_pin = lambda r, b: frame(sh(r) + Vector((0.17, -0.30, -0.16)), Vector((0.2, -1, 0)), X)    # noqa: E731
    ring = lambda r, b, dx: hand_at(r, "l", (W_pin(r, b) @ Vector((0.0, 0.0, 0.0))) + Vector((0.05 + dx, -0.02, 0.06)),  # noqa: E731
                                    Vector((-1.0, -0.3, -0.2)))
    point_l = ("frame", lambda r, b: hand_at(r, "l", Vector((0.20, -0.55, 1.55)), Vector((-0.2, -1, 0.1))))
    tuck_l = ("frame", lambda r, b: hand_at(r, "l", Vector((0.18, -0.20, 1.15)), Vector((-0.4, -0.6, 0.3))))
    keys = [Key(0.00, RELAX),
            Key(0.35, dict(RELAX, curl_r=0.8, lean=-2.0), None, grasp_g, "hang"),
            Key(0.45, dict(RELAX, curl_r=2.2, lean=-2.0), lambda r, b: stowed(r, "grenade"), "grip", "hang"),
            # Brought up in front of the sternum; the left hand takes the ring and pulls it out to the left.
            Key(0.62, pin, W_pin, "grip", ("frame", lambda r, b: ring(r, b, 0.0))),
            Key(0.76, pin, W_pin, "grip", ("frame", lambda r, b: ring(r, b, 0.10))),
            # Out to the side at shoulder height on the way up (keeps the arm off the chest).
            Key(0.88, mix(pin, wind, 0.6), lambda r, b: frame(sh(r) + Vector((-0.30, 0.04, 0.04)), Vector((0, -0.3, 0.95)), X),
                "grip", "hang"),
            Key(1.02, wind, W_wind, "grip", point_l, {"r": Vector((-0.8, 0.4, 1.3))}),
            Key(1.22, throw, W_rel, "grip", tuck_l, {"r": Vector((-0.6, 0.2, 1.4))}),
            # Follow-through: the empty hand sweeps down across to the left hip.
            Key(1.52, follow, None, ("frame", lambda r, b: grip_target(r, frame(sh(r) + Vector((0.20, -0.42, -0.48)),
                                                                                  Vector((0.3, -0.8, -0.4)), X))), tuck_l),
            Key(2.10, RELAX)]
    clips.append(Clip("grenade_throw", grenade, keys, markers=[("grenade_spawn", 0.45), ("grenade_pin", 0.76),
                                                              ("grenade_release", 1.22)]))
    pitches = {}
    for nm, bb in (("aim_medium", aim_m), ("ready_medium", ready_m), ("reload_medium", reload_m), ("aim_heavy", aim_h)):
        pose_body(rig, bb, 0.0)
        pitches[f"{nm}_head_pitch_deg"] = round(head_pitch(rig), 1)
    return clips, {**pitches, "aim_medium_butt_slide_m": [round(c, 3) for c in res_m],
                   "aim_medium_eye_off_sight_line_mm": round(miss_m * 1000, 1),
                   "aim_heavy_eye_off_sight_line_mm": round(miss_h * 1000, 1)}


# ------------------------------------------------------------------ props in the scene
def append_weapon(wid, copy):
    path = WEAPONS / wid / "source" / f"{wid}.blend"
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = list(src.objects)
    root = None
    for o in dst.objects:
        if o is None:
            continue
        bpy.context.scene.collection.objects.link(o)
        o.name = f"{copy}:{o.name}"
        if o.parent is None and o.type == "EMPTY":
            root = o
    return root


def tree_of(o):
    out = [o]
    for c in o.children:
        out += tree_of(c)
    return out


def show(root, on):
    for o in tree_of(root):
        o.hide_render = not on


class Props:
    """Stowed copies of the whole loadout plus a hand copy of each weapon, placed per frame."""

    def __init__(self, rig):
        self.rig = rig
        self.stow, self.hand = {}, {}
        for slot, wid in LOADOUT.items():
            socks = ["socket_grenade_l", "socket_grenade_r"] if slot == "grenade" else [STOW[slot]]
            self.stow[slot] = [(sk, append_weapon(wid, f"{wid}_stow{i}")) for i, sk in enumerate(socks)]
            self.hand[slot] = append_weapon(wid, f"{wid}_hand")
            show(self.hand[slot], False)

    def place(self, clip, f):
        """Position every prop for frame f of clip (markers decide which copy is visible)."""
        rig = self.rig
        t = f / FPS
        mk = dict(clip.markers) if clip else {}
        slot = clip.wpn.slot if clip else None
        in_hand, in_left = False, False
        if clip:
            if "attach_hand" in mk:
                in_hand = t >= mk["attach_hand"] - 1e-6
            elif "attach_stow" in mk:
                in_hand = t < mk["attach_stow"] - 1e-6
            elif "grenade_spawn" in mk:
                in_hand = mk["grenade_spawn"] - 1e-6 <= t < mk["grenade_release"] - 1e-6
            else:
                in_hand = True
            if "attach_hand_l" in mk:          # contract §3: the left hand carries it in between
                if "attach_hand" in mk:
                    in_left = mk["attach_hand_l"] - 1e-6 <= t < mk["attach_hand"] - 1e-6
                else:
                    in_left = mk["attach_hand_l"] - 1e-6 <= t < mk["attach_stow"] - 1e-6
                    in_hand = in_hand and not in_left
                in_hand = in_hand or in_left
        for sl, copies in self.stow.items():
            for k, (sk, root) in enumerate(copies):
                root.matrix_world = socket_world(rig, sk) @ ATTACH
                hide = sl == slot and in_hand and (sl != "grenade" or sk == STOW["grenade"])
                if sl == "grenade" and clip and clip.name == "grenade_throw" and sk == STOW["grenade"] \
                        and t >= mk["grenade_spawn"] - 1e-6:
                    hide = True
                show(root, not hide)
        for sl, root in self.hand.items():
            on = sl == slot and in_hand
            show(root, on)
            if on:
                root.matrix_world = clip.carry_weapon(rig) if in_left else socket_world(rig, "socket_hand_r") @ ATTACH
        if clip and clip.mag and slot:
            # Contract: at mag_out the game parents the magazine node to socket_hand_l keeping its
            # world transform; at mag_in it returns to the weapon at its own local transform.
            root = self.hand[slot]
            mag = next(o for o in tree_of(root) if o.name.endswith(":magazine"))
            mag.matrix_parent_inverse = Matrix.Identity(4)
            local = clip.wpn.nodes["magazine"]
            if clip.mag[0] - 1e-6 <= t < clip.mag[1] - 1e-6:
                mag.matrix_world = socket_world(rig, "socket_hand_l") @ self.mag_offset
            else:
                mag.matrix_world = root.matrix_world @ local
        bpy.context.view_layer.update()

    def mag_grab(self, clip, act, slot_):
        """The magazine's offset from socket_hand_l at mag_out (what the game would keep)."""
        A.play(self.rig, act, slot_)
        bpy.context.scene.frame_set(int(round(clip.mag[0] * FPS)))
        root_w = socket_world(self.rig, "socket_hand_r") @ ATTACH
        self.mag_offset = socket_world(self.rig, "socket_hand_l").inverted() @ root_w @ clip.wpn.nodes["magazine"]


# ------------------------------------------------------------------ checks
def check_weapon_clip(rig, clip, act, slot, targets, names_gear, limits, orders, report):
    """Grip and support errors against the intended frames, joint limits, and weapon or hand
    penetration into the body and gear."""
    from mathutils.bvhtree import BVHTree
    A.play(rig, act, slot)
    P = rig.pose.bones
    out = {"frames": clip.N, "seconds": round(clip.N / FPS, 2), "loop": clip.loop,
           "markers": {n: t for n, t in clip.markers}}
    worst = {"r": [0.0, 0.0, None, None], "l": [0.0, 0.0, None, None]}
    viol, vframes, bad = {}, {}, {"r": [], "l": []}
    diag = os.environ.get("DIAG") == clip.name
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        if diag:
            row = {s: [round((P[f"hand_{s}"].matrix.translation - targets[f][s].translation).length * 1000),
                       round(qangle(P[f"hand_{s}"].matrix, targets[f][s]))] for s in ("r", "l")}
            ang = {b: [round(v) for v in R.local_angles(rig, b, orders[b], limits[b])] for b in ("upperarm_l", "lowerarm_l", "hand_l",
                                                                                     "upperarm_r", "lowerarm_r", "hand_r")}
            dirs = {b: [round(c, 2) for c in (P[b].tail - P[b].head).normalized()] for b in ("upperarm_l", "lowerarm_l")}
            C.log("diag", clip.name, f, row, ang, dirs)
        for s in ("r", "l"):
            M = targets[f].get(s)
            if M is None:
                continue
            h = P[f"hand_{s}"].matrix
            d = (h.translation - M.translation).length * 1000
            a = qangle(h, M)
            if d > 15 or a > 20:
                bad[s].append(f)
            if d > worst[s][0]:
                worst[s][0], worst[s][2] = round(d, 1), f
            if a > worst[s][1]:
                worst[s][1], worst[s][3] = round(a, 1), f
        for b in limits:
            ang = R.local_angles(rig, b, orders[b], limits[b])
            for k, v in enumerate(ang):
                lo, hi = limits[b][k]
                over = max(lo - v, v - hi)
                if over > 1.5:
                    viol[b] = max(viol.get(b, 0), round(over, 1))
                    vframes.setdefault(b, []).append(f)
    out["hand_err_worst"] = {s: {"mm": w[0], "frame": w[2], "deg_max": w[1], "deg_frame": w[3]} for s, w in worst.items()}
    out["limit_overshoot_deg"] = viol
    out["limit_overshoot_frames"] = {b: [min(f_), max(f_)] for b, f_ in vframes.items()}
    out["reach_bad_frames"] = {s: [min(f_), max(f_)] for s, f_ in bad.items() if f_}
    A.stop(rig)
    report[clip.name] = out
    return out


def penetration(rig, clip, act, slot, props, step=3):
    """Weapon vertices more than 4 mm inside the body and gear, worst frame (sampled)."""
    from mathutils.bvhtree import BVHTree
    A.play(rig, act, slot)
    dg = bpy.context.evaluated_depsgraph_get()
    body_objs = [o for c in ("game_low", "gear_low") for o in bpy.data.collections[c].objects
                 if o.type == "MESH" and not o.hide_render
                 and not o.name.startswith(("hair", "gloves", "knuckle_guard", "glove_strap"))]   # the hand holds it
    from mathutils.kdtree import KDTree
    worst = [0, None]
    head_clear = [9.0, None]
    t_path = clip.keys[-3].t if len(clip.keys) > 3 else clip.keys[-1].t   # before the weapon settles at the face
    hb, Bh = rig.pose.bones["head"], rig.data.bones["head"]
    for f in range(0, clip.N + 1, step):
        bpy.context.scene.frame_set(f)
        props.place(clip, f)
        dg = bpy.context.evaluated_depsgraph_get()
        verts, polys, owner = [], [], []
        for o in body_objs:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            off = len(verts)
            verts += [o.matrix_world @ v.co for v in me.vertices]
            polys += [[off + i for i in p.vertices] for p in me.polygons]
            owner += [o.name] * len(me.polygons)
            e.to_mesh_clear()
        tree = BVHTree.FromPolygons(verts, polys)
        root = props.hand[clip.wpn.slot]
        if root.children and not next(iter(tree_of(root)[1:])).hide_render:
            # head, helmet and headset: body and gear points within 0.20 m of the head's centre
            hc = rig.matrix_world @ (hb.head + (hb.tail - hb.head) * 0.4)
            near = [v for v in verts if (v - hc).length < 0.20]
            kd = KDTree(len(near))
            for i, v in enumerate(near):
                kd.insert(v, i)
            kd.balance()
            for o in tree_of(root):
                if o.type == "MESH":
                    for v in o.data.vertices:
                        d = kd.find(o.matrix_world @ v.co)[2] if near else 9.0
                        if d < head_clear[0] and (f / FPS <= t_path if clip.name.startswith("draw") else
                                                  f / FPS >= clip.keys[-1].t - t_path):
                            head_clear = [d, f]
            n, who, where = 0, {}, []
            for o in tree_of(root):
                if o.type != "MESH":
                    continue
                for v in o.data.vertices:
                    p = o.matrix_world @ v.co
                    hit = tree.find_nearest(p, 0.05)
                    if hit[0] is not None and (p - hit[0]).dot(hit[1]) < -0.004:
                        n += 1
                        who[owner[hit[2]]] = who.get(owner[hit[2]], 0) + 1
                        where.append((p, root.matrix_world.inverted() @ p))
            if os.environ.get("DIAG") == clip.name and n:
                mw = sum((w for w, _ in where), Vector()) / len(where)
                ml = sum((l_ for _, l_ in where), Vector()) / len(where)
                ys = [l_.y for _, l_ in where]
                C.log("pen", clip.name, f, n, who, "world", [round(c, 2) for c in mw], "root-space", [round(c, 2) for c in ml],
                      "y range", round(min(ys), 2), round(max(ys), 2))
            if n > worst[0]:
                worst = [n, f]
    A.stop(rig)
    return worst, {"mm": round(head_clear[0] * 1000, 1), "frame": head_clear[1]}


# ------------------------------------------------------------------ renders
def filmstrip(rig, clip, act, slot, props, frames, view, res=(520, 1080), frame_=None, target_x=0.0):
    A.play(rig, act, slot)
    paths = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        props.place(clip, f)
        paths += C.render_views(f"{PASS}_{clip.name}_{view}_f{f:03d}", views=(view,), res=res, frame=frame_,
                                target_x=target_x)
    C.contact_sheet(paths, f"{PASS}_{clip.name}_{view}")
    for p_ in paths:
        p_.unlink()
    A.stop(rig)


def main():
    C.load_stage("08_anim")
    rig = bpy.data.objects["rig"]
    setup(rig)
    if os.environ.get("PROBE2"):
        # Launcher stow search: tube centre T (rest pose), angle from vertical; grip reach score.
        B = rig.data.bones
        So = rig.data.bones[STOW["heavy"]]
        cur = socket_world(rig, STOW["heavy"])
        Ty = (cur @ Vector((0, 0.15, -0.10))).y          # current tube-centre depth
        res = []
        for tx in (-0.02, -0.06, -0.10, -0.14):
            for tz in (1.26, 1.30, 1.34, 1.38):
                for ang in (25, 30, 35, 40):
                    a = math.radians(ang)
                    fl = Vector((math.sin(a), 0, math.cos(a)))
                    up_l = fl.cross(Vector((0, 1, 0)))
                    T = Vector((tx, Ty, tz))
                    bottom = T - fl * 0.50
                    top = T + fl * 0.50
                    if bottom.z < 0.90 or bottom.x < -0.34:
                        continue
                    for flip in (1, -1):
                        fwd, up = -fl * flip, -up_l * flip
                        root = T - up * 0.15 + fwd * 0.10
                        M = frame(root, Vector(), Vector())  # placeholder replaced below
                        S = Matrix((up.cross(fwd), up, fwd)).transposed().to_4x4()   # socket: X, +Y up, +Z bore
                        S.translation = root
                        A.pose_idle(rig, 0, 200)
                        Mt = grip_target(rig, S @ ATTACH)
                        sc, pl, e = best_pole(rig, "r", Mt, pole_grid(-1))
                        place_poles(rig, {"r": pl}); reach_report(rig, {"r": Mt})
                        ov = arm_overshoot(rig, "r")
                        elbow = rig.pose.bones["lowerarm_r"].head.z
                        rig["ik_arm_r"] = 0.0
                        res.append((e["reach_err_mm"] + 2 * e["frame_err_deg"] + 4 * ov, tx, tz, ang, flip,
                                    [round(c, 2) for c in root], e, round(ov, 1), round(elbow, 2),
                                    [round(c, 2) for c in top], [round(c, 2) for c in bottom]))
        res.sort(key=lambda t: t[0])
        for t in res[:12]:
            C.log("probe2", round(t[0], 1), t[1:])
        return
    if os.environ.get("PROBE"):
        C.write_report("08b_probe_report", probe(rig))
        return
    rig_report = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rig_report["limits_local_xyz_deg"], rig_report["limit_euler_order"]
    LIMITS.update(limits)
    LIMITS["_orders"] = orders
    body = Body(rig)
    W = {slot: Weapon(wid) for slot, wid in LOADOUT.items()}
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    clips, solve = define_clips(rig, body, W)
    clips = [c for c in clips if not only or c.name in only]
    names = A.deform_names(rig)
    report = {"stage": "08b_weapon_anim", "pass": PASS, "fps": FPS, "aim_solve": solve, "clips": {},
              "weapons": {s: f"{w.id}@{w.version}" for s, w in W.items()}}
    built = []
    for clip in clips:
        clip.prepare(rig, body)
        targets = []
        frames, Ws = [], []
        for f in range(clip.N + 1):
            Wf = clip.pose(rig, f % clip.N if clip.loop else f)
            P = rig.pose.bones
            targets.append({s: P[f"ctrl_hand_ik_{s}"].matrix.copy() for s, _ in SIDES})
            frames.append(A.capture(rig, names))
            Ws.append(Wf)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            m = act.pose_markers.new(n)
            m.frame = int(round(t * FPS))
        R.reset_pose(rig)
        out = check_weapon_clip(rig, clip, act, slot, targets, None, limits, orders, report["clips"])
        built.append((clip, act, slot))
        C.log(clip.name, json.dumps(out))
    props = Props(rig)
    for clip, act, slot in built:
        if clip.mag:
            props.mag_grab(clip, act, slot)
        pen, hc = penetration(rig, clip, act, slot, props)
        report["clips"][clip.name]["weapon_vertices_inside_worst"] = pen
        report["clips"][clip.name]["weapon_head_clearance"] = hc
        C.log(clip.name, "penetration", pen, "head clearance", hc)
    props.place(None, 0)
    report["pairings"] = [{
        "with": w.id, "versions": "^" + w.version, "slot": slot,
        "stowSockets": ["socket_grenade_l", "socket_grenade_r"] if slot == "grenade" else [STOW[slot]],
        "handSocket": "socket_hand_r", "supportNode": "support_hand" if "support_hand" in w.nodes else None,
        "clips": [c.name for c, _, _ in built if c.wpn is w], "offset": None,
        **({"magazine": "mag_out: parent node 'magazine' to socket_hand_l keeping its world transform; "
                        "mag_in: return it to the weapon at its own local transform"} if "magazine" in w.nodes else {}),
    } for slot, w in W.items()]
    if only:          # partial run (iteration): merge into the last full report, never save a stage missing clips
        prev_path = C.RENDERS / "08b_weapon_anim_report.json"
        if prev_path.exists():
            prev = json.loads(prev_path.read_text())
            prev["clips"].update(report["clips"])
            prev["aim_solve"].update(report["aim_solve"])
            report = dict(prev, pass_partial=PASS)
        C.write_report("08b_weapon_anim_report", report)
    else:
        C.write_report("08b_weapon_anim_report", report)
        C.save_stage("08b_weapon_anim")
    if os.environ.get("NO_RENDER"):
        return
    for clip, act, slot in built:
        n = clip.N
        fr = sorted({0, n // 4, n // 2, 3 * n // 4, n} | {int(round(t * FPS)) for _, t in clip.markers})
        if clip.mag:
            props.mag_grab(clip, act, slot)
        if clip.name in ("draw_heavy", "grenade_throw"):     # 08d: the whole path, front and back
            keyf = [int(round(k.t * FPS)) for k in clip.keys]
            if os.environ.get("DIAG") == clip.name:
                keyf = sorted(set(keyf) | set(range(27, 55, 3)))
            for view in ("three_quarter_r", "back_three_quarter_r", "back_three_quarter_l"):
                filmstrip(rig, clip, act, slot, props, keyf, view, res=(420, 900), frame_=(0.6, 2.1))
            continue
        filmstrip(rig, clip, act, slot, props, fr[:8], "three_quarter_r", res=(560, 900), frame_=(0.6, 2.0))
        if clip.name.startswith("aim") or clip.name.startswith("ready"):
            filmstrip(rig, clip, act, slot, props, [0], "right", res=(900, 900), frame_=(0.9, 2.0))
            filmstrip(rig, clip, act, slot, props, [0], "front", res=(900, 900), frame_=(0.9, 2.0))


if __name__ == "__main__":
    main()
