"""Stage 08k: lying on the front with the pistol (asset contract section 6, "Prone").

    npm run char -- <character> --stage 08k
    NO_RENDER=1 ...   skip the review renders;  ONLY=prone_idle_light ...   build only these (does not save)
    FAST=1 ...        reuse the last solved aim

Loads 08j_launchers and adds, all full body with the pistol in the right hand:

- prone_idle_light, aim_prone_light: on both elbows, arms out in front, both hands on the pistol.
- prone_crawl_light, crouch_to_prone_light, prone_to_crouch_light: 08h's crawl and ways down and up with the
  pistol's hold; the crouch is crouch_idle's hips and legs under ready_light's upper body.
- fire_prone_light: one shot; draw_prone_light, stow_prone_light: from and to the holster on the thigh.
- reload_prone_light: the times of reload_light; the magazine comes from the left pouch on the chest.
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

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D = importlib.import_module("08d_motion")
H = importlib.import_module("08h_prone")
J = importlib.import_module("08j_launchers")

PASS = "08k-1"
FPS, SIDES = M.FPS, M.SIDES
T3 = Matrix.Translation


@J.remember
def solve_aim_light(rig, body, pistol):
    """Both elbows on the ground, both hands on the pistol and the right eye behind its sights: coordinate descent.
    The eye gives the pistol its height and side; `reach` is how far in front of the eye the rear sight is."""
    lim = {"yaw": (-14, 2), "ext": (-46, -12), "twist": (-10, 10), "lean": (-8, 8), "neck": (-14.5, 5), "neck_y": (-10, 10), "neck_z": (-12, 12),
           "head_x": (-14.5, 5), "head_y": (-10, 10), "head_z": (-12, 12), "clav_r": (-6, 12), "clav_l": (-6, 12), "reach": (0.22, 0.56),
           "phi_r": (0, 70), "phi_l": (0, 70), "gnd_r": (0.0, 1.0), "gnd_l": (0.0, 1.0)}
    unit = {"reach": 0.006, "phi_r": 2.0, "phi_l": 2.0, "gnd_r": 0.05, "gnd_l": 0.05}
    mid = dict(yaw=-5.0, ext=-36.0, twist=0.0, lean=0.0, neck=-13.0, neck_y=1.0, neck_z=1.0, head_x=-13.0, head_y=1.0, head_z=1.0, clav_r=3.0, clav_l=3.0,
               reach=0.42, phi_r=35.0, phi_l=35.0, gnd_r=1.0, gnd_l=1.0)
    sup = WA.node_target(rig, "l", Matrix.Identity(4), pistol.nodes["support_hand"])

    def full(v):
        return dict(H.BASE, **H.legs(v["yaw"]), pelvis=(0.0, 0.0, H.HIP_Z, v["yaw"], 0.0), hinge=H.HINGE, curl_l=2.4, **{k: x for k, x in v.items() if k not in ("yaw", "reach")})

    def cost(v):
        b = full(v)
        H.pose(rig, b)
        eye, s = body.eye(), pistol.nodes["sight"].translation
        W = T3(Vector((eye.x - s.x, eye.y - v["reach"] - s.y, eye.z - s.z)))
        L = W @ sup
        H.pose(rig, b, W, L)
        P, B = rig.pose.bones, rig.data.bones
        turned = [WA.qangle(WA.socket_world(rig, "socket_hand_r") @ WA.ATTACH, W), WA.qangle(P["hand_l"].matrix, L)]
        miss = [(P[f"hand_{s_}"].matrix.translation - T.translation).length for s_, T in (("r", WA.grip_target(rig, W)), ("l", L))]
        el = {s_: P[f"lowerarm_{s_}"].head.copy() for s_, _ in SIDES}
        apart = (el["l"] - el["r"]).length
        e = (0.006 * sum(max(0.0, x - 1.0) for x in turned) + 3.0 * sum(miss) + 1.5 * sum(max(0.0, H.ELBOW_Z - p.z, p.z - H.ELBOW_Z - 0.012) for p in el.values())
             + 0.5 * max(0.0, 0.26 - apart) + 0.5 * max(0.0, apart - 0.46) + 0.020 * max(0.0, WA.head_pitch(rig) - 22.0) + 1.0 * max(0.0, 0.30 - v["reach"])
             + 0.0006 * sum(abs(v[k] - mid[k]) for k in lim if k not in unit)
             + 0.004 * H.overshoot(rig, ("neck_01", "head", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r")))
        return e, dict(wrists_deg=[round(x, 1) for x in turned], miss_mm=[round(x * 1000, 1) for x in miss], elbows_mm={k: round((p.z - H.ELBOW_Z) * 1000) for k, p in el.items()},
                       apart_mm=round(apart * 1000), head_pitch=round(WA.head_pitch(rig), 1), bore_mm=round((W @ pistol.nodes["muzzle"]).translation.z * 1000)), W
    best = None
    for start in (mid, dict(mid, ext=-44.0, reach=0.34), dict(mid, phi_r=55.0, phi_l=55.0, yaw=-10.0, reach=0.36)):
        v, c = dict(start), cost(start)
        for step in (6.0, 2.5, 1.0):
            for _ in range(7):
                was = c[0]
                for k, (lo, hi) in lim.items():
                    for d in (-step, step):
                        t = dict(v, **{k: max(lo, min(hi, v[k] + d * unit.get(k, 1.0)))})
                        ct = cost(t)
                        if ct[0] < c[0] - 1e-6:
                            c, v = ct, t
                if was - c[0] < 3e-4:
                    break
        C.log("pistol aim", round(c[0], 4), json.dumps(c[1]))
        if best is None or c[0] < best[0][0]:
            best = (c, v)
    (_, out, W), v = best
    H.pose(rig, full(v))
    return full(v), W, sup, dict(out, values={k: round(x, 3) for k, x in v.items()})


def define(rig, body, pistol, names, crouch_pz):
    aim, W_aim, sup, rep = solve_aim_light(rig, body, pistol)
    C.log("prone aim, pistol", json.dumps(rep))
    aim = dict(aim, floor=1.0)                               # in every clip of the set, or the joins do not meet
    sup, tw = ("w", sup), 2 * math.pi

    def aim_fn(t):
        w = tw * t / 3.0
        br = math.sin(w)
        b = dict(aim, ext=aim["ext"] - 0.5 * br, neck=aim["neck"] + 0.25 * br, head_x=aim["head_x"] + 0.25 * br)
        W = H.moved(W_aim, 0.0008 * math.sin(2 * w), 0.0, 0.0024 * br, pitch=-0.3 * br)
        return b, W, W @ sup[1]
    # At rest the forearms sink forward and the pistol comes down and in, muzzle low; the head stays up over it.
    ready = dict(aim, ext=aim["ext"] - 2.0, neck=-14.5, head_x=-13.0, neck_y=0.0, head_y=0.0, neck_z=3.0, head_z=3.0)
    W_ready = H.moved(W_aim, 0.0, 0.025, -0.062, pitch=7.0, cant=-6.0)
    H.pose(rig, aim, W_aim, W_aim @ sup[1])
    elbows = {s: rig.pose.bones[f"lowerarm_{s}"].head.copy() for s, _ in SIDES}
    ready = H.rest_elbows(rig, ready, {"r": WA.grip_target(rig, W_ready), "l": W_ready @ sup[1]}, elbows)

    def idle_fn(t):
        w = tw * t / 4.0
        br, look = math.sin(w), math.tanh(2.2 * math.sin(w)) / math.tanh(2.2)
        b = dict(ready, ext=ready["ext"] - 0.9 * br, neck_z=ready["neck_z"] + 7.0 * look, head_z=ready["head_z"] + 10.0 * look, twist=ready["twist"] + 0.8 * look)
        W = H.moved(W_ready, 0.0, 0.0, 0.003 * br, yaw=1.2 * look)
        return b, W, W @ sup[1]
    b0, W0, _ = idle_fn(0.0)
    clips = [H.Clip("prone_idle_light", None, loop=True, N=120, fn=idle_fn, meta={"note": "on both elbows, pistol low in both hands, head up"}),
             H.Clip("aim_prone_light", None, loop=True, N=90, fn=aim_fn, meta={"note": "on both elbows, arms out, eye behind the sights"}),
             H.crawl(rig, aim, hold=(6.0, 2.0, -40.0), name="prone_crawl_light")]
    crouch = H.layered(rig, names, "crouch_idle", "ready_light")
    Wc = crouch["hand_r"] @ rig.data.bones["hand_r"].matrix_local.inverted() @ rig.data.bones["socket_hand_r"].matrix_local @ WA.ATTACH
    g = H.gun
    way = (g(-0.20, 0.50, 0.52, yaw=8.0, pitch=16.0, cant=-10.0), g(-0.22, 0.62, 0.30, yaw=8.0, pitch=2.0, cant=-22.0), g(-0.17, 0.70, 0.19, yaw=5.0, pitch=0.0, cant=-14.0),
           g(-0.20, 0.60, 0.29, yaw=6.0, pitch=2.0, cant=-18.0), g(-0.19, 0.50, 0.50, yaw=8.0, pitch=12.0, cant=-14.0), H.moved(Wc, 0.0, -0.02, -0.05, pitch=6.0))
    clips += H.moves(rig, crouch, crouch_pz, b0, W0, sup, way=way, tail="_light")
    clips.append(reload_clip(rig, body, pistol, b0, W0, sup, elbows))
    fire = J.fire_lying("fire_prone_light", pistol, aim, W_aim, sup, [(0.067, 0.022, 0.018, -14.0, 1.8, None), (0.167, -0.004, -0.006, 2.4, -0.6, None)], None, [("fire", 0.0)])
    fire.meta["note"] = "one shot from aim_prone_light's first pose and back"
    clips.append(fire)
    clips += draw_clips(rig, pistol, b0, W0, sup)
    for c in clips:
        c.wpn = pistol
        for k in c.keys or ():
            k.body = dict(k.body, floor=1.0)
        c.meta["note"] = c.meta["note"].replace("carbine", "pistol").replace("ready_medium", "ready_light").replace("prone_idle", "prone_idle_light").replace("_light_light", "_light")
    return clips, rep


def descend(cost, v, lim, unit, steps=(6.0, 2.5, 1.0), rounds=5):
    c = cost(v)
    for step in steps:
        for _ in range(rounds):
            was = c
            for k, (lo, hi) in lim.items():
                for d in (-step, step):
                    t = dict(v, **{k: max(lo, min(hi, v[k] + d * unit.get(k, 1.0)))})
                    ct = cost(t)
                    if ct < c - 1e-6:
                        c, v = ct, t
            if was - c < 2e-3 * max(c, 0.1):
                break
    return c, v


def arm_cost(rig, T):
    """How badly the right arm brings the hand to T: millimetres off, wrist degrees off, degrees past the joint limits."""
    m = rig.pose.bones["hand_r"].matrix
    return 0.4 * (m.translation - T.translation).length * 1000 + 0.6 * WA.qangle(m, T) + 1.5 * H.overshoot(rig, ("clavicle_r", "upperarm_r", "lowerarm_r", "hand_r"))


@J.remember
def solve_reach(rig, pistol, idle, W0, L):
    """The body rolled off the right side so that the hand gets round the pistol in the holster, and a place beside him on the way."""
    px, py, pz, yaw, _ = idle["pelvis"]
    lim = {"roll": (-34, 0), "twist": (-14, 6), "lean": (-10, 12), "clav_r": (-10, 14), "phi": (0, 150)}
    mid = dict(roll=-16.0, twist=-6.0, lean=2.0, clav_r=0.0, phi=75.0)
    full = lambda v: dict(idle, pelvis=(px, py, pz + 0.001 * -v["roll"], yaw, v["roll"]), twist=v["twist"], lean=v["lean"], clav_r=v["clav_r"], ext=idle["ext"] + 2.0,      # noqa: E731
                          neck_z=-6.0, head_z=-10.0, head_x=-8.0, gnd_r=0.0, phi_r=v["phi"], floor=1.0)

    def cost(v):
        H.pose(rig, full(v))
        W = WA.stowed(rig, "light")
        H.pose(rig, full(v), W, L)
        return arm_cost(rig, WA.grip_target(rig, W)) + 0.05 * sum(abs(v[k] - mid[k]) for k in lim)
    c, v = min((descend(cost, dict(mid, phi=p), lim, {"phi": 3.0}) for p in (40.0, 110.0)), key=lambda x: x[0])
    b = full(v)
    H.pose(rig, b)
    W_h = WA.stowed(rig, "light")
    half = dict(WA.mix(dict(idle, floor=1.0), b, 0.5), gnd_r=0.0)
    lim2 = {"x": (-0.60, -0.36), "y": (0.02, 0.45), "z": (0.14, 0.34), "yaw": (-150, 20), "pitch": (-40, 80), "cant": (-60, 60), "phi": (0, 120)}
    mid2 = dict(x=-0.46, y=0.22, z=0.22, yaw=-50.0, pitch=20.0, cant=0.0, phi=60.0)

    def cost2(v):
        W = H.gun(v["x"], v["y"], v["z"], yaw=v["yaw"], pitch=v["pitch"], cant=v["cant"])
        H.pose(rig, dict(half, phi_r=v["phi"]), W, L)
        return arm_cost(rig, WA.grip_target(rig, W)) + 0.03 * (WA.qangle(W, W0) + WA.qangle(W, W_h)) + 20 * (abs(v["x"] - mid2["x"]) + abs(v["y"] - mid2["y"]) + abs(v["z"] - mid2["z"]))
    c2, v2 = descend(cost2, mid2, lim2, {"x": 0.006, "y": 0.006, "z": 0.006, "yaw": 3.0, "pitch": 3.0, "cant": 3.0, "phi": 3.0})
    C.log("reach for the holster", round(c, 1), json.dumps(v), "beside", round(c2, 1), json.dumps(v2))
    return b, dict(half, phi_r=v2["phi"]), H.gun(v2["x"], v2["y"], v2["z"], yaw=v2["yaw"], pitch=v2["pitch"], cant=v2["cant"])


def draw_clips(rig, pistol, idle, W0, sup):
    """draw_prone_light: from prone_idle_light with empty hands he rolls a little onto the left elbow, takes the pistol from the
    holster on the thigh and brings it back round the outside; stow_prone_light is the same way back."""
    L0 = ("g", W0 @ sup[1])
    at = L0[1].translation
    flat = H.palm(rig, at.x + 0.13, -at.y - 0.15, 0.050, yaw=-38.0, tip=0.0)           # the free forearm lies on the ground meanwhile and props him
    roll, half, W_side = solve_reach(rig, pistol, dict(idle), W0, flat[1])
    H.pose(rig, roll)
    W_h = WA.stowed(rig, "light")
    up = (W_h.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()                 # out of the holster: back along the barrel
    W_lift = T3(up * 0.15 + Vector((-0.03, 0.0, 0.03))) @ W_h
    roll, half = dict(roll, curl_l=0.5, gnd_l=1.0), dict(half, curl_l=0.8, gnd_l=1.0)
    grab, opened = dict(roll, curl_r=2.6), dict(roll, curl_r=0.8)
    keys = [H.Key(0.00, idle, W0, L0), H.Key(0.26, dict(half, curl_r=1.0), W_side, flat), H.Key(0.50, opened, W_h, flat), H.Key(0.60, grab, W_h, flat), H.Key(0.78, grab, W_lift, flat),
            H.Key(1.04, half, W_side, flat), H.Key(1.34, idle, W0, sup), H.Key(1.50, idle, W0, sup)]
    back = [H.Key(round(1.50 - k.t, 3), k.body, k.W, k.left) for k in reversed(keys)]
    return [H.Clip("draw_prone_light", keys, markers=[("attach_hand", 0.60)], meta={"note": "from prone_idle's first pose with empty hands, and to it with the pistol"}),
            H.Clip("stow_prone_light", back, markers=[("attach_stow", 0.90)], meta={"note": "from prone_idle's first pose with the pistol, and to it with empty hands"})]


def reload_clip(rig, body, pistol, idle, W0, sup, elbows):
    """reload_light's times. The pistol comes up in front of the chin on the right elbow, its grip turned to the left hand,
    which takes the new magazine from the left pouch on the chest."""
    I = Matrix.Identity(4)
    mag_at = lambda z: ("w", WA.node_target(rig, "l", I, pistol.nodes["magazine"] @ T3(Vector((0.0, 0.0, z)))))      # noqa: E731
    W_in = H.moved(W0, -0.02, 0.040, 0.085, pitch=-34.0, cant=40.0)
    W_tug, W_wait, W_seat = H.moved(W_in, 0.0, 0.0, -0.014, pitch=4.0), H.moved(W_in, -0.01, 0.0, -0.015, pitch=6.0, cant=4.0), H.moved(W_in, 0.0, 0.0, 0.020, pitch=-3.0)
    work = dict(idle, lean=idle["lean"] - 2.0, neck=idle["neck"] + 5.0, head_x=idle["head_x"] + 8.0, neck_z=2.0, head_z=2.0, gnd_l=0.0, phi_l=50.0, curl_l=1.8)
    side = dict(work, ext=idle["ext"] - 4.0, lean=idle["lean"] - 8.0, twist=idle["twist"] + 10.0, pelvis=(0.0, 0.0, H.HIP_Z + 0.012, idle["pelvis"][3], 10.0), neck_z=8.0, head_z=8.0, phi_l=80.0)
    work = H.rest_elbows(rig, work, {"r": WA.grip_target(rig, W_in)}, elbows)
    side = H.rest_elbows(rig, side, {"r": WA.grip_target(rig, W_wait)}, elbows)
    H.pose(rig, side)
    pouch = max((WA.Body.top_of(o.name) for o in bpy.data.objects if o.name.startswith("mag_pouch_") and o.name.endswith("_low")), key=lambda v: v.x)
    pouch = body.follow("spine_03", pouch)
    a = Vector((-0.92, -0.15, -0.18)).normalized()
    belt, tug = (("g", M.flat_hand(rig, "l", pouch - a * d + H.Z * up, a)) for d, up in ((0.150, 0.0), (0.27, 0.05)))
    k = H.Key
    keys = [k(0.00, idle, W0, sup), k(0.30, work, W_in, mag_at(0.0)), k(0.40, work, W_in, mag_at(0.0)), k(0.50, dict(work, lean=work["lean"] + 1.0), W_tug, mag_at(-0.035)),
            k(0.65, work, W_in, mag_at(-0.10)), k(0.94, side, W_wait, belt), k(1.06, dict(side, twist=side["twist"] + 2.0), W_wait, belt),
            k(1.22, dict(side, lean=side["lean"] + 4.0, twist=side["twist"] - 3.0), W_wait, tug), k(1.50, work, W_in, mag_at(-0.10)),
            k(1.65, work, W_in, mag_at(0.0)), k(1.72, dict(work, lean=work["lean"] + 1.5), W_seat, mag_at(0.0)), k(1.80, work, W_in, mag_at(0.0)),
            k(2.00, idle, W0, sup), k(2.10, idle, W0, sup)]
    return H.Clip("reload_prone_light", keys, markers=[("mag_out", 0.40), ("mag_in", 1.65)], mag=(0.40, 1.65), meta={"note": "from and to prone_idle; same times as reload_light"})


class Props(D.Props):
    """The stowed loadout with the pistol in the right hand, its magazine in the left while it is out."""

    def place_08d(self, clip, f):
        self.place(clip, f)

    def grab(self, clip):
        """The magazine's place in the left hand at mag_out (what the game keeps)."""
        root = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH
        self.mag_offset = WA.socket_world(self.rig, "socket_hand_l").inverted() @ root @ clip.wpn.nodes["magazine"]


def main():
    C.load_stage("08j_launchers")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    H.LIMITS.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:      # prop copies saved with earlier stages
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)
    body, pistol = WA.Body(rig), WA.Weapon(WA.LOADOUT["light"])
    crouch_pz = json.loads((C.RENDERS / "08d_motion_report.json").read_text())["solve"]["crouch_pelvis_drop_m"]
    with C.rig_only():
        clips, solved = define(rig, body, pistol, names, crouch_pz)
    props = Props(rig)
    clips = [c for c in clips if not only or c.name in only]
    report, acts = {"stage": "08k_pistol_prone", "pass": PASS, "fps": FPS, "clips": {}, "solve": {"aim_prone_light": solved}}, {}
    for clip in clips:
        frames, miss = [], {"l": 0.0, "r": 0.0}
        with C.rig_only():
            for f in range(clip.N + 1):
                _, W, L = clip.pose(rig, f)
                for s, T in (("r", WA.grip_target(rig, W)), ("l", L)):
                    e = (rig.pose.bones[f"hand_{s}"].matrix.translation - T.translation).length * 1000
                    if e > miss[s]:
                        miss[s], miss[f"{s}_at"] = round(e, 1), f
                    miss[f"{s}_deg"] = max(miss.get(f"{s}_deg", 0), round(WA.qangle(rig.pose.bones[f"hand_{s}"].matrix, T)))
                frames.append(A.capture(rig, names))
        H.blend_joins(rig, clip, frames, names)
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        A.play(rig, act, slot)
        if clip.mag:
            bpy.context.scene.frame_set(int(round(clip.mag[0] * FPS)))
            props.grab(clip)
        low = []
        for f in range(0, clip.N + 1, 3):
            bpy.context.scene.frame_set(f)
            props.place_08d(clip, f)
            low.append((round(M.lowest_z([o for o in WA.tree_of(props.hand["light"]) if o.type == "MESH" and not o.hide_render]) * 1000), f))
        A.stop(rig)
        out.update(pistol_lowest_mm_at=min(low), hand_target_miss_mm=miss, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=dict(clip.meta, pairedWith=pistol.id))
        if "crawl" in clip.name:
            out["planted_slide_mm_per_frame"] = H.slide(rig, clip, act, slot)
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("meta", "markers", "additive", "loop")}))
    props.place(None, 0)
    path = C.RENDERS / "08k_pistol_prone_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08k_pistol_prone_report", report)
    if not only:
        C.save_stage("08k_pistol_prone")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    D.PASS = PASS
    for name, (clip, act, slot) in acts.items():
        n, still = clip.N, name in ("prone_idle_light", "aim_prone_light")
        shots = [0, n // 2] if still else sorted({int(round(i * n / 7)) for i in range(8)})
        for view in ("right", "three_quarter_high"):
            D.strip08d(rig, act, slot, props, clip, shots, view, res=(800, 450), frame=(-0.30, 1.45) if view[0] == "t" else (-0.10, 1.25), target_y=-0.1)
        if still:
            D.strip08d(rig, act, slot, props, clip, [0], "front", res=(900, 720), frame=(-0.05, 0.75))


if __name__ == "__main__":
    main()
