"""Stage 08n: the parachute jump (asset contract section 13, "Clips").

    npm run char -- <character> --stage 08n
    NO_RENDER=1 ...   skip the review pictures;  ONLY=parachute_open ...   build only these (does not save)
    PROBE=1 the keys only;  VIEWS=left,front   FR=0,10,20   which pictures;  WIDE=1   the whole canopy in the picture

Loads the last clip stage before it and adds eight clips for the whole body:

- skydive_idle, skydive_dive (loops): flat on the air, and head first. The tilt is in the clip; the game turns only the heading.
- parachute_open: the right hand pulls the little canopy from under the pack, the canopy fills, the jolt swings his legs
  through and he takes the handles. `canopy` in the manifest holds the canopy's shape keys over the clip.
- parachute_idle, parachute_turn_l, parachute_turn_r (loops of one length, blended by how hard he turns).
- parachute_flare: both handles pulled, the feet reach for the ground; holds its last pose until he touches it.
- parachute_land: takes the fall in the knees, lets the canopy go at the shoulders, throws off the straps and stands up.

In the air the body hangs from one point, between the shoulders where the risers are fixed (`pos`); the canopy keeps upright.
Hands are solved: places in the resting body (follow the chest), or the canopy's handles (`grab` 0..1, `pull` 0..1).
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
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as C  # noqa: E402
import heft as HF  # noqa: E402
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
H = importlib.import_module("08h_prone")

PASS = "08n-1"
FPS, SIDES = M.FPS, M.SIDES
V, T3 = Vector, Matrix.Translation
X, Y, Z = M.X, M.Y, M.Z
CHUTE = C.REPO / "art" / "equipment" / "parachute_generic"
RISER = V((0.0, -0.069, 1.589))                 # rest place of the point between the shoulders; checked against the package in main()
HANDLE = json.loads((CHUTE / "equipment.json").read_text())["canopy"]["riser"]
LOOP = 4.0
HUNG = (0.0, -0.069, 1.620)                     # where that point is while he hangs: the toes end just over the ground line
# The hanging limbs are looser than the trunk: they trail and run on (heft).
HF.BODY.update({"leg_l": (9.0, 0.42, 0.55, (9.0, 4.0, 10.0, 5.0, 0.0)), "leg_r": (8.2, 0.42, 0.55, (9.0, 4.0, 10.0, 5.0, 0.0)),
                "hand_l": (12.0, 0.55, 0.45, (0.05, 0.05, 0.05)), "hand_r": (12.0, 0.55, 0.45, (0.05, 0.05, 0.05))})


def rot(axis, deg):
    return Quaternion(axis, math.radians(deg))


def handle(s, pull):
    """The handle's middle from the risers' foot, Blender axes (canopy.py, `toggle`), with bow_l and bow_r at 4 pull (1 - pull)."""
    sx = 1 if s == "l" else -1
    (f, down, side), k = HANDLE["pull"], 4 * pull * (1 - pull)
    bow = V((sx * HANDLE["bow"][2], -HANDLE["bow"][0], HANDLE["bow"][1])) * k
    fwd = -HANDLE["gap"] / 2 - 0.01 - 0.02 + f * pull
    return V((sx * (HANDLE["top"] + 0.02 + side * pull), -fwd, HANDLE["length"] - HANDLE["hold"] - down * pull)) + bow


# ------------------------------------------------------------------ poses
# leg: (thigh forward, thigh out, knee bent, toes pointed, toes out), degrees. hand: place in the resting body, x outward.
# elb: which way the elbow stands out, palm: which way the palm faces (resting body, x outward). wrist: bent back +.
FREE = dict(G=(0.0, 0.0, 0.0), pos=HUNG, pelvis=(0.0,) * 5, hinge=0.0, flex=0.0, twist=0.0, lean=0.0, neck=0.0, neck_y=0.0, neck_z=0.0, head_x=0.0, head_y=0.0, head_z=0.0,
            clav_l=0.0, clav_r=0.0, clav_f=0.0)


def both(**kw):
    return {f"{k}_{s}": v for k, v in kw.items() for s in "lr"}


FLAT = dict(FREE, **both(leg=(-9.0, 20.0, 58.0, 22.0, 8.0), hand=(0.525, -0.07, 1.730), elb=(0.8, 0.25, -0.75), palm=(0.05, -1.0, -0.1), grab=0.0, pull=0.0, curl=0.55, wrist=8.0, on=1.0),
            G=(82.0, 0.0, 0.0), pos=(0.0, -0.50, 1.05), flex=-13.0, neck=-13.0, head_x=-13.0, clav_l=4.0, clav_r=4.0)
DIVE = dict(FREE, **both(leg=(2.0, 7.0, 12.0, 30.0, 5.0), hand=(0.44, 0.17, 0.935), elb=(0.6, 0.8, 0.0), palm=(-0.35, -0.9, 0.0), grab=0.0, pull=0.0, curl=0.7, wrist=0.0, on=1.0),
            G=(138.0, 0.0, 0.0), pos=(0.0, -0.36, 0.62), flex=1.0, neck=-13.0, head_x=-13.0, clav_l=-3.0, clav_r=-3.0)
HANG = dict(FREE, **both(hand=(0.25, -0.02, 2.05), elb=(0.85, -0.45, -0.3), palm=(-0.55, -0.85, 0.0), grab=1.0, pull=0.0, curl=2.5, wrist=0.0, on=1.0),
            leg_l=(34.0, -4.0, 45.0, 8.0, 4.0), leg_r=(25.0, -2.0, 34.0, 11.0, 8.0), G=(-7.0, 0.0, 0.0), flex=7.0, neck=1.0, head_x=2.0, clav_l=8.0, clav_r=8.0)


DOWN = dict(pull_x=1.0, elb_x=(0.30, 0.95, -0.10), palm_x=(-0.95, 0.15, -0.10), wrist_x=0.0)      # a handle pulled to the hip


def turning(sx):
    """One handle down: he leans into it, looks round to where he is going, the legs trail to the outside."""
    a, b = ("l", "r") if sx > 0 else ("r", "l")
    d = dict(HANG, G=(-6.0, sx * 11.0, sx * 5.0), twist=sx * 7.0, lean=sx * 2.0, neck_z=sx * 10.0, head_z=sx * 22.0, neck_y=-sx * 5.0, head_y=-sx * 6.0, neck=4.0, head_x=4.0)
    d.update({k.replace("_x", f"_{a}"): v for k, v in DOWN.items()})
    d.update({f"elb_{b}": (0.55, -0.95, -0.30), f"clav_{b}": 11.0, f"clav_{a}": -6.0, f"leg_{a}": (38.0, -4.0, 52.0, 8.0, 4.0), f"leg_{b}": (24.0, 7.0, 26.0, 14.0, 9.0)})
    return d


def wave(t, seed, *amps, period=LOOP):
    """A smooth restless value that repeats after `period`: amps are the strengths of its 1st, 2nd, ... overtone."""
    return sum(a * math.sin(2 * math.pi * (n + 1) * t / period + 2.399 * (seed * 7 + n * n + n)) for n, a in enumerate(amps))


def plus(b, **kw):
    b = dict(b)
    for k, v in kw.items():
        b[k] = tuple(p + q for p, q in zip(b[k], v)) if isinstance(v, tuple) else b[k] + v
    return b


def on_air(base, small):
    """The wind works on him: slow corrections of the whole body, arms and legs that never lie quite still, a fast flutter in the hands and feet."""
    def f(t):
        w = lambda s, *a: small * wave(t, s, *a)                                   # noqa: E731
        fast = lambda s, a: small * a * (wave(t, s, 0, 0, 0, 0, 0, 0, 0, 0.5, 0, 0, 0.6, 0, 0.4))      # noqa: E731
        b = plus(base, G=(w(1, 1.6, 0.8, 0.4), w(2, 1.8, 1.0, 0.5), 0.0), pos=(w(3, .008, .005), w(4, .006), w(5, 0.020, 0.010, 0.006)), flex=w(6, 1.0, 0.6), twist=w(7, 1.4, 0.8),
                 neck=w(8, 1.0, 0.8), head_z=w(9, 3.5, 1.5), head_x=w(10, 1.2, 0.6))
        for i, s in enumerate("lr"):
            b = plus(b, **{f"leg_{s}": (w(11 + i, 2.6, 1.6, 0.8), w(13 + i, 1.6, 0.9), w(15 + i, 4.5, 3.0, 1.5) + fast(20 + i, 2.0), w(17 + i, 2.0, 1.0) + fast(22 + i, 3.0), 0.0),
                           f"hand_{s}": (w(24 + i, .012, .007), w(26 + i, 0.022, 0.014, 0.008) + fast(28 + i, 0.007), w(30 + i, 0.014, 0.008)), f"wrist_{s}": w(32 + i, 3.0, 2.0) + fast(34 + i, 3.0)})
        return b
    return f


def hanging(base):
    """Weight in the leg straps: a slow swing under the canopy, the legs a little behind it, and he looks about."""
    def f(t):
        w = lambda s, *a: wave(t, s, *a)                                           # noqa: E731
        b = plus(base, G=(w(41, 1.5, 0.5), w(42, 1.1, 0.5), w(43, 1.0)), flex=w(44, 0.9, 0.4), twist=w(45, 0.8, 0.4), neck=w(46, 1.0, 0.5), head_z=w(47, 4.0, 1.5), head_x=w(48, 1.5, 0.6))
        for i, s in enumerate("lr"):
            b = plus(b, **{f"leg_{s}": (w(51 + i, 2.4, 1.0), w(53 + i, 0.8, 0.4), w(55 + i, 2.8, 1.2), w(57 + i, 2.0, 0.8), 0.0)})
        return b
    return f


# ------------------------------------------------------------------ posing
def spine(rig, b):
    for n, k in (("spine_01", 0.3), ("spine_02", 0.35), ("spine_03", 0.35)):
        R.rotate(rig, n, Z, b["twist"] * k)
        R.rotate(rig, n, X, b["flex"] * k)
        R.rotate(rig, n, Y, b["lean"] * k)
    for s, sx in SIDES:
        R.rotate(rig, f"clavicle_{s}", -sx * Y, b[f"clav_{s}"])
    for n in ("neck", "head"):
        bone = "neck_01" if n == "neck" else "head"
        R.rotate(rig, bone, X, b["neck" if n == "neck" else "head_x"])
        R.rotate(rig, bone, Y, b[f"{n}_y"])
        R.rotate(rig, bone, Z, b[f"{n}_z"])


def chest(rig):
    return rig.pose.bones["spine_03"].matrix @ rig.data.bones["spine_03"].matrix_local.inverted()


def out(v, sx):
    return V((sx * v[0], v[1], v[2]))


def arms(rig, b):
    """Hands to their places; `on` 0..1 is how much of it, over the arms as they are."""
    P, B, K = rig.pose.bones, rig.data.bones, chest(rig)
    Kr, foot, miss = K.to_3x3(), K @ RISER, {}
    for s, sx in SIDES:
        w = b.get(f"on_{s}", 0.0)
        if w < 1e-3:
            WA.grip_hand(rig, s, b[f"curl_{s}"])
            continue
        g, sh = b[f"grab_{s}"], P[f"upperarm_{s}"].matrix.translation.copy()
        fk, fk_el = P[f"hand_{s}"].matrix.copy(), P[f"lowerarm_{s}"].matrix.translation.copy()
        goal = (K @ out(b[f"hand_{s}"], sx)).lerp(foot + handle(s, b[f"pull_{s}"]), g)
        l1, l2 = (B[f"lowerarm_{s}"].head_local - B[f"upperarm_{s}"].head_local).length, (B[f"hand_{s}"].head_local - B[f"lowerarm_{s}"].head_local).length
        rest = B[f"hand_{s}"].matrix_local
        grip = B[f"socket_hand_{s}"].head_local - rest.translation
        d0, p0 = R.bdir(rig, f"hand_{s}"), A.PALM[s]
        p0 = R.orth(p0, d0)
        rest3 = Matrix((d0, p0, d0.cross(p0))).transposed()
        palm, side = Kr @ out(b[f"palm_{s}"], sx), Kr @ out(b[f"elb_{s}"], sx)
        at = goal.copy()
        for _ in range(12):                                             # the wrist from the place of the grip, the grip from the way the forearm lies
            d = at - sh
            r = min(d.length, 0.997 * (l1 + l2))
            d = d.normalized()
            x = (l1 * l1 + r * r - l2 * l2) / (2 * r)
            el = sh + d * x + R.orth(side, d) * math.sqrt(max(0.0, l1 * l1 - x * x))
            fo = (sh + d * r - el).normalized()
            pn = R.orth(palm, fo)
            f = (Quaternion(fo.cross(pn), math.radians(-b[f"wrist_{s}"])) @ fo).normalized()
            pn = R.orth(palm, f)
            q = Matrix((f, pn, f.cross(pn))).transposed() @ rest3.transposed()
            at = at.lerp(goal - q @ grip, 0.7)
        m = (q @ rest.to_3x3()).to_4x4()
        m.translation = at
        m = Matrix.LocRotScale(fk.translation.lerp(m.translation, w), fk.to_quaternion().slerp(m.to_quaternion(), w), None)
        el = fk_el.lerp(el, w)
        mid = (sh + m.translation) / 2
        away = R.orth(el - mid, (m.translation - sh).normalized()) if (el - mid).length > 1e-4 else side
        R.move_to(rig, f"ctrl_elbow_pole_{s}", pos=mid + away * 0.5)
        rig[f"ik_arm_{s}"] = 1.0
        P[f"ctrl_hand_ik_{s}"].matrix = m
        rig.update_tag()
        WA.grip_hand(rig, s, b[f"curl_{s}"])
        bpy.context.view_layer.update()
        miss[s] = (P[f"hand_{s}"].matrix.translation - m.translation).length * 1000
        if os.environ.get("ARMDBG"):
            print("ARM", s, "miss", round(miss[s]), "reach", round((at - sh).length / (l1 + l2), 2), "over", round(WA.arm_overshoot(rig, s), 1))
    return miss


def air_pose(rig, b):
    """The body in the air, hung from the point between the shoulders."""
    R.reset_pose(rig)
    P, B = rig.pose.bones, rig.data.bones
    rx, ry, rz = b["G"]
    q = rot(Z, rz) @ rot(Y, ry) @ rot(X, rx)
    rest = B["pelvis"].matrix_local
    m = (q.to_matrix() @ rest.to_3x3()).to_4x4()
    m.translation = rest.translation
    P["pelvis"].matrix = m
    spine(rig, b)
    bpy.context.view_layer.update()
    m.translation += V(b["pos"]) - chest(rig) @ RISER
    P["pelvis"].matrix = m
    bpy.context.view_layer.update()
    W = P["pelvis"].matrix @ rest.inverted()
    for s, sx in SIDES:
        fl, ab, kn, pt, to = b[f"leg_{s}"]
        qt = q @ rot(Y, -sx * ab) @ rot(X, -fl)
        qc = qt @ rot(X, kn)
        hip, knee, ank = B[f"thigh_{s}"].head_local, B[f"calf_{s}"].head_local, B[f"foot_{s}"].head_local
        k = W @ hip + qt @ (knee - hip)
        a = k + qc @ (ank - knee)
        f = ((qc @ rot(Z, sx * to) @ rot(X, pt)).to_matrix() @ B[f"foot_{s}"].matrix_local.to_3x3()).to_4x4()
        f = (qc @ rot(Z, sx * to) @ rot(X, pt)).to_matrix().to_4x4() @ T3(-A.FEET[s].ankle) @ A.FEET[s].M0
        f.translation += a
        P[f"ctrl_foot_ik_{s}"].matrix = f
        R.move_to(rig, f"ctrl_knee_pole_{s}", pos=k + qt @ V((0, -0.5, 0)))
    bpy.context.view_layer.update()
    return arms(rig, b)


# ------------------------------------------------------------------ clips
class Loop:
    loop, additive, fixture, floor_from = True, False, None, None

    def __init__(self, name, fn, canopy=None, meta=None):
        self.name, self.fn, self.markers, self.N = name, fn, [], int(LOOP * FPS)
        self.meta = dict(meta or {}, **({"canopy": canopy} if canopy else {}))

    def pose(self, rig, f):
        return air_pose(rig, self.fn(f / FPS))


class Shot(Loop):
    """Keys of the air's parameters, with the weight of the parts (heft)."""
    loop = False

    def __init__(self, name, keys, markers=(), canopy=None, meta=None, end=None):
        super().__init__(name, None, canopy, meta)
        self.ts, self.bodies = [k[0] for k in keys], [k[1] for k in keys]
        self.markers, self.end, self.N = list(markers), end, int(round(self.ts[-1] * FPS))
        self.fn = lambda t: MC.params(self.ts, self.bodies, t, MC.segment(self.ts, t))
        self.tracks = HF.body_tracks(lambda t: {k: v for k, v in self.fn(t).items() if k != "G"}, self.ts[-1])

    def pose(self, rig, f):
        t = f / FPS
        return air_pose(rig, HF.body_with(self.tracks, self.fn(t), t, HF.ends(t, self.ts[-1])))


class Land(M.Clip):
    """Feet on the ground (08c), the hands solved as in the air."""

    def pose(self, rig, f, lift=0.0):
        t = f / FPS
        b, feet, lifts = (self.keys[0].body, self.keys[0].feet, None) if f == 0 else (self.keys[-1].body, self.keys[-1].feet, None) if f >= self.N else M.keyed(self, t)
        if b["on_l"] < 1e-3 and b["on_r"] < 1e-3:
            M.pose(rig, b, feet, lifts)
            return {}
        curl, A.relax_hands = A.relax_hands, lambda *a, **k: None       # the fingers are closed by arms()
        try:
            M.pose(rig, b, feet, lifts)
        finally:
            A.relax_hands = curl
        return arms(rig, b)


def opening(start, end):
    c = both(curl=0.7)
    reach = plus(dict(start, hand_r=(0.15, 0.185, 1.045), elb_r=(0.85, 0.55, 0.0), palm_r=(-0.2, -0.9, 0.35), curl_r=1.4, wrist_r=0.0, hand_l=(0.36, -0.14, 1.86), elb_l=(0.9, 0.1, -0.3)),
                 G=(-3.0, -8.0, 0.0), twist=-8.0, lean=-4.0, head_z=-14.0, clav_r=-5.0)
    round_ = dict(M.mix(start, reach, 0.5), hand_r=(0.54, -0.12, 1.30), elb_r=(0.8, 0.6, -0.2))      # the hand goes out round the shoulder, not through it
    grip = plus(reach, curl_r=1.2, G=(0.0, -2.0, 0.0))
    # the whole arm out to the side, the shoulder after it, and he looks where it went
    throw = plus(dict(reach, hand_r=(0.83, -0.05, 1.430), elb_r=(0.2, 0.7, -0.7), palm_r=(-0.1, 0.4, -0.9), curl_r=0.3, wrist_r=-12.0, hand_l=(0.50, -0.10, 1.78)), G=(0.0, 23.0, 5.0), twist=13.0, lean=6.0, head_z=-30.0, neck_z=-12.0, clav_r=12.0)
    held = plus(throw, G=(-1.0, 2.0, 1.0), hand_r=(0.0, 0.04, 0.01))
    wait = plus(start, G=(-7.0, 3.0, 0.0), head_z=-10.0)
    # the lines come taut: the shoulders are snatched up and back, head, arms and legs are thrown the other way
    snatch = dict(start, **c, G=(44.0, 5.0, 6.0), pos=(0.0, -0.28, 1.34), flex=15.0, neck=18.0, head_x=17.0, clav_l=20.0, clav_r=20.0, leg_l=(-2.0, 22.0, 46.0, 28.0, 8.0), leg_r=(-10.0, 24.0, 72.0, 28.0, 8.0),
                  hand_l=(0.56, -0.24, 1.18), hand_r=(0.60, -0.16, 1.12), elb_l=(0.7, 0.5, -0.2), elb_r=(0.7, 0.5, -0.2), palm_l=(-0.4, 0.2, -0.8), palm_r=(-0.4, 0.2, -0.8))
    through = dict(snatch, G=(-9.0, -5.0, 11.0), pos=HUNG, flex=20.0, neck=16.0, head_x=15.0, leg_l=(18.0, 12.0, 60.0, 18.0, 8.0), leg_r=(46.0, 15.0, 30.0, 14.0, 8.0),
                   hand_l=(0.44, -0.34, 1.36), hand_r=(0.48, -0.28, 1.28), clav_l=14.0, clav_r=14.0, palm_l=(-0.4, -0.7, -0.4), palm_r=(-0.4, -0.7, -0.4))
    far = dict(through, G=(-30.0, -4.0, 6.0), flex=9.0, neck=3.0, head_x=1.0, leg_l=(36.0, 10.0, 46.0, 14.0, 8.0), leg_r=(54.0, 12.0, 24.0, 8.0, 8.0), hand_l=(0.31, -0.24, 1.80), hand_r=(0.34, -0.26, 1.72), palm_l=(-0.6, -0.8, 0.0), palm_r=(-0.6, -0.8, 0.0))
    back = dict(end, G=(9.0, 3.0, -4.0), flex=1.0, neck=-6.0, head_x=-8.0, leg_l=(8.0, 5.0, 46.0, 20.0, 8.0), leg_r=(-2.0, 7.0, 54.0, 24.0, 9.0), hand_l=(0.27, -0.10, 1.90), hand_r=(0.28, -0.12, 1.87), curl_l=0.4, curl_r=0.4, grab_l=0.0, grab_r=0.0)
    take = dict(end, G=(-12.0, -1.0, 0.0), neck=-9.0, head_x=-11.0, leg_l=(42.0, -1.0, 38.0, 8.0, 6.0), leg_r=(33.0, 1.0, 30.0, 11.0, 8.0), curl_l=2.5, curl_r=1.2)
    keys = [(0.0, start), (0.10, round_), (0.20, reach), (0.27, grip), (0.42, throw), (0.54, held), (0.70, wait), (0.82, snatch), (1.00, through), (1.30, far), (1.84, back), (2.27, take), (2.60, plus(end, G=(3.0, 0.5, 0.0), neck=-3.0)), (3.0, end)]
    canopy = {"packed": [[0.40, 1.0], [0.72, 1.0], [0.96, 0.0]], "half": [[0.72, 0.0], [0.96, 1.0], [1.10, 1.0], [1.60, 0.0]]}
    return Shot("parachute_open", keys, [("pilot_out", 0.40), ("lines_taut", 0.80), ("canopy_full", 1.60), ("grab_handles", 2.2667)], canopy)


def landing():
    """The touch-down pose and the clip after it."""
    st = dict(M.STAND, **both(on=0.0, hand=(0.30, -0.20, 1.10), elb=(0.8, 0.6, -0.5), palm=(-0.8, 0.0, -0.2), grab=0.0, pull=1.0, curl=1.1, wrist=0.0))
    free = lambda **kw: {f"{k}_{s}": v for k, v in kw.items() for s in "lr"}      # noqa: E731
    hold = free(on=1.0, grab=1.0, pull=1.0, elb=DOWN["elb_x"], palm=DOWN["palm_x"], curl=2.5, wrist=0.0)
    feet = lambda l, r, dl=0.0, dr=0.0: {"l": M.idle_feet(pitch=l, dy=dl)["l"], "r": M.idle_feet(pitch=r, dy=dr)["r"]}      # noqa: E731
    touch = dict(st, **hold, pelvis=(-0.005, 0.045, -0.105, -2.0, 0.0), hinge=9.0, flex=5.0, lean=0.0, twist=0.0, neck=1.0, head_x=0.0, head_y=0.0, neck_y=0.0, head_z=0.0, clav_l=-6.0, clav_r=-6.0)
    # the weight comes down on the left foot, then both; the arms fly forward, the head nods
    # no deeper than this: the barrel on the chest would go into the left thigh (GUNDBG)
    low = dict(touch, pelvis=(0.022, 0.080, -0.245, -5.0, 3.0), hinge=14.0, flex=9.0, lean=-3.0, twist=5.0, neck=8.0, head_x=6.0, **free(grab=0.0, hand=(0.40, -0.48, 1.30), elb=(0.75, 0.6, -0.4), palm=(-0.5, 0.0, -0.85), curl=0.9, clav=6.0))
    up_ = dict(low, pelvis=(-0.012, 0.050, -0.150, 2.0, -4.0), hinge=9.0, flex=7.0, lean=4.0, twist=-3.0, neck=1.0, head_x=0.0, **free(hand=(0.27, -0.30, 1.30), elb=(0.8, 0.3, -0.7), palm=(-0.6, 0.7, 0.0), curl=0.8, clav=4.0))
    # both hands up to the releases at the collarbones, and a short hard pull down
    find = dict(up_, pelvis=(-0.030, 0.030, -0.090, 0.0, -5.0), hinge=8.0, flex=5.0, lean=5.0, twist=0.0, neck=4.0, head_x=4.0, **free(hand=(0.185, -0.250, 1.480), elb=(0.80, 0.10, -0.60), palm=(-0.10, 0.98, 0.0), curl=1.5, clav=7.0))
    pull = dict(find, pelvis=(-0.030, 0.038, -0.130, 0.0, -4.0), hinge=14.0, flex=14.0, neck=5.0, head_x=5.0, **free(hand=(0.235, -0.275, 1.225), curl=2.5, clav=-6.0))
    # thumbs under the straps, up and out over the shoulders, and the arms back: the pack drops behind him
    strap = dict(find, pelvis=(-0.020, 0.018, -0.050, -2.0, -2.0), hinge=8.0, flex=5.0, lean=2.0, neck=2.0, head_x=0.0, **free(hand=(0.205, -0.250, 1.475), curl=2.0, clav=5.0))
    lift = dict(strap, pelvis=(-0.012, 0.012, -0.040, -4.0, 0.0), hinge=6.0, flex=0.0, lean=-2.0, twist=5.0, neck=0.0, head_x=-3.0, **free(hand=(0.440, -0.190, 1.430), elb=(0.6, 0.7, -0.6), palm=(-0.3, 0.9, -0.2), curl=1.6, clav=12.0))
    shrug = dict(st, pelvis=(-0.030, -0.006, -0.050, -5.0, -3.0), hinge=5.0, flex=-11.0, lean=3.0, neck=-2.0, head_x=-3.0, twist=-3.0,
                 **free(on=1.0, hand=(0.43, 0.135, 1.030), elb=(0.45, 0.9, 0.0), palm=(-0.4, 0.8, -0.2), curl=0.7, clav=-6.0))
    drop = dict(st, pelvis=(-0.048, 0.020, -0.050, -5.0, -7.0), flex=11.0, hinge=2.0, lean=8.0, head_z=5.0, **free(on=0.45, hand=(0.34, 0.06, 0.98), elb=(0.6, 0.8, 0.1), palm=(-0.8, 0.2, 0.0), curl=0.9))
    ahead, behind = -0.15, 0.10                                         # m: the left foot lands in front, the right behind; each steps in under him later
    first = {"l": M.idle_feet(pitch=6.0, dy=ahead, lift=0.022)["l"], "r": M.idle_feet(pitch=-22.0, dy=behind, lift=0.045)["r"]}
    clip = Land("parachute_land", [M.Key(0.0, touch, first), M.Key(0.10, M.mix(touch, low, 0.55), feet(0.0, -24.0, ahead, behind)), M.Key(0.20, low, feet(0.0, -36.0, ahead, behind)), M.Key(0.38, up_, feet(0.0, -26.0, ahead, behind)),
                                   M.Key(0.54, find, feet(0.0, -14.0, ahead), arc={"r": 0.075}), M.Key(0.61, find, feet(0.0, -14.0, ahead)), M.Key(0.70, pull, feet(0.0, -19.0, ahead)), M.Key(0.90, strap, feet(0.0, -14.0, ahead)), M.Key(1.10, lift, feet(0.0, -14.0), arc={"l": 0.060}),
                                   M.Key(1.28, shrug, feet(0.0, -13.0)), M.Key(1.55, drop, feet(0.0, -5.0)), M.Key(2.0, st, M.idle_feet())],
                markers=[("foot_l_down", 0.0), ("foot_r_down", 0.10), ("canopy_release", 0.6667), ("harness_off", 1.2667)], meta={"note": "starts at foot contact"})
    return clip


def define_clips():
    idle = hanging(HANG)
    land = landing()
    flat = on_air(FLAT, 1.0)
    e = idle(0.0)
    near = dict(e, **{k.replace("_x", f"_{s}"): v for k, v in DOWN.items() for s in "lr"}, G=(-7.0, 0.0, 0.0), flex=8.0, neck=1.0, head_x=2.0, head_z=0.0, neck_z=0.0, clav_l=-6.0, clav_r=-6.0,
                leg_l=(38.0, -5.0, 42.0, 0.0, 5.0), leg_r=(31.0, -5.0, 42.0, 4.0, 6.0))
    flare = Shot("parachute_flare", [(0.0, e), (0.12, plus(e, G=(1.0, 0.0, 0.0), neck=2.0)), (0.50, near), (0.90, dict(near, G=(2.0, 0.0, 0.0), leg_l=(34.0, -4.0, 38.0, -5.0, 6.0), leg_r=(20.0, -3.0, 40.0, 4.0, 7.0)))],
                 meta={"holdLastFrame": True}, end=land)
    pull = [(t, max(0.0, min(1.0, flare.fn(t)["pull_l"]))) for t in (0.12, 0.18, 0.24, 0.31, 0.38, 0.44, 0.50)]
    bow = [[t, round(4 * p * (1 - p), 3)] for t, p in pull]
    flare.meta["canopy"] = {"flare": [[t, round(p, 3)] for t, p in pull], "bow_l": bow, "bow_r": bow}
    return [Loop("skydive_idle", flat), Loop("skydive_dive", on_air(DIVE, 0.75)), opening(flat(0.0), e), Loop("parachute_idle", idle),
            Loop("parachute_turn_l", hanging(turning(1)), {"turn_l": [[0.0, 1.0]]}), Loop("parachute_turn_r", hanging(turning(-1)), {"turn_r": [[0.0, 1.0]]}), flare, land]


def meet(rig, names, frames, goal, n):
    """Bend the last n frames so that the last one is `goal`, bone by bone in their own spaces."""
    B = rig.data.bones
    par = {k: B[k].parent.name if B[k].parent and B[k].parent.name in names else None for k in names}
    loc = lambda fr, k: fr[par[k]].inverted() @ fr[k] if par[k] else fr[k]         # noqa: E731
    order = sorted(names, key=lambda k: len(B[k].parent_recursive))
    last = frames[-1]
    fix = {k: (loc(goal, k).translation - loc(last, k).translation, loc(last, k).to_quaternion().inverted() @ loc(goal, k).to_quaternion()) for k in names}
    for i in range(max(0, len(frames) - n), len(frames)):
        w, new = HF.ease(len(frames) - n - 1, len(frames) - 1, i), {}
        for k in order:
            m = loc(frames[i], k)
            q = m.to_quaternion() @ Quaternion().slerp(fix[k][1], w)
            m = Matrix.LocRotScale(m.translation + fix[k][0] * w, q, None)
            new[k] = new[par[k]] @ m if par[k] else m
        frames[i] = new


# ------------------------------------------------------------------ pictures and measures
class Jump:
    """The parachute, the harness and a rifle on the rig, as the game puts them there."""

    def __init__(self, rig):
        self.rig = rig
        raw = CHUTE / "source" / "raw"
        self.places = json.loads((raw / "places.json").read_text())["wearers"][C.NAME]
        self.wing = self.load(raw / "canopy.glb", "canopy_lod0")
        self.wing.parent, self.wing.matrix_world = None, Matrix.Identity(4)
        parts = self.load(raw / f"{C.NAME}.glb", None)
        self.pack, self.used = (next(o for o in parts if o.name.split(".")[0] == n) for n in ("harness_lod0", "harness_empty_lod0"))
        for o in (self.pack, self.used):
            o.parent = None
            o.matrix_world = Matrix.Identity(4)
            for m in o.modifiers:
                if m.type == "ARMATURE":
                    m.object = rig
        self.gun = WA.append_weapon("rifle_generic", "rifle_08n")
        self.gun_at = Matrix(self.places["chest"]["rifle_generic"])
        for o in list(bpy.data.objects):                                # what the harness covers, and the other props
            if ":" in o.name and not o.name.startswith("rifle_08n"):
                o.hide_render = True
        for o, c in ((self.wing, (0.23, 0.25, 0.15)), (self.pack, (0.20, 0.22, 0.13)), (self.used, (0.20, 0.22, 0.13))):
            m = bpy.data.materials.new("review_chute")
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)
            o.data.materials.clear()
            o.data.materials.append(m)

    def load(self, path, name):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            o.hide_render = True
        return next(o for o in new if o.name.split(".")[0] == name) if name else new

    def set(self, clip, f):
        t, mk, K = f / FPS, dict(clip.markers), chest(self.rig)
        out_ = clip.name.startswith("parachute") and t >= mk.get("pilot_out", -1) and t < mk.get("canopy_release", 99)
        worn = t < mk.get("harness_off", 99)
        self.wing.hide_render = not out_
        self.pack.hide_render, self.used.hide_render = out_ or not worn or "canopy_release" in mk, not worn or not (out_ or "canopy_release" in mk)
        self.wing.matrix_world = T3(K @ RISER)
        shapes = clip.meta.get("canopy", {"flare": [[0, 1.0]]} if clip.name == "parachute_land" else {})
        for k in self.wing.data.shape_keys.key_blocks[1:]:
            tr = shapes.get(k.name)
            k.value = 0.0 if not tr else tr[0][1] if t <= tr[0][0] else tr[-1][1] if t >= tr[-1][0] else next(a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]) for a, b in zip(tr, tr[1:]) if t <= b[0])
        self.gun.matrix_world = K @ self.gun_at
        bpy.context.view_layer.update()


def pictures(rig, jump, clip, act=None, slot=None):
    fr = [int(v) for v in os.environ["FR"].split(",")] if os.environ.get("FR") else sorted({int(round(t * FPS)) for t in getattr(clip, "ts", [k.t for k in getattr(clip, "keys", [])])}) or [0, 40, 80]
    if "review_floor" not in bpy.data.objects:
        M.floor_plane()
    bpy.data.objects["review_floor"].hide_render = clip.name != "parachute_land"
    paths = {v: [] for v in os.environ.get("VIEWS", "left,three_quarter").split(",")}
    size = int(os.environ.get("SIZE", "480"))
    for f in [f for f in fr if f <= clip.N]:
        if act:
            A.play(rig, act, slot)
            bpy.context.scene.frame_set(f)
        else:
            clip.pose(rig, f)
        bpy.context.view_layer.update()
        jump.set(clip, f)
        for v in paths:
            paths[v] += C.render_views(f"{PASS}_{clip.name}_{v}_f{f:03d}", views=(v,), res=(size, size), frame=(-1.0, 9.0) if os.environ.get("WIDE") else (-0.1, 2.35))
    for v, ps in paths.items():
        C.contact_sheet(ps, f"{PASS}_{clip.name}_{v}")
        for p in ps:
            p.unlink()
    if act:
        A.stop(rig)


def handles_off(rig, clip, act, slot):
    """How far the hands' grips are from the handles while they hold them, mm."""
    A.play(rig, act, slot)
    worst, mk = {}, dict(clip.markers)
    for f in range(clip.N + 1):
        t = f / FPS
        if t < mk.get("grab_handles", 0) - 1e-6 or (clip.name == "parachute_land" and f):
            continue
        bpy.context.scene.frame_set(f)
        K = chest(rig)
        shape = clip.meta.get("canopy", {})
        for s, _ in SIDES:
            k = shape.get("flare" if clip.name == "parachute_flare" else f"turn_{s}")
            pull = 1.0 if clip.name == "parachute_land" else 0.0 if not k else min(1.0, max(0.0, clip.fn(t)["pull_l"])) if clip.name == "parachute_flare" else 1.0
            d = (rig.pose.bones[f"socket_hand_{s}"].matrix.translation - (K @ RISER + handle(s, pull))).length * 1000
            if d > worst.get(s, (0,))[0]:
                worst[s] = (round(d, 1), f)
    A.stop(rig)
    return worst


def half_turn(rig, a, b, side):
    """Idle and a turn blended by the game: how far the pulling hand is then from the handle of the canopy's shape at the same weight, mm."""
    B, out_ = rig.data.bones, {}
    for w in (0.25, 0.5, 0.75):
        new = {}
        for n in sorted(a, key=lambda k: len(B[k].parent_recursive)):
            p = B[n].parent.name if B[n].parent and B[n].parent.name in a else None
            x, y = (f[p].inverted() @ f[n] if p else f[n] for f in (a, b))
            m = Matrix.LocRotScale(x.translation.lerp(y.translation, w), x.to_quaternion().slerp(y.to_quaternion(), w), None)
            new[n] = new[p] @ m if p else m
        K = new["spine_03"] @ B["spine_03"].matrix_local.inverted()
        d = new[f"hand_{side}"] @ B[f"hand_{side}"].matrix_local.inverted() @ B[f"socket_hand_{side}"].head_local - (K @ RISER + handle(side, w))
        out_[w] = [round(v * 1000) for v in d]
    return out_


def gun_in_legs(rig, jump, clip, frames=None):
    """How deep the rifle on the chest goes into the trousers' thighs, mm for each frame (GUNDBG=1 with PROBE).
    From the thigh bone straight out through the rifle's point to the cloth."""
    pants, out_ = bpy.data.objects["pants_low"], {}
    guns = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("rifle_08n")]
    guns += [o for g in list(guns) for o in g.children_recursive if o.type == "MESH" and o not in guns]
    pts = [(g, [v.co.copy() for v in g.data.vertices]) for g in guns]
    for f in frames or range(clip.N + 1):
        clip.pose(rig, f)
        jump.set(clip, f)
        e = pants.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = e.to_mesh()
        tree = BVHTree.FromPolygons([e.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons])
        e.to_mesh_clear()
        worst = 0.0
        for s, _ in SIDES:
            b = rig.pose.bones[f"thigh_{s}"]
            h, d = b.head.copy(), b.tail - b.head
            for g, co in pts:
                mw = g.matrix_world
                for c in co:
                    p = mw @ c
                    t = (p - h).dot(d) / d.length_squared
                    if 0.12 < t < 1.0:
                        o = h + d * t
                        r = p - o
                        if 1e-4 < r.length < 0.13:
                            hit = tree.ray_cast(o, r.normalized(), 0.2)
                            if hit[0]:
                                worst = max(worst, hit[3] - r.length)
        out_[f] = round(worst * 1000)
    return {f: v for f, v in out_.items() if v}


def main():
    src = next(n for n in ("08m_prone_throw", "08l_tools") if (C.SOURCE / f"{n}.blend").exists())
    C.load_stage(src)
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    man = json.loads((CHUTE / "export" / "manifest.json").read_text())["wearers"][f"character.{C.NAME}"]["canopy"]
    at = rig.data.bones[man["bone"]].matrix_local @ V(man["position"])
    if (at - RISER).length > 0.005:
        raise SystemExit(f"The risers' foot is at {[round(v, 4) for v in at]} in the parachute package, RISER here is {list(RISER)}")
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    A.place_poles(rig, A.FEET)
    clips, report, acts = define_clips(), {"stage": "08n_parachute", "pass": PASS, "fps": FPS, "clips": {}}, {}
    if os.environ.get("PROBE"):                                          # the keys only, straight from the posed rig: quick to look at
        if os.environ.get("ARMDBG"):                                    # numbers only, every frame
            with C.rig_only():
                for clip in [c for c in clips if c.name in (only or [])]:
                    for f in range(clip.N + 1):
                        print(clip.name, f)
                        clip.pose(rig, f)
            return
        jump = Jump(rig)
        for clip in clips:
            if os.environ.get("GUNDBG") and clip.name in (only or []):
                print("GUN", clip.name, gun_in_legs(rig, jump, clip))
            elif not only or clip.name in only:
                pictures(rig, jump, clip)
        return
    first = {}
    for clip in clips:
        if only and clip.name not in only:
            continue
        frames, miss = [], 0.0
        with C.rig_only():
            for f in range(clip.N + 1):
                e = clip.pose(rig, f)
                miss = max([miss, *e.values()])
                frames.append(A.capture(rig, names))
            if getattr(clip, "end", None):
                clip.end.pose(rig, 0)
                meet(rig, names, frames, A.capture(rig, names), 14)
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        first[clip.name] = frames[0]
        if clip.name.startswith("parachute_turn") and "parachute_idle" in first:
            C.log("half turn", clip.name, half_turn(rig, first["parachute_idle"], frames[0], clip.name[-1]))
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        rep = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        rep.update(reach_miss_mm=round(miss, 1), markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta)
        if clip.name.startswith("parachute"):
            rep["handles_off_mm"] = handles_off(rig, clip, act, slot)
        report["clips"][clip.name] = rep
        C.log(clip.name, json.dumps({k: v for k, v in rep.items() if k not in ("markers", "additive", "loop", "meta")}))
    path = C.RENDERS / "08n_parachute_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08n_parachute_report", report)
    if not only:
        C.save_stage("08n_parachute")
    if os.environ.get("NO_RENDER"):
        return
    jump = Jump(rig)
    for clip, act, slot in acts.values():
        pictures(rig, jump, clip, act, slot)


if __name__ == "__main__":
    main()
