"""Stage 08 - idle, walk and run on the template skeleton, in place, at reference speeds.

    npm run char -- <character> --stage 08

Pass 08a. Numbers from docs/character-realism-reference.md sections 4 (locomotion) and 5 (load):
  walk  32 frames @ 30 fps, stride 1.50 m -> 1.406 m/s; stance 60 %, heel strike -> foot flat ->
        push-off from the ball; pelvis lowest at double support, 5 cm vertical, +-2 cm lateral toward
        the stance leg; pelvis rotation +-4 deg, list 5 deg, tilt +-2 deg; thorax counter-rotates; head
        steady; arms swing opposite the legs; 4 deg load lean.
  run   22 frames, stride 2.55 m -> 3.477 m/s; stance 34 % (0.25 s), midfoot strike, flight phase,
        8 cm vertical (lowest at midstance), elbows ~90 deg, ~10 deg lean (run + load).
  idle  120 frames: breathing, a slow weight shift, relaxed arms and fingers, 3 deg load lean.

Method: the feet are placed by the stage 06 leg IK (heel, flat and ball rockers pinned to a ground
that moves backward at exactly the reference speed, so nothing slides when the game moves the
character), the rest is posed FK through the same rig. Every frame is baked onto the deform bones
as the shipped action; the control rig stays for editing.

Output: source/08_anim.blend (actions idle, walk, run), renders/08a_*.png, renders/08_anim_report.json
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

PASS = "08l"
FPS = 30
SIDES = (("l", 1), ("r", -1))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

GAITS = {
    "walk": {"frames": 32, "stride": 1.50, "stance": 0.60, "ff": 0.08, "ho": 0.32, "pelvis_tilt": 3.0, "height": "reach", "pitch_hs": 18.0,
             "pitch_to": 42.0, "lift": 0.062, "lift_peak": 0.35, "foot_x": 0.105, "toe_out": 6.0,
             "bob": 0.025, "bob_phase": 0.30, "bob_high_at_mid": True, "knee_min": 6.0, "knee_lr": 15.0, "cap": -0.002, "sway": 0.032, "level": 1.1,
             "give": 1.9, "yaw": 6.0, "list": 5.0, "tilt": 2.0, "lean": 7.0, "arm": 18.0, "elbow": 22.0, "elbow_swing": 15.0,
             "mid": 0.28},
    "run": {"frames": 22, "stride": 2.55, "stance": 0.34, "ff": 0.04, "ho": 0.16, "pelvis_tilt": 8.0, "pitch_hs": 5.0,
            "pitch_to": 38.0, "lift": 0.20, "lift_peak": 0.28, "foot_x": 0.110, "toe_out": 4.0,
            "bob": 0.040, "bob_phase": 0.17, "bob_high_at_mid": False, "knee_min": 11.0, "sway": 0.012, "give": 2.7, "arm_mid": -5.0,
            "yaw": 6.0, "list": 4.0, "tilt": 2.0, "lean": 10.0, "arm": 36.0, "elbow": 90.0, "elbow_swing": 10.0,
            "mid": 0.15},
}


# ------------------------------------------------------------------ helpers
def smoothstep(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def hermite(y0, y1, m0, m1, s):
    s2, s3 = s * s, s * s * s
    return (2 * s3 - 3 * s2 + 1) * y0 + (s3 - 2 * s2 + s) * m0 + (-2 * s3 + 3 * s2) * y1 + (s3 - s2) * m1


class Foot:
    """Ground pivots of one boot in the rest pose, and the IK control's rest matrix."""

    def __init__(self, rig, s):
        B = rig.data.bones
        self.ctrl = f"ctrl_foot_ik_{s}"
        self.M0 = B[self.ctrl].matrix_local.copy()
        self.ankle = B[f"foot_{s}"].head_local.copy()
        sole = bpy.data.objects[f"boot_sole_{s}"]
        ys = [(sole.matrix_world @ v.co).y for v in sole.data.vertices]
        self.heel = Vector((self.ankle.x, max(ys) - 0.015, 0.0))
        self.ball = Vector((self.ankle.x, B[f"ball_{s}"].head_local.y, 0.0))
        self.toe = Vector((self.ankle.x, min(ys) + 0.01, 0.0))

    def matrix(self, pivot_rest, pivot_world, pitch, yaw):
        """Control matrix: the foot rotated (pitch: + = toe up; yaw: + = toe to +X) about a rest pivot
        that is placed at pivot_world."""
        r = (Quaternion(Z, math.radians(yaw)) @ Quaternion(X, math.radians(-pitch))).to_matrix().to_4x4()
        return Matrix.Translation(pivot_world) @ r @ Matrix.Translation(-pivot_rest) @ self.M0


def stance_state(g, foot, p, dx, yaw):
    """(pivot_rest, pivot_world, pitch, ball_ext) while the foot is on the ground at stance phase p."""
    vT = g["stride"]
    D = vT * (p - g["mid"])                       # ground offset (+Y = backward)
    off = Vector((dx, D, 0.0))
    if p < g["ff"]:                                # heel rocker
        pitch = g["pitch_hs"] * (1 - smoothstep(0.0, g["ff"], p))
        return foot.heel, foot.heel + off, pitch, 0.0
    if p < g["ho"]:                                # foot flat
        return foot.heel, foot.heel + off, 0.0, 0.0
    t = smoothstep(g["ho"], g["stance"], p)        # forefoot rocker
    pitch = -g["pitch_to"] * t
    # The ball stays where it was under the flat, toed-out foot.
    ball_w = foot.heel + off + Quaternion(Z, math.radians(yaw)) @ (foot.ball - foot.heel)
    return foot.ball, ball_w, pitch, -pitch


def foot_pose(g, foot, p, sx):
    """Control matrix and toe extension for one foot at its own phase p (0 = its foot strike)."""
    dx = -sx * (abs(foot.ankle.x) - g["foot_x"])
    yaw = sx * g["toe_out"]
    if p < g["stance"]:
        pr, pw, pitch, ball = stance_state(g, foot, p, dx, yaw)
        return foot.matrix(pr, pw, pitch, yaw), ball, True
    # Swing: Hermite from toe-off to the next foot strike, leaving and arriving at ground speed.
    a = foot.matrix(*stance_state(g, foot, g["stance"] - 1e-6, dx, yaw)[:3], yaw)
    b = foot.matrix(*stance_state(g, foot, 0.0, dx, yaw)[:3], yaw)
    s = (p - g["stance"]) / (1 - g["stance"])
    span = 1 - g["stance"]
    m = g["stride"] * span                         # dy/ds at both ends: the ground speed
    pa, pb = a.translation, b.translation
    pos = Vector((pa.x + (pb.x - pa.x) * smoothstep(0, 1, s),
                  hermite(pa.y, pb.y, m, m, s),
                  pa.z + (pb.z - pa.z) * smoothstep(0, 1, s)))
    k = math.log(0.5) / math.log(g["lift_peak"])
    pos.z += g["lift"] * math.sin(math.pi * (s ** k))
    # Ankle back to neutral early in swing (toe clearance); toe up only just before the strike.
    pitch = -g["pitch_to"] * (1 - smoothstep(0.0, 0.35, s)) + g["pitch_hs"] * smoothstep(0.75, 1.0, s)
    r = (Quaternion(Z, math.radians(yaw)) @ Quaternion(X, math.radians(-pitch))).to_matrix().to_4x4()
    M = r @ foot.M0.normalized().to_3x3().to_4x4()
    M.translation = pos
    return M, max(0.0, g["pitch_to"] * (1 - smoothstep(0.0, 0.3, s))), False


def ankle_of(foot, M):
    return M @ foot.M0.inverted() @ foot.ankle


def shank_pitch(rig, s):
    """World pitch (+ = toe up) a neutral foot would have for the current shank: 0 with the shank
    vertical, toe down when the ankle trails the knee."""
    d = rig.pose.bones[f"calf_{s}"].matrix.col[1].xyz
    d0 = rig.data.bones[f"calf_{s}"].matrix_local.col[1].xyz
    return math.degrees(math.atan2(d0.y, -d0.z) - math.atan2(d.y, -d.z))


DORSI_MAX = 13.0                                   # 2 deg under the 15 deg rig limit
PLANTAR_MAX = 33.0                                 # 2 deg under the 35 deg rig limit


def foot_pitch(foot, M):
    f = (M.to_3x3() @ foot.M0.to_3x3().inverted()) @ Vector((0, -1, 0))
    return math.degrees(math.atan2(f.z, f.xy.length))


def stance_ankle(rig, foot, M, sx, g):
    """Stance: if the shank leans further over the foot than the ankle allows, lift the heel about
    the ball (the forefoot stays planted) instead of letting the limit pull the foot off its pivot."""
    s = "l" if sx > 0 else "r"
    pitch = foot_pitch(foot, M)
    need = shank_pitch(rig, s) + DORSI_MAX       # dorsiflexion = foot pitch - neutral pitch
    if pitch <= need + 0.05:
        return M
    ball_w = M @ foot.M0.inverted() @ foot.ball
    return foot.matrix(foot.ball, ball_w, need, sx * g["toe_out"])


POLE_REST = {}


def place_poles(rig, feet):
    """Knee poles follow the leg: same offset from the hip-ankle midpoint, turned with the foot, as
    in the rest pose (so the stage 06 pole angles stay exact)."""
    P, B = rig.pose.bones, rig.data.bones
    for s, sx in SIDES:
        hip = P[f"thigh_{s}"].head
        M = P[f"ctrl_foot_ik_{s}"].matrix
        ank = ankle_of(feet[s], M)
        f = (M.to_3x3() @ feet[s].M0.to_3x3().inverted()) @ Vector((0, -1, 0))
        yaw = math.atan2(-f.x, -f.y)
        if s not in POLE_REST:
            mid0 = (B[f"thigh_{s}"].head_local + feet[s].ankle) / 2
            POLE_REST[s] = B[f"ctrl_knee_pole_{s}"].head_local - mid0
        off = Quaternion(Z, -yaw) @ POLE_REST[s]
        pm = P[f"ctrl_knee_pole_{s}"].matrix.copy()
        pm.translation = (hip + ank) / 2 + off
        P[f"ctrl_knee_pole_{s}"].matrix = pm
    bpy.context.view_layer.update()


def swing_ankle(rig, g, foot, M, p, sx):
    """Swing foot pitch set against the shank: ankle plantarflexed 12 deg at toe-off, neutral by
    mid-swing, then blended to the world heel-strike pitch. The IK target (the ankle) is unchanged."""
    s = "l" if sx > 0 else "r"
    q = (p - g["stance"]) / (1 - g["stance"])
    rel = shank_pitch(rig, s) - 12.0 * (1 - smoothstep(0.0, 0.5, q))
    start = -g["pitch_to"]
    pitch = start + (rel - start) * smoothstep(0.0, 0.25, q)
    pitch += (g["pitch_hs"] - pitch) * smoothstep(0.75, 1.0, q)
    sp = shank_pitch(rig, s)
    pitch = max(sp - PLANTAR_MAX, min(sp + DORSI_MAX, pitch))
    a = ankle_of(foot, M)
    return foot.matrix(foot.ankle, a, pitch, sx * g["toe_out"])


# ------------------------------------------------------------------ pelvis height from leg reach
def leg_lengths(rig, s):
    B = rig.data.bones
    return B[f"thigh_{s}"].length, B[f"calf_{s}"].length


def max_reach(t, c, knee_deg):
    return math.sqrt(t * t + c * c + 2 * t * c * math.cos(math.radians(knee_deg)))


def pelvis_base(rig, g, feet, bob):
    """Highest pelvis offset at which every planted leg keeps at least knee_min of flexion."""
    N = g["frames"]
    hips = {s: rig.data.bones[f"thigh_{s}"].head_local.copy() for s, _ in SIDES}
    lo, hi = -0.30, 0.05
    for _ in range(40):
        mid = (lo + hi) / 2
        ok = True
        for f in range(N):
            ph = f / N
            dz = mid + bob(ph)
            for s, sx in SIDES:
                p = (ph + (0.0 if s == "l" else 0.5)) % 1.0
                M, _, contact = foot_pose(g, feet[s], p, sx)
                t, c = leg_lengths(rig, s)
                h = hips[s] + Vector((0, 0, dz))
                if (h - ankle_of(feet[s], M)).length > max_reach(t, c, g["knee_min"]):
                    ok = False
                    break
            if not ok:
                break
        lo, hi = (mid, hi) if ok else (lo, mid)
    return lo


@C.rig_only()
def pelvis_reach_curve(rig, g, feet, n_sub=4):
    """Walk: pelvis offset per frame = as high as the planted legs allow (knee_min), capped at the
    standing height, smoothed but never above the reach limit. Highest at midstance, lowest in double
    support, as in real walking (an inverted pendulum over a near-straight stance leg)."""
    N = g["frames"]
    n = N * n_sub
    hips = {s: rig.data.bones[f"thigh_{s}"].head_local.copy() for s, _ in SIDES}
    L = []
    for i in range(n):
        ph = i / n
        lim = g["cap"]                                        # cap: just under standing height
        for s, sx in SIDES:
            p = (ph + (0.0 if s == "l" else 0.5)) % 1.0
            M, _, contact = foot_pose(g, feet[s], p, sx)
            t, c = leg_lengths(rig, s)
            a = ankle_of(feet[s], M)
            d = Vector((hips[s].x + sx * g["sway"] * 0.5 - a.x, hips[s].y - a.y, 0)).length
            # Loading response: the stance knee gives ~15-20 deg just after heel strike (shock
            # absorption, realism reference section 4), then straightens toward midstance.
            km = g["knee_min"] + (g.get("knee_lr", 0.0) * math.exp(-((p - 0.13) / 0.07) ** 2) if contact else 0.0)
            r = max_reach(t, c, km)
            lim = min(lim, a.z + math.sqrt(max(r * r - d * d, 0.0)) - hips[s].z)
        L.append(lim)
    z = list(L)
    for _ in range(60):
        z = [(z[i - 1] + 2 * z[i] + z[(i + 1) % n]) / 4 for i in range(n)]
        z = [min(a, b) for a, b in zip(z, L)]
    return [z[f * n_sub] for f in range(N)]


# ------------------------------------------------------------------ posing
PALM = {}


def relax_hands(rig, curl=1.0, close=0.6, thumb=0.15):
    """Relaxed hand: fingers drawn together (the MakeHuman rest hand is spread), then curled,
    more toward the little finger; thumb drawn in toward the index."""
    for s, sx in SIDES:
        m = R.bdir(rig, f"middle_01_{s}")
        for f in ("index", "ring", "pinky", "thumb"):
            n = f"{f}_01_{s}" if f != "thumb" else f"thumb_02_{s}"
            d = R.bdir(rig, n)
            ref = m if f != "thumb" else R.bdir(rig, f"index_01_{s}")
            ax = d.cross(ref)
            if ax.length > 1e-4:
                k = close if f != "thumb" else thumb
                R.rotate(rig, n, ax.normalized(), k * math.degrees(d.angle(ref)))
        bpy.context.view_layer.update()
    for s, sx in SIDES:
        palm = PALM[s]
        for f in ("index", "middle", "ring", "pinky"):
            for i, a in ((1, 14), (2, 22), (3, 14)):
                n = f"{f}_0{i}_{s}"
                d = R.bdir(rig, n)
                R.rotate(rig, n, R.orth(d.cross(palm), d), a * curl * (1 + 0.15 * ("ring", "pinky").count(f)))
        for n, a in ((f"thumb_02_{s}", 10), (f"thumb_03_{s}", 8)):
            d = R.bdir(rig, n)
            R.rotate(rig, n, R.orth(d.cross(palm), d), a * curl)


def arms_down(rig, adduct=30.0):
    for s, sx in SIDES:
        R.rotate(rig, f"upperarm_{s}", -sx * Y, -adduct)


REST_ELBOW = {}   # elbow bend already in the rest pose (MakeHuman A-pose, about 46 deg); set in main


def arm_swing(rig, s, flex, elbow, across=0.0):
    """flex: upper arm forward swing; elbow: true elbow angle in degrees (0 = straight)."""
    du = R.bdir(rig, f"upperarm_{s}")
    R.rotate(rig, f"upperarm_{s}", R.orth(du.cross(-Y), du), flex)
    if across:
        sx = 1 if s == "l" else -1
        R.rotate(rig, f"upperarm_{s}", -sx * Y, -across)
    dl = R.bdir(rig, f"lowerarm_{s}")
    R.rotate(rig, f"lowerarm_{s}", du.cross(dl).normalized(), elbow - REST_ELBOW[s])


def footfall(rig, g, ph, strikes=(0.0, 0.5)):
    """The load coming down on each step: the trunk folds a little, the shoulders and the arms drop
    and the head nods, then the legs push it up again."""
    k = g.get("give", 0.0) * H.impact(ph, strikes, g["frames"] / FPS, g["stance"] if g.get("reverse") else None)
    if k <= 0.0:
        return 0.0
    R.rotate(rig, "spine_02", X, 0.8 * k)
    R.rotate(rig, "spine_03", X, 1.0 * k)
    R.rotate(rig, "neck_01", X, -0.5 * k)
    R.rotate(rig, "head", X, 0.9 * k)
    for s, sx in SIDES:
        R.rotate(rig, f"clavicle_{s}", -sx * Y, -1.4 * k)
    return k


def pose_gait(rig, g, feet, base, bob, ph):
    R.reset_pose(rig)
    P = rig.pose.bones
    state = {}
    for s, sx in SIDES:
        p = (ph + (0.0 if s == "l" else 0.5)) % 1.0
        M, ball, contact = foot_pose(g, feet[s], p, sx)
        P[f"ctrl_foot_ik_{s}"].matrix = M
        state[s] = (p, sx, contact, ball)
    bpy.context.view_layer.update()
    # Pelvis: height, lateral sway toward the stance leg, rotation, list and tilt.
    sw = math.sin(2 * math.pi * (ph - (g["mid"] - 0.25)))
    yaw = -g["yaw"] * math.cos(2 * math.pi * ph)            # left side forward at left foot strike
    lst = -g["list"] * sw                                     # swing side drops
    tilt = g["tilt"] * math.cos(4 * math.pi * ph) + g["pelvis_tilt"]          # + = anterior
    rot = Quaternion(Z, math.radians(yaw)) @ Quaternion(Y, math.radians(lst)) @ Quaternion(X, math.radians(tilt))
    R.move_to(rig, "pelvis", pos=P["pelvis"].matrix.translation + Vector((g["sway"] * sw, 0, base + bob(ph))),
              rot=rot)
    # Trunk: lean for the load (and the run), counter-rotation, list cancelled so the chest stays level.
    R.rotate(rig, "spine_01", X, g["lean"] * 0.6 - g["pelvis_tilt"])          # trunk lean net of the pelvis tilt
    R.rotate(rig, "spine_02", X, g["lean"] * 0.25)
    R.rotate(rig, "spine_01", Y, -lst * g.get("level", 0.8))       # above 1 the chest follows over the stance foot
    for n, k in (("spine_01", 0.6), ("spine_02", 0.25), ("spine_03", 0.15)):
        R.rotate(rig, n, Z, -yaw * 1.6 * k)
    R.rotate(rig, "neck_01", Z, yaw * 0.3)
    R.rotate(rig, "neck_01", X, -g["lean"] * 0.35)          # gaze level
    R.rotate(rig, "head", X, -g["lean"] * 0.25 - (tilt - g["pelvis_tilt"]) * 0.5
             + 1.2 * math.cos(4 * math.pi * (ph - 0.1)))        # slight settle after each step
    give = footfall(rig, g, ph)
    # Arms: down to the sides, swinging opposite the legs.
    arms_down(rig, 26.0 if g is GAITS["walk"] else 17.0)          # run: elbows out, fists clear the vest
    c = math.cos(2 * math.pi * ph)
    c_el = math.cos(2 * math.pi * (ph - 0.07))              # the forearm trails the upper arm
    c_wr = math.cos(2 * math.pi * (ph - 0.14))              # and the hand trails the forearm
    for s, sign in (("r", 1), ("l", -1)):
        sx = 1 if s == "l" else -1
        # Shoulder girdle rides with the swing: protracts forward, retracts back.
        R.rotate(rig, f"clavicle_{s}", Z, -sx * 3.0 * sign * c)
        flex = g["arm"] * sign * c + g.get("arm_mid", 2.0)
        elbow = g["elbow"] + g["elbow_swing"] * max(0.0, sign * c_el) + 3.0 * sign * c_el - 2.2 * give
        arm_swing(rig, s, flex, elbow)
        du, dl = R.bdir(rig, f"upperarm_{s}"), R.bdir(rig, f"lowerarm_{s}")
        ax = du.cross(dl)
        if ax.length > 1e-4:
            R.rotate(rig, f"hand_{s}", ax.normalized(), 4.0 * sign * c_wr)
        if g is GAITS["run"]:                                # forward fist turns out, clear of the mag pouches
            R.rotate(rig, f"upperarm_{s}", R.bdir(rig, f"upperarm_{s}"), -sx * 15.0 * max(0.0, sign * c))
        else:                                                # walk: forward hand passes beside the pouch,
            R.rotate(rig, f"upperarm_{s}", -sx * Y, 5.0 * max(0.0, sign * c))   # not over it
            R.rotate(rig, f"hand_{s}", R.bdir(rig, f"lowerarm_{s}"), -sx * 18.0)  # palm toward the thigh
    relax_hands(rig, 1.7, thumb=0.35) if g is GAITS["walk"] else relax_hands(rig, 2.0, thumb=0.7)
    bpy.context.view_layer.update()
    place_poles(rig, feet)
    for s, (p, sx, contact, ball) in state.items():
        foot = feet[s]
        for _ in range(4):
            M = P[f"ctrl_foot_ik_{s}"].matrix.copy()
            M = swing_ankle(rig, g, foot, M, p, sx) if not contact else stance_ankle(rig, foot, M, sx, g)
            P[f"ctrl_foot_ik_{s}"].matrix = M
            bpy.context.view_layer.update()
            if not contact:
                break
        ball = max(ball, -foot_pitch(foot, M)) if contact else ball
        if ball > 0:
            R.rotate(rig, f"ball_{s}", -X, min(ball, 55.0))
    bpy.context.view_layer.update()


# idle's planted feet: ankle x (m from the middle), heel offset (+ back), toe-out (deg)
IDLE_FEET = {"r": (0.125, 0.0, 7.0), "l": (0.150, -0.09, 12.0)}


def pose_idle(rig, f, N):
    """Relaxed, loaded stance: weight on the right leg, the left leg loose and a little forward,
    hip dropped on the free side, slight slouch, shoulders down, head turned a little. Breathing,
    a slow weight shift, a look to each side that settles, and arm drift keep it alive; the loop is
    seamless. Every movement is zero at frame 0: 08c's STAND is that pose, and the one-shots start and
    end in it."""
    R.reset_pose(rig)
    P = rig.pose.bones
    ph = f / N
    w = 2 * math.pi * ph
    breath = math.sin(w * 3)                                 # 3 breaths per 6.7 s loop = 27 / min, settling after exertion
    for s, sx in SIDES:
        foot = FEET[s]
        ax, dy, yaw = IDLE_FEET[s]                           # right: weighted, under the body; left: out, forward, toe out
        M = foot.matrix(foot.heel, foot.heel + Vector((-sx * (abs(foot.ankle.x) - ax), dy, 0.0)), 0.0, sx * yaw)
        P[f"ctrl_foot_ik_{s}"].matrix = M
    bpy.context.view_layer.update()
    drift = 0.013 * math.sin(w)                              # slow weight shift around the pose
    glance = math.tanh(2.5 * math.sin(w)) / math.tanh(2.5)   # looks to one side, holds, then to the other
    R.move_to(rig, "pelvis", pos=P["pelvis"].matrix.translation + Vector((-0.060 + drift, 0.012, -0.012)),
              rot=Quaternion(Z, math.radians(-5.0 + 1.5 * math.sin(w))) @ Quaternion(Y, math.radians(-7.0 + 2.0 * math.sin(w))))
    R.rotate(rig, "spine_01", Y, 4.5 - 1.3 * math.sin(w))   # trunk bends back over the hip
    R.rotate(rig, "spine_01", Z, 3.0 + 2.5 * math.sin(w))    # chest turns back toward the front
    R.rotate(rig, "spine_01", X, 2.5)
    R.rotate(rig, "spine_02", X, 2.5)                        # easy slouch under the carrier
    R.rotate(rig, "spine_03", X, 1.0 - 1.8 * breath)        # chest rises on the in-breath
    R.rotate(rig, "spine_03", Y, 2.5)                        # shoulder line counter-tilts the hip drop
    for s, sx in SIDES:
        R.rotate(rig, f"clavicle_{s}", -sx * Y, -3.0 + 2.0 * breath)   # shoulders dropped
    R.rotate(rig, "neck_01", X, 2.0)
    R.rotate(rig, "neck_01", Y, -2.0)
    R.rotate(rig, "head", Z, 8.0 + 13.0 * glance)            # looking a little off to the side
    R.rotate(rig, "head", Y, -4.0 + 1.5 * math.sin(w * 2))
    R.rotate(rig, "head", X, -5.0 - 0.5 * breath + 1.5 * math.sin(w * 2))
    arms_hang(rig, breath, w)
    relax_hands(rig, 1.1 + 0.12 * math.sin(w * 2))
    bpy.context.view_layer.update()


def arms_hang(rig, breath, w):
    """Relaxed hang: arms fall beside the thighs clear of the belt pouches, elbows soft, the
    free (left) side a little more bent and forward. Small drift with the breath and weight shift."""
    for s, sx in SIDES:
        loose = s == "l"
        R.rotate(rig, f"upperarm_{s}", -sx * Y, -(31.0 if loose else 28.0))   # right clears the holster
        flex = (7.0 if loose else 3.0) + (1.6 * math.sin(w) if loose else 1.0 * math.sin(2 * w))
        elbow = (16.0 if loose else 11.0) + 1.0 * breath
        arm_swing(rig, s, flex, elbow)
        dl = R.bdir(rig, f"lowerarm_{s}")
        R.rotate(rig, f"hand_{s}", dl, -sx * 20.0)              # pronate: palm to the thigh, thumb forward
    bpy.context.view_layer.update()


@C.rig_only()
def reach_correction(rig, g, feet, names, curve, tol=0.0005):
    """Pose every frame and lower the pelvis where a leg cannot reach its foot target (heel lift,
    pelvis list and sway are only known once posed); the dip is smoothed over its neighbours."""
    N = len(curve)
    P = rig.pose.bones
    fixes = 0
    for _ in range(6):
        deficit = [0.0] * N
        for f in range(N):
            pose_gait(rig, g, feet, 0.0, lambda ph: curve[int(round(ph * N)) % N], f / N)
            for s, sx in SIDES:
                M = P[f"ctrl_foot_ik_{s}"].matrix
                deficit[f] = max(deficit[f], (P[f"foot_{s}"].head - ankle_of(feet[s], M)).length)
        if max(deficit) < tol:
            break
        fixes += 1
        target = [c - (1.3 * d + 0.002 if d >= tol else 0.0) for c, d in zip(curve, deficit)]
        z = list(target)
        for _ in range(8):
            z = [(z[i - 1] + 2 * z[i] + z[(i + 1) % N]) / 4 for i in range(N)]
            z = [min(a, b) for a, b in zip(z, target)]
        curve = z
    return curve, fixes


# ------------------------------------------------------------------ bake and check
def deform_names(rig):
    return [b.name for b in rig.data.bones if b.use_deform]


def capture(rig, names):
    return {n: rig.pose.bones[n].matrix.copy() for n in names}


def bake(rig, name, frames, names):
    """Write the captured armature-space matrices as an action on the deform bones (constraints
    muted when it plays)."""
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    B = rig.data.bones
    prev = {}
    keyed = {}
    for f, mats in enumerate(frames):
        for n in names:
            b = B[n]
            if b.parent:
                basis = (b.parent.matrix_local.inverted() @ b.matrix_local).inverted() @ \
                    mats[b.parent.name].inverted() @ mats[n] if b.parent.name in mats else \
                    b.matrix_local.inverted() @ mats[n]
            else:
                basis = b.matrix_local.inverted() @ mats[n]
            loc, q, _ = basis.decompose()
            if n in prev and prev[n].dot(q) < 0:
                q = -q
            prev[n] = q
            keyed.setdefault(n, []).append((f, loc, q))
    slot = None
    try:
        slot = act.slots.new(id_type="OBJECT", name=rig.name)
    except Exception:
        pass
    layer = act.layers.new("baked") if hasattr(act, "layers") else None
    strip = layer.strips.new(type="KEYFRAME") if layer else None
    bag = strip.channelbag(slot, ensure=True) if strip else None
    fcs = bag.fcurves if bag else act.fcurves
    for n, ks in keyed.items():
        moving = any(k[1].length > 1e-5 for k in ks)
        for i in range(4):
            fc = fcs.new(f'pose.bones["{n}"].rotation_quaternion', index=i)
            fc.keyframe_points.add(len(ks))
            for kp, (f, _, q) in zip(fc.keyframe_points, ks):
                kp.co = (f, q[i])
                kp.interpolation = "LINEAR"
        if moving:
            for i in range(3):
                fc = fcs.new(f'pose.bones["{n}"].location', index=i)
                fc.keyframe_points.add(len(ks))
                for kp, (f, loc, _) in zip(fc.keyframe_points, ks):
                    kp.co = (f, loc[i])
                    kp.interpolation = "LINEAR"
    act.frame_range = (0, len(frames) - 1)
    return act, slot


def play(rig, act, slot):
    for pb in rig.pose.bones:
        for c in pb.constraints:
            c.mute = True
    rig.animation_data_create()
    rig.animation_data.action = act
    if slot is not None:
        rig.animation_data.action_slot = slot


def stop(rig):
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        for c in pb.constraints:
            c.mute = False
    R.reset_pose(rig)


def check_clip(rig, name, act, slot, N, g, report, limits, orders):
    """Foot slide, floor contact, joint limits, bake fidelity, knee peak and bob, on the baked action."""
    play(rig, act, slot)
    sc = bpy.context.scene
    P, B = rig.pose.bones, rig.data.bones
    pts = {}
    out = {"frames": N}
    viol, worst = {}, {}
    knee_peak, pel_z, knees = 0.0, [], {}
    for f in range(N + 1):
        sc.frame_set(f)
        for s, _ in SIDES:
            M = P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted()
            pts.setdefault(s, []).append({k: M @ getattr(FEET[s], k) for k in ("heel", "ball", "toe")})
            dt, dc = P[f"thigh_{s}"].matrix.col[1].xyz, P[f"calf_{s}"].matrix.col[1].xyz
            knee_peak = max(knee_peak, math.degrees(dt.angle(dc)))
            knees.setdefault(s, []).append(math.degrees(dt.angle(dc)))
        pel_z.append(P["pelvis"].matrix.translation.z)
        for n, lim in limits.items():
            a = R.local_angles(rig, n, orders[n], lim)
            for k in range(3):
                lo, hi = lim[k]
                over = max(lo - a[k], a[k] - hi, 0.0)
                if over > 1.5:
                    viol[n] = viol.get(n, 0) + 1
                    if over > worst.get(n, [0])[0]:
                        worst[n] = [round(over, 1), "xyz"[k], a[k], lim[k], f]
    out["limit_violations_frames"] = viol
    out["limit_worst_over_deg"] = worst
    out["knee_peak_flex_deg"] = round(knee_peak, 1)
    out["pelvis_vertical_cm"] = round((max(pel_z) - min(pel_z)) * 100, 1)
    if g:
        v = g["stride"] / (N / FPS)
        out["reference_speed"] = round(v, 4)
        slide, low = 0.0, 0.0
        for s, sx in SIDES:
            for f in range(N):
                ph = f / N
                p0 = (ph + (0.0 if s == "l" else 0.5)) % 1.0
                p1 = p0 + 1.0 / N
                if p1 >= g["stance"] - 1e-6:
                    continue
                key = min(("heel", "ball"), key=lambda k: max(pts[s][f][k].z, pts[s][f + 1][k].z))
                d = pts[s][f + 1][key] - pts[s][f][key]
                e = (d - Vector((0, v / FPS, 0))).length
                if e > slide:
                    slide, out["stance_slide_worst"] = e, [s, f, key, round(p0, 3)]
                low = min(low, pts[s][f][key].z)
        out["stance_slide_mm_per_frame"] = round(slide * 1000, 2)
        # Stance knee: loading-response peak (first 25 % of stance) and midstance value.
        lr, mid = [], []
        for s, _ in SIDES:
            for f in range(N):
                p0 = ((f / N) + (0.0 if s == "l" else 0.5)) % 1.0
                if p0 < 0.25 * g["stance"]:
                    lr.append(knees[s][f])
                elif abs(p0 - 0.5 * g["stance"]) < 0.5 / N:
                    mid.append(knees[s][f])
        out["stance_knee_loading_peak_deg"] = round(max(lr), 1) if lr else None
        out["stance_knee_midstance_deg"] = round(sum(mid) / len(mid), 1) if mid else None
        out["lowest_contact_point_mm"] = round(low * 1000, 1)
        # Flight: frames with both feet off the floor (run).
        air = sum(1 for f in range(N) if all(min(q.z for q in pts[s][f].values()) > 0.01 for s, _ in SIDES))
        out["frames_both_feet_off_floor"] = air
        out["markers"] = [{"name": "foot_l_down", "time": 0.0},
                          {"name": "foot_r_down", "time": round(N / 2 / FPS, 4)}]
    out["loop_seam"] = "frame N = frame 0" if name != "idle" else "frame N = frame 0"
    stop(rig)
    report["clips"][name] = out


TORSO_GEAR = ["plate_front_low", "plate_back_low", "cummerbund_low", "admin_pouch_low", "mag_placard_low",
              "radio_handset_low", "dangler_low", "belt_low",
              "pouch_front_l_low", "pouch_front_r_low", "pouch_rear_l_low", "pouch_rear_r_low", "pouch_ifak_low",
              "holster_shell_low", "holster_hood_low"] + [f"{n}_{i}_low" for n in ("mag_pouch", "magazine")
                                                         for i in range(3)]


def hand_clearance(rig, act, slot, N, step):
    """Glove vertices inside torso and belt gear, worst frame (the hands must swing clear)."""
    S = importlib.import_module("07_skin")
    play(rig, act, slot)
    worst = [0, None, None]
    for f in range(0, N, step):
        bpy.context.scene.frame_set(f)
        for b in TORSO_GEAR:
            n = S.inside_count("gloves_low", b) + sum(S.inside_count(f"knuckle_guard_{s}_low", b) for s in "lr")
            if n > worst[0]:
                worst = [n, f, b]
    stop(rig)
    return worst


# ------------------------------------------------------------------ renders
def filmstrip(rig, act, slot, name, frames, view, res=(420, 1080)):
    play(rig, act, slot)
    paths = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        p = C.render_views(f"{PASS}_{name}_{view}_f{f:03d}", views=(view,), res=res)
        paths += p
    C.contact_sheet(paths, f"{PASS}_{name}_{view}")
    for p in paths:
        p.unlink()
    stop(rig)


# ------------------------------------------------------------------ main
FEET = {}


def main():
    C.load_stage("07_skin")
    rig = bpy.data.objects["rig"]
    gear = json.loads((C.RENDERS / "03_gear_report.json").read_text())
    rig_report = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rig_report["limits_local_xyz_deg"], rig_report["limit_euler_order"]
    for s, _ in SIDES:
        PALM[s] = -Vector(gear[f"hand_back_{s}"]).normalized()
        FEET[s] = Foot(rig, s)
        bu, bl = rig.data.bones[f"upperarm_{s}"], rig.data.bones[f"lowerarm_{s}"]
        REST_ELBOW[s] = math.degrees((bu.tail_local - bu.head_local).angle(bl.tail_local - bl.head_local))
    names = deform_names(rig)
    report = {"stage": "08_anim", "pass": PASS, "fps": FPS, "clips": {}}
    acts = {}

    for name, g in GAITS.items():
        N = g["frames"]
        sign = 1 if g["bob_high_at_mid"] else -1

        def bob(ph, g=g, sign=sign):
            return sign * g["bob"] * math.cos(4 * math.pi * (ph - g["bob_phase"]))
        if g.get("height") == "reach":
            curve = pelvis_reach_curve(rig, g, FEET)
            base = 0.0
        else:
            base = pelvis_base(rig, g, FEET, bob)
            curve = [base + bob(f / N) for f in range(N)]
        curve, fixes = reach_correction(rig, g, FEET, names, curve)
        report.setdefault("pelvis_reach_corrections", {})[name] = fixes

        def bob(ph, curve=curve, N=N):
            return curve[int(round(ph * N)) % N]
        frames = []
        for f in range(N + 1):
            pose_gait(rig, g, FEET, 0.0, bob, (f % N) / N)
            frames.append(capture(rig, names))
        acts[name] = bake(rig, name, frames, names)
        report.setdefault("pelvis_base_m", {})[name] = round(base, 4)
        C.log(name, "baked", N, "frames, pelvis base", round(base, 3))

    N = 200   # 6.7 s (user 2026-12-21: the idle read better at about 0.6x speed)
    frames = []
    for f in range(N + 1):
        pose_idle(rig, f % N, N)
        frames.append(capture(rig, names))
    acts["idle"] = bake(rig, "idle", frames, names)
    R.reset_pose(rig)

    for name, (act, slot) in acts.items():
        g = GAITS.get(name)
        n_frames = g["frames"] if g else N          # the idle is N frames (200)
        check_clip(rig, name, act, slot, n_frames, g, report, limits, orders)
        report["clips"][name]["hand_gear_vertices_inside_worst"] = hand_clearance(
            rig, act, slot, n_frames, 1 if g else 10)
        C.log(name, json.dumps(report["clips"][name]))
        for n, ph in (("foot_l_down", 0.0), ("foot_r_down", 0.5)) if g else ():
            m = act.pose_markers.new(n)
            m.frame = int(round(ph * g["frames"]))
    C.write_report("08_anim_report", report)
    C.save_stage("08_anim")
    if os.environ.get("NO_RENDER"):
        return

    filmstrip(rig, *acts["walk"], "walk", [0, 4, 8, 12, 16, 20, 24, 28], "left", res=(760, 1080))
    filmstrip(rig, *acts["walk"], "walk", [0, 8, 16, 24], "front", res=(600, 1080))
    filmstrip(rig, *acts["run"], "run", [0, 3, 6, 8, 11, 14, 17, 19], "left", res=(860, 1080))
    filmstrip(rig, *acts["run"], "run", [0, 5, 11, 16], "front", res=(600, 1080))
    filmstrip(rig, *acts["idle"], "idle", [0, 50, 100, 150], "front", res=(600, 1080))


if __name__ == "__main__":
    main()
