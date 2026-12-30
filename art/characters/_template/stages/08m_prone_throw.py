"""Stage 08m: throwing a grenade lying on the front (asset contract section 6, "Prone").

    npm run char -- <character> --stage 08m
    NO_RENDER=1 ...   skip the review renders;  ONLY=grenade_throw_prone ...   build only these (does not save)
    FAST=1 ...        reuse the last solved poses (renders/08m_solved.json)
    LOOK=right,...    quick strips of these views, one picture per key

Loads 08l_tools and adds, full body:

- grenade_throw_prone: from and to prone_idle with the carbine. The left hand keeps the weapon and lets its butt down on
  the ground; the right hand takes the grenade from the vest, the left thumb holds the ring while he pulls, he comes up on
  the left elbow and throws over the shoulder.
- grenade_throw_prone_light: the same from and to prone_idle_light, with the pistol under the left hand.

Markers: attach_hand_l and attach_grip for the weapon, grenade_spawn, grenade_pin and grenade_release as in grenade_throw.
The left elbow stays where prone_idle has it.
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
from mathutils.bvhtree import BVHTree
from mathutils import Matrix, Vector  # noqa: E402

import common as C  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D = importlib.import_module("08d_motion")
H = importlib.import_module("08h_prone")
J = importlib.import_module("08j_launchers")
K = importlib.import_module("08k_pistol_prone")

PASS = "08m-3"
FPS, SIDES = M.FPS, M.SIDES
V, T3 = Vector, Matrix.Translation
T_LEFT, T_SPAWN, T_PIN, T_RELEASE, T_GRIP = 0.30, 0.70, 1.10, 1.70, 2.40


class Throw(J.Lie):
    """The left elbow is held at its place on the ground in every frame: the back bends as much as that takes."""
    elbow = rig = None

    def at(self, t):
        b, W, L = super().at(t)
        b = rolled_legs(dict(b, at_l=self.elbow))
        P, u = self.rig.pose.bones, self.rig.data.bones["upperarm_l"].length

        def off(e):
            H.pose(self.rig, dict(b, ext=e), None, L)
            return (P["upperarm_l"].head - self.elbow).length - u
        e = b["ext"]
        for _ in range(4):
            d = off(e)
            if abs(d) < 5e-4:
                break
            k = (off(e + 1.0) - d)
            e -= max(-4.0, min(4.0, d / k)) if abs(k) > 5e-4 else 0.0
        return dict(b, ext=e), W, L


def stored(name, fn):
    """fn's answer, kept in renders/08m_solved.json; FAST=1 takes it from there."""
    path = C.RENDERS / "08m_solved.json"
    db = json.loads(path.read_text()) if path.exists() else {}
    if not (os.environ.get("FAST") and name in db):
        db[name] = fn()
        path.write_text(json.dumps(db, indent=1))
    return db[name]


def rolled_legs(b):
    """The lower leg goes with the hips when he rolls onto the left side: it stretches a little, and the knee turns with the hips."""
    k = min(1.0, max(0.0, -b["pelvis"][4]) / 18.0)
    x, y, z, *rest = b["foot_l"]
    rx, ry, rz, *r = b["foot_r"]
    return dict(b, kn_l=b["kn_l"] + 0.7 * min(0.0, b["pelvis"][4]), kg_l=1.0 - k, foot_l=(x, y + 0.02 * k, z + 0.034 * k, *rest), foot_r=(rx, ry, rz + 0.02 * k, *r))


def drawn_up(b, idle, k):
    """The right knee drawn up and out along the ground to push from."""
    x, y, z, pitch, out, yaw, toe = idle["foot_r"]
    return dict(b, foot_r=(x + 0.06 * k, y - 0.33 * k, z + 0.15 * k, pitch + 8.0 * k, out - 24.0 * k, yaw + 8.0 * k, toe), kn_r=idle["kn_r"] + 34.0 * k)


def corners(wid):
    """Points of the weapon's mesh in weapon space, thinned out."""
    root = WA.append_weapon(wid, f"{wid}_08m_probe")
    inv = root.matrix_world.inverted()
    pts = [inv @ o.matrix_world @ v.co for o in WA.tree_of(root) if o.type == "MESH" for v in list(o.data.vertices)[::7]]
    for o in list(WA.tree_of(root)):
        bpy.data.objects.remove(o)
    return pts


BARREL = []          # points along the barrel of the rifle on the back, in its own space; empty when it is in the hand


def barrel_room(rig):
    """(lowest point of the stowed barrel, its least distance to a thigh bone), metres."""
    if not BARREL:
        return 1.0, 1.0
    M_ = WA.stowed(rig, "medium")
    pts = [M_ @ p for p in BARREL]
    near = 1.0
    for s in "lr":
        a, b = rig.pose.bones[f"thigh_{s}"].head, rig.pose.bones[f"thigh_{s}"].tail
        for p in pts:
            t = max(0.0, min(1.0, (p - a).dot(b - a) / (b - a).length_squared))
            near = min(near, (p - a - t * (b - a)).length)
    return min(p.z for p in pts), near


def lay_down(rig, name, idle, W0, sup, elbow, pts):
    """The weapon lowered about the left elbow until it rests on the ground, the left hand still round it."""
    reach = rig.data.bones["lowerarm_l"].length
    lim = {"x": (-0.10, 0.10), "y": (-0.12, 0.12), "z": (-0.16, 0.05), "pitch": (-40, 25), "cant": (-90, 90), "yaw": (-25, 25)}
    unit = {"x": 0.004, "y": 0.004, "z": 0.004}
    place = lambda v: H.moved(W0, v["x"], v["y"], v["z"], pitch=v["pitch"], cant=v["cant"], yaw=v["yaw"])      # noqa: E731

    def cost(v):
        W = place(v)
        L = W @ sup
        low = min((W @ p).z for p in pts)
        H.pose(rig, dict(idle, at_l=elbow), None, L, None)
        return (400 * abs(low - 0.003) + 900 * abs((L.translation - elbow).length - reach) + 200 * max(0.0, 0.055 - L.translation.z)
                + 2.0 * H.overshoot(rig, ("upperarm_l", "lowerarm_l", "hand_l")) + 0.05 * (abs(v["pitch"]) + abs(v["cant"]) + abs(v["yaw"])) + 12 * (abs(v["x"]) + abs(v["y"])))
    v = stored(name, lambda: min((K.descend(cost, dict(x=0.0, y=0.0, z=-0.05, pitch=p, cant=c, yaw=0.0), lim, unit, rounds=8) for p in (-12.0, 0.0) for c in (-40.0, 0.0, 40.0)), key=lambda x: x[0])[1])
    W = place(v)
    C.log("weapon laid down", round(cost(v), 2), json.dumps({k: round(x, 3) for k, x in v.items()}), "lowest mm", round(min((W @ p).z for p in pts) * 1000))
    return W


def neutral(rig, b, L, at, bend=0.0):
    """Right hand at a point with the wrist straight (bent back by `bend` degrees): follows the forearm the arm ends up with."""
    B, P = rig.data.bones, rig.pose.bones
    rel = B["lowerarm_r"].matrix_local.inverted() @ B["hand_r"].matrix_local
    m = P["hand_r"].matrix.copy()
    for _ in range(3):
        m.translation = at
        H.pose(rig, b, None, L, m)
        m = P["lowerarm_r"].matrix @ rel @ Matrix.Rotation(math.radians(bend), 4, "X")
    m.translation = at
    H.pose(rig, b, None, L, m)
    return m


LIM = {"roll": (-34, 6), "twist": (-40, 34), "lean": (-14, 14), "ext": (-40, -8), "clav_r": (-10, 14), "clav_l": (-8, 14), "phi": (-20, 170), "neck_z": (-24, 24), "head_z": (-34, 34), "neck": (-14.5, 5), "head_x": (-14.5, 8)}
BODY = ("spine_01", "spine_02", "spine_03", "neck_01", "head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r")


def solve(rig, name, idle, L, elbow, mid, hand, look=V((0.0, -1.0, 0.05)), bend=0.0, up=0.0, eyes=0.12, level=None, knee=0.0):
    """Trunk, shoulders and head that keep the left elbow on its place, bring the right hand to hand() (a hand frame, or a point for
    a straight wrist) and look along `look`. up: how much a high right shoulder is worth; eyes: how much the look is;
    level: how far above the shoulder the right elbow should be, metres;
    knee: how far the right knee is drawn up then, for the room round the rifle on the back. mid: where the search starts and is drawn to."""
    P = rig.pose.bones
    px, py, pz, yaw, _ = idle["pelvis"]
    head0 = rig.data.bones["head"].matrix_local.to_3x3().inverted() @ V((0.0, -1.0, 0.0))
    look = look.normalized()

    def full(v):
        return dict(idle, pelvis=(px, py, pz + 0.001 * abs(v["roll"]), yaw, v["roll"]), gnd_l=0.0, gnd_r=0.0, phi_r=v["phi"], floor=1.0, at_l=elbow, **{k: x for k, x in v.items() if k not in ("roll", "phi")})

    def put(v):
        b = rolled_legs(drawn_up(full(v), idle, knee)) if BARREL else full(v)
        H.pose(rig, b, None, L)
        T = hand()
        if isinstance(T, Vector):
            T = neutral(rig, b, L, T, bend)
        else:
            H.pose(rig, b, None, L, T)
        return b, T

    def parts(v):
        _, T = put(v)
        return dict(elbow=(P["lowerarm_l"].head - elbow).length * 1000, left=(P["hand_l"].matrix.translation - L.translation).length * 1000, hand=(P["hand_r"].matrix.translation - T.translation).length * 1000,
                    wrist=WA.qangle(P["hand_r"].matrix, T), limits=H.overshoot(rig, BODY), look=math.degrees((P["head"].matrix.to_3x3() @ head0).angle(look)))

    def cost(v):
        p = parts(v)
        low = max(0.0, H.ELBOW_Z - P["lowerarm_r"].head.z)
        return (0.5 * p["elbow"] + 0.5 * p["left"] + 0.5 * p["hand"] + 0.5 * p["wrist"] + 1.5 * p["limits"] + eyes * p["look"] + 300 * low + 400 * max(0.0, 0.06 - barrel_room(rig)[0]) + 600 * max(0.0, 0.10 - barrel_room(rig)[1]) - 100 * up * P["upperarm_r"].head.z + (0.0 if level is None else 60 * abs(P["lowerarm_r"].head.z - P["upperarm_r"].head.z - level))
                + 0.05 * sum(abs(v[k] - start[k]) for k in LIM if k != "phi"))
    start = dict({k: idle[k] for k in ("twist", "lean", "ext", "clav_r", "clav_l", "neck_z", "head_z", "neck", "head_x")}, roll=0.0, phi=60.0)
    start.update(mid)
    v = stored(name, lambda: min((K.descend(cost, dict(start, phi=p), LIM, {"phi": 3.0}, rounds=6) for p in (start["phi"], start["phi"] + 60.0)), key=lambda x: x[0])[1])
    c = cost(v)
    out = {k: round(x, 1) for k, x in parts(v).items()}
    b, T = put(v)
    C.log("pose", name, round(c, 2), json.dumps(out), json.dumps({k: round(x, 1) for k, x in v.items()}), "shoulder", round(P["upperarm_r"].head.z, 3))
    b = {k: x for k, x in full(v).items() if k != "at_l"}
    return b, ("g", T.copy())


def throw_clip(rig, wpn, idle, W0, sup, name, tail, pts):
    P = rig.pose.bones
    H.pose(rig, idle, W0, W0 @ sup)
    elbow = P["lowerarm_l"].head.copy()
    W1 = lay_down(rig, "weapon" + tail, idle, W0, sup, elbow, pts)
    L1 = W1 @ sup
    sh = lambda: P["upperarm_r"].head.copy()                 # noqa: E731
    f = lambda n, *a, **kw: solve(rig, n + tail, *a, **kw)                # noqa: E731
    grab, g_hand = f("grab", idle, L1, elbow, dict(roll=-18.0, twist=-6.0, clav_r=6.0, phi=60.0), lambda: WA.grip_target(rig, WA.stowed(rig, "grenade")), look=V((-0.25, -1.0, -0.10)))
    ring = L1.translation + (V((-0.180, 0.085, 0.095)) if wpn.slot == "medium" else V((-0.185, 0.10, 0.105)))        # right of and behind the left thumb
    pin, p_hand = f("pin", idle, L1, elbow, dict(roll=-6.0, phi=60.0), lambda: ring, look=V((0.0, -1.0, -0.35)))
    pull, q_hand = f("pull", idle, L1, elbow, dict(roll=-14.0, twist=-10.0, phi=80.0), lambda: ring + V((-0.16, 0.07, 0.06)), look=V((0.0, -1.0, -0.05)))
    cock, c_hand = f("cock", idle, L1, elbow, dict(roll=-26.0, twist=-26.0, ext=-32.0, phi=110.0), lambda: sh() + V((-0.22, 0.18, 0.29)), bend=-15.0, up=0.3, eyes=0.4 if wpn.slot == "medium" else 0.7, level=0.06, knee=1.0)
    rel, r_hand = f("release", idle, L1, elbow, dict(roll=-10.0, twist=12.0, ext=-32.0, clav_r=8.0, phi=110.0), lambda: sh() + V((-0.10, -0.43, 0.36)), up=0.3, eyes=0.4, knee=0.8)
    foll, f_hand = f("follow", idle, L1, elbow, dict(roll=-5.0, twist=5.0, ext=idle["ext"], clav_r=8.0, phi=50.0), lambda: sh() + (V((-0.13, -0.40, -0.03)) if wpn.slot == "medium" else V((-0.17, -0.42, -0.01))), bend=0.0, up=0.4, eyes=0.3, knee=0.35)          # past the right side of the weapon
    hold = lambda b, r, l=2.2: dict(b, curl_r=r, curl_l=l)   # noqa: E731
    left, s_ = ("w", sup), ("g", L1)
    key = J.key
    away = dict(WA.mix(dict(idle, floor=1.0), grab, 0.45), curl_r=1.6, phi_r=45.0)
    H.pose(rig, away, None, L1)
    side = ("g", neutral(rig, away, L1, sh() + V((-0.15, -0.02, -0.22))))
    lift = dict(WA.mix(grab, pin, 0.45), phi_r=50.0)            # round the outside of the chest
    H.pose(rig, lift, None, L1)
    out = ("g", neutral(rig, lift, L1, sh() + V((-0.16, -0.04, -0.21))))
    grip = ("w", WA.ATTACH.inverted())
    base = dict(idle, floor=1.0)
    near = ("w", T3(V((-0.07, 0.03, 0.08))) @ WA.ATTACH.inverted())
    whip = dict(cock)                              # the hips and the trunk start first, the hand still behind
    px, py, pz, yaw, roll = cock["pelvis"]
    whip.update(pelvis=(px, py, pz, yaw, roll + 3.0), twist=cock["twist"] + 6.0)
    thru = WA.mix(rel, foll, 0.45 if wpn.slot == "medium" else 0.8)                           # the arm goes on forward and down, the chest still up
    H.pose(rig, thru, None, L1)
    t_hand = ("g", neutral(rig, thru, L1, sh() + V((-0.13, -0.49, 0.10)), 5.0))
    land = dict(foll, head_x=foll["head_x"] + 1.5)
    up = lambda b, k: drawn_up(b, idle, k)                   # noqa: E731
    keys = [key(0.00, base, W0, left), key(0.24, dict(WA.mix(base, grab, 0.22), curl_r=2.4), H.moved(W1, dz=0.010), left), key(0.30, dict(WA.mix(base, grab, 0.30), curl_r=2.0), W1, left), key(0.46, away, W1, left, side), key(0.62, hold(grab, 1.4), W1, left, g_hand), key(0.72, hold(grab, 2.7), W1, left, g_hand),
            key(0.86, hold(lift, 2.7), W1, left, out), key(1.02, hold(pin, 2.7, 1.9), W1, left, p_hand), key(1.10, hold(pin, 2.7, 2.6), W1, left, p_hand), key(1.24, hold(up(pull, 0.45), 2.7, 2.6), W1, left, q_hand),
            key(1.48, hold(up(cock, 1.0), 2.7), W1, left, c_hand), key(1.57, hold(up(whip, 1.0), 2.7), W1, left, c_hand), key(1.70, hold(up(rel, 0.8), 1.6), W1, left, r_hand), key(1.84, hold(up(thru, 0.6), 1.0), W1, left, t_hand),
            key(2.08, hold(up(land, 0.35), 1.6), W1, left, f_hand), key(2.26, dict(up(WA.mix(base, foll, 0.35), 0.12), curl_r=1.6), W1, left, near), key(2.40, base, W1, left, grip),
            key(2.70, base, W0, left), key(2.80, base, W0, left)]
    c = Throw(name, keys, markers=[("attach_hand_l", T_LEFT), ("grenade_spawn", T_SPAWN), ("grenade_pin", T_PIN), ("grenade_release", T_RELEASE), ("attach_grip", T_GRIP)],
              meta={"note": f"from and to prone_idle{tail}'s first pose; the weapon stays in the left hand meanwhile",
                    "alsoWith": ["weapon.grenade_generic"] + (["weapon.grenadier_generic"] if wpn.slot == "medium" else [])})
    c.elbow, c.rig, c.wpn = elbow, rig, wpn
    act = bpy.data.actions["prone_idle" + tail]
    A.play(rig, act, act.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    c.join_in = c.join_out = A.capture(rig, A.deform_names(rig))
    A.stop(rig)
    B = rig.data.bones
    root_l = B["hand_l"].matrix_local.inverted() @ B["socket_hand_l"].matrix_local
    return c.dress(by_left=(T_LEFT, T_GRIP, sup @ root_l))


class Props(D.Props):
    """The stowed loadout; the weapon in the right hand, or in the left between the two markers; the grenade from spawn to release."""

    def set(self, clip, f):
        self.place(None, f)
        t, mk, slot = f / FPS, dict(clip.markers), clip.wpn.slot
        for _, r in self.stow[slot]:
            WA.show(r, False)
        for r in self.hand.values():
            WA.show(r, False)
        gun, nade = self.hand[slot], self.hand["grenade"]
        WA.show(gun, True)
        right = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH
        by = clip.by_left
        gun.matrix_world = WA.socket_world(self.rig, "socket_hand_l") @ by[2].inverted() if by[0] - 1e-6 <= t < by[1] - 1e-6 else right
        for sk, r in self.stow["grenade"]:
            WA.show(r, not (sk == WA.STOW["grenade"] and t >= mk["grenade_spawn"] - 1e-6))
        held = mk["grenade_spawn"] - 1e-6 <= t <= mk["grenade_release"] + 1e-6
        WA.show(nade, held)
        nade.matrix_world = right
        bpy.context.view_layer.update()

    def reset(self, clip):
        pass


def in_weapon(rig, objs, weapon):
    """How many of the right hand's faces cross the weapon's, as the scene stands."""
    dg, hand, gun = bpy.context.evaluated_depsgraph_get(), ([], []), ([], [])
    part = [b.name for b in rig.data.bones if b.name == "hand_r" or (b.parent and "hand_r" in [q.name for q in b.parent_recursive])]
    for src, (vs, fs), whole in [(o, hand, False) for o in objs] + [(o, gun, True) for o in weapon]:
        if src.type != "MESH" or src.hide_render:
            continue
        near = {g.index for g in src.vertex_groups if g.name in part}
        if not whole and not near:
            continue
        ev = src.evaluated_get(dg)
        me = ev.to_mesh()
        n = len(vs)
        vs += [ev.matrix_world @ v.co for v in me.vertices]
        keep = [whole or sum(g.weight for g in v.groups if g.group in near) > 0.5 for v in me.vertices]
        fs += [[n + i for i in q.vertices] for q in me.polygons if all(keep[i] for i in q.vertices)]
        ev.to_mesh_clear()
    return len({a for a, _ in BVHTree.FromPolygons(*hand).overlap(BVHTree.FromPolygons(*gun))})


def main():
    C.load_stage("08l_tools")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)
    body = WA.Body(rig)
    crouch_pz = json.loads((C.RENDERS / "08d_motion_report.json").read_text())["solve"]["crouch_pelvis_drop_m"]
    clips = []
    with C.rig_only():
        H.solve_aim = J.remember(H.solve_aim)
        for slot, tail, mod in (("medium", "", H), ("light", "_light", K)):
            name = "grenade_throw_prone" + tail
            if only and name not in only:
                continue
            wpn = WA.Weapon(WA.LOADOUT[slot])
            wpn.slot = slot
            BARREL.clear()
            if slot == "light":
                rifle = corners(WA.LOADOUT["medium"])
                tip = max(rifle, key=lambda p: p.length)
                BARREL.extend(tip * k for k in (1.0, 0.85, 0.7))
                C.log("barrel tip", [round(x, 3) for x in tip])
            idle, W0, L0 = next(c for c in mod.define(rig, body, wpn, names, crouch_pz)[0] if c.name == "prone_idle" + tail).at(0.0)
            clips.append(throw_clip(rig, wpn, idle, W0, W0.inverted() @ L0, name, tail, corners(WA.LOADOUT[slot])))
            clips[-1].barrel = list(BARREL)
    props = Props(rig)
    report, acts = {"stage": "08m_prone_throw", "pass": PASS, "fps": FPS, "clips": {}}, {}
    for clip in clips:
        frames, miss, slide = [], {"l": 0.0, "r": 0.0}, 0.0
        BARREL[:] = clip.barrel
        room = {}
        with C.rig_only():
            for f in range(clip.N + 1):
                _, W, L = clip.pose(rig, f)
                P = rig.pose.bones
                for s, T in (("r", clip.right_target or WA.grip_target(rig, W)), ("l", L)):
                    e = (P[f"hand_{s}"].matrix.translation - T.translation).length * 1000
                    if e > miss[s]:
                        miss[s], miss[f"{s}_at"] = round(e, 1), f
                slide = max(slide, (P["lowerarm_l"].head - clip.elbow).length * 1000)
                room[f] = [round(x * 1000) for x in barrel_room(rig)]
                frames.append(A.capture(rig, names))
        H.blend_joins(rig, clip, frames, names)
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        A.play(rig, act, slot)
        low, crossed = [], {}
        for f in range(0, clip.N + 1, 2):
            bpy.context.scene.frame_set(f)
            props.set(clip, f)
            low.append((round(M.lowest_z([o for o in WA.tree_of(props.hand[clip.wpn.slot]) if o.type == "MESH" and not o.hide_render]) * 1000), f))
            if T_LEFT + 0.1 < f / FPS < T_GRIP - 0.1:
                n = in_weapon(rig, objs, WA.tree_of(props.hand[clip.wpn.slot]))
                if n:
                    crossed[f] = n
        A.stop(rig)
        out.update(stowed_barrel_mm={"lowest": min((v[0], f) for f, v in room.items()), "to_thigh": min((v[1], f) for f, v in room.items()), "to_thigh_at_start": room[0][1], "to_thigh_each": [v[1] for v in room.values()][30:70]}, right_hand_faces_in_weapon=crossed, weapon_lowest_mm_at=min(low), left_elbow_slide_mm=round(slide, 1), hand_target_miss_mm=miss, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=dict(clip.meta, pairedWith=clip.wpn.id))
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("meta", "markers", "additive", "loop")}))
    path = C.RENDERS / "08m_prone_throw_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08m_prone_throw_report", report)
    for o in [o for o in bpy.data.objects if ":" in o.name] if not only else []:
        o.hide_render = True
    if not only:
        C.save_stage("08m_prone_throw")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    J.PASS = PASS
    for name, (clip, act, slot) in acts.items():
        fr = sorted({int(round(k.t * FPS)) for k in clip.keys})
        for view in os.environ.get("LOOK", "right,left,three_quarter_high").split(","):
            J.strip(rig, act, slot, props, clip, fr, view, (560, 420), (-0.05, 1.15) if view != "three_quarter_high" else (-0.35, 1.30), -0.35)


if __name__ == "__main__":
    main()
