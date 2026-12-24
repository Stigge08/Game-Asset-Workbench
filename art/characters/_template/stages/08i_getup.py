"""Stage 08i: the fallen soldier gets up (asset contract section 6, "Downed after a ragdoll").

    npm run char -- <character> --stage 08i
    NO_RENDER=1 ...   skip the review renders and save
    PROBE=1 ...       key poses only (or the frames in FR=0,5,...): joint limits, contact and pictures (does not save)

Loads 08h_prone and adds downed_get_up, hands free with the weapons stowed: from downed_wave's first pose
he pushes up from the elbow onto the left hand, plants the right foot, lifts the hips and swings the left
leg under him, comes up through a half kneel over the right foot and steps back into idle's first pose.
The origin stays where it was: under the hips lying down, between the feet standing.
Posed in the world like 08h. Axes as in 08c (Blender: the character faces -Y).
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
from mathutils import Vector  # noqa: E402

import common as C  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D = importlib.import_module("08d_motion")
G = importlib.import_module("08g_revive")
H = importlib.import_module("08h_prone")

PASS = "08i-3"
FPS, SIDES, X, Y, Z = M.FPS, M.SIDES, H.X, H.Y, H.Z
ankle = H.ankle


class Clip(H.Clip):
    """08h clip with both hands on their own targets in the world and no weapon."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.meta.pop("pairedWith")

    def pose(self, rig, f, lift=0.0):
        b, r, l_ = self.at(f / FPS)
        H.pose(rig, b, left=l_, right=r)
        return b, r, l_


def first_pose(rig, names, clip):
    act = bpy.data.actions[clip]
    A.play(rig, act, act.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    P = rig.pose.bones
    out = A.capture(rig, names), {s: P[f"hand_{s}"].matrix.copy() for s, _ in SIDES}, {s: P[f"lowerarm_{s}"].head.copy() for s, _ in SIDES}
    A.stop(rig)
    return out


def at_elbows(rig, b, hands, elbows):
    """b with the elbows turned to where the neighbouring clip has them."""
    H.pose(rig, b)
    out = dict(b)
    for s, sx in SIDES:
        P, B = rig.pose.bones, rig.data.bones
        c, _, a = H.joint_circle(P[f"upperarm_{s}"].head.copy(), hands[s].translation, B[f"upperarm_{s}"].length, B[f"lowerarm_{s}"].length)
        down = -Z + Y * 1.5 * max(0.0, -a.z) ** 2
        down = (down - a * down.dot(a)).normalized()
        e = elbows[s] - c
        out[f"phi_{s}"] = math.degrees(math.atan2(e.dot(sx * a.cross(down)), e.dot(down)))
    return out


def define(rig, names):
    lie, lie_h, lie_e = first_pose(rig, names, "downed_wave")
    end, end_h, end_e = first_pose(rig, names, "idle")
    h = lambda s, *v, **kw: G.hand_matrix(rig, s, G.hand(*v, **kw))        # noqa: E731
    base = dict(H.BASE, gnd_l=0.0, gnd_r=0.0, kg_l=0.0, kg_r=0.0, kn_l=8.0, kn_r=8.0, curl_l=0.6, curl_r=0.9)
    k0 = dict(base, pelvis=(0.0, 0.013, 0.193, 2.0, 0.0), hinge=-76.0, flex=22.0, neck=5.0, head_x=0.0, head_z=-14.0, twist=6.0,
              foot_l=ankle(0.360, -0.873, 0.131, pitch=63.0, yaw=-8.0), foot_r=ankle(0.291, -0.529, 0.103, pitch=5.0, yaw=-5.0), kn_l=0.0, kn_r=0.0)
    k0 = at_elbows(rig, k0, lie_h, lie_e)
    # the raised arm is thrown forward over the knee and pulls the trunk up; the elbow becomes a flat hand
    # out to the side. The left heel stays where it lies until the leg folds
    plant = h("l", 0.50, -0.05, 0.122, yaw=62.0, tip=8.0)
    sit = dict(base, pelvis=(0.01, 0.02, 0.195, 4.0, 0.0), hinge=-50.0, flex=36.0, twist=8.0, lean=6.0, neck=4.0, head_x=4.0, head_z=8.0, clav_l=-4.0,
               foot_l=k0["foot_l"], foot_r=ankle(0.25, -0.40, 0.100, yaw=6.0), kn_l=10.0, phi_l=25.0, phi_r=20.0, curl_l=0.2, curl_r=0.5)
    # hips off the ground, hung between a straight left arm and the right foot; the left leg folds
    lift = dict(base, pelvis=(0.07, 0.07, 0.365, 8.0, 0.0), hinge=-28.0, flex=40.0, twist=10.0, lean=16.0, neck=6.0, head_x=12.0, head_z=6.0, clav_l=-10.0,
                foot_l=ankle(0.24, -0.30, 0.20, pitch=-10.0, toe=10.0), foot_r=ankle(0.22, -0.38, 0.100, yaw=8.0), kn_l=38.0, phi_l=15.0, phi_r=20.0, curl_l=0.2, curl_r=0.6)
    # the chest comes over the right knee while the foot passes between the hips and the planted hand
    through = dict(base, pelvis=(0.08, 0.07, 0.515, 6.0, 0.0), hinge=5.0, flex=58.0, twist=8.0, lean=34.0, neck=2.0, head_x=8.0, clav_l=-12.0,
                   foot_l=ankle(0.215, 0.12, 0.29, pitch=-34.0, yaw=-6.0, toe=25.0), foot_r=ankle(0.215, -0.36, 0.099, yaw=8.0), kn_l=36.0, phi_l=15.0, phi_r=15.0, curl_l=0.2)
    # the toes land behind him and take over from the hand, then the knee comes down
    kneel = dict(base, pelvis=(-0.01, 0.02, 0.562, 0.0, 0.0), hinge=24.0, flex=20.0, twist=-2.0, neck=0.0, head_x=2.0,
                 foot_l=ankle(0.15, 0.44, 0.212, pitch=-66.0, yaw=4.0, toe=55.0), foot_r=ankle(0.20, -0.33, 0.098, yaw=8.0), phi_l=45.0, phi_r=30.0)
    # he gathers himself over the right foot and pushes the hand down on the knee
    gather = dict(kneel, pelvis=(-0.04, -0.05, 0.585, 0.0, 0.0), hinge=32.0, flex=16.0, neck=-6.0, head_x=-8.0)
    rise = dict(base, pelvis=(-0.06, -0.10, 0.76, 0.0, 0.0), hinge=35.0, flex=16.0, neck=-8.0, head_x=-12.0, phi_l=40.0, phi_r=30.0,
                foot_l=ankle(0.15, 0.33, 0.245, pitch=-62.0, yaw=8.0, toe=40.0), foot_r=ankle(0.20, -0.33, 0.098, yaw=8.0))
    up = dict(base, pelvis=(-0.03, -0.05, 0.955, 0.0, 0.0), hinge=14.0, flex=8.0, neck=-4.0, head_x=-6.0,
              foot_l=ankle(0.163, -0.101, 0.104, yaw=12.0), foot_r=ankle(0.19, -0.30, 0.115, pitch=-12.0, yaw=8.0, toe=10.0), phi_l=20.0, phi_r=20.0)
    k1 = dict(base, pelvis=(-0.06, 0.005, 1.008, 0.0, 0.0), foot_l=ankle(0.163, -0.101, 0.104, yaw=12.0), foot_r=ankle(0.133, -0.013, 0.095, yaw=-7.0), curl_l=1.0, curl_r=1.0)
    k1 = at_elbows(rig, k1, end_h, end_e)
    sink = dict(k1, pelvis=(-0.085, -0.005, 0.978, 0.0, -1.5), hinge=5.0, flex=5.0, head_x=3.0)       # the weight lands on the right foot

    def on_knee(b, tip=20.0):
        """Right palm on top of the knee pad, fingers over its front, in body pose b."""
        H.pose(rig, b)
        k = rig.pose.bones["calf_r"].head
        return h("r", k.x + 0.005, -k.y - 0.025, k.z + 0.200, yaw=2.0, tip=tip)
    g = lambda m: ("g", m)                                                  # noqa: E731
    side = lambda y, z, tip: g(h("l", 0.30, y, z, yaw=10.0, tip=tip))      # noqa: E731
    return Clip("downed_get_up", [
        H.Key(0.00, k0, lie_h["r"], g(lie_h["l"])),
        H.Key(0.38, sit, h("r", -0.24, 0.41, 0.70, yaw=2.0, tip=-6.0), g(plant)),
        H.Key(0.66, lift, h("r", -0.23, 0.50, 0.74, yaw=2.0, tip=4.0), g(plant)),
        H.Key(0.94, through, on_knee(through), g(plant)),
        H.Key(1.20, kneel, on_knee(kneel), side(0.20, 0.52, 45.0)),
        H.Key(1.32, gather, on_knee(gather), side(0.26, 0.54, 45.0)),
        H.Key(1.62, rise, on_knee(rise, 22.0), side(0.24, 0.72, 50.0)),
        H.Key(1.98, up, end_h["r"], g(end_h["l"])),
        H.Key(2.16, sink, end_h["r"], g(end_h["l"])),
        H.Key(2.40, k1, end_h["r"], g(end_h["l"]))],
        join_in=lie, join_out=end, hops=[("r", 0.08, 0.36, 0.03), ("l", 0.40, 0.68, 0.06), ("l", 0.68, 1.16, 0.145), ("r", 1.28, 1.72, 0.01), ("l", 1.38, 2.04, 0.055), ("r", 1.92, 2.15, 0.045)],
        markers=[("hand_l_down", 0.36), ("knee_down", 1.20), ("foot_l_down", 1.98), ("foot_r_down", 2.14)],
        meta={"note": "helped up: from downed_wave's first pose to idle's; hands free, the weapons stowed"})


def main():
    C.load_stage("08h_prone")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rep = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rep["limits_local_xyz_deg"], rep["limit_euler_order"]
    names = A.deform_names(rig)
    objs = M.mesh_objects()
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)
    props = D.Props(rig)
    props.place(None, 0)
    clip = define(rig, names)
    if os.environ.get("PROBE"):
        M.floor_plane()
        paths = []
        for f in [int(v) for v in os.environ["FR"].split(",")] if os.environ.get("FR") else [int(round(k.t * FPS)) for k in clip.keys]:
            _, Tr, Tl = clip.at(f / FPS)
            clip.pose(rig, f)
            over = {}
            for n, lim in limits.items():
                a = R.local_angles(rig, n, orders[n], lim)
                e = max(max(lo - v, v - hi) for v, (lo, hi) in zip(a, lim))
                if e > 1.5:
                    over[n] = (round(e, 1), [round(v) for v in a], lim)
            P = rig.pose.bones
            miss = {s: round((P[f"hand_{s}"].matrix.translation - T.translation).length * 1000) for s, T in (("r", Tr), ("l", Tl))}
            C.log("KEY", f, over, "low", dict(list(H.contact(objs).items())[:3]), "miss", miss, {n: tuple(round(c, 2) for c in P[n].head) for n in ("pelvis", "head", "upperarm_l", "lowerarm_l", "calf_l", "calf_r")})
            props.place_08d(clip, f)
            for v in os.environ.get("VIEWS", "left,right,three_quarter_high").split(","):
                paths += C.render_views(f"probe_{clip.name}_{f:03d}_{v}", views=(v,), res=(520, 560), frame=(-0.08, 1.95), target_y=0.0)
        C.contact_sheet(paths, f"probe_{clip.name}")
        for q in paths:
            q.unlink()
        return
    frames, miss = [], {"l": 0.0, "r": 0.0}
    with C.rig_only():
        for f in range(clip.N + 1):
            _, r, l_ = clip.pose(rig, f)
            for s, T in (("r", r), ("l", l_)):
                miss[s] = max(miss[s], round((rig.pose.bones[f"hand_{s}"].matrix.translation - T.translation).length * 1000, 1))
            frames.append(A.capture(rig, names))
    H.blend_joins(rig, clip, frames, names)
    act, slot = A.bake(rig, clip.name, frames, names)
    for n, t in clip.markers:
        act.pose_markers.new(n).frame = int(round(t * FPS))
    R.reset_pose(rig)
    out = M.check(rig, clip, act, slot, objs, limits, orders)
    out.update(hand_target_miss_mm=miss, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta)
    C.log(clip.name, json.dumps(out))
    C.write_report("08i_getup_report", {"stage": "08i_getup", "pass": PASS, "fps": FPS, "clips": {clip.name: out}})
    props.place(None, 0)
    C.save_stage("08i_getup")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    D.PASS = PASS
    for view in ("left", "right", "three_quarter_high", "front"):
        D.strip08d(rig, act, slot, props, clip, sorted({int(round(i * clip.N / 11)) for i in range(12)}), view, res=(700, 760), frame=(-0.08, 1.95), target_y=0.0)


if __name__ == "__main__":
    main()
