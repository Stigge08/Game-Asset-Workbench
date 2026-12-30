"""Stage 08v: in through a window, and out again.

    npm run char -- <character> --stage 08v
    NO_RENDER=1  ONLY=vault_window,vault_window_run  LOOK=left,front  DIAG=1 (every frame against the opening)

The village's window (art/buildings/village): sill 1.00 m, opening 1.20 m wide and up to 2.25 m, in a wall
0.30 m thick; the sill stone stands 6 cm out of the outer face. The clips are made for the bare opening:
the block's glass and the post in its middle must be gone. They work in both directions, so the stone's lip
is measured on both faces.

- vault_window (from walking or standing): left hand on the sill, a hop up to sit on it with his left side to the
  room, the legs swing in over it, and he drops onto his feet. Standing up on the sill is no way (crouched he is
  1.27 m high, the opening 1.25 m), nor is one leg after the other (the hips do not bend that far).
- break_window: standing before a closed window, two blows with the butt; vault_window follows from the same place.
- vault_window_run: from running, left hand on the sill, feet first with the knees drawn up, one movement.

The carbine stays in the right hand. As in 08d nothing moves the root: the game moves the entity by `travel`.
Axes as in 08d (Blender: the character faces -Y; d is forward distance = -y; +X is his left).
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
from mathutils import Vector  # noqa: E402

import common as C  # noqa: E402
import heft as H  # noqa: E402

D = importlib.import_module("08d_motion")
A, M, R, WA = D.A, D.M, D.R, D.WA
Key, P_, foot, walk_body, smooth = D.Key, D.P_, D.foot, D.walk_body, D.smooth

PASS = "08v-19"
FPS = M.FPS
WIN = {"sill": 1.00, "top": 2.25, "width": 1.20, "depth": 0.30, "lip": 0.065}
RIFLE = D.RIFLE_HIGH
HIGH = (20.0, 26.0, 124.0, 70.0)                                       # muzzle steeper: it turns with him between the sides


def ab(a):
    return a - 0.15                                                    # absolute place of the ball -> foot()'s d


def boxes(E):
    """What is solid round the opening whose near face lies E ahead, as (name, low corner, high corner)."""
    b, w = E + WIN["depth"], WIN["width"] / 2
    return [("sill", (-w, -b, 0.0), (w, -E, WIN["sill"])), ("lip", (-w, -b - WIN["lip"], 0.91), (w, -E + WIN["lip"], WIN["sill"])),
            ("top", (-3, -b, WIN["top"]), (3, -E, 3.2)), ("left side", (w, -b, 0.0), (3, -E, 3.2)), ("right side", (-3, -b, 0.0), (-w, -E, 3.2)),
            # the sides of the window's frame, which stay when it breaks (window_open); from either side of the wall
            ("frame left", (w - 0.065, -E - 0.19, WIN["sill"]), (w, -E - 0.11, WIN["top"])), ("frame right", (-w, -E - 0.19, WIN["sill"]), (0.065 - w, -E - 0.11, WIN["top"]))]


def points(objs):
    dg, out = bpy.context.evaluated_depsgraph_get(), []
    for o in objs:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        v = np.empty(len(me.vertices) * 3, "f")
        me.vertices.foreach_get("co", v)
        m = np.array(o.matrix_world)
        out.append((o.name, v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]))
        e.to_mesh_clear()
    return out


def against(clip, pts):
    """Per solid part: how deep the worst point is in it (mm), what it is and where (x, d, z)."""
    out = {}
    for name, lo, hi in clip.boxes:
        lo, hi, best = np.array(lo), np.array(hi), (0.0, "", None)
        for who, p in pts:
            d = np.minimum(p - lo, hi - p)
            if name in ("sill", "lip"):
                d = d[:, [1, 2]]                                       # out over the sill or back off it, not along it
            else:
                d = d[:, [1, 2]] if name == "top" else d[:, [0, 1]]
            d = d.min(1)
            ok = ((p > lo) & (p < hi)).all(1)
            if ok.any():
                k = int(np.where(ok, d, -1).argmax())
                if d[k] > best[0]:
                    best = (float(d[k]), who, [round(float(c), 2) for c in (p[k][0], -p[k][1], p[k][2])])
        if best[0] > 0:
            out[name] = [round(best[0] * 1000), best[1], best[2]]
    return out


def gun_to_head(pts):
    """Least distance (mm) between the carbine in hand and the head or helmet."""
    gun = np.concatenate([p for n, p in pts if n.startswith("rifle_generic_hand")])
    head = np.concatenate([p[::5] for n, p in pts if any(k in n for k in ("head", "helmet"))] or [np.zeros((1, 3))])
    return round(1000 * min(float(np.sqrt(((gun - q) ** 2).sum(1)).min()) for q in head[::3]))


def plant(rig, W, fingers, t0, t1, off_in, off_out, ease=0.12):
    """Left hand on the sill from t0 to t1, coming from and going to an offset."""
    def hands(t, rig_=None):
        w = W + (off_in * (1 - smooth(min(1.0, max(0.0, (t - t0 + ease) / ease)))) if t < t0 else
                 off_out * smooth(min(1.0, (t - t1) / ease)) if t > t1 else Vector())
        tip = 0.0
        if rig_ is not None:                                           # up on the fingers when the wrist bends no further
            d = W - rig_.pose.bones["upperarm_l"].head
            lean = math.degrees(math.atan2(Vector((d.x, d.y, 0.0)).dot(fingers), -d.z))
            tip = math.radians(min(60.0, max(0.0, (90.0 - lean) - 56.0)))
        return {"l": M.flat_hand(rig, "l", w + Vector((0, 0, 0.17 * math.sin(tip))), fingers * math.cos(tip) - Vector((0, 0, math.sin(tip))))}
    hands.two_pass = True
    return hands


def record(E, T, seconds, speed, **kw):
    return {"travel": {"forward": T, "left": 0.0, "up": 0.0}, "referenceSpeed": speed, "pairedWith": "rifle_generic",
            "traversal": dict(fixture="window_village", obstacleHeight=WIN["sill"], obstacleDepth=WIN["depth"], openingWidth=WIN["width"], openingTop=WIN["top"],
                              entryDistance=E, exitDistance=round(T - E - WIN["depth"], 3), approachSpeed=speed, hand="l", **kw)}


# ------------------------------------------------------------------ from walking
def window_walk(rig, E=0.90):
    T, TT = 2.24, 2.4
    v = T / TT
    R0 = dict(walk_body(0.0), arm_r=RIFLE)
    tp, tr = 0.54, 1.30

    def step(t, d, z, body, fl, fr, turn=0.0, tx=0.0):
        """Pelvis d ahead of the start, z over its standing height, turned (minus: to his right); feet in the world."""
        return Key(t, dict(body, pelvis=(tx, -(d - v * t), z, turn, 0.0)), {"l": fl, "r": fr})

    def air(t, d, z, turn, tx, left, right, back=0.0, plant_r=None, **kw):
        """Off the ground; each foot as he sees it: (ahead of the pelvis, height over the ground, toe pitch, to his left)."""
        body = dict({**walk_body(0.5), **dict(arm_r=HIGH, ik_l=1.0, open_l=1.0, hinge=-back, flex=20.0, head_x=2.0), **kw})
        a, fs_ = math.radians(turn), {}
        for s, sx, q in (("l", 1, left), ("r", -1, right)):
            if q is None:
                fs_[s] = plant_r
                continue
            side = q[3] if len(q) > 3 else sx * 0.10
            x, dd = tx + q[0] * math.sin(a) + side * math.cos(a), d + q[0] * math.cos(a) - side * math.sin(a)
            fs_[s] = foot(s, ab(dd), q[2] if len(q) > 2 else 0.0, lift=q[1], dx=sx * (x - A.FEET[s].ball.x), yaw=6.0 + sx * turn)
        return step(t, d, z, body, fs_["l"], fs_["r"], turn, tx)
    gnd = lambda s, d, p=0.0, z=0.0, x=0.0: foot(s, ab(d), p, lift=z, dx=x)               # noqa: E731
    w = lambda ph, **kw: dict({**walk_body(ph), "arm_r": HIGH, **kw})                             # noqa: E731
    keys = [
        step(0.00, 0.00, -0.02, R0, gnd("l", 0.55, 15.0), gnd("r", -0.18, -25.0), -4.0),
        step(0.16, 0.20, -0.02, w(0.12, arm_l=(24.0, 20.0, 70.0, 0.0), head_x=6.0), gnd("l", 0.55), gnd("r", 0.05, -20.0, 0.10)),
        step(0.36, 0.34, -0.04, w(0.35, arm_l=(24.0, 40.0, 90.0, -20.0), head_x=10.0, ik_l=0.8, open_l=0.8, hinge=8.0), gnd("l", 0.55, -10.0), gnd("r", 0.50), -16.0, 0.02),
        step(0.54, 0.41, -0.10, w(0.5, ik_l=1.0, open_l=1.0, head_x=6.0, hinge=12.0, flex=12.0, head_z=18.0), foot("l", ab(0.56), -26.0, lift=0.12, dx=-0.10, yaw=-34.0), foot("r", ab(0.50), -8.0, yaw=30.0), -46.0, 0.09),
        # side on to the wall before a leg comes up: the knees rise along the wall, not into it
        air(0.70, 0.56, 0.06, -84.0, 0.15, (0.42, 0.78, -5.0, 0.06), None, back=12.0, head_z=30.0, plant_r=foot("r", ab(0.50), -40.0, yaw=64.0)),
        air(0.79, 0.67, 0.14, -86.0, 0.18, (0.62, 1.07, 0.0, 0.08), (0.12, 0.40, -30.0), back=26.0, head_z=34.0, flex=28.0),
        air(0.90, 0.80, 0.14, -82.0, 0.175, (0.60, 1.07), (0.44, 1.02, -12.0), back=26.0, head_z=36.0, flex=32.0),
        air(1.02, 0.91, 0.11, -74.0, 0.165, (0.655, 1.04), (0.52, 1.07, -5.0), back=27.0, head_z=34.0, flex=36.0),
        air(1.16, 1.00, 0.10, -50.0, 0.135, (0.75, 0.90), (0.62, 1.06), back=24.0, head_z=24.0, flex=35.0),
        air(1.30, 1.11, 0.10, -24.0, 0.12, (0.66, 0.70), (0.68, 0.96), back=12.0, head_z=12.0, flex=26.0, arm_l=(30.0, -10.0, 80.0, 0.0)),
        air(1.44, 1.29, 0.08, -8.0, 0.05, (0.54, 0.50), (0.60, 0.50, 4.0), back=-2.0, flex=24.0, ik_l=0.25, arm_l=(34.0, 8.0, 88.0, 0.0)),
        air(1.57, 1.49, 0.01, -2.0, 0.02, (0.40, 0.30), (0.52, 0.13, 6.0), back=-18.0, ik_l=0.0, open_l=0.5, arm_l=(32.0, 5.0, 65.0, 0.0), flex=22.0),
        step(1.68, 1.65, -0.13, w(0.6, hinge=28.0, flex=20.0, head_x=-8.0, arm_l=(28.0, -5.0, 60.0, 10.0)), gnd("l", 1.84, -10.0, 0.17), gnd("r", 2.05, 4.0)),
        step(1.82, 1.79, -0.20, w(0.6, hinge=30.0, flex=20.0, head_x=-6.0, arm_l=(26.0, 0.0, 55.0, 10.0)), gnd("l", 1.98, -14.0, 0.07), gnd("r", 2.05)),
        step(2.04, 1.95, -0.11, w(0.75, hinge=17.0, flex=11.0), gnd("l", 2.28, -8.0, 0.08), gnd("r", 2.05, -4.0)),
        step(2.24, 2.09, -0.04, w(0.9), gnd("l", 2.60, 6.0, 0.06), gnd("r", 2.05, -12.0), -2.0),
        step(TT, T, -0.02, R0, gnd("l", T + 0.55, 15.0), gnd("r", T - 0.18, -25.0), -4.0),
    ]
    meta = record(E, T, TT, 1.4, technique="sit_and_swing", leadLeg="l")
    meta["traversal"]["approachSpeed"] = round(v, 3)                    # slower than the walk it comes from: he sits down on the way
    meta["note"] = "from walking or standing; carbine in the right hand; starts and ends on the walk's foot_l_down phase; move the entity forward by travel at the end"
    W = Vector((0.27, -(E + 0.19), WIN["sill"] + 0.085))
    clip = D.TClip("vault_window", keys, v=v, meta=meta, hands=plant(rig, W, Vector((0.45, -0.9, 0)).normalized(), tp, tr, Vector((-0.02, 0.12, 0.22)), Vector((0.05, -0.14, 0.20)), 0.16),
                   pivot=Vector((0, 0, 1.0)), follow=True,
                   markers=[("foot_l_down", 0.0), ("foot_r_down", 0.36), ("hand_l_down", tp), ("foot_r_down", 1.68), ("foot_l_down", TT)])
    clip.gait, clip.T, clip.boxes, clip.E = "walk", T, boxes(E), E
    return clip


# ------------------------------------------------------------------ from running
def window_run(rig, E=1.42):
    v, T = 3.5, 3.383
    TT = 29 / FPS
    BREAK = round(8 / FPS, 4)                                           # the leading boot meets the glass (measured: glass_reached_at_frame)
    R0 = walk_body(0.0, run=True, arm_r=RIFLE, open_l=0.0)
    tp, tr = round((E - 0.25) / v, 3), round((E + 0.27) / v, 3)

    def rb(G=(0.0, 0.0, 0.0), **kw):
        return dict(R0, G=(*G, 0.0, 0.0, 0.0), **kw)
    keys = [
        Key(0.00, P_(R0, pz=-0.03), {"l": foot("l", 0.38, 5.0), "r": foot("r", -0.25, -35.0, lift=0.32)}),
        Key(0.09, P_(rb(hinge=16.0, flex=12.0, arm_l=(24.0, 40.0, 40.0, 0.0)), pz=-0.14), {"l": foot("l", 0.38), "r": foot("r", -0.02, -58.0, lift=0.38)}),
        Key(0.19, P_(rb(hinge=0.0, flex=8.0, head_x=10.0, arm_l=(22.0, 70.0, 20.0, -20.0), ik_l=0.9, open_l=0.8), pz=0.04, yaw=0.0),
            {"l": foot("l", 0.38, -52.0, lift=0.02), "r": foot("r", 0.55, -10.0, lift=0.72, dx=-0.10)}),
        Key(0.26, P_(rb(hinge=-30.0, flex=36.0, head_x=8.0, ik_l=1.0, open_l=1.0, G=(0.0, 8.0, -12.0)), pz=0.19, yaw=-4.0),
            {"l": foot("l", -0.06, -30.0, lift=0.74, dx=-0.12), "r": foot("r", 0.66, 0.0, lift=1.11, dx=-0.06)}),
        Key(0.32, P_(rb(hinge=-32.0, flex=38.0, head_x=8.0, head_z=8.0, ik_l=1.0, open_l=1.0, G=(0.0, 10.0, -22.0)), pz=0.22, yaw=-4.0),
            {"l": foot("l", 0.42, -10.0, lift=1.10, dx=-0.10), "r": foot("r", 0.72, 0.0, lift=1.10, dx=-0.06)}),
        Key(0.39, P_(rb(hinge=-32.0, flex=34.0, head_x=8.0, head_z=12.0, ik_l=1.0, open_l=1.0, G=(0.0, 10.0, -26.0)), pz=0.21, yaw=-4.0),
            {"l": foot("l", 0.76, 0.0, lift=1.04, dx=-0.06), "r": foot("r", 0.93, 0.0, lift=0.95, dx=-0.06)}),
        Key(0.47, P_(rb(hinge=-12.0, flex=26.0, head_x=4.0, head_z=10.0, ik_l=1.0, open_l=0.8, arm_l=(34.0, 30.0, 50.0, 0.0), G=(0.0, 7.0, -18.0)), pz=0.195, yaw=-2.0),
            {"l": foot("l", 0.72, 0.0, lift=0.76, dx=-0.02), "r": foot("r", 0.90, 5.0, lift=0.52)}),
        Key(0.54, P_(rb(hinge=10.0, flex=20.0, head_z=5.0, ik_l=0.4, open_l=0.5, arm_l=(34.0, 5.0, 60.0, 0.0), G=(0.0, 4.0, -8.0)), pz=0.11),
            {"l": foot("l", 0.46, -5.0, lift=0.48), "r": foot("r", 0.70, 8.0, lift=0.20)}),
        Key(0.60, P_(rb(hinge=28.0, flex=18.0, head_x=-2.0, arm_l=(24.0, -20.0, 50.0, 10.0)), pz=-0.09),
            {"l": foot("l", ab(2.42), -10.0, lift=0.30, dx=-0.02), "r": foot("r", ab(2.62), 8.0, dx=0.03)}),
        Key(0.69, P_(dict(walk_body(0.62, run=True), arm_r=RIFLE, hinge=24.0, flex=14.0), pz=-0.19, yaw=5.0),
            {"l": foot("l", ab(2.80), -15.0, lift=0.30), "r": foot("r", ab(2.62), 0.0, dx=0.03)}),
        Key(0.80, P_(dict(walk_body(0.78, run=True), arm_r=RIFLE), pz=-0.11, yaw=0.0),
            {"l": foot("l", ab(3.40), 0.0, lift=0.30), "r": foot("r", ab(2.62), -40.0, dx=0.03)}),
        Key(0.90, P_(dict(walk_body(0.90, run=True), arm_r=RIFLE), pz=-0.07), {"l": foot("l", ab(3.80), 5.0, lift=0.08), "r": foot("r", ab(2.66), -62.0, lift=0.10)}),
        Key(TT, P_(R0, pz=-0.03), {"l": foot("l", T + 0.38, 5.0), "r": foot("r", T - 0.25, -35.0, lift=0.32)}),
    ]
    for k in keys:                                                     # in flight the feet are given from the travelling pelvis
        if 0.25 < k.t < 0.55:
            k.feet = {s: ("std", (sp[1][0], sp[1][1] - v * k.t) + tuple(sp[1][2:])) for s, sp in k.feet.items()}
    meta = record(E, T, TT, v, technique="feet_first", leadLeg="r")
    meta["note"] = "run speed, carbine in the right hand; starts and ends on the run's foot_l_down phase; move the entity forward by travel at the end"
    W = Vector((0.37, -(E + 0.08), WIN["sill"] + 0.088))
    clip = D.TClip("vault_window_run", keys, v=v, meta=meta, hands=plant(rig, W, Vector((0.52, -0.85, 0)).normalized(), tp, tr, Vector((0, 0.10, 0.16)), Vector((0.16, -0.44, 0.38)), 0.06),
                   pivot=Vector((0, 0, 1.0)), follow=True,
                   markers=[("foot_l_down", 0.0), ("window_break", BREAK), ("hand_l_down", tp), ("foot_r_down", 0.60), ("foot_l_down", round(TT, 4))])
    clip.gait, clip.T, clip.boxes, clip.E = "run", T, boxes(E), E
    return clip


# ------------------------------------------------------------------ the glass
class Smash(WA.Clip):
    """Weapon clip whose left foot can step: body keys step_l (lift, m) and toe_l (degrees, toe up)."""
    gait, v, fixture, floor_from, additive = None, None, None, None, False

    def pose(self, rig, f, lift=0.0):
        plain = WA.pose_body

        def stepping(r, b, w):
            plain(r, b, w)
            for s in "lr":                                             # l about the heel (toe up), r about the ball (heel up)
                z, a = b.get(f"step_{s}", 0.0), b.get(f"toe_{s}", 0.0)
                if abs(z) + abs(a) < 1e-5:
                    continue
                P = r.pose.bones[f"ctrl_foot_ik_{s}"]
                M_ = P.matrix.copy()
                off = M_ @ A.FEET[s].M0.inverted()
                c = off @ (A.FEET[s].heel if a > 0 else A.FEET[s].ball)
                turn = WA.Matrix.Translation(c) @ WA.Matrix.Rotation(math.radians(-a), 4, (off.to_3x3() @ Vector((1, 0, 0))).normalized()) @ WA.Matrix.Translation(-c)
                P.matrix = WA.Matrix.Translation(Vector((0, 0, z))) @ turn @ M_
                bpy.context.view_layer.update()
                if a < 0:
                    R.rotate(r, f"ball_{s}", Vector((-1, 0, 0)), -a)
            D.place_poles(r)                                          # the knees go with the lunge
        WA.pose_body = stepping
        try:
            return super().pose(rig, f)
        finally:
            WA.pose_body = plain


def smash(rig, E=0.90):
    """break_window: a step in, two blows with the butt (through the pane and the post; the second takes what is left) and back."""
    body = WA.Body(rig)
    W = {slot: WA.Weapon(wid) for slot, wid in WA.LOADOUT.items()}
    for slot, x in W.items():
        x.slot = slot
    WA.heavy_draw = lambda *a: []
    held = next(c for c in WA.define_clips(rig, body, W)[0] if c.name == "ready_medium")
    held.prepare(rig, body)
    k0, rifle = held.keys[0], W["medium"]
    ready = dict(k0.body, step_l=0.0, toe_l=0.0, step_r=0.0, toe_r=0.0)
    butt = rifle.nodes["stock_butt"].translation

    def at(d, x, z, fwd, up):
        """Weapon with its butt pad at (x, d ahead, z) in the world, muzzle along fwd."""
        F = WA.frame(Vector(), Vector(fwd), Vector(up))
        F.translation = Vector((x, -d, z)) - F.to_3x3() @ butt
        return lambda r, b: F.copy()

    def b(**kw):
        return dict(ready, **kw)
    lunge = dict(toe_r=-28.0, step_r=0.012, foot_l=(0.02, -0.46, 8.0), foot_r=ready["foot_r"])
    wind = b(foot_l=(0.02, -0.26, 8.0), step_l=0.08, toe_l=8.0, pelvis=(0.0, 0.06, -0.06, -42.0, 0.0), twist=-20.0, flex=6.0, hinge=0.0, head_z=44.0, head_x=4.0)
    hit = b(**lunge, pelvis=(0.0, -0.35, -0.11, 12.0, 0.0), twist=20.0, flex=10.0, hinge=12.0, head_z=-26.0, head_x=-2.0)
    draw = b(**lunge, pelvis=(0.0, -0.10, -0.08, -34.0, 0.0), twist=-16.0, flex=6.0, hinge=3.0, head_z=36.0, head_x=4.0)
    hit2 = b(**lunge, pelvis=(-0.03, -0.36, -0.14, 14.0, 0.0), twist=21.0, flex=12.0, hinge=14.0, head_z=-28.0, head_x=-2.0)
    out = b(toe_r=-8.0, step_r=0.006, foot_l=(0.02, -0.24, 9.0), step_l=0.06, toe_l=4.0, pelvis=(0.0, -0.08, -0.05, -8.0, 0.0), twist=2.0, flex=9.0, head_z=6.0)

    # the left hand may roll round the handguard (its middle 3 cm over the palm)
    HOLDS = [("node", "support_hand", WA.Matrix.Translation((0, 0, 0.03)) @ WA.Matrix.Rotation(math.radians(a), 4, "Y") @ WA.Matrix.Translation((0, 0, -0.03)))
             for a in (0, -25, 25, -50, 50, -75, 75, -100, 100)]

    def best(bd, d, x, z, fwd, roll0=None, low=1.40, holds=None, turn=60, axs=(-0.12, 0.0, 0.12), azs=(-0.15, 0.0, 0.15)):
        """The roll about the bore, and a small change of its direction, that both arms reach best with the bore clear of the head."""
        WA.pose_body(rig, bd, 0.0)
        head = body.eye() + Vector((0.03, 0.07, 0.03))
        found = None
        for ax in axs:
            for az in azs:
                f_ = Vector((fwd[0] + ax, fwd[1], fwd[2] + az)).normalized()
                side = f_.cross(Vector((1, 0, 0))).normalized()                # roll 0: the sights away from +X
                for deg in range(0, 360, 20):
                    if roll0 is not None and abs((deg - roll0 + 180) % 360 - 180) > turn:
                        continue
                    up = WA.Quaternion(f_, math.radians(deg)) @ side
                    Wm = at(d, x, z, f_, up)(None, None)
                    a, b_ = Wm @ butt, Wm @ rifle.nodes["muzzle"].translation
                    k = max(0.0, min(1.0, (head - a).dot(b_ - a) / (b_ - a).length_squared))
                    clear = (head - a - (b_ - a) * k).length
                    sc = 900.0 * max(0.0, 0.275 - clear) + 500.0 * max(0.0, (Wm @ rifle.nodes["support_hand"].translation).z - low)
                    hold = None
                    if found and sc >= found[0]:
                        continue
                    for sd, sx, rolls in (("r", -1, (None,)), ("l", 1, holds or HOLDS)):
                        one = None
                        for h, q in ((h, q) for h in rolls for q in WA.pole_grid(sx)[::3]):
                            T = WA.grip_target(rig, Wm) if sd == "r" else WA.node_target(rig, "l", Wm, rifle.nodes["support_hand"] @ h[2])
                            WA.place_poles(rig, {sd: q})
                            e = WA.reach_report(rig, {sd: T})[sd]
                            v_ = e["reach_err_mm"] + 2.0 * e["frame_err_deg"] + 3.0 * WA.arm_overshoot(rig, sd)
                            if one is None or v_ < one:
                                one, hold = v_, h
                        sc += one
                        rig[f"ik_arm_{sd}"] = 0.0
                        if found and sc > found[0]:
                            break
                    if found is None or sc < found[0]:
                        found = (sc, f_.copy(), up.copy(), deg, round(clear, 3), hold)
        C.log("butt stroke", f"d {d} score {found[0]:.0f} bore {[round(c, 2) for c in found[1]]} roll {found[3]} left hand {HOLDS.index(found[5])} clear of the head {found[4]}")
        return at(d, x, z, found[1], found[2]), found[3], found[5]
    G = lambda t, bd, W_, L: WA.Key(t, bd, W_, "grip", L, {})            # noqa: E731
    # muzzle up and to the left past the head, the butt driven forward from the right hip
    wide = dict(axs=(-0.3, -0.15, 0.0, 0.15, 0.3), azs=(-0.15, 0.0, 0.15, 0.3))
    W_hit, r_hit, L1 = best(hit, 1.13, 0.05, 1.25, (0.54, 0.74, 0.38), **wide)
    # the second blow keeps the hold of the first, lower and more to his right: the same way in and out for the left hand
    W_hit2, L2 = (lambda r, b: WA.Matrix.Translation((-0.07, -0.01, -0.05)) @ W_hit(r, b)), L1
    W_wind, r_wind, L0 = best(wind, -0.02, -0.30, 1.16, (0.55, -0.60, 0.42))
    W_draw, _, L3 = best(draw, 0.14, -0.29, 1.15, (0.55, -0.62, 0.42), r_wind)
    W_out, _, L4 = best(out, 0.26, -0.26, 1.14, (0.50, -0.70, 0.45), r_wind, turn=20)
    lift_ = b(foot_l=(0.03, -0.12, 9.0), step_l=0.04, pelvis=(0.0, 0.0, -0.045, -14.0, 0.0), twist=-4.0, head_z=12.0)
    W_lift, _, L5 = best(lift_, 0.20, -0.22, 1.16, (0.30, -0.70, 0.50), r_wind)
    keys = [WA.Key(0.0, ready, k0.W, "grip", "support", dict(k0.poles)), G(0.16, lift_, W_lift, L5), G(0.34, wind, W_wind, L0), G(0.48, hit, W_hit, L1), G(0.56, hit, lambda r, b: WA.Matrix.Translation((0.0, 0.035, 0.0)) @ W_hit(r, b), L1),
            G(0.82, draw, W_draw, L3), G(0.96, hit2, W_hit2, L2), G(1.04, hit2, lambda r, b: WA.Matrix.Translation((0.0, 0.04, 0.01)) @ W_hit2(r, b), L2), G(1.34, out, W_out, L4), WA.Key(1.66, ready, k0.W, "grip", "support", dict(k0.poles))]
    BLOW = (0.4667, 0.9333)                                             # the butt meets the pane (butt_in_glass_at_frames in the report)
    clip = Smash("break_window", rifle, keys, markers=[("window_break", BLOW[0]), ("window_clear", BLOW[1])])
    clip.boxes, clip.E, clip.T, clip.butt = boxes(E), E, 0.0, butt
    clip.meta = {"pairedWith": "rifle_generic", "note": "standing before a closed window, carbine in both hands; the same distance from the wall as vault_window; starts and ends in ready_medium",
                 "traversal": dict(fixture="window_village", obstacleHeight=WIN["sill"], obstacleDepth=WIN["depth"], openingWidth=WIN["width"], openingTop=WIN["top"], entryDistance=E)}
    clip.prepare(rig, body)
    return clip


# ------------------------------------------------------------------ main
def wall(clip, cut=False):
    """Review-only wall with the opening."""
    out = [M.fixture_box((Vector(lo), Vector(hi))) for lo, hi in [(b[1], b[2]) for b in clip.boxes if b[0] in ("sill", "lip")]]
    E, b, w = clip.E, clip.E + WIN["depth"], WIN["width"] / 2
    for lo, hi in (((-w, -b, WIN["top"]), (w, -E, 2.5)), ((-1.35, -b, 0), (-w, -E, 2.5)), ((w, -b, 0), (1.35, -E, 2.5)))[:2 if cut else 3]:
        out.append(M.fixture_box((Vector(lo), Vector(hi))))
    return out


def main():
    C.load_stage(os.environ.get("BASE_STAGE", "08w_swim"))
    rig = bpy.data.objects["rig"]
    A.stop(rig)
    R.reset_pose(rig)
    bpy.context.view_layer.update()
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rr["limits_local_xyz_deg"], rr["limit_euler_order"]
    WA.LIMITS.update(limits)                                            # the arms of break_window are chosen inside them
    WA.LIMITS["_orders"] = orders
    names, objs = A.deform_names(rig), M.mesh_objects()
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    props = D.Props(rig)
    props.place(None, 0)
    only = os.environ.get("ONLY", "vault_window,vault_window_run,break_window").split(",")
    clips = [D.join_gait(rig, c, c.gait, c.T) for c in (window_walk(rig), window_run(rig)) if c.name in only]
    if "break_window" in only:
        with C.rig_only():
            clips.append(smash(rig))
    report, acts = {"stage": "08v_window_vault", "pass": PASS, "fps": FPS, "clips": {}, "solve": {}}, {}
    for clip in clips:
        report["solve"][clip.name + "_pelvis_lowered_mm"] = D.fit_travel(rig, clip) if clip.gait == "run" else None
        frames, misses = [], []
        with C.rig_only():
            for f in range(clip.N + 1):
                clip.pose(rig, f)
                frames.append(A.capture(rig, names))
                if clip.gait is None:                                  # how well the left hand holds the handguard
                    h, T = rig.pose.bones["hand_l"].matrix, rig.pose.bones["ctrl_hand_ik_l"].matrix
                    misses.append((round(1000 * (h.translation - T.translation).length), round(WA.qangle(h, T))))
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, limits, orders)
        A.play(rig, act, slot)
        worst, top, side, glass, butts, near = {}, 0.0, [0.0, 0.0], None, [], []
        lim = {}
        for f in range(clip.N + 1):
            bpy.context.scene.frame_set(f)
            props.place_08d(clip, f)
            pts = points([o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and (o in objs or ":" in o.name)])
            hit = against(clip, pts)
            if clip.gait is None:
                butts.append(round(-(props.hand["medium"].matrix_world @ clip.butt).y - clip.E - 0.15, 3))
                near.append(gun_to_head(pts))
            for k, x in hit.items():
                if x[0] > worst.get(k, [0])[0]:
                    worst[k] = x + [f]
            if glass is None and any(((p[:, 1] < -clip.E - WIN["depth"] / 2) & (np.abs(p[:, 0]) < 0.6) & (p[:, 2] > 1.05)).any() for _, p in pts):
                glass = f
            for _, p in pts:
                q = p[(p[:, 1] > -clip.E - WIN["depth"]) & (p[:, 1] < -clip.E)]
                if len(q):
                    top, side = max(top, float(q[:, 2].max())), [min(side[0], float(q[:, 0].min())), max(side[1], float(q[:, 0].max()))]
            if os.environ.get("DIAG"):
                bad = {}
                for n, li in limits.items():
                    a = R.local_angles(rig, n, orders[n], li)
                    o = [round(max(li[k][0] - a[k], a[k] - li[k][1], 0.0)) for k in range(3)]
                    if max(o) > 1:
                        bad[n] = o
                pel = rig.pose.bones["pelvis"].head
                print(f"[DIAG {clip.name} f{f:02d}] pelvis d {-pel.y:.2f} z {pel.z:.2f} hit {json.dumps(hit)} over {json.dumps(bad)}")
        A.stop(rig)
        props.place(None, 0)
        if butts:
            out.update(left_hand_miss_mm_deg=misses, butt_past_glass_m=butts, gun_to_head_mm=near)
        out.update(opening_penetration_mm=worst, glass_reached_at_frame=glass, highest_in_opening_m=round(top, 3), from_side_to_side_m=[round(x, 3) for x in side],
                   markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta)
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("meta", "markers")}))
    C.write_report("08v_window_vault_report", report)
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        o.hide_render = True
    if not os.environ.get("ONLY"):
        C.save_stage("08v_window_vault")
    if os.environ.get("NO_RENDER"):
        return
    D.PASS = PASS
    M.floor_plane()
    for clip, act, slot in acts.values():
        fr = [0, 8, 13, 16, 20, 23, 26, 30, 34, 38, 42, 46, 50, 58] if clip.gait == "walk" else [2, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 21] if clip.gait else [0, 5, 8, 10, 12, 13, 15, 19, 22, 25, 29, 33, 41, 50]
        if os.environ.get("FRAMES"):
            fr = [int(x) for x in os.environ["FRAMES"].split(",")]
        for view in os.environ.get("LOOK", "left,back,three_quarter_high").split(","):
            parts = wall(clip, view == "left")
            for k, part in enumerate((fr[:7], fr[7:])):
                D.PASS = f"{PASS}{'ab'[k]}"
                D.strip08d(rig, act, slot, props, clip, part, view, res=(520, 520), frame=(-0.05, 2.4), target_y=-(clip.E + 0.15))
            for o in parts:
                bpy.data.objects.remove(o)


if __name__ == "__main__":
    main()
