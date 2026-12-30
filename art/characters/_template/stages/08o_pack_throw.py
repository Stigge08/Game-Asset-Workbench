"""Stage 08o: throwing a pack with the left hand (asset contract section 3, "What is carried on the body").

    npm run char -- <character> --stage 08o
    NO_RENDER=1 ...   skip the review renders;  ONLY=throw_pack_medium ...   build only these (does not save)
    LOOK=front,...    the views of the review strips, one picture per key

The left hand takes a medpack or an ammo pack from the outside of the left thigh and tosses it a few metres, underarm; the
right hand keeps the gun meanwhile.

- throw_pack_medium, throw_pack_light: from and to ready_medium / ready_light, for the upper body over a stand or a walk.
- throw_pack_crouch_medium, throw_pack_crouch_light: the same over crouch_idle's legs, where the thigh is somewhere else.
- throw_pack_prone, throw_pack_prone_light: full body, from and to prone_idle / prone_idle_light.

Markers: pack_take (the pack goes from its place to the hand) and pack_release. The hand goes between the two places,
nearer to socket_pack_l than to socket_pack_r, so that one clip serves both.
"""
import importlib
import json
import math
import os
import struct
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
E8 = importlib.import_module("08e_locomotion")
H = importlib.import_module("08h_prone")
J = importlib.import_module("08j_launchers")
K = importlib.import_module("08k_pistol_prone")
L8 = importlib.import_module("08l_tools")

PASS = "08o-2"
FPS, SIDES = M.FPS, M.SIDES
V, T3 = Vector, Matrix.Translation
PACKS = {"socket_pack_l": "medpack", "socket_pack_r": "ammo_pack"}
AIM = 0.3               # where the hand goes: 0 at socket_pack_l, 1 at socket_pack_r
EASE = 0.10             # s: the pack slides from its place into the hand


def pack_places():
    """{socket: (bone, the pack's root in the bone's rest space)}, from the published character (places.json writes them there)."""
    data = (C.EXPORT / f"{C.NAME}_lod0.glb").read_bytes()
    nodes = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])["nodes"]
    up = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}

    def world(i):
        n = nodes[i]
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        m = T3(V(n.get("translation", (0, 0, 0)))) @ Quaternion((w, x, y, z)).to_matrix().to_4x4()
        return world(up[i]) @ m if i in up else m
    c = Matrix.Rotation(math.radians(90), 4, "X")                      # glTF to Blender
    return {n["name"]: (nodes[up[i]]["name"], c @ world(i) @ c.inverted()) for i, n in enumerate(nodes) if n.get("name") in PACKS}


class Pack:
    def __init__(self, rig):
        self.at = {}
        for sock, (bone, W) in pack_places().items():
            self.at[sock] = (bone, rig.data.bones[bone].matrix_local.inverted() @ W)
        self.hold = L8.Tool("medpack").hold

    def place(self, rig, sock):
        bone, m = self.at[sock]
        return rig.pose.bones[bone].matrix @ m

    def middle(self, rig):
        return WA.lerp_m(self.place(rig, "socket_pack_l"), self.place(rig, "socket_pack_r"), AIM)

    def socket(self, root):
        """The left hand socket that holds a pack whose root is there."""
        return root @ self.hold @ WA.ATTACH.inverted()

    def root(self, rig):
        """The pack in the left hand."""
        return WA.socket_world(rig, "socket_hand_l") @ WA.ATTACH @ self.hold.inverted()


# ------------------------------------------------------------------ on the feet
def legs_of(rig, pack, clip):
    """(spine_01, the middle place of the packs) with the legs of a clip's first frame."""
    act = bpy.data.actions[clip]
    A.play(rig, act, act.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    out = rig.pose.bones["spine_01"].matrix.translation.copy(), pack.middle(rig)
    A.stop(rig)
    return out


def standing(rig, pack, wpn, held, name, legs, low):
    """held: the first key of the ready clip. low: the crouch, where he leans over less and the thigh lies level."""
    spine, place = legs_of(rig, pack, legs)
    ready, W0 = held.body, held.W
    pole = dict(held.poles)
    right = {k: v for k, v in pole.items() if k.endswith("_r") or k == "r"}
    free = dict(ready, curl_l=0.7)
    b = lambda **kw: dict(free, **{k: free[k] + v if k != "curl_l" else v for k, v in kw.items()})        # noqa: E731
    here = lambda r: T3(r.pose.bones["spine_01"].matrix.translation - spine)                           # noqa: E731   the legs' waist to this one

    def gun(dx=0.0, dy=0.0, dz=0.0, pitch=0.0, cant=0.0):
        return lambda r, bb: T3(V((dx, dy, dz))) @ (W0(r, bb) if callable(W0) else W0) @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(cant), 4, "Y")

    def on_pack(off=(0.0, 0.0, 0.0)):
        return ("frame", lambda r, bb: WA.hand_from_socket(r, "l", T3(V(off)) @ here(r) @ pack.socket(place)))

    def hand(x, y, z, fwd, up):
        """The hand x to his left, y in front of and z above the left shoulder's rest place over the waist."""
        return ("frame", lambda r, bb: WA.hand_at(r, "l", r.pose.bones["spine_01"].matrix.translation + V((x, -y, z)), V(fwd), V(up)))

    def arm(swing, bend, out, up):
        """The arm swung forward from the hanging arm (- back) and out to his left, the elbow bent, the wrist straight; degrees."""
        def at(r, bb):
            B, a, o = r.data.bones, math.radians(swing), math.radians(out)
            u, l = B["upperarm_l"].length, B["lowerarm_l"].length
            e = math.radians(bend)
            go = lambda q: V((math.sin(o), -math.sin(q) * math.cos(o), -math.cos(q) * math.cos(o)))       # noqa: E731
            sh = r.pose.bones["upperarm_l"].head.copy()
            m = WA.hand_at(r, "l", sh, go(a + e), V(up))
            m.translation = sh + go(a) * u + go(a + e) * l
            return m
        return ("frame", at)
    d, pt = 4.0 if low else 0.0, -11.0 if wpn.slot == "light" else 0.0          # the pistol is not let sag
    alone = gun(-0.015, 0.03, -0.015, pitch=5.0 + pt, cant=-6.0)                    # drawn in, the butt under the arm
    back_ = gun(-0.02, 0.035, -0.02, pitch=7.0 + pt, cant=-8.0)
    fwd_ = gun(-0.03, 0.05, -0.005, pitch=3.0 + pt, cant=-4.0)
    reach = b(lean=7.0 - d, twist=6.0, flex=6.0, head_z=16.0, head_x=11.0, neck=4.0, clav_l=-5.0, curl_l=0.6)
    grab = dict(reach, curl_l=2.3)
    wind = b(lean=5.0 - d, twist=14.0, flex=9.0, head_z=-10.0, clav_l=-2.0, curl_l=2.4)
    toss = b(lean=-1.0, twist=-10.0, flex=5.0, head_z=7.0, clav_l=4.0, curl_l=1.0)
    foll = b(lean=-1.5, twist=-13.0, flex=2.0, head_z=7.0, clav_l=8.0, curl_l=0.3)
    k = lambda t, body, W, l, elbow=None: WA.Key(t, body, W, "grip", l, dict(right, **({"l": V(elbow), "_auto_l": True} if elbow else {})))         # noqa: E731
    tucked = (0.42, 0.10, 0.45)                                               # the elbow under the hand, not out to the side
    behind = (0.55, 1.2, 1.2)
    mid_ = gun(-0.025, 0.042, -0.012, pitch=5.0 + pt, cant=-6.0)
    keys = [WA.Key(0.0, ready, W0, "grip", "support", pole),
            k(0.30, dict(WA.mix(ready, reach, 0.85), curl_l=0.4), alone, on_pack((0.07, -0.02, 0.05))),
            k(0.44, reach, alone, on_pack()), k(0.52, grab, alone, on_pack()),
            k(0.62, dict(grab, lean=grab["lean"] - 1.5), alone, on_pack((0.06, 0.01, 0.04))),
            k(0.80, wind, back_, arm(*((-48, 33, 20) if low else (-42, 19, 11)), (0.40, -0.9, 0.2)), behind),
            k(0.94, WA.mix(wind, toss, 0.5), mid_, arm(*((-8, 40, 36) if low else (-5, 25, 12)), (0.75, -0.6, 0.2)), (0.75, 0.9, 1.0)),
            k(1.06, toss, fwd_, arm(*((46, 24, 14) if low else (42, 22, 6)), (0.85, -0.2, 0.5)), tucked),
            k(1.18, foll, fwd_, arm(*((66, 16, 8) if low else (64, 16, 3)), (0.80, 0.0, 0.55)), tucked),
            k(1.42, dict(WA.mix(foll, ready, 0.6), curl_l=0.8), alone, arm(38, 48, 2, (0.5, 0.1, 0.8)), tucked),
            WA.Key(1.68, ready, W0, "grip", "support", pole), WA.Key(1.80, ready, W0, "grip", "support", pole)]
    c = L8.ToolClip(name, wpn, keys, markers=[("pack_take", 0.50), ("pack_release", 1.0667)])
    c.legs = legs
    return c


# ------------------------------------------------------------------ lying down
def lying(rig, pack, wpn, idle, W0, sup, name, tail):
    P = rig.pose.bones
    H.pose(rig, idle, W0, W0 @ sup)
    elbows = {s: P[f"lowerarm_{s}"].head.copy() for s, _ in SIDES}
    grip = {"r": WA.grip_target(rig, W0)}
    px, py, pz, yaw, _ = idle["pelvis"]

    def body(roll, **kw):
        b = dict(idle, pelvis=(px, py, pz + 0.0012 * abs(roll), yaw, roll), gnd_l=0.0, **{k: idle[k] + v if k not in ("phi_l", "curl_l") else v for k, v in kw.items()})
        return H.rest_elbows(rig, b, grip, elbows)

    def neutral(b, at, bend=0.0, up=0.0):
        """Left hand at a point with the wrist straight."""
        B = rig.data.bones
        rel = B["lowerarm_l"].matrix_local.inverted() @ B["hand_l"].matrix_local
        m = P["hand_l"].matrix.copy()
        for _ in range(3):
            m.translation = at
            H.pose(rig, b, W0, m)
            m = P["lowerarm_l"].matrix @ rel @ Matrix.Rotation(math.radians(bend), 4, "X")
        if up:                                                                # the palm turned up
            palm = rel_palm.inverted() @ A.PALM["l"]
            m = max((m @ Matrix.Rotation(math.radians(a), 4, "Y") for a in (up, -up)), key=lambda q: (q.to_3x3() @ palm).z)
        m.translation = at
        return ("g", m)
    rel_palm = rig.data.bones["hand_l"].matrix_local.to_3x3()
    reach = body(10.0, twist=8.0, lean=18.0, ext=-3.0, clav_l=-10.0, neck_z=6.0, head_z=6.0, phi_l=95.0, curl_l=0.6)
    H.pose(rig, reach, W0)
    on = lambda off=(0, 0, 0): ("g", WA.hand_from_socket(rig, "l", T3(V(off)) @ pack.socket(pack.middle(rig))))        # noqa: E731
    take, near, off_ = on(), on((0.06, -0.05, 0.05)), on((0.07, -0.02, 0.06))
    grab = dict(reach, curl_l=2.3)
    wind = body(10.0, twist=9.0, lean=8.0, ext=-5.0, clav_l=-4.0, phi_l=80.0, curl_l=2.4)
    toss = body(8.0, twist=-7.0, lean=-6.0, ext=-9.0, clav_l=6.0, phi_l=45.0, curl_l=0.6)
    foll = body(5.0, twist=-9.0, lean=-5.0, ext=-7.0, clav_l=9.0, phi_l=45.0, curl_l=0.2)
    H.pose(rig, idle, W0, W0 @ sup)
    sh = P["upperarm_l"].head.copy()
    k, s_ = H.Key, ("w", sup)
    out = body(6.0, twist=4.0, lean=-2.0, ext=-2.0, phi_l=70.0, curl_l=0.6)
    keys = [k(0.0, idle, W0, s_), k(0.24, out, W0, neutral(out, sh + V((0.20, -0.18, -0.12)))), k(0.46, dict(reach, curl_l=0.4), W0, near), k(0.60, reach, W0, take), k(0.68, grab, W0, take),
            k(0.80, grab, W0, off_), k(0.98, wind, W0, neutral(wind, sh + V((0.36, 0.22, 0.00)))), k(1.24, toss, W0, neutral(toss, sh + V((0.30, -0.44, -0.06)), up=105.0)),
            k(1.36, foll, W0, neutral(foll, sh + V((0.18, -0.54, 0.00)), up=105.0)), k(1.62, out, W0, neutral(out, sh + V((0.10, -0.40, -0.04)))), k(1.90, idle, W0, s_), k(2.0, idle, W0, s_)]
    c = H.Clip(name, keys, markers=[("pack_take", 0.6667), ("pack_release", 1.2333)], meta={"note": f"from and to prone_idle{tail}'s first pose"})
    c.wpn, c.legs = wpn, None
    act = bpy.data.actions["prone_idle" + tail]
    A.play(rig, act, act.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    c.join_in = c.join_out = A.capture(rig, A.deform_names(rig))
    A.stop(rig)
    return c


# ------------------------------------------------------------------ pictures
class Props(D.Props):
    """The stowed loadout with the gun in the right hand, and a pack on each place; the upper one is thrown."""

    def __init__(self, rig, pack):
        super().__init__(rig)
        self.pack = pack
        self.packs = {s: WA.append_weapon(w, f"{w}_08o") for s, w in PACKS.items()}

    def set(self, clip, f):
        self.place(None, f)
        t, mk, slot = f / FPS, dict(clip.markers), clip.wpn.slot
        for _, r in self.stow[slot]:
            WA.show(r, False)
        for r in self.hand.values():
            WA.show(r, False)
        WA.show(self.hand[slot], True)
        self.hand[slot].matrix_world = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH
        for s, r in self.packs.items():
            r.matrix_world = self.pack.place(self.rig, s)
        r = self.packs["socket_pack_l"]
        e = min(1.0, max(0.0, (t - mk["pack_take"]) / EASE))
        r.matrix_world = WA.lerp_m(r.matrix_world, self.pack.root(self.rig), e * e * (3 - 2 * e))
        WA.show(r, t <= mk["pack_release"] + 1e-6)
        bpy.context.view_layer.update()

    def reset(self, clip):
        pass


def over(rig, names, clip, act, slot):
    """An upper-body clip over the legs it is made for, as the game layers it (contract section 6)."""
    if not clip.legs:
        return act, slot
    B, low = rig.data.bones, bpy.data.actions[clip.legs]
    A.play(rig, low, low.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    legs = A.capture(rig, names)
    A.stop(rig)
    up = {x for x in names if x == "spine_01" or any(p.name == "spine_01" for p in B[x].parent_recursive)}
    A.play(rig, act, slot)
    frames = []
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        fr = A.capture(rig, names)
        d = T3(legs["spine_01"].translation - fr["spine_01"].translation)
        frames.append({x: d @ fr[x] if x in up else legs[x].copy() for x in names})
    A.stop(rig)
    return A.bake(rig, f"look_{clip.name}", frames, names)


def main():
    C.load_stage("08n_parachute")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    want = lambda n: not only or n in only                                        # noqa: E731
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)
    body, pack = WA.Body(rig), Pack(rig)
    W = {slot: WA.Weapon(wid) for slot, wid in WA.LOADOUT.items()}
    for slot, w in W.items():
        w.slot = slot
    crouch_pz = json.loads((C.RENDERS / "08d_motion_report.json").read_text())["solve"]["crouch_pelvis_drop_m"]
    clips = []
    with C.rig_only():
        WA.solve_aim, H.solve_aim = J.remember(WA.solve_aim), J.remember(H.solve_aim)
        WA.heavy_draw = lambda *a: []
        held = {}
        if any(want(f"throw_pack_{c}{s}") for c in ("", "crouch_") for s in ("medium", "light")):
            held = {"medium": next(c for c in WA.define_clips(rig, body, W)[0] if c.name == "ready_medium"), "light": E8.ready_light(rig, body, W["light"])}
        for slot, c in held.items():
            c.prepare(rig, body)
            for tag, legs in (("", "idle"), ("crouch_", "crouch_idle")):
                if want(f"throw_pack_{tag}{slot}"):
                    clips.append(standing(rig, pack, W[slot], c.keys[0], f"throw_pack_{tag}{slot}", legs, bool(tag)))
        for slot, tail, mod in (("medium", "", H), ("light", "_light", K)):
            if want("throw_pack_prone" + tail):
                idle, W0, L0 = next(c for c in mod.define(rig, body, W[slot], names, crouch_pz)[0] if c.name == "prone_idle" + tail).at(0.0)
                clips.append(lying(rig, pack, W[slot], idle, W0, W0.inverted() @ L0, "throw_pack_prone" + tail, tail))
    props = Props(rig, pack)
    report, acts = {"stage": "08o_pack_throw", "pass": PASS, "fps": FPS, "clips": {}}, {}
    for clip in clips:
        frames, miss = [], {"l": 0.0, "r": 0.0}
        with C.rig_only():
            if clip.legs:
                clip.prepare(rig, body)
            for f in range(clip.N + 1):
                got = clip.pose(rig, f)
                P = rig.pose.bones
                for s, _ in SIDES:
                    T = P[f"ctrl_hand_ik_{s}"].matrix
                    e = (P[f"hand_{s}"].matrix.translation - T.translation).length * 1000
                    if e > miss[s]:
                        miss[s], miss[f"{s}_at"] = round(e, 1), f
                    miss[f"{s}_end_deg"] = round(WA.qangle(P[f"hand_{s}"].matrix, T))
                    miss[f"{s}_deg"] = max(miss.get(f"{s}_deg", 0), round(WA.qangle(P[f"hand_{s}"].matrix, T)))
                frames.append(A.capture(rig, names))
        if not clip.legs:
            H.blend_joins(rig, clip, frames, names)
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        a = over(rig, names, clip, act, slot)
        acts[clip.name] = (clip, *a)
        A.play(rig, *a)
        near = (9.0, 0)
        for f in range(int(0.75 * FPS), clip.N + 1):                      # the swing past the thigh and the knee
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            P = rig.pose.bones
            for h in (P["hand_l"].head, P["middle_01_l"].head):
                for n in ("thigh_l", "calf_l"):
                    p, q = P[n].head, P[n].tail
                    k = min(1.0, max(0.0, (h - p).dot(q - p) / (q - p).length_squared))
                    near = min(near, ((h - p - (q - p) * k).length, f))
        bpy.context.scene.frame_set(int(round(dict(clip.markers)["pack_take"] * FPS)))
        bpy.context.view_layer.update()
        e = pack.root(rig).inverted() @ pack.middle(rig)
        A.stop(rig)
        meta = {"pairedWith": clip.wpn.id, "note": getattr(clip, "meta", {}).get("note", ""), "alsoWith": [f"weapon.{w}" for w in PACKS.values()] + (["weapon.grenadier_generic"] if clip.wpn.slot == "medium" else [])}
        out.update(pack_off_at_take_mm=round(e.translation.length * 1000, 1), pack_turn_at_take_deg=round(math.degrees(e.to_quaternion().angle)) , hand_target_miss_mm=miss, swing_to_leg_axis_mm=[round(near[0] * 1000), near[1]],
                   markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=meta)
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("meta", "markers", "additive", "loop")}))
    report["pairings"] = [{"with": f"weapon.{w}", "versions": "^0.1.0", "slot": "pack", "stowSockets": list(PACKS), "handSocket": "socket_hand_l", "handNode": "hand",
                           "supportNode": None, "clips": [], "offset": None} for w in PACKS.values()]
    path = C.RENDERS / "08o_pack_throw_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08o_pack_throw_report", report)
    if not os.environ.get("NO_RENDER"):
        M.floor_plane()
        J.PASS = PASS
        for name, (clip, act, slot) in acts.items():
            fr = sorted({int(round(t * FPS)) for t in [k.t for k in clip.keys] + [dict(clip.markers)["pack_release"]]})
            for view in os.environ.get("LOOK", "front,left").split(","):
                J.strip(rig, act, slot, props, clip, fr, view, (440, 440), (-0.05, 1.95) if clip.legs == "idle" else (-0.05, 1.6) if clip.legs else (-0.25, 1.25), -0.25 if clip.legs else -0.45)
    if not only:
        for a in [a for a in bpy.data.actions if a.name.startswith("look_")]:
            bpy.data.actions.remove(a)
        for o in [o for o in bpy.data.objects if ":" in o.name]:
            o.hide_render = True
        C.save_stage("08o_pack_throw")


if __name__ == "__main__":
    main()
