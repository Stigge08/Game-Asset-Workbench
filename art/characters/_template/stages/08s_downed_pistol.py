"""Stage 08s: a fallen soldier shoots with the pistol, one hand (asset contract section 6, "Downed after a ragdoll").

    npm run char -- <character> --stage 08s
    NO_RENDER=1 ...   skip the review renders;  LOOK=right,...  the views;  FAST=1  reuse the last solved poses

He lies propped on the left elbow as in downed_wave (08d; in 08h's terms from 08i) and stays on it. The right hand has the pistol.

- aim_downed_light and aim_downed_light_up, _down, _l, _r (loops, in step with each other): the game mixes them for the directions between.
- fire_downed_light: one shot, additive, on top of any of the aims. reload_downed_light: the left elbow stays on the ground.
- draw_downed_light, stow_downed_light: from downed_wave's first pose with empty hands to the aim, and back.

Posed in the world like 08h. Axes as in 08c (Blender: the character faces -Y; his feet are ahead of him).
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
from mathutils import Matrix, Vector, geometry  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as C  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D = importlib.import_module("08d_motion")
H = importlib.import_module("08h_prone")
I = importlib.import_module("08i_getup")
J = importlib.import_module("08j_launchers")
K = importlib.import_module("08k_pistol_prone")

PASS = "08s-3"
CACHE = C.RENDERS / "08s_solved.json"
FPS, SIDES, V = M.FPS, M.SIDES, Vector
# the aims: degrees to his left, degrees up
AIMS = {"": (0, 0), "_up": (0, 40), "_down": (0, -12), "_l": (45, 0), "_r": (-45, 0)}
ARM = ("clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "neck_01", "head", "spine_01", "spine_02", "spine_03")


def look(yaw, up):
    y, p = math.radians(yaw), math.radians(up)
    return V((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))


def gaze(rig):
    """Where the face points."""
    b = rig.pose.bones["head"]
    return ((b.matrix @ b.bone.matrix_local.inverted()).to_3x3() @ V((0, -1, 0))).normalized()


def leg_room(rig, a, b):
    """Metres between the line a-b and the axis of the right thigh and shank (and the left foot)."""
    P, out = rig.pose.bones, 9.0
    for p, q in ((P["thigh_r"].head, P["calf_r"].head), (P["calf_r"].head, P["foot_r"].head), (P["foot_r"].head, P["ball_r"].tail),
                 (P["foot_l"].head, P["ball_l"].tail)):
        for i in range(9):
            x = p.lerp(q, i / 8)
            c, k = geometry.intersect_point_line(x, a, b)
            out = min(out, (x - (c if 0 <= k <= 1 else a if k < 0 else b)).length)
    return out


def solve_aim(rig, body, pistol, base, left, yaw, up, start=None, done=None):
    """The left elbow stays; trunk, neck and arm bring the eye behind the sights along the direction asked for: coordinate descent."""
    lim = {"twist": (-32, 32), "lean": (-22, 22), "flex": (6, 44), "roll": (-8, 8), "neck": (-14, 30), "neck_y": (-14, 14), "neck_z": (-24, 24), "head_x": (-14, 22), "head_y": (-12, 12),
           "head_z": (-34, 34), "clav_r": (-6, 16), "phi_r": (-10, 100), "reach": (0.36, 0.66), "off": (-0.06, 0.06), "cant": (-14, 14), "kn_r": (-12, 30)}
    unit = {"reach": 0.008, "off": 0.006, "phi_r": 2.0}
    d, s = look(yaw, up), pistol.nodes["sight"].translation
    mid = dict(twist=base["twist"] + 0.35 * yaw, lean=base["lean"], flex=base["flex"] + 6, roll=0.0, neck=12.0, neck_y=0.0, neck_z=0.2 * yaw, head_x=6.0, head_y=0.0, head_z=0.3 * yaw,
               clav_r=4.0, phi_r=35.0, reach=0.54, off=0.0, cant=0.0, kn_r=0.0)
    mid = {k: max(lim[k][0], min(lim[k][1], v)) for k, v in mid.items()}
    px, py, pz, pyaw, proll = base["pelvis"]
    elbow = base["_elbow"]
    full = lambda v: dict(base, gnd_l=0.0, pelvis=(px, py, pz, pyaw, proll + v["roll"]), curl_r=2.6, at_l=elbow, **{k: x for k, x in v.items() if k not in ("reach", "off", "cant", "roll")})      # noqa: E731

    def cost(v):
        b = full(v)
        H.pose(rig, b)
        eye = body.eye()
        side = d.cross(H.Z).normalized()
        W = WA.frame(eye, d, H.Z)
        W = W @ H.rot(H.Y, v["cant"])
        W.translation = eye + d * v["reach"] + side * v["off"] - (W.to_3x3() @ s)
        H.pose(rig, b, W, left)
        P = rig.pose.bones
        T = WA.grip_target(rig, W)
        miss = {"r": (P["hand_r"].matrix.translation - T.translation).length, "l": (P["hand_l"].matrix.translation - left.translation).length}
        turned = {"r": WA.qangle(P["hand_r"].matrix, T), "l": WA.qangle(P["hand_l"].matrix, left)}
        slid = (P["lowerarm_l"].head - elbow).length
        g = gaze(rig)
        off = math.degrees(g.angle(d))
        tip = (W @ pistol.nodes["muzzle"]).translation
        room = leg_room(rig, W.translation, tip + d * 1.2)
        over = H.overshoot(rig, ARM)
        e = (4.0 * (miss["r"] + miss["l"]) + 0.006 * max(0.0, turned["r"] - 1.0) + 0.003 * max(0.0, turned["l"] - 4.0) + 5.0 * max(0.0, slid - 0.004) + 0.006 * max(0.0, off - 9.0)
             + 1.5 * abs(v["off"]) * 0.3 + 3.0 * max(0.0, 0.15 - room) + 0.004 * over + 0.0005 * sum(abs(v[k] - mid[k]) for k in lim if k not in unit) + 0.2 * abs(v["reach"] - mid["reach"]))
        return e, dict(miss_mm={k: round(x * 1000, 1) for k, x in miss.items()}, wrists_deg={k: round(x, 1) for k, x in turned.items()}, elbow_l_slide_mm=round(slid * 1000, 1), face_off_deg=round(off, 1),
                       leg_room_mm=round(room * 1000), limits_deg=round(over, 1), eye=[round(x, 2) for x in eye], muzzle=[round(x, 2) for x in tip]), W
    best = (cost(done), done) if done else None
    for st in () if done else ([dict(mid, **start)] if start else [mid, dict(mid, lean=-10.0, neck=20.0), dict(mid, flex=34.0, phi_r=60.0)]):
        v = {k: max(lim[k][0], min(lim[k][1], x)) for k, x in st.items()}
        c = cost(v)
        for step in (6.0, 2.5, 1.0):
            for _ in range(5):
                was = c[0]
                for k, (lo, hi) in lim.items():
                    for dd in (-step, step):
                        t = dict(v, **{k: max(lo, min(hi, v[k] + dd * unit.get(k, 1.0)))})
                        ct = cost(t)
                        if ct[0] < c[0] - 1e-6:
                            c, v = ct, t
                if was - c[0] < 1e-3:
                    break
        if best is None or c[0] < best[0][0]:
            best = (c, v)
    (e, out, W), v = best
    return full(v), W, dict(out, cost=round(e, 4), values={k: round(x, 3) for k, x in v.items()}), v


def rest(rig, names):
    """downed_wave's first pose in 08h's terms, its left hand, its left elbow and its right hand."""
    k = I.define(rig, names).keys[0]
    left = k.left[1]
    H.pose(rig, k.body, left=left, right=k.W)
    return dict(k.body, _elbow=rig.pose.bones["lowerarm_l"].head.copy()), left, k.W


class Clip(H.Clip):
    """08h clip with the left elbow at one place on the ground; the weapon frame stands for the right hand when it is empty too."""
    elbow = None

    def pose(self, rig, f, lift=0.0):
        b, W, L = self.at((f % self.N if self.loop else f) / FPS)
        b = dict(b, at_l=self.elbow)
        if self.mag:                                              # between the keys the left hand swings round the elbow, it does not pull it along
            v, r = L.translation - self.elbow, rig.data.bones["lowerarm_l"].length
            L = L.copy()
            L.translation = self.elbow + v.normalized() * max(r - 0.004, min(r + 0.004, v.length))
        H.pose(rig, b, W, L)
        return b, W, L


def bare(b):
    return {k: v for k, v in b.items() if k not in ("_elbow", "at_l")}


def aim_clip(name, b, W, left, note):
    def fn(t):
        w = 2 * math.pi * t / 3.0
        br = math.sin(w)
        d = (W.to_3x3() @ V((0, -1, 0))).normalized()
        q = H.rot(d.cross(H.Z).normalized(), 0.35 * br) @ H.rot(H.Z, 0.25 * math.sin(2 * w))        # one arm: the muzzle wanders a little
        G = Matrix.Translation(W.translation + V((0.0010 * math.sin(2 * w), 0.0, 0.0030 * br))) @ q @ W.to_3x3().to_4x4()
        return dict(b, flex=b["flex"] - 0.45 * br, head_x=b["head_x"] + 0.25 * br), G, left
    return Clip(name, None, loop=True, N=90, fn=fn, meta={"note": note})


def solve_draw(rig, base, left, W_aim, aim):
    """The hand round the pistol in the holster, and a place in front of the chest on the way to the aim."""
    lim = {"twist": (-24, 24), "lean": (-16, 24), "flex": (8, 44), "clav_r": (-10, 12), "phi": (-20, 130), "roll": (-10, 6)}
    mid = dict(twist=4.0, lean=8.0, flex=28.0, clav_r=0.0, phi=60.0, roll=0.0)
    px, py, pz, yaw, roll = base["pelvis"]
    full = lambda v: dict(base, pelvis=(px, py, pz, yaw, roll + v["roll"]), twist=v["twist"], lean=v["lean"], flex=v["flex"], clav_r=v["clav_r"], phi_r=v["phi"], gnd_l=0.0,      # noqa: E731
                          at_l=base["_elbow"], neck=18.0, neck_z=-8.0, head_x=16.0, head_z=-16.0)

    def left_off(b):
        P = rig.pose.bones
        return (P["lowerarm_l"].head - base["_elbow"]).length * 1000

    def cost(v):
        b = full(v)
        H.pose(rig, b)
        W = WA.stowed(rig, "light")
        H.pose(rig, b, W, left)
        return K.arm_cost(rig, WA.grip_target(rig, W)) + 0.4 * max(0.0, left_off(b) - 4.0) + 0.04 * sum(abs(v[k] - mid[k]) for k in lim)
    c, v = min((K.descend(cost, dict(mid, phi=p), lim, {"phi": 3.0}) for p in (40.0, 90.0)), key=lambda x: x[0])
    grab = full(v)
    H.pose(rig, grab)
    W_h = WA.stowed(rig, "light")
    H.pose(rig, grab, W_h, left)
    got = dict(cost=round(c, 1), miss_mm=round((rig.pose.bones["hand_r"].matrix.translation - WA.grip_target(rig, W_h).translation).length * 1000, 1),
               wrist_deg=round(WA.qangle(rig.pose.bones["hand_r"].matrix, WA.grip_target(rig, W_h)), 1), elbow_l_slide_mm=round(left_off(grab), 1), values={k: round(x, 1) for k, x in v.items()})
    half = dict(WA.mix(bare(grab), bare(aim), 0.55), at_l=base["_elbow"])
    p = W_aim.translation                                                    # drawn back from the aim, in front of the right breast, muzzle nearly on the target
    mid2 = dict(x=p.x - 0.04, y=-p.y - 0.17, z=p.z - 0.10, yaw=0.0, pitch=-12.0, cant=0.0, phi=25.0)
    lim2 = {"x": (mid2["x"] - 0.08, mid2["x"] + 0.06), "y": (mid2["y"] - 0.08, mid2["y"] + 0.08), "z": (mid2["z"] - 0.08, mid2["z"] + 0.06), "yaw": (-25, 25), "pitch": (-30, 5), "cant": (-30, 30), "phi": (-10, 50)}

    def cost2(v):
        W = H.gun(v["x"], v["y"], v["z"], yaw=v["yaw"], pitch=v["pitch"], cant=v["cant"])
        H.pose(rig, dict(half, phi_r=v["phi"]), W, left)
        return K.arm_cost(rig, WA.grip_target(rig, W)) + 30 * (abs(v["x"] - mid2["x"]) + abs(v["y"] - mid2["y"]) + abs(v["z"] - mid2["z"])) + 0.03 * abs(v["pitch"] - mid2["pitch"])
    c2, v2 = K.descend(cost2, mid2, lim2, {"x": 0.006, "y": 0.006, "z": 0.006, "yaw": 3.0, "pitch": 3.0, "cant": 3.0, "phi": 3.0})
    C.log("draw", json.dumps(got), "on the way", round(c2, 1), json.dumps({k: round(x, 2) for k, x in v2.items()}))
    return grab, W_h, dict(half, phi_r=v2["phi"]), H.gun(v2["x"], v2["y"], v2["z"], yaw=v2["yaw"], pitch=v2["pitch"], cant=v2["cant"]), got


def draw_clips(rig, base, left, hand0, aim, W_aim):
    grab, W_h, half, W_mid, got = solve_draw(rig, base, left, W_aim, aim)
    B = rig.data.bones
    W0 = hand0 @ B["hand_r"].matrix_local.inverted() @ B["socket_hand_r"].matrix_local @ WA.ATTACH
    up = (W_h.to_3x3() @ V((0.0, 1.0, 0.0))).normalized()                  # out of the holster: back along the barrel
    W_near, W_lift = Matrix.Translation(up * 0.09 + V((-0.08, 0.0, 0.05))) @ W_h, Matrix.Translation(up * 0.15 + V((-0.035, 0.0, 0.03))) @ W_h
    g, a, L, k = bare(grab), bare(aim), ("g", left), H.Key
    rest_ = dict(bare(base), curl_r=base["curl_r"])
    over = dict(WA.mix(rest_, g, 0.55), curl_r=0.5)
    dip = dict(g, curl_r=2.6, clav_r=g["clav_r"] - 7.0, flex=g["flex"] + 3.5, lean=g["lean"] + 1.0, neck=g["neck"] + 3.0)          # the shoulder goes down onto the grip
    pull = dict(WA.mix(g, a, 0.30), clav_r=g["clav_r"] + 4.0, curl_r=2.6, phi_r=g["phi_r"])
    drop = dict(WA.mix(rest_, g, 0.45), curl_r=0.4, phi_r=12.0)                         # the hand comes down in front of him, clear of the shoulder
    H.pose(rig, drop)
    sh, W_drop = rig.pose.bones["upperarm_r"].head.copy(), W0.lerp(W_near, 0.5)
    hand = WA.grip_target(rig, W_drop).translation - sh
    way = (hand + V((-0.04, -0.16, 0.0))).normalized() * 0.40
    W_drop.translation += way - hand
    d, s = (W_aim.to_3x3() @ V((0, -1, 0))).normalized(), (W_aim.to_3x3() @ V((1, 0, 0))).normalized()
    over_aim = lambda fwd, up_: Matrix.Translation(W_aim.translation + d * fwd) @ H.rot(s, -up_) @ W_aim.to_3x3().to_4x4()      # noqa: E731
    keys = [k(0.00, rest_, W0, L), k(0.29, drop, W_drop, L), k(0.54, dict(WA.mix(over, g, 0.8), curl_r=0.7), W_near, L), k(0.63, dict(g, curl_r=1.2), W_h, L), k(0.68, dip, W_h, L),
            k(0.79, pull, W_lift, L), k(1.04, dict(bare(half), curl_r=2.6), W_mid, L), k(1.28, a, over_aim(0.006, -1.6), L), k(1.39, a, over_aim(-0.002, 0.6), L), k(1.50, a, W_aim, L)]
    back = [k(round(1.50 - q.t, 3), q.body, q.W, q.left) for q in reversed(keys)]
    return [Clip("draw_downed_light", keys, markers=[("attach_hand", 0.66)], meta={"note": "from downed_wave's first pose with empty hands to aim_downed_light's first pose"}),
            Clip("stow_downed_light", back, markers=[("attach_stow", 0.84)], meta={"note": "from aim_downed_light's first pose to downed_wave's first pose with empty hands"})], got


def turned_hand(rig, s, wrist, fingers, palm):
    """Hand with the fingers along `fingers` and the palm towards `palm`."""
    Rr = rig.data.bones[f"hand_{s}"].matrix_local.to_3x3()
    e1, p = V((0, 1, 0)), Rr.inverted() @ A.PALM[s]
    e2 = (p - e1 * p.dot(e1)).normalized()
    w1 = fingers.normalized()
    w2 = (palm - w1 * palm.dot(w1)).normalized()
    m = (Matrix((w1, w2, w1.cross(w2))).transposed() @ Matrix((e1, e2, e1.cross(e2))).transposed().inverted()).to_4x4()
    m.translation = wrist
    return m


class Surface:
    """The clothed body without the arms, each vertex on its main bone, to keep hands and pistol out of it."""

    def __init__(self, rig, skip=()):
        self.rig, self.parts, self.faces, n = rig, {}, [], 0
        bones = rig.data.bones
        arm = {b.name for b in bones if b.name.startswith(("upperarm", "lowerarm", "hand", "socket"))} | {c.name for s in "lr" for c in bones[f"hand_{s}"].children_recursive}
        self.co = []
        for o in M.mesh_objects():
            if ":" in o.name or any(x in o.name for x in skip):
                continue
            g, own = {v.index: v.name for v in o.vertex_groups}, []
            for v in o.data.vertices:
                w = max(((x.weight, g[x.group]) for x in v.groups if g[x.group] in bones), default=(0, None))
                own.append(w[1])
                self.co.append((w[1], o.matrix_world @ v.co))
            for p in o.data.polygons:
                if all(own[i] and own[i] not in arm for i in p.vertices):
                    self.faces.append([i + n for i in p.vertices])
            n += len(o.data.vertices)
        self.tree = None

    def build(self):
        P, B = self.rig.pose.bones, self.rig.data.bones
        m = {b.name: P[b.name].matrix @ B[b.name].matrix_local.inverted() for b in B}
        self.tree = BVHTree.FromPolygons([m[b] @ c if b else c for b, c in self.co], self.faces)

    def depth(self, p, r):
        """Millimetres that a ball of radius r at p is in the surface."""
        at, nn, _, d = self.tree.find_nearest(p)
        return max(0.0, r - (d if (p - at).dot(nn) > 0 else -d)) * 1000


def balls(rig, pistol, W, sides="rl"):
    P, out = rig.pose.bones, []
    for s in sides:
        a, h = P[f"lowerarm_{s}"], P[f"hand_{s}"]
        out += [(h.head.copy(), 0.028), (a.head.lerp(h.head, 0.65), 0.036), (h.head.lerp(P[f"middle_01_{s}"].head, 0.6), 0.020)]
        if s == "r":
            out += [(a.head.lerp(h.head, 0.33), 0.044), (a.head.copy(), 0.050)]
        out += [(P[f"{x}_0{i}_{s}"].head.copy(), 0.010) for x in ("index", "middle", "ring", "pinky") for i in (1, 2, 3) if f"{x}_0{i}_{s}" in P]
    if W is not None:
        out += [((W @ pistol.nodes["muzzle"]).translation, 0.012), ((W @ pistol.nodes["magazine"]).translation, 0.012), (W @ (pistol.nodes["muzzle"].translation * 0.5 + pistol.nodes["sight"].translation * 0.5), 0.015)]
    return out


BODY = {"twist": (-24, 24), "lean": (-18, 24), "flex": (8, 46), "clav_r": (-6, 14), "clav_l": (-6, 14), "phi": (-20, 120)}


def face(rig):
    """Cost of the right elbow or hand up in front of the face: it stays 10 cm under the middle of the head's joint."""
    P = rig.pose.bones
    top = P["head"].head.z - 0.04
    return 250.0 * (max(0.0, P["lowerarm_r"].head.z - top) + max(0.0, P["hand_r"].head.z - top))


def solve_work(rig, body, pistol, base, db, skin):
    """The pistol above the belly, its magazine where the left hand gets it with the elbow on the ground."""
    lim = dict(BODY, x=(-0.30, 0.25), y=(-0.35, 0.30), z=(0.25, 0.75), yaw=(-60, 80), pitch=(-80, 60), cant=(-110, 110))
    lim.update(twist=(0, 34), lean=(-14, 20), flex=(14, 46), clav_l=(-6, 18), phi=(0, 165), x=(0.0, 0.40), y=(-0.35, 0.10), yaw=(-30, 120))
    e, elbow = {"x": 0.006, "y": 0.006, "z": 0.006, "yaw": 3.0, "pitch": 3.0, "cant": 3.0, "phi": 3.0}, base["_elbow"]
    mag = {z: WA.node_target(rig, "l", Matrix.Identity(4), pistol.nodes["magazine"] @ Matrix.Translation(V((0.0, 0.0, z)))) for z in (0.0, -0.10)}
    mid = dict(twist=6.0, lean=4.0, flex=30.0, clav_r=2.0, clav_l=2.0, phi=45.0, x=0.02, y=0.0, z=0.48, yaw=20.0, pitch=-25.0, cant=30.0)
    px, py, pz, yaw, roll = base["pelvis"]
    full = lambda v: dict(bare(base), at_l=elbow, gnd_l=0.0, neck=22.0, neck_z=4.0, head_x=20.0, head_z=6.0, curl_r=2.6, curl_l=1.8, phi_r=v["phi"], **{k: v[k] for k in ("twist", "lean", "flex", "clav_r", "clav_l")})      # noqa: E731
    gun = lambda v: H.gun(v["x"], v["y"], v["z"], yaw=v["yaw"], pitch=v["pitch"], cant=v["cant"])      # noqa: E731

    H.pose(rig, full(mid))
    skin.build()

    def cost(v, say=False):
        W, c, out = gun(v), 0.0, {}
        for z, M_ in mag.items():
            H.pose(rig, full(v), W, W @ M_)
            P = rig.pose.bones
            T = W @ M_
            far, turn, slide = (P["hand_l"].matrix.translation - T.translation).length * 1000, WA.qangle(P["hand_l"].matrix, T), (P["lowerarm_l"].head - elbow).length * 1000
            over = H.overshoot(rig, ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "spine_01", "spine_02", "spine_03", "neck_01", "head"))
            c += 0.4 * far + 0.5 * turn + 0.6 * max(0.0, slide - 4.0) + 1.5 * over + (K.arm_cost(rig, WA.grip_target(rig, W)) if z == 0.0 else 0.0)
            into = [skin.depth(p, x) for p, x in balls(rig, pistol, W, "rl" if z == 0.0 else "l")]
            c += 0.6 * sum(into) + 0.6 * max(into)
            out[z] = dict(into_mm=round(max(into)), far_mm=round(far, 1), turn=round(turn, 1), elbow_mm=round(slide, 1), over=round(over, 1))
            if z == 0.0:
                g = body.eye() + gaze(rig) * 0.4
                chest = P["spine_03"].matrix @ V((0, 0, 0))
                c += 60.0 * max(0.0, 0.20 - (W.translation - chest).length)
                out["arm_r"] = round(K.arm_cost(rig, WA.grip_target(rig, W)), 1)
                c += 15.0 * (g - W.translation).length + 0.35 * max(0.0, v["yaw"] - 45.0) + face(rig)
                out["face"] = round(face(rig), 1)
        c += 0.03 * sum(abs(v[k] - mid[k]) for k in BODY) + 0.01 * sum(abs(v[k] - mid[k]) for k in ("yaw", "pitch", "cant"))
        return (c, out) if say else c
    starts = [dict(mid, twist=t, phi=p, x=x, y=y, z=z, flex=26.0, pitch=q, cant=0.0, yaw=w) for t, p, x, y, z, q, w in
              ((25.0, 150.0, 0.36, -0.20, 0.41, -25.0, 60.0), (24.0, 125.0, 0.34, -0.12, 0.42, -35.0, 45.0), (30.0, 140.0, 0.33, -0.16, 0.44, -45.0, 40.0))]
    tell = lambda x: C.log("  try", round(x[0], 1), json.dumps(cost(x[1], True)[1]), json.dumps({k: round(q, 2) for k, q in x[1].items()})) or x      # noqa: E731
    v = db.get("work") or min((tell(K.descend(cost, dict(s), lim, e)) for s in starts), key=lambda x: x[0])[1]
    db["work"] = v
    c, out = cost(v, True)
    C.log("reload, magazine", round(c, 1), json.dumps(out), json.dumps({k: round(x, 2) for k, x in v.items()}))
    return full(v), gun(v), mag, dict(out={str(k): x for k, x in out.items()}, values={k: round(x, 2) for k, x in v.items()})


def solve_pouch(rig, body, pistol, base, work, W_wait, skin):
    """The left hand at the left front pouch on the belt, where reload_light takes its magazine too; the elbow still on the ground."""
    elbow, p, B = base["_elbow"], body.belt_pouch, rig.data.bones
    lim = dict({k: BODY[k] for k in ("twist", "lean", "flex", "clav_l")}, a=(-200, 120), tilt=(-45, 45), out=(0.0, 0.03), up=(0.0, 0.07))
    keep = {k: work[k] for k in ("twist", "lean", "flex", "clav_l")}
    n = V((p.x, p.y, 0.0)).normalized()                                    # out from the hip (standing)
    side = V((-n.y, n.x, 0.0))
    full = lambda v: dict(work, **{k: v[k] for k in keep})      # noqa: E731

    def target(v):
        H.pose(rig, full(v), W_wait)
        Q = rig.pose.bones["pelvis"].matrix @ B["pelvis"].matrix_local.inverted()
        a, t = math.radians(v["a"]), math.radians(v["tilt"])
        d = (side * math.cos(a) + H.Z * math.sin(a)) * math.cos(t) - n * math.sin(t)
        at, q = Q @ (p + n * (0.012 + v["out"]) + H.Z * v["up"]), Q.to_3x3()
        return turned_hand(rig, "l", at - (q @ d) * 0.095 + (q @ n) * 0.03, q @ d, q @ -n), q @ n

    def cost(v, say=False):
        T, _ = target(v)
        H.pose(rig, full(v), W_wait, T)
        P = rig.pose.bones
        far, turn, slide = (P["hand_l"].matrix.translation - T.translation).length * 1000, WA.qangle(P["hand_l"].matrix, T), (P["lowerarm_l"].head - elbow).length * 1000
        over = H.overshoot(rig, ("clavicle_l", "upperarm_l", "lowerarm_l", "hand_l"))
        c = 0.4 * far + 0.5 * turn + 0.4 * max(0.0, slide - 4.0) + 1.5 * over + 0.6 * sum(abs(v[k] - x) for k, x in keep.items()) + 0.5 * K.arm_cost(rig, WA.grip_target(rig, W_wait))
        into = [skin.depth(p_, x * 0.6) for p_, x in balls(rig, pistol, None, "l")]
        c += 0.2 * sum(into) + 0.03 * abs(v["tilt"]) + 100 * (v["out"] + v["up"])
        return (c, dict(into_mm=round(max(into)), far_mm=round(far, 1), turn=round(turn, 1), elbow_mm=round(slide, 1), over=round(over, 1))) if say else c
    H.pose(rig, work, W_wait)
    skin.build()
    c, v = min((K.descend(cost, dict(keep, a=a, tilt=0.0, out=0.0, up=0.0), lim, {"a": 4.0, "tilt": 2.0, "out": 0.003, "up": 0.003}) for a in (-150.0, -90.0, 0.0, 60.0)), key=lambda x: x[0])
    c, out = cost(v, True)
    T, n_w = target(v)
    C.log("reload, pouch", round(c, 1), json.dumps(out), json.dumps({k: round(x, 2) for k, x in v.items()}))
    up = (rig.pose.bones["pelvis"].matrix @ B["pelvis"].matrix_local.inverted()).to_3x3() @ H.Z
    return full(v), T, Matrix.Translation(up * 0.045 + n_w * 0.06) @ T, out


def reload_clip(rig, body, pistol, base, left, db, aim, W_aim):
    skin = Surface(rig)
    work, W_in, mag, rep = solve_work(rig, body, pistol, base, db, skin)
    def wait_cost(v):                                                      # out of the way, and up where he sees the well
        W = H.moved(W_in, v["x"], v["y"], v["z"], pitch=v["pitch"], yaw=v["yaw"], cant=v["cant"])
        H.pose(rig, dict(work, phi_r=v["phi"]), W, T0)
        into = [skin.depth(p, x) for p, x in balls(rig, pistol, W, "r")]
        return K.arm_cost(rig, WA.grip_target(rig, W)) + 0.4 * sum(into) + 0.6 * max(into) + face(rig) + 60 * (abs(v["x"] + 0.03) + abs(v["y"]) + abs(v["z"] - 0.04)) + 0.03 * abs(v["phi"] - work["phi_r"])
    T0 = W_in @ mag[-0.10]
    H.pose(rig, work, W_in, T0)
    skin.build()
    c, w = K.descend(wait_cost, dict(x=-0.03, y=0.0, z=0.04, pitch=-6.0, yaw=0.0, cant=0.0, phi=work["phi_r"]), dict(x=(-0.10, 0.02), y=(-0.06, 0.08), z=(0.01, 0.10), pitch=(-20, 10), yaw=(-30, 5), cant=(-30, 30), phi=(0, 165)),
                     {"x": 0.006, "y": 0.006, "z": 0.006, "phi": 3.0})
    C.log("reload, waiting", round(c, 1), json.dumps({k_: round(x, 2) for k_, x in w.items()}))
    W_wait = H.moved(W_in, w["x"], w["y"], w["z"], pitch=w["pitch"], yaw=w["yaw"], cant=w["cant"])
    wait = dict(work, phi_r=w["phi"])
    side, T_pouch, pulled, rep2 = solve_pouch(rig, body, pistol, base, wait, W_wait, skin)
    side = dict(side, neck_z=work["neck_z"] + 5.0, head_z=work["head_z"] + 5.0)
    push = T_pouch.copy()
    push.translation -= (pulled.translation - T_pouch.translation).normalized() * 0.018          # down onto it, then up and out
    m = lambda z: ("w", mag[0.0].copy() if z == 0 else mag[0.0].lerp(mag[-0.10], z / -0.10) if z > -0.1 else mag[-0.10])      # noqa: E731
    a, L, k = bare(aim), ("g", left), H.Key
    work, side = bare(work), bare(side)
    W_tug, W_seat = H.moved(W_in, 0.0, 0.0, -0.012, pitch=3.0), H.moved(W_in, 0.0, 0.0, 0.014, pitch=-3.0)
    half = dict(WA.mix(a, work, 0.5), phi_r=70.0, curl_l=1.2)                        # past the chest with the elbow down
    W_half = W_aim.lerp(W_in, 0.5)
    W_half.translation += V((-0.02, -0.03, -0.03))
    L_half = left.lerp(W_in @ mag[0.0], 0.5)
    keys = [k(0.00, a, W_aim, L), k(0.15, half, W_half, ("g", L_half)), k(0.30, work, W_in, m(0)), k(0.40, work, W_in, m(0)), k(0.50, work, W_tug, m(-0.035)), k(0.65, work, W_in, m(-0.10)),
            k(0.92, dict(side, curl_l=0.9), W_wait, ("g", T_pouch)), k(1.02, dict(side, curl_l=2.3), W_wait, ("g", push)), k(1.10, dict(side, curl_l=2.3), W_wait, ("g", T_pouch)), k(1.22, dict(side, curl_l=2.1), W_wait, ("g", pulled)), k(1.50, work, W_in, m(-0.10)),
            k(1.65, work, W_in, m(0)), k(1.72, work, W_seat, m(0)), k(1.80, work, W_in, m(0)), k(2.00, half, W_half, ("g", L_half)), k(2.22, a, W_aim, L), k(2.36, a, W_aim, L)]
    return Clip("reload_downed_light", keys, markers=[("mag_out", 0.40), ("mag_in", 1.65)], mag=(0.40, 1.65),
                meta={"note": "from aim_downed_light's first pose and back; the left elbow stays on the ground; magazine times of reload_light"}), dict(work=rep, pouch=rep2)


def fire_clip(aim, W, left):
    """One shot, one-handed, laid on top of any of the aims (additive): only the right arm, its shoulder and the head move."""
    a, L, d = bare(aim), ("g", left), W.to_3x3() @ V((0, 1, 0))

    def kick(t, back, up, pitch, roll, clav, nod):
        s = W.to_3x3() @ V((1, 0, 0))
        G = Matrix.Translation(W.translation + d * back + H.Z * up) @ H.rot(s, -pitch) @ H.rot(d, roll) @ W.to_3x3().to_4x4()
        return H.Key(t, dict(a, clav_r=a["clav_r"] + clav, head_x=a["head_x"] - nod), G, L)
    keys = [H.Key(0.0, a, W, L), kick(0.067, 0.030, 0.030, 20.0, 3.0, 4.0, 0.8), kick(0.133, 0.024, 0.020, 11.0, 2.0, 3.5, 2.2), kick(0.233, 0.004, -0.004, -2.5, 0.0, 0.5, 0.5), H.Key(0.40, a, W, L), H.Key(0.50, a, W, L)]
    c = Clip("fire_downed_light", keys, markers=[("fire", 0.0)], meta={"additive": True, "referenceFrame": 0, "note": "one shot on top of aim_downed_light or any mix of its directions"})
    c.additive = True
    return c


def blends(rig, names, first, elbow):
    """Half-way and corner mixes of the five aims as a game makes them, joint by joint: where the pistol then points, how far the elbow and the feet move."""
    B = rig.data.bones
    par = {x: next((p.name for p in B[x].parent_recursive if p.name in names), None) for x in names}
    order = sorted(names, key=lambda x: len(B[x].parent_recursive))
    loc = {t: {x: (fr[par[x]].inverted() @ fr[x] if par[x] else fr[x]) for x in names} for t, fr in first.items()}
    out = {}
    for w in ({"_up": 0.5}, {"_down": 0.5}, {"_l": 0.5}, {"_r": 0.5}, {"_up": 0.5, "_l": 0.5}, {"_up": 0.5, "_r": 0.5}, {"_down": 0.5, "_l": 0.5}, {"_down": 0.5, "_r": 0.5}, {"_up": 0.75, "_r": 0.25}):
        ws = dict(w, **{"": 1.0 - sum(w.values())})
        new = {}
        for x in order:
            q0 = loc[""][x].to_quaternion()
            q, p = None, V()
            for t, k in ws.items():
                qi = loc[t][x].to_quaternion()
                qi = qi if qi.dot(q0) >= 0 else -qi
                q = qi * k if q is None else q + qi * k
                p += loc[t][x].translation * k
            m = Matrix.Translation(p) @ q.normalized().to_matrix().to_4x4()
            new[x] = new[par[x]] @ m if par[x] else m
        d = ((new["socket_hand_r"] if "socket_hand_r" in new else new["hand_r"] @ B["hand_r"].matrix_local.inverted() @ B["socket_hand_r"].matrix_local) @ WA.ATTACH).to_3x3() @ V((0, -1, 0))
        out["+".join(f"{t}{k}" for t, k in w.items())] = {"left_deg": round(math.degrees(math.atan2(d.x, -d.y)), 1), "up_deg": round(math.degrees(math.asin(d.normalized().z)), 1),
                                                          "asked": [round(sum(AIMS[t][i] * k for t, k in w.items()), 1) for i in (0, 1)],
                                                          "elbow_l_mm": round((new["lowerarm_l"].translation - elbow).length * 1000, 1), "hand_l_mm": round((new["hand_l"].translation - first[""]["hand_l"].translation).length * 1000, 1)}
    return out


class Props(K.Props):
    def set(self, clip, f):
        self.place(clip, f)
        bpy.context.view_layer.update()

    def reset(self, clip):
        self.place(None, 0)


def main():
    C.load_stage("08r_rappel")
    rig = bpy.data.objects["rig"]
    A.stop(rig)
    R.reset_pose(rig)                                     # 08r is saved in a pose
    bpy.context.view_layer.update()
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    names, objs = A.deform_names(rig), M.mesh_objects()
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)
    body, pistol = WA.Body(rig), WA.Weapon(WA.LOADOUT["light"])
    pistol.slot = "light"
    db = json.loads(CACHE.read_text()) if os.environ.get("FAST") and CACHE.exists() else {}
    solved, report = {}, {"stage": "08s_downed_pistol", "pass": PASS, "fps": FPS, "clips": {}, "solve": {}}
    with C.rig_only():
        base, left, hand0 = rest(rig, names)
        start = None
        for tail, (yaw, up) in AIMS.items():
            b, W, rep, v = solve_aim(rig, body, pistol, base, left, yaw, up, done=db.get(tail),
                                     start=start and {k: x for k, x in start.items() if k in ("flex", "neck", "head_x", "phi_r", "clav_r", "lean")})
            start, db[tail] = start or v, v
            solved[tail], report["solve"][tail or "ahead"] = (b, W), rep
            C.log("aim" + tail, json.dumps({k: x for k, x in rep.items() if k != "values"}))
        CACHE.write_text(json.dumps(db))
        words = {"": "straight ahead over the feet", "_up": "40 degrees up", "_down": "12 degrees down", "_l": "45 degrees to his left", "_r": "45 degrees to his right"}
        clips = [aim_clip("aim_downed_light" + t, bare(b), W, left, "on the left elbow, pistol in the right hand, " + words[t]) for t, (b, W) in solved.items()]
        moves, report["solve"]["draw"] = draw_clips(rig, base, left, hand0, *solved[""])
        clips += moves
        rl, report["solve"]["reload"] = reload_clip(rig, body, pistol, base, left, db, *solved[""])
        CACHE.write_text(json.dumps(db))
        clips += [rl, fire_clip(*solved[""], left)]
    A.play(rig, bpy.data.actions["downed_wave"], bpy.data.actions["downed_wave"].slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    wave0 = A.capture(rig, names)
    A.stop(rig)
    props, acts, first = Props(rig), {}, {}
    for clip in clips:
        clip.elbow, clip.wpn = base["_elbow"], pistol
        into, skin, frames, miss, step = [], None, [], {"l": [0.0, 0], "r": [0.0, 0], "elbow_l": [0.0, 0]}, [0.0, 0]
        with C.rig_only():
            for f in range(clip.N + 1):
                _, W, L = clip.pose(rig, f)
                P = rig.pose.bones
                for s, d in (("r", P["hand_r"].matrix.translation - WA.grip_target(rig, W).translation), ("l", P["hand_l"].matrix.translation - L.translation), ("elbow_l", P["lowerarm_l"].head - clip.elbow)):
                    miss[s] = max(miss[s], [round(d.length * 1000, 1), f])
                if clip.mag and f % 2 == 0:
                    skin = skin or Surface(rig)
                    skin.build()
                    into.append([round(max(skin.depth(p, x) for p, x in balls(rig, pistol, W, s))) for s in ("r", "l")] + [f])
                frames.append(A.capture(rig, names))
        if clip.name.startswith("aim"):
            first[clip.name[len("aim_downed_light"):]] = frames[0]
        elif clip.name.startswith("draw"):
            clip.join_in, clip.join_out = wave0, first[""]
        elif clip.name.startswith("stow"):
            clip.join_in, clip.join_out = first[""], wave0
        else:
            clip.join_in = clip.join_out = first[""]
        H.blend_joins(rig, clip, frames, names)
        for f in range(1, len(frames)):
            step = max(step, [round((frames[f]["hand_r"].translation - frames[f - 1]["hand_r"].translation).length * 1000), f])
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        out.update(hand_target_miss_mm=miss, hand_r_step_mm=step, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=dict(clip.meta, pairedWith=pistol.id))
        report["clips"][clip.name] = out
        if clip.mag:
            C.log("in the body or gear, mm (right hand and pistol, left hand, frame)", json.dumps(into))
            A.play(rig, act, slot)
            bpy.context.scene.frame_set(int(round(clip.mag[0] * FPS)))
            bpy.context.view_layer.update()
            props.grab(clip)
            A.stop(rig)
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("meta", "markers", "additive", "loop")}))
    report["mixes"] = blends(rig, names, first, base["_elbow"])
    for k, v in report["mixes"].items():
        C.log("mix", k, json.dumps(v))
    C.write_report("08s_downed_pistol_report", report)
    props.place(None, 0)
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        o.hide_render = True
    C.save_stage("08s_downed_pistol")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    J.PASS = PASS
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for view in os.environ.get("LOOK", "right,front,left,three_quarter_high").split(","):
        fr = (-0.12, 1.22) if view != "three_quarter_high" else (-0.4, 1.2)
        for name, (clip, act, slot) in acts.items():
            if only and name not in only:
                continue
            if name.startswith(("draw", "stow")):
                J.strip(rig, act, slot, props, clip, [0, 4, 8, 11, 13, 17, 20, 22, 25, 28, 31, 35, 39, 45], view, (520, 380), fr, -0.1)
            elif name.startswith("reload"):
                J.strip(rig, act, slot, props, clip, [0, 5, 9, 12, 15, 20, 24, 28, 32, 36, 40, 45, 48, 52, 60, 70], view, (520, 380), fr, -0.1)
            elif name.startswith("fire"):
                J.strip(rig, act, slot, props, clip, [0, 2, 4, 7, 10, 15], view, (520, 380), fr, -0.1)
            elif name.startswith("aim"):
                J.strip(rig, act, slot, props, clip, [0], view, (520, 380), fr, -0.1)
    if "reload_downed_light" in acts and (not only or "reload_downed_light" in only):       # the hands close by
        clip, act, slot = acts["reload_downed_light"]
        for view in ("left", "three_quarter_high"):
            J.strip(rig, act, slot, props, clip, [9, 12, 15, 19, 24, 28, 32, 36, 40, 45, 49, 52], view, (640, 480), (0.06, 0.62), 0.05, tail="_close")


if __name__ == "__main__":
    main()
