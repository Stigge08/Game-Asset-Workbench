"""Stage 08w: swimming (asset contract section 16).

    npm run char -- <character> --stage 08w
    NO_RENDER=1 ...   skip the review pictures;  ONLY=swim_fast ...   build only these (does not save)
    PROBE=1 the keys only, straight from the posed rig;  VIEWS=left,front   FR=0,10,20   which pictures

The water's surface lies SURF metres over the root in every clip: the depth at which he starts to swim, so his root needs no jump.
The clips are in place; `referenceSpeed` in the manifest is what each stroke is made for.

- swim_idle (loop): treads water. The legs go round one after the other, each a one-legged breaststroke kick, the hands scull before him.
- swim_slow (loop): breaststroke with the head up: out and in with the hands, heels to the seat while the hands come under the chin,
  hands forward, then the kick, and a glide with everything long.
- swim_fast (loop): front crawl. The trunk rolls with the arms, the shoulders more than the hips, six kicks to a turn of the arms, and he
  breathes to his right while that arm comes over.
- swim_enter, swim_exit: from standing in the water into the first glide, and from the glide back on to his feet.
- dive_down, dive_up: from the glide head first to dive_swim, and from there up into swim_idle. `rootPath` is the way of his root.
- dive_idle, dive_swim (loops): under water, level. The game points him up and down by turning him about `pivot` metres over his root.
- swim_climb: from treading water up over an edge EDGE metres above the surface, on to his feet. `rootPath`: from the water to the top.
- swim_shot: hit in the water; he goes limp and floats with his face down. Holds its last pose.

The body hangs from the point between the shoulders as in the parachute stage (08n), whose poses this uses. A hand's place is counted from
that point with the water's axes (x outward, -y ahead, z up), so the strokes stay where they are while the trunk rolls.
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
from mathutils import Matrix, Vector  # noqa: E402

import common as C  # noqa: E402
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
H = importlib.import_module("08h_prone")
N8 = importlib.import_module("08n_parachute")

PASS, FROM = "08w-3", "08t_grapple"
FPS, SIDES, V = M.FPS, M.SIDES, Vector
SURF = 1.35
EDGE, WALL = 0.50, 0.45                              # m: the edge he climbs, over the surface, and how far ahead of his root its wall is
DEEP = 1.0                                           # m over the root: his middle while he is under water
both, plus, wave = N8.both, N8.plus, N8.wave
air_arms = N8.arms


def water_arms(rig, b):
    """Places and directions from the water's axes to the chest's, then as in the air."""
    K = N8.chest(rig)
    inv, turn, b = K.inverted(), K.to_3x3().inverted(), dict(b)
    for s, sx in SIDES:
        w = b.get(f"fix_{s}", 0.0)                                            # 1: the hand holds a place that stands still, `at`
        to = K @ N8.RISER + N8.out(b[f"hand_{s}"], sx)
        p = inv @ (to.lerp(N8.out(b[f"at_{s}"], sx) - V(b["root"]), w) if w else to)
        b[f"hand_{s}"] = (sx * p.x, p.y, p.z)
        for k in ("palm", "elb"):
            d = turn @ N8.out(b[f"{k}_{s}"], sx)
            b[f"{k}_{s}"] = (sx * d.x, d.y, d.z)
    return air_arms(rig, b)


N8.arms = water_arms


def swim_pose(rig, b):
    """The body in the water; `foot_on` 0..1 puts a foot flat at `foot_at` (x outward, y, z of the ankle's rest place moved, toes down deg)."""
    miss = N8.air_pose(rig, b)
    P, moved = rig.pose.bones, False
    for s, sx in SIDES:
        w = b.get(f"foot_on_{s}", 0.0)
        if w < 1e-3:
            continue
        x, y, z, pitch = b[f"foot_at_{s}"]
        F, c = A.FEET[s], P[f"ctrl_foot_ik_{s}"]
        ankle = F.ankle + V((sx * x, y, z)) - V(b["root"])
        m = N8.T3(ankle) @ N8.rot(N8.X, pitch).to_matrix().to_4x4() @ N8.T3(-F.ankle) @ F.M0
        a = c.matrix.copy()
        c.matrix = Matrix.LocRotScale(a.translation.lerp(m.translation, w), a.to_quaternion().slerp(m.to_quaternion(), w), None)
        hip = P[f"thigh_{s}"].head
        line = (ankle - hip).normalized()                                     # the knee of a leg he stands on points ahead and a little out
        ahead = V((0.18 * sx, -1.0, 0.25))
        knee = (hip + ankle) / 2 + (ahead - line * ahead.dot(line)).normalized() * 0.7
        pole = P[f"ctrl_knee_pole_{s}"]
        R.move_to(rig, pole.name, pos=pole.matrix.translation.lerp(knee, w))
        moved = True
    if moved:
        bpy.context.view_layer.update()
    return miss
FREE = dict(N8.FREE, **both(hand=(0.3, -0.3, -0.3), elb=(0.8, 0.4, -0.5), palm=(0.0, 0.0, -1.0), grab=0.0, pull=0.0, curl=0.45, wrist=0.0, on=1.0, fix=0.0, at=(0.0, 0.0, 0.0), foot_on=0.0, foot_at=(0.0, 0.0, 0.0, 0.0)), root=(0.0, 0.0, 0.0))


def cycle(keys, p):
    """Keys round a turn (0..1), at any p."""
    ts, bs = [k[0] for k in keys] + [1.0 + keys[0][0]], [k[1] for k in keys] + [keys[0][1]]
    p = p % 1.0
    if p < ts[0]:
        p += 1.0
    return MC.params(ts, bs, p, MC.segment(ts, p), loop=True)


def sided(d, s):
    return {f"{k}_{s}": v for k, v in d.items()}


# ------------------------------------------------------------------ treading water
TREAD, TURNS = 4.8, 4                                # s, and how often each leg goes round in that time
EGG = [(0.00, dict(leg=(62.0, 30.0, 112.0, -6.0, 10.0))),           # heel up beside the seat
       (0.22, dict(leg=(56.0, 40.0, 84.0, -16.0, 30.0))),           # the foot turned out, out to the side
       (0.45, dict(leg=(46.0, 34.0, 64.0, -4.0, 24.0))),            # round and down: the push
       (0.66, dict(leg=(44.0, 15.0, 60.0, 22.0, 6.0))),             # in under him
       (0.84, dict(leg=(52.0, 18.0, 84.0, 18.0, 2.0)))]             # up again
SCULL = [(0.00, dict(hand=(0.20, -0.42, -0.33), palm=(0.42, -0.15, -0.90))), (0.46, dict(hand=(0.60, -0.24, -0.27), palm=(0.40, -0.10, -0.90))),
         (0.54, dict(hand=(0.60, -0.25, -0.33), palm=(-0.45, -0.10, -0.88))), (0.94, dict(hand=(0.21, -0.42, -0.38), palm=(-0.42, -0.15, -0.90)))]


def tread(t):
    p = t / TREAD
    w = lambda s, *a: wave(t, s, *a, period=TREAD)                            # noqa: E731
    b = dict(FREE, G=(15.0 + w(1, 1.2, 0.6), 2.2 * math.sin(2 * math.pi * TURNS * p) + w(2, 1.0), w(3, 2.0)), flex=8.0 + w(4, 1.0), twist=w(5, 2.0, 1.0), neck=-6.0 + w(6, 1.0), head_x=-9.0 + w(7, 1.5, 0.8),
             neck_z=w(8, 5.0, 2.0), head_z=w(8, 17.0, 6.0), clav_l=5.0, clav_r=5.0,
             pos=(w(9, 0.012), -0.02 + w(10, 0.010), SURF + 0.075 + 0.018 * math.sin(4 * math.pi * TURNS * p + 0.6) + w(11, 0.012)))
    for i, s in enumerate("lr"):
        b.update(sided(cycle(EGG, TURNS * p + 0.5 * i), s))
        b.update(sided(cycle(SCULL, 3 * p + 0.06 * i), s))
        b.update({f"elb_{s}": (0.80, 0.55, -0.35), f"wrist_{s}": 8.0})
        b = plus(b, **{f"hand_{s}": (w(20 + i, .012), w(22 + i, .014), w(24 + i, .014))})
    return b


# ------------------------------------------------------------------ breaststroke, the head up
SLOW = 2.0
LONG = dict(leg=(3.0, 3.0, 8.0, 48.0, 4.0))
BREAST = [
    (0.00, dict(hand=(0.075, -0.565, -0.115), palm=(0.15, 0.05, -1.0), elb=(0.75, 0.25, -0.45), curl=0.30, **LONG), dict(G=(66.0, 0.0, 0.0), pos=(0.0, -0.36, SURF - 0.005), flex=-9.0, neck=-19.0, head_x=-25.0, clav=8.0)),
    (0.12, dict(hand=(0.110, -0.565, -0.120), palm=(0.60, 0.20, -0.80), elb=(0.75, 0.10, -0.25), curl=0.30, **LONG), dict(G=(67.0, 0.0, 0.0), pos=(0.0, -0.36, SURF - 0.012), flex=-9.0, neck=-19.0, head_x=-26.0, clav=7.0)),
    (0.30, dict(hand=(0.500, -0.370, -0.215), palm=(0.25, 0.85, -0.55), elb=(0.80, -0.10, 0.30), curl=0.35, leg=(4.0, 5.0, 16.0, 42.0, 5.0)), dict(G=(63.0, 0.0, 0.0), pos=(0.0, -0.35, SURF + 0.012), flex=-11.0, neck=-17.0, head_x=-23.0, clav=3.0)),
    (0.43, dict(hand=(0.270, -0.190, -0.330), palm=(-0.75, 0.60, 0.10), elb=(0.90, 0.10, 0.10), curl=0.55, leg=(14.0, 9.0, 52.0, 26.0, 8.0)), dict(G=(57.0, 0.0, 0.0), pos=(0.0, -0.34, SURF + 0.050), flex=-12.0, neck=-14.0, head_x=-19.0, clav=2.0)),
    (0.54, dict(hand=(0.095, -0.265, -0.215), palm=(-0.90, 0.10, -0.40), elb=(0.55, 0.45, -0.70), curl=0.55, leg=(26.0, 20.0, 108.0, 4.0, 14.0)), dict(G=(58.0, 0.0, 0.0), pos=(0.0, -0.35, SURF + 0.040), flex=-7.0, neck=-15.0, head_x=-20.0, clav=4.0)),
    (0.66, dict(hand=(0.070, -0.470, -0.125), palm=(-0.45, 0.05, -0.90), elb=(0.65, 0.35, -0.60), curl=0.35, leg=(35.0, 28.0, 122.0, -14.0, 32.0)), dict(G=(63.0, 0.0, 0.0), pos=(0.0, -0.36, SURF + 0.008), flex=-5.0, neck=-18.0, head_x=-24.0, clav=8.0)),
    (0.76, dict(hand=(0.070, -0.560, -0.110), palm=(0.05, 0.05, -1.0), elb=(0.75, 0.25, -0.45), curl=0.30, leg=(22.0, 34.0, 62.0, -4.0, 28.0)), dict(G=(66.0, 0.0, 0.0), pos=(0.0, -0.37, SURF - 0.010), flex=-7.0, neck=-19.0, head_x=-25.0, clav=9.0)),
    (0.86, dict(hand=(0.070, -0.565, -0.110), palm=(0.05, 0.05, -1.0), elb=(0.75, 0.25, -0.45), curl=0.30, leg=(5.0, 10.0, 14.0, 34.0, 10.0)), dict(G=(67.0, 0.0, 0.0), pos=(0.0, -0.37, SURF - 0.012), flex=-8.0, neck=-19.0, head_x=-26.0, clav=9.0)),
]


def breast(t):
    p, b = t / SLOW, dict(FREE)
    for i, s in enumerate("lr"):                                              # the left a hair before the right, so that he is no machine
        b.update(sided(cycle([(k[0], k[1]) for k in BREAST], p + 0.012 * (1 - i)), s))
    trunk = cycle([(k[0], k[2]) for k in BREAST], p)
    c = trunk.pop("clav")
    b.update(trunk, clav_l=c, clav_r=c)
    return b


# ------------------------------------------------------------------ front crawl
FAST = 1.6
CRAWL = [                                                                     # one arm; the other half a turn later
    (0.00, dict(hand=(0.150, -0.470, 0.000), palm=(0.25, 0.10, -1.00), elb=(0.75, 0.00, 0.75), curl=0.30, wrist=-6.0, clav=12.0)),      # the fingers go in
    (0.14, dict(hand=(0.150, -0.590, -0.130), palm=(0.05, 0.15, -1.00), elb=(0.85, 0.00, 0.40), curl=0.25, wrist=0.0, clav=17.0)),      # long
    (0.28, dict(hand=(0.215, -0.470, -0.330), palm=(0.00, 0.90, -0.50), elb=(0.95, -0.25, 0.42), curl=0.25, wrist=-8.0, clav=10.0)),    # catch: the elbow stays high
    (0.41, dict(hand=(0.150, -0.140, -0.500), palm=(-0.10, 1.00, 0.00), elb=(1.00, 0.00, 0.12), curl=0.25, wrist=-4.0, clav=2.0)),     # pull under the shoulder
    (0.53, dict(hand=(0.170, 0.240, -0.390), palm=(-0.10, 1.00, 0.10), elb=(0.75, 0.30, 0.65), curl=0.30, wrist=8.0, clav=-3.0)),       # push past the hip
    (0.62, dict(hand=(0.270, 0.480, -0.115), palm=(-0.75, 0.60, 0.20), elb=(0.55, 0.20, 0.90), curl=0.45, wrist=4.0, clav=-2.0)),       # out of the water by the thigh
    (0.74, dict(hand=(0.440, 0.230, 0.070), palm=(-0.35, 0.90, -0.10), elb=(0.55, 0.15, 0.95), curl=0.60, wrist=-6.0, clav=6.0)),       # the elbow leads
    (0.87, dict(hand=(0.390, -0.190, 0.120), palm=(-0.05, 0.55, -0.80), elb=(0.75, 0.10, 0.85), curl=0.50, wrist=-10.0, clav=12.0)),
]


def crawl(t):
    p = t / FAST
    b, up = dict(FREE), math.cos(2 * math.pi * (p - 0.79))                    # up: +1 his right side out of the water
    c2 = math.cos(4 * math.pi * p)
    air = MC.value([0.0, 0.42, 0.60, 0.80, 0.96, 1.0], [0.0, 0.0, 1.0, 1.0, 0.0, 0.0], p % 1.0, MC.segment([0.0, 0.42, 0.60, 0.80, 0.96, 1.0], p % 1.0))
    b.update(G=(81.0 + 0.8 * c2, 24.0 * up + 9.0 * air, 1.5 * math.sin(2 * math.pi * (p - 0.79))), pos=(0.0, -0.36, SURF - 0.070 + 0.010 * c2 + 0.060 * air), twist=-15.0 * up, flex=-4.0, lean=0.0,
             neck=-11.0 + 3.0 * air, head_x=-14.0 + 6.0 * air, neck_z=12.0 * up * (1 - air) - 28.0 * air, head_z=17.0 * up * (1 - air) - 50.0 * air, head_y=0.0)
    for i, s in enumerate("rl"):
        b.update(sided(cycle(CRAWL, p + 0.5 * i), s))
        k = 2 * math.pi * (3 * p + 0.5 * i)                                   # the thigh leads, the knee and the foot follow it like a whip
        b[f"leg_{s}"] = (9.0 + 10.0 * math.sin(k), 3.0, 19.0 + 14.0 * math.sin(k + 1.5), 44.0 + 9.0 * math.sin(k + 0.6), -4.0)
    return b


class Swim(N8.Loop):
    def __init__(self, name, fn, length, speed, note):
        super().__init__(name, fn, meta={"surface": SURF, "note": note})
        self.N, self.speed = int(round(length * FPS)), speed
        if speed:
            self.meta["referenceSpeed"] = speed

    @property
    def ts(self):
        return [i * self.N / 8 / FPS for i in range(8)]

    def pose(self, rig, f):
        return swim_pose(rig, self.fn(f / FPS))


# ------------------------------------------------------------------ under water
UNDER, HOVER = 2.4, 4.8
PULL = [(0.00, dict(hand=(0.075, -0.590, -0.060), palm=(0.10, 0.05, -1.0), elb=(0.80, 0.15, -0.35), curl=0.30), dict(leg=(3.0, 4.0, 12.0, 44.0, 6.0)), dict(G=(90.0, 0.0, 0.0), pos=(0.0, -0.36, DEEP + 0.055), flex=-4.0, neck=-9.0, head_x=-12.0, clav=11.0)),
        (0.16, dict(hand=(0.120, -0.590, -0.060), palm=(0.55, 0.20, -0.80), elb=(0.80, 0.10, -0.10), curl=0.30), dict(leg=(1.0, 3.0, 6.0, 48.0, 3.0)), dict(G=(90.0, 0.0, 0.0), pos=(0.0, -0.36, DEEP + 0.055), flex=-4.0, neck=-9.0, head_x=-13.0, clav=11.0)),
        (0.32, dict(hand=(0.480, -0.360, -0.110), palm=(0.20, 0.95, -0.20), elb=(0.85, -0.10, 0.35), curl=0.30), dict(leg=(2.0, 3.0, 10.0, 46.0, 3.0)), dict(G=(88.0, 0.0, 0.0), pos=(0.0, -0.36, DEEP + 0.065), flex=-5.0, neck=-9.0, head_x=-13.0, clav=5.0)),
        (0.45, dict(hand=(0.260, -0.030, -0.310), palm=(-0.35, 0.95, 0.05), elb=(0.95, 0.10, 0.30), curl=0.30), dict(leg=(3.0, 3.0, 8.0, 46.0, 3.0)), dict(G=(87.0, 0.0, 0.0), pos=(0.0, -0.37, DEEP + 0.075), flex=-5.0, neck=-8.0, head_x=-12.0, clav=0.0)),
        (0.58, dict(hand=(0.290, 0.470, -0.090), palm=(-0.60, 0.60, 0.45), elb=(0.80, 0.30, 0.40), curl=0.35), dict(leg=(1.0, 2.0, 6.0, 48.0, 2.0)), dict(G=(89.0, 0.0, 0.0), pos=(0.0, -0.38, DEEP + 0.065), flex=-3.0, neck=-4.0, head_x=-8.0, clav=-4.0)),
        (0.70, dict(hand=(0.270, 0.500, -0.080), palm=(-0.90, 0.20, 0.10), elb=(0.80, 0.30, 0.40), curl=0.45), dict(leg=(5.0, 5.0, 22.0, 40.0, 5.0)), dict(G=(91.0, 0.0, 0.0), pos=(0.0, -0.38, DEEP + 0.055), flex=-2.0, neck=-3.0, head_x=-7.0, clav=-3.0)),
        (0.82, dict(hand=(0.120, -0.020, -0.250), palm=(-0.60, -0.20, 0.75), elb=(0.90, 0.35, -0.20), curl=0.55), dict(leg=(32.0, 20.0, 96.0, 8.0, 16.0)), dict(G=(91.0, 0.0, 0.0), pos=(0.0, -0.36, DEEP + 0.050), flex=-2.0, neck=-6.0, head_x=-9.0, clav=2.0)),
        (0.91, dict(hand=(0.080, -0.420, -0.130), palm=(-0.30, 0.00, -0.95), elb=(0.80, 0.30, -0.45), curl=0.40), dict(leg=(30.0, 32.0, 82.0, -10.0, 30.0)), dict(G=(90.0, 0.0, 0.0), pos=(0.0, -0.35, DEEP + 0.050), flex=-3.0, neck=-8.0, head_x=-11.0, clav=8.0))]


def under(t):
    p, b = t / UNDER, dict(FREE)
    for i, s in enumerate("lr"):
        b.update(sided(cycle([(k[0], k[1]) for k in PULL], p + 0.010 * (1 - i)), s))
        leg = cycle([(k[0], k[2]) for k in PULL], p)["leg"]
        still = max(0.0, 1.0 - abs(((p + 0.10) % 1.0) - 0.45) / 0.30)          # small kicks while the arms work, none in the big one
        k = 2 * math.pi * (4 * p + 0.5 * i)
        b[f"leg_{s}"] = (leg[0] + 7.0 * still * math.sin(k), leg[1], leg[2] + 9.0 * still * (1 + math.sin(k + 1.5)), leg[3], leg[4])
    trunk = cycle([(k[0], k[3]) for k in PULL], p)
    c = trunk.pop("clav")
    b.update(trunk, clav_l=c, clav_r=c)
    return b


def hover(t):
    w = lambda s, *a: wave(t, s, *a, period=HOVER)                            # noqa: E731
    p = t / HOVER
    b = dict(FREE, G=(66.0 + w(1, 2.2, 1.0), w(2, 3.0, 1.2), w(3, 2.0)), flex=2.0 + w(4, 1.4), twist=w(5, 2.5, 1.0), neck=-14.0 + w(6, 1.0), head_x=-18.0 + w(7, 2.0), neck_z=w(8, 5.0, 2.0), head_z=w(8, 15.0, 6.0),
             clav_l=5.0, clav_r=5.0, pos=(w(9, 0.012), -0.32 + w(10, 0.012), DEEP + 0.170 + 0.012 * math.sin(6 * math.pi * p) + w(11, 0.018, 0.010)))
    for i, s in enumerate("lr"):
        q = 2 * math.pi * (3 * p + 0.06 * i)
        b.update({f"hand_{s}": (0.42 + 0.17 * math.sin(q) + w(20 + i, .012), -0.33 - 0.05 * math.sin(q), -0.17 + 0.05 * math.cos(q) + w(24 + i, .014)), f"palm_{s}": (0.42 * math.cos(q), 0.10, -0.90), f"elb_{s}": (0.85, 0.40, -0.25), f"wrist_{s}": 8.0})
        k = 2 * math.pi * (4 * p + 0.5 * i)
        b[f"leg_{s}"] = (17.0 + 13.0 * math.sin(k) + w(30 + i, 2.0), 7.0, 32.0 + 15.0 * math.sin(k + 1.4), 30.0 + 8.0 * math.sin(k + 0.6), 4.0)
    return b


# ------------------------------------------------------------------ from one to the other
class Way(N8.Shot):
    """Keys of the water's parameters. path: his root's way, (s, ahead, up) in m, given with the clip as `rootPath`; `pos` in the keys counts from
    the root's first place, and so does what hands and feet hold."""

    def __init__(self, name, keys, path=None, markers=(), meta=None, end=None, hold=False):
        self.path = path
        super().__init__(name, [(t, dict(b, pos=tuple(p - q for p, q in zip(b["pos"], self.at(t))))) for t, b in keys], markers, meta=meta, end=end)
        if hold:
            self.meta["holdLastFrame"] = True
        if path:
            self.meta["rootPath"] = {"comment": "of his root from where he was: [s, forward m, left m, up m, turn deg]",
                                     "keys": [[round(f / FPS, 4), round(-self.at(f / FPS)[1], 4), 0, round(self.at(f / FPS)[2], 4), 0] for f in range(self.N + 1)]}

    def at(self, t):
        if not self.path:
            return (0.0, 0.0, 0.0)
        ts = [k[0] for k in self.path]
        f, u = MC.tuple_track(ts, [k[1:] for k in self.path], min(max(t, ts[0]), ts[-1]), MC.segment(ts, t))
        return (0.0, -f, u)

    def pose(self, rig, f):
        t = f / FPS
        b = N8.HF.body_with(self.tracks, self.fn(t), t, N8.HF.ends(t, self.ts[-1]))
        b["root"] = self.at(t)
        return swim_pose(rig, b)


def shift(b, y=0.0, z=0.0):
    return dict(b, pos=(b["pos"][0], b["pos"][1] + y, b["pos"][2] + z))


STOOD = tuple(N8.RISER)
FEET_ = dict(foot_on_l=1.0, foot_on_r=1.0)
UPRIGHT = dict(FREE, **both(leg=(0.0, 3.0, 4.0, 0.0, 6.0), hand=(0.30, -0.07, -0.56), palm=(-0.8, 0.3, 0.0), elb=(0.35, 0.90, 0.0), curl=0.9), **FEET_, pos=(0.0, STOOD[1], STOOD[2] - 0.015), flex=5.0, neck=1.0, head_x=-3.0)


def getting_in(end):
    """He wades, leans on the water, pushes off the bottom and is long in the first glide."""
    a = 0.55                                                                  # m ahead while he does
    wade = dict(UPRIGHT, **both(hand=(0.46, -0.24, -0.30), palm=(0.1, 0.0, -1.0), elb=(0.7, 0.6, -0.4), curl=0.4), pos=(0.0, STOOD[1] - 0.02, STOOD[2] - 0.03), foot_at_l=(0.0, -0.22, 0.0, 0.0), foot_at_r=(0.0, 0.20, 0.02, 24.0))
    sink = dict(wade, **both(hand=(0.20, -0.36, -0.22), curl=0.4), G=(24.0, 0.0, 0.0), pos=(0.0, -0.42, 1.400), flex=8.0, neck=-6.0, head_x=-8.0, foot_at_r=(0.0, 0.24, 0.06, 45.0), foot_at_l=(0.0, -0.22, 0.02, 18.0))
    push = dict(sink, **both(hand=(0.09, -0.52, -0.12), palm=(0.0, 0.0, -1.0), elb=(0.75, 0.25, -0.45), curl=0.3, clav=8.0), G=(48.0, 0.0, 0.0), pos=(0.0, -0.70, 1.350), flex=-2.0, neck=-14.0, head_x=-18.0, leg_l=(22.0, 5.0, 40.0, 30.0, 5.0),
                leg_r=(4.0, 5.0, 24.0, 40.0, 5.0), foot_on_r=0.0, foot_on_l=0.35, foot_at_l=(0.0, -0.20, 0.05, 45.0))
    long_ = dict(shift(end, y=-a + 0.06), G=(64.0, 0.0, 0.0), foot_on_l=0.0, foot_on_r=0.0)
    return [(0.0, wade), (0.36, sink), (0.62, push), (0.95, long_), (1.30, shift(end, y=-a))], [(0.0, 0.0, 0.0), (0.36, 0.12, 0.0), (0.95, 0.46, 0.0), (1.30, a, 0.0)]


def getting_out(start):
    """The hands press down, the knees come up under him, the feet find the bottom, and he wades on."""
    a = 0.60
    press = dict(start, **both(hand=(0.34, -0.42, -0.30), palm=(0.0, 0.45, -0.90), elb=(0.85, 0.2, 0.2), curl=0.3, leg=(34.0, 6.0, 74.0, 12.0, 5.0)), G=(50.0, 0.0, 0.0), pos=(0.0, -0.44, 1.370), flex=4.0, neck=-12.0, head_x=-16.0)
    under_ = dict(press, **both(hand=(0.42, -0.26, -0.34), palm=(0.1, 0.2, -1.0), leg=(62.0, 5.0, 72.0, -4.0, 5.0)), G=(24.0, 0.0, 0.0), pos=(0.0, -0.58, 1.385), flex=10.0, neck=-6.0, head_x=-8.0)
    found = dict(under_, G=(18.0, 0.0, 0.0), pos=(0.0, -0.66, 1.440), foot_on_l=1.0, foot_on_r=1.0, foot_at_l=(0.0, -0.80, 0.0, 0.0), foot_at_r=(0.0, -0.46, 0.05, 30.0))
    rise = dict(UPRIGHT, **both(hand=(0.40, -0.20, -0.40), palm=(0.0, 0.2, -1.0), elb=(0.6, 0.8, -0.2), curl=0.5), G=(7.0, 0.0, 0.0), pos=(0.0, -0.72, 1.555), foot_at_l=(0.0, -0.80, 0.0, 0.0), foot_at_r=(0.0, -0.44, 0.03, 26.0))
    wade = dict(UPRIGHT, **both(hand=(0.40, -0.16, -0.44), palm=(-0.4, 0.2, -0.8), curl=0.7), pos=(0.0, STOOD[1] - a - 0.02, STOOD[2] - 0.028), foot_at_l=(0.0, -0.80, 0.0, 0.0), foot_at_r=(0.0, -0.42, 0.02, 22.0))
    return [(0.0, start), (0.42, press), (0.84, under_), (1.14, found), (1.50, rise), (1.90, wade)], [(0.0, 0.0, 0.0), (0.84, 0.44, 0.0), (1.90, a, 0.0)]


def going_down(start, end):
    """One pull, the chin to the chest, he folds at the hips, the legs come up over him and push him under."""
    a, d = 1.50, 1.30
    pull = dict(start, **both(hand=(0.40, -0.12, -0.40), palm=(-0.1, 1.0, 0.0), elb=(0.9, 0.0, 0.3), curl=0.3, leg=(12.0, 6.0, 30.0, 34.0, 5.0)), G=(74.0, 0.0, 0.0), pos=(0.0, -0.50, SURF + 0.01), flex=2.0, neck=2.0, head_x=2.0)
    fold = dict(pull, **both(hand=(0.26, 0.10, -0.42), palm=(-0.1, 0.6, -0.8), elb=(0.9, 0.3, 0.2), leg=(52.0, 5.0, 26.0, 40.0, 4.0)), G=(118.0, 0.0, 0.0), pos=(0.0, -0.62, SURF - 0.32), flex=22.0, neck=12.0, head_x=10.0)
    down = dict(end, **both(hand=(0.12, -0.14, -0.53), palm=(0.0, 0.85, -0.50), elb=(0.85, 0.30, 0.05), curl=0.3, leg=(16.0, 4.0, 10.0, 46.0, 3.0)), G=(157.0, 0.0, 0.0), pos=(0.0, -0.80, SURF - 0.72), flex=5.0, neck=4.0, head_x=2.0)
    sink = dict(end, **both(hand=(0.11, -0.29, -0.48), palm=(0.05, 0.65, -0.75), elb=(0.82, 0.20, -0.15), leg=(5.0, 4.0, 14.0, 46.0, 3.0)), G=(139.0, 0.0, 0.0), pos=(0.0, -1.20, DEEP + 0.055 - d + 0.22), flex=0.0, neck=-6.0, head_x=-8.0)
    return ([(0.0, start), (0.34, pull), (0.66, fold), (1.00, down), (1.42, sink), (1.90, shift(end, y=-a, z=-d))],
            [(0.0, 0.0, 0.0), (0.34, 0.18, 0.0), (0.66, 0.36, -0.12), (1.00, 0.62, -0.50), (1.42, 1.06, -1.00), (1.90, a, -d)])


def coming_up(start, end):
    """He looks up, arches, one pull and kick, breaks the surface to the chest, gasps and sinks back to treading."""
    a, u = 0.80, 1.20
    look = dict(start, **both(hand=(0.16, -0.46, 0.32), palm=(0.4, 0.2, -0.8), elb=(0.9, 0.2, -0.2), curl=0.3, leg=(38.0, 22.0, 96.0, -4.0, 22.0)), G=(52.0, 0.0, 0.0), pos=(0.0, -0.44, DEEP + 0.24), flex=-9.0, neck=-16.0, head_x=-20.0)
    pull = dict(look, **both(hand=(0.46, -0.20, -0.02), palm=(0.1, 0.4, -0.9), elb=(0.9, 0.2, 0.2), leg=(2.0, 5.0, 8.0, 46.0, 4.0)), G=(24.0, 0.0, 0.0), pos=(0.0, -0.62, DEEP + 0.86), flex=-6.0, neck=-14.0, head_x=-20.0)
    top = dict(end, **both(hand=(0.50, -0.14, -0.36), palm=(-0.1, 0.1, -1.0), elb=(0.8, 0.5, 0.0), curl=0.35, leg=(16.0, 9.0, 24.0, 34.0, 5.0)), G=(6.0, 0.0, 0.0), pos=(0.0, -a, u + SURF + 0.23), flex=-4.0, neck=-9.0, head_x=-17.0, head_z=0.0, neck_z=0.0)
    back = dict(shift(end, y=-a, z=u), G=(17.0, 0.0, 0.0), pos=(0.0, -a - 0.02, u + SURF + 0.015), flex=11.0, neck=2.0, head_x=-1.0)
    return ([(0.0, start), (0.36, look), (0.74, pull), (1.06, top), (1.48, back), (2.00, shift(end, y=-a, z=u))], [(0.0, 0.0, 0.0), (0.36, 0.14, 0.12), (0.74, 0.40, 0.62), (1.06, 0.62, 1.08), (1.48, a, u), (2.00, a, u)])


def climbing(start):
    """Both hands on the edge, one hard kick and pull, the arms press him up, a knee on the edge, then the foot, and he stands."""
    top, a = SURF + EDGE, WALL + 0.42
    hold = both(fix=1.0, at=(0.25, -WALL - 0.115, top + 0.022), palm=(0.0, -0.15, -1.0), elb=(0.75, 0.70, -0.20), curl=0.35, wrist=20.0)
    reach = dict(start, **hold, **both(leg=(46.0, 12.0, 88.0, 10.0, 6.0)), G=(4.0, 0.0, 0.0), pos=(0.0, -0.14, SURF + 0.09), flex=2.0, neck=-7.0, head_x=-14.0, head_z=0.0, neck_z=0.0, neck_y=0.0, clav_l=16.0, clav_r=16.0)
    pull = dict(reach, **both(leg=(6.0, 5.0, 12.0, 46.0, 4.0), elb=(0.80, 0.75, 0.10)), G=(16.0, 0.0, 0.0), pos=(0.0, -0.22, SURF + 0.43), flex=4.0, neck=-6.0, head_x=-8.0, clav_l=8.0, clav_r=8.0)
    press = dict(pull, **both(leg=(24.0, 6.0, 34.0, 36.0, 4.0), elb=(0.70, 0.90, 0.10)), G=(34.0, 0.0, 0.0), pos=(0.0, -0.52, top + 0.50), flex=10.0, neck=-6.0, head_x=-8.0, clav_l=-6.0, clav_r=-6.0)
    far = (0.25, -WALL - 0.30, top + 0.022)                                   # the hands step further in, left first, so that the knee gets over the edge
    lean = dict(press, at_l=far, at_r=(0.25, -WALL - 0.115, top + 0.022), G=(50.0, 5.0, 0.0), pos=(-0.03, -0.70, top + 0.57), flex=13.0, leg_r=(56.0, 10.0, 74.0, 30.0, 6.0), neck=-7.0, head_x=-10.0)
    knee = dict(press, **both(at=far), G=(64.0, -8.0, 0.0), pos=(0.03, -0.88, top + 0.525), flex=16.0, leg_r=(92.0, 12.0, 112.0, 30.0, 8.0), leg_l=(20.0, 6.0, 52.0, 30.0, 4.0), foot_on_r=0.0, foot_at_r=(0.04, -WALL - 0.20, top, 0.0), neck=-9.0, head_x=-12.0)
    kneel = dict(knee, G=(56.0, -6.0, 0.0), pos=(0.02, -0.87, top + 0.60), leg_r=(82.0, 12.0, 108.0, 30.0, 8.0), leg_l=(16.0, 7.0, 58.0, 30.0, 4.0))
    rise = dict(knee, **both(elb=(0.70, 0.90, 0.10)), G=(48.0, -9.0, 0.0), pos=(0.02, -0.87, top + 0.88), flex=15.0, leg_r=(92.0, 20.0, 112.0, 10.0, 8.0), leg_l=(30.0, 8.0, 60.0, 30.0, 4.0), fix_l=0.5, fix_r=0.5)
    up = dict(knee, foot_at_l=(0.0, -0.15, top + 0.12, 50.0), **both(fix=0.0, hand=(0.23, -0.25, -0.47), palm=(-0.6, 0.4, -0.3), elb=(0.40, 0.90, 0.0), curl=0.7, wrist=0.0), G=(40.0, -2.0, 0.0), pos=(0.0, -0.90, top + 1.06), flex=14.0, foot_on_r=1.0, foot_at_r=(0.02, -WALL - 0.24, top, 0.0), leg_l=(58.0, 8.0, 92.0, 10.0, 6.0), clav_l=0.0, clav_r=0.0)
    step = dict(up, G=(22.0, 1.0, 0.0), pos=(0.0, -a - 0.09, top + 1.36), flex=9.0, foot_on_l=1.0, foot_at_l=(0.0, -a - 0.10, top, 0.0), foot_at_r=(0.0, -a + 0.22, top, 12.0), neck=-4.0, head_x=-6.0)
    over = dict(up, G=(31.0, 0.0, 0.0), pos=(0.0, -0.94, top + 1.20), flex=11.0, foot_on_l=1.0, foot_at_l=(0.0, -WALL + 0.02, top + 0.20, 38.0), foot_at_r=(0.0, -WALL - 0.24, top, 4.0))
    stand = dict(UPRIGHT, pos=(0.0, STOOD[1] - a, STOOD[2] - 0.015 + top), foot_at_l=(0.0, -a, top, 0.0), foot_at_r=(0.0, -a, top, 0.0))
    step["foot_at_r"] = (0.0, -WALL - 0.24, top, 24.0)
    stand["foot_at_l"] = (0.0, -a - 0.10, top, 0.0)
    pull_up = [(0.0, 0.0, 0.0), (0.34, 0.0, 0.0), (0.72, 0.06, 0.40), (1.10, 0.30, 1.10), (1.34, 0.36, 1.24), (1.72, 0.54, 1.52), (1.94, 0.62, 1.68), (2.34, 0.74, top), (2.96, a - 0.04, top), (3.49, a, top)]
    held = dict(press, G=(36.0, 1.0, 0.0), pos=(0.0, -0.57, top + 0.535), leg_r=(20.0, 6.0, 26.0, 40.0, 4.0), leg_l=(14.0, 6.0, 22.0, 42.0, 4.0))      # the arms straight, his weight on them, the hips over the edge
    return [(0.0, start), (0.34, reach), (0.46, dict(reach, pos=(0.0, -0.15, SURF + 0.06))), (0.78, pull), (1.14, press), (1.34, held), (1.54, lean), (1.72, knee), (1.94, kneel), (2.18, rise), (2.50, up), (2.72, over), (2.96, step), (3.49, stand)], pull_up


def hit(start):
    """The blow throws head and chest back, then everything lets go: he rolls on to his face and hangs in the water."""
    blow = dict(plus(start, G=(-20.0, 9.0, 12.0), flex=-10.0, neck=14.0, head_x=-22.0, head_z=-14.0, twist=12.0), hand_l=(0.52, -0.30, 0.02), hand_r=(0.47, -0.27, -0.08), clav_l=14.0, clav_r=10.0)
    limp = dict(start, **both(hand=(0.44, -0.24, -0.16), palm=(0.1, 0.1, -1.0), elb=(0.9, 0.2, -0.1), curl=0.8, leg=(26.0, 12.0, 40.0, 26.0, 8.0), clav=3.0), G=(26.0, -8.0, 14.0), pos=(0.0, -0.08, SURF - 0.10), flex=14.0, neck=18.0, head_x=16.0, head_z=12.0, twist=-4.0, neck_z=4.0)
    over = dict(limp, **both(hand=(0.40, -0.26, -0.34), palm=(-0.3, 0.6, -0.7), leg=(26.0, 11.0, 40.0, 36.0, 8.0)), G=(62.0, 12.0, 18.0), pos=(0.0, -0.24, SURF - 0.18), flex=16.0, neck=20.0, head_x=18.0, head_z=8.0)
    rest = dict(over, hand_l=(0.33, -0.15, -0.47), hand_r=(0.28, -0.24, -0.45), curl_l=0.7, curl_r=0.8, leg_l=(54.0, 10.0, 34.0, 38.0, 8.0), leg_r=(47.0, 14.0, 42.0, 36.0, 9.0), G=(76.0, 13.0, 20.0), pos=(0.0, -0.30, SURF - 0.115), flex=16.0, neck=22.0, head_x=20.0, head_z=9.0)
    return [(0.0, start), (0.14, blow), (0.50, limp), (1.15, over), (2.00, plus(rest, pos=(0.0, 0.0, -0.03), G=(3.0, -8.0, 1.0))), (3.20, rest)]


def define_clips():
    idle, slow, deep = tread(0.0), breast(0.0), under(0.0)
    level = {"surface": SURF}
    loops = [Swim("dive_idle", hover, HOVER, 0.0, "hangs in the water, level"), Swim("dive_swim", under, UNDER, 0.8, "under water: one long pull, one kick, a glide")]
    for c in loops:
        c.meta.pop("surface")
        c.meta["pivot"] = [0, DEEP, 0]
    k_in, p_in = getting_in(slow)
    k_out, p_out = getting_out(slow)
    k_dn, p_dn = going_down(slow, deep)
    k_up, p_up = coming_up(deep, idle)
    k_cl, p_cl = climbing(idle)
    more = [Way("swim_enter", k_in, p_in, [("feet_off", 0.60)], dict(level)), Way("swim_exit", k_out, p_out, [("foot_l_down", 1.14), ("foot_r_down", 1.14)], dict(level)),
            Way("dive_down", k_dn, p_dn, [("head_under", 0.55), ("feet_under", 1.40)], dict(level)), Way("dive_up", k_up, p_up, [("head_out", 0.92)], dict(surface=SURF + 1.20)),
            Way("swim_climb", k_cl, p_cl, [("hands_down", 0.34), ("knee_r_down", 1.72), ("foot_r_down", 2.50), ("foot_l_down", 2.96)], dict(level, edge={"height": EDGE, "ahead": WALL})), Way("swim_shot", hit(idle), None, (), dict(level), hold=True)]
    return [*loops, *more, Swim("swim_idle", tread, TREAD, 0.0, "treads water"), Swim("swim_slow", breast, SLOW, 0.6, "breaststroke, head above the water"), Swim("swim_fast", crawl, FAST, 1.2, "front crawl, breathes to his right")]


# ------------------------------------------------------------------ pictures
def water():
    """The surface, its line for the views straight from the side and from ahead, and the wall of the climb, all under one empty."""
    o = bpy.data.objects.get("review_water")
    if o:
        return o, bpy.data.objects["review_wall"]
    o = bpy.data.objects.new("review_water", None)
    bpy.context.scene.collection.objects.link(o)
    mats = []
    for name, col, alpha in (("review_water", (0.05, 0.25, 0.40, 1), 0.35), ("review_wall", (0.30, 0.29, 0.27, 1), 1.0)):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.surface_render_method = "BLENDED" if alpha < 1 else "DITHERED"
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value, p.inputs["Alpha"].default_value, p.inputs["Roughness"].default_value = col, alpha, 0.4
        mats.append(m)
    top = SURF + EDGE
    for name, size, at, m in (("review_surface", (6, 6, 0.001), (0, 0, SURF), 0), ("review_line_x", (0.006, 8, 0.006), (1.6, 0, SURF), 0), ("review_line_y", (6, 0.006, 0.006), (0, -1.6, SURF), 0),
                              ("review_wall", (1.6, 2.0, top + 1), (0, -WALL - 1.0, (top - 1) / 2), 1)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=at)
        c = bpy.context.object
        c.name, c.scale, c.parent = name, size, o
        c.data.materials.append(mats[m])
    return o, bpy.data.objects["review_wall"]


def pictures(rig, clip, act=None, slot=None):
    fr = [int(v) for v in os.environ["FR"].split(",")] if os.environ.get("FR") else [int(round(t * FPS)) for t in clip.ts]
    still, wall = water()
    size, paths = int(os.environ.get("SIZE", "400")), {v: [] for v in os.environ.get("VIEWS", "left,three_quarter").split(",")}
    for f in fr:
        if act:
            A.play(rig, act, slot)
            bpy.context.scene.frame_set(f)
        else:
            clip.pose(rig, f)
        way = clip.at(f / FPS) if hasattr(clip, "at") else (0.0, 0.0, 0.0)
        still.location = [-w for w in way]                                    # he is drawn in place, so water and wall go past him
        still.location.z += clip.meta.get("surface", 99.0) - SURF
        wall.hide_render = "edge" not in clip.meta
        bpy.context.view_layer.update()
        for v in paths:
            paths[v] += C.render_views(f"{PASS}_{clip.name}_{v}_f{f:03d}", views=(v,), res=(size, size), frame=(0.2, 2.2))
    for v, ps in paths.items():
        C.contact_sheet(ps, f"{PASS}_{clip.name}_{v}")
        for p in ps:
            p.unlink()
    if act:
        A.stop(rig)


def main():
    C.load_stage(FROM)
    rig = bpy.data.objects["rig"]
    R.reset_pose(rig)
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        o.hide_render = True
    A.place_poles(rig, A.FEET)
    clips = [c for c in define_clips() if not only or c.name in only]
    report, acts = {"stage": "08w_swim", "pass": PASS, "fps": FPS, "surface": SURF, "clips": {}}, {}
    if os.environ.get("ANGLES"):                                         # ANGLES=upperarm_r: that joint's angles and limits, every other frame
        n = os.environ["ANGLES"]
        with C.rig_only():
            for clip in clips:
                for f in range(0, clip.N, 2):
                    miss = clip.pose(rig, f)
                    print("ANG", clip.name, f, round(f / FPS, 2), {k: round(v) for k, v in miss.items() if v > 5}, [round(a) for a in R.local_angles(rig, n, H.ORDERS[n], H.LIMITS[n])], H.LIMITS[n])
        return
    if os.environ.get("PROBE"):
        for clip in clips:
            pictures(rig, clip)
        return
    for clip in clips:
        frames, miss = [], 0.0
        with C.rig_only():
            for f in range(clip.N + 1):
                miss = max([miss, *clip.pose(rig, f).values()])
                frames.append(A.capture(rig, names))
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        rep = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        rep.update(reach_miss_mm=round(miss, 1), markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta)
        report["clips"][clip.name] = rep
        C.log(clip.name, json.dumps({k: v for k, v in rep.items() if k not in ("markers", "additive", "loop", "meta")}))
    path = C.RENDERS / "08w_swim_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08w_swim_report", report)
    if not only:
        C.save_stage("08w_swim")
    if not os.environ.get("NO_RENDER"):
        for clip, act, slot in acts.values():
            pictures(rig, clip, act, slot)


if __name__ == "__main__":
    main()
