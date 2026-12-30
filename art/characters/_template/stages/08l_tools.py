"""Stage 08l: the engineers' tools in the hands (asset contract section 3, "Tools").

    npm run char -- <character> --stage 08l
    NO_RENDER=1 ...   skip the review renders;  ONLY=ready_repair ...   build only these (does not save)

Loads 08k_pistol_prone and adds clips for the upper body, played over the legs of any standing, walking or crouched clip:

- ready_repair, aim_repair, use_repair: the repair tool carried low, held up to the work, and mending (loop).
- ready_charge, aim_charge: a charge carried across the belly in both hands, and held out in front.
- stick_charge_wall: the charge pushed onto a wall in front; stick_charge_ground: set on the ground, over the crouch's legs.
- ready_detonator, press_detonator: the detonator in the right hand, and one press.

A charge hangs in the hand by its `hand` node: root = socket_hand_r @ hand^-1. The clips work with that node's frame.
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

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D = importlib.import_module("08d_motion")
H = importlib.import_module("08h_prone")
J = importlib.import_module("08j_launchers")

PASS = "08l-3"
FPS, SIDES = M.FPS, M.SIDES
T3 = Matrix.Translation
V = Vector
REPAIR, DETONATOR, PACK, BOMB = "repair_tool", "detonator", "breach_pack", "proximity_bomb"
IDS = (REPAIR, DETONATOR, PACK, BOMB)


class Tool(WA.Weapon):
    """A tool's nodes; `hold` is the frame that lies on the right hand: the root, or a charge's `hand` node."""

    def __init__(self, wid):
        super().__init__(wid)
        spec = json.loads((WA.WEAPONS / wid / "weapon.json").read_text())
        self.wid, self.hold = wid, Matrix.Identity(4)
        self.slot = "tool"
        h = spec["nodes"].get("hand")
        if h:
            self.slot = "charge"
            self.hold = WA.frame(V(self.blender(*(c / 1000 for c in h["at"]))), V(self.blender(*h["fwd"])), V(self.blender(*h["up"])))
        self.nodes = dict(self.nodes)
        self.nodes.setdefault("muzzle", Matrix.Identity(4))

    def at(self, W_root):
        """The hand node's frame with the root at W_root."""
        return W_root @ self.hold

    def palm(self, f, u, l, out, index):
        """Left hand socket (in the hold's space) with the palm on a face: f, u, l in mm on the model, out: the face's normal,
        index: the way from the little finger to the index finger, both as (forward, up, left)."""
        o, y = V(self.blender(*out)).normalized(), V(self.blender(*index)).normalized()
        m = Matrix((o, y, o.cross(y))).transposed().to_4x4()
        m.translation = V(self.blender(f / 1000, u / 1000, l / 1000)) - o * PALM_GAP
        return self.hold.inverted() @ m


PALM_GAP = 0.020        # the hand socket is 2 cm in front of the palm


class ToolClip(J.Stand):
    flat = None
    """thumb: [[s, degrees]] extra bend of the right thumb (- lifts it off, + presses)."""

    def __init__(self, name, tool, keys, thumb=None, still=None, meta=None, **kw):
        super().__init__(name, tool, keys, **kw)
        self.thumb, self.still, self.meta = thumb, still, dict(meta or {})
        self.fixture, self.additive = None, False

    def heft_at(self, t):
        """No follow-through while the charge is being pressed on: it has to land in its place."""
        gate, off, turn = super().heft_at(t)
        if self.still:
            k = HF.ease(0.0, 0.20, self.still[0] - t) if t < self.still[0] else HF.ease(0.0, 0.20, t - self.still[1])
            gate *= k
            off, turn = (None if v is None else [c * k for c in v] for v in (off, turn))
        return gate, off, turn

    def pose(self, rig, f):
        W = super().pose(rig, f)
        if self.thumb:
            a = J.ramp(self.thumb, f / FPS)
            for n, k in (("thumb_02_r", 1.0), ("thumb_03_r", 0.8)):
                d = R.bdir(rig, n)
                R.rotate(rig, n, R.orth(d.cross(A.PALM["r"]), d), a * k)
            bpy.context.view_layer.update()
        return W


# ------------------------------------------------------------------ poses
CARRY = dict(WA.SQUARE, pelvis=(0.0, -0.012, -0.022, -4.0, 0.0), flex=8.0, hinge=3.0, neck=2.0, head_x=0.0, clav_r=0.0, clav_l=0.0, curl_r=2.5, curl_l=2.0)
WORK = dict(CARRY, flex=13.0, hinge=6.0, neck=5.0, head_x=2.0, clav_r=3.0, clav_l=3.0)


def fr(pos, fwd, up=(0, 0, 1)):
    return WA.frame(V(pos), V(fwd), V(up))



def under_tube(z, along, roll, skew=0.0):
    """Left hand round a thin tube: the palm close to its side `roll` degrees from the top (- to his right), index finger forward."""
    m = WA.tube_hold("l", z, along, roll, 1, skew)
    m.translation = V((0.0, -along, z)) + Quaternion(V((0, -1, 0)), math.radians(roll)) @ V((0, 0, 1)) * 0.004
    return m


def fit(rig, name, held, make, grid, side="l"):
    """The hand's hold (in the tool's space) that the arm reaches best in all the poses `held` = [(body, tool frame)]:
    make(*v) for every v of the grid, tried with a few elbow places."""
    sx = 1 if side == "l" else -1
    poles = [V((sx * x, y, z)) for x in (0.2, 0.5, 0.9) for y in (-0.2, 0.3) for z in (0.5, 0.9, 1.3)]
    grid = [(v, make(*v)) for v in grid]
    total = [0.0] * len(grid)
    for body, W in held:
        WA.pose_body(rig, body, 0.0)
        for i, (_, S) in enumerate(grid):
            T, best = WA.hand_from_socket(rig, side, W @ S), 1e9
            for p in poles:
                WA.place_poles(rig, {side: p})
                e = WA.reach_report(rig, {side: T})[side]
                best = min(best, e["reach_err_mm"] + 2.0 * e["frame_err_deg"] + 3.0 * WA.arm_overshoot(rig, side))
            total[i] = max(total[i], best)
        rig[f"ik_arm_{side}"] = 0.0
    pick = [t + 0.08 * sum(abs(a - b) for a, b in zip(v, grid[len(grid) // 2][0])) for t, (v, _) in zip(total, grid)]
    i = pick.index(min(pick))
    C.log("fit", name, grid[i][0], "score", round(total[i], 1))
    return ("hold", grid[i][1]), grid[i][0]


def repair_clips(rig, tool):
    low = fr((-0.125, -0.355, 1.190), (0.20, -1.0, -0.55), (0.10, 0, 1))
    up = fr((-0.085, -0.500, 1.270), (0.08, -1.0, -0.20), (0.05, 0, 1))
    grab, _ = fit(rig, "repair", [(CARRY, low), (WORK, up)], lambda a, b: under_tube(0.026, 0.100, a, b), [(a, b) for a in range(90, 271, 20) for b in (-40, -20, 0, 20, 40)])
    low = T3(V((0.0, -0.075, 0.015))) @ low                               # further out than the hold was fitted at: the forearm clears the pouches on a vest
    ready = ToolClip("ready_repair", tool, [WA.Key(0, CARRY, low, "grip", grab), WA.Key(4, CARRY, low, "grip", grab)], loop=True)
    aim = ToolClip("aim_repair", tool, [WA.Key(0, WORK, up, "grip", grab), WA.Key(4, WORK, up, "grip", grab)], loop=True)
    # two runs along the seam, to his left and back, small weaving on the way; between them the tool is lifted off and set down again
    run = [(0.0, 0.0, 0.0), (0.18, 0.014, 0.004), (0.42, 0.034, -0.004), (0.66, 0.056, 0.004), (0.90, 0.074, -0.002), (1.08, 0.066, 0.030), (1.34, 0.004, 0.034), (1.56, -0.040, 0.004),
           (1.80, -0.030, -0.005), (2.04, -0.016, 0.004), (2.28, -0.004, -0.004), (2.50, 0.010, 0.002), (2.72, 0.010, 0.022), (3.0, 0.0, 0.0)]
    keys = []
    for t, x, z in run:
        off = max(0.0, z - 0.006)                                          # lifted off the work
        b = dict(WORK, twist=WORK["twist"] + 90.0 * x, flex=WORK["flex"] + 1.5 - 90.0 * off, lean=25.0 * x, head_z=80.0 * x, head_x=WORK["head_x"] - 60.0 * off,
                 pelvis=(0.25 * x, -0.012 + 0.4 * off, -0.024 + 0.2 * off, -4.0, 0.0), clav_r=3.0 + 80.0 * off) if 0.0 < t < 3.0 else WORK
        W = T3(V((x, 0.9 * off, z))) @ up @ Quaternion(V((0, 0, 1)), math.radians(110.0 * x)).to_matrix().to_4x4() @ Matrix.Rotation(math.radians(-150.0 * off), 4, "X")
        keys.append(WA.Key(t, b, W, "grip", grab))
    use = ToolClip("use_repair", tool, keys, loop=True)
    return [ready, aim, use]


def det_clips(tool):
    low = fr((-0.170, -0.400, 1.195), (0.30, -1.0, 0.10), (0.10, 0.10, 1))
    up = fr((-0.140, -0.440, 1.285), (0.30, -1.0, 0.18), (0.12, 0.20, 1))
    dip = fr((-0.135, -0.425, 1.255), (0.30, -1.0, 0.02), (0.10, 0.02, 1))                    # the wrist gives with the squeeze
    b0 = dict(CARRY, curl_r=2.5, curl_l=1.2)
    look = dict(b0, head_x=8.0, neck=6.0, flex=9.0)                                            # finds the button, then looks up at the target
    away = dict(b0, head_x=-6.0, neck=-2.0, flex=9.0, hinge=4.0, clav_r=2.0)
    squeeze = dict(away, curl_r=2.95, flex=15.0, hinge=7.0, neck=4.0, head_x=-1.0, clav_r=8.0, clav_l=6.0, pelvis=(0.0, -0.012, -0.045, -4.0, 0.0))      # and braces
    ready = ToolClip("ready_detonator", tool, [WA.Key(0, b0, low, "grip", "hang"), WA.Key(4, b0, low, "grip", "hang")], thumb=[[0, 0.0]], loop=True)
    press = ToolClip("press_detonator", tool, [WA.Key(0.0, b0, low, "grip", "hang"), WA.Key(0.34, look, up, "grip", "hang"), WA.Key(0.64, away, up, "grip", "hang"),
                                               WA.Key(0.77, squeeze, dip, "grip", "hang"), WA.Key(0.98, squeeze, dip, "grip", "hang"), WA.Key(1.25, away, up, "grip", "hang"),
                                               WA.Key(1.80, b0, low, "grip", "hang")],
                     thumb=[[0.10, 0.0], [0.34, -34.0], [0.64, -34.0], [0.73, 14.0], [0.98, 14.0], [1.30, 0.0]], markers=[("detonate", 0.7333)])
    return [ready, press]


def across(pos, d, thumb):
    """Hand frame with the charge going out from the knuckles along d and the thumb along `thumb`."""
    c, s = math.cos(math.radians(18)), math.sin(math.radians(18))
    d = V(d).normalized()
    b = V(thumb)
    b = (b - d * b.dot(d)).normalized()
    return WA.frame(V(pos), d * c + b * s, b * c - d * s)


def turned(m, tip, spin):
    """A palm's frame with the fingers lifted off the face (tip) and turned on it (spin), degrees."""
    return m @ Matrix.Rotation(math.radians(tip), 4, "Y") @ Matrix.Rotation(math.radians(spin), 4, "X")


BELLY = across((-0.175, -0.375, 1.200), (1.0, -0.06, -0.08), (0, 0.30, 1))        # in front of the belly, clear of the pouches, its top tilted back to him


def charge_clips(rig, tool):
    """Carried with the breach pack's shape; the bomb's hand node is made so that the same hands fit it."""
    hold = dict(CARRY, flex=5.0, hinge=0.0, clav_r=-3.0, clav_l=-3.0, curl_r=2.6, curl_l=-0.7)
    reach = dict(WORK, neck=1.0, head_x=-3.0, curl_r=2.6, curl_l=-0.7)
    belly = BELLY
    out = across((-0.175, -0.520, 1.270), (1.0, -0.03, -0.04), (0, 0.06, 1))
    # the open hand under the lower edge, set back so that the fingertips end before the sticky side
    base = lambda f: tool.palm(f, 100, -115, (0, 0, -1), (-1, 0, 0))                # noqa: E731
    under, _ = fit(rig, "under", [(hold, belly), (reach, out)], lambda f, a, b: turned(base(f), a, b), [(f, a, b) for f in (20, 40, 60) for a in (-6, 0, 6) for b in (5, 15, 25)])
    ready = ToolClip("ready_charge", tool, [WA.Key(0, hold, belly, "grip", under), WA.Key(4, hold, belly, "grip", under)], loop=True)
    aim = ToolClip("aim_charge", tool, [WA.Key(0, reach, out, "grip", under), WA.Key(4, reach, out, "grip", under)], loop=True)

    # onto a wall: pushed straight on from the carry, the handle to his right and a little up. WALL: the wall's face, m in front
    WALL = 0.68
    lay = lambda back, dz=0.0, yaw=0.0: across((-0.180, -(back - 0.019), 1.300 + dz), (1.0, -math.tan(math.radians(yaw)), -0.18), (0.18, 0, 1))      # noqa: E731
    lift = dict(WORK, flex=6.0, hinge=2.0, curl_r=2.6, curl_l=-0.7)
    set_ = dict(lift, flex=12.0, hinge=7.0, pelvis=(0.0, -0.030, -0.030, -4.0, 0.0), curl_l=-1.1)
    push = dict(set_, flex=22.0, hinge=15.0, neck=8.0, pelvis=(0.0, -0.050, -0.034, -4.0, 0.0), clav_l=5.0, clav_r=5.0, curl_l=-1.1)
    mid_ = WA.mix(set_, push, 0.45)                                        # he leans in, comes back a little and leans in again
    # the palm under the lower edge with the fingers along the wall, so that nothing is between the pack and the wall
    face, _ = fit(rig, "edge", [(set_, lay(WALL)), (push, lay(WALL))], lambda f, a, b: turned(tool.palm(f, 138, -120, (0, 0, -1), (-1, 0, 0)), a, b),
                  [(f, a, b) for f in (-10, 20, 50, 70) for a in (-8, 0, 8) for b in (5, 15, 25)])
    off_r = ("frame", lambda r, b: WA.hand_from_socket(r, "r", T3(V((-0.05, 0.13, 0.0))) @ lay(WALL) @ WA.ATTACH.inverted()))
    off_l = ("frame", lambda r, b: WA.hand_from_socket(r, "l", T3(V((0.03, 0.13, -0.02))) @ lay(WALL) @ face[1]))
    wall = ToolClip("stick_charge_wall", tool,
                    [WA.Key(0.0, hold, belly, "grip", under), WA.Key(0.32, lift, lay(0.42, -0.02, 8), "grip", under), WA.Key(0.62, set_, lay(WALL - 0.014, 0.0, 2), "grip", face),
                     WA.Key(0.72, set_, lay(WALL), "grip", face), WA.Key(0.90, push, lay(WALL), "grip", face), WA.Key(1.04, mid_, lay(WALL), "grip", face), WA.Key(1.18, push, lay(WALL), "grip", face),
                     WA.Key(1.30, mid_, lay(WALL), "grip", face), WA.Key(1.62, lift, None, off_r, off_l), WA.Key(2.35, dict(CARRY, curl_r=1.1, curl_l=1.1), None, "hang", "hang")],
                    markers=[("charge_stick", 0.7333)], still=(0.70, 1.30))
    return [ready, aim, wall]


def bend(k, **kw):
    """From the carry (0) to bent down over the front leg, the right shoulder leading (1)."""
    return dict(CARRY, hinge=3.0 + 25.0 * k, flex=8.0 + 36.0 * k, twist=CARRY["twist"] + 14.0 * k, lean=-9.0 * k, neck=2.0 - 8.0 * k, head_x=-8.0 * k, head_z=-8.0 * k,
                curl_r=2.6, curl_l=0.8, clav_r=-4.0 * k, clav_l=2.0 * k, **kw)


def ground_clip(rig, tool, under, drop, knee):
    """Over the crouch's legs. drop: how much further back and down the crouch has the waist than this clip; knee: the front knee."""
    hold = dict(CARRY, flex=5.0, hinge=0.0, clav_r=-3.0, clav_l=-3.0, curl_r=2.6, curl_l=-0.7)
    belly = BELLY

    def lying(x, y, yaw, lean_, up=0.0):                            # the hand's frame with the bomb's middle at x, y, yaw degrees to his left, standing on its front edge by lean_ degrees
        d = V((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0.0))
        c, s_ = math.cos(math.radians(lean_)), math.sin(math.radians(lean_))
        edge = V((x, y, 0.0)) - drop + d * 0.105 + V((0, 0, up))
        return across(edge - (d * c - V((0, 0, s_))) * 0.232 + (V((0, 0, c)) + d * s_) * 0.028, d * c - V((0, 0, s_)), V((-d.y, d.x, 0.0)))      # the thumb to the left of d
    _, spot = fit(rig, "ground", [(bend(1.0), Matrix.Identity(4)), (bend(1.03), Matrix.Identity(4))], lambda *v: lying(*v) @ WA.ATTACH.inverted(),
                  [(x / 100, y / 100, a, t) for x in (-20, -14, -8) for y in (-46, -52, -58, -64) for a in (-30, -10, 10, 30) for t in (8, 16, 24, 32)], side="r")
    on = lambda up, more=0.0: lying(*spot[:3], spot[3] + more, up)   # noqa: E731

    def on_knee(a, tip, back):                                     # the palm down on the thigh just behind the knee, the fingers a degrees to his right
        x, f = V((0, 0, 1)), V((-math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
        m = turned(Matrix((x, f.cross(x), f)).transposed().to_4x4(), tip, 0)
        m.translation = knee - drop + V((0.0, back, 0.105))
        return m
    lean, _ = fit(rig, "knee", [(bend(0.62), Matrix.Identity(4)), (bend(1.03), Matrix.Identity(4))], on_knee, [(a, t, k) for a in range(-40, 61, 20) for t in (-30, -15, 0, 15, 30) for k in (-0.03, 0.0, 0.03)])
    rest = ("frame", lambda r, b: WA.hand_from_socket(r, "l", lean[1]))
    away = ("frame", lambda r, b: WA.hand_from_socket(r, "r", T3(V((-0.03, 0.06, 0.10))) @ on(0.0) @ WA.ATTACH.inverted()))
    clip = ToolClip("stick_charge_ground", tool,
                    [WA.Key(0.0, hold, belly, "grip", under), WA.Key(0.46, bend(0.62), on(0.22, 6), "grip", rest), WA.Key(0.82, bend(1.0), on(0.015, 2), "grip", rest),
                     WA.Key(0.92, bend(1.0), on(0.0), "grip", rest), WA.Key(1.02, bend(1.0), on(0.0), "grip", rest),
                     WA.Key(1.34, bend(0.96), None, away, rest), WA.Key(1.80, dict(bend(0.62), neck=6.0, head_x=4.0), None, "hang", rest), WA.Key(2.10, dict(bend(0.28), neck=6.0), None, "hang", rest),
                     WA.Key(2.60, dict(CARRY, curl_r=1.1, curl_l=1.1), None, "hang", "hang")],
                    markers=[("charge_stick", 0.9333)], still=(0.88, 1.02), meta={"ground": True})
    clip.flat = T3(V((spot[0], spot[1], 0.0))) @ Quaternion(V((0, 0, 1)), math.radians(spot[2])).to_matrix().to_4x4()      # where it lies when he has let go
    clip.drop = drop
    return clip


def crouch_drop(rig):
    """From spine_01 bent down in the held stance to spine_01 over crouch_idle's legs, and the crouch's front knee."""
    low, B = bpy.data.actions["crouch_idle"], rig.data.bones
    A.play(rig, low, low.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    pel, knee = rig.pose.bones["pelvis"].matrix.copy(), rig.pose.bones["calf_l"].head.copy()
    A.stop(rig)
    a = (pel @ B["pelvis"].matrix_local.inverted() @ B["spine_01"].matrix_local).translation
    WA.pose_body(rig, bend(1.0), 0.0)
    return a - rig.pose.bones["spine_01"].matrix.translation, knee


# ------------------------------------------------------------------ pictures
class Props(D.Props):
    """The stowed loadout and the tool in hand; a placed charge stays where the hand left it."""

    def __init__(self, rig, tools):
        super().__init__(rig)
        self.tools = tools
        self.held = {n: WA.append_weapon(n, f"{n}_08l") for n in tools}
        for r in self.held.values():
            WA.show(r, False)

    def set(self, clip, f):
        scene, mk = bpy.context.scene, dict(clip.markers)
        t = mk.get("charge_stick")
        late = t is not None and f / FPS > t + 1e-6
        if late:
            scene.frame_set(int(round(t * FPS)))
            bpy.context.view_layer.update()
        W = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH @ clip.wpn.hold.inverted()
        if late:
            scene.frame_set(f)
            bpy.context.view_layer.update()
            if clip.flat is not None:
                k = HF.ease(0.0, 0.14, f / FPS - t)
                end = clip.flat if self.rig.animation_data.action.name.startswith("look_") else T3(-clip.drop) @ clip.flat
                W = WA.lerp_m(W, end, k)
        self.place(None, f)
        for n, r in self.held.items():
            WA.show(r, n == clip.wpn.wid)
        self.held[clip.wpn.wid].matrix_world = W
        bpy.context.view_layer.update()
        return W

    def reset(self, clip):
        pass


def gltf(m):
    """A root frame (columns left, back, up) as the game reads it: position and quaternion in glTF axes."""
    c = Matrix.Rotation(math.radians(-90), 4, "X")
    g = c @ m @ c.inverted()
    q = g.to_quaternion()
    return {"position": [round(v, 4) for v in g.translation], "quaternion": [round(v, 5) for v in (q.x, q.y, q.z, q.w)]}


def main():
    C.load_stage("08k_pistol_prone")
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
    tools = {n: Tool(n) for n in IDS}
    drop, knee = crouch_drop(rig)
    C.log("crouch drop", [round(c, 3) for c in drop])
    with C.rig_only():
        charges = charge_clips(rig, tools[PACK])
        mend = repair_clips(rig, tools[REPAIR])
        ground = ground_clip(rig, tools[BOMB], charges[0].keys[0].l, drop, knee)
    clips = mend + det_clips(tools[DETONATOR]) + charges + [ground]
    clips = [c for c in clips if not only or c.name in only]
    props = Props(rig, tools)
    report, acts = {"stage": "08l_tools", "pass": PASS, "fps": FPS, "clips": {}}, {}
    for clip in clips:
        frames, miss = [], {"l": 0.0, "r": 0.0}
        with C.rig_only():
            clip.prepare(rig, body)
            for f in range(clip.N + 1):
                clip.pose(rig, f)
                P = rig.pose.bones
                for s, _ in SIDES:
                    T = P[f"ctrl_hand_ik_{s}"].matrix
                    e, a = (P[f"hand_{s}"].matrix.translation - T.translation).length * 1000, WA.qangle(P[f"hand_{s}"].matrix, T)
                    if e > miss[s]:
                        miss[s], miss[f"{s}_at"] = round(e, 1), f
                    miss[f"{s}_deg"] = max(miss.get(f"{s}_deg", 0), round(a))
                frames.append(A.capture(rig, names))
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        meta = {"pairedWith": clip.wpn.id}
        if "charge_stick" in dict(clip.markers):
            A.play(rig, act, slot)
            bpy.context.scene.frame_set(int(round(dict(clip.markers)["charge_stick"] * FPS)))
            bpy.context.view_layer.update()
            at = props.set(clip, bpy.context.scene.frame_current)
            meta["placed"] = gltf(clip.flat if clip.flat is not None else at)      # contract section 6
            A.stop(rig)
        out = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        out.update(hand_target_miss_mm=miss, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=meta)
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("markers", "additive", "loop")}))
    hold = lambda n, cl: {"with": f"weapon.{n}", "versions": "^" + tools[n].version, "slot": "tool", "handSocket": "socket_hand_r",      # noqa: E731
                          **({"handNode": "hand"} if tools[n].slot == "charge" else {}), "clips": cl, "offset": None}
    report["pairings"] = [hold(REPAIR, ["ready_repair", "aim_repair", "use_repair"]), hold(DETONATOR, ["ready_detonator", "press_detonator"]),
                          hold(PACK, ["ready_charge", "aim_charge", "stick_charge_wall"]), hold(BOMB, ["ready_charge", "aim_charge", "stick_charge_ground"])]
    path = C.RENDERS / "08l_tools_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        prev["pairings"] = report["pairings"]
        report = prev
    C.write_report("08l_tools_report", report)
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        o.hide_render = True
    if not only:
        C.save_stage("08l_tools")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    J.PASS = PASS
    for name, (clip, act, slot) in acts.items():
        fr_ = [0] if clip.loop and name != "use_repair" else [0, 15, 30, 45, 60, 75] if clip.loop else sorted({int(round(k.t * FPS)) for k in clip.keys})
        if os.environ.get("LOOK"):                                         # quick strips while iterating, SPAN=0.95,1.45 for a close look
            a = J.crouched(rig, names, clip, act, slot) if clip.meta.get("ground") else (act, slot)
            for view in os.environ["LOOK"].split(","):
                J.strip(rig, *a, props, clip, fr_, view, (440, 440), tuple(map(float, os.environ["SPAN"].split(","))) if os.environ.get("SPAN") else (-0.05, 1.55) if clip.meta.get("ground") else (0.6, 1.95), target_y=-0.25, tail="_look")
            continue
        for view in os.environ.get("VIEWS", "three_quarter_r,front,right").split(","):
            J.strip(rig, act, slot, props, clip, fr_, view, (420, 620), (-0.05, 2.0))
            if os.environ.get("CLOSE"):
                J.strip(rig, act, slot, props, clip, fr_, view, (620, 620), (0.90, 1.50), target_y=-0.3, tail="_close")
        J.strip(rig, *J.crouched(rig, names, clip, act, slot), props, clip, fr_, "three_quarter_r", (420, 560), (-0.05, 1.55), tail="_crouch")


if __name__ == "__main__":
    main()
