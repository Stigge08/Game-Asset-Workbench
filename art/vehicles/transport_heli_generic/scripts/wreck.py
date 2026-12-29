"""Burnt-out transport helicopter: came down hard on its belly, hold burnt open on the right, tail with the rear rotor broken off.

The shared tools are in the template (wreck_lib.py). build_vehicle.py calls apply() just before the parts are joined when
the spec has a `wreck` record. Bones keep the intact helicopter's names and places. Points are (fwd, up, left).
"""
import math
import re

import numpy as np
from mathutils import Matrix, Vector, noise

import hull as HU
import vehicle_lib as VL
import wreck_lib as WL
import wreck_settle as WS
from vehicle_lib import W, rounded
from wreck_lib import smooth

# What fire and the landing take: glass, rubber, cloth, linings, lamps, and small parts nobody misses.
GONE = [r"windscreen_.*", r"window_.*", r"door_(glass|seal|inside|handle)_.*", r"wiper.*", r"mirror.*", r"nav_.*", r"aerial.*", r"pilot_door_.*", r"step_.*", r"landing_lamp", r"nose_.*", r"wheel_nose_.*", r"wheel_\w+_(tyre|rim)", r"flare_.*",
        r"rope_(collar|eye)_.*", r"ramp_(lamp|switch|stop).*", r"ceiling", r"lining_.*", r"duct_.*", r"cable_.*", r"bulkhead_.*", r"seat_(back|pan|belt)_[lr].*", r"seat_frame_r[124]", r"hold_lamp.*", r"side_lamp.*", r"hand_rail_.*", r"extinguisher.*", r"aid_.*", r"floor_(lane|ring)_.*",
        r"gun_(grip|belt|sight|box|gas|flash|window).*", r"gun_post_front.*", r"cab_(back|back_r|belt|seat_(pan|back|head)).*", r"stick_.*", r"lever_.*", r"pedal_.*", r"screen_.*", r"dash_.*", r"console_panel.*", r"throttle.*", r"overhead.*",
        r"rotor_\w+_(disc|horn_\d|link_\d)", r"engine_(hot|louvre).*"]
TAIL = re.compile(r"hull_tail|rear_pylon|engine_|flare_|rotor_rear_|tail_")
BREAK = -4.95                                                                            # where the hull broke, just behind the ramp hinge
HUB = (5.1, 4.55)
CREASES = (((1.3, .30), (3.1, .60)), ((2.6, .9),), ((2.2, .9),), ((2.1, .70), (4.3, .22)))  # per blade: metres from the start, share of the bend
FLOOR = 0.42                                                                             # the underside


def fold(x, w):
    """A sharp crease: 1 on the line, 0 from w on."""
    return max(0.0, 1 - abs(x) / w)


class Wreck(WL.Wreck):
    BODYWORK = re.compile(r"body$|door_|ramp$|rotor_|gun_")
    SHELLS = re.compile(r"hull_|front_pylon|rear_pylon|engine_[lr]$|sponson|door_panel|ramp_skin|rotor_front_blade_\d|flap_")
    WIRE = ("wire_",)

    # ------------------------------------------------------------ displacement (vehicle space in, vehicle space out)
    def move(self, p, bone):
        f, u, l = p
        w, n, q = self.w, self.part, Vector(p)
        if bone.startswith("rotor_front_blade_"):
            return self.blade(p, int(bone[-1]) - 1)
        if n.startswith("rotor_front_stub"):                                             # bends as one with the blade that broke off it
            return self.blade(p, int(n[-1]))
        if n.startswith("rotor_front_"):                                                 # the whole head leans over with its pylon
            return self.lean @ q
        out = Vector(p)
        hot = 0.4 + 0.6 * math.exp(-((f + 2.2) / 2.6) ** 2)                               # heat warp: a slow wave and a quicker buckle
        out += noise.noise_vector(q * 0.8 + self.off) * w["warp"]["large"] * hot * 2
        out += noise.noise_vector(q * 3.0 - self.off) * w["warp"]["small"] * hot * 2
        if bone.startswith("door_"):                                                     # the doors are wrung out of shape
            m = self.v.bones[bone]["pos"]
            out.z += 0.13 * (f - m[0]) * (u - 1.6) + 0.06 * math.sin(f * 3.4)
            return out
        if bone == "ramp":
            out += Vector((.69, .72, 0)) * (0.42 * max(0.0, (-f - 5.0) * .75 + l * .66 - 1.05) - 0.10 * fold(-f - 5.7 + .3 * l, .45))      # one corner folded up, a dent across
            return self.fall @ out
        if TAIL.match(n):
            if n.startswith("rotor_rear_blade"):
                k = int(n[-1])                                                           # two of them snapped and hang
                out.y -= (0.02, 1.0, 0.05, 0.75)[k] * max(0.0, math.hypot(f + 7.9, l) - (.9, 1.66, .9, 1.66)[k])
            if n.startswith("rear_pylon") or n.startswith("rotor_rear"):                 # the pylon leans a little in its foot
                out.z += 0.10 * max(0.0, u - 3.2)
            if u < 2.6 and n.startswith("hull_tail"):                                    # its thin side walls folded where they met the ground
                out.z += math.copysign(0.20 * smooth((2.3 - u) / 1.3), l) * (1 if l > 0 else .55)
                out.y += 0.16 * smooth((1.9 - u) / 1.1)
            if n.endswith("_r") and n.startswith("engine"):                              # the right engine hangs from its mounts
                out += Vector((-0.05, -0.20 - 0.10 * (f + 6.6), -0.10 - 0.05 * (f + 6.6)))
            return self.askew @ out
        low = 1 - smooth((u - 0.42) / 0.30)                                              # belly crushed flat, the sides bulge over it
        out.y += low * (0.05 + 0.03 * noise.noise(q * 1.7 + self.off))
        out.y += (0.085 * max(0.0, f - 2.4) + 0.075 * max(0.0, -f - 2.0))                 # the keel broke over the middle: nose and rear end stand clear of the ground
        out.y -= 0.075 * l * (1 - 0.6 * smooth((u - 0.6) / 1.2))                          # the right side took the blow: it settles leaning that way
        bulge = max(0.0, noise.noise(Vector((f * 1.5, 0.3, 7.0 if l > 0 else 2.0)) + self.off))
        out.z += math.copysign(0.05 + 0.26 * bulge, l) * math.exp(-((u - 0.80) / 0.26) ** 2) * min(1, abs(l) / 0.9)
        wall = min(1.0, max(0.0, (abs(l) - 0.7) / 0.5)) * smooth((u - 0.7) / 0.4)
        if n.startswith(("hull", "front_pylon", "rib", "frame", "gun_", "sponson", "door_", "rope", "cab_floor")):
            tilt = f + (0.40 if l > 0 else -0.35) * (u - 1.6)
            dent = 0.24 * fold(tilt - 2.92, .42) + 0.20 * fold(tilt - 5.10, .45) + 0.16 * fold(tilt + .75, .45) * (l > 0)
            out.z -= math.copysign(dent * wall, l)                                       # the side walls buckled between the openings
            out.y -= smooth((u - 2.3) / 0.5) * (0.17 * fold(f - 1.6 - .25 * l, .55) + 0.15 * fold(f - 4.0, .75) * wall)      # creases over the roof, the window heads sag
            out.x += 0.17 * (u - 0.7) * math.exp(-((f - 1.2) / 1.5) ** 2) * (1 if l > 0 else .35)      # the door frames are out of square
        if n == "sponson_l":
            out += Vector((0, -0.10, -0.30)) * fold(f + 3.45 + .4 * (u - .9), .55)
        # the roof slumps into the burnt hold, the walls follow it inwards at the top
        sag = math.exp(-((f + 1.9) / 1.55) ** 2)
        out.y -= 0.62 * smooth((u - 1.95) / 0.95) * sag * (1 - 0.25 * smooth(l / 1.2))
        out.z -= l * 0.09 * smooth((u - 1.7) / 1.0) * sag
        out.y -= 0.12 * smooth((u - 2.2) / 0.8) * smooth((-f - 3.4) / 1.4)
        if u > 2.75 and f > 2.5:                                                         # the front pylon leans with the rotor
            out += (self.lean @ q - q) * smooth((u - 2.75) / 0.45)
        cab = smooth((f - 4.9) / 0.8) * (1 - smooth((f - 7.2) / .6)) * smooth((u - 1.7) / 0.9)
        out += Vector((0.05, -0.13 - 0.10 * max(0, -l), -0.05)) * cab                     # cockpit roof presses down on its window posts
        nose = smooth((f - 6.9) / 0.9)                                                   # nose pushed in and up
        out += Vector((-0.50 * nose * (1 + .5 * noise.noise(q * 2.1)) + 0.30 * nose * fold(u - 1.15 - .25 * l, .32), 0.16 * nose, 0.10 * nose))
        out.y += 0.16 * fold(f - 6.75 - .2 * l, .4) * (1 - smooth((u - .55) / .5))        # and a crease across the chin
        d = q - Vector(w["blast"]["at"])                                                 # the blast throws everything near it outwards
        a = w["blast"]["push"] * math.exp(-(d.length / w["blast"]["radius"]) ** 2)
        if a > 1e-4 and n != "floor":
            out += d.normalized() * a
        return out

    def blade(self, p, i):
        """Blades sag like wet cardboard: a curve down from the root, and what reaches the ground lies along it."""
        a = math.radians(45 + 90 * i)
        d, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        q = Vector(p) - Vector((HUB[0], HUB[1], 0))
        r, w, h = q.dot(d), q.dot(t), q.y
        path = self.paths[i]
        k = min(len(path) - 2, max(0, int((r - 0.50) / 0.1)))
        (P0, f0), (P1, f1) = path[k], path[k + 1]
        x = (r - 0.50) / 0.1 - k
        P, phi = P0.lerp(P1, x), f0 + (f1 - f0) * min(1, max(0, x))
        n = self.head[i]
        ahead, side = Vector((math.cos(n), 0, math.sin(n))), Vector((-math.sin(n), 0, math.cos(n)))
        up = Vector((0, 1, 0)) * math.cos(phi) - ahead * math.sin(phi)
        tw = math.radians((16, -18, 20, -14)[i]) * smooth((r - 1.2) / 3.0) * (1 - 0.8 * smooth((r - 5.4) / 0.8))
        side, up = side * math.cos(tw) + up * math.sin(tw), up * math.cos(tw) - side * math.sin(tw)
        x = P + side * w + up * h
        drop, pt, rl = self.pose                                                         # back to the axes the package is stored in
        return Vector((WS.rot(pt, rl).T @ np.array([x.x, x.y + drop, x.z])).tolist())

    def lay_blades(self):
        """Centre lines of the front blades in the settled wreck: (point, angle above level) every 10 cm from the root."""
        drop, p, r = self.pose
        M = WS.rot(p, r)
        self.paths, self.head = [], []
        for i in range(4):
            a = math.radians(45 + 90 * i)
            c, o = (Vector((M @ np.array((self.lean @ Vector((HUB[0] + math.cos(a) * R, HUB[1], math.sin(a) * R)))[:]) - np.array([0, drop, 0])).tolist()) for R in (0.50, 0.0))
            e = (c - o).normalized()
            head, phi0 = math.atan2(e.z, e.x), math.asin(e.y)

            def line(K, floor):
                P, phi, out = c.copy(), phi0, []
                for j in range(70):
                    s = 0.1 * j
                    want = phi0 - K * (0.08 * smooth(s / 5.5) + sum(k * smooth((s - at) / 0.14 + 0.5) for at, k in CREASES[i]))        # stiff between sharp creases
                    if floor and P.y < 0.34:                                             # near the ground it turns level and lies down
                        want = max(want, -math.asin(min(1, max(0, (P.y - 0.030) / 0.36))))
                    phi = want
                    out.append((P.copy(), phi))
                    P = P + Vector((math.cos(phi) * math.cos(head), math.sin(phi), math.cos(phi) * math.sin(head))) * 0.1
                return out
            if i in (0, 3):
                lo, hi = 0.0, 1.55
                for _ in range(30):                                                     # bend until the outer part reaches down
                    K = (lo + hi) / 2
                    lo, hi = (K, hi) if line(K, False)[49][0].y > 0.1 else (lo, K)
                self.paths.append(line(K, True))
            else:
                self.paths.append(line((0, 0.50, 0.34, 0)[i], False))
            self.head.append(head)

    # ------------------------------------------------------------ helpers
    def named(self, name):
        return next(o for o in self.v.parts if o.name == name)

    def jag(self, pts, amp, step=0.09):
        """Tears of very different length: mostly small, now and then a long one."""
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            a, b = Vector(a), Vector(b)
            n = max(1, round((b - a).length / step))
            nrm = Vector((-(b - a).y, (b - a).x)).normalized()
            for i in range(n):
                k = self.rnd.choice((-1, 1)) * amp * (0.15 + 2.1 * self.rnd.random() ** 3) if i else 0
                out.append(tuple(a + (b - a) * (i + (self.rnd.uniform(-.38, .38) if i else 0)) / n + nrm * k))
        return out

    def side_cut(self, names, poly, s, amp=0.05, step=0.12, deep=1.05, far=1.75):
        """Ragged hole through a side: poly in (fwd, up)."""
        self.cut(names, self.v.prism(self.jag(poly, amp, step), lambda a, b: (a, b, s * deep), lambda a, b: (a, b, s * far)))

    def turn(self, names, at, M):
        """Move finished parts by a Blender-space rotation about a point."""
        at = W(*at)
        for o in self.v.parts:
            if names(o):
                o.data.transform(Matrix.Translation(at) @ M @ Matrix.Translation(-at))

    def twin(self, name, new, bone=None):
        o = self.named(name)
        c = self.v.copy(o)
        c.name, self.v.meta[new] = new, self.v.meta[o.name]
        if bone:
            c.vertex_groups[0].name = bone
        self.v.parts.append(c)

    def rest(self, bone):
        """Stand a broken-off piece on the ground the wreck settles on, and keep it in the axes the package is stored in."""
        os = [o for o in self.v.parts if o.vertex_groups[0].name == bone]
        z = min(p.co.z for o in os for p in o.data.vertices)
        drop, pt, rl = self.pose
        M = WS.rot(pt, rl).T
        for o in os:
            for p in o.data.vertices:
                p.co = W(*(M @ np.array([-p.co.y, p.co.z - z + .005 + drop, p.co.x])).tolist())

    def run(self):
        v = self.v
        self.strip(GONE)
        rot = lambda deg, ax: Matrix.Rotation(math.radians(deg), 4, ax)                   # noqa: E731  in (fwd, up, left): X rolls, Y turns, Z pitches
        about = lambda at, M, to=(0, 0, 0): Matrix.Translation(Vector(at) + Vector(to)) @ M @ Matrix.Translation(-Vector(at))    # noqa: E731
        self.lean = about((5.0, 2.9, 0), rot(-15, "X") @ rot(-9, "Z"), (0.02, -0.10, -0.03))       # over to the right and forward
        self.askew = about((BREAK, 0.6, 0), rot(-5, "X") @ rot(9, "Y") @ rot(27, "Z"), (-0.45, 0, 0.10))
        H = self.spec["hold"]
        self.fall = about((H["hinge"], H["floor"] - .035, 0), rot(-3, "Y") @ rot(48, "Z"))

        # ---- holes torn and burnt through the hull
        hull = {"hull_shell"}
        self.side_cut({"hull_shell", "door_rail_r0", "door_rail_r1"}, [(-4.35, 1.42), (-4.50, 2.05), (-3.75, 2.62), (-2.60, 2.86), (-1.30, 2.78), (-0.45, 2.45), (-0.38, 1.60), (-0.95, 1.12), (-1.90, 1.00), (-2.42, 1.10), (-2.60, 1.40), (-3.50, 1.46)], -1, 0.10, 0.17)
        self.side_cut({"hull_shell", "door_rail_l1"}, [(-3.35, 1.55), (-3.55, 2.15), (-2.70, 2.55), (-1.75, 2.35), (-1.55, 1.75), (-2.30, 1.42)], 1, 0.07, 0.15)
        self.side_cut(hull, [(2.72, 1.0), (2.80, 1.38), (3.06, 1.46), (3.22, 1.12), (2.98, .92)], 1, 0.04, 0.10)
        self.side_cut(hull, [(6.72, 1.72), (6.60, 2.42), (5.72, 2.50), (5.60, 1.36), (6.10, 1.30)], -1, 0.05, 0.13, .80)                     # the co-pilot's window burnt into the door below it
        roof = self.jag([(-3.10, -.95), (-3.30, .10), (-2.60, .72), (-1.40, .80), (-0.45, .30), (-0.35, -.55), (-1.20, -1.02), (-2.20, -1.10)], 0.09, 0.17)
        self.cut({"hull_shell", "front_pylon"}, v.prism(roof, lambda a, b: (a, 2.60, b), lambda a, b: (a, 4.0, b)))
        nose = self.jag([(.10, 1.62), (.12, 1.85), (.70, 1.90), (.74, 1.55), (.40, 1.45)], .04, .11)
        self.cut(hull, v.prism(nose, lambda a, b: (6.9, b, a), lambda a, b: (8.2, b, a)))
        o = lambda f, x: [(f, u, s * (.0 + l)) for u, l in x for s in (1,)]                # noqa: E731
        self.cut({"sponson_r"}, v.hull([p for f in (-2.85, -4.60) for p in o(f, ((.60, -1.40), (1.18, -1.40), (.62, -1.76), (1.15, -1.76), (.80, -1.90), (1.0, -1.90)))]))
        # pockets burnt into the pylons and the right engine, with what sits in them
        self.side_cut({"front_pylon"}, [(5.55, 2.98), (5.45, 3.42), (4.70, 3.56), (4.05, 3.38), (3.95, 3.02), (4.80, 2.92)], 1, 0.05, 0.12, -.36, .8)
        self.side_cut({"rear_pylon"}, [(-6.60, 3.40), (-7.00, 4.35), (-7.60, 4.72), (-8.55, 4.50), (-8.80, 3.70), (-7.70, 3.25)], -1, 0.07, 0.14, -.34, .9)
        self.side_cut({"engine_r"}, [(-8.10, 3.38), (-8.20, 3.80), (-7.60, 4.1), (-6.60, 4.1), (-6.35, 3.66), (-6.70, 3.36)], -1, 0.05, 0.12, .72, 1.5)
        self.side_cut({"sponson_r"}, [(-2.70, .90), (-2.80, 1.4), (-3.70, 1.4), (-3.85, 1.02), (-3.30, .70), (-2.9, .66)], -1, 0.06, 0.12, 1.42, 2.2)

        # ---- the tail breaks off behind the hold
        self.twin("hull_shell", "hull_tail")
        for names, at, far in ((hull, BREAK + .03, -12.0), ({"hull_tail", "rear_pylon"}, BREAK - .10, 10.0)):
            for lo, hi, to in ((0.2, 3.3, lambda x: lambda a, b: (a, b, x)), (-1.7, 1.7, lambda x: lambda a, b: (a, 2.2 + x, b))):      # teeth seen from the side, and from above
                k = 20
                teeth = [(at + self.rnd.choice((-1, 1)) * (0.03 + 0.34 * self.rnd.random() ** 2), lo + (hi - lo) * j / k) for j in range(k + 1)]
                self.cut(names, v.prism(teeth + [(far, hi), (far, lo)], to(-2.2), to(2.2)))
        # ---- the wall is a thin skin on frames: take its padding out from inside
        inner = v.hull([(f, max(u, .733), l) for g in (-.06, -5.6) for f, u, l in HU.ring(g, 1.415, .46, 2.985, .30)])
        self.cut({"hull_shell"}, inner)
        for o, lo, hi in ((self.named("hull_shell"), BREAK - .8, 9), (self.named("hull_tail"), -10.5, BREAK + .8)):      # a failed cut leaves the cutter standing
            fs = [-p.co.y for p in o.data.vertices]
            assert lo < min(fs) and max(fs) < hi, (o.name, min(fs), max(fs))
        foot = self.jag([(-4.0, 1.30), (-5.35, 1.16), (-5.75, 1.42), (-6.3, 1.2), (-6.3, .2), (-4.0, .2)], .05, .13)               # no belly left on the tail: only its side walls
        self.cut({"hull_tail"}, v.prism(foot, lambda a, b: (a, b, -2.2), lambda a, b: (a, b, 2.2)))
        corner = self.jag([(-6.35, -.95), (-6.55, -.55), (-7.1, -.35), (-8, -.2), (-8, -2), (-6.3, -2)], .05, .12)
        self.cut({"ramp_plate", "ramp_skin", "ramp_lip", "ramp_rim_-1", *(f"ramp_tread_{i}" for i in range(9))}, v.prism(corner, lambda a, b: (a, 0, b), lambda a, b: (a, 5, b)))
        for k, s in (("l", 1), ("r", -1)):                                               # bare seat shells in the cockpit: a pressed frame, open in the middle
            self.cut({f"cab_seat_shell_back_{k}"}, v.hull([(f, u, s * .48 + q) for f in (5.4, 6.3) for u, w in ((1.52, .15), (1.93, .12)) for q in (w, -w)]))
        self.cut({"front_pylon"}, v.hull([(f, u, l) for f in (-4.6, -12) for u in (2, 6) for l in (-2, 2)]))

        # ---- what the holes show: frames, stringers, shafts, gearboxes, engine
        v.zone = "engine"
        H0, H1 = H["floor"], H["ceiling"]
        for i, f in enumerate((-4.72, -3.525, -2.45, -1.25, -.08, 2.58, 3.22, 4.78)):       # bows over the hold on the frames of the walls
            pts = [(f, H1 - .22, -1.285), (f, H1 - .03, -1.18), (f, H1 + .01, -.5), (f, H1 + .01, .5), (f, H1 - .03, 1.18), (f, H1 - .22, 1.285)]
            if i in (2, 3):                                                               # burnt through: a bent end on each side
                pts = pts[2:]
                pts[0] = (f + .15, H1 - .42 + .12 * i, -.30)
            v.pipe(f"frame_{i}", pts, .036, colour="paint", segs=4)
        self.cut({"rib_r1"}, v.hull([(f, u, l) for f in (-3.7, -3.3) for u in (1.95, 3) for l in (-1, -1.5)]))
        self.cut({"rib_r3"}, v.hull([(f, u, l) for f in (-1.4, -1.1) for u in (1.55, 3) for l in (-1, -1.5)]))
        for s in (1, -1):
            for i, u in enumerate((1.25, 1.72, 2.20)):
                a, b = (-4.80, -.10)
                if s > 0:
                    v.pipe(f"stringer_{s}{i}", [(a + (b - a) * j / 6, u + self.rnd.uniform(-.05, .04) * (0 < j < 6), 1.315) for j in range(7)], .016, colour="steel", segs=4)
                    continue
                gap = ((-1.55, -.75), (-3.3, -1.5), (-3.9, -1.0))[i]                      # burnt through in the big hole: ends curl down and out
                for q, (e, m, d) in enumerate(((a, gap[0], 1), (b, gap[1], -1))):
                    v.pipe(f"stringer_{s}{i}{q}", [(e, u, -1.315), ((e + m) / 2, u + self.rnd.uniform(-.05, .02), -1.33), (m - d * .16, u - .04, -1.36), (m, u - .12 - .10 * self.rnd.random(), -1.42), (m + d * .05, u - .34 - .15 * self.rnd.random(), -1.50)], .016, colour="steel", segs=4)
        for i, l in enumerate((-.75, -.25, .30, .80)):
            v.pipe(f"stringer_top_{i}", [(-4.80 + 4.7 * j / 6, H1 + .05 + self.rnd.uniform(-.06, .03) * (0 < j < 6), l + self.rnd.uniform(-.06, .06) * (0 < j < 6)) for j in range(7)], .016, colour="steel", segs=4)
        v.pipe("drive_shaft", [(3.7, 3.10, 0), (1.4, 3.08, 0), (-.2, 3.03, .02), (-1.7, 2.98, -.05), (-3.0, 3.03, 0), (-4.5, 3.06, 0)], .055, colour="steel", segs=8)
        for f in (.4, -1.0, -2.3, -3.6):
            v.box(f"shaft_block_{f}", (f, 3.0, 0), (.12, .16, .24), colour="dark", bevel=.01)
        v.turned("front_gearbox", (4.95, 2.88, .04), [(0, 0), (.32, 0), (.34, .12), (.27, .18), (.37, .32), (.36, .44), (.22, .56), (0, .60)], (0, 1, 0), colour="dark", segs=16)
        v.box("front_mount", (4.35, 3.05, .06), (.5, .10, .5), colour="steel", bevel=.01)
        v.turned("tail_gearbox", (-7.85, 3.55, -.02), [(0, 0), (.34, 0), (.36, .14), (.27, .22), (.38, .38), (.36, .56), (.20, .75), (.15, 1.2), (0, 1.2)], (0, 1, 0), "rotor_rear_tilt", "dark", 16)
        v.cyl("tail_shaft", (-5.9, 3.30, 0), (-7.6, 3.72, 0), .055, "rotor_rear_tilt", "steel", 8)
        v.cyl("tail_shaft_end", (-4.55, 3.08, .02), (-5.9, 3.30, 0), .050, "rotor_rear_tilt", "steel", 8)
        c = (-8.15, 3.62, -.90)
        v.turned("tail_engine_core", c, [(0, 0), (.20, 0), (.25, .03), (.25, .07), (.19, .09), (.21, .46), (.27, .48), (.27, .52), (.18, .56), (.14, .82), (.23, .88), (.24, 1.16), (.28, 1.18), (.28, 1.22), (.18, 1.27), (.15, 1.75), (0, 1.77)], (1, 0, 0), "rotor_rear_tilt", "steel", 14)
        for i, a in enumerate((2.4, 3.3, 4.3)):
            x = lambda f, r, da=0.0, a=a: (f, c[1] + r * math.sin(a + da), c[2] + r * math.cos(a + da))    # noqa: E731
            v.pipe(f"tail_engine_pipe_{i}", [x(-8.0, .27), x(-7.6, .29, .2), x(-7.2, .22, .5), x(-6.75, .29, .3)], .016, "rotor_rear_tilt", "dark", 5)
        for q in (.55, -.55, 0):                                                          # frames of the torn tail, seen from its open front
            f = -5.7 - .55 * (q + .55)
            w, u0 = 1.36 - .02 * (q + .55), 1.45 + .55 * (q + .55)
            v.pipe(f"tail_frame_{q}", [(f, u0, -w), (f, 2.62, -w), (f, 2.86, -w + .20), (f, 2.90, 0), (f, 2.86, w - .20), (f, 2.62, w), (f, u0, w)], .036, "rotor_rear_tilt", "paint", 4)
        for i in range(12):                                                              # wires hanging out of the break and the roof
            f, u, l = ((-4.86, 2.72 - .05 * (i % 3), (i - 3) * .32) if i < 7 else (-.45 - .62 * (i - 7), 2.72, -.85 + .28 * (i % 3)))
            n, a = 0.4 + 0.6 * self.rnd.random(), self.rnd.uniform(-.14, .14)
            v.pipe(f"wire_{i}", VL.spline([(f, u, l), (f - .10, u - .02, l - .05), (f - .16 + a, u - n * .5, l - .09 + a * .4), (f - .13 + a, u - n, l - .07 - a)], 2), .010, colour="rubber", segs=3)
        v.zone = "ext"

        # ---- bare main wheels: two flanges, a sunk face with spokes
        m = self.spec["gear"]["main"]
        for k, s in (("l", 1), ("r", -1)):
            c, b = (m["at"][0], m["radius"], s * m["at"][1]), f"wheel_{k}"
            v.lathe(f"wheel_{k}_barrel", c, [(.250, .125), (.250, .108), (.205, .088), (.196, 0), (.205, -.088), (.250, -.108), (.250, -.125), (.228, -.125), (.184, -.080), (.178, 0), (.184, .080), (.228, .125)], b, "steel", 20, s, closed=True)
            v.lathe(f"wheel_{k}_hub", c, [(0, .066), (.045, .066), (.070, .042), (.070, -.05), (0, -.05)], b, "steel", 12, s)
            for i in range(5):
                a = math.tau * i / 5
                e, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
                v.part(f"wheel_{k}_spoke{i}", v.hull([tuple(Vector(c) + e * r + t * w * q + Vector((0, 0, s * x))) for r, w in ((.055, .036), (.188, .024)) for q in (1, -1) for x in (-.012, .022)]), b, "steel", 0)
        on = lambda *b: lambda o: o.vertex_groups[0].name in b                           # noqa: E731
        self.turn(on("gear_l", "wheel_l"), (*m["pivot"], m["at"][1]), Matrix.Translation(W(0, .26, .04)) @ rot(9, "Y"))      # pushed up into the sponsons
        self.turn(on("gear_r", "wheel_r"), (*m["pivot"], -m["at"][1]), Matrix.Translation(W(0, .43, -.05)) @ rot(-14, "Y"))
        for o in v.parts:                                                                # the left wheel took its arm along
            if o.vertex_groups[0].name == "gear_l" and not o.name.startswith("gear_pin"):
                o.vertex_groups[0].name = "wheel_l"
        for k, s in (("l", 1), ("r", -1)):                                               # seats knocked about
            for i in range(8):
                M = Matrix.Translation(W(0, self.rnd.uniform(-.10, .02), -s * self.rnd.uniform(0, .10))) @ rot(self.rnd.uniform(-9, 9), "X") @ rot(s * self.rnd.uniform(0, 14), "Y")
                self.turn(lambda o: o.name in (f"seat_frame_{k}{i}", f"seat_pan_bar_{k}{i}"), (-4.36 + i * .56, 1.02, s * 1.265), M)
        for k, s, up, yaw in (("l", 1, 34, 12), ("r", -1, 41, -34)):                      # the door guns fell on their stops
            f, u, l = self.spec["doorGun"]["pivot"]
            self.turn(on(f"gun_{k}_pitch"), (f, u, s * l), rot(s * up, "Y"))
            self.turn(on(f"gun_{k}_pitch", f"gun_{k}_yaw"), (f, u, s * l), rot(yaw, "Z"))

        # ---- blades: broken ends in front, stubs left in the hub, short stumps behind
        def across(i, hub, phase, R, amp, name, far, back=0.0):
            a = math.radians(phase + 90 * i)
            to = lambda h: lambda x, y: (hub[0] + x * math.cos(a) - y * math.sin(a), hub[1] + h, x * math.sin(a) + y * math.cos(a))      # noqa: E731
            teeth = [(R + e * amp + back, -.45 + .9 * j / (len(self.tear) - 1)) for j, e in enumerate(self.tear)]
            self.cut({name}, v.prism(teeth + [(far, .45), (far, -.45)], to(-.4), to(.4)))

        def split(i, hub, phase, name, tip, w):                                          # along the grain from the broken end
            a = math.radians(phase + 90 * i)
            to = lambda h: lambda x, y: (hub[0] + x * math.cos(a) - y * math.sin(a), hub[1] + h, x * math.sin(a) + y * math.cos(a))      # noqa: E731
            self.cut({name}, v.prism([(tip - 1.5, w), (tip - .8, w + .03), (tip + .4, w + .06), (tip + .4, w - .02), (tip - .9, w)], to(-.4), to(.4)))
        fresh = lambda: setattr(self, "tear", [self.rnd.uniform(-1, 1) * (1 if j % 2 else .4) for j in range(12)])      # noqa: E731
        for i, at in ((1, 2.45), (2, 1.95)):
            fresh()
            for p in ("cuff", "blade"):
                self.twin(f"rotor_front_{p}_{i}", f"rotor_front_stub_{p}_{i}", "rotor_front")
            across(i, HUB, 45, at, .16, f"rotor_front_stub_blade_{i}", 9)
            across(i, HUB, 45, at + .05, .16, f"rotor_front_blade_{i}", 0)
            self.strip([f"rotor_front_cuff_{i}"])
        for i, at in ((1, 6.3), (2, 5.2), (3, 6.45)):
            fresh()
            across(i, HUB, 45, at, .22, f"rotor_front_blade_{i}", 9)
        for i, tip, w in ((1, 6.3, .05), (2, 5.2, -.04), (3, 6.4, .03)):
            split(i, HUB, 45, f"rotor_front_blade_{i}", tip, w)
        back = self.spec["rotors"][1]
        for i, at in enumerate((2.5, 3.3, 1.95, 2.9)):
            fresh()
            across(i, back["at"], back["phaseDeg"], at, .20, f"rotor_rear_blade_{i}", 9)
            split(i, back["at"], back["phaseDeg"], f"rotor_rear_blade_{i}", at, .04)
        for o in v.parts:
            if TAIL.match(o.name):
                for g in o.vertex_groups:
                    g.name = "rotor_rear_tilt"

        # ---- everything but the front blades bends and settles, then the blades are laid down on that
        blades = [o for o in v.parts if re.match(r"rotor_front_(blade|cuff|stub)_", o.name)]
        v.parts[:] = [o for o in v.parts if o not in blades]
        skin = [Vector((-p.co.y, p.co.z, p.co.x)) for p in self.named("hull_shell").data.vertices]
        for i, (root, side, run, L, Wd, turn) in enumerate((((-3.6, 2.66, -1.42), (1, .2, 0), (-.1, .9, -.4), .55, .60, 100), ((-1.9, 2.84, -1.35), (1, 0, 0), (.1, .9, -.4), .46, .75, 80), ((-0.40, 2.0, -1.45), (.1, 1, 0), (.95, 0, -.3), .50, .60, 95),
                                                            ((-4.45, 1.9, -1.45), (0, 1, 0), (-.95, .05, -.3), .50, .55, 100), ((-1.5, 1.05, -1.45), (1, 0, 0), (0, -.55, -.8), .40, .80, 65), ((-3.2, 1.46, -1.45), (1, 0, 0), (.1, -.5, -.8), .30, .55, 60),
                                                            ((-0.95, 1.12, -1.45), (1, .4, 0), (.2, -.5, -.8), .50, .60, 110), ((-2.3, 1.08, -1.45), (1, 0, 0), (-.1, -.4, -.9), .55, .65, 95), ((-3.9, 1.44, -1.45), (1, 0, 0), (0, .5, -.85), .45, .60, 75),
                                                            ((-2.6, 2.52, 1.45), (1, 0, 0), (0, .9, .4), .40, .60, 90), ((-1.6, 2.0, 1.45), (0, 1, 0), (.95, 0, .3), .36, .45, 85), ((-1.7, 3.0, .75), (1, 0, 0), (0, .5, .8), .45, .70, 70))):
            self.flap(f"flap_{i}", root, side, run, L, Wd, turn, skin, (0.0, 0.35, math.copysign(.9, root[2])))
        for n in ("hull_shell", "hull_tail", "front_pylon", "rear_pylon", "engine_r", "sponson_r", "door_rail_r1", "door_rail_r0", "door_rail_l1"):
            self.largest(self.named(n))
        self.bend(v.parts)
        level = min(p.co.z for p in self.named("hull_shell").data.vertices)
        still = [o for o in v.parts if o.vertex_groups[0].name not in self.w["loose"]]
        self.pose = WS.settle(np.array([(-p.co.y, p.co.z, p.co.x) for o in still for p in o.data.vertices]), self.w["com"])
        self.rest("rotor_rear_tilt")
        self.rest("ramp")
        self.lay_blades()
        self.bend(blades)
        v.parts += blades
        self.number()
        n = {}
        for o in v.parts:
            k = o.name.rstrip("0123456789-_.")
            n[k] = n.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
        print("[pose]", self.pose, "[level]", round(level, 3), flush=True)
        print("[largest]", sum(n.values()), ", ".join(f"{k} {t}" for k, t in sorted(n.items(), key=lambda x: -x[1])[:24]), flush=True)


def apply(v, spec):
    Wreck(v, spec).run()


manifest = WL.manifest
