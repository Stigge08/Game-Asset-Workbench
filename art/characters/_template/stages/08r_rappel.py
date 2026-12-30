"""Stage 08r: down a rope from the transport helicopter (asset contract section 14, "Clips").

    npm run char -- <character> --stage 08r
    NO_RENDER=1 ...   skip the review pictures;  ONLY=rappel_hook ...   build only these (does not save)
    PROBE=1 the keys only;  VIEWS=left,front   FR=0,10,20   which pictures;  ARMDBG=1 with PROBE: reach of the arms, every frame

He goes down as the US Army's manual on rappelling has it (TC 21-24, 1-14): the guide hand high on the rope with the arm nearly straight, the
brake hand low behind the right hip, the back straight and leaning out, the legs forward and a shoulder's width apart, just under the hips
because of the load; he looks at the ground over the shoulder of the brake hand. The hook sits at his belt; the rope runs through it.

- rappel_hook: from standing in the side door, facing out: left hand to the bar over the door, the right snaps the hook at his belt on to the
  rope and takes the rope behind his hip; he turns on the sill, leans out with his feet on the edge, bends his knees and jumps off backwards.
  Its last pose is the first of rappel_slide. `rootPath` in the manifest is the way of his root: the game moves him along it.
- rappel_slide (loop): straight down without a stop.
- rappel_land: the brake hand goes to the small of the back, the legs come down, he takes the ground on bent knees, snaps the hook off and
  draws the gun from his back into ready_medium.

- rappel_stop: the rope is at its end: he brakes hard, swings, brings the rope round and locks it in the hook, and rests in rappel_hang.
- rappel_hang (loop): sits in the sling, one hand on the rope.
- rappel_aim (loop): the same with the hips turned to the rope, which passes left of his arms, so every weapon clip can play from spine_01 up.
- rappel_let_go: off the hook, into skydive_idle.   - rappel_shot: hit while sliding, both hands lose the rope; the game takes over with its ragdoll.

In slide and land the rope comes down ROPE metres ahead of his root. The rope's way, for the game: from the eye straight to the hook (the
guide hand lies on that line), round his right hip to the brake hand, and from there down.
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
import heft as HF  # noqa: E402
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
H = importlib.import_module("08h_prone")
N8 = importlib.import_module("08n_parachute")

PASS = "08r-1"
FPS, SIDES = M.FPS, M.SIDES
V, T3, X, Y, Z = Vector, Matrix.Translation, M.X, M.Y, M.Z
KIT = C.REPO / "art" / "equipment" / "rappel_rope_generic"
SPEC = json.loads((KIT / "equipment.json").read_text())
HELI = json.loads((C.REPO / "art" / "vehicles" / "transport_heli_generic" / "vehicle.json").read_text())
SILL = HELI["sideDoor"]["sill"]
STAND = round(HELI["ropes"]["out"] - 1.30, 3)        # m, from his root at stand_rope_* out to the rope
BAR = 2.87 - SILL                                    # m over the sill: middle of the bar
EYE = 2.75 - SILL                                    # socket_rope_*
ROPE = 0.29                                          # m: the rope comes down this far ahead of his root while he hangs on it
PLACES = json.loads((KIT / "source" / "raw" / "places.json").read_text())
SLING, FOOT = SPEC["sling"]["length"], -PLACES["hookFoot"]


def rot(axis, deg):
    return Quaternion(axis, math.radians(deg))


# his root's way in the stand's frame while he hooks on, turns on the sill and jumps: s, x, y, z (m; forward is -y), turn (deg, + to his left)
WAY = [(0.0, 0.0, 0.0, 0.0, 0.0), (0.50, 0.0, -0.02, 0.0, 0.0), (0.66, 0.0, -0.05, 0.0, -28.0), (0.88, 0.0, -0.30, 0.0, -100.0), (1.12, 0.0, -0.80, 0.0, -176.0), (1.27, 0.0, -0.77, 0.0, -180.0),
       (1.42, 0.0, -1.01, -0.10, -180.0), (1.60, 0.0, -1.18, -0.45, -180.0), (1.80, 0.0, -1.24, -1.10, -180.0)]


def root_at(t):
    ts, vs = [w[0] for w in WAY], [w[1:] for w in WAY]
    v = MC.tuple_track(ts, vs, t, MC.segment(ts, t))
    if t > ts[-2]:                                   # he is falling when the clip ends, so the drop does not ease out
        a, b, T = ts[-2], ts[-1], ts[-1] - ts[-2]
        u, v0 = min(1.0, (t - a) / T), -2.6
        d = vs[-1][2] - vs[-2][2]
        v = (v[0], v[1], vs[-2][2] + v0 * T * u + (d - v0 * T) * u * u, v[3])
    return V(v[:3]), v[3]


BELT = Matrix.Identity(4)                            # the belt clip's place on his front in the resting body: belt_place() in main()


def side(s, **kw):
    return {f"{k}_{s}": v for k, v in kw.items()}


# ------------------------------------------------------------------ poses
AIR = dict(Q=(0.0, 0.0, 0.0), hip=(0.0, 0.0, 0.0), leg_l=(0.0,) * 5, leg_r=(0.0,) * 5, air=0.0, air_l=0.0, air_r=0.0)
# hand: pt place, ax way of the thumb, elb way of the elbow (x outward), grip how closed, on how much of it, hips: 1 = place and thumb follow the hips
# (in the resting body), guide: 1 = on the rope between the hook and the eye, `long` m over the shoulder or as high as he reaches; up: 1 = that rope runs straight up
FREE = {f"{k}_{s}": v for s in "lr" for k, v in dict(pt=(0.0, -0.3, 1.1), ax=(0.0, 0.0, 1.0), elb=(0.7, 0.3, -0.7), grip=1.1, on=0.0, hips=0.0, guide=0.0, long=0.90).items()}
ST = dict(M.STAND, **AIR, **FREE, up=0.0)
GUIDE = side("l", ax=(0.0, 0.0, 1.0), elb=(0.80, 0.10, -0.60), grip=2.7, on=1.0, guide=1.0, hips=0.0, pt=(0.0, -ROPE, 1.7), long=0.90)
OUT_ = side("r", pt=(-0.500, 0.105, 0.945), ax=(0.72, -0.66, 0.20), elb=(0.60, 0.80, 0.10), grip=2.7, on=1.0, hips=1.0)         # the rope runs
BACK = side("r", pt=(-0.290, 0.190, 0.985), ax=(0.55, -0.82, 0.10), elb=(0.75, 0.70, -0.10), grip=2.8, on=1.0, hips=1.0)        # the rope is held
# in the air: Q tips him (belly down +), hip from its rest place, leg (thigh forward, out, knee, toes down, toes out)
DOWN = dict(ST, **GUIDE, **OUT_)
DOWN.update(Q=(-24.0, 0.0, 0.0), hip=(0.0, 0.0, 0.0), leg_l=(44.0, 10.0, 20.0, 4.0, 6.0), leg_r=(38.0, 11.0, 26.0, 6.0, 8.0), air=1.0, air_l=1.0, air_r=1.0, up=1.0,
            flex=4.0, twist=-14.0, lean=-3.0, neck=19.0, neck_y=0.0, head_x=30.0, head_y=-6.0, head_z=-50.0, clav_l=20.0, clav_r=-4.0)


def sliding(t):
    """The rope runs through his hands: a fast shiver, the legs give a little, he keeps his eyes on the ground."""
    w = lambda s, *a: N8.wave(t, s, *a, period=2.0)                            # noqa: E731
    return N8.plus(DOWN, Q=(w(1, 1.0, 0.5), w(2, 1.1, 0.4), w(3, 1.8, 0.5)), hip=(w(4, .005, .002), w(5, .005, .003), w(6, 0, .004, 0, .002, 0, .0015)), flex=w(7, 0.7, 0.4), neck=w(8, 0.6, 0.5), head_x=w(9, 1.2, 0.5),
                   head_z=w(10, 2.5, 1.0), pt_r=(w(19, .008, .004), w(20, .010, .005), w(21, .008, .005, .003)), leg_l=(w(11, 1.6, 1.0, 0.5), w(12, 0.8), w(13, 2.2, 1.4, 0.8), w(14, 1.5, 1.0), 0.0),
                   leg_r=(w(15, 1.6, 1.0, 0.5), w(16, 0.8), w(17, 2.2, 1.4, 0.8), w(18, 1.5, 1.0), 0.0))


# ------------------------------------------------------------------ the rope in the hand
GRIP_AT = (0.041, 0.010)                             # m from the gun's grip point to the middle of the rope: towards the fingertips, out of the palm
THUMB_IN = 0.95
THUMB = dict(off=(13.0, 10.0), a=(0, 41), b=(-10, 41), c=(-70, 21))       # mm from the rope's skin to its second joint and its tip; deg each joint may turn
WRAP = {}


def on_rope(grip):
    """0..1: how much of the rope's own grip a closed hand has (the hook and the bar are held at the gun's grip point)."""
    return HF.ease(2.2, 2.65, grip)


def hand_frame(rig, s):
    d = R.bdir(rig, f"hand_{s}")
    p = R.orth(A.PALM[s], d)
    return d, p


def grip_point(rig, s, k):
    """Middle of what the hand holds, from the wrist, in the resting body."""
    B, (d, p) = rig.data.bones, hand_frame(rig, s)
    return B[f"socket_hand_{s}"].head_local - B[f"hand_{s}"].head_local + (d * GRIP_AT[0] + p * GRIP_AT[1]) * k


def held(rig, s, k=1.0):
    """The same point in the posed body."""
    P, B = rig.pose.bones[f"hand_{s}"], rig.data.bones[f"hand_{s}"]
    return P.matrix @ B.matrix_local.inverted() @ (B.head_local + grip_point(rig, s, k))


def thumb_in(rig, s):
    """The thumb swung in beside the first finger, so that it can close over the rope."""
    a, b = R.bdir(rig, f"thumb_02_{s}"), R.bdir(rig, f"index_01_{s}")
    return Quaternion(a.cross(b).normalized(), a.angle(b) * THUMB_IN)


def wrap(rig, s):
    """Degrees for each joint so that fingers and thumb lie round the rope: worked out once in the plane across it."""
    if s in WRAP:
        return WRAP[s]
    B, (d, p) = rig.data.bones, hand_frame(rig, s)
    o = B[f"hand_{s}"].head_local + grip_point(rig, s, 1.0)
    flat = lambda v: complex((v - o).dot(d), (v - o).dot(p)) * 1000          # noqa: E731
    turn = lambda c, a: c * complex(math.cos(math.radians(a)), math.sin(math.radians(a)))      # noqa: E731
    rope, got = SPEC["rope"]["radius"] * 1000, {}

    def chain(n, angles):
        at = [B[f"{n}_0{i}_{s}"].head_local for i in (1, 2, 3)] + [B[f"{n}_03_{s}"].tail_local]
        if n == "thumb":
            at = [at[0] + q0 @ (v - at[0]) for v in at]
        at = [flat(v) for v in at]
        pts, a = [at[0]], 0.0
        for i, da in enumerate(angles):
            a += da
            pts.append(pts[-1] + turn(at[i + 1] - at[i], a))
        return pts
    near = lambda a, b: min(abs(a + (b - a) * u) for u in (0.25, 0.5, 0.75))    # noqa: E731  how near a bone comes to the rope's middle
    for n in ("index", "middle", "ring", "pinky"):
        done, r = [], rope + (8.0 if n == "pinky" else 9.0)
        for i, most in enumerate((88, 98, 78)):
            best = min(range(0, most + 1, 2), key=lambda a: (max(0.0, r - near(*chain(n, done + [a])[i:i + 2])) * 3 + abs(abs(chain(n, done + [a])[i + 1]) - r) + a * 0.02))
            done.append(best)
        got[n] = done
    got["pinky"] = [round(0.5 * (a + b)) for a, b in zip(got["ring"], (66, 52, 40))]        # it is short and lies past the bend of the palm: close it as its neighbour
    q0 = thumb_in(rig, s)
    r, r2 = rope + THUMB["off"][1], rope + THUMB["off"][0]
    got["thumb"] = min(((a, b, c) for a in range(*THUMB["a"], 4) for b in range(*THUMB["b"], 5) for c in range(*THUMB["c"], 5)),
                       key=lambda t: (lambda q: abs(abs(q[2]) - r2) + abs(abs(q[3]) - r) * 1.5 + 3 * sum(max(0.0, r - near(q[i], q[i + 1])) for i in (1, 2)) + 0.04 * sum(abs(x) for x in t))(chain("thumb", t)))
    WRAP[s] = got
    C.log("rope grip", s, got)
    return got


def close_hand(rig, s, grip, thumb):
    """08b's closed hand, and round the rope from `on_rope`."""
    WA.grip_hand(rig, s, grip, thumb=thumb)
    k = on_rope(grip)
    if k <= 0:
        return
    P, (d, p), new = rig.pose.bones, hand_frame(rig, s), {}
    ax = d.cross(p)
    for n, angles in wrap(rig, s).items():
        for i, a in enumerate(angles):
            b = f"{n}_0{i + 1}_{s}"
            old = P[b].rotation_quaternion.copy()
            P[b].rotation_quaternion = (1, 0, 0, 0)
            if n not in ("thumb", "middle") and i == 0:                     # the fingers lie close together
                e, m = R.bdir(rig, b), R.bdir(rig, f"middle_01_{s}")
                if e.cross(m).length > 1e-4:
                    R.rotate(rig, b, e.cross(m).normalized(), 0.6 * math.degrees(e.angle(m)))
            if n == "thumb" and i == 0:
                q = thumb_in(rig, s)
                R.rotate(rig, b, q.axis, math.degrees(q.angle))
            R.rotate(rig, b, ax, a)
            P[b].rotation_quaternion = old.slerp(P[b].rotation_quaternion, k)


def swayed(base, t, k=1.0, turn=3.0):
    """Hanging still: breath, a slow turn and a little sway, 4 s."""
    w = lambda s, *a: N8.wave(t, s, *a, period=4.0) * k                        # noqa: E731
    qx, qy, qz = base["Q"]
    return dict(base, Q=(qx + w(31, 2.4, 0.7), qy + w(32, 2.6, 0.6), qz + w(33, turn, 1.0)), flex=base["flex"] + w(34, 1.6, 0.8), head_z=base["head_z"] + w(35, 11.0, 4.0), head_x=base["head_x"] + w(36, 4.0, 1.5),
                leg_l=tuple(v + w(37 + i, a, a * 0.4) for i, (v, a) in enumerate(zip(base["leg_l"], (3.4, 1.4, 6.0, 4.0, 0.0)))),
                leg_r=tuple(v + w(42 + i, a, a * 0.4) for i, (v, a) in enumerate(zip(base["leg_r"], (3.0, 1.4, 7.0, 4.0, 0.0)))))


# sitting in the sling: the rope is locked in the hook, the left hand steadies him, the right lies on the thigh
HANG = dict(DOWN)
HANG.update(side("r", pt=(-0.165, -0.285, 0.955), ax=(1.0, -0.15, 0.10), elb=(0.85, 0.45, -0.20), grip=0.6, on=1.0, hips=1.0))
HANG.update(Q=(-13.0, 0.0, 0.0), leg_l=(50.0, 9.0, 58.0, 14.0, 6.0), leg_r=(43.0, 11.0, 47.0, 16.0, 8.0), flex=7.0, twist=-3.0, lean=0.0, neck=10.0, head_x=12.0, head_y=0.0, head_z=-14.0, clav_l=16.0, clav_r=0.0, long_l=0.36)
# hips and legs under a weapon clip: turned 20 deg to the rope, the sling led to the side
ROPE_AIM, PULL = (0.22, 0.34), 0.45                              # m: the rope to his left and ahead of his root while he shoots; clear of every arm and gun in aim, draw, stow and reload
AIMING = dict(HANG, Q=(-12.0, 0.0, 20.0), leg_l=(46.0, 12.0, 56.0, 14.0, 6.0), leg_r=(40.0, 13.0, 46.0, 14.0, 8.0), on_l=0.0, on_r=0.0, guide_l=0.0)


# ------------------------------------------------------------------ posing
def out(v, sx):
    return V((sx * v[0], v[1], v[2]))


def hips(rig):
    return rig.pose.bones["pelvis"].matrix @ rig.data.bones["pelvis"].matrix_local.inverted()


def hook_at(rig, eye, pull=0.0):
    """The belt clip's bow and the middle of the hook when the rope carries him: out from the belt, up towards the eye, `pull` to his left."""
    G = hips(rig)
    bow = G @ BELT @ V((0, *PLACES["clipBow"]))
    d = ((eye - bow).normalized() * 0.32 + (G.to_3x3() @ V((pull, -1, 0)))).normalized()     # under the pouch over his belt, then up
    return bow, bow + d * (SLING + FOOT)


def eye_of(clip_way, W, at=None):
    """Where the rope comes from: the helicopter's eye, or straight above."""
    return W @ V((0, -STAND, EYE)) if clip_way else V((*(at or (0.0, -ROPE)), 14.0))


def arms(rig, b, W, eye):
    """Hands to their places (W: from the frame of the places to the rig's), `on` 0..1 over the arms as they are."""
    P, B, K, miss = rig.pose.bones, rig.data.bones, N8.chest(rig), {}
    Kr, Wr, G = K.to_3x3(), W.to_3x3(), hips(rig)
    hook = hook_at(rig, eye)[1].lerp(hook_at(rig, eye_of(None, W))[1], min(1.0, max(0.0, b["up"])))
    rope = (eye - hook).normalized()
    rope = rope.lerp(V((0, 0, 1)), min(1.0, max(0.0, b["up"]))).normalized()
    for s, sx in SIDES:
        w = min(1.0, max(0.0, b[f"on_{s}"]))
        if w < 1e-3:
            continue
        up = P[f"upperarm_{s}"]
        sh, fk, fk_el = up.matrix.translation.copy(), P[f"hand_{s}"].matrix.copy(), P[f"lowerarm_{s}"].matrix.translation.copy()
        h_, g_ = min(1.0, max(0.0, b[f"hips_{s}"])), min(1.0, max(0.0, b[f"guide_{s}"]))
        goal, ax = (W @ V(b[f"pt_{s}"])).lerp(G @ V(b[f"pt_{s}"]), h_), (Wr @ V(b[f"ax_{s}"])).lerp(G.to_3x3() @ V(b[f"ax_{s}"]), h_).normalized()
        l1, l2 = (B[f"lowerarm_{s}"].head_local - B[f"upperarm_{s}"].head_local).length, (B[f"hand_{s}"].head_local - B[f"lowerarm_{s}"].head_local).length
        if g_ > 0:                                                          # on the rope `long` over the shoulder, or as high as he reaches
            c, R_ = sh - hook, 0.945 * (l1 + l2) + 0.100
            m_ = c.dot(rope)
            most, want = math.sqrt(max(0.0, R_ * R_ - (c.length_squared - m_ * m_))), b[f"long_{s}"]
            goal = goal.lerp(hook + rope * (m_ + (most + want - math.sqrt((most - want) ** 2 + 0.0016)) / 2), g_)
            ax = ax.lerp(rope, g_).normalized()
        rest = B[f"hand_{s}"].matrix_local
        grip = grip_point(rig, s, on_rope(b[f"grip_{s}"]))
        d0 = R.bdir(rig, f"hand_{s}")
        d0 = (rest.to_3x3() @ V((0, 1, 0))).normalized()
        p0 = R.orth(A.PALM[s], d0)
        rest3 = Matrix((d0, p0, d0.cross(p0))).transposed()
        pole, at = Kr @ out(b[f"elb_{s}"], sx), goal.copy()
        for _ in range(14):
            d = at - sh
            r = min(d.length, 0.997 * (l1 + l2))
            d = d.normalized()
            x = (l1 * l1 + r * r - l2 * l2) / (2 * r)
            el = sh + d * x + R.orth(pole, d) * math.sqrt(max(0.0, l1 * l1 - x * x))
            fo = (sh + d * r - el).normalized()
            f = (fo - ax * fo.dot(ax) * 0.72).normalized()                  # the fist lies a little slanted on the rope, as the forearm comes
            third = R.orth(ax, f) * -sx
            q = Matrix((f, third.cross(f), third)).transposed() @ rest3.transposed()
            at = at.lerp(goal - q @ grip, 0.7)
        m = (q @ rest.to_3x3()).to_4x4()
        m.translation = at
        far = (at - sh).length / (l1 + l2)
        m = Matrix.LocRotScale(fk.translation.lerp(at, w), fk.to_quaternion().slerp(m.to_quaternion(), w), None)
        el = fk_el.lerp(el, w)
        mid = (sh + m.translation) / 2
        away = R.orth(el - mid, (m.translation - sh).normalized()) if (el - mid).length > 1e-4 else pole
        R.move_to(rig, f"ctrl_elbow_pole_{s}", pos=mid + away * 0.5)
        rig[f"ik_arm_{s}"] = 1.0
        P[f"ctrl_hand_ik_{s}"].matrix = m
        rig.update_tag()
        bpy.context.view_layer.update()
        close_hand(rig, s, max(0.0, b[f"grip_{s}"] - b["curl"] * (1 - w)) if w > 0.5 else 0.0, 0.8 * w)
        bpy.context.view_layer.update()
        miss[s] = (P[f"hand_{s}"].matrix.translation - m.translation).length * 1000
        if os.environ.get("ARMDBG"):
            print("ARM", s, "miss", round(miss[s]), "reach", round(far, 2), "wrist", round(math.degrees(fo.angle(f))), "over", round(WA.arm_overshoot(rig, s), 1))
    return miss


def body(rig, b, feet, lifts, W, way=None):
    """Stand (08c) and hang in one: the hips and each leg go over from the floor to the air by `air`, `air_l`, `air_r`; then the hands."""
    P, B = rig.pose.bones, rig.data.bones
    relax = A.relax_hands
    if max(b["on_l"], b["on_r"]) > 0.5:                                      # arms() closes the hand that holds; the other stays loose
        A.relax_hands = lambda r, c: [relax_one(r, s, c) for s, _ in SIDES if b[f"on_{s}"] <= 0.5]
    try:
        M.pose(rig, b, feet, lifts)
    finally:
        A.relax_hands = relax
    names = ["pelvis"] + [f"ctrl_{k}_{s}" for k in ("foot_ik", "knee_pole") for s, _ in SIDES]
    stand = {n: W @ P[n].matrix for n in names}
    rest, q = B["pelvis"].matrix_local, rot(Z, b["Q"][2]) @ rot(Y, b["Q"][1]) @ rot(X, b["Q"][0])
    air = {"pelvis": (q.to_matrix() @ rest.to_3x3()).to_4x4()}
    air["pelvis"].translation = rest.translation + V(b["hip"])
    G = air["pelvis"] @ rest.inverted()
    for s, sx in SIDES:
        fl, ab, kn, pt, to = b[f"leg_{s}"]
        qt = q @ rot(Y, -sx * ab) @ rot(X, -fl)
        qc = qt @ rot(X, kn)
        hip, knee, ank = B[f"thigh_{s}"].head_local, B[f"calf_{s}"].head_local, B[f"foot_{s}"].head_local
        k = G @ hip + qt @ (knee - hip)
        f = (qc @ rot(Z, sx * to) @ rot(X, pt)).to_matrix().to_4x4() @ T3(-A.FEET[s].ankle) @ A.FEET[s].M0
        f.translation += k + qc @ (ank - knee)
        air[f"ctrl_foot_ik_{s}"], air[f"ctrl_knee_pole_{s}"] = f, T3(k + qt @ V((0, -0.5, 0)))
    for n in names:
        w = min(1.0, max(0.0, max(b["air"], b[f"air_{n[-1]}"]) if "pole" in n else b["air" if n == "pelvis" else f"air_{n[-1]}"]))
        (la, ra, _), (lb, rb, _) = stand[n].decompose(), air[n].decompose()
        P[n].matrix = Matrix.LocRotScale(la.lerp(lb, w), ra.slerp(rb, w), None)
        bpy.context.view_layer.update()
    return arms(rig, b, W, eye_of(way, W))


def relax_one(rig, s, curl):
    """08_anim's loose hand, for one side."""
    keep = {n: rig.pose.bones[n].matrix_basis.copy() for n in rig.pose.bones.keys() if n.endswith("_r" if s == "l" else "_l")}
    RELAX(rig, curl)
    for n, m in keep.items():
        rig.pose.bones[n].matrix_basis = m


RELAX = A.relax_hands


# ------------------------------------------------------------------ clips
class Rope(M.Clip):
    """Keys of body and feet as in 08c; `way` gives the root's way when the places are in the stand's frame."""
    way = None
    world = False                                    # pictures only: leave the root where it stood
    draw = None                                      # (seconds in this clip when draw_medium starts, blend from, blend to)

    def root(self, t):
        if not self.way:
            return Matrix.Identity(4)
        p, yaw = self.way(t)
        return T3(p) @ rot(Z, yaw).to_matrix().to_4x4()

    def keys_at(self, t):
        return self.keys[0].body if t <= 0 else self.keys[-1].body if t * FPS >= self.N - 1e-6 else M.keyed(self, t)[0]

    def pose(self, rig, f, lift=0.0):
        t = f / FPS
        i = 0 if f == 0 else -1 if f >= self.N else None
        b, feet, lifts = (self.keys[i].body, self.keys[i].feet, None) if i is not None else M.keyed(self, t)
        return body(rig, b, feet, lifts, self.root(t).inverted(), self.way)


class Hang(Rope):
    """A loop on the locked rope; the hips are moved so that the hook stays on the rope's line."""

    def __init__(self, name, base, at, turn, upper=None):
        super().__init__(name, [M.Key(0.0, base, M.idle_feet()), M.Key(4.0, base, M.idle_feet())], loop=True, meta={"ropeAhead": -at[1], **({"ropeLeft": at[0], "ropePull": PULL} if at[0] else {})})
        self.base, self.at, self.turn, self.upper, self.locked = base, at, turn, upper, True

    def b_at(self, rig, t):
        b = swayed(self.base, t, turn=self.turn)
        for _ in range(3):
            body(rig, b, M.idle_feet(), None, Matrix.Identity(4))
            hook = hook_at(rig, eye_of(None, None, self.at), self.meta.get("ropePull", 0.0))[1]
            b = dict(b, hip=(b["hip"][0] + self.at[0] - hook.x, b["hip"][1] + self.at[1] - hook.y, b["hip"][2]))
        return b

    def pose(self, rig, f, lift=0.0):
        return body(rig, self.b_at(rig, (f % self.N) / FPS), M.idle_feet(), None, Matrix.Identity(4))


class Slide(Rope):
    def __init__(self):
        super().__init__("rappel_slide", [M.Key(0.0, DOWN, M.idle_feet()), M.Key(2.0, DOWN, M.idle_feet())], loop=True, meta={"ropeAhead": ROPE})

    def pose(self, rig, f, lift=0.0):
        return body(rig, sliding(f / FPS), M.idle_feet(), None, Matrix.Identity(4))


def mixed(a, b, u):
    """A pose between two."""
    m = lambda x, y: tuple(m(i, j) for i, j in zip(x, y)) if isinstance(x, (tuple, list)) else x + (y - x) * u      # noqa: E731
    return {k: m(a[k], b[k]) if k in b else v for k, v in a.items()}


def hook_on(end):
    K, f0 = M.Key, M.idle_feet()
    bar = side("l", pt=(0.165, -STAND, BAR), ax=(-1.0, 0.0, 0.0), elb=(0.75, -0.55, -0.35), grip=1.25, on=1.0)
    ft = lambda l, r: {"l": M.idle_feet(pitch=l)["l"], "r": M.idle_feet(pitch=r)["r"]}      # noqa: E731
    snap = side("r", pt=(-0.045, -0.335, 1.085), ax=(0.05, -0.35, 1.0), elb=(0.85, 0.40, -0.30), grip=2.1, on=1.0, hips=1.0)
    # the hook comes up from the belt, the left hand goes for the bar, his eyes with it
    look = dict(ST, pelvis=(-0.030, -0.010, -0.040, 4.0, -3.0), hinge=5.0, flex=4.0, twist=2.0, lean=3.0, neck=-8.0, head_x=-16.0, head_z=0.0, head_y=0.0, clav_l=8.0, clav_r=2.0)
    look.update(side("l", pt=(0.24, -0.40, 1.72), ax=(-1.0, 0.0, 0.3), elb=bar["elb_l"], grip=0.5, on=0.85), **dict(snap, pt_r=(-0.08, -0.31, 1.03), on_r=0.9))
    reach = dict(look, **bar, **snap)
    reach.update(pelvis=(0.0, -0.115, 0.020, 2.0, 0.0), hinge=9.0, flex=3.0, twist=-4.0, lean=-4.0, neck=8.0, head_x=14.0, head_z=-6.0, clav_l=24.0, clav_r=2.0)
    click = dict(reach, pelvis=(0.0, -0.135, 0.010, 0.0, 0.0), pt_r=(-0.045, -0.350, 1.110), hinge=7.0)
    # the right takes the rope under the hook and lays it behind his hip while he turns on the right foot; the left comes down from the bar on to the rope
    under = dict(click, **side("r", pt=(-0.21, -0.31, 0.98), ax=(0.9, -0.2, 0.4), elb=(0.8, 0.6, -0.1), grip=2.7, on=1.0, hips=1.0))
    under.update(pelvis=(0.02, -0.15, -0.03, -16.0, 0.0), twist=-8.0, head_z=-22.0, neck=4.0, head_x=4.0)
    turn = dict(end, **OUT_)
    turn.update({k: under[k] for k in ("pelvis", "hinge")}, Q=(-3.0, 4.0, 0.0), hip=(0.0, 0.0, -0.09), flex=6.0, twist=-8.0, lean=0.0, head_z=-30.0, head_x=8.0, neck=6.0, clav_l=20.0, air=1.0, air_l=0.0, air_r=0.0, up=0.0,
                pt_l=(-0.02, -0.55, 1.72), ax_l=(-0.4, 0.0, 0.9), grip_l=0.7, guide_l=0.6, leg_l=(20.0, 10.0, 40.0, 8.0, 8.0), leg_r=(20.0, 10.0, 40.0, 8.0, 8.0))
    # feet on the edge, legs nearly straight, all his weight out in the rope
    edge = dict(turn, **GUIDE, **BACK)
    edge.update(Q=(-20.0, 0.0, 0.0), hip=(0.0, 0.03, -0.30), flex=9.0, twist=-10.0, head_z=-38.0, head_x=12.0, neck=8.0, leg_l=(60.0, 9.0, 24.0, 0.0, 6.0), leg_r=(58.0, 9.0, 26.0, 0.0, 6.0))
    bend = dict(edge, Q=(-15.0, 0.0, 0.0), hip=(0.0, -0.05, -0.42), flex=15.0, head_x=14.0)
    jump = dict(end, **OUT_)
    jump.update(Q=(-20.0, 1.0, 0.0), hip=(0.0, 0.0, -0.31), flex=4.0, up=0.15, leg_l=(66.0, 10.0, 26.0, 16.0, 6.0), leg_r=(62.0, 11.0, 30.0, 18.0, 8.0), head_z=-38.0, pelvis=under["pelvis"], hinge=under["hinge"])
    swing = dict(jump, Q=(-30.0, 1.0, 0.0), hip=(0.0, 0.0, -0.13), leg_l=(48.0, 11.0, 38.0, 12.0, 6.0), leg_r=(40.0, 12.0, 46.0, 14.0, 8.0), up=0.5)
    on_edge = {s: ("std", (-0.135 if s == "l" else -0.135, 0.0, 0.0, 0.0, 0.0, 0.0)) for s, _ in SIDES}
    # where the balls of his feet stand on the edge once he has turned: x is mirrored because he faces the other way
    for s, sx in SIDES:
        ball = A.FEET[s].ball
        on_edge[s] = M.std(dx=-abs(ball.x) - 0.150, dy=EDGE - ball.y, yaw=-sx * 180.0 + 7.0, pitch=-12.0)
    # three quick steps, so the boots pass clear of each other: the right one back and round, the left along the edge, the right to the edge
    spot = lambda s, x, y, yaw, **k: M.std(dx=(x if s == "l" else -x) - abs(A.FEET[s].ball.x), dy=y - A.FEET[s].ball.y, yaw=yaw if s == "l" else -yaw, **k)      # noqa: E731  ball and heading as seen from the stand
    back, wait = spot("r", -0.03, 0.15, -82.0, pitch=-8.0), M.std(*[u + v for u, v in zip(M.idle_feet()["l"][1][:3], (0.0, 0.0, -30.0))], pitch=-8.0)
    step1, step2, step3 = {"r": back, "l": wait}, {"r": back, "l": spot("l", 0.0, EDGE - 0.01, -105.0, lift=0.06, pitch=-6.0)}, {"r": spot("r", 0.10, 0.02, -140.0, lift=0.06, pitch=-8.0), "l": on_edge["l"]}
    flat = {s: M.std(*v[1][:4], 0.0) for s, v in on_edge.items()}                      # the toes are straight again in the air
    kp = [K(0.0, ST, f0), K(0.20, look, ft(0.0, -4.0)), K(0.40, reach, ft(-13.0, -15.0)), K(0.50, click, ft(-14.0, -16.0)), K(0.62, under, ft(-16.0, -16.0)), K(0.76, mixed(under, turn, 0.35), step1, arc={"r": 0.06}), K(0.88, turn, step2),
          K(1.00, mixed(turn, edge, 0.5), step3), K(1.12, edge, on_edge), K(1.27, bend, on_edge), K(1.42, dict(jump, air_l=1.0, air_r=1.0), on_edge), K(1.60, swing, flat), K(1.80, end, flat)]
    clip = Rope("rappel_hook", kp, markers=[("hand_on_bar", 0.40), ("hook_on", 0.50), ("feet_off", 1.3667)])
    clip.way = root_at
    way = []
    for f in range(clip.N + 1):
        p, yaw = root_at(f / FPS)
        way.append([round(f / FPS, 4), round(-p.y, 4), round(p.x, 4), round(p.z, 4), round(yaw, 2)])
    clip.meta = {"rootPath": {"comment": "of his root from where he stood: [s, forward m, left m, up m, turn deg, + to his left]", "keys": way}}
    return clip


EDGE = -0.105                                        # y of the balls of his feet on the sill's edge


def landing(start):
    f0, K = M.idle_feet(), M.Key
    ft = lambda l, r, dl=0.0, dr=0.0: {"l": M.idle_feet(pitch=l, dy=dl)["l"], "r": M.idle_feet(pitch=r, dy=dr)["r"]}      # noqa: E731
    ground = dict(pelvis=(-0.010, 0.030, -0.095, -3.0, 0.0), hinge=8.0)
    # the brake hand to the small of the back: the rope catches him, he sits into it, then the legs go down for the ground
    brake = dict(start, **BACK)
    brake.update(**ground, Q=(-31.0, 0.0, 0.0), hip=(0.0, 0.015, -0.045), flex=12.0, neck=14.0, head_x=14.0, leg_l=(56.0, 9.0, 30.0, 0.0, 6.0), leg_r=(50.0, 10.0, 36.0, 2.0, 8.0), clav_l=25.0)
    near = dict(brake, Q=(-13.0, 0.0, 0.0), hip=(0.0, 0.035, -0.060), flex=9.0, leg_l=(27.0, 6.0, 24.0, 0.0, 6.0), leg_r=(18.0, 6.0, 28.0, 4.0, 7.0), clav_l=18.0, head_z=-20.0, long_l=0.48)
    touch = dict(near, long_l=0.20, air=0.0, air_l=0.0, air_r=0.0, flex=9.0, neck=8.0, head_x=8.0, head_z=-8.0)
    low = dict(touch, long_l=-0.05, pelvis=(0.0, 0.085, -0.270, -4.0, 2.0), hinge=20.0, flex=16.0, lean=0.0, twist=-4.0, neck=0.0, head_x=-6.0, head_z=0.0, head_y=0.0, clav_l=10.0)
    # the left drops to the hook and snaps it off, the right lets the rope go and is already by the gun
    unhook = dict(low, pelvis=(-0.010, 0.050, -0.165, -8.0, 0.0), hinge=13.0, flex=12.0, neck=4.0, head_x=4.0, clav_l=0.0,
                  **{})
    unhook.update(side("l", pt=(0.03, -0.330, 1.110), ax=(-0.5, -0.2, 0.8), elb=(0.85, 0.35, -0.35), grip=1.7, on=1.0, hips=1.0, guide=0.0), grip_r=0.6)
    turn = dict(ST, pelvis=(-0.030, 0.020, -0.075, -12.0, -2.0), hinge=7.0, flex=8.0, twist=-7.0, lean=2.0, neck=0.0, head_x=-3.0, head_z=8.0, head_y=0.0, neck_y=0.0)
    turn.update(side("l", pt=(0.20, -0.33, 1.05), ax=(-0.5, 0.0, 0.8), elb=(0.8, 0.4, -0.4), grip=1.2, on=0.5, hips=1.0), **side("r", pt=(-0.40, 0.10, 1.05), ax=(0.0, -0.8, 0.5), elb=(0.6, 0.9, 0.0), grip=0.7, on=0.5, hips=1.0))
    stand = dict(turn, pelvis=(-0.03, 0.01, -0.04, -14.0, 0.0), hinge=4.0, on_l=0.0, on_r=0.0)
    ahead, behind = -0.10, 0.03
    clip = Rope("rappel_land", [K(0.0, start, ft(0, 0, ahead, behind)), K(0.18, brake, ft(0, 0, ahead, behind)), K(0.37, near, ft(4.0, -6.0, ahead, behind)), K(0.4667, touch, ft(3.0, -12.0, ahead, behind)), K(0.63, low, ft(0.0, -30.0, ahead, behind)),
                                K(0.80, unhook, ft(0.0, -28.0, ahead, behind)), K(1.02, turn, ft(0.0, -24.0, ahead, behind)), K(1.36, stand, ft(0.0, -14.0, 0.0, behind), arc={"l": 0.05}), K(1.70, stand, f0, arc={"r": 0.05}), K(2.1667, stand, f0)],
                markers=[("foot_l_down", 0.4667), ("foot_r_down", 0.5333), ("hands_off", 0.8), ("gun_in_hand", 1.2)], meta={"ropeAhead": ROPE})
    clip.draw = (0.65, 0.88, 1.18, 1.36, 1.98)
    return clip


def stopping(start, rest):
    f0, K = M.idle_feet(), M.Key
    clamp = dict(start, **BACK)
    clamp.update(Q=(-34.0, 0.0, 0.0), hip=(0.0, 0.0, -0.05), flex=12.0, leg_l=(62.0, 9.0, 24.0, 2.0, 6.0), leg_r=(56.0, 10.0, 30.0, 4.0, 8.0), head_x=16.0, clav_l=24.0)
    deep = dict(clamp, Q=(-26.0, 1.0, 0.0), hip=(0.0, -0.01, -0.075), flex=17.0, leg_l=(66.0, 9.0, 52.0, 6.0, 6.0), leg_r=(60.0, 10.0, 58.0, 8.0, 8.0), head_x=20.0, neck=22.0)
    back = dict(clamp, Q=(-9.0, -1.0, 3.0), hip=(0.0, -0.03, 0.02), flex=6.0, leg_l=(38.0, 9.0, 40.0, 12.0, 6.0), leg_r=(31.0, 11.0, 34.0, 14.0, 8.0), head_z=-24.0, clav_l=18.0, long_l=0.50)
    # the right brings the rope round the hip and up through the hook
    lock = dict(rest, Q=(-13.0, 1.0, -2.0), flex=13.0, neck=20.0, head_x=24.0, head_z=-6.0, leg_l=(48.0, 9.0, 52.0, 12.0, 6.0), leg_r=(41.0, 11.0, 42.0, 14.0, 8.0), clav_r=4.0)
    lock.update(side("r", pt=(-0.075, -0.330, 1.050), ax=(0.35, -0.45, 0.85), elb=(0.90, 0.35, -0.25), grip=2.7, on=1.0, hips=1.0))
    push = dict(lock, pt_r=(-0.050, -0.345, 1.120), flex=12.0)
    clip = Rope("rappel_stop", [K(0.0, start, f0), K(0.12, clamp, f0), K(0.28, deep, f0), K(0.55, back, f0), K(0.86, lock, f0), K(1.02, push, f0), K(1.40, dict(rest, grip_r=0.7), f0), K(1.70, rest, f0)],
                markers=[("stopped", 0.2667), ("locked", 1.0333)], meta={"ropeAhead": ROPE})
    return clip


def letting_go(rest):
    f0, K = M.idle_feet(), M.Key
    reach = dict(rest, flex=12.0, neck=18.0, head_x=20.0, head_z=-4.0)
    reach.update(side("r", pt=(-0.050, -0.330, 1.085), ax=(0.05, -0.35, 1.0), elb=(0.85, 0.40, -0.30), grip=2.0, on=1.0, hips=1.0))
    pull = dict(reach, hip=tuple(a + b for a, b in zip(rest["hip"], (0.0, -0.03, 0.055))), long_l=0.28, flex=9.0, leg_l=(62.0, 9.0, 66.0, 10.0, 6.0), leg_r=(55.0, 11.0, 58.0, 12.0, 8.0), clav_l=6.0)
    free = dict(pull, Q=(-6.0, 0.0, 0.0), hip=(0.0, 0.0, 0.02), leg_l=(40.0, 11.0, 48.0, 12.0, 6.0), leg_r=(33.0, 12.0, 40.0, 14.0, 8.0), flex=4.0, head_x=14.0, guide_l=0.0)
    free.update(side("l", pt=(0.30, -0.42, 1.52), ax=(-0.4, -0.3, 0.8), elb=(0.8, 0.3, -0.5), grip=0.6, hips=1.0, on=1.0), **side("r", pt=(-0.40, -0.30, 1.20), ax=(0.4, -0.5, 0.7), elb=(0.8, 0.4, -0.3), grip=0.6))
    clip = Rope("rappel_let_go", [K(0.0, rest, f0), K(0.28, reach, f0), K(0.50, pull, f0), K(0.62, dict(pull, grip_l=2.7), f0), K(0.86, free, f0), K(1.70, dict(free, Q=(10.0, 0.0, 0.0)), f0)],
                markers=[("hook_off", 0.5333), ("hands_off", 0.6333)], meta={"ropeAhead": 0.33})
    # he pushes himself back from the rope before he tips over, so that he falls clear of it
    clip.meta["rootPath"] = {"comment": "of his root from where he hung: [s, forward m, left m, up m, turn deg]; the fall comes on top", "keys": [[0.0, 0.0, 0.0, 0.0, 0.0], [0.6, 0.0, 0.0, 0.0, 0.0], [0.8, -0.12, 0.0, 0.0, 0.0], [1.0, -0.38, 0.0, 0.0, 0.0], [1.2, -0.62, 0.0, 0.0, 0.0], [1.4, -0.80, 0.0, 0.0, 0.0], [1.7, -1.0, 0.0, 0.0, 0.0]]}
    clip.draw, clip.into, clip.locked = (1.70, 0.74, 1.62, 0.80, 1.68), "skydive_idle", True
    return clip


def shot(start):
    f0, K = M.idle_feet(), M.Key
    hit = dict(start, Q=(-29.0, 5.0, -9.0), hip=(-0.02, 0.05, -0.02), flex=18.0, twist=16.0, lean=8.0, neck=26.0, head_x=20.0, head_z=-20.0, leg_l=(56.0, 12.0, 40.0, 8.0, 6.0), leg_r=(50.0, 14.0, 50.0, 10.0, 8.0))
    hit.update(side("r", pt=(-0.47, 0.06, 1.02), ax=(0.5, -0.7, 0.4), elb=(0.8, 0.6, 0.0), grip=1.2))
    lost = dict(hit, Q=(-46.0, 9.0, -12.0), flex=6.0, twist=20.0, lean=6.0, neck=6.0, head_x=0.0, guide_l=0.0)
    lost.update(side("l", pt=(0.32, -0.52, 1.50), ax=(-0.3, 0.2, 0.9), elb=(0.8, 0.0, -0.6), grip=0.7, hips=1.0, on=1.0), **side("r", pt=(-0.52, -0.22, 1.22), ax=(0.2, -0.6, 0.7), elb=(0.8, 0.5, -0.2), grip=0.7))
    limp = dict(lost, Q=(-74.0, 14.0, -16.0), hip=(-0.02, 0.10, -0.04), flex=-3.0, twist=12.0, neck=-10.0, head_x=-14.0, head_z=-10.0, leg_l=(58.0, 14.0, 38.0, 18.0, 8.0), leg_r=(44.0, 17.0, 56.0, 20.0, 12.0), pt_l=(0.52, -0.40, 1.24), pt_r=(-0.52, -0.02, 1.36), grip_l=0.5, grip_r=0.4)
    slack = dict(limp, Q=(-92.0, 27.0, -26.0), flex=-9.0, twist=3.0, lean=-5.0, neck=-20.0, head_x=-22.0, head_z=14.0, leg_l=(40.0, 16.0, 26.0, 24.0, 8.0), leg_r=(16.0, 20.0, 62.0, 26.0, 12.0), pt_l=(0.66, -0.12, 1.20), pt_r=(-0.62, -0.08, 1.34))
    clip = Rope("rappel_shot", [K(0.0, start, f0), K(0.10, hit, f0), K(0.30, lost, f0), K(0.54, limp, f0), K(0.90, slack, f0)], markers=[("hands_off", 0.1667)], meta={"ropeAhead": ROPE, "holdLastFrame": True})
    return clip


def define_clips(rig):
    slide = Slide()
    B = rig.data.bones
    # the middle of the rope in each hand socket's own frame, for the game (glTF axes are the bone's own)
    hold = {s: [round(v, 4) for v in B[f"socket_hand_{s}"].matrix_local.to_3x3().inverted() @ (grip_point(rig, s, 1.0) - grip_point(rig, s, 0.0))] for s, _ in SIDES}
    slide.meta["ropeGrip"] = hold
    start = sliding(0.0)
    hang = Hang("rappel_hang", HANG, (0.0, -0.33), 7.0)
    rest = hang.b_at(rig, 0.0)
    clips = [hook_on(start), slide, landing(start), stopping(start, rest), hang, Hang("rappel_aim", AIMING, (ROPE_AIM[0], -ROPE_AIM[1]), 2.0, "aim_medium"), letting_go(rest), shot(start)]
    for c in (clips[0], *clips[2:5], *clips[6:]):
        c.meta["ropeGrip"] = hold
    return clips


def blended(rig, names, a, b, w_up, w_low):
    """Two captured poses mixed bone by bone in their own spaces."""
    B, new = rig.data.bones, {}
    for n in sorted(names, key=lambda k: len(B[k].parent_recursive)):
        p = B[n].parent.name if B[n].parent and B[n].parent.name in names else None
        x, y = (g[p].inverted() @ g[n] if p else g[n] for g in (a, b))
        w = w_low if n in ("root", "pelvis") or n.split("_")[0] in ("thigh", "calf", "foot", "ball") else w_up
        m = Matrix.LocRotScale(x.translation.lerp(y.translation, w), x.to_quaternion().slerp(y.to_quaternion(), w), None)
        new[n] = new[p] @ m if p else m
    return new


def layered(rig, names, low, up):
    """Hips and legs of one captured pose under the upper body of another, the way the game does it (contract section 6): the trunk keeps its direction."""
    B, new = rig.data.bones, {}
    for n in sorted(names, key=lambda k: len(B[k].parent_recursive)):
        line = [n] + [p.name for p in B[n].parent_recursive]
        if "spine_01" not in line:
            new[n] = low[n]
            continue
        p = B[n].parent.name
        m = new[p] @ up[p].inverted() @ up[n]
        new[n] = Matrix.LocRotScale(m.translation, up[n].to_quaternion(), None) if n == "spine_01" else m
    return new


def sampled(rig, names, name):
    """Every frame of a clip that is already made."""
    act, got = bpy.data.actions[name], []
    A.play(rig, act, act.slots[0] if len(act.slots) else None)
    for f in range(int(act.frame_range[1]) + 1):
        bpy.context.scene.frame_set(f)
        got.append(A.capture(rig, names))
    A.stop(rig)
    return got


# ------------------------------------------------------------------ pictures and measures
class Kit:
    """Rope, hook, sling and clip, the bar and the sill, and the guns on his back, as the game puts them there."""

    def __init__(self, rig):
        self.rig = rig
        with bpy.data.libraries.load(str(KIT / "source" / "rope.blend"), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n.endswith("_lod0") and not n.startswith("coil")]
        self.o = {}
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
            o.hide_render = False
            self.o[o.name.split("_lod0")[0]] = o
        self.long, self.short = [], []
        for name, n, into in (("rope", 14, self.long), ("short", 90, self.short)):
            for _ in range(n):
                o = self.o[name].copy()
                bpy.context.scene.collection.objects.link(o)
                into.append(o)
            self.o[name].hide_render = True
        for o in list(bpy.data.objects):
            if ":" in o.name:
                o.hide_render = True
        self.rifle, self.tube = WA.append_weapon("rifle_generic", "rifle_08r"), WA.append_weapon("launcher_generic", "launcher_08r")
        self.solid = {}
        for n, at, size in (("bar", (0, -STAND, BAR), (1.0, .068, .068)), ("eye", (0, -STAND, EYE + .038), (.02, .02, .09)), ("floor", (0, .60, -.06), (2.4, 1.494, .12)), ("hull", (0, -.10, -.60), (2.4, .10, 1.0))):
            bpy.ops.mesh.primitive_cube_add(size=1, location=at)
            o = bpy.context.object
            o.name, o.scale = f"show_{n}", size
            m = bpy.data.materials.new("show")
            m.diffuse_color = (.3, .32, .28, 1)
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.22, .24, .18, 1)
            o.data.materials.append(m)
            self.solid[n] = o
        R.reset_pose(rig)

    def lay(self, line, pool, n, stretch=False):
        """Pieces of rope along a line of points; n: length of a piece."""
        use, left, i, at = [], list(line), 0, V(line[0])
        run = [0.0]
        for a, b in zip(line, line[1:]):
            run.append(run[-1] + (b - a).length)

        def on(d):
            for k in range(1, len(run)):
                if d <= run[k] + 1e-9:
                    return line[k - 1].lerp(line[k], (d - run[k - 1]) / max(1e-9, run[k] - run[k - 1]))
            return line[-1]
        k = max(1, round(run[-1] / n))
        for j in range(k):
            a, b = on(run[-1] * j / k), on(run[-1] * (j + 1) / k)
            o = pool.pop()
            q = (a - b).to_track_quat("Z", "Y").to_matrix().to_4x4()
            o.matrix_world = T3(a) @ q @ Matrix.Diagonal((1, 1, (b - a).length / n, 1))
            o.hide_render = False

    def set(self, clip, f, W):
        """W: from the stand's or the root's frame to the picture's."""
        t, mk = f / FPS, dict(clip.markers)
        hooks, on, off = clip.name == "rappel_hook", t >= mk.get("hook_on", -1), t >= mk.get("hook_off", mk.get("hands_off", 99))
        locked = getattr(clip, "locked", False) or t >= mk.get("locked", 99)
        left, ahead = clip.meta.get("ropeLeft", 0.0), clip.meta.get("ropeAhead", ROPE)
        for n in ("bar", "eye", "hull", "floor"):
            self.solid[n].hide_render = not hooks
        P, n1, n2 = self.rig.pose.bones, SPEC["rope"]["piece"], SPEC["rope"]["short"]
        eye = W @ V((0, -STAND, EYE)) if hooks else V((left, -ahead, 3.4))
        self.o["end"].hide_render = True
        G = hips(self.rig)
        self.o["clip"].matrix_world = G @ BELT
        bow, hook = hook_at(self.rig, eye if hooks else V((left, -ahead, 14.0)), clip.meta.get("ropePull", 0.0))
        b = clip.base if isinstance(clip, Hang) else sliding(t) if clip.loop else clip.keys_at(t)
        fist = {s: held(self.rig, s, on_rope(b[f"grip_{s}"])) for s, _ in SIDES}
        if not on:                                                          # the hook is in his right hand
            up = (G.to_3x3() @ V(b["ax_r"])).normalized()
            hook = fist["r"] + up * 0.055
        elif off:
            up, hook = V((0, -.35, -1)).normalized() * -1, bow + V((0, -.02, -.10))
        else:
            up = (hook - bow).normalized()
        fwd = G.to_3x3() @ V((0, -1, 0))
        x = up.cross(fwd).normalized() if abs(up.dot(fwd)) < 0.98 else V((1, 0, 0))
        h = Matrix((x, up.cross(x), up)).transposed().to_4x4()
        h.translation = hook
        self.o["hook"].matrix_world = h
        long, short = list(self.long), list(self.short)
        for o in long + short:
            o.hide_render = True
        if on and not off:
            guide = fist["l"] if b["guide_l"] > 0.97 else None
            top = eye + ((guide or hook) - eye).normalized() * -PLACES["ropeStart"]
            if guide:
                self.lay([top, guide], long, n1)
                self.lay([guide, hook], short, n2)
            else:
                self.lay([top, hook], long, n1)
            if locked:
                d = (eye - hook).normalized()                               # the rope laid twice round itself over the hook, then down
                e1 = d.cross(V((0, 1, 0))).normalized()
                e2 = d.cross(e1)
                self.lay([hook + d * 0.03] + [hook + d * (0.05 + 0.09 * i / 32) + (e1 * math.cos(i * math.pi / 8) + e2 * math.sin(i * math.pi / 8)) * 0.041 for i in range(33)] + [hook + e1 * 0.05, hook + V((0, 0.03, -0.25)), hook + V((0, 0.03, -0.9))], short, n2)
        if on and not off and not locked:
            r, side_ = fist["r"], G.to_3x3() @ V((-0.38, -0.07, -0.02))
            bez = lambda a, c, d, e, u: a * (1 - u) ** 3 + c * 3 * u * (1 - u) ** 2 + d * 3 * u * u * (1 - u) + e * u ** 3      # noqa: E731
            ax = (G.to_3x3() @ V(b["ax_r"])).normalized()
            self.lay([bez(hook, hook + side_ * 0.22 + V((0, 0, -.12)), r + ax * 0.15 + G.to_3x3() @ V((-.10, 0, 0)), r, i / 24) for i in range(25)], short, n2)
            low = r + V((0, 0.02, -0.50))
            self.lay([bez(r, r - ax * 0.14, low + V((0, 0, .22)), low, i / 24) for i in range(25)], short, n2)
            self.lay([low, low + V((0, 0, -1.5))], long, n1)
        elif not on or off:
            top = eye + V((0, 0, PLACES["ropeStart"]))
            self.lay([top, V((eye.x, eye.y, -1.2 if hooks else 0.0))], long, n1)
        a = ((guide or hook) - eye) if on and not off else V((0, 0, -1))
        self.o["top"].matrix_world = T3(eye) @ (-a).to_track_quat("Z", "Y").to_matrix().to_4x4()
        foot = h @ V((0, 0, -FOOT))
        d = bow - foot
        D = max(0.03, d.length)
        slack = 2 * D / math.pi * math.sqrt(max(0.0, SLING / D - 1)) if D < SLING else 0.0
        zz = -d.normalized()
        yy = -(fwd - zz * fwd.dot(zz)).normalized()
        g = Matrix((yy.cross(zz), yy, zz)).transposed().to_4x4() @ Matrix.Diagonal((1, 1, D / SLING, 1))
        g.translation = foot
        self.o["sling"].matrix_world = g
        self.o["sling"].data.shape_keys.key_blocks["loose"].value = min(1.0, slack / SPEC["sling"]["loose"])
        self.stretch = round((D / SLING - 1) * 100, 1)
        armed = t >= mk.get("gun_in_hand", 99) or bool(getattr(clip, "upper", None))
        self.rifle.matrix_world = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH if armed else WA.stowed(self.rig, "medium")
        self.tube.matrix_world = WA.stowed(self.rig, "heavy")
        bpy.context.view_layer.update()


def belt_place(rig):
    """The belt clip's place on his front, in the resting body: just off the cloth at the belt's height."""
    z, best = SPEC["clip"]["height"], None
    dg = bpy.context.evaluated_depsgraph_get()
    for o in M.mesh_objects():
        e = o.evaluated_get(dg)
        inv = e.matrix_world.inverted()
        for x in (-0.015, 0.0, 0.015):
            for dz in (-0.03, 0.0, 0.03, 0.05):
                hit = e.ray_cast(inv @ V((x, -0.7, z + dz)), inv.to_3x3() @ V((0, 1, 0)))
                if hit[0]:
                    y = (e.matrix_world @ hit[1]).y
                    if best is None or y < best[0]:
                        best = (y, o.name)
    C.log("belt", [round(best[0], 4), best[1]])
    return T3((0, best[0] - 0.003, z))


def pictures(rig, kit, clip, frames=None):
    fr = [int(v) for v in os.environ["FR"].split(",")] if os.environ.get("FR") else sorted({int(round(k.t * FPS)) for k in clip.keys}) if len(clip.keys) > 2 else [0, 20, 40]
    if "review_floor" not in bpy.data.objects:
        M.floor_plane()
    bpy.data.objects["review_floor"].hide_render = clip.name != "rappel_land"
    paths, size = {v: [] for v in os.environ.get("VIEWS", "left,three_quarter").split(",")}, int(os.environ.get("SIZE", "480"))
    way, W = clip.way, Matrix.Identity(4)
    if clip.way and not os.environ.get("INPLACE"):
        clip.way = None                                                     # as it looks from the ground beside the helicopter
        clip.world = True
    for f in [f for f in fr if f <= clip.N]:
        if clip.world:
            p, yaw = way(f / FPS)
            root = T3(p) @ rot(Z, yaw).to_matrix().to_4x4()
            put_world(rig, clip, f, root)
        elif frames:
            put(rig, frames[f])
        else:
            clip.pose(rig, f)
        bpy.context.view_layer.update()
        clip.way = way
        kit.set(clip, f, W if clip.world or not way else clip.root(f / FPS).inverted())
        clip.way = None if clip.world else way
        if os.environ.get("CLOSE"):                                         # CLOSE=socket_hand_r:1,0,-.3:.35  a bone, from where, how wide
            for i, one in enumerate(os.environ["CLOSE"].split(";")):
                bone, way_, span = one.split(":")
                closeup(rig.pose.bones[bone].matrix.translation, V([float(c) for c in way_.split(",")]), float(span), f"{PASS}_close_{clip.name}_{f:03d}_{i}")
            continue
        for v in paths:
            paths[v] += C.render_views(f"{PASS}_{clip.name}_{v}_f{f:03d}", views=(v,), res=(size, size), frame=tuple(float(v) for v in os.environ["FRAME"].split(",")) if os.environ.get("FRAME") else (-0.75, 2.25) if clip.world else (-0.12, 2.28), target_y=-0.55 if clip.world else -0.05)
        A.stop(rig) if rig.animation_data and rig.animation_data.action else None
    clip.way, clip.world = way, False
    if os.environ.get("CLOSE"):
        return
    for v, ps in paths.items():
        C.contact_sheet(ps, f"{PASS}_{clip.name}_{v}")
        for p in ps:
            p.unlink()


def closeup(at, way, span, name):
    sc = bpy.context.scene
    C.setup_review_lighting()
    cd = bpy.data.cameras.new("close")
    cd.type, cd.ortho_scale, cd.clip_start = "ORTHO", span, 0.001
    cam = bpy.data.objects.new("close", cd)
    sc.collection.objects.link(cam)
    d = way.normalized()
    cam.location, cam.rotation_euler, sc.camera = at + d * 0.45, d.to_track_quat("Z", "Y").to_euler(), cam
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.render.filepath = str(C.RENDERS / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def put(rig, mats):
    """A captured frame on the rig, for a picture."""
    old = bpy.data.actions.get("_show")
    if old:
        bpy.data.actions.remove(old)
    act, slot = A.bake(rig, "_show", [mats, mats], list(mats))
    A.play(rig, act, slot)
    bpy.context.scene.frame_set(0)


def put_world(rig, clip, f, root):
    """The clip's frame where it stands beside the helicopter."""
    names = A.deform_names(rig) + ["socket_hand_l", "socket_hand_r"]
    names = [n for n in dict.fromkeys(names)]
    clip.way = root_at
    with C.rig_only():
        clip.pose(rig, f)
    got = {n: root @ m for n, m in A.capture(rig, A.deform_names(rig)).items()}
    put(rig, got)
    clip.way = None


def off_the_rope(rig, clip, act, slot):
    """How far the middle of each fist is from what it holds while it holds it, mm (worst, frame)."""
    A.play(rig, act, slot)
    worst, mk = {}, dict(clip.markers)
    for f in range(clip.N + 1):
        t = f / FPS
        if isinstance(clip, Hang) and clip.upper:
            break
        b = clip.base if isinstance(clip, Hang) else sliding(t) if clip.loop else M.keyed(clip, t)[0] if 0 < f < clip.N else clip.keys[0 if f == 0 else -1].body
        if t > mk.get("hands_off", 99) - 0.09:
            break
        bpy.context.scene.frame_set(f)
        Wi = clip.root(t).inverted()
        for s, _ in SIDES:
            if b[f"on_{s}"] > 0.99 and b[f"grip_{s}"] > 1.0 and (b["guide_l"] > 0.99 or b["guide_l"] < 0.01 or s == "r"):
                at = held(rig, s, on_rope(b[f"grip_{s}"]))
                if s == "l" and b["guide_l"] > 0.99:                        # off the line from the hook to where the rope comes from
                    eye = eye_of(clip.way, Wi, (0.0, -clip.meta.get("ropeAhead", ROPE)))
                    hook = hook_at(rig, eye)[1].lerp(hook_at(rig, eye_of(None, Wi))[1], min(1.0, max(0.0, b["up"])))
                    way = (eye - hook).normalized().lerp(V((0, 0, 1)), min(1.0, max(0.0, b["up"]))).normalized()
                    d = ((at - hook) - way * (at - hook).dot(way)).length * 1000
                else:
                    d = (at - (hips(rig) if b[f"hips_{s}"] > 0.5 else Wi) @ V(b[f"pt_{s}"])).length * 1000
                if d > worst.get(s, (0,))[0]:
                    worst[s] = (round(d, 1), f)
    A.stop(rig)
    return worst


def main():
    src = next(n for n in ("08q_downed_fire", "08p_vest_grenade", "08o_pack_throw", "08n_parachute") if (C.SOURCE / f"{n}.blend").exists())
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
    global BELT
    BELT = belt_place(rig)
    clips, report = define_clips(rig), {"stage": "08r_rappel", "pass": PASS, "fps": FPS, "clips": {}}
    taken = {n: sampled(rig, names, n) for n in {getattr(c, "into", "draw_medium") if c.draw else c.upper for c in clips if (not only or c.name in only) and (c.draw or getattr(c, "upper", None))}}

    def full(clip):
        frames, miss = [], 0.0
        with C.rig_only():
            for f in range(clip.N + 1):
                if os.environ.get("ARMDBG"):
                    print(clip.name, f)
                miss = max([miss, *clip.pose(rig, f).values()])
                frames.append(A.capture(rig, names))
        if getattr(clip, "upper", None):
            up = taken[clip.upper]
            frames = [layered(rig, names, g, up[0]) for g in frames]
        if clip.draw:
            draw = taken[getattr(clip, "into", "draw_medium")]
            t0, a, b, c, d = clip.draw                                      # the trunk and arms first, hips and legs when the feet stand
            for f in range(clip.N + 1):
                w = HF.ease(a, b, f / FPS)
                if w > 0:
                    frames[f] = blended(rig, names, frames[f], draw[min(len(draw) - 1, max(0, f - int(round(t0 * FPS))))], w, HF.ease(c, d, f / FPS))
        return frames, miss

    made = {}
    for clip in clips:
        if only and clip.name not in only:
            continue
        if os.environ.get("PROBE") and not os.environ.get("ARMDBG") and not clip.draw and not getattr(clip, "upper", None):
            made[clip.name] = (clip, None)
            continue
        frames, miss = full(clip)
        made[clip.name] = (clip, frames)
        if os.environ.get("PROBE"):
            continue
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        R.reset_pose(rig)
        rep = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        rep.update(reach_miss_mm=round(miss, 1), markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta, off_the_rope_mm=off_the_rope(rig, clip, act, slot))
        report["clips"][clip.name] = rep
        C.log(clip.name, json.dumps({k: v for k, v in rep.items() if k not in ("markers", "additive", "loop", "meta")}))
    if os.environ.get("ARMDBG"):
        return
    clips[1].pose(rig, 0)
    C.log("hook in rappel_slide", [round(v, 4) for v in hook_at(rig, eye_of(None, None))[1]], "ROPE", ROPE, [b for b in names if "thigh" in b or "calf" in b or "root" in b])
    if not os.environ.get("PROBE"):
        path = C.RENDERS / "08r_rappel_report.json"
        if only and path.exists():
            prev = json.loads(path.read_text())
            prev["clips"].update(report["clips"])
            report = prev
        C.write_report("08r_rappel_report", report)
        if not only:
            C.save_stage("08r_rappel")
    if os.environ.get("NO_RENDER"):
        return
    kit = Kit(rig)
    for clip, frames in made.values():
        pictures(rig, kit, clip, frames)


if __name__ == "__main__":
    main()
