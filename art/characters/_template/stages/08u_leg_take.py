"""Stage 08u: the breach pack, the proximity bomb and the repair tool taken from the left thigh and put back (asset contract section 3).

    npm run char -- <character> --stage 08u
    NO_RENDER=1 ...   skip the review renders;  ONLY=draw_breach ...   build only these (does not save);  LOOK=front,...  the views

draw_<item>: from empty hands to the first pose of ready_charge / ready_repair. The left hand takes the item from the thigh
(attach_hand_l) and brings it in front of the belly, where the right hand gets its usual hold (attach_hand) and the left one
goes to its own. stow_<item> is the same way back (attach_hand_l, attach_stow). draw_crouch_<item> and stow_crouch_<item> do
it over crouch_idle's legs, where the thigh is somewhere else. All are for the upper body.

On the leg the items hang smaller than they are (places.ts). In the left hand they grow to their full size, about the hand's
socket, which lies on the face the palm holds: so nothing slides in the hand. The clip field `held` says how the item lies
in socket_hand_l at its full size.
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
H = importlib.import_module("08h_prone")
J = importlib.import_module("08j_launchers")
L8 = importlib.import_module("08l_tools")
O = importlib.import_module("08o_pack_throw")

PASS = "08u-5"
FPS, SIDES = M.FPS, M.SIDES
V, T3 = Vector, Matrix.Translation
FROM = "08s_downed_pistol"
# item: the clip's word, the outfits it is measured on, the places (the first is the one taken first), the ready clip it ends in
ITEMS = {"breach": ("breach_pack", ("rugged_operator", "rebel_assault"), ("socket_charge_l", "socket_charge_r")),
         "bomb": ("proximity_bomb", ("iron_recon", "rebel_recon"), ("socket_charge_r", "socket_charge_l")),
         "repair": ("repair_tool", ("iron_engineer", "rebel_engineer"), ("socket_repair",))}
AIM = 0.25              # where the hand goes between two places: 0 at the first, 1 at the second
EASE = 0.10             # s: the item slides from its own place into the hand's hold


def places(char, wanted):
    """[(bone, the item's root in the bone's rest space without its size, size)] from a published character."""
    data = (C.EXPORT.parent.parent / char / "export" / f"{char}_lod0.glb").read_bytes()
    nodes = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]])["nodes"]
    up = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}

    def local(i):
        x, y, z, w = nodes[i].get("rotation", (0, 0, 0, 1))
        return T3(V(nodes[i].get("translation", (0, 0, 0)))) @ Quaternion((w, x, y, z)).to_matrix().to_4x4()

    c = Matrix.Rotation(math.radians(90), 4, "X")                      # glTF to Blender

    def world(i):
        return world(up[i]) @ local(i) if i in up else local(i)
    out = {}
    for i, n in enumerate(nodes):
        if n.get("name") in wanted:
            bone = up[i]
            b = c @ world(bone) @ c.inverted()
            out[n["name"]] = (nodes[bone]["name"], b.inverted() @ (c @ world(i) @ c.inverted()), n.get("scale", [1, 1, 1])[0], c @ world(i) @ c.inverted())
    return [out[w] for w in wanted]


class Item:
    def __init__(self, rig, word):
        self.word = word
        self.wid, chars, socks = ITEMS[word]
        self.tool = L8.Tool(self.wid)
        per = [places(c, socks) for c in chars]
        self.size = per[0][0][2]
        self.at = []
        for k in range(len(socks)):
            bone = per[0][k][0]
            inv = rig.data.bones[bone].matrix_local.inverted()
            self.at.append((bone, WA.lerp_m(inv @ per[0][k][3], inv @ per[1][k][3], 0.5)))
        self.S = None                                                  # the left hand's socket in the item's full-size root space

    def place(self, rig, k):
        bone, m = self.at[k]
        return rig.pose.bones[bone].matrix @ m

    def middle(self, rig):
        return WA.lerp_m(self.place(rig, 0), self.place(rig, 1), AIM) if len(self.at) > 1 else self.place(rig, 0)

    def small(self, S, k=None):
        m = S.copy()
        m.translation = S.translation * (self.size if k is None else k)
        return m

    def held(self, rig, k):
        """The item's root in the left hand at size k (a matrix with its size)."""
        return WA.socket_world(rig, "socket_hand_l") @ self.small(self.S, k).inverted() @ Matrix.Scale(k, 4)


def on_leg(rig, item, legs):
    """(spine_01, the item's place, the hands) in the first frame of a clip."""
    act = bpy.data.actions[legs]
    A.play(rig, act, act.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    out = rig.pose.bones["spine_01"].matrix.translation.copy(), item.middle(rig), {s: rig.pose.bones[f"hand_{s}"].matrix.copy() for s, _ in SIDES}
    A.stop(rig)
    return out


def holds(item):
    """Ways to lay the left palm on the item, in its root space: [(label, socket)]."""
    t, out = item.tool, []
    free = t.hold                                                      # Tool.palm answers in the hold's space
    if item.word == "repair":
        for a in range(0, 360, 30):                                    # round the body behind the nozzle
            for al in (0.02, 0.09):
                for th in (1, -1):
                    for sk in (-35, 0, 35):
                        m = WA.tube_hold("l", 0.03, al, a, th, sk)
                        m.translation = L8.under_tube(0.03, al, a).translation
                        out.append(((a, al, th, sk), m))
        return out
    top, mid = (89, (27, 0)) if item.word == "breach" else (69, (-10, -14))
    for a in range(0, 360, 20):                                        # flat on the outer face, the index finger's side turned a degrees
        for off in ((0, 0), (25, 0), (-25, 0)):
            ix = (math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
            out.append(((a, *off), free @ t.palm(mid[0] + off[0], top, mid[1] + off[1], (0, 1, 0), ix)))
    return out


def reach_score(rig, side, sock, poles):
    T, best = WA.hand_from_socket(rig, side, sock), (1e9, None)
    for p in poles:
        WA.place_poles(rig, {side: p})
        e = WA.reach_report(rig, {side: T})[side]
        best = min(best, (e["reach_err_mm"] + 2.0 * e["frame_err_deg"] + 3.0 * WA.arm_overshoot(rig, side), tuple(p)))
    rig[f"ik_arm_{side}"] = 0.0
    return best[0]


POLES = [V((x, y, z)) for x in (0.3, 0.7) for y in (0.3, 1.2) for z in (0.8,)]


def bodies(item, low):
    deep = {"breach": 0.0, "bomb": 0.0, "repair": 1.0}[item.word]
    d = 4.0 if low else 0.0
    r = WA.RELAX
    reach = dict(r, lean=7.0 + 11.0 * deep - d, twist=5.0, flex=9.0 + 9.0 * deep, head_z=14.0, head_x=12.0, neck=5.0, clav_l=-6.0 - 6.0 * deep, curl_l=0.6, curl_r=1.1)
    return reach, dict(reach, curl_l=1.9)


def define(rig, body, item, ready):
    """[draw, stow] for both kinds of legs; ready: the first key of the item's ready clip."""
    tool, hold = item.tool, item.tool.hold
    # Where the hands change: a little in front of and above the carry, rolled so that the left hand can keep its palm on the face.
    legs = {tag: on_leg(rig, item, clip) for tag, clip in (("", "idle"), ("crouch_", "crouch_idle"))}

    def leg_sock(tag, S, off=(0, 0, 0)):
        spine, place, _ = legs[tag]
        return lambda r: T3(r.pose.bones["spine_01"].matrix.translation - spine + V(off)) @ place @ item.small(S)
    meet_b = dict(WA.mix(ready.body, WA.RELAX, 0.25), twist=ready.body["twist"] + 2.0, head_x=8.0, neck=5.0, curl_l=1.6, curl_r=1.4)
    W1 = ready.W(rig, body) if callable(ready.W) else ready.W
    turns = [(ro, yw, pt) for ro in (-120, -90, -60, -30, 0, 30, 60, 90, 120) for yw in (-25, 0, 25, 50) for pt in (-30, 0, 30)]

    def meet(ro, yw, pt):
        """The carry's frame turned about the item's length, about his left-right line and about the upright, 3 cm up and forward."""
        m = W1 @ Matrix.Rotation(math.radians(ro), 4, "Y")
        q = Matrix.Rotation(math.radians(yw), 4, "Z") @ Matrix.Rotation(math.radians(pt), 4, "X") @ m.to_3x3().to_4x4()
        q.translation = m.translation + V((0.02, -0.03, 0.03))
        return q
    # the palm that suits the leg, both ways of standing, and the change of hands
    cands = holds(item)
    a = {}
    for tag in legs:
        WA.pose_body(rig, bodies(item, bool(tag))[0], 0.0)
        for lab, S in cands:
            a[lab] = max(a.get(lab, 0.0), reach_score(rig, "l", leg_sock(tag, S)(rig), POLES))
    good = sorted(cands, key=lambda c: a[c[0]])[:16]
    WA.pose_body(rig, meet_b, 0.0)
    right = {t: reach_score(rig, "r", meet(*t) @ WA.ATTACH.inverted(), [V((-p.x, p.y, p.z)) for p in POLES]) for t in turns}
    right = {t: e for t, e in right.items() if e < 25.0}
    first = sorted(((a[lab] + 1.5 * reach_score(rig, "l", meet(*t) @ hold.inverted() @ S, POLES) + right[t] + 0.1 * abs(t[0]) + 0.1 * abs(t[2]), lab, t) for lab, S in good for t in right), key=lambda x: x[0])[:80]
    sets, half, swap = dict(cands), {}, {}
    for _, lab, t in first:                                            # the left hand's way from this hold to its own
        x, y = meet(*t) @ hold.inverted() @ sets[lab], W1 @ ready.l[1]
        swap[lab, t] = max(reach_score(rig, "l", WA.lerp_m(x, y, u), POLES) for u in (0.25, 0.5, 0.75))
    WA.pose_body(rig, WA.mix(bodies(item, False)[1], meet_b, 0.45), 0.0)
    for _, lab, t in first:                                            # and the arm on the way up
        m = WA.lerp_m(leg_sock("", sets[lab])(rig), meet(*t) @ hold.inverted() @ sets[lab], 0.5)
        m.translation += V((0.05, -0.05, 0.0))
        half[lab, t] = reach_score(rig, "l", m, POLES)
    WA.pose_body(rig, meet_b, 0.0)
    # Where the straight way would twist the wrist, the hand lets go, turns clear of the item and comes back to its own hold.
    via, spin = {}, [Matrix.Rotation(math.radians(d), 4, ax) for ax in "XYZ" for d in (-150, -110, -70, 70, 110, 150)]
    for e, lab, t in sorted(first, key=lambda c: c[0] + 0.7 * half[c[1], c[2]])[:10]:
        if swap[lab, t] < 15.0:
            continue
        x, y = meet(*t) @ hold.inverted() @ sets[lab], W1 @ ready.l[1]
        for q in spin:
            m = x @ q
            m.translation = (x.translation + y.translation) * 0.5 + V((0.07, 0.02, -0.03))
            worst = 0.0
            for p in (m, WA.lerp_m(x, m, 0.5), WA.lerp_m(m, y, 0.5)):
                worst = max(worst, reach_score(rig, "l", p, POLES))
                if worst >= swap[lab, t]:
                    break
            if worst < swap[lab, t]:
                swap[lab, t], via[lab, t] = worst, m
    best = min(((e + 0.7 * half[lab, t] + swap[lab, t], lab, t) for e, lab, t in first), key=lambda x: x[0])
    item.S = dict(cands)[best[1]]
    Wm, clear = meet(*best[2]), via.get(best[1:])
    C.log("hold", item.word, best[1], "turn", best[2], "score", round(best[0], 1), "leg", round(a[best[1]], 1), "half", round(half[best[1], best[2]], 1), "swap", round(swap[best[1], best[2]], 1), "clear", bool(clear), "right", round(right[best[2]], 1))
    S = hold.inverted() @ item.S                                       # in the hold's space, as the clip's weapon frame
    clips = []
    for tag, legclip in (("", "idle"), ("crouch_", "crouch_idle")):
        reach, grab = bodies(item, bool(tag))
        sock = lambda off=(0, 0, 0), tag=tag: ("frame", lambda r, b: WA.hand_from_socket(r, "l", leg_sock(tag, item.S, off)(r)))      # noqa: E731
        W_leg = lambda off, tag=tag: (lambda r, b: leg_sock(tag, item.S, off)(r) @ S.inverted())      # noqa: E731
        carry = ("carry", S)
        near_r = ("frame", lambda r, b: WA.hand_from_socket(r, "r", T3(V((-0.07, 0.02, -0.02))) @ Wm @ WA.ATTACH.inverted()))
        lift = WA.mix(grab, meet_b, 0.45)

        def halfway(r, b, tag=tag):
            """On the way up it swings out in front of the hip, clear of the thigh and the belt; crouched it goes over the raised thigh."""
            m = WA.lerp_m(W_leg((0, 0, 0), tag)(r, b), Wm, 0.5)
            m.translation += V((0.05, -0.01, 0.11)) if tag else V((0.05, -0.05, 0.0))
            return m
        up_off = (0.09, -0.01, 0.06) if tag else (0.045, -0.03, 0.025)
        keys = [WA.Key(0.0, WA.RELAX), WA.Key(0.26, dict(WA.mix(WA.RELAX, reach, 0.8), curl_l=0.4), None, "hang", sock((0.035, -0.045, 0.045)), {"l": V((0.30, 1.1, 0.9)), "_auto_l": True}),
                WA.Key(0.40, reach, None, "hang", sock()), WA.Key(0.50, grab, W_leg((0, 0, 0)), "hang", carry),
                WA.Key(0.62, dict(grab, lean=grab["lean"] - 1.5), W_leg(up_off), "hang", carry),
                WA.Key(0.88, dict(lift, curl_r=0.7), halfway, near_r, carry),
                WA.Key(1.18, meet_b, Wm, "grip", carry), WA.Key(1.26, dict(meet_b, curl_r=ready.body["curl_r"]), Wm, "grip", carry),
                WA.Key(1.58, ready.body, ready.W, "grip", ready.l, dict(ready.poles)), WA.Key(1.70, ready.body, ready.W, "grip", ready.l, dict(ready.poles))]
        if tag:                                                        # crouched the arm would hang through the item: the hand comes from the knee and goes back there
            spine, _, knee = legs[tag]
            on_knee = lambda r, s="l", off=(0.0, 0.09, 0.08): T3(r.pose.bones["spine_01"].matrix.translation - spine + V(off)) @ knee[s]      # noqa: E731

            def off_knee(r, b, tag=tag):
                m = WA.lerp_m(on_knee(r), WA.hand_from_socket(r, "l", leg_sock(tag, item.S)(r)), 0.5)
                m.translation += V((0.06, 0.02, 0.13))
                return m
            keys[0] = WA.Key(0.0, WA.RELAX, None, "hang", ("frame", lambda r, b: on_knee(r)))
            keys.insert(1, WA.Key(0.13, dict(WA.mix(WA.RELAX, reach, 0.4), curl_l=0.6), None, "hang", ("frame", off_knee)))
            for k in keys:                                                # the right hand waits where it rests in the crouch
                if k.r == "hang":
                    k.r = ("frame", lambda r, b: on_knee(r, "r"))
        if clear:
            keys.insert(-2, WA.Key(1.42, dict(WA.mix(meet_b, ready.body, 0.5), curl_l=0.9), WA.lerp_m(Wm, W1, 0.4), "grip", ("frame", lambda r, b: WA.hand_from_socket(r, "l", clear))))
        T = keys[-1].t
        up = L8.ToolClip(f"draw_{tag}{item.word}", tool, keys, markers=[("attach_hand_l", 0.50), ("attach_hand", 1.20)], carry={"l": S})
        down = L8.ToolClip(f"stow_{tag}{item.word}", tool, WA.reverse(keys, T), markers=[("attach_hand_l", T - 1.20), ("attach_stow", T - 0.50)], carry={"l": S})
        for c in (up, down):
            c.legs, c.item, c.up = legclip, item, c is up
            clips.append(c)
    return clips


class Props(D.Props):
    """The stowed guns, and the items on the leg; one of them goes to the hand and back."""

    def __init__(self, rig, items):
        super().__init__(rig)
        self.roots = {w: [WA.append_weapon(i.wid, f"{i.wid}_{k}_08u") for k in range(len(i.at))] for w, i in items.items()}

    def set(self, clip, f):
        self.place(None, f)
        it, t, mk = clip.item, f / FPS, dict(clip.markers)
        for w, rs in self.roots.items():
            for r in rs:
                WA.show(r, w == it.word)
        for k, r in enumerate(self.roots[it.word]):
            r.matrix_world = it.place(self.rig, k) @ Matrix.Scale(it.size, 4)
        r = self.roots[it.word][0]
        r.matrix_world = where(self.rig, clip, t)
        bpy.context.view_layer.update()

    def reset(self, clip):
        pass


def where(rig, clip, t):
    """The item as the game shows it at t (contract section 3)."""
    it, mk = clip.item, dict(clip.markers)
    s = lambda x: min(1.0, max(0.0, x)) ** 2 * (3 - 2 * min(1.0, max(0.0, x)))        # noqa: E731
    leg = it.place(rig, 0)
    grip = lambda: WA.socket_world(rig, "socket_hand_r") @ WA.ATTACH @ it.tool.hold.inverted()       # noqa: E731
    a, b = (mk["attach_hand_l"], mk["attach_hand"]) if clip.up else (mk["attach_hand_l"], mk["attach_stow"])
    if t < a - 1e-6:
        return leg @ Matrix.Scale(it.size, 4) if clip.up else grip()
    if t >= b - 1e-6:
        return grip() if clip.up else leg @ Matrix.Scale(it.size, 4)
    u = s((t - a) / (b - a))
    k = it.size + (1 - it.size) * (u if clip.up else 1 - u)
    m = it.held(rig, k)
    e = s((t - a) / EASE) if clip.up else s((b - t) / EASE)            # from and to its own place
    rigid = WA.lerp_m(leg, m.normalized(), e) if e < 1 else m.normalized()
    return rigid @ Matrix.Scale(k, 4)


def main():
    C.load_stage(FROM)
    rig = bpy.data.objects["rig"]
    R.reset_pose(rig)                                     # the stage before may be saved in a pose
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
    clips, items = [], {}
    with C.rig_only():
        for word in ITEMS:
            if only and not any(n.endswith(word) for n in only):
                continue
            it = items[word] = Item(rig, word)
            ready = (L8.repair_clips if word == "repair" else L8.charge_clips)(rig, L8.Tool("repair_tool" if word == "repair" else "breach_pack"))[0]
            ready.prepare(rig, body)
            if word == "repair" and not only:                          # its place moved after 08l was last saved: baked again, the rest of 08l stays
                frames = []
                for f in range(ready.N + 1):
                    ready.pose(rig, f)
                    frames.append(A.capture(rig, names))
                bpy.data.actions.remove(bpy.data.actions["ready_repair"])
                A.bake(rig, "ready_repair", frames, names)
                R.reset_pose(rig)
            clips += [c for c in define(rig, body, it, ready.keys[0]) if not only or c.name in only]
    props = Props(rig, items)
    report, acts = {"stage": "08u_leg_take", "pass": PASS, "fps": FPS, "clips": {}}, {}
    for clip in clips:
        frames, miss = [], {"l": 0.0, "r": 0.0}
        with C.rig_only():
            clip.prepare(rig, body)
            for f in range(clip.N + 1):
                clip.pose(rig, f)
                P = rig.pose.bones
                for s, _ in SIDES:
                    if rig[f"ik_arm_{s}"] < 0.99:
                        continue
                    T = P[f"ctrl_hand_ik_{s}"].matrix
                    e = (P[f"hand_{s}"].matrix.translation - T.translation).length * 1000
                    if e > miss[s]:
                        miss[s], miss[f"{s}_at"] = round(e, 1), f
                    d = round(WA.qangle(P[f"hand_{s}"].matrix, T))
                    if d > miss.get(f"{s}_deg", 0):
                        miss[f"{s}_deg"], miss[f"{s}_deg_at"] = d, f
                    if d > 15:
                        miss.setdefault(f"{s}_over", []).append([f, d])
                frames.append(A.capture(rig, names))
        old = bpy.data.actions.get(clip.name)
        if old:
            bpy.data.actions.remove(old)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, H.LIMITS, H.ORDERS)
        a = O.over(rig, names, clip, act, slot)
        acts[clip.name] = (clip, *a)
        A.play(rig, *a)
        jumps, prev = {}, None                                         # how far the item goes in one frame at each marker, less the hand's own way
        mk = {n: int(round(t * FPS)) for n, t in clip.markers}
        for f in range(clip.N + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            m = where(rig, clip, f / FPS)
            if prev is not None:
                step = (m.translation - prev.translation).length * 1000
                if f in mk.values():
                    jumps[next(n for n, v in mk.items() if v == f)] = round(step)
                jumps["longest"] = max(jumps.get("longest", [0, 0]), [round(step), f])
            prev = m
        f = mk["attach_hand_l"] if clip.up else mk["attach_stow"]
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        off = clip.item.held(rig, clip.item.size).normalized().inverted() @ clip.item.middle(rig)
        A.stop(rig)
        h = clip.item.S.inverted()
        g = L8.gltf(h)
        out.update(hand_target_miss_mm=miss, item_step_mm=jumps, off_place_mm=round(off.translation.length * 1000, 1), off_place_deg=round(math.degrees(off.to_quaternion().angle)),
                   markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta={"pairedWith": clip.wpn.id, "held": g})
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("meta", "markers", "additive", "loop")}))
    path = C.RENDERS / "08u_leg_take_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08u_leg_take_report", report)
    if not os.environ.get("NO_RENDER"):
        M.floor_plane()
        J.PASS = PASS
        for name, (clip, act, slot) in acts.items():
            fr = [int(x) for x in os.environ["FR"].split(",")] if os.environ.get("FR") else sorted({int(round(k.t * FPS)) for k in clip.keys})
            for view in os.environ.get("LOOK", "front,left").split(","):
                J.strip(rig, act, slot, props, clip, fr, view, (440, 440), (-0.05, 1.95) if clip.legs == "idle" else (-0.05, 1.6), -0.25)
    if not only:
        for a in [a for a in bpy.data.actions if a.name.startswith("look_")]:
            bpy.data.actions.remove(a)
        for o in [o for o in bpy.data.objects if ":" in o.name]:
            o.hide_render = True
        C.save_stage("08u_leg_take")


if __name__ == "__main__":
    main()
