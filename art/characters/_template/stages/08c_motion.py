"""Stage 08c: turn, jump / fall / land, downed and additive hit reactions (Phase D).

    npm run char -- <character> --stage 08c
    NO_RENDER=1 ...   skip the review renders;  ONLY=turn_l_90,downed ...   build only these (for
    iteration: merges into the report and does not save the stage; run all clips before 09)

Loads 08b_weapon_anim (idle, walk, run and the loadout clips) and adds the remaining clips of
ASSET_PIPELINE_IMPLEMENTATION.md step 4:

- turn_l_90, turn_r_90: in place, two steps; the pelvis ends turned 90 deg and the manifest
  records turnDeg, so the game turns the entity when the clip ends (root carries no motion).
- jump_start, fall (loop), land: in place; jump_start ends at take-off in the fall pose, land
  starts at foot contact and settles into the relaxed stance. The game moves the entity in the air.
- downed: knees buckle, the body drops to its knees and falls forward onto its front; the last
  frame holds. The pose is built upright and then turned about the knees as one piece, with the
  lowest point of the meshes kept on the floor.
- hit_head, hit_torso, hit_arm_l, hit_arm_r: additive (reference frame 0), upper body only, so
  they play on top of idle, walk, run or a held weapon pose and return to zero.

Method: keys of body parameters (as in 08b) plus per-key foot frames, eased between keys; a
stepping foot rises on an arc. Captured on the deform bones and baked as in 08.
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
import heft as H  # noqa: E402
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")

PASS = "08c-5"
FPS = 30
SIDES = (("l", 1), ("r", -1))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# Body parameters: 08b's RELAX plus arms (adduction from the rest A-pose, forward flex, true elbow
# angle, pronation) and a whole-body turn G = (rx, ry, rz deg, tx, ty, tz) about PIVOT.
HANG = {"l": (31.0, 7.0, 16.0, 20.0), "r": (28.0, 3.0, 11.0, 20.0)}
BASE = dict(WA.RELAX, arm_l=HANG["l"], arm_r=HANG["r"], curl=1.1, G=(0.0, 0.0, 0.0, 0.0, 0.0, 0.0), ik_l=0.0, ik_r=0.0)
# The stand every one-shot starts from and returns to: idle's first pose (08_anim.pose_idle at frame 0)
# in these parameters, so the clips join idle without a pop (scripts/blend-check.ts).
STAND = dict(BASE, breath=0.0, pelvis=(-0.060, 0.012, -0.012, -5.0, -7.0), twist=3.0, flex=6.0, lean=7.0,
             neck=2.0, neck_y=-2.0, head_x=-5.0, head_y=-4.0, head_z=8.0, clav_l=-3.0, clav_r=-3.0)
PIVOT = Vector()


def mix(a, b, e):
    out = {}
    for k in a:
        va, vb = a[k], b.get(k, a[k])
        out[k] = tuple(x + (y - x) * e for x, y in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * e
    return out


def smooth(e):
    return e * e * (3 - 2 * e)


# ------------------------------------------------------------------ feet
# A foot is a spec, blended by its parameters so a planted pivot stays put:
#   ("std", (dx, dy, yaw, lift, pitch, orbit)): ball pivot at its rest place offset (dx outward,
#       dy backward), turned `orbit` deg about the origin, `lift` up; yaw (toe-out) and pitch
#       (+ toe up) about the ball. With the heel up on the floor the toes bend back flat.
#   ("ankle", (x, y, z, pitch, toe)): ankle placed at (x, y, z), foot pitched about the ankle,
#       toes bent `toe` deg (kneeling, toes tucked).
def std(dx=0.0, dy=0.0, yaw=8.0, lift=0.0, pitch=0.0, orbit=0.0):
    return ("std", (dx, dy, yaw, lift, pitch, orbit))


def foot_matrix(s, spec, extra_lift=0.0):
    sx = 1 if s == "l" else -1
    foot = A.FEET[s]
    kind, v = spec
    if kind == "matrix":
        M, toe = v
        return Matrix.Translation(Vector((0, 0, extra_lift))) @ M, toe
    if kind == "std":
        dx, dy, yaw, lift, pitch, orbit = v
        b = Quaternion(Z, math.radians(orbit)) @ (foot.ball + Vector((sx * dx, dy, 0.0))) + Vector((0, 0, lift + extra_lift))
        toe = -pitch if (pitch < 0 and lift + extra_lift < 0.02) else 0.0
        return foot.matrix(foot.ball, b, pitch, sx * yaw + orbit), toe
    x, y, z, pitch, toe = v
    r = Quaternion(X, math.radians(-pitch)).to_matrix().to_4x4()
    return Matrix.Translation(Vector((x, y, z + extra_lift))) @ r @ Matrix.Translation(-foot.ankle) @ foot.M0, toe


def idle_feet(**kw):
    """idle's planted feet as "std" specs (08_anim.IDLE_FEET turns about the heel, a spec about the
    ball); kw replaces pitch or lift, and adds to dx and dy."""
    out = {}
    for s, sx in SIDES:
        F = A.FEET[s]
        ax, dy, yaw = A.IDLE_FEET[s]
        heel = F.heel + Vector((-sx * (abs(F.ankle.x) - ax), dy, 0.0))
        off = heel + Quaternion(Z, math.radians(sx * yaw)) @ (F.ball - F.heel) - F.ball
        out[s] = std(dx=sx * off.x + kw.get("dx", 0.0), dy=off.y + kw.get("dy", 0.0), yaw=yaw,
                     lift=kw.get("lift", 0.0), pitch=kw.get("pitch", 0.0), orbit=kw.get("orbit", 0.0))
    return out


def blend_spec(s, a, b, e):
    if a[0] == b[0] and a[0] != "matrix":
        return (a[0], tuple(x + (y - x) * e for x, y in zip(a[1], b[1])))
    (ma, ta), (mb, tb) = foot_matrix(s, a), foot_matrix(s, b)    # different kinds: blend the frames
    la, ra, _ = ma.decompose()
    lb, rb, _ = mb.decompose()
    return ("matrix", (Matrix.LocRotScale(la.lerp(lb, e), ra.slerp(rb, e), None), ta + (tb - ta) * e))


# ------------------------------------------------------------------ pose
def weighted(clip, ts, body, t, kw):
    """The keyed body plus the inertia of its parts (heft); solved once for the current keys."""
    bodies = [k.body for k in clip.keys]
    sig = repr(bodies)
    if getattr(clip, "_heft_sig", None) != sig:
        clip._heft_sig = sig
        clip._heft = H.body_tracks(lambda x: MC.params(ts, bodies, x, MC.segment(ts, x), **kw), ts[-1], clip.loop)
    return H.body_with(clip._heft, body, t, H.ends(t, ts[-1], clip.loop))


def keyed(clip, t):
    """Body, feet and step lifts of a keyed clip at time t. The values flow through the keys
    (motion_curves) instead of stopping at each one; a foot whose keys are of different kinds is
    blended as a frame, eased."""
    ks = clip.keys
    ts = [k.t for k in ks]
    i = MC.segment(ts, t)
    k0, k1 = ks[i], ks[i + 1]
    u = min(1.0, max(0.0, (t - k0.t) / max(1e-6, k1.t - k0.t)))
    kw = dict(loop=clip.loop, open_ends=getattr(clip, "v", None) is not None)
    body = MC.params(ts, [k.body for k in ks], t, i, **kw)
    if not clip.additive and clip.floor_from is None and getattr(clip, "guard", True):
        body = weighted(clip, ts, body, t, kw)
    feet = {}
    for s, _ in SIDES:
        a, b = k0.feet[s], k1.feet[s]
        if a[0] == b[0] and a[0] != "matrix":
            lo = i                                       # run of keys of the same kind round this segment
            while lo > 0 and ks[lo - 1].feet[s][0] == a[0]:
                lo -= 1
            hi = i + 1
            while hi < len(ks) - 1 and ks[hi + 1].feet[s][0] == a[0]:
                hi += 1
            whole = lo == 0 and hi == len(ks) - 1
            run = ks[lo:hi + 1]
            feet[s] = (a[0], MC.tuple_track([k.t for k in run], [k.feet[s][1] for k in run], t, i - lo,
                                            loop=kw["loop"] and whole, open_ends=kw["open_ends"] and whole))
        else:
            feet[s] = blend_spec(s, a, b, smooth(u))
    lifts = {s: k1.arc.get(s, 0.0) * math.sin(math.pi * u) for s, _ in SIDES}      # stepping foot: up and over
    return body, feet, lifts


def pose(rig, b, feet, lifts=None, hands=None):
    """Pose the body from parameters b and foot specs feet {side: spec} (standing frame), then
    turn the whole body by G about PIVOT."""
    R.reset_pose(rig)
    P = rig.pose.bones
    toes = {}
    # face: the way the body faces (deg, + to its left). Everything but the feet is in the body's own
    # frame, so a turned body keeps its lean and arm hang; the feet are given in the start frame.
    face = Quaternion(Z, math.radians(b.get("face", 0.0))).to_matrix().to_4x4()
    for s, _ in SIDES:
        Mf, toes[s] = foot_matrix(s, feet[s], (lifts or {}).get(s, 0.0))
        P[f"ctrl_foot_ik_{s}"].matrix = face.inverted() @ Mf
    bpy.context.view_layer.update()
    for s, _ in SIDES:
        if toes[s] > 0.1:
            R.rotate(rig, f"ball_{s}", -X, min(toes[s], 70.0))
    px, py, pz, yaw, roll = b["pelvis"]
    R.move_to(rig, "pelvis", pos=P["pelvis"].matrix.translation + Vector((px, py, pz)),
              rot=Quaternion(Z, math.radians(yaw)) @ Quaternion(Y, math.radians(roll)) @ Quaternion(X, math.radians(b["hinge"])))
    for n, k in (("spine_01", 0.3), ("spine_02", 0.35), ("spine_03", 0.35)):
        R.rotate(rig, n, Z, b["twist"] * k)
        R.rotate(rig, n, X, b["flex"] * k)
        R.rotate(rig, n, Y, b["lean"] * k)
    R.rotate(rig, "clavicle_r", Y, b["clav_r"])
    R.rotate(rig, "clavicle_l", -Y, b["clav_l"])
    R.rotate(rig, "neck_01", X, b["neck"])
    R.rotate(rig, "neck_01", Y, b["neck_y"])
    R.rotate(rig, "head", X, b["head_x"])
    R.rotate(rig, "head", Y, b["head_y"])
    R.rotate(rig, "head", Z, b["head_z"])
    for s, sx in SIDES:
        ab, fl, el, pr = b[f"arm_{s}"]
        R.rotate(rig, f"upperarm_{s}", -sx * Y, -ab)
        A.arm_swing(rig, s, fl, el)
        dl = R.bdir(rig, f"lowerarm_{s}")
        R.rotate(rig, f"hand_{s}", dl, -sx * pr)
    A.relax_hands(rig, b["curl"])
    bpy.context.view_layer.update()
    for s, sx in SIDES:                              # hand IK onto a fixture (vault plant), blended by ik_<s>
        w, T = b.get(f"ik_{s}", 0.0), (hands or {}).get(s)
        if T is not None and w > 1e-3:
            sh = P[f"upperarm_{s}"].head
            R.move_to(rig, f"ctrl_elbow_pole_{s}", pos=sh + Vector((sx * 0.45, 0.40, -0.20)))
            rig[f"ik_arm_{s}"] = min(1.0, w)
            P[f"ctrl_hand_ik_{s}"].matrix = T
            bpy.context.view_layer.update()
    A.place_poles(rig, A.FEET)
    rx, ry, rz, tx, ty, tz = b["G"]
    if any(abs(v) > 1e-6 for v in b["G"]) or abs(b.get("face", 0.0)) > 1e-6:
        G = face @ (Matrix.Translation(PIVOT + Vector((tx, ty, tz))) @
             (Quaternion(Z, math.radians(rz)) @ Quaternion(Y, math.radians(ry)) @ Quaternion(X, math.radians(rx))).to_matrix().to_4x4()
             @ Matrix.Translation(-PIVOT))
        mats = {n: P[n].matrix.copy() for n in ["pelvis"] + [f"ctrl_foot_ik_{s}" for s, _ in SIDES] +
                [f"ctrl_knee_pole_{s}" for s, _ in SIDES]}
        for n, m in mats.items():
            P[n].matrix = G @ m
            bpy.context.view_layer.update()
    bpy.context.view_layer.update()


class Key:
    def __init__(self, t, body, feet, arc=None):
        self.t, self.body, self.feet, self.arc = t, body, feet, arc or {}


class Clip:
    def __init__(self, name, keys, loop=False, additive=False, meta=None, markers=None, floor_from=None, hands=None,
                 fixture=None):
        self.name, self.keys, self.loop, self.additive = name, keys, loop, additive
        self.hands = hands or {}               # hand IK targets {side: matrix} for keys with ik_<side> > 0
        self.fixture = fixture                 # (min, max) corners of a box the meshes must stay out of
        self.floor_from = floor_from          # from this time on, lift whole frames clear of the floor
        self.meta, self.markers = meta or {}, markers or []
        self.N = int(round(keys[-1].t * FPS))

    def pose(self, rig, f, lift=0.0):
        t = f / FPS
        ks = self.keys
        up = (lambda b: b) if not lift else (lambda b: dict(b, G=tuple(b["G"][:5]) + (b["G"][5] + lift,)))
        if t <= ks[0].t:
            pose(rig, up(ks[0].body), ks[0].feet, None, self.hands)
            return
        if t < ks[-1].t - 1e-9:
            body, feet, lifts = keyed(self, t)
            pose(rig, up(body), feet, lifts, self.hands)
            return
        pose(rig, up(ks[-1].body), ks[-1].feet, None, self.hands)


# ------------------------------------------------------------------ measurement
def mesh_objects():
    return [o for c in ("game_low", "gear_low") for o in bpy.data.collections[c].objects
            if o.type == "MESH" and not o.hide_render]


def lowest_z(objs, step=1, who=None):
    dg = bpy.context.evaluated_depsgraph_get()
    lo = 1e9
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world
        vs = me.vertices
        for i in range(0, len(vs), step):
            z = (mw @ vs[i].co).z
            if z < lo:
                lo = z
                if who is not None:
                    who[:] = [o.name, round(z * 1000, 1)] + ([round(v, 3) for v in (mw @ vs[i].co)] if os.environ.get("FLOORDBG") else [])
        e.to_mesh_clear()
    return lo


def box_penetration(objs, lo, hi, step=2):
    """Deepest mesh vertex inside the box (lo, hi corners), in metres (0 if none)."""
    dg = bpy.context.evaluated_depsgraph_get()
    deep, who, at = 0.0, None, None
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world
        vs = me.vertices
        for i in range(0, len(vs), step):
            p = mw @ vs[i].co
            if lo.x < p.x < hi.x and lo.y < p.y < hi.y and lo.z < p.z < hi.z:
                d = min(p.x - lo.x, hi.x - p.x, p.y - lo.y, hi.y - p.y, p.z - lo.z, hi.z - p.z)
                if d > deep:
                    deep, who, at = d, o.name, p.copy()
        e.to_mesh_clear()
    if os.environ.get("FIXDBG") and at is not None:
        print("FIXAT", who, tuple(round(c, 3) for c in at))
    return deep, who


def floor_key(rig, key, objs):
    """Lift the key's whole-body turn so its lowest mesh point rests on the floor."""
    pose(rig, key.body, key.feet)
    w = []
    lo = lowest_z(objs, 2, w)
    if os.environ.get("FLOORDBG"):
        print("FLOORKEY", key.t, w)
    rx, ry, rz, tx, ty, tz = key.body["G"]
    key.body = dict(key.body, G=(rx, ry, rz, tx, ty, tz - lo))
    return round(lo * 1000, 1)


def check(rig, clip, act, slot, objs, limits, orders):
    """Joint limits, floor penetration, planted-foot slide (feet within 1 cm of the floor in two
    frames running), on the baked action."""
    A.play(rig, act, slot)
    P, B = rig.pose.bones, rig.data.bones
    viol, floor, slide, low_at = {}, 0.0, [0.0, None], None
    fix = [0.0, None, None]
    prev = {}
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        for n, lim in limits.items():
            a = R.local_angles(rig, n, orders[n], lim)
            for k in range(3):
                over = max(lim[k][0] - a[k], a[k] - lim[k][1], 0.0)
                if over > 1.5:
                    viol[n] = max(viol.get(n, 0.0), round(over, 1))
        if clip.fixture is not None:
            d, nm = box_penetration(objs, *clip.fixture)
            if os.environ.get("FIXDBG") and d > 0:
                print("FIXDBG", f, round(d * 1000, 1), nm)
            if d > fix[0]:
                fix = [d, f, nm]
        if f % 3 == 0 or f == clip.N:
            who = []
            z = lowest_z(objs, 4, who)
            if z < floor:
                floor, low_at = z, [f] + who
        for s, _ in SIDES:
            M = P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted()
            pts = {k: M @ getattr(A.FEET[s], k) for k in ("heel", "ball")}
            for k, p in pts.items():
                q = prev.get((s, k))
                if q is not None and p.z < 0.01 and q.z < 0.01:
                    d = (p - q).xy.length        # horizontal: a foot settling flat onto the floor is not a slide
                    if d > slide[0]:
                        slide = [d, [s, k, f]]
                prev[(s, k)] = p
    A.stop(rig)
    return {"frames": clip.N, "seconds": round(clip.N / FPS, 2), "loop": clip.loop, "additive": clip.additive,
            "limit_overshoot_deg": viol, "floor_penetration_mm": round(min(0.0, floor) * 1000, 1), "lowest_at": low_at,
            "planted_slide_mm_per_frame": round(slide[0] * 1000, 2), "planted_slide_at": slide[1],
            **({"fixture_penetration_mm": round(fix[0] * 1000, 1), "fixture_penetration_at": fix[1:]}
               if clip.fixture is not None else {})}


# ------------------------------------------------------------------ clips
def stand_feet(**kw):
    return {s: std(**kw) for s, _ in SIDES}


def turn_clip(rig, side):
    """In-place 90 deg turn: look, open the lead foot, pivot the trail foot on its ball, bring it
    round; the pelvis ends turned. side 'l' turns to the character's left (+90 about Z)."""
    sg = 1 if side == "l" else -1
    lead, trail = ("l", "r") if side == "l" else ("r", "l")
    sx = {"l": 1, "r": -1}
    ang = 90.0 * sg

    home = idle_feet()

    def f(s, orbit, yaw_extra=0.0, pitch=0.0):
        dx, dy, yaw = home[s][1][:3]
        return std(dx=dx, dy=dy, orbit=orbit, yaw=yaw + sx[s] * yaw_extra, pitch=pitch)
    # The weight goes onto the foot that stays (idle already stands on the right one), the eyes and
    # head lead, the trunk follows, and the body settles back onto the right leg at the end.
    on = {"l": 0.030, "r": -0.050}                       # pelvis over that foot
    st = STAND["pelvis"]
    look = dict(STAND, face=3.0 * sg, head_z=8.0 + 24.0 * sg, neck_y=0.0, twist=3.0 + 7.0 * sg,
                pelvis=(on[trail] * 1.1, 0.0, -0.016, st[3], -3.0 if trail == "r" else 3.0), lean=3.0 if trail == "r" else -3.0)
    mid = dict(STAND, face=60.0 * sg, head_z=16.0 * sg, twist=8.0 * sg, pelvis=(0.0, -0.005, -0.028, 0.0, 0.0), lean=0.0,
               arm_l=(29.0, 7.0 + 8.0 * sg, 20.0, 20.0), arm_r=(27.0, 3.0 - 8.0 * sg, 16.0, 20.0))
    end = dict(STAND, face=ang, head_z=6.0, twist=1.0, pelvis=(on[lead] * 0.7, 0.004, -0.018, -2.0, 2.0 if lead == "l" else -4.0),
               lean=1.0 if lead == "l" else 4.0)
    k0 = {s: f(s, 0.0) for s, _ in SIDES}
    k1 = {lead: f(lead, ang), trail: f(trail, 0.0, 28.0 * sg, pitch=-14.0)}   # trail pivots on its ball toward the turn
    k2 = {lead: f(lead, ang), trail: f(trail, ang)}
    keys = [Key(0.0, STAND, k0),
            Key(0.15, look, k0),
            Key(0.50, mid, k1, arc={lead: 0.07}),
            Key(0.85, end, k2, arc={trail: 0.06}),
            Key(1.10, dict(STAND, face=ang), k2)]
    name = f"turn_{side}_90"
    return Clip(name, keys, meta={"turnDeg": ang}, markers=[(f"foot_{lead}_down", 0.50), (f"foot_{trail}_down", 0.85)])


def jump_clips():
    """Jump, fall and land over idle's planted feet, so nothing slides at either end. In the air the
    legs are split (left forward and up, right trailing) and the arms balance out to the sides."""
    st = STAND
    # Deep knees: the boots stop the ankle at about 15 deg, so the rear heel comes up.
    def low(front, rear):
        return {"l": idle_feet(pitch=front)["l"], "r": idle_feet(pitch=rear)["r"]}
    crouch = dict(st, pelvis=(-0.010, 0.075, -0.155, -2.0, -1.0), hinge=26.0, flex=10.0, lean=1.0, twist=1.0, head_x=-20.0, neck=-6.0,
                  head_y=0.0, head_z=2.0, arm_l=(24.0, -42.0, 24.0, 20.0), arm_r=(22.0, -46.0, 26.0, 20.0))
    # Take-off (08d review): legs straight (knees <= 10 deg), ankles plantarflexed, arms driving up.
    push = dict(st, pelvis=(-0.005, -0.020, 0.078, 0.0, 0.0), hinge=2.0, flex=0.0, lean=0.0, twist=-2.0, head_x=-8.0, head_y=0.0,
                head_z=0.0, arm_l=(14.0, 66.0, 48.0, 20.0), arm_r=(12.0, 58.0, 52.0, 20.0))
    air = dict(st, pelvis=(0.0, 0.02, 0.06, 0.0, 0.0), hinge=9.0, flex=8.0, lean=0.0, twist=-6.0, head_x=-4.0, neck=4.0, head_y=0.0,
               head_z=4.0, arm_l=(-20.0, 20.0, 40.0, 20.0), arm_r=(-24.0, 2.0, 36.0, 20.0))
    tuck = {"l": std(dx=0.02, dy=-0.10, lift=0.19, pitch=-16.0), "r": std(dx=0.02, dy=0.17, lift=0.10, pitch=-34.0)}
    jump = Clip("jump_start", [Key(0.0, st, idle_feet()), Key(0.25, crouch, low(-10.0, -20.0)),
                               Key(0.40, push, idle_feet(pitch=-32.0)), Key(0.50, air, tuck)], markers=[("takeoff", 0.40)],
                meta={"note": "ends at take-off in the fall pose"})
    air2 = dict(air, arm_l=(-32.0, 4.0, 30.0, 20.0), arm_r=(-12.0, 22.0, 50.0, 20.0), head_x=0.0, twist=-11.0, lean=4.0)
    air3 = dict(air, arm_l=(-8.0, 34.0, 54.0, 20.0), arm_r=(-36.0, -14.0, 28.0, 20.0), head_x=2.0, twist=-1.0, lean=-4.0)
    tuck2 = {"l": std(dx=0.04, dy=-0.02, lift=0.13, pitch=-20.0), "r": std(dx=0.03, dy=0.22, lift=0.17, pitch=-40.0)}
    tuck3 = {"l": std(dx=0.02, dy=-0.17, lift=0.24, pitch=-10.0), "r": std(dx=0.04, dy=0.10, lift=0.06, pitch=-26.0)}
    fall = Clip("fall", [Key(0.0, air, tuck), Key(0.25, air2, tuck2), Key(0.55, air3, tuck3), Key(0.80, air, tuck)], loop=True,
                meta={"note": "airborne loop; the game moves the entity"})
    touch = dict(st, pelvis=(0.0, 0.015, -0.035, -1.0, 0.0), hinge=8.0, flex=6.0, lean=0.0, twist=-3.0, head_x=4.0, head_y=0.0, head_z=2.0,
                 arm_l=(-20.0, 18.0, 40.0, 20.0), arm_r=(-24.0, 6.0, 38.0, 20.0))     # arms out to the sides for balance
    absorb = dict(st, pelvis=(-0.010, 0.105, -0.245, -2.0, -1.0), hinge=32.0, flex=13.0, lean=1.0, twist=1.0, head_x=-26.0, neck=-8.0,
                  head_y=0.0, head_z=2.0, arm_l=(-6.0, 40.0, 44.0, 10.0), arm_r=(-10.0, 26.0, 48.0, 10.0))      # arms out in front of the knees; eyes up
    rise = dict(st, pelvis=(-0.035, 0.036, -0.085, -4.0, -4.0), hinge=12.0, flex=9.0, lean=4.5, head_x=-6.0,
                arm_l=(27.0, 12.0, 24.0, 20.0), arm_r=(24.0, 6.0, 20.0, 20.0))
    land = Clip("land", [Key(0.0, touch, idle_feet(pitch=-18.0)), Key(0.13, absorb, low(-16.0, -34.0)),
                         Key(0.38, rise, low(0.0, -9.0)), Key(0.70, st, idle_feet())],
                markers=[("foot_l_down", 0.0), ("foot_r_down", 0.0)], meta={"note": "starts at foot contact"})
    return [jump, fall, land]


LIE_RX = float(os.environ.get("LIE_RX", "84"))   # < 90: the plate carrier props the chest up while the knees rest on the floor


def downed_clip(rig, objs):
    """Hit, knees buckle, drop to the knees, fall forward onto the front; holds the last frame."""
    global PIVOT
    B = rig.data.bones
    Lt = (B["thigh_l"].tail_local - B["thigh_l"].head_local).length
    Lc = (B["calf_l"].tail_local - B["calf_l"].head_local).length
    hip_z = B["thigh_l"].head_local.z
    stand = STAND
    buckle = dict(BASE, breath=0.0, pelvis=(0.0, 0.05, -0.13, 0.0, 0.0), hinge=12.0, flex=16.0, neck=10.0, head_x=14.0, twist=-9.0, lean=-7.0, head_y=-6.0,
                  arm_l=(24.0, 26.0, 40.0, 20.0), arm_r=(29.0, -4.0, 16.0, 20.0))
    # Kneeling: thighs near vertical, shins flat behind, toes down; knees just ahead of the hips.
    knee_y, knee_z = -0.04, 0.07
    drop = (knee_z + Lt * 0.97) - hip_z
    kneel = dict(BASE, breath=0.0, pelvis=(0.0, 0.0, drop, 0.0, 0.0), hinge=16.0, flex=24.0, neck=14.0, head_x=20.0,
                 arm_l=(26.0, 22.0, 22.0, 20.0), arm_r=(24.0, 18.0, 22.0, 20.0))
    # Toes tucked: the ball straight under the ankle, the toes bent flat on the floor.
    fl = A.FEET["l"]
    d = (fl.ball - fl.ankle)
    tilt = math.degrees(math.atan2(-d.z, -d.y))            # ball below the ankle line at rest
    kp = -(90.0 - tilt)
    kfeet = {s: ("ankle", (A.FEET[s].ankle.x, knee_y + Lc * 0.99, d.length + 0.045, kp, 90.0 - tilt)) for s, _ in SIDES}
    PIVOT = Vector((0.0, knee_y, 0.0))
    brace = dict(kneel, flex=18.0, hinge=10.0, head_x=8.0, neck=6.0,
                 arm_l=(18.0, 70.0, 30.0, 30.0), arm_r=(16.0, 62.0, 34.0, 30.0), G=(40.0, 0.0, 0.0, 0.0, 0.0, 0.0))
    # Lying on the front: legs out (in the upright frame: feet under the hips, a little back),
    # the right arm out past the head, the left along the body, face turned to the left.
    lie = dict(BASE, breath=0.0, pelvis=(0.0, 0.02, -0.02, 0.0, 0.0), hinge=-4.0, flex=-6.0, neck=-10.0, head_x=-10.0, head_z=55.0,
               arm_l=(-25.0, -8.0, 30.0, 20.0), arm_r=(-50.0, -6.0, 35.0, 10.0), curl=0.6, G=(LIE_RX, 0.0, 0.0, 0.0, 0.0, 0.0))
    # (in the upright frame "forward" becomes "down" once he lies on his front: the left arm lies
    # along the body, a little behind; the right arm, raised overhead, ends out past the head)
    # Legs nearly straight and the feet pointed (prone): ankles placed at leg length, not heel-up about the ball.
    def prone_foot(s_, dx, dy, pitch):
        a = A.FEET[s_].ankle
        sg_ = 1.0 if s_ == "l" else -1.0
        return ("ankle", (a.x + sg_ * dx, a.y + dy, a.z + float(os.environ.get("PRONE_DZ", "0.0")), pitch, 0.0))
    pdy, ppt = float(os.environ.get("PRONE_DY", "0.18")), float(os.environ.get("PRONE_PITCH", "-25"))
    lfeet = {"l": prone_foot("l", 0.03, pdy + 0.02, ppt - 4.0), "r": prone_foot("r", 0.06, pdy, ppt)}
    settle = dict(lie, head_z=60.0, curl=0.5, G=(LIE_RX + 1.0, 0.0, 0.0, 0.0, 0.0, 0.0), arm_r=(-52.0, -8.0, 40.0, 10.0), arm_l=(-27.0, -10.0, 34.0, 20.0))
    sink = mix(buckle, kneel, 0.5)
    # Mid-fall: the hands catch the floor, elbows giving (keeps the gloves above the floor on the way down)
    catch = dict(mix(brace, lie, 0.5), arm_l=(14.0, 30.0, 85.0, 40.0), arm_r=(-10.0, 30.0, 80.0, 30.0))
    mfeet = {s_: blend_spec(s_, kfeet[s_], lfeet[s_], 0.5) for s_, _ in SIDES}
    # Chest going down onto planted hands: the elbows fold before the arms settle out to the sides
    fold = dict(mix(brace, lie, 0.75), arm_l=(0.0, 0.0, 115.0, 30.0), arm_r=(-20.0, 0.0, 115.0, 30.0))
    ffeet = {s_: blend_spec(s_, kfeet[s_], lfeet[s_], 0.8) for s_, _ in SIDES}
    heels = stand_feet(dy=0.10, pitch=-28.0, lift=0.015)       # heels up and the feet drawn back on the way down
    keys = [Key(0.0, stand, idle_feet()), Key(0.22, buckle, idle_feet(pitch=-12.0)), Key(0.42, sink, heels), Key(0.60, kneel, kfeet, arc={"l": 0.03, "r": 0.03}),
            Key(0.95, brace, kfeet), Key(1.10, catch, mfeet), Key(1.18, fold, ffeet), Key(1.25, lie, lfeet), Key(1.70, settle, lfeet)]
    floors = {"kneel_lowest_mm": None}
    pose(rig, kneel, kfeet)
    lo = lowest_z(objs, 2)                         # knees (pads) on the floor
    kneel["pelvis"] = (0.0, 0.0, drop - lo, 0.0, 0.0)
    brace["pelvis"] = kneel["pelvis"]
    catch["pelvis"] = mix(brace, lie, 0.5)["pelvis"]
    fold["pelvis"] = mix(brace, lie, 0.75)["pelvis"]
    keys[2].body = mix(buckle, kneel, 0.5)
    floors["kneel_lowest_mm"] = round(lo * 1000, 1)
    for k in keys[4:]:
        floors[f"key_{k.t}_lowest_mm"] = floor_key(rig, k, objs)
    return Clip("downed", keys, markers=[("downed_ground", 1.25)], floor_from=0.95,
                meta={"holdLastFrame": True, "note": "ends lying on the front; hold the last frame"}), floors


# Low vault fixture (Blender frame: the character faces -Y). Shared with the workbench testbed
# (workbench/src/testbed.ts, docs/traversal-testbed.md).
VAULT_LOW = {"height": 0.50, "depth": 0.25, "front": 0.55, "width": 2.0}
VAULT_TRAVEL = 1.60


def flat_hand(rig, s, wrist, fingers):
    """Hand IK target for a flat palm-down plant: wrist at `wrist`, fingers along `fingers`, the back
    of the hand up (palm direction from the 03 gear report, as in 08)."""
    from mathutils import Matrix
    Rr = rig.data.bones[f"hand_{s}"].matrix_local.to_3x3()
    e1 = Vector((0, 1, 0))
    back = Rr.inverted() @ (-A.PALM[s])
    e2 = (back - e1 * back.dot(e1)).normalized()
    w1 = fingers.normalized()
    w2 = (Z - w1 * Z.dot(w1)).normalized()
    L = Matrix((e1, e2, e1.cross(e2))).transposed()
    W = Matrix((w1, w2, w1.cross(w2))).transposed()
    M = (W @ L.inverted()).to_4x4()
    M.translation = wrist
    return M


def hit_clip(name, peak):
    """Additive hit: frame 0 is the reference; a snap to the peak in 0.07 s, recovery by 0.55 s."""
    base = dict(BASE, breath=0.0)
    feet = stand_feet()
    # What was struck moves first; what hangs on it is left behind and follows late: at a trunk hit
    # the head and arms peak two frames after the chest, at a head hit the trunk does.
    first = ("head_x", "head_y", "head_z", "neck") if name == "hit_head" else (("flex", "twist", "lean", "clav_l", "clav_r") if name == "hit_torso"
                                                                            else (f"arm_{name[-1]}", f"clav_{name[-1]}"))

    def at(lead, trail):
        def part(k, v):
            e = lead if k in first else trail
            return tuple(b + (p - b) * e for b, p in zip(base[k], v)) if isinstance(v, tuple) else base[k] + (v - base[k]) * e
        return dict(base, **{k: part(k, v) for k, v in peak.items()})
    return Clip(name, [Key(0.0, base, feet), Key(0.067, at(1.0, 0.45), feet), Key(0.133, at(0.82, 1.0), feet), Key(0.27, at(0.28, 0.42), feet),
                       Key(0.40, at(-0.05, 0.05), feet), Key(0.55, base, feet)], additive=True,
        meta={"additive": True, "referenceFrame": 0})


def define_clips(rig, objs):
    clips = [turn_clip(rig, "l"), turn_clip(rig, "r")] + jump_clips()     # vault_low moved to 08d (0.6.0)
    downed, floors = downed_clip(rig, objs)
    clips.append(downed)
    hl, hr = HANG["l"], HANG["r"]
    clips += [hit_clip("hit_head", {"head_x": -17.0, "neck": -7.0, "head_z": 12.0, "head_y": 7.0, "flex": -9.0, "twist": 7.0, "lean": 4.0, "clav_l": 5.0,
                                    "arm_l": (hl[0] - 5.0, hl[1] + 12.0, hl[2] + 14.0, hl[3]), "arm_r": (hr[0] - 6.0, hr[1] + 10.0, hr[2] + 12.0, hr[3])}),
              hit_clip("hit_torso", {"flex": -16.0, "twist": 13.0, "lean": 6.0, "head_x": 13.0, "neck": 6.0, "clav_l": 6.0, "clav_r": 6.0,
                                     "arm_l": (hl[0] - 7.0, hl[1] + 20.0, hl[2] + 20.0, hl[3]), "arm_r": (hr[0] - 9.0, hr[1] + 16.0, hr[2] + 18.0, hr[3])}),
              # 08d review: shoulder extension ~25 and abduction ~14 deg, elbow +28, shoulder girdle up,
              # trunk and head turned toward the hit, so the hand travels ~25 cm at the peak.
              hit_clip("hit_arm_l", {"arm_l": (hl[0] - 14.0, hl[1] - 30.0, hl[2] + 28.0, hl[3]), "clav_l": 6.0,
                                     "twist": 9.0, "head_z": 10.0, "head_y": 4.0}),
              hit_clip("hit_arm_r", {"arm_r": (hr[0] - 14.0, hr[1] - 17.0, hr[2] + 28.0, hr[3]), "clav_r": 6.0,
                                     "twist": -9.0, "head_z": -10.0, "head_y": -4.0})]
    return clips, floors


# ------------------------------------------------------------------ main
def main():
    src = "08b_weapon_anim" if (C.SOURCE / "08b_weapon_anim.blend").exists() else "08_anim"
    C.load_stage(src)
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rig_report = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rig_report["limits_local_xyz_deg"], rig_report["limit_euler_order"]
    names = A.deform_names(rig)
    objs = mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    clips, floors = define_clips(rig, objs)
    report = {"stage": "08c_motion", "pass": PASS, "fps": FPS, "clips": {}, "floor_solve": floors}
    acts = {}
    for clip in clips:
        if only and clip.name not in only:
            continue
        lift = [0.0] * (clip.N + 1)
        if clip.floor_from is not None:      # per-frame floor solve: lowest point found, dilated and smoothed
            raw = [0.0] * (clip.N + 1)
            for f in range(int(clip.floor_from * FPS), clip.N + 1):
                clip.pose(rig, f)
                w = []
                raw[f] = max(0.0, -lowest_z(objs, 2, w))
                if os.environ.get("FLOORDBG"):
                    print("FLOORDBG", f, w)
            dil = [max(raw[max(0, f - 1):f + 2]) for f in range(clip.N + 1)]
            lift = [max(raw[f], sum(dil[max(0, f - 1):f + 2]) / len(dil[max(0, f - 1):f + 2])) for f in range(clip.N + 1)]
            floors[f"{clip.name}_frame_lift_max_mm"] = round(max(lift) * 1000, 1)
            floors[f"{clip.name}_frame_lift_mm"] = [round(v * 1000) for v in lift]
        frames = []
        with C.rig_only():
            for f in range(clip.N + 1):
                clip.pose(rig, f, lift[f])
                frames.append(A.capture(rig, names))
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            m = act.pose_markers.new(n)
            m.frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        out = check(rig, clip, act, slot, objs, limits, orders)
        out["markers"] = [{"name": n, "time": round(t, 4)} for n, t in clip.markers]
        out["meta"] = clip.meta
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps(out))
    if only:          # partial run: merge into the last full report and never save a stage missing clips
        prev_path = C.RENDERS / "08c_motion_report.json"
        if prev_path.exists():
            prev = json.loads(prev_path.read_text())
            prev["clips"].update(report["clips"])
            prev["floor_solve"].update(report["floor_solve"])
            report = prev
        C.write_report("08c_motion_report", report)
    else:
        C.write_report("08c_motion_report", report)
        C.save_stage("08c_motion")
    if os.environ.get("NO_RENDER"):
        return
    for o in [o for o in bpy.data.objects if ":" in o.name]:      # 08b's prop copies, saved with its stage
        bpy.data.objects.remove(o)
    props = WA.Props(rig)
    floor_plane()
    for name, (clip, act, slot) in acts.items():
        n = clip.N
        if name == "downed":
            fr = [0, 7, 13, 18, 24, 29, 33, 38, 44, n]
            strip(rig, act, slot, props, name, fr, "left", res=(1400, 900), frame=(-0.08, 1.97))
            strip(rig, act, slot, props, name, [n], "three_quarter_high", res=(1400, 900), frame=(-1.0, 1.3), target_y=-0.75)
            strip(rig, act, slot, props, name, [n], "left_high", res=(1400, 900), frame=(-1.0, 1.3), target_y=-0.75)
        elif name.startswith("hit_"):
            strip(rig, act, slot, props, name, [0, 2, 4, 7, 12, n], "three_quarter_r")
        elif name.startswith("turn_"):
            strip(rig, act, slot, props, name, [0, 5, 10, 15, 20, 26, 33], "front")
        else:
            fr = [0, 4, 7, 9, 11, 12, 13, n] if name == "jump_start" else [0, 2, 4, 7, 11, 16, n] if name == "land" else sorted({round(n * i / 6) for i in range(7)})
            strip(rig, act, slot, props, name, fr, "left", res=(760, 1080), frame=(-0.1, 2.2))
            strip(rig, act, slot, props, name, fr, "front", res=(760, 1080), frame=(-0.1, 2.2))


def fixture_box(fx):
    lo, hi = fx
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lo + hi) / 2)
    o = bpy.context.active_object
    o.name = "review_fixture"
    o.scale = hi - lo
    m = bpy.data.materials.new("review_fixture")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.42, 0.38, 1.0)
    o.data.materials.append(m)
    return o


def floor_plane():
    """Review-only floor (not saved with the stage): contact reads against it."""
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, -0.001))
    pl = bpy.context.active_object
    pl.name = "review_floor"
    m = bpy.data.materials.new("review_floor")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.31, 0.29, 1.0)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    pl.data.materials.append(m)


def strip(rig, act, slot, props, name, frames, view, res=(420, 1080), frame=None, target_y=0.0, follow=False):
    A.play(rig, act, slot)
    paths = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        props.place(None, f)
        ty = (rig.matrix_world @ rig.pose.bones["pelvis"].head).y if follow else target_y    # follow a travelling clip
        paths += C.render_views(f"{PASS}_{name}_{view}_f{f:03d}", views=(view,), res=res, frame=frame, target_y=ty)
    C.contact_sheet(paths, f"{PASS}_{name}_{view}")
    for p in paths:
        p.unlink()
    A.stop(rig)


if __name__ == "__main__":
    main()
