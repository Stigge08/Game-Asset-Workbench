"""Burnt-out attack helicopter: lies on its belly after a hard landing, right side blown open, tail broken off.

The shared tools are in the template (wreck_lib.py). build_vehicle.py calls apply() just before the parts are joined when
the spec has a `wreck` record. Bones keep the intact helicopter's names and places. Points are (fwd, up, left).
"""
import math
import re

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

import vehicle_lib as VL
import wreck_lib as WL
import wreck_settle as WS
from vehicle_lib import W, rounded
from wreck_lib import smooth

# What fire and the landing take: glass, rubber, cloth, light alloy covers, and small parts nobody misses.
GONE = [r".*_glass", r".*_bolts(_.*)?", r".*_latch\d", r".*_hinge.*", r"wiper_.*", r"screen_.*", r"mirror_.*", r"grip_(gunner|pilot)_.*", r"seat_(pan|back|head|strap|lap)_.*", r"dash_(key|dial|master|bezel|hood_side)_.*",
        r"console_(plate|key|knob|switch)_.*", r"stick_(boot|grip|trigger|hat|button)_.*", r"lever_(slot|grip)_.*", r"pedal_.*", r"lining_.*", r".*_blur", r"nav_.*", r"glow_.*", r"warner_.*", r"probe_.*", r"grab_.*", r"filler_.*", r"step_m_.*",
        r"landing_.*", r"lamp_ring", r"aerial_.*", r"beacon_.*", r"tie_.*", r"sensor_(lens|cap|collar)_?.*", r"wick_.*", r"whip.*", r"tail_(light.*|bumper|leg_.*|fork_.*|swivel|yoke|axle|damper.*|cross)", r"wheel_tail_.*", r"flare_cell_.*",
        r"wire_cutter_.*", r"brake_(hose|slot|caliper)_.*", r"gear_clip_.*", r"tow_ring_.*", r"wheel_\w+_tyre", r"wheel_cap_.*", r"piston_m_.*", r"strut_collar_.*", r"gun_(coil|chute|spring|feed|barrel_clamp|side_bolt|motor).*",
        r"trim_tab_.*", r"blade_edge_.*", r"exhaust_mouth_.*", r"engine_strut_foot_.*", r"belly_hatch_.*", r"spine_hatch_.*", r"shaft_strap_.*", r"tube_(rim|dark|back)_.*", r"pod_(pad|brace_foot|lug)_.*", r"cowl_.*", r"wing_(walk|panel)_.*",
        r"vent_low_.*", r"spine_(vent|band).*", r"nose_(band|hatch|panel).*", r"boom_(band|panel).*", r"(cheek|bay)_.*", r"fin_panel_.*", r"roof_beam", r"link_end_.*", r"damper_(lug|rod).*", r"grip_bolt_.*", r"intake_vane_r\d", r"intake_vane_l[1346]",
        r"tail_blade_[12457]", r"flare_box_r", r"engine_mount_r", r"wing_tip_r", r"pitch_link_[13]", r"pitch_horn_3", r"stab_end_-1", r"sensor_bezel_.*", r"wheel_[lr]_rim", r"wheel_bolts_.*", r"brake_disc_.*", r"pod_band_.*", r"exhaust_vane_r.*", r"sensor_mount"]
TAIL = re.compile(r"tail_|stab|duct")
TAIL_AT = (-4.35, 1.95, 0.0)                                                             # where the boom broke
ROTOR_AT = (0.0, 3.50, 0.0)
CREASES = (((0.75, .40), (2.55, .25)), ((0.95, .65),), ((1.50, .65),), ((2.25, .55), (3.45, .15)))     # per blade: metres from the grip, share of the bend
DOORS = {"gunner": [(2.66, 2.005), (4.12, 2.005), (3.42, 2.68), (2.66, 2.76)], "pilot": [(1.115, 2.09), (2.54, 2.015), (2.54, 2.78), (1.95, 3.32), (1.115, 3.39)]}


class Wreck(WL.Wreck):
    BODYWORK = re.compile(r"body$|canopy_|pod_|tail_rotor$|main_rotor$|rotor_tilt$|blade_")
    SHELLS = re.compile(r"body_tub|body_spine|engine_[lr]$|tail_(body|boom)|wing_[lr]$|stabiliser|pod_body|blade_[cm]|tank$|flap_")
    WIRE = ("cable_", "seat_wire")

    # ------------------------------------------------------------ displacement (vehicle space in, vehicle space out)
    def move(self, p, bone):
        f, u, l = p
        w, n, q = self.w, self.part, Vector(p)
        if bone.startswith("blade_"):
            return self.blade(p, int(bone[-1]) - 1)
        if bone in ("main_rotor", "rotor_tilt"):                                       # the mast bent at its foot, the whole head leans
            return self.lean @ q
        out = Vector(p)
        # heat warp: a slow wave and a quicker buckle, strongest round the engines and the fuel
        hot = 0.45 + 0.55 * math.exp(-((f + 0.4) / 2.2) ** 2)
        out += noise.noise_vector(q * 0.9 + self.off) * w["warp"]["large"] * hot * 2
        out += noise.noise_vector(q * 3.4 - self.off) * w["warp"]["small"] * hot * 2
        if n.startswith("wing"):                                                        # a stiff box: bent, not crumpled
            out = q + (out - q) * 0.45
        wing = n.startswith(("wing", "pylon", "pod_", "tube_"))
        if not wing:
            # belly crushed flat by the landing, the sides bulge over it
            low = 1 - smooth((u - 0.86) / 0.50)
            if low and f > -2.6:
                out.y += low * (0.10 + 0.05 * noise.noise(q * 1.9 + self.off))
                out.z += math.copysign(0.05, l) * low * min(1, abs(l) / 0.4)
            # the back is broken: roof, engines and gearbox slump into the burnt middle, nose and boom bend away from it
            out.y -= 0.50 * smooth((u - 1.75) / 0.75) * math.exp(-((f + 0.45) / 1.15) ** 2)
            out.y += 0.080 * max(0.0, f - 1.0) - self.drop_of(f)
            nose = smooth((f - 3.7) / 1.1)
            out += Vector((-0.20 * nose, 0.05 * nose, 0.05 * nose))
            # canopy frames lean over and sag, the spine sinks behind the mast
            if f > 1.0 and u > 2.0:
                k = smooth((u - 2.05) / 1.1) * math.sin(math.pi * min(1, max(0, (f - 0.9) / 3.3))) ** 0.6
                k2 = k * (1.0 + 0.7 * smooth((f - 2.6) / 0.5))                          # the front bow gave in most
                out += Vector((-0.10 * k, -0.17 * k2 - 0.16 * k * max(0, -l), -0.15 * k2))
            if u > 2.4 and f < -0.5:
                out.y -= 0.16 * smooth((u - 2.4) / 0.8) * math.exp(-((f + 1.35) / 0.65) ** 2)
            if n.endswith("_r") and n.startswith(("engine", "exhaust", "intake")):       # the right engine tore out of its mounts
                out += Vector((0.0, -0.15 - 0.10 * smooth((-f + 0.3) / 1.6), -0.07 - 0.05 * f))
        else:
            a = max(0.0, abs(l) - 0.6)                                                  # wings hang, the right one is folded down
            out.y -= (0.06 if l > 0 else 0.15) * a ** 1.3
            out.x -= (0.03 if l > 0 else 0.10) * a
            out.y -= 0.14 * math.exp(-((f + 0.45) / 1.15) ** 2)
            if n.startswith("pod_body"):                                                # rocket pods burst and dented
                out += noise.noise_vector(q * 5.0 + self.off) * 0.045
        if bone.startswith("canopy_"):                                                  # the doors are wrung out of shape
            out.z += 0.16 * (f - self.v.bones[bone]["pos"][0]) * (u - 2.4) + 0.05 * math.sin(f * 4.0)
        b = Vector(w["blast"]["at"])                                                    # the blast throws everything near it outwards
        d = q - b
        a = w["blast"]["push"] * math.exp(-(d.length / w["blast"]["radius"]) ** 2)
        if a > 1e-4 and not wing:
            out += d.normalized() * a
        if bone == "tail_rotor":                                                        # the tail hangs askew behind the break
            if n.startswith("stab"):
                t = max(0.0, abs(l) - 0.3)
                out.y -= 0.16 * t * t if l > 0 else -0.20 * t * t
            if u < 1.62:                                                                # the lower fin took the landing
                out.y += (1.62 - u) * 0.68
                out.z += 0.22 * (1.62 - u)
            if n.startswith("tail_blade"):
                out.z += 0.16 * math.sin(int(n[-1]) * 2.3) * max(0, math.hypot(f + 6.95, u - 2.3) - 0.2) ** 1.0
            top = smooth((u - 2.6) / 1.4)
            out.z += 0.16 * top * top
            out = self.askew @ out
        return out

    @staticmethod
    def drop_of(f):
        """How far the boom bends down behind the engines."""
        return 0.075 * max(0.0, -f - 1.9) ** 1.15

    def blade(self, p, i):
        """Blades sag like wet cardboard: a curve down from the root, and what reaches the ground lies along it."""
        a = math.radians(45 + 90 * i)
        d, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        q = Vector(p) - Vector((0, self.spec["rotor"]["up"], 0))
        r, w, h = q.dot(d), q.dot(t), q.y
        path = self.paths[i]
        k = min(len(path) - 2, max(0, int((r - 0.40) / 0.1)))
        (P0, f0), (P1, f1) = path[k], path[k + 1]
        x = (r - 0.40) / 0.1 - k
        P, phi = P0.lerp(P1, x), f0 + (f1 - f0) * min(1, max(0, x))
        n = self.head[i]
        ahead, side = Vector((math.cos(n), 0, math.sin(n))), Vector((-math.sin(n), 0, math.cos(n)))
        up = Vector((0, 1, 0)) * math.cos(phi) - ahead * math.sin(phi)
        tw = math.radians((14, -20, 24, -12)[i]) * smooth((r - 0.8) / 2.5) * (1 - 0.8 * smooth((r - 4.2) / 0.8))
        side, up = side * math.cos(tw) + up * math.sin(tw), up * math.cos(tw) - side * math.sin(tw)
        return self.to_rest(P + side * w + up * h)

    def to_rest(self, x):
        """A point on the settled wreck, back to the axes the package is stored in."""
        drop, p, r = self.pose
        return Vector((WS.rot(p, r).T @ np.array([x.x, x.y + drop, x.z])).tolist())

    def lay_blades(self):
        """Centre lines of the blades in the settled wreck: (point, angle above level) every 10 cm from the root."""
        drop, p, r = self.pose
        M = WS.rot(p, r)
        self.paths, self.head = [], []
        for i in range(4):
            a = math.radians(45 + 90 * i)
            c, o = (Vector((M @ np.array((self.lean @ Vector((math.cos(a) * R, self.spec["rotor"]["up"], math.sin(a) * R)))[:]) - np.array([0, drop, 0])).tolist()) for R in (0.40, 0.0))
            e = (c - o).normalized()
            head, phi0 = math.atan2(e.z, e.x), math.asin(e.y)

            def line(K, floor):
                P, phi, out = c.copy(), phi0, []
                for j in range(60):
                    s = 0.1 * j
                    want = phi0 - K * (0.35 * smooth(s / 4.5) + sum(k * smooth((s - at) / 0.22 + 0.5) for at, k in CREASES[i]))        # stiff between sharp creases
                    if floor and P.y < 0.30:                                             # near the ground it turns level and lies down
                        want = max(want, -math.asin(min(1, max(0, (P.y - 0.045) / 0.32))))
                    phi = want
                    out.append((P.copy(), phi))
                    P = P + Vector((math.cos(phi) * math.cos(head), math.sin(phi), math.cos(phi) * math.sin(head))) * 0.1
                return out
            if i in (0, 3):
                lo, hi = 0.0, 1.5
                for _ in range(30):                                                     # bend until 4.3 m of blade reaches down
                    K = (lo + hi) / 2
                    lo, hi = (K, hi) if line(K, False)[43][0].y > 0.1 else (lo, K)
                self.paths.append(line(K, True))
            else:
                self.paths.append(line((0, 0.55, 0.42, 0)[i], False))
            self.head.append(head)

    # ------------------------------------------------------------ helpers
    def named(self, name):
        return next(o for o in self.v.parts if o.name == name)

    def jag(self, pts, amp, step=0.07):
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

    def side_cut(self, names, poly, s, amp=0.05, step=0.12, deep=0.30):
        """Ragged hole through a side: poly in (fwd, up)."""
        self.cut(names, self.v.prism(self.jag(poly, amp, step), lambda a, b: (a, b, s * deep), lambda a, b: (a, b, s * 1.7)))

    def turn(self, names, at, M):
        """Move finished parts by a Blender-space rotation about a point."""
        at = W(*at)
        for o in self.v.parts:
            if names(o):
                o.data.transform(Matrix.Translation(at) @ M @ Matrix.Translation(-at))

    def run(self):
        v = self.v
        self.strip(GONE)
        rx, ry, rz = (lambda deg, ax=ax: Matrix.Rotation(math.radians(deg), 4, ax) for ax in "XYZ")
        lean = Matrix.Rotation(math.radians(13), 4, "X") @ Matrix.Rotation(math.radians(11), 4, "Z") @ Matrix.Rotation(math.radians(-20), 4, "Y")        # in (fwd, up, left): over to the right and back, and the head stopped a little further round
        self.lean = Matrix.Translation(Vector(ROTOR_AT) + Vector((0, -0.42, 0))) @ lean @ Matrix.Translation(-Vector(ROTOR_AT))
        self.askew = Matrix.Translation(Vector(TAIL_AT) + Vector((-0.02, -0.47 - self.drop_of(TAIL_AT[0]), 0.05))) @ Matrix.Rotation(math.radians(13), 4, "Y") @ Matrix.Rotation(math.radians(-4), 4, "Z") @ Matrix.Rotation(math.radians(6), 4, "X") @ Matrix.Translation(-Vector(TAIL_AT))

        # ---- the hull is a shell: hollow it out between the cockpit and the boom
        sec = lambda f, rows: [(f, u, s * l) for u, l in rows for s in (1, -1)]           # noqa: E731
        self.cut({"body_tub"}, v.hull(sec(0.98, [(.905, .42), (1.09, .632), (2.00, .632), (2.09, .57)]) + sec(-0.90, [(.935, .42), (1.11, .632), (2.08, .622), (2.27, .53)]) + sec(-1.85, [(1.01, .38), (1.21, .56), (2.13, .55), (2.36, .44)])))
        self.cut({"body_spine"}, v.hull(sec(0.95, [(1.9, .50), (2.14, .505), (3.37, .335)]) + sec(-1.10, [(1.9, .515), (2.40, .515), (3.465, .295)]) + sec(-2.02, [(1.9, .455), (2.40, .445), (3.08, .235)])))
        self.cut({"body_tub", "body_spine"}, v.hull([(f, u, l) for f in (.92, -1.80) for u in (1.9, 2.62) for l in (.41, -.41)]))
        ring = lambda f, h, w, s: [(f, 2.97 + h * y, s * (0.80 + w * x)) for x, y in rounded([(-1, -.75), (-.6, -1), (.7, -1), (1, -.6), (1, .45), (.55, 1), (-.6, 1), (-1, .8)], .18, 2)]     # noqa: E731
        for k, s in (("l", 1), ("r", -1)):
            self.cut({f"engine_{k}"}, v.loft([ring(f, .395, .287, s) for f in (0.24, -1.46)]))

        # ---- holes torn and burnt through it
        self.side_cut({"body_tub", "body_spine"}, [(-1.62, 1.30), (-1.72, 1.95), (-1.25, 2.42), (-0.45, 2.62), (0.45, 2.50), (0.86, 2.05), (0.80, 1.42), (0.15, 1.16), (-0.80, 1.22)], -1, 0.08, 0.15)
        self.side_cut({"body_tub"}, [(-1.05, 1.42), (-1.22, 1.92), (-0.25, 2.02), (0.18, 1.62), (-0.30, 1.36)], 1, 0.06, 0.13)
        self.side_cut({"body_spine"}, [(-1.88, 2.50), (-1.80, 3.00), (-1.05, 3.30), (-0.62, 2.80), (-1.10, 2.46)], 1, 0.05, 0.13, 0.12)
        self.side_cut({"body_tub"}, [(2.95, 1.42), (3.02, 1.80), (3.62, 1.84), (3.72, 1.55), (3.30, 1.36)], -1, 0.04, 0.10, 0.36)      # into the gunner's cockpit
        self.side_cut({"body_tub"}, [(1.55, 1.92), (1.62, 2.4), (2.12, 2.4), (2.20, 1.95)], 1, 0.03, 0.09, 0.42)                        # burnt sill beside the pilot
        roof = self.jag([(-1.62, -.30), (-1.50, .16), (-.62, .24), (-.40, -.10), (-.66, -.32)], 0.05, 0.12)
        self.cut({"body_spine"}, v.prism(roof, lambda a, b: (a, 3.0, b), lambda a, b: (a, 4.0, b)))
        self.side_cut({"engine_r"}, [(-1.30, 2.74), (-1.38, 3.12), (-1.00, 3.60), (0.05, 3.60), (0.22, 3.05), (0.00, 2.76), (-0.70, 2.66)], -1, 0.05, 0.12, 0.66)
        self.side_cut({"engine_l"}, [(-1.12, 2.80), (-1.20, 3.16), (-0.62, 3.30), (-0.10, 3.10), (-0.20, 2.80)], 1, 0.04, 0.11, 0.90)
        self.side_cut({"wing_r"}, [(1.0, 1.6), (1.0, 2.4), (-1.0, 2.4), (-1.0, 1.6)], -1, 0.0, 9, 2.40)
        tear = self.jag([(0.9, -2.22), (-0.9, -2.36), (-0.9, -3.0), (0.9, -3.0)], 0.07, 0.12)
        self.cut({"wing_r"}, v.prism(tear, lambda a, b: (a, 1.6, b), lambda a, b: (a, 2.5, b)))
        bite = self.jag([(-0.10, 1.72), (-0.16, 2.10), (-0.9, 2.16), (-0.9, 1.66)], 0.05, 0.10)          # burnt out of the left wing's rear edge
        self.cut({"wing_l"}, v.prism(bite, lambda a, b: (a, 1.6, b), lambda a, b: (a, 2.5, b)))
        tear = self.jag([(-4.3, -1.05), (-5.9, -1.18), (-5.9, -2.0), (-4.3, -2.0)], 0.05, 0.10)
        self.cut({"stabiliser_-1"}, v.prism(tear, lambda a, b: (a, 1.7, b), lambda a, b: (a, 2.4, b)))
        fin = self.jag([(-7.60, 3.45), (-7.50, 4.2), (-8.3, 4.2), (-8.3, 2.95)], 0.06, 0.12)
        self.cut({"tail_body"}, v.prism(fin, lambda a, b: (a, b, -0.6), lambda a, b: (a, b, 0.6)))

        # ---- the tail breaks off behind the wings of the boom
        tub, cover = self.named("body_tub"), self.named("shaft_cover")
        for o, name in ((tub, "tail_boom"), (cover, "tail_shaft_cover")):
            c = v.copy(o)
            c.name, v.meta[name] = name, v.meta[o.name]
            v.parts.append(c)
        tube = v.hull(sec(-3.55, [(1.47, .21), (1.58, .33), (2.16, .33), (2.35, .24)]) + sec(-5.30, [(1.69, .13), (1.77, .215), (2.15, .215), (2.29, .15)]))
        self.cut({"body_tub", "tail_boom"}, tube)
        for names, at in (({"body_tub", "shaft_cover"}, -4.28), ({"tail_boom", "tail_shaft_cover"}, -4.40)):
            far = -9.0 if at == -4.28 else 6.0
            for lo, hi, to in ((1.2, 2.8, lambda x: lambda a, b: (a, b, x)), (-0.8, 0.8, lambda x: lambda a, b: (a, 1.92 + x * 0.85, b))):      # teeth seen from the side, and from above
                teeth = [(at + self.rnd.choice((-1, 1)) * (0.03 + 0.26 * self.rnd.random() ** 2), lo + (hi - lo) * j / 17) for j in range(18)]
                self.cut(names, v.prism(teeth + [(far, hi), (far, lo)], to(-0.9), to(0.9)))
        for o in v.parts:
            if TAIL.match(o.name):
                for g in o.vertex_groups:
                    g.name = "tail_rotor"

        # ---- what the holes show: frames, stringers, tank, gearbox, engines
        v.zone = "engine"
        for i, f in enumerate((-1.48, -0.86, -0.12, 0.55)):
            t = max(0, (-f - 0.9) / 0.95)
            rows = [(.955 + .07 * t, .40 - .03 * t), (1.13 + .10 * t, .605 - .07 * t), (2.03 + .04 * t, .60 - .06 * t), (2.42, .50 - .05 * t), (3.30 - .16 * t, .315 - .06 * t)]
            pts = [(f, u, l) for u, l in rows] + [(f, u, -l) for u, l in reversed(rows)]
            if i in (1, 2):                                                              # burnt through on the right: two bent ends
                pts = pts[-1:] + pts[:7] + [(f + .16, 2.62 - .1 * i, -.62)]
                v.pipe(f"frame_low_{i}", [(f, .97, -.38), (f, 1.14, -.60), (f - .05, 1.42, -.66), (f - .16, 1.60 + .1 * i, -.80)], 0.036, colour="paint", segs=4)
            v.pipe(f"frame_{i}", pts, 0.036, colour="paint", segs=4, closed=i not in (1, 2))
        for s in (1, -1):
            for i, (u, l) in enumerate(((1.52, .615), (2.00, .605))):
                v.pipe(f"stringer_{s}{i}", [(0.95, u, s * l), (0.20, u + self.rnd.uniform(-.04, .02), s * (l + (0.05 if s < 0 else 0))), (-0.60, u + self.rnd.uniform(-.05, .03), s * (l + (0.09 if s < 0 else -.01))), (-1.80, u + .05, s * (l - .07))], 0.017, colour="steel", segs=4)
        v.box("tank", (-0.30, 1.38, 0.02), (1.70, 0.66, 0.96), colour="steel", bevel=0.05)
        self.cut({"tank"}, v.hull([(f, u, l) for f in (-1.12, .52) for u in (1.09, 1.67) for l in (-.42, .46)]))      # split open by the blast
        self.cut({"tank"}, v.prism(self.jag([(-.85, 1.30), (-.75, 1.75), (.05, 1.80), (.30, 1.50), (-.10, 1.22)], .07, .14), lambda a, b: (a, b, -.30), lambda a, b: (a, b, -.7)))
        v.cyl("tail_shaft_in", (-0.25, 2.42, 0), (-1.75, 2.36, 0), 0.05, colour="steel", segs=8)
        for s in (1, -1):                                                                # spars carry the wings into the frames
            for f in (0.22, -0.26):
                v.box(f"spar_{s}{f}", (f, 2.02, s * .74), (0.12, 0.19, 1.30), colour="dark", bevel=0.01)
        v.box("deck", (-0.40, 2.10, 0), (2.5, 0.03, 1.02), colour="steel", bevel=0)
        v.turned("gearbox", (0, 2.12, 0), [(0, 0), (.30, 0), (.32, .10), (.26, .16), (.36, .30), (.36, .46), (.24, .60), (.17, .95), (.15, 1.36), (0, 1.36)], (0, 1, 0), colour="dark", segs=16)
        for s in (1, -1):
            c = (-1.44, 2.95, s * 0.80)
            v.turned(f"engine_core_{s}", c, [(0, 0), (.20, 0), (.235, .03), (.235, .06), (.185, .08), (.20, .42), (.245, .44), (.245, .48), (.17, .52), (.13, .74), (.21, .80), (.22, 1.02), (.25, 1.04), (.25, 1.08), (.17, 1.12), (.14, 1.50), (.19, 1.58), (0, 1.60)], (1, 0, 0), colour="steel", segs=14)
            for i, a in enumerate((0.4, 2.2, 3.6, 5.2)):
                x = lambda f, r, da=0.0, a=a: (f, c[1] + r * math.sin(a + da), c[2] + r * math.cos(a + da))    # noqa: E731
                v.pipe(f"engine_pipe_{s}{i}", [x(-1.30, .235), x(-0.98, .262, .2), x(-0.62, .19, .5), x(-0.28, .262, .3)], 0.014, colour="dark", segs=5)
            v.box(f"engine_box_{s}", (-0.42, 2.72, s * 0.86), (0.30, 0.13, 0.20), colour="dark", bevel=0.01)
        v.cyl("tail_drive", (-4.95, 2.09, 0.02), (-4.12, 2.02, 0.05), 0.035, "tail_rotor", "steel", 8)
        for i in range(9):                                                               # wires hanging out of the break and the big hole
            f, u, l = ((-4.12, 2.05 - .05 * (i % 3), (i - 2) * .09) if i < 5 else (0.35 - .42 * (i - 5), 2.30, -.52))
            n = 0.35 + 0.35 * self.rnd.random()
            a = self.rnd.uniform(-.12, .12)
            pts = [(f, u, l), (f - .10, u - .02, l - .05), (f - .16 + a, u - n * .5, l - .09 + a * .4), (f - .13 + a, u - n, l - .07 - a)]
            v.pipe(f"cable_{i}", VL.spline(pts, 2), 0.009, colour="rubber", segs=3)
        # ---- bare seats
        v.zone = "int"
        for n, (f, u, _) in self.spec["seats"].items():
            a = lambda h, l: (f - .215 - h * .176, u - .08 + h * .985, l)                 # noqa: E731
            v.pipe(f"seat_frame_{n}", [a(0, .20), a(.80, .20), a(.95, .12), a(.95, -.12), a(.80, -.20), a(0, -.20)], 0.016, colour="steel", segs=6, closed=True)
            for i in range(5):
                h = .12 + i * .15
                v.pipe(f"seat_wire_{n}{i}", [a(h + (.02 if j % 2 else -.02) * (0 < j < 6), -.20 + .40 * j / 6) for j in range(7)], 0.006, colour="steel", segs=3)
        v.zone = "ext"

        # ---- bare rims: two flanges, a sunk face with spokes
        for k, s in (("l", 1), ("r", -1)):
            c = self.spec["gear"]["main"]["wheel"]
            c, b = (c[0], c[1], s * c[2]), f"wheel_{k}"
            v.lathe(f"wheel_{k}_barrel", c, [(.262, .115), (.262, .098), (.214, .080), (.205, 0), (.214, -.080), (.262, -.098), (.262, -.115), (.240, -.115), (.192, -.075), (.186, 0), (.192, .075), (.240, .115)], b, "steel", 20, s, closed=True)
            v.lathe(f"wheel_{k}_hub", c, [(0, .062), (.045, .062), (.070, .040), (.070, -.05), (0, -.05)], b, "steel", 12, s)
            for i in range(5):
                a = math.tau * i / 5
                e, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
                v.part(f"wheel_{k}_spoke{i}", v.hull([tuple(Vector(c) + e * r + t * w * q + Vector((0, 0, s * x))) for r, w in ((.055, .036), (.196, .024)) for q in (1, -1) for x in (-.012, .022)]), b, "steel", 0)

        # ---- doors: a pressed sill, a second rail and hinge stubs, so they read as doors when they lie about
        width = lambda u: 0.560 - 0.135 * (u - 2.0)                                       # noqa: E731
        for n, q in DOORS.items():
            b, at = f"canopy_{n}", lambda f, u, d=0.0: (f, u, width(u) - d)               # noqa: E731
            (f0, u0), (f1, u1) = q[0], q[1]
            top = lambda f: u0 + (u1 - u0) * (f - f0) / (f1 - f0)                         # noqa: E731
            v.part(f"canopy_sill_{n}", v.hull([at(f, top(f) + h, d) for f, h in ((f0 + .01, .01), (f1 - .03, .01), (f1 - (.24 if n == "gunner" else .03), .21), (f0 + .01, .21)) for d in (-.006, .050)]), b, "paint", 0)
            ring = [at(sum(p[0] for p in q) / len(q) * .035 + p[0] * .965, sum(p[1] for p in q) / len(q) * .035 + p[1] * .965, .030) for p in q]
            v.pipe(f"canopy_rail_{n}", ring, 0.030, b, "paint", 5, closed=True)
            m = (f0 + f1) / 2 - .12
            v.pipe(f"canopy_bar_{n}", [at(m, top(m) + .1, .03), at(m - .03, 2.70 if n == "gunner" else 3.32, .03)], 0.024, b, "paint", 5)
            for f in ((2.82, 3.24) if n == "gunner" else (1.30, 1.78)):
                v.box(f"canopy_stub_{n}{f}", at(f, 2.74 if n == "gunner" else 3.37, .03), (.09, .07, .06), b, "dark", 0)
        hole = self.jag([(-.33, 2.13), (-.36, 2.44), (-.22, 2.66), (.27, 2.68), (.36, 2.35), (.15, 2.16)], .05, .13)
        self.cut({"canopy_bulkhead"}, v.prism(hole, lambda a, b: (2.3, b, a), lambda a, b: (2.9, b, a)))

        # ---- two rocket pods burst open, the sensor smashed to a cup
        for n, l in (("r2", -2.26), ("l2", 2.26)):
            s = 1 if l > 0 else -1
            circle = lambda f, r, l=l: [(f, 1.55 + r * math.cos(a), l + r * math.sin(a)) for a in [math.tau * i / 14 for i in range(14)]]      # noqa: E731
            self.cut({f"pod_body_{n}"}, v.loft([circle(-.86, .178), circle(1.3, .178)]))
            split = self.jag([(1.2, 1.44), (.30, 1.40), (-.42, 1.52), (-.30, 1.68), (.35, 1.84), (1.2, 1.80)], .05, .14)
            self.cut({f"pod_body_{n}"}, v.prism(split, lambda a, b, l=l, s=s: (a, b, l + s * .02), lambda a, b, l=l, s=s: (a, b, l + s * .4)))
            for i, (y, x) in enumerate(((0, 0), (.10, .05), (-.02, .115), (-.11, .03), (.03, -.11))):
                e = self.rnd.uniform(.35, 1.02)
                v.pipe(f"pod_tube_{n}{i}", [(-.84, 1.55 + y, l + s * x), (.1, 1.55 + y, l + s * x), (e, 1.55 + y * 1.4 + self.rnd.uniform(-.05, .05), l + s * x * 1.5)], 0.044, f"pod_{n}", "steel", 6)
        cup = self.jag([(r * math.cos(a), 1.50 + r * math.sin(a)) for r, a in [(.17, math.tau * i / 9) for i in range(9)]], .02, .10)
        self.cut({"sensor_ball"}, v.prism(cup, lambda a, b: (4.93, 1.5 + (b - 1.5) * .7, a * .7), lambda a, b: (5.4, b, a)))

        # ---- legs, gun and sensor
        on = lambda *b: lambda o: o.vertex_groups[0].name in b                           # noqa: E731
        pv = self.spec["gear"]["main"]["pivot"]
        self.turn(on("gear_l", "wheel_l"), (pv[0], pv[1], pv[2]), Matrix.Translation(W(0, 0, .10)) @ rx(29) @ ry(-15))        # pushed up, still props the left side
        self.turn(on("gear_r", "wheel_r"), (pv[0], pv[1], -pv[2]), rx(62))
        self.turn(on("strut_l"), (1.55, 1.62, .60), rx(-26))
        self.turn(on("strut_r"), (1.55, 1.62, -.60), rx(-52))
        self.turn(on("gun_barrel"), (3.95, 0.56, 0), rz(9) @ rx(24))                       # the barrel kinked where it leaves the sleeve
        self.turn(lambda o: o.name != "gun_ring" and o.vertex_groups[0].name.startswith("gun_"), (3.30, 0.99, 0.06), Matrix.Translation(W(0, .20, 0)) @ rz(16) @ ry(-98) @ rx(-3))
        self.turn(lambda o: o.name == "gun_ring", (3.30, 0.92, 0), Matrix.Translation(W(0, .30, .02)) @ rx(4))
        self.turn(on("sensor_pitch"), (4.72, 1.52, 0), Matrix.Translation(W(-.27, .31, .04)) @ rx(12) @ rz(9))

        # ---- broken ends of the blades
        U = self.spec["rotor"]["up"]
        for i, R in ((1, 3.20), (2, 3.60), (3, 5.15)):
            a = math.radians(45 + 90 * i)
            to = lambda h, a=a: lambda x, y: (x * math.cos(a) - y * math.sin(a), U + h, x * math.sin(a) + y * math.cos(a))      # noqa: E731
            teeth = [(R + self.rnd.uniform(-.22, .26) * (1 if j % 2 else .5), -.45 + .9 * (j + (self.rnd.uniform(-.3, .3) if 0 < j < 11 else 0)) / 11) for j in range(12)]
            self.cut({f"blade_m_{i}"}, v.prism(teeth + [(7, .45), (7, -.45)], to(-.4), to(.4)))

        for i, tip, w in ((0, 6.2, .06), (3, 5.4, -.05), (2, 3.9, .04)):                  # split along the grain from the broken end
            a = math.radians(45 + 90 * i)
            to = lambda h, a=a: lambda x, y: (x * math.cos(a) - y * math.sin(a), U + h, x * math.sin(a) + y * math.cos(a))      # noqa: E731
            self.cut({f"blade_m_{i}"}, v.prism([(tip - 1.9, w), (tip - 1.1, w + .03), (tip, w + .06), (tip, w - .02), (tip - 1.2, w)], to(-.4), to(.4)))
        for i in (1, 2):                                                                 # their roots stay in the grips
            a, o = math.radians(45 + 90 * i), self.named(f"blade_cuff_{i}")
            to = lambda h, a=a: lambda x, y: (x * math.cos(a) - y * math.sin(a), U + h, x * math.sin(a) + y * math.cos(a))      # noqa: E731
            tear = [self.rnd.uniform(-.09, .12) for _ in range(14)]
            c = v.copy(o)
            c.name = f"hub_stub_{i}"
            v.meta[c.name] = v.meta[o.name]
            c.vertex_groups[0].name = "main_rotor"
            v.parts.append(c)
            for n, at, far in ((c.name, 0.94, 9), (o.name, 0.98, 0)):
                teeth = [(at + x, -.45 + .9 * j / 13) for j, x in enumerate(tear)]
                self.cut({n}, v.prism(teeth + [(far, .45), (far, -.45)], to(-.4), to(.4)))

        # ---- everything but the blades bends and settles, then the blades are laid down on that
        blades = [o for o in v.parts if o.name.startswith(("blade_c", "blade_m"))]
        v.parts[:] = [o for o in v.parts if o not in blades]
        skin = [Vector((-p.co.y, p.co.z, p.co.x)) for n in ("body_tub", "body_spine") for p in self.named(n).data.vertices]
        out = (0.0, 0.35, -0.9)
        for i, (root, side, run, L, Wd, turn) in enumerate((((-1.10, 2.44, -.55), (1, .1, 0), (-.1, .9, -.4), .42, .40, 105), ((0.10, 2.56, -.52), (1, 0, 0), (.1, .9, -.4), .34, .46, 80), ((0.84, 1.80, -.66), (.1, 1, 0), (.95, 0, -.3), .40, .42, 95),
                                                            ((-1.68, 1.70, -.60), (0, 1, 0), (-.95, .05, -.3), .46, .44, 100), ((-0.30, 1.18, -.65), (1, 0, 0), (0, -.55, -.8), .30, .55, 60), ((0.55, 1.28, -.66), (1, .3, 0), (.2, -.6, -.8), .26, .36, 70), ((3.60, 1.84, -.60), (1, 0, 0), (.1, .5, -.8), .30, .30, 80), ((3.00, 1.55, -.60), (0, 1, 0), (-.8, .1, -.5), .26, .24, 70), ((0.30, 1.98, -.66), (1, 0, 0), (0, -.1, -1), .34, .50, 14))):
            self.flap(f"flap_{i}", root, side, run, L, Wd, turn, skin, out)
        for n in ("body_tub", "body_spine", "engine_l", "engine_r", "wing_r", "tail_body", "tail_boom"):
            self.largest(self.named(n))
        self.bend(v.parts)
        still = [o for o in v.parts if o.vertex_groups[0].name not in self.w["loose"]]
        self.pose = WS.settle(np.array([(-p.co.y, p.co.z, p.co.x) for o in still for p in o.data.vertices]), self.w["com"])
        self.lay_blades()
        self.bend(blades)
        v.parts += blades
        self.number()
        n = {}
        for o in v.parts:
            k = o.name.rstrip("0123456789-_.")
            n[k] = n.get(k, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
        print("[largest]", ", ".join(f"{k} {t}" for k, t in sorted(n.items(), key=lambda x: -x[1])[:24]), flush=True)


def apply(v, spec):
    Wreck(v, spec).run()


manifest = WL.manifest
