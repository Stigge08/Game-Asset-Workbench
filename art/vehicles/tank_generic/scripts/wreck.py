"""Burnt-out tank: its ammunition went up. The turret jumped out of its ring and wedged itself across the hull, the rubber
burnt off the wheels, the springs gave in and the right track snapped.

The shared tools are in the template (wreck_lib.py). build_vehicle.py calls apply() just before the parts are joined when
the spec has a `wreck` record. Bones keep the intact tank's names and places. Points are (fwd, up, left).
"""
import math
import re

import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

import tracks as TK
import vehicle_lib as VL
import wreck_lib as WL
import wreck_settle as WS
from vehicle_lib import W
from wreck_lib import smooth

# Rubber, glass, cloth, thin sheet and small parts nobody misses.
GONE = [r"track_.*", r"wheel_tyre_.*", r".*_bolts(_.*)?", r".*_nuts(_.*)?", r".*(glass|lens|white).*", r"aerial_[lr]\d", r"aerial_(tip|spring)_.*", r".*_latch.*", r"fender_flap_.*", r"mud_flap_[lr]", r"skirt_flap_.*", r"basket_(roll|bag).*", r"rear_can_.*",
        r"cable_(clip|eye|hook)_.*", r"arm_seat_.*", r"rear_cover_.*", r"turret_eye_.*", r"mg_race_foot_.*", r"barrel_band_[135]", r"mg_jacket_ring_.*", r"wheel_rim_in_.*[2-5]", r"idler_rim_in_.*", r"spare_pad_.*", r"spare_(link|horn)_[13]", r"radar_(cable|clip|collar|drive|neck|electronics|arm|bowl|horn|strut).*", r"mg_(tray|ammo|feed|cover|foot|grip|sight|roller|pin).*", r"(cupola|loader|driver)_well", r".*_hatch_pad", r"commander_latch.*",
        r"(grille|intake)_dark_.*", r"exhaust_dark", r"grille_slat_l(3|4|8|9|10)", r"grille_slat_r(0|5|6|11)", r"intake_slat_r[13]", r"exhaust_slat_[14]", r"smoke_tube_(l1|r2|r3)", r"lamp_(shell|guard).*_r.*", r"lamp_shell_l0", r"pano_(mouth|visor)", r"gunner_sight_(mouth|door.*)",
        r"skirt_(strap_)?r[235](_.*)?", r"skirt_(strap_)?l3(_.*)?", r"step_loop_r.*", r"fender_side_r", r"deck_box_lid_r", r"side_bin_lid_r", r"slot_back", r"turret_ring", r"phone_box", r"muzzle_mirror", r"barrel_bore", r"tail_lamp_.*", r"roof_panel", r"mast_(rod|head)", r"roller_l1", r"roller_r2", r"loader_scope", r"tow_shackle_.*_r", r"coax_.*"]
TURRET = re.compile(r"turret|gun|hatch_(commander|loader)|sight_|mg_|radar|antenna|gear_")
STIFF = re.compile(r"hull_|glacis|turret_b|mantlet|cheek|barrel|cupola|side_bin|tow_|hitch|final|idler_cr|belly|commander|loader|driver|gunner|pano|smoke|roof|bustle|spare|floor|engine|bulk|rack|breech|ring_|lift|damper|roller|arm_seat|radar|aerial|mast|deck_(cover|spine)|fuel")
SHIFT, TILT, YAW, DROOP = -0.38, 5.0, -62.0, 2.7                                          # turret: metres back along its own axis, degrees nose down, turned right; the gun sinks a little more


class Wreck(WL.Wreck):
    BODYWORK = re.compile(r"body$|turret$|gun$|plate_|hatch_")
    SHELLS = re.compile(r"skirt_[lr]\d$|fender_[lr]_|fender_side|deck_hatch|deck_box|skirt_rail|grille_frame|basket_box|side_plate|flap_\d")
    WIRE = ("track_", "belt_", "basket_", "cable_", "wire_")

    def refine(self, o, step):
        super().refine(o, 0 if STIFF.match(o.name) else step)                           # armour does not crumple

    # ------------------------------------------------------------ displacement
    def move(self, p, bone):
        f, u, l = p
        n, q, w = self.part, Vector(p), self.w["warp"]
        thin = bool(self.SHELLS.match(n)) or n.startswith(("grille", "intake", "basket", "mud_flap", "cable", "lamp", "step"))
        k = 0.10 if re.match(r"skirt_(strap_)?[lr][01]", n) else 0.55 if n.startswith("skirt") else 1.0 if thin else 0.10     # the two front plates are thick armour
        out = q + (noise.noise_vector(q * 1.1 + self.off) * w["large"] + noise.noise_vector(q * 3.6 - self.off) * w["small"]) * 2 * k
        if n.startswith("skirt"):                                                       # thin plates bulge outwards at their lower edge
            s = math.copysign(1, l)
            low = smooth((1.30 - u) / 0.55)
            i = int(re.search(r"[lr](\d)", n).group(1)) if re.search(r"[lr](\d)", n) else 9
            out.z += s * low * (0.02 if i < 2 else 0.07 + 0.03 * math.sin(f * 5))
            if n.startswith("skirt_rail"):
                out.y -= 0.06 * smooth((abs(f - 0.0) - 1.2) / 1.0) * (s < 0)
        if n.startswith(("grille", "intake", "deck_hatch")):                             # the engine deck sags over the fire
            a = math.exp(-((f + 2.55) / 0.75) ** 2) * math.exp(-((abs(l) - 0.6) / 0.55) ** 2)
            out.y -= (0.10 if "slat" in n else 0.035) * a
        if n.startswith("fender_r"):                                                     # the mine that broke the track bent this one up
            t = smooth((f - 2.75) / 0.8)
            out += Vector((-0.16 * t, 0.26 * t * t, 0.05 * t))
        elif n.startswith("fender_l"):
            out.y -= 0.05 * smooth((f - 3.0) / 0.5)
        if bone == "plate_r4":                                                           # hangs by its rear strap
            a, c = math.radians(-17), Vector((-1.40, 1.32, -1.75))
            d = out - c
            out = c + Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z - 0.10 * max(0, -d.y)))
        return out

    def raised(self, f, l):
        """How far the ground run of the tracks has come up towards the hull: the springs are soft, most of all front right."""
        return 0.19 + 0.018 * f - 0.024 * l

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
                up = self.raised(f, s * c) - burnt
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
        self.tail = (foot(a), foot(a) + d * self.pitch * n)

    def loose_track(self):
        """Behind and in front of the wheels the broken track lies flat on the ground."""
        drop, p, r = self.pose
        M = WS.rot(p, r)
        world = lambda q: Vector((M @ np.array(q[:]) - np.array([0, drop, 0])).tolist())   # noqa: E731
        for tag, start, step, count, curl, bone in (("ra", self.tail[0], -1, 6, .012, "track_r1"), ("rb", self.tail[1], 1, 33, .0016, "track_r6")):
            q, head, frames = world(start), 0.0, []
            h0 = q.y
            for i in range(1, count + 1):
                head += curl * i * (.5 if tag == "ra" else 1)
                d = Vector((-math.cos(head), 0, -math.sin(head) if tag == "rb" else math.sin(head)))       # travel on the ground run is to the rear
                q = q + d * self.pitch * step
                lift = .035 * abs(math.sin(i * 1.7)) * (i > count - 4)
                o = Vector((0, -1, 0))
                frames.append((Vector((q.x, h0 + (.031 - h0) * min(1, i / 2) + lift, q.z)), d, o, d.cross(o) * -1))
            self.chain(tag, frames, bone, self.to_rest)

    def hull(self):
        v, rnd = self.v, self.rnd
        slab = lambda f0, f1, rows: v.hull([(f, u, s * l) for f in (f0, f1) for u, l in rows for s in (1, -1)])      # noqa: E731
        both = {"hull_core", "hull_upper"}
        self.cut(both, slab(2.05, -3.36, [(.535, .97), (1.485, .97)]))                       # the armour is a shell again
        self.cut(both, slab(2.05, -3.30, [(1.21, 1.63), (1.36, 1.63), (1.485, 1.545)]))
        ragged = [((1.13 + .10 * rnd.random() ** 2 * rnd.choice((-1, 1.4))) * math.cos(a), (1.13 + .10 * rnd.random() ** 2 * rnd.choice((-1, 1.4))) * math.sin(a)) for a in [math.tau * i / 40 for i in range(40)]]
        self.cut(both, v.prism(ragged, lambda a, b: (a, 1.40, b), lambda a, b: (a, 1.9, b)))
        for s in (1, -1):
            self.cut(both, v.prism([(-3.05, s * .19), (-2.15, s * .19), (-2.15, s * .99), (-3.05, s * .99)], lambda a, b: (a, 1.40, b), lambda a, b: (a, 1.9, b)))
            self.cut(both, v.prism([(-1.93, s * .19), (-1.61, s * .19), (-1.61, s * .99), (-1.93, s * .99)], lambda a, b: (a, 1.40, b), lambda a, b: (a, 1.9, b)))
        self.cut(both, v.prism([(1.375, -.76), (1.445, -.76), (1.445, .76), (1.375, .76)][::-1], lambda a, b: (-3.2, a, b), lambda a, b: (-3.7, a, b)))      # the exhaust opening
        hole = self.jag([(-.95, 1.20), (-1.02, 1.33), (-.62, 1.43), (-.22, 1.37), (-.28, 1.20)], .035, .08)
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
        v.turned("floor_ring", (0, 1.05, 0), [(.80, 0), (.92, 0), (.92, .05), (.80, .05)], (0, 1, 0), colour="steel", segs=28, closed=True)
        for i in range(9):                                                                  # burnt shell cases on the floor
            a, x = rnd.uniform(0, math.tau), (rnd.uniform(-.8, 1.4), rnd.uniform(-.6, .6))
            v.cyl(f"rack_case_{i}", (x[0], .68 + .09 * (i % 2), x[1]), (x[0] + .55 * math.cos(a), .70, x[1] + .55 * math.sin(a)), .065, colour="steel", segs=9)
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
        roof = self.jag([(-2.02, -.80), (-2.06, .02), (-1.55, .10), (-1.42, -.35), (-1.50, -.84)], .05, .11)      # the roof over the ammunition is made to blow out
        self.cut({"turret_bustle", "turret_body"}, v.prism(roof, lambda a, b: (a, 2.2, b), lambda a, b: (a, 2.7, b)))
        v.turned("ring_turret", (0, 1.545, 0), [(.89, 0), (1.06, 0), (1.06, .09), (.89, .09)], (0, 1, 0), "turret", "steel", 40, closed=True)
        v.box("breech", (.22, 2.00, 0), (.70, .34, .32), "gun", "steel", .02)
        v.cyl("breech_guard", (.0, 1.84, .22), (-.75, 1.84, .22), .025, "gun", "steel", 8)
        v.cyl("breech_guard_r", (.0, 1.84, -.22), (-.75, 1.84, -.22), .025, "gun", "steel", 8)
        skin = [Vector((-p.co.y, p.co.z, p.co.x)) for p in self.named("turret_bustle").data.vertices if p.co.z > 2.3]
        for i, (root, side, run, L, Wd, turn) in enumerate((((-1.75, 2.40, -.84), (1, 0, 0), (0, .2, 1), .42, .50, -118), ((-2.05, 2.40, -.35), (0, 0, 1), (1, .2, 0), .34, .48, -96), ((-1.75, 2.40, .05), (1, 0, 0), (0, .2, -1), .30, .36, -80), ((-1.45, 2.40, -.45), (0, 0, 1), (-1, .2, 0), .22, .32, -70))):
            self.flap(f"flap_{i}", root, side, run, L, Wd, -turn, skin, (0, 1, 0), "turret")
        rot = lambda deg, ax: Matrix.Rotation(math.radians(deg), 4, ax)                    # noqa: E731
        T = self.spec["turret"]["gunPivot"]
        H = v.bones
        self.shift(self.pick(r"commander_hatch(_arm|_grip)?$"), rot(118, "X"), H["hatch_commander"]["pos"])
        self.shift(self.pick(r"loader_hatch(_arm|_grip)?$"), rot(128, "X"), H["hatch_loader"]["pos"])
        self.shift(self.pick(r"mg_(cradle|receiver|jacket|barrel|brake)"), rot(-33, "X").inverted() @ rot(14, "Z"), H["mg_pitch"]["pos"])
        self.shift(self.pick(r"radar_mast"), rot(38, "Y"), (-2.08, 2.53, .46))
        gun = [o for o in v.parts if o.vertex_groups[0].name.startswith("gun")]
        self.shift(gun, rot(DROOP, "X"), (*T, 0))
        everything = [o for o in v.parts if TURRET.match(o.vertex_groups[0].name)]
        self.to_bone([o for o in everything if o not in gun and o.vertex_groups[0].name not in ("hatch_commander", "hatch_loader")], "turret")
        self.to_bone([o for o in v.parts if o.name.startswith("commander_")], "turret")
        self.to_bone(gun, "gun")
        self.wedge = Matrix.Rotation(math.radians(YAW), 4, "Z") @ Matrix.Translation(W(SHIFT, 0, 0)) @ Matrix.Translation(W(-1.06, 1.555, 0)) @ rot(TILT, "X") @ rot(1.5, "Y") @ Matrix.Translation(-W(-1.06, 1.545, 0))
        return everything

    def run(self):
        v = self.v
        self.strip(GONE)
        self.running_gear()
        self.hull()
        turret = self.turret()
        turret += [o for o in v.parts if o not in turret and o.vertex_groups[0].name in ("turret", "gun")]
        self.shift(self.pick(r"driver_hatch_"), Matrix.Rotation(math.radians(150), 4, "Y"), v.bones["hatch_driver"]["pos"])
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
        self.shift(turret, self.wedge)
        for o in track:
            self.shade(o)
        v.parts += track
        still = [o for o in v.parts if o.vertex_groups[0].name not in self.w["loose"]]
        self.pose = WS.settle(np.array([(-p.co.y, p.co.z, p.co.x) for o in still for p in o.data.vertices]), self.w["com"])
        n = len(v.parts)
        self.loose_track()
        for o in v.parts[n:]:
            self.shade(o)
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
