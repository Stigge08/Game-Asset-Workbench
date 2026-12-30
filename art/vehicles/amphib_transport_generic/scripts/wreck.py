"""Burnt-out amphibious transport: hit in the right side between the wheels, burnt from the engines to the bow, ramp fallen open.

The shared tools are in the template (wreck_lib.py). build_vehicle.py calls apply() just before the parts are joined when the spec has a `wreck` record.
Bones keep the intact transport's names and places. One displacement field moves every part, so plates, frames and pipes stay together.
"""
import math
import re

import numpy as np
from mathutils import Matrix, Vector, noise

import wreck_lib as WL
import wreck_settle as WS
from vehicle_lib import W
from wreck_lib import smooth

# What fire takes: glass, rubber, cloth, plastic, foam, light alloy trim; and small parts nobody misses.
GONE = [r".*glass.*", r"shield_frame.*", r".*_seal.*", r"strake_[lr]\d", r"strake_bolts.*", r"nose_fender.*", r"(seat_cushion|seat_back|seat_belt|seat_buckle).*", r"aerial_(spring_|tip_)?\d.*", r"mirror_(head|arm).*", r"wiper_.*", r"buoy.*", r"rope.*",
        r"nav_.*", r"lamp_(base|guard_leg|guard_mid).*", r"tail_lamp.*", r"search_lens", r"deck_grip.*", r"floor_(rib|drain).*", r"aid_box", r"fire_(band|valve).*", r"stow_latch.*", r"jerrycan_(cap|grip|strap).*", r"jerrycan_r.*", r"dash_panel", r"gauge.*", r"camera_.*", r"switch.*", r"steering_(rim|spoke|hub).*",
        r"lever.*", r"pedal_.*", r"radio.*", r"gunner_(strap|sling|step_rib).*", r"belt_box_grip.*", r"door_grab", r"fuse_box", r"driver_box_catch.*", r"engine_(dark|bolts).*", r"deck_hatch_bolts", r"side_plate_bolts.*", r"belly_.*", r"intake_(bar|dark).*", r"jet_[lr]_(flange_bolts|pin|vane|throat).*",
        r"wheel_\w\w_(carcass|lugs|valve|nuts|ring_bolts|cap)", r"leg_hose.*", r"(carrier|hub_motor)_bolts.*", r"strut_rail_foot.*", r"rail_foot.*", r"bench_foot.*", r"well_rail_stub.*", r"anchor_clamp", r"ramp_latch_pin.*", r"ramp_eye.*", r"turret_bolts",
        r"mg_(round|links|grip|carry|rivets|back_bolts|bolt_slot|buffer|can_(handle|rib|hinge|lid)|chute_mouth|trigger|sight_|cover_(latch|hinge)|tray_(link|arm)|feed|receiver_plate).*", r"mount_collar", r"shield_gusset.*"]
# What the hit in the right side takes along.
BLOWN = [r"liner_r1", r"side_spacer_r.*", r"rung_r[0-2]", r"rail_post_r0", r"bench_leg_r[12]", r"bench_arm_r[12]", r"stow_(box|lid)_r[01]", r"stow_lid_l1", r"kick_r", r"engine_louvre_l[258]", r"engine_louvre_r[1347]", r"exhaust_shield_r", r"exhaust_foot_r"]
BODYWORK = re.compile(r"body$|ramp$|shackle|jet_|carrier_|upright_|ram_|cover_r$|plate_r|turret$|mg_")
SHELLS = re.compile(r"hull_shell|cab_shell|ramp_plate|engine_cover|side_plate|well_floor|cab_floor|driver_floor|liner_|kick_|rail_[lr]$|well_rail|bench_(front|back)|strake_rail|arch_lip|shield_|dash$|driver_box$|skid_|inner_")
HIT = (0.36, 1.24, -1.50)                                                                # middle of the hole
GUN = Vector((-1.54, 2.90, 0.0))                                                         # middle of the gun ring


class Wreck(WL.Wreck):
    BODYWORK, SHELLS, WIRE = BODYWORK, SHELLS, ("cord_", "wire_")

    # ------------------------------------------------------------ displacement (vehicle space in, vehicle space out)
    def move(self, p, bone):
        w, q = self.w, Vector(p)
        if bone.startswith(("turret", "mg_")):                                           # ring, shields and gun go along with the sagging roof as one piece
            d = q - GUN
            if bone == "turret" and self.part.startswith("shield_"):
                d += noise.noise_vector(q * 4.0 + self.off) * .035 * smooth(d.y / .2)
            if bone.startswith("mg_"):                                                    # the gun has dropped on its trunnion and hangs askew
                at = Vector((-.96, 3.06, 0)) - GUN
                a, s = math.radians(11 if bone == "mg_pitch" else 0), math.radians(17)
                d = d - at
                d = Vector((d.x * math.cos(a) + d.y * math.sin(a), d.y * math.cos(a) - d.x * math.sin(a), d.z))
                d = Vector((d.x * math.cos(s) - d.z * math.sin(s), d.y, d.z * math.cos(s) + d.x * math.sin(s))) + at
            tip, lean = math.radians(3.0), math.radians(5.0)
            d = Vector((d.x * math.cos(tip) + d.y * math.sin(tip), d.y * math.cos(tip) - d.x * math.sin(tip), d.z))
            d = Vector((d.x, d.y * math.cos(lean) + d.z * math.sin(lean), d.z * math.cos(lean) - d.y * math.sin(lean)))
            return GUN + d - Vector((0, self.w["roofSag"] * .80, 0))
        f, u, l = p
        out = Vector(p)
        # heat warp: a slow wave and a quicker buckle, stronger high up and near the engines, the cab and the well
        hot = (0.35 + 0.65 * smooth((u - 0.8) / 1.0)) * (1 - 0.55 * smooth((f - 2.6) / 1.2))
        thin = 1.0 if re.match(r"rail_|well_rail|bench_|liner_|engine_|cab_|exhaust|side_plate|arch_lip", self.part) else 0.6
        out += noise.noise_vector(q * 1.1 + self.off) * w["warp"]["large"] * hot * 2 * thin
        out += noise.noise_vector(q * 4.0 - self.off) * w["warp"]["small"] * hot * 2 * thin
        if u > 2.02 and -2.35 < f < -.1 and abs(l) < 1.27:                                # the cab has sunk on its posts, the roof most of all
            sag = smooth((u - 2.10) / 0.70)
            bell = (0.35 + 0.65 * math.cos(min(1, abs((f + 1.40) / 1.0)) * math.pi / 2)) * (0.35 + 0.65 * math.cos(min(1, abs(l / 1.1)) * math.pi / 2))
            out.y -= w["roofSag"] * sag * bell + 0.05 * sag * (0.5 - 0.5 * l)
            out.x += 0.05 * sag * (0.6 - 0.4 * l)
            out.z -= math.copysign(0.045, l) * math.sin(math.pi * min(1, max(0, (u - 2.05) / .75))) * bell      # posts bow inwards
        if self.part.startswith("engine_") and u > 2.0:                                   # covers dish over the fire, slats droop
            for s in (1, -1):
                out.y -= (.10 if "louvre" in self.part or "bar" in self.part else .045) * max(0, 1 - abs(l - s * .68) / .42) * max(0, 1 - abs(f + 3.37) / .75)
        if u > 1.88 and l < -.9 and not bone.startswith("plate"):                              # the deck above the hit is pushed up
            out.y += .11 * math.exp(-((f - .36) / .42) ** 2) * smooth((-l - .9) / .5)
        # the hit: everything near it goes away from it
        d = q - Vector(w["blast"]["at"])
        a = w["blast"]["push"] * math.exp(-(d.length / w["blast"]["radius"]) ** 2)
        if a > 1e-4:
            out += d.normalized() * a
        if abs(l) < 1.05 and f > -.2 and u > 1.2 and not self.part.startswith("hull"):       # benches and rails hang between what still holds them
            out.y -= .045 * abs(math.sin(math.pi * (f + .1) / 1.4)) * (1.6 if l < 0 else 1)
        if bone == "plate_r1":                                                           # dished round the hole and torn off its front bolts
            r = math.hypot(f - HIT[0], u - HIT[1])
            out.z -= .13 * math.exp(-(r / .42) ** 2) + .20 * smooth((f + .06) / 1.08) ** 1.5 + .10 * smooth((f - .55) / .4) * smooth((1.25 - u) / .35)
            out.x -= .05 * smooth((f + .06) / 1.08)
        if bone == "plate_r0":                                                           # one corner folded over
            t = max(0, (f + .62) / .5 + (u - 1.28) / .42 - .55)
            out.z -= .16 * t ** 1.3
            out.x -= .07 * t ** 1.5
        if self.part.startswith("rail_") and u > 2.05:
            out.y -= (.10 if l > 0 else .02) * math.exp(-((f - (1.8 if l > 0 else 2.4)) / .55) ** 2)
            out.z += (.10 if l > 0 else -.12) * math.exp(-((f - (1.8 if l > 0 else .5)) / .6) ** 2) * smooth((u - 2.05) / .2)
        return out

    # ------------------------------------------------------------ helpers
    def named(self, name):
        return next(o for o in self.v.parts if o.name == name)

    def pick(self, pattern):
        return [o for o in self.v.parts if re.match(pattern, o.name)]

    def on(self, *bones):
        return [o for o in self.v.parts if o.vertex_groups[0].name in bones]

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

    @staticmethod
    def points(parts):
        return np.array([(-p.co.y, p.co.z, p.co.x) for o in parts for p in o.data.vertices])

    # ------------------------------------------------------------ the pass itself
    def hull(self):
        v, rnd = self.v, self.rnd
        room = lambda f0, f1, u0, u1, l0, l1: v.hull([(f, u, l) for f in (f0, f1) for u in (u0, u1) for l in (l0, l1)])      # noqa: E731
        self.cut({"hull_shell"}, room(-1.22, 1.12, .74, 1.90, -1.00, -1.555))                # the side is hollow
        hole = self.jag([(HIT[0] - .62 * math.cos(k * math.pi / 6) * (1.15 if 3 < k < 9 else 1), HIT[1] + (.36 if k > 6 else .50) * math.sin(k * math.pi / 6)) for k in range(12)], .075, .12)
        self.cut({"hull_shell"}, v.prism(hole, lambda a, b: (a, b, -1.45), lambda a, b: (a, b, -1.8)))
        inner = self.jag([(HIT[0] - .02 - .30 * math.cos(k * math.pi / 5), HIT[1] + .06 + .24 * math.sin(k * math.pi / 5)) for k in range(10)], .035, .10)
        self.cut({"hull_shell"}, v.prism(inner, lambda a, b: (a, b, -.80), lambda a, b: (a, b, -1.10)))      # and through into the well
        through = self.jag([(HIT[0] + .02 - (.36, .27, .40, .24, .35)[k % 5] * math.cos(k * math.pi / 5), HIT[1] + (.24, .33, .21, .36, .27)[k % 5] * math.sin(k * math.pi / 5)) for k in range(10)], .055, .075)
        self.cut({"side_plate_r1"}, v.prism(through, lambda a, b: (a, b, -1.5), lambda a, b: (a, b, -1.8)))
        self.cut({"rail_r"}, room(.02, .84, 2.0, 2.5, -1.4, -1.0))                          # the rail above it is torn off
        self.cut({"strake_rail_r2"}, v.prism(self.jag([(.12, 1.7), (.12, 2.0), (.58, 2.0), (.58, 1.7)], .05, .12), lambda a, b: (a, b, -1.4), lambda a, b: (a, b, -1.9)))
        v.zone = "int"
        for i, f in enumerate((-.80, -.25, .30, .85)):                                        # frames of the side, the ones in the middle blown short
            top, low = (1.90, 1.52 if i == 2 else .74)
            v.box(f"inner_frame_{i}", (f, (top + low) / 2, -1.505), (.05, top - low, .07), colour="steel", bevel=0)
        v.box("inner_frame_low", (.30, .86, -1.505), (.05, .24, .07), colour="steel", bevel=0, rot=(14, 0, 0))
        v.pipe("inner_pipe", [(-1.2, 1.66, -1.20), (-.3, 1.64, -1.20), (.05, 1.50, -1.28), (.18, 1.36, -1.40)], .028, colour="steel", segs=7)
        v.pipe("inner_pipe_b", [(1.1, 1.05, -1.20), (.75, 1.04, -1.22), (.60, .96, -1.34)], .028, colour="steel", segs=7)
        v.part("inner_tank", v.boolean(v.hull([(f, u, l) for f in (-1.10, -.02) for u, l in ((.80, -1.06), (.80, -1.42), (1.42, -1.06), (1.42, -1.42))]),
                                       [v.hull([(f, u, l) for f, u, l in ((-.42, 1.6, -1.6), (.3, 1.6, -1.6), (.3, .92, -1.6), (-.20, 1.0, -1.6), (-.35, 1.6, -1.12), (.3, 1.6, -1.12), (.3, .95, -1.12))])]), colour="dark", bevel=.012)      # burst fuel tank
        for s, k in ((1, "l"), (-1, "r")):                                                   # engine rooms under the covers
            self.cut({"hull_shell"}, room(-3.92, -2.84, 1.16, 1.93, s * .34, s * .925))
            self.cut({"hull_shell"}, room(-3.90, -2.86, 1.80, 2.10, s * .41, s * .915))
            v.box(f"engine_block_{k}", (-3.36, 1.36, s * .63), (.86, .38, .34), colour="dark", bevel=.02)
            v.box(f"engine_sump_{k}", (-3.36, 1.20, s * .63), (.70, .12, .26), colour="dark", bevel=.01)
            for q in (-1, 1):
                v.box(f"engine_head_{k}{q}", (-3.36, 1.61, s * .63 + q * .10), (.84, .12, .13), colour="steel", bevel=.012, rot=(q * 22, 0, 0))
                v.cyl(f"engine_pipe_{k}{q}", (-3.80, 1.56, s * .63 + q * .215), (-2.92, 1.60, s * .63 + q * .215), .035, colour="steel", segs=8)
                for i in range(4):
                    v.cyl(f"engine_stub_{k}{q}{i}", (-3.66 + i * .20, 1.62, s * .63 + q * .13), (-3.66 + i * .20, 1.585, s * .63 + q * .21), .024, colour="steel", segs=6)
            v.turned(f"engine_wheel_{k}", (-2.90, 1.42, s * .63), [(0, 0), (.13, 0), (.13, .03), (.10, .035), (0, .02)], (1, 0, 0), colour="steel", segs=16)
            for i in range(3):
                f = -3.7 + i * .30 + rnd.uniform(-.05, .05)
                v.pipe(f"wire_{k}{i}", [(f, 1.90, s * .90), (f + .05, 1.76, s * .84), (f + .02, 1.68, s * .78), (f + .10, 1.58, s * .80)], .010, colour="rubber", segs=3)
        v.zone = "ext"
        self.petals(hole)
        self.largest(self.named("hull_shell"))

    def petals(self, hole):
        """Torn skin bent out of the hole: every strip grows from a piece of its edge, runs to a point and curls its own way."""
        rnd, mid = self.rnd, Vector((HIT[0], HIT[1], 0))
        n, i, k = len(hole), 0, 0
        while i < n - 1:
            step = 1 if rnd.random() < .45 else 2
            a, b = Vector((*hole[i], 0)), Vector((*hole[min(i + step, n - 1)], 0))
            i += step + (1 if rnd.random() < .30 else 0)
            wide = (b - a).length
            if wide < .05:
                continue
            c = (a + b) / 2
            inward, along = (mid - c).normalized(), (b - a).normalized()
            turn, long, skew = math.radians(rnd.uniform(55, 150)), min(.42, wide * rnd.uniform(.9, 1.9)), rnd.uniform(-.35, .35)
            rows, p, h, m = [], c - inward * .012, -1.603, 5
            for j in range(m + 1):
                t = j / m
                w = wide / 2 * (1 - t ** 1.25) * (1 + rnd.uniform(-.18, .18) * (0 < j < m)) + .004
                side = along * w
                q = p + along * skew * long * t * t
                twist = rnd.uniform(-.018, .018) * t
                rows.append([(q - side, h - twist), (q + side, h + twist)])
                ang = turn * min(1, .25 + t)
                p = p + inward * math.cos(ang) * long / m
                h -= math.sin(ang) * long / m
            verts = [(x.x + e * inward.x * .003, x.y + e * inward.y * .003, l + e * .003) for r in rows for x, l in r for e in (-1, 1)]
            faces = []
            for j in range(m):
                o, u = 4 * j, 4 * j + 4
                faces += [[o, o + 2, u + 2, u], [o + 1, u + 1, u + 3, o + 3], [o, u, u + 1, o + 1], [o + 2, o + 3, u + 3, u + 2]]
            faces += [[0, 1, 3, 2], [4 * m, 4 * m + 2, 4 * m + 3, 4 * m + 1]]
            self.v.solid(f"flap_{k}", verts, faces, "body", "paint")
            k += 1

    def cords(self):
        """Steel cords left on the rims where the tyres burnt away."""
        w = self.spec["wheel"]
        for k, f, s in (("fl", w["front"], 1), ("fr", w["front"], -1), ("rl", w["rear"], 1), ("rr", w["rear"], -1)):
            pts = []                                                                     # one broken loop, slack at the bottom
            for i in range(15):
                a = math.radians(-125 + 17 * i) + ord(k[1])
                c = Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, ord(k[0]) + ord(k[1])))
                r = w["rimRadius"] + .012 + .035 * abs(noise.noise(c)) + (.05 if i == 14 else 0)
                pts.append((f + r * math.cos(a), w["radius"] + r * math.sin(a), s * (w["left"] + .02 + .07 * noise.noise(c * .8))))
            self.v.pipe(f"cord_{k}", pts, .008, f"wheel_{k}", "steel", 3)

    def run(self):
        v = self.v
        self.part = ""
        self.strip(GONE + BLOWN)
        self.hull()
        self.cords()
        for b, pat in (("cover_r", r"engine_(cover|louvre|bar)_r"), ("plate_r0", r"side_plate_r0"), ("plate_r1", r"side_plate_r1")):
            own = self.pick(pat)
            c = self.points(own[:1])
            v.bone(b, tuple(float(x) for x in (c.max(0) + c.min(0)) / 2))
            self.to_bone(own, b)
        self.bend(v.parts)
        self.shift(self.pick(r"search_"), Matrix.Rotation(math.radians(-24), 4, "Y") @ Matrix.Rotation(math.radians(14), 4, "X"), (.20, 2.0, 1.40))
        self.shift(self.pick(r"exhaust_r"), Matrix.Rotation(math.radians(-20), 4, "Y") @ Matrix.Rotation(math.radians(12), 4, "X"), (-2.66, 2.02, -1.15))
        for k, up in self.w["struts"].items():                                              # the oil is gone: the wheels have slid up into the hull
            self.shift(self.on(f"carrier_{k}", f"upright_{k}", f"wheel_{k}"), Matrix.Translation(W(0, up, 0)))
        self.open_ramp()
        self.number()
        cost = {}
        for o in v.parts:
            k = "_".join(o.name.split("_")[:2])
            cost[k] = cost.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
        print("[largest]", ", ".join(f"{k} {t}" for k, t in sorted(cost.items(), key=lambda x: -x[1])[:30]), flush=True)

    def open_ramp(self):
        """The ramp has fallen on the ground, its lift rods pulled out to where it lies."""
        v, w = self.v, self.w
        h = self.spec["ramp"]["hinge"]
        ramp, best = self.on("ramp"), 180
        q = self.points(ramp) - np.array([h[0], h[1], 0])
        turn = lambda q, deg: np.stack([q[:, 0] * math.cos(math.radians(deg)) + q[:, 1] * math.sin(math.radians(deg)), q[:, 1] * math.cos(math.radians(deg)) - q[:, 0] * math.sin(math.radians(deg)), q[:, 2]], 1)      # noqa: E731
        away = [*w["loose"], *(c for cs in w["carries"].values() for c in cs)]
        for name, gone in (("whole", []), ("partsGone", away)):
            drop, p, r = WS.settle(self.points([o for o in v.parts if o not in ramp and o.vertex_groups[0].name not in gone]), w["com"])
            for deg in np.arange(100, 0, -.25):
                g = (turn(q, deg) + np.array([h[0], h[1], 0])) @ WS.rot(p, r).T
                if g[:, 1].min() - drop > -.012:
                    break
            print(f"[ramp] {name}: down {deg:.2f} deg, drop {drop:.3f} pitch {math.degrees(p):.2f} roll {math.degrees(r):.2f}", flush=True)
            best = min(best, deg)
        M = Matrix.Rotation(math.radians(best), 4, "X")
        probe = M @ W(1, 0, 0)
        if probe.z > 0:
            M = M.inverted()
        self.shift(ramp, M, (h[0], h[1], 0))
        for k in "lr":
            a, b = W(*v.bones[f"ram_{k}"]["pos"]), W(*v.bones[f"ram_rod_{k}"]["pos"])
            hinge = W(h[0], h[1], 0)
            c = hinge + M @ (b - hinge)
            R = (b - a).normalized().rotation_difference((c - a).normalized()).to_matrix().to_4x4()
            for o in self.on(f"ram_{k}"):
                o.data.transform(Matrix.Translation(a) @ R @ Matrix.Translation(-a))
            for o in self.on(f"ram_rod_{k}"):
                o.data.transform(Matrix.Translation(c) @ R @ Matrix.Translation(-b))


def apply(v, spec):
    Wreck(v, spec).run()


manifest = WL.manifest
