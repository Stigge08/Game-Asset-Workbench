"""Stage 08e: clip batch 1 - sprint, backward and sideways locomotion, pistol ready (animations 1.1.0).

    npm run char -- <character> --stage 08e
    NO_RENDER=1 ...   skip the review renders;  ONLY=sprint,walk_back ...   build only these
    DIAG08E=<clip> ...  print each foot's heel and ball per frame in the ground frame
    (iteration: merges into the report and does not save the stage; run all clips before 09)

Loads 08d_motion, so the 37 clips of stages 08 to 08d stay exactly as they are, and adds:

- sprint (5.2 m/s): loaded sprint, forefoot strike, flight, 18 deg lean.
- walk_back, run_back: backward walk and run, built as forward gaits with backward-gait numbers
  and played in reverse (toe lands first, the heel leaves last).
- walk_strafe_l/r, run_strafe_l/r: sideways steps with the hips square to the front and the feet
  never crossing (lead foot out, trailing foot in); the run is a shuffle with a flight phase.
- ready_light: pistol low ready loop (two hands, muzzle about 40 deg down), paired with the pistol.

Numbers: docs/character-realism-reference.md section 4, "Sprint, backward and sideways".

The locomotion clips play under the weapon upper bodies (aim_*, ready_*), which the game layers
from spine_01 up, so the pelvis faces forward: its yaw only oscillates around zero. The layered
previews pose the rig as the contract tells the game to (spine_01 keeps the held clip's world
rotation, so the legs' pelvis motion does not swing the weapon) and record the muzzle. Every clip
is in place; referenceSpeed and moveDirection (forward, backward, left, right) tell the game how
to move the entity. Each cycle starts on foot_l_down, as walk and run do, so they blend in phase.

Method as stage 08: the feet are placed by the leg IK against a ground that moves at exactly the
reference speed (opposite moveDirection), the pelvis height comes from the legs' reach, the rest
is posed FK and baked onto the deform bones.

Output: source/08e_locomotion.blend, renders/08e-*.png, renders/08e_locomotion_report.json
"""
import importlib
import json
import math
import os
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import common as C  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")

PASS = "08e-5"
FPS = 30
SIDES = A.SIDES
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
smoothstep, hermite = A.smoothstep, A.hermite
TRAVEL = {"forward": Vector((0, -1, 0)), "backward": Vector((0, 1, 0)),      # Blender: the character faces -Y
          "left": Vector((1, 0, 0)), "right": Vector((-1, 0, 0))}

# Forward-built gaits. *_back clips are these gaits played in reverse.
WALK, RUN = A.GAITS["walk"], A.GAITS["run"]
SPRINT = dict(RUN, give=3.2, frames=19, stride=3.293, stance=0.28, ff=0.001, ho=0.10, pelvis_tilt=10.0, pitch_hs=0.0,
              pitch_to=48.0, lift=0.30, lift_peak=0.30, foot_x=0.105, toe_out=3.0, bob=0.045, bob_phase=0.13,
              knee_min=11.0, sway=0.010, yaw=9.0, list=4.0, lean=18.0, arm_mid=-8.0, arm=54.0, arm_out=22.0, elbow=88.0, elbow_swing=12.0,
              mid=0.085, slope=0.45, arms="run")
WALK_BACK = dict(WALK, reverse=True, give=1.5, frames=34, stride=1.10, stance=0.66, ff=0.08, ho=0.36, pitch_hs=10.0, pitch_to=30.0,
                 lift=0.065, foot_x=0.125, toe_out=6.0, knee_lr=8.0, yaw=3.0, lean=6.0, arm=12.0, elbow_swing=10.0, mid=0.31, arms="walk")
RUN_BACK = dict(RUN, reverse=True, give=2.2, arm_mid=2.0, frames=20, stride=1.667, stance=0.40, ff=0.03, ho=0.14, pitch_hs=4.0, pitch_to=34.0,
                lift=0.14, foot_x=0.125, bob=0.035, bob_phase=0.19, yaw=4.0, lean=7.0, arm=22.0, mid=0.19, arms="run")
# Sideways gaits: stride = ground travel per cycle; foot_x is solved for the narrowest ankle gap
# (gap); offsets: each foot's strike phase (left lands at 0, so foot_l_down is at 0).
STRAFE_WALK = dict(give=1.3, retract=0.8, frames=18, stride=0.56, stance=0.60, delta=0.5, gap=0.22, ff=0.10, ho=0.42, pitch_hs=-5.0,
                   pitch_to=16.0, lift=0.075, lift_peak=0.45, toe_out=6.0, height="reach", cap=-0.05,
                   knee_min=26.0, knee_lr=0.0, sway=0.042, yaw=1.5, list=3.0, tilt=1.5, pelvis_tilt=4.0,
                   lean=7.0, roll=1.5, arm=6.0, elbow=24.0, elbow_swing=6.0, arms="walk")
# Shuffle: on the balls of the feet; it lands with the heel already up as the stance holds it.
STRAFE_RUN = dict(give=2.0, arm_mid=6.0, retract=0.3, frames=15, stride=1.20, stance=0.30, delta=0.25, gap=0.22, ff=0.05, ho=0.18, pitch_hs=-16.0,
                  pitch_to=18.0, bob_support=0.035, lift=0.13, lift_peak=0.40, toe_out=12.0, height="reach", cap=-0.075,
                  knee_min=32.0, knee_lr=0.0, sway=0.015, yaw=2.0, list=3.0, tilt=2.0, pelvis_tilt=8.0,
                  lean=12.0, roll=4.0, arm=10.0, elbow=80.0, elbow_swing=8.0, arms="run")


# ------------------------------------------------------------------ feet
def fwd_foot(g, s, sx, ph):
    """Forward gait (stage 08's foot path): left strikes at phase 0, right at 0.5. g['slope'] < 1
    softens the swing's ground-speed match (sprint: at full match the long stride makes the swing
    foot overshoot far behind and ahead, out of the leg's reach)."""
    p = (ph + (0.0 if s == "l" else 0.5)) % 1.0
    foot = A.FEET[s]
    if p < g["stance"] or g.get("slope", 1.0) == 1.0:
        Mx, ball, contact = A.foot_pose(g, foot, p, sx)
        return Mx, ball, contact, p
    dx, yaw = -sx * (abs(foot.ankle.x) - g["foot_x"]), sx * g["toe_out"]
    a = foot.matrix(*A.stance_state(g, foot, g["stance"] - 1e-6, dx, yaw)[:3], yaw)
    b = foot.matrix(*A.stance_state(g, foot, 0.0, dx, yaw)[:3], yaw)
    q = (p - g["stance"]) / (1 - g["stance"])
    m = g["stride"] * (1 - g["stance"]) * g["slope"]
    pa, pb = a.translation, b.translation
    pos = Vector((pa.x + (pb.x - pa.x) * smoothstep(0, 1, q), hermite(pa.y, pb.y, m, m, q),
                  pa.z + (pb.z - pa.z) * smoothstep(0, 1, q)))
    k = math.log(0.5) / math.log(g["lift_peak"])
    pos.z += g["lift"] * math.sin(math.pi * (q ** k))
    pitch = -g["pitch_to"] * (1 - smoothstep(0.0, 0.35, q)) + g["pitch_hs"] * smoothstep(0.75, 1.0, q)
    r = (Quaternion(Z, math.radians(yaw)) @ Quaternion(X, math.radians(-pitch))).to_matrix().to_4x4()
    Mx = r @ foot.M0.normalized().to_3x3().to_4x4()
    Mx.translation = pos
    return Mx, max(0.0, g["pitch_to"] * (1 - smoothstep(0.0, 0.3, q))), False, p


def lat_stance(g, foot, sx, p):
    """Sideways stance: the ankle travels with the ground (opposite the travel side); the foot lands
    on the forefoot (pitch_hs < 0), goes flat, and the heel lifts about the ball before toe-off."""
    sig, S, d = g["stance"], g["stride"], g["dir"]
    x = sx * g["foot_x"] + d * (sig * S / 2 - S * p)
    pw = foot.ball + Vector((x - foot.ankle.x, 0.0, 0.0))
    yaw = sx * g["toe_out"]
    if p < g["ff"]:
        pitch = g["pitch_hs"] * (1 - smoothstep(0.0, g["ff"], p))
    elif p < g["ho"]:
        pitch = 0.0
    else:
        pitch = -g["pitch_to"] * smoothstep(g["ho"], sig, p)
    return foot.matrix(foot.ball, pw, pitch, yaw), max(0.0, -pitch)


def lat_foot(g, s, sx, ph):
    foot = A.FEET[s]
    p = (ph - g["offsets"][s]) % 1.0
    sig = g["stance"]
    if p < sig:
        Mx, ball = lat_stance(g, foot, sx, p)
        return Mx, ball, True, p
    a, _ = lat_stance(g, foot, sx, sig - 1e-6)
    b, _ = lat_stance(g, foot, sx, 0.0)
    q = (p - sig) / (1 - sig)
    # Review 08e-2: easing to the landing spot in the ground's frame made the lead foot overshoot it by
    # 13 cm (run) before coming back, which read as a lunge. The foot now eases across in the body's
    # frame and only retracts by "retract" of the ground speed at touchdown (about 3-4 cm overshoot).
    m = -g["dir"] * g["stride"] * (1 - sig)
    pa, pb = a.translation, b.translation
    pos = Vector((hermite(pa.x, pb.x, 0.0, m * g["retract"], q), pa.y + (pb.y - pa.y) * smoothstep(0, 1, q),
                  pa.z + (pb.z - pa.z) * smoothstep(0, 1, q)))
    k = math.log(0.5) / math.log(g["lift_peak"])
    pos.z += g["lift"] * math.sin(math.pi * (q ** k))
    pitch = -g["pitch_to"] * (1 - smoothstep(0.0, 0.35, q)) + g["pitch_hs"] * smoothstep(0.75, 1.0, q)
    r = (Quaternion(Z, math.radians(sx * g["toe_out"])) @ Quaternion(X, math.radians(-pitch))).to_matrix().to_4x4()
    Mx = r @ foot.M0.normalized().to_3x3().to_4x4()
    Mx.translation = pos
    return Mx, max(0.0, g["pitch_to"] * (1 - smoothstep(0.0, 0.3, q))), False, p


def lateral(base, side):
    """A sideways gait toward side ('left' or 'right'), its foot spacing solved for the gap."""
    g = dict(base, dir=1 if side == "left" else -1, foot_x=0.0)
    lead = "l" if side == "left" else "r"
    g["offsets"] = {"l": 0.0, "r": g["delta"] if lead == "l" else 1.0 - g["delta"]}
    worst = 9.0
    for i in range(400):
        ph = i / 400
        xs = {s: A.ankle_of(A.FEET[s], lat_foot(g, s, sx, ph)[0]).x for s, sx in SIDES}
        worst = min(worst, xs["l"] - xs["r"])
    g["foot_x"] = (g["gap"] - worst) / 2
    return g


# ------------------------------------------------------------------ pose
def support_sway(g, foot_fn, ph):
    """+1 over the left foot's midstance, -1 over the right's, 0 in flight (smooth)."""
    sw = 0.0
    for s, sx in SIDES:
        p = foot_fn(g, s, sx, ph)[3]
        if p < g["stance"]:
            sw += sx * math.sin(math.pi * p / g["stance"])
    return sw


def pose_loco(rig, g, foot_fn, height, ph):
    """Stage 08's pose_gait for any travel direction: feet from foot_fn, pelvis height from
    height(ph), sway toward the stance foot, trunk lean and side lean (roll, toward the travel side)."""
    R.reset_pose(rig)
    P = rig.pose.bones
    state = {}
    for s, sx in SIDES:
        Mx, ball, contact, p = foot_fn(g, s, sx, ph)
        P[f"ctrl_foot_ik_{s}"].matrix = Mx
        state[s] = (p, sx, contact, ball)
    bpy.context.view_layer.update()
    sw = support_sway(g, foot_fn, ph)
    yaw = -g["yaw"] * math.cos(2 * math.pi * ph)
    lst = -g["list"] * sw
    tilt = g["tilt"] * math.cos(4 * math.pi * ph) + g["pelvis_tilt"]
    rot = Quaternion(Z, math.radians(yaw)) @ Quaternion(Y, math.radians(lst)) @ Quaternion(X, math.radians(tilt))
    R.move_to(rig, "pelvis", pos=P["pelvis"].matrix.translation + Vector((g["sway"] * sw, 0, height(ph))), rot=rot)
    roll = g.get("roll", 0.0) * g.get("dir", 0)          # + leans the trunk toward +X (the left)
    R.rotate(rig, "spine_01", X, g["lean"] * 0.6 - g["pelvis_tilt"])
    R.rotate(rig, "spine_02", X, g["lean"] * 0.25)
    R.rotate(rig, "spine_01", Y, -lst * 0.8 + roll * 0.6)
    R.rotate(rig, "spine_02", Y, roll * 0.4)
    for n, k in (("spine_01", 0.6), ("spine_02", 0.25), ("spine_03", 0.15)):
        R.rotate(rig, n, Z, -yaw * 1.6 * k)
    R.rotate(rig, "neck_01", Z, yaw * 0.3)
    R.rotate(rig, "neck_01", Y, -roll * 0.7)
    R.rotate(rig, "neck_01", X, -g["lean"] * 0.35)
    R.rotate(rig, "head", X, -g["lean"] * 0.25 - (tilt - g["pelvis_tilt"]) * 0.5 + 1.2 * math.cos(4 * math.pi * (ph - 0.1)))
    run = g["arms"] == "run"
    give = A.footfall(rig, g, ph, (0.0, g.get("delta", 0.5)))
    A.arms_down(rig, g.get("arm_out", 17.0 if run else 26.0))
    c = math.cos(2 * math.pi * ph)
    c_el = math.cos(2 * math.pi * (ph - 0.07))
    c_wr = math.cos(2 * math.pi * (ph - 0.14))
    for s, sign in (("r", 1), ("l", -1)):
        sx = 1 if s == "l" else -1
        R.rotate(rig, f"clavicle_{s}", Z, -sx * 3.0 * sign * c * g["arm"] / 28.0)
        flex = g["arm"] * sign * c + g.get("arm_mid", 2.0)
        elbow = g["elbow"] + g["elbow_swing"] * max(0.0, sign * c_el) + 3.0 * sign * c_el - 2.2 * give
        A.arm_swing(rig, s, flex, elbow)
        du, dl = R.bdir(rig, f"upperarm_{s}"), R.bdir(rig, f"lowerarm_{s}")
        ax = du.cross(dl)
        if ax.length > 1e-4:
            R.rotate(rig, f"hand_{s}", ax.normalized(), 4.0 * sign * c_wr)
        if run:
            R.rotate(rig, f"upperarm_{s}", R.bdir(rig, f"upperarm_{s}"), -sx * 15.0 * max(0.0, sign * c))
        else:
            R.rotate(rig, f"upperarm_{s}", -sx * Y, 5.0 * max(0.0, sign * c))
            R.rotate(rig, f"hand_{s}", R.bdir(rig, f"lowerarm_{s}"), -sx * 18.0)
    A.relax_hands(rig, 2.0, thumb=0.7) if run else A.relax_hands(rig, 1.7, thumb=0.35)
    bpy.context.view_layer.update()
    A.place_poles(rig, A.FEET)
    for s, (p, sx, contact, ball) in state.items():
        foot = A.FEET[s]
        for _ in range(4):
            Mx = P[f"ctrl_foot_ik_{s}"].matrix.copy()
            Mx = A.swing_ankle(rig, g, foot, Mx, p, sx) if not contact else A.stance_ankle(rig, foot, Mx, sx, g)
            P[f"ctrl_foot_ik_{s}"].matrix = Mx
            bpy.context.view_layer.update()
            if not contact:
                break
        ball = max(ball, -A.foot_pitch(foot, Mx)) if contact else ball
        if ball > 0:
            R.rotate(rig, f"ball_{s}", -X, min(ball, 55.0))
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ pelvis height
def lookup(curve):
    N = len(curve)

    def h(ph):
        x = (ph % 1.0) * N
        i = int(math.floor(x))
        e = x - i
        return curve[i % N] * (1 - e) + curve[(i + 1) % N] * e
    return h


@C.rig_only()
def reach_curve(rig, g, foot_fn, n_sub=4):
    """Stage 08's walk height: as high as the planted legs allow (knee_min, plus the loading
    response), capped at g['cap'] below standing, smoothed but never above the reach limit.
    bob_support lowers the cap while the feet are loaded (a shuffle: low on the ground, high in flight)."""
    N = g["frames"]
    n = N * n_sub
    hips = {s: rig.data.bones[f"thigh_{s}"].head_local.copy() for s, _ in SIDES}
    L = []
    for i in range(n):
        ph = i / n
        load = sum(math.sin(math.pi * p / g["stance"]) for p in
                   (foot_fn(g, s, sx, ph)[3] for s, sx in SIDES) if p < g["stance"])
        lim = g["cap"] - g.get("bob_support", 0.0) * min(1.0, load)
        sw = support_sway(g, foot_fn, ph)
        for s, sx in SIDES:
            Mx, _, contact, p = foot_fn(g, s, sx, ph)
            t, c = A.leg_lengths(rig, s)
            a = A.ankle_of(A.FEET[s], Mx)
            d = Vector((hips[s].x + g["sway"] * sw - a.x, hips[s].y - a.y, 0)).length
            km = g["knee_min"] + (g.get("knee_lr", 0.0) * math.exp(-((p - 0.13) / 0.07) ** 2) if contact else 0.0)
            r = A.max_reach(t, c, km)
            lim = min(lim, a.z + math.sqrt(max(r * r - d * d, 0.0)) - hips[s].z)
        L.append(lim)
    z = list(L)
    for _ in range(60):
        z = [(z[i - 1] + 2 * z[i] + z[(i + 1) % n]) / 4 for i in range(n)]
        z = [min(a, b) for a, b in zip(z, L)]
    return [z[f * n_sub] for f in range(N)]


@C.rig_only()
def bob_curve(rig, g, foot_fn):
    """Stage 08's run height: the highest pelvis offset at which every planted leg keeps knee_min,
    plus a bob lowest at midstance."""
    N = g["frames"]
    hips = {s: rig.data.bones[f"thigh_{s}"].head_local.copy() for s, _ in SIDES}

    def bob(ph):
        return -g["bob"] * math.cos(4 * math.pi * (ph - g["bob_phase"]))
    lo, hi = -0.30, 0.05
    for _ in range(40):
        mid = (lo + hi) / 2
        ok = True
        for f in range(N):
            ph = f / N
            for s, sx in SIDES:
                Mx, _, contact, _ = foot_fn(g, s, sx, ph)
                if not contact:                                    # a swing foot may stay short of its target
                    continue
                t, c = A.leg_lengths(rig, s)
                h = hips[s] + Vector((0, 0, mid + bob(ph)))
                if (h - A.ankle_of(A.FEET[s], Mx)).length > A.max_reach(t, c, g["knee_min"]):
                    ok = False
                    break
            if not ok:
                break
        lo, hi = (mid, hi) if ok else (lo, mid)
    return [lo + bob(f / N) for f in range(N)], lo


@C.rig_only()
def reach_fix(rig, g, foot_fn, curve, tol=0.0005, planted_only=False):
    """Pose every frame and lower the pelvis where a leg cannot reach its foot target (as stage 08;
    planted_only: only the stance legs count, for gaits with flight)."""
    N = len(curve)
    P = rig.pose.bones
    fixes = 0
    for _ in range(6):
        deficit = [0.0] * N
        for f in range(N):
            pose_loco(rig, g, foot_fn, lookup(curve), f / N)
            for s, sx in SIDES:
                if planted_only and not foot_fn(g, s, sx, f / N)[2]:
                    continue
                deficit[f] = max(deficit[f], (P[f"foot_{s}"].head - A.ankle_of(A.FEET[s], P[f"ctrl_foot_ik_{s}"].matrix)).length)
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


# ------------------------------------------------------------------ clips
class Loco:
    """A locomotion loop: gait g, foot path, travel direction, and whether it plays in reverse."""

    def __init__(self, name, g, foot_fn, direction, reverse=False, note=""):
        self.name, self.g, self.foot_fn, self.direction, self.reverse = name, g, foot_fn, direction, reverse
        self.N, self.loop, self.additive, self.fixture = g["frames"], True, False, None
        self.speed = g["stride"] / (self.N / FPS)
        self.note = note
        # Reverse: frame f shows the forward gait at phase k0/N - f/N, where k0 is the first frame at or
        # after the left foot's toe-off, so the clip starts (within a frame) on the left toe landing.
        self.k0 = int(math.ceil(g["stance"] * self.N)) if reverse else 0

    def phase(self, f):
        return ((self.k0 - f) / self.N) % 1.0 if self.reverse else (f / self.N) % 1.0

    def markers(self):
        """Exact foot strike times (s): forward gaits from the strike phases; reversed gaits from
        the forward toe-off phases (in reverse the toe lands there)."""
        g, N, out = self.g, self.N, []
        for s, sx in SIDES:
            if self.reverse:
                off = 0.0 if s == "l" else 0.5
                f = (self.k0 - (g["stance"] - off) * N) % N        # forward phase stance - off
            elif "offsets" in g:
                f = g["offsets"][s] * N
            else:
                f = (0.0 if s == "l" else 0.5) * N
            out.append((f"foot_{s}_down", round((f % N) / FPS, 4)))
        return sorted(out, key=lambda m: m[1])


def define_clips():
    return [
        Loco("sprint", SPRINT, fwd_foot, "forward", note="loaded sprint, in place"),
        Loco("walk_back", WALK_BACK, fwd_foot, "backward", reverse=True, note="backward walk, in place"),
        Loco("run_back", RUN_BACK, fwd_foot, "backward", reverse=True, note="backward run, in place"),
        Loco("walk_strafe_l", lateral(STRAFE_WALK, "left"), lat_foot, "left", note="sidestep to the left, hips square, in place"),
        Loco("walk_strafe_r", lateral(STRAFE_WALK, "right"), lat_foot, "right", note="sidestep to the right, hips square, in place"),
        Loco("run_strafe_l", lateral(STRAFE_RUN, "left"), lat_foot, "left", note="shuffle to the left, hips square, in place"),
        Loco("run_strafe_r", lateral(STRAFE_RUN, "right"), lat_foot, "right", note="shuffle to the right, hips square, in place"),
    ]


def build(rig, clip, names, report):
    g = clip.g
    if g.get("height") == "reach":
        curve, base = reach_curve(rig, g, clip.foot_fn), 0.0
    else:
        curve, base = bob_curve(rig, g, clip.foot_fn)
    curve, fixes = reach_fix(rig, g, clip.foot_fn, curve, planted_only=g.get("height") != "reach")
    report["solve"][f"{clip.name}_pelvis_base_m"] = round(base, 4)
    report["solve"][f"{clip.name}_reach_corrections"] = fixes
    if "foot_x" in g and clip.foot_fn is lat_foot:
        report["solve"][f"{clip.name}_foot_x_m"] = round(g["foot_x"], 4)
    h = lookup(curve)
    frames = []
    with C.rig_only():
        for f in range(clip.N + 1):
            pose_loco(rig, g, clip.foot_fn, h, clip.phase(f % clip.N))
            frames.append(A.capture(rig, names))
    act, slot = A.bake(rig, clip.name, frames, names)
    for n, t in clip.markers():
        m = act.pose_markers.new(n)
        m.frame = int(round(t * FPS))
    R.reset_pose(rig)
    return act, slot


# ------------------------------------------------------------------ checks
def loco_check(rig, clip, act, slot):
    """In the ground frame (moving opposite the travel at referenceSpeed): planted-foot slide,
    flight frames, boot and knee gaps, pelvis yaw range and height range."""
    A.play(rig, act, slot)
    P, B = rig.pose.bones, rig.data.bones
    vg = -TRAVEL[clip.direction] * clip.speed
    prev, slide = {}, [0.0, None]
    air, gap, knee_gap, yaws, pz, low = 0, [9.0, None], [9.0, None], [], [], 9.0
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        pts = {}
        for s, _ in SIDES:
            Mf = P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted()
            pts[s] = [Mf @ getattr(A.FEET[s], k) for k in ("heel", "ball", "toe")]
            for k, p in zip(("heel", "ball"), pts[s][:2]):
                low = min(low, p.z)
                pg = p - vg * (f / FPS)
                q = prev.get((s, k))
                if os.environ.get("DIAG08E") == clip.name:
                    ph = clip.g["offsets"][s] if "offsets" in clip.g else 0.0
                    print("DIAG08E", f, s, k, "p=%.3f" % ((clip.phase(f) - ph) % 1.0),
                          "ground xy=(%.1f, %.1f) z=%.1f mm" % (pg.x * 1000, pg.y * 1000, pg.z * 1000))
                if q is not None and pg.z < 0.01 and q.z < 0.01 and (pg - q).xy.length > slide[0]:
                    slide = [(pg - q).xy.length, [s, k, f]]
                prev[(s, k)] = pg
        if f < clip.N:
            if all(min(p.z for p in pts[s]) > 0.01 for s, _ in SIDES):
                air += 1
            # Boot gap: closest heel/ball/toe pair across the feet (8 points along each sole), less a boot width.
            seg = {s: [pts[s][i].lerp(pts[s][i + 1], t / 4) for i in range(2) for t in range(4)] + [pts[s][2]] for s, _ in SIDES}
            d = min((a - b).length for a in seg["l"] for b in seg["r"]) - 0.11
            if d < gap[0]:
                gap = [d, f]
            dk = (P["calf_l"].head - P["calf_r"].head).length - 0.15        # knee pads about 15 cm across both
            if dk < knee_gap[0]:
                knee_gap = [dk, f]
            fw = P["pelvis"].matrix.to_3x3() @ B["pelvis"].matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))
            yaws.append(math.degrees(math.atan2(-fw.x, -fw.y)))
            pz.append(P["pelvis"].matrix.translation.z)
    A.stop(rig)
    return {"reference_speed": round(clip.speed, 4), "planted_slide_mm_per_frame_ground": round(slide[0] * 1000, 2),
            "planted_slide_at": slide[1], "frames_both_feet_off_floor": air,
            "lowest_heel_or_ball_mm": round(low * 1000, 1),
            "boot_gap_min_mm": round(gap[0] * 1000, 1), "boot_gap_min_at": gap[1],
            "knee_gap_min_mm": round(knee_gap[0] * 1000, 1), "knee_gap_min_at": knee_gap[1],
            "pelvis_yaw_deg": [round(min(yaws), 1), round(max(yaws), 1), round(sum(yaws) / len(yaws), 2)],
            "pelvis_vertical_cm": round((max(pz) - min(pz)) * 100, 1)}


# ------------------------------------------------------------------ pistol ready
def ready_light(rig, body, pistol):
    """Low ready: the aim_light grip and stance, the pistol swung about 40 deg down about the
    shoulders and drawn in 12 cm (elbows soft), shoulders relaxed, gaze level over it."""
    b = WA.level_head(rig, dict(WA.AIM_LIGHT, clav_r=0.0, clav_l=0.0, flex=11.0), 8.0)

    def W_low(r, bb):
        W = WA.aim_frame(bb, pistol, "light", relief=0.40)[0]
        P = r.pose.bones
        sh = r.matrix_world @ ((P["upperarm_r"].head + P["upperarm_l"].head) / 2)
        rot = Matrix.Rotation(math.radians(40.0), 4, X)               # + dips the muzzle (08b aim_frame)
        return Matrix.Translation(Vector((0, 0.12, 0))) @ Matrix.Translation(sh) @ rot @ Matrix.Translation(-sh) @ W
    poles = WA.POLES_LIGHT
    return WA.Clip("ready_light", pistol, [WA.Key(0, b, W_low, "grip", "support", poles),
                                           WA.Key(3.0, b, W_low, "grip", "support", poles)], loop=True)


def weapon_clip(rig, clip, body, names, limits, orders):
    targets, frames = [], []
    with C.rig_only():
        clip.prepare(rig, body)
        for f in range(clip.N + 1):
            clip.pose(rig, f % clip.N if clip.loop else f)
            P = rig.pose.bones
            targets.append({s: P[f"ctrl_hand_ik_{s}"].matrix.copy() for s, _ in SIDES})
            frames.append(A.capture(rig, names))
    act, slot = A.bake(rig, clip.name, frames, names)
    R.reset_pose(rig)
    tmp = {}
    out = WA.check_weapon_clip(rig, clip, act, slot, targets, None, limits, orders, tmp)
    return act, slot, out


# ------------------------------------------------------------------ layered preview (as the game plays them)
def upper_bones(rig):
    out, todo = [], [rig.data.bones["spine_01"]]
    while todo:
        b = todo.pop()
        out.append(b.name)
        todo += list(b.children)
    return set(out)


def basis_at(rig, act, slot, f):
    A.play(rig, act, slot)
    bpy.context.scene.frame_set(f)
    out = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
    A.stop(rig)
    return out


def layered(rig, legs, upper, fl, fu, keep=True):
    """Pose the rig as the game layers it: spine_01 and its children from `upper`, the rest from
    `legs` (None: the rest pose). keep (contract 0.10): spine_01 keeps the world rotation it has in
    the held clip, i.e. spine_01 = legs pelvis^-1 x held pelvis x held spine_01, so the legs' pelvis
    turn, tilt and list do not swing the weapon; it still moves with the legs' pelvis position."""
    A.play(rig, *upper)
    bpy.context.scene.frame_set(fu)
    P = rig.pose.bones
    hi = {pb.name: pb.matrix_basis.copy() for pb in P}
    Ph, Sh = P["pelvis"].matrix.copy(), P["spine_01"].matrix.copy()
    A.stop(rig)
    lo = basis_at(rig, *legs, fl) if legs else {pb.name: Matrix.Identity(4) for pb in P}
    up = upper_bones(rig)
    for pb in P:
        for c in pb.constraints:
            c.mute = True
    rig.animation_data.action = None
    for pb in P:
        pb.matrix_basis = (hi if pb.name in up else lo)[pb.name]
    bpy.context.view_layer.update()
    if keep:
        pos = (P["pelvis"].matrix @ Ph.inverted() @ Sh).translation
        P["spine_01"].matrix = Matrix.LocRotScale(pos, Sh.to_quaternion(), None)
        bpy.context.view_layer.update()


def muzzle_dir(rig):
    """Bore of the hand weapon: (degrees left of straight ahead, degrees below level)."""
    W = WA.socket_world(rig, "socket_hand_r") @ WA.ATTACH
    d = W.to_3x3() @ Vector((0, -1, 0))
    return round(math.degrees(math.atan2(d.x, -d.y)), 1), round(-math.degrees(math.asin(max(-1.0, min(1.0, d.z)))), 1)


def layer_previews(rig, acts, wacts, W, props):
    """Renders and muzzle directions of locomotion legs under weapon upper bodies, layered as the
    contract says (spine_01 keeps the held clip's world rotation); `plain`: spine_01 left local, for
    comparison; `own`: the held clip over its own legs."""
    out = {}
    combos = [("walk_strafe_l", "aim_medium", "medium"), ("run_strafe_r", "ready_medium", "medium"),
              ("walk_back", "aim_medium", "medium"), ("walk_strafe_r", "ready_light", "light"),
              ("run_strafe_l", "aim_medium", "medium"), ("run_back", "aim_medium", "medium")]
    for legs, upper, slot in combos:
        if legs not in acts or upper not in wacts:
            continue
        lclip, lact, lslot = acts[legs]
        uact, uslot = wacts[upper]
        stub = SimpleNamespace(markers=[], wpn=W[slot], mag=None, name=upper, carry=None)
        frames = sorted({int(round(i * lclip.N / 4)) for i in range(4)})
        got, plain, paths = [], [], []
        views = ("front", "three_quarter_r") if legs in ("walk_strafe_l", "run_strafe_r", "walk_back", "walk_strafe_r") else ()
        for f in frames:
            layered(rig, (lact, lslot), (uact, uslot), f, 0, keep=False)
            plain.append(muzzle_dir(rig))
            A.stop(rig)
            layered(rig, (lact, lslot), (uact, uslot), f, 0)
            got.append(muzzle_dir(rig))
            A.stop(rig)
        for view in views if not os.environ.get("NO_RENDER") else ():
            for f in frames:
                layered(rig, (lact, lslot), (uact, uslot), f, 0)
                props.place(stub, 0)
                paths += C.render_views(f"{PASS}_layer_{legs}+{upper}_{view}_f{f:03d}", views=(view,), res=(800, 1080))
                A.stop(rig)
            C.contact_sheet(paths, f"{PASS}_layer_{legs}+{upper}_{view}")
            for p in paths:
                p.unlink()
            paths = []
        A.play(rig, uact, uslot)
        bpy.context.scene.frame_set(0)
        own = muzzle_dir(rig)
        A.stop(rig)
        out[f"{legs}+{upper}"] = {"frames": frames, "muzzle_left_down_deg": got, "plain_spine_local_left_down_deg": plain,
                                  "own_legs_left_down_deg": own}
    props.place(None, 0)
    return out


# ------------------------------------------------------------------ renders
def strip(rig, act, slot, name, frames, view, res):
    A.play(rig, act, slot)
    paths = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        paths += C.render_views(f"{PASS}_{name}_{view}_f{f:03d}", views=(view,), res=res)
    C.contact_sheet(paths, f"{PASS}_{name}_{view}")
    for p in paths:
        p.unlink()
    A.stop(rig)


def render(rig, clip, act, slot):
    n = clip.N
    eight = sorted({int(round(i * n / 8)) for i in range(8)})
    four = sorted({int(round(i * n / 4)) for i in range(4)})
    if clip.direction in ("forward", "backward"):
        strip(rig, act, slot, clip.name, eight, "left", (860, 1080))
        strip(rig, act, slot, clip.name, four, "front", (860, 1080))
    else:
        strip(rig, act, slot, clip.name, eight, "front", (860, 1080))
        strip(rig, act, slot, clip.name, four, "three_quarter_r", (860, 1080))


# ------------------------------------------------------------------ main
def main():
    C.load_stage("08d_motion")
    WA.PASS = PASS                                                 # 08b's filmstrip names its renders by PASS
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rig_report = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rig_report["limits_local_xyz_deg"], rig_report["limit_euler_order"]
    WA.LIMITS.update(limits)
    WA.LIMITS["_orders"] = orders
    names = A.deform_names(rig)
    objs = M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:      # prop copies saved with earlier stages
        bpy.data.objects.remove(o)
    report = {"stage": "08e_locomotion", "pass": PASS, "fps": FPS, "clips": {}, "solve": {}}
    acts = {}
    for clip in define_clips():
        if only and clip.name not in only:
            continue
        act, slot = build(rig, clip, names, report)
        acts[clip.name] = (clip, act, slot)
        out = M.check(rig, clip, act, slot, objs, limits, orders)
        out.pop("planted_slide_mm_per_frame", None)                   # 08c's is for clips that stand still
        out.pop("planted_slide_at", None)
        out.update(loco_check(rig, clip, act, slot))
        out["hand_gear_vertices_inside_worst"] = A.hand_clearance(rig, act, slot, clip.N, 1)
        out["markers"] = [{"name": n, "time": t} for n, t in clip.markers()]
        out["meta"] = {"referenceSpeed": round(clip.speed, 4), "moveDirection": clip.direction, "note": clip.note}
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps(out))

    W = {slot: WA.Weapon(wid) for slot, wid in WA.LOADOUT.items()}
    body = WA.Body(rig)
    props = WA.Props(rig)
    wacts = {}
    if not only or "ready_light" in only:
        rl = ready_light(rig, body, W["light"])
        act, slot, out = weapon_clip(rig, rl, body, names, limits, orders)
        pen, hc = WA.penetration(rig, rl, act, slot, props)
        out["weapon_vertices_inside_worst"], out["weapon_head_clearance"] = pen, hc
        out["markers"] = []
        out["meta"] = {"pairedWith": W["light"].id, "note": "pistol low ready loop"}
        report["clips"]["ready_light"] = out
        wacts["ready_light"] = (act, slot)
        acts_ready = (rl, act, slot)
        C.log("ready_light", json.dumps(out))
    for nm in ("ready_medium", "aim_medium"):                     # 08b's held clips, for the previews
        a = bpy.data.actions.get(nm)
        if a is not None:
            wacts[nm] = (a, a.slots[0] if len(a.slots) else None)
    report["layered"] = layer_previews(rig, acts, wacts, W, props)
    C.log("layered", json.dumps(report["layered"]))

    if only:
        prev_path = C.RENDERS / "08e_locomotion_report.json"
        if prev_path.exists():
            prev = json.loads(prev_path.read_text())
            prev["clips"].update(report["clips"])
            prev["solve"].update(report["solve"])
            prev["layered"] = dict(prev.get("layered", {}), **report["layered"])
            report = prev
        C.write_report("08e_locomotion_report", report)
    else:
        C.write_report("08e_locomotion_report", report)
        C.save_stage("08e_locomotion")
    if os.environ.get("NO_RENDER"):
        return
    for name, (clip, act, slot) in acts.items():
        render(rig, clip, act, slot)
    if "ready_light" in wacts:
        rl, act, slot = acts_ready
        WA.filmstrip(rig, rl, act, slot, props, [0], "three_quarter_r", res=(700, 1080))
        WA.filmstrip(rig, rl, act, slot, props, [0], "right", res=(700, 1080))
        WA.filmstrip(rig, rl, act, slot, props, [0], "front", res=(700, 1080))


if __name__ == "__main__":
    main()
