"""Stage 08x: the rest of what he does lying on the front (asset contract section 6, "Prone").

    npm run char -- <character> --stage 08x
    NO_RENDER=1 ...   skip the review renders;  ONLY=look_prone_binoculars ...   build only these (does not save)
    FAST=1 ...        reuse the last solved poses (renders/08x_solved.json);  LOOK=right,...   the views

Everything starts from and ends in one pose: `prone_idle_light`'s first one with empty hands (the hub).

- stow_prone_medium, draw_prone_medium: the long gun onto the back and from it; from and to `prone_idle`.
- draw_prone_<item>, stow_prone_<item> (breach, bomb, repair): from and to the left thigh, as 08u does it standing.
- ready_prone_charge, stick_prone_charge_wall, stick_prone_charge_ground; ready_prone_repair, aim_prone_repair,
  use_prone_repair; ready_prone_detonator, press_prone_detonator: 08l's tools lying down.
- raise_prone_binoculars, look_prone_binoculars, lower_prone_binoculars. There is no model yet: GLASS holds its size.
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
K = importlib.import_module("08k_pistol_prone")
L8 = importlib.import_module("08l_tools")
T8 = importlib.import_module("08m_prone_throw")
U = importlib.import_module("08u_leg_take")

PASS = "08x-1"
FROM = "08v_window_vault"
FPS, SIDES = M.FPS, M.SIDES
V, T3 = Vector, Matrix.Translation
BODY = T8.BODY
MID = -0.27                                 # he lies a little turned: his chest and head are this far to his right of the origin

# what the search may turn, and how far a step of one goes
LIM = {"roll": (-34, 34), "twist": (-22, 22), "lean": (-14, 14), "ext": (-46, -8), "neck": (-14.5, 10), "head_x": (-14.5, 14), "neck_z": (-7, 7), "head_z": (-10, 10),
       "clav_l": (-8, 14), "clav_r": (-8, 14), "phi_l": (-20, 160), "phi_r": (-20, 230)}
UNIT = {"phi_l": 3.0, "phi_r": 3.0}


def stored(name, fn):
    """fn's answer, kept in renders/08x_solved.json; FAST=1 takes it from there."""
    path = C.RENDERS / "08x_solved.json"
    db = json.loads(path.read_text()) if path.exists() else {}
    if not (os.environ.get("FAST") and name in db):
        got = fn()
        db = json.loads(path.read_text()) if path.exists() else {}
        db[name] = got
        path.write_text(json.dumps(db, indent=1))
    return db[name]


def rolled(b):
    """The lower leg of the side he rolls onto goes with the hips; mirrored from 08m."""
    r = b["pelvis"][4]
    if r <= 0:
        return T8.rolled_legs(b)
    k = min(1.0, r / 18.0)
    x, y, z, *rest = b["foot_r"]
    lx, ly, lz, *q = b["foot_l"]
    return dict(b, kn_r=b["kn_r"] - 0.7 * r, kg_r=1.0 - k, foot_r=(x, y + 0.02 * k, z + 0.034 * k, *rest), foot_l=(lx, ly, lz + 0.02 * k, *q))


class Lying:
    """The hub and the search for other poses from it."""

    def __init__(self, rig, body, idle, W0, L0):
        self.rig, self.body, self.idle, self.W0, self.L0 = rig, body, dict(idle, floor=1.0), W0, L0
        H.pose(rig, self.idle, W0, L0)
        P = rig.pose.bones
        self.elbow = {s: P[f"lowerarm_{s}"].head.copy() for s, _ in SIDES}
        self.R0 = WA.grip_target(rig, W0)
        self.head0 = rig.data.bones["head"].matrix_local.to_3x3().inverted() @ V((0.0, -1.0, 0.0))

    def eyes(self):
        """The middle between the eyes."""
        h = self.rig.pose.bones["head"]
        e = h.matrix.inverted() @ self.body.eye()
        m = self.rig.data.bones["head"].matrix_local
        r = m @ e
        return h.matrix @ m.inverted() @ V((0.0, r.y, r.z))

    def full(self, v, rest):
        px, py, pz, yaw, _ = self.idle["pelvis"]
        b = dict(self.idle, pelvis=(px, py, pz + 0.001 * abs(v["roll"]), yaw, v["roll"]), gnd_l=0.0, gnd_r=0.0, **{k: v[k] for k in LIM if k != "roll"})
        for s in rest:
            if s in "lr":
                b[f"at_{s}"] = self.elbow[s]
            else:
                b[f"gnd_{s.lower()}"] = 1.0
        return rolled(b)

    def solve(self, name, right, left, look=None, rest="lr", mid=None, extra=None, wrist=0.6, extra_cost=None, eyes=0.12, starts=(), slack=0.0):
        """Trunk, shoulders, arms and head that bring the hands to right(v) and left(v) (hand control matrices) and look at the point
        look(v). rest: the elbows that stay where the hub has them (a capital: somewhere on the ground, or up to slack mm over it). extra: {name: (low, high, start, step)} more to search in v."""
        rig, P = self.rig, self.rig.pose.bones
        lim = dict(LIM, **{k: x[:2] for k, x in (extra or {}).items()})
        unit = dict(UNIT, **{k: x[3] for k, x in (extra or {}).items()})
        start = {k: self.idle.get(k, 40.0) for k in LIM if k != "roll"}
        start.update({"roll": 0.0}, **{k: x[2] for k, x in (extra or {}).items()})
        start.update(mid or {})

        def put(v):
            b = self.full(v, rest)
            H.pose(rig, b)
            r, l_ = right(v), left(v)
            H.pose(rig, b, None, l_, r)
            return b, r, l_

        def parts(v):
            _, r, l_ = put(v)
            o = {}
            for s, T in (("r", r), ("l", l_)):
                h = P[f"hand_{s}"].matrix
                o[f"{s}_mm"], o[f"{s}_deg"] = (h.translation - T.translation).length * 1000, WA.qangle(h, T)
                e = P[f"lowerarm_{s}"].head
                o[f"el_{s}"] = (e - self.elbow[s]).length * 1000 if s in rest else max(0.0, 1000 * abs(H.ELBOW_Z - e.z) - slack) if s.upper() in rest else 1000 * max(0.0, H.ELBOW_Z - e.z)
            o["limits"] = H.overshoot(rig, BODY)
            if look:
                o["look"] = math.degrees((P["head"].matrix.to_3x3() @ self.head0).angle(look(v) - self.eyes()))
            return o

        def cost(v):
            p = parts(v)
            c = sum(0.4 * p[f"{s}_mm"] + wrist * p[f"{s}_deg"] + 0.25 * p[f"el_{s}"] for s in "lr") + 1.5 * p["limits"] + eyes * p.get("look", 0.0)
            c += 0.05 * sum(abs(v[k] - start[k]) for k in LIM if k[:3] != "phi") + sum(0.05 * abs(v[k] - x[2]) / x[3] for k, x in (extra or {}).items())
            return c + (extra_cost(v) if extra_cost else 0.0)
        v = stored(name, lambda: min((K.descend(cost, dict(start, **s), lim, unit, rounds=6) for s in (starts or ({},))), key=lambda x: x[0])[1])
        v = dict(start, **v)
        c = cost(v)
        o = parts(v)
        C.log("pose", name, round(c, 1), json.dumps({k: round(x) for k, x in o.items()}), json.dumps({k: round(x, 3 if k in (extra or {}) else 1) for k, x in v.items()}))
        b, r, l_ = put(v)
        return Pose(b, r.copy(), l_.copy(), v, dict(o, cost=c))


class Pose:
    def __init__(self, b, r, l_, v, o):
        self.b, self.r, self.l, self.v, self.o = b, r, l_, v, o


def sock(rig, s, m):
    return WA.hand_from_socket(rig, s, m)


def flat_left(rig, lie, yaw=-38.0):
    """The free left forearm on the ground in front of him."""
    at = lie.L0.translation
    return H.palm(rig, at.x + 0.13, -at.y - 0.15, 0.050, yaw=yaw, tip=0.0)[1]


# ------------------------------------------------------------------ the poses
def repair_poses(lie, tool):
    rig = lie.rig
    up = L8.fr((MID - 0.045, -0.855, 0.200), (0.10, -1.0, -0.12), (0.05, 0, 1))
    low = L8.fr((MID - 0.060, -0.815, 0.175), (0.30, -1.0, -0.30), (0.10, 0, 1))
    grab = lambda v: L8.under_tube(0.026, 0.100, v["a"], v["b"])              # noqa: E731
    ex = {"a": (60, 280, 180, 6.0), "b": (-45, 45, 0, 3.0)}
    aim = lie.solve("repair aim", lambda v: WA.grip_target(rig, up), lambda v: sock(rig, "l", up @ grab(v)), look=lambda v: V((MID, -1.13, 0.15)), extra=ex, starts=({}, {"a": 120.0}, {"a": 240.0}))
    hold = grab(aim.v)
    ready = lie.solve("repair ready", lambda v: WA.grip_target(rig, low), lambda v: sock(rig, "l", low @ hold), look=lambda v: V((MID, -3.0, 0.4)), eyes=0.5)
    return {"aim_repair": (aim, tool, up, hold), "ready_repair": (ready, tool, low, hold)}


def charge_poses(lie, pack, bomb):
    rig = lie.rig
    edge = lambda v: L8.turned(pack.palm(v["f"], 40, 115, (0, 0, 1), (-1, 0, 0)), v["tip"], v["spin"])       # noqa: E731  over the upper edge
    belly_ = lambda v: L8.across((MID - 0.150, -v["d"], v["h"]), (1.0, -0.05, 0.0), (0, v["t"], 1))       # noqa: E731
    ex = {"f": (-40, 90, 40, 4.0), "tip": (-40, 40, 0, 3.0), "spin": (-60, 60, 0, 4.0)}
    ready = lie.solve("charge ready", lambda v: WA.grip_target(rig, belly_(v)), lambda v: sock(rig, "l", belly_(v) @ edge(v)), look=lambda v: V((MID, -3.0, 0.4)), extra=dict(ex, d=(0.80, 0.96, 0.88, 0.008), h=(0.125, 0.18, 0.14, 0.006), t=(-0.3, 0.8, 0.3, 0.05)), starts=({"tip": 30.0, "spin": 50.0},), eyes=1.0, rest="LR", mid={"ext": -24.0})
    hold, belly = edge(ready.v), belly_(ready.v)
    def wall_(v):
        """Flat against the wall, turned in its plane as his wrist likes it."""
        c, s_ = math.cos(math.radians(v["turn"])), math.sin(math.radians(v["turn"]))
        return L8.across((v["wx"], -(v["wall"] - 0.019), v["z"]), (c, 0.0, -s_), (s_, 0, c))
    wall = lie.solve("charge wall", lambda v: WA.grip_target(rig, wall_(v)), lambda v: sock(rig, "l", wall_(v) @ edge(v)), look=lambda v: V((MID, -v["wall"], v["z"])), rest="L", eyes=0.4, wrist=1.5, mid={"ext": -26.0, "z": 0.27}, starts=({"twist": -6.0, "lean": 0.5, "ext": -22.5, "clav_l": 8.5, "clav_r": 11.0, "phi_l": 9.0, "phi_r": 95.0, "roll": -32.5, "f": 90.0, "tip": -30.0, "spin": 36.0, "z": 0.235, "wx": -0.285, "turn": 60.0},),
                     extra_cost=lambda v: 1.5 * max(0.0, v["ext"] + 20.0) + 0.5 * abs(v["neck_z"]) + 0.5 * abs(v["head_z"]),
                     extra=dict(ex, tip=(-75, 75, 0, 5.0), spin=(-115, 115, 0, 6.0), wall=(1.06, 1.20, 1.06, 0.01), z=(0.17, 0.42, 0.24, 0.01), wx=(MID - 0.25, MID + 0.10, MID - 0.12, 0.01), turn=(-180, 180, 0, 6.0)))
    flat = flat_left(rig, lie)

    def lying(v):
        d = V((math.sin(math.radians(v["yaw"])), -math.cos(math.radians(v["yaw"])), 0.0))
        c, s_ = math.cos(math.radians(v["tilt"])), math.sin(math.radians(v["tilt"]))
        e = V((v["x"], -v["y"], 0.0)) + d * 0.105
        return L8.across(e - (d * c - V((0, 0, s_))) * 0.232 + (V((0, 0, c)) + d * s_) * 0.028, d * c - V((0, 0, s_)), V((-d.y, d.x, 0.0)))
    ground = lie.solve("charge ground", lambda v: WA.grip_target(rig, lying(v)), lambda v: flat, look=lambda v: V((v["x"], -v["y"], 0.03)), rest="rL",
                       extra={"x": (-0.50, -0.15, MID - 0.06, 0.008), "y": (0.95, 1.30, 1.15, 0.008), "yaw": (-30, 40, 5, 3.0), "tilt": (4, 32, 12, 2.0)})
    return {"ready_charge": (ready, pack, belly, hold), "wall": (wall, pack, wall_(wall.v), edge(wall.v)), "ground": (ground, bomb, lying(ground.v), None)}


def det_poses(lie, tool):
    rig, flat = lie.rig, flat_left(lie.rig, lie)
    low = L8.fr((MID - 0.080, -0.850, 0.165), (0.25, -1.0, 0.05), (0.10, 0.10, 1))
    up = L8.fr((MID - 0.070, -0.850, 0.205), (0.25, -1.0, 0.15), (0.12, 0.20, 1))
    ready = lie.solve("det ready", lambda v: WA.grip_target(rig, low), lambda v: flat, look=lambda v: V((MID, -3.0, 0.4)), eyes=0.5, rest="rL")
    press = lie.solve("det press", lambda v: WA.grip_target(rig, up), lambda v: flat, look=lambda v: V((MID, -3.0, 0.45)), eyes=0.5, rest="rL")
    return {"ready_det": (ready, tool, low, None), "press_det": (press, tool, up, None)}


GLASS = dict(back=0.022, half=0.060, side=0.036)       # binoculars: eyepiece to the eyes, half their length, a barrel's axis from the middle


def glass_poses(lie):
    rig, g = lie.rig, GLASS

    def at(v):
        e = lie.eyes()
        f = V((0.0, -1.0, v["p"])).normalized()
        return WA.frame(e + f * (g["back"] + g["half"]), f, V((0, 0, 1)))

    def hand(s, v):
        sx = 1 if s == "l" else -1
        m = WA.tube_hold(s, 0.0, v["al"], sx * -v["ro"], -1, sx * v["sk"])          # the thumbs towards the face
        m.translation += V((sx * g["side"], 0.0, 0.0))
        return sock(rig, s, at(v) @ m)
    look = lie.solve("glass", lambda v: hand("r", v), lambda v: hand("l", v), look=lambda v: lie.eyes() + V((0.0, -3.0, 3.0 * v["p"])),
                     rest="LR", eyes=1.2, slack=22.0, extra={"p": (-0.12, 0.10, -0.03, 0.01), "al": (0.014, 0.036, 0.020, 0.004), "ro": (95, 160, 115, 5.0), "sk": (-60, 60, 0, 6.0)}, extra_cost=lambda v: 0.5 * (abs(v["neck_z"]) + abs(v["head_z"]) + abs(v["lean"])), starts=({"ext": -24.0, "lean": 0.0}, {"ext": -34.0, "ro": 140.0, "lean": 0.0, "roll": 0.0, "clav_l": -6.0, "clav_r": -6.0}))
    H.pose(rig, look.b)
    return {"glass": (look, None, at(look.v), None)}


def side_palm(rig, lie):
    """The free right forearm on the ground in front of him."""
    at = lie.R0.translation
    return M.flat_hand(rig, "r", V((at.x - 0.02, at.y + 0.02, 0.050)), V((0.35, -0.94, 0.0)))


def gun_poses(lie, slot):
    """The long gun at its place on the back, the right hand on its grip; and the way there, out to his right and up."""
    rig, flat = lie.rig, flat_left(lie.rig, lie)
    back = lie.solve("back " + slot, lambda v: WA.grip_target(rig, WA.stowed(rig, slot)), lambda v: flat, rest="L", wrist=0.5, mid={"roll": -16.0, "ext": -18.0}, starts=({"phi_r": 60.0}, {"phi_r": 130.0}))
    H.pose(rig, back.b)
    Wb = WA.stowed(rig, slot)

    def at(v):
        return H.gun(v["x"], v["y"], v["z"], yaw=v["yaw"], pitch=v["pitch"], cant=v["cant"])
    side = lie.solve("side " + slot, lambda v: WA.grip_target(rig, at(v)), lambda v: flat, rest="L", wrist=0.5, mid={"roll": -12.0, "ext": -18.0, "phi_r": 60.0},
                     extra={"x": (-0.80, -0.45, -0.60, 0.008), "y": (0.10, 0.75, 0.45, 0.008), "z": (0.20, 0.55, 0.36, 0.008), "yaw": (-60, 90, 20, 4.0), "pitch": (-70, 40, -10, 4.0), "cant": (-90, 90, 0, 4.0)},
                     extra_cost=lambda v: 0.05 * WA.qangle(at(v), Wb) + 0.03 * WA.qangle(at(v), lie.W0))
    return {"side_" + slot: (side, slot, at(side.v), None), "back_" + slot: (back, slot, Wb, None)}


def leg_poses(lie, item, ready):
    """The left hand on the item on the thigh, and the item in front of him where the right hand takes it. ready: (pose, tool, frame, left hold)."""
    rig, palm, tool = lie.rig, side_palm(lie.rig, lie), item.tool
    guess = lie.full(dict({k: lie.idle.get(k, 40.0) for k in LIM if k != "roll"}, roll=18.0, clav_l=0.0, phi_l=60.0, twist=8.0), "r")
    W1, P = ready[2], rig.pose.bones
    leg = lambda S: item.middle(rig) @ item.small(S)              # noqa: E731

    def meet(v):
        m = W1 @ Matrix.Rotation(math.radians(v["ro"]), 4, "Y")
        q = Matrix.Rotation(math.radians(v["yw"]), 4, "Z") @ Matrix.Rotation(math.radians(v["pt"]), 4, "X") @ m.to_3x3().to_4x4()
        q.translation = m.translation + V((v["dx"], v["dy"], v["dz"]))
        return q

    def miss(b, T, s="l"):
        best = 1e9
        for p in (0.0, 40.0, 80.0, 120.0):
            H.pose(rig, dict(b, **{f"phi_{s}": p, f"at_{s}": None}), None, T if s == "l" else None, T if s == "r" else None)
            h = P[f"hand_{s}"].matrix
            best = min(best, (h.translation - T.translation).length * 1000 + 0.6 * WA.qangle(h, T) + 2.0 * H.overshoot(rig, (f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}")))
        return best

    def choose():
        cands, out = U.holds(item), []
        for i, (_, S) in enumerate(cands):
            H.pose(rig, guess)
            out.append((miss(guess, sock(rig, "l", leg(S))), i))
        out = sorted(out)[:12]
        both = []
        for e, i in out:
            S = tool.hold.inverted() @ cands[i][1]
            for ro in (-90, -45, 0, 45, 90):
                for yw in (-30, 0, 40):
                    m = meet(dict(ro=ro, yw=yw, pt=0, dx=0, dy=0.05, dz=0.03))
                    both.append((e + miss(ready[0].b, sock(rig, "l", m @ S)) + 0.5 * miss(ready[0].b, WA.grip_target(rig, m), "r") + 0.05 * abs(ro), i, ro, yw))
        C.log("leg holds", item.word, [round(x) for x, _ in out[:4]], [round(x[0]) for x in sorted(both)[:4]])
        return min(both)
    _, i, ro, yw = stored("hold " + item.word, choose)
    item.S = U.holds(item)[i][1]
    S = tool.hold.inverted() @ item.S
    grab = lie.solve("leg " + item.word, lambda v: palm, lambda v: sock(rig, "l", leg(item.S)), rest="R", wrist=0.5, mid={"roll": 18.0, "twist": 6.0}, starts=({"phi_l": 40.0}, {"phi_l": 110.0}))
    H.pose(rig, grab.b)
    W_leg = item.middle(rig) @ item.small(item.S) @ S.inverted()
    swap = lie.solve("meet " + item.word, lambda v: WA.grip_target(rig, meet(v)), lambda v: sock(rig, "l", meet(v) @ S), rest="LR", wrist=0.5, mid={k: ready[0].b[k] for k in ("ext", "twist", "lean")},
                     extra={"ro": (ro - 40, ro + 40, ro, 4.0), "yw": (yw - 40, yw + 40, yw, 4.0), "pt": (-40, 40, 0, 4.0), "dx": (-0.10, 0.10, 0.0, 0.006), "dy": (-0.05, 0.12, 0.04, 0.006), "dz": (-0.02, 0.14, 0.03, 0.006)})
    return {"leg_" + item.word: (grab, tool, W_leg, S), "meet_" + item.word: (swap, tool, meet(swap.v), S)}


def start(rig):
    """The rig ready for lying clips; the hub."""
    R.reset_pose(rig)
    WA.setup(rig)
    rr = json.loads((C.RENDERS / "06_rig_report.json").read_text())
    for lim in (H.LIMITS, WA.LIMITS):
        lim.update(rr["limits_local_xyz_deg"])
    H.ORDERS.update(rr["limit_euler_order"])
    WA.LIMITS["_orders"] = rr["limit_euler_order"]
    A.place_poles(rig, A.FEET)
    body = WA.Body(rig)
    return body


# ------------------------------------------------------------------ clips
def via(lie, name, b, s, T, other):
    """A place the free hand passes on its way, with the body as in b: the hand comes near T and turns as the arm likes, inside
    the joints' limits and above the ground. Gives the body with its shoulder and elbow, and the hand. other: the other hand."""
    rig, P, T = lie.rig, lie.rig.pose.bones, T[1]
    arm = (f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}")
    b = {k: v for k, v in b.items() if k != f"at_{s}"}
    phi, cl = f"phi_{s}", f"clav_{s}"
    p0 = b.get(phi, 40.0)

    def put(v):
        m = T.to_3x3() @ Matrix.Rotation(math.radians(v["rx"]), 3, "X") @ Matrix.Rotation(math.radians(v["ry"]), 3, "Y") @ Matrix.Rotation(math.radians(v["rz"]), 3, "Z")
        m = m.to_4x4()
        m.translation = T.translation + V((v["x"], v["y"], v["z"]))
        q = dict(b, **{phi: v[phi], cl: v[cl], f"gnd_{s}": 0.0})
        H.pose(rig, q, None, *((m, other[1]) if s == "l" else (other[1], m)))
        return q, m

    def cost(v):
        _, m = put(v)
        h = P[f"hand_{s}"].matrix
        low = max(0.0, H.ELBOW_Z - P[f"lowerarm_{s}"].head.z) + max(0.0, 0.05 - h.translation.z)
        return (0.8 * (h.translation - m.translation).length * 1000 + 0.6 * WA.qangle(h, m) + 2.0 * H.overshoot(rig, arm) + 400.0 * low + 0.05 * (abs(v["rx"]) + abs(v["ry"]) + abs(v["rz"]))
                + 0.12 * 1000 * V((v["x"], v["y"], v["z"])).length + 0.03 * abs(v[phi] - p0) + 0.1 * abs(v[cl] - b[cl]))
    zero = dict(rx=0.0, ry=0.0, rz=0.0, x=0.0, y=0.0, z=0.0)
    lim = dict(rx=(-120, 120), ry=(-120, 120), rz=(-120, 120), x=(-0.15, 0.15), y=(-0.15, 0.15), z=(-0.05, 0.15), **{phi: (-60, 230), cl: LIM[cl]})
    unit = dict(rx=5.0, ry=5.0, rz=5.0, x=0.01, y=0.01, z=0.01, **{phi: 5.0, cl: 1.0})
    v = stored("via " + name, lambda: min((K.descend(cost, dict(zero, **{phi: p, cl: b[cl]}), lim, unit, rounds=5) for p in (p0, 30.0, 90.0)), key=lambda x: x[0])[1])
    C.log("via", name, round(cost(v), 1), json.dumps({k: round(x, 2) for k, x in v.items()}))
    q, m = put(v)
    return q, ("g", P[f"hand_{s}"].matrix.copy())


def bodies_of(lie, p):
    """A solved pose's parameters with both elbows as angles, so that keys of different poses mix."""
    rig, P = lie.rig, lie.rig.pose.bones
    H.pose(rig, p.b, None, p.l, p.r)
    at = {s: P[f"lowerarm_{s}"].head.copy() for s, _ in SIDES}
    b = {k: v for k, v in p.b.items() if k not in ("at_l", "at_r")}
    b = H.rest_elbows(rig, b, {s: T for s, T in (("r", p.r), ("l", p.l)) if p.b.get(f"at_{s}") is not None}, at)      # the other arm has its angle already
    for k in ("phi_l", "phi_r"):
        if b[k] < -90.0:
            b[k] += 360.0
    return dict(b, floor=1.0)


class Bag:
    """The solved poses as clip material: b body, W frame of what the right hand holds, r and l the hands in the world."""

    def __init__(self, lie, poses):
        self.p = {}
        for n, (p, tool, W, hold) in poses.items():
            self.p[n] = dict(b=bodies_of(lie, p), W=W, r=("g", p.r), l=("g", p.l), lw=("w", W.inverted() @ p.l), tool=tool, hold=hold, pose=p)

    def __getitem__(self, n):
        return self.p[n]


def shift(m, x=0.0, y=0.0, z=0.0):
    return ("g", T3(V((x, y, z))) @ m[1])


def between(a, b, e, x=0.0, y=0.0, z=0.0):
    return ("g", T3(V((x, y, z))) @ WA.lerp_m(a[1], b[1], e))


def turn_back(keys, T):
    return [J.key(round(T - k.t, 4), k.body, k.W, k.left, k.right) for k in reversed(keys)]


def first_frame(rig, name):
    act = bpy.data.actions[name]
    A.play(rig, act, act.slots[0])
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    fr = A.capture(rig, A.deform_names(rig))
    A.stop(rig)
    return fr


def gun_clips(lie, bag, slot, idle, W0, sup):
    """Onto the back: the left forearm goes down across the chest and carries him, he rolls onto it and swings the gun out to
    his right, up and over; the hand comes back the same way, empty."""
    side, back, k = bag["side_" + slot], bag["back_" + slot], J.key
    base, hub = dict(idle, floor=1.0), dict(lie.idle)
    flat, R0, L0 = side["l"], ("g", lie.R0), ("g", lie.L0)
    over = WA.lerp_m(side["W"], back["W"], 0.5)
    over.translation += V((-0.12, 0.0, 0.06))
    hub_ = dict(hub, curl_r=1.4, curl_l=1.4)
    grip = back["W"].inverted() @ back["r"][1]
    near_b, near_ = via(lie, "gun near " + slot, WA.mix(side["b"], back["b"], 0.85), "r", shift(back["r"], -0.17, 0.0, 0.11), flat)      # beside him, turned as it will lie: it slides in under the launcher
    near = near_[1] @ grip.inverted()
    free, off_ = via(lie, "gun off " + slot, back["b"], "r", shift(back["r"], -0.05, 0.0, 0.06), flat)
    home, on_ = via(lie, "gun home " + slot, WA.mix(back["b"], hub, 0.55), "r", between(back["r"], R0, 0.55, -0.20, 0.0, 0.08), flat)
    keys = [k(0.0, base, W0, ("w", sup)), k(0.30, dict(WA.mix(base, side["b"], 0.45), curl_l=0.9), WA.lerp_m(W0, side["W"], 0.35), flat), k(0.62, dict(side["b"], curl_l=0.8, curl_r=2.7), side["W"], flat),
            k(0.84, dict(WA.mix(side["b"], back["b"], 0.5), curl_l=0.8, curl_r=2.7), over, flat), k(1.00, dict(near_b, curl_l=0.8, curl_r=2.7), near, flat), k(1.16, dict(back["b"], curl_l=0.8, curl_r=2.7), back["W"], flat),
            k(1.24, dict(back["b"], curl_l=0.8, curl_r=2.5), back["W"], flat), k(1.38, dict(free, curl_l=0.8, curl_r=0.7), back["W"], flat, off_),
            k(1.68, dict(home, curl_l=0.8, curl_r=1.0), back["W"], flat, on_), k(1.98, hub_, back["W"], L0, R0), k(2.10, hub, back["W"], L0, R0)]
    T = keys[-1].t
    to = J.Lie(f"stow_prone_{slot}", keys, markers=[("attach_stow", 1.2333)], meta={"note": "from prone_idle to prone_idle_light's first pose with empty hands"})
    fro = J.Lie(f"draw_prone_{slot}", turn_back(keys, T), markers=[("attach_hand", round(T - 1.2333, 4))], meta={"note": "from prone_idle_light's first pose with empty hands to prone_idle"})
    to.join_in = fro.join_out = first_frame(lie.rig, "prone_idle")
    to.join_out = fro.join_in = lie.first
    return [to, fro]


def leg_clips(lie, bag, item, ready):
    """The left hand takes the item from the thigh and brings it round the outside in front of him; the right hand takes it over."""
    k, w, tool = J.key, item.word, item.tool
    leg, meet, end = bag["leg_" + w], bag["meet_" + w], bag[ready]
    hub, R0, L0, palm = dict(lie.idle), ("g", lie.R0), ("g", lie.L0), leg["r"]
    S = ("w", meet["W"].inverted() @ meet["l"][1])
    reach = dict(leg["b"], curl_l=0.6, curl_r=1.0)
    grab = dict(reach, curl_l=1.9)
    way = dict(WA.mix(leg["b"], meet["b"], 0.5), curl_l=1.9, curl_r=1.0)
    b0, l0 = via(lie, "leg start " + w, WA.mix(hub, leg["b"], 0.2), "l", between(L0, leg["l"], 0.18, 0.21, -0.03, 0.03), between(R0, palm, 0.5))
    b1, l1 = via(lie, "leg out " + w, WA.mix(hub, leg["b"], 0.45), "l", between(L0, leg["l"], 0.42, 0.33, 0.0, 0.05), palm)
    b1b, l1b = via(lie, "leg near " + w, WA.mix(hub, leg["b"], 0.75), "l", between(L0, leg["l"], 0.76, 0.22, 0.0, 0.05), palm)
    b1c, l1c = via(lie, "leg over " + w, reach, "l", shift(leg["l"], 0.03, 0.0, 0.025), palm)
    b2, l2 = via(lie, "leg off " + w, grab, "l", shift(leg["l"], 0.08, -0.03, 0.04), palm)
    r3 = between(palm, meet["r"], 0.5, -0.05, 0.02, 0.0)
    b3, l3 = via(lie, "leg round " + w, way, "l", between(leg["l"], meet["l"], 0.5, 0.32, 0.0, 0.05), r3)
    r3b = between(palm, meet["r"], 0.8, -0.03, 0.01, 0.0)
    b3b, l3b = via(lie, "leg front " + w, dict(WA.mix(leg["b"], meet["b"], 0.78), curl_l=1.9, curl_r=1.3), "l", between(leg["l"], meet["l"], 0.78, 0.31, -0.04, 0.05), r3b)
    W4 = WA.lerp_m(meet["W"], end["W"], 0.5)
    if w == "breach":
        W4.translation += V((0.0, -0.05, -0.02))      # clear of his face
    b4, l4 = via(lie, "leg clear " + w, WA.mix(meet["b"], end["b"], 0.5), "l", between(meet["l"], end["l"], 0.5, 0.17, -0.03, -0.02), ("g", WA.grip_target(lie.rig, W4)))
    keys = [k(0.0, hub, leg["W"], L0, R0), k(0.13, dict(b0, curl_l=1.0, curl_r=1.2), leg["W"], l0, between(R0, palm, 0.5)), k(0.24, dict(b1, curl_l=0.7, curl_r=1.0), leg["W"], l1, palm), k(0.34, dict(b1b, curl_l=0.6, curl_r=1.0), leg["W"], l1b, palm),
            k(0.44, dict(b1c, curl_l=0.6, curl_r=1.0), leg["W"], l1c, palm), k(0.52, grab, leg["W"], leg["l"], palm), k(0.68, b2, leg["W"], l2, palm),
            k(0.90, b3, leg["W"], l3, r3), k(1.05, b3b, leg["W"], l3b, r3b), k(1.19, dict(meet["b"], curl_l=1.9, curl_r=1.6), meet["W"], ("g", meet["l"][1]), meet["r"]),
            k(1.28, dict(meet["b"], curl_l=1.7, curl_r=2.6), meet["W"], S), k(1.50, dict(b4, curl_l=0.6, curl_r=2.6), W4, l4),
            k(1.72, dict(end["b"], curl_r=2.6, curl_l=1.0), end["W"], end["lw"]), k(1.84, end["base"], end["W"], end["lw"])]
    # first his weight goes over to the right arm, the left one barely moves: without it the elbow jumps off the ground
    late, slow = 1.0 / 6.0, 2.0 / 15.0             # and the reach back takes this much longer, the way to the front 0.2 s
    when = lambda t: late + t + slow * min(1.0, t / 0.44) + 0.2 * min(1.0, max(0.0, (t - 0.68) / 0.51))            # noqa: E731
    keys = [keys[0], k(0.13, dict(WA.mix(hub, b0, 0.12), curl_l=1.9, curl_r=1.5), leg["W"], between(L0, l0, 0.05), between(R0, palm, 0.04))] + [J.key(round(when(q.t), 4), q.body, q.W, q.left, q.right) for q in keys[1:]]
    T = keys[-1].t
    grab_at, over_at = when(0.5), when(1.2333)
    up = J.Lie(f"draw_prone_{w}", keys, markers=[("attach_hand_l", round(grab_at, 4)), ("attach_hand", round(over_at, 4))], meta={"note": f"from prone_idle_light's first pose with empty hands to {end['clip']}"})
    down = J.Lie(f"stow_prone_{w}", turn_back(keys, T), markers=[("attach_hand_l", round(T - over_at, 4)), ("attach_stow", round(T - grab_at, 4))], meta={"note": f"from {end['clip']} to prone_idle_light's first pose with empty hands"})
    for c in (up, down):
        c.item8, c.up, c.wpn = item, c is up, tool
    up.join_in = down.join_out = lie.first
    return [up, down]


def still(lie, name, end, tool, T=4.0, sway=0.0025, look=0.0):
    """A hold with his breathing: the chest rises on the elbows and the hands give a little."""
    def fn(t):
        w = 2 * math.pi * t / T
        br = math.sin(w)
        b = dict(end["base"], ext=end["base"]["ext"] - 0.7 * br, neck_z=end["base"]["neck_z"] + 0.6 * look * br, head_z=end["base"]["head_z"] + look * br)
        W = H.moved(end["W"], 0.0, 0.0, sway * br, pitch=-0.4 * br, yaw=0.5 * look * br)
        return b, W, (W @ end["lw"][1] if end["both"] else end["l"][1])
    c = J.Lie(name, None, loop=True, N=int(T * FPS), fn=fn)
    c.wpn, c.keys = tool, []
    return c


def use_repair(lie, end, tool):
    """Two runs along the seam and back, the tool lifted off between them (08l's, made smaller)."""
    run = [(0.0, 0.0, 0.0), (0.18, 0.010, 0.003), (0.42, 0.024, -0.003), (0.66, 0.040, 0.003), (0.90, 0.052, -0.002), (1.08, 0.046, 0.024), (1.34, 0.003, 0.026), (1.56, -0.030, 0.003),
           (1.80, -0.022, -0.004), (2.04, -0.012, 0.003), (2.28, -0.003, -0.003), (2.50, 0.007, 0.002), (2.72, 0.007, 0.016), (3.0, 0.0, 0.0)]
    keys = []
    for t, x, z in run:
        x, z = 1.5 * x, 1.5 * z
        off = max(0.0, z - 0.008)
        b = dict(end["base"], twist=end["base"]["twist"] + 75.0 * x, lean=end["base"]["lean"] + 35.0 * x, head_z=end["base"]["head_z"] + 110.0 * x, neck_z=end["base"]["neck_z"] + 50.0 * x, ext=end["base"]["ext"] - 90.0 * off,
                 head_x=end["base"]["head_x"] + 130.0 * off, clav_r=end["base"]["clav_r"] + 60.0 * off)
        keys.append(J.key(t, b if 0 < t < 3 else end["base"], H.moved(end["W"], x, 0.9 * off, z, pitch=-150.0 * off, yaw=110.0 * x), end["lw"]))
    c = J.Lie("use_prone_repair", keys, loop=True)
    c.wpn = tool
    return c


def press_clip(lie, bag, tool):
    k, a, b_ = J.key, bag["ready_det"], bag["press_det"]
    away = b_["base"]
    look = dict(away, head_x=away["head_x"] + 9.0, neck=away["neck"] + 4.0)
    duck = dict(away, ext=away["ext"] + 13.0, head_x=away["head_x"] + 22.0, neck=away["neck"] + 18.0, neck_z=away["neck_z"] + 7.0, head_z=away["head_z"] + 9.0, twist=away["twist"] + 4.0,
                clav_r=min(16.0, away["clav_r"] + 6.0), clav_l=away["clav_l"] + 8.0, curl_r=2.95, curl_l=1.6)
    dip = H.moved(b_["W"], 0.02, 0.045, -0.055, pitch=14.0)
    flat = a["l"]
    c = J.Lie("press_prone_detonator", [k(0.0, a["base"], a["W"], flat), k(0.34, look, b_["W"], flat), k(0.64, away, b_["W"], flat), k(0.73, WA.mix(away, duck, 0.15), H.moved(b_["W"], 0.0, 0.004, -0.004), flat), k(0.86, duck, dip, flat), k(1.10, duck, dip, flat), k(1.42, WA.mix(look, duck, 0.15), b_["W"], flat), k(1.80, a["base"], a["W"], flat)],
              markers=[("detonate", 0.7333)])
    c.wpn, c.thumb = tool, [[0.10, 0.0], [0.34, -34.0], [0.64, -34.0], [0.73, 14.0], [0.98, 14.0], [1.30, 0.0]]
    return c


def stick_clips(lie, bag, pack, bomb):
    k, a, w, g = J.key, bag["ready_charge"], bag["wall"], bag["ground"]
    hub, R0, L0 = dict(lie.idle), ("g", lie.R0), ("g", lie.L0)
    W, Wn = w["W"], H.moved(w["W"], 0.0, 0.014, 0.0)
    b = w["base"]
    push = dict(b, clav_r=b["clav_r"] - 5.0, clav_l=b["clav_l"] - 5.0, twist=b["twist"] + 2.0, ext=b["ext"] + 1.5, neck=b["neck"] + 3.0)
    mid = WA.mix(b, push, 0.4)
    loose = lambda e: dict(WA.mix(b, hub, e), curl_r=1.0, curl_l=1.0)            # noqa: E731
    wall = J.Lie("stick_prone_charge_wall", [k(0.0, a["base"], a["W"], a["lw"]), k(0.34, dict(WA.mix(a["base"], b, 0.5)), H.moved(WA.lerp_m(a["W"], W, 0.45), 0.0, 0.0, 0.045), a["lw"]), k(0.62, b, Wn, w["lw"]), k(0.72, b, W, w["lw"]),
                                             k(0.90, push, W, w["lw"]), k(1.04, mid, W, w["lw"]), k(1.18, push, W, w["lw"]), k(1.30, mid, W, w["lw"]), k(1.60, loose(0.35), W, between(w["l"], L0, 0.35, 0.02, 0.07, 0.01), between(w["r"], R0, 0.35, -0.06, 0.07, 0.0)),
                                             k(2.05, dict(hub, curl_r=1.6, curl_l=1.6), W, L0, R0), k(2.20, hub, W, L0, R0)], markers=[("charge_stick", 0.7333)], meta={"note": "from ready_prone_charge to prone_idle_light's first pose with empty hands"})
    wall.wpn, wall.flat = pack, None
    G, gb = g["W"], g["base"]
    v = g["pose"].v
    up = lambda z, y=0.0: H.moved(G, 0.0, y, z, pitch=-10.0 * z / 0.1)            # noqa: E731
    ground = J.Lie("stick_prone_charge_ground", [k(0.0, a["base"], a["W"], a["lw"]), k(0.22, dict(WA.mix(a["base"], gb, 0.25), curl_l=0.8), H.moved(WA.lerp_m(a["W"], up(0.10, 0.10), 0.25), 0.0, 0.0, 0.03), between(a["l"], g["l"], 0.35, 0.05, 0.02, 0.02)),
                                                 k(0.50, WA.mix(a["base"], gb, 0.7), up(0.10, 0.10), g["l"]), k(0.80, gb, up(0.016), g["l"]), k(0.92, gb, G, g["l"]), k(1.04, gb, G, g["l"]),
                                                 k(1.30, dict(WA.mix(gb, hub, 0.2), curl_r=1.0), G, g["l"], shift(g["r"], -0.01, 0.07, 0.05)), k(1.80, dict(hub, curl_r=1.6, curl_l=1.6), G, L0, R0), k(1.95, hub, G, L0, R0)],
                   markers=[("charge_stick", 0.9333)], meta={"note": "from ready_prone_charge to prone_idle_light's first pose with empty hands"})
    ground.wpn, ground.flat = bomb, T3(V((v["x"], -v["y"], 0.0))) @ Matrix.Rotation(math.radians(v["yaw"]), 4, "Z")
    for c in (wall, ground):
        c.join_out = lie.first
    return [wall, ground]


def glass_clips(lie, bag):
    k, g, rig = J.key, bag["glass"], lie.rig
    hub, R0, L0 = dict(lie.idle), ("g", lie.R0), ("g", lie.L0)
    H.pose(rig, hub, None, lie.L0, lie.R0)
    chest = rig.pose.bones["spine_03"].matrix.translation
    low = dict(hub, curl_r=1.6, curl_l=1.6, roll8=0.0)
    low.pop("roll8")
    at = V((MID - 0.05, chest.y - 0.31, 0.12))                                  # under the chin, where they hang when he lies down
    H.pose(rig, low, None, lie.L0, lie.R0)
    low, r_low = via(lie, "glass low", low, "r", ("g", T8.neutral(rig, low, lie.L0, at)), L0)
    grip = dict(g["b"], curl_r=1.8, curl_l=1.8)
    g["base"] = grip
    half = dict(WA.mix(low, grip, 0.6), curl_l=1.5, curl_r=1.8)
    l5 = between(L0, g["l"], 0.5, 0.05, 0.0, 0.0)
    half, r5 = via(lie, "glass half", half, "r", between(r_low, g["r"], 0.6, -0.02, -0.05, 0.0), l5)
    up = [k(0.0, hub, g["W"], L0, R0), k(0.30, dict(low, curl_r=1.0, curl_l=2.0, head_x=hub["head_x"] + 6.0), g["W"], L0, r_low), k(0.42, dict(low, curl_r=1.8, curl_l=2.0, head_x=hub["head_x"] + 6.0), g["W"], L0, r_low),
          k(0.74, half, g["W"], l5, r5), k(1.02, grip, g["W"], g["l"], g["r"]), k(1.16, grip, g["W"], g["l"], g["r"])]
    T = up[-1].t
    raise_ = J.Lie("raise_prone_binoculars", up, markers=[("attach_hand", 0.4)], meta={"note": "from prone_idle_light's first pose with empty hands to look_prone_binoculars"})
    lower = J.Lie("lower_prone_binoculars", turn_back(up, T), markers=[("attach_stow", round(T - 0.4, 4))], meta={"note": "back to prone_idle_light's first pose with empty hands"})
    raise_.join_in = lower.join_out = lie.first

    e0 = None

    def fn(t):
        """He sweeps slowly from side to side; the hands stay with the eyes."""
        nonlocal e0
        w = 2 * math.pi * t / 6.0
        s_ = math.sin(w)
        b = dict(grip, twist=grip["twist"] + 2.0 * s_, head_z=grip["head_z"] + 5.0 * s_, ext=grip["ext"] - 0.4 * math.sin(2 * w))
        head = lambda bb: (H.pose(rig, bb), rig.pose.bones["head"].matrix.copy())[1]            # noqa: E731
        if e0 is None:
            e0 = head(grip).inverted()
        d = head(b) @ e0
        return b, d @ g["W"], d @ g["l"][1], d @ g["r"][1]
    look = Sweep("look_prone_binoculars", None, loop=True, N=int(6.0 * FPS), fn=lambda t: fn(t)[:3])
    look.full, look.keys = fn, []
    out = [raise_, look, lower]
    for c in out:
        c.wpn, c.held8 = None, (WA.socket_world, g)
    return out


class Sweep(J.Lie):
    """A loop whose two hands both follow a frame of their own."""

    def pose(self, rig, f, lift=0.0):
        b, W, L, Rt = self.full((f % self.N) / FPS)
        self.right_target = Rt
        H.pose(rig, b, None, L, Rt)
        return b, W, L


def thumb(rig, track, t):
    a = J.ramp(track, t)
    for n, k in (("thumb_02_r", 1.0), ("thumb_03_r", 0.8)):
        d = R.bdir(rig, n)
        R.rotate(rig, n, R.orth(d.cross(A.PALM["r"]), d), a * k)
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ pictures
class Props(D.Props):
    def __init__(self, rig, tools, items):
        super().__init__(rig)
        self.tools = {n: WA.append_weapon(n, f"{n}_08x") for n in tools}
        self.roots = {w: [WA.append_weapon(i.wid, f"{i.wid}_{k}_08x") for k in range(len(i.at))] for w, i in items.items()}
        g = GLASS
        bpy.ops.mesh.primitive_cube_add(size=1)
        self.glass = bpy.context.object
        self.glass.name = "glass_08x:box"
        self.size = Matrix.Diagonal((2 * g["side"] + 0.06, 2 * g["half"], 0.055, 1.0))
        self.rel = None

    def set(self, clip, f):
        rig, t, mk, scene = self.rig, f / FPS, dict(clip.markers), bpy.context.scene
        self.place(None, f)
        for r in [*self.tools.values(), *(x for rs in self.roots.values() for x in rs)]:
            WA.show(r, False)
        self.glass.hide_render = True
        grip = lambda: WA.socket_world(rig, "socket_hand_r") @ WA.ATTACH                    # noqa: E731
        if getattr(clip, "item8", None):
            it = clip.item8
            clip.item, keep = it, clip.item
            for k, r in enumerate(self.roots[it.word]):
                WA.show(r, True)
                r.matrix_world = it.place(rig, k) @ Matrix.Scale(it.size, 4)
            self.roots[it.word][0].matrix_world = U.where(rig, clip, t)
            clip.item = keep
        elif clip.name.endswith("_medium"):
            held = t < mk["attach_stow"] - 1e-6 if "attach_stow" in mk else t >= mk["attach_hand"] - 1e-6
            WA.show(self.hand["medium"], held)
            for _, r in self.stow["medium"]:
                WA.show(r, not held)
            self.hand["medium"].matrix_world = grip()
        elif clip.wpn is None:
            on = t >= mk["attach_hand"] - 1e-6 if "attach_hand" in mk else t < mk["attach_stow"] - 1e-6 if "attach_stow" in mk else True
            self.glass.hide_render = not on
            self.glass.matrix_world = WA.socket_world(rig, "socket_hand_r") @ clip.rel @ self.size
        else:
            r = self.tools[clip.wpn.wid]
            WA.show(r, True)
            m = mk.get("charge_stick")
            if m is not None and t > m + 1e-6:
                scene.frame_set(int(round(m * FPS)))
                bpy.context.view_layer.update()
                W = grip() @ clip.wpn.hold.inverted()
                scene.frame_set(f)
                bpy.context.view_layer.update()
                if clip.flat is not None:
                    W = WA.lerp_m(W, clip.flat, min(1.0, (t - m) / 0.14))
            else:
                W = grip() @ clip.wpn.hold.inverted()
            r.matrix_world = W
        bpy.context.view_layer.update()

    def reset(self, clip):
        pass


def pictures(rig, acts, props, tag=None):
    J.PASS = tag or PASS
    M.floor_plane()
    for name, (clip, act, slot) in acts.items():
        fr = [int(x) for x in os.environ["FR"].split(",")] if os.environ.get("FR") else sorted({int(round(k.t * FPS)) for k in clip.keys}) if clip.keys else [0, clip.N // 4]
        for view in os.environ.get("LOOK", "right,left,three_quarter_high").split(","):
            J.strip(rig, act, slot, props, clip, fr, view, (480, 360), (-0.05, 0.95) if view != "three_quarter_high" else (-0.40, 1.15), -0.50)


def define(rig, body, only=None):
    names = A.deform_names(rig)
    pz = json.loads((C.RENDERS / "08d_motion_report.json").read_text())["solve"]["crouch_pelvis_drop_m"]
    H.solve_aim = J.remember(H.solve_aim)
    pistol, rifle = (WA.Weapon(WA.LOADOUT[s]) for s in ("light", "medium"))
    idle, W0, L0 = next(c for c in K.define(rig, body, pistol, names, pz)[0] if c.name == "prone_idle_light").at(0.0)
    lie = Lying(rig, body, idle, W0, L0)
    lie.first = first_frame(rig, "prone_idle_light")
    tools = {n: L8.Tool(n) for n in L8.IDS}
    want = lambda *ks: not only or any(k in o for k in ks for o in only)                    # noqa: E731
    clips, items = [], {}
    charge = repair = None

    def finish(bag, n, clip, both=True, r=2.6, l_=None):
        e = bag[n]
        e.update(base=dict(e["b"], curl_r=r, **({} if l_ is None else {"curl_l": l_})), clip=clip, both=both)
        return e
    if want("medium"):
        i, W, L = next(c for c in H.define(rig, body, rifle, names, pz)[0] if c.name == "prone_idle").at(0.0)
        clips += gun_clips(lie, Bag(lie, gun_poses(lie, "medium")), "medium", i, W, W.inverted() @ L)
    if want("charge", "breach", "bomb"):
        charge = charge_poses(lie, tools[L8.PACK], tools[L8.BOMB])
        bag = Bag(lie, charge)
        e = finish(bag, "ready_charge", "ready_prone_charge", l_=1.0)
        finish(bag, "wall", "", l_=1.0)
        finish(bag, "ground", "", False, l_=0.8)
        clips += [still(lie, "ready_prone_charge", e, tools[L8.PACK]), *stick_clips(lie, bag, tools[L8.PACK], tools[L8.BOMB])]
    if want("repair"):
        repair = repair_poses(lie, tools[L8.REPAIR])
        bag = Bag(lie, repair)
        lo, hi = finish(bag, "ready_repair", "ready_prone_repair", l_=2.0), finish(bag, "aim_repair", "", l_=2.0)
        clips += [still(lie, "ready_prone_repair", lo, tools[L8.REPAIR], look=4.0), still(lie, "aim_prone_repair", hi, tools[L8.REPAIR]), use_repair(lie, hi, tools[L8.REPAIR])]
    if want("detonator"):
        bag = Bag(lie, det_poses(lie, tools[L8.DETONATOR]))
        lo = finish(bag, "ready_det", "", False, 2.5, 0.8)
        finish(bag, "press_det", "", False, 2.5, 0.8)
        clips += [still(lie, "ready_prone_detonator", lo, tools[L8.DETONATOR], look=3.0), press_clip(lie, bag, tools[L8.DETONATOR])]
    if want("binoculars"):
        clips += glass_clips(lie, Bag(lie, glass_poses(lie)))
    for w in U.ITEMS:
        if want(w):
            it = items[w] = U.Item(rig, w)
            src, n = (repair, "ready_repair") if w == "repair" else (charge, "ready_charge")
            bag = Bag(lie, {n: src[n], **leg_poses(lie, it, src[n])})
            finish(bag, n, "ready_prone_repair" if w == "repair" else "ready_prone_charge", l_=2.0 if w == "repair" else 1.0)
            clips += leg_clips(lie, bag, it, n)
    return lie, [c for c in clips if not only or c.name in only], tools, items


def main():
    C.load_stage(FROM)
    rig = bpy.data.objects["rig"]
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    body = start(rig)
    names, objs = A.deform_names(rig), M.mesh_objects()
    only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    with C.rig_only():
        lie, clips, tools, items = define(rig, body, only)
    report, acts, P = {"stage": "08x_prone_tools", "pass": PASS, "fps": FPS, "clips": {}}, {}, rig.pose.bones
    for clip in clips:
        clip.wpn = getattr(clip, "wpn", None)
        frames, miss, el = [], {"l": 0.0, "r": 0.0}, {"l": [], "r": []}
        with C.rig_only():
            for f in range(clip.N + 1):
                _, W, L = clip.pose(rig, f)
                if getattr(clip, "thumb", None):
                    thumb(rig, clip.thumb, f / FPS)
                for s, T in (("r", clip.right_target or WA.grip_target(rig, W)), ("l", L)):
                    h = P[f"hand_{s}"].matrix
                    e, a = (h.translation - T.translation).length * 1000, round(WA.qangle(h, T))
                    if e > miss[s]:
                        miss[s], miss[f"{s}_at"] = round(e, 1), f
                    if a > miss.get(f"{s}_deg", 0):
                        miss[f"{s}_deg"], miss[f"{s}_deg_at"] = a, f
                    el[s].append(P[f"lowerarm_{s}"].head.copy())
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
        meta = dict(clip.meta)
        meta.pop("pairedWith", None)
        if clip.name.endswith("_medium"):
            meta["pairedWith"] = "weapon.rifle_generic"
        elif clip.wpn is not None:
            meta["pairedWith"] = clip.wpn.id
        if getattr(clip, "item8", None):
            meta["held"] = L8.gltf(clip.item8.S.inverted())
        if clip.name.endswith("binoculars"):
            e = clip.held8[1]
            B = rig.data.bones
            sock_ = e["r"][1] @ B["hand_r"].matrix_local.inverted() @ B["socket_hand_r"].matrix_local
            clip.rel = sock_.inverted() @ e["W"]
            meta["held"] = L8.gltf(clip.rel)
        # an elbow on the ground should stay there: how far it goes along the ground in one frame while it is down
        slide = {s: round(1000 * max([(b - a).xy.length for a, b in zip(q, q[1:]) if max(a.z, b.z) < H.ELBOW_Z + 0.006] or [0.0]), 1) for s, q in el.items()}
        out.update(hand_target_miss_mm=miss, elbow_slide_mm_per_frame=slide, elbow_lowest_mm={s: round(1000 * (min(p.z for p in q) - H.ELBOW_Z)) for s, q in el.items()},
                   markers=[{"name": n, "time": round(t, 4)} for n, t in clip.markers], meta=meta)
        report["clips"][clip.name] = out
    props = Props(rig, tools, items)
    for clip, act, slot in acts.values():
        out = report["clips"][clip.name]
        mk = dict(clip.markers)
        if "charge_stick" in mk:
            A.play(rig, act, slot)
            bpy.context.scene.frame_set(int(round(mk["charge_stick"] * FPS)))
            bpy.context.view_layer.update()
            out["meta"]["placed"] = L8.gltf(clip.flat if clip.flat is not None else WA.socket_world(rig, "socket_hand_r") @ WA.ATTACH @ clip.wpn.hold.inverted())
            A.stop(rig)
        C.log(clip.name, json.dumps({k: v for k, v in out.items() if k not in ("markers", "additive", "loop")}))
    path = C.RENDERS / "08x_prone_tools_report.json"
    if only and path.exists():
        prev = json.loads(path.read_text())
        prev["clips"].update(report["clips"])
        report = prev
    C.write_report("08x_prone_tools_report", report)
    if not os.environ.get("NO_RENDER"):
        pictures(rig, acts, props)
    if not only:
        for o in [o for o in bpy.data.objects if ":" in o.name]:
            o.hide_render = True
        A.stop(rig)
        C.save_stage("08x_prone_tools")


if __name__ == "__main__":
    main()
