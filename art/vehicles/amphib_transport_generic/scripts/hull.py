"""Hull: watertight shell with an open well for the passengers, bow ramp with its rams, deck, sides, stern and bottom."""
import math

import boat_parts as BP
from vehicle_lib import between, rect, rounded

SIDES = (("l", 1), ("r", -1))


class Shape:
    """Sizes the other modules share."""

    def __init__(self, spec):
        D, R = spec["dimensions"], spec["ramp"]
        self.Y, self.DECK, self.BOT, self.FL, self.WH = D["half"], D["deck"], D["bottom"], D["floor"], D["wellHalf"]
        self.F0, self.F1, self.ROOF = D["wellBack"], D["wellFront"], D["roof"]
        self.T = spec["turret"]
        a = math.radians(R["shutDeg"])
        self.h, self.d, self.n, self.len, self.half = R["hinge"], (math.cos(a), math.sin(a)), (math.sin(a), -math.cos(a)), R["length"], R["half"]
        self.WHEELS = (spec["wheel"]["front"], spec["wheel"]["rear"])
        self.ARCH = 0.86                                                                   # half length of a wheel opening

    def ramp(self, t, x, l):
        """Point on the shut ramp: t up its length, x out from its hinge line (+ outside), l left."""
        return (self.h[0] + self.d[0] * t + self.n[0] * x, self.h[1] + self.d[1] * t + self.n[1] * x, l)

    def dry(self):
        """The open room below the waterline (contract, Boats): from the back of the cab to the shut ramp."""
        a, b = self.ramp(.02, -.03, 0), self.ramp(self.len - .03, -.03, 0)
        back = self.F0 - 1.90
        return {"half": .90, "profile": [[round(z, 3), round(y, 3)] for z, y in ((back, self.FL - .005), (a[0], self.FL - .005), (b[0], b[1]), (back, b[1]))]}

    def side(self, f):
        """Half width of the hull at f: the bow draws in ahead of the front wheels."""
        return self.Y if f <= 3.06 else self.Y - 0.30 * (f - 3.06) / 1.44


def build(v, S, spec):
    Y, DECK, BOT, FL = S.Y, S.DECK, S.BOT, S.FL
    slab = lambda poly, a, b: v.prism(poly, lambda f, u: (f, u, a), lambda f, u: (f, u, b))    # noqa: E731
    tip = S.ramp(S.len, 0, 0)
    body = slab([(-4.20, 0.98), (-3.70, BOT + .02), (2.96, BOT), (S.h[0], S.h[1]), (tip[0] - .045, DECK), (-4.30, DECK)], -Y, Y)
    cuts = []
    for s in (1, -1):
        cuts.append(v.hull([(f, u, s * l) for u in (0, 3) for f, l in ((3.06, Y), (4.95, Y - .30 * 1.89 / 1.44), (4.95, 2.2), (3.06, 2.2))]))      # bow draws in
        cuts.append(v.hull([(f, u, s * l) for f in (-5, 5) for u, l in ((BOT - .2, Y - .16 - .16), (BOT - .2, 2.2), (BOT + .17, Y + .01), (BOT + .17, 2.2))]))        # chine
    body = v.boolean(body, cuts)
    v.round_edges(body, .030, 2, where=lambda f, u, l: l > 1.05 and f < 4.40, min_deg=20)
    well = v.hull([(f, u, s * S.WH) for s in (1, -1) for f in (S.F0, 5.2) for u in (FL - .012, 2.6)])
    cab = v.hull([(f, u, s * .90) for s in (1, -1) for f in (-2.10, -.25) for u in (FL - .012, 2.6)])
    door = v.hull([(f, u, l) for f in (-.4, .1) for u in (FL - .012, 2.6) for l in (-.82, -.24)])
    arches = [slab([(f - S.ARCH, 0), (f + S.ARCH, 0), (f + S.ARCH, 1.28), (f + S.ARCH - .25, 1.80), (f - S.ARCH + .25, 1.80), (f - S.ARCH, 1.28)], s * (S.WH + .04), s * 2) for f in S.WHEELS for s in (1, -1)]
    body = v.boolean(body, [well, cab, door, *arches])
    v.part("hull_shell", v.slice(body, (-3.4, -1.55, 0.6, 1.9, 3.1)), bevel=.004)

    ramp(v, S)
    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
        # rubbing strake: a rubber bar in a steel channel, drawn in with the bow
        for i, (a, b) in enumerate(((-4.26, -3.0), (-3.0, 0.0), (0.0, 3.06), (3.06, 4.36))):
            v.part(f"strake_{k}{i}", v.hull([L(f, u, S.side(f) + e) for f in (a, b) for u, e in ((1.835, -.01), (1.945, -.01), (1.850, .062), (1.930, .062), (1.875, .078), (1.905, .078))
                                                         for e in [e * (.25 if e > 0 and (f, i) in ((-4.26, 0), (4.36, 3)) else 1)]]), colour="rubber", bevel=0)
            v.part(f"strake_rail_{k}{i}", v.hull([L(f, u, S.side(f) + e) for f in (a, b) for u in (1.822, 1.958) for e in (-.01, .022)]), colour="steel", bevel=.003)
        v.bolts(f"strake_bolts_{k}", [(L(f, u, S.side(f) + .0), (0, 0, s)) for f in between((-4.1,), (2.9,), 15) for f in f for u in (1.795,)], .011, .010)
        # wheel openings: a rolled lip
        for i, w in enumerate(S.WHEELS):
            A = S.ARCH + .022
            pts = [(w - A, .70), (w - A, 1.29), (w - A + .255, 1.822), (w + A - .255, 1.822), (w + A, 1.29), (w + A, .70)]
            if i == 0:
                pts[-1], pts[-2] = (w + A - .01, .72), (w + A - .01, 1.29)
            v.pipe(f"arch_lip_{k}{i}", [L(f, u, S.side(f) - .004) for f, u in pts], .017, colour="paint", segs=8)
        # side armour between the wheels, two plates with a gap behind
        for i, (a, b) in enumerate(((-1.18, -.10), (-.06, 1.02))):
            v.part(f"side_plate_{k}{i}", v.prism(rounded(rect(a, .86, b, 1.70), .05, 2), lambda f, u: L(f, u, Y + .018), lambda f, u: L(f, u, Y + .050)), bevel=.006)
            v.bolts(f"side_plate_bolts_{k}{i}", [(L(f, u, Y + .050), (0, 0, s)) for f in (a + .08, (a + b) / 2, b - .08) for u in (.94, 1.62)], .016, .013, colour="steel", segs=6)
            for f in (a + .08, b - .08):
                for u in (.94, 1.62):
                    v.cyl(f"side_spacer_{k}{f:.2f}{u}", L(f, u, Y - .01), L(f, u, Y + .02), .03, colour="steel", segs=10)
        # rungs to climb aboard from the water or the ground, aft of the plates
        for i, u in enumerate((.66, .98, 1.30, 1.62)):
            v.pipe(f"rung_{k}{i}", [L(-1.50, u, Y - .02), L(-1.50, u, Y + .085), L(-1.24, u, Y + .085), L(-1.24, u, Y - .02)], .0145, colour="steel", segs=8)
        # rails on the deck, over the benches
        P = [(-.02, 0), (-.02, .27), (2.92, .27), (2.92, 0)]
        v.pipe(f"rail_{k}", [L(f, DECK + h, 1.22) for f, h in P], .019, colour="paint", segs=9)
        for i, f in enumerate((.70, 1.44, 2.18)):
            v.cyl(f"rail_post_{k}{i}", L(f, DECK - .01, 1.22), L(f, DECK + .27, 1.22), .015, colour="paint", segs=8)
        for i, (f, _) in enumerate(((-.02, 0), (.70, 0), (1.44, 0), (2.18, 0), (2.92, 0))):
            v.cyl(f"rail_foot_{k}{i}", L(f, DECK - .002, 1.22), L(f, DECK + .012, 1.22), .042, colour="steel", segs=12)
        # non-slip strips and cleats on the side decks
        for i, (a, b) in enumerate(((-.0, .98), (1.02, 2.0), (2.04, 2.96))):
            v.box(f"deck_grip_{k}{i}", L((a + b) / 2, DECK + .002, 1.40), (b - a, .006, .22), colour="floor", bevel=.002)
        for i, (f, l) in enumerate(((3.42, 1.38), (-2.42, 1.44), (-4.12, 1.40))):
            BP.cleat(v, f"cleat_{k}{i}", L(f, DECK, l))
        bow_lamps(v, S, k, s)
        # nose of each bow cheek: a rubber fender
        v.part(f"nose_fender_{k}", v.hull([L(f + a, u, l) for f, u in ((tip[0] - .10, 1.955), (tip[0] - .165, 1.885)) for a in (-.02, .075) for l in (S.WH + .03, S.side(4.4) - .02)]), colour="rubber", bevel=.012)
        v.part(f"nose_fender_low_{k}", v.hull([L(f + a, u, l) for f, u in ((tip[0] - .36, 1.67), (tip[0] - .425, 1.60)) for a in (-.02, .065) for l in (S.WH + .03, S.side(4.1) - .02)]), colour="rubber", bevel=.012)
        # towing eyes low at the bow, with loose shackles
        v.bone(f"shackle_f{k}", L(3.33, .66, .72))
        for q in (.68, .76):
            v.part(f"tow_lug_f{k}{q}", v.hull([L(f, u, l) for f, u in ((3.05, .56), (3.20, .69), (3.36, .69), (3.37, .62), (3.30, .59)) for l in (q - .012, q + .012)]), colour="paint", bevel=.004)
        v.cyl(f"tow_pin_f{k}", L(3.33, .655, .655), L(3.33, .655, .785), .017, colour="steel", segs=12)
        v.ring(f"tow_shackle_f{k}", L(3.36, .60, .72), .055, .013, "left", f"shackle_f{k}", "steel", 18, 7)
    deck(v, S)
    stern(v, S, spec)
    bottom(v, S)


def ramp(v, S):
    H, R, len_ = S.half, S.ramp, S.len
    out = lambda a, b: R(b, .014, a)                                                         # noqa: E731
    plate = v.prism(rounded(rect(-H, .048, H, len_), .035, 2), out, lambda a, b: R(b, -.062, a))
    v.part("ramp_plate", v.halve(plate), "ramp", bevel=.005)
    for i in range(10):                                                                      # treads for wet boots on the inside
        t = .16 + .150 * i
        v.part(f"ramp_tread_{i}", v.hull([R(t + a, -.060 - b, q * .73) for a, b in ((-.020, 0), (.020, 0), (-.010, .022), (.010, .022)) for q in (1, -1)]), "ramp", "steel", 0)
    for q in (1, -1):
        v.part(f"ramp_kerb_{q}", v.hull([R(t, -.060 - b, q * l) for t in (.10, len_ - .06) for b in (0, .045) for l in (.835, .875)]), "ramp", "paint", .006)
        for i, (a, b) in enumerate(((.10, .78), (.86, len_ - .10))):                          # pressed stiffeners outside
            v.part(f"ramp_rib_{q}{i}", v.hull([R(t, x, q * l) for x, e in ((.012, 0), (.040, .022)) for t in (a + e, b - e) for l in (.12 + e, .73 - e)]), "ramp", "paint", .006)
        v.pipe(f"ramp_eye_{q}", [R(1.46, .010, q * .77), R(1.46, .070, q * .77), R(1.46, .070, q * .87), R(1.46, .010, q * .87)], .014, "ramp", "steel", 8)
        for i in range(8):                                                                   # one long hinge: knuckles of ramp and hull by turns
            l0, own = .012 + i * .108, i % 2 == 0
            v.cyl(f"ramp_hinge_{q}{i}", (S.h[0] - .012, S.h[1] - .012, q * l0), (S.h[0] - .012, S.h[1] - .012, q * (l0 + .102)), .027, "ramp" if own else "body", "steel", 14, bevel=.003)
        # latches at the top that hold it shut
        v.box(f"ramp_latch_{q}", (S.h[0] + S.d[0] * 1.42 - .10, S.h[1] + S.d[1] * 1.42 + .10, q * .965), (.16, .07, .065), colour="steel", bevel=.008)
        v.cyl(f"ramp_latch_pin_{q}", (S.h[0] + S.d[0] * 1.42 - .05, S.h[1] + S.d[1] * 1.42 + .07, q * .86), (S.h[0] + S.d[0] * 1.42 - .05, S.h[1] + S.d[1] * 1.42 + .07, q * .95), .018, "ramp", "steel", 10)
        # hydraulic rams that lower it
        k = "l" if q > 0 else "r"
        a, b = (2.98, 1.60, q * .885), R(.78, -.115, q * .885)
        at = lambda t, a=a, b=b: tuple(x + (y - x) * t for x, y in zip(a, b))                  # noqa: E731
        v.cyl(f"ram_tube_{k}", at(0), at(.86), .030, f"ram_{k}", "dark", 14, bevel=.004)
        v.cyl(f"ram_gland_{k}", at(.84), at(.89), .035, f"ram_{k}", "steel", 14)
        v.cyl(f"ram_rod_{k}", at(.20), at(1), .017, f"ram_rod_{k}", "steel", 10)
        v.cyl(f"ram_eye_{k}", (a[0], a[1], q * .855), (a[0], a[1], q * .93), .026, colour="steel", segs=12)
        v.part(f"ram_foot_{k}", v.hull([R(.78 + t, -.060 - x, q * l) for t, x in ((-.06, 0), (.06, 0), (-.02, .075), (.02, .075)) for l in (.848, .862)]), "ramp", "steel", .003)
    seal = [(-H - .008, .05), (-H - .008, len_ - .05), (-H - .022, len_ - .05), (-H - .022, .05)]
    for q in (1, -1):
        v.part(f"ramp_seal_{q}", v.prism([(q * a, b) for a, b in seal], lambda a, b: R(b, -.010, a), lambda a, b: R(b, -.050, a)), colour="rubber", bevel=0)


def ram_points(S, s):
    """Fixed end and moving end of a ramp ram."""
    return (2.98, 1.60, s * .885), S.ramp(.78, -.115, s * .885)


def bow_lamps(v, S, k, s):
    f, u, l = 3.86, S.DECK + .115, 1.20
    L = lambda a, b, c: (f + a, u + b, s * (l + c))                                          # noqa: E731
    v.box(f"lamp_base_{k}", L(-.03, -.095, 0), (.16, .045, .30), colour="paint", bevel=.008)
    for q, (c, r) in enumerate(((-.065, .072), (.080, .052))):
        v.turned(f"lamp_shell_{k}{q}", L(-.09, 0, c), [(0, 0), (r * .7, .005), (r, .05), (r + .006, .135), (r - .006, .135), (r - .008, .115)], (1, 0, 0), colour="dark", segs=20)
        v.turned(f"lamp_glass_{k}{q}", L(-.09, 0, c), [(0, .122), (r * .6, .120), (r - .006, .110), (0, .08)], (1, 0, 0), colour="lamp" if q == 0 else "amber", segs=20)
    v.pipe(f"lamp_guard_{k}", [L(.09, -.115, -.155), L(.09, .095, -.155), L(.09, .095, .15), L(.09, -.115, .15)], .011, colour="paint", segs=8)
    v.pipe(f"lamp_guard_mid_{k}", [L(.09, -.005, -.155), L(.09, -.005, .15)], .008, colour="paint", segs=6)
    for c in (-.155, .15):
        v.pipe(f"lamp_guard_leg_{k}{c}", [L(.09, .09, c), L(-.12, -.11, c)], .009, colour="paint", segs=6)


def deck(v, S):
    """Engine deck behind the cab: two raised covers with grilles, a hatch between them, exhausts and loose gear."""
    D = S.DECK
    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
        cover = v.hull([L(f, u, l) for f, u, l in ((-4.10, D - .01, .26), (-2.62, D - .01, .26), (-4.10, D - .01, 1.12), (-2.62, D - .01, 1.12), (-4.04, D + .25, .30), (-2.70, D + .25, .30), (-4.04, D + .25, 1.05), (-2.70, D + .25, 1.05))])
        well = v.hull([L(f, u, l) for f in (-3.92, -2.84) for u in (D + .13, D + .4) for l in (.39, .96)])
        v.part(f"engine_cover_{k}", v.boolean(v.round_edges(cover, .022, 2), well), bevel=.004)
        v.box(f"engine_dark_{k}", L(-3.38, D + .135, .675), (1.06, .012, .55), colour="dark", bevel=0)
        for i in range(11):
            v.box(f"engine_louvre_{k}{i}", L(-3.87 + i * .098, D + .205, .675), (.075, .010, .565), colour="paint", bevel=.002, rot=(0, 38, 0))
        for i, f in enumerate((-3.60, -3.16)):
            v.box(f"engine_bar_{k}{i}", L(f, D + .243, .675), (.022, .014, .58), colour="steel", bevel=.003)
        v.bolts(f"engine_bolts_{k}", [(L(f, D + .25, l), (0, 1, 0)) for f in (-3.98, -3.38, -2.78) for l in (.345, 1.005)], .012, .009, segs=6)
        # exhaust with a heat shield, up beside the cab
        v.pipe(f"exhaust_{k}", [L(-2.72, D + .12, 1.02), L(-2.66, D + .12, 1.22), L(-2.60, D + .22, 1.30), L(-2.60, D + .68, 1.30), L(-2.70, D + .78, 1.32)], .050, colour="dark", segs=12)
        v.turned(f"exhaust_shield_{k}", L(-2.60, D + .32, 1.30), [(.060, 0), (.072, 0), (.072, .32), (.060, .32)], (0, 1, 0), colour="steel", segs=16, closed=True)
        v.box(f"exhaust_foot_{k}", L(-2.60, D + .16, 1.31), (.05, .34, .05), colour="paint", bevel=.006)
        for i in range(2):                                                                   # jerrycans in a rack
            f = -3.12 - i * .21
            v.part(f"jerrycan_{k}{i}", v.round_edges(v.hull([L(f + a, D + u, l) for a in (-.08, .08) for u in (.03, .40) for l in (1.17, 1.50)]), .022, 2), colour="olive", bevel=0)
            v.pipe(f"jerrycan_grip_{k}{i}", [L(f, D + .39, 1.25), L(f, D + .445, 1.27), L(f, D + .445, 1.40), L(f, D + .39, 1.42)], .010, colour="olive", segs=7)
            v.cyl(f"jerrycan_cap_{k}{i}", L(f, D + .395, 1.46), L(f, D + .435, 1.46), .026, colour="dark", segs=12)
        v.pipe(f"jerrycan_rail_{k}", [L(-3.00, D, 1.52), L(-3.00, D + .21, 1.53), L(-3.45, D + .21, 1.53), L(-3.45, D, 1.52)], .011, colour="steel", segs=7)
        v.box(f"jerrycan_strap_{k}", L(-3.225, D + .27, 1.515), (.40, .035, .008), colour="strap", bevel=0)
    v.box("deck_hatch", (-3.36, D + .018, 0), (1.10, .036, .44), colour="paint", bevel=.010)
    for i, f in enumerate((-3.75, -2.97)):
        v.pipe(f"deck_hatch_grip_{i}", [(f, D + .03, -.07), (f, D + .075, -.06), (f, D + .075, .06), (f, D + .03, .07)], .009, colour="steel", segs=7)
    v.bolts("deck_hatch_bolts", [((f, D + .036, l), (0, 1, 0)) for f in (-3.84, -3.36, -2.88) for l in (-.18, .18)], .011, .008, segs=6)
    BP.rope_coil(v, "rope", (-3.36, D + .038, 0), .15)


def stern(v, S, spec):
    f, u, l = spec["boat"]["jets"]["at"]
    for k, s in SIDES:
        L = lambda a, b, c: (a, b, s * c)                                                    # noqa: E731
        BP.jet(v, k, (f, u, s * l), .185, .72)
        # splash guard over each jet, lamps, tie-down eyes
        v.part(f"jet_guard_{k}", v.hull([L(a, b, c) for a, b in ((-4.20, 1.27), (-4.20, 1.31), (-4.74, 1.25), (-4.74, 1.28)) for c in (.20, .92)]), colour="paint", bevel=.006)
        for q in (.22, .90):
            v.part(f"jet_guard_web_{k}{q}", v.hull([L(a, b, c) for a, b in ((-4.20, 1.28), (-4.58, 1.255), (-4.20, 1.06)) for c in (q - .008, q + .008)]), colour="paint", bevel=0)
        v.box(f"tail_box_{k}", L(-4.285, 1.66, 1.30), (.07, .13, .32), colour="dark", bevel=.010)
        for q, (c, col) in enumerate(((1.20, "red"), (1.30, "amber"), (1.40, "lamp"))):
            v.turned(f"tail_lamp_{k}{q}", L(-4.315, 1.66, c), [(.040, 0), (.036, .010), (.018, .016), (0, .017)], (-1, 0, 0), colour=col, segs=16)
        for i, h in enumerate((1.40, 1.66)):
            v.pipe(f"stern_rung_{k}{i}", [L(-4.24 - .03 * i, h, .22), L(-4.35 - .02 * i, h, .22), L(-4.35 - .02 * i, h, .50), L(-4.24 - .03 * i, h, .50)], .014, colour="steel", segs=8)
        v.bone(f"shackle_r{k}", L(-4.30, 1.10, 1.22))
        for q in (1.18, 1.26):
            v.part(f"tow_lug_r{k}{q}", v.hull([L(a, b, c) for a, b in ((-4.18, 1.00), (-4.18, 1.20), (-4.31, 1.14), (-4.31, 1.07)) for c in (q - .012, q + .012)]), colour="paint", bevel=.004)
        v.cyl(f"tow_pin_r{k}", L(-4.285, 1.105, 1.155), L(-4.285, 1.105, 1.285), .017, colour="steel", segs=12)
        v.ring(f"tow_shackle_r{k}", L(-4.31, 1.05, 1.22), .055, .013, "left", f"shackle_r{k}", "steel", 18, 7)
    # anchor, lashed flat on the stern between the rungs
    v.pipe("anchor_shank", [(-4.325, 1.90, 0), (-4.315, 1.42, 0)], .016, colour="steel", segs=8)
    v.part("anchor_crown", v.hull([(-4.312 + a, 1.40 + b, c) for a in (-.022, .022) for b, c in ((-.03, -.09), (-.03, .09), (.035, -.05), (.035, .05))]), colour="steel", bevel=.004)
    for s in (1, -1):
        v.part(f"anchor_fluke_{s}", v.hull([(-4.312 + a, b, s * c) for a in (-.010, .010) for b, c in ((1.40, .045), (1.40, .115), (1.69, .125), (1.62, .165))]), colour="steel", bevel=.003)
    v.box("anchor_clamp", (-4.312, 1.80, 0), (.055, .05, .09), colour="dark", bevel=.006)


def bottom(v, S):
    for k, s in SIDES:
        l = .56
        v.box(f"intake_frame_{k}", (-2.85, S.BOT + .006, s * l), (.86, .030, .46), colour="steel", bevel=.006)         # water intake of the jet, behind bars
        v.box(f"intake_dark_{k}", (-2.85, S.BOT - .0095, s * l), (.76, .004, .37), colour="dark", bevel=0)
        for i in range(7):
            v.box(f"intake_bar_{k}{i}", (-2.85, S.BOT - .014, s * (l - .15 + i * .05)), (.76, .012, .010), colour="steel", bevel=0)
        v.part(f"skid_{k}", v.hull([(f, u, s * c) for f, u in ((2.90, S.BOT + .01), (2.75, S.BOT - .035), (-2.15, S.BOT - .035), (-2.30, S.BOT + .01)) for c in (.34, .42)]), colour="steel", bevel=.005)
    for i, f in enumerate((1.4, -.6)):
        v.box(f"belly_hatch_{i}", (f, S.BOT - .004, 0), (.52, .022, .40), bevel=.006)
        v.bolts(f"belly_bolts_{i}", [((f + x * .21, S.BOT - .015, z * .155), (0, -1, 0)) for x in (-1, 0, 1) for z in (-1, 1)], .010, .009)
