"""Turret on the foredeck: a low, faceted gunhouse without a crew, two automatic cannons side by side and a sight that turns by itself."""
import math

import boat_parts as BP
from vehicle_lib import rounded

SIDES = (("l", 1), ("r", -1))


def rig(v, G):
    f, u = G["ring"]
    p, h = G["pivot"]
    v.bone("turret", (f, u, 0))
    v.bone("gun", (p, h, 0), "turret")
    for k, s in SIDES:
        v.bone(f"barrel_{k}", (p + .45, h, s * G["apart"]), "gun")                           # slides back when it fires
        v.bone(f"socket_muzzle_{k}", (G["muzzle"] + .02, h, s * G["apart"]), f"barrel_{k}")
        v.bone(f"socket_smoke_{k}", (f - .05, 2.15, s * 1.30), "turret")
        v.bone(f"socket_case_{k}", (p - .10, 1.72, s * .50), "turret")
    a, b = G["sight"]
    v.bone("sight_gunner", (a, 2.30, b), "turret")
    v.bone("socket_sight", (a + .16, 2.435, b), "sight_gunner")


def build(v, S, G):
    B = "turret"
    F, U = G["ring"]
    p, h = G["pivot"]
    D = S.deck(F)
    # ---- fixed foot on the deck
    v.turned("plinth", (F, D - .06, 0), [(0, 0), (1.17, 0), (1.17, .085), (1.10, .13), (1.10, U - D + .035), (1.07, U - D + .06), (0, U - D + .06)], (0, 1, 0), colour="paint", segs=48)
    v.bolts("plinth_bolts", [((F + 1.135 * math.cos(a), D + .035, 1.135 * math.sin(a)), (0, 1, 0)) for a in (math.tau * (i + .5) / 24 for i in range(24))], .014, .012, segs=6)
    v.turned("gunhouse_ring", (F, U - .012, 0), [(0, 0), (1.00, 0), (1.00, .055), (0, .055)], (0, 1, 0), B, "dark", 48)
    # ---- armour
    m = lambda pts: v.hull([(F + a, b, c) for a, b, c in pts], True)                           # noqa: E731
    lo, wa = U + .02, 1.92
    body = m([(1.22, lo, .60), (.48, lo, 1.04), (-1.02, lo, 1.04), (-1.36, lo + .06, .78), (1.52, wa, .56), (.62, wa, 1.18), (-1.06, wa, 1.18), (-1.50, wa, .76), (.72, 2.20, .56), (.42, 2.22, .84), (-.98, 2.26, .88), (-1.36, 2.22, .66)])
    v.round_edges(body, .018, 2, min_deg=14)
    slot = v.hull([(a, b, q * .45) for q in (1, -1) for a, b in ((p - .30, 1.690), (p + .05, 1.675), (p + 1.2, 1.45), (p - .30, 2.7), (p + 1.2, 2.7))])
    v.part("gunhouse", v.halve(v.boolean(body, slot)), B, bevel=.005)
    v.box("slot_back", (p - .296, 1.95, 0), (.012, .52, .89), B, "dark", 0)
    v.part("slot_visor", v.hull([(a, b, q * w) for q in (1, -1) for a, w, b0, b1 in ((p - .42, .52, 2.190, 2.232), (p - .16, .52, 2.198, 2.228), (p + .060, .43, 2.206, 2.222)) for b in (b0, b1)]), B, bevel=.006)
    v.bolts("slot_visor_bolts", [((p - .36, 2.230, l), (0, 1, 0)) for l in (-.42, -.14, .14, .42)], .012, .010, B)
    for k, s in SIDES:
        L = lambda a, b, c: (F + a, b, s * c)                                                # noqa: E731
        # second skin on the slanted sides, with a gap behind
        q0, q1, q2, q3 = (.50, wa + .035, 1.162), (-.98, wa + .035, 1.162), (-.93, 2.215, .905), (.36, 2.180, .870)
        for i, (t0, t1) in enumerate(((.01, .325), (.345, .655), (.675, .99))):
            mix = lambda x, y, t: tuple(i_ + (j_ - i_) * t for i_, j_ in zip(x, y))          # noqa: E731
            quad = [mix(q0, q1, t0), mix(q0, q1, t1), mix(q3, q2, t1), mix(q3, q2, t0)]
            n = (0, .69, .72)
            v.part(f"cheek_{k}{i}", v.hull([L(*(x + y * d for x, y in zip(c, n))) for c in quad for d in (-.03, .034)]), B, bevel=.008)
            cc = tuple(sum(c[j] for c in quad) / 4 for j in range(3))
            v.bolts(f"cheek_bolts_{k}{i}", [(L(*(cc[j] + (c[j] - cc[j]) * .78 + n[j] * .034 for j in range(3))), (0, .69, s * .72)) for c in quad], .014, .011, B, segs=6)
        BP.smoke_tubes(v, f"smoke_{k}", L(.02, 2.11, 1.095), s, bone=B, yaw0=24, step=14, pitch=.34)
        v.part(f"case_port_{k}", v.hull([L(a, b, c) for a in (.42, .10) for b, c in ((1.70, 1.05), (1.86, 1.12), (1.70, 1.115), (1.86, 1.185))]), B, "dark", .006)      # empty cases leave here
        for i, a in enumerate((.30, -.95)):
            v.pipe(f"lift_eye_{k}{i}", [L(a - .07, 2.21, .74), L(a - .055, 2.315, .735), L(a + .055, 2.315, .735), L(a + .07, 2.21, .74)], .015, B, "paint", 8)
        # doors for loading the ammunition
        v.part(f"ammo_door_{k}", v.hull([L(a, b + d, c) for a in (-.88, -.36) for c in (.10, .62) for b, d in ((2.245, -.01), (2.245, .030))]), B, bevel=.008)
        for a in (-.75, -.49):
            v.box(f"ammo_hinge_{k}{a}", L(a, 2.283, .635), (.09, .028, .05), B, "steel", .004)
        v.pipe(f"ammo_grip_{k}", [L(-.70, 2.27, .20), L(-.70, 2.32, .20), L(-.54, 2.32, .20), L(-.54, 2.27, .20)], .008, B, "steel", 7)
        v.box(f"rear_box_{k}", L(-1.49, 2.02, .38), (.10, .24, .46), B, bevel=.012)
        for i in (-1, 1):
            v.box(f"rear_box_latch_{k}{i}", L(-1.545, 2.06, .38 + i * .13), (.014, .07, .035), B, "steel", .003)
    v.box("roof_vent", (F - .62, 2.285, 0), (.30, .055, .15), B, bevel=.012)
    guns(v, G)
    sight(v, G)


def guns(v, G):
    P = "gun"
    p, h = G["pivot"]
    # one cradle carries both barrels
    v.part("cradle", v.halve(v.round_edges(v.hull([(p + a, h + b, q * l) for q in (1, -1) for a, b, l in ((-.17, .20, .425), (-.20, -.02, .425), (-.12, -.175, .425), (.10, .258, .425), (.42, .165, .425), (.46, -.11, .425), (.66, .10, .39), (.68, -.085, .39))]), .022, 2, min_deg=12)), P, bevel=0)
    v.bolts("cradle_bolts", [((p + .27, h + .205, l), (.25, 1, 0)) for l in (-.36, -.12, .12, .36)], .014, .011, P, segs=6)
    for k, s in SIDES:
        l, R = s * G["apart"], f"barrel_{k}"
        c = lambda a, l=l: (p + a, h, l)                                                     # noqa: E731
        v.turned(f"gun_collar_{k}", c(.655), [(0, 0), (.128, 0), (.128, .05), (.116, .075), (.098, .080), (.098, .02), (0, .02)], (1, 0, 0), P, "paint", 24)
        v.bolts(f"gun_collar_bolts_{k}", [((p + .715, h + .112 * math.sin(a), l + .112 * math.cos(a)), (1, 0, 0)) for a in (math.tau * i / 8 for i in range(8))], .010, .016, P, "dark", 6)
        M = G["muzzle"] - p - .68
        spring = [(0, 0), (.088, 0)]                                                         # recoil spring in its sleeve
        for i in range(9):
            x = .03 + i * .042
            spring += [(.070, x), (.088, x + .008), (.088, x + .026), (.070, x + .034)]
        v.turned(f"gun_spring_{k}", c(.66), [*spring, (.070, .42), (0, .42)], (1, 0, 0), R, "dark", 16, smooth=45)
        v.turned(f"gun_barrel_{k}", c(.68), [(0, 0), (.066, 0), (.066, .40), (.084, .41), (.084, .50), (.066, .52), (.063, 1.02), (.080, 1.04), (.080, 1.42), (.061, 1.45), (.049, M - .37), (.049, M - .30), (0, M - .30)], (1, 0, 0), R, "steel", 20)
        for i, x in enumerate((1.10, 1.23, 1.36)):
            v.turned(f"gun_sleeve_band_{k}{i}", c(.68 + x), [(.078, 0), (.087, .003), (.087, .022), (.078, .025)], (1, 0, 0), R, "dark", 20, closed=True)
        # muzzle brake: a slotted sleeve with an open mouth
        v.turned(f"gun_brake_{k}", c(.68 + M - .34), [(.045, 0), (.062, .01), (.074, .05), (.074, .29), (.080, .30), (.080, .335), (.074, .34), (.030, .34), (.028, .22), (0, .22)], (1, 0, 0), R, "dark", 20)
        for i in range(3):
            for j in range(6):
                a = math.tau * (j + .5 * (i % 2)) / 6
                v.box(f"gun_brake_slot_{k}{i}{j}", (p + .68 + M - .255 + i * .075, h + .0725 * math.sin(a), l + .0725 * math.cos(a)), (.045, .004, .022), R, "rubber", 0, (90 - math.degrees(a), 0, 0))
    v.box("gun_tie", (p + .95, h, 0), (.07, .05, 2 * G["apart"] - .15), P, "dark", .008)         # keeps the two sleeves apart
    for s in (1, -1):
        v.turned(f"gun_tie_ring_{s}", (p + .915, h, s * G["apart"]), [(.090, 0), (.108, 0), (.108, .07), (.090, .07)], (1, 0, 0), P, "dark", 20, closed=True)
        v.box(f"gun_tie_arm_{s}", (p + .82, h + .125, s * G["apart"]), (.27, .022, .05), P, "dark", .004)
        v.box(f"gun_tie_post_{s}", (p + .95, h + .115, s * G["apart"]), (.07, .035, .05), P, "dark", .004)


def sight(v, G):
    f, l = G["sight"]
    H = "sight_gunner"
    v.turned("sight_base", (f, 2.19, l), [(0, .11), (.115, .11), (.140, .085), (.155, 0), (0, 0)], (0, 1, 0), "turret", "paint", 28)
    v.turned("sight_neck", (f, 2.298, l), [(0, 0), (.10, 0), (.10, .035), (0, .035)], (0, 1, 0), H, "dark", 24)
    v.part("sight_head", v.round_edges(v.prism(rounded([(-.15, -.095), (-.15, .095), (.09, .14), (.145, .14), (.145, -.14), (.09, -.14)], .028, 3), lambda a, b: (f + a, 2.325, l + b), lambda a, b: (f + a * .96, 2.535, l + b * .94)), .014, 2, min_deg=40), H, bevel=0)
    v.box("sight_mouth", (f + .1435, 2.435, l), (.008, .155, .225), H, "rubber", 0, (0, -1.5, 0))
    v.box("sight_lens", (f + .148, 2.440, l + .040), (.010, .115, .115), H, "lens", .004, (0, -1.5, 0))
    v.cyl("sight_lens_b", (f + .140, 2.435, l - .068), (f + .154, 2.435, l - .068), .034, H, "lens", 18)
    v.box("sight_visor", (f + .170, 2.532, l), (.08, .012, .25), H, "paint", .003)
