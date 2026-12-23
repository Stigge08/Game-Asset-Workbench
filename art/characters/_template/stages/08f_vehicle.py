"""Stage 08f: getting into, sitting in and getting out of a vehicle (asset contract, section 3 "Vehicle clips").

    npm run char -- <character> --stage 08f
    NO_RENDER=1 ...   skip the review renders;  ONLY=vehicle_enter_driver ...   build only these (does not save)
    VEHICLES=<folder with the vehicle assets>   default art/vehicles; without the vehicle the clips are
    built from the contact points in the body class and the collision check and renders are skipped

Loads 08e_locomotion and adds, for each vehicle class in the body class's `vehicles`:

- vehicle_enter_driver: from idle beside the door, facing the vehicle. The left hand opens the door by the
  outer handle, he steps in behind it, takes the inner pull with the left hand and the wheel with the
  right, goes up on the step, right leg in first, sits, brings the left leg in and pulls the door shut.
- vehicle_drive: seated loop, hands on the wheel (the game adds steering).
- vehicle_exit_driver: shoves the door open, left foot onto the step, turns out, drops to the ground,
  gets clear of the door and throws it shut behind him; ends in idle facing away from the vehicle.

Everything is posed in the vehicle's own space (forward, up, left from the ground at the wheelbase
centre), so hands and feet stay on the vehicle's contact points, then written in the character's root
frame. A hand or a foot holds in the space of what it touches: the world (vehicle), the door, which turns,
or the chest. The door's angle over time is exported with the clip (`vehicle.doorTrack`): the
game turns the door with it, so the hand never leaves the handle.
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
import numpy as np  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as C  # noqa: E402
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D8 = importlib.import_module("08d_motion")

PASS = "08f-1"
FPS = 30
SIDES = A.SIDES
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
VEHICLES = Path(os.environ.get("VEHICLES", C.REPO / "art" / "vehicles"))


def V(f, u, l):
    """(forward, up, left) of the vehicle to Blender axes."""
    return Vector((l, -f, u))


def rot_z(deg):
    return Quaternion(Z, math.radians(deg))


def place(pos, heading):
    return Matrix.Translation(pos) @ rot_z(heading).to_matrix().to_4x4()


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def palm(side, at, fingers, thumb):
    """socket_hand_<side> with the grip centre at `at`: fingers along `fingers`, the thumb side toward
    `thumb` (socket axes: X palm, Y index finger, Z fingers; the left palm looks along -X)."""
    z = fingers.normalized()
    y = (thumb - z * thumb.dot(z)).normalized()
    m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    m.translation = at
    return m


# ------------------------------------------------------------------ the vehicle
class Vehicle:
    """Contact points of a vehicle class (body class `vehicles`), and its model when it is in the repo."""

    def __init__(self, spec):
        self.spec = spec
        g = lambda k: V(*spec[k])                                     # noqa: E731
        self.hinge, self.handle, self.pull, self.edge = g("hinge"), g("handle"), g("pull"), g("doorEdge")
        self.step, self.seat = g("step"), g("seat")
        self.wheel, self.axis, self.rim = g("wheel"), V(spec["column"][0], spec["column"][1], 0.0).normalized(), spec["rimRadius"]
        self.floor = spec["floor"]

    def door(self, deg):
        """The door's transform when it stands `deg` open (left-hand door)."""
        return Matrix.Translation(self.hinge) @ rot_z(-deg).to_matrix().to_4x4() @ Matrix.Translation(-self.hinge)

    def on_wheel(self, side, clock):
        """Hand wrapped over the rim; clock: degrees above level on the hand's own side (90 = top)."""
        k = 1 if side == "l" else -1
        a = math.radians(clock)
        up = X.cross(self.axis)
        up = up if up.z > 0 else -up
        radial = X * (k * math.cos(a)) + up * math.sin(a)
        tangent = up * math.cos(a) - X * (k * math.sin(a))
        return palm(side, self.wheel + radial * (self.rim + 0.012) + self.axis * 0.012, -self.axis * 0.80 - radial * 0.45 + up * 0.15, tangent)


# ------------------------------------------------------------------ posing
def foot_at(s, pivot, at, pitch=0.0, heading=0.0):
    """Foot key: the ball's place, pitch (toe up +) and heading. pivot "heel" gives the heel's place."""
    F = A.FEET[s]
    if pivot == "heel":
        m = F.matrix(F.heel, at, pitch, heading)
        at = (m @ F.M0.inverted()) @ F.ball
    return (at.x, at.y, at.z, pitch, heading)


class Key:
    """t, body parameters, feet {side: foot_at(...)}, hands {side: (space, socket frame in that space)}."""

    def __init__(self, t, body, feet, hands):
        self.t, self.body, self.feet, self.hands = t, body, feet, hands


SURFACES = [0.0]                       # heights the feet stand on; the step and the cab floor are added in main


class Clip:
    def __init__(self, name, keys, root, door=None, slams=(), loop=False, markers=(), meta=None, holds=()):
        self.holds = holds                    # (hand, contact point, from, to): the hand stays on it
        self.name, self.keys, self.root, self.loop = name, keys, root, loop
        self.door_keys, self.slams = door or [(0.0, 0.0), (keys[-1].t, 0.0)], slams
        self.markers, self.meta = list(markers), meta or {}
        self.additive, self.fixture, self.floor_from = False, None, None
        self.N = int(round(keys[-1].t * FPS))
        self.start = root                     # root while the clip plays; `root` is where the checks and renders have the ground
        self.ts = [k.t for k in keys]

    def door(self, t):
        """Door angle at t. A slam runs into the latch at speed instead of easing to a stop."""
        for t0, t1, a, *power in self.slams:
            if t0 <= t <= t1:
                return a * (1.0 - ((t - t0) / (t1 - t0)) ** (power[0] if power else 1.9))
        ts, vs = zip(*self.door_keys)
        if t >= ts[-1]:
            return vs[-1]
        return MC.value(ts, vs, t, MC.segment(ts, t))

    def spaces(self, rig, veh, t):
        return {"world": Matrix.Identity(4), "door": veh.door(self.door(t)), "chest": chest(rig)}

    def hand(self, rig, veh, s, t, i):
        ks, sp = self.keys, self.spaces(rig, veh, t)
        a, b = ks[i].hands[s], ks[i + 1].hands[s]
        if a[0] == b[0]:
            mats = [k.hands[s][1] if k.hands[s][0] == a[0] else None for k in ks]
            return sp[a[0]] @ MC.frame(self.ts, mats, t, i)
        u = smooth((t - ks[i].t) / (ks[i + 1].t - ks[i].t))
        la, qa, _ = (sp[a[0]] @ a[1]).decompose()
        lb, qb, _ = (sp[b[0]] @ b[1]).decompose()
        return Matrix.LocRotScale(la.lerp(lb, u), qa.slerp(qb, u), None)

    def pose(self, rig, veh, f):
        t = min(f / FPS, self.ts[-1])
        i = MC.segment(self.ts, t)
        body = MC.params(self.ts, [k.body for k in self.keys], t, i, loop=self.loop)
        feet = {s: MC.tuple_track(self.ts, [k.feet[s] for k in self.keys], t, i, loop=self.loop) for s, _ in SIDES}
        pose_trunk(rig, body, feet)
        hands = {s: self.hand(rig, veh, s, t, i) for s, _ in SIDES}
        pose_arms(rig, body, hands)
        return hands


def chest(rig):
    return rig.pose.bones["spine_03"].matrix @ rig.data.bones["spine_03"].matrix_local.inverted()


def pose_trunk(rig, b, feet):
    R.reset_pose(rig)
    P, B = rig.pose.bones, rig.data.bones
    contact = {}
    for s, _ in SIDES:
        x, y, z, pitch, heading = feet[s]
        P[f"ctrl_foot_ik_{s}"].matrix = A.FEET[s].matrix(A.FEET[s].ball, Vector((x, y, z)), pitch, heading)
        under = min((z - A.FEET[s].ball.z - h for h in SURFACES if z - A.FEET[s].ball.z > h - 0.03), default=1.0)
        contact[s] = under < 0.03
        if pitch < 0.0 and under < 0.10:                            # heel up with the ball on the ground, step or floor: the toes stay flat
            R.rotate(rig, f"ball_{s}", -X, min(-pitch, 60.0) * (1.0 - smooth(under / 0.10)))
    q = rot_z(b["yaw"]) @ Quaternion(Y, math.radians(b["roll"])) @ Quaternion(X, math.radians(b["pitch"]))
    hips = (B["thigh_l"].head_local + B["thigh_r"].head_local) / 2
    P["pelvis"].matrix = Matrix.Translation(Vector(b["hip"])) @ q.to_matrix().to_4x4() @ Matrix.Translation(-hips) @ B["pelvis"].matrix_local
    for n, k in (("spine_01", 0.3), ("spine_02", 0.35), ("spine_03", 0.35)):
        R.rotate(rig, n, Z, b["twist"] * k)
        R.rotate(rig, n, X, b["flex"] * k)
        R.rotate(rig, n, Y, b["lean"] * k)
    for s, sx in SIDES:
        R.rotate(rig, f"clavicle_{s}", -sx * Y, b[f"clav_{s}"])
        R.rotate(rig, f"clavicle_{s}", -sx * Z, b[f"pro_{s}"])       # + brings the shoulder forward
    R.rotate(rig, "neck_01", X, b["neck"])
    R.rotate(rig, "neck_01", Y, b["neck_y"])
    R.rotate(rig, "neck_01", Z, b["neck_z"])
    R.rotate(rig, "head", X, b["head_x"])
    R.rotate(rig, "head", Y, b["head_y"])
    R.rotate(rig, "head", Z, b["head_z"])
    bpy.context.view_layer.update()
    D8.place_poles(rig)
    D8.guard_ankles(rig, contact)                                    # a heel lifts when the shank leans past the ankle's range


def pose_arms(rig, b, hands, fingers=True):
    P = rig.pose.bones
    C3 = chest(rig).to_3x3()
    for s, sx in SIDES:
        A.arm_swing(rig, s, 0.0, 30.0)
        if fingers:
            WA.grip_hand(rig, s, b[f"curl_{s}"])
        px, py, pz = b[f"pole_{s}"]
        P[f"ctrl_elbow_pole_{s}"].matrix = Matrix.Translation(P[f"upperarm_{s}"].head + C3 @ Vector((sx * px, py, pz)))
        rig[f"ik_arm_{s}"] = 1.0
        P[f"ctrl_hand_ik_{s}"].matrix = WA.hand_from_socket(rig, s, hands[s])
    bpy.context.view_layer.update()


def idle_key(rig, root):
    """idle's first pose as a key, standing at `root`: body parameters, feet and the hands' hang."""
    M.PIVOT = Vector()
    M.pose(rig, M.STAND, M.idle_feet())
    P, B = rig.pose.bones, rig.data.bones
    st = M.STAND
    heading = math.degrees(root.to_euler().z)
    hip = root @ ((P["thigh_l"].head + P["thigh_r"].head) / 2)
    body = {"hip": tuple(hip), "yaw": heading + st["pelvis"][3], "pitch": st["hinge"], "roll": st["pelvis"][4],
            "twist": st["twist"], "flex": st["flex"], "lean": st["lean"], "neck": st["neck"], "neck_y": st["neck_y"], "neck_z": 0.0,
            "head_x": st["head_x"], "head_y": st["head_y"], "head_z": st["head_z"], "curl_l": 1.1, "curl_r": 1.1,
            "clav_l": st["clav_l"], "clav_r": st["clav_r"], "pro_l": 0.0, "pro_r": 0.0}
    feet, hands = {}, {}
    Ci = chest(rig).inverted()
    for s, sx in SIDES:
        x, y, z, *_ = A.FEET[s].ball
        dx, dy, yaw, lift, pitch, _ = M.idle_feet()[s][1]
        p = root @ Vector((x + sx * dx, y + dy, z + lift))
        feet[s] = (p.x, p.y, p.z, pitch, heading + sx * yaw)
        hands[s] = ("chest", Ci @ P[f"socket_hand_{s}"].matrix)
        sh, el, wr = P[f"upperarm_{s}"].head, P[f"lowerarm_{s}"].head, P[f"hand_{s}"].head
        a = (wr - sh).normalized()
        d = el - sh
        d = (d - a * d.dot(a)).normalized() * 0.6 + (wr - sh) * 0.5   # straight out from the elbow
        d = Ci.to_3x3() @ d
        body[f"pole_{s}"] = (sx * d.x, d.y, d.z)
    return body, feet, hands


def with_(b, **kw):
    out = dict(b)
    for k, v in kw.items():
        assert k in out, k
        out[k] = v
    return out


# ------------------------------------------------------------------ clips
ELBOW = (0.35, 0.25, -0.55)       # default elbow direction from the shoulder, chest space: out, back, down


SEATED = {}                           # corrections of the seated pose (arms only), shared by the three clips


def seated(veh, idle):
    b, feet, hands = seated_raw(veh, idle)
    return adjusted(Key(0.0, b, feet, hands), SEATED)


def seated_raw(veh, idle):
    b = dict(idle, hip=tuple(veh.seat), yaw=0.0, pitch=-20.0, roll=0.0, twist=0.0, flex=13.0, lean=0.0, neck=7.0, neck_y=0.0, neck_z=0.0,
             head_x=1.0, head_y=0.0, head_z=0.0, clav_l=2.0, clav_r=2.0, pro_l=8.0, pro_r=8.0, curl_l=2.7, curl_r=2.7,
             pole_l=ELBOW, pole_r=ELBOW)
    p = veh.spec["feet"]
    feet = {"r": foot_at("r", "heel", V(*p["throttle"]), 30.0, 0.0), "l": foot_at("l", "heel", V(*p["rest"]), 6.0, 8.0)}
    hands = {s: ("world", veh.on_wheel(s, 20)) for s, _ in SIDES}
    return b, feet, hands


def enter(rig, veh):
    s = veh.spec
    root = place(V(*s["enterFrom"]), -90.0)
    b0, f0, h0 = idle_key(rig, root)
    hs = b0["hip"][2]
    seat, seat_f, seat_h = seated(veh, b0)
    fing = Vector((-1.0, 0.0, -0.35))                                # left hand over the outer handle, thumb to the rear
    handle = ("door", palm("l", veh.handle + V(0.0, 0.004, 0.012), fing, Y))
    pull = ("door", palm("l", veh.pull, Vector((0.80, -0.30, -0.50)), Vector((0.2, -1.0, 0.1))))
    near = lambda h, off: (h[0], Matrix.Translation(off) @ h[1], "near")      # noqa: E731
    hang = h0
    rim_in = ("world", veh.on_wheel("r", 58))
    G = lambda f, l, p=0.0, hd=-90.0, u=0.0: foot_at("l", "ball", V(f, u + A.FEET["l"].ball.z, l), p, hd)   # noqa: E731
    b = lambda **kw: with_(b0, **kw)                                 # noqa: E731
    f_, l_ = s["enterFrom"][0], s["enterFrom"][2]
    step = foot_at("l", "ball", veh.step + V(0.02, A.FEET["l"].ball.z, 0.045), 0.0, -30.0)
    keys = [
        Key(0.00, b0, f0, h0),
        # a short step in: the hand goes out for the handle as the left foot lands
        Key(0.22, b(hip=tuple(V(f_ + 0.03, hs - 0.02, l_ - 0.05)), yaw=-90.0, flex=9.0, lean=3.0, roll=-3.0, head_z=16.0, head_x=8.0, clav_l=2.0, pro_l=5.0,
                    curl_l=0.7, pole_l=ELBOW), {"r": f0["r"], "l": G(f_ + 0.17, l_ - 0.16, -14.0, -86.0, 0.09)},
            {"r": h0["r"], "l": near(handle, Vector((0.22, 0.05, -0.12)))}),
        Key(0.45, b(hip=tuple(V(f_ + 0.07, hs - 0.045, l_ - 0.13)), yaw=-88.0, pitch=4.0, flex=13.0, lean=-1.0, roll=2.0, head_z=16.0, head_x=12.0, clav_l=4.0, pro_l=14.0,
                    curl_l=1.0, pole_l=ELBOW), {"r": f0["r"], "l": G(f_ + 0.17, l_ - 0.29, 0.0, -84.0)},
            {"r": h0["r"], "l": near(handle, Vector((0.015, 0.0, 0.03)))}),
        Key(0.56, b(hip=tuple(V(f_ + 0.07, hs - 0.055, l_ - 0.12)), yaw=-87.0, pitch=4.0, flex=13.0, lean=-1.0, roll=2.0, head_z=15.0, head_x=12.0, clav_l=3.0, pro_l=14.0,
                    curl_l=2.8, pole_l=ELBOW), {"r": f0["r"], "l": G(f_ + 0.17, l_ - 0.29, 0.0, -84.0)}, {"r": h0["r"], "l": handle}),
        # he leans back on the arm, the seal lets go and the door comes
        Key(0.80, b(hip=tuple(V(f_ + 0.00, hs - 0.085, l_ + 0.06)), yaw=-90.0, pitch=-3.0, flex=6.0, twist=8.0, lean=0.0, roll=0.0, head_z=14.0, head_x=10.0, clav_l=-1.0, pro_l=6.0,
                    curl_l=2.8, pole_l=ELBOW), {"r": f0["r"], "l": G(f_ + 0.17, l_ - 0.29, 0.0, -84.0)}, {"r": h0["r"], "l": handle}),
        Key(1.06, b(hip=tuple(V(f_ + 0.01, hs - 0.070, l_ + 0.05)), yaw=-74.0, pitch=2.0, flex=7.0, twist=16.0, lean=-2.0, roll=-2.0, head_z=8.0, head_x=6.0, clav_l=0.0, pro_l=4.0,
                    curl_l=2.6, pole_l=ELBOW), {"r": f0["r"], "l": G(f_ + 0.17, l_ - 0.29, -8.0, -78.0)}, {"r": hang["r"], "l": handle}),
        Key(1.24, b(hip=tuple(V(f_ + 0.10, hs - 0.050, l_ - 0.02)), yaw=-66.0, pitch=4.0, flex=9.0, twist=10.0, lean=0.0, roll=2.0, head_z=-6.0, head_x=8.0, clav_l=2.0, pro_l=8.0,
                    curl_l=1.2, pole_l=ELBOW), {"r": G(f_ + 0.12, l_ - 0.02, -30.0, -72.0, 0.13), "l": G(f_ + 0.17, l_ - 0.29, -6.0, -78.0)}, {"r": hang["r"], "l": handle}),
        # round the edge of the door, the hand changes to the inner pull
        Key(1.48, b(hip=tuple(V(-0.10, hs - 0.055, 1.52)), yaw=-62.0, pitch=8.0, flex=12.0, twist=6.0, lean=0.0, roll=-3.0, head_z=-6.0, head_x=8.0, clav_l=3.0, pro_l=10.0,
                    curl_l=0.8, curl_r=0.9, pole_l=ELBOW, pole_r=ELBOW), {"r": G(0.02, 1.42, 4.0, -62.0, 0.01), "l": G(f_ + 0.17, l_ - 0.29, -34.0, -74.0)},
            {"r": near(rim_in, Vector((0.40, 0.18, -0.10))), "l": near(pull, Vector((-0.06, 0.16, 0.05)))}),
        Key(1.66, b(hip=tuple(V(0.02, hs - 0.070, 1.41)), yaw=-58.0, pitch=12.0, flex=16.0, twist=6.0, lean=0.0, roll=-3.0, head_z=-4.0, head_x=4.0, clav_l=3.0, pro_l=10.0,
                    curl_l=2.6, curl_r=0.9, pole_l=ELBOW, pole_r=ELBOW), {"r": G(0.02, 1.42, 0.0, -62.0), "l": G(0.10, 1.32, -24.0, -60.0, 0.36)},
            {"r": near(rim_in, Vector((0.16, 0.06, 0.03))), "l": pull}),
        # foot on the step, wheel in the right hand
        Key(1.90, b(hip=tuple(V(0.09, hs - 0.080, 1.30)), yaw=-54.0, pitch=18.0, flex=22.0, twist=4.0, lean=0.0, roll=0.0, head_z=-2.0, head_x=-6.0, clav_l=2.0, pro_l=8.0, pro_r=12.0,
                    curl_l=2.6, curl_r=2.6, pole_l=ELBOW, pole_r=ELBOW), {"r": G(0.02, 1.42, -6.0, -62.0), "l": step}, {"r": rim_in, "l": pull}),
        # up: the arms pull, the left leg drives, the head goes in under the roof
        Key(2.20, b(hip=tuple(V(0.06, 1.050, 1.10)), yaw=-52.0, pitch=26.0, flex=26.0, twist=2.0, lean=2.0, roll=4.0, head_z=4.0, neck=0.0, head_x=-8.0, clav_l=2.0, pro_l=6.0, pro_r=8.0,
                    curl_l=2.6, curl_r=2.7, pole_l=ELBOW, pole_r=ELBOW), {"r": G(0.05, 1.36, -40.0, -58.0, 0.16), "l": step}, {"r": rim_in, "l": pull}),
        Key(2.46, b(hip=tuple(V(0.00, 1.110, 0.88)), yaw=-44.0, pitch=20.0, flex=30.0, twist=0.0, lean=2.0, roll=6.0, head_z=8.0, neck=0.0, head_x=-6.0, clav_l=2.0, pro_l=4.0, pro_r=6.0,
                    curl_l=2.6, curl_r=2.7, pole_l=ELBOW, pole_r=ELBOW), {"r": foot_at("r", "ball", V(0.50, 0.81, 0.74), -10.0, -34.0), "l": step}, {"r": rim_in, "l": pull}),
        Key(2.74, b(hip=tuple(V(-0.06, 1.050, 0.66)), yaw=-16.0, pitch=2.0, flex=30.0, twist=-4.0, lean=2.0, roll=4.0, head_z=8.0, neck=2.0, head_x=-2.0, clav_l=2.0, pro_l=8.0, pro_r=6.0,
                    curl_l=2.6, curl_r=2.7, pole_l=ELBOW, pole_r=ELBOW), {"r": foot_at("r", "ball", V(0.70, 0.78, 0.45), 8.0, -8.0), "l": step}, {"r": rim_in, "l": pull}),
        # down onto the seat, the springs give, he hangs out after the door
        Key(2.98, b(hip=tuple(V(-0.09, 0.930, 0.53)), yaw=2.0, pitch=-10.0, flex=24.0, twist=6.0, lean=10.0, roll=3.0, head_z=16.0, neck=4.0, head_x=4.0, clav_l=2.0, pro_l=14.0, pro_r=8.0,
                    curl_l=2.6, curl_r=2.7, pole_l=ELBOW, pole_r=ELBOW), {"r": seat_f["r"], "l": foot_at("l", "ball", veh.step + V(0.02, A.FEET["l"].ball.z, 0.045), -14.0, -20.0)}, {"r": rim_in, "l": pull}),
        Key(3.24, b(hip=tuple(V(-0.10, 0.955, 0.51)), yaw=6.0, pitch=-14.0, flex=20.0, twist=8.0, lean=14.0, roll=2.0, head_z=18.0, neck=4.0, head_x=6.0, clav_l=2.0, pro_l=16.0, pro_r=8.0,
                    curl_l=2.6, curl_r=2.7, pole_l=ELBOW, pole_r=ELBOW), {"r": seat_f["r"], "l": foot_at("l", "ball", V(0.54, 0.80, 0.80), 4.0, 6.0)}, {"r": rim_in, "l": pull}),
        Key(3.46, b(hip=tuple(V(-0.10, 0.950, 0.50)), yaw=3.0, pitch=-16.0, flex=18.0, twist=6.0, lean=10.0, roll=0.0, head_z=14.0, neck=5.0, head_x=5.0, clav_l=2.0, pro_l=12.0, pro_r=8.0,
                    curl_l=2.7, curl_r=2.7, pole_l=ELBOW, pole_r=ELBOW), {"r": seat_f["r"], "l": seat_f["l"]}, {"r": rim_in, "l": pull}),
        # the pull: shoulder and back, and the thump of the door goes through him
        Key(3.76, b(hip=tuple(V(-0.10, 0.950, 0.50)), yaw=-2.0, pitch=-20.0, flex=12.0, twist=-4.0, lean=-3.0, roll=0.0, head_z=6.0, neck=6.0, head_x=3.0, clav_l=4.0, pro_l=2.0, pro_r=8.0,
                    curl_l=2.8, curl_r=2.7, pole_l=(0.30, 0.45, -0.45), pole_r=ELBOW), {"r": seat_f["r"], "l": seat_f["l"]}, {"r": rim_in, "l": pull}),
        Key(3.90, with_(seat, pitch=-20.0, flex=15.0, twist=1.0, lean=1.5, head_x=4.0, head_z=2.0, curl_l=2.0, pole_l=(0.30, 0.40, -0.50)), seat_f, {"r": rim_in, "l": pull}),
        Key(4.14, with_(seat, flex=12.0, twist=1.0, clav_l=3.0, curl_l=1.2, curl_r=1.6), seat_f,
            {"r": ("world", Matrix.Translation(Vector((0.0, 0.02, 0.02))) @ veh.on_wheel("r", 52)), "l": near(seat_h["l"], Vector((0.03, 0.06, 0.01)))}),
        Key(4.34, with_(seat, flex=13.6), seat_f, seat_h),
        Key(4.60, seat, seat_f, seat_h),
    ]
    T = keys[-1].t
    door = [(0.0, 0.0), (0.60, 0.0), (0.80, 10.0), (1.06, 46.0), (1.24, 61.0), (1.48, 65.0), (1.66, 63.0), (2.20, 58.0), (2.74, 46.0), (2.98, 43.0), (3.42, 41.0), (3.44, 41.0), (3.76, 0.0), (T, 0.0)]
    slams = [(3.44, 3.76, 41.0)]
    return Clip("vehicle_enter_driver", keys, root, door, slams,
                holds=[("l", "handle", 0.56, 1.24), ("l", "pull", 1.66, 3.90), ("r", "wheel", 1.90, 3.90)],
                markers=[("hand_l_door", 0.56), ("door_open", 0.62), ("foot_l_step", 1.90), ("gear_stow", 2.20), ("seat_down", 2.98), ("door_latch", 3.76), ("hands_wheel", 4.34)])


def drive(rig, veh, idle):
    seat, feet, hands = seated(veh, idle)
    T = 4.0
    keys = []
    for i in range(9):                                               # breathing, the road through the seat, small looks
        w = 2 * math.pi * i / 8
        br = math.sin(2 * w)
        x, y, z = seat["hip"]
        keys.append(Key(T * i / 8, with_(seat, hip=(x, y, z + 0.0015 * math.sin(3 * w)), flex=13.0 - 0.9 * br, clav_l=2.0 + 0.7 * br, clav_r=2.0 + 0.7 * br,
                                         head_z=2.5 * math.sin(w), head_x=1.0 + 0.6 * math.sin(2 * w + 0.6) - 0.6 * math.sin(0.6), twist=0.5 * math.sin(w)), feet, hands))
    return Clip("vehicle_drive", keys, place(veh.seat, 0.0), loop=True)


def leave(rig, veh):
    s = veh.spec
    root = place(V(*s["exitTo"]), 90.0)
    b1, f1, h1 = idle_key(rig, root)
    hs = b1["hip"][2]
    seat, seat_f, seat_h = seated(veh, b1)
    b = lambda **kw: with_(b1, **kw)                                 # noqa: E731
    near = lambda h, off: (h[0], Matrix.Translation(off) @ h[1], "near")      # noqa: E731
    pull = ("door", palm("l", veh.pull, Vector((0.80, -0.30, -0.50)), Vector((0.2, -1.0, 0.1))))
    push = ("door", palm("l", veh.pull + V(0.0, 0.10, -0.025), Vector((0.06, -0.55, 0.80)), Vector((0.0, -0.8, -0.6))))   # open palm on the door card
    rim_in = ("world", veh.on_wheel("r", 58))
    brace = ("door", palm("r", veh.pull, Vector((0.80, 0.10, -0.50)), Vector((0.1, 1.0, 0.1))))      # palm down: the open door takes some of his weight on the way down
    edge = ("door", palm("r", veh.edge + V(-0.055, 0.0, 0.030), Vector((-0.25, -0.95, 0.20)), Vector((0.0, 0.2, 1.0))))     # fingers round the rear edge, onto the outside of the door
    bz = A.FEET["l"].ball.z
    G = lambda f, l, p=0.0, hd=90.0, u=0.0: foot_at("l", "ball", V(f, u + bz, l), p, hd)   # noqa: E731
    step = foot_at("l", "ball", veh.step + V(-0.02, bz, 0.045), 0.0, 40.0)
    fr, fl = f1["r"], f1["l"]
    e_, k_ = s["exitTo"][0], s["exitTo"][2]
    keys = [
        Key(0.00, seat, seat_f, seat_h),
        Key(0.24, with_(seat, yaw=4.0, flex=15.0, twist=8.0, lean=3.0, head_z=26.0, neck_z=8.0, head_x=5.0, curl_l=1.0, pro_l=10.0), seat_f,
            {"r": ("world", veh.on_wheel("r", 44)), "l": near(pull, Vector((-0.06, 0.04, 0.05)))}),
        Key(0.40, with_(seat, yaw=6.0, flex=15.0, twist=10.0, lean=2.0, head_z=26.0, neck_z=8.0, head_x=6.0, curl_l=2.6, pro_l=8.0, pole_l=(0.30, 0.40, -0.50)), seat_f,
            {"r": rim_in, "l": pull}),
        # shoulder behind the arm: the door flies
        Key(0.62, with_(seat, hip=tuple(V(-0.09, 0.955, 0.52)), yaw=14.0, pitch=-14.0, flex=20.0, twist=16.0, lean=12.0, head_z=20.0, neck_z=6.0, head_x=4.0, curl_l=0.8, pro_l=16.0),
            {"r": seat_f["r"], "l": foot_at("l", "ball", V(0.52, 0.80, 0.84), 4.0, 22.0)}, {"r": rim_in, "l": push}),
        Key(0.84, with_(seat, hip=tuple(V(-0.05, 0.965, 0.59)), yaw=26.0, pitch=-4.0, flex=26.0, twist=14.0, lean=12.0, head_z=16.0, neck_z=4.0, head_x=2.0, curl_l=0.6, pro_l=16.0),
            {"r": seat_f["r"], "l": foot_at("l", "ball", V(0.38, 0.74, 1.02), -8.0, 42.0)}, {"r": rim_in, "l": push}),
        Key(1.02, with_(seat, hip=tuple(V(0.00, 0.985, 0.70)), yaw=36.0, pitch=8.0, flex=28.0, twist=10.0, lean=4.0, head_z=12.0, neck_z=2.0, head_x=-2.0, curl_l=1.2, pro_l=8.0),
            {"r": seat_f["r"], "l": step}, {"r": rim_in, "l": near(push, Vector((-0.12, 0.06, 0.02)))}),
        # out from under the roof on the left leg, the right leg follows over the sill
        Key(1.26, with_(seat, hip=tuple(V(0.06, 1.060, 0.94)), yaw=46.0, pitch=17.0, flex=23.0, twist=0.0, lean=2.0, roll=-3.0, head_z=8.0, neck=2.0, head_x=-6.0, curl_l=1.3, curl_r=2.4, pro_l=2.0,
                        pole_l=ELBOW), {"r": foot_at("r", "ball", V(0.46, 0.86, 0.66), -6.0, 34.0), "l": step}, {"r": rim_in, "l": h1["l"]}),
        Key(1.48, b(hip=tuple(V(0.08, 1.060, 1.17)), yaw=56.0, pitch=13.0, flex=17.0, twist=-2.0, lean=0.0, roll=-5.0, head_z=6.0, neck=4.0, head_x=0.0, curl_r=2.4, pro_r=10.0, pole_l=ELBOW, pole_r=ELBOW),
            {"r": foot_at("r", "ball", V(0.26, 0.76, 1.16), -14.0, 52.0), "l": step}, {"r": brace, "l": near(h1["l"], Vector((0.10, -0.10, 0.10)))}),
        # the drop: he lands on the right leg and it takes the weight
        Key(1.70, b(hip=tuple(V(0.02, hs - 0.030, 1.42)), yaw=64.0, pitch=8.0, flex=12.0, twist=-4.0, lean=0.0, roll=-2.0, head_z=4.0, neck=4.0, head_x=4.0, curl_r=2.6, pro_r=8.0, pole_l=ELBOW, pole_r=ELBOW),
            {"r": G(0.02, 1.52, -12.0, 64.0, 0.02), "l": foot_at("l", "ball", veh.step + V(-0.10, bz + 0.12, 0.20), -34.0, 58.0)}, {"r": brace, "l": near(h1["l"], Vector((0.12, -0.06, 0.12)))}),
        Key(1.84, b(hip=tuple(V(0.00, hs - 0.150, 1.52)), yaw=66.0, pitch=16.0, flex=19.0, twist=-2.0, lean=0.0, roll=2.0, head_z=4.0, neck=2.0, head_x=8.0, curl_r=2.6, pro_r=8.0, pole_l=ELBOW, pole_r=ELBOW),
            {"r": G(0.02, 1.52, 0.0, 64.0), "l": G(0.12, 1.36, -30.0, 60.0, 0.34)}, {"r": brace, "l": near(h1["l"], Vector((0.06, -0.02, 0.05)))}),
        # lets go: the hand comes off the card before it goes round the edge
        Key(1.97, b(hip=tuple(V(-0.06, hs - 0.115, 1.63)), yaw=66.0, pitch=12.0, flex=15.5, twist=-8.0, lean=0.0, roll=0.0, head_z=-5.0, neck=2.0, head_x=6.0, curl_r=1.2, clav_r=2.0, pro_r=8.0, pole_l=ELBOW, pole_r=ELBOW),
            {"r": G(0.02, 1.52, -6.0, 65.0), "l": G(-0.03, 1.66, -14.0, 69.0, 0.17)}, {"r": near(brace, Vector((-0.20, 0.22, 0.05))), "l": h1["l"]}),
        Key(2.10, b(hip=tuple(V(-0.14, hs - 0.070, 1.74)), yaw=66.0, pitch=8.0, flex=12.0, twist=-14.0, lean=0.0, roll=-2.0, head_z=-14.0, neck=2.0, head_x=4.0, curl_r=0.6, clav_r=3.0, pro_r=8.0, pole_l=ELBOW, pole_r=ELBOW),
            {"r": G(0.02, 1.52, -16.0, 66.0), "l": G(-0.20, 1.98, 6.0, 78.0, 0.01)}, {"r": near(edge, Vector((0.03, 0.15, 0.03))), "l": h1["l"]}),
        # past the edge of the door: the right hand throws it shut behind him
        Key(2.32, b(hip=tuple(V(-0.24, hs - 0.055, 1.90)), yaw=62.0, pitch=5.0, flex=9.0, twist=-20.0, lean=0.0, roll=2.0, head_z=-20.0, neck=2.0, head_x=4.0, curl_r=0.5, clav_r=3.0, pro_r=14.0, pole_l=ELBOW, pole_r=ELBOW),
            {"r": G(-0.10, 1.66, -34.0, 68.0, 0.08), "l": G(-0.20, 1.98, 0.0, 80.0)}, {"r": edge, "l": h1["l"]}),
        Key(2.56, b(hip=tuple(V(-0.32, hs - 0.050, 1.98)), yaw=62.0, pitch=6.0, flex=10.0, twist=-28.0, lean=0.0, roll=2.0, head_z=-20.0, neck=2.0, head_x=5.0, curl_r=0.5, clav_r=2.0, pro_r=10.0, pole_l=ELBOW, pole_r=ELBOW),
            {"r": G(-0.34, 1.84, -10.0, 78.0, 0.10), "l": G(-0.20, 1.98, 0.0, 80.0)}, {"r": edge, "l": h1["l"]}),
        Key(2.76, b(hip=tuple(V(e_ + 0.05, hs - 0.035, k_ - 0.04)), yaw=74.0, pitch=3.0, flex=8.0, twist=-16.0, lean=3.0, roll=1.0, head_z=-6.0, neck=2.0, head_x=2.0, curl_r=0.9, pole_r=ELBOW),
            {"r": fr, "l": G(-0.20, 1.98, -10.0, 82.0)}, {"r": near(h1["r"], Vector((-0.10, 0.02, 0.10))), "l": h1["l"]}),
        Key(3.00, b(hip=tuple(Vector(b1["hip"]) + V(0.01, -0.018, -0.01)), yaw=83.0, twist=-4.0, flex=7.5, head_z=4.0, roll=-3.0),
            {"r": fr, "l": (fl[0] * 0.5 + G(-0.20, 1.98)[0] * 0.5, fl[1] * 0.5 + G(-0.20, 1.98)[1] * 0.5, bz + 0.05, -10.0, fl[4])}, h1),
        Key(3.18, b(hip=tuple(Vector(b1["hip"]) + V(0.0, -0.012, 0.0)), flex=7.0), {"r": fr, "l": fl}, h1),
        Key(3.45, b1, f1, h1),
    ]
    T = keys[-1].t
    door = [(0.0, 0.0), (0.44, 0.0), (0.62, 24.0), (0.84, 48.0), (1.02, 60.0), (1.26, 65.0), (1.70, 64.0), (2.30, 63.0), (2.32, 63.0), (2.56, 36.0), (2.86, 0.0), (T, 0.0)]
    slams = [(2.56, 2.86, 36.0, 1.15)]      # already moving when he lets go
    clip = Clip("vehicle_exit_driver", keys, root, door, slams,
                holds=[("l", "pull", 0.40, 0.40), ("r", "wheel", 0.40, 1.26), ("r", "pull", 1.48, 1.84), ("r", "doorEdge", 2.32, 2.56)],
                markers=[("hand_l_door", 0.40), ("door_open", 0.46), ("foot_l_step", 1.02), ("gear_unstow", 1.74), ("foot_r_down", 1.72), ("hand_r_door", 2.32), ("door_latch", 2.86)])
    clip.start = place(veh.seat, 0.0)
    return clip


# ------------------------------------------------------------------ solver
# The keys say what he does; the solver makes each one fit: it moves the hips, turns and bends the
# trunk, swings the elbows, rolls the hands on what they hold and lifts a heel, a little, until the
# hands and feet reach, no joint is past its range and the body clears the vehicle. The corrections are
# kept in 08f_fit.json (TUNE=1 solves them again: about 3 minutes per clip) so a build is repeatable.
FIT = HERE / "08f_fit.json"
STEPS = {"hx": 0.03, "hy": 0.03, "hz": 0.03, "yaw": 6.0, "pitch": 5.0, "roll": 4.0, "flex": 6.0, "lean": 5.0, "twist": 6.0, "head_x": 6.0, "neck": 5.0, "head_z": 6.0,
         "pro_l": 5.0, "pro_r": 5.0, "roll_l": 15.0, "roll_r": 15.0, "skew_l": 8.0, "skew_r": 8.0, "px_l": 0.2, "py_l": 0.2, "pz_l": 0.2,
         "px_r": 0.2, "py_r": 0.2, "pz_r": 0.2, "fp_l": 6.0, "fp_r": 6.0, "fh_l": 8.0, "fh_r": 8.0}
RANGE = {"hx": 0.14, "hy": 0.14, "hz": 0.12, "yaw": 30.0, "pitch": 18.0, "roll": 10.0, "flex": 20.0, "lean": 18.0, "twist": 24.0, "head_x": 20.0, "neck": 14.0, "head_z": 24.0,
         "pro_l": 14.0, "pro_r": 14.0, "roll_l": 100.0, "roll_r": 100.0, "skew_l": 32.0, "skew_r": 32.0, "px_l": 0.8, "py_l": 0.9, "pz_l": 0.9,
         "px_r": 0.8, "py_r": 0.9, "pz_r": 0.9, "fp_l": 40.0, "fp_r": 40.0, "fh_l": 35.0, "fh_r": 35.0}
# spheres on the body that must clear the vehicle: (bone, along it 0..1, radius)
BALLS = [("head", 0.55, 0.145), ("head", 0.95, 0.12), ("spine_03", 0.6, 0.17), ("pelvis", 0.3, 0.15)] + \
        [(f"{b}_{s}", u, q) for s in "lr" for b, u, q in (("upperarm", 0.15, 0.075), ("lowerarm", 0.0, 0.055), ("lowerarm", 0.6, 0.045), ("calf", 0.0, 0.080), ("calf", 0.5, 0.065), ("foot", 0.6, 0.050))]


EYE = V(-0.15, 1.45, 0.50)          # the driver's eye: anything beyond the windscreen from here is through it


def adjusted(key, d):
    """The key with corrections d: (body, feet, hands)."""
    g = d.get
    b = dict(key.body)
    x, y, z = b["hip"]
    b["hip"] = (x + g("hx", 0), y + g("hy", 0), z + g("hz", 0))
    for n in ("yaw", "pitch", "roll", "flex", "lean", "twist", "head_x", "head_z", "neck", "pro_l", "pro_r"):
        b[n] += g(n, 0.0)
    feet, hands = {}, {}
    for s, _ in SIDES:
        px, py, pz = b[f"pole_{s}"]
        b[f"pole_{s}"] = (px + g(f"px_{s}", 0), py + g(f"py_{s}", 0), pz + g(f"pz_{s}", 0))
        fx, fy, fz, pitch, head = key.feet[s]
        feet[s] = (fx, fy, fz, pitch + g(f"fp_{s}", 0), head + g(f"fh_{s}", 0))
        h = key.hands[s]
        q = Quaternion(Y, math.radians(g(f"roll_{s}", 0))) @ Quaternion(X, math.radians(g(f"skew_{s}", 0)))
        hands[s] = (h[0], h[1] @ q.to_matrix().to_4x4()) + tuple(h[2:])
    return b, feet, hands


def fit_cost(rig, veh, clip, key, d, prev, limits, orders, trees, detail=None):
    b, feet, hands = adjusted(key, d)
    pose_trunk(rig, b, feet)
    sp = clip.spaces(rig, veh, key.t)
    want = {s: sp[hands[s][0]] @ hands[s][1] for s, _ in SIDES}
    pose_arms(rig, b, want, fingers=False)
    P = rig.pose.bones
    cost = 0.0
    note = {}
    for s, _ in SIDES:
        h = hands[s]
        w = 0.15 if len(h) > 2 else 1.0 if h[0] != "chest" else 0.1
        got = P[f"socket_hand_{s}"].matrix
        mm, dg = (got.translation - want[s].translation).length * 1000, WA.qangle(got, want[s])
        cost += w * (mm / 4.0 + (mm / 12.0) ** 2 + dg / 4.0)
        note[f"hand_{s}"] = [round(mm), round(dg)]
        tgt = P[f"ctrl_foot_ik_{s}"].matrix
        fm = (A.ankle_of(A.FEET[s], tgt) - P[f"foot_{s}"].head).length * 1000
        B = rig.data.bones
        fd = WA.qangle(P[f"foot_{s}"].matrix @ B[f"foot_{s}"].matrix_local.inverted(), tgt @ B[f"ctrl_foot_ik_{s}"].matrix_local.inverted())
        cost += fm / 4.0 + (fm / 12.0) ** 2 + fd / 5.0
        note[f"foot_{s}"] = [round(fm), round(fd)]
        for n in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot"):
            nm = f"{n}_{s}"
            if nm not in limits:
                continue
            a = R.local_angles(rig, nm, orders[nm], limits[nm])
            for k in range(3):
                lo, hi = limits[nm][k]
                over = max(lo - a[k], a[k] - hi)
                if over > 0.5:
                    cost += over / 1.5
                    note[nm] = round(max(note.get(nm, 0), over), 1)
                edge = max(0.0, over + 6.0)                       # stay a little inside
                cost += 0.02 * edge
    for n, u, rad in BALLS:
        pb = P[n]
        p = pb.head.lerp(pb.tail, u)
        for nm, (tree, (lo, hi)) in trees.items():
            if any(p[i] < lo[i] - rad or p[i] > hi[i] + rad for i in range(3)):
                continue
            if "seat_" in nm and n in ("pelvis", "spine_03") or "steering" in nm and "arm" in n or "glass" in nm and "shield" in nm:
                continue
            q = tree.find_nearest(p, rad)
            if q[0] is not None and q[3] < rad:
                cost += (rad - q[3]) * 260.0
                note[f"{n}>{nm}"] = round((rad - q[3]) * 100, 1)
    # The head stays behind the windscreen: a thin pane has no inside, so a sphere past it would not be noticed.
    pb = P["head"]
    eye = EYE
    for u, rad in ((0.55, 0.16), (0.95, 0.14)):
        p = pb.head.lerp(pb.tail, u)
        way = (p - eye).normalized()
        for nm, (tree, _) in trees.items():
            if "windscreen" in nm:
                q = tree.ray_cast(eye, way, (p - eye).length + rad)
                if q[0] is not None:
                    past = (p - eye).length + rad - q[3]
                    cost += past * 260.0
                    note[f"head>{nm}"] = round(max(note.get(f"head>{nm}", 0), past * 100), 1)
    for n, v in d.items():
        cost += 0.35 * abs(v) / STEPS[n] + 0.10 * (v / STEPS[n]) ** 2
        if prev is not None:
            cost += 0.12 * abs(v - prev.get(n, 0.0)) / STEPS[n]
    if detail is not None:
        detail.update(note)
    return cost


def solve(rig, veh, clip, key, trees, start, prev, limits, orders, names=None):
    """Pattern search for one key's corrections, from the best of `start`."""
    f = lambda e: fit_cost(rig, veh, clip, key, e, prev, limits, orders, trees)      # noqa: E731
    names = names or list(STEPS)
    raw = f({})
    best, d = min(((f(e), dict(e)) for e in start), key=lambda q: q[0])
    if raw < best:
        best, d = raw, {}
    size, sign, evals = {n: 1.0 for n in names}, {n: 1 for n in names}, 1 + len(start)      # each correction has its own step: longer while it helps
    for _ in range(14):
        live = [n for n in names if size[n] >= 0.2]
        if not live:
            break
        for n in live:
            for sg in (sign[n], -sign[n]):
                v = max(-RANGE[n], min(RANGE[n], d.get(n, 0.0) + sg * STEPS[n] * size[n]))
                if v == d.get(n, 0.0):
                    continue
                e = dict(d, **{n: v})
                c = f(e)
                evals += 1
                if c < best - 0.02:
                    d, best, sign[n] = e, c, sg
                    size[n] = min(2.0, size[n] * 1.4)
                    break
            else:
                size[n] *= 0.4
    note = {}
    fit_cost(rig, veh, clip, key, d, prev, limits, orders, trees, note)
    d = {n: round(v, 4) for n, v in d.items() if abs(v) > 1e-4}
    C.log("fit", clip.name, round(key.t, 3), evals, "tries", round(raw, 1), "->", round(best, 1), {k: v for k, v in note.items() if v not in ([0, 0], 0)})
    return d, best


ARMS = [f"{n}_{s}" for s in "lr" for n in ("pro", "roll", "skew", "px", "py", "pz")]


def fit(rig, veh, clip, model, limits, orders, old):
    """The corrections of a clip: one row per key (the first and last are fixed poses: idle, the seat),
    then extra keys halfway between two where the way between them still misses."""
    rows, prev, keys = [], {}, clip.keys
    was = old.get("keys", []) if len(old.get("keys", [])) == len(keys) else [{}] * len(keys)
    trees = lambda t: model.trees(clip, t * FPS) if model.ok else {}        # noqa: E731
    for i, key in enumerate(keys):
        if i in (0, len(keys) - 1):
            rows.append({})
            prev = {}
            continue
        prev, _ = solve(rig, veh, clip, key, trees(key.t), [prev, was[i]], prev, limits, orders)
        rows.append(prev)
    done = Clip(clip.name, [Key(k.t, *adjusted(k, d)) for k, d in zip(keys, rows)], clip.root, clip.door_keys, clip.slams)
    mids = []
    for a, b in zip(keys, keys[1:]):
        if b.t - a.t < 0.14:
            continue
        key = between(rig, veh, done, round((a.t + b.t) / 2, 3))
        c = fit_cost(rig, veh, done, key, {}, None, limits, orders, trees(key.t))
        if c > 14.0:
            d, _ = solve(rig, veh, done, key, trees(key.t), [{}], None, limits, orders)
            mids.append([key.t, d])
    return {"keys": rows, "between": mids}


def between(rig, veh, clip, t):
    """The clip's own state at t as a key."""
    i = MC.segment(clip.ts, t)
    body = MC.params(clip.ts, [k.body for k in clip.keys], t, i)
    feet = {s: MC.tuple_track(clip.ts, [k.feet[s] for k in clip.keys], t, i) for s, _ in SIDES}
    pose_trunk(rig, body, feet)
    sp, hands = clip.spaces(rig, veh, t), {}
    for s, _ in SIDES:
        a, b = clip.keys[i].hands[s], clip.keys[i + 1].hands[s]
        hold = a[0] == b[0] and len(a) == len(b) == 2
        hands[s] = (b[0], sp[b[0]].inverted() @ clip.hand(rig, veh, s, t, i)) + (() if hold else ("near",))
    return Key(t, body, feet, hands)


def apply_fit(rig, veh, clip, row):
    if not row:
        return
    clip.keys = [Key(k.t, *adjusted(k, d)) for k, d in zip(clip.keys, row["keys"])]
    more = []
    for t, d in row["between"]:
        k = between(rig, veh, clip, t)
        more.append(Key(t, *adjusted(k, d)))
    clip.keys = sorted(clip.keys + more, key=lambda k: k.t)
    clip.ts = [k.t for k in clip.keys]


# ------------------------------------------------------------------ the model (checks and renders)
class Model:
    """The vehicle's own Blender model, posed by the door's angle and placed in the clip's root frame."""

    def __init__(self, veh):
        name = veh.spec["asset"]
        src = VEHICLES / name / "source"
        path = next((p for p in (src / f"{name}_final.blend", src / f"{name}.blend") if p.is_file()), None)
        self.ok = path is not None
        if not self.ok:
            C.log("vehicle model not found in", VEHICLES, "- no collision check, no renders")
            return
        with bpy.data.libraries.load(str(path), link=False) as (have, want):
            want.objects = [o for o in have.objects if o in (name, f"{name}_rig")]
        self.truck, self.rig = bpy.data.objects[name], bpy.data.objects[f"{name}_rig"]
        for o in (self.truck, self.rig):
            bpy.context.scene.collection.objects.link(o)
        self.rig.hide_render = True
        self.veh, self.rest = veh, {b.name: b.matrix_local.copy() for b in self.rig.data.bones}
        self.bone = veh.spec["doorBone"]
        me = self.truck.data
        self.parts = list(self.truck["parts"]) if "parts" in self.truck else []
        groups = {g.index: g.name for g in self.truck.vertex_groups}
        self.owner = [groups[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in me.vertices]
        self.co = [v.co.copy() for v in me.vertices]
        pid = np.zeros(len(me.polygons), int)
        if "part" in me.attributes:
            me.attributes["part"].data.foreach_get("value", pid)
        self.faces = {}
        for p, k in zip(me.polygons, pid):
            nm = self.parts[k] if self.parts else self.owner[p.vertices[0]]
            self.faces.setdefault(nm, []).append(list(p.vertices))

    def place(self, clip, f):
        """Door at the clip's angle, the whole vehicle in the root's frame."""
        base = clip.root.inverted()
        self.rig.matrix_world = base
        bpy.context.view_layer.update()
        self.truck.matrix_world = base
        pb = self.rig.pose.bones[self.bone]
        pb.matrix = self.veh.door(clip.door(f / FPS)) @ self.rest[self.bone]
        bpy.context.view_layer.update()

    def trees(self, clip, f):
        """One BVH per part in the vehicle's space with the door at its angle."""
        D = self.veh.door(clip.door(f / FPS))
        out = {}
        if not hasattr(self, "_fixed"):
            self._fixed = {}
            for nm, fs in self.faces.items():
                used = sorted({v for p in fs for v in p})
                re = {v: i for i, v in enumerate(used)}
                self._fixed[nm] = ([self.co[v] for v in used], [[re[v] for v in p] for p in fs], self.owner[used[0]] == self.bone)
            self._static = {nm: (BVHTree.FromPolygons(v, p), bounds(v)) for nm, (v, p, d) in self._fixed.items() if not d}
        out.update(self._static)
        for nm, (v, p, d) in self._fixed.items():
            if d:
                w = [D @ q for q in v]
                out[nm] = (BVHTree.FromPolygons(w, p), bounds(w))
        return out


def bounds(pts):
    a = np.array(pts)
    return a.min(0), a.max(0)


SOFT = {"seat_": 0.05, "steering": 0.02, "pedal": 0.02, "cab_floor": 0.012, "mat_": 0.012, "_pull": 0.03, "_handle": 0.03, "running": 0.012, "step": 0.012, "board": 0.012}


def collide(rig, clip, act, slot, model, step=3):
    """Character vertices inside the vehicle's parts, deepest per part, over the clip (every `step` frames)."""
    objs = [o for c in ("game_low", "gear_low") for o in bpy.data.collections[c].objects
            if o.type == "MESH" and not o.hide_render and not o.name.startswith(("eye", "hair"))]
    A.play(rig, act, slot)
    worst = {}
    ray = Vector((0.137, 0.291, 0.947)).normalized()
    for f in range(0, clip.N + 1, step):
        bpy.context.scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = model.trees(clip, f)
        for o in objs:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            pts = np.empty(len(me.vertices) * 3, dtype=np.float32)
            me.vertices.foreach_get("co", pts)
            mw = np.array(clip.root @ o.matrix_world)
            pts = pts.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
            e.to_mesh_clear()
            pts = pts[::2]
            lo, hi = pts.min(0), pts.max(0)
            for nm, (tree, (a, b_)) in trees.items():
                if np.any(lo > b_) or np.any(hi < a) or "glass" in nm:
                    continue
                pane = "windscreen_" in nm
                for i in np.nonzero(np.all((pts > a) & (pts < b_), axis=1))[0]:
                    p = Vector(pts[i])
                    if pane:                                      # thin open sheet: past it as seen from the seat, not "inside" it
                        h = tree.ray_cast(EYE, (p - EYE).normalized(), (p - EYE).length)
                        if h[0] is not None:
                            d = (p - h[0]).length
                            if d > worst.get(nm, (0.004,))[0]:
                                worst[nm] = (d, f, o.name, [round(v, 2) for v in (-p.y, p.z, p.x)])
                        continue
                    c, n, _, d = tree.find_nearest(p)
                    if (p - c).dot(n) >= 0 or d <= worst.get(nm, (0.004,))[0]:
                        continue
                    q, k = p, 0
                    while k < 9:
                        h = tree.ray_cast(q, ray)
                        if h[0] is None:
                            break
                        q, k = h[0] + ray * 1e-4, k + 1
                    if k % 2:
                        worst[nm] = (d, f, o.name, [round(v, 2) for v in (-p.y, p.z, p.x)])
    A.stop(rig)
    out = {}
    for nm, (d, f, who, at) in sorted(worst.items(), key=lambda kv: -kv[1][0]):
        lim = max([v for k, v in SOFT.items() if k in nm] + [0.010])
        out[nm] = {"cm": round(d * 100, 1), "frame": f, "mesh": who, "at_fwd_up_left": at, "ok": d <= lim}
    return out


# ------------------------------------------------------------------ renders
def camera(clip, at, look, lens=42.0):
    cam = bpy.data.objects.new("vcam", bpy.data.cameras.new("vcam"))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = lens
    base = clip.root.inverted()
    p, t = base @ V(*at), base @ V(*look)
    cam.matrix_world = Matrix.Translation(p) @ (p - t).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return cam


VIEWS = {"pull": ((-0.05, 1.95, 2.35), (0.45, 1.10, 1.65), 58.0), "front": ((3.6, 1.9, 5.2), (0.15, 1.0, 1.15), 46.0), "rear": ((-3.6, 1.8, 4.6), (0.1, 1.0, 1.15), 46.0),
         "inside": ((1.1, 1.75, -2.1), (0.05, 1.15, 0.75), 30.0), "door": ((-2.3, 1.75, 3.7), (0.05, 0.92, 1.30), 34.0), "over": ((-1.3, 3.6, 2.6), (0.15, 0.9, 1.15), 40.0)}


def strip(rig, clip, act, slot, model, props, frames, view, res=(640, 640)):
    A.play(rig, act, slot)
    C.setup_review_lighting()
    sc = bpy.context.scene
    if os.environ.get("FAST"):                                       # flat shaded, no textures: seconds instead of minutes
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "OBJECT", True, False
        model.truck.color = (0.55, 0.50, 0.40, 1.0)
        for o in bpy.data.objects:
            if o.type == "MESH" and o is not model.truck:
                o.color = (0.75, 0.45, 0.35, 1.0) if o.name.startswith(("body", "gloves")) else (0.30, 0.38, 0.30, 1.0)
    else:
        sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *res, 100
    at, look, lens = VIEWS[view]
    cam = camera(clip, at, look, lens)
    sc.camera = cam
    cut = None
    if view == "inside":                                              # the far side cut away
        cut = model.truck.modifiers.new("cut", "MASK")
        g = model.truck.vertex_groups.new(name="_cut")
        side = [i for i, c in enumerate(model.co) if c.x < -0.30 or (c.z > 1.86 and c.x < 0.2)]
        g.add(side, 1.0, "REPLACE")
        cut.vertex_group, cut.invert_vertex_group = "_cut", True
    if view in ("door", "over"):
        cut = model.truck.modifiers.new("cut", "MASK")
        g = model.truck.vertex_groups.new(name="_cut")
        if view == "over":                                           # from above without the roof
            g.add([i for i, c in enumerate(model.co) if c.z > 1.72], 1.0, "REPLACE")
        cut.vertex_group, cut.invert_vertex_group = "_cut", True
    marks = dict(clip.markers)
    paths = []
    for f in frames:
        sc.frame_set(f)
        model.place(clip, f)
        stowed = not (f / FPS >= marks.get("gear_stow", 99) or f / FPS < marks.get("gear_unstow", -1) or clip.name == "vehicle_drive")
        props.show(stowed, f)
        p = C.RENDERS / f"{PASS}_{clip.name}_{view}_f{f:03d}.png"
        sc.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        paths.append(p)
    C.contact_sheet(paths, f"{PASS}_{clip.name}_{view}")
    for p in paths:
        p.unlink()
    if cut:
        model.truck.modifiers.remove(cut)
        model.truck.vertex_groups.remove(model.truck.vertex_groups["_cut"])
    bpy.data.objects.remove(cam)
    A.stop(rig)


class Stowed:
    """The weapons on the back and hip (the game takes them off the character between gear_stow and gear_unstow)."""

    def __init__(self, rig):
        self.props = WA.Props(rig)
        self.props.place(None, 0)
        self.objs = [o for o in bpy.data.objects if ":" in o.name and o.type == "MESH"]

    def show(self, on, f):
        self.props.place(None, f)
        for o in self.objs:
            o.hide_render = o.hide_render or not on


# ------------------------------------------------------------------ main
def travel(a, b):
    """Move and turn from root a to root b, in a's frame (the contract's travel and turnDeg)."""
    m = a.inverted() @ b
    p = m.translation
    return {"forward": round(-p.y, 4), "left": round(p.x, 4), "up": round(p.z, 4)}, round(math.degrees(m.to_euler().z), 1)


def main():
    vehicles = C.BODY.get("vehicles") or {}
    C.load_stage("08e_locomotion")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rig_report = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rig_report["limits_local_xyz_deg"], rig_report["limit_euler_order"]
    names = A.deform_names(rig)
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    objs = M.mesh_objects()
    A.FEET.setdefault("l", A.Foot(rig, "l"))
    report = {"stage": "08f_vehicle", "pass": PASS, "fps": FPS, "clips": {}}
    rebase = []
    for cls, vs in vehicles.items():
        veh = Vehicle(vs)
        idle = idle_key(rig, Matrix.Identity(4))[0]
        seat_root = place(veh.seat, 0.0)
        acts = {}
        model = Model(veh)
        fits = json.loads(FIT.read_text()) if FIT.is_file() else {}
        for p in sorted(HERE.glob("08f_fit_*.json")):              # one clip tuned on its own
            fits.update(json.loads(p.read_text()))
        SURFACES[:] = [0.0, vs["step"][1], vs["floor"]]
        if os.environ.get("TUNE") == "seat":
            with C.rig_only():
                b_, f_, h_ = seated_raw(veh, idle)
                stub = Clip("seat", [Key(0.0, b_, f_, h_), Key(1.0, b_, f_, h_)], place(veh.seat, 0.0))
                d, _ = solve(rig, veh, stub, stub.keys[0], model.trees(stub, 0) if model.ok else {}, [{}], None, limits, orders, ARMS)
            fits[f"{cls}/seat"] = d
            FIT.write_text(json.dumps(fits, indent=0))
        SEATED.clear()
        SEATED.update(fits.get(f"{cls}/seat", {}))
        clips = [enter(rig, veh), drive(rig, veh, idle), leave(rig, veh)]
        for clip in clips:
            if only and clip.name not in only:
                continue
            if not clip.loop:
                tag = f"{cls}/{clip.name}"
                if os.environ.get("TUNE") == "1":
                    if model.ok:
                        model.rig.hide_viewport = True               # its constraints need not be solved here
                    with C.rig_only():
                        fits[tag] = fit(rig, veh, clip, model, limits, orders, fits.get(tag) or {})
                    path = FIT.with_name(f"08f_fit_{clip.name}.json") if only else FIT
                    path.write_text(json.dumps(fits if not only else {tag: fits[tag]}, indent=0))
                    if model.ok:
                        model.rig.hide_viewport = False
                apply_fit(rig, veh, clip, fits.get(tag))
            inv, frames, err = clip.root.inverted(), [], {"l": [0, 0, 0], "r": [0, 0, 0]}
            with C.rig_only():
                for f in range(clip.N + 1):
                    want = clip.pose(rig, veh, f)
                    for s, _ in SIDES:
                        got = rig.pose.bones[f"socket_hand_{s}"].matrix
                        mm, dg = (got.translation - want[s].translation).length * 1000, WA.qangle(got, want[s])
                        if mm > err[s][0]:
                            err[s][0], err[s][2] = round(mm, 1), f
                        err[s][1] = max(err[s][1], round(dg, 1))
                        if os.environ.get("DIAG08F") == clip.name:
                            la = {n: R.local_angles(rig, f"{n}_{s}", orders[f"{n}_{s}"], limits[f"{n}_{s}"]) for n in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot")}
                            C.log("diag", clip.name, f, s, "hand", round(mm), round(dg), la)
                    cap = A.capture(rig, names)
                    frames.append({n: (m if n == "root" else inv @ m) for n, m in cap.items()})
            act, slot = A.bake(rig, clip.name, frames, names)
            for n, t in clip.markers:
                act.pose_markers.new(n).frame = int(round(t * FPS))
            acts[clip.name] = (clip, act, slot)
            if clip.start != clip.root:
                rebase.append((clip, act, slot, frames))
            out = M.check(rig, clip, act, slot, objs, limits, orders)
            if clip.name == "vehicle_drive":
                out.pop("floor_penetration_mm"), out.pop("lowest_at")
            out["hand_off_contact_worst"] = {s: {"mm": e[0], "deg": e[1], "frame": e[2]} for s, e in err.items()}
            out["markers"] = [{"name": n, "time": round(t, 4)} for n, t in clip.markers]
            tr = [[round(f / FPS, 4), round(clip.door(f / FPS), 2)] for f in range(0, clip.N + 1)]
            keep = [p for i, p in enumerate(tr) if i in (0, len(tr) - 1) or not (abs(tr[i - 1][1] - p[1]) < 0.01 and abs(tr[i + 1][1] - p[1]) < 0.01)]
            meta = {"vehicle": {"class": cls, "seat": "driver"}}
            if clip.holds:
                meta["vehicle"]["holds"] = [{"hand": h, "point": p, "from": a, "to": b} for h, p, a, b in clip.holds]
            if clip.name == "vehicle_enter_driver":
                mv, turn = travel(clip.root, seat_root)
                meta.update(travel=mv, turnDeg=turn, holdLastFrame=True)
                meta["vehicle"].update(start={"fwdUpLeft": vs["enterFrom"], "headingDeg": -90.0}, end={"node": "seat_driver", "headingDeg": 0.0}, door=vs["doorBone"], doorTrack=keep)
                meta["note"] = "from idle beside the driver's door to vehicle_drive's first frame; door open angle from doorTrack"
            elif clip.name == "vehicle_exit_driver":
                mv, turn = travel(seat_root, clip.root)
                meta.update(travel=mv, turnDeg=turn)
                meta["vehicle"].update(start={"node": "seat_driver", "headingDeg": 0.0}, end={"fwdUpLeft": vs["exitTo"], "headingDeg": 90.0}, door=vs["doorBone"], doorTrack=keep)
                meta["note"] = "from vehicle_drive's first frame to idle beside the vehicle; the root stays at the seat; move it by travel and turnDeg at the end"
            else:
                meta["vehicle"].update(start={"node": "seat_driver", "headingDeg": 0.0})
                meta["note"] = "seated loop; the root is at the seat's hip point"
            out["meta"] = meta
            report["clips"][clip.name] = out
        for name, (clip, act, slot) in acts.items():
            if model.ok and not os.environ.get("NO_COLLIDE"):
                hits = collide(rig, clip, act, slot, model)
                report["clips"][name]["vehicle_overlaps"] = hits
                C.log(name, "overlaps", json.dumps({k: v for k, v in hits.items() if not v["ok"]}))
            short = {k: v for k, v in report["clips"][name].items() if k not in ("meta", "markers", "vehicle_overlaps")}
            C.log(name, json.dumps(short))
        path = C.RENDERS / "08f_vehicle_report.json"
        if only and path.exists():
            prev = json.loads(path.read_text())
            prev["clips"].update(report["clips"])
            report = prev
        C.write_report("08f_vehicle_report", report)
        if not os.environ.get("NO_RENDER") and model.ok:
            props = Stowed(rig)
            views = os.environ.get("VIEWS", "front,rear,inside").split(",")
            for name, (clip, act, slot) in acts.items():
                n = int(os.environ.get("SHOTS", "12"))
                frames = [0] if clip.loop else sorted({round(i * clip.N / (n - 1)) for i in range(n)})
                for view in views:
                    strip(rig, clip, act, slot, model, props, frames, view)
        if model.ok:
            for o in (model.truck, model.rig):
                bpy.data.objects.remove(o)
        for o in [o for o in bpy.data.objects if ":" in o.name]:
            bpy.data.objects.remove(o)
    for clip, act, name_, frames in rebase:                         # written with the root where the clip starts
        old = act.name
        act.name = old + "_ground"
        bpy.data.actions.remove(act)
        m = clip.start.inverted() @ clip.root
        new, _ = A.bake(rig, old, [{n: (q if n == "root" else m @ q) for n, q in fr.items()} for fr in frames], names)
        for n, t in clip.markers:
            new.pose_markers.new(n).frame = int(round(t * FPS))
    if not only:
        C.save_stage("08f_vehicle")


if __name__ == "__main__":
    main()
