"""Stage 08t: up a wall on the rope of the grappling hook (asset contract section 15, "Clips").

    npm run char -- <character> --stage 08t
    NO_RENDER=1  skip the pictures;  ONLY=grapple_climb  build only these (does not save);  PROBE=1  poses and pictures only
    VIEWS=left,back  FR=0,10  SIZE=480
    CLEAR=1  how deep his body and the stowed guns go into the real window, frame by frame; OUTFIT=<07_skin.blend>  with that outfit instead

How it is done for real: US Army FM 90-10-1 (1993), 5-12 and 5-13, and FM 3-06.11 (2002), 3-11: the hook goes into a corner of the window or over the
roof, he pulls on the rope until it bites, climbs with the long gun slung, and goes in over the sill with one leg first, sideways and low.
Here a small rope clamp at his belt follows him up and holds when he stops, so his right hand is free for the pistol at any time.

His root is under him as when he stands, and rises with him. The wall's face is WALL metres ahead of it, the rope comes down ROPE metres ahead.
Hands and feet that hold stay where they are on the rope and the wall while the root rises.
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
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
H = importlib.import_module("08h_prone")
MC = importlib.import_module("motion_curves")
N8 = importlib.import_module("08n_parachute")
RP = importlib.import_module("08r_rappel")

PASS = "08t-6"
FPS, SIDES, V, T3, X, Y, Z = 30, M.SIDES, Vector, Matrix.Translation, M.X, M.Y, M.Z
KIT = C.REPO / "art" / "equipment" / "grapple_generic"
SPEC = json.loads((KIT / "equipment.json").read_text())
RP.SPEC["rope"]["radius"] = SPEC["rope"]["radius"]                # the hands close round this thinner rope
RP.GRIP_AT = (0.036, -0.002)
RP.THUMB_IN, RP.THUMB = 1.4, dict(off=(20.0, 17.0), a=(-40, 31), b=(-60, 16), c=(-75, 11))      # and the thumb over the fingers, which reach all the way round
WALL, ROPE = 0.77, 0.31                                          # m ahead of his root: the wall's face, the rope
WALL0, NEAR = 0.72, WALL - 0.72                                  # the ways in and up are written for a wall this near: he comes NEAR metres closer in the last pull
CYCLE, RISE = 0.8, 0.76                                          # s and m for one climbing cycle (each hand and each foot once)
HIP = 0.135                                                      # m his hips are behind where they stand: legs nearly straight against the wall
rot = RP.rot

# ------------------------------------------------------------------ poses
# Q tips him (- = back), hip: from where it is when he stands; foot_*: x outward from the middle, height of the ball over the root, heel away from the wall (deg), toes out (deg), off the wall (m)
HANG = dict(RP.DOWN, Q=(-30.0, 0.0, 0.0), hip=(0.0, HIP, -0.05), flex=15.0, twist=0.0, lean=0.0, neck=6.0, neck_y=0.0, head_x=-6.0, head_y=0.0, head_z=0.0, clav_l=10.0, clav_r=6.0, up=1.0,
            foot_l=(0.17, 1.05, 2.0, 8.0, 0.0), foot_r=(0.20, 0.88, 5.0, 10.0, 0.0), gun=0.0, gun_at=(0.0, 0.0, 0.0), gun_way=(0.0, 0.0), pole_r=(-0.5, 0.3, -0.6))
for s_, z_ in (("l", 1.60), ("r", 1.42)):
    HANG.update(RP.side(s_, pt=(0.0, -ROPE, z_), ax=(0.0, 0.0, 1.0), elb=(0.75, 0.25, -0.75), grip=2.7, on=1.0, hips=0.0, guide=0.0))


def foot_on_wall(s, spec):
    """The foot's control: its ball on the wall, toes up (5 values), or anywhere: x, y, z of the ball, toes down +, toes out, heading (+ to his left), roll."""
    sx, F = 1 if s == "l" else -1, A.FEET[s]
    x, y, z, pitch, out, face, roll = spec if len(spec) == 7 else on_wall(s, spec)
    ball = V((F.ball.x, F.ball.y, 0.0))
    return T3(V((x, y, z))) @ (rot(Z, face) @ rot(X, pitch) @ rot(Y, roll) @ rot(Z, sx * out)).to_matrix().to_4x4() @ T3(-ball) @ F.M0


SOLES = {}                                                       # per side: points under the boot in the resting body, as (bone, its frame, points)
FACE_TOP = 9.0                                                   # m over his root's start: up to here there is wall in front of him


def soles(rig):
    B = rig.data.bones
    for s, _ in SIDES:
        o = bpy.data.objects[f"boot_sole_{s}"]
        ps = [o.matrix_world @ v.co for v in o.data.vertices]
        turn = B[f"ball_{s}"].matrix_local.translation.y
        SOLES[s] = [(f"{n}_{s}", [B[f"{n}_{s}"].matrix_local.inverted() @ p for p in ps if (p.y < turn) == (n == "ball")][::3]) for n in ("foot", "ball")]


def under_hand(rig, s, sill):
    """How far (m) the lowest of hand and fingers is under the top of the sill or of the frame's rail behind it."""
    bpy.context.view_layer.update()
    deep = 0.0
    for n in ("hand", *(f"{k}_0{i}" for k in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2, 3))):
        pb = rig.pose.bones[f"{n}_{s}"]
        for p in (pb.head, pb.head.lerp(pb.tail, 0.5), pb.tail):
            in_ = -WALL - p.y
            if -OUT - 0.02 < in_ < 0.32:
                over = sill + (0.055 if 0.08 < in_ < 0.22 else 0.0) + (0.002 if n == "hand" else 0.004) - p.z
                deep = max(deep, over if over < 0.25 else 0.0)
    return deep


def into_wall(rig, s, top):
    """How deep (m) the sole is in the wall's face, for a boot outside it."""
    P = rig.pose.bones
    if P[f"foot_{s}"].matrix.translation.y < -WALL:
        return 0.0
    ps = [P[n].matrix @ p for n, pts in SOLES[s] for p in pts]
    return max([0.0] + [(-WALL - p.y) * ease((top - p.z) / 0.06) for p in ps])


def on_wall(s, spec):
    x, z, heel, out, off = spec
    return ((x if s == "l" else -x), -WALL + off, z, -90.0 + heel, out, 0.0, 0.0)


def gun_frame(at, yaw, pitch, roll=0.0):
    """A pistol's root with its grip at `at`; yaw + to his left from straight at the wall, pitch + up."""
    y, p = math.radians(yaw), math.radians(pitch)
    f = V((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    side = V((math.cos(y), math.sin(y), 0.0))                    # its left
    up = side.cross(f) * -1
    up = up if up.z > -1e-6 else -up
    m = Matrix((up.cross(f), -f, up)).transposed()
    return T3(at) @ (m @ rot(Y, roll).to_matrix()).to_4x4()


def set_gun(rig, b):
    """The right hand with the pistol: gun_at, gun_way (yaw, pitch), gun_roll; `gun` 0..1 over the arm as it is."""
    w = min(1.0, max(0.0, b["gun"]))
    if w < 1e-3:
        return
    P, B = rig.pose.bones, rig.data.bones
    gun = gun_frame(V(b["gun_at"]), *b["gun_way"], b.get("gun_roll", 0.0))
    for key, where in (("hol", lambda: WA.stowed(rig, "light")), ("lau", lambda: P["thigh_r"].matrix @ PLACE)):
        k = min(1.0, max(0.0, b.get(key, 0.0)))                  # from there to its place on his thigh
        if k > 0:
            to = where()
            gun = Matrix.LocRotScale(gun.translation.lerp(to.translation, k), gun.to_quaternion().slerp(to.to_quaternion(), k), None)
    sock = gun @ WA.ATTACH.inverted()
    hand = sock @ B["socket_hand_r"].matrix_local.inverted() @ B["hand_r"].matrix_local
    old = P["hand_r"].matrix.copy()
    el = P["lowerarm_r"].matrix.translation.copy()
    rig["ik_arm_r"] = 1.0
    P["ctrl_hand_ik_r"].matrix = Matrix.LocRotScale(old.translation.lerp(hand.translation, w), old.to_quaternion().slerp(hand.to_quaternion(), w), None)
    sh = P["upperarm_r"].matrix.translation
    pole = sh.lerp(hand.translation, 0.5) + V(b["pole_r"]).normalized() * 0.5
    R.move_to(rig, "ctrl_elbow_pole_r", pos=el.lerp(pole, w))
    rig.update_tag()
    bpy.context.view_layer.update()
    WA.grip_hand(rig, "r", b.get("gun_grip", 2.35) * w, thumb=0.8)
    bpy.context.view_layer.update()
    b["_miss"] = (P["hand_r"].matrix.translation - hand.translation).length * 1000 if w > 0.99 else 0.0


def climb_body(rig, b):
    """The hips in the air (08r), the feet on the wall, the hands on the rope or round the pistol."""
    P = rig.pose.bones
    b = dict(b, air=1.0, air_l=1.0, air_r=1.0)
    if b["gun"] > 0.5:
        b["on_r"] = 0.0
    miss = RP.body(rig, b, M.idle_feet(), None, Matrix.Identity(4))
    for again in range(4 if b.get("sill") else 0):               # an open hand lies on the sill and on the frame's lower rail, not in them
        deep = {s: under_hand(rig, s, b["sill"]) * ease((1.4 - b[f"grip_{s}"]) / 0.6) for s, _ in SIDES}
        if max(deep.values()) < 0.003:
            break
        for s, d in deep.items():
            b[f"pt_{s}"] = (*b[f"pt_{s}"][:2], b[f"pt_{s}"][2] + d)
        miss = RP.body(rig, b, M.idle_feet(), None, Matrix.Identity(4))
    for s, sx in SIDES:
        spec = b[f"foot_{s}"]
        spec = tuple(spec) if len(spec) == 7 else on_wall(s, spec)
        floor, wall = 1 - ease((-5 - spec[3]) / 20), ease((-50 - spec[3]) / 20)      # what it stands on, as far as its tilt tells
        for again in range(3):
            m = foot_on_wall(s, spec)
            P[f"ctrl_foot_ik_{s}"].matrix = m
            bpy.context.view_layer.update()                      # the knee pole hangs on the foot control
            hip, ank = P[f"thigh_{s}"].matrix.translation, m @ A.FEET[s].M0.inverted() @ A.FEET[s].ankle
            P[f"ctrl_knee_pole_{s}"].matrix = T3((hip + ank) / 2 + V(b.get(f"kn_{s}", (sx * 0.07, -0.05, 0.5))).normalized() * 0.5)
            bpy.context.view_layer.update()
            toes = (P[f"foot_{s}"].matrix @ rig.data.bones[f"foot_{s}"].matrix_local.inverted()).to_3x3() @ V((0, -1, 0))
            down = math.degrees(math.asin(max(-1.0, min(1.0, -toes.z))))
            more = floor * max(0.0, down - max(0.0, spec[3]))    # the ankle bends no further: the heel lifts, the ball stays
            if more < 1.0:
                break
            spec = (*spec[:3], spec[3] + more * 0.8, *spec[4:])
        into = math.degrees(math.asin(max(-1.0, min(1.0, -toes.y))))
        bend = min(55.0, max(0.0, floor * down, wall * into))    # the toes stay flat on it
        P[f"ball_{s}"].rotation_quaternion = (1, 0, 0, 0)
        if bend > 0.5:
            R.rotate(rig, f"ball_{s}", -X, bend)
        for again in range(3):                                   # the sole lies on the wall, not in it
            bpy.context.view_layer.update()
            deep = into_wall(rig, s, b.get("top", FACE_TOP))
            if deep < 0.002:
                break
            spec = (spec[0], spec[1] + deep, *spec[2:])
            m = foot_on_wall(s, spec)
            P[f"ctrl_foot_ik_{s}"].matrix = m
            bpy.context.view_layer.update()
            ank = m @ A.FEET[s].M0.inverted() @ A.FEET[s].ankle
        miss["foot_" + s] = (P[f"foot_{s}"].matrix.translation - ank).length * 1000
    set_gun(rig, b)
    if "_miss" in b:
        miss["gun"] = b["_miss"]
    return miss


# ------------------------------------------------------------------ clips
def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Loop(M.Clip):
    """A loop worked out frame by frame by `at(t)`."""

    def __init__(self, name, length, at, **meta):
        super().__init__(name, [M.Key(0.0, HANG, M.idle_feet()), M.Key(length, HANG, M.idle_feet())], loop=True, meta={"ropeAhead": ROPE, "wallAhead": WALL, **meta})
        self.at = at

    def pose(self, rig, f, lift=0.0):
        return climb_body(rig, self.at((f % self.N) / FPS))


def climbing(t):
    """Hand over hand, each foot a step up while the hand of the other side pulls."""
    ph, w = t / CYCLE, 2 * math.pi
    b = dict(HANG)
    hold_h, hold_f = 0.64, 0.60                                  # share of the cycle each hand and foot holds

    def limb(p, hold, low, high):
        """Height over the root, and 0..1..0 through the way back up."""
        p %= 1.0
        if p < hold:
            return high - RISE * p, 0.0
        u = (p - hold) / (1 - hold)
        end = high - RISE * hold
        k = u * u * u * (u * (6 * u - 15) + 10)
        v = -RISE * (1 - hold)                                   # it leaves and arrives with the speed of what it holds
        h = v * (u - 10 * u ** 3 + 15 * u ** 4 - 6 * u ** 5) + 0 * k
        return end + (high - end) * k + h * 0.35, math.sin(math.pi * u)
    for s, off in (("l", 0.0), ("r", 0.5)):
        z, free = limb(ph + off, hold_h, 0, 1.755)
        sx = 1 if s == "l" else -1
        b[f"pt_{s}"] = (sx * 0.055 * free, -ROPE + 0.05 * free, z)
        b[f"grip_{s}"] = 2.7 - 1.3 * min(1.0, free * 1.6)
        b[f"elb_{s}"] = (0.78, 0.25 - 0.1 * free, -0.72)
        q, up = limb(ph + off + 0.47, hold_f, 0, 1.15)
        b[f"foot_{s}"] = (0.16 if s == "l" else 0.175, q, 1.0 + 16.0 * up + 16 * (1.15 - q), 9.0, 0.12 * up)
    # his weight goes to the arm that pulls and comes up with every pull
    a = math.sin(w * (ph - 0.06))
    p2 = math.sin(2 * w * (ph - 0.10))
    b["hip"] = (0.055 * a, HIP - 0.045 * p2, -0.05 + 0.060 * p2)
    b["Q"] = (-24.0 + 7.5 * p2, 6.0 * a, 10.0 * a)
    b["twist"], b["lean"], b["flex"] = 12.0 * a, -7.0 * a, 16.0 - 9.0 * p2
    b["clav_l"], b["clav_r"] = 12.0 + 12.0 * math.cos(w * ph), 12.0 - 12.0 * math.cos(w * ph)
    b["neck"], b["head_x"], b["head_z"] = -4.0 + 2 * p2, -20.0 + 2.5 * p2, -9.0 * a
    return b


SIDE_T, SIDE_M = 26 / 30, 1.30                                     # s and m to the side for one cycle (each foot once)


def sideways(d):
    """Running along the wall on the taut rope, d = 1 to his left: short springy steps, chest and eyes turned where he goes. The game tilts his root with the rope."""
    def at(t):
        ph, w = t / SIDE_T, 2 * math.pi
        b = dict(HANG)
        hold = 0.42
        for s, sx, off in (("l", 1, 0.0), ("r", -1, 0.5)):
            p = (ph + off) % 1.0
            mid = sx * 0.16 - d * 0.07                           # his feet stay a little behind: he pushes himself along
            half = SIDE_M * hold / 2
            if p < hold:
                x, up = mid + d * (half - SIDE_M * p), 0.0
            else:
                u = (p - hold) / (1 - hold)
                k = u * u * u * (u * (6 * u - 15) + 10)
                v = -SIDE_M * (1 - hold)
                x = mid + d * (-half + 2 * half * k + v * (u - 10 * u ** 3 + 15 * u ** 4 - 6 * u ** 5) * 0.35)
                up = math.sin(math.pi * u)
            lead = 0.05 if sx == d else -0.03
            b[f"foot_{s}"] = (sx * x, (0.98 if s == "l" else 0.94) + lead + 0.17 * up, 3.0 + 18.0 * up, 10.0 + 20.0 * sx * d, 0.22 * up)
        hop, a = math.sin(2 * w * (ph - 0.12)), math.sin(w * (ph - 0.05)) * d
        b["Q"] = (-29.0 + 3.0 * hop, -3.0 * d + 6.0 * a, 14.0 * d + 9.0 * a)
        b["hip"] = (0.05 * a, HIP - 0.05 + 0.025 * hop, 0.05 * hop - 0.06)
        b["twist"], b["lean"], b["flex"] = 8.0 * d - 10.0 * a, 8.0 * d, 15.0 - 4.0 * hop
        b["head_z"], b["head_x"], b["neck"] = 30.0 * d, -4.0, 2.0 + 1.5 * hop
        b["pt_l"], b["pt_r"] = (0.0, -ROPE, 1.60), (0.0, -ROPE, 1.42)
        return b
    return at


def hanging(base, amp=1.0):
    def at(t):
        w = lambda s, *a: N8.wave(t, s, *a, period=4.0) * amp                    # noqa: E731
        b = dict(base, Q=(base["Q"][0] + w(1, 0.8, 0.3), base["Q"][1] + w(2, 0.8, 0.3), base["Q"][2] + w(3, 1.4, 0.5)), flex=base["flex"] + w(4, 1.6, 0.4), hip=tuple(v + w(5 + i, .006, .002) for i, v in enumerate(base["hip"])),
                 head_z=base["head_z"] + w(9, 7.0, 3.0) * (0.25 if base["gun"] else 1.0), head_x=base["head_x"] + w(10, 2.0, 1.0) * (0.3 if base["gun"] else 1.0))
        if base["gun"]:
            b["gun_at"] = tuple(v + w(12 + i, .005, .002) for i, v in enumerate(base["gun_at"]))
        return b
    return at


KN = {"kn_l": (0.07, -0.05, 0.5), "kn_r": (-0.07, -0.05, 0.5)}
FLOOR = {"kn_l": (0.06, -0.5, 0.05), "kn_r": (-0.06, -0.5, 0.05)}
PLACE = Matrix.Identity(4)                                       # the launcher's place in the frame of thigh_r: thigh_place() in main()


class Way(M.Clip):
    """Poses in the frame where he starts, run through smoothly; `way`: s, x, y, z of his root, which the game moves."""

    def __init__(self, name, poses, way=None, markers=(), head=None, tail=None, **meta):
        super().__init__(name, [M.Key(t, HANG, M.idle_feet()) for t, _ in poses], loop=False, markers=list(markers), meta={"ropeAhead": ROPE, "wallAhead": WALL, **meta})
        self.ts, self.way, self.head, self.tail = [t for t, _ in poses], way, head, tail       # head, tail: (clip, from, to): blended out of and into another clip
        full = []
        for _, b in poses:
            b = {**KN, "hol": 0.0, "lau": 0.0, "gun_grip": 2.35, **b}
            for s, _ in SIDES:
                if len(b[f"foot_{s}"]) == 5:
                    b[f"foot_{s}"] = on_wall(s, b[f"foot_{s}"])
            full.append({k: v if isinstance(v, tuple) else (float(v),) for k, v in b.items() if k != "_miss"})
        self.vals = {k: [b[k] for b in full] for k in full[0]}
        self.single = {k for k, v in poses[0][1].items() if not isinstance(v, tuple)} | {"hol", "lau", "gun_grip"}
        if way:
            self.meta["rootPath"] = {"comment": "of his root from where he started: [s, forward m, left m, up m, turn deg]", "keys": [[t, *(round(v, 4) for v in ((self.root(0) - self.root(t)).y, (self.root(t) - self.root(0)).x, (self.root(t) - self.root(0)).z)), 0.0] for t in [round(f / FPS, 4) for f in range(self.N + 1)]]}

    def root(self, t):
        if not self.way:
            return V((0, 0, 0))
        ts = [w[0] for w in self.way]
        return V(MC.tuple_track(ts, [w[1:] for w in self.way], min(max(t, ts[0]), ts[-1]), MC.segment(ts, min(max(t, ts[0]), ts[-1]))))

    def at(self, t):
        i = MC.segment(self.ts, t)
        b = {k: tuple(MC.tuple_track(self.ts, v, t, i)) for k, v in self.vals.items()}
        return {k: v[0] if k in self.single else v for k, v in b.items()}

    def pose(self, rig, f, lift=0.0):
        return climb_body(rig, dict(self.at(f / FPS), top=SILL + 0.02 if "window" in self.name else SILL - 0.10 if "roof" in self.name else FACE_TOP, sill=SILL if "window" in self.name else 0.0))


def flat(b):
    """A pose of the climbing loop with its feet as places, so that they can go anywhere."""
    return dict(b, **{f"foot_{s}": on_wall(s, b[f"foot_{s}"]) for s, _ in SIDES if len(b[f"foot_{s}"]) == 5})


LOW = 0.18                                                       # m: the last pull starts this much lower than the poses below are written for


def lowered(b, d):
    """The whole pose d metres lower."""
    z = lambda v: (v[0], v[1], v[2] - d)                         # noqa: E731
    return dict(b, hip=z(b["hip"]), pt_l=z(b["pt_l"]), pt_r=z(b["pt_r"]), foot_l=z(b["foot_l"]) + b["foot_l"][3:], foot_r=z(b["foot_r"]) + b["foot_r"][3:])


ROPE_HAND = dict(ax=(0.0, 0.0, 1.0), elb=(0.75, 0.25, -0.75), grip=2.7, on=1.0, hips=0.0, guide=0.0)
def nearer(poses):
    """All poses but the first NEAR metres closer to the wall."""
    y = lambda v: (v[0], v[1] - NEAR, *v[2:])                     # noqa: E731
    return poses[:1] + [(t, dict(b, **{k: y(b[k]) for k in ("hip", "pt_l", "pt_r", "foot_l", "foot_r")})) for t, b in poses[1:]]


PALM = dict(elb=(0.85, 0.55, -0.10), grip=0.15, on=1.0, hips=0.0, guide=0.0)


def on_top(s, x, y, z, turn=0.0):
    """A flat hand on a ledge, fingers ahead (turn: deg, inwards)."""
    sx, a = 1 if s == "l" else -1, math.radians(turn)
    return RP.side(s, pt=(x, y, z + 0.030), ax=(-sx * math.cos(a), sx * 0.0 - math.sin(a) * -1.0, 0.0), **PALM)


def hooking_up():
    """The launcher goes back on his thigh, he snaps the clamp at his belt on to it and steps on to the wall."""
    end = flat(climbing(0.0))
    st = dict(HANG, **FLOOR, Q=(3.0, 0.0, -6.0), hip=(0.0, 0.03, -0.045), flex=6.0, neck=0.0, head_x=0.0, clav_l=4.0, clav_r=2.0, foot_l=(0.13, -0.24, 0.0, 0.0, 8.0, 0.0, 0.0), foot_r=(-0.14, 0.02, 0.0, 0.0, 14.0, 0.0, 0.0))
    begin = dict(st, **RP.side("l", pt=(0.10, -0.30, 1.22), **ROPE_HAND), gun=1.0, on_r=0.0, gun_at=(-0.12, -0.36, 1.12), gun_way=(0.0, -30.0), pole_r=(-0.7, 0.4, -0.6))
    away = dict(begin, **RP.side("l", pt=(0.0, -ROPE, 1.42), **ROPE_HAND), lau=1.0, pole_r=(-0.5, 0.8, 0.1), head_x=14.0, head_z=-22.0, neck=8.0, twist=-14.0, lean=-10.0, flex=15.0, clav_r=-6.0)
    both = dict(st, **RP.side("l", pt=(0.0, -ROPE, 1.50), **ROPE_HAND), **RP.side("r", pt=(0.0, -ROPE, 1.68), **ROPE_HAND), head_x=-24.0, neck=-6.0, clav_l=12.0, clav_r=16.0)
    clamp = dict(both, Q=(2.0, 0.0, 0.0), hip=(0.0, 0.03, -0.05), flex=17.0, neck=20.0, head_x=24.0, **RP.side("r", pt=(-0.02, -ROPE + 0.05, 1.06), ax=(0.2, -0.3, 1.0), elb=(0.85, 0.4, -0.3), grip=1.9, on=1.0, hips=0.0, guide=0.0), pt_l=(0.0, -ROPE, 1.30), clav_r=2.0, clav_l=2.0)
    reach = dict(end, kn_r=FLOOR["kn_r"], Q=(-6.0, 0.0, 4.0), hip=(-0.02, 0.03, -0.02), foot_l=(0.16, -0.65, 0.30, -58.0, 8.0, 0.0, 0.0), foot_r=(-0.14, 0.02, 0.0, 6.0, 14.0, 0.0, 0.0), kn_l=(0.10, -0.30, 0.45), pt_r=(0.0, -ROPE, 1.54), pt_l=(0.0, -ROPE, 1.86), grip_l=2.2)
    up = dict(end, Q=(-20.0, 1.0, 4.0), hip=(0.02, -0.01, -0.03), foot_r=(-0.18, -0.42, 0.45, -45.0, 10.0, 0.0, 0.0))
    return Way("grapple_start", [(0.0, begin), (0.36, away), (0.64, clamp), (0.74, clamp), (1.00, reach), (1.21, up), (1.40, end)],
               markers=[("launcher_stow", 0.3667), ("clamp_on", 0.7), ("feet_off", 1.0667)], head=("ready_light", 0.0, 0.26))


SILL = 1.97                                                      # m over his root when he starts the last pull: top of the window sill, or of the roof's edge
OUT = 0.061                                                      # the sill stands out from the wall
CENTRE = -0.35                                                   # the window's middle, to his right of the rope


def through_window():
    """Up on both hands in the middle of the window, then in boots first with the knees drawn up, leaning back on the left hand, and down into a crouch.
    The way through the opening is that of vault_window_run (stage 08v): the launcher stands nearly upright behind him. A whole pane goes when the leading boot meets it."""
    s0, S, F, c = lowered(flat(climbing(0.0)), LOW), SILL, SILL - 1.012, CENTRE
    free = dict(elb=(0.8, 0.4, -0.5), grip=0.7, on=1.0, hips=0.0, guide=0.0)
    left = on_top("l", c + 0.33, -0.77, S + 0.05)
    at = lambda y, up: (c, y, S + up - 0.93)                     # noqa: E731  his hips: y, and height over the sill
    grab = dict(s0, **on_top("r", -0.46, -0.70, S, 0), hip=(-0.14, -0.09, 0.20), Q=(-16.0, 0.0, -4.0), head_x=-24.0, clav_r=26.0, clav_l=14.0, foot_l=(0.00, -WALL0 + 0.03, 0.64, -78.0, 8.0, 0.0, 0.0), foot_r=(-0.34, -WALL0 + 0.03, 0.92, -78.0, 10.0, 0.0, 0.0))
    high = dict(grab, **on_top("l", c + 0.33, -0.74, S + 0.03), **on_top("r", c - 0.30, -0.72, S + 0.03), hip=at(-0.18, -0.50), Q=(8.0, 0.0, 0.0), flex=16.0, neck=-6.0, head_x=-10.0, clav_l=18.0, clav_r=18.0, foot_l=(c + 0.16, -WALL0 + 0.03, 0.98, -76.0, 8.0, 0.0, 0.0), foot_r=(c - 0.16, -WALL0 + 0.03, 1.12, -76.0, 10.0, 0.0, 0.0))
    press = dict(high, **left, hip=at(-0.13, 0.01), Q=(30.0, 2.0, -4.0), flex=20.0, neck=-6.0, head_x=-8.0, clav_l=2.0, clav_r=2.0, foot_l=(c + 0.14, -WALL0 + 0.12, 1.36, -60.0, 8.0, 0.0, 0.0), foot_r=(c - 0.14, -0.38, 1.60, -14.0, 6.0, 0.0, 0.0))
    # both hands on the sides of the frame, knees drawn up in front of him outside, then the legs drive both soles through the glass: chest and helmet are still outside
    side = lambda sx, z, y=-0.75: RP.side("l" if sx > 0 else "r", pt=(c + sx * 0.47, y, S + z), ax=(-sx * 0.15, 0.1, 1.0), elb=(0.8, 0.5, -0.5), grip=1.2, on=1.0, hips=0.0, guide=0.0)      # noqa: E731
    cock = dict(press, hip=at(-0.10, 0.27), Q=(8.0, 0.0, 0.0), flex=26.0, neck=0.0, head_x=0.0, foot_l=(c + 0.11, -0.38, S - 0.06, -12.0, 4.0, 0.0, 0.0), foot_r=(c - 0.11, -0.42, S + 0.00, -16.0, 4.0, 0.0, 0.0), **side(1, 0.50), **side(-1, 0.50))
    fold = dict(cock, hip=at(-0.10, 0.31), Q=(-8.0, 0.0, 0.0), flex=30.0, neck=6.0, head_x=4.0, foot_l=(c + 0.11, -0.52, S + 0.24, -40.0, 4.0, 0.0, 0.0), foot_r=(c - 0.11, -0.54, S + 0.32, -44.0, 4.0, 0.0, 0.0), **side(1, 0.56), **side(-1, 0.56))
    kick = dict(fold, hip=at(-0.14, 0.31), Q=(-28.0, 0.0, 0.0), flex=16.0, neck=12.0, head_x=12.0, foot_l=(c + 0.11, -0.92, S + 0.28, -66.0, 4.0, 0.0, 0.0), foot_r=(c - 0.11, -0.94, S + 0.35, -70.0, 4.0, 0.0, 0.0), **side(1, 0.56, -0.70), **side(-1, 0.56, -0.70))
    drive = dict(kick, hip=at(-0.32, 0.31), Q=(-36.0, 2.0, -4.0), foot_l=(c + 0.11, -1.32, S + 0.24, -58.0, 4.0, 0.0, 0.0), foot_r=(c - 0.11, -1.35, S + 0.31, -62.0, 4.0, 0.0, 0.0))
    seat = dict(drive, **left, hip=at(-0.64, 0.29), Q=(-19.0, 14.0, -26.0), flex=45.0, neck=9.0, head_x=12.0, head_z=10.0, foot_l=(c + 0.10, -1.26, S + 0.19, -20.0, 4.0, 0.0, 0.0), foot_r=(c - 0.10, -1.32, S + 0.18, -14.0, 4.0, 0.0, 0.0), **RP.side("r", pt=(c - 0.16, -1.00, S + 0.44), ax=(0.2, -0.6, 0.7), **free))
    slide = dict(seat, hip=at(-0.98, 0.32), Q=(-6.0, 13.0, -26.0), flex=30.0, foot_l=(c + 0.12, -1.46, S + 0.12, 0.0, 4.0, 0.0, 0.0), foot_r=(c - 0.10, -1.58, S - 0.04, 0.0, 4.0, 0.0, 0.0), pt_r=(c - 0.20, -1.26, S + 0.36))
    off = dict(slide, hip=at(-1.33, 0.19), Q=(20.0, 6.0, -16.0), flex=24.0, neck=0.0, head_x=-6.0, foot_l=(c + 0.13, -1.84, S - 0.40, -4.0, 6.0, 0.0, 0.0), foot_r=(c - 0.11, -1.78, S - 0.60, 6.0, 8.0, 0.0, 0.0), pt_r=(c - 0.30, -1.74, S + 0.06), **RP.side("l", pt=(c + 0.36, -1.40, S + 0.10), ax=(-0.2, -0.5, 0.8), **free))
    land = dict(off, **FLOOR, hip=at(-1.60, -0.30), Q=(32.0, 2.0, -6.0), flex=20.0, head_x=-6.0, head_z=4.0, foot_l=(c + 0.14, -2.06, F, 0.0, 8.0, 0.0, 0.0), foot_r=(c - 0.12, -1.74, F, 8.0, 12.0, 0.0, 0.0), pt_l=(c + 0.26, -2.10, S - 0.46), pt_r=(c - 0.34, -2.02, S - 0.34))
    deep = dict(land, hip=at(-1.80, -0.60), Q=(38.0, 0.0, 0.0), flex=26.0, head_x=-24.0, head_z=0.0, foot_r=(c - 0.12, -1.74, F, 48.0, 14.0, 0.0, 0.0), **on_top("l", c + 0.26, -2.34, F, 10), pt_r=(c - 0.30, -2.18, F + 0.58))
    end = dict(deep, hip=at(-1.86, -0.48), Q=(16.0, 0.0, 0.0), head_x=-10.0, **RP.side("l", pt=(c + 0.22, -2.20, F + 0.86), ax=(-0.2, -0.3, 0.9), **free), pt_r=(c - 0.16, -2.16, F + 0.86))
    keys = [(0.0, s0), (0.36, grab), (0.62, high), (0.82, press), (0.96, cock), (1.04, fold), (1.10, kick), (1.18, drive), (1.30, seat), (1.38, slide), (1.48, off), (1.62, land), (1.77, deep), (2.10, end)]
    way = [(0.0, 0.0, 0.0, -LOW), (0.62, -0.25, -0.10, 0.36), (1.27, c, -0.65, F + 0.30), (1.62, c, -1.64, F), (2.10, c, -1.86, F)]
    way = way[:1] + [(t, x, y - NEAR, z) for t, x, y, z in way[1:]]
    return Way("grapple_window", nearer(keys), way, [("hand_on_sill", 0.3667), ("window_break", 1.1), ("feet_down", 1.6333)], tail=("crouch_idle", 1.77, 2.07), sillAbove=round(SILL + LOW, 4), windowLeft=CENTRE)


EDGE = 0.268                                                     # m ahead of his root: the front of the eaves
SLOPE = 0.676


def over_roof():
    """Over the eaves: both hands on the edge, chest over it, one knee and foot up, then on to the slope."""
    s0, S = lowered(flat(climbing(0.0)), LOW), SILL
    top = lambda y: S + (-EDGE - y) * SLOPE                      # noqa: E731  height of the roof at y
    grab = dict(s0, **on_top("r", -0.20, -0.34, top(-0.34)), hip=(-0.03, 0.0, 0.10), Q=(-22.0, 0.0, -4.0), head_x=-24.0, clav_r=26.0, foot_l=(0.14, -WALL0, 0.62, -72.0, 8.0, 0.0, 0.0), foot_r=(-0.20, -WALL0, 0.90, -70.0, 10.0, 0.0, 0.0))
    two = dict(grab, **on_top("l", 0.20, -0.36, top(-0.36)), hip=(0.0, 0.04, 0.26), Q=(-18.0, 0.0, 0.0), flex=8.0, clav_l=26.0, clav_r=24.0, foot_l=(0.15, -WALL0, 0.92, -66.0, 8.0, 0.0, 0.0), foot_r=(-0.20, -WALL0, 1.02, -66.0, 10.0, 0.0, 0.0))
    chest = dict(two, hip=(0.0, 0.10, 0.62), Q=(12.0, 0.0, 0.0), flex=26.0, neck=-10.0, head_x=-22.0, clav_l=14.0, clav_r=14.0, foot_l=(0.13, -0.40, 0.98, 10.0, 8.0, 0.0, 0.0), foot_r=(-0.20, -0.55, 1.20, -40.0, 10.0, 0.0, 0.0), kn_l=(0.1, -0.5, 0.1), kn_r=(-0.15, -0.4, 0.3), **on_top("l", 0.24, -0.42, top(-0.42)))
    knee = dict(chest, hip=(0.05, 0.02, 1.02), Q=(40.0, -8.0, 6.0), flex=24.0, lean=4.0, neck=-16.0, head_x=-22.0, clav_l=4.0, clav_r=4.0, foot_l=(0.12, 0.10, 1.26, 40.0, 8.0, 0.0, 0.0), foot_r=(-0.34, -0.23, 1.89, -71.0, 16.0, -1.0, -13.0), kn_r=(-0.60, -0.55, -0.58), **on_top("l", 0.22, -0.62, top(-0.62)), **on_top("r", -0.12, -0.50, top(-0.50)))
    foot = dict(knee, hip=(0.00, -0.14, 1.34), Q=(44.0, 0.0, 2.0), flex=22.0, foot_l=(0.14, 0.02, 1.66, 34.0, 8.0, 0.0, 0.0), foot_r=(-0.26, -0.42, top(-0.42), -45.0, 14.0, 20.0, 0.0), kn_r=(0.10, -0.90, -0.20), kn_l=(0.1, -0.5, 0.0), **on_top("l", 0.20, -0.86, top(-0.86)), **on_top("r", -0.06, -0.84, top(-0.84)))
    rise = dict(foot, hip=(-0.02, -0.42, 1.66), Q=(38.0, 0.0, 0.0), flex=20.0, foot_l=(0.15, -0.62, top(-0.62) + 0.10, -43.0, 8.0, 0.0, 0.0), kn_l=(0.29, -0.95, 0.1), **on_top("r", -0.10, -1.08, top(-1.08)), **RP.side("l", pt=(0.24, -1.02, top(-1.02) + 0.30), ax=(-0.3, -0.3, 0.9), elb=(0.8, 0.4, -0.5), grip=0.6, on=1.0, hips=0.0, guide=0.0))
    stand = dict(rise, hip=(0.0, -0.70, 1.90), Q=(26.0, 0.0, 0.0), flex=20.0, neck=-8.0, head_x=-12.0, foot_l=(0.15, -0.98, top(-0.98), -34.0, 8.0, 0.0, 0.0), foot_r=(-0.20, -0.62, top(-0.62), -30.0, 14.0, 0.0, 0.0), **FLOOR, **RP.side("r", pt=(-0.22, -1.12, top(-1.12) + 0.42), ax=(0.3, -0.3, 0.9), elb=(0.8, 0.4, -0.5), grip=0.6, on=1.0, hips=0.0, guide=0.0))
    stand.update(pt_l=(0.22, -1.12, top(-1.12) + 0.42))
    end = dict(stand, hip=(0.0, -0.76, 1.90))
    R0 = top(-0.80)
    d = 0.14
    way = [(0.0, 0.0, 0.0, -LOW), (0.40 + d, 0.0, 0.0, 0.20), (1.0 + d, 0.0, 0.03, 0.75), (1.75 + d, 0.0, -0.30, S - 0.05), (2.35 + d, 0.0, -0.80, R0), (2.70 + d, 0.0, -0.80, R0)]
    way = way[:1] + [(t, x, y - NEAR, z) for t, x, y, z in way[1:]]
    return Way("grapple_roof", nearer([(0.0, s0), (0.42, grab), (0.54 + d, two), (0.94 + d, chest), (1.28 + d, knee), (1.62 + d, foot), (1.98 + d, rise), (2.32 + d, stand), (2.70 + d, end)]), way, [("hand_on_edge", 0.4333), ("foot_on_roof", 1.7667), ("feet_down", 2.4667)], tail=("crouch_idle", 2.1 + d, 2.65 + d), edgeAbove=round(SILL + LOW, 4), edgeAhead=round(EDGE + NEAR, 4))


def with_launcher():
    """The launcher from his thigh to where a pistol is aimed, and back. For the upper body, over any legs; the aim itself is aim_light."""
    st = dict(HANG, **FLOOR, Q=(3.0, 0.0, -4.0), hip=(0.0, 0.02, -0.035), flex=5.0, neck=0.0, head_x=0.0, clav_l=2.0, clav_r=2.0, on_l=0.0, on_r=0.0, foot_l=(0.13, -0.16, 0.0, 0.0, 8.0, 0.0, 0.0), foot_r=(-0.14, 0.04, 0.0, 0.0, 14.0, 0.0, 0.0))
    st.update(RP.side("l", pt=(0.22, -0.30, 1.08), ax=(-0.4, -0.3, 0.85), elb=(0.8, 0.4, -0.5), grip=0.6, on=1.0, hips=0.0, guide=0.0))
    at = dict(st, gun=1.0, lau=1.0, gun_at=(-0.28, -0.24, 1.10), gun_way=(-8.0, -30.0), pole_r=(-0.4, 0.9, 0.1), flex=16.0, lean=-10.0, twist=-14.0, head_x=12.0, head_z=-16.0, neck=6.0, clav_r=-6.0)
    near = dict(at, gun_grip=1.1)
    up = dict(at, lau=0.0, flex=8.0, lean=0.0, twist=-3.0, head_x=0.0, head_z=-4.0, pt_l=(0.10, -0.34, 1.20))
    held = dict(up, gun_at=(-0.05, -0.50, 1.38), gun_way=(0.0, 0.0), pt_l=(0.04, -0.44, 1.32))
    draw = Way("draw_grapple", [(0.0, near), (0.30, near), (0.40, at), (0.46, at), (0.66, up), (0.90, held), (1.0, held)], markers=[("attach_hand", 0.4333)], head=("draw_light", 0.0, 0.28), tail=("aim_light", 0.55, 0.96))
    stow = Way("stow_grapple", [(0.0, held), (0.10, held), (0.34, up), (0.56, at), (0.62, at), (0.72, near), (1.0, near)], markers=[("attach_stow", 0.6)], head=("aim_light", 0.02, 0.44), tail=("draw_light", 0.70, 0.98))
    for c in (draw, stow):
        c.meta = {}
    return [draw, stow]


def with_pistol():
    h0, a0 = hanging(HANG)(0.0), hanging(AIMS["r"])(0.0)
    hold = dict(h0, gun=1.0, on_r=0.0, hol=1.0, gun_at=(-0.36, -0.06, 1.15), gun_way=(-20.0, -70.0), pole_r=(-0.4, 0.9, 0.0), pt_l=(0.0, -ROPE, 1.58), Q=(-28.0, 0.0, -10.0), twist=-12.0, head_z=-20.0, head_x=14.0, neck=8.0, clav_r=0.0)
    reach = dict(hold, gun=0.7, gun_grip=1.2)
    out = dict(hold, hol=0.0, gun_at=(-0.42, -0.04, 1.24), gun_way=(-50.0, -40.0), twist=-24.0, head_x=4.0, head_z=-26.0)
    draw = Way("grapple_pistol_draw", [(0.0, h0), (0.26, reach), (0.36, hold), (0.42, hold), (0.60, out), (0.88, a0), (1.0, a0)], markers=[("attach_hand", 0.40)])
    stow = Way("grapple_pistol_stow", [(0.0, a0), (0.30, out), (0.56, hold), (0.62, hold), (0.74, reach), (1.0, h0)], markers=[("attach_stow", 0.60)])
    # the pistol comes in to the chest; the clamp carries him while the left hand changes the magazine
    near = dict(a0, gun_at=(-0.22, -0.20, 1.34), gun_way=(-58.0, 24.0), pole_r=(-0.7, 0.4, -0.6), Q=(-24.0, 0.0, -12.0), twist=-14.0, flex=14.0, neck=12.0, head_x=16.0, head_z=-22.0)
    f = lambda b, *p: tuple(gun_frame(V(b["gun_at"]), *b["gun_way"]) @ V(p))      # noqa: E731  a place on the pistol
    mag = lambda d, **k: RP.side("l", pt=f(near, 0.0, 0.035 + 0.3 * d, -0.120 - d), ax=(0.35, 0.30, 0.85), elb=(0.8, 0.2, -0.6), grip=1.9, on=1.0, hips=0.0, guide=0.0)      # noqa: E731
    pouch = RP.side("l", pt=(0.19, -0.13, 1.03), ax=(-0.4, -0.2, 0.9), elb=(0.8, 0.8, 0.0), grip=1.7, on=1.0, hips=1.0, guide=0.0)
    reload = Way("grapple_pistol_reload", [(0.0, a0), (0.34, dict(near, **mag(0.05))), (0.46, dict(near, **mag(0.0))), (0.66, dict(near, **mag(0.14))), (0.98, dict(near, **pouch)), (1.08, dict(near, **pouch)), (1.42, dict(near, **mag(0.12))), (1.60, dict(near, **mag(0.0))), (1.70, dict(near, **mag(0.0))), (2.05, a0), (2.2, a0)],
                 markers=[("mag_out", 0.4667), ("mag_in", 1.6)])
    return [draw, stow, reload]


# aiming: where the pistol points, seen from him facing the wall (+ to his left, + up)
AIM = dict(HANG, pt_l=(0.0, -ROPE, 1.55), gun=1.0, on_r=0.0, foot_l=(0.20, 1.05, 2.0, 10.0, 0.0), foot_r=(0.25, 0.88, 5.0, 16.0, 0.0))
AIMS = {
    "r": dict(AIM, Q=(-20.0, 0.0, -26.0), twist=-34.0, flex=6.0, lean=0.0, neck=0.0, head_z=-30.0, head_x=0.0, gun_at=(-0.57, -0.06, 1.455), gun_way=(-90.0, 0.0), pole_r=(-0.1, 0.5, -0.8), clav_r=8.0),
    "up": dict(AIM, Q=(-30.0, 0.0, -8.0), twist=-12.0, flex=2.0, neck=-14.0, head_x=-34.0, head_z=6.0, gun_at=(-0.20, -0.16, 1.67), gun_way=(0.0, 66.0), pole_r=(-0.8, 0.2, -0.4), clav_r=16.0),
    # the right arm goes under the raised left elbow, out past his side: from behind the pistol is clear of him
    "l": dict(AIM, hip=(0.03, 0.08, -0.05), Q=(-14.0, 0.0, 19.0), twist=44.0, flex=8.0, neck=0.0, head_z=25.0, head_x=0.0, gun_at=(0.49, -0.075, 1.36), gun_way=(88.0, 0.0), pole_r=(-0.2, 0.3, -0.9), clav_r=14.0, clav_l=16.0, elb_l=(1.0, 0.1, 0.05),
              foot_l=(0.22, 1.0, 2.0, 12.0, 0.0), foot_r=(0.20, 0.92, 5.0, 8.0, 0.0)),
    # drawn in behind the rope, which runs from his left hand to his belt
    "half_l": dict(AIM, hip=(0.03, 0.10, -0.05), Q=(-20.0, 0.0, 14.0), twist=34.0, flex=8.0, neck=0.0, head_z=20.0, head_x=0.0, gun_at=(0.32, -0.18, 1.38), gun_way=(45.0, 0.0), pole_r=(-0.3, 0.5, -0.9), clav_r=12.0, clav_l=14.0, elb_l=(1.0, 0.1, -0.1)),
    # right of the rope; half way between right and left the pistol would be on it
    "ahead": dict(AIM, hip=(0.0, 0.10, -0.05), Q=(-22.0, 0.0, -4.0), twist=-6.0, flex=8.0, neck=0.0, head_z=4.0, head_x=-4.0, gun_at=(-0.22, -0.30, 1.46), gun_way=(0.0, -4.0), pole_r=(-0.6, 0.2, -0.8), clav_r=10.0),
    "down": dict(AIM, Q=(-16.0, 0.0, -24.0), twist=-38.0, flex=18.0, lean=-8.0, neck=16.0, head_x=20.0, head_z=-34.0, gun_at=(-0.52, 0.02, 0.88), gun_way=(-105.0, -66.0), pole_r=(-0.8, 0.5, 0.3), clav_r=0.0),
}

POINTS = {"r": (-88.0, 0.0), "up": (-10.0, 55.0), "l": (87.0, 0.0), "half_l": (45.0, 0.0), "ahead": (-1.0, 4.0), "down": (-68.0, -66.0)}      # where the barrel ends up: the wrist gives less than gun_way asks


def define_clips(rig):
    B = rig.data.bones
    hold = {s: [round(v, 4) for v in B[f"socket_hand_{s}"].matrix_local.to_3x3().inverted() @ (RP.grip_point(rig, s, 1.0) - RP.grip_point(rig, s, 0.0))] for s, _ in SIDES}
    clips = [Loop("grapple_climb", CYCLE, climbing, climbSpeed=round(RISE / CYCLE, 4)), Loop("grapple_hang", 4.0, hanging(HANG))]
    clips += [Loop(f"grapple_side_{s}", SIDE_T, sideways(d), sideSpeed=round(d * SIDE_M / SIDE_T, 4)) for s, d in (("l", 1), ("r", -1))]
    clips += [Loop(f"grapple_aim_{k}", 4.0, hanging(b), aimDirection=list(POINTS[k])) for k, b in AIMS.items()]
    clips += [hooking_up(), through_window(), over_roof(), *with_pistol(), *with_launcher()]
    for c in clips:
        if c.meta:
            c.meta["ropeGrip"] = hold
    return clips


# ------------------------------------------------------------------ pictures
def thigh_place(rig):
    """The launcher's place on the outside of the right thigh: muzzle down, grip to the rear (measured on each package by scripts/grapple-export.ts)."""
    fwd, up = V((0, 0, -1)), V((0, -1, 0))
    m = Matrix((up.cross(fwd), -fwd, up)).transposed().to_4x4()
    m.translation = V((-0.245, 0.00, 0.72))
    return rig.data.bones["thigh_r"].matrix_local.inverted() @ m


def real_window():
    """The village's window as it is once the pane is out, where he goes in."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(C.REPO / "art" / "buildings" / "village" / "export" / "village_blocks.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    win = next(o for o in new if o.name.startswith("window_whole"))
    me = win.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda p: abs(p.x) < 0.52 and 1.075 < p.z < 2.175 and abs(p.y) < 0.14)(f.calc_center_median())], context="FACES")
    bm.to_mesh(me)
    bm.free()
    win.parent = None
    win.matrix_world = T3((CENTRE, -WALL - 0.15, SILL - 1.012)) @ rot(Z, 180.0).to_matrix().to_4x4()
    for o in new:
        if o is not win:
            bpy.data.objects.remove(o)
    return win


def clearance(rig, clip, frames, show, objs):
    """How deep (mm) and how many points of his body and of the stowed guns are inside the window's wall, frame, sill or shutters."""
    import numpy as np
    # from the middle of the window, into the wall, over the sill: the clear opening inside the frame, the sill stone, the shutters folded back
    solid = {"frame side": ((0.53, 0.0, -9), (9, 0.30, 9)), "sill": ((-1, -OUT, -0.10), (1, 0.30, 0.0)), "frame bottom": ((-1, 0.09, 0.0), (1, 0.21, 0.055)), "frame top": ((-1, 0.0, 1.17), (1, 0.30, 9)), "wall": ((-9, 0.0, -9), (9, 0.30, -0.10)), "shutter": ((0.62, -0.17, -0.02), (1.35, 0.0, 1.26))}
    guns = {n: [o for o in g.children_recursive if o.type == "MESH" and not o.hide_render] for n, g in (("rifle", show.rifle), ("rocket", show.tube), ("pistol", show.pistol))}
    guns["hook gun"] = [show.o["launcher"]]
    if not clip.name.startswith("grapple_window"):
        solid = {"wall": ((-9, 0.0, -9), (9, 0.30, 9))}
    out, low = {}, {}
    for f in range(0, clip.N + 1, int(os.environ.get("STEP", "2"))):
        at = clip.root(f / FPS) if isinstance(clip, Way) else V((0, 0, 0))
        RP.put(rig, {n: T3(at) @ m for n, m in frames[f].items()})
        clip.now = f / FPS
        show.set(clip, clip.at(f / FPS))
        dg = bpy.context.evaluated_depsgraph_get()
        for who, group in (("body", objs), *guns.items()):
            for o in group:
                e = o.evaluated_get(dg)
                me = e.to_mesh()
                co = np.empty(len(me.vertices) * 3, dtype=np.float32)
                me.vertices.foreach_get("co", co)
                e.to_mesh_clear()
                m = np.array(o.matrix_world)
                co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
                q = np.stack([co[:, 0] - CENTRE, -co[:, 1] - WALL, co[:, 2] - SILL], 1)
                if o.name.startswith("gloves"):
                    low[f] = [round(float(min([9, *g[g[:, 1] < 0.4][:, 2]])) * 1000) for g in (q[q[:, 0] > 0], q[q[:, 0] < 0])]
                q = q[(q[:, 1] > -0.2) & (q[:, 1] < 0.31)]
                for part, (lo, hi) in solid.items():
                    p = np.abs(q) * [1, 0, 0] + q * [0, 1, 1] if part in ("frame side", "shutter") else q      # both sides at once
                    d = np.minimum(p - lo, np.array(hi) - p)
                    ok = d.min(1) > 0.003
                    if ok.any():
                        i = int(np.where(ok, d.min(1), -1).argmax())
                        k = out.setdefault((f, who), [0, 0.0, None])
                        k[0] += int(ok.sum())
                        if d[i].min() * 1000 > k[1]:
                            k[1], k[2] = float(d[i].min()) * 1000, (part, *(round(float(v), 2) for v in q[i]), o.name)
    for (f, who), (n, d, at) in sorted(out.items()):
        print("CLEAR", clip.name, f, who, n, "points,", round(d), "mm at (left of the middle, into the wall, over the sill)", at)
    if clip.name.startswith("grapple_window"):
        print("CLEAR lowest of the hands over the sill (mm), left and right, per frame", low)
    print("CLEAR", clip.name, "worst", {w: round(max(v[1] for (f, g), v in out.items() if g == w)) for w in {k[1] for k in out}})


def other_outfit(rig, path):
    """The near mesh of another character on this rig."""
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c in ("game_low", "gear_low")]
    objs = []
    for c in dst.collections:
        for o in c.objects:
            if o.type == "MESH":
                bpy.context.scene.collection.objects.link(o)
                o.parent = rig
                for md in o.modifiers:
                    if md.type == "ARMATURE":
                        md.object = rig
                if not o.hide_render:
                    objs.append(o)
    for o in M.mesh_objects():
        if o not in objs:
            o.hide_render = True
    return objs


class Show:
    """Wall, rope, launcher and guns, for the pictures."""

    def __init__(self, rig):
        self.rig, self.lines = rig, []
        for o in list(bpy.data.objects):
            if ":" in o.name:
                o.hide_render = True
        with bpy.data.libraries.load(str(KIT / "source" / "grapple.blend"), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n in ("launcher_lod0", "hook_lod0")]
        self.o = {o.name.split("_lod0")[0]: o for o in dst.objects}
        for o in self.o.values():
            bpy.context.scene.collection.objects.link(o)
            o.hide_render = False
        self.rifle, self.tube, self.pistol = (WA.append_weapon(n, n[:4] + "_08t") for n in ("rifle_generic", "launcher_generic", "pistol_generic"))
        self.wall = self.cube("wall", (0, -WALL - 0.15, 1.2), (3.0, 0.30, 5.0), (.42, .38, .33))
        R.reset_pose(rig)
        A.stop(rig)
        self.sill = self.cube("sill", (CENTRE, -WALL + OUT - .105, SILL - .05), (1.30, .21, .10), (.5, .48, .44))
        self.inside = self.cube("inside", (CENTRE, -WALL - 1.6, SILL - 1.062), (3.0, 2.6, .10), (.35, .30, .24))
        self.roof = self.cube("roof", (0, -EDGE - NEAR - .9, SILL + .9 * SLOPE - .03), (3.0, 2.17, .05), (.26, .27, .30))
        self.roof.rotation_euler[0] = -math.atan(SLOPE)
        self.window = real_window()

    def cube(self, name, at, size, colour):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        o = bpy.context.object
        o.name, o.scale = f"show_{name}", size
        m = bpy.data.materials.new("show")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1)
        o.data.materials.append(m)
        return o

    def rope(self, pts):
        for o in self.lines:
            bpy.data.objects.remove(o)
        cu = bpy.data.curves.new("rope", "CURVE")
        cu.dimensions, cu.bevel_depth = "3D", SPEC["rope"]["radius"]
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, v in zip(sp.points, pts):
            p.co = (*v, 1)
        o = bpy.data.objects.new("rope", cu)
        cu.materials.append(self.o["launcher"].data.materials[0])
        bpy.context.scene.collection.objects.link(o)
        self.lines = [o]

    def set(self, clip, b):
        P = self.rig.pose.bones
        win, roof = clip.name.startswith("grapple_window"), clip.name == "grapple_roof"
        self.inside.hide_render = self.window.hide_render = not win
        self.sill.hide_render, self.wall.hide_render = True, win
        self.roof.hide_render = not roof
        self.wall.location.z, self.wall.scale.z = (SILL - .06 - 2.5, 5.0) if win or roof else (1.2, 5.0)
        t = getattr(clip, "now", 0.0)
        mk = dict(clip.markers)
        edge = V((0, -WALL + OUT, SILL)) if win else V((0, -EDGE - NEAR, SILL)) if roof else None
        self.rope([edge + V((0, -.3, .03)), edge + V((0, .008, .005)), V((0, -ROPE, SILL - .5)), V((0.02, -ROPE + .02, -.6))] if edge else [V((0, -ROPE - .02, 3.6)), V((0, -ROPE, 1.9)), V((0, -ROPE, 0.9)), V((0.02, -ROPE + .02, -.6))])
        in_hand = b.get("gun", 0) > .5
        lau = (clip.name == "grapple_start" and t < mk["launcher_stow"]) or (clip.name == "draw_grapple" and t >= mk["attach_hand"]) or (clip.name == "stow_grapple" and t < mk["attach_stow"])
        gun = clip.name.startswith("grapple_aim") or clip.name == "grapple_pistol_reload" or (clip.name == "grapple_pistol_draw" and t >= mk["attach_hand"]) or (clip.name == "grapple_pistol_stow" and t < mk["attach_stow"])
        del in_hand
        L = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH if lau else P["thigh_r"].matrix @ PLACE
        self.o["launcher"].matrix_world = L
        self.o["hook"].matrix_world = L @ T3((0, -0.089, 0.062))
        self.rifle.matrix_world, self.tube.matrix_world = WA.stowed(self.rig, "medium"), WA.stowed(self.rig, "heavy")
        self.pistol.matrix_world = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH if gun else WA.stowed(self.rig, "light")
        bpy.context.view_layer.update()


CAMS = {"left": (90, 4), "right": (-90, 4), "back": (180, 8), "backright": (-140, 12), "backleft": (145, 10), "top": (180, 70), "frontright": (-62, 10)}


def picture(way, name, span=2.3, at=(0, -0.3, 1.1), size=480):
    sc = bpy.context.scene
    C.setup_review_lighting()
    yaw, el = (math.radians(v) for v in CAMS[way])
    d = V((math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)))
    cd = bpy.data.cameras.new("c")
    cd.type, cd.ortho_scale = "ORTHO", span
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    cam.location, cam.rotation_euler, sc.camera = V(at) + d * 6, d.to_track_quat("Z", "Y").to_euler(), cam
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.filepath = str(C.RENDERS / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    return Path(sc.render.filepath)


def standing(rig, frame):
    """Height of the lowest of heels and balls over his root."""
    B, at = rig.data.bones, []
    for s, _ in SIDES:
        m = frame[f"foot_{s}"] @ B[f"foot_{s}"].matrix_local.inverted()
        at += [(m @ V(p)).z for p in (A.FEET[s].heel, A.FEET[s].ball)]
    return min(at)


def main():
    src = next(n for n in ("08u_leg_take", "08s_downed_pistol", "08r_rappel") if (C.SOURCE / f"{n}.blend").exists())
    C.load_stage(src)
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    A.place_poles(rig, A.FEET)
    RP.BELT = RP.belt_place(rig)
    soles(rig)
    global PLACE
    PLACE = thigh_place(rig)
    report, show = {"stage": "08t_grapple", "pass": PASS, "fps": FPS, "clips": {}}, None
    made = {}
    todo = [c for c in define_clips(rig) if not only or c.name in only]
    taken = {n: RP.sampled(rig, names, n) for n in {c[0] for k in todo for c in (getattr(k, "head", None), getattr(k, "tail", None)) if c}} if not os.environ.get("PROBE") else {}
    for clip in todo:
        if os.environ.get("PROBE"):
            continue
        frames, miss = [], {}
        with C.rig_only():
            for f in range(clip.N + 1):
                for k, v in clip.pose(rig, f).items():
                    if v > miss.get(k, (0.0,))[0]:
                        miss[k] = (round(v, 1), f)
                frames.append(A.capture(rig, names))
        if isinstance(clip, Way):                                # into his root's frame, and out of and into the clips around it
            for f in range(clip.N + 1):
                m = T3(-clip.root(f / FPS))
                frames[f] = {n: Matrix.Identity(4) @ frames[f][n] if n == "root" else m @ frames[f][n] for n in names}
            for part, w in ((clip.head, lambda t: 1 - RP.HF.ease(clip.head[1], clip.head[2], t)), (clip.tail, lambda t: RP.HF.ease(clip.tail[1], clip.tail[2], t))):
                if part:
                    for f in range(clip.N + 1):
                        k = w(f / FPS)
                        if k > 0:
                            low = standing(rig, frames[f])
                            frames[f] = RP.blended(rig, names, frames[f], taken[part[0]][0], k, k)
                            up = max(0.0, min(low, 0.0) - standing(rig, frames[f]))      # between the two poses the legs may come out longer than both
                            if up and clip.name != "grapple_roof":
                                frames[f] = {n: m if n == "root" else T3((0, 0, up)) @ m for n, m in frames[f].items()}
        if clip.name == "grapple_window":                        # landed: the soles on the floor, not in it
            for f in range(round(dict(clip.markers)["feet_down"] * FPS), clip.N + 1):
                up = -min(0.0, min((frames[f][n] @ p).z for s, _ in SIDES for n, pts in SOLES[s] for p in pts) + 0.004)
                if up:
                    frames[f] = {n: m if n == "root" else T3((0, 0, up)) @ m for n, m in frames[f].items()}
        made[clip.name] = frames
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        R.reset_pose(rig)
        rep = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        rep.update(reach_miss_mm={k: v for k, v in miss.items() if v[0] > 5}, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta)
        report["clips"][clip.name] = rep
        C.log(clip.name, json.dumps({k: v for k, v in rep.items() if k not in ("markers", "additive", "loop", "meta")}))
    if not os.environ.get("PROBE"):
        path = C.RENDERS / "08t_grapple_report.json"
        if only and path.exists():
            prev = json.loads(path.read_text())
            prev["clips"].update(report["clips"])
            report = prev
        C.write_report("08t_grapple_report", report)
        if not only:
            C.save_stage("08t_grapple")
    if os.environ.get("NO_RENDER"):
        return
    if os.environ.get("PROBE"):
        bpy.context.scene.eevee.taa_render_samples = 6
    show = Show(rig)
    if os.environ.get("CLEAR"):
        who = other_outfit(rig, os.environ["OUTFIT"]) if os.environ.get("OUTFIT") else objs
        for clip in todo:
            if clip.name.startswith("grapple_") and clip.name != "grapple_roof":
                clearance(rig, clip, made[clip.name], show, who)
        if os.environ["CLEAR"] == "only":
            return
    for clip in todo:
        fr = [int(v) for v in os.environ["FR"].split(",")] if os.environ.get("FR") else [round(clip.N * i / 6) for i in range(6)] if clip.name.startswith(("grapple_climb", "grapple_side")) else [0] if clip.loop else sorted({round(t * FPS) for t in clip.ts})
        views = os.environ.get("VIEWS", "left,back").split(",")
        shots = {v: [] for v in views}
        for f in fr:
            with C.rig_only():
                miss = clip.pose(rig, f)
                print("MISS", clip.name, f, {k: round(x) for k, x in miss.items()}, "over", {s: round(WA.arm_overshoot(rig, s)) for s, _ in SIDES})
            if clip.name in made and isinstance(clip, Way):
                RP.put(rig, {n: T3(clip.root(f / FPS)) @ m for n, m in made[clip.name][f].items()})
            clip.now = f / FPS
            show.set(clip, clip.at(f / FPS))
            for v in views:
                shots[v].append(picture(v, f"{PASS}_{clip.name}_{v}_{f:03d}", span=3.0 if clip.name.startswith(("grapple_window", "grapple_roof")) else 2.3, at=(-0.25, -0.75, 1.75) if clip.name.startswith(("grapple_window", "grapple_roof")) else (0, -0.3, 1.1), size=int(os.environ.get("SIZE", "480"))))
        for v, ps in shots.items():
            C.contact_sheet(ps, f"{PASS}_{clip.name}_{v}")
            for p in ps:
                p.unlink()


if __name__ == "__main__":
    main()
