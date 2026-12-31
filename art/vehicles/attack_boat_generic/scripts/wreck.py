"""Burnt-out attack boat: hit in the right side under the wheelhouse, burnt from the engines to the turret, sunk or run aground on its left side.

The shared tools are in the template (wreck_lib.py). build_vehicle.py calls apply() just before the parts are joined when the spec has a `wreck` record.
Bones keep the intact boat's names and places. One displacement field moves every part, so plates, frames and pipes stay together.
"""
import math
import re

from mathutils import Matrix, Vector, noise

import house
import hull
import wreck_lib as WL
from wreck_lib import smooth

# What fire takes: glass, rubber, cloth, plastic, foam, light alloy trim; and small parts nobody misses.
GONE = [r".*glass.*", r"shield_frame.*", r"strake_[lr]", r"(stem|platform)_fender", r"raft_([lr]|band.*|release.*)", r"buoy.*", r"rope.*", r"aerial_(spring_|tip_)?\d.*", r"wiper_.*", r"nav_lamp.*", r"tail_lamp.*", r"search_[lr]_lens", r"(deck|platform)_grip.*",
        r"mast_lamp.*", r"radar_(cable|face|rib|foot_bolts).*", r"sat_dome", r"(seat_cushion|seat_back|seat_belt).*", r"steering_(rim|spoke|hub).*", r"gauge.*", r"switch.*", r"dash_panel", r"throttle_.*", r"pedal_.*", r"yoke_(grip|trigger|bar|head).*", r"radio_(?!locker).*", r"screen_.*",
        r"locker_catch.*", r"gunner_(strap|sling|step_rib).*", r"door_(step_grip|handle_in|dog.*|core)", r"fire_bottle_band.*", r"anchor_(line|chock.*)", r".*bolts.*", r"sight_(lens.*|mouth)", r"exhaust_dark.*", r"engine_dark.*", r"scoop_(slat|mouth).*", r"vent_slat.*", r"intake_(bar|dark).*",
        r"gun_(brake_slot|sleeve_band).*", r"ammo_(grip|hinge).*", r"rear_box_latch.*", r"cleat_r1.*", r"jet_[lr]_(pin|vane|throat|ram).*", r"ladder.*", r"filler_.*", r"deck_hatch_grip", r"house_rail_r", r"house_rail_post_r.*",
        r"mg_(round|links|grip|carry|rivets|back_bolts|bolt_slot|buffer|can_(handle|rib|hinge|lid)|chute_mouth|trigger|sight_|cover_(latch|hinge)|tray_(link|arm)|feed|receiver_plate).*", r"mount_collar", r"shield_gusset.*"]
BLOWN = [r"engine_louvre_l[1479]", r"engine_louvre_l10", r"engine_louvre_r[0358]", r"locker_0", r"wall_front_r"]
BODYWORK = re.compile(r"body$|jet_|cover$|plate_r|turret$|gun$|barrel_|sight_|mg_|door_|radar")
SHELLS = re.compile(r"hull_shell|house_shell|house_skirt|engine_cover|side_plate|wall_|front_plate|cab_floor|crew_|strake_rail|chine_rail|toe_rail|platform$|gunhouse$|door_panel|dash$|plinth$|gun_barrel|mast_|rail_(top|mid)|inner_wall")
HIT = (-1.18, .53)                                                                       # middle of the hole: fwd, up
RING, PIVOT, ROOF = Vector((2.75, 1.62, 0)), Vector((3.60, 1.92, 0)), Vector((-1.55, 2.86, 0))
MAST = Vector((-2.90, 2.18, 0))
TURRET = ("turret", "gun", "barrel_", "sight_")


def turn(d, pitch=0.0, yaw=0.0, lean=0.0):
    """Degrees: + nose down, + to the left, + leaning right."""
    p, y, r = (math.radians(a) for a in (pitch, yaw, lean))
    d = Vector((d.x * math.cos(p) + d.y * math.sin(p), d.y * math.cos(p) - d.x * math.sin(p), d.z))
    d = Vector((d.x * math.cos(y) - d.z * math.sin(y), d.y, d.z * math.cos(y) + d.x * math.sin(y)))
    return Vector((d.x, d.y * math.cos(r) + d.z * math.sin(r), d.z * math.cos(r) - d.y * math.sin(r)))


class Wreck(WL.Wreck):
    BODYWORK, SHELLS, WIRE = BODYWORK, SHELLS, ("wire_",)

    # ------------------------------------------------------------ displacement (vehicle space in, vehicle space out)
    def move(self, p, bone):
        w, q = self.w, Vector(p)
        rough = noise.noise_vector(q * 1.1 + self.off) * w["warp"]["large"] * 2, noise.noise_vector(q * 4.0 - self.off) * w["warp"]["small"] * 2
        if bone.startswith(TURRET):                                                       # knocked off its ring: turned, tipped, guns hanging
            if bone.startswith(("gun", "barrel_")):
                d = q - PIVOT
                if bone.startswith("barrel_"):
                    t = max(0, d.x - 1.1) / 2.4                                           # the heat has bent the barrels, one more than the other
                    d += Vector((0, -.34, .16)) * t ** 2 if bone == "barrel_l" else Vector((0, -.12, -.03)) * t ** 2
                q = PIVOT + turn(d, pitch=6.5)
            else:
                q = q + rough[0] * .6 + rough[1] * .6
            return RING + turn(q - RING, w["turret"]["pitch"], w["turret"]["yaw"], w["turret"]["lean"]) + Vector((0, w["turret"]["lift"], 0))
        if bone.startswith("mg_"):                                                        # ring, shields and gun go along with the sagging roof as one piece
            d = q - ROOF
            if self.part.startswith("shield_"):
                d += noise.noise_vector(q * 4.0 + self.off) * .035 * smooth(d.y / .2)
            if bone != "mg_ring":                                                         # the gun has dropped on its trunnion and hangs askew
                at = Vector((.59, .205, 0))
                d = at + turn(d - at, 11 if bone == "mg_pitch" else 0, 17)
            return ROOF + turn(d, 3, 0, 5) - Vector((0, w["roofSag"] * .80, 0))
        f, u, l = p
        out = Vector(p)
        if self.part.startswith(("mast_", "radar_")):                       # the mast leans aft and to the left
            h = u - MAST.y
            k = smooth(h / .55)
            if h > 0:
                out = MAST + turn(q - MAST, -w["mast"]["aft"] * k, 0, -w["mast"]["left"] * k)
            return out + rough[0] * .5 * (1 - k)
        # heat warp: a slow wave and a quicker buckle, strongest amidships and high up, least at the bow and under water
        hot = (.30 + .70 * smooth((u - .2) / 1.0)) * (1 - .75 * smooth((f - 3.4) / 1.8))
        thin = 1.0 if re.match(r"rail_|engine_|house_|side_plate|door_|platform|toe_|strake_|wall_|cab_|crew_", self.part) else .65
        out += (rough[0] + rough[1]) * hot * thin
        if u > 2.0 and -3.2 < f < .95 and abs(l) < 1.5:                                   # the wheelhouse has sunk on its posts, the roof most of all
            sag = smooth((u - 2.05) / .75)
            bell = (.30 + .70 * math.cos(min(1, abs((f + 1.40) / 1.5)) * math.pi / 2)) * (.35 + .65 * math.cos(min(1, abs(l / 1.15)) * math.pi / 2))
            out.y -= w["roofSag"] * sag * bell + .06 * sag * (.5 - .5 * l)
            out.x += .06 * sag * (.6 - .4 * l)
            out.z -= math.copysign(.055, l) * math.sin(math.pi * min(1, max(0, (u - 2.0) / .8))) * bell      # posts bow inwards
        if bone == "cover":                                                               # blown up from below, slats bent
            r = Vector(((f + 5.17) / .75, 0, l / 1.1))
            out.y += .13 * max(0, 1 - r.length_squared) + (.06 * noise.noise(q * 3 + self.off) if "louvre" in self.part or "bar" in self.part else 0)
            out.y += .10 * smooth((l - .5) / .6) * smooth((f + 5.2) / .7)                    # one corner torn up
        if u > .95 and l < -1.36 and bone == "body" and u < 1.35:                         # the side deck above the hit is pushed up
            out.y += .13 * math.exp(-((f - HIT[0]) / .50) ** 2) * smooth((-l - 1.36) / .35)
        d = q - Vector(w["blast"]["at"])                                                  # everything near the hit goes away from it
        a = w["blast"]["push"] * math.exp(-(d.length / w["blast"]["radius"]) ** 2)
        if a > 1e-4:
            out += d.normalized() * a
        if bone == "plate_r1":                                                            # dished round the hole and torn off its front bolts
            r = math.hypot(f - HIT[0], u - HIT[1])
            out.z -= .10 * math.exp(-(r / .40) ** 2) + .16 * smooth((f + 1.65) / .9) ** 1.5
        if bone == "plate_r2":                                                            # one corner folded over
            t = max(0, (-.10 - f) / .5 + (u - .5) / .4 - .5)
            out.z -= .13 * t ** 1.3
            out.x += .06 * t ** 1.5
        if bone == "door_rear":                                                           # buckled across its middle
            out.x -= .09 * math.cos(math.pi * (u - 1.92) / 1.45) * (1 - .5 * l)
        if self.part.startswith(("rail_", "stern_hold")) and u > 1.3:
            s = 1 if l > 0 else -1
            out.y -= (.13 if s < 0 else .06) * math.exp(-((f + (4.1 if s < 0 else 5.0)) / .5) ** 2) * smooth((u - 1.2) / .4)
            out.z += s * (.16 if s < 0 else -.10) * math.exp(-((f + 4.5) / .7) ** 2) * smooth((u - 1.2) / .5)
        return out

    # ------------------------------------------------------------ what is torn open, and what shows inside
    def side(self):
        """Tanks and frames behind the right side."""
        v, S = self.v, self.S
        skin = lambda f, u, d: (f, u, -(S.side(f, u) + d))                                  # noqa: E731
        self.cut({"hull_shell"}, v.hull([p for f in (-2.35, .15) for u in (.06, .94) for p in ((f, u, -1.22), skin(f, min(u, .80), -.05)[:1] + (u,) + skin(f, min(u, .80), -.05)[2:])]))
        hole = self.jag([(HIT[0] - .80 * math.cos(k * math.pi / 6) * (1.15 if 3 < k < 9 else 1), HIT[1] + (.40 if k > 6 else .33) * math.sin(k * math.pi / 6)) for k in range(12)], .08, .14)
        self.cut({"hull_shell", "side_plate_r0", "side_plate_r2"}, v.prism(hole, lambda a, b: (a, b, -1.40), lambda a, b: (a, b, -2.2)))
        through = self.jag([(HIT[0] + .02 - (.34, .27, .38, .24, .35)[k % 5] * math.cos(k * math.pi / 5), HIT[1] + (.18, .20, .16, .21, .19)[k % 5] * math.sin(k * math.pi / 5)) for k in range(10)], .045, .075)
        self.cut({"side_plate_r1"}, v.prism(through, lambda a, b: (a, b, -1.5), lambda a, b: (a, b, -2.2)))
        inner = self.jag([(HIT[0] + .05 - .28 * math.cos(k * math.pi / 5), 1.07 + .14 * math.sin(k * math.pi / 5)) for k in range(10)], .03, .09)
        self.cut({"hull_shell"}, v.prism(inner, lambda a, b: (a, b, -1.05), lambda a, b: (a, b - .12, -1.30)))      # and through into the cabin
        v.zone = "int"
        for i, f in enumerate((-2.15, -1.60, -1.02, -.30)):                                 # frames of the side, the ones in the middle blown short
            top, low = .93, .66 if i == 2 else .52 if i == 1 else .07
            v.part(f"inner_frame_{i}", v.hull([(f + a, u, skin(f, min(u, .8), -d)[2]) for a in (-.025, .025) for u in (low, top) for d in (.06, .14)]), colour="steel", bevel=0)
        v.box("inner_frame_low", (-1.08, .18, -(S.side(-1, .2) - .10)), (.05, .24, .07), colour="steel", bevel=0, rot=(14, 0, 0))
        v.pipe("inner_pipe", [(-2.3, .80, -1.45), (-1.8, .79, -1.45), (-1.45, .66, -1.54), (-1.32, .52, -1.66)], .028, colour="steel", segs=7)
        v.pipe("inner_pipe_b", [(.1, .30, -1.45), (-.5, .29, -1.47), (-.72, .20, -1.60)], .028, colour="steel", segs=7)
        v.part("inner_tank", v.boolean(v.hull([(f, u, l) for f in (-2.25, -1.05) for u in (.10, .62) for l in (-1.24, -1.54)]), [v.hull([(f, u, l) for f, u, l in ((-1.5, .8, -1.7), (-.8, .8, -1.7), (-.8, .22, -1.7), (-1.3, .30, -1.7), (-1.42, .8, -1.32), (-.8, .8, -1.32), (-.8, .28, -1.32))])]), colour="dark", bevel=.012)
        for i, f in enumerate((-1.62, -1.30, -.86, -.62)):
            v.pipe(f"wire_s{i}", [(f, .95, -1.55), (f + .04, .78, -1.60), (f - .02, .62, -1.58), (f + .07, .50, -1.66)], .010, colour="rubber", segs=3)
        v.zone = "ext"
        self.petals(hole, skin, .50)
        self.cut({"strake_rail_r"}, v.prism(self.jag([(HIT[0] - .55, .8), (HIT[0] - .45, 1.2), (HIT[0] + .50, 1.2), (HIT[0] + .60, .8)], .06, .14), lambda a, b: (a, b, -1.6), lambda a, b: (a, b, -2.3)))
        # a second hit, through the wall of the wheelhouse
        wall = lambda f, u, d: (f, u, -(house.outline(S.ROOF, u)[2] + d))                   # noqa: E731
        shot = self.jag([(-2.12 - .36 * math.cos(k * math.pi / 5), 1.68 + .30 * math.sin(k * math.pi / 5)) for k in range(10)], .06, .12)
        self.cut({"house_shell", "wall_plate_r"}, v.prism(shot, lambda a, b: (a, b, -1.1), lambda a, b: (a, b, -1.7)))
        self.petals(shot, wall, .34, "flap_house")

    def engines(self):
        """Two engine rooms under the cover."""
        v, rnd = self.v, self.rnd
        v.zone = "int"
        D = self.S.deck(-5.2)
        for s, k in ((1, "l"), (-1, "r")):
            room = lambda f0, f1, u0, u1, l0, l1, s=s: v.hull([(f, u, s * l) for f in (f0, f1) for u in (u0, u1) for l in (l0, l1)])      # noqa: E731
            self.cut({"hull_shell"}, room(-5.80, -4.54, .02, D - .05, .08, 1.06))
            self.cut({"hull_shell"}, room(-5.74, -4.60, .80, 1.60, .12, 1.00))
            c = s * .57
            v.box(f"engine_block_{k}", (-5.16, .38, c), (.96, .42, .38), colour="dark", bevel=.02)
            v.box(f"engine_sump_{k}", (-5.16, .12, c), (.78, .14, .28), colour="dark", bevel=.01)
            for q in (-1, 1):
                v.box(f"engine_head_{k}{q}", (-5.16, .66, c + q * .12), (.94, .14, .15), colour="steel", bevel=.012, rot=(q * 22, 0, 0))
                v.cyl(f"engine_pipe_{k}{q}", (-5.64, .60, c + q * .25), (-4.68, .64, c + q * .25), .038, colour="steel", segs=8)
                for i in range(4):
                    v.cyl(f"engine_stub_{k}{q}{i}", (-5.50 + i * .22, .67, c + q * .15), (-5.50 + i * .22, .63, c + q * .24), .026, colour="steel", segs=6)
            v.turned(f"engine_wheel_{k}", (-4.66, .42, c), [(0, 0), (.15, 0), (.15, .03), (.11, .035), (0, .02)], (1, 0, 0), colour="steel", segs=16)
            v.cyl(f"engine_air_{k}", (-5.42, .84, c - .05), (-4.95, .80, c + .06), .085, colour="dark", segs=12)
            for i in range(3):
                f = -5.6 + i * .34 + rnd.uniform(-.05, .05)
                v.pipe(f"wire_{k}{i}", [(f, D - .04, s * 1.0), (f + .05, .92, s * .95), (f + .02, .80, s * .88), (f + .10, .68, s * .90)], .010, colour="rubber", segs=3)
        v.zone = "ext"

    def well(self):
        """The round hole the turret stood in, with what is left of its ammunition."""
        v, rnd = self.v, self.rnd
        self.cut({"hull_shell"}, v.drum((RING.x, 0), .84, .52, 1.9, 32))
        self.cut({"plinth"}, v.drum((RING.x, 0), .84, .52, 1.9, 32))
        v.zone = "int"
        v.turned("inner_wall_ring", (RING.x, 1.36, 0), [(.842, 0), (.842, .10), (.76, .10), (.76, 0)], (0, 1, 0), colour="steel", segs=28, closed=True)
        for i, (f, l, yaw) in enumerate(((-.34, .30, 12), (.30, .36, -24), (.02, -.38, 38))):
            v.box(f"inner_ammo_{i}", (RING.x + f, .665, l), (.46, .28, .22), colour="dark", bevel=.01, rot=(0, 0, yaw))
        for i in range(7):                                                                 # burst cases
            a, r, t = rnd.uniform(0, 6.28), rnd.uniform(.2, .68), rnd.uniform(0, 3.14)
            c = Vector((RING.x + r * math.cos(a), .555 if i % 2 else .83, r * math.sin(a) * (1 if i % 2 else .5)))
            d = Vector((math.cos(t), 0, math.sin(t))) * .10
            v.cyl(f"inner_case_{i}", tuple(c - d), tuple(c + d), .024, colour="steel", segs=7)
        v.cyl("inner_post", (RING.x + .05, .52, .05), (RING.x + .16, 1.28, -.05), .07, colour="steel", segs=10)
        v.zone = "ext"

    def run(self):
        v = self.v
        self.S, self.part = hull.Shape(self.spec), ""
        self.strip(GONE + BLOWN)
        self.side()
        self.engines()
        self.well()
        self.largest(self.named("hull_shell"))
        self.split("cover", self.pick(r"engine_(cover|louvre|bar|grip)"))
        self.split("plate_r1", self.pick("side_plate_r1"))
        self.split("plate_r2", self.pick("side_plate_r2"))
        self.bend(v.parts)
        self.shift(self.pick(r"search_r"), Matrix.Rotation(math.radians(38), 4, "X") @ Matrix.Rotation(math.radians(14), 4, "Y"), (-1.945, 2.50, -1.30))
        self.number()
        cost = {}
        for o in v.parts:
            k = "_".join(o.name.split("_")[:2])
            cost[k] = cost.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
        print("[largest]", ", ".join(f"{k} {t}" for k, t in sorted(cost.items(), key=lambda x: -x[1])[:30]), flush=True)


def apply(v, spec):
    Wreck(v, spec).run()


manifest = WL.manifest
