"""Burnt-out tank: its ammunition went up. The turret jumped out of its ring and wedged itself across the hull, the rubber
burnt off the wheels, the springs gave in and the right track snapped.

The shared tools are in the template (wreck_lib.py). build_vehicle.py calls apply() just before the parts are joined when
the spec has a `wreck` record. Bones keep the intact tank's names and places. Points are (fwd, up, left).
"""
import math
import re

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import tracks as TK
import vehicle_lib as VL
import wreck_lib as WL
import wreck_settle as WS
from vehicle_lib import W
from wreck_lib import smooth

# Rubber, glass, cloth, thin sheet and small parts nobody misses.
GONE = [r"track_.*", r"wheel_tyre_.*", r".*_bolts(_.*)?", r".*_nuts(_.*)?", r".*(glass|lens|white).*", r"aerial_[lr]\d", r"aerial_(tip|spring)_.*", r".*_latch.*", r"fender_flap_.*", r"mud_flap_[lr]", r"skirt_flap_.*", r"basket_(roll|bag|slat|floor).*", r"rear_can_.*",
        r"cable_(clip|eye|hook)_.*", r"arm_seat_.*", r"rear_cover_.*", r"turret_eye_.*", r"mg_race_foot_.*", r"barrel_band_[135]", r"mg_jacket_ring_.*", r"wheel_rim_in_.*[2-5]", r"idler_rim_in_.*", r"spare_.*", r"radar_(mast|cable|clip|collar|drive|neck|electronics|arm|bowl|horn|strut).*", r"mg_(tray|ammo|feed|cover|foot|grip|sight|roller|pin).*", r"(cupola|loader|driver)_well", r".*_hatch_pad", r"commander_latch.*",
        r"(grille|intake)_dark_.*", r"exhaust_dark", r"grille_slat_l(3|4|8|9|10)", r"grille_slat_r(0|5|6|11)", r"intake_slat_r[13]", r"exhaust_slat_[14]", r"smoke_tube_(l1|r2|r3)", r"lamp_(shell|guard).*_r.*", r"lamp_shell_l0", r"pano_(mouth|visor)", r"gunner_sight_(mouth|door.*)",
        r"skirt_(strap_)?r[235](_.*)?", r"skirt_(strap_)?l3(_.*)?", r"step_loop_r.*", r"fender_side_r", r"deck_box_lid_r", r"side_bin_(lid_)?r", r"cheek_r1", r"slot_back", r"turret_ring", r"phone_box", r"muzzle_mirror", r"barrel_bore", r"tail_lamp_.*", r"roof_panel", r"mast_(rod|head)", r"roller_l1", r"roller_r2", r"loader_scope", r"tow_shackle_.*", r"arm_pivot_l.*", r"coax_.*"]
TURRET = re.compile(r"turret|gun|hatch_(commander|loader)|sight_|mg_|radar|antenna|gear_")
STIFF = re.compile(r"hull_|glacis|turret_b|mantlet|cheek|barrel|cupola|side_bin|tow_|hitch|final|idler_cr|belly|commander|loader|driver|gunner|pano|smoke|roof|bustle|spare|floor|engine|bulk|rack|breech|ring_|lift|damper|roller|arm_seat|radar|aerial|mast|deck_(cover|spine)|fuel")
SHIFT, TILT, ROLL, YAW = -0.80, 4.5, 3.0, -62.0                                           # turret: metres back along its own axis, degrees nose down, leaning, turned right
DECK, RING = 1.55, 1.10
# Armour keeps flat faces and hard edges; sheet metal folds along a line. Points are (fwd, up, left).
RIGID = re.compile(r"hull_|glacis|turret_b|cheek|skirt_|side_bin|mantlet|roof|bustle|fender|deck_|pano|gunner|basket_box|side_plate|rear_|lamp_base|mud_flap|flap_|slot_|step_|exhaust|cable_|smoke_base|belly|tow_|engine_|rack_|floor|bulkhead|commander_|loader_|driver_")
OUT = Vector((0, 0, 1))
FOLDS = [(re.compile(pat), Vector(p), Vector(n).normalized(), Vector(to), math.radians(a)) for pat, p, n, to, a in (   # the far side of the line through p, square to n, turns towards `to`
    (r"skirt_(strap_)?l2", (.70, 1.02, 1.75), (.10, -1, 0), (0, 0, 1), 24), (r"skirt_(strap_)?l4", (-1.15, 1.12, 1.75), (-.14, -1, 0), (0, 0, 1), 30), (r"skirt_(strap_)?l5", (-2.0, .98, 1.75), (.25, -1, 0), (0, 0, 1), 17),
    (r"skirt_(strap_)?r4", (-1.1, 1.00, -1.75), (.12, -1, 0), (0, 0, -1), 24), (r"skirt_rail_r", (-1.75, 1.318, -1.73), (-1, 0, 0), (0, -1, 0), 26),
    (r"(fender_r_|lamp_base_r)", (3.34, 1.128, 0), (.93, -.37, 0), (.37, .93, 0), 28), (r"(fender_r_|lamp_base_r)", (2.98, 1.255, 0), (.94, -.33, 0), (.33, .94, 0), 34), (r"(fender_l_)", (3.34, 1.128, 0), (.93, -.37, 0), (-.37, -.93, 0), 22),
    (r"deck_hatch_l", (-2.22, DECK, 0), (1, 0, 0), (0, 1, 0), 13), (r"deck_hatch_r", (-2.5, DECK, 0), (-1, 0, 0), (0, 1, 0), 19))]


class Wreck(WL.Wreck):
    BODYWORK = re.compile(r"body$|turret$|gun$|plate_|hatch_")
    SHELLS = re.compile(r"skirt_[lr]\d$|fender_[lr]_|fender_side|deck_hatch|deck_box|skirt_rail|grille_frame|basket_box|side_plate|flap_\d")
    WIRE = ("track_", "belt_", "basket_", "cable_", "wire_")

    def refine(self, o, step):
        super().refine(o, 0 if STIFF.match(o.name) or RIGID.match(o.name) else step)      # armour does not crumple
        for pat, p, n, to, a in FOLDS:
            if pat.match(o.name):
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=W(*p), plane_no=W(*n), dist=.002)
                bm.to_mesh(o.data)
                bm.free()

    def thin(self, o):
        if not RIGID.match(o.name):
            return super().thin(o)
        m = o.modifiers.new("flat", "DECIMATE")                                          # flat faces stay flat: only edges that carry no shape go
        m.decimate_type, m.angle_limit = "DISSOLVE", math.radians(2.5)
        self.v._focus(o)
        bpy.ops.object.modifier_apply(modifier=m.name)
        self.v._park(o)

    def shade(self, o):
        super().shade(o)
        if RIGID.match(o.name):
            o.data.set_sharp_from_angle(angle=math.radians(13))

    @staticmethod
    def fold(name, q):
        for pat, p, n, to, a in FOLDS:
            h = (q - p).dot(n)
            if h > 0 and pat.match(name):
                k = (q - p).dot(to)
                q = q + n * (h * math.cos(a) - k * math.sin(a) - h) + to * (h * math.sin(a) + k * math.cos(a) - k)
        return q

    # ------------------------------------------------------------ displacement
    def move(self, p, bone):
        f, u, l = p
        n, q, w = self.part, Vector(p), self.w["warp"]
        if RIGID.match(n):
            out = self.fold(n, q)
            if bone == "plate_r4":                                                       # hangs by its rear strap
                a, c = math.radians(-17), Vector((-1.40, 1.32, -1.75))
                d = out - c
                out = c + Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z))
            return out
        slat = "slat" in n
        out = q + (noise.noise_vector(q * 1.1 + self.off) * w["large"] + noise.noise_vector(q * 3.6 - self.off) * w["small"]) * (.5 if slat else .2)
        if n.startswith(("grille", "intake")):                                           # the engine deck sags over the fire, bars kink in the middle
            out.y -= (.13 if slat else .03) * max(0, 1 - abs(abs(l) - .6) / .42) * max(0, 1 - abs(f + 2.5) / .9)
        if n.startswith("basket_") and f < -2.16:                                        # squashed against the bustle, one end more than the other
            t = smooth((l + 1.1) / 1.6)
            out.x = -2.12 + (f + 2.16) * (.95 - .60 * t)
            out.y -= .16 * t * smooth((u - 1.8) / .4) + .10 * (1 - t) * smooth((-f - 2.2) / .4)
        return out

    def raised(self, f, l):
        """How far the ground run of the tracks has come up towards the hull: the springs are soft, most of all front right."""
        return 0.19 + 0.030 * f - 0.036 * l

    # ------------------------------------------------------------ helpers
    def named(self, name):
        return next(o for o in self.v.parts if o.name == name)

    def pick(self, pattern):
        return [o for o in self.v.parts if re.match(pattern, o.name)]

    @staticmethod
    def shift(parts, M, at=(0, 0, 0)):
        at = W(*at)
        for o in parts:
            o.data.transform(Matrix.Translation(at) @ M @ Matrix.Translation(-at))

    @staticmethod
    def to_bone(parts, bone):
        for o in parts:
            for g in o.vertex_groups:
                g.name = bone

    def chain(self, tag, frames, bone, rest=None):
        """Links along frames [(pin line, travel, outward, left)], bare steel: the pads are burnt."""
        h = self.pitch / 2
        shape = TK.solid([(-.066, .066, -.022, .024, a * .046 if a > 0 else -.250, .250 if a > 0 else -.046, .012, .006, 0) for a in (1, -1)]
                         + [(h - .052, h + .052, -.030, .030, a * .258 if a > 0 else -.300, .300 if a > 0 else -.258, .012, .012, .004) for a in (1, -1)])
        horn = TK.solid([(-.045, .045, -.118, -.020, -.026, .026, .026, 0, 0)])
        put = rest or (lambda x: x)
        for i, (p, d, o, s) in enumerate(frames):
            for n, (verts, faces) in (("link", shape), ("horn", horn)):
                self.v.solid(f"track_{n}_{tag}_{i}", [tuple(put(p + d * t + o * k + s * a)) for t, k, a in verts], faces, bone, "track")
        ends = [frames[i] for i in range(0, len(frames), 2)] + ([frames[-1]] if len(frames) % 2 == 0 else [])
        ring = [[tuple(put(p + o * k + s * a)) for k, a in ((-.012, -.27), (.012, -.27), (.012, .27), (-.012, .27))] for p, d, o, s in ends]
        verts, faces = [q for r in ring for q in r], []                                  # a thin belt inside the links: all that far levels keep
        for i in range(len(ring) - 1):
            faces += [[4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k] for k in range(4)]
        e = 4 * len(ring) - 4
        self.v.solid(f"belt_{tag}", verts, faces + [[3, 2, 1, 0], [e, e + 1, e + 2, e + 3]], bone, "track")

    def to_rest(self, x):
        """A point on the settled wreck, back to the axes the package is stored in."""
        drop, p, r = self.pose
        return Vector((WS.rot(p, r).T @ np.array([x.x, x.y + drop, x.z])).tolist())

    # ------------------------------------------------------------ the pass itself
    def running_gear(self):
        v, R = self.v, self.spec["running"]
        self.pitch, c = R["pitch"], R["trackLeft"]
        wu, burnt = R["pinUp"] + R["inner"] + R["wheelRadius"], .052                       # what the tyre added to the radius
        ahead, rise = R["arm"]["ahead"], wu - R["arm"]["pivotUp"]
        self.wheels = {}
        for k, s in (("l", 1), ("r", -1)):
            for i, f in enumerate(R["wheels"], 1):
                up = self.raised(f, s * c) - burnt + {("r", 3): .045, ("r", 5): .03, ("l", 3): .03}.get((k, i), 0)      # not every spring gave the same
                long = math.hypot(ahead, rise)
                a0, a1 = math.asin(rise / long), math.asin((rise + up) / long)
                pivot = (f + ahead, R["arm"]["pivotUp"], 0)
                self.shift(self.pick(rf"(arm_m|arm_pivot|arm_axle)_{k}{i}$"), Matrix.Rotation(a0 - a1, 4, "X").inverted(), pivot)
                now = (f + ahead - long * math.cos(a1), wu + up)
                self.shift(self.pick(rf"wheel_\w+_{k}{i}$"), Matrix.Translation(W(now[0] - f, up, 0)))
                self.wheels[k, i] = now
        # ---- the left track is whole but slack
        rad = R["wheelRadius"] - burnt + R["inner"]
        ring = lambda k: [(*R["idler"][:2], R["idler"][2] + R["inner"]), (*self.wheels[k, 1], rad), (*self.wheels[k, 6], rad), (*R["sprocket"][:2], R["sprocket"][2] + R["inner"] + .01)]     # noqa: E731
        path = TK.Path(ring("l"))
        count = int(path.length / self.pitch)
        frames, side = [], Vector((0, 0, 1))

        def at(x):
            p, d, o = path.at(x)
            sag = .055 * abs(math.sin(math.pi * (p.x + 3.0) / 1.5)) * smooth((o.y - .9) / .1) if -3 < p.x < 3 else 0
            return Vector((p.x, p.y - sag, c))
        for i in range(count):
            x = i * path.length / count
            p, d = at(x), (at(x + .04) - at(x - .04)).normalized()
            frames.append((p, d, Vector((-d.y, d.x, 0)), side))
        frames.append(frames[0])
        self.chain("l", frames[:-1], "body")
        # ---- the right one is off the idler and the sprocket: what is left lies under the wheels
        a, b = self.wheels["r", 1], self.wheels["r", 6]
        foot = lambda q: Vector((q[0], q[1] - rad, -c))                                    # noqa: E731
        d = (foot(b) - foot(a)).normalized()
        n = int((foot(b) - foot(a)).length / self.pitch)
        self.chain("r", [(foot(a) + d * self.pitch * i, d, Vector((-d.y, d.x, 0)), side) for i in range(n + 1)], "body")
        f, u, r = R["idler"][0], R["idler"][1], R["idler"][2] + R["inner"]                  # a few links still hang over the idler
        t0, hang = math.radians(118), []
        for i in range(7):
            t = t0 - i * self.pitch / r
            if t > 0:
                hang.append((Vector((f + r * math.cos(t), u + r * math.sin(t), -c)), Vector((math.sin(t), -math.cos(t), 0)), Vector((math.cos(t), math.sin(t), 0)), side))
            else:
                p = hang[-1][0] + (hang[-1][1] + Vector((-.10, -1, 0))).normalized() * self.pitch
                hang.append((p, Vector((-.10, -1, 0)).normalized(), Vector((1, -.10, 0)).normalized(), side))
        self.chain("rc", hang, "body")
        self.tail = (foot(a), foot(a) + d * self.pitch * n)

    def loose_track(self):
        """Behind and in front of the wheels the broken track lies flat on the ground."""
        drop, p, r = self.pose
        M = WS.rot(p, r)
        world = lambda q: Vector((M @ np.array(q[:]) - np.array([0, drop, 0])).tolist())   # noqa: E731
        for tag, start, step, count, curl, fold, bone in (("ra", self.tail[0], -1, 13, .010, 0, "track_r1"), ("rb", self.tail[1], 1, 34, .0016, 9, "track_r6")):
            q, head, frames = world(start), 0.0, []
            h0 = q.y
            for i in range(1, count + 1):
                head += curl * i * (.5 if tag == "ra" else 1) + (.13 if tag == "rb" and 13 <= i < 17 else 0)
                m = Vector((-math.cos(head) * step, 0, (-math.sin(head) if tag == "rb" else math.sin(head)) * step))
                j = i - (count - fold)                                                       # the last links are folded back over the others
                th = 0 if not fold or j <= 0 else math.radians(min(180, 45 * j) + (27 if 5 <= j <= 8 else 0))
                go, o = m * math.cos(th) + Vector((0, math.sin(th), 0)), m * math.sin(th) - Vector((0, math.cos(th), 0))
                q = q + go * self.pitch
                d = go * step
                y = q.y if th else h0 + (.031 - h0) * min(1, i / 2) + (.035 * abs(math.sin(i * 1.7)) if i > count - 4 else 0)
                q.y = y
                frames.append((q.copy(), d, o, d.cross(o) * -1))
            self.chain(tag, frames, bone, self.to_rest)

    def hull(self):
        v, rnd = self.v, self.rnd
        slab = lambda f0, f1, rows: v.hull([(f, u, s * l) for f in (f0, f1) for u, l in rows for s in (1, -1)])      # noqa: E731
        both = {"hull_core", "hull_upper"}
        self.cut(both, slab(2.05, -3.36, [(.535, .97), (1.485, .97)]))                       # the armour is a shell again
        self.cut(both, slab(2.05, -3.30, [(1.21, 1.63), (1.36, 1.63), (1.485, 1.545)]))
        self.cut(both, v.drum((0, 0), RING, 1.40, 1.9, 40))
        v.turned("ring_hull", (0, DECK, 0), [(RING - .02, -.17), (RING + .09, -.17), (RING + .09, .034), (RING - .02, .034)], (0, 1, 0), colour="steel", segs=40, closed=True)
        for a, w1, r1 in ((-58, .045, 1.50), (128, .030, 1.36), (-150, .022, 1.30)):          # the blast cracked the ring and the deck round it
            a = math.radians(a)
            c, s_ = math.cos(a), math.sin(a)
            pts = [(1.0, -w1), ((1.1 + r1) / 2, -w1 * .3), (r1, .02), ((1.1 + r1) / 2 - .04, w1 * .9), (1.0, w1)]
            self.cut(both | {"ring_hull"}, v.prism([(x * c - y * s_, x * s_ + y * c) for x, y in pts], lambda a, b: (a, 1.3, b), lambda a, b: (a, 1.9, b)))
        for s in (1, -1):
            self.cut(both, v.prism([(-3.05, s * .19), (-2.15, s * .19), (-2.15, s * .99), (-3.05, s * .99)], lambda a, b: (a, 1.40, b), lambda a, b: (a, 1.9, b)))
            self.cut(both, v.prism([(-1.93, s * .19), (-1.61, s * .19), (-1.61, s * .99), (-1.93, s * .99)], lambda a, b: (a, 1.40, b), lambda a, b: (a, 1.9, b)))
        self.cut(both, v.prism([(1.375, -.76), (1.445, -.76), (1.445, .76), (1.375, .76)][::-1], lambda a, b: (-3.2, a, b), lambda a, b: (-3.7, a, b)))      # the exhaust opening
        hole = self.jag([(-.60 - .15 * math.cos(k * math.pi / 5), 1.31 + .115 * math.sin(k * math.pi / 5)) for k in range(10)], .014, .06)
        self.cut({"hull_upper"}, v.prism(hole, lambda a, b: (a, b, -1.2), lambda a, b: (a, b, -2.0)))       # where it was hit
        # ---- what the holes show
        v.zone = "engine"
        v.box("bulkhead", (-1.42, 1.00, 0), (.03, .92, 1.92), colour="interior", bevel=0)
        v.box("floor", (.3, .60, 0), (3.2, .02, 1.80), colour="interior", bevel=0)
        v.box("engine_block", (-2.40, 1.03, 0), (1.15, .62, .74), colour="dark", bevel=.03)
        for s in (1, -1):
            v.box(f"engine_head_{s}", (-2.40, 1.36, s * .27), (1.08, .13, .22), colour="steel", bevel=.02, rot=(s * 24, 0, 0))
            for i in range(5):
                v.pipe(f"engine_pipe_{s}{i}", [(-2.0 - i * .20, 1.34, s * .36), (-2.0 - i * .20, 1.30, s * .56), (-2.06 - i * .20, 1.12, s * .62)], .035, colour="dark", segs=6)
            v.cyl(f"engine_manifold_{s}", (-1.95, 1.12, s * .64), (-3.1, 1.16, s * .60), .06, colour="steel", segs=10)
            v.box(f"rack_{s}", (.75, .95, s * .78), (1.2, .55, .22), colour="dark", bevel=0)
        v.box("engine_gearbox", (-3.10, .92, 0), (.42, .55, 1.2), colour="dark", bevel=.03)
        v.turned("engine_fan", (-2.95, 1.33, 0), [(0, 0), (.30, 0), (.30, .08), (.25, .08), (.24, .03), (0, .03)], (0, 1, 0), colour="steel", segs=20)
        v.turned("floor_basket", (.05, .92, .05), [(0, 0), (.86, 0), (.86, .05), (.80, .05), (.78, .02), (0, .02)], (.16, 1, -.10), colour="interior", segs=24)     # the turret's own floor, torn loose
        for a, top in ((20, 1.36), (150, 1.46), (-100, 1.22)):
            c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            v.pipe(f"floor_post_{a}", [(.82 * c, .95, .82 * s_), (.86 * c, 1.15, .84 * s_), (.60 * c - .16 * s_, top - .12, .62 * s_ + .16 * c)], .028, colour="steel", segs=6)
        v.box("floor_seat", (-.35, 1.05, .30), (.34, .07, .32), colour="dark", bevel=.02, rot=(20, 0, 14))
        v.box("floor_seat_back", (-.50, 1.21, .34), (.07, .32, .30), colour="dark", bevel=.02, rot=(28, 0, 48))
        for i in range(8):                                                                  # shell cases: some still in the rack, most on the floor
            f = .28 + .19 * (i % 4)
            if i in (0, 2, 3):
                v.cyl(f"rack_case_{i}", (f, .95, -.68), (f + .16 * (i - 1.2), 1.24, -.44), .068, colour="steel", segs=10)
            else:
                a, x = .5 + rnd.uniform(-.45, .45), (rnd.uniform(-.45, .1), rnd.uniform(-.35, .35))
                v.cyl(f"rack_case_{i}", (x[0], 1.02 + .035 * i - .035, x[1]), (x[0] + .62 * math.cos(a), 1.02, x[1] + .62 * math.sin(a)), .068, colour="steel", segs=10)
        for i in range(6):
            f, l = -1.85 + rnd.uniform(-.3, .2), rnd.uniform(-.8, .8)
            v.pipe(f"wire_{i}", VL.spline([(f, 1.47, l), (f - .08, 1.30, l + .05), (f - .02, 1.12, l + .14), (f + .1, 1.02, l + .1)], 2), .010, colour="rubber", segs=3)
        v.zone = "ext"

    def turret(self):
        v, rnd = self.v, self.rnd
        top = 2.42
        m = lambda pts: v.hull(pts, True)                                                 # noqa: E731
        self.cut({"turret_body"}, m([(.60, 1.70, .33), (.55, 1.70, .98), (-1.10, 1.70, 1.02), (.62, 1.86, .33), (.80, 1.86, 1.30), (-1.18, 1.86, 1.34), (.50, top - .07, .33), (.32, top - .07, .90), (-1.20, top - .07, .95)]))
        self.cut({"turret_body"}, v.drum((0, 0), .90, 1.4, 1.9, 32))
        self.cut({"turret_body"}, v.hull([(f, u, l) for f in (.4, .9) for u in (1.80, 2.28) for l in (.24, -.24)]))      # behind the gun it is open
        self.cut({"turret_bustle", "turret_body"}, m([(-.9, 1.82, .92), (-2.06, 1.86, .92), (-.9, 1.94, 1.15), (-2.13, 1.96, 1.12), (-.9, top - .08, .95), (-2.10, top - .10, .93)]))
        self.cut({"turret_bustle", "turret_body"}, v.prism(self.jag([(-2.05, -.86), (-2.05, -.04), (-1.42, -.04), (-1.42, -.86)], .014, .16), lambda a, b: (a, 2.2, b), lambda a, b: (a, 2.7, b)))      # the roof over the ammunition is made to blow out
        self.cut({"turret_bustle", "turret_body"}, v.prism(self.jag([(-1.34, 2.27), (-2.02, 2.25), (-1.90, 2.00), (-1.46, 2.02)], .035, .10), lambda a, b: (a, b, -.75), lambda a, b: (a, b, -1.5)))      # and its side split
        v.turned("ring_turret", (0, 1.545, 0), [(.89, 0), (1.06, 0), (1.06, .09), (.89, .09)], (0, 1, 0), "turret", "steel", 40, closed=True)
        v.box("breech", (.22, 2.00, 0), (.70, .34, .32), "gun", "steel", .02)
        v.cyl("breech_guard", (.0, 1.84, .22), (-.75, 1.84, .22), .025, "gun", "steel", 8)
        v.cyl("breech_guard_r", (.0, 1.84, -.22), (-.75, 1.84, -.22), .025, "gun", "steel", 8)
        skin = [Vector((-p.co.y, p.co.z, p.co.x)) for p in self.named("turret_bustle").data.vertices if p.co.z > 2.3]
        for i, (root, side, run, L, Wd, turn, out) in enumerate((((-1.72, 2.40, -.04), (1, 0, 0), (0, .2, -1), .26, .34, -80, (0, 1, 0)), ((-1.42, 2.40, -.45), (0, 0, 1), (-1, .2, 0), .20, .30, -70, (0, 1, 0)))):
            self.flap(f"flap_{i}", root, side, run, L, Wd, -turn, skin, out, "turret")
        edge = [Vector((-p.co.y, p.co.z, p.co.x)) for p in self.named("turret_bustle").data.vertices if p.co.x < -.98 and p.co.z < 2.3]
        self.flap("flap_2", (-1.68, 2.26, -1.12), (1, 0, 0), (0, -1, -.3), .24, .40, 95, edge, (0, 0, -1), "turret")
        self.flap("flap_3", (-1.66, 2.01, -1.2), (1, 0, 0), (0, 1, 0), .16, .30, 80, edge, (0, 0, -1), "turret")
        hinge, a, b = Vector((-2.06, 2.415, 0)), math.radians(152), math.radians(171)          # the blow-off panel stands on its rear hinge, bent once
        d1, d2 = Vector((math.cos(a), math.sin(a), 0)), Vector((math.cos(b), math.sin(b), 0))
        n1, n2 = Vector((-d1.y, d1.x, 0)) * .011, Vector((-d2.y, d2.x, 0)) * .011
        rows = [(hinge - d1 * .03, n1), (hinge + d1 * .34, (n1 + n2) / 2), (hinge + d1 * .34 + d2 * .27, n2)]
        cut = (0, .05, -.03, .06, -.02, .03, -.05)                                          # torn free edge
        verts, m = [], len(cut)
        for i, (p, n) in enumerate(rows):
            for j, c in enumerate(cut):
                q = p + Vector((0, .035 * i * (j / (m - 1) - .4), -.85 + .80 * j / (m - 1))) + (d2 * c if i == 2 else Vector())
                verts += [tuple(q + n), tuple(q - n)]
        at_ = lambda i, j, k: 2 * (i * m + j) + k                                          # noqa: E731
        faces = [[at_(i, j, 0), at_(i, j + 1, 0), at_(i + 1, j + 1, 0), at_(i + 1, j, 0)] for i in (0, 1) for j in range(m - 1)] + [[at_(i + 1, j, 1), at_(i + 1, j + 1, 1), at_(i, j + 1, 1), at_(i, j, 1)] for i in (0, 1) for j in range(m - 1)]
        faces += [[at_(i, j, 1), at_(i, j + 1, 1), at_(i, j + 1, 0), at_(i, j, 0)] if i == 0 else [at_(i, j, 0), at_(i, j + 1, 0), at_(i, j + 1, 1), at_(i, j, 1)] for i in (0, 2) for j in range(m - 1)]
        faces += [[at_(i, j, 0), at_(i + 1, j, 0), at_(i + 1, j, 1), at_(i, j, 1)] if j == 0 else [at_(i, j, 1), at_(i + 1, j, 1), at_(i + 1, j, 0), at_(i, j, 0)] for i in (0, 1) for j in (0, m - 1)]
        v.solid("flap_panel", verts, faces, "turret", "paint")
        for q in (-.7, -.2):
            v.cyl(f"flap_hinge_{q}", (-2.06, 2.42, q - .06), (-2.06, 2.42, q + .06), .022, "turret", "steel", 10)
        rot = lambda deg, ax: Matrix.Rotation(math.radians(deg), 4, ax)                    # noqa: E731
        H = v.bones
        self.shift(self.pick(r"commander_hatch(_arm|_grip)?$"), rot(118, "X"), H["hatch_commander"]["pos"])
        self.shift(self.pick(r"loader_hatch(_arm|_grip)?$"), rot(128, "X"), H["hatch_loader"]["pos"])
        self.shift(self.pick(r"mg_(cradle|receiver|jacket|barrel|brake)"), rot(24, "X") @ rot(24, "Y") @ rot(16, "Z"), H["mg_pitch"]["pos"])
        mid = lambda n: sum((Vector((-p.co.y, p.co.z, p.co.x)) for p in self.named(n).data.vertices), Vector()) / len(self.named(n).data.vertices)      # noqa: E731
        c = mid("pano_head")
        self.cut({"pano_head"}, v.hull([(c.x + f, c.y + u, c.z + l) for f, u, l in ((.3, .3, -.3), (.3, -.02, -.3), (.02, .3, -.3), (-.1, .3, -.3), (.3, .3, .12), (.02, .3, .16), (.3, .10, .10), (-.2, .3, .05))]))      # the sights are smashed
        self.shift(self.pick(r"pano_head"), rot(26, "X") @ rot(-22, "Y"), (c.x - .05, c.y - .12, c.z))
        c = mid("gunner_sight")
        self.cut({"gunner_sight"}, v.hull([(c.x + f, c.y + u, c.z + l) for f, u, l in ((.4, .3, .3), (.4, .02, .3), (-.05, .3, .3), (.4, .3, -.10), (.4, .06, -.06), (-.1, .3, -.14), (.05, .3, .0))]))
        gun = [o for o in v.parts if o.vertex_groups[0].name.startswith("gun")]
        self.gun = gun
        everything = [o for o in v.parts if TURRET.match(o.vertex_groups[0].name)]
        self.to_bone([o for o in everything if o not in gun and o.vertex_groups[0].name not in ("hatch_commander", "hatch_loader")], "turret")
        self.to_bone([o for o in v.parts if o.name.startswith("commander_")], "turret")
        self.to_bone(gun, "gun")
        self.wedge = Matrix.Rotation(math.radians(YAW), 4, "Z") @ Matrix.Translation(W(SHIFT, 1.545, 0)) @ rot(TILT, "X") @ rot(ROLL, "Y") @ Matrix.Translation(-W(0, 1.545, 0))
        return everything

    @staticmethod
    def sampled(parts, M):
        """Points along every edge of the parts moved by M, as (fwd, up, left)."""
        out = []
        for o in parts:
            co = np.array([(M @ p.co)[:] for p in o.data.vertices])
            e = np.array([e.vertices[:] for e in o.data.edges])
            out += [co[e[:, 0]] * (1 - t) + co[e[:, 1]] * t for t in np.linspace(0, 1, 9)]
        q = np.concatenate(out)
        return np.stack([-q[:, 1], q[:, 2], q[:, 0]], 1)

    @staticmethod
    def sunk(q):
        """How deep the points go into the deck outside the turret ring."""
        r = np.hypot(q[:, 0], q[:, 2])
        on = (r > RING - .01) & (np.abs(q[:, 2]) < 1.57) & (q[:, 0] < 2.2) & (q[:, 0] > -3.4)
        return float((DECK + .034 * (r < RING + .09) - q[:, 1])[on].max())

    def seat(self, turret):
        """The turret drops until it touches the deck; the gun is then pushed up until its barrel lies on the hull's edge."""
        gun, rest = self.gun, [o for o in turret if o not in self.gun]
        lift = self.sunk(self.sampled(rest, self.wedge))
        self.wedge = Matrix.Translation((0, 0, lift)) @ self.wedge
        at = W(*self.spec["turret"]["gunPivot"], 0)
        for deg in np.arange(16, -20, -.25):
            G = Matrix.Translation(at) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-at)
            if self.sunk(self.sampled(gun, self.wedge @ G)) < .004:
                break
        self.shift(gun, G)
        self.shift(turret, self.wedge)
        print(f"[turret] lifted {lift:.3f} m, gun {-deg:.2f} degrees up from its mount", flush=True)

    def run(self):
        v = self.v
        self.strip(GONE)
        self.running_gear()
        self.hull()
        turret = self.turret()
        turret += [o for o in v.parts if o not in turret and o.vertex_groups[0].name in ("turret", "gun")]
        self.shift(self.pick(r"driver_hatch_"), Matrix.Rotation(math.radians(-118), 4, "Z"), v.bones["hatch_driver"]["pos"])
        for b, pat in (("plate_r1", r"skirt_(strap_)?r1"), ("plate_r4", r"(skirt_(strap_)?r4|step_loop_r4)"), ("plate_l0", r"skirt_(strap_)?l0")):
            own = self.pick(pat)
            c = [q.co for q in own[0].data.vertices]
            v.bone(b, (-sum(q.y for q in c) / len(c), 1.32, sum(q.x for q in c) / len(c)))
            self.to_bone(own, b)
        for n in ("hull_core", "hull_upper", "turret_body", "turret_bustle"):
            self.largest(self.named(n))
        track = [o for o in v.parts if o.name.startswith(("track_", "belt_"))]
        v.parts[:] = [o for o in v.parts if o not in track]
        self.bend(v.parts)
        self.seat(turret)
        for o in track:
            self.shade(o)
        v.parts += track
        still = [o for o in v.parts if o.vertex_groups[0].name not in self.w["loose"]]
        self.pose = WS.settle(np.array([(-p.co.y, p.co.z, p.co.x) for o in still for p in o.data.vertices]), self.w["com"])
        n = len(v.parts)
        self.loose_track()
        for o in v.parts[n:]:
            self.shade(o)
        for o in v.parts:                                                                # big flat plates shade flat right up to their edges and holes
            if RIGID.match(o.name):
                m = o.modifiers.new("flat", "WEIGHTED_NORMAL")
                m.keep_sharp, m.weight = True, 60
                v._focus(o)
                bpy.ops.object.modifier_apply(modifier=m.name)
                v._park(o)
        self.number()
        cost = {}
        for o in v.parts:
            k = o.name.split("_")[0] + "_" + o.name.split("_")[1][:5] if "_" in o.name else o.name
            cost[k] = cost.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
        print("[largest]", ", ".join(f"{k} {t}" for k, t in sorted(cost.items(), key=lambda x: -x[1])[:22]), flush=True)
        print(f"[pose] drop {self.pose[0]:.3f} pitch {math.degrees(self.pose[1]):.2f} roll {math.degrees(self.pose[2]):.2f}", flush=True)


def apply(v, spec):
    Wreck(v, spec).run()


manifest = WL.manifest
