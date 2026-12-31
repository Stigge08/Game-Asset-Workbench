"""Hull of the attack boat: a deep V with hard chines, deck gear, stern with its jets and platform. Zero height is the still water."""
import math

import bmesh
import boat_parts as BP
import bpy
from vehicle_lib import rect, rounded

SIDES = (("l", 1), ("r", -1))


class Shape:
    """Sizes the other modules share. Rows of the hull: fwd, keel, chine half width and height, deck half width and height."""

    def __init__(self, spec):
        D = spec["dimensions"]
        self.rows = D["hull"]
        self.FL, self.ROOF, self.T = D["floor"], D["roof"], spec["roofGun"]
        self.F0, self.F1 = self.rows[0][0], self.rows[-1][0]

    def row(self, f):
        """keel, chine half, chine height, deck half, deck height at f: a smooth line through the rows."""
        R = self.rows
        i = max(0, min(len(R) - 2, sum(r[0] <= f for r in R) - 1))
        h = R[i + 1][0] - R[i][0]
        t = max(0, min(1, (f - R[i][0]) / h))
        out = []
        for c in range(1, 6):
            slope = lambda j, c=c: (R[min(j + 1, len(R) - 1)][c] - R[max(j - 1, 0)][c]) / (R[min(j + 1, len(R) - 1)][0] - R[max(j - 1, 0)][0])  # noqa: E731
            a, b, m, n = R[i][c], R[i + 1][c], slope(i) * h, slope(i + 1) * h
            out.append((2 * t**3 - 3 * t**2 + 1) * a + (t**3 - 2 * t**2 + t) * m + (3 * t**2 - 2 * t**3) * b + (t**3 - t**2) * n)
        return out

    def deck(self, f):
        return self.row(f)[4]

    def half(self, f):
        return self.row(f)[3]

    def side(self, f, u):
        """Half width of the topside at height u."""
        k, cl, cu, dl, du = self.row(f)
        lo = du - .28
        return cl + (dl + .02 - cl) * (u - cu) / (lo - cu) if u < lo else dl + .02 - .04 * (u - lo) / .28


STATIONS = (-6.25, -5.0, -3.5, -1.8, 0.0, 1.4, 2.4, 3.2, 3.9, 4.5, 5.0, 5.45, 5.85, 6.2, 6.5, 6.75, 7.0)


def strip(v, S, name, fs, prof, colour, bevel=.004, taper=True):
    """A bar along both sides of the hull. prof(f) gives its outline as (half width, height)."""
    for k, s in SIDES:
        rings = []
        for i, f in enumerate(fs):
            p = prof(f)
            if i in ((0, len(fs) - 1) if taper else (0,)):                                              # the ends run out into the hull
                m = min(l for l, _ in p)
                p = [(m + (l - m) * .25, u) for l, u in p]
            rings.append([(f, u, s * l) for l, u in p])
        v.part(f"{name}_{k}", v.loft(rings), colour=colour, bevel=bevel)


def build(v, S, spec):
    rings = []
    for f in STATIONS:
        k, cl, cu, dl, du = S.row(f)
        half = [(f, k + (cu - k) * .5, cl * .5), (f, cu, cl), *((f, cu + (du - .28 - cu) * t, cl + (dl + .02 - cl) * t) for t in (1 / 3, 2 / 3)), (f, du - .28, dl + .02), (f, du, dl - .02)]
        rings.append([(f, k, 0), *half, *((a, b, -c) for a, b, c in reversed(half))])
    body = v.loft(rings)
    pit = v.hull([(f, u, s * 1.15) for s in (1, -1) for f in (-2.98, .40) for u in (S.FL - .012, 2.6)])
    shell = v.slice(v.boolean(body, pit), (-3.4, -.4, 2.0, 4.2))
    bm = bmesh.new()                                                                         # added without weighted normals: they make blotches on a surface that is really curved
    bm.from_mesh(shell.data)
    bpy.data.objects.remove(shell)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    v._add("hull_shell", bm, "body", "paint", 0, 22)

    mid = [f for f in STATIONS if f < 6.9]
    out = lambda f: min(1, max(.02, (6.7 - f) / 1.5))                                          # noqa: E731  runs out towards the stem
    strip(v, S, "chine_rail", [f for f in STATIONS if f < 6.7], lambda f: [(S.row(f)[1] - .02, S.row(f)[2] - .035), (S.row(f)[1] + .055 * out(f), S.row(f)[2] - .012), (S.row(f)[1] + .050 * out(f), S.row(f)[2] + .014), (S.row(f)[1] - .004, S.row(f)[2] + .06)], "paint")
    strake = [-6.24, *mid[1:], 6.97]
    strip(v, S, "strake_rail", strake, lambda f: [(S.half(f) - .02, S.deck(f) - .225), (S.half(f) + .040, S.deck(f) - .225), (S.half(f) + .035, S.deck(f) - .055), (S.half(f) - .02, S.deck(f) - .055)], "steel", .003, False)
    strip(v, S, "strake", strake, lambda f: [(S.half(f), S.deck(f) - .205), (S.half(f) + .080, S.deck(f) - .195), (S.half(f) + .100, S.deck(f) - .165), (S.half(f) + .098, S.deck(f) - .115), (S.half(f) + .076, S.deck(f) - .080), (S.half(f), S.deck(f) - .072)], "rubber", 0, False)
    toe = [.6, 1.4, 2.4, 3.2, 3.9, 4.5, 5.0, 5.45, 5.85, 6.2, 6.5]
    strip(v, S, "toe_rail", toe, lambda f: [(S.half(f) - .115, S.deck(f) - .01), (S.half(f) - .045, S.deck(f) - .01), (S.half(f) - .055, S.deck(f) + (.055 if f < 4 else .050 - .035 * min(1, (f - 4) / 1.8))), (S.half(f) - .105, S.deck(f) + (.055 if f < 4 else .050 - .035 * min(1, (f - 4) / 1.8)))], "paint", .006)
    v.part("stem_fender", v.hull([(f, u, l) for f, u, w in ((6.88, S.deck(7) - .25, .235), (7.035, S.deck(7) - .235, .13), (6.88, S.deck(7) - .02, .255), (7.05, S.deck(7) - .03, .15)) for l in (-w, w)]), colour="rubber", bevel=.012)

    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
        for i in range(4):                                                                   # armour over tanks and engine room, bolted on
            a, b = -2.60 + i * .95, -1.72 + i * .95
            lo, hi = .30, .80
            fn = lambda d, L=L: (lambda f, u: L(f, u, S.side(f, u) + d))                     # noqa: E731
            v.part(f"side_plate_{k}{i}", v.prism(rounded(rect(a, lo, b, hi), .045, 2), fn(-.02), fn(.032)), bevel=.010)
            pts = [(f, u) for f in (a + .07, b - .07) for u in (lo + .07, hi - .07)]
            v.bolts(f"side_plate_bolts_{k}{i}", [(L(f, u, S.side(f, u) + .032), (0, -.2, s)) for f, u in pts], .016, .012, colour="steel", segs=6)
        for i in range(3):                                                                   # exhausts just above the water, each with a rubber flap
            f = -5.25 + i * .30
            w = S.side(f, .50)
            v.turned(f"exhaust_{k}{i}", L(f, .50, w - .03), [(.072, 0), (.098, 0), (.098, .045), (.090, .085), (.072, .085)], (0, -.12, s), colour="steel", segs=18, closed=True)
            v.turned(f"exhaust_dark_{k}{i}", L(f, .50, w + .008), [(0, 0), (.074, 0)], (0, -.12, s), colour="dark", segs=18)
        v.box(f"exhaust_guard_{k}", L(-4.95, .655, S.side(-4.95, .655) + .035), (1.00, .022, .11), colour="paint", bevel=.006)
        v.part(f"scoop_{k}", v.hull([L(f, u, S.side(f, u) + d) for f, u, d in ((-3.25, .36, -.01), (-3.25, .74, -.01), (-3.95, .36, -.01), (-3.95, .74, -.01), (-3.95, .40, .10), (-3.95, .70, .10), (-3.88, .40, .10), (-3.88, .70, .10))]), bevel=.008)      # air for the engines, open aft
        v.box(f"scoop_mouth_{k}", L(-3.955, .55, S.side(-3.95, .55) + .046), (.012, .25, .080), colour="dark", bevel=0)
        for i in range(3):
            v.box(f"scoop_slat_{k}{i}", L(-3.964, .47 + i * .08, S.side(-3.95, .47 + i * .08) + .046), (.018, .014, .088), colour="steel", bevel=0)
        # railing at the stern only: the turret needs the bow free
        fs = (-3.62, -4.45, -5.28, -6.10)
        P = [L(f, S.deck(f), S.half(f) - .13) for f in fs]
        up = lambda p, h: (p[0], p[1] + h, p[2])                                             # noqa: E731
        v.pipe(f"rail_top_{k}", [up(P[0], .0), up(P[0], .56), (P[0][0] - .07, P[0][1] + .63, P[0][2]), up(P[1], .63), up(P[2], .63), up(P[3], .63), (P[3][0] - .01, P[3][1] + .63, s * 1.16), (P[3][0] - .01, P[3][1], s * 1.16)], .019, colour="steel", segs=9)
        v.pipe(f"rail_mid_{k}", [up(P[0], .33), up(P[1], .33), up(P[2], .33), up(P[3], .33), (P[3][0] - .01, P[3][1] + .33, s * 1.16)], .012, colour="steel", segs=7)
        for i, p in enumerate((*P[1:], P[0], (P[3][0] - .01, P[3][1], s * 1.16))):
            if i < 3:
                v.cyl(f"rail_post_{k}{i}", up(p, -.01), up(p, .63), .015, colour="steel", segs=8)
            v.cyl(f"rail_foot_{k}{i}", up(p, -.004), up(p, .014), .044, colour="steel", segs=12)
        for i, f in enumerate((5.20, 1.35, -5.72)):
            v_at = S.half(f) - (.24 if f > 0 else .30)
            slope = (S.half(f + .1) - S.half(f - .1)) / .2
            BP.cleat(v, f"cleat_{k}{i}", L(f, S.deck(f), v_at), along=(1, 0, s * slope))
        for i, (a, b) in enumerate(((1.35, 2.40), (2.46, 3.50), (3.56, 4.60), (-1.05, .25), (-2.40, -1.10), (-3.30, -2.45))):      # non-slip strips where the crew walks
            w0, w1 = ((lambda f: 1.56), (lambda f: S.half(f) - .17)) if i > 2 else ((lambda f: S.half(f) - .50), (lambda f: S.half(f) - .19))
            v.part(f"deck_grip_{k}{i}", v.hull([L(f, S.deck(f) + h, w(f)) for f in (a, b) for w in (w0, w1) for h in (-.004, .006)]), colour="floor", bevel=0)
        f = -3.42                                                                            # fuel filler
        v.turned(f"filler_{k}", L(f, S.deck(f) - .004, 1.52), [(0, 0), (.062, 0), (.062, .012), (.050, .018), (.050, .026), (0, .030)], (0, 1, 0), colour="steel", segs=18)
        raft(v, S, k, s)
    deck(v, S)
    stern(v, S, spec)
    intakes(v, S, spec)


def intakes(v, S, spec):
    """Water intakes of the jets in the bottom, behind bars."""
    a, b, l = -4.90, -4.05, spec["boat"]["jets"]["at"][2]

    def low(f, w, d):
        k, cl, cu, _, _ = S.row(f)
        return k + (cu - k) * w / cl - d
    for k, s in SIDES:
        plate = lambda f0, f1, w0, w1, d0, d1: v.hull([(f, low(f, w, d), s * w) for f in (f0, f1) for w in (w0, w1) for d in (d0, d1)])      # noqa: E731
        v.part(f"intake_frame_{k}", plate(a - .06, b + .06, l - .25, l + .25, -.02, .016), colour="steel", bevel=.004)
        v.part(f"intake_dark_{k}", plate(a, b, l - .19, l + .19, 0, .019), colour="dark", bevel=0)
        for i in range(7):
            w = l - .165 + i * .055
            v.part(f"intake_bar_{k}{i}", plate(a, b, w - .006, w + .006, .01, .028), colour="steel", bevel=0)


def raft(v, S, k, s):
    """Life raft in its canister on a cradle, one a side."""
    f0, f1, l, r = -4.16, -3.40, 1.00, .215
    u = S.deck(-3.8) + .275
    v.turned(f"raft_{k}", (f1, u, s * l), [(0, 0), (r * .72, 0), (r * .92, .03), (r, .09), (r, .355), (r + .012, .362), (r + .012, .398), (r, .405), (r, .67), (r * .92, .73), (r * .72, .76), (0, .76)], (-1, 0, 0), colour="canister", segs=24)
    for i, f in enumerate((-3.58, -3.98)):
        v.turned(f"raft_band_{k}{i}", (f + .02, u, s * l), [(r - .004, 0), (r + .007, 0), (r + .007, .04), (r - .004, .04)], (-1, 0, 0), colour="strap", segs=24, closed=True)
        v.part(f"raft_cradle_{k}{i}", v.prism([(-.22, -.275), (.22, -.275), (.20, -.09), (.12, -.185), (0, -.212), (-.12, -.185), (-.20, -.09)], lambda a, b, f=f: (f - .020, u + b, s * l + a), lambda a, b, f=f: (f + .020, u + b, s * l + a)), colour="steel", bevel=.003)
    v.box(f"raft_release_{k}", (f0 + .38, u + r + .010, s * l), (.09, .045, .06), colour="red", bevel=.006)


def deck(v, S):
    # flush hatch and a flat anchor on the foredeck, below the barrels' sweep
    f, D = 4.55, S.deck(4.55)
    v.box("fore_hatch", (f, D + .012, 0), (.62, .045, .62), bevel=.012, rot=(0, -4.2, 0))
    v.pipe("fore_hatch_grip", [(f - .17, D + .02, -.09), (f - .17, D + .068, -.08), (f - .17, D + .068, .08), (f - .17, D + .02, .09)], .009, colour="steel", segs=7)
    for q in (-.17, .17):
        v.box(f"fore_hatch_hinge_{q}", (f + .325, D + .045, q), (.075, .035, .07), colour="steel", bevel=.004)
    a = 5.62
    d = lambda f_: S.deck(f_)                                                                # noqa: E731
    v.pipe("anchor_shank", [(a - .42, d(a - .42) + .045, .0), (a + .20, d(a + .2) + .045, .0)], .017, colour="steel", segs=8)
    v.cyl("anchor_stock", (a + .16, d(a + .16) + .035, -.24), (a + .16, d(a + .16) + .035, .24), .012, colour="steel", segs=8)
    v.part("anchor_crown", v.hull([(a + .20 + p, d(a + .2) + .035 + h, q * w) for q in (1, -1) for p, w in ((-.05, .085), (.05, .055)) for h in (-.022, .026)]), colour="steel", bevel=.005)
    for q in (1, -1):
        v.part(f"anchor_fluke_{q}", v.hull([(a + p, d(a + p) + .035 + h, q * w) for p, w in ((.18, .035), (.18, .095), (-.17, .125), (-.10, .175)) for h in (-.008, .010)]), colour="steel", bevel=.003)
        v.box(f"anchor_chock_{q}", (a - .30, d(a - .30) + .022, q * .034), (.06, .05, .022), colour="dark", bevel=.004)
    v.turned("chain_pipe", (a - .56, d(a - .56) - .004, 0), [(0, .020), (.045, .020), (.050, .034), (.072, .026), (.085, 0), (0, 0)], (0, 1, 0), colour="steel", segs=20)
    v.pipe("anchor_line", [(a - .55, d(a - .55) + .02, 0), (a - .49, d(a - .49) + .060, .012), (a - .41, d(a - .41) + .048, 0)], .011, colour="webbing", segs=6)
    # engine room cover with two louvred openings
    a, b, w = -5.92, -4.42, 1.16
    D = S.deck(-5.2)
    cover = v.round_edges(v.hull([(f_, u, q * l) for q in (1, -1) for f_, u, l in ((a, D - .03, w), (b, D - .03, w), (a + .06, D + .20, w - .07), (b - .08, D + .20, w - .07))]), .024, 2)
    wells = [v.hull([(f_, u, q * l) for f_ in (a + .20, b - .22) for u in (D + .08, D + .5) for l in (.14, .96)]) for q in (1, -1)]
    v.part("engine_cover", v.halve(v.boolean(cover, wells)), bevel=.004)
    for k, s in SIDES:
        v.box(f"engine_dark_{k}", ((a + b) / 2 - .01, D + .086, s * .55), (b - a - .43, .012, .81), colour="dark", bevel=0)
        for i in range(11):
            v.box(f"engine_louvre_{k}{i}", (a + .256 + i * .0965, D + .155, s * .55), (.076, .010, .825), bevel=.002, rot=(0, 38, 0))
        for i, l in enumerate((.36, .74)):
            v.box(f"engine_bar_{k}{i}", ((a + b) / 2 - .01, D + .194, s * l), (b - a - .41, .014, .022), colour="steel", bevel=.003)
        v.bolts(f"engine_bolts_{k}", [((f_, D + .20, s * l), (0, 1, 0)) for f_ in (a + .12, (a + b) / 2, b - .15) for l in (.07, 1.03)], .012, .009, segs=6)
        v.pipe(f"engine_grip_{k}", [(b - .135, D + .195, s * .42), (b - .135, D + .245, s * .43), (b - .135, D + .245, s * .67), (b - .135, D + .195, s * .68)], .010, colour="steel", segs=7)
    BP.lifebuoy(v, "buoy", (-5.70, S.deck(-5.7) + .46, -S.half(-5.7) + .065), "left")
    for i, a in enumerate((-.09, .09)):                                                      # hooks on the top rail that carry it
        q, r = S.deck(-5.7) + .64, -S.half(-5.7)
        v.pipe(f"buoy_hook_{i}", [(-5.70 + a, q - .01, r + .16), (-5.70 + a, q + .014, r + .10), (-5.70 + a, q + .014, r - .01), (-5.70 + a, q + .07, r - .02)], .009, colour="steel", segs=6)
    BP.rope_coil(v, "rope", (-4.12, S.deck(-4.12) + .002, .38), .17)
    v.box("deck_hatch", (-3.62, S.deck(-3.62) + .008, -.42), (.46, .026, .46), bevel=.008)
    v.pipe("deck_hatch_grip", [(-3.76, S.deck(-3.7) + .018, -.49), (-3.76, S.deck(-3.7) + .055, -.48), (-3.76, S.deck(-3.7) + .055, -.36), (-3.76, S.deck(-3.7) + .018, -.35)], .008, colour="steel", segs=7)


def stern(v, S, spec):
    f, u, l = spec["boat"]["jets"]["at"]
    F, D = S.F0, S.deck(S.F0)
    P0, P1 = .47, .53                                                                        # platform over the jets' scoops
    v.part("platform", v.round_edges(v.hull([(a, h, q * w) for q in (1, -1) for h in (P0, P1) for a, w in ((F + .02, 1.50), (F - .60, 1.50), (F - .70, 1.38))]), .012, 2, min_deg=40), colour="paint", bevel=0)
    for i in range(6):
        v.box(f"platform_grip_{i}", (F - .11 - i * .098, P1 + .001, 0), (.055, .006, 2.60), colour="floor", bevel=0)
    v.part("platform_fender", v.hull([(a, h, q * w) for q in (1, -1) for h in (P0 + .008, P1 - .006) for a, w in ((F - .69, 1.37), (F - .735, 1.33))]), colour="rubber", bevel=.012)
    for k, s in SIDES:
        L = lambda a, b, c: (a, b, s * c)                                                    # noqa: E731
        BP.jet(v, k, (f, u, s * l), .22, .40)
        for i, q in enumerate((.12, 1.38)):
            v.part(f"platform_web_{k}{i}", v.hull([L(a, b, c) for a, b in ((F + .02, P0 + .01), (F - .56, P0 + .01), (F + .02, P0 - .32)) for c in (q - .010, q + .010)]), bevel=0)
        v.box(f"tail_box_{k}", L(F - .025, D - .33, 1.22), (.06, .12, .30), colour="dark", bevel=.010)
        for q, (c, col) in enumerate(((1.15, "red"), (1.29, "lamp"))):
            v.turned(f"tail_lamp_{k}{q}", L(F - .052, D - .33, c), [(.042, 0), (.038, .010), (.018, .017), (0, .018)], (-1, 0, 0), colour=col, segs=16)
        for i, h in enumerate((.70, .92)):                                                   # steps from the platform to the deck
            v.pipe(f"stern_rung_{k}{i}", [L(F + .02, h, .60), L(F - .09, h, .60), L(F - .09, h, .90), L(F + .02, h, .90)], .015, colour="steel", segs=8)
        v.pipe(f"stern_hold_{k}", [L(-6.10, D - .01, .60), L(-6.10, D + .60, .60), L(-6.10, D + .66, .66), L(-6.10, D + .66, .84), L(-6.10, D + .60, .90), L(-6.10, D - .01, .90)], .016, colour="steel", segs=8)
        v.pipe(f"tow_eye_{k}", [L(F + .01, .60, .24), L(F - .075, .60, .24), L(F - .075, .60, .36), L(F + .01, .60, .36)], .019, colour="steel", segs=8)
    v.pipe("ladder", [(F - .60, P1 + .035, -.60), (F - .10, P1 + .035, -.60), (F - .10, P1 + .035, -.90), (F - .60, P1 + .035, -.90)], .014, colour="steel", segs=8, closed=True)      # folded on the platform
    for i in range(3):
        v.cyl(f"ladder_rung_{i}", (F - .23 - i * .13, P1 + .035, -.60), (F - .23 - i * .13, P1 + .035, -.90), .012, colour="steel", segs=8)
