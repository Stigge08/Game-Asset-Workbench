"""Cab over the engine bulkhead: driver on the left, gunner in the roof ring, a way through from the well on the right."""
import math

import boat_parts as BP
import roof_gun
import steering
from vehicle_lib import grow, rect, rounded, spline

SIDES = (("l", 1), ("r", -1))


def plan(S):
    """Outline of the cab: heights and the slopes of its front and sides."""
    D, R = S.DECK, S.ROOF
    H = R - D
    front = lambda t: (-.17 - .45 * t, D + H * t)                                            # noqa: E731
    side = lambda f, u: 1.20 + .0237 * (-.17 - f) - .2107 * (u - D) / H                      # noqa: E731
    return front, side, H


def rig(v, S, spec):
    v.bone("turret", (S.T, S.ROOF, 0))
    v.bone("socket_turret_weapon", (S.T + .47, S.ROOF + .21, 0), "turret")
    roof_gun.rig(v, S.T, S.ROOF)
    v.bone("steering_wheel", spec["steering"]["wheel"], axis=(*spec["steering"]["column"], 0))
    st = spec["steering"]["wheel"]
    front, side, H = plan(S)
    for k, s in SIDES:
        v.bone(f"hand_wheel_{k}", (st[0], st[1], st[2] + s * .19), "steering_wheel")
        v.bone(f"mirror_{k}", (-.42, S.DECK + .50, s * (side(-.42, S.DECK + .5) + .01)))
        v.bone(f"light_nav_{k}", (-1.95, S.DECK + .62, s * (side(-1.95, S.DECK + .62) + .05)))
        v.bone(f"light_head_{k}", (3.95, S.DECK + .115, s * 1.135))
        p = front(.10)
        v.bone(f"wiper_{k}", (p[0] + .03, p[1] + .02, s * .56), axis=(.86, .45, 0))
    v.bone("light_search", (.30, S.DECK + .40, -1.40))
    v.bone("foot_throttle", (-.325, 1.545, .46))
    v.bone("foot_brake", (-.34, 1.60, .58))
    d, g = spec["seats"]["driver"], spec["seats"]["gunner"]
    v.bone("seat_driver", d)
    v.bone("seat_gunner", g, "turret")
    v.bone("eye_driver", (d[0] + .05, d[1] + .73, d[2]))
    v.bone("entry_cab", (.25, S.FL, -.10))


def build(v, S, spec):
    D, R, T = S.DECK, S.ROOF, S.T
    front, side, H = plan(S)
    m = lambda f, u, d=0.0: side(f, u) - d                                                   # noqa: E731
    P = lambda d: [(f, u, s * m(f, u, d)) for s in (1, -1) for f, u in ((-.17 - d * 1.1, D - (.02 if d == 0 else .2)), (-2.28 + d, D - (.02 if d == 0 else .2)), (-.62 - d * .75, R - d), (-2.18 + d, R - d))]      # noqa: E731
    shell = v.round_edges(v.hull(P(0)), .034, 3, where=lambda f, u, l: u > D + .05)
    n = (H / math.hypot(H, .45), .45 / math.hypot(H, .45))                                   # outward normal of the windscreen
    scr = lambda l, t, d=0.0: (front(t)[0] + n[0] * d, front(t)[1] + n[1] * d, l)            # noqa: E731
    panes, cuts = [], [v.hull(P(.05)), v.drum((T, 0), .425, R - .3, R + .3, 40)]
    for k, s in SIDES:
        o = [(s * .055, .20), (s * .055, .85), (s * (m(*front(.85)) - .115), .85), (s * (m(*front(.20)) - .115), .20)]
        o = rounded(o, .035, 3)
        panes.append((f"screen_{k}", o, lambda a, b, d=0.0: scr(a, b, d), (-n[0], -n[1], 0)))
        for q, poly in enumerate(([(-.47, D + .20), (-.70, D + .69), (-1.18, D + .69), (-1.18, D + .20)], [(-1.34, D + .20), (-1.34, D + .69), (-1.86, D + .69), (-1.86, D + .20)])):
            panes.append((f"side_{k}{q}", rounded(poly, .035, 3), lambda a, b, d=0.0, s=s: (a, b, s * (m(a, b) + d)), (0, 0, -s)))
    for name, o, fn, inw in panes:
        cuts.append(v.prism(o, lambda a, b, fn=fn: fn(a, b, .12), lambda a, b, fn=fn: fn(a, b, -.16)))
    cuts.append(v.hull([(f, u, l) for f in (-2.6, -2.1) for u in (D + .30, D + .66) for l in (-.30, .30)]))                        # rear window
    shell = v.boolean(shell, cuts)
    v.part("cab_shell", v.slice(shell, (T,)), bevel=.004)
    for name, o, fn, inw in panes:                                                          # frames bolted on, glass set back
        flat = name.startswith("screen")
        g = grow(o, .030) if not flat else [(a + (.030 if a > 0 else -.030) * (1 if abs(a) > .3 else -1), b + (.036 if b > .5 else -.036)) for a, b in o]
        v.sheet(f"glass_{name}", o, lambda a, b, fn=fn: fn(a, b, -.012), inw, .014, colour="glass", bevel=0)
        v.sheet(f"glass_frame_{name}", g, lambda a, b, fn=fn: fn(a, b, .014), inw, .020, colour="dark", holes=(o,), bevel=.003)
    v.sheet("glass_rear", rect(-.30, D + .30, .30, D + .66), lambda a, b: (-2.215 - .117 * 0 + (b - D) * .116 - .035, b, a), (1, 0, 0), .014, colour="glass", bevel=0)
    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
        # grab rail over the roof edge, nav lamp, mirror, smoke tubes
        v.pipe(f"roof_rail_{k}", [L(-.86, R - .01, .90), L(-.86, R + .07, .88), L(-1.56, R + .07, .90), L(-1.56, R - .01, .92)], .013, colour="paint", segs=8)
        u = D + .62
        w = m(-1.95, u)
        v.box(f"nav_box_{k}", L(-1.98, u + .045, w + .02), (.13, .10, .07), colour="dark", bevel=.008)
        v.turned(f"nav_lamp_{k}", L(-1.915, u + .045, w + .025), [(.030, 0), (.028, .022), (.014, .032), (0, .034)], (1, 0, 0), colour="red" if s > 0 else "green", segs=14)
        BP.smoke_tubes(v, f"smoke_{k}", L(-1.72, R - .055, m(-1.8, R - .055) + .030), s, yaw0=14, step=14, pitch=.22)
        M = f"mirror_{k}"
        f0, u0 = -.42, D + .50
        l0 = m(f0, u0)
        v.box(f"mirror_foot_{k}", L(f0 - .012, u0, l0 - .012), (.085, .11, .040), colour="dark", bevel=.008)
        v.pipe(f"mirror_arm_{k}", [L(f0 - .01, u0, l0 - .02), L(f0 + .05, u0 + .02, l0 + .12), L(f0 + .06, u0 + .02, l0 + .26)], .010, M, "dark", 8)
        v.part(f"mirror_head_{k}", v.round_edges(v.hull([L(f0 + .06 + a, u0 - .02 + b, l0 + .27 + c) for a in (-.030, .035) for b in (-.15, .15) for c in (-.085, .085)]), .018, 2), M, "dark", 0)
        v.box(f"mirror_glass_{k}", L(f0 + .028, u0 - .02, l0 + .27), (.004, .26, .145), M, "mirror", 0)
        # wipers parked along the lower edge
        Wp = f"wiper_{k}"
        v.cyl(f"wiper_hub_{k}", scr(s * .56, .10, .0), scr(s * .56, .10, .04), .017, Wp, "dark", 12)
        v.pipe(f"wiper_arm_{k}", [scr(s * .56, .10, .034), scr(s * .34, .165, .034)], .0065, Wp, "dark", 6)
        v.pipe(f"wiper_blade_{k}", [scr(s * .52, .175, .026), scr(s * .14, .175, .026)], .007, Wp, "rubber", 6)
    v.pipe("roof_rail_front", [(-.74, R - .01, .66), (-.72, R + .05, .64), (-.72, R + .05, -.30), (-.74, R - .01, -.32)], .012, colour="paint", segs=8)
    BP.searchlight(v, "search", (.20, D + .40, -1.40), r=.090)                                    # on the side deck: out of the gun's way
    v.cyl("search_mast", (.20, D - .01, -1.40), (.20, D + .27, -1.40), .020, colour="dark", segs=12)
    v.cyl("search_mast_foot", (.20, D - .002, -1.40), (.20, D + .016, -1.40), .055, colour="steel", segs=14)
    BP.lifebuoy(v, "buoy", (-2.31, D + .335, -.70), "fwd")
    v.box("buoy_hook", (-2.27, D + .63, -.70), (.12, .05, .06), colour="steel", bevel=.004)
    roof_gun.ring(v, T, R)
    roof_gun.build(v, T, R)
    inside(v, S, spec, scr)


def inside(v, S, spec, scr):
    v.zone = "int"
    FL, D, R, T = S.FL, S.DECK, S.ROOF, S.T
    hf, hu, hl = spec["seats"]["driver"]
    F2 = hu - .33                                                                            # floor under the driver's feet
    v.part("cab_floor", v.hull([(f, u, l) for f in (-2.096, -.24) for u in (FL - .010, FL) for l in (-.896, .896)]), colour="floor", bevel=0)
    v.part("cab_sill", v.hull([(f, u, l) for f in (-.26, -.16) for u in (FL - .010, FL + .006) for l in (-.816, -.244)]), colour="steel", bevel=0)
    v.box("driver_floor", (-.92, F2 - .025, .56), (1.33, .050, .66), colour="floor", bevel=.006)
    v.box("driver_box", (-1.02, (FL + F2 - .05) / 2, .60), (1.10, F2 - .05 - FL, .56), colour="interior", bevel=.010)                                      # batteries and air bottles
    for i in range(3):
        v.box(f"driver_box_door_{i}", (-1.36 + i * .34, FL + .27, .3165), (.30, .40, .012), colour="interior", bevel=.004)
        v.box(f"driver_box_catch_{i}", (-1.36 + i * .34 + .11, FL + .27, .308), (.03, .05, .010), colour="steel", bevel=.002)
    # driver's seat on its pedestal
    v.box("seat_base_driver", (hf + .06, F2 + (hu - .15 - F2) / 2, hl), (.36, hu - .17 - F2, .34), colour="dark", bevel=.010)
    cush = v.round_edges(v.hull([(hf + .07 + a, hu - .105 + b + a * .14, hl + c) for a in (-.235, .235) for b in (-.045, .045) for c in (-.21, .21)]), .024, 3)
    v.part("seat_cushion_driver", cush, colour="fabric", bevel=0)
    back = v.round_edges(v.hull([(hf - .235 + a - b * .16, hu + .24 + b, hl + c) for b, w in ((-.30, .20), (.20, .195), (.32, .15)) for a in (-.045, .04) for c in (-w, w)]), .024, 3)
    v.part("seat_back_driver", back, colour="fabric", bevel=0)
    for q in (1, -1):
        v.pipe(f"seat_frame_driver_{q}", [(hf - .17, hu - .17, hl + q * .20), (hf - .245, hu - .04, hl + q * .215), (hf - .335, hu + .50, hl + q * .19)], .012, colour="dark", segs=7)
        v.box(f"seat_belt_driver_{q}", (hf - .212, hu + .30, hl + q * .10), (.006, .40, .045), colour="strap", bevel=0, rot=(0, -9, 0))
    # dashboard: binnacle behind the wheel, a screen for the camera at the bow, switches, jet levers
    st, col = spec["steering"]["wheel"], spec["steering"]["column"]
    dash = v.hull([(f, u, l) for l in (.245, .885) for f, u in ((-.27, 1.86), (-.27, 2.10), (-.40, 2.145), (-.60, 2.115), (-.625, 2.00), (-.50, 1.90))])
    v.part("dash", v.round_edges(dash, .016, 2), colour="interior", bevel=0)
    a = (-.6125, 2.0575)
    tilt = math.degrees(math.atan2(.025, .115))
    face = lambda l, du, d=0.0: (a[0] + du * .212 - d * .977, a[1] + du * .977 + d * .212, l)     # noqa: E731
    v.box("dash_panel", face(.565, 0, .003), (.010, .098, .56), colour="dark", bevel=.002, rot=(0, tilt, 0))
    for i, l in enumerate((.70, .60, .51)):
        r = .040 if i < 2 else .030
        v.turned(f"gauge_{i}", face(l, 0, .008), [(r - .006, .001), (r - .003, .010), (r, .010), (r + .003, 0)], (-.977, .212, 0), colour="steel", segs=20)
        v.turned(f"gauge_face_{i}", face(l, 0, .008), [(0, .002), (r - .005, .002)], (-.977, .212, 0), colour="screen", segs=20)
    v.box("camera_screen_case", (-.565, 2.205, .335), (.045, .150, .215), colour="dark", bevel=.008, rot=(0, -8, -14))
    v.box("camera_screen", (-.5885, 2.207, .3295), (.004, .120, .180), colour="screen", bevel=0, rot=(0, -8, -14))
    v.cyl("camera_screen_post", (-.55, 2.10, .335), (-.55, 2.15, .335), .014, colour="dark", segs=9)
    for i in range(6):
        v.box(f"switch_{i}", face(.42 - (i % 3) * .040, .022 - .044 * (i // 3), .013), (.016, .020, .014), colour="steel" if i % 5 else "red", bevel=.002, rot=(0, 16, 0))
    steering.wheel(v, st, col)
    c = lambda d: (st[0] - d * col[0], st[1] - d * col[1], st[2])                            # noqa: E731
    v.cyl("steering_column", c(.05), c(.34), .024, colour="dark", segs=14)
    v.pipe("steering_shaft", [c(.33), (-.42, F2 + .28, st[2]), (-.40, F2 + .01, st[2])], .016, colour="steel", segs=8)
    for i, (l, col_) in enumerate(((.262, "red"), (.305, "dark"))):                          # wheels up or down; ahead or astern
        v.box(f"lever_slot_{i}", (-.80, F2 + .40, l - .02), (.20, .012, .034), colour="dark", bevel=.003)
        v.cyl(f"lever_{i}", (-.80, F2 + .40, l - .02), (-.77 - .05 * i, F2 + .56, l - .02), .007, colour="steel", segs=8)
        v.turned(f"lever_knob_{i}", (-.768 - .05 * i, F2 + .555, l - .02), [(0, 0), (.014, .002), (.020, .016), (.016, .032), (0, .037)], (0, 1, 0), colour=col_, segs=12)
    v.box("lever_console", (-.80, F2 + .20, .263), (.26, .39, .085), colour="interior", bevel=.010)
    v.box("pedal_throttle", (-.324, 1.5465, .46), (.018, .145, .052), colour="rubber", bevel=.005, rot=(0, 58, 0))
    v.pipe("pedal_throttle_arm", [(-.315, 1.535, .46), (-.285, 1.62, .46), (-.262, 1.72, .46)], .008, colour="steel", segs=7)
    v.box("pedal_brake", (-.335, 1.59, .58), (.018, .080, .095), colour="rubber", bevel=.005, rot=(0, 50, 0))
    v.pipe("pedal_brake_arm", [(-.325, 1.585, .58), (-.285, 1.68, .575), (-.262, 1.79, .57)], .010, colour="steel", segs=7)
    # gunner's stand under the ring, with a step up from the floor on the right
    g = R - 1.28
    v.box("gunner_step", (T - .07, g - .025, 0), (.50, .050, .46), colour="dark", bevel=.006)
    for i in range(7):
        v.box(f"gunner_step_rib_{i}", (T - .07 - .21 + i * .070, g + .001, 0), (.012, .004, .42), colour="steel", bevel=0)
    for a_ in (-.27, .13):
        for q in (1, -1):
            v.pipe(f"gunner_stand_leg_{a_}{q}", [(T + a_, g - .04, q * .19), (T + a_, FL + .004, q * .19)], .020, colour="steel", segs=9)
    v.box("cab_step", (T + .05, FL + .36, -.44), (.40, .035, .34), colour="dark", bevel=.005)
    for q in (-.13, .23):
        v.box(f"cab_step_leg_{q}", (T + q, FL + .175, -.44), (.030, .34, .30), colour="dark", bevel=.004)
    v.box("gunner_strap", (T - .175, R - .46, 0), (.18, .02, .38), "turret", "fabric", bevel=.008, rot=(0, 55, 0))
    for q in (1, -1):
        v.box(f"gunner_sling_{q}", (T - .1625, R - .1475, q * .305), (.060, .5628, .006), "turret", "strap", 0, rot=(-q * 25.5, 0, 0))
    # right wall: radio, ammunition for the gun, fuse box; a handle at the way through
    v.box("radio", (-.62, 1.62, -.81), (.34, .20, .17), colour="olive", bevel=.008)
    v.box("radio_face", (-.795, 1.62, -.81), (.012, .17, .15), colour="dark", bevel=.004)
    v.box("radio_screen", (-.803, 1.655, -.79), (.004, .040, .075), colour="screen", bevel=0)
    v.box("radio_shelf", (-.62, 1.51, -.80), (.38, .016, .19), colour="steel", bevel=.003)
    for i in range(3):
        v.box(f"belt_box_{i}", (-1.92, FL + .10 + i * .205, -.72), (.30, .19, .30), colour="olive", bevel=.007)
        v.pipe(f"belt_box_grip_{i}", [(-1.765, FL + .12 + i * .205, -.78), (-1.745, FL + .13 + i * .205, -.77), (-1.745, FL + .13 + i * .205, -.67), (-1.765, FL + .12 + i * .205, -.66)], .006, colour="steel", segs=6)
    v.pipe("door_grab", [(-.262, 1.45, -.16), (-.315, 1.47, -.16), (-.315, 1.80, -.16), (-.262, 1.82, -.16)], .012, colour="steel", segs=8)
    v.box("fuse_box", (-.275, 1.62, .06), (.05, .30, .22), colour="interior", bevel=.008)
    v.zone = "ext"
