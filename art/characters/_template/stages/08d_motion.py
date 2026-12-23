"""Stage 08d: traversal, crouch and downed-recovery clips (package 0.6.0; 08d review pass).

    npm run char -- <character> --stage 08d
    NO_RENDER=1 ...   skip the review renders;  ONLY=stairs_up,crouch_idle ...   build only these
    (iteration: merges into the report and does not save the stage; run all clips before 09)

Loads 08c_motion and adds the clips of the traversal standards in docs/asset-contract.md
section 8 (stair 0.175 / 0.28 m, low wall 0.50 x 0.25 m, medium wall 1.00 x 0.30 m, crouch
clearance 1.35 m) and the downed hand-off after the game's ragdoll:

- vault_low (1.4 m/s) and vault_low_run (3.5 m/s): step-over and running hurdle of the low wall.
  Both keep the approach speed (the pelvis travels at a constant rate) and start and end on the
  walk's or run's foot_l_down phase, so locomotion continues without a stop.
- vault_medium (3.5 m/s): one-hand speed vault of the medium wall, left hand planted, legs swung
  over on the right, carbine kept in the right hand (paired with rifle_generic).
- stairs_up, stairs_down: loops, one tread per step, built frame by frame against the stair in
  world space and then made in place along the pitch line (the testbed and the game move the
  entity along the line through the tread middles at referenceSpeed).
- crouch_idle, crouch_walk, stand_to_crouch, crouch_to_stand: top of the helmet under 1.30 m.
- downed_recover, downed_wave: from lying on the back (the ragdoll's end pose, blended in by the
  game over blendIn seconds) up onto the left elbow, then a looping wave with the right hand.

Traversal clips carry no root motion: the manifest's travel moves the entity at the end.
Axes as in 08c (Blender: the character faces -Y; d below is forward distance = -y).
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

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")

PASS = "08d-5"
FPS = M.FPS
SIDES = M.SIDES
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
BASE = M.BASE
std, mix, smooth, Key = M.std, M.mix, M.smooth, M.Key

STAIR = {"rise": 0.175, "going": 0.28}
VAULT_LOW = {"height": 0.50, "depth": 0.25, "width": 2.0}
VAULT_MED = {"height": 1.00, "depth": 0.30, "width": 2.0}
CROUCH_TOP = 1.27                      # target helmet top in the crouch (contract: under 1.30 m)


# ------------------------------------------------------------------ feet and bodies
def foot(s, d, pitch=0.0, lift=0.0, dx=0.0, yaw=8.0):
    """Foot displaced d forward of its standing place (as if flat). Toe-up pitch pivots about the
    heel (heel strike), toe-down about the ball (heel up)."""
    if pitch > 0:
        F = A.FEET[s]
        L = (F.ball - F.heel).length
        p = math.radians(pitch)
        return std(dx=dx, dy=-(d + L * math.cos(p) - L), yaw=yaw, lift=lift + L * math.sin(p), pitch=pitch)
    return std(dx=dx, dy=-d, yaw=yaw, lift=lift, pitch=pitch)


def walk_body(ph, run=False, **kw):
    """BASE-style parameters for the walk (or run) at phase ph (0 = foot_l_down): trunk lean,
    counter-rotation and arm swing as in 08_anim's gaits."""
    c = math.cos(2 * math.pi * ph)
    ce = math.cos(2 * math.pi * (ph - 0.07))
    arm, el, sw = (36.0, 90.0, 10.0) if run else (18.0, 22.0, 15.0)
    add = 17.0 if run else 26.0
    arms = {}
    for s, sign in (("r", 1), ("l", -1)):
        fl = arm * sign * c + (-5.0 if run else 2.0)
        arms[f"arm_{s}"] = (add + 5.0 * max(0.0, sign * c), fl, el + sw * max(0.0, sign * ce), 20.0)
    b = dict(BASE, breath=0.0, pelvis=(0.0, 0.0, -0.02, -(6.0 if run else 4.0) * c, 0.0),
             hinge=8.0 if run else 3.0, flex=4.0 if run else 3.0, neck=-2.5, head_x=-2.0,
             twist=(9.6 if run else 6.4) * c, curl=2.0 if run else 1.7, **arms)
    give = (2.7 if run else 1.9) * H.impact(ph, (0.0, 0.5), (22 if run else 32) / FPS)
    b["flex"] += 1.8 * give
    b["head_x"] += 0.6 * give
    b.update(kw)
    return b


def P_(b, py=None, pz=None, yaw=None, roll=None):
    """Body b with pelvis components replaced."""
    px0, py0, pz0, yaw0, roll0 = b["pelvis"]
    return dict(b, pelvis=(px0, py0 if py is None else py, pz0 if pz is None else pz,
                           yaw0 if yaw is None else yaw, roll0 if roll is None else roll))


# ------------------------------------------------------------------ ankle guard
def foot_yaw(foot, Mx):
    """Yaw of a foot control (deg, + = toe to +X) from its lateral axis, which stays level at any
    pitch (the forward vector turns over once the foot points past straight down)."""
    lat = (Mx.to_3x3() @ foot.M0.to_3x3().inverted()) @ Vector((1, 0, 0))
    return math.degrees(math.atan2(lat.y, lat.x))


def place_poles(rig):
    """Knee poles for any leg direction: the knee points along the foot's level forward direction,
    taken square to the hip-ankle line, plus the pelvis's up direction square to that line weighted
    by how far the leg points forward (out-stretched legs over a wall; none for a leg behind); at the rest pole
    distance from the hip-ankle midpoint. A standing leg gets the stage 06 rest pole; a folded or
    level leg can no longer have its pole on the hip-ankle line (where the knee flips)."""
    P, B = rig.pose.bones, rig.data.bones
    A.place_poles(rig, A.FEET)                     # fills POLE_REST
    Rp = P["pelvis"].matrix.to_3x3() @ B["pelvis"].matrix_local.to_3x3().inverted()
    up = Rp @ Z
    for s, _ in SIDES:
        Mx = P[f"ctrl_foot_ik_{s}"].matrix
        lat = (Mx.to_3x3() @ A.FEET[s].M0.to_3x3().inverted()) @ X
        fwd = lat.cross(Z)
        fwd = fwd.normalized() if fwd.length > 1e-4 else Rp @ Vector((0, -1, 0))
        hip, ank = P[f"thigh_{s}"].head, A.ankle_of(A.FEET[s], Mx)
        a = (ank - hip).normalized()
        c = (fwd - a * fwd.dot(a)) + 1.5 * max(0.0, a.dot(fwd)) * (up - a * up.dot(a))
        if c.length < 1e-4:
            continue
        pm = P[f"ctrl_knee_pole_{s}"].matrix.copy()
        pm.translation = (hip + ank) / 2 + c.normalized() * A.POLE_REST[s].length
        P[f"ctrl_knee_pole_{s}"].matrix = pm
    bpy.context.view_layer.update()


def _foot_pts(foot, Mx):
    R0 = Mx @ foot.M0.inverted()
    return R0 @ foot.ball, R0 @ foot.heel


def guard_ankles(rig, contact=None, ground=0.0):
    """08_anim's ankle rule for 08d poses: a planted foot whose shank leans further over it than the
    ankle allows (DORSI_MAX) lifts its heel about the ball, so the limit cannot tip the toes into
    the floor; a free foot is clamped to the ankle's range about the ankle. The extra heel lift
    bends the toes by the same angle, and a heel-up sole is raised by its crease bulge (the
    skinned sole bulges 0.6 mm per degree past 15 deg, measured on the crouch)."""
    P = rig.pose.bones
    changed = False
    for s, sx in SIDES:
        foot, name = A.FEET[s], f"ctrl_foot_ik_{s}"
        Mx = P[name].matrix.copy()
        p0 = A.foot_pitch(foot, Mx)
        c = (contact or {}).get(s)
        if c is None:
            g = ground.get(s, 0.0) if isinstance(ground, dict) else ground
            c = min(p.z for p in _foot_pts(foot, Mx)) < g + 0.02
        for _ in range(5):
            Mx = P[name].matrix.copy()
            pitch, sp = A.foot_pitch(foot, Mx), A.shank_pitch(rig, s)
            yaw = foot_yaw(foot, Mx)
            if c:
                need = sp + A.DORSI_MAX
                if pitch <= need + 0.05:
                    break
                new = foot.matrix(foot.ball, _foot_pts(foot, Mx)[0], need, yaw)
            else:                    # toe further down about the ball (keeps the forefoot off the step), up about the ankle
                lo, hi = sp - A.PLANTAR_MAX, sp + A.DORSI_MAX
                if lo - 0.05 <= pitch <= hi + 0.05:
                    break
                # (a large correction turns about the ankle: the leg keeps its pose)
                new = (foot.matrix(foot.ball, _foot_pts(foot, Mx)[0], hi, yaw) if hi < pitch <= hi + 20.0 else
                       foot.matrix(foot.ankle, A.ankle_of(foot, Mx), max(lo, min(hi, pitch)), yaw))
            P[name].matrix = new
            bpy.context.view_layer.update()
            changed = True
        p1 = A.foot_pitch(foot, P[name].matrix)
        if c:                           # planted: toes bent back by the whole heel lift (on a step too)
            q = P[f"ball_{s}"].rotation_quaternion
            done = math.degrees(2.0 * math.acos(min(1.0, abs(q.w))))
            extra = min(max(0.0, -p1), 55.0) - done
        else:                           # free: by part of the extra toe-down
            extra = min((p0 - p1) * 0.6, 55.0 - max(0.0, -p0))
        if extra > 0.1:
            R.rotate(rig, f"ball_{s}", -X, extra)
            changed = True
        if p1 < -15.0:
            m = P[name].matrix.copy()
            m.translation.z += 0.0006 * (-p1 - 15.0)
            P[name].matrix = m
            changed = True
        bpy.context.view_layer.update()
    if changed:
        place_poles(rig)


KNEE_FOLD_MAX = 118.0                  # deg: free feet are kept at least this leg's length from the hip


def reach_floor(rig):
    """A free foot whose ankle target comes closer to the hip than the leg folded to KNEE_FOLD_MAX
    (11 deg under the knee limit) is pushed out horizontally, away from the hip, at the same
    height: the IK never has to fold past the limit (where the chain flips)."""
    P = rig.pose.bones
    moved = False
    for s, _ in SIDES:
        name = f"ctrl_foot_ik_{s}"
        hip = P[f"thigh_{s}"].head
        Mx = P[name].matrix.copy()
        d = A.ankle_of(A.FEET[s], Mx) - hip
        rmin = leg_reach(rig, s, KNEE_FOLD_MAX)
        if d.length >= rmin or abs(d.z) >= rmin:
            continue
        h = Vector((d.x, d.y, 0.0))
        h = h.normalized() if h.length > 1e-3 else Vector((0.0, 1.0, 0.0))
        new = h * math.sqrt(rmin * rmin - d.z * d.z) + Vector((0.0, 0.0, d.z))
        Mx.translation += new - d
        P[name].matrix = Mx
        moved = True
    if moved:
        bpy.context.view_layer.update()


def open_hand(rig, s, w, curl):
    """Fingers of hand s re-curled to curl * (1 - w) + 0.1 * w (w = 1: flat for a plant on a wall
    top; 08_anim curls both hands alike)."""
    if w < 1e-3:
        return
    P = rig.pose.bones
    for pb in P:
        if pb.name.endswith(f"_{s}") and pb.name.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb"):
            pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    keep = A.SIDES
    A.SIDES = tuple(x for x in keep if x[0] == s)
    try:
        A.relax_hands(rig, curl * (1.0 - w) + 0.1 * w)
    finally:
        A.SIDES = keep
    bpy.context.view_layer.update()


def post_pose(rig, b):
    """08d body keys on top of M.pose: lumbar (extra flexion of spine_01 only: a crouch with a flat
    upper back) and open_l / open_r (fingers opened)."""
    if b.get("lumbar"):
        R.rotate(rig, "spine_01", X, b["lumbar"])
        bpy.context.view_layer.update()
    open_hand(rig, "l", b.get("open_l", 0.0), b["curl"])
    open_hand(rig, "r", b.get("open_r", 0.0), b["curl"])


def pose08d(rig, b, feet, lifts=None, hands=None, contact=None, ground=0.0, guard=True):
    """M.pose plus the reach floor, robust poles and the ankle guard, all in the world frame after
    the whole-body turn (guard=False: lying poses, downed)."""
    M.pose(rig, b, feet, lifts, hands)
    post_pose(rig, b)
    if guard:
        reach_floor(rig)
        place_poles(rig)
        guard_ankles(rig, contact, ground)


# ------------------------------------------------------------------ clip kinds
class TClip(M.Clip):
    """08c clip whose pelvis travels forward at a constant speed v (m/s) on top of the keyed
    pelvis offsets, so a traversal keeps the approach speed; pivot: G's turning point (follow=True:
    it travels with the pelvis at height pivot.z); hands: {side: matrix} or a function of time
    returning one; guard=False for lying poses."""

    def __init__(self, name, keys, v=None, pivot=None, props=None, guard=True, follow=False, **kw):
        super().__init__(name, keys, **kw)
        self.v, self.pivot, self.props, self.guard, self.follow = v, pivot or Vector(), props, guard, follow

    def pose(self, rig, f, lift=0.0):
        M.PIVOT = self.pivot
        if self.v is None:
            super().pose(rig, f, lift)
            post_pose(rig, self.body_at(f / FPS))
            if self.guard:
                reach_floor(rig)
                place_poles(rig)
                guard_ankles(rig)
            return
        t = f / FPS
        b, feet, lifts = M.keyed(self, t)
        px, py, pz, yaw, roll = b["pelvis"]
        b = dict(b, pelvis=(px, py - self.v * t, pz + lift, yaw, roll))
        if self.follow:
            M.PIVOT = Vector((0.0, py - self.v * t, self.pivot.z + pz))
        gr = getattr(self, "ground", None)
        hands = self.hands(t) if callable(self.hands) else self.hands
        grd = {s: gr(t, s) for s, _ in SIDES} if gr else 0.0
        pose08d(rig, b, feet, lifts, hands, ground=grd, guard=self.guard)
        if getattr(self.hands, "two_pass", False):      # hand target from the posed shoulder
            pose08d(rig, b, feet, lifts, self.hands(t, rig), ground=grd, guard=self.guard)


def _body_at(clip, t):
    return M.keyed(clip, t)[0]


TClip.body_at = _body_at


class FClip:
    """Clip built frame by frame: fn(f) -> (body, feet, hands or None)."""

    def __init__(self, name, N, fn, loop=False, meta=None, markers=None, floor_check=None):
        self.name, self.N, self.fn, self.loop = name, N, fn, loop
        self.additive, self.fixture, self.floor_from, self.hands = False, None, None, {}
        self.meta, self.markers = meta or {}, markers or []
        self.floor_check = floor_check          # stairs: (ground height function, root path)

    def pose(self, rig, f, lift=0.0):
        M.PIVOT = Vector()
        body, feet, hands, *rest = self.fn(f)
        if lift:
            body = dict(body, G=tuple(body["G"][:5]) + (body["G"][5] + lift,))
        pose08d(rig, body, feet, None, hands or {}, *rest)


# ------------------------------------------------------------------ pelvis reach
def leg_reach(rig, s, knee_min):
    B = rig.data.bones
    t, c = B[f"thigh_{s}"].length, B[f"calf_{s}"].length
    return A.max_reach(t, c, knee_min)


def fit_pz(rig, key, knee_min=6.0, ground=None):
    """Lower a key's pelvis until every planted leg (foot lift < 2 cm) reaches its foot with at
    least knee_min of knee bend (never raises it)."""
    M.pose(rig, key.body, key.feet)
    P = rig.pose.bones
    need = 0.0
    for s, _ in SIDES:
        spec = key.feet[s]
        if spec[0] == "std" and spec[1][3] - (ground(key.t, s) if ground else 0.0) > 0.02:
            continue
        hip = P[f"thigh_{s}"].head
        ank = A.ankle_of(A.FEET[s], P[f"ctrl_foot_ik_{s}"].matrix)
        r = leg_reach(rig, s, knee_min)
        dxy = Vector((hip.x - ank.x, hip.y - ank.y)).length
        top = ank.z + math.sqrt(max(r * r - dxy * dxy, 0.0))
        need = min(need, top - hip.z)
    if need < -1e-4:
        px, py, pz, yaw, roll = key.body["pelvis"]
        key.body = dict(key.body, pelvis=(px, py, pz + need, yaw, roll))
    return round(need * 1000, 1)


def fit_travel(rig, clip, knee_min=6.0):
    """fit_pz for a travelling clip: the pelvis is at -v*t of the key's time."""
    out = {}
    for k in clip.keys:
        px, py, pz, yaw, roll = k.body["pelvis"]
        moved = Key(k.t, dict(k.body, pelvis=(px, py - (clip.v or 0.0) * k.t, pz, yaw, roll)), k.feet)
        d = fit_pz(rig, moved, knee_min, getattr(clip, "ground", None))
        k.body = dict(k.body, pelvis=(px, py, moved.body["pelvis"][2], yaw, roll))
        out[str(k.t)] = d
    return out


# ------------------------------------------------------------------ vaults
def join_gait(rig, clip, gait, T):
    """Make a traversal start and end exactly in the gait it is cut into: pelvis and feet are read
    from the baked walk or run at its foot_l_down frame, the trunk from the gait's settings. The
    whole clip takes the gait's narrower foot track, so planted feet stay put."""
    act = bpy.data.actions[gait]
    A.play(rig, act, act.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    P, B, g = rig.pose.bones, rig.data.bones, A.GAITS[gait]
    pv = P["pelvis"].matrix.translation - B["pelvis"].matrix_local.translation
    rx, ry, rz = (math.degrees(a) for a in (P["pelvis"].matrix @ B["pelvis"].matrix_local.inverted()).to_euler("XYZ"))
    ends = {}
    for s, sx in SIDES:
        D, F = P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted(), A.FEET[s]
        off, e = D @ F.ball - F.ball, D.to_euler("XYZ")
        ends[s] = (sx * off.x, off.y, sx * math.degrees(e.z), off.z, -math.degrees(e.x), 0.0)
    A.stop(rig)
    body = dict(pelvis=(pv.x, pv.y, pv.z, rz, ry), hinge=rx, flex=g["lean"] * 0.85 - g["pelvis_tilt"], lean=-0.8 * ry,
                neck=-0.35 * g["lean"], head_x=-0.25 * g["lean"] - 0.6)
    low = lambda lift: 1.0 - smooth(min(1.0, max(0.0, (lift - 0.10) / 0.35)))      # noqa: E731  a leg carried high keeps its own track
    for k in clip.keys:                                   # and its toe-out, except where a leg is turned out on purpose
        k.feet = {s: ("std", (v[0] + ends[s][0] * low(v[3]), v[1], ends[s][2] if v[2] == 8.0 else v[2]) + tuple(v[3:]))
                  for s, (_, v) in k.feet.items()}
    for k, fwd in ((clip.keys[0], 0.0), (clip.keys[-1], T)):
        k.body = dict(k.body, **body)
        k.feet = {s: ("std", (v[0], v[1] - fwd) + tuple(v[2:])) for s, v in ends.items()}
    return clip


def wall_box(E, dims):
    return (Vector((-dims["width"] / 2, -(E + dims["depth"]), 0.0)), Vector((dims["width"] / 2, -E, dims["height"])))


def vault_low_walk(rig):
    """Step-on traversal of the low wall at walking speed (08d review note 1): two walk strides,
    60 frames (2.0 s), 2.80 m at 1.4 m/s, foot_l_down to foot_l_down. A step-over of a 0.50 m wall
    at walking speed needs more hip abduction or knee fold than the joint limits allow (realism
    reference section 3), so the right foot steps onto the wall top (heel 5 cm over the face),
    the pelvis rises over it, the left leg swings past and steps down 0.25 m beyond the back face,
    and the right steps off; the pelvis never slows."""
    v, E, TT = 1.4, 1.10, 2.0
    T = round(v * TT, 3)
    H = VAULT_LOW["height"] + 0.017                            # sole clear of the top (review 08d pass 2 #10)
    ab = lambda a: a - 0.15                                     # noqa: E731  absolute ball -> foot() d
    # (t, walk phase, pelvis z, left foot, right foot, body extras)
    rows = [
        (0.00, 0.00, -0.02, foot("l", ab(0.55), 15.0), foot("r", ab(-0.18), -25.0), {}),
        (0.12, 0.10, -0.01, foot("l", ab(0.55)), foot("r", ab(-0.18), -45.0), {}),
        (0.30, 0.25, 0.02, foot("l", ab(0.55)), foot("r", ab(0.45), 5.0, lift=0.30), dict(head_x=10.0)),
        (0.45, 0.36, 0.04, foot("l", ab(0.55), -10.0), foot("r", ab(0.95), 0.0, lift=0.60), dict(head_x=12.0, hinge=0.0, flex=6.0)),
        (0.56, 0.44, 0.05, foot("l", ab(0.55), -26.0), foot("r", ab(1.22), 0.0, lift=0.58), dict(head_x=10.0, hinge=1.0, flex=7.0)),
        (0.64, 0.50, 0.06, foot("l", ab(0.55), -40.0), foot("r", ab(1.25), 0.0, lift=H), dict(head_x=8.0, hinge=4.0, flex=7.0)),
        (0.67, 0.53, 0.11, foot("l", ab(0.58), -50.0, lift=0.05), foot("r", ab(1.25), 0.0, lift=H), dict(head_x=2.0, hinge=10.0, flex=8.0)),
        # stepping up: trunk forward over the stance foot, left arm forward (review 08d pass 2 #11, #13)
        (0.82, 0.68, 0.30, foot("l", ab(0.97), -20.0, lift=0.52), foot("r", ab(1.25), 0.0, lift=H),
         dict(hinge=12.0, flex=8.0, arm_l=(16.0, 35.0, 35.0, 0.0))),
        (0.93, 0.79, 0.40, foot("l", ab(1.30), 0.0, lift=0.66), foot("r", ab(1.25), 0.0, lift=H), dict(hinge=8.0, flex=6.0)),
        (1.03, 0.90, 0.32, foot("l", ab(1.66), 5.0, lift=0.34), foot("r", ab(1.25), -12.0, lift=H), dict(hinge=4.0)),
        (1.12, 1.00, 0.12, foot("l", ab(1.85), 8.0), foot("r", ab(1.25), -30.0, lift=H + 0.006), dict(hinge=6.0)),
        (1.19, 1.06, 0.04, foot("l", ab(1.85)), foot("r", ab(1.26), -46.0, lift=H + 0.028), dict(hinge=5.0)),
        (1.25, 1.13, -0.025, foot("l", ab(1.85)), foot("r", ab(1.36), -32.0, lift=H + 0.16, dx=-0.05), dict(hinge=9.0, flex=11.0, head_x=-6.0)),
        (1.32, 1.22, -0.035, foot("l", ab(1.85)), foot("r", ab(1.65), -5.0, lift=0.40), dict(hinge=8.0, flex=10.0, head_x=-6.0)),
        (1.43, 1.37, -0.020, foot("l", ab(1.85), -8.0), foot("r", ab(2.25), 5.0, lift=0.14), {}),
        (1.54, 1.50, -0.02, foot("l", ab(1.85), -28.0), foot("r", ab(2.62), 10.0), {}),
        (1.61, 1.58, -0.02, foot("l", ab(1.87), -48.0, lift=0.03), foot("r", ab(2.62)), {}),
        (1.77, 1.76, 0.01, foot("l", ab(2.50), -5.0, lift=0.09), foot("r", ab(2.62), -6.0), {}),
        (1.89, 1.89, 0.00, foot("l", ab(3.05), 6.0, lift=0.05), foot("r", ab(2.62), -15.0), {}),
        (TT, 2.00, -0.02, foot("l", ab(T + 0.55), 15.0), foot("r", ab(T - 0.18), -25.0), {}),
    ]
    keys = [Key(t, P_(walk_body(ph % 1.0, **kw), pz=pz), {"l": fl, "r": fr}) for t, ph, pz, fl, fr, kw in rows]
    on_wall = (0.62, 1.23)
    meta = {"travel": {"forward": T, "left": 0.0, "up": 0.0}, "referenceSpeed": v,
            "traversal": {"fixture": "vault_low", "obstacleHeight": VAULT_LOW["height"], "obstacleDepth": VAULT_LOW["depth"],
                          "entryDistance": E, "exitDistance": round(T - E - VAULT_LOW["depth"], 3), "approachSpeed": v,
                          "hand": None, "leadLeg": "r", "technique": "step_on"},
            "note": "walk speed, two strides; starts and ends on the walk's foot_l_down phase; move the entity forward "
                    "by travel at the end"}
    clip = TClip("vault_low", keys, v=v, fixture=wall_box(E, VAULT_LOW), meta=meta,
                 markers=[("foot_l_down", 0.0), ("foot_r_down", 0.64), ("foot_l_down", 1.12), ("foot_r_down", 1.54),
                          ("foot_l_down", TT)])
    clip.ground = lambda t, s: H - 0.005 if (s == "r" and on_wall[0] <= t <= on_wall[1]) else 0.0
    return clip


def vault_low_run(rig):
    """Running hurdle step of the low wall (review note 1): 30 frames (1.0 s), 3.5 m at 3.5 m/s,
    from the run's foot_l_down to the next. Left take-off 1.0 m before the face, 0.4 s flight, the
    lead knee driven up and extended over the top, the trail leg pulled through turned out, trunk
    forward 20 deg from the hips, the left arm reaching toward the lead foot."""
    v, T, E = 3.5, 3.5, 1.50
    R0 = walk_body(0.0, run=True)
    reach = dict(arm_l=(2.0, 58.0, 28.0, 0.0), arm_r=(6.0, -26.0, 48.0, 20.0))        # arms wide for balance
    keys = [
        Key(0.00, P_(R0, pz=-0.03), {"l": foot("l", 0.38, 5.0), "r": foot("r", -0.25, -35.0, lift=0.32)}),
        Key(0.10, P_(walk_body(0.12, run=True), pz=-0.09), {"l": foot("l", 0.38), "r": foot("r", -0.02, -58.0, lift=0.38)}),
        Key(0.20, P_(dict(R0, hinge=12.0, flex=10.0, head_x=8.0, twist=-8.0, **reach), pz=0.0, yaw=6.0),
            {"l": foot("l", 0.38, -40.0), "r": foot("r", 0.85, -15.0, lift=0.45)}),
        Key(0.32, P_(dict(R0, hinge=14.0, flex=10.0, head_x=4.0, twist=-10.0, **reach), pz=0.10, yaw=8.0),
            {"l": foot("l", 0.55, -45.0, lift=0.25, dx=0.05), "r": foot("r", 1.55, 0.0, lift=0.62)}),
        # review 08d pass 2 #3: trunk 15-25 deg forward through clearance and landing (mostly in the
        # spine, as the hinge adds to hip flexion), left arm forward-down past the lead knee, right
        # arm back, trail knee turned out further
        Key(0.42, P_(dict(R0, hinge=13.0, flex=16.0, head_x=-4.0, twist=-6.0, arm_l=(-10.0, 56.0, 24.0, 0.0), arm_r=(-14.0, -22.0, 42.0, 20.0)),
                     pz=0.15, yaw=4.0),
            {"l": foot("l", 1.45, -10.0, lift=0.64, dx=0.13, yaw=26.0), "r": foot("r", 2.00, 0.0, lift=0.55)}),
        Key(0.52, P_(dict(R0, hinge=12.0, flex=14.0, head_x=-2.0, twist=-2.0, arm_l=(-6.0, 46.0, 30.0, 0.0), arm_r=(-8.0, -18.0, 50.0, 20.0)),
                     pz=0.08),
            {"l": foot("l", 1.95, -10.0, lift=0.50, dx=0.11, yaw=20.0), "r": foot("r", 2.45, 8.0, lift=0.18)}),
        Key(0.60, P_(dict(walk_body(0.5, run=True), hinge=12.0, flex=12.0, arm_l=(8.0, 36.0, 44.0, 0.0), arm_r=(12.0, -16.0, 68.0, 20.0)),
                     pz=-0.06),
            {"l": foot("l", 2.15, -10.0, lift=0.30, dx=0.08, yaw=12.0), "r": foot("r", 2.62, 10.0)}),
        Key(0.70, P_(dict(walk_body(0.62, run=True), hinge=10.0, flex=10.0), pz=-0.08),
            {"l": foot("l", 2.70, -15.0, lift=0.32), "r": foot("r", 2.62)}),
        Key(0.82, P_(walk_body(0.78, run=True), pz=-0.05), {"l": foot("l", 3.40, 0.0, lift=0.25), "r": foot("r", 2.62, -40.0)}),
        Key(0.92, P_(walk_body(0.90, run=True), pz=-0.07), {"l": foot("l", 3.75, 5.0, lift=0.08), "r": foot("r", 2.67, -62.0, lift=0.10)}),
        Key(1.00, P_(R0, pz=-0.03), {"l": foot("l", T + 0.38, 5.0), "r": foot("r", T - 0.25, -35.0, lift=0.32)}),
    ]
    meta = {"travel": {"forward": T, "left": 0.0, "up": 0.0}, "referenceSpeed": v,
            "traversal": {"fixture": "vault_low", "obstacleHeight": VAULT_LOW["height"], "obstacleDepth": VAULT_LOW["depth"],
                          "entryDistance": E, "exitDistance": round(T - E - VAULT_LOW["depth"], 3), "approachSpeed": v,
                          "hand": None, "leadLeg": "r"},
            "note": "run speed; starts and ends on the run's foot_l_down phase; move the entity forward by travel at the end"}
    return TClip("vault_low_run", keys, v=v, fixture=wall_box(E, VAULT_LOW), meta=meta,
                 markers=[("foot_l_down", 0.0), ("foot_r_down", 0.60), ("foot_l_down", 1.00)])


# Carbine held in the right hand, muzzle up in front of the right shoulder (vault_medium).
RIFLE_HIGH = (22.0, 28.0, 108.0, 70.0)


def vault_medium(rig, E=1.42, hx=0.23):
    """One-hand speed vault of the 1.0 x 0.30 m wall at run speed (review note 5): 29 frames, 3.38 m
    at 3.5 m/s, run foot_l_down to foot_l_down. Left take-off 0.89 m before the face; the left hand
    comes down onto the wall near its front edge and plants as the shoulder nears it, pivoting onto the finger
    pads as the shoulder comes over it (the wrist's 60 deg extension limit), and lifts as it passes.
    The whole body turns about 70 deg to the right over the hand while both legs, straight out in
    front with the pelvis tipped back, sweep over the top on the right at hip height; the hips
    and knees stay inside their limits because the turn is the whole body's (G). The body turns
    back as the right foot lands 0.73 m past the back face, and the run continues with the carbine
    still in the right hand."""
    v, T = 3.5, 3.383
    D, Hw = VAULT_MED["depth"], VAULT_MED["height"]
    R0 = walk_body(0.0, run=True, arm_r=RIFLE_HIGH, open_l=0.0)
    W0 = Vector((hx, -(E + 0.07), Hw + 0.058))              # wrist on the top, 7 cm past the face (glove clear: pass 2 #10)
    up_off, off_off = Vector((0.0, 0.10, 0.16)), Vector((0.06, -0.45, 0.25))

    FING = Vector((0.52, -0.85, 0.0)).normalized()

    def plant_at(W, sh):
        """Plant target for the shoulder at sh: fingers forward and out, tipped down by the
        extension the wrist lacks (limit 60 deg, glove cuff) with the fingertips kept on the top;
        the hand peels off onto the finger pads as the shoulder comes over it, then lifts."""
        tip = 0.0
        if sh is not None:
            d = W - sh
            lean = math.degrees(math.atan2(Vector((d.x, d.y, 0.0)).dot(FING), -d.z))   # forearm off vertical, toward the fingers
            tip = math.radians(min(60.0, max(0.0, (90.0 - lean) - 56.0)))
        fingers = FING * math.cos(tip) - Z * math.sin(tip)
        return M.flat_hand(rig, "l", W + Vector((0.0, 0.0, 0.17 * math.sin(tip))), fingers)

    # contact while the shoulder (travelling at v) is from 0.30 m short of the hand to 0.10 m past it
    tp, tr = round((E - 0.23) / v, 3), round((E + 0.17) / v, 3)

    def hands(t, rig_=None):
        sh = rig_.pose.bones["upperarm_l"].head.copy() if rig_ is not None else None
        if t < tp - 0.06:
            W = W0 + up_off
        elif t < tp:
            W = W0 + up_off * (1.0 - smooth((t - tp + 0.06) / 0.06))
        elif t < tr:
            W = W0
        else:
            W = W0 + off_off * smooth(min(1.0, (t - tr) / 0.08))
        return {"l": plant_at(W, sh)}
    hands.window = (tp, tr)
    hands.two_pass = True

    def rb(G=(0.0, 0.0, 0.0), **kw):
        return dict(R0, G=(G[0], G[1], G[2], 0.0, 0.0, 0.0), **kw)
    ab = lambda a: a - 0.15                                     # noqa: E731  absolute ball -> foot() d
    keys = [
        Key(0.00, P_(R0, pz=-0.03), {"l": foot("l", 0.38, 5.0), "r": foot("r", -0.25, -35.0, lift=0.32)}),
        Key(0.10, P_(rb(hinge=12.0, flex=8.0, arm_l=(24.0, 50.0, 30.0, 0.0)), pz=-0.09),
            {"l": foot("l", 0.38), "r": foot("r", -0.02, -58.0, lift=0.38)}),
        Key(0.20, P_(rb(hinge=4.0, flex=8.0, head_x=12.0, arm_l=(18.0, 70.0, 20.0, -20.0), ik_l=0.9, open_l=0.8), pz=0.04, yaw=0.0),
            {"l": foot("l", 0.38, -40.0), "r": foot("r", 0.55, -10.0, lift=0.55, dx=-0.10)}),
        Key(0.27, P_(rb(hinge=-14.0, flex=22.0, head_x=12.0, ik_l=1.0, open_l=1.0, G=(0.0, 16.0, -32.0)), pz=0.37, yaw=-8.0),
            {"l": foot("l", -0.25, -35.0, lift=0.71), "r": foot("r", 0.62, 0.0, lift=1.04)}),
        Key(0.31, P_(rb(hinge=-23.0, flex=28.0, lean=4.0, head_x=8.0, head_z=15.0, head_y=-10.0, twist=6.0, ik_l=1.0, open_l=1.0, G=(0.0, 24.0, -48.0)), pz=0.40, yaw=-7.0),
            {"l": foot("l", 0.35, -15.0, lift=1.18), "r": foot("r", 0.72, 0.0, lift=1.14, dx=0.02)}),
        Key(0.36, P_(rb(hinge=-17.0, flex=29.0, lean=5.0, head_x=6.0, head_z=30.0, head_y=-12.0, twist=12.0, ik_l=1.0, open_l=1.0, G=(0.0, 27.0, -66.0)), pz=0.38, yaw=-6.0),
            {"l": foot("l", 0.72, 0.0, lift=1.20, dx=-0.02), "r": foot("r", 0.80, 0.0, lift=1.16, dx=0.04)}),
        Key(0.46, P_(rb(hinge=-10.0, flex=25.0, lean=3.0, head_x=4.0, head_z=26.0, head_y=-8.0, twist=10.0, ik_l=1.0, open_l=0.6, arm_l=(30.0, 40.0, 30.0, 0.0), G=(0.0, 18.0, -50.0)), pz=0.30, yaw=-4.0),
            {"l": foot("l", 0.70, 0.0, lift=1.08, dx=-0.02), "r": foot("r", 0.78, 5.0, lift=0.90, dx=0.04)}),
        # review 08d pass 2 #4: from the hand release the trunk leans forward and the left arm swings back
        Key(0.53, P_(rb(hinge=4.0, flex=18.0, head_x=0.0, head_z=12.0, twist=4.0, arm_l=(22.0, -20.0, 30.0, 0.0), ik_l=0.0,
                        G=(0.0, 8.0, -24.0)), pz=0.10),
            {"l": foot("l", 0.55, -5.0, lift=0.55), "r": foot("r", 0.70, 8.0, lift=0.30)}),
        Key(0.60, P_(rb(hinge=12.0, flex=12.0, head_x=4.0, arm_l=(22.0, -30.0, 40.0, 10.0)), pz=-0.10),
            {"l": foot("l", ab(2.30), -10.0, lift=0.35, dx=-0.02), "r": foot("r", ab(2.60), 8.0, dx=0.06)}),
        Key(0.70, P_(dict(walk_body(0.62, run=True), arm_r=RIFLE_HIGH, hinge=12.0, flex=8.0), pz=-0.12, yaw=5.0),
            {"l": foot("l", ab(2.80), -15.0, lift=0.40), "r": foot("r", ab(2.60), 0.0, dx=0.06)}),
        Key(0.80, P_(dict(walk_body(0.78, run=True), arm_r=RIFLE_HIGH), pz=-0.06, yaw=0.0),
            {"l": foot("l", ab(3.40), 0.0, lift=0.30), "r": foot("r", ab(2.60), -40.0, dx=0.06)}),
        Key(0.90, P_(dict(walk_body(0.90, run=True), arm_r=RIFLE_HIGH), pz=-0.07),
            {"l": foot("l", ab(3.80), 5.0, lift=0.08), "r": foot("r", ab(2.66), -62.0, lift=0.10)}),
        Key(29 / FPS, P_(R0, pz=-0.03), {"l": foot("l", T + 0.38, 5.0), "r": foot("r", T - 0.25, -35.0, lift=0.32)}),
    ]
    # in flight (0.27-0.53 s) the feet are given relative to the pelvis's travel: foot() d is
    # then from the travelling standing place, so shift those keys by the pelvis's distance
    for k in keys:
        if 0.26 < k.t < 0.54:
            k.feet = {sd: ("std", (sp[1][0], sp[1][1] - v * k.t) + tuple(sp[1][2:])) for sd, sp in k.feet.items()}
    meta = {"travel": {"forward": T, "left": 0.0, "up": 0.0}, "referenceSpeed": v,
            "traversal": {"fixture": "vault_medium", "obstacleHeight": Hw, "obstacleDepth": D,
                          "entryDistance": E, "exitDistance": round(T - E - D, 3), "approachSpeed": v,
                          "hand": "l", "leadLeg": "r", "technique": "speed_vault"},
            "pairedWith": "rifle_generic",
            "note": "run speed, carbine held in the right hand; starts and ends on the run's foot_l_down phase; "
                    "move the entity forward by travel at the end"}
    return TClip("vault_medium", keys, v=v, fixture=wall_box(E, VAULT_MED), meta=meta, hands=hands,
                 pivot=Vector((0.0, 0.0, 1.0)), follow=True,
                 markers=[("foot_l_down", 0.0), ("hand_l_down", tp), ("foot_r_down", 0.60), ("foot_l_down", round(29 / FPS, 4))])


# ------------------------------------------------------------------ stairs
def stairs(rig, up):
    """One tread per step on the standard stair, in place along the pitch line (review note 2).
    World stair frame: s forward, h up; the first riser at s = 0, tread j spans [jG, (j+1)G]
    with its top at (j+1)R going up (-(j+1)R going down); tread -1 is the floor or landing. The
    root rides the line through the tread middles, h = sgn R (s/G + 1/2). The left foot takes the
    even treads at phase 0, the right the odd ones at 0.5; a cycle climbs two treads. Up: the toe
    stops 3 cm short of the next riser (heel overhangs the nosing), the swing foot rises past the
    next nosing before it moves forward. Down: the toe reaches 3 cm over the nosing, forefoot
    first; the swing heel clears the nosing it leaves."""
    Rr, G = STAIR["rise"], STAIR["going"]
    sg = 1.0 if up else -1.0
    N = 36 if up else 33
    Tc = N / FPS
    v = 2 * G / Tc
    stance = 0.62
    F = A.FEET
    toe_fwd = {s: F[s].ball.y - F[s].toe.y for s, _ in SIDES}         # ball -> toe (forward, m)
    top = lambda j: sg * (j + 1) * Rr                                    # noqa: E731
    ball_s = {s: (lambda j, s=s: ((j + 1) * G - 0.03 - toe_fwd[s]) if up else ((j + 1) * G + 0.03 - toe_fwd[s])) for s, _ in SIDES}
    lead = 0.28 if up else 0.30                                          # landing ball ahead of the root
    s_r0 = ball_s["l"](0) - lead - (-F["l"].ball.y)                     # root s at phase 0 (L lands on tread 0)
    root = lambda t: (s_r0 + v * t, sg * Rr * ((s_r0 + v * t) / G + 0.5))  # noqa: E731

    def foot_world(s, p, j):
        """(ball s, ball h, pitch) of foot s at its own phase p, standing on tread j at p = 0."""
        if p < stance:
            q = p / stance
            if up:
                pitch = -28.0 * smooth(min(1.0, max(0.0, (q - 0.35) / 0.65)))
            else:
                pitch = -18.0 * (1 - smooth(min(1.0, q / 0.18))) - 20.0 * smooth(min(1.0, max(0.0, (q - 0.55) / 0.45)))
            return ball_s[s](j), top(j), pitch
        q = (p - stance) / (1 - stance)
        s0, s1, h0, h1 = ball_s[s](j), ball_s[s](j + 2), top(j), top(j + 2)
        cl = lambda x: min(1.0, max(0.0, x))                            # noqa: E731
        # The foot is over its landing spot before it sets down vertically (no skid on the tread);
        # the ankle guard keeps the swing foot inside the ankle's range (toe down with a leaning
        # shank), so the clearances allow for a toe 20 deg down.
        if up:
            clear = 0.09
            h = h0 + (h1 - h0 + clear) * smooth(cl(q / 0.5)) - clear * smooth(cl((q - 0.72) / 0.28))
            sp = s0 + (s1 - s0) * smooth(cl((q - 0.15) / 0.62))
            pitch = -28.0 + 28.0 * smooth(cl(q / 0.4)) - 4.0 * smooth(cl((q - 0.75) / 0.25))
        else:
            clear = 0.04
            h = h0 + clear * smooth(cl(q / 0.3)) - (h0 - h1 + clear) * smooth(cl((q - 0.45) / 0.55))
            sp = s0 + (s1 - s0) * smooth(cl((q - 0.05) / 0.75))
            pitch = -20.0 + 20.0 * smooth(cl(q / 0.4)) - 18.0 * smooth(cl((q - 0.7) / 0.3))
        return sp, h, pitch

    def feet_fixed(f):
        t = f / FPS
        ph = (f % N) / N
        sr, hr = root(t)
        out = {}
        for s, sx in SIDES:
            off = 0.0 if s == "l" else 0.5
            p = (ph - off) % 1.0
            j = (0 if s == "l" else 1) + (-2 if (s == "r" and ph < off) else 0) + 2 * (f // N)
            sb, hb, pitch = foot_world(s, p, j)
            Fs = F[s]
            pw = Vector((Fs.ball.x - sx * 0.01, -(sb - sr), hb - hr))
            out[s] = ("matrix", (Fs.matrix(Fs.ball, pw, pitch, sx * 6.0), max(0.0, -pitch) if p < stance else 0.0))
        return out

    hips = {s: rig.data.bones[f"thigh_{s}"].head_local.copy() for s, _ in SIDES}
    # Pelvis height per frame: as high as the planted legs allow (knee >= 8 deg), smoothed.
    n = N
    lim = []
    for f in range(n):
        fe = feet_fixed(f)
        L_ = 0.12 if up else -0.01                        # up: the pelvis may rise over the leading foot
        for s, sx in SIDES:
            Mx = fe[s][1][0]
            ank = A.ankle_of(F[s], Mx)
            ph = f / N
            p = (ph - (0.0 if s == "l" else 0.5)) % 1.0
            if p >= stance:                                  # swing leg: no reach limit
                continue
            r = leg_reach(rig, s, 8.0)
            hp = hips[s] + Vector((0.0, -0.07 if up else 0.0, 0.0))
            d = Vector((hp.x - ank.x, hp.y - ank.y)).length
            L_ = min(L_, ank.z + math.sqrt(max(r * r - d * d, 0.0)) - hp.z)
        lim.append(L_)
    z = list(lim)
    for _ in range(40):
        z = [(z[i - 1] + 2 * z[i] + z[(i + 1) % n]) / 4 for i in range(n)]
        z = [min(a, b) for a, b in zip(z, lim)]
    if not up:
        # review 08d pass 2 #7: going down, keep the pelvis within 7 cm of its lowest point so the
        # body descends more evenly along the stair line instead of dropping a rise on each step
        zmin = min(z)
        z = [min(v_, zmin + 0.07) for v_ in z]          # 0.05 m and less: the trailing foot can no longer hold its tread
        for _ in range(20):
            z = [(z[i - 1] + 2 * z[i] + z[(i + 1) % n]) / 4 for i in range(n)]
            z = [min(a, b) for a, b in zip(z, lim)]

    def fn(f):
        ph = (f % N) / N
        b = walk_body(ph, hinge=7.0 if up else 1.0, flex=8.0 if up else 4.0, head_x=6.0 if up else 14.0,
                      neck=0.0 if up else 4.0)
        arms = {k: (b[k][0], b[k][1] * 0.95, b[k][2], b[k][3]) for k in ("arm_l", "arm_r")}
        b = dict(b, **arms)
        b = P_(b, py=-0.07 if up else 0.0, pz=z[f % N])
        contact = {sd: (ph - (0.0 if sd == "l" else 0.5)) % 1.0 < stance for sd, _ in SIDES}
        return b, feet_fixed(f), None, contact

    name = "stairs_up" if up else "stairs_down"
    entry = round(-s_r0, 3)
    meta = {"referenceSpeed": round(v, 3), "stairs": {"rise": Rr, "going": G, "stepsPerCycle": 2, "entryDistance": entry},
            "note": f"in place; move the entity along the line through the tread middles at referenceSpeed (horizontal); "
                    f"start with the root {entry} m before the first {'riser' if up else 'nosing'}; the left foot lands on "
                    f"the first tread at time 0"}
    clip = FClip(name, N, fn, loop=True, meta=meta, markers=[("foot_l_down", 0.0), ("foot_r_down", round(Tc / 2, 4))],
                 floor_check=(lambda s_, sg=sg: stair_height(s_, sg), root))
    clip.pelvis_z_mm = [round(v_ * 1000) for v_ in z]
    return clip


def stair_height(s, sg):
    Rr, G = STAIR["rise"], STAIR["going"]
    j = math.floor(s / G)
    return sg * (j + 1) * Rr if j >= -1 else 0.0


def stair_check(rig, clip, act, slot):
    """Boot soles against the treads (world stair frame) and planted-foot slide."""
    A.play(rig, act, slot)
    hf, root = clip.floor_check
    soles = [bpy.data.objects[f"boot_sole_{s}"] for s, _ in SIDES]
    worst, prev, slide = [0.0, None], {}, [0.0, None]
    P, B = rig.pose.bones, rig.data.bones
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        sr, hr = root(f / FPS)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in soles:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            mw = o.matrix_world
            for i in range(0, len(me.vertices), 2):
                p = mw @ me.vertices[i].co
                sw, hw = -p.y + sr, p.z + hr
                pen = hw - hf(sw)
                # skip points just past a nosing edge (the overhang hangs over the lower tread)
                if pen < worst[0]:
                    worst = [pen, [f, o.name, round(sw, 3), round(hw, 3)]]
            e.to_mesh_clear()
        for s, _ in SIDES:
            Mf = P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted()
            for k in ("heel", "ball"):
                p = Mf @ getattr(A.FEET[s], k)
                w = Vector((-p.y + sr, p.z + hr))
                q = prev.get((s, k))
                if q is not None and abs(w.y - hf(w.x)) < 0.012 and abs(q.y - hf(q.x)) < 0.012:
                    d = (w - q).length
                    if d > slide[0]:
                        slide = [d, [s, k, f]]
                prev[(s, k)] = w
    A.stop(rig)
    return {"tread_penetration_mm": round(min(0.0, worst[0]) * 1000, 1), "tread_penetration_at": worst[1],
            "planted_slide_mm_per_frame": round(slide[0] * 1000, 2), "planted_slide_at": slide[1]}


# ------------------------------------------------------------------ crouch
def helmet_top():
    objs = [o for c in ("game_low", "gear_low") for o in bpy.data.collections[c].objects
            if o.type == "MESH" and not o.hide_render]
    dg = bpy.context.evaluated_depsgraph_get()
    hi = -1e9
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world
        for i in range(0, len(me.vertices), 3):
            hi = max(hi, (mw @ me.vertices[i].co).z)
        e.to_mesh_clear()
    return hi


# Wide staggered crouch (review 08d pass 2 #1): feet wide and turned out so the knees open and the
# pelvis drops without passing the geared hip flexion; left foot flat and forward, right heel up on
# the ball. The knees do the work: the trunk stays within about 30 deg of upright with a flat back, the
# forearms rest by the knees and the eyes are level, ready to move or shoot.
CROUCH_FEET = {"l": std(dx=0.14, dy=-0.22, yaw=30.0), "r": std(dx=0.14, dy=0.10, yaw=14.0, pitch=-44.0)}


def crouch_body(pz, **kw):
    b = dict(BASE, breath=0.0, pelvis=(0.0, 0.12, pz, 6.0, 0.0), hinge=13.0, lumbar=14.0, flex=5.0, twist=-4.0, neck=0.0, head_x=-25.0, arm_l=(11.0, 58.0, 64.0, -6.0), arm_r=(21.0, 63.0, 74.0, -4.0), curl=1.1)
    b.update(kw)
    return b


def solve_crouch(rig):
    """Pelvis drop that puts the top of the helmet at CROUCH_TOP (bisection)."""
    lo, hi = -0.85, -0.20
    for _ in range(16):
        mid = (lo + hi) / 2
        pose08d(rig, crouch_body(mid), CROUCH_FEET)
        if helmet_top() > CROUCH_TOP:
            hi = mid
        else:
            lo = mid
    pose08d(rig, crouch_body(lo), CROUCH_FEET)
    return lo, helmet_top()


def crouch_clips(rig, pz):
    cb = crouch_body(pz)
    # idle: 3 s loop, breathing and a slow look around
    def idle_fn(f):
        w = 2 * math.pi * f / 90
        b = dict(cb, pelvis=(0.0, 0.12, pz + 0.004 * math.sin(3 * w), 6.0, 0.0), flex=cb["flex"] + 1.2 * math.sin(3 * w),
                 head_z=14.0 * math.tanh(2.5 * math.sin(w)), head_y=2.0 * math.sin(2 * w))   # zero at frame 0: the crouch clips join here
        return b, CROUCH_FEET, None
    idle = FClip("crouch_idle", 90, idle_fn, loop=True, meta={"note": f"crouched: top of the helmet about {CROUCH_TOP} m"})
    stand = dict(M.STAND, lumbar=0.0)                      # idle's first pose
    # Folding at the hips on the way down and driving the hips up first on the way out: the trunk
    # leads into the crouch and is the last to come upright.
    m_ = mix(stand, cb, 0.5)
    half = dict(m_, pelvis=(0.0, 0.115, pz * 0.45, 3.0, 0.0), hinge=m_["hinge"] + 20.0, flex=m_["flex"] + 7.0, head_x=m_["head_x"] - 8.0,
                arm_l=(13.0, 48.0, 52.0, 2.0), arm_r=(12.0, 44.0, 56.0, 2.0))
    rise = dict(half, pelvis=(0.0, 0.125, pz * 0.34, 3.0, 0.0), hinge=m_["hinge"] + 25.0, arm_l=(15.0, 38.0, 44.0, 4.0), arm_r=(14.0, 36.0, 48.0, 4.0))
    # down: the left foot steps forward as the body drops, then the right steps back onto its ball;
    # up: the right foot steps in under the body as it rises, then the left steps back
    l_fwd, r_home = CROUCH_FEET["l"], M.idle_feet(pitch=-6.0)["r"]
    down = TClip("stand_to_crouch", [Key(0.0, stand, M.idle_feet()),
                                     Key(0.22, half, {"l": l_fwd, "r": r_home}, arc={"l": 0.05}),
                                     Key(0.50, cb, CROUCH_FEET, arc={"r": 0.03})],
                 meta={"note": "from the relaxed stance into crouch_idle"})
    up = TClip("crouch_to_stand", [Key(0.0, cb, CROUCH_FEET),
                                   Key(0.24, rise, {"l": l_fwd, "r": M.idle_feet()["r"]}, arc={"r": 0.04}),
                                   Key(0.55, stand, M.idle_feet(), arc={"l": 0.05})],
               meta={"note": "from crouch_idle back to the relaxed stance"})
    return [idle, down, up, crouch_walk(rig, pz)]


# The crouch trunk (bend at the hips and lower back, flat upper back) on a wide, turned-out walk
# gait; checked against the joint limits in every frame.
CROUCH_WALK = dict(stride=0.95, mid=0.25, hinge=16.0, flex=6.0, dz=None, lift=0.075, foot_x=0.13, toe_out=14.0, lumbar=22.0)


def crouch_walk(rig, pz, stride=None, mid=None, hinge=None, flex=None, dz=None, lift=None, foot_x=None, toe_out=None, lumbar=None):
    """The walk gait with a long stance, low lift and the crouched trunk; the ankle guard lifts the
    heel over the ball when the crouched shank leans past the ankle's range."""
    o = dict(CROUCH_WALK)
    o.update({k: v for k, v in dict(stride=stride, mid=mid, hinge=hinge, flex=flex, dz=dz, lift=lift, foot_x=foot_x,
                                     toe_out=toe_out, lumbar=lumbar).items() if v is not None})
    cb = crouch_body(pz, **{k: o[k] for k in ("hinge", "flex", "lumbar") if o[k] is not None})
    g = dict(A.GAITS["walk"], frames=34, stride=o["stride"], stance=0.62, ff=0.06, ho=0.34, pitch_hs=6.0, pitch_to=30.0,
             lift=o["lift"], lift_peak=0.40, foot_x=o["foot_x"], toe_out=o["toe_out"], mid=o["mid"])
    N = g["frames"]
    v = g["stride"] / (N / FPS)
    if o["dz"] is None:                        # pelvis offset that keeps the helmet top at CROUCH_TOP + 2 cm
        lo, hi = -0.3, 0.3
        for _ in range(10):
            o["dz"] = (lo + hi) / 2
            clip = crouch_walk(rig, pz, **{k: o[k] for k in ("stride", "mid", "hinge", "flex", "dz", "lift", "foot_x", "toe_out", "lumbar")})
            top = 0.0
            for f in (0, 8, 17, 25):
                clip.pose(rig, f)
                top = max(top, helmet_top())
            lo, hi = (lo, o["dz"]) if top > CROUCH_TOP + 0.02 else (o["dz"], hi)
        o["dz"] = lo

    def walk_fn(f):
        ph = (f % N) / N
        feet, cont = {}, {}
        for s, sx in SIDES:
            p = (ph + (0.0 if s == "l" else 0.5)) % 1.0
            Mx, ball, contact = A.foot_pose(g, A.FEET[s], p, sx)
            cont[s] = contact
            feet[s] = ("matrix", (Mx, ball))
        c = math.cos(2 * math.pi * ph)
        b = dict(cb, pelvis=(0.0, 0.10, pz + o["dz"] + 0.010 * math.cos(4 * math.pi * ph), -3.0 * c, 0.0), twist=3.0 * c,
                 head_z=0.0, neck=-2.0, head_x=-34.0, arm_l=(11.0, 34.0 - 15.0 * c, 56.0, -30.0), arm_r=(9.0, 30.0 + 15.0 * c, 60.0, -30.0))
        return b, feet, None, cont
    return FClip("crouch_walk", N, walk_fn, loop=True, meta={"referenceSpeed": round(v, 3), "note": "crouched walk, in place"},
                 markers=[("foot_l_down", 0.0), ("foot_r_down", round(N / FPS / 2, 4))])


# ------------------------------------------------------------------ downed (supine)
def settle(rig, k, objs, props):
    """Lay a supine key on the floor: tilt the whole body (G about X) until the lowest boot point
    and the lowest point of everything else (back, elbow) are level, then drop it onto the floor.
    The stowed launcher and carbine do not count: he would lie 20-30 cm above the ground on them.
    They sink into the ground under him. Returns (rx, lowest before the drop)."""
    boots = [o for o in objs if o.name.startswith("boot")]
    rest = [o for o in objs if not o.name.startswith("boot")]
    rx0, ry, rz, tx, ty, _ = k.body["G"]
    best = None
    for d in range(-10, 11, 2):
        b = dict(k.body, G=(rx0 + d, ry, rz, tx, ty, 0.0))
        M.pose(rig, b, k.feet)
        fl, bl = M.lowest_z(boots, 2), M.lowest_z(rest, 2)
        if best is None or abs(fl - bl) < best[0]:
            best = (abs(fl - bl), rx0 + d, min(fl, bl))
    k.body = dict(k.body, G=(best[1], ry, rz, tx, ty, -best[2]))
    return best[1], round(best[2] * 1000, 1)


def downed_clips(rig, objs, props):
    """Lying on the back (the ragdoll's end pose) -> up on the left elbow -> waving (review note 3).
    Built upright and turned onto the back by G about the pelvis (rx -90: front up, head toward
    +Y, behind the entity); each key is settled so the boots and the back both rest on the floor."""
    piv = Vector((0.0, -0.007, 1.0))
    M.PIVOT = piv
    Fl, Fr = A.FEET["l"], A.FEET["r"]
    # upright frame: the floor is the plane behind the back; a supine foot falls out, toes away
    lie_feet = {"l": ("ankle", (Fl.ankle.x + 0.16, Fl.ankle.y + 0.10, Fl.ankle.z, -28.0, 0.0)),
                "r": ("ankle", (Fr.ankle.x - 0.18, Fr.ankle.y + 0.12, Fr.ankle.z, -25.0, 0.0))}
    # the trunk rolls up onto the elbow and lifts the straight left leg: lower it so the heel stays down
    left = lambda dy: ("ankle", (Fl.ankle.x + 0.16, Fl.ankle.y + 0.10 + dy, Fl.ankle.z, -28.0, 0.0))      # noqa: E731
    # right knee up, sole flat on the floor (sole facing +y in the upright frame)
    knee_r = ("ankle", (Fr.ankle.x - 0.10, 0.06, 0.48, -85.0, 0.0))
    lie = dict(BASE, breath=0.0, pelvis=(0.0, 0.0, 0.0, 0.0, 0.0), hinge=-6.0, flex=-4.0, neck=-6.0, head_x=-6.0, head_z=22.0,
               arm_l=(4.0, -18.0, 18.0, -40.0), arm_r=(6.0, -16.0, 22.0, -40.0), curl=0.5, open_r=0.0,
               G=(-90.0, 0.0, 0.0, 0.0, 0.0, 0.0))
    look = dict(lie, head_z=0.0, head_x=10.0, neck=4.0, curl=0.8, arm_l=(14.0, -30.0, 50.0, -20.0))
    # on the left elbow: trunk raised about 35 deg and rolled a little to the left, the left upper
    # arm down to the floor under the shoulder, forearm forward along the floor
    prop = dict(look, hinge=12.0, flex=14.0, twist=10.0, lean=4.0, head_x=4.0, neck=8.0, head_z=-8.0,
                arm_l=(20.0, -45.0, 80.0, 0.0), arm_r=(50.0, -20.0, 110.0, 40.0), curl=1.0, open_r=0.7,
                G=(-90.0, -6.0, 0.0, 0.0, 0.0, 0.0))           # right hand open on the lower carrier (review 08d pass 2 #5)
    up = dict(prop, hinge=16.0, flex=18.0, twist=12.0, head_x=0.0, neck=10.0, arm_l=(22.0, -50.0, 85.0, -40.0),
              G=(-90.0, -8.0, 0.0, 0.0, 0.0, 0.0))
    # wave (review 08d pass 2 #2): the open hand about 0.4 m above the head and 0.15-0.2 m out to the
    # right, elbow nearly straight (searched in the propped pose); left hand palm down, half-fist
    WAVE_ARM = (-14.0, 100.0, 25.0, 0.0)
    settle_k = dict(up, flex=16.5, neck=9.0, arm_r=WAVE_ARM, head_z=-20.0, curl=0.9, open_r=1.0)
    keys = [Key(0.00, lie, lie_feet), Key(0.35, look, {"l": lie_feet["l"], "r": knee_r}),
            Key(0.70, prop, {"l": left(0.025), "r": knee_r}), Key(1.15, up, {"l": left(0.055), "r": knee_r}),
            Key(1.60, settle_k, {"l": left(0.055), "r": knee_r})]
    floors = {}
    for k in keys:
        floors[f"downed_recover_{k.t}_settle"] = settle(rig, k, objs, props)
    rec = TClip("downed_recover", keys, pivot=piv, props=props, guard=False,
                meta={"startPose": "supine", "blendIn": 0.4,
                      "note": "after the game's ragdoll (about 3 s after death): blend from the ragdoll pose to the first frame "
                              "over blendIn s; lies on its back along the entity's forward axis, head toward -Z (behind the "
                              "entity), pelvis over the root; ends on the left elbow; continue with downed_wave"},
                markers=[("downed_elbow", 1.15)])
    end = keys[-1].body
    # wave: from recover's end pose, the hand swings side to side about the elbow, 0.8 s a wave
    wk = []
    for i in range(7):
        w = 0.0 if i in (0, 6) else (1.0 if i % 2 else -1.0)
        a0, a1, a2, a3 = WAVE_ARM
        wk.append(Key(i * 0.4, dict(end, arm_r=(a0 + 16.0 * w, a1, a2 + 20.0 * w, a3 + 20.0 * w),
                                    twist=end["twist"] - 5.0 * w, lean=end["lean"] + 3.0 * w,
                                    head_y=end["head_y"] + 6.0 * w, head_z=end["head_z"] - 7.0 * w), keys[-1].feet))
    # every key keeps the settled turn and height of recover's last pose, so the clips join and the back stays put
    wave = TClip("downed_wave", wk, pivot=piv, props=props, loop=True, guard=False,
                 meta={"note": "loop after downed_recover: on the left elbow, waving with the right hand"})
    return [rec, wave], floors


# ------------------------------------------------------------------ props
class Props(WA.Props):
    def stowed_roots(self):
        return [root for copies in self.stow.values() for _, root in copies]

    def place_08d(self, clip, f):
        """Everything stowed, except the carbine in the right hand for clips paired with it."""
        self.place(None, f)
        if clip is not None and clip.meta.get("pairedWith") == "rifle_generic":
            for sk, root in self.stow["medium"]:
                WA.show(root, False)
            root = self.hand["medium"]
            WA.show(root, True)
            root.matrix_world = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH
            bpy.context.view_layer.update()


def prop_floor(props):
    """Lowest point of the stowed weapons (crouch: the carbine muzzle hangs low)."""
    roots = props.stowed_roots()
    objs = [o for r in roots for o in WA.tree_of(r) if o.type == "MESH" and not o.hide_render]
    return M.lowest_z(objs, 2)


def prop_fixture(props, clip, lo, hi):
    """Deepest prop vertex inside the fixture box (the carbine in hand, the stowed launcher)."""
    objs = [o for r in props.stowed_roots() + [props.hand["medium"]] for o in WA.tree_of(r) if o.type == "MESH" and not o.hide_render]
    return M.box_penetration(objs, lo, hi)


def ground_slide(rig, clip, act, slot, v):
    """Planted-foot slide of an in-place gait in the ground frame (moving back at v): heel and
    ball within 1 cm of the floor in two frames running."""
    A.play(rig, act, slot)
    P, B = rig.pose.bones, rig.data.bones
    prev, slide = {}, [0.0, None]
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        for s, _ in SIDES:
            Mf = P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted()
            for k in ("heel", "ball"):
                p = Mf @ getattr(A.FEET[s], k)
                p = Vector((p.x, p.y - v * f / FPS, p.z))
                q = prev.get((s, k))
                if q is not None and p.z < 0.01 and q.z < 0.01 and (p - q).xy.length > slide[0]:
                    slide = [(p - q).xy.length, [s, k, f]]
                prev[(s, k)] = p
    A.stop(rig)
    return {"planted_slide_mm_per_frame": round(slide[0] * 1000, 2), "planted_slide_at": slide[1], "slide_frame": "ground"}


# ------------------------------------------------------------------ diagnostics
def diag_frames(rig, clip, act, slot):
    """DIAG08D=<clip>: per frame and foot, the IK target and the actual foot (ball, heel in the
    world or stair frame), target / actual / shank pitch, and the lowest point of each sole."""
    A.play(rig, act, slot)
    P, B = rig.pose.bones, rig.data.bones
    fc = getattr(clip, "floor_check", None)
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        sr, hr = fc[1](f / FPS) if fc else (0.0, 0.0)
        fr = lambda p: (round(-p.y + sr, 3), round(p.z + hr, 3))      # noqa: E731
        row = [f"f{f:02d}"]
        for s, _ in SIDES:
            foot = A.FEET[s]
            tb, th = _foot_pts(foot, P[f"ctrl_foot_ik_{s}"].matrix)
            Mf = P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted()
            ab, ah = Mf @ foot.ball, Mf @ foot.heel
            who = []
            lo = M.lowest_z([bpy.data.objects[f"boot_sole_{s}"]], 1, who)
            row.append(f"{s}: tgt b{fr(tb)} h{fr(th)} act b{fr(ab)} h{fr(ah)} pitch t{A.foot_pitch(foot, P[f'ctrl_foot_ik_{s}'].matrix):.0f}"
                       f" a{A.foot_pitch(foot, Mf @ foot.M0):.0f} sh{A.shank_pitch(rig, s):.0f} sole{lo * 1000 + hr * 1000:.0f}")
        lims = getattr(clip, "_lims", None)
        if lims:
            bad = []
            for n, lim in lims[0].items():
                ang = R.local_angles(rig, n, lims[1][n], lim)
                o = [round(max(lim[k][0] - ang[k], ang[k] - lim[k][1], 0.0), 1) for k in range(3)]
                if max(o) > 1.5:
                    bad.append(f"{n}{[round(x) for x in ang]}over{o}")
            row.append("LIM " + " ".join(bad))
        print("DIAG08D", " | ".join(row))
    A.stop(rig)


# ------------------------------------------------------------------ main
def main():
    C.load_stage("08c_motion")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rig_report = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rig_report["limits_local_xyz_deg"], rig_report["limit_euler_order"]
    names = A.deform_names(rig)
    objs = M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:      # prop copies saved with earlier stages
        bpy.data.objects.remove(o)
    props = Props(rig)
    props.place(None, 0)
    report = {"stage": "08d_motion", "pass": PASS, "fps": FPS, "clips": {}, "solve": {}}
    clips = []
    want = lambda *n: not only or any(x in only for x in n)      # noqa: E731
    if want("vault_low"):
        clips.append(join_gait(rig, vault_low_walk(rig), "walk", 2.8))
    if want("vault_low_run"):
        clips.append(join_gait(rig, vault_low_run(rig), "run", 3.5))
    if want("vault_medium"):
        clips.append(join_gait(rig, vault_medium(rig), "run", 3.383))
    for c in clips:                                              # no planted leg over-stretched
        report["solve"][f"{c.name}_pelvis_lowered_mm"] = fit_travel(rig, c)
    if want("stairs_up"):
        clips.append(stairs(rig, True))
    if want("stairs_down"):
        clips.append(stairs(rig, False))
    if want("crouch_idle", "crouch_walk", "stand_to_crouch", "crouch_to_stand"):
        pz, top = solve_crouch(rig)
        report["solve"]["crouch_pelvis_drop_m"] = round(pz, 3)
        report["solve"]["crouch_helmet_top_m"] = round(top, 3)
        clips += [c for c in crouch_clips(rig, pz) if want(c.name)]
    if want("downed_recover", "downed_wave"):
        dc, floors = downed_clips(rig, objs, props)
        report["solve"].update(floors)
        clips += [c for c in dc if want(c.name)]
    acts = {}
    for clip in clips:
        frames = []
        with C.rig_only():
            for f in range(clip.N + 1):
                clip.pose(rig, f % clip.N if (clip.loop and isinstance(clip, FClip)) else f)
                frames.append(A.capture(rig, names))
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            m = act.pose_markers.new(n)
            m.frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        if os.environ.get("DIAG08D") == clip.name:
            clip._lims = (limits, orders)
            diag_frames(rig, clip, act, slot)
        fx = clip.fixture
        clip.fixture = None if getattr(clip, "floor_check", None) else fx
        out = M.check(rig, clip, act, slot, objs, limits, orders)
        clip.fixture = fx
        if isinstance(clip, FClip) and clip.loop and clip.meta.get("referenceSpeed") and not getattr(clip, "floor_check", None):
            out.update(ground_slide(rig, clip, act, slot, clip.meta["referenceSpeed"]))
        if getattr(clip, "floor_check", None):
            out.update(stair_check(rig, clip, act, slot))
            out.pop("floor_penetration_mm", None)
            out.pop("lowest_at", None)
            out["pelvis_z_mm"] = clip.pelvis_z_mm
        if clip.name.startswith("crouch") or clip.name.endswith("crouch") or clip.name.startswith("downed") or fx is not None:
            A.play(rig, act, slot)
            low, top, pfix = 9.0, 0.0, [0.0, None]
            for f in range(0, clip.N + 1, 2):
                bpy.context.scene.frame_set(f)
                props.place_08d(clip, f)
                low = min(low, prop_floor(props))
                top = max(top, helmet_top()) if clip.name.startswith("crouch") or clip.name.endswith("crouch") else top
                if fx is not None:
                    d, nm = prop_fixture(props, clip, *fx)
                    if d > pfix[0]:
                        pfix = [d, [f, nm]]
            A.stop(rig)
            props.place(None, 0)
            out["props_lowest_mm"] = round(low * 1000, 1)
            if top:
                out["helmet_top_max_m"] = round(top, 3)
            if fx is not None:
                out["props_fixture_penetration_mm"] = round(pfix[0] * 1000, 1)
                out["props_fixture_penetration_at"] = pfix[1]
        out["markers"] = [{"name": n, "time": round(t, 4)} for n, t in clip.markers]
        out["meta"] = clip.meta
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps(out))
    if only:
        prev_path = C.RENDERS / "08d_motion_report.json"
        if prev_path.exists():
            prev = json.loads(prev_path.read_text())
            prev["clips"].update(report["clips"])
            prev["solve"].update(report["solve"])
            report = prev
        C.write_report("08d_motion_report", report)
    else:
        C.write_report("08d_motion_report", report)
        C.save_stage("08d_motion")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    for name, (clip, act, slot) in acts.items():
        render(rig, clip, act, slot, props)


def render(rig, clip, act, slot, props):
    n = clip.N
    name = clip.name
    wall = M.fixture_box(clip.fixture) if clip.fixture is not None else None
    every = sorted({int(round(i * n / 9)) for i in range(10)})
    if name.startswith("vault"):
        strip08d(rig, act, slot, props, clip, every, "left", res=(560, 1080), follow=True)
        strip08d(rig, act, slot, props, clip, every[2:8], "three_quarter_high", res=(800, 900), frame=(-0.2, 2.1), follow=True)
    elif name.startswith("stairs"):
        strip08d(rig, act, slot, props, clip, every, "left", res=(480, 1080), frame=(-0.6, 1.9),
                 scenery=lambda f: stair_meshes(clip, f / FPS))
    elif name.startswith("downed"):
        strip08d(rig, act, slot, props, clip, every[::2], "left_high", res=(1400, 800), frame=(-0.4, 1.6), target_y=0.25)
        strip08d(rig, act, slot, props, clip, every[::3], "three_quarter_high", res=(1400, 800), frame=(-0.4, 1.6), target_y=0.25)
    else:
        strip08d(rig, act, slot, props, clip, every[::2], "left", res=(560, 1080))
        strip08d(rig, act, slot, props, clip, every[::3], "three_quarter_r", res=(560, 1080))
    if wall is not None:
        bpy.data.objects.remove(wall)


def stair_meshes(clip, t):
    """Review-only treads of a stairs clip at time t, placed relative to the in-place root (which
    the game moves along the pitch line)."""
    hf, root = clip.floor_check
    sr, hr = root(t)
    G = STAIR["going"]
    out = []
    for j in range(-1, 7):
        h = hf((j + 0.5) * G) - hr
        lo = Vector((-0.8, -((j + 1) * G - sr), -0.6 - hr))
        hi = Vector((0.8, -(j * G - sr), h))
        out.append(M.fixture_box((Vector((lo.x, min(lo.y, hi.y), lo.z)), Vector((hi.x, max(lo.y, hi.y), hi.z)))))
    return out


def strip08d(rig, act, slot, props, clip, frames, view, res=(420, 1080), frame=None, target_y=0.0, follow=False, scenery=None):
    A.play(rig, act, slot)
    paths = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        props.place_08d(clip, f)
        extra = scenery(f) if scenery else []
        ty = (rig.matrix_world @ rig.pose.bones["pelvis"].head).y if follow else target_y
        paths += C.render_views(f"{PASS}_{clip.name}_{view}_f{f:03d}", views=(view,), res=res, frame=frame, target_y=ty)
        for o in extra:
            bpy.data.objects.remove(o)
    C.contact_sheet(paths, f"{PASS}_{clip.name}_{view}")
    for p in paths:
        p.unlink()
    A.stop(rig)


if __name__ == "__main__":
    main()
