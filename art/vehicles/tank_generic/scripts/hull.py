"""Tank hull: armour body, front fenders, driver's hatch, engine deck and rear plate."""
import math

import tracks as TK

from vehicle_lib import between

SIDES = (("l", 1), ("r", -1))
DECK = 1.55
HATCH = (1.86, .55)                                                                       # driver's hatch (fwd, left)
glacis = lambda f: DECK - (f - 2.22) * (DECK - 1.04) / (3.50 - 2.22)                       # noqa: E731


def build(v):
    slab = lambda poly, w: v.prism(poly, lambda f, u: (f, u, -w), lambda f, u: (f, u, w))    # noqa: E731
    core = slab([(3.50, 1.04), (3.56, .98), (2.92, .47), (-3.05, .47), (-3.46, .72), (-3.46, DECK - .01), (2.22, DECK - .01)], 1.05)
    well = v.drum(HATCH, .235, 1.18, 1.8, 32)
    v.part("hull_core", v.halve(v.boolean(v.round_edges(core, .025, 2, min_deg=20), well, keep=True)))
    upper = slab([(2.78, 1.145), (2.78, glacis(2.78)), (2.22, DECK), (-3.40, DECK), (-3.50, DECK - .10), (-3.50, 1.145)], 1.715)
    slope = [v.hull([(f, u, s * l) for f in (4, -4) for u, l in ((1.375, 1.74), (1.375, 2.2), (1.60, 1.575), (1.60, 2.2))]) for _, s in SIDES]       # sloped shoulders
    upper = v.boolean(upper, slope)
    v.part("hull_upper", v.halve(v.boolean(v.round_edges(upper, .022, 2, min_deg=14, where=lambda f, u, l: u > 1.2), well)))
    g = (glacis(2.6) - glacis(3.0)) / .4                                                     # slope of the front plate
    n = (g, 1, 0)
    ang = math.degrees(math.atan(g))
    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
        # fender over the front of the track, with a bent-down lip and a rubber flap
        for a, b in (((2.77, glacis(2.78) - .002), (3.34, 1.128)), ((3.34, 1.128), (3.56, 1.01))):
            v.part(f"fender_{k}_{a[0]}", v.hull([L(p[0], p[1] - d, l) for p in (a, b) for d in (0, .016) for l in (1.045, 1.735)]), bevel=.003)
        v.part(f"fender_side_{k}", v.hull([L(f, u, l) for f, u in ((2.79, glacis(2.78) - .01), (3.34, 1.12), (3.56, 1.00), (3.50, .985), (2.79, 1.15)) for l in (1.722, 1.736)]), bevel=0)
        v.bone(f"flap_front_{k}", (3.555, .985, s * 1.395))                                      # rubber flaps swing below their bars
        v.box(f"fender_flap_{k}", (3.555, .90, s * 1.395), (.026, .20, .62), f"flap_front_{k}", "rubber", .003)
        v.box(f"fender_flap_bar_{k}", (3.574, .985, s * 1.395), (.012, .035, .62), colour="paint", bevel=.003)
        v.bolts(f"fender_flap_bolts_{k}", [(L(3.580, .985, l), (1, 0, 0)) for l in (1.14, 1.31, 1.48, 1.65)], .010, .009)
        # headlamp cluster behind a guard
        f0 = 2.98
        u0 = 1.128 + (f0 - 3.34) * (1.128 - glacis(2.78)) / (3.34 - 2.77)
        v.box(f"lamp_base_{k}", L(f0, u0 + .035, 1.30), (.17, .09, .34), colour="paint", bevel=.010)
        for q, (l, r) in enumerate(((1.215, .066), (1.375, .050))):
            v.turned(f"lamp_shell_{k}{q}", L(f0 - .05, u0 + .125, l), [(0, 0), (r * .7, .005), (r, .05), (r + .006, .135), (r - .006, .135), (r - .008, .115)], (1, 0, 0), colour="dark", segs=20)
            v.turned(f"lamp_glass_{k}{q}", L(f0 - .05, u0 + .125, l), [(0, .122), (r * .6, .120), (r - .006, .110), (0, .08)], (1, 0, 0), colour="lamp" if q == 0 else "lens", segs=20)
        v.pipe(f"lamp_guard_{k}", [L(f0 + .13, u0 - .03, 1.13), L(f0 + .13, u0 + .23, 1.13), L(f0 + .13, u0 + .23, 1.46), L(f0 + .13, u0 - .03, 1.46)], .013, colour="paint", segs=8)
        v.pipe(f"lamp_guard_mid_{k}", [L(f0 + .13, u0 + .125, 1.13), L(f0 + .13, u0 + .125, 1.46)], .009, colour="paint", segs=6)
        for l in (1.13, 1.46):
            v.pipe(f"lamp_guard_leg_{k}{l}", [L(f0 + .13, u0 + .22, l), L(f0 - .14, u0 + .08, l)], .010, colour="paint", segs=6)
        # tow lugs, front and rear
        for e, (f, u) in (("front", (3.26, .74)), ("rear", (-3.45, .86))):
            d = 1 if e == "front" else -1
            for q in (.62, .70):
                v.part(f"tow_lug_{e}_{k}{q}", v.hull([L(f + d * a, u + b, l) for a, b in ((-.04, .10), (.06, .09), (.13, .03), (.13, -.04), (.07, -.09), (-.04, -.12)) for l in (q, q + .028)]), colour="paint", bevel=.005)
            v.cyl(f"tow_pin_{e}_{k}", L(f + d * .075, u, .60), L(f + d * .075, u, .75), .022, colour="steel", segs=14)
            v.bone(f"shackle_{e}_{k}", L(f + d * .075, u, .674))
            v.ring(f"tow_shackle_{e}_{k}", L(f + d * .115, u - .055, .674), .068, .016, "left", f"shackle_{e}_{k}", "steel", 20, 8)
        # spare track shoes across the lower front plate are in build_front(); lifting eyes on the deck corners
        for f in (2.10, -3.25):
            v.pipe(f"lift_eye_{k}{f}", [L(f - .07, DECK - .01, 1.53), L(f - .055, DECK + .05, 1.53), L(f + .055, DECK + .05, 1.53), L(f + .07, DECK - .01, 1.53)], .014, colour="paint", segs=8)
    front(v, n, ang)
    driver(v)
    engine_deck(v)
    rear(v)
    for i, (f, l, a, b) in enumerate(((1.75, .45, .62, .48), (-1.30, 0, .50, .62), (-2.45, 0, .90, 1.10))):          # belly hatches
        v.box(f"belly_hatch_{i}", (f, .462, l), (a, .022, b), bevel=.006)
        v.bolts(f"belly_bolts_{i}", [((f + x * (a / 2 - .05), .451, l + z * (b / 2 - .05)), (0, -1, 0)) for x in (-1, 0, 1) for z in (-1, 1)], .010, .009)


def front(v, n, ang):
    at = lambda f, l, d=0.0: (f + n[0] * d / math.hypot(*n[:2]), glacis(f) + d / math.hypot(*n[:2]), l)       # noqa: E731
    for i, (a, b) in enumerate(((3.44, 2.96), (2.945, 2.42))):                              # bolted-on armour plates on the glacis
        for q, (l0, l1) in enumerate(((-.985, -.008), (.008, .985))):
            if i == 1:
                l0, l1 = l0 * .985, l1 * .985
            v.part(f"glacis_plate_{i}{q}", v.hull([at(f, l, d) for f in (a, b) for l in (l0, l1) for d in (-.01, .030)]), bevel=.009)
            v.bolts(f"glacis_bolts_{i}{q}", [(at(f, l, .030), n) for f in (a - .06, b + .06) for l in between((l0 + .07,), (l1 - .07,), 4) for l in l], .015, .012, colour="paint", segs=6)
    v.box("splash_rail", (2.355, glacis(2.355) + .035, 0), (.018, .075, 1.94), colour="paint", bevel=.004, rot=(0, 0, 0))
    m = 3.56 - 2.92
    lo = lambda t, l, d=0.0: (3.56 - m * t + d * .62, .98 - .51 * t - d * .78, l)           # noqa: E731  lower front plate
    links = TK.shoe(.162)
    for i in range(5):                                                                       # spare links side by side, held by a bar with two pins
        for name, (colour, (verts, faces)) in links.items():
            v.solid(f"spare_{name}_{i}", [lo(.5 + b / .818, (i - 2) * .162 + a, n + .050) for a, n, b in verts], faces, colour=colour)
    v.part("spare_bar", v.hull([lo(.5 + e, l, d) for e in (-.034, .034) for l in (-.47, .47) for d in (.070, .098)]), colour="paint", bevel=.004)
    for q in (1, -1):
        v.part(f"spare_bracket_{q}", v.hull([lo(.5 + e, q * l, d) for e in (-.05, .05) for l in (.43, .47) for d in (-.01, .098)]), colour="paint", bevel=.004)
        v.bolts(f"spare_pin_{q}", [(lo(.5, q * .45, .098), (.62, -.78, 0))], .018, .016, colour="steel")


def driver(v):
    f, l = HATCH
    v.bone("hatch_driver", (f - .06, DECK + .03, l + .315))                                   # swings out sideways: the turret hangs over it
    v.bone("handle_driver", (f, DECK + .06, l - .15), "hatch_driver")
    v.turned("driver_ring", (f, DECK - .01, l), [(.232, 0), (.292, 0), (.286, .026), (.232, .026)], (0, 1, 0), colour="paint", segs=36, closed=True)
    v.turned("deck_cover", (f, DECK - .008, -l), [(0, .030), (.262, .030), (.285, .020), (.292, .008), (.292, 0), (0, 0)], (0, 1, 0), colour="paint", segs=36)      # blank round cover on the other side
    v.bolts("deck_cover_bolts", [((f + .245 * math.cos(a), DECK + .022, -l + .245 * math.sin(a)), (0, 1, 0)) for a in [2 * math.pi * i / 10 for i in range(10)]], .012, .009, colour="paint", segs=6)
    v.turned("driver_well", (f, 1.19, l), [(.234, .37), (.234, 0), (0, 0)], (0, 1, 0), colour="interior", segs=32).data.flip_normals()
    v.turned("driver_hatch_m", (f, DECK + .017, l), [(0, .036), (.232, .034), (.268, .016), (.268, 0), (0, 0)], (0, 1, 0), "hatch_driver", "paint", 36)
    v.box("driver_hatch_arm", (f - .06, DECK + .035, l + .245), (.10, .026, .16), "hatch_driver", "paint", .006)
    v.cyl("driver_hatch_pin", (f - .06, DECK - .01, l + .315), (f - .06, DECK + .062, l + .315), .036, "hatch_driver", "steel", 18, bevel=.005)
    v.pipe("driver_hatch_grip", [(f - .08, DECK + .045, l - .15), (f - .08, DECK + .078, l - .15), (f + .08, DECK + .078, l - .15), (f + .08, DECK + .045, l - .15)], .010, "hatch_driver", "dark", 8)
    for i, (df, dl, yaw) in enumerate(((.385, 0, 0), (.330, .235, 28), (.330, -.235, -28))):      # vision blocks in front of the hatch
        v.box(f"driver_scope_{i}", (f + df, DECK + .022, l + dl), (.10, .085, .20), rot=(0, 0, yaw), bevel=.010, top=(.75, 1))
        a = math.radians(yaw)
        v.box(f"driver_scope_glass_{i}", (f + df + .049 * math.cos(a), DECK + .030, l + dl + .049 * math.sin(a)), (.008, .040, .15), colour="lens", rot=(0, 0, yaw), bevel=0)


def engine_deck(v):
    top = DECK
    for k, s in SIDES:                                                                       # two big cooling grilles, two intakes ahead of them
        for name, f0, f1, l0, l1, count in (("grille", -2.10, -3.10, .16, 1.02, 13), ("intake", -1.58, -1.96, .16, 1.02, 5)):
            v.box(f"{name}_dark_{k}", ((f0 + f1) / 2, top + .002, s * (l0 + l1) / 2), (f0 - f1 - .04, .004, l1 - l0 - .04), colour="rubber", bevel=0)
            for e, (a, b, w, z) in enumerate((((f0 + f1) / 2, l0, f0 - f1, .045), ((f0 + f1) / 2, l1, f0 - f1, .045))):
                v.box(f"{name}_frame_{k}{e}", (a, top + .015, s * b), (w, .034, z), bevel=.005)
            for e, a in enumerate((f0 - .0225, f1 + .0225)):
                v.box(f"{name}_frame_end_{k}{e}", (a, top + .015, s * (l0 + l1) / 2), (.045, .034, l1 - l0 - .044), bevel=.005)
            for i, q in enumerate(between((f0 - .075,), (f1 + .075,), count)):
                v.box(f"{name}_slat_{k}{i}", (q[0], top + .014, s * (l0 + l1) / 2), (.044, .008, l1 - l0 - .05), rot=(0, 32, 0), bevel=0)
            v.bolts(f"{name}_bolts_{k}", [((f, top + .032, s * l), (0, 1, 0)) for f in between((f0 - .05,), (f1 + .05,), 4) for f in f for l in (l0, l1)], .010, .008)
        v.box(f"deck_hatch_{k}", (-2.35, top + .006, s * 1.33), (.70, .016, .44), bevel=.005)      # battery and filter covers
        v.bolts(f"deck_hatch_bolts_{k}", [((-2.35 + a, top + .014, s * (1.33 + b)), (0, 1, 0)) for a in (-.31, 0, .31) for b in (-.18, .18)], .010, .008)
        v.box(f"deck_box_{k}", (-3.02, top + .055, s * 1.33), (.62, .11, .46), bevel=.014)        # tool boxes, low enough for the turret to pass
        v.box(f"deck_box_lid_{k}", (-3.02, top + .112, s * 1.33), (.635, .014, .475), bevel=.004)
        for q in (-.2, .2):
            v.box(f"deck_box_latch_{k}{q}", (-3.02 + q, top + .085, s * 1.567), (.035, .06, .012), colour="steel", bevel=.003)
    v.turned("fuel_cap", (-1.76, top, 0), [(0, .034), (.070, .032), (.085, .022), (.085, 0), (0, 0)], (0, 1, 0), segs=24)
    v.box("deck_spine", (-2.60, top + .010, 0), (1.0, .022, .20), bevel=.005)
    path = [(1.55, 1.63), (-1.35, 1.63)]                                                      # tow cables along both edges of the deck
    for k, s in SIDES:
        v.pipe(f"cable_{k}", [(path[0][0], DECK + .020, s * 1.555)] + [(f, DECK + .018, s * (1.555 + .024 * math.sin(f * 3.4))) for f in between((1.35,), (-1.15,), 9) for f in f] + [(path[1][0], DECK + .020, s * 1.555)], .015, colour="dark", segs=8)
        for q, f in enumerate((1.60, -1.40)):
            v.ring(f"cable_eye_{k}{q}", (f, DECK + .022, s * 1.555), .045, .014, "up", "body", "dark", 16, 7)
            v.cyl(f"cable_hook_{k}{q}", (f, DECK - .01, s * 1.555), (f, DECK + .055, s * 1.555), .021, colour="paint", segs=12, bevel=.004)
        for q, f in enumerate((1.0, .1, -.8)):
            v.box(f"cable_clip_{k}{q}", (f, DECK + .022, s * 1.555), (.035, .050, .075), bevel=.006)


def rear(v):
    f = -3.50
    v.box("exhaust_frame", (f - .015, 1.375, 0), (.07, .24, 1.62), bevel=.010)
    v.box("exhaust_dark", (f - .052, 1.375, 0), (.004, .19, 1.54), colour="rubber", bevel=0)
    for i in range(6):
        v.box(f"exhaust_slat_{i}", (f - .058, 1.295 + i * .032, 0), (.034, .007, 1.54), colour="dark", rot=(0, -35, 0), bevel=0)
    for i in range(5):
        v.box(f"exhaust_rib_{i}", (f - .060, 1.375, -.52 + i * .26), (.034, .20, .014), colour="paint", bevel=.002)
    for k, s in SIDES:
        v.bone(f"flap_rear_{k}", (-3.46, 1.108, s * 1.42))
        v.bone(f"bin_rear_{k}", (f - .02, 1.27, s * 1.09))
        v.box(f"mud_flap_{k}", (-3.46, .908, s * 1.42), (.028, .396, .60), f"flap_rear_{k}", "rubber", .003)
        v.box(f"mud_flap_bar_{k}", (-3.4865, 1.13, s * 1.42), (.021, .05, .60), bevel=.003)
        v.box(f"tail_lamp_{k}", (f - .02, 1.30, s * 1.52), (.05, .10, .17), colour="dark", bevel=.008)
        v.box(f"tail_lamp_glass_{k}", (f - .046, 1.30, s * 1.555), (.008, .06, .06), colour="red", bevel=.002)
        v.box(f"tail_lamp_white_{k}", (f - .046, 1.30, s * 1.480), (.008, .06, .05), colour="lamp", bevel=.002)
        v.box(f"rear_can_{k}", (f - .10, 1.39, s * 1.09), (.17, .27, .36), f"bin_rear_{k}", bevel=.022)              # stowage bins either side of the exhaust
        v.box(f"rear_can_strap_{k}", (f - .10, 1.39, s * 1.09), (.182, .282, .035), f"bin_rear_{k}", "strap", .004)
    v.turned("hitch_ring", (-3.47, .92, 0), [(0, 0), (.10, 0), (.10, .03), (.055, .045), (.055, .13), (0, .13)], (-1, 0, 0), colour="paint", segs=24)
    v.pipe("hitch_hook", [(-3.60, .92, 0), (-3.68, .90, 0), (-3.71, .95, 0), (-3.67, 1.00, 0)], .022, colour="steel", segs=10)
    for k, s in SIDES:
        v.box(f"side_plate_{k}", (-3.02, 1.265, s * 1.717), (.62, .15, .018), bevel=.005)
        v.bolts(f"side_plate_bolts_{k}", [((-3.02 + a, 1.265 + b, s * 1.726), (0, 0, s)) for a in (-.27, 0, .27) for b in (-.05, .05)], .0102, .009, colour="paint")
        v.turned(f"rear_cover_{k}", (-3.458, .825, s * .28), [(0, 0), (.095, 0), (.095, .012), (.080, .022), (0, .022)], (-1, 0, 0), colour="paint", segs=24)
    v.box("phone_box", (f - .03, 1.03, -.82), (.10, .20, .16), bevel=.010)                       # telephone for the soldiers behind the tank
    v.box("rear_plate_hatch", (-3.468, 1.03, .40), (.016, .20, .34), bevel=.004)
    v.bolts("rear_plate_bolts", [((-3.476, u, l), (-1, 0, 0)) for u in (.955, 1.105) for l in (.27, .40, .53)], .010, .009)
