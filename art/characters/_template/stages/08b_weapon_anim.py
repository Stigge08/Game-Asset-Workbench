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
import itertools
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
import heft as H  # noqa: E402
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")

PASS = "08b-7"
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


HELD_POLES = {}  # elbow poles of held poses, shared by every clip that starts or ends in one (no elbow pop at the join)
LIMITS = {}     # bone -> ((lo, hi) x3), and "_orders"; set in main from the 06 rig report


def arm_overshoot(rig, s):
    out = 0.0
    for b in (f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"):
        if b in LIMITS:
            for k, v in enumerate(R.local_angles(rig, b, LIMITS["_orders"][b], LIMITS[b])):
                lo, hi = LIMITS[b][k]
                out = max(out, lo - v, v - hi)
    return out


def arm_flare(rig, s):
    """Degrees between the upper arm and straight down along the trunk."""
    b = rig.pose.bones[f"upperarm_{s}"]
    ch = rig.pose.bones["spine_03"]
    down = ch.matrix.to_3x3() @ ch.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 0.0, -1.0))
    return math.degrees((b.tail - b.head).angle(down))


def auto_pole(rig, s, M, cands, prev=None, low=0.0):
    """low: cost per degree the upper arm stands more than 25 deg from the trunk (elbow tucked in)."""
    best = None
    if low:
        cands = cands + [Vector(((1 if s == "l" else -1) * px, py, pz)) for px in (0.15, 0.3, 0.45, 0.6) for py in (-0.1, 0.1, 0.3, 0.5) for pz in (0.2, 0.4, 0.6, 0.8)]
    for p in cands:
        place_poles(rig, {s: p})
        e = reach_report(rig, {s: M})[s]
        score = e["reach_err_mm"] + 2.0 * e["frame_err_deg"] + 3.0 * arm_overshoot(rig, s)
        if low:
            score += low * max(0.0, arm_flare(rig, s) - 25.0)
        if prev is not None:
            score += 20.0 * (p - prev).length
        if best is None or score < best[0]:
            best = (score, p, e, arm_flare(rig, s))
    rig[f"ik_arm_{s}"] = 0.0
    if low:
        C.log("low elbow", s, "pole", [round(c, 2) for c in best[1]], "flare", round(best[3]), best[2])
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
AIM_LIGHT = dict(SQUARE, pelvis=(0.0, -0.022, -0.030, -4.0, 0.0), hinge=7.0, neck=2.0, head_x=-3.0, flex=14.0, clav_r=4.0, clav_l=4.0, curl_l=2.4)   # aggressive, shoulders forward
# Launcher (heavy) aim: the tube lies on top of the right shoulder. AIM_HEAVY_Y: the grip, m behind (+) the origin.
AIM_HEAVY = {"pelvis": (0.0, -0.015, -0.035, -34.0, 0.0), "hinge": 13.0, "twist": -6.0, "flex": 3.0, "lean": -2.0, "neck": 10.0, "neck_y": -9.0,
             "head_x": 0.0, "head_y": -1.0, "head_z": -2.5, "clav_r": 8.0, "clav_l": -2.0}
AIM_HEAVY_Y = -0.512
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
            S = body.follow("clavicle_r", body.pocket).lerp(body.follow("spine_03", body.pocket_in), 0.15)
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
    def __init__(self, name, wpn, keys, loop=False, markers=(), mag=None, carry=None, follow=True):
        self.name, self.wpn, self.keys, self.loop = name, wpn, keys, loop
        self.slot = wpn.slot
        self.follow = follow               # while the right hand holds the grip the weapon, and the left hand on it, follow that hand (as in the game)
        self.markers = list(markers)       # (name, time s)
        self.N = int(round(keys[-1].t * FPS))
        self.mag = mag                     # (mag_out s, mag_in s) for reload renders
        self.carry = carry or {}           # {side: socket_hand_<side> frame in weapon root space} while that hand carries it

    def grip_weapon(self, rig):
        """The weapon where the game puts it while it is in the right hand: grip-aligned to socket_hand_r."""
        return socket_world(rig, "socket_hand_r") @ ATTACH

    def driver(self, a, b):
        """Which hand carries the weapon between keys a and b: 'r' (tube carry or follow), 'l' (carry) or None."""
        if is_carry(a.r) and is_carry(b.r) or self.follow and a.r == "grip" and b.r == "grip":
            return "r"
        if is_carry(a.l) and is_carry(b.l):
            return "l"
        return None

    def driven(self, rig, side, a):
        """Where the weapon is while hand side drives it from key a on."""
        return self.carry_weapon(rig, side) if is_carry(getattr(a, side)) else self.grip_weapon(rig)

    def carry_weapon(self, rig, side):
        """While a hand carries the weapon by the tube (between attach_hand_<side> and the next attach
        marker) the weapon follows the hand as the game parents it: root = socket_hand_<side> @ carry^-1."""
        return socket_world(rig, f"socket_hand_{side}") @ self.carry[side].inverted()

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
                held = (side, id(k.body), id(k.W), str(spec)) if spec in ("grip", "support") and k.W is not None else None
                if held in HELD_POLES:
                    k.poles[side] = HELD_POLES[held]
                    k.poles[f"_auto_{side}"] = True
                if not k.poles.get(f"_auto_{side}"):     # a stow shares its draw's keys and keeps their poles
                    cands = pole_grid(sx) + ([k.poles[side]] if side in k.poles else [])
                    k.poles[side] = auto_pole(rig, side, M, cands, None if k.poles.get(f"_low_{side}") else prev.get(side), k.poles.get(f"_low_{side}", 0.0))
                    k.poles[f"_auto_{side}"] = True
                prev[side] = k.poles[side]
                if held and self.loop:
                    HELD_POLES[held] = k.poles[side]
                if os.environ.get("DIAG") == self.name:
                    C.log("pole", self.name, k.t, side, [round(c, 2) for c in k.poles[side]])
                if side == drv:
                    place_poles(rig, {side: k.poles[side]})
                    reach_report(rig, {side: M})
                    k.Wc = to_chest(rig, self.driven(rig, side, k))
                    rig[f"ik_arm_{side}"] = 0.0
                    bpy.context.view_layer.update()
        self.solve_heft()

    def solve_heft(self):
        """Offsets of the weapon's mass in chest space, one run of keys with a weapon at a time, and
        the push it gives the body (heft). Zero where the weapon leaves or enters a socket."""
        ks, ts = self.keys, [k.t for k in self.keys]
        self.h_body = H.body_tracks(lambda x: MC.params(ts, [k.body for k in ks], x, MC.segment(ts, x), loop=self.loop), ts[-1], self.loop)
        self.h_runs = []
        sp = H.WEAPON[self.slot]
        i = 0
        while i < len(ks):
            j = i
            while j + 1 < len(ks) and ks[i].Wc is not None and ks[j + 1].Wc is not None:
                j += 1
            if j > i and not self.loop:
                t0, t1 = ts[i], ts[j]
                n = max(2, int(round((t1 - t0) / H.STEP)) + 1)
                pos, rot, prev = [], [], None
                for q in range(n):
                    t = min(t1, t0 + q * H.STEP)
                    k = min(MC.segment(ts, t), j - 1)
                    M = MC.frame(ts, [kk.Wc for kk in ks], t, max(k, i))
                    pos.append(tuple(M.translation))
                    Q = M.to_quaternion()
                    if prev is not None:                    # rotation as a running turn vector
                        d = Q @ prev.inverted()
                        if d.w < 0:
                            d = -d
                        ax, an = d.to_axis_angle()
                        rot.append(tuple(a + math.degrees(an) * b for a, b in zip(rot[-1], ax)))
                    else:
                        rot.append((0.0, 0.0, 0.0))
                    prev = Q
                self.h_runs.append((t0, t1, H.spring(pos, sp["w"], sp["z"]), H.spring(rot, sp["w"], sp["z"])))
            i = j + 1

    def heft_at(self, t):
        """(gate of the body's inertia, weapon offset m, weapon turn deg) at t."""
        T = self.keys[-1].t
        gate = H.ends(t, T, self.loop)
        for n, m in self.markers:
            if n.startswith(("attach", "mag_", "grenade_release")):      # a hand meets a socket or a magazine
                gate *= H.ease(0.03, 0.14, abs(t - m))
        sp = H.WEAPON[self.slot]
        for t0, t1, pos, rot in self.h_runs:
            if t0 <= t <= t1:
                k = H.ease(t0, t0 + 0.14, t) * H.ease(t1, t1 - 0.16, t)
                return gate, [H.soft(c, sp["pos"]) * k for c in H.at(pos, t - t0)], [H.soft(c, sp["rot"]) * k for c in H.at(rot, t - t0)]
        return gate, None, None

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
        ts = [k.t for k in ks]
        bd = MC.params(ts, [k.body for k in ks], t, i, loop=self.loop)       # flows through the keys
        gate, off, turn = self.heft_at(t)
        bd = H.body_with(self.h_body, bd, t, gate)
        if off is not None and (a.r == b.r == "grip" or is_carry(a.r) and is_carry(b.r)) and "hang" in (a.l, b.l):
            off = [min(off[0], 0.0), off[1] * 0.5, off[2] * 0.6]     # swung past the hip in one hand: it runs on away from the body
            turn = [c * 0.4 for c in turn]
        if off is not None:                                  # the body gives way to the weapon it swings or catches
            m = H.WEAPON[self.slot]["push"]
            px, py, pz, yaw, roll = bd["pelvis"]
            bd["pelvis"] = (px + m * off[0], py + m * off[1], pz + 0.7 * m * min(0.0, off[2]), yaw + m * turn[2] * 0.5, roll)
            bd["flex"] -= 110.0 * m * off[2]
            bd["lean"] += 60.0 * m * off[0]
        pose_body(rig, bd, w)
        hang = hang_targets(rig, bd, w)
        Wc = None
        if a.Wc is not None and b.Wc is not None:
            Wc = MC.frame(ts, [k.Wc for k in ks], t, i)
            if off is not None:
                v = Vector(turn)
                Wc = Matrix.Translation(Wc.translation + Vector(off)) @ (Quaternion(v.normalized(), math.radians(v.length)) if v.length > 1e-6
                                                                         else Quaternion()).to_matrix().to_4x4() @ Wc.to_3x3().to_4x4()
            elif self.loop:                                  # the muzzle sags on the out-breath and is brought back
                sag, droop = H.HOLD[self.slot]
                low = 0.5 * (1.0 - math.cos(w))
                Wc = Matrix.Translation(Wc.translation + Vector((0.5 * sag * math.sin(2 * w), 0.0, -sag * low))) \
                    @ Matrix.Rotation(math.radians(droop * low), 4, "X") @ Wc.to_3x3().to_4x4()
        P = rig.pose.bones
        drv = self.driver(a, b)
        for side, sx in (SIDES if drv == "l" else tuple(reversed(SIDES))):
            same = getattr(a, side) == getattr(b, side) and Wc is not None and getattr(a, side) != "hang" \
                and not (isinstance(getattr(a, side), tuple) and getattr(a, side)[0] == "frame")
            if same:
                M = self.hand_end(rig, a, side, Wc, hang)
            else:
                ends = [None] * len(ks)                    # the keys round this segment, in the body's frame now
                for j in range(max(0, i - 1), min(len(ks), i + 3)):
                    kj = ks[j]
                    if kj.Wc is not None or getattr(kj, side) == "hang" or getattr(kj, side)[0] == "frame":
                        ends[j] = self.hand_end(rig, kj, side, kj.Wc, hang)
                M = MC.frame(ts, ends, t, i)
            pa, pb = a.poles.get(side, DEFAULT_POLES[side]), b.poles.get(side, DEFAULT_POLES[side])
            R.move_to(rig, f"ctrl_elbow_pole_{side}", pos=pa.lerp(pb, e))
            rig[f"ik_arm_{side}"] = 1.0
            P[f"ctrl_hand_ik_{side}"].matrix = M
            if side == drv:
                bpy.context.view_layer.update()            # the weapon goes where the hand got to
                Wc = to_chest(rig, self.driven(rig, side, a))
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


def tube_hold(side, axis_z, along, roll, thumb, skew=0.0):
    """socket_hand_<side> in weapon root space for a hand wrapped round a tube: palm on the tube,
    the hand on the side roll degrees round from the top, the index finger toward the muzzle
    (thumb 1) or the tail (-1), turned skew degrees on the tube. A socket frame is palm (X, the
    left hand's points away from its palm), index finger (Y), fingers (Z)."""
    axis = Vector((0, -1, 0))
    out = Quaternion(axis, math.radians(roll)) @ Z
    up = Quaternion(out, math.radians(skew)) @ (axis * thumb)
    fwd = (-out if side == "r" else out).cross(up)
    M = Matrix((up.cross(fwd), up, fwd)).transposed().to_4x4()
    M.translation = Vector((0, -along, axis_z)) + out * 0.024      # tube radius less the 2 cm from palm to socket
    return M


def heavy_draw(rig, body, launcher, aim_h, W_aim_h, poles_h):
    """Launcher draw and stow, slung-tube style (user, 2026-12-23: rethink the grab). It hangs muzzle
    down over the right hip.

    0-0.36 s the right hand drops back behind the hip and closes on the tube just above the muzzle;
    attach_hand_r: the hand carries it, keeping its world transform. 0.36-0.88 s it is pulled off the
    back and swung forward under the right arm, close to the body, the knees and trunk giving under
    it. At 1.00 s the left hand takes the front of the tube (attach_hand_l); the right hand slides back
    to the handle (attach_hand, 1.20 s) and both heave it onto the shoulder.
    While a hand carries it, the weapon follows that hand's actual frame, as the game parents it.
    stow_heavy is the same path reversed."""
    AXZ = launcher.nodes["muzzle"].translation.z                # tube axis over the grip
    # Holds found by a reach search over the stowed, under-arm and in-front positions.
    rel_r = tube_hold("r", AXZ, 0.27, 320.0, -1, -30.0)         # from above, thumb toward the body
    rel_l = tube_hold("l", AXZ, 0.18, 180.0, 1)                 # underhand
    tube_r, front_l = ("carry", rel_r), ("carry", rel_l)
    b_reach = dict(RELAX, pelvis=(0.012, 0.0, -0.050, 10.0, 0.0), hinge=14.0, twist=12.0, flex=14.0, lean=8.0, head_x=-10.0, head_z=-14.0, clav_r=-6.0, curl_r=0.5, breath=0.3)
    b_pull = dict(RELAX, foot_l=(0.03, -0.06, 10.0), foot_r=(-0.02, 0.05, 18.0), pelvis=(0.020, 0.0, -0.055, -16.0, 0.0), hinge=12.0,
                  twist=-6.0, flex=11.0, lean=6.0, head_x=-6.0, head_z=-2.0, clav_r=-3.0, curl_r=2.2, breath=0.3)
    b_under = dict(b_pull, foot_l=READY["foot_l"], foot_r=READY["foot_r"], pelvis=(0.005, 0.0, -0.085, -18.0, 0.0), hinge=13.0,
                   twist=4.0, flex=13.0, lean=1.0, head_x=-8.0, head_z=4.0, curl_l=1.0)
    b_both = dict(b_under, pelvis=(0.0, 0.004, -0.095, -19.0, 0.0), curl_l=2.2)
    b_tip = dict(mix(b_both, aim_h, 0.65), pelvis=(0.0, 0.0, -0.025, -20.0, 0.0), flex=4.0, hinge=5.0, clav_r=6.0, curl_r=2.6, curl_l=2.2)
    px, py, pz, yaw, roll = aim_h["pelvis"]
    b_load = dict(aim_h, pelvis=(px - 0.008, py + 0.006, pz - 0.048, yaw, roll - 1.5), flex=aim_h["flex"] + 5.0, clav_r=aim_h["clav_r"] - 2.0)
    W1 = lambda r, b: stowed(r, "heavy")                       # noqa: E731
    # Under the right arm: the grip place, bore yaw and roll nearest to the arm's turn at the grab (searched below).
    under_at = lambda gx, gz, yw, ro: (lambda r, b: tube_frame(body, (gx, 0.02, gz), (yw, -0.98, -0.12), (ro, 0.0, 1.0)))     # noqa: E731
    W_take = lambda r, b: tube_frame(body, (-0.25, -0.22, 1.08), (0.50, -0.86, 0.08), (0.0, 0.0, 1.0))       # noqa: E731
    W_grip = lambda r, b: tube_frame(body, (-0.22, -0.26, 1.12), (0.55, -0.82, 0.14), (-0.05, 0.0, 1.0))     # noqa: E731
    off = lambda r, M, *v: Matrix.Translation(chest(r).to_3x3() @ Vector(v)) @ M                              # noqa: E731
    coarse = [Vector((-px, py, pz)) for px in (0.2, 0.6, 1.0) for py in (-0.3, 0.3, 0.8) for pz in (0.7, 1.1, 1.5)]

    def hold_err(Wt, p):
        M = hand_from_socket(rig, "r", Wt @ rel_r)
        place_poles(rig, {"r": p})
        e = reach_report(rig, {"r": M})["r"]
        return e["reach_err_mm"] + 2.0 * e["frame_err_deg"] + 3.0 * arm_overshoot(rig, "r")

    ARM = ("clavicle_r", "upperarm_r", "lowerarm_r", "hand_r")
    P = rig.pose.bones

    def arm_at(bd, W, p):
        """Joint turns of the right arm holding W with elbow pole p, and the error of that hold."""
        pose_body(rig, bd, 0.0)
        e = hold_err(W(rig, body), p)
        q = [(P[n].parent.matrix @ P[n].parent.bone.matrix_local.inverted() @ P[n].bone.matrix_local).inverted() @ P[n].matrix for n in ARM]
        rig["ik_arm_r"] = 0.0
        return [m.to_quaternion() for m in q], e

    def swing(bd, qa, qb, u, out):
        """Weapon (chest space) and elbow pole with the arm's joints a share u of the way from qa to qb,
        the upper arm lifted out degrees to the side: the tube goes where a real arm would swing it."""
        pose_body(rig, bd, 0.0)
        for n, a_, b_ in zip(ARM, qa, qb):
            P[n].rotation_quaternion = a_.slerp(b_ if a_.dot(b_) >= 0 else -b_, u)
        bpy.context.view_layer.update()
        if out:
            R.rotate(rig, "upperarm_r", Y, out)
            bpy.context.view_layer.update()
        sh, el, wr = P["upperarm_r"].head.copy(), P["lowerarm_r"].head.copy(), P["hand_r"].head.copy()
        W = socket_world(rig, "socket_hand_r") @ rel_r.inverted()
        mid = sh + (wr - sh) * ((el - sh).dot(wr - sh) / max(1e-6, (wr - sh).length_squared))
        pole = el + (el - mid).normalized() * 0.45
        Wc = to_chest(rig, W)
        for n in ARM[1:]:
            P[n].rotation_quaternion = (1, 0, 0, 0)
        return Wc, pole
    # Lifting onto the shoulder: the rear end rises outside the right upper arm.
    W_tip = lambda r, b: off(r, lerp_m(W_grip(r, b), W_aim_h(r, b), 0.6), -0.09, 0.0, 0.05)                   # noqa: E731
    OUT = (10.0, 20.0, 20.0, 8.0)     # deg the upper arm swings out on the way
    turn = lambda qa, qb: sum(2.0 * math.degrees(math.acos(min(1.0, abs(x.dot(y))))) for x, y in zip(qa, qb))      # noqa: E731
    grabs = sorted(((*arm_at(b_reach, W1, p), p) for p in coarse), key=lambda r: r[1])[:9]
    unders = [(*arm_at(b_under, under_at(*k), p), p, k) for k in itertools.product((-0.42, -0.36), (0.92, 1.02), (0.0, 0.25), (-0.8, -0.4, 0.0, 0.4, 0.8)) for p in coarse[::2]]
    unders = [n for n in unders if n[1] < 25.0] or sorted(unders, key=lambda r: r[1])[:9]
    wt = lambda qa, qb: sum(w_ * turn([x], [y]) for w_, x, y in zip((1.0, 1.0, 0.7, 0.5), qa, qb))      # noqa: E731
    (qa, ea, pa), (qb, eb, pb, k_u) = min(((g, n) for g in grabs for n in unders), key=lambda gn: 4 * gn[0][1] + 4 * gn[1][1] + wt(gn[0][0], gn[1][0]))
    W_under = under_at(*k_u)
    C.log("swing", "under at", k_u, "grab err", round(ea, 1), "under err", round(eb, 1), "joint turn deg", [round(turn([x], [y])) for x, y in zip(qa, qb)])
    swings = []
    # The free hand rises to meet the tube while the right one still hauls.
    rise_l = lambda x, y, z: ("frame", lambda r, b: hand_at(r, "l", body.follow("spine_03", Vector((x, y, z))), Vector((-0.4, -0.85, 0.05))))   # noqa: E731
    lift_l = {0.46: rise_l(0.27, -0.06, 0.88), 0.56: rise_l(0.25, -0.15, 0.93), 0.66: rise_l(0.22, -0.24, 0.98), 0.77: rise_l(0.12, -0.30, 1.00)}
    for t, u, lift in ((0.46, 0.18, OUT[0]), (0.56, 0.42, OUT[1]), (0.66, 0.66, OUT[2]), (0.77, 0.87, OUT[3])):
        bd = mix(b_reach, b_pull, min(1.0, u / 0.6)) if u < 0.6 else mix(b_pull, b_under, (u - 0.6) / 0.4)
        Wc, pole = swing(bd, qa, qb, u, lift)
        swings.append(Key(t, bd, lambda r, b, Wc=Wc: chest(r) @ Wc, tube_r, lift_l.get(t, "hang"), {"r": pole, "_auto_r": True}))
    pre_r = ("frame", lambda r, b: hand_from_socket(r, "r", Matrix.Translation(Vector((-0.07, 0.03, -0.05))) @ stowed(r, "heavy") @ rel_r))
    pre_l = ("frame", lambda r, b: hand_from_socket(r, "l", Matrix.Translation(Vector((0.08, -0.05, -0.05))) @ W_take(r, b) @ rel_l))
    keys = [Key(0.00, RELAX),
            Key(0.20, mix(RELAX, b_reach, 0.7), None, pre_r, "hang"),
            Key(0.36, dict(b_reach, curl_r=2.1), W1, tube_r, "hang", {"r": pa, "_auto_r": True}),
            *swings,
            Key(0.88, b_under, W_under, tube_r, pre_l, {"r": pb, "_auto_r": True}),
            Key(1.00, b_both, W_take, tube_r, front_l),
            Key(1.20, dict(b_both, curl_r=2.6), W_grip, "grip", front_l),
            Key(1.42, b_tip, W_tip, "grip", front_l),
            Key(1.64, b_load, lambda r, b: off(r, W_aim_h(r, b), 0.0, 0.0, 0.024), "grip", "support", poles_h),
            Key(1.86, aim_h, W_aim_h, "grip", "support", poles_h),
            Key(2.05, aim_h, W_aim_h, "grip", "support", poles_h)]
    T, hold = 2.05, {"r": rel_r, "l": rel_l}
    return [Clip("draw_heavy", launcher, keys, markers=[("attach_hand_r", 0.36), ("attach_hand_l", 1.00), ("attach_hand", 1.20)],
                 carry=hold, follow=True),
            Clip("stow_heavy", launcher, reverse(keys, T), markers=[("attach_hand_l", round(T - 1.20, 3)), ("attach_hand_r", round(T - 1.00, 3)),
                                                                     ("attach_stow", round(T - 0.36, 3))], carry=hold, follow=True)]


T_TAKE = 10 / 30        # s: the grenade goes over from the vest to the hand


def grenade_clip(grenade):
    # --- grenade throw (overhand, in place) ------------------------------------------
    # 08d review: pin pulled with both hands at the sternum, the twist loaded into the hips and
    # trunk, the cocked hand well behind and above the shoulder (elbow at shoulder height).
    grasp_g = ("frame", lambda r, b: grip_target(r, stowed(r, "grenade")))
    wind = dict(RELAX, foot_l=(0.03, -0.16, 12.0), foot_r=(-0.02, 0.12, 20.0), pelvis=(0.0, 0.03, -0.045, -36.0, 4.0),
                twist=-41.0, flex=-5.0, lean=7.0, head_z=62.0, curl_r=2.9, curl_l=0.4)
    throw = dict(wind, pelvis=(0.0, -0.04, -0.05, 15.0, -3.0), twist=26.0, flex=17.0, lean=-5.0, head_z=-13.0)
    follow = dict(throw, pelvis=(0.0, -0.06, -0.075, 20.0, -4.0), twist=35.0, flex=34.0, head_z=-30.0)
    pin = dict(RELAX, foot_l=(0.02, -0.08, 10.0), foot_r=(-0.02, 0.06, 16.0), flex=9.0, neck=6.0, head_x=12.0,
               curl_r=2.9, curl_l=1.6, breath=0.3)
    look = dict(RELAX, curl_r=0.3, lean=-6.0, clav_r=9.0, twist=-9.0, flex=8.0, neck=9.0, head_x=12.0, head_z=-26.0)
    tug = dict(look, lean=-13.0, twist=-19.0, clav_r=3.0, flex=11.0, curl_r=2.6)                          # he gives with it before it comes loose
    clear = dict(mix(look, pin, 0.35), twist=5.0, lean=-1.0, curl_r=1.3, curl_l=0.8)           # and the pull turns the chest back
    near_g = ("frame", lambda r, b: Matrix.Translation(Vector((-0.13, -0.10, -0.05))) @ grip_target(r, stowed(r, "grenade")))
    meet_l = ("frame", lambda r, b: hand_at(r, "l", Vector((0.17, -0.33, 1.20)), Vector((-0.8, -0.6, 0.15))))
    mid_l = ("frame", lambda r, b: hand_at(r, "l", Vector((0.27, -0.24, 0.98)), Vector((-0.4, -0.75, -0.5))))
    near_l = ("frame", lambda r, b: hand_at(r, "l", Vector((0.14, -0.34, 1.22)), Vector((-0.85, -0.55, 0.12))))
    # Cocked and release: palm forward, so pinky->index (grip up) points to the body's left.
    # Placed from the right shoulder joint at each key's pose: cocked behind and above it (elbow
    # at shoulder height), released forward and up of it with the arm nearly straight.
    sh = lambda r: r.matrix_world @ r.pose.bones["upperarm_r"].head                       # noqa: E731
    W_wind = lambda r, b: frame(sh(r) + Vector((-0.20, 0.31, 0.14)), Vector((0, 0.3, 0.95)), X)   # noqa: E731
    W_rel = lambda r, b: frame(sh(r) + Vector((-0.30, -0.29, 0.41)), Vector((0, -0.9, 0.4)), Vector((0.7, 0, 0.7)))  # noqa: E731
    # Pulled out forward and to his right with the palm turned forward and the fingers loose: the grenade is smaller than the
    # glove, so a closed fist hides it. Here it is seen from the front before it goes to the left hand.
    W_clear = lambda r, b: frame(sh(r) + Vector((-0.08, -0.26, -0.20)), Vector((-0.45, -0.85, 0.2)), Vector((-0.2, -0.2, 0.95)))   # noqa: E731
    W_shown = lambda r, b: frame(sh(r) + Vector((-0.03, -0.29, -0.18)), Vector((-0.35, -0.90, 0.2)), Vector((-0.1, -0.2, 0.95)))   # noqa: E731
    W_pin = lambda r, b: frame(sh(r) + Vector((0.17, -0.30, -0.16)), Vector((0.2, -1, 0)), X)    # noqa: E731
    ring = lambda r, b, dx: hand_at(r, "l", (W_pin(r, b) @ Vector((0.0, 0.0, 0.0))) + Vector((0.05 + dx, -0.02, 0.06)),  # noqa: E731
                                    Vector((-1.0, -0.3, -0.2)))
    point_l = ("frame", lambda r, b: hand_at(r, "l", Vector((0.08, -0.66, 1.36)), Vector((-0.1, -1, 0.10))))
    tuck_l = ("frame", lambda r, b: hand_at(r, "l", Vector((0.18, -0.20, 1.15)), Vector((-0.4, -0.6, 0.3))))
    # Set elbows (not searched): a change in how he takes it leaves the throw as it is.
    e = lambda x, y, z: {"r": Vector((x, y, z)), "_auto_r": True}                            # noqa: E731
    l = lambda p, x, y, z: dict(p, l=Vector((x, y, z)), _auto_l=True)                         # noqa: E731
    e_take, e_out, e_pin, e_wind, e_follow = e(-0.45, 0.5, 0.6), e(-0.7, 0.3, 0.8), e(-0.9, 0.4, 1.0), e(-0.6, 0.8, 0.6), e(-0.9, 0.8, 0.6)
    keys = [Key(0.00, RELAX),
            # 08p: he looks down at it, comes with an open hand from the front and outside, closes the hand, and
            # pulls the grenade off and out before it goes up to the other hand.
            Key(0.13, mix(RELAX, look, 0.6), None, near_g, "hang", e_take),
            Key(0.20, dict(look, curl_r=0.8), None, grasp_g, "hang", e_take),
            Key(0.26, dict(look, curl_r=2.4), None, grasp_g, "hang", e_take),
            Key(T_TAKE, tug, lambda r, b: stowed(r, "grenade"), "grip", mid_l, l(e_take, 0.5, 0.1, 1.0)),
            Key(0.52, clear, W_clear, "grip", meet_l, l(e_out, 0.4, -0.3, 1.0)),
            Key(0.58, mix(clear, pin, 0.3), W_shown, "grip", near_l, l(e_out, 0.4, -0.3, 1.1)),
            # Brought up in front of the sternum; the left hand takes the ring and pulls it out to the left.
            Key(0.70, pin, W_pin, "grip", ("frame", lambda r, b: ring(r, b, 0.0)), l(e_pin, 0.3, -0.4, 1.4)),
            Key(0.76, pin, W_pin, "grip", ("frame", lambda r, b: ring(r, b, 0.10)), l(e_pin, 0.3, -0.4, 1.4)),
            # Out to the side at shoulder height on the way up (keeps the arm off the chest).
            Key(0.88, mix(pin, wind, 0.6), lambda r, b: frame(sh(r) + Vector((-0.30, 0.04, 0.04)), Vector((0, -0.3, 0.95)), X),
                "grip", "hang", e_pin),
            Key(1.02, wind, W_wind, "grip", point_l, l(e_wind, 0.3, -0.4, 1.4)),
            Key(1.22, throw, W_rel, "grip", tuck_l, l(e_wind, 0.3, 0.0, 1.0)),
            # Follow-through: the empty hand sweeps down across to the left hip.
            Key(1.52, follow, None, ("frame", lambda r, b: grip_target(r, frame(sh(r) + Vector((0.36, -0.33, -0.52)),
                                                                                  Vector((0.3, -0.8, -0.4)), X))), tuck_l, l(e_follow, 0.3, 0.0, 1.0)),
            Key(2.10, RELAX)]
    return Clip("grenade_throw", grenade, keys, markers=[("grenade_spawn", T_TAKE), ("grenade_pin", 0.76), ("grenade_release", 1.22)])


def define_clips(rig, body, W):
    rifle, pistol, launcher, grenade = W["medium"], W["light"], W["heavy"], W["grenade"]
    clips = []

    # --- medium (carbine) ------------------------------------------------------------
    aim_m, res_m, miss_m = solve_aim(rig, body, rifle, "medium", dict(SQUARE, foot_l=(0.03, -0.10, 10.0), foot_r=(-0.02, 0.08, 20.0),
                                                              pelvis=(0.0, -0.015, -0.035, -20.0, 0.0), flex=10.0),
                             {"neck": (-5, 16), "neck_y": (-9, 5), "head_x": (-10, 14), "head_y": (-9, 8),
                              "head_z": (-10, 25), "lean": (-6, 6), "clav_r": (-4, 24), "twist": (-30, 25),
                              "flex": (0, 12), "hinge": (0, 10)}, butt_ranges=((-0.02, 0.045), (-0.02, 0.075)), face_max=17.0)
    # Low ready scans: face near vertical, gaze a little below level (08d review: was bowed 35-40 deg).
    # and carried nearly upright: the cheek comes off the stock between shots.
    ready_m = level_head(rig, dict(aim_m, neck_y=0.35 * aim_m["neck_y"], head_y=0.35 * aim_m["head_y"]), 2.0)
    W_aim_m = lambda r, b: aim_frame(b, rifle, "medium", butt=res_m)[0]           # noqa: E731
    W_low_m = lambda r, b: aim_frame(b, rifle, "medium", pitch=35, butt=res_m)[0]  # noqa: E731
    poles_m = {"r": Vector((-0.45, 0.15, 0.60)), "_low_r": 0.35, "l": Vector((0.35, -0.05, 0.80))}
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
    side_m = lambda r, b: frame(body.follow("spine_03", Vector((-0.43, 0.12, 1.06))), Vector((-0.08, -0.38, -0.92)),  # noqa: E731
                                Vector((0.95, 0.0, 0.05)))
    front_m = lambda r, b: frame(body.follow("spine_03", Vector((-0.19, -0.345, 1.17))), Vector((0.20, -0.9, -0.36)),  # noqa: E731
                                 Vector((0.4, -0.5, 0.75)))
    # halfway the muzzle and magazine pass outside the thigh and the rear pouch
    swing_m = lambda r, b: frame(body.follow("spine_03", Vector((-0.44, -0.13, 1.13))), Vector((-0.08, -0.80, -0.60)),  # noqa: E731
                                 Vector((0.75, -0.25, 0.45)))
    meet_l = ("frame", lambda r, b: hand_at(r, "l", body.follow("spine_03", Vector((0.14, -0.36, 1.12))), Vector((-0.45, -0.85, 0.05)),
                                            Vector((-0.6, 0.3, 0.75))))
    wide_r = {"r": Vector((-1.1, 0.15, 1.35)), "_auto_r": True}
    keys = [Key(0.00, RELAX),
            Key(0.30, reach, None, pre_m, "hang", back_pole),
            Key(0.45, reach, None, grasp_m, "hang", back_pole),
            Key(0.55, dict(reach, pelvis=(0.0, 0.004, -0.034, -18.0, 0.0), flex=10.0), lambda r, b: stowed(r, "medium"), "grip", "hang", back_pole),
            # the free hand rises with the swing, open, and takes the handguard before low ready
            Key(0.95, dict(mix(reach, ready_m, 0.5), curl_l=0.6), side_m, "grip", meet_l, {"r": Vector((-0.8, 0.3, 0.9))}),
            Key(1.03, dict(mix(reach, ready_m, 0.68), curl_l=0.6), swing_m, "grip", meet_l, {"r": Vector((-0.9, 0.35, 1.0)), "_auto_r": True}),
            Key(1.13, dict(mix(reach, ready_m, 0.85), curl_l=1.6), front_m, "grip", "support", dict(wide_r)),   # the elbow stands out so the stock passes inside the arm
            Key(1.30, ready_m, W_low_m, "grip", "support", poles_m),
            Key(1.50, ready_m, W_low_m, "grip", "support", poles_m)]
    clips.append(Clip("draw_medium", rifle, keys, markers=[("attach_hand", 0.55)]))
    clips.append(Clip("stow_medium", rifle, reverse(keys, 1.50), markers=[("attach_stow", 0.95)]))
    # Reload: weapon brought in and canted, the left hand strips the magazine, swaps it at the
    # chest pouch and seats it again (the game swaps the actual magazine; markers only).
    # The carbine moves with the work: it dips as the magazine is pulled, cants further while the
    # left hand is at the pouch, and is pushed up as the new magazine is seated.
    def W_reload(dz=0.0, cant=-15.0, pitch=20.0):
        return lambda r, b: Matrix.Translation(Vector((0.0, 0.0, dz))) @ aim_frame(b, rifle, "medium", pitch=pitch, butt=res_m)[0] \
            @ Matrix.Rotation(math.radians(cant), 4, "Y")
    W_in_m, W_tug_m, W_pouch_m, W_seat_m = W_reload(), W_reload(-0.050, -22.0, 32.0), W_reload(-0.010, -25.0, 14.0), W_reload(0.045, -7.0, 11.0)
    mag_down = Matrix.Translation(Vector((0.05, 0.03, -0.22)))      # well clear of the well (reads at game distance)
    reload_m = dict(level_head(rig, ready_m, 17.0), neck_y=ready_m["neck_y"] * 0.4)     # a glance down at the well, the face still in view
    reload_p = dict(reload_m, twist=reload_m["twist"] - 1.0, lean=reload_m["lean"] + 3.0, flex=reload_m["flex"] + 5.0,
                    head_z=reload_m["head_z"] + 6.0, clav_l=reload_m["clav_l"] - 2.0)    # left shoulder works back to the pouch
    mag_start = Matrix.Translation(Vector((0.012, 0.008, -0.055)))
    pouch = ("frame", lambda r, b: hand_from_socket(r, "l", frame(body.follow("spine_03", body.mag_pouch + Vector((0.0, -0.035, -0.030))),
                                                                     Vector((0, -1, 0))) @ ATTACH.inverted()))
    keys = [Key(0.00, ready_m, W_low_m, "grip", "support", poles_m),
            Key(0.35, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(0.50, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(0.60, dict(reload_m, flex=reload_m["flex"] + 4.5, clav_l=reload_m["clav_l"] - 2.0), W_tug_m, "grip", ("node", "magazine", mag_start), poles_m),
            Key(0.80, reload_m, W_in_m, "grip", ("node", "magazine", mag_down), poles_m),
            Key(1.20, reload_p, W_pouch_m, "grip", pouch, poles_m),
            Key(1.45, reload_p, W_pouch_m, "grip", pouch, poles_m),
            Key(1.85, reload_m, W_in_m, "grip", ("node", "magazine", mag_down), poles_m),
            Key(2.05, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(2.13, dict(reload_m, flex=reload_m["flex"] - 3.5, clav_l=reload_m["clav_l"] + 3.0), W_seat_m, "grip", ("node", "magazine"), poles_m),
            Key(2.22, reload_m, W_in_m, "grip", ("node", "magazine"), poles_m),
            Key(2.55, ready_m, W_low_m, "grip", "support", poles_m),
            Key(2.70, ready_m, W_low_m, "grip", "support", poles_m)]
    clips.append(Clip("reload_medium", rifle, keys, markers=[("mag_out", 0.50), ("mag_in", 2.05)], mag=(0.50, 2.05)))

    # --- light (pistol) --------------------------------------------------------------
    aim_l = AIM_LIGHT
    W_aim_l = lambda r, b: aim_frame(b, pistol, "light", relief=0.385)[0]  # noqa: E731   arms' reach
    poles_l = POLES_LIGHT
    clips.append(Clip("aim_light", pistol, [Key(0, aim_l, W_aim_l, "grip", "support", poles_l),
                                            Key(3.0, aim_l, W_aim_l, "grip", "support", poles_l)], loop=True))
    grasp_l = ("frame", lambda r, b: grip_target(r, stowed(r, "light")))
    lift_l = lambda r, b: Matrix.Translation(Vector((0, 0, 0.16))) @ stowed(r, "light")   # noqa: E731
    chest_l = lambda r, b: frame(body.follow("spine_03", Vector((-0.12, -0.34, 1.22))), Vector((0, -1, -0.15)))  # noqa: E731
    reach_l = dict(RELAX, curl_r=0.8, flex=6.0, lean=-3.0)
    meet_p = ("frame", lambda r, b: hand_at(r, "l", body.follow("spine_03", Vector((0.10, -0.36, 1.18))), Vector((-0.40, -0.9, 0.10)),
                                            Vector((-0.2, 0.0, 1.0))))
    keys = [Key(0.00, RELAX),
            Key(0.35, reach_l, None, grasp_l, "hang"),
            Key(0.45, reach_l, lambda r, b: stowed(r, "light"), "grip", "hang"),
            Key(0.62, mix(reach_l, aim_l, 0.3), lift_l, "grip", "hang"),
            Key(0.85, dict(mix(reach_l, aim_l, 0.7), curl_l=0.8), chest_l, "grip", meet_p, poles_l),
            Key(1.15, aim_l, W_aim_l, "grip", "support", poles_l),
            Key(1.30, aim_l, W_aim_l, "grip", "support", poles_l)]
    clips.append(Clip("draw_light", pistol, keys, markers=[("attach_hand", 0.45)]))
    clips.append(Clip("stow_light", pistol, reverse(keys, 1.30), markers=[("attach_stow", 0.85)]))
    # Pulled in to the workspace in front of the chin, muzzle up and the well turned to the left hand.
    def W_reload_l(dz=0.0, up=0.50, cant=-0.30):
        return lambda r, b: frame(body.follow("spine_03", Vector((-0.04, -0.37, 1.55 + dz))), Vector((0.10, -1, up)), Vector((cant, 0.0, 1.0)))
    W_in_l, W_tug_l, W_pouch_l, W_seat_l = W_reload_l(), W_reload_l(-0.018, 0.57), W_reload_l(-0.020, 0.40, -0.40), W_reload_l(0.024, 0.44)
    rl = dict(aim_l, flex=12.0, neck=6.0, head_x=7.0, clav_r=2.0, clav_l=2.0)
    rl_p = dict(rl, twist=aim_l["twist"] - 3.0, lean=4.0, flex=15.0, head_z=7.0, clav_l=-2.0)
    mag_st_l = Matrix.Translation(Vector((0, 0, -0.035)))
    mag_dn_l = Matrix.Translation(Vector((0, 0, -0.10)))
    bpouch = ("frame", lambda r, b: hand_from_socket(r, "l", frame(body.belt_pouch + Vector((0, -0.03, 0.03)), Vector((0, -1, 0)))
                                                     @ ATTACH.inverted()))
    keys = [Key(0.00, aim_l, W_aim_l, "grip", "support", poles_l),
            Key(0.30, rl, W_in_l, "grip", ("node", "magazine"), poles_l),
            Key(0.40, rl, W_in_l, "grip", ("node", "magazine"), poles_l),
            Key(0.50, rl, W_tug_l, "grip", ("node", "magazine", mag_st_l), poles_l),
            Key(0.65, rl, W_in_l, "grip", ("node", "magazine", mag_dn_l), poles_l),
            Key(1.00, rl_p, W_pouch_l, "grip", bpouch, {"r": poles_l["r"], "l": Vector((0.6, 0.4, 0.8))}),
            Key(1.20, rl_p, W_pouch_l, "grip", bpouch, {"r": poles_l["r"], "l": Vector((0.6, 0.4, 0.8))}),
            Key(1.50, rl, W_in_l, "grip", ("node", "magazine", mag_dn_l), poles_l),
            Key(1.65, rl, W_in_l, "grip", ("node", "magazine"), poles_l),
            Key(1.72, rl, W_seat_l, "grip", ("node", "magazine"), poles_l),
            Key(1.80, rl, W_in_l, "grip", ("node", "magazine"), poles_l),
            Key(1.95, aim_l, W_aim_l, "grip", "support", poles_l),
            Key(2.10, aim_l, W_aim_l, "grip", "support", poles_l)]
    clips.append(Clip("reload_light", pistol, keys, markers=[("mag_out", 0.40), ("mag_in", 1.65)], mag=(0.40, 1.65)))

    # --- heavy (launcher) ------------------------------------------------------------
    # The eye on the sight line gives the tube its place. The stance and the elbows are from a search over body, neck, shoulder
    # and arms that keeps the tube out of the shoulder with the wrist inside its limits: a wrist that cannot follow turns the
    # tube about the hand and sinks its tail into the shoulder.
    aim_h = dict(READY, **AIM_HEAVY)
    pose_body(rig, aim_h, 0.0)
    W_h = Matrix.Identity(4)
    W_h.translation = body.eye() - launcher.nodes["sight"].translation
    W_h.translation.y = AIM_HEAVY_Y
    held_h = to_chest(rig, W_h)
    W_aim_h = lambda r, b: chest(r) @ held_h                                   # noqa: E731  it stays on the shoulder when the body gives
    poles_h = {"r": Vector((-0.70, 0.375, 0.90)), "_auto_r": True, "l": Vector((0.30, -0.10, 0.20)), "_auto_l": True}
    clips.append(Clip("aim_heavy", launcher, [Key(0, aim_h, W_aim_h, "grip", "support", poles_h),
                                              Key(3.0, aim_h, W_aim_h, "grip", "support", poles_h)], loop=True))
    clips += heavy_draw(rig, body, launcher, aim_h, W_aim_h, poles_h)

    clips.append(grenade_clip(grenade))
    pitches = {}
    for nm, bb in (("aim_medium", aim_m), ("ready_medium", ready_m), ("reload_medium", reload_m), ("aim_heavy", aim_h)):
        pose_body(rig, bb, 0.0)
        pitches[f"{nm}_head_pitch_deg"] = round(head_pitch(rig), 1)
    return clips, {**pitches, "aim_medium_butt_slide_m": [round(c, 3) for c in res_m],
                   "aim_medium_eye_off_sight_line_mm": round(miss_m * 1000, 1)}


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
        in_hand, by = False, None          # by: the hand that carries it by the tube, else grip-aligned in the right hand
        if clip:
            if "attach_hand" in mk:
                in_hand = t >= mk["attach_hand"] - 1e-6
            elif "attach_stow" in mk:
                in_hand = t < mk["attach_stow"] - 1e-6
            elif "grenade_spawn" in mk:
                in_hand = mk["grenade_spawn"] - 1e-6 <= t < mk["grenade_release"] - 1e-6
            else:
                in_hand = True
            # contract §3: attach_hand_r and attach_hand_l keep the item in that hand's hold until the next attach marker
            got = [(mt, n) for n, mt in clip.markers if n.startswith("attach_") and mt <= t + 1e-6]
            if any(n in mk for n in ("attach_hand_r", "attach_hand_l")):
                last = max(got)[1] if got else None
                in_hand = last not in (None, "attach_stow") if "attach_hand" in mk else last != "attach_stow"
                by = {"attach_hand_r": "r", "attach_hand_l": "l"}.get(last)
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
                root.matrix_world = clip.carry_weapon(rig, by) if by else socket_world(rig, "socket_hand_r") @ ATTACH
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
    with C.rig_only():
        clips, solve = define_clips(rig, body, W)
    clips = [c for c in clips if not only or c.name in only]
    names = A.deform_names(rig)
    report = {"stage": "08b_weapon_anim", "pass": PASS, "fps": FPS, "aim_solve": solve, "clips": {},
              "weapons": {s: f"{w.id}@{w.version}" for s, w in W.items()}}
    built = []
    for clip in clips:
        targets = []
        frames, Ws = [], []
        with C.rig_only():
            clip.prepare(rig, body)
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
            for view in ("three_quarter_r", "back_three_quarter_l", "left"):
                filmstrip(rig, clip, act, slot, props, keyf, view, res=(620, 900), frame_=(-0.05, 2.25))
            continue
        filmstrip(rig, clip, act, slot, props, fr[:8], "three_quarter_r", res=(620, 900), frame_=(-0.05, 2.1))
        if clip.name.startswith("aim") or clip.name.startswith("ready"):
            filmstrip(rig, clip, act, slot, props, [0], "right", res=(900, 900), frame_=(0.9, 2.0))
            filmstrip(rig, clip, act, slot, props, [0], "front", res=(900, 900), frame_=(0.9, 2.0))


if __name__ == "__main__":
    main()
