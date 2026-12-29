"""Vehicle stage 04: detailed exterior of the 4x4 patrol truck.

The painted bodywork is cut from solid shells with rounded edges; the doors come out of the same
shell as the openings they close, so both follow one surface.
"""
import math

import roof_gun
import vehicle_lib as VL
from vehicle_lib import between, rect, rounded, spline


def build(v, X):
    """X carries the shared layout: sizes, outlines, sides, doors, antenna points and helpers."""
    ROOF, BELT, SIDES, DOORS, WIN, OPEN, half, grow, WIPE, ANT = (getattr(X, k) for k in "ROOF BELT SIDES DOORS WIN OPEN half grow WIPE ANT".split())
    fa, ra, AT, AB = X.fa, X.ra, X.ARCH_T, X.ARCH_B
    BW = 1.07
    fender = lambda f: 1.33 - 0.14 * (f - 1.0) / 1.27                                 # noqa: E731  top of the front wings
    hood = lambda f: 1.395 - 0.115 * (f - 1.0) / 1.1                                  # noqa: E731  top of the bonnet

    # ------------------------------------------------------------ cab and front body: one shell
    cab = v.hull([(-1.275, ROOF, 0.90), (0.36, ROOF, 0.90), (-1.275, BELT, BW), (0.9535, BELT, BW), (1.0, 1.33, BW), (1.0, 0.58, BW), (-1.275, 0.58, BW)], mirror=True)
    front = v.hull([(1.0, 0.70, BW), (1.0, 1.33, BW), (2.27, 0.72, 1.045), (2.27, 1.19, 1.045)], mirror=True)
    outer = v.boolean(cab, front, "UNION")
    v.round_edges(outer, 0.046, 4, lambda f, u, l: u > 0.75 and not (0.95 < f < 1.05 and u < 1.30), clamp=False)

    def cavity(t, floor=0.40):
        """Room inside the cab with walls t thick."""
        c = 0.6964 * 0.36 + 0.7177 * ROOF - t                                          # windscreen plane, moved in
        at = lambda u: (c - 0.7177 * u) / 0.6964                                       # noqa: E731
        return v.hull([(-1.275 + t, ROOF - t, half(ROOF - t) - t), (at(ROOF - t), ROOF - t, half(ROOF - t) - t), (-1.275 + t, BELT, BW - t), (at(BELT), BELT, BW - t),
                       (0.97, (c - 0.6964 * 0.97) / 0.7177, BW - t), (0.97, floor, BW - t), (-1.275 + t, floor, BW - t)], mirror=True)

    def arch(c, s, inner):
        """Wheel opening through one side."""
        poly = [(c - AB, 0.50), (c - AB, 0.58), (c - AT, 1.12), (c + AT, 1.12), (c + AB, 0.58), (c + AB, 0.50)]
        return v.prism(poly, lambda a, b: (a, b, s * inner), lambda a, b: (a, b, s * 1.3))

    def through(poly, s, l0=0.80, l1=1.25):
        return v.prism(poly, lambda a, b: (a, b, s * l0), lambda a, b: (a, b, s * l1))

    # Windscreen plane in metres: a to the left, c down the glass from the roof edge, d out of the glass.
    SL = math.hypot(0.64, 0.62)
    ws = lambda a, c, d=0.0: (0.36 + 0.64 * c / SL + 0.6964 * d, ROOF - 0.62 * c / SL + 0.7177 * d, a)      # noqa: E731
    PANE = {s: [(s * 0.055, 0.105), (s * 0.77, 0.105), (s * 0.885, 0.700), (s * 0.055, 0.700)] for s in (1, -1)}
    skin = v.copy(outer)                                                               # the doors are cut from this one
    body = v.boolean(outer, [cavity(0.045), v.hull([(1.03, 0.5, 1.03), (1.03, fender(1.03) - 0.035, 1.03), (2.235, 0.5, 1.005), (2.235, fender(2.235) - 0.035, 1.005)], mirror=True),
                             v.prism(rect(1.045, -0.765, 2.215, 0.765), lambda a, b: (a, 1.0, b), lambda a, b: (a, 1.6, b))])
    for s in (1, -1):
        v.boolean(body, [arch(fa, s, 0.44), arch(ra, s, 0.48), *(through(rounded(OPEN[ax], 0.03, 3), s) for ax in "fr"),
                         v.prism(rounded(PANE[s], 0.02, 2), lambda a, b: ws(a, b, -0.09), lambda a, b: ws(a, b, 0.05))])
        v.boolean(body, v.prism(rounded(rect(-0.135, -0.135, 0.135, 0.135), 0.03, 2), lambda a, b, s=s: (2.20, 0.99 + b, s * 0.78 + a), lambda a, b, s=s: (2.30, 0.99 + b, s * 0.78 + a)))
    v.boolean(body, [v.drum((X.TURRET, 0), 0.425, 1.8, 2.1, 40), v.prism(rounded(rect(-0.47, 0.885, 0.47, 1.125), 0.035), lambda a, b: (2.15, b, a), lambda a, b: (2.33, b, a))])
    v.part("body_shell", body)

    # ------------------------------------------------------------ doors
    skin = v.boolean(skin, cavity(0.055))
    for k, s in SIDES.items():
        side = lambda a, b, d=0.0, s=s: (a, b, s * (half(b) + d))                      # noqa: E731
        inn = (0, 0, -s)
        for ax in "fr":
            d = f"door_{ax}{k}"
            hinge = DOORS[ax + k][0]
            leaf = v.boolean(v.copy(skin), through(rounded(grow(OPEN[ax], -0.007), 0.025, 3), s), "INTERSECT")
            v.boolean(leaf, through(rounded(WIN[ax], 0.02, 3), s))
            v.part(d, leaf, d)
            pane = grow(WIN[ax], 0.012) if X.WRECK else [(WIN[ax][0][0] - 0.010, 1.462), (WIN[ax][2][0] - 0.035, 1.462), (WIN[ax][2][0] - 0.006, 1.425), (WIN[ax][0][0] - 0.010, 1.425)]      # wound down: only its upper edge stands over the sill
            v.sheet(f"{d}_glass", pane, lambda a, b, side=side: side(a, b, -0.024), inn, 0.018, bone=d, colour="glass", bevel=0)
            # bolted window frame
            v.sheet(f"{d}_frame", rounded(grow(WIN[ax], 0.043), 0.045), lambda a, b, side=side: side(a, b, 0.009), inn, 0.012, bone=d, holes=(rounded(grow(WIN[ax], -0.002), 0.022),), bevel=0.003)
            v.sheet(f"{d}_seal", rounded(grow(WIN[ax], 0.001), 0.022), lambda a, b, side=side: side(a, b, 0.004), inn, 0.026, bone=d, colour="dark", holes=(rounded(grow(WIN[ax], -0.009), 0.018),), bevel=0)
            mid = grow(WIN[ax], 0.022)
            nrm = (0, 0.283, s * 0.959)
            v.bolts(f"{d}_bolts", [(side(a, b, 0.009), nrm) for a, b in between(mid[0], mid[1], 6, 0.03) + between(mid[2], mid[3], 7 if ax == "f" else 6, 0.03)], 0.0105, 0.007, bone=d, colour="dark")
            # raised lower panel, handle, hinges
            x0, x1 = (-0.185, 0.755) if ax == "f" else (-0.915, -0.405)
            v.sheet(f"{d}_plate", rounded(rect(x0, 0.765, x1, 1.195), 0.045), lambda a, b, side=side: side(a, b, 0.011), inn, 0.014, bone=d, bevel=0.006)
            hx = hinge - (0.99 if ax == "f" else 0.72)
            v.sheet(f"{d}_handle_cup", rounded(rect(hx - 0.085, 1.255, hx + 0.085, 1.31), 0.02, 3), lambda a, b, side=side: side(a, b, 0.004), inn, 0.006, bone=d, colour="dark", bevel=0)
            v.box(f"{d}_handle", (hx, 1.283, s * 1.103), (0.145, 0.026, 0.016), bone=d, colour="dark", bevel=0.006)
            for o in (-0.055, 0.055):
                v.box(f"{d}_handle_post{o}", (hx + o, 1.283, s * 1.085), (0.018, 0.020, 0.034), bone=d, colour="dark", bevel=0)
            for u in (0.86, 1.14):
                v.cyl(f"{d}_hinge{u}", (hinge + 0.012, u - 0.055, s * 1.086), (hinge + 0.012, u + 0.055, s * 1.086), 0.015, colour="paint", segs=12, bevel=0.003)
                v.box(f"{d}_hinge_leaf{u}", (hinge - 0.045, u, s * 1.075), (0.085, 0.075, 0.012), bone=d, bevel=0.003)
                v.box(f"{d}_hinge_base{u}", (hinge + 0.045, u, s * 1.073), (0.050, 0.075, 0.010), bevel=0.003)

            # door jamb: a lip behind the gap that the door closes against
            v.sheet(f"jamb_{ax}{k}", rounded(grow(OPEN[ax], 0.010), 0.03, 3), lambda a, b, side=side: side(a, b, -0.0565), inn, 0.012, colour="dark", holes=(rounded(grow(OPEN[ax], -0.022), 0.03, 3),), bevel=0)

        # ---------------------------------------------------- wheel houses and flares
        v.box(f"well_f_{k}", (1.62, 0.90, s * 0.445), (1.28, 0.50, 0.02), colour="paint", bevel=0)
        v.box(f"well_top_f_{k}", (1.62, 1.135, s * 0.735), (1.24, 0.02, 0.58), colour="paint", bevel=0)
        v.sheet(f"well_r_{k}", [(-2.33, 1.16), (-2.33, 0.65), (-0.985, 0.65), (-1.265, 1.13), (-1.265, 1.16)], lambda a, b, s=s: (a, b, s * 0.49), (0, 0, s), 0.02, colour="paint", bevel=0)
        for ax, c, g in (("f", fa, -1), ("r", ra, 1)):
            v.sheet(f"well_slope_{ax}{k}", [(0, 0.45 if ax == "f" else 0.49), (1, 0.45 if ax == "f" else 0.49), (1, 1.045), (0, 1.045)],
                    lambda t, b, s=s, c=c, g=g: (c + g * (AT + (AB - AT) * t), 1.13 - 0.55 * t, s * b), (g, 0.6, 0), 0.02, colour="paint", bevel=0)
        for ax, c in (("f", fa), ("r", ra)):
            out = [(c - AB - 0.025, 0.56), (c - AT - 0.018, 1.142), (c + AT + 0.018, 1.142), (c + AB + 0.025, 0.56)]
            lip = [(c + AB - 0.035, 0.56), (c + AT - 0.012, 1.09), (c - AT + 0.012, 1.09), (c - AB + 0.035, 0.56)]
            # The outer face leans in towards the bottom edge of the lip, like folded sheet steel.
            v.sheet(f"flare_{ax}{k}", out + lip, lambda a, b, s=s, c=c: (a, b, s * 1.135), (0, 0, -s), 0.115, colour="dark", bevel=0.007)
            v.bolts(f"flare_bolts_{ax}{k}", [((a, b, s * 1.135), (0, 0, s)) for p, q in ((out[0], out[1]), (out[1], out[2]), (out[2], out[3])) for a, b in
                                             between([p[0] * 0.965 + c * 0.035, p[1] - 0.024], [q[0] * 0.965 + c * 0.035, q[1] - 0.024], 4, 0.1)], 0.008, 0.004, colour="dark", segs=6)

        # ---------------------------------------------------- side steps, rails
        v.box(f"board_{k}", (0, 0.487, s * 1.02), (1.86, 0.045, 0.19), colour="dark", bevel=0.006)
        for i in range(30):
            v.box(f"board_rib_{k}{i}", (-0.90 + i * 1.80 / 29, 0.512, s * 1.02), (0.018, 0.010, 0.17), colour="dark", bevel=0)
        for f in (-0.6, 0, 0.6):
            v.box(f"board_arm_{k}{f}", (f, 0.525, s * 0.74), (0.07, 0.035, 0.66), colour="dark", bevel=0.004)
        v.pipe(f"roof_rail_{k}", [(-1.14, 2.005, s * 0.80), (0.14, 2.005, s * 0.80)], 0.014)
        for e in (-1.14, 0.14):
            v.turned(f"roof_rail_end_{k}{e}", (e, 2.005, s * 0.80), [(0, 0.012), (0.012, 0.009), (0.017, 0), (0.012, -0.009), (0, -0.012)], (1, 0, 0), segs=10)
        for i, f in enumerate((-1.02, -0.68, -0.32, 0.02)):
            v.cyl(f"roof_rail_post_{k}{i}", (f, 1.945, s * 0.80), (f, 2.0, s * 0.80), 0.010, segs=8)
            v.cyl(f"roof_rail_foot_{k}{i}", (f, 1.945, s * 0.80), (f, 1.957, s * 0.80), 0.022, segs=10)
        v.pipe(f"bed_rail_{k}", spline([(-2.27, 1.37, s * 1.0), (-2.27, 1.50, s * 1.0)], 1) + [(-2.262, 1.527, s * 1.0), (-2.24, 1.54, s * 1.0), (-1.38, 1.54, s * 1.0), (-1.358, 1.527, s * 1.0), (-1.35, 1.50, s * 1.0), (-1.35, 1.37, s * 1.0)], 0.0145)
        v.pipe(f"bed_rail_mid_{k}", [(-1.81, 1.37, s * 1.0), (-1.81, 1.54, s * 1.0)], 0.012)
        for f in (-2.27, -1.81, -1.35):
            v.cyl(f"bed_rail_foot_{k}{f}", (f, 1.370, s * 1.0), (f, 1.383, s * 1.0), 0.024, segs=12)

        # ---------------------------------------------------- mirrors
        m = f"mirror_{k}"
        v.pipe(f"mirror_arm_{k}", [(0.80, 1.63, s * 0.985), (0.83, 1.625, s * 1.17)], 0.011, m)
        v.pipe(f"mirror_arm2_{k}", [(0.90, 1.41, s * 1.055), (0.84, 1.455, s * 1.17)], 0.011, m)
        v.box(f"mirror_mount_{k}", (0.80, 1.63, s * 0.985), (0.05, 0.05, 0.03), m, "dark", 0.006)
        v.box(f"mirror_mount2_{k}", (0.90, 1.41, s * 1.055), (0.05, 0.05, 0.03), m, "dark", 0.006)
        v.box(f"mirror_head_{k}", (0.845, 1.54, s * 1.23), (0.070, 0.30, 0.185), m, "dark", 0.024)
        v.box(f"mirror_face_{k}", (0.808, 1.54, s * 1.23), (0.006, 0.255, 0.145), m, "mirror", 0.002)

        # ---------------------------------------------------- lamps
        LU, LL = 0.99, s * 0.78
        octo = [(0.135 * a, 0.135 * b) for a, b in ((-0.62, 1), (0.62, 1), (1, 0.62), (1, -0.62), (0.62, -1), (-0.62, -1), (-1, -0.62), (-1, 0.62))]
        hole = [(0.103 * math.cos(math.tau * i / 28), 0.103 * math.sin(math.tau * i / 28)) for i in range(28)]
        v.sheet(f"lamp_box_{k}", octo, lambda a, b, LL=LL: (2.325, LU + b, LL + a), (-1, 0, 0), 0.07, colour="dark", holes=(hole,), bevel=0.006)
        v.turned(f"lamp_bowl_{k}", (2.255, LU, LL), [(0.0, 0.008), (0.04, 0.012), (0.08, 0.034), (0.100, 0.062)], (1, 0, 0), colour="chrome", segs=20)
        v.turned(f"lamp_bezel_{k}", (2.325, LU, LL), [(0.112, -0.004), (0.110, 0.012), (0.098, 0.012), (0.090, -0.004)], (1, 0, 0), colour="dark", closed=True)
        v.turned(f"lamp_{k}", (2.318, LU, LL), [(0.096, 0), (0.080, 0.012), (0.045, 0.022), (0, 0.025)], (1, 0, 0), colour="lamp")
        for o in (-0.036, 0.036):
            v.pipe(f"lamp_guard_{k}{o}", [(2.320, LU - 0.132, LL + o), (2.362, LU - 0.118, LL + o), (2.366, LU, LL + o), (2.362, LU + 0.118, LL + o), (2.320, LU + 0.132, LL + o)], 0.0065, segs=7)
        v.box(f"indicator_base_{k}", (2.268, 0.99, s * 0.972), (0.018, 0.135, 0.078), colour="dark", bevel=0.006)
        v.box(f"indicator_{k}", (2.282, 0.99, s * 0.972), (0.026, 0.118, 0.062), colour="amber", bevel=0.009)
        v.box(f"marker_{k}", (1.13, 1.235, s * 1.073), (0.055, 0.028, 0.016), colour="amber", bevel=0.005)
        v.sheet(f"tail_{k}", rounded(rect(0.875, 0.845, 1.03, 1.135), 0.015, 2), lambda a, b, s=s: (-2.402, b, s * a), (1, 0, 0), 0.026, colour="dark", bevel=0.004)
        v.box(f"tail_stop_{k}", (-2.405, 1.058, s * 0.9525), (0.024, 0.112, 0.112), colour="red", bevel=0.008)
        v.box(f"tail_ind_{k}", (-2.405, 0.922, s * 0.9525), (0.024, 0.112, 0.112), colour="amber", bevel=0.008)

        # roof spot lights
        v.box(f"spot_{k}", (0.255, 1.998, s * 0.725), (0.070, 0.075, 0.105), colour="dark", bevel=0.014)
        v.box(f"spot_foot_{k}", (0.252, 1.953, s * 0.725), (0.045, 0.022, 0.07), colour="dark", bevel=0.004)
        v.turned(f"spot_rim_{k}", (0.288, 1.998, s * 0.725), [(0.036, 0), (0.036, 0.010), (0.030, 0.010), (0.030, 0)], (1, 0, 0), closed=True, segs=20)
        v.turned(f"spot_lens_{k}", (0.288, 1.998, s * 0.725), [(0.032, 0.003), (0.018, 0.008), (0, 0.009)], (1, 0, 0), colour="lamp", segs=20)

        # ---------------------------------------------------- recovery lugs and shackles
        for e, f0, u0, l0, sg in (("f", 2.63, 0.71, 0.46, 1), ("r", -2.60, 0.68, 0.50, -1)):
            for o in (-0.021, 0.021):
                v.box(f"lug_{e}{k}{o}", (f0 - sg * 0.022, u0 + 0.018, s * l0 + o), (0.10, 0.095, 0.014), colour="steel", bevel=0.005)
            v.box(f"lug_plate_{e}{k}", (f0 - sg * 0.066, u0 + 0.012, s * l0), (0.014, 0.10, 0.095), colour="steel", bevel=0.004)
            v.cyl(f"lug_pin_{e}{k}", (f0, u0, s * l0 - 0.036), (f0, u0, s * l0 + 0.036), 0.011, f"shackle_{e}{k}", "steel", 10)
            v.ring(f"shackle_{e}{k}", (f0, u0 - 0.052, s * l0), 0.048, 0.013, "left", f"shackle_{e}{k}", "red", 18, 8)

        # ---------------------------------------------------- jerry cans
        j = f"jerrycan_{k}"
        c = s * 0.68
        v.box(f"can_{k}", (-2.475, 1.025, c), (0.145, 0.42, 0.31), j, "fabric", 0.030)
        for a, b in (((0.865, -0.11), (1.175, 0.11)), ((0.865, 0.11), (1.175, -0.11))):
            v.pipe(f"can_x_{k}{b[1]}", [(-2.549, a[0], c + a[1]), (-2.549, b[0], c + b[1])], 0.0075, j, "fabric", 6)
        for o in (-0.035, 0, 0.035):
            v.pipe(f"can_handle_{k}{o}", [(-2.475 + o, 1.225, c - 0.075), (-2.475 + o, 1.266, c - 0.060), (-2.475 + o, 1.266, c + 0.060), (-2.475 + o, 1.225, c + 0.075)], 0.008, j, "fabric", 6)
        v.cyl(f"can_cap_{k}", (-2.475, 1.225, c + 0.115), (-2.475, 1.262, c + 0.115), 0.024, j, "dark", 12, bevel=0.004)
        v.box(f"can_tray_{k}", (-2.468, 0.793, c), (0.185, 0.03, 0.36), colour="dark", bevel=0.005)
        v.box(f"can_tray_lip_{k}", (-2.556, 0.820, c), (0.010, 0.060, 0.36), colour="dark", bevel=0.003)
        for u in (0.93,):
            v.box(f"can_strap_{k}{u}", (-2.473, u, c), (0.166, 0.030, 0.330), colour="dark", bevel=0.004)
            v.box(f"can_buckle_{k}{u}", (-2.560, u, c + 0.06), (0.012, 0.040, 0.050), colour="steel", bevel=0.003)

        # ---------------------------------------------------- wipers
        w = f"wiper_{k}"
        v.cyl(f"wiper_hub_{k}", tuple(p - q for p, q in zip(WIPE(0.62, 0.915, s), (0.02, 0.02, 0))), tuple(p + q for p, q in zip(WIPE(0.62, 0.915, s), (0.008, 0.008, 0))), 0.016, w, segs=12)
        v.pipe(f"wiper_arm_{k}", [WIPE(0.62, 0.915, s), WIPE(0.40, 0.835, s)], 0.0065, w, segs=6)
        v.pipe(f"wiper_blade_{k}", [WIPE(0.53, 0.852, s), WIPE(0.10, 0.80, s)], 0.006, w, "rubber", 6)

    # ------------------------------------------------------------ windscreen
    for s in (1, -1):
        v.sheet(f"windscreen_{s}", grow(PANE[s], 0.010), lambda a, b: ws(a, b, -0.022), (-0.6964, -0.7177, 0), 0.018, colour="glass", bevel=0)
        v.sheet(f"windscreen_frame_{s}", rounded(grow(PANE[s], 0.045), 0.045), lambda a, b: ws(a, b, 0.010), (-0.6964, -0.7177, 0), 0.013, holes=(rounded(grow(PANE[s], -0.002), 0.022),), bevel=0.003)
        v.sheet(f"windscreen_seal_{s}", rounded(grow(PANE[s], 0.001), 0.022), lambda a, b: ws(a, b, 0.005), (-0.6964, -0.7177, 0), 0.026, colour="dark", holes=(rounded(grow(PANE[s], -0.010), 0.018),), bevel=0)
        mid = grow(PANE[s], 0.023)
        v.bolts(f"windscreen_bolts_{s}", [(ws(a, b, 0.010), (0.6964, 0.7177, 0)) for a, b in between(mid[0], mid[1], 6, 0.03) + between(mid[2], mid[3], 6, 0.03)], 0.0105, 0.007, colour="dark")
    for i in range(9):                                                                 # air intake louvres in front of the glass
        v.box(f"cowl_slot_{i}", (1.028, 1.372, -0.60 + i * 0.15), (0.030, 0.006, 0.105), colour="dark", bevel=0)

    # ------------------------------------------------------------ bonnet
    lid = v.hull([(1.018, 1.30, 0.825), (1.018, hood(1.018), 0.795), (2.10, hood(2.10), 0.775), (2.262, 1.215, 0.775), (2.262, 1.150, 0.79), (2.10, 1.20, 0.80)], mirror=True)
    v.round_edges(lid, 0.028, 4, lambda f, u, l: u > 1.19 and f > 1.03)
    v.boolean(lid, v.hull([(1.00, 1.0, 0.785), (1.00, hood(1.0) - 0.032, 0.765), (2.09, hood(2.09) - 0.032, 0.745), (2.232, 1.188, 0.745), (2.232, 1.0, 0.76)], mirror=True))
    v.boolean(lid, v.prism(rect(0.9, -1.0, 2.4, 1.0), lambda a, b: (a, fender(a) + 0.006, b), lambda a, b: (a, 1.0, b)))
    v.part("hood_lid", lid, "hood")
    bulge = v.hull([(1.02, hood(1.02) - 0.01, 0.47), (1.02, hood(1.02) + 0.030, 0.42), (2.02, hood(2.02) + 0.028, 0.36), (2.075, hood(2.075) - 0.01, 0.40)], mirror=True)
    v.round_edges(bulge, 0.018, 3, lambda f, u, l: u > hood(f) and f > 1.03)
    v.part("hood_bulge", bulge, "hood", bevel=0)
    for i in range(7):
        for s in (1, -1):
            f = 1.27 + i * 0.062
            v.box(f"hood_vent_{i}{s}", (f, hood(f) + 0.0325, s * 0.150), (0.034, 0.012, 0.265), "hood", "paint", 0.004, rot=(0, -9, 0))
            v.box(f"hood_vent_gap_{i}{s}", (f + 0.021, hood(f + 0.021) + 0.0285, s * 0.150), (0.012, 0.004, 0.255), "hood", "dark", 0)
    for s in (1, -1):
        v.box(f"hood_latch_{s}", (2.185, 1.262, s * 0.62), (0.105, 0.024, 0.050), "hood", "dark", 0.007, rot=(0, 12, 0))
        v.box(f"hood_latch_eye_{s}", (2.262, 1.205, s * 0.62), (0.020, 0.050, 0.034), "body", "dark", 0.005)

    v.sheet("hood_gutter", rect(1.035, -0.80, 2.235, 0.80), lambda a, b: (a, fender(a) - 0.036, b), (0, -1, 0), 0.010, colour="dark", holes=(rect(1.09, -0.72, 2.18, 0.72),), bevel=0)
    v.box("cab_seam", (-1.278, 1.245, 0), (0.012, 0.21, 2.10), colour="dark", bevel=0)

    # ------------------------------------------------------------ grille
    v.sheet("grille_frame", rounded(rect(-0.535, 0.828, 0.535, 1.158), 0.055, 5), lambda a, b: (2.288, b, a), (-1, 0, 0), 0.022, holes=(rounded(rect(-0.468, 0.890, 0.468, 1.112), 0.035, 4),), bevel=0.007)
    v.box("grille_back", (2.19, 1.00, 0), (0.012, 0.27, 0.98), colour="dark", bevel=0)
    for i in range(5):
        v.box(f"grille_{i}", (2.258, 0.914 + i * 0.0435, 0), (0.052, 0.010, 0.94), colour="dark", bevel=0.002, rot=(0, 28, 0))
    for l in (-0.235, 0.0, 0.235):
        v.box(f"grille_post_{l}", (2.262, 1.00, l), (0.030, 0.230, 0.018), colour="dark", bevel=0.002)

    # ------------------------------------------------------------ front bumper with winch, brush guard
    bump = v.prism([(2.285, -1.035), (2.43, -1.035), (2.605, -0.70), (2.605, 0.70), (2.43, 1.035), (2.285, 1.035)], lambda a, b: (a, 0.545, b), lambda a, b: (a, 0.815, b))
    v.round_edges(bump, 0.026, 4, lambda f, u, l: f > 2.30)
    v.boolean(bump, [v.prism(rect(2.515, -0.27, 2.75, 0.27), lambda a, b: (a, 0.600, b), lambda a, b: (a, 0.768, b)),
                     v.prism(rect(2.20, -0.99, 2.56, 0.99), lambda a, b: (min(a, 2.40) if abs(b) > 0.9 else a, 0.40, b), lambda a, b: (min(a, 2.40) if abs(b) > 0.9 else a, 0.572, b))])
    v.part("bumper_f", bump)
    v.turned("winch_drum", (2.555, 0.684, -0.20), [(0, 0), (0.058, 0), (0.058, 0.012), (0.036, 0.012), *[(r, 0.024 + 0.0297 * i + o) for i in range(12) for r, o in ((0.034, -0.0070), (0.042, 0.0))], (0.036, 0.388), (0.058, 0.388), (0.058, 0.40), (0, 0.40)],
             (0, 0, 1), colour="steel", segs=12, smooth=60)
    v.sheet("winch_fairlead", rounded(rect(-0.165, 0.617, 0.165, 0.750), 0.012, 2), lambda a, b: (2.628, b, a), (-1, 0, 0), 0.026, colour="dark", holes=(rounded(rect(-0.130, 0.650, 0.130, 0.717), 0.008, 2),), bevel=0.004)
    for s in (1, -1):
        v.cyl(f"winch_roller_{s}", (2.612, 0.650, s * 0.122), (2.612, 0.717, s * 0.122), 0.010, colour="steel", segs=10)
        v.turned(f"bumper_stud_{s}", (2.530, 0.700, s * 0.842), [(0.018, -0.004), (0.018, 0.006), (0.010, 0.014), (0, 0.016)], (0.886, 0, s * 0.463), segs=12)
    v.bolts("winch_bolts", [((2.628, u, l), (1, 0, 0)) for u in (0.633, 0.734) for l in (-0.148, 0.148)], 0.008, 0.005)
    v.pipe("bull_bar", [(2.550, 0.80, 0.352), (2.462, 1.105, 0.345), (2.449, 1.130, 0.337), (2.443, 1.140, 0.315), (2.443, 1.140, -0.315), (2.449, 1.130, -0.337), (2.462, 1.105, -0.345), (2.550, 0.80, -0.352)], 0.0225, segs=12)
    v.pipe("bull_bar_mid", [(2.505, 0.965, 0.350), (2.505, 0.965, -0.350)], 0.018, segs=10)
    for s in (1, -1):
        v.box(f"bull_bar_foot_{s}", (2.545, 0.820, s * 0.352), (0.085, 0.014, 0.085), colour="dark", bevel=0.004)

    # ------------------------------------------------------------ cargo bed
    bed = v.hull([(-2.38, 0.58, BW), (-2.38, BELT, BW), (-1.281, BELT, BW), (-1.281, 0.58, BW)], mirror=True)
    v.round_edges(bed, 0.046, 4, lambda f, u, l: u > 0.65 and f < -1.30)
    v.boolean(bed, [v.prism(rounded(rect(-2.325, -1.012, -1.318, 1.012), 0.03, 3), lambda a, b: (a, 1.185, b), lambda a, b: (a, 1.6, b)),
                    v.hull([(-2.335, 0.4, 1.03), (-2.335, 1.155, 1.03), (-1.2, 1.155, 1.03), (-1.2, 0.4, 1.03)], mirror=True), arch(ra, 1, 0.48), arch(ra, -1, 0.48)])
    v.part("bed_shell", bed)
    for k, s in SIDES.items():
        v.sheet(f"bed_plate_{k}", rounded(rect(-2.325, 1.150, -1.375, 1.335), 0.032), lambda a, b, s=s: (a, b, s * (BW + 0.010)), (0, 0, -s), 0.014, bevel=0.006)
        rear = v.prism([(-2.40, 0.375), (-2.40, 1.045), (-2.50, 1.045), (-2.565, 0.955), (-2.565, 0.375)], lambda a, b, s=s: (a, 0.572, s * b), lambda a, b, s=s: (a, 0.762, s * b))
        v.round_edges(rear, 0.024, 4, lambda f, u, l: f < -2.41)
        v.part(f"bumper_r_{s}", rear)
    v.box("bumper_r_mid", (-2.38, 0.665, 0), (0.07, 0.19, 0.80), bevel=0.012)

    # Load cover: quilted canvas, seven padded ribs across the bed.
    import bmesh
    bm = bmesh.new()
    nx, ny = 43, 7
    f0, f1, lw = -2.315, -1.328, 1.002
    grid = []
    for i in range(nx):
        a = i / (nx - 1)
        row = []
        for q in range(ny):
            b = -1 + 2 * q / (ny - 1)
            edge = max(0.0, abs(b) - 0.72) / 0.28
            up = 1.414 + 0.025 * abs(math.sin(math.pi * 7 * a)) ** 0.5 * (1 - edge) - 0.05 * edge ** 2 - 0.03 * (abs(2 * a - 1) ** 14) + 0.006 * math.sin(5.1 * a * 3 + 2.3 * b)
            row.append(bm.verts.new(VL.W(f0 + (f1 - f0) * a, up, lw * b)))
        grid.append(row)
    for i in range(nx - 1):
        for q in range(ny - 1):
            bm.faces.new((grid[i][q], grid[i + 1][q], grid[i + 1][q + 1], grid[i][q + 1]))
    rim = [e for e in bm.edges if len(e.link_faces) == 1]
    low = bmesh.ops.extrude_edge_only(bm, edges=rim)
    for x in low["geom"]:
        if isinstance(x, bmesh.types.BMVert):
            x.co.z = 1.20
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=0)
    v._add("cargo_pad", bm, "body", "fabric", 0, 60)

    # ------------------------------------------------------------ cargo
    v.box("cargo_box_m", (-2.02, 1.60, -0.42), (0.35, 0.26, 0.60), "cargo_box", "paint", 0.014)
    for i in range(7):
        v.box(f"cargo_box_rib_{i}", (-2.02, 1.602, -0.42 - 0.255 + i * 0.085), (0.372, 0.272, 0.036), "cargo_box", "paint", 0.008)
    v.box("cargo_box_lid", (-2.02, 1.700, -0.42), (0.378, 0.012, 0.622), "cargo_box", "dark", 0.004)
    for l in (-0.58, -0.26):
        v.box(f"cargo_box_catch_{l}", (-2.212, 1.690, l), (0.014, 0.060, 0.040), "cargo_box", "steel", 0.004)
    bag = v.hull([(-2.20, 1.445, 0.36), (-1.88, 1.445, 0.36), (-2.19, 1.62, 0.34), (-1.89, 1.62, 0.34)], mirror=True)
    v.round_edges(bag, 0.075, 5)
    for p in bag.data.vertices:                                                        # move to its side of the bed; soften with a few dents
        p.co.x += 0.40
        p.co.z += 0.008 * math.sin(p.co.x * 23) * math.cos(p.co.y * 19)
    v.part("cargo_bag_m", bag, "cargo_bag", "fabric", 0, 70)
    v.pipe("cargo_bag_zip", [(-2.04, 1.627, 0.12), (-2.04, 1.632, 0.40), (-2.04, 1.627, 0.68)], 0.006, "cargo_bag", "dark", 6)
    v.pipe("cargo_bag_grip", spline([(-1.95, 1.60, 0.31), (-1.92, 1.655, 0.35), (-1.92, 1.655, 0.45), (-1.95, 1.60, 0.49)], 3), 0.009, "cargo_bag", "dark", 6)
    prof = [(0, -0.72), (0.085, -0.72)]
    prof += [(0.115 + 0.009 * abs(math.sin(math.pi * i / 2)) - (0.016 if abs(abs(-0.70 + 1.40 * i / 20) - 0.42) < 0.03 else 0), -0.70 + 1.40 * i / 20) for i in range(21)] + [(0.085, 0.72), (0, 0.72)]
    v.turned("cargo_roll_m", (-1.60, 1.572, 0), prof, (0, 0, 1), "cargo_roll", "fabric", 13, smooth=70)
    for l in (-0.42, 0.42):
        v.turned(f"cargo_strap_{l}", (-1.60, 1.572, l - 0.02), [(0.107, 0), (0.114, 0.002), (0.114, 0.038), (0.107, 0.04)], (0, 0, 1), "cargo_roll", "dark", 13, closed=True)
        v.box(f"cargo_strap_buckle_{l}", (-1.67, 1.665, l), (0.035, 0.012, 0.05), "cargo_roll", "steel", 0.003, rot=(0, -38, 0))

    # ------------------------------------------------------------ snorkel
    path = spline([(1.20, 1.215, -1.078), (1.12, 1.255, -1.098), (1.00, 1.375, -1.106), (0.70, 1.690, -1.020), (0.46, 1.925, -0.950), (0.405, 1.950, -0.940), (0.400, 1.965, -0.940)], 4)
    v.pipe("snorkel", path, 0.038, segs=11)
    v.turned("snorkel_end", (1.20, 1.215, -1.078), [(0.040, -0.012), (0.046, 0), (0.044, 0.020), (0, 0.026)], (0.80, -0.55, 0.12), segs=16)
    v.box("snorkel_head", (0.392, 2.000, -0.940), (0.150, 0.120, 0.120), colour="dark", bevel=0.022)
    for i in range(4):
        v.box(f"snorkel_slot_{i}", (0.469, 1.960 + i * 0.027, -0.940), (0.006, 0.010, 0.080), colour="rubber", bevel=0)
    for p, n in ((path[10], 0.045), (path[17], 0.045)):
        v.box(f"snorkel_clamp_{p[0]:.2f}", (p[0] - 0.012, p[1] - 0.006, p[2] + 0.02), (0.075, 0.030, 0.10), colour="dark", bevel=0.005, rot=(0, -46, 0))

    # ------------------------------------------------------------ antenna
    v.box("antenna_plate", (-1.33, 1.385, 1.015), (0.07, 0.016, 0.07), colour="dark", bevel=0.004)
    v.turned("antenna_mount", (-1.33, 1.385, 1.03), [(0, 0), (0.026, 0), (0.026, 0.035), (0.017, 0.045), *[(r, 0.05 + 0.011 * i + o) for i in range(6) for r, o in ((0.014, 0), (0.019, 0.0055))], (0.013, 0.12), (0.013, 0.15), (0, 0.152)], (0, 1, 0), segs=9)
    for i in range(5):
        v.cyl(f"antenna_seg_{i}", ANT[i], ANT[i + 1], (0.011, 0.009, 0.006, 0.005, 0.004)[i], f"antenna_{i + 1:02d}", segs=8, r2=(0.009, 0.007, 0.005, 0.004, 0.003)[i])

    # ------------------------------------------------------------ turret
    T = X.TURRET
    v.turned("turret_ring_fixed", (T, ROOF - 0.004, 0), [(0.435, 0), (0.525, 0), (0.525, 0.028), (0.515, 0.034), (0.435, 0.034)], (0, 1, 0), closed=True, segs=36)
    v.turned("turret_ring", (T, ROOF, 0), [(0.43, 0.032), (0.51, 0.032), (0.51, 0.064), (0.502, 0.070), (0.43, 0.070)], (0, 1, 0), "turret", "steel", 36, closed=True)
    v.bolts("turret_bolts", [((T + 0.470 * math.cos(a), ROOF + 0.070, 0.470 * math.sin(a)), (0, 1, 0)) for a in (math.tau * i / 20 for i in range(20))], 0.0100, 0.008, "turret", "dark")
    PLAN = [(-0.30, 0.55), (0.24, 0.55), (0.53, 0.26), (0.53, 0.10)]
    for s in (1, -1):
        for i, (a, b) in enumerate(zip(PLAN, PLAN[1:])):
            L = math.dist(a, b)
            out = ((b[1] - a[1]) / L, -(b[0] - a[0]) / L)                              # inboard, in plan
            inw = (out[0], 0, s * out[1])

            def fn(t, u, d=0.0, a=a, b=b, L=L, s=s, out=out):
                q = 0.08 * (u - 2.02) - d
                return (T + a[0] + (b[0] - a[0]) * t / L + out[0] * q, u, s * (a[1] + (b[1] - a[1]) * t / L + out[1] * q))
            win = rect(L / 2 - 0.125, 2.19, L / 2 + 0.125, 2.36) if L > 0.3 else None
            v.sheet(f"shield_{s}{i}", [(-0.010, 2.02), (L + 0.010, 2.02), (L + 0.003, 2.41), (-0.003, 2.41)], fn, inw, 0.020, bone="turret", holes=(win,) if win else (), bevel=0.003)
            if win:
                v.sheet(f"shield_glass_{s}{i}", grow(win, 0.006), lambda t, u, fn=fn: fn(t, u, -0.004), inw, 0.014, bone="turret", colour="glass", bevel=0)
                v.sheet(f"shield_frame_{s}{i}", rounded(grow(win, 0.024), 0.012, 2), lambda t, u, fn=fn: fn(t, u, 0.012), inw, 0.016, bone="turret", colour="dark", holes=(rounded(grow(win, -0.004), 0.008, 2),), bevel=0.003)
            else:
                v.box(f"shield_foot_{s}{i}", (T + 0.505, 2.035, s * 0.18), (0.055, 0.045, 0.05), "turret", "steel", 0.005)
        v.box(f"shield_foot_{s}b", (T - 0.02, 2.035, s * 0.525), (0.10, 0.045, 0.055), "turret", "steel", 0.005)
        v.box(f"shield_gusset_{s}", (T + 0.372, 2.10, s * 0.366), (0.026, 0.16, 0.026), "turret", "steel", 0.004)
    v.box("shield_sill", (T + 0.533, 2.054, 0), (0.020, 0.060, 0.215), "turret", bevel=0.003)
    v.cyl("mount_post", (T + 0.47, 2.02, 0), (T + 0.47, ROOF + 0.092, 0), 0.03, "turret", "steel", 18, bevel=0.004)
    v.cyl("mount_collar", (T + 0.47, 2.018, 0), (T + 0.47, 2.045, 0), 0.050, "turret", "steel", 18, bevel=0.005)
    v.box("mount_beam", (T + 0.475, 2.028, 0), (0.085, 0.022, 0.52), "turret", "steel", 0.005)
    roof_gun.build(v, T, ROOF)

    VL.bpy.data.objects.remove(skin)
