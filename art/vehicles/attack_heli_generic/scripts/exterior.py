"""Attack helicopter stage 04: exterior detail on top of the approved shape.

Hatches and bands are cut from a slightly swollen copy of the body, so they follow its surface.
Panel lines and small rivets are painted later, in the normal map.
"""
import math

import bpy
import vehicle_lib as VL
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from vehicle_lib import W, between, grow, rect, rounded


class Skin:
    """A body shell kept in its uncut form."""

    def __init__(self, v, o):
        self.v, self.o = v, v.copy(o)
        me = self.o.data
        self.tree = BVHTree.FromPolygons([q.co.copy() for q in me.vertices], [list(p.vertices) for p in me.polygons])
        self.grown = {}

    def at(self, f, u, l, towards):
        """Surface point and outward normal, seen from far outside; towards is the outward direction."""
        d = W(*towards).normalized()
        h = self.tree.ray_cast(W(f, u, l) + d * 4, -d)
        assert h[0] is not None, f"no surface at {f}, {u}, {l}"
        n = h[1] if h[1].dot(d) > 0 else -h[1]
        back = lambda q: (-q.y, q.z, q.x)                                                 # noqa: E731
        return back(h[0]), back(n)

    def raised(self, d):
        if d not in self.grown:
            o = self.v.copy(self.o)
            for q, n in zip(o.data.vertices, [q.normal.copy() for q in o.data.vertices]):
                q.co += n * d
            self.grown[d] = o
        return self.v.copy(self.grown[d])

    def done(self):
        for o in (self.o, *self.grown.values()):
            bpy.data.objects.remove(o)


def build(v, X):
    """X: skins (tub, spine, engine_l, engine_r) and the layout values of build_vehicle.py."""
    S, SIDES, G, P, hw, SPEC = X.skins, X.SIDES, X.G, X.P, X.hw, X.SPEC
    TR, GUN, WI, SEN, RO = X.TR, X.GUN, X.WI, X.SEN, X.RO

    # ------------------------------------------------------------ helpers
    def cut(skin, d, solid):
        """Piece of the swollen skin inside a solid, only 2 cm deep so nothing shows inside the cockpit."""
        return v.boolean(v.boolean(skin.raised(d), solid, "INTERSECT"), skin.raised(-0.02))

    def rim(poly, step=0.13):
        """Bolt places along the long edges of an outline."""
        q = grow(poly, -0.022)
        return [p for a, b in zip(q, q[1:] + q[:1]) if abs(a[0] - b[0]) > abs(a[1] - b[1]) and math.dist(a, b) > 0.15 for p in between(a, b, max(2, round(math.dist(a, b) / step) + 1), 0.04)]

    def side_hatch(name, skin, poly, s, inner, d=0.006, r=0.03, colour="paint", bolts=False, latches=(), hinge=None, bevel=0.003):
        """Raised panel on a side: poly in (fwd, up). bolts along the long edges; latches at (fwd, up); hinge along 'top' or 'front'."""
        o = cut(skin, d, v.prism(rounded(poly, r, 3), lambda a, b: (a, b, s * inner), lambda a, b: (a, b, s * 1.6)))
        v.part(name, o, colour=colour, bevel=bevel)
        out = (0, 0, s)
        lift = lambda f, u, x=0.0: (lambda p, n: (tuple(a + b * (d + x) for a, b in zip(p, n)), n))(*skin.at(f, u, 0, out))              # noqa: E731
        if bolts:
            v.bolts(f"{name}_bolts", [lift(*q) for q in rim(poly)], 0.0075, 0.004, colour="dark", segs=6)
        for i, (f, u) in enumerate(latches):
            p, n = lift(f, u)
            v.box(f"{name}_latch{i}", tuple(a + b * 0.003 for a, b in zip(p, n)), (0.030, 0.055, 0.012), colour="dark", bevel=0.003, rot=(0, 0, 0))
        if hinge:
            u = max(p[1] for p in poly)
            fs = [p[0] for p in poly if p[1] > u - 1e-6]
            ends = [lift(f, u, 0.002)[0] for f in (min(fs) + 0.05, max(fs) - 0.05)]
            v.cyl(f"{name}_hinge", *ends, 0.009, colour="paint", segs=8)

    def top_hatch(name, skin, poly, d=0.006, r=0.03, colour="paint", bolts=False, u0=1.9, bevel=0.003):
        v.part(name, cut(skin, d, v.prism(rounded(poly, r, 3), lambda a, b: (a, u0, b), lambda a, b: (a, 5, b))), colour=colour, bevel=bevel)
        if bolts:
            spots = rim(poly)
            v.bolts(f"{name}_bolts", [(tuple(a + b * d for a, b in zip(p, n)), n) for p, n in (skin.at(f, 0, l, (0, 1, 0)) for f, l in spots)], 0.0075, 0.004, colour="dark", segs=6)

    def band(name, skin, f, w=0.035, d=0.006, lo=0.0, hi=5.0):
        """Raised strap round a shell."""
        v.part(name, cut(skin, d, v.hull([(f + a, u, l) for a in (-w / 2, w / 2) for u in (lo, hi) for l in (-2, 2)])), bevel=0.002)

    def grille(name, skin, f0, f1, u0, u1, s, slats=6, tilt=1):
        """Dark opening with slanted slats on a side."""
        side_hatch(f"{name}_back", skin, rect(f0, u0, f1, u1), s, 0.12, 0.003, 0.02, "rubber", bevel=0)
        for i in range(slats):
            u = u0 + (u1 - u0) * (i + 0.5) / slats
            a, b = skin.at(f0 + .01, u, 0, (0, 0, s))[0], skin.at(f1 - .01, u, 0, (0, 0, s))[0]
            h = (u1 - u0) / slats
            v.part(f"{name}_slat{i}", v.hull([(p[0], p[1] + y, p[2] + s * x) for p in (a, b) for y, x in ((h * .30, -.004), (h * .42, -.004), (-h * .34, .022), (-h * .22, .024))]), bevel=0)

    def strip(name, skin, f, u, s, size=(0.30, 0.045)):
        """Formation light strip."""
        L, H = size
        side_hatch(name, skin, rect(f - L / 2, u - H / 2, f + L / 2, u + H / 2), s, 0.12, 0.008, 0.012, "strip")

    tub, spine = S["tub"], S["spine"]

    # ------------------------------------------------------------ cockpit body and nose
    for k, s in SIDES.items():
        side_hatch(f"cheek_bay_{k}", tub, [(4.10, 1.30), (4.10, 1.72), (3.98, 1.80), (3.10, 1.80), (3.10, 1.30)], s, 0.25, 0.014, 0.05, bolts=True, latches=((3.95, 1.36), (3.60, 1.36), (3.25, 1.36)), hinge=True, bevel=0.005)
        side_hatch(f"nose_panel_{k}", tub, [(4.62, 1.34), (4.62, 1.58), (4.24, 1.68), (4.24, 1.34)], s, 0.12, bolts=True)
        side_hatch(f"bay_mid_{k}", tub, rect(2.05, 1.26, 2.52, 1.76), s, 0.30, bolts=True, latches=((2.13, 1.51),))
        side_hatch(f"bay_ammo_{k}", tub, rect(0.12, 1.18, 1.02, 1.80), s, 0.30, 0.010, 0.05, bolts=True, latches=((0.30, 1.24), (0.84, 1.24)), hinge=True, bevel=0.005)
        side_hatch(f"bay_rear_{k}", tub, rect(-0.72, 1.20, -0.08, 1.78), s, 0.30, bolts=True, latches=((-0.62, 1.49), (-0.18, 1.49)))
        grille(f"vent_low_{k}", tub, -1.62, -1.06, 1.50, 1.86, s, 6)
        side_hatch(f"bay_tail_{k}", tub, [(-2.72, 1.62), (-2.72, 2.06), (-2.06, 2.06), (-2.06, 1.50), (-2.36, 1.50)], s, 0.15, bolts=True, latches=((-2.13, 1.80),))
        side_hatch(f"bay_low_{k}", tub, rect(-1.58, 1.18, -1.00, 1.42), s, 0.30, bolts=True)
        side_hatch(f"boom_panel_{k}", tub, rect(-4.16, 1.78, -3.62, 2.06), s, 0.08, bolts=True)
        side_hatch(f"boom_panel2_{k}", tub, rect(-4.62, 1.84, -4.34, 2.06), s, 0.06, bolts=True)
        strip(f"glow_nose_{k}", tub, 2.82, 1.88, s, (0.36, 0.045))
        strip(f"glow_boom_{k}", tub, -3.30, 2.02, s, (0.40, 0.045))
        # flare dispenser: a boxed frame with rows of dark cells
        p, n = tub.at(-3.32, 1.80, 0, (0, 0, s))
        v.box(f"flare_box_{k}", (p[0], p[1], p[2] + s * 0.015), (0.36, 0.24, 0.10), colour="dark", bevel=0.008)
        for i in range(6):
            for j in range(4):
                v.box(f"flare_cell_{k}{i}{j}", (p[0] - .130 + i * .052, p[1] - .075 + j * .050, p[2] + s * 0.0655), (0.038, 0.036, 0.003), colour="rubber", bevel=0)
        # warning sensors at the corners, air-data probe, drain and grab handles
        for i, (f, u, r) in enumerate(((4.42, 1.80, .048), (-2.95, 2.14, .042))):
            p, n = tub.at(f, u, 0, (0, 0, s))
            v.turned(f"warner_{k}{i}", p, [(r * 1.35, -.02), (r * 1.35, .012), (r, .018), (r, .045), (r * .75, .070), (0, .080)], (0.55 if not i else -0.55, 0.1, s), colour="dark", segs=16)
        a, n = tub.at(3.80, 1.20, 0, (0, 0, s))
        v.pipe(f"probe_{k}", [a, (a[0], a[1], a[2] + s * .11), (a[0] + .30, a[1], a[2] + s * .11)], 0.013, colour="dark", segs=8)
        v.turned(f"probe_base_{k}", a, [(.040, -.02), (.040, .010), (.022, .028), (0, .030)], n, colour="dark", segs=16)
        for i, (f, u) in enumerate(((-1.85, 1.98), (0.62, 1.93))):
            q = [tub.at(f + a, u, 0, (0, 0, s))[0] for a in (-.09, .09)]
            v.pipe(f"grab_{k}{i}", [q[0], (q[0][0], q[0][1], q[0][2] + s * .045), (q[1][0], q[1][1], q[1][2] + s * .045), q[1]], 0.009, colour="dark", segs=6)
        # filler cap
        p, n = tub.at(-0.40, 1.92, 0, (0, 0, s))
        v.turned(f"filler_{k}", p, [(0, .012), (.055, .012), (.062, .006), (.062, -.02)], n, colour="dark", segs=20)
    for i, f in enumerate((-2.86, -4.80)):
        band(f"boom_band_{i}", tub, f, hi=2.7)
    band("nose_band", tub, 4.18, 0.028, 0.004, hi=1.99)
    top_hatch("nose_hatch", tub, [(4.60, .16), (4.60, -.16), (4.22, -.30), (4.22, .30)], bolts=True, u0=1.6)

    # belly: hatches, tie-down rings, blade aerials, red beacon
    for i, (f0, f1, w) in enumerate(((1.92, 2.36, .30), (0.10, 1.10, .30), (-0.80, -0.05, .30))):
        poly = rounded(rect(f0, -w, f1, w), 0.03, 3)
        v.part(f"belly_hatch_{i}", cut(tub, 0.006, v.prism(poly, lambda a, b: (a, 0.5, b), lambda a, b: (a, 1.1, b))), bevel=0.003)
    v.turned("beacon_low", (-0.95 + .02, tub.at(-0.93, 0, 0, (0, -1, 0))[0][1], 0), [(.065, .01), (.065, -.015), (.05, -.02), (.045, -.06), (.025, -.08), (0, -.083)], (0, 1, 0), colour="red", segs=18)
    v.box("aerial_boom", (-3.70, tub.at(-3.70, 0, 0, (0, -1, 0))[0][1] - .07, 0), (0.20, 0.18, 0.022), top=(1.5, 1), bevel=0.005)
    v.turned("lamp_ring", (2.55, .888, 0), [(.105, .02), (.105, -.025), (.090, -.040), (.076, -.040), (.076, .01)], (0, 1, 0), colour="dark", segs=24)
    for f in (-1.25,):
        u = tub.at(f, 0, 0, (0, -1, 0))[0][1]
        v.ring(f"tie_{f}", (f, u - .020, 0), 0.032, 0.008, "left", "body", "steel", 14, 6)

    # ------------------------------------------------------------ canopy: bolted frames, wipers, mirrors, wire cutters
    for k, s in SIDES.items():
        for n, O in (("gunner", G), ("pilot", P)):
            bone = f"canopy_{n}" if k == "l" else "body"
            q = [O[c] for c in (("foot", "base", "brow", "roof") if n == "gunner" else ("foot", "low", "base", "brow", "roof"))]
            ring = grow(q, -0.024)
            out = (0, 0.133, s * 0.991)
            v.bolts(f"frame_bolts_{n}_{k}", [((f, u, s * (hw(u) + .001)), out) for a, b in (*zip(ring[:-2], ring[1:-1]), (ring[-1], ring[0])) for f, u in between(a, b, max(3, round(math.dist(a, b) / 0.13)), 0.05)], 0.0075, 0.004, bone, "dark", 6)
            br, rf = O["brow"], O["roof"]
            for i, t in enumerate((0.22, 0.78)):                                              # roof hinges
                f, u = br[0] + (rf[0] - br[0]) * t, br[1] + (rf[1] - br[1]) * t
                if k == "l":
                    v.cyl(f"canopy_hinge_{n}{i}", (f - .05, u + .004, s * hw(u)), (f + .05, u + .004, s * hw(u)), 0.014, colour="dark", segs=10, bevel=0.002)
    for n, O in (("gunner", G), ("pilot", P)):
        b, t = Vector((*O["base"], 0)), Vector((*O["brow"], 0))
        d = (t - b).normalized()
        nrm = Vector((-d.y, d.x, 0)) * (-1 if -d.y < 0 else 1)
        nrm = nrm if nrm.y > 0 else -nrm
        at = lambda c, l, h=0.0: (lambda q: (q.x, q.y, l))(b + d * c + nrm * h)              # noqa: E731
        L = (t - b).length
        v.cyl(f"wiper_axle_{n}", at(.03, .36, -.01), at(.03, .36, .045), 0.016, colour="dark", segs=12)
        v.pipe(f"wiper_arm_{n}", [at(.03, .36, .038), at(.066, .06, .030)], 0.007, colour="dark", segs=6)
        v.part(f"wiper_blade_{n}", v.hull([at(.066 + q, l, h) for l in (.30, -.26) for q in (-.007, .007) for h in (.006, .026)]), colour="rubber", bevel=0)
        v.bolts(f"screen_bolts_{n}", [(at(c, l, .001), tuple(nrm)) for l0 in (1, -1) for c in between((.05,), (L - .05,), 7) for c in c for l in (l0 * (hw(b.y + d.y * c) - .024),)], 0.0075, 0.004, colour="dark", segs=6)
    v.part("roof_beam", v.hull([(f, u + h, q) for f, u in ((1.93, 3.318), (1.12, 3.386)) for h in (-.018, .014) for q in (-.028, .028)]), bevel=0.005)
    v.part("wire_cutter_top", v.hull([(f, u, q) for f, u in ((1.62, 3.34), (1.20, 3.38), (1.38, 3.53), (1.31, 3.53)) for q in (-.010, .010)]), colour="dark", bevel=0.003)
    v.part("wire_cutter_low", v.hull([(f, u, q) for f, u in ((3.95, 1.00), (3.70, 0.94), (3.90, 0.80), (3.86, 0.80)) for q in (-.010, .010)]), colour="dark", bevel=0.003)
    for s in (1, -1):                                                                       # mirrors on the front frame
        a = tub.at(4.24, 0, s * .40, (0, 1, 0))[0]
        v.pipe(f"mirror_arm_{s}", [a, (4.27, 2.11, s * .57)], 0.014, colour="dark", segs=6)
        v.box(f"mirror_{s}", (4.27, 2.15, s * .61), (0.055, 0.125, 0.095), colour="dark", bevel=0.008)

    # ------------------------------------------------------------ engines
    for k, s in SIDES.items():
        e = S[f"engine_{k}"]
        side_hatch(f"cowl_front_{k}", e, rect(-0.38, 2.74, 0.26, 3.20), s, 0.85, 0.008, 0.05, latches=((-0.28, 2.79), (-0.06, 2.79), (0.16, 2.79)), hinge=True, bevel=0.005)
        side_hatch(f"cowl_rear_{k}", e, rect(-1.24, 2.74, -0.44, 3.20), s, 0.85, 0.008, 0.05, latches=((-1.12, 2.79), (-0.84, 2.79), (-0.56, 2.79)), hinge=True, bevel=0.005)
        for i, f in enumerate((0.36, -1.36)):
            band(f"cowl_band_{k}{i}", e, f, 0.030, 0.006)
        v.turned(f"intake_lip_{k}", (0.715, 2.98, s * .82), [(.205, -.02), (.208, .012), (.216, .022), (.226, .016), (.230, 0), (.228, -.02)], (1, 0, 0), colour="dark", segs=32)
        v.turned(f"intake_cone_{k}", (0.40, 2.98, s * .82), [(.085, 0), (.075, .08), (.045, .15), (0, .175)], (1, 0, 0), colour="steel", segs=20)
        for i in range(8):
            a = 2 * math.pi * i / 8
            c, w = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
            o = Vector((0.40, 2.98, s * .82))
            v.part(f"intake_vane_{k}{i}", v.hull([tuple(o + Vector((x, 0, 0)) + c * r + w * q) for x in (0, .09) for r in (.07, .216) for q in (-.007, .007)]), colour="dark", bevel=0)
        top_hatch(f"cowl_top_{k}", e, rect(-1.10, s * .72, -0.70, s * .92), 0.004, 0.02, "rubber", u0=3.1, bevel=0)
        for i in range(6):                                                                   # cooling louvres
            f = -1.06 + i * .064
            u = e.at(f, 0, s * .82, (0, 1, 0))[0][1]
            v.part(f"cowl_louvre_{k}{i}", v.hull([(f + a, u + h, s * l) for l in (.73, .91) for a, h in ((-.018, .002), (.030, .002), (-.018, .026), (-.010, .028))]), bevel=0)
        # exhaust: rim, turning vanes and a heat shield on the body
        for j, u in enumerate((3.00, 3.12)):
            v.part(f"exhaust_vane_{k}{j}", v.hull([(f, u + q, s * l) for f, l0, l1 in ((-2.20, 1.032, 1.287), (-2.06, .985, 1.24)) for l in (l0, l1) for q in (-.009, .009)]), colour="dark", bevel=0)
        for i, f in enumerate((0.20, -1.05)):                                                 # mounting struts under the cowl
            v.cyl(f"engine_strut_{k}{i}", (f, 2.60, s * .74), (f - .02, 2.20, s * .50), 0.032, colour="dark", segs=10)
            p, n = spine.at(f - .01, 2.40, s * .62, (.02, .40, s * .24))                        # foot plate where the strut meets the body
            v.turned(f"engine_strut_foot_{k}{i}", p, [(.030, -.02), (.062, -.02), (.062, .008), (.050, .014), (.030, .014)], n, colour="dark", segs=16, closed=True)

    # ------------------------------------------------------------ spine: walkway, vents, aerials
    for k, s in SIDES.items():
        grille(f"spine_vent_{k}", spine, -2.42, -1.98, 2.40, 2.70, s, 5)
    top_hatch("spine_hatch_0", spine, rect(-0.95, -.22, -0.45, .22), bolts=True, u0=3.2)
    top_hatch("spine_hatch_1", spine, rect(-1.42, -.20, -1.06, .20), bolts=True, u0=3.0)
    top_hatch("spine_hatch_2", spine, rect(0.45, -.26, 0.95, .26), bolts=True, u0=3.2)
    band("spine_band", spine, -1.56, 0.030, 0.005, lo=2.35)
    c = spine.at(-2.62, 0, 0, (0, 1, 0))[0]
    v.turned("nav_dome", (c[0], c[1] - .02, 0), [(.11, 0), (.11, .035), (.095, .055), (.05, .075), (0, .08)], (0, 1, 0), colour="paint", segs=24)
    # ------------------------------------------------------------ boom: drive shaft cover, whip aerial
    ring = lambda f, u, r: [(f, u + r * y, r * 1.15 * x) for x, y in ((-1, -.9), (-1, .25), (-.72, .75), (-.25, 1), (.25, 1), (.72, .75), (1, .25), (1, -.9))]      # noqa: E731
    tops = [(f, tub.at(f, 0, 0, (0, 1, 0))[0][1]) for f in (-3.20, -5.62)]
    v.part("shaft_cover", v.loft([ring(tops[0][0], tops[0][1] + .02, .085), ring(tops[1][0], tops[1][1] + .02, .075)]), bevel=0.004)
    for i in range(5):
        t = (i + .5) / 5
        f, u = (a + (b - a) * t for a, b in zip(*tops))
        v.part(f"shaft_strap_{i}", v.loft([ring(f + q, u + .02, .091 - .010 * t) for q in (.018, -.018)]), colour="dark", bevel=0)
    # ------------------------------------------------------------ tail: bolted duct lip, fin panels, lights, stabiliser fittings
    c, r = TR["centre"], TR["radius"]
    ro = r + .025 + .034
    for s in (1, -1):
        v.bolts(f"duct_bolts_{s}", [((c[0] + ro * math.sin(a), c[1] + ro * math.cos(a), s * .205), (0, 0, s)) for a in [2 * math.pi * i / 36 for i in range(36)]], 0.0085, 0.005, colour="dark", segs=6)
        v.box(f"stab_root_{s}", (-5.10, 2.02, s * .255), (0.62, 0.10, 0.10), bevel=0.02)
        v.bolts(f"stab_bolts_{s}", [((f, 2.07, s * .255), (0, 1, 0)) for f in (-4.88, -5.10, -5.32)], 0.011, 0.007, colour="steel")
        v.box(f"stab_end_{s}", (-5.25, 2.02, s * 1.63), (0.60, 0.13, 0.020), bevel=0.008)
        v.sheet(f"fin_panel_{s}", rounded([(-7.62, 3.20), (-7.62, 3.72), (-7.10, 3.72), (-6.86, 3.36), (-6.86, 3.20)], .03, 3), X.fin_face(s, 0.010), (0, 0, -s), 0.03, bevel=0.004)
        v.bolts(f"fin_bolts_{s}", [(X.fin_face(s, 0.010)(f, u), (0, 0, s)) for u, f0, f1 in ((3.225, -7.59, -6.89), (3.695, -7.59, -7.13)) for f in [f0 + (f1 - f0) * i / 5 for i in range(6)]], 0.0085, 0.005, colour="dark", segs=6)
        for i, l in enumerate((.55, 1.0)):
            v.pipe(f"wick_{s}{i}", [(-5.50, 2.02, s * l * 1.4), (-5.64, 2.015, s * l * 1.4)], 0.004, colour="dark", segs=5)
    v.box("tail_light_box", (-7.90, 3.70, 0), (0.10, 0.11, 0.055), colour="dark", bevel=0.012)
    v.turned("tail_light", (-7.95, 3.70, 0), [(.026, 0), (.026, .015), (.016, .032), (0, .036)], (-1, 0, 0), colour="lamp", segs=14)
    v.turned("beacon_top", (-7.50, 3.99, 0), [(.040, 0), (.040, .02), (.034, .026), (.030, .07), (.016, .088), (0, .09)], (0, 1, 0), colour="red", segs=16)
    v.pipe("whip", [(-7.76, 3.98, 0), (-7.80, 4.45, 0)], 0.006, colour="dark", segs=5)
    v.cyl("whip_base", (-7.758, 3.97, 0), (-7.765, 4.05, 0), 0.016, colour="dark", segs=10)
    v.pipe("tail_bumper", [(-6.90, 1.24, 0), (-7.04, 1.00, 0), (-7.34, 1.00, 0), (-7.46, 1.20, 0)], 0.024, colour="dark", segs=8)

    # ------------------------------------------------------------ rotor head and blades
    U = RO["up"]
    for i, a in enumerate(X.BLADES):
        d, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        q = lambda R_, w, h: tuple(d * R_ + t * w + Vector((0, U + h, 0)))                   # noqa: E731
        for R_ in (.43, .64):
            for w in (-.045, .045):
                v.cyl(f"grip_bolt_{i}{R_}{w}", q(R_, w, -.085), q(R_, w, .085), 0.022, "main_rotor", "steel", 10, bevel=0.003)
        v.cyl(f"damper_{i}", q(.27, -.13, .0), q(.60, -.135, .0), 0.030, "main_rotor", "dark", 12)
        for r0, r1, w0, w1 in ((.555, .635, -.085, -.170), (.195, .255, -.060, -.155)):
            v.part(f"damper_lug_{i}{r0}", v.hull([q(a_, b_, h) for a_ in (r0, r1) for b_ in (w0, w1) for h in (-.028, .028)]), "main_rotor", "steel", 0.006)
        v.cyl(f"damper_rod_{i}", q(.20, -.125, .0), q(.30, -.13, .0), 0.014, "main_rotor", "steel", 8)
        for e in (q(.25, .13, 3.78 - U), q(.42, .145, -.035)):
            v.cyl(f"link_end_{i}{e[1]:.2f}", tuple(Vector(e) - t * .032), tuple(Vector(e) + t * .032), 0.034, "main_rotor", "steel", 12, bevel=0.004)
        ch, tip = RO["chord"], RO["radius"]
        b = f"blade_{i + 1}"
        v.part(f"blade_edge_{i}", v.loft([[q(R_, ch * x, y) for x, y in ((.505, 0), (.44, .024), (.36, .0325), (.36, .0285), (.36, -.0195), (.44, -.014))] for R_ in (1.42, tip - .46)]), b, "steel", 0, 45)
        for R_ in (3.4, 4.0):
            v.part(f"trim_tab_{i}{R_}", v.hull([q(R_ + x, -ch * .5 - w, h) for x in (-.18, .18) for w in (-.02, .05) for h in (-.0025, .0025)]), b, "dark", 0)
    v.bolts("hub_bolts", [((.185 * math.cos(a), U + .108, .185 * math.sin(a)), (0, 1, 0)) for a in [2 * math.pi * (i + .5) / 12 for i in range(12)]], 0.016, 0.014, "main_rotor", "steel")
    v.turned("hub_cap", (0, U + .14, 0), [(.085, 0), (.085, .008), (.05, .010), (0, .010)], (0, 1, 0), "main_rotor", "steel", 20)
    v.bolts("mast_bolts", [((.365 * math.cos(a), 3.49, .365 * math.sin(a)), (math.cos(a), .4, math.sin(a))) for a in [2 * math.pi * i / 14 for i in range(14)]], 0.009, 0.006, colour="dark", segs=6)
    v.turned("swash_low", (0, 3.655, 0), [(.14, 0), (.265, 0), (.275, .02), (.265, .05), (.14, .05)], (0, 1, 0), colour="steel", segs=28)
    for i in range(3):                                                                       # control rods into the still half of the swashplate
        a = math.radians(30 + 120 * i)
        v.cyl(f"servo_{i}", (.33 * math.cos(a), 3.50, .33 * math.sin(a)), (.245 * math.cos(a), 3.68, .245 * math.sin(a)), 0.020, colour="steel", segs=8)

    # ------------------------------------------------------------ gun: feed chute, recoil springs, ring bolts, brake slots
    gx, g = GUN["yaw"][0], GUN["pitchUp"]
    v.bolts("gun_ring_bolts", [((gx + .225 * math.cos(a), .79 + .012, .225 * math.sin(a)), (0, -1, 0)) for a in [2 * math.pi * i / 16 for i in range(16)]], 0.010, 0.008, "gun_yaw", "steel", 6)
    for q in (1, -1):
        v.cyl(f"gun_spring_{q}", (gx + .38, g + .045, q * .062), (gx + .66, g + .045, q * .062), 0.019, "gun_pitch", "steel", 10)
        for i in range(7):
            v.ring(f"gun_coil_{q}{i}", (gx + .41 + i * .036, g + .045, q * .062), 0.021, 0.0045, "fwd", "gun_pitch", "dark", 10, 4)
        v.cyl(f"gun_side_bolt_{q}", (gx - .10, g + .02, q * .098), (gx - .10, g + .02, q * .112), 0.022, "gun_pitch", "steel", 10)
        for i in range(3):
            v.box(f"brake_slot_{q}{i}", (GUN["muzzle"] - .125 + i * .038, g, q * .046), (0.018, 0.040, 0.008), "gun_barrel", "rubber", 0)
    v.box("gun_motor", (gx - .12, g - .095, 0), (0.20, 0.06, 0.12), "gun_pitch", "steel", 0.012)
    v.box("gun_yoke", (gx + .655, g + .030, 0), (0.030, 0.075, 0.175), "gun_pitch", "dark", 0.008)
    v.ring("gun_barrel_clamp", (gx + .64, g, 0), 0.044, 0.014, "fwd", "gun_pitch", "dark", 18, 6)
    # ammunition chute: links on the gun side only, so it turns with the gun
    path = VL.spline([(gx + .24, g + .12, .02), (gx + .20, g + .155, .03), (gx + .10, g + .175, .035), (gx + .01, g + .180, .02)], 3)
    for i, p in enumerate(path):
        nx = path[min(i + 1, len(path) - 1)]
        pv = path[max(i - 1, 0)]
        ang = math.degrees(math.atan2(nx[1] - pv[1], nx[0] - pv[0]))
        v.box(f"gun_chute_{i}", tuple(p), (0.030, 0.034, 0.115), "gun_pitch", "dark" if i % 2 else "steel", 0.004, rot=(0, -ang, 0))

    # ------------------------------------------------------------ sensor ball: side caps, visor, screws
    f, u, _ = SEN["at"]
    R = SEN["radius"]
    for q in (1, -1):
        v.turned(f"sensor_cap_{q}", (f, u, q * .215), [(.095, -.03), (.095, .006), (.080, .011), (0, .011)], (0, 0, q), "sensor_pitch", "dark", 24)
        v.bolts(f"sensor_bolts_{q}", [((f + .062 * math.cos(a), u + .062 * math.sin(a), q * .226), (0, 0, q)) for a in [2 * math.pi * i / 6 for i in range(6)]], 0.009, 0.005, "sensor_pitch", "steel", 6)
    v.bolts("sensor_face_bolts", [((f + .170, u + .128 * math.sin(a), .128 * math.cos(a)), (1, 0, 0)) for a in [2 * math.pi * (i + .5) / 10 for i in range(10)]], 0.007, 0.004, "sensor_pitch", "steel", 6)

    v.ring("sensor_collar", (f - .088, u, 0), R + .007, 0.016, "fwd", "body", "dark", 32, 8)

    # ------------------------------------------------------------ wings, pylons, rocket pods
    for k, s in SIDES.items():
        w = S[f"wing_{k}"]
        top_hatch(f"wing_walk_{k}", w, rect(-.22, s * .86, .30, s * 1.20) if s > 0 else rect(-.22, -1.20, .30, -.86), 0.003, 0.03, "tread", u0=WI["up"], bevel=0)
        v.part(f"wing_root_{k}", v.hull([(f_, WI["up"] + h, s * l) for f_, h, l in ((.72, 0, .60), (-.70, 0, .60), (.50, .15, .60), (-.44, .12, .60), (.50, -.13, .60), (-.44, -.11, .60), (.62, 0, .78), (-.60, 0, .78), (.40, .105, .78), (-.36, .07, .78), (.40, -.09, .78), (-.36, -.07, .78))]), bevel=0.01)
        v.turned(f"nav_cover_{k}", (0.26, WI["up"], s * WI["span"]), [(.040, -.02), (.040, .012), (.032, .018), (.028, .018), (.028, -.02)], (0, 0, s), colour="dark", segs=16, closed=True)
        v.box(f"wing_tip_{k}", (0.02, WI["up"], s * (WI["span"] + .012)), (0.34, 0.055, 0.035), bevel=0.012)
        top_hatch(f"glow_wing_{k}", w, rect(-.18, min(s * 2.33, s * 2.38), .10, max(s * 2.33, s * 2.38)), 0.006, 0.012, "strip", u0=WI["up"])
        top_hatch(f"wing_panel_{k}", w, rect(-.24, min(s * 1.42, s * 2.10), .22, max(s * 1.42, s * 2.10)), 0.004, 0.03, bolts=True, u0=WI["up"])
    for n, l in X.PODS.items():
        b, (f0, f1), pu, pr = f"pod_{n}", WI["podFwd"], WI["podUp"], WI["podRadius"]
        for i, f_ in enumerate((-.45, -.70)):
            v.ring(f"pod_band_{n}{i}", (f_, pu, l), pr + .002, 0.010, "fwd", b, "dark", 24, 4)
        v.turned(f"pod_nose_{n}", (f1 - .055, pu, l), [(pr + .001, 0), (pr + .008, .008), (pr + .008, .040), (pr * .97, .058), (pr * .88, .062), (pr * .88, .052)], (1, 0, 0), b, "dark", 28)
        for i in range(7):                                                                   # open tubes: rims in front, nozzles behind
            x, y = (0, 0) if not i else (math.cos(math.radians(60 * i)), math.sin(math.radians(60 * i)))
            at = (pu + y * pr * .60, l + x * pr * .60)
            v.turned(f"tube_rim_{n}{i}", (f1 - .004, *at), [(pr * .235, 0), (pr * .275, 0), (pr * .275, .014), (pr * .235, .014)], (1, 0, 0), b, "steel", 11, closed=True)
            v.turned(f"tube_back_{n}{i}", (f0 + .004, *at), [(pr * .20, .003), (pr * .25, .012), (pr * .25, 0)], (-1, 0, 0), b, "steel", 12)
            v.cyl(f"tube_dark_{n}{i}", (f0 + .004, *at), (f0 - .0005, *at), pr * .20, b, "rubber", 12)
        for f_ in (.22, -.18):                                                               # lugs and sway braces
            v.box(f"pod_lug_{n}{f_}", (f_, pu + pr + .012, l), (0.07, 0.05, 0.055), b, "steel", 0.006)
            for q in (1, -1):
                v.cyl(f"pod_brace_{n}{f_}{q}", (f_, pu + pr + .100, l + q * .020), (f_, pu + pr * .78, l + q * pr * .52), 0.019, b, "dark", 10)
                v.box(f"pod_brace_foot_{n}{f_}{q}", (f_, 1.814, l + q * .041), (0.080, 0.075, 0.014), b, "dark", 0.004)
                v.box(f"pod_pad_{n}{f_}{q}", (f_, pu + pr * .86, l + q * pr * .54), (0.075, 0.020, 0.060), b, "dark", 0.004, rot=(-q * 33, 0, 0))
        v.bolts(f"pylon_bolts_{n}", [((f_, 1.96, l + q * .044), (0, 0, q)) for q in (1, -1) for f_ in (.28, .10, -.10, -.28)], 0.010, 0.006, b, "steel", 6)

    # ------------------------------------------------------------ landing gear: brakes, hoses, bolts, torque links
    gm = SPEC["gear"]["main"]
    for k, s in SIDES.items():
        wh = gm["wheel"]
        v.turned(f"brake_disc_{k}", (wh[0], wh[1], s * (wh[2] - .085)), [(0, 0), (.165, 0), (.165, .018), (0, .018)], (0, 0, s), f"wheel_{k}", "steel", 24)
        v.box(f"brake_caliper_{k}", (wh[0] + .125, wh[1] + .085, s * (wh[2] - .080)), (0.10, 0.12, 0.060), f"gear_{k}", "dark", 0.012)
        v.bolts(f"wheel_bolts_{k}", [((wh[0] + .125 * math.cos(a), wh[1] + .125 * math.sin(a), s * (wh[2] + .020)), (0, 0, s)) for a in [2 * math.pi * i / 8 for i in range(8)]], 0.013, 0.012, f"wheel_{k}", "steel", 6)
        v.turned(f"wheel_cap_{k}", (wh[0], wh[1], s * (wh[2] + .045)), [(.060, 0), (.060, .025), (.040, .035), (0, .036)], (0, 0, s), f"wheel_{k}", "dark", 18)
        pv = gm["pivot"]
        along = lambda t, off: (pv[0] + (wh[0] - pv[0]) * t - .74 * off, pv[1] + (wh[1] - pv[1]) * t + .67 * off, s * (.66 + .235 * t))      # noqa: E731
        v.pipe(f"brake_hose_{k}", [along(t, off) for t, off in ((.02, .06), (.12, .100), (.36, .092), (.62, .082), (.86, .074))] + [(wh[0] - .02, wh[1] + .13, s * .935), (wh[0] + .10, wh[1] + .145, s * .965)], 0.011, f"gear_{k}", "rubber", 7)
        for i, (t, off) in enumerate(((.22, .092), (.62, .078))):
            v.box(f"gear_clip_{k}{i}", along(t, off), (0.040, 0.040, 0.045), f"gear_{k}", "steel", 0.004, rot=(0, 48, 0))
        v.bolts(f"strut_bolts_{k}", [((f_, u_, s * .702), (0, 0, s)) for f_, u_ in ((1.49, 1.48), (1.61, 1.48), (1.51, 1.68), (1.59, 1.68))], 0.012, 0.008, colour="steel", segs=6)
        v.ring(f"tow_ring_{k}", (wh[0], wh[1] - .10, s * .90), 0.030, 0.008, "left", f"gear_{k}", "steel", 14, 6)
    pv = SPEC["gear"]["tail"]["pivot"]
    v.cyl("tail_damper", (-5.76, 1.74, 0), (-6.05, 1.04, 0), 0.030, "gear_tail", "paint", 12)
    v.cyl("tail_damper_rod", (-6.03, 1.08, 0), (-6.195, .72, 0), 0.017, "gear_tail", "lamp", 10)
    v.cyl("tail_cross", (-6.02, 1.00, -.08), (-6.02, 1.00, .08), 0.020, "gear_tail", "dark", 8)
    for q in S.values():
        q.done()
