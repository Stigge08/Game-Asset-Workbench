"""Stage 08h: lying on the front with the carbine (asset contract section 6, "Prone").

    npm run char -- <character> --stage 08h
    NO_RENDER=1 ...   skip the review renders;  ONLY=prone_idle ...   build only these (does not save)
    PROBE=1 ...       key poses only: joint limits, contact and one picture per clip (does not save)

Loads 08g_revive and adds, all full body with the carbine in the right hand:

- prone_idle, aim_prone_medium: on both elbows; the head up over the sights, or the eye behind them.
- prone_crawl: high crawl, right hand with the carbine and left leg together, then the other pair; in place.
- crouch_to_prone, prone_to_crouch: from and to the crouch with the carbine at low ready
  (crouch_idle's hips and legs under ready_medium's upper body, as the game layers them).
- reload_prone_medium: the times of reload_medium; the magazine comes from the left pouch on the chest.

Everything is posed in the world: the pelvis pitches over with `hinge`, a foot is placed by its ankle, a
hand holds in the space of what it touches (the ground or the weapon) and an elbow on the ground (`gnd`)
is put where the upper arm and forearm meet at elbow height. The origin is on the ground under the hips.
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
import motion_curves as MC  # noqa: E402

R = importlib.import_module("06_rig")
A = importlib.import_module("08_anim")
WA = importlib.import_module("08b_weapon_anim")
M = importlib.import_module("08c_motion")
D = importlib.import_module("08d_motion")

PASS = "08h-3"
FPS, SIDES = M.FPS, M.SIDES
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ELBOW_Z = 0.058                    # elbow joint above the ground with the sleeve on it
KNEE_Z = 0.118                     # knee joint above the ground with the pad under it
HINGE = 90.0                       # pelvis flat on the ground: the back bends up from it
LIMITS, ORDERS = {}, {}


def rot(axis, deg):
    return Quaternion(axis, math.radians(deg)).to_matrix().to_4x4()


# ------------------------------------------------------------------ pose
def ankle(x, y, z, pitch=0.0, out=0.0, yaw=0.0, toe=0.0):
    """Foot by its ankle: x outward from the midline, y back, z up; pitch (+ toe up), then rolled `out` deg
    about the shank's level line (sole outward), then turned `yaw` deg toe-out; toes bent back `toe` deg."""
    return (x, y, z, pitch, out, yaw, toe)


def foot_matrix(s, v):
    sx = 1 if s == "l" else -1
    F = A.FEET[s]
    x, y, z, pitch, out, yaw, _ = v
    return Matrix.Translation(Vector((sx * x, y, z))) @ rot(Z, sx * yaw) @ rot(Y, -sx * out) @ rot(X, -pitch) @ Matrix.Translation(-F.ankle) @ F.M0


BASE = dict(pelvis=(0.0, 0.0, 0.0, 0.0, 0.0), hinge=0.0, ext=0.0, flex=0.0, twist=0.0, lean=0.0, neck=0.0, neck_y=0.0, neck_z=0.0,
            head_x=0.0, head_y=0.0, head_z=0.0, clav_l=0.0, clav_r=0.0, curl_l=2.2, curl_r=2.6, gnd_l=1.0, gnd_r=1.0,
            phi_l=25.0, phi_r=25.0, kn_l=20.0, kn_r=20.0, kg_l=1.0, kg_r=1.0)


def to_ground(c, ref, out, r, z, phi, w, sink=False):
    """Angle from ref toward out that puts the joint c + r * (ref cos + out sin) at height z, on the outer side
    (the lowest it can reach when that is above z), mixed with phi by w. sink: only when it is below z at phi."""
    p = math.radians(phi)
    if sink and (c + (ref * math.cos(p) + out * math.sin(p)) * r).z >= z:
        return phi
    if w < 1e-3 or r < 1e-3:
        return phi
    A_, B_ = ref.z, out.z
    n = math.hypot(A_, B_)
    w *= max(0.0, min(1.0, (n - 0.25) / 0.35))          # turning it hardly changes the height: leave it
    if w < 1e-3:
        return phi
    k = math.degrees(math.acos(max(-1.0, min(1.0, (z - c.z) / (r * n)))))
    p0 = math.degrees(math.atan2(B_, A_))
    g = min(((p0 + d + 180.0) % 360.0 - 180.0 for d in (k, -k)), key=lambda v: abs(v - 45.0))
    return phi + (g - phi) * w


def joint_circle(root, tip, u, f):
    """Centre and radius of the circle the middle joint moves on, and the root-tip direction."""
    d = min((tip - root).length, (u + f) * 0.998)
    a = (tip - root).normalized()
    along = (u * u - f * f + d * d) / (2 * d)
    return root + a * along, math.sqrt(max(u * u - along * along, 1e-6)), a


def knees(rig, b):
    """Knee poles: along the foot for a standing leg, toward the ground for a leg behind, turned `kn` deg
    outward about the hip-ankle line; kg turns a knee that would sink in outward along the ground."""
    P, B = rig.pose.bones, rig.data.bones
    for s, sx in SIDES:
        Mx = P[f"ctrl_foot_ik_{s}"].matrix
        hip, ank = P[f"thigh_{s}"].head, A.ankle_of(A.FEET[s], Mx)
        c0, r, a = joint_circle(hip, ank, B[f"thigh_{s}"].length, B[f"calf_{s}"].length)
        yaw = math.radians(b[f"foot_{s}"][5]) * max(0.0, 1.0 - max(0.0, a.y) * 2.0)
        c = Vector((sx * math.sin(yaw), -math.cos(yaw), 0)) + Z * a.y * -1.5     # behind: down; ahead: up
        c = (c - a * c.dot(a)).normalized()
        out = -sx * a.cross(c)
        phi = math.radians(to_ground(c0, c, out, r, KNEE_Z, b[f"kn_{s}"], b[f"kg_{s}"], sink=True))
        pm = P[f"ctrl_knee_pole_{s}"].matrix.copy()
        pm.translation = (hip + ank) / 2 + (c * math.cos(phi) + out * math.sin(phi)) * A.POLE_REST[s].length
        P[f"ctrl_knee_pole_{s}"].matrix = pm


def elbow_dir(rig, s, T, b):
    """Direction from the shoulder-wrist line to the elbow. phi: degrees outward from straight down (from
    straight back for an arm that hangs down); gnd: how far it is turned to where the elbow rests on the ground."""
    sx = 1 if s == "l" else -1
    B, P = rig.data.bones, rig.pose.bones
    c, r, a = joint_circle(P[f"upperarm_{s}"].head.copy(), T.translation, B[f"upperarm_{s}"].length, B[f"lowerarm_{s}"].length)
    down = -Z + Y * 1.5 * max(0.0, -a.z) ** 2
    down = (down - a * down.dot(a)).normalized()
    out = sx * a.cross(down)
    if b.get(f"at_{s}") is not None:                            # crawl: the elbow's own place
        e = b[f"at_{s}"] - c
        return c, (e - a * e.dot(a)).normalized(), 0.0
    phi = to_ground(c, down, out, r, ELBOW_Z, b[f"phi_{s}"], b[f"gnd_{s}"])
    if b.get("floor"):                                          # an elbow that would sink in goes out along the ground
        phi = to_ground(c, down, out, r, ELBOW_Z, phi, b["floor"], sink=True)
    return c, down * math.cos(math.radians(phi)) + out * math.sin(math.radians(phi)), phi


def pose(rig, b, W=None, left=None, right=None):
    """Body, then the right hand on the weapon at W (or on `right`) and the left hand on `left` (hand control matrices)."""
    R.reset_pose(rig)
    P = rig.pose.bones
    for s, _ in SIDES:
        P[f"ctrl_foot_ik_{s}"].matrix = foot_matrix(s, b[f"foot_{s}"])
    bpy.context.view_layer.update()
    for s, _ in SIDES:
        if b[f"foot_{s}"][6] > 0.1:
            R.rotate(rig, f"ball_{s}", -X, min(b[f"foot_{s}"][6], 60.0))
    px, py, pz, yaw, roll = b["pelvis"]
    q = Quaternion(Z, math.radians(yaw)) @ Quaternion(X, math.radians(b["hinge"])) @ Quaternion(Z, math.radians(roll))
    R.move_to(rig, "pelvis", pos=Vector((px, py, pz)), rot=q)
    for n, k, e in (("spine_01", 0.3, 0.667), ("spine_02", 0.35, 0.222), ("spine_03", 0.35, 0.111)):
        R.rotate(rig, n, Z, b["twist"] * (0.55 if n == "spine_01" else 0.25 if n == "spine_02" else 0.20))
        R.rotate(rig, n, X, b["flex"] * k + b["ext"] * e)
        R.rotate(rig, n, Y, b["lean"] * (0.55 if n == "spine_01" else 0.25 if n == "spine_02" else 0.20))
        bpy.context.view_layer.update()
    R.rotate(rig, "clavicle_r", Y, b["clav_r"])
    R.rotate(rig, "clavicle_l", -Y, b["clav_l"])
    for n, k in (("neck_01", "neck"), ("head", "head")):
        R.rotate(rig, n, X, b["neck"] if n == "neck_01" else b["head_x"])
        R.rotate(rig, n, Y, b[f"{k}_y"])
        R.rotate(rig, n, Z, b[f"{k}_z"])
        bpy.context.view_layer.update()
    knees(rig, b)
    T = {}
    if W is not None:
        T["r"] = WA.grip_target(rig, W)
    elif right is not None:
        T["r"] = right
    if left is not None:
        T["l"] = left
    for s, Mt in T.items():
        c, d, _ = elbow_dir(rig, s, Mt, b)
        R.move_to(rig, f"ctrl_elbow_pole_{s}", pos=c + d * 0.6)
        rig[f"ik_arm_{s}"] = 1.0
        P[f"ctrl_hand_ik_{s}"].matrix = Mt
    bpy.context.view_layer.update()
    WA.grip_hand(rig, "r", b["curl_r"])
    WA.grip_hand(rig, "l", b["curl_l"])
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ clips
class Key:
    """W: weapon root in the world. left: ("w", hand in weapon space) or ("g", hand in the world)."""

    def __init__(self, t, body, W, left):
        self.t, self.body, self.W, self.left = t, body, W, left


class Clip:
    def __init__(self, name, keys, loop=False, meta=None, markers=(), mag=None, fn=None, N=None, hops=(), join_in=None, join_out=None):
        self.name, self.keys, self.loop, self.fn = name, keys, loop, fn
        self.N = N if N else int(round(keys[-1].t * FPS))
        self.meta = dict(meta or {}, pairedWith="rifle_generic")
        self.markers, self.mag = list(markers), mag
        self.additive, self.fixture = False, None
        self.hops = hops                                        # (side, from, to, height): a foot carried, not dragged
        self.join_in, self.join_out = join_in, join_out        # captured poses the clip starts from / ends in

    def at(self, t):
        if self.fn:
            return self.fn(t)
        ks = self.keys
        ts = [k.t for k in ks]
        t = min(max(t, 0.0), ts[-1])
        i = MC.segment(ts, t)
        b = MC.params(ts, [k.body for k in ks], t, i, loop=self.loop)
        for s, t0, t1, h in self.hops:
            if t0 < t < t1:
                v = list(b[f"foot_{s}"])
                v[2] += h * math.sin(math.pi * (t - t0) / (t1 - t0)) ** 2
                b = dict(b, **{f"foot_{s}": tuple(v)})
        W = MC.frame(ts, [k.W for k in ks], t, i)
        a, c = ks[i].left, ks[min(i + 1, len(ks) - 1)].left
        if a[0] == c[0] == "w":
            L = W @ MC.frame(ts, [k.left[1] if k.left[0] == "w" else None for k in ks], t, i)
        else:
            L = MC.frame(ts, [W @ k.left[1] if k.left[0] == "w" else k.left[1] for k in ks], t, i)
        return b, W, L

    def pose(self, rig, f, lift=0.0):
        t = f / FPS
        if self.loop:
            t = (f % self.N) / FPS
        b, W, L = self.at(t)
        pose(rig, b, W, L)
        return b, W, L


def blend_joins(rig, clip, frames, names, n=8):
    """The first (last) frames take over from (hand over to) the exact pose of the neighbouring clip: the
    difference, joint by joint, fades out over n frames."""
    B = rig.data.bones
    parent = {x: next((p.name for p in B[x].parent_recursive if p.name in names), None) for x in names}
    order = sorted(names, key=lambda x: len(B[x].parent_recursive))
    loc = lambda fr, x: (fr[parent[x]].inverted() if parent[x] else Matrix.Identity(4)) @ fr[x]            # noqa: E731
    for ref, at in ((clip.join_in, 0), (clip.join_out, len(frames) - 1)):
        if ref is None:
            continue
        diff = {}
        for x in names:
            a, b = loc(ref, x), loc(frames[at], x)
            diff[x] = (a.translation - b.translation, a.to_quaternion() @ b.to_quaternion().inverted())
        for i in range(n):
            f = i if at == 0 else at - i
            u = i / n
            w = 1.0 - u * u * (3 - 2 * u)
            old, new = frames[f], {}
            for x in order:
                l_ = loc(old, x)
                dq = Quaternion().slerp(diff[x][1] if diff[x][1].w >= 0 else -diff[x][1], w)
                m = Matrix.Translation(l_.translation + diff[x][0] * w) @ (dq @ l_.to_quaternion()).to_matrix().to_4x4()
                new[x] = (new[parent[x]] @ m) if parent[x] else m
            frames[f] = new


def layered(rig, names, lower, upper):
    """The pose the game shows for a weapon clip over a crouch: root, pelvis and legs of `lower`, everything
    from spine_01 up of `upper`, joint by joint; first frames."""
    B = rig.data.bones
    fr = {}
    for clip in (lower, upper):
        act = bpy.data.actions[clip]
        A.play(rig, act, act.slots[0])
        bpy.context.scene.frame_set(0)
        bpy.context.view_layer.update()
        fr[clip] = A.capture(rig, names)
    A.stop(rig)
    up = {x for x in names if x == "spine_01" or any(p.name == "spine_01" for p in B[x].parent_recursive)}
    out = {}
    for x in sorted(names, key=lambda x: len(B[x].parent_recursive)):
        p = next((q.name for q in B[x].parent_recursive if q.name in names), None)
        src = fr[upper] if x in up else fr[lower]
        out[x] = out[p] @ src[p].inverted() @ src[x] if p else src[x].copy()
    return out


# ------------------------------------------------------------------ solving the aim
HIP_Z = 0.205
LEGS = dict(foot_l=ankle(0.29, 0.885, 0.130, pitch=-126.0, out=74.0, yaw=16.0), foot_r=ankle(0.27, 0.885, 0.130, pitch=-126.0, out=78.0, yaw=16.0),
            kn_l=8.0, kn_r=8.0)


def overshoot(rig, bones):
    e = 0.0
    for n in bones:
        if n in LIMITS:
            for v, (lo, hi) in zip(R.local_angles(rig, n, ORDERS[n], LIMITS[n]), LIMITS[n]):
                e += max(0.0, lo - v, v - hi)
    return e


def aim_frame(body, rifle, k, inb):
    """Weapon frame with the bore level and the butt on the shoulder. Lying down the contact moves from the
    pocket in front (k = 0) over the round of the shoulder to its top (k = 1); inb slides it toward the neck."""
    B = body.rig.data.bones
    a, b = body.pocket, body.shoulder_top
    c = Vector(((a.x + b.x) / 2, B["upperarm_r"].head_local.y, B["upperarm_r"].head_local.z))
    va, vb = a - c, b - c
    va.x = vb.x = 0.0
    p = c + va.normalized().slerp(vb.normalized(), k) * (va.length + (vb.length - va.length) * k) + Vector((inb, 0, 0))
    S = body.follow("clavicle_r", p)
    W = Matrix.Translation(S - rifle.nodes["stock_butt"].translation)
    m = body.eye() - W @ rifle.nodes["sight"].translation
    return W, Vector((m.x, 0.0, m.z))


def legs(yaw):
    """LEGS turned with the body about the origin."""
    out, c, s_ = dict(LEGS), math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for s, sx in SIDES:
        x, y, *r = LEGS[f"foot_{s}"]
        r[3] += sx * yaw
        out[f"foot_{s}"] = (sx * (sx * x * c - y * s_), sx * x * s_ + y * c, *r)
    return out


def support_at(rig, rifle, back):
    """Left hand on the handguard, slid back toward the magazine well."""
    return WA.node_target(rig, "l", Matrix.Identity(4), Matrix.Translation(Vector((0, back, 0))) @ rifle.nodes["support_hand"])


def solve_aim(rig, body, rifle):
    """Body angle, trunk, neck, butt contact and support hand that put the right eye on the sight line with both
    elbows on the ground: coordinate descent from a few starts."""
    rng = {"yaw": (-17, 0), "ext": (-42, -6), "twist": (-10, 16), "lean": (-8, 8), "neck": (-14.5, 5), "neck_y": (-14, 14), "neck_z": (-20, 20),
           "head_x": (-14.5, 5), "head_y": (-14, 14), "head_z": (-20, 20), "clav_r": (-4, 14), "clav_l": (-6, 14),
           "k": (0.0, 1.0), "inb": (-0.02, 0.075), "back": (0.0, 0.07)}
    unit = {"k": 0.02, "inb": 0.003, "back": 0.003}
    mid = dict(yaw=-14.0, ext=-26.0, twist=2.0, lean=0.0, neck=-13.0, neck_y=6.0, neck_z=6.0, head_x=-13.0, head_y=6.0, head_z=6.0, clav_r=2.0, clav_l=2.0,
               k=0.5, inb=0.04, back=0.04)

    def full(v):
        return dict(BASE, **legs(v["yaw"]), pelvis=(0.0, 0.0, HIP_Z, v["yaw"], 0.0), hinge=HINGE, **{k: x for k, x in v.items() if k not in ("yaw", "k", "inb", "back")})

    def cost(v):
        b = full(v)
        pose(rig, b)
        W, miss = aim_frame(body, rifle, v["k"], v["inb"])
        el = {}
        far = 0.0
        for s, T in (("r", WA.grip_target(rig, W)), ("l", W @ support_at(rig, rifle, v["back"]))):
            c, d, _ = elbow_dir(rig, s, T, b)
            S = rig.pose.bones[f"upperarm_{s}"].head
            u = rig.data.bones[f"upperarm_{s}"].length
            el[s] = (c + d * math.sqrt(max(u * u - (c - S).length_squared, 0.0))).z - ELBOW_Z
            far += max(0.0, (T.translation - S).length - 0.96 * (u + rig.data.bones[f"lowerarm_{s}"].length))
        face = max(0.0, WA.head_pitch(rig) - 15.0)
        e = (2.0 * miss.length + abs(el["r"]) + abs(el["l"]) + 3.0 * far + 2.0 * max(0.0, 0.172 - W.translation.z) + 0.0035 * face + 0.0002 * sum(abs(v[k] - mid[k]) for k in rng if k not in unit)
             + 0.004 * overshoot(rig, ("neck_01", "head", "spine_01", "spine_02", "spine_03")))
        return e, miss.length, el, W
    best = None
    for start in (mid, dict(mid, yaw=-17.0, ext=-20.0), dict(mid, ext=-32.0, k=0.7)):
        v, c = dict(start), cost(start)
        for step in (6.0, 3.0, 1.5, 0.7):
            for _ in range(8):
                was = c[0]
                for k, (lo, hi) in rng.items():
                    for d in (-step, step):
                        t = dict(v, **{k: max(lo, min(hi, v[k] + d * unit.get(k, 1.0)))})
                        ct = cost(t)
                        if ct[0] < c[0] - 1e-6:
                            c, v = ct, t
                if was - c[0] < 2e-4:
                    break
        if best is None or c[0] < best[0][0]:
            best = (c, v)
    (_, miss, el, W), v = best
    pose(rig, full(v))
    out = {"eye_off_sight_line_mm": round(miss * 1000, 1), "head_pitch_deg": round(WA.head_pitch(rig), 1),
           "elbow_above_rest_mm": {s: round(x * 1000) for s, x in el.items()}, "values": {k: round(x, 3) for k, x in v.items()}}
    C.log("prone aim", json.dumps(out), "eye", [round(x, 3) for x in body.eye()])
    return full(v), W, support_at(rig, rifle, v["back"]), out


def moved(W, dx=0.0, dy=0.0, dz=0.0, pitch=0.0, cant=0.0, yaw=0.0):
    """Weapon frame moved in the world, then turned about its grip: pitch + = muzzle down, cant + = its top to
    the right, yaw + = muzzle to the left."""
    p = W.translation + Vector((dx, dy, dz))
    f = (W.to_3x3() @ Vector((0, -1, 0))).normalized()
    return Matrix.Translation(p) @ rot(Z, yaw) @ rot(X, pitch) @ rot(f, cant) @ W.to_3x3().to_4x4()


def gun(x, y, z, yaw=0.0, pitch=0.0, cant=0.0):
    """Weapon root at (x, forward y, z), muzzle straight ahead before the turns."""
    return moved(Matrix.Translation(Vector((x, -y, z))), 0, 0, 0, pitch, cant, yaw)


def palm(rig, x, y, z=0.045, yaw=0.0, tip=0.0):
    """Left hand flat on the ground: wrist at (x, forward y, z), fingers turned yaw deg to its left."""
    a, t = math.radians(yaw), math.radians(tip)
    return ("g", M.flat_hand(rig, "l", Vector((x, -y, z)), Vector((math.sin(a) * math.cos(t), -math.cos(a) * math.cos(t), -math.sin(t)))))


def rest_elbows(rig, b, hands, elbows):
    """b with each elbow kept as near to its resting place as the hand allows: moving between lying clips must
    not slide an elbow that carries weight."""
    pose(rig, b)
    out = dict(b)
    for s, T in hands.items():
        sx = 1 if s == "l" else -1
        P, B = rig.pose.bones, rig.data.bones
        c, _, a = joint_circle(P[f"upperarm_{s}"].head.copy(), T.translation, B[f"upperarm_{s}"].length, B[f"lowerarm_{s}"].length)
        down = -Z + Y * 1.5 * max(0.0, -a.z) ** 2
        down = (down - a * down.dot(a)).normalized()
        e = elbows[s] - c
        out[f"phi_{s}"], out[f"gnd_{s}"] = math.degrees(math.atan2(e.dot(sx * a.cross(down)), e.dot(down))), 0.0
    return out


def define(rig, body, rifle, names, crouch_pz):
    report = {}
    aim, W_aim, sup, report["aim"] = solve_aim(rig, body, rifle)
    W_aim = moved(W_aim, dy=-0.017)                     # along the bore: keeps the sight clear of the helmet's mount
    I = Matrix.Identity(4)
    sup = ("w", sup)
    mag_at = lambda off: ("w", WA.node_target(rig, "l", I, rifle.nodes["magazine"] @ off))        # noqa: E731
    tw = 2 * math.pi

    def aim_fn(t):
        w = tw * t / 3.0
        br = math.sin(w)
        b = dict(aim, ext=aim["ext"] - 0.5 * br, neck=aim["neck"] + 0.25 * br, head_x=aim["head_x"] + 0.25 * br)
        W = moved(W_aim, 0.0006 * math.sin(2 * w), 0.0, 0.0022 * br, pitch=-0.25 * br)
        return b, W, W @ sup[1]

    # the head comes up off the stock and a little back, the butt drops out of the shoulder and the muzzle dips
    ready = dict(aim, twist=aim["twist"] - 3.0, ext=aim["ext"] - 5.0, lean=aim["lean"] - 6.0, neck=-14.5, head_x=-14.5, neck_y=-0.3 * aim["neck_y"], head_y=-0.3 * aim["head_y"],
                 neck_z=8.0, head_z=8.0, clav_r=2.0)
    W_ready = moved(W_aim, -0.004, 0.077, -0.027, pitch=1.5, cant=16.0)
    pose(rig, aim, W_aim, W_aim @ sup[1])
    elbows = {s: rig.pose.bones[f"lowerarm_{s}"].head.copy() for s, _ in SIDES}
    ready = rest_elbows(rig, ready, {"r": WA.grip_target(rig, W_ready), "l": W_ready @ sup[1]}, elbows)

    def idle_fn(t):
        w = tw * t / 4.0
        br = math.sin(w)
        look = math.tanh(2.2 * math.sin(w)) / math.tanh(2.2)
        b = dict(ready, ext=ready["ext"] - 1.0 * br, neck_z=ready["neck_z"] + 6.0 * look, head_z=ready["head_z"] + 9.0 * look,
                 twist=ready["twist"] + 0.8 * look)
        W = moved(W_ready, 0.0, 0.0, 0.003 * br, yaw=0.8 * look)
        return b, W, W @ sup[1]
    b0, W0, _ = idle_fn(0.0)
    clips = [Clip("prone_idle", None, loop=True, N=120, fn=idle_fn, meta={"note": "on both elbows, carbine ready, head up"}),
             Clip("aim_prone_medium", None, loop=True, N=90, fn=aim_fn, meta={"note": "on both elbows, eye behind the sight"})]
    clips.append(crawl(rig, aim))
    crouch = layered(rig, names, "crouch_idle", "ready_medium")
    clips += moves(rig, crouch, crouch_pz, b0, W0, sup)
    clips.append(reload_clip(rig, body, b0, W0, sup, mag_at, elbows))
    return clips, report


# ------------------------------------------------------------------ crawl
# roll: hips toward the drawn-up leg (more turns the other thigh out past its limit); foot_up: its foot rides higher
CRAWL = dict(roll=3.0, foot_up=0.16, foot_x=0.22, kn=15.0, frames=30, v=0.50, stance=0.60, elbow_y=0.49, elbow_x=0.31, foot_y=0.765)


def crawl(rig, aim, hold=(8.0, -4.0, -68.0), name="prone_crawl"):
    """hold: yaw, pitch and cant of the weapon in the right hand."""
    g = CRAWL
    T = g["frames"] / FPS
    travel = g["v"] * g["stance"] * T                   # how far a planted hand or foot goes back
    tw = 2 * math.pi
    low = dict(BASE, pelvis=(0.0, 0.0, HIP_Z, 0.0, 0.0), hinge=95.0, ext=-32.0, neck=-14.0, head_x=-14.0, clav_l=4.0, clav_r=4.0, curl_l=0.35)

    def limb(ph):
        """(way back from the front contact -0.5..0.5, height 0..1, planted) at phase ph."""
        ph %= 1.0
        if ph < g["stance"]:
            return ph / g["stance"] - 0.5, 0.0, True
        u = (ph - g["stance"]) / (1.0 - g["stance"])
        k = travel / (g["stance"] * travel)              # leaves and lands at the ground's speed
        m = -(1.0 - g["stance"]) * k                     # slope at both ends in swing time (going back = +)
        u2, u3 = u * u, u * u * u
        back = (2 * u3 - 3 * u2 + 1) * 0.5 + (u3 - 2 * u2 + u) * -m + (3 * u2 - 2 * u3) * -0.5 + (u3 - u2) * -m
        return back, math.sin(math.pi * u) ** 2, False

    def fn(t):
        ph = t / T
        r, hr, _ = limb(ph)                              # right hand and left foot
        l_, hl, _ = limb(ph + 0.5)
        c = math.cos(tw * (ph - 0.02))                    # + = right hand forward
        bob = math.cos(2 * tw * (ph - 0.30))
        b = dict(low, pelvis=(0.014 * math.sin(tw * (ph - 0.30)), 0.020 * math.sin(2 * tw * (ph - 0.10)), HIP_Z + 0.022 + 0.008 * bob, -6.0 * c, g["roll"] * math.cos(tw * (ph - 0.04))),
                 twist=15.0 * c, lean=-3.0 * c, ext=low["ext"] - 2.5 * bob, neck_z=-4.0 * c, head_z=-5.0 * c, head_y=1.5 * c)
        for s, back, h in (("l", r, hr), ("r", l_, hl)):
            y = g["foot_y"] + travel * back
            bend = max(0.0, 0.88 - y) / 0.30              # leg drawn up: the knee goes out to the side along the ground
            b[f"foot_{s}"] = ankle(g["foot_x"] + 0.05 * bend, y, 0.158 + 0.025 * h + g["foot_up"] * bend, pitch=-118.0, out=38.0 + 14.0 * bend, yaw=10.0 + 12.0 * bend)
            b[f"kn_{s}"] = g["kn"] + 30.0 * bend
        # The trunk is carried over the elbow on the ground: chest lift and side lean are solved so the upper
        # arm just reaches it; the forearm lies ahead of the elbow and brings the hand.
        want = {s: Vector((sx * g["elbow_x"], -(g["elbow_y"] - travel * k), ELBOW_Z + 0.055 * h)) for s, sx, k, h in (("l", 1, l_, hl), ("r", -1, r, hr))}
        load = {s: 1.0 - 0.97 * A.smoothstep(0.0, 0.62, h) for s, h in (("l", hl), ("r", hr))}
        B, P = rig.data.bones, rig.pose.bones
        e0, n0 = b["ext"], b["lean"]

        def errors(e, n):
            pose(rig, dict(b, ext=e, lean=n))
            return [math.sqrt(load[s]) * ((P[f"upperarm_{s}"].head - want[s]).length - B[f"upperarm_{s}"].length) for s in "lr"] + [0.0008 * (e - e0), 0.0007 * (n - n0)]
        e, n = e0, n0
        for _ in range(8):
            f0, fe, fn_ = errors(e, n), errors(e + 0.5, n), errors(e, n + 0.5)
            Je, Jn = [(x - y) / 0.5 for x, y in zip(fe, f0)], [(x - y) / 0.5 for x, y in zip(fn_, f0)]
            a, c_, d = sum(x * x for x in Je), sum(x * y for x, y in zip(Je, Jn)), sum(x * x for x in Jn)
            ge, gn = sum(x * y for x, y in zip(Je, f0)), sum(x * y for x, y in zip(Jn, f0))
            det = a * d - c_ * c_
            de, dn = (d * ge - c_ * gn) / det, (a * gn - c_ * ge) / det
            k = min(1.0, 3.0 / max(abs(de), abs(dn), 1e-6))             # steps of at most 3 degrees
            e, n = e - k * de, n - k * dn
        b.update(ext=e, lean=n)
        pose(rig, b)
        at, wrist = {}, {}
        for s, sx, h, up, inw in (("l", 1, hl, 0.004, 0.22), ("r", -1, hr, 0.050, 0.30)):
            Sh = P[f"upperarm_{s}"].head
            at[s] = Sh + (want[s] - Sh).normalized() * B[f"upperarm_{s}"].length
            wrist[s] = at[s] + Vector((-sx * inw, -1.0, (up + 0.03 * h) / 0.27)).normalized() * B[f"lowerarm_{s}"].length * 0.999
        b.update(at_l=at["l"], at_r=at["r"])
        W = gun(0.0, 0.0, 0.0, yaw=hold[0], pitch=hold[1] - 3.0 * hr, cant=hold[2])
        W.translation = wrist["r"] - WA.grip_target(rig, W).translation
        L = palm(rig, 0.0, 0.0, 0.0, yaw=-8.0, tip=-8.0 * hl)[1]
        L.translation = wrist["l"]
        return b, W, L
    n = g["frames"]
    land = lambda ph: round((ph % 1.0) * T, 4)           # noqa: E731
    return Clip(name, None, loop=True, N=n, fn=fn,
                markers=[("elbow_r_down", 0.0), ("elbow_l_down", land(0.5))],
                meta={"referenceSpeed": g["v"], "note": "high crawl in place, carbine in the right hand; may be played backwards to crawl back"})


# ------------------------------------------------------------------ down and up
def moves(rig, crouch, pz, idle, W0, sup, way=None, tail=""):
    """crouch_to_prone and prone_to_crouch. way: where the weapon passes, three frames down and three up; tail: added to the names."""
    P0 = rig.data.bones["pelvis"].head_local
    cb = D.crouch_body(pz)
    B = rig.data.bones
    Wc = crouch["hand_r"] @ B["hand_r"].matrix_local.inverted() @ B["socket_hand_r"].matrix_local @ WA.ATTACH
    D.pose08d(rig, cb, D.CROUCH_FEET)
    feet = {}
    for s, sx in SIDES:
        Mx = rig.pose.bones[f"ctrl_foot_ik_{s}"].matrix.copy()
        p, pitch = A.ankle_of(A.FEET[s], Mx), A.foot_pitch(A.FEET[s], Mx)
        feet[f"foot_{s}"] = ankle(sx * p.x, p.y, p.z, pitch, 0.0, D.CROUCH_FEET[s][1][2], max(0.0, -pitch))
    px, py, pz_, yaw, roll = cb["pelvis"]
    c0 = dict(BASE, **feet, pelvis=(P0.x + px, P0.y + py, P0.z + pz_, yaw, 0.0), hinge=cb["hinge"], flex=12.0, neck=-6.0, head_x=-8.0,
              gnd_l=0.0, gnd_r=0.0, phi_l=20.0, phi_r=30.0, kn_l=0.0, kn_r=0.0, kg_l=0.0, kg_r=0.0)
    support = ("w", Wc.inverted() @ crouch["hand_l"])
    toes = dict(pitch=-72.0, toe=55.0)
    # down: the trunk folds, the left hand reaches for the ground, the right knee and then the left come down,
    # the legs go back one at a time, and the body is let down on the left arm
    reach = dict(c0, pelvis=(0.0, 0.05, 0.56, 2.0, 0.0), hinge=43.0, flex=14.0, neck=-10.0, head_x=-12.0, curl_l=0.4,
                 foot_r=ankle(0.20, 0.31, 0.21, **toes), foot_l=dict(feet)["foot_l"], kg_r=1.0, phi_l=10.0, phi_r=30.0)
    fours = dict(reach, pelvis=(0.02, -0.01, 0.53, 0.0, 0.0), hinge=82.0, flex=6.0, ext=-6.0, neck=-14.0, head_x=-13.0,
                 foot_r=ankle(0.21, 0.60, 0.21, **toes), foot_l=ankle(0.22, 0.38, 0.215, **toes), kg_l=1.0, phi_l=15.0, phi_r=30.0)
    lower = dict(fours, pelvis=(0.02, -0.01, 0.30, 0.0, 0.0), hinge=80.0, flex=0.0, ext=-18.0,
                 foot_r=ankle(0.24, 0.86, 0.20, pitch=-100.0, out=15.0, yaw=8.0, toe=20.0), foot_l=ankle(0.25, 0.80, 0.20, pitch=-90.0, toe=35.0),
                 kn_l=12.0, kn_r=12.0, gnd_r=0.7, gnd_l=0.0, phi_l=40.0)
    down = dict(idle, pelvis=(0.0, 0.0, HIP_Z - 0.004, 0.6 * idle["pelvis"][3], 0.0), ext=idle["ext"] + 10.0, neck=-9.0, head_x=-5.0, curl_l=0.6, gnd_l=0.6, phi_l=35.0)
    settle = dict(idle, ext=idle["ext"] - 2.5, neck=-14.5, head_x=-13.0)      # the chest gives, comes back up and comes to rest
    plant = palm(rig, 0.30, 0.59, 0.066, yaw=4.0, tip=-24.0)
    g1, g2, g3, u1, u2, u3 = way or (gun(-0.20, 0.34, 0.50, yaw=8.0, pitch=8.0, cant=-10.0), gun(-0.22, 0.46, 0.30, yaw=8.0, pitch=-4.0, cant=-22.0), gun(-0.19, 0.58, 0.215, yaw=4.0, pitch=-3.0, cant=-12.0),
                                gun(-0.20, 0.42, 0.33, yaw=6.0, pitch=-4.0, cant=-18.0), gun(-0.20, 0.38, 0.47, yaw=8.0, pitch=2.0, cant=-14.0), moved(Wc, 0.0, -0.03, -0.06, pitch=6.0))
    to = Clip("crouch_to_prone" + tail, [
        Key(0.00, c0, Wc, support), Key(0.30, reach, g1, palm(rig, 0.27, 0.56, 0.20, yaw=-10.0, tip=25.0)), Key(0.52, fours, g2, plant),
        Key(0.84, lower, g3, plant), Key(1.06, down, moved(W0, -0.038, -0.018, 0.0, pitch=-1.5), plant), Key(1.24, settle, moved(W0, 0.0, 0.0, 0.008, pitch=-1.0), sup), Key(1.40, idle, W0, sup)],
        join_in=crouch, hops=[("r", 0.03, 0.30, 0.05), ("l", 0.28, 0.54, 0.05), ("r", 0.52, 0.72, 0.05), ("l", 0.64, 0.86, 0.05)], markers=[("hand_l_down", 0.40), ("prone_down", 1.06)],
        meta={"note": "from the crouch with the carbine at low ready (crouch_idle's legs, ready_medium's upper body) to prone_idle"})
    # up: the left hand comes in under the shoulder and presses, the hips go up and back, the right knee is
    # drawn in, the left foot steps through and the trunk comes up last
    press = dict(idle, ext=idle["ext"] - 2.0, neck=-13.0, head_x=-12.0, curl_l=0.4, gnd_l=0.0, phi_l=45.0)
    push = dict(lower, pelvis=(0.02, 0.02, 0.38, 0.0, 0.0), hinge=80.0, ext=-20.0, foot_r=ankle(0.22, 0.80, 0.21, **toes), foot_l=ankle(0.24, 0.84, 0.20, pitch=-88.0, toe=35.0),
                gnd_r=0.0, phi_r=30.0)
    knee = dict(fours, pelvis=(-0.01, 0.06, 0.55, 0.0, 0.0), hinge=60.0, flex=8.0, ext=-4.0, foot_r=ankle(0.20, 0.52, 0.21, **toes), foot_l=ankle(0.28, 0.16, 0.24, pitch=-48.0, yaw=16.0, toe=20.0), kg_l=0.0)
    step = dict(c0, pelvis=(0.0, 0.08, P0.z + pz_ - 0.015, 4.0, 0.0), hinge=36.0, flex=14.0, neck=-10.0, head_x=-12.0,
                foot_r=ankle(0.22, 0.25, 0.245, pitch=-62.0, yaw=10.0, toe=50.0), kg_r=1.0)
    press_at = palm(rig, 0.30, 0.57, 0.076, yaw=4.0, tip=-32.0)
    up = Clip("prone_to_crouch" + tail, [
        Key(0.00, idle, W0, sup), Key(0.24, press, moved(W0, -0.015, 0.0, 0.0, pitch=-2.0), press_at),
        Key(0.52, push, u1, press_at),
        Key(0.80, knee, u2, palm(rig, 0.25, 0.48, 0.26, yaw=-8.0, tip=35.0)),
        Key(1.05, step, u3, support), Key(1.35, c0, Wc, support)],
        join_out=crouch, hops=[("l", 0.50, 0.80, 0.07), ("r", 0.55, 0.80, 0.03), ("l", 0.80, 1.05, 0.03), ("r", 0.82, 1.05, 0.05), ("r", 1.08, 1.30, 0.03)], markers=[("hand_l_down", 0.24), ("foot_l_down", 1.05)],
        meta={"note": "from prone_idle to the crouch with the carbine at low ready"})
    return [to, up]


# ------------------------------------------------------------------ reload
def reload_clip(rig, body, idle, W0, sup, mag_at, elbows):
    """reload_medium's times. The weapon is canted so the magazine points to the left hand; the trunk rolls a
    little onto the right elbow while the left hand takes the new magazine from the left pouch on the chest."""
    off = lambda x, y, z: Matrix.Translation(Vector((x, y, z)))                 # noqa: E731
    W_in, W_tug = moved(W0, 0.01, 0.02, 0.045, pitch=-8.0, cant=48.0), moved(W0, 0.012, 0.02, 0.030, pitch=-3.0, cant=54.0)
    W_wait, W_seat = moved(W0, 0.0, 0.02, 0.035, pitch=-10.0, cant=42.0), moved(W0, 0.004, 0.02, 0.060, pitch=-12.0, cant=40.0)
    work = dict(idle, lean=idle["lean"] - 3.0, head_x=idle["head_x"] + 9.0, neck=idle["neck"] + 6.0, neck_z=6.0, head_z=6.0, gnd_l=0.0, phi_l=55.0, curl_l=1.8)
    side = dict(work, ext=idle["ext"] - 5.0, lean=idle["lean"] - 10.0, twist=idle["twist"] + 12.0, pelvis=(0.0, 0.0, HIP_Z + 0.014, idle["pelvis"][3], 12.0), neck_z=10.0, head_z=10.0, phi_l=80.0)
    work = rest_elbows(rig, work, {"r": WA.grip_target(rig, W_in)}, elbows)
    side = rest_elbows(rig, side, {"r": WA.grip_target(rig, W_wait)}, elbows)
    pose(rig, side)
    pouch = max((WA.Body.top_of(o.name) for o in bpy.data.objects if o.name.startswith("mag_pouch_") and o.name.endswith("_low")), key=lambda v: v.x)
    pouch = body.follow("spine_03", pouch)
    a = Vector((-0.92, -0.15, -0.18)).normalized()
    belt, tug = (("g", M.flat_hand(rig, "l", pouch - a * d + Z * up, a)) for d, up in ((0.150, 0.0), (0.29, 0.05)))
    keys = [Key(0.00, idle, W0, sup), Key(0.35, work, W_in, mag_at(off(0, 0, 0))), Key(0.50, work, W_in, mag_at(off(0, 0, 0))),
            Key(0.60, dict(work, lean=work["lean"] + 1.5), W_tug, mag_at(off(0.0, 0.004, -0.055))), Key(0.80, work, W_in, mag_at(off(0.02, 0.02, -0.17))),
            Key(1.10, side, W_wait, belt), Key(1.22, dict(side, twist=side["twist"] + 2.0), W_wait, belt),
            Key(1.38, dict(side, lean=side["lean"] + 5.0, twist=side["twist"] - 4.0, ext=side["ext"] - 2.0), W_wait, tug), Key(1.85, work, W_in, mag_at(off(0.02, 0.02, -0.17))),
            Key(2.05, work, W_in, mag_at(off(0, 0, 0))), Key(2.13, dict(work, lean=work["lean"] + 2.0), W_seat, mag_at(off(0, 0, 0))),
            Key(2.22, work, W_in, mag_at(off(0, 0, 0))), Key(2.55, idle, W0, sup), Key(2.70, idle, W0, sup)]
    return Clip("reload_prone_medium", keys, markers=[("mag_out", 0.50), ("mag_in", 2.05)], mag=(0.50, 2.05),
                meta={"note": "from and to prone_idle; same times as reload_medium"})


# ------------------------------------------------------------------ props and checks
class Props(D.Props):
    """The stowed loadout with the carbine in the right hand, its magazine in the left while it is out."""

    def __init__(self, rig, rifle):
        super().__init__(rig)
        self.rifle, self.offset = rifle, {}

    def place_08d(self, clip, f):
        super().place_08d(clip, f)
        if clip is None:
            return
        root = self.hand["medium"]
        mag = next(o for o in WA.tree_of(root) if o.name.endswith(":magazine"))
        mag.matrix_parent_inverse = Matrix.Identity(4)
        t = f / FPS
        if clip.mag and clip.mag[0] - 1e-6 <= t < clip.mag[1] - 1e-6 and clip.name in self.offset:
            mag.matrix_world = WA.socket_world(self.rig, "socket_hand_l") @ self.offset[clip.name]
        else:
            mag.matrix_world = root.matrix_world @ self.rifle.nodes["magazine"]
        bpy.context.view_layer.update()

    def grab(self, clip):
        """The magazine's place in the left hand at mag_out (what the game keeps)."""
        root = WA.socket_world(self.rig, "socket_hand_r") @ WA.ATTACH
        self.offset[clip.name] = WA.socket_world(self.rig, "socket_hand_l").inverted() @ root @ self.rifle.nodes["magazine"]


GROUPS = {"belly": ("belt", "pouch", "trouser", "pant", "plate", "carrier", "mag_pouch", "body_game"), "arms": ("shirt", "sleeve", "cuff", "glove"),
          "legs": ("knee", "boot")}


def contact(objs):
    """Lowest point of each part of the body, mm."""
    out = {}
    for o in objs:
        z = round(M.lowest_z([o], 3) * 1000)
        out[o.name] = z
    return dict(sorted(out.items(), key=lambda kv: kv[1])[:6])


def gun_low(props):
    return round(M.lowest_z([o for o in WA.tree_of(props.hand["medium"]) if o.type == "MESH" and not o.hide_render]) * 1000)


def slide(rig, clip, act, slot):
    """prone_crawl: how far a planted hand or foot moves over the ground per frame at the reference speed."""
    A.play(rig, act, slot)
    P, v, T = rig.pose.bones, clip.meta["referenceSpeed"], clip.N / FPS
    prev, worst = {}, {}
    for f in range(clip.N + 1):
        bpy.context.scene.frame_set(f)
        for n, ph0 in (("hand_r", 0.0), ("foot_l", 0.0), ("hand_l", 0.5), ("foot_r", 0.5), ("lowerarm_r", 0.0), ("lowerarm_l", 0.5)):
            ph = (f / clip.N + ph0) % 1.0
            p = P[n].head.copy()
            p.y -= v * f / FPS
            if ph <= CRAWL["stance"] + 1e-6 and n in prev and prev[n][0] == f - 1:
                worst[n] = max(worst.get(n, 0.0), round((p - prev[n][1]).xy.length * 1000, 1))
            if ph <= CRAWL["stance"] + 1e-6:
                prev[n] = (f, p)
    A.stop(rig)
    return worst


def main():
    C.load_stage("08g_revive")
    rig = bpy.data.objects["rig"]
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    LIMITS.update(rr["limits_local_xyz_deg"])
    ORDERS.update(rr["limit_euler_order"])
    names = A.deform_names(rig)
    objs = M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    for o in [o for o in bpy.data.objects if ":" in o.name]:      # prop copies saved with earlier stages
        bpy.data.objects.remove(o)
    A.place_poles(rig, A.FEET)                                      # fills the rest pole distances
    body, rifle = WA.Body(rig), WA.Weapon(WA.LOADOUT["medium"])
    crouch_pz = json.loads((C.RENDERS / "08d_motion_report.json").read_text())["solve"]["crouch_pelvis_drop_m"]
    with C.rig_only():
        clips, solved = define(rig, body, rifle, names, crouch_pz)
    props = Props(rig, rifle)
    props.place(None, 0)
    clips = [c for c in clips if not only or c.name in only]
    if os.environ.get("PROBE"):
        M.floor_plane()
        for clip in clips:
            fr = [int(round(k.t * FPS)) for k in clip.keys] if clip.keys else [int(round(i * clip.N / 6)) for i in range(6 if clip.name == "prone_crawl" else 1)]
            paths = []
            for f in fr:
                b, W, L = clip.pose(rig, f)
                P = rig.pose.bones
                over = {n: (round(e, 1), [round(v) for v in R.local_angles(rig, n, ORDERS[n], LIMITS[n])], LIMITS[n]) for n in LIMITS for e in [max(max(lo - v, v - hi) for v, (lo, hi) in zip(R.local_angles(rig, n, ORDERS[n], LIMITS[n]), LIMITS[n]))] if e > 1.5}
                if clip.mag and f == int(round(clip.mag[0] * FPS)):
                    props.grab(clip)
                props.place_08d(clip, f)
                miss = {s: round((P[f"hand_{s}"].matrix.translation - T.translation).length * 1000) for s, T in (("r", WA.grip_target(rig, W)), ("l", L))}
                C.log("KEY", clip.name, f, "over", over, "low", dict(list(contact(objs).items())[:3]), "gun", gun_low(props), "miss", miss,
                      {n: tuple(round(c, 2) for c in P[n].head) for n in ("pelvis", "upperarm_r", "lowerarm_r", "lowerarm_l", "calf_l", "calf_r", "head")})
                for v in os.environ.get("VIEWS", "left,right,three_quarter_high").split(","):
                    paths += C.render_views(f"probe_{clip.name}_{f:03d}_{v}", views=(v,), res=(900, 420), frame=(-0.12, 1.05), target_y=-0.12)
            C.contact_sheet(paths, f"probe_{clip.name}")
            for q in paths:
                q.unlink()
        return
    report = {"stage": "08h_prone", "pass": PASS, "fps": FPS, "clips": {}, "solve": solved}
    acts = {}
    for clip in clips:
        frames, miss = [], {"l": 0.0, "r": 0.0}
        with C.rig_only():
            for f in range(clip.N + 1):
                _, W, L = clip.pose(rig, f)
                for s, T in (("r", WA.grip_target(rig, W)), ("l", L)):
                    miss[s] = max(miss[s], round((rig.pose.bones[f"hand_{s}"].matrix.translation - T.translation).length * 1000, 1))
                frames.append(A.capture(rig, names))
        blend_joins(rig, clip, frames, names)
        act, slot = A.bake(rig, clip.name, frames, names)
        for n, t in clip.markers:
            act.pose_markers.new(n).frame = int(round(t * FPS))
        acts[clip.name] = (clip, act, slot)
        R.reset_pose(rig)
        out = M.check(rig, clip, act, slot, objs, LIMITS, ORDERS)
        A.play(rig, act, slot)
        if clip.mag:
            bpy.context.scene.frame_set(int(round(clip.mag[0] * FPS)))
            props.grab(clip)
        low, stow = [], []
        for f in range(0, clip.N + 1, 3):
            bpy.context.scene.frame_set(f)
            props.place_08d(clip, f)
            low.append(gun_low(props))
            stow.append(round(M.lowest_z([o for r in [q for sl, cs in props.stow.items() if sl != "medium" for _, q in cs] for o in WA.tree_of(r) if o.type == "MESH"], 2) * 1000))
        A.stop(rig)
        out.update(carbine_lowest_mm=min(low), stowed_lowest_mm=min(stow), hand_target_miss_mm=miss, markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=dict(clip.meta, pairedWith="weapon.rifle_generic"))
        if clip.name == "prone_crawl":
            out["planted_slide_mm_per_frame"] = slide(rig, clip, act, slot)
        report["clips"][clip.name] = out
        C.log(clip.name, json.dumps(out))
    props.place(None, 0)
    path = C.RENDERS / "08h_prone_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08h_prone_report", report)
    if not only:
        C.save_stage("08h_prone")
    if os.environ.get("NO_RENDER"):
        return
    M.floor_plane()
    D.PASS = PASS
    for name, (clip, act, slot) in acts.items():
        n = clip.N
        shots = [0, n // 2] if name in ("prone_idle", "aim_prone_medium") else sorted({int(round(i * n / 7)) for i in range(8)})
        for view in ("left", "right", "three_quarter_high"):
            D.strip08d(rig, act, slot, props, clip, shots, view, res=(1000, 560), frame=(-0.30, 1.45) if view[0] == "t" else (-0.10, 1.25), target_y=-0.1)
        if name in ("prone_idle", "aim_prone_medium"):
            D.strip08d(rig, act, slot, props, clip, [0], "front", res=(1000, 800), frame=(-0.05, 0.75))


if __name__ == "__main__":
    main()
