"""Stage 08g: helping a fallen soldier (asset contract section 8, "Revive clips").

    npm run char -- <character> --stage 08g
    NO_RENDER=1 ...   skip the review renders;  ONLY=revive_other_loop ...   build only these (does not save)

Loads 08f_vehicle and adds the helper's side of a revive, hands free with the weapons stowed:

- revive_other_enter: from idle down onto the right knee, both hands onto the casualty.
- revive_other_loop: endless; the left hand holds on, the right hand presses with the body's weight,
  then pulls a strap tight.
- revive_other_exit: lets go, pushes off the left thigh and stands up into idle.

The casualty lies in front of the helper at any angle, so the hands work round a point and not on exact
places: WORK is the middle of the casualty's trunk, in front of the root.
Axes as in 08c (Blender: the character faces -Y).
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
D = importlib.import_module("08d_motion")

PASS = "08g-2"
FPS, SIDES, Key, std = M.FPS, M.SIDES, M.Key, M.std
Z = Vector((0, 0, 1))
WORK = {"forward": 0.70, "up": 0.30}       # middle of the casualty's trunk: the hands work on its near half (0.5 to 0.65 m)

# left foot flat, forward and out to the side so the knee is clear of the casualty; right foot on its ball
# behind, toes tucked, the knee on the ground
KNEEL_FEET = {"l": std(dx=0.16, dy=-0.30, yaw=26.0), "r": std(dx=0.03, dy=0.53, yaw=4.0, lift=0.019, pitch=-66.0)}


def hand(x, y, z, yaw=0.0, tip=0.0, roll=0.0):
    """Hand target: wrist (x, forward y, up z), fingers turned yaw deg to the left from straight ahead and
    tipped `tip` deg down, palm down, then rolled about the fingers (+ = thumb up)."""
    return (x, -y, z, yaw, tip, roll)


def hand_matrix(rig, s, v):
    x, y, z, yaw, tip, roll = v
    a, b = math.radians(yaw), math.radians(tip)
    f = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), -math.sin(b)))
    T = M.flat_hand(rig, s, Vector(), f)
    T = Quaternion(f, math.radians(roll * (1 if s == "r" else -1))).to_matrix().to_4x4() @ T
    return Matrix.Translation(Vector((x, y, z))) @ T


class Clip(D.TClip):
    """Keyed clip whose hand targets are body parameters (hand_l, hand_r), so they flow through the keys."""

    def pose(self, rig, f, lift=0.0):
        M.PIVOT = Vector()
        b, feet, lifts = M.keyed(self, min(f / FPS, self.keys[-1].t))
        hands = {s: hand_matrix(rig, s, b[f"hand_{s}"]) for s, _ in SIDES}
        D.pose08d(rig, b, feet, lifts, hands)


# ------------------------------------------------------------------ poses
def kneel(pz, **kw):
    b = dict(M.BASE, breath=0.0, lumbar=14.0, pelvis=(-0.02, -0.03, pz, 0.0, 0.0), hinge=16.0, flex=14.0, twist=0.0, lean=0.0,
             neck=0.0, head_x=2.0, arm_l=(14.0, 60.0, 40.0, 0.0), arm_r=(14.0, 60.0, 40.0, 0.0), curl=0.9,
             ik_l=1.0, ik_r=1.0, open_l=0.6, open_r=0.6,
             hand_l=hand(0.15, 0.52, 0.33, yaw=-14.0, tip=12.0), hand_r=hand(-0.06, 0.49, 0.345, yaw=10.0, tip=14.0))
    b.update(kw)
    return b


def solve_kneel(rig, objs):
    """Pelvis drop that puts the right knee on the ground."""
    rest = [o for o in objs if not o.name.startswith("boot")]
    lo, hi = -0.75, -0.30
    for _ in range(12):
        mid = (lo + hi) / 2
        D.pose08d(rig, kneel(mid, ik_l=0.0, ik_r=0.0), KNEEL_FEET)
        if M.lowest_z(rest, 2) > 0.0:
            hi = mid
        else:
            lo = mid
    return hi


def clips(pz):
    stand = dict(M.STAND, lumbar=0.0, open_l=0.0, open_r=0.0)
    home = M.idle_feet()
    K = kneel(pz)
    p = lambda b, dy=0.0, dz=0.0, dx=0.0, yaw=0.0, roll=0.0: dict(b, pelvis=tuple(     # noqa: E731
        a + c for a, c in zip(b["pelvis"], (dx, dy, dz, yaw, roll))))
    near_l, near_r = hand(0.16, 0.36, 0.52, yaw=-20.0, tip=20.0), hand(-0.15, 0.34, 0.54, yaw=18.0, tip=20.0)

    # down: the left foot steps out as the hips fold and drop, the right knee lands, the trunk comes
    # down after it onto the hands
    s0 = dict(stand, hand_l=near_l, hand_r=near_r)
    drop = dict(p(K, dy=0.02), pelvis=(-0.03, 0.09, pz * 0.50, 0.0, -2.0), hinge=26.0, flex=14.0, lumbar=6.0, head_x=0.0, ik_l=0.0, ik_r=0.0,
                open_l=0.2, open_r=0.2, hand_l=near_l, hand_r=near_r, arm_l=(24.0, 36.0, 50.0, 10.0), arm_r=(24.0, 28.0, 46.0, 10.0))
    land = dict(p(K, dy=0.01), hinge=16.0, flex=12.0, head_x=2.0, ik_l=0.6, ik_r=0.5, hand_l=near_l, hand_r=near_r)
    sink = dict(p(K, dy=0.02, dz=-0.012), hinge=14.0, flex=16.0, head_x=7.0, ik_l=0.9, ik_r=0.85)     # the weight lands on the knee and gives
    down = Clip("revive_other_enter", [
        Key(0.00, s0, home),
        Key(0.32, drop, {"l": KNEEL_FEET["l"], "r": M.idle_feet(pitch=-14.0)["r"]}, arc={"l": 0.05}),
        Key(0.60, land, KNEEL_FEET, arc={"r": 0.03}),
        Key(0.71, sink, KNEEL_FEET),
        Key(0.90, K, KNEEL_FEET)],
        markers=[("knee_down", 0.60), ("hands_on", 0.87)],
        meta={"workPoint": WORK, "note": "from idle down onto the right knee, hands onto the casualty in front; continue with revive_other_loop"})

    # work: two pushes with the body's weight over a straight right arm, then the strap pulled tight
    # with the back while the left hand holds on
    def push(e, **kw):
        l, r = K["hand_l"], K["hand_r"]
        b = dict(p(K, dy=-0.02 * e), flex=14.0 + 12.0 * e, lumbar=14.0 + 3.0 * e, head_x=2.0 - 6.0 * e, clav_r=-2.0 + 3.0 * e,
                 hand_l=l[:2] + (l[2] - 0.010 * e,) + l[3:], hand_r=r[:2] + (r[2] - 0.040 * e,) + r[3:])
        b.update(kw)
        return b
    grip = dict(hand_r=hand(-0.08, 0.47, 0.34, yaw=20.0, tip=26.0, roll=35.0), open_r=0.0, curl=1.6, open_l=0.85)
    pull = dict(p(K, dy=0.045, dz=-0.014), hinge=11.0, flex=12.0, lumbar=10.0, twist=-12.0, lean=-2.0, head_x=8.0, head_z=6.0, clav_r=2.0,
                hand_r=hand(-0.31, 0.19, 0.49, yaw=14.0, tip=16.0, roll=55.0), open_r=0.0, curl=2.2, open_l=0.85)
    look = dict(push(0.1), head_x=-12.0, head_z=10.0, neck=-2.0)
    k = KNEEL_FEET
    loop = Clip("revive_other_loop", [
        Key(0.00, K, k), Key(0.18, push(1.0), k), Key(0.48, push(0.0), k), Key(0.66, push(1.0), k),
        Key(0.98, push(0.0, **grip), k), Key(1.12, push(0.1, **grip), k), Key(1.36, pull, k), Key(1.58, pull, k),
        Key(2.05, look, k), Key(2.40, K, k)], loop=True,
        meta={"workPoint": WORK, "note": "endless: the left hand holds on, the right presses and pulls a strap tight; may be left at any time"})

    # up: hands off, the left one onto the thigh; the hips drive up and forward over the left foot, the right
    # foot steps in, the trunk comes upright last
    thigh = hand(0.26, 0.37, 0.71, yaw=-6.0, tip=22.0)
    off = dict(p(K, dz=0.015), hinge=10.0, flex=12.0, lumbar=10.0, head_x=0.0, ik_l=1.0, ik_r=0.35, hand_l=thigh, hand_r=near_r, open_l=0.7, open_r=0.2,
               arm_r=(22.0, 34.0, 46.0, 10.0))
    lift = dict(M.mix(K, off, 0.5), hand_l=hand(0.07, 0.40, 0.54, yaw=-28.0, tip=18.0))      # round the inside of the knee
    rise = dict(off, pelvis=(0.03, -0.02, pz * 0.66, 0.0, 2.0), hinge=20.0, flex=12.0, lumbar=6.0, head_x=-10.0, ik_l=1.0, ik_r=0.0,
                hand_l=hand(0.28, 0.31, 0.81, yaw=0.0, tip=26.0), arm_l=(20.0, 34.0, 44.0, 10.0), arm_r=(22.0, 10.0, 40.0, 14.0))
    half = dict(off, pelvis=(0.0, 0.05, pz * 0.22, -2.0, 0.0), hinge=20.0, flex=10.0, lumbar=2.0, head_x=-8.0, hand_l=hand(0.29, 0.22, 0.88, yaw=0.0, tip=40.0), ik_l=0.0, ik_r=0.0, open_l=0.0, open_r=0.0,
                arm_l=(24.0, 26.0, 34.0, 14.0), arm_r=(24.0, 14.0, 30.0, 16.0))
    s1 = dict(stand, hand_l=half["hand_l"], hand_r=near_r)
    up = Clip("revive_other_exit", [
        Key(0.00, K, KNEEL_FEET), Key(0.13, lift, KNEEL_FEET), Key(0.28, off, KNEEL_FEET),
        Key(0.52, rise, {"l": KNEEL_FEET["l"], "r": std(dx=0.03, dy=0.40, yaw=6.0, lift=0.10, pitch=-58.0)}),
        Key(0.78, half, {"l": KNEEL_FEET["l"], "r": home["r"]}, arc={"r": 0.05}),
        Key(1.10, s1, home, arc={"l": 0.05})],
        markers=[("hands_off", 0.08)],
        meta={"note": "from revive_other_loop back to idle"})
    return [down, loop, up]


# ------------------------------------------------------------------ main
def casualty():
    """Review only: the trunk of someone lying across in front, as a box."""
    f, h = WORK["forward"], WORK["up"]
    return M.fixture_box((Vector((-0.75, -f - 0.10, 0.0)), Vector((0.75, -f + 0.29, h - 0.04))))


def main():
    C.load_stage("08f_vehicle")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rig_report = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    limits, orders = rig_report["limits_local_xyz_deg"], rig_report["limit_euler_order"]
    names = A.deform_names(rig)
    objs = M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:      # prop copies saved with earlier stages
        bpy.data.objects.remove(o)
    props = D.Props(rig)
    props.place(None, 0)
    pz = solve_kneel(rig, objs)
    if os.environ.get("PROBE"):                                    # key poses only: joint limits, floor, picture
        M.floor_plane()
        casualty()
        for clip in clips(pz):
            paths = []
            if only and clip.name not in only:
                continue
            for k in clip.keys:
                f = int(round(k.t * FPS))
                clip.pose(rig, f)
                over = {}
                for n, lim in limits.items():
                    a = R.local_angles(rig, n, orders[n], lim)
                    e = max(max(lim[i][0] - a[i], a[i] - lim[i][1]) for i in range(3))
                    if e > 1.5:
                        over[n] = (round(e, 1), [round(v) for v in a])
                P = rig.pose.bones
                C.log("KEY", clip.name, k.t, over, "low", round(M.lowest_z(objs, 3), 3), {n: tuple(round(c, 2) for c in P[n].head) for n in ("pelvis", "calf_l", "calf_r", "foot_r", "upperarm_r", "hand_l", "hand_r")})
                props.place_08d(clip, f)
                paths += C.render_views(f"probe_{clip.name}_{f:03d}", views=("left", "three_quarter_r"), res=(420, 640), frame=(-0.08, 1.95), target_y=-0.15)
            C.contact_sheet(paths, f"probe_{clip.name}")
            for q in paths:
                q.unlink()
        return
    report = {"stage": "08g_revive", "pass": PASS, "fps": FPS, "clips": {}, "solve": {"kneel_pelvis_drop_m": round(pz, 3)}}
    acts = {}
    for clip in clips(pz):
        if only and clip.name not in only:
            continue
        frames, miss = [], {"l": 0.0, "r": 0.0}
        with C.rig_only():
            for f in range(clip.N + 1):
                clip.pose(rig, f)
                b = M.keyed(clip, min(f / FPS, clip.keys[-1].t))[0]
                for s, _ in SIDES:                               # out-of-reach hand targets
                    if b[f"ik_{s}"] > 0.99:
                        d = (rig.pose.bones[f"hand_{s}"].matrix.translation - Vector((b[f"hand_{s}"][:3]))).length
                        miss[s] = max(miss[s], round(d * 1000, 1))
                frames.append(A.capture(rig, names))
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, limits, orders)
        A.play(rig, act, slot)
        low, knee = 9.0, []
        pads = [o for o in objs if o.name.startswith("kneepad_r")]
        for f in range(0, clip.N + 1, 3):
            bpy.context.scene.frame_set(f)
            props.place_08d(clip, f)
            low = min(low, D.prop_floor(props))
            knee.append(round(M.lowest_z(pads) * 1000))
        A.stop(rig)
        props.place(None, 0)
        out.update(knee_pad_r_mm_every_3_frames=knee, props_lowest_mm=round(low * 1000, 1), hand_target_miss_mm=miss,
                   markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=clip.meta)
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps(out))
    path = C.RENDERS / "08g_revive_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08g_revive_report", report)
    if not only:
        C.save_stage("08g_revive")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    box = casualty()
    views = os.environ.get("VIEWS", "left,right,three_quarter_r,three_quarter_high").split(",")
    for name, (clip, act, slot) in acts.items():
        shots = sorted({int(round(i * clip.N / 7)) for i in range(8)})
        for view in views:
            D.PASS = PASS
            box.hide_render = view == "right"                     # the knee on the ground, unobstructed
            D.strip08d(rig, act, slot, props, clip, shots if view in ("left", "right") else shots[::2] + shots[-1:], view,
                       res=(700, 900) if view not in ("left", "right") else (600, 900), frame=(-0.08, 1.95), target_y=-0.15)


if __name__ == "__main__":
    main()
