"""Stage 08j: shooting, reloading and lying down with the two launchers (asset contract sections 3 and 6).

    npm run char -- <character> --stage 08j
    NO_RENDER=1 ...   skip the review renders;  ONLY=fire_heavy ...   build only these (does not save)
    FAST=1 ...        while iterating: the aim solutions of the last run (renders/08j_solved.pkl)

Loads 08i_getup and adds, for the rocket launcher (heavy clips): fire_heavy, reload_heavy, prone_idle_heavy,
aim_prone_heavy, prone_crawl_heavy, crouch_to_prone_heavy, prone_to_crouch_heavy, fire_prone_heavy and
reload_prone_heavy; and for the pump-action grenade launcher, held with the medium clips: fire_pump,
reload_shell_start, reload_shell_load (one round, repeats), reload_shell_end and the same four lying down.

The standing clips use 08b's keys, the lying ones 08h's. The weapon's own moving parts are data, not bones:
`nodeTracks` in a clip gives their places over time (contract section 6), and the pictures here use the same data.
"""
import importlib
import json
import math
import os
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import common as C  # noqa: E402
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D = importlib.import_module("08d_motion")
H = importlib.import_module("08h_prone")

PASS = "08j-1"
FPS, SIDES, X, Y, Z = M.FPS, M.SIDES, H.X, H.Y, H.Z
ROCKET, PUMP = "launcher_generic", "grenadier_generic"
PUMP_TRAVEL, BREECH = 0.062, 105.0
T3 = Matrix.Translation


def along(o):
    """Weapon space moved o metres up the bore."""
    return T3(Vector((0.0, -o, 0.0)))


def ramp(track, t):
    """Value of [[time, value], ...] at t: eased between the times, held outside them."""
    if t <= track[0][0]:
        return track[0][1]
    for (t0, a), (t1, b) in zip(track, track[1:]):
        if t <= t1:
            return a + (b - a) * WA.smooth((t - t0) / (t1 - t0)) if t1 > t0 else b
    return track[-1][1]


def remember(fn):
    """fn with its answers kept in renders/08j_solved.pkl; FAST=1 takes them from there. Answers are told apart by their order."""
    path, n = C.RENDERS / "08j_solved.pkl", [0]
    pack = lambda v: ("M", [tuple(r) for r in v]) if isinstance(v, Matrix) else ("T", [pack(x) for x in v]) if isinstance(v, tuple) else ("V", v)      # noqa: E731
    unpack = lambda p: Matrix(p[1]) if p[0] == "M" else tuple(unpack(x) for x in p[1]) if p[0] == "T" else p[1]      # noqa: E731

    def call(*a, **kw):
        k = f"{fn.__module__}.{fn.__name__}.{next((x.id for x in a if isinstance(x, WA.Weapon)), n[0])}"
        db = pickle.loads(path.read_bytes()) if path.exists() else {}
        if os.environ.get("FAST") and k in db:
            return unpack(db[k])
        out = fn(*a, **kw)
        db = pickle.loads(path.read_bytes()) if path.exists() else {}
        path.write_bytes(pickle.dumps(dict(db, **{k: pack(out)})))
        return out
    return call


# ------------------------------------------------------------------ what the clips share
class Moving:
    """What a clip says about the weapon's parts. tracks: {node: {"along": [[s, m]], "turnDeg": [[s, deg]], "visible": [[s, 0 or 1]]}};
    item: (node, hand side, hand frame in weapon space with the item at its own place, time taken, time let go)."""
    tracks, item, by_left = {}, None, None

    def dress(self, tracks=None, item=None, by_left=None):
        self.tracks, self.item, self.by_left = tracks or {}, item, by_left     # by_left: (from, to, hand frame) while the left hand carries the weapon
        return self


class Stand(Moving, WA.Clip):
    """08b clip with a hand spec ("hold", frame): the hand socket on a frame in weapon space, without carrying the weapon."""

    def hand_end(self, rig, k, side, Wc, hang):
        spec = getattr(k, side)
        if isinstance(spec, tuple) and spec[0] == "hold":
            return WA.hand_from_socket(rig, side, WA.chest(rig) @ Wc @ spec[1])
        return super().hand_end(rig, k, side, Wc, hang)


class Lie(Moving, H.Clip):
    """08h clip whose right hand may leave the grip: Key.right is None (on the grip), ("w", socket frame in weapon space) or
    ("g", hand in the world)."""

    def pose(self, rig, f, lift=0.0):
        t = f / FPS
        if self.loop:
            t = (f % self.N) / FPS
        b, W, L = self.at(t)
        ks = self.keys
        right = None
        if ks and any(getattr(k, "right", None) for k in ks):
            ts = [k.t for k in ks]
            i = MC.segment(ts, min(t, ts[-1]))
            grip = WA.ATTACH.inverted()
            fr = [(k.right or ("w", grip)) for k in ks]
            a, c = fr[i], fr[min(i + 1, len(ks) - 1)]
            hand = lambda W_, S: WA.hand_from_socket(rig, "r", W_ @ S)            # noqa: E731
            if a[0] == c[0] == "w":
                right = hand(W, MC.frame(ts, [s if n == "w" else None for n, s in fr], min(t, ts[-1]), i))
            else:
                right = MC.frame(ts, [hand(k.W, s) if n == "w" else s for k, (n, s) in zip(ks, fr)], min(t, ts[-1]), i)
        self.right_target = right
        if right is None:
            H.pose(rig, b, W, L)
        else:
            H.pose(rig, b, None, L, right)
        return b, W, L


def key(t, body, W, left, right=None):
    k = H.Key(t, body, W, left)
    k.right = right
    return k


def round_tube(z, a, b, r=0.15):
    """Hand frame half way from a to b (weapon space), kept r off the axis of the tube at height z: the hand goes round it, not through."""
    m = WA.lerp_m(a, b, 0.5)
    u, v = (Vector((x.translation.x, x.translation.z - z)) for x in (a, b))
    d = (u.normalized() + 1.3 * v.normalized()).normalized() * r
    m.translation = Vector((d.x, m.translation.y, z + d.y))
    return m


def flat_push(z, f, tilt=0.0, turn=0.0):
    """Right palm pushing forward along the bore at height z, its face at f; tilt: fingers bent back, turn: about the bore, degrees."""
    m = Matrix((Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)))).transposed().to_4x4()
    return T3(Vector((0.0, -f, z))) @ Matrix.Rotation(math.radians(turn), 4, "Y") @ Matrix.Rotation(math.radians(tilt), 4, "X") @ m


def hinge(wpn, deg):
    """Weapon space turned with the breech."""
    p = wpn.nodes["breech"].translation
    return T3(p) @ Matrix.Rotation(math.radians(deg), 4, "X") @ T3(-p)


# ------------------------------------------------------------------ rocket launcher, on the feet
def rocket_tracks(o):
    """o: times of the reload. The rocket's nose enters, the palm follows its tail and pushes it home."""
    return {"breech": {"turnDeg": [[o["open"], 0.0], [o["open"] + 0.26, BREECH], [o["shut"] - 0.24, BREECH], [o["shut"], 0.0]]},
            "rocket": {"visible": [[0.0, 0], [o["take"], 1]], "along": [[o["in"], -0.56], [o["palm"], -0.56], [o["push"], -0.39], [o["push"] + 0.14, 0.0]]}}


def rocket_stand(rig, body, wpn, base):
    aim = base["aim_heavy"].keys[0]
    aim_h, W_aim, poles = aim.body, aim.W, aim.poles
    AZ = wpn.nodes["muzzle"].translation.z
    back = lambda dy, dz, pitch: (lambda r, b: H.moved(W_aim(r, b), 0.0, dy, dz, pitch=pitch))       # noqa: E731  dy + = back
    px, py, pz, yaw, roll = aim_h["pelvis"]
    kick = dict(aim_h, flex=aim_h["flex"] - 5.0, pelvis=(px, py + 0.010, pz - 0.006, yaw - 1.5, roll), clav_r=aim_h["clav_r"] - 3.0, head_x=aim_h["head_x"] - 2.0)
    give = dict(aim_h, flex=aim_h["flex"] + 2.5, pelvis=(px, py - 0.006, pz - 0.012, yaw + 0.5, roll))
    g = lambda t, b, W: WA.Key(t, b, W, "grip", "support", poles)                # noqa: E731
    fire = Stand("fire_heavy", wpn, [g(0.0, aim_h, W_aim), g(0.07, kick, back(0.040, 0.012, -5.0)), g(0.24, give, back(-0.014, -0.014, 2.4)), g(0.50, aim_h, back(0.002, 0.002, -0.4)),
                                     g(0.75, aim_h, W_aim), g(0.90, aim_h, W_aim)], markers=[("fire", 0.0)])
    fire.dress({"rocket": {"visible": [[0.0, 0]]}})

    # Reload: off the shoulder into the left hand, across the body with the breech to the right; the right hand opens
    # the nozzle, brings a rocket from behind the hip and pushes it home. Held high enough to clear the raised knee of the crouch.
    hold_l = WA.tube_hold("l", AZ, 0.10, 135.0, 1, -30.0)                       # searched: the wrist reaches it, and the tube clears both thighs in the crouch
    front = ("carry", hold_l)
    both = dict(WA.RELAX, foot_l=WA.READY["foot_l"], foot_r=WA.READY["foot_r"], pelvis=(0.0, 0.004, -0.070, -19.0, 0.0), hinge=11.0, twist=4.0, flex=12.0, lean=1.0,
                head_x=-2.0, neck=4.0, head_z=2.0, clav_r=-3.0, curl_r=2.6, curl_l=2.2, breath=0.3)
    work = dict(both, twist=-2.0, head_z=-20.0, head_x=6.0, neck=8.0, flex=13.0)
    fetch = dict(work, twist=-16.0, lean=6.0, pelvis=(0.012, 0.004, -0.080, -26.0, 0.0), head_z=-26.0, clav_r=-5.0, curl_r=1.0)
    shove = dict(work, twist=3.0, pelvis=(-0.004, 0.0, -0.070, -16.0, 0.0), curl_r=0.5)
    tip = dict(WA.mix(both, aim_h, 0.65), pelvis=(0.0, 0.0, -0.025, -20.0, 0.0), flex=4.0, hinge=5.0, clav_r=6.0, curl_r=2.6, curl_l=2.2)
    load = dict(aim_h, pelvis=(px - 0.008, py + 0.006, pz - 0.048, yaw, roll - 1.5), flex=aim_h["flex"] + 5.0, clav_r=aim_h["clav_r"] - 2.0)
    W_grip = lambda r, b: WA.tube_frame(body, (-0.17, -0.335, 1.275), (0.402, -0.894, 0.199), (-0.469, 0.0, 0.883))      # noqa: E731  searched: both hands reach it, so it changes hands without a jerk
    W_tip = lambda r, b: T3(WA.chest(r).to_3x3() @ Vector((-0.09, 0.0, 0.05))) @ WA.lerp_m(W_grip(r, b), W_aim(r, b), 0.6)      # noqa: E731
    cross = WA.frame(Vector((0.05, -0.42, 1.18)), Vector((0.94, -0.342, 0.0)), Vector((0.0, 0.0, 1.0))) @ Matrix.Rotation(math.radians(-25.0), 4, "Y")
    W_cross = lambda r, b: cross                                               # noqa: E731  still, while the body turns for the rocket
    W_by = lambda r, b: T3(Vector((0.0, -0.055, 0.0))) @ WA.lerp_m(W_grip(r, b), W_cross(r, b), 0.5)      # noqa: E731  round the chest, not through the vest
    W_low = lambda r, b: T3(Vector((0.0, 0.0, -0.025))) @ W_cross(r, b)       # noqa: E731
    probe = WA.Clip("reload_heavy", wpn, [WA.Key(0, work, W_cross)], carry={})
    WA.pose_body(rig, work, 0.0)
    rel = probe.find_grab(rig, "r", W_cross(rig, body) @ along(-0.62), 0.06, rad=0.047)       # the rocket just behind the breech
    latch = probe.find_grab(rig, "r", W_cross(rig, body), -0.50, rad=0.060)
    reach_b = dict(work, curl_r=0.4, twist=-9.0, lean=4.0, clav_r=-6.0)

    def push_err(tilt, turn, pole):
        """How well the arm gets the palm behind the rocket's tail, and pushes it in to the breech."""
        e = 0.0
        for bd, f in ((reach_b, -0.675), (shove, -0.505)):
            WA.pose_body(rig, bd, 0.0)
            T = WA.hand_from_socket(rig, "r", W_cross(rig, body) @ flat_push(AZ, f, tilt, turn))
            WA.place_poles(rig, {"r": pole})
            q = WA.reach_report(rig, {"r": T})["r"]
            e += q["reach_err_mm"] + 2.0 * q["frame_err_deg"] + 3.0 * WA.arm_overshoot(rig, "r")
        rig["ik_arm_r"] = 0.0
        return e
    best = min((push_err(ti, tu, p), ti, tu) for ti in (-30.0, 0.0, 30.0) for tu in range(-180, 180, 45) for p in WA.pole_grid(-1)[::7])
    C.log("push", [round(v, 1) for v in best])
    push = lambda f: ("hold", flat_push(AZ, f, *best[1:]))                     # noqa: E731
    hip = ("frame", lambda r, b: WA.hand_at(r, "r", body.follow("pelvis", Vector((-0.27, 0.10, 1.00))), Vector((-0.25, -0.75, -0.60)), Vector((0.3, 0.0, 1.0))))
    o = dict(open=1.02, take=1.66, **{"in": 2.42}, palm=2.62, push=2.84, shut=3.42)
    at = lambda off: ("hold", along(off) @ rel)                                # noqa: E731
    lid = lambda deg: ("hold", hinge(wpn, deg) @ latch)                        # noqa: E731
    n = lambda t, b, W, r, l_, p=None: WA.Key(t, b, W, r, l_, p)               # noqa: E731
    reach = ("hold", round_tube(AZ, WA.ATTACH.inverted(), latch))
    keys = [n(0.00, aim_h, W_aim, "grip", "support", poles), n(0.26, tip, W_tip, "grip", front), n(0.58, both, W_grip, "grip", front), n(0.74, WA.mix(both, work, 0.5), W_by, reach, front),
            n(0.90, dict(work, curl_r=1.2), W_cross, lid(0.0), front), n(1.02, work, W_cross, lid(0.0), front), n(1.16, work, W_low, lid(48.0), front),
            n(1.66, fetch, W_cross, hip, front), n(2.12, dict(work, curl_r=1.7), W_cross, at(-0.80), front), n(2.42, dict(work, curl_r=1.7), W_cross, at(-0.56), front),
            n(2.62, reach_b, W_cross, push(-0.675), front), n(2.84, shove, W_low, push(-0.505), front),
            n(3.18, dict(work, curl_r=1.0), W_cross, lid(48.0), front), n(3.42, work, W_low, lid(0.0), front),
            n(3.61, WA.mix(work, both, 0.5), W_by, reach, front), n(3.80, both, W_grip, "grip", front), n(4.04, tip, W_tip, "grip", front), n(4.28, load, W_aim, "grip", "support", poles),
            n(4.52, aim_h, W_aim, "grip", "support", poles), n(4.70, aim_h, W_aim, "grip", "support", poles)]
    reload_ = Stand("reload_heavy", wpn, keys, markers=[("attach_hand_l", 0.58), ("breech_open", o["open"]), ("rocket_take", o["take"]), ("rocket_in", o["in"]), ("rocket_home", round(o["push"] + 0.14, 2)),
                                                        ("breech_shut", o["shut"]), ("attach_grip", 3.80)], carry={"l": hold_l})
    reload_.dress(rocket_tracks(o), ("rocket", "r", rel, o["take"], o["in"]), (0.58, 3.80, hold_l))
    return [fire, reload_], rel


# ------------------------------------------------------------------ grenade launcher, on the feet
def pump_tracks(t0):
    """Back and forward again from t0: pump and bolt together."""
    tr = [[t0, 0.0], [t0 + 0.14, -PUMP_TRAVEL], [t0 + 0.20, -PUMP_TRAVEL], [t0 + 0.34, 0.0]]
    return {"pump": {"along": tr}, "bolt": {"along": [list(p) for p in tr]}}


def shell_tracks():
    """One round of reload_shell_load: it leaves the hand under the port and goes up and into the tube, the plate giving way."""
    return {"round": {"visible": [[0.0, 1], [0.66, 0]], "up": [[0.46, -0.046], [0.56, 0.0]], "along": [[0.56, 0.0], [0.66, 0.085]]},
            "lifter": {"turnDeg": [[0.40, 0.0], [0.52, -24.0], [0.60, -24.0], [0.70, 0.0]]}}


def pump_hand(d):
    """The left hand on the pump, d metres forward of where it rests (node frame: + y is back)."""
    return ("node", "support_hand", T3(Vector((0.0, -d, 0.0))))


def shell_hold():
    """Left hand under the round, palm up, fingers forward to the right (hand socket in weapon space, the round in its own place)."""
    return WA.tube_hold("l", 0.091, 0.098, 180.0, 1, 20.0)


def pump_stand(rig, body, wpn, base):
    aim, ready = base["aim_medium"].keys[0], base["ready_medium"].keys[0]
    aim_m, W_aim, poles, ready_m, W_low = aim.body, aim.W, aim.poles, ready.body, ready.W
    rl = base["reload_medium"].keys
    look, pouch_b, pouch = rl[1].body, rl[5].body, rl[5].l
    shift = lambda W, dy, dz, pitch: (lambda r, b: H.moved(W(r, b), 0.0, dy, dz, pitch=pitch))        # noqa: E731
    px, py, pz, yaw, roll = aim_m["pelvis"]
    kick = dict(aim_m, flex=aim_m["flex"] - 4.0, twist=aim_m["twist"] - 4.0, pelvis=(px, py + 0.016, pz - 0.006, yaw - 2.0, roll), clav_r=aim_m["clav_r"] - 4.0, head_x=aim_m["head_x"] - 2.0)
    settle = dict(aim_m, flex=aim_m["flex"] + 1.5, pelvis=(px, py + 0.004, pz - 0.008, yaw, roll))
    s = lambda t, b, W, l_="support": WA.Key(t, b, W, "grip", l_, poles)         # noqa: E731
    fire = Stand("fire_pump", wpn, [s(0.0, aim_m, W_aim), s(0.07, kick, shift(W_aim, 0.034, 0.012, -6.5)), s(0.26, settle, shift(W_aim, 0.004, -0.004, 1.0)), s(0.36, settle, shift(W_aim, 0.002, 0.0, 0.5), pump_hand(0.0)),
                                    s(0.50, dict(settle, twist=settle["twist"] + 2.0), shift(W_aim, 0.018, -0.014, 4.5), pump_hand(-PUMP_TRAVEL)), s(0.56, dict(settle, twist=settle["twist"] + 2.0), shift(W_aim, 0.018, -0.014, 4.5), pump_hand(-PUMP_TRAVEL)),
                                    s(0.70, settle, shift(W_aim, -0.008, 0.002, -1.6), pump_hand(0.0)), s(0.90, aim_m, W_aim), s(1.00, aim_m, W_aim)],
                 markers=[("fire", 0.0), ("pump_back", 0.50), ("pump_forward", 0.70)])
    fire.dress(pump_tracks(0.36))
    # Loading: the muzzle up and the port turned to the left hand
    aim_at = lambda cant, pitch, dz: (lambda r, b: H.moved(W_aim(r, b), 0.0, 0.0, dz, pitch=pitch) @ Matrix.Rotation(math.radians(cant), 4, "Y"))      # noqa: E731
    W_load, W_push, W_wait = aim_at(-38.0, -2.0, -0.060), aim_at(-36.0, -5.0, -0.040), aim_at(-34.0, 3.0, -0.070)
    look = dict(look, curl_l=1.5)
    pouch_b = dict(pouch_b, curl_l=1.6)
    rel = shell_hold()
    at = lambda *v: ("hold", T3(Vector(v)) @ rel)                              # noqa: E731
    start = Stand("reload_shell_start", wpn, [s(0.0, ready_m, W_low), s(0.28, look, W_load), s(0.60, pouch_b, W_wait, pouch), s(0.67, pouch_b, W_wait, pouch)])
    one = Stand("reload_shell_load", wpn, [s(0.0, pouch_b, W_wait, pouch), s(0.30, look, W_load, at(0.0, 0.03, -0.125)), s(0.46, look, W_load, at(0.0, 0.0, -0.046)),
                                           s(0.58, dict(look, clav_l=look["clav_l"] + 2.0), W_push, at(0.0, -0.02, -0.040)), s(0.90, pouch_b, W_wait, pouch)], markers=[("round_take", 0.0), ("round_in", 0.46)])
    one.dress(shell_tracks(), ("round", "l", rel, 0.0, 0.46))
    end = Stand("reload_shell_end", wpn, [s(0.0, pouch_b, W_wait, pouch), s(0.34, look, W_load, pump_hand(0.0)), s(0.42, look, W_load, pump_hand(0.0)), s(0.56, look, aim_at(-24.0, 8.0, -0.080), pump_hand(-PUMP_TRAVEL)),
                                          s(0.62, look, aim_at(-24.0, 8.0, -0.080), pump_hand(-PUMP_TRAVEL)), s(0.76, look, aim_at(-20.0, 4.0, -0.050), pump_hand(0.0)), s(1.05, ready_m, W_low), s(1.17, ready_m, W_low)],
                markers=[("pump_back", 0.56), ("pump_forward", 0.76)])
    end.dress(pump_tracks(0.42))
    return [fire, start, one, end]


# ------------------------------------------------------------------ lying down
def fire_lying(name, wpn, aim, W, sup, kicks, tracks, markers, left=None):
    """kicks: (time, back m, up m, pitch deg, chest lift deg, pump m or None)."""
    keys = [key(0.0, aim, W, sup)]
    for t, dy, dz, pitch, up, d in kicks:
        l_ = sup if d is None else ("w", left(d))
        keys.append(key(t, dict(aim, ext=aim["ext"] - up, head_x=aim["head_x"] + 0.4 * up), H.moved(W, 0.0, dy, dz, pitch=pitch), l_))
    keys.append(key(kicks[-1][0] + 0.18, aim, W, sup))
    keys.append(key(kicks[-1][0] + 0.28, aim, W, sup))
    c = Lie(name, keys, markers=markers)
    return c.dress(tracks)


class Skin:
    """The surface of the head, trunk and right upper arm, sampled: how far it reaches into the launcher at a pose."""
    BONES = ("clavicle_r", "upperarm_r", "upperarm_twist_r", "helper_deltoid_r", "spine_02", "spine_03", "neck_01", "head", "clavicle_l")

    def __init__(self, rig, wpn):
        B, pts, ws, rng = rig.data.bones, [], [], np.random.default_rng(5)
        self.rig, self.bones = rig, [b.name for b in B]
        at = {n: i for i, n in enumerate(self.bones)}
        for o in bpy.data.objects:
            if o.type != "MESH" or o.hide_render or ":" in o.name or not any(m.type == "ARMATURE" for m in o.modifiers):
                continue
            gr = {g.index: at[g.name] for g in o.vertex_groups if g.name in at}
            V, Wt = np.array([o.matrix_world @ v.co for v in o.data.vertices]), np.zeros((len(o.data.vertices), len(B)))
            for v in o.data.vertices:
                for g in v.groups:
                    if g.group in gr:
                        Wt[v.index, gr[g.group]] = g.weight
            for q in o.data.polygons:                        # points spread over the faces: the meshes are coarse
                c = q.center
                main = self.bones[int(Wt[q.vertices[0]].argmax())]
                if main not in self.BONES or c.x > 0.12 or c.z < 1.0:
                    continue
                n = q.area / (0.022 if main == "head" else 0.011) ** 2
                for _ in range(int(n) + (rng.random() < n % 1)):
                    i = [q.vertices[0], *q.vertices[(k := 1 + rng.integers(len(q.vertices) - 2)):k + 2]]
                    m = rng.dirichlet((1.0, 1.0, 1.0))
                    pts.append((*(m @ V[i]), 1.0))
                    ws.append(m @ Wt[i])
        self.p, w = np.array(pts), np.array(ws)
        self.b = np.argsort(-w, 1)[:, :4]
        self.w = np.take_along_axis(w, self.b, 1)
        self.w /= self.w.sum(1, keepdims=True)
        self.inv = np.array([np.array(B[n].matrix_local.inverted()) for n in self.bones])
        self.z = wpn.nodes["muzzle"].translation.z
        self.pad = np.array(wpn.nodes["stock_butt"].translation)

    def hit(self, W):
        """(sum of depths into the tube and nozzle in m, deepest, gap under the shoulder rest)."""
        M = np.array([np.array(self.rig.pose.bones[n].matrix) for n in self.bones]) @ self.inv
        q = np.einsum("ij,ijkl,il->ik", self.w, M[self.b], self.p) @ np.array(W.inverted()).T
        s, r = -q[:, 1], np.hypot(q[:, 0], q[:, 2] - self.z)
        size = np.interp(s, [-0.62, -0.50, -0.47, 0.40], [0.070, 0.050, 0.047, 0.045])
        d = np.where((s > -0.62) & (s < 0.40), np.maximum(0.0, size - r), 0.0)
        under = (np.abs(q[:, 1] - self.pad[1]) < 0.05) & (np.abs(q[:, 0]) < 0.03) & (q[:, 2] < self.z)
        return float(d.sum()), float(d.max()), float(self.pad[2] - q[under, 2].max()) if under.any() else 0.2


@remember
def solve_over(rig, body, wpn):
    """The lying aim with the tube on top of the right shoulder: the eye on the sight line gives the launcher its place, and
    the body's angle, trunk, neck and shoulder are searched until nothing is inside it and both elbows are down."""
    skin = Skin(rig, wpn)
    lim = {"yaw": (-38, -8), "ext": (-50, -10), "twist": (-20, 20), "lean": (-20, 12), "neck": (-14.5, 12), "neck_y": (-16, 16), "neck_z": (-20, 24),
           "head_x": (-14.5, 10), "head_y": (-16, 16), "head_z": (-20, 24), "clav_r": (-12, 6), "clav_l": (-6, 14), "along": (-0.10, 0.12), "back": (0.0, 0.03),
           "phi_r": (-30, 90), "gnd_r": (0.0, 1.0), "phi_l": (-20, 80), "gnd_l": (0.0, 1.0)}
    unit = {"phi_r": 3.0, "phi_l": 3.0, "gnd_r": 0.08, "gnd_l": 0.08, "along": 0.004, "back": 0.003}
    mid = dict(yaw=-24.0, ext=-40.0, twist=0.0, lean=-4.0, neck=-8.0, neck_y=0.0, neck_z=8.0, head_x=-8.0, head_y=0.0, head_z=8.0, clav_r=-4.0, clav_l=2.0, along=0.04, back=0.0, phi_r=20.0, gnd_r=0.4, phi_l=25.0, gnd_l=0.8)

    def full(v):
        return dict(H.BASE, **H.legs(v["yaw"]), pelvis=(0.0, 0.0, H.HIP_Z, v["yaw"], 0.0), hinge=H.HINGE, **{k: x for k, x in v.items() if k not in ("yaw", "along", "back")})

    def cost(v):
        b = full(v)
        H.pose(rig, b)
        eye, P, B = body.eye(), rig.pose.bones, rig.data.bones
        S, sight = P["upperarm_r"].head, wpn.nodes["sight"].translation
        W = T3(Vector((eye.x - sight.x, S.y - v["along"] - wpn.nodes["stock_butt"].translation.y, eye.z - sight.z)))
        S, low = S.copy(), max(0.0, 0.075 - (W.translation.z + skin.z - S.z))            # the tube over the shoulder joint, not beside it
        L = W @ H.support_at(rig, wpn, v["back"])
        H.pose(rig, b, W, L)
        real = WA.socket_world(rig, "socket_hand_r") @ WA.ATTACH                             # where the hand really brings it: the wrist has limits
        turned, turned_l = WA.qangle(real, W), WA.qangle(P["hand_l"].matrix, L)
        total, deep, gap = skin.hit(real)
        el, far = {}, 0.0
        for s, T in (("r", WA.grip_target(rig, W)), ("l", W @ H.support_at(rig, wpn, v["back"]))):
            c, d, _ = H.elbow_dir(rig, s, T, b)
            A_, u = P[f"upperarm_{s}"].head, B[f"upperarm_{s}"].length
            el[s] = (c + d * math.sqrt(max(u * u - (c - A_).length_squared, 0.0))).z - H.ELBOW_Z
            far += max(0.0, (T.translation - A_).length - 0.97 * (u + B[f"lowerarm_{s}"].length))
        e = (0.012 * turned + 0.003 * turned_l + 4.0 * low + 0.05 * total + 3.0 * max(0.0, deep - 0.006) + 0.6 * abs(gap + 0.006) + 1.0 * abs(el["r"]) + 1.2 * abs(el["l"]) + 3.0 * far
             + 0.0035 * max(0.0, WA.head_pitch(rig) - 15.0) + 0.0001 * sum(abs(v[k] - mid[k]) for k in lim if k not in unit)
             + 0.004 * H.overshoot(rig, ("neck_01", "head", "spine_01", "spine_02", "spine_03")))
        return e, dict(wrists_deg=[round(turned, 1), round(turned_l, 1)], low_mm=round(low * 1000), total_mm=round(total * 1000), deep_mm=round(deep * 1000, 1), gap_mm=round(gap * 1000, 1), elbows_mm={s: round(x * 1000) for s, x in el.items()}, far_mm=round(far * 1000), head_pitch=round(WA.head_pitch(rig), 1)), W
    best = None
    for start in (mid, dict(mid, yaw=-34.0, ext=-24.0, lean=-14.0, neck=-14.0, head_x=-14.0), dict(mid, phi_r=60.0, gnd_r=0.0, yaw=-30.0), dict(mid, phi_r=0.0, gnd_r=0.0, twist=10.0), dict(mid, twist=-10.0, lean=-14.0, phi_r=40.0)):
        v, c = dict(start), cost(start)
        for step in (6.0, 2.5, 1.0):
            for _ in range(6):
                was = c[0]
                for k, (lo, hi) in lim.items():
                    for d in (-step, step):
                        t = dict(v, **{k: max(lo, min(hi, v[k] + d * unit.get(k, 1.0)))})
                        ct = cost(t)
                        if ct[0] < c[0] - 1e-6:
                            c, v = ct, t
                if was - c[0] < 3e-4:
                    break
        C.log("over the shoulder", round(c[0], 4), json.dumps(c[1]))
        if best is None or c[0] < best[0][0]:
            best = (c, v)
    (_, out, W), v = best
    H.pose(rig, full(v))
    out = dict(out, values={k: round(x, 3) for k, x in v.items()})
    C.log("prone aim over the shoulder", json.dumps(out))
    return full(v), W, H.support_at(rig, wpn, v["back"]), out


def rocket_lie(rig, body, wpn, names, crouch_pz, rel):
    aim, W_aim, sup, rep = solve_over(rig, body, wpn)
    sup = ("w", sup)
    tw = 2 * math.pi

    def aim_fn(t):
        br = math.sin(tw * t / 3.0)
        b = dict(aim, ext=aim["ext"] - 0.5 * br, neck=aim["neck"] + 0.25 * br, head_x=aim["head_x"] + 0.25 * br)
        W = H.moved(W_aim, 0.001 * math.sin(2 * tw * t / 3.0), 0.0, 0.003 * br, pitch=-0.35 * br)
        return b, W, W @ sup[1]
    # At rest the head comes up off the sight; the tube stays where it lies on the shoulder.
    ready = dict(aim, neck=-14.5, head_x=-14.5, neck_y=0.4 * aim["neck_y"], head_y=0.4 * aim["head_y"], neck_z=0.5 * aim["neck_z"], head_z=0.5 * aim["head_z"])
    W_ready = H.moved(W_aim, 0.0, 0.0, 0.0, pitch=0.8)
    H.pose(rig, aim, W_aim, W_aim @ sup[1])
    elbows = {s: rig.pose.bones[f"lowerarm_{s}"].head.copy() for s, _ in SIDES}
    ready = H.rest_elbows(rig, ready, {"r": WA.grip_target(rig, W_ready), "l": W_ready @ sup[1]}, elbows)

    def idle_fn(t):
        w = tw * t / 4.0
        br, look = math.sin(w), math.tanh(2.2 * math.sin(w)) / math.tanh(2.2)
        b = dict(ready, ext=ready["ext"] - 0.8 * br, neck_z=ready["neck_z"] + 6.0 * look, head_z=ready["head_z"] + 8.0 * look)
        W = H.moved(W_ready, 0.0, 0.0, 0.003 * br)
        return b, W, W @ sup[1]
    b0, W0, _ = idle_fn(0.0)
    clips = [Lie("prone_idle_heavy", None, loop=True, N=120, fn=idle_fn), Lie("aim_prone_heavy", None, loop=True, N=90, fn=aim_fn)]
    clips.append(H.crawl(rig, aim, hold=(20.0, -1.0, 46.0), name="prone_crawl_heavy"))
    crouch = H.layered(rig, names, "crouch_idle", "aim_heavy")
    g = H.gun
    Wc = crouch["hand_r"] @ rig.data.bones["hand_r"].matrix_local.inverted() @ rig.data.bones["socket_hand_r"].matrix_local @ WA.ATTACH
    way = (g(-0.23, 0.31, 0.62, yaw=4.0, pitch=12.0, cant=14.0), g(-0.27, 0.50, 0.36, yaw=2.0, pitch=2.0, cant=40.0), g(-0.24, 0.52, 0.27, yaw=2.0, pitch=0.0, cant=30.0),
           g(-0.27, 0.44, 0.38, yaw=2.0, pitch=0.0, cant=36.0), g(-0.24, 0.34, 0.58, yaw=4.0, pitch=6.0, cant=18.0), H.moved(Wc, -0.01, 0.0, -0.17, pitch=7.0, cant=8.0))
    clips += H.moves(rig, crouch, crouch_pz, b0, W0, sup, way=way, tail="_heavy")
    clips.append(fire_lying("fire_prone_heavy", wpn, aim, W_aim, sup, [(0.07, 0.034, 0.008, -3.6, 3.5, None), (0.24, -0.010, -0.006, 1.6, -1.2, None), (0.50, 0.001, 0.001, -0.3, 0.3, None)],
                            {"rocket": {"visible": [[0.0, 0]]}}, [("fire", 0.0)]))
    clips.append(rocket_reload_lying(rig, body, wpn, b0, W0, sup, elbows, rel))
    for c in clips:
        c.__class__ = Lie
    return clips, rep


# The way off the shoulder and back, from a search over every frame that keeps the tube out of the head and trunk: lifted, then
# swung round with its tail outside the right shoulder. Two frames as (share of the way across, dx, dy, dz, pitch, cant, yaw), and the body's share.
OFF = {"a": (0.0, -0.02, 0.0, 0.0, 0.0, 0.0, 1.0), "b": (0.40, -0.14, -0.02, 0.02, -8.0, -20.0, 20.0), "body": 0.5}


def rocket_reload_lying(rig, body, wpn, idle, W0, sup, elbows, _):
    """The launcher comes off the shoulder and is laid across in front, muzzle to the left; he props himself on the left
    forearm and loads it from the right."""
    AZ = wpn.nodes["muzzle"].translation.z
    hold_l = WA.tube_hold("l", AZ, 0.18, 180.0, 1)

    def lay(x, y, cant, yaw):
        """The launcher on the ground, the tube's axis over the grip at (x, forward y), muzzle turned yaw deg to the left."""
        W = H.moved(Matrix.Identity(4), cant=cant, yaw=yaw)
        axis = Vector((x, -y, 0.074 + 0.18 * max(0.0, math.cos(math.radians(cant)))))
        W.translation = axis - W.to_3x3() @ Vector((0.0, 0.0, AZ))
        return W
    mid = dict(idle, ext=idle["ext"] - 3.0, gnd_r=0.0, phi_r=50.0)
    work = dict(idle, ext=-28.0, twist=-6.0, lean=8.0, pelvis=(0.0, 0.0, H.HIP_Z + 0.012, idle["pelvis"][3], -14.0), neck=-10.0, head_x=-6.0, neck_y=-3.0, head_y=-1.0, neck_z=-6.0, head_z=-10.0, gnd_l=1.0, gnd_r=0.0, phi_r=100.0, phi_l=30.0, curl_l=2.0)
    fetch = dict(work, twist=work["twist"] - 6.0, curl_r=1.0, phi_r=60.0, neck_z=-10.0, head_z=-14.0)
    shove = dict(work, twist=work["twist"] + 3.0, curl_r=0.5, phi_r=60.0)
    # Holds and poles from a search over this pose: every hand reaches its place with the joints inside their limits.
    # They were found with the hips turned 17 deg: launcher and ground turn on with the body.
    turn = Matrix.Rotation(math.radians(idle["pelvis"][3] + 17.0), 4, "Z")
    W_x, hold_l = turn @ lay(0.15, 0.64, 90.0, 65.0), WA.tube_hold("l", AZ, 0.24, 270.0, -1)
    front = ("w", WA.hand_from_socket(rig, "l", hold_l))
    W_a, W_b = (H.moved(WA.lerp_m(W0, W_x, OFF[k][0]), *OFF[k][1:]) for k in "ab")
    W_dn = H.moved(W_x, 0.0, 0.0, -0.004)
    mix = lambda x, y: tuple(map(mix, x, y)) if isinstance(x, tuple) else x + (y - x) * OFF["body"]         # noqa: E731
    half = {k: mix(v, work[k]) if k in work else v for k, v in mid.items()}
    rel, latch = WA.tube_hold("r", AZ, 0.06, 45.0, 1, 30.0), WA.tube_hold("r", AZ, -0.50, 45.0, 1, 30.0)
    H.pose(rig, fetch)
    hip = ("g", WA.hand_at(rig, "r", body.follow("pelvis", Vector((-0.36, -0.04, 1.00))), Vector((-0.20, 0.95, -0.20)), Vector((0.0, 0.3, 1.0))))      # low beside the hip
    at = lambda off: ("w", along(off) @ rel)                 # noqa: E731
    lid = lambda deg: ("w", hinge(wpn, deg) @ latch)         # noqa: E731
    push = lambda f: ("w", flat_push(AZ, f, 30.0, -45.0))                 # noqa: E731
    o = dict(open=1.02, take=1.74, **{"in": 2.52}, palm=2.72, push=2.94, shut=3.52)
    reach = ("w", round_tube(AZ, WA.ATTACH.inverted(), latch))          # the left hand has it from OFF "b" on: the right wrist cannot turn it across
    keys = [key(0.00, idle, W0, sup), key(0.20, mid, W_a, sup), key(0.46, half, W_b, front), key(0.74, work, W_x, front, reach), key(0.94, dict(work, curl_r=1.2), W_x, front, lid(0.0)), key(1.02, work, W_x, front, lid(0.0)),
            key(1.16, work, W_dn, front, lid(48.0)), key(1.74, fetch, W_x, front, hip), key(2.00, dict(work, curl_r=1.7), W_x, front, ("w", T3(Vector((0.15, 0.0, 0.0))) @ along(-0.80) @ rel)), key(2.24, dict(work, curl_r=1.7), W_x, front, at(-0.80)), key(2.52, dict(work, curl_r=1.7), W_x, front, at(-0.56)),
            key(2.72, dict(work, curl_r=0.4, phi_r=60.0), W_x, front, push(-0.675)), key(2.94, shove, W_dn, front, push(-0.505)), key(3.28, dict(work, curl_r=1.0), W_x, front, lid(48.0)), key(3.52, work, W_dn, front, lid(0.0)),
            key(3.92, work, W_x, front, reach), key(4.20, half, W_b, front), key(4.44, mid, W_a, sup), key(4.62, idle, W0, sup), key(4.80, idle, W0, sup)]
    c = Lie("reload_prone_heavy", keys, markers=[("attach_hand_l", 0.46), ("breech_open", o["open"]), ("rocket_take", o["take"]), ("rocket_in", o["in"]), ("rocket_home", round(o["push"] + 0.14, 2)),
                                                 ("breech_shut", o["shut"]), ("attach_grip", 4.20)])
    return c.dress(rocket_tracks(o), ("rocket", "r", rel, o["take"], o["in"]), (0.46, 4.20, hold_l))


def pump_lie(rig, body, wpn, rifle, names, crouch_pz):
    """The carbine's prone clips hold this one too: only shooting and loading are new. H.define gives the same poses again."""
    clips, _ = H.define(rig, body, rifle, names, crouch_pz)
    by = {c.name: c for c in clips}
    aim, W_aim, L = by["aim_prone_medium"].fn(0.0)
    idle, W0, L0 = by["prone_idle"].fn(0.0)
    sup = ("w", W_aim.inverted() @ L)
    slide = lambda d: along(d) @ sup[1]                      # noqa: E731
    fire = fire_lying("fire_prone_pump", wpn, aim, W_aim, sup, [(0.07, 0.044, 0.014, -8.0, 5.0, None), (0.26, 0.000, -0.005, 1.4, -1.0, None), (0.36, 0.0, 0.0, 0.3, 0.0, 0.0), (0.50, 0.006, 0.004, 2.0, -0.5, -PUMP_TRAVEL),
                                                           (0.56, 0.006, 0.004, 2.0, -0.5, -PUMP_TRAVEL), (0.70, -0.003, 0.0, -0.5, 0.3, 0.0)], pump_tracks(0.36), [("fire", 0.0), ("pump_back", 0.50), ("pump_forward", 0.70)], slide)
    rk = by["reload_prone_medium"].keys
    work, side, W_in, W_wait, belt, tug = rk[1].body, rk[5].body, rk[1].W, rk[5].W, rk[5].left, rk[7].left
    work, side = dict(work, curl_l=1.5), dict(side, curl_l=1.6)
    rel = WA.hand_from_socket(rig, "l", shell_hold())
    at = lambda *v: ("w", T3(Vector(v)) @ rel)               # noqa: E731
    W_push = H.moved(W_in, 0.0, 0.0, 0.010, pitch=-3.0)
    start = Lie("reload_prone_shell_start", [key(0.0, idle, W0, sup), key(0.32, work, W_in, sup), key(0.66, side, W_wait, belt), key(0.73, side, W_wait, belt)])
    out_b = dict(side, lean=side["lean"] + 5.0, twist=side["twist"] - 4.0, ext=side["ext"] - 2.0)
    one = Lie("reload_prone_shell_load", [key(0.0, side, W_wait, belt), key(0.16, out_b, W_wait, tug), key(0.44, work, W_in, at(0.0, 0.03, -0.125)), key(0.60, work, W_in, at(0.0, 0.0, -0.046)), key(0.72, work, W_push, at(0.0, -0.02, -0.040)),
                                          key(0.98, out_b, W_wait, tug), key(1.13, side, W_wait, belt)], markers=[("round_take", 0.0), ("round_in", 0.60)])
    tr = shell_tracks()
    tr = {n: {k: [[round(t + 0.14, 3) if t else t, v] for t, v in vs] for k, vs in d.items()} for n, d in tr.items()}
    one.dress(tr, ("round", "l", shell_hold(), 0.0, 0.60))
    end = Lie("reload_prone_shell_end", [key(0.0, side, W_wait, belt), key(0.40, work, W_in, ("w", slide(0.0))), key(0.48, work, W_in, ("w", slide(0.0))), key(0.62, work, W_push, ("w", slide(-PUMP_TRAVEL))), key(0.68, work, W_push, ("w", slide(-PUMP_TRAVEL))),
                                         key(0.82, work, W_in, ("w", slide(0.0))), key(1.15, idle, W0, sup), key(1.27, idle, W0, sup)], markers=[("pump_back", 0.62), ("pump_forward", 0.82)])
    end.dress(pump_tracks(0.48))
    return [fire, start, one, end]


# ------------------------------------------------------------------ props
class Props(D.Props):
    """The stowed loadout and the launcher in hand, its parts placed from the clip's own data, as the game does it."""

    def __init__(self, rig, weapons):
        super().__init__(rig)
        self.w = weapons
        self.held = {n: WA.append_weapon(n, f"{n}_08j") for n in weapons}
        self.part = {n: {o.name.split(":")[-1]: o for o in WA.tree_of(r)} for n, r in self.held.items()}
        for r in self.held.values():
            WA.show(r, False)

    def set(self, clip, f):
        self.place(None, f)
        for r in self.held.values():
            WA.show(r, False)
        n = clip.wid
        for _, root in self.stow["heavy" if n == ROCKET else "medium"]:      # its place on the back is empty
            WA.show(root, False)
        root, wpn, t = self.held[n], self.w[n], f / FPS
        WA.show(root, True)
        root.matrix_world = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH
        if clip.by_left and clip.by_left[0] - 1e-6 <= t < clip.by_left[1] - 1e-6:
            root.matrix_world = WA.socket_world(self.rig, "socket_hand_l") @ clip.by_left[2].inverted()
        for node, tr in clip.tracks.items():
            o, L = self.part[n][node], wpn.nodes[node]
            o.matrix_parent_inverse = Matrix.Identity(4)
            W = root.matrix_world
            it = clip.item
            if it and it[0] == node and it[3] - 1e-6 <= t < it[4] - 1e-6:
                W = WA.socket_world(self.rig, f"socket_hand_{it[1]}") @ it[2].inverted()
                o.matrix_world = W @ L
            else:
                o.matrix_world = W @ T3(Vector((0.0, -ramp(tr.get("along", [[0, 0.0]]), t), ramp(tr.get("up", [[0, 0.0]]), t)))) @ L @ Matrix.Rotation(math.radians(ramp(tr.get("turnDeg", [[0, 0.0]]), t)), 4, "X")
            vis = [v for tt, v in tr.get("visible", [[0.0, 1]]) if tt <= t + 1e-6]
            if vis and not vis[-1]:
                WA.show(o, False)
        bpy.context.view_layer.update()

    def reset(self, clip):
        for node in clip.tracks:
            self.part[clip.wid][node].matrix_world = self.held[clip.wid].matrix_world @ self.w[clip.wid].nodes[node]


def hand_item(clip, wpn):
    """`handItem` of the contract: the item's place in the hand, in glTF axes (x left, y up, z forward for a weapon root)."""
    node, side, rel, t0, t1 = clip.item
    m = rel.inverted() @ wpn.nodes[node]                     # node frame in the hand socket
    c = Matrix.Rotation(math.radians(90), 4, "X")            # node columns here: left, back, up; glTF: left, up, forward
    q = (m @ c).to_quaternion()
    return {"node": node, "socket": f"socket_hand_{side}", "from": t0, "to": t1, "position": [round(v, 4) for v in m.translation], "quaternion": [round(v, 5) for v in (q.x, q.y, q.z, q.w)]}


def crouched(rig, names, clip, act, slot):
    """The clip's upper body over crouch_idle's legs, as the contract tells the game to layer them: an action to look at."""
    B, low = rig.data.bones, bpy.data.actions["crouch_idle"]
    A.play(rig, low, low.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    legs = A.capture(rig, names)
    A.stop(rig)
    up = [x for x in names if x == "spine_01" or any(p.name == "spine_01" for p in B[x].parent_recursive)]
    rest = B["pelvis"].matrix_local.inverted() @ B["spine_01"].matrix_local
    A.play(rig, act, slot)
    frames = []
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        fr = A.capture(rig, names)
        d = T3((legs["pelvis"] @ rest).translation - fr["spine_01"].translation)
        frames.append({x: d @ fr[x] if x in up else legs[x].copy() for x in names})
    A.stop(rig)
    return A.bake(rig, f"look_{clip.name}", frames, names)


def strip(rig, act, slot, props, clip, frames, view, res, frame, target_y=0.0, tail=""):
    paths = []
    for f in frames:
        A.play(rig, act, slot)
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        props.set(clip, f)
        paths += C.render_views(f"{PASS}_{clip.name}_{view}_f{f:03d}", views=(view,), res=res, frame=frame, target_y=target_y)
    props.reset(clip)
    C.contact_sheet(paths, f"{PASS}_{clip.name}_{view}{tail}")
    for p in paths:
        p.unlink()
    A.stop(rig)


def main():
    C.load_stage("08i_getup")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    want = lambda *n: not only or any(x.startswith(p) or p.startswith(x) for x in only for p in n)       # noqa: E731
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)
    body = WA.Body(rig)
    W = {slot: WA.Weapon(wid) for slot, wid in WA.LOADOUT.items()}
    guns = {ROCKET: W["heavy"], PUMP: WA.Weapon(PUMP)}
    guns[PUMP].slot = "medium"                               # weighs and is held like one
    crouch_pz = json.loads((C.RENDERS / "08d_motion_report.json").read_text())["solve"]["crouch_pelvis_drop_m"]
    solved = {}
    clips = []
    with C.rig_only():
        WA.solve_aim, H.solve_aim = remember(WA.solve_aim), remember(H.solve_aim)
        WA.heavy_draw = lambda *a: []                        # not needed again
        base = {c.name: c for c in WA.define_clips(rig, body, W)[0]}
        for n in ("ready_medium", "aim_medium", "aim_heavy"):
            base[n].prepare(rig, body)                       # fills the elbows of the held poses, as in 08b
        rocket, rel = rocket_stand(rig, body, guns[ROCKET], base)
        for wid, group in ((ROCKET, rocket), (PUMP, pump_stand(rig, body, guns[PUMP], base))):
            for c in group:
                c.wid = wid
            clips += group
        lying = ("prone", "aim_prone", "crouch_to_prone", "fire_prone", "reload_prone")
        if want(*lying) and (not only or any("heavy" in n for n in only)):
            group, solved["aim_prone_heavy"] = rocket_lie(rig, body, guns[ROCKET], names, crouch_pz, rel)
            for c in group:
                c.wid = ROCKET
            clips += group
        if want(*lying) and (not only or any("pump" in n or "shell" in n for n in only)):
            group = pump_lie(rig, body, guns[PUMP], W["medium"], names, crouch_pz)
            for c in group:
                c.wid = PUMP
            clips += group
    clips = [c for c in clips if not only or c.name in only]
    props = Props(rig, guns)
    report = {"stage": "08j_launchers", "pass": PASS, "fps": FPS, "clips": {}, "solve": solved}
    acts = {}
    for clip in clips:
        frames, miss = [], {"l": 0.0, "r": 0.0}
        stand = isinstance(clip, Stand)
        with C.rig_only():
            if stand:
                clip.prepare(rig, body)
            for f in range(clip.N + 1):
                got = clip.pose(rig, f)
                P = rig.pose.bones
                if stand:
                    T = {s: P[f"ctrl_hand_ik_{s}"].matrix.copy() for s, _ in SIDES}
                else:
                    T = {"l": got[2], "r": clip.right_target or WA.grip_target(rig, got[1])}
                for s in T:
                    e = (P[f"hand_{s}"].matrix.translation - T[s].translation).length * 1000
                    if e > miss[s]:
                        miss[s], miss[f"{s}_at"] = round(e, 1), f
                frames.append(A.capture(rig, names))
        if not stand:
            H.blend_joins(rig, clip, frames, names)
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        clip.fixture, clip.additive = None, False
        clip.meta = getattr(clip, "meta", {}) or {}
        clip.meta["pairedWith"] = f"weapon.{clip.wid}"
        if clip.tracks:
            clip.meta["nodeTracks"] = clip.tracks
        if clip.item:
            clip.meta["handItem"] = hand_item(clip, guns[clip.wid])
        out = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        A.play(rig, act, slot)
        low = []
        for f in range(0, clip.N + 1, 3):
            bpy.context.scene.frame_set(f)
            props.set(clip, f)
            low.append((round(M.lowest_z([o for o in WA.tree_of(props.held[clip.wid]) if o.type == "MESH" and not o.hide_render]) * 1000), f))
        props.reset(clip)
        A.stop(rig)
        out.update(weapon_lowest_mm_at=min(low), hand_target_miss_mm=miss, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta)
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("meta", "markers", "additive", "loop")}))
    report["pairings"] = [{"with": f"weapon.{PUMP}", "versions": "^" + guns[PUMP].version, "slot": "medium", "stowSockets": [WA.STOW["medium"]], "handSocket": "socket_hand_r", "supportNode": "support_hand",
                           "clips": ["ready_medium", "aim_medium", "draw_medium", "stow_medium", "prone_idle", "aim_prone_medium", "prone_crawl", "crouch_to_prone", "prone_to_crouch"], "offset": None}]
    report["versions"] = {f"weapon.{ROCKET}": "^" + guns[ROCKET].version}        # the clips fit this shape of it
    path = C.RENDERS / "08j_launchers_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08j_launchers_report", report)
    for o in [o for o in bpy.data.objects if ":" in o.name] if not only else []:
        o.hide_render = True
    if not only:
        C.save_stage("08j_launchers")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    for name, (clip, act, slot) in acts.items():
        n = clip.N
        if isinstance(clip, Stand):
            fr = sorted({int(round(k.t * FPS)) for k in clip.keys})
            fr = fr[:: max(1, math.ceil(len(fr) / 9))]
            for view in ("three_quarter_r", "front") if n > 40 else ("three_quarter_r",):
                strip(rig, act, slot, props, clip, fr, view, (420, 620), (-0.05, 2.0))
            strip(rig, *crouched(rig, names, clip, act, slot), props, clip, fr, "three_quarter_r", (420, 560), (-0.05, 1.55), tail="_crouch")
        else:
            fr = [0, n // 2] if clip.loop and clip.fn and "crawl" not in name else sorted({int(round(i * n / 7)) for i in range(8)}) if not clip.keys or len(clip.keys) < 9 else sorted({int(round(k.t * FPS)) for k in clip.keys})[::2]
            for view in ("right", "three_quarter_high"):
                strip(rig, act, slot, props, clip, fr, view, (680, 390), (-0.10, 1.25) if view == "right" else (-0.45, 1.60), -0.1)


if __name__ == "__main__":
    main()
