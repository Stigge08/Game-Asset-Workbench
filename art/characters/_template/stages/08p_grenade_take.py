"""Stage 08p: the grenade visibly taken off the vest (asset contract section 3, Markers).

    npm run char -- <character> --stage 08p
    NO_RENDER=1 ...   skip the review renders;  LOOK=right,...  the views;  FR=0,5,...  the frames;  COMPARE=1  only says how far the clip is from the saved one

grenade_throw is defined in 08b (grenade_clip). This stage makes it again on top of the later stages, so that they need not be
rebuilt, and shows it over standing and crouched legs. Its markers replace those of the 08b report.
"""
import importlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402

import common as C  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
H = importlib.import_module("08h_prone")
J = importlib.import_module("08j_launchers")
O = importlib.import_module("08o_pack_throw")

PASS = "08p-7"
FPS, SIDES = M.FPS, M.SIDES
NAME = "grenade_throw"


class Props(WA.Props):
    def set(self, clip, f):
        self.place(clip, f)
        bpy.context.view_layer.update()

    def reset(self, clip):
        self.place(None, 0)


def capture(rig, names, act, slot, n):
    A.play(rig, act, slot)
    out = []
    for f in range(n + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        out.append(A.capture(rig, names))
    A.stop(rig)
    return out


def main():
    C.load_stage("08o_pack_throw")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    names = A.deform_names(rig)
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)
    body = WA.Body(rig)
    grenade = WA.Weapon(WA.LOADOUT["grenade"])
    grenade.slot = "grenade"
    old = bpy.data.actions[NAME]
    before = capture(rig, names, old, old.slots[0], int(old.frame_range[1]))
    clip = WA.grenade_clip(grenade)
    frames, targets, miss = [], [], {"l": [0.0, 0], "r": [0.0, 0]}
    with C.rig_only():
        clip.prepare(rig, body)
        for f in range(clip.N + 1):
            clip.pose(rig, f)
            P = rig.pose.bones
            targets.append({s: P[f"ctrl_hand_ik_{s}"].matrix.copy() for s, _ in SIDES})
            for s, _ in SIDES:
                if rig[f"ik_arm_{s}"] > 0.99:
                    e = (P[f"hand_{s}"].matrix.translation - targets[-1][s].translation).length * 1000
                    miss[s] = max(miss[s], [round(e, 1), f])
            frames.append(A.capture(rig, names))
    far = max(((a[n].translation - b[n].translation).length * 1000, n, f) for f, (a, b) in enumerate(zip(before, frames)) for n in names)
    C.log("differs from the saved clip by", round(far[0], 2), "mm at", far[1:], "frames", len(before), len(frames))
    pin = int(round(dict(clip.markers)["grenade_pin"] * FPS))
    C.log("from the pin on by", round(max((a[n].translation - b[n].translation).length * 1000 for a, b in zip(before[pin:], frames[pin:]) for n in names), 2), "mm")
    if os.environ.get("COMPARE"):
        return
    bpy.data.actions.remove(old)
    act, slot = A.bake(rig, NAME, frames, names)
    steps = {s: max([round((frames[f][f"hand_{s}"].translation - frames[f - 1][f"hand_{s}"].translation).length * 1000), f] for f in range(1, pin + 1))
             for s, _ in SIDES}                           # the longest way a hand goes in one frame, up to the pin
    for n, t in clip.markers:
        act.pose_markers.new(n).frame = int(round(t * FPS))
    R.reset_pose(rig)
    report = {"pass": PASS, "clips": {}}
    out = WA.check_weapon_clip(rig, clip, act, slot, targets, None, H.LIMITS, H.ORDERS, {})
    props = Props(rig)
    out["weapon_vertices_inside_worst"] = WA.penetration(rig, clip, act, slot, props)[0]
    near = [9999, 0]                                       # the forearm's line to the middle of the grenade on the vest, on the way to it
    A.play(rig, act, slot)
    for f in range(int(round(dict(clip.markers)["grenade_spawn"] * FPS)) + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        g, p, q = WA.stowed(rig, "grenade").translation, rig.pose.bones["lowerarm_r"].head, rig.pose.bones["lowerarm_r"].tail
        k = min(1.0, max(0.0, (g - p).dot(q - p) / (q - p).length_squared))
        near = min(near, [round((g - p - (q - p) * k).length * 1000), f])
    out["forearm_to_grenade_mm"] = near
    # the hand on the grenade when it goes over from the vest
    A.play(rig, act, slot)
    bpy.context.scene.frame_set(int(round(dict(clip.markers)["grenade_spawn"] * FPS)))
    bpy.context.view_layer.update()
    e = WA.stowed(rig, "grenade").inverted() @ WA.socket_world(rig, "socket_hand_r") @ WA.ATTACH
    A.stop(rig)
    out.update(grenade_jump_mm=round(e.translation.length * 1000, 1), hand_target_miss_mm=miss, hand_step_mm=steps, loop=False, meta={},
               markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers])
    report["clips"][NAME] = out
    C.log(NAME, json.dumps({k: v for k, v in out.items() if k not in ("meta", "loop", "markers")}, default=str))
    C.write_report("08p_grenade_take_report", report)
    if not os.environ.get("NO_RENDER"):
        M.floor_plane()
        J.PASS = PASS
        fr = [int(x) for x in os.environ["FR"].split(",")] if os.environ.get("FR") else sorted({int(round(k.t * FPS)) for k in clip.keys})
        for tag, legs in (("", "idle"), ("_crouch", "crouch_idle")):
            clip.legs = legs
            a = O.over(rig, names, clip, act, slot)
            for view in os.environ.get("LOOK", "front,right").split(","):
                J.strip(rig, *a, props, clip, fr, view, (440, 440), (-0.05, 1.95) if not tag else (-0.05, 1.6), -0.25, tail=tag)
            if not tag:                                                    # the take, closer
                for view in ("front", "right", "three_quarter_r", "three_quarter"):
                    J.strip(rig, *a, props, clip, [2, 4, 5, 7, 9, 11, 12, 13, 14, 15, 16, 17, 18, 20], view, (440, 440), (0.85, 1.80), -0.1, tail="_close")
        for a in [a for a in bpy.data.actions if a.name.startswith("look_")]:
            bpy.data.actions.remove(a)
        for o in [o for o in bpy.data.objects if ":" in o.name]:
            o.hide_render = True
    C.save_stage("08p_grenade_take")


if __name__ == "__main__":
    main()
