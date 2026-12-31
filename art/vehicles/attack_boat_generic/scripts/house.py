"""Wheelhouse: eight-sided, for a driver (left) and a turret gunner (right), with a machine gunner in the roof hatch, a door aft and the radar mast."""
import math

import boat_parts as BP
import roof_gun
import steering
from vehicle_lib import grow, rect, rounded

SIDES = (("l", 1), ("r", -1))
LOW, MID = 1.10, 2.05                                                                     # heights where the walls start and where they lean in
SLOPE = .533                                                                              # direction of the corner walls in plan
MAST = -3.62


class Ring:
    """The roof gun's ring turns on `mg_ring` here, since `turret` is the gun on the foredeck, as on the tank."""

    def __init__(self, v):
        self.v = v

    def __getattr__(self, n):
        f = getattr(self.v, n)
        sw = lambda x: "mg_ring" if isinstance(x, str) and x == "turret" else x             # noqa: E731
        return (lambda *a, **k: f(*map(sw, a), **{q: sw(x) for q, x in k.items()})) if callable(f) else f


def outline(R, u, d=0.0):
    """Walls at height u, d inside the outer face: fwd of the front wall, its half width, half width of the sides, fwd of the rear wall."""
    if u <= MID:
        t = (u - LOW) / (MID - LOW)
        front, a, b = .95 - .20 * t, 1.05 - .05 * t, 1.41 - .07 * t
    else:
        t = (u - MID) / (R - MID)
        front, a, b = .75 - .80 * t, 1.0 - .10 * t, 1.34 - .23 * t
    back = -3.10 + (u - LOW) * .182
    return front - d, a - d * .42, b - d, back + d


def ring(R, u, d=0.0):
    f, a, b, r = outline(R, u, d)
    c = f - (b - a) / SLOPE
    return [(f, u, a), (c, u, b), (r, u, b), (r, u, -b), (c, u, -b), (f, u, -a)]


def rig(v, S, spec):
    R, T = S.ROOF, S.T
    r = Ring(v)
    v.bone("mg_ring", (T, R, 0))
    roof_gun.rig(r, T, R)
    st = spec["steering"]["wheel"]
    v.bone("steering_wheel", st, axis=(*spec["steering"]["column"], 0))
    for k, s in SIDES:
        v.bone(f"hand_wheel_{k}", (st[0], st[1], st[2] + s * .19), "steering_wheel")
        v.bone(f"light_search_{k}", (-1.87, 2.66, s * 1.340))
        v.bone(f"light_nav_{k}", (-2.35, 2.62, s * 1.24))
        v.bone(f"hand_yoke_{k}", (spec["yoke"][0], spec["yoke"][1] + .06, spec["yoke"][2] + s * .10))
        at = (-2.93, 2.16, s * 1.42)
        v.bone(f"light_tail_{k}", (S.F0 - .07, S.deck(S.F0) - .33, s * 1.15))
    for i, l in enumerate((.0, .62, -.62)):
        v.bone(f"wiper_{i + 1}", screen(R)(l, .055, .03), axis=(.712, .702, 0))
    v.bone("door_rear", (-3.10 + (1.92 - LOW) * .182 - .055, 1.92, .400), axis=(.182, 1, 0))
    v.bone("handle_door", (-2.99, 1.86, -.27), "door_rear")
    v.bone("light_mast", (MAST, 3.52, 0))
    v.bone("radar", (MAST, 3.30, 0))
    v.bone("radar_dish", (MAST, 3.70, 0), "radar")
    v.bone("foot_throttle", (spec["seats"]["driver"][0] + .925, spec["seats"]["driver"][1] - .225, .46))
    d, g, q = (spec["seats"][n] for n in ("driver", "gunner", "machine_gunner"))
    v.bone("seat_driver", d)
    v.bone("seat_gunner", g)
    v.bone("seat_machine_gunner", q, "mg_ring")
    for n, p in (("driver", d), ("gunner", g)):
        v.bone(f"eye_{n}", (p[0] + .05, p[1] + .73, p[2]))
    whips = []
    for i, s in ((1, 1), (2, -1)):
        at = (-2.90, 2.185, s * 1.425)
        whips.append((i, at, BP.aerial_rig(v, i, at, 2.5)))
    return whips


def screen(R):
    """Point on the leaning front wall: l left, t up from the crease (0) to the roof (1), d out."""
    h, b = R - MID, .80
    n = (h / math.hypot(h, b), b / math.hypot(h, b))
    return lambda l, t, d=0.0: (.75 - b * t + n[0] * d, MID + h * t + n[1] * d, l)


def corner(R, s):
    """The same for a front corner's upper wall: x along its lower edge from the middle outwards."""
    f0, a0, b0, _ = outline(R, MID + 1e-6)
    f1, a1, _, _ = outline(R, R)
    e = (-1 / math.hypot(1, SLOPE), 0, SLOPE / math.hypot(1, SLOPE))
    w = (f1 - f0, R - MID, a1 - a0)
    n = (w[1] * e[2] - w[2] * e[1], w[2] * e[0] - w[0] * e[2], w[0] * e[1] - w[1] * e[0])
    q = math.sqrt(sum(x * x for x in n)) * (1 if n[0] > 0 else -1)
    n = tuple(x / q for x in n)
    return (lambda x, t, d=0.0: (f0 + e[0] * x + w[0] * t + n[0] * d, MID + w[1] * t + n[1] * d, s * (a0 + e[2] * x + w[2] * t + n[2] * d))), (n[0], n[1], s * n[2])


def build(v, S, spec, whips):
    R, T = S.ROOF, S.T
    scr = screen(R)
    H = R - MID
    side = lambda u: outline(R, u)[2]                                                       # noqa: E731
    sn = (0, .23 / math.hypot(H, .23), H / math.hypot(H, .23))
    # ---- windows: (name, outline, mapping, inward)
    panes = [("screen_mid", rounded(rect(-.285, .13, .285, .83), .035, 3), scr, (-1, -1, 0))]
    for k, s in SIDES:
        o = [(s * .345, .13), (s * .345, .83), (s * .845, .83), (s * .915, .13)]
        panes.append((f"screen_{k}", rounded(o, .035, 3), scr, (-1, -1, 0)))
        fn, n = corner(R, s)
        panes.append((f"corner_{k}", rounded([(.070, .13), (.070, .83), (.430, .83), (.620, .13)], .035, 3), fn, tuple(-x for x in n)))
        wall = lambda f, t, d=0.0, s=s: (f, MID + H * t + sn[1] * d, s * (1.34 - .23 * t + sn[2] * d))  # noqa: E731
        for i, o in enumerate(([(-.035, .13), (-.425, .83), (-.86, .83), (-.86, .13)], [(-.99, .13), (-.99, .83), (-1.74, .83), (-1.74, .13)])):
            panes.append((f"side_{k}{i}", rounded(o, .035, 3), wall, (0, -sn[1], -s * sn[2])))
    aft = lambda l, u, d=0.0: (-3.10 + (u - LOW) * .182 - d * .984, u + d * .179, l)          # noqa: E731
    door = rounded(rect(-.33, 1.24, .33, 2.60), .09, 4)
    # ---- shell
    shell = v.round_edges(v.loft([ring(R, 1.03), ring(R, MID), ring(R, R)]), .040, 3, where=lambda f, u, l: u > 1.2, min_deg=8)
    cuts = [v.loft([ring(R, .95, .05), ring(R, MID, .05), ring(R, R - .05, .05)]), v.drum((T, 0), .425, R - .3, R + .3, 40)]
    for _, o, fn, _ in panes:
        cuts.append(v.prism(o, lambda a, b, fn=fn: fn(a, b, .12), lambda a, b, fn=fn: fn(a, b, -.16)))
    cuts.append(v.prism(door, lambda a, b: aft(a, b, .12), lambda a, b: aft(a, b, -.16)))
    v.part("house_shell", v.slice(v.boolean(shell, cuts), (-.93, -1.86)), bevel=.004)
    v.part("house_skirt", v.boolean(v.loft([[(f + (.03 if f > 0 else -.03), u, l + (.03 if l > 0 else -.03)) for f, _, l in ring(R, LOW)] for u in (1.03, S.deck(-1) + .06)]), v.loft([ring(R, .9, .04), ring(R, 1.9, .04)])), bevel=.006)
    for name, o, fn, inw in panes:                                                          # frames bolted on, glass set back
        v.sheet(f"glass_{name}", o, lambda a, b, fn=fn: fn(a, b, -.012), inw, .014, colour="glass", bevel=0)
        k = (o[0][0] + o[len(o) // 2][0]) / 2
        g = grow([(a, b * H) for a, b in o], .028)                                           # the height runs from 0 to 1: grow in metres
        v.sheet(f"glass_frame_{name}", [(a, b / H) for a, b in g], lambda a, b, fn=fn: fn(a, b, .013), inw, .020, colour="dark", holes=(o,), bevel=.003)
    # ---- door aft, opens outwards
    E = "door_rear"
    win = rounded(rect(-.17, 2.12, .17, 2.44), .05, 3)
    v.sheet("door_panel", rounded(rect(-.365, 1.205, .365, 2.635), .11, 4), lambda a, b: aft(a, b, .036), (1, -.18, 0), .030, E, holes=(win,), bevel=.005)
    v.sheet("door_core", rounded(rect(-.315, 1.255, .315, 2.585), .08, 4), lambda a, b: aft(a, b, .010), (1, -.18, 0), .040, E, "interior", holes=(win,), bevel=.004)
    v.sheet("door_glass", grow(win, .004), lambda a, b: aft(a, b, .020), (1, -.18, 0), .014, E, "glass", bevel=0)
    v.sheet("door_glass_frame", grow(win, .030), lambda a, b: aft(a, b, .048), (1, -.18, 0), .014, E, "dark", holes=(win,), bevel=.003)
    v.sheet("door_rib", rounded(rect(-.24, 1.34, .24, 1.98), .05, 3), lambda a, b: aft(a, b, .050), (1, -.18, 0), .016, E, bevel=.006)
    for i, u in enumerate((1.42, 1.92, 2.42)):
        v.part(f"door_hinge_foot_{i}", v.hull([aft(a, u + b, d) for a in (.392, .47) for b in (-.045, .045) for d in (-.005, .038)]), colour="steel", bevel=.003)
        v.cyl(f"door_hinge_{i}", aft(.400, u - .055, .055), aft(.400, u + .055, .055), .020, colour="steel", segs=12)
        v.part(f"door_hinge_leaf_{i}", v.hull([aft(a, u + b, d) for a in (.27, .395) for b in (-.032, .032) for d in (.036, .050)]), E, "steel", .003)
    v.pipe("door_handle", [aft(-.27, 1.95, .030), aft(-.27, 1.95, .085), aft(-.27, 1.77, .085), aft(-.27, 1.77, .030)], .011, E, "steel", 8)
    v.pipe("door_handle_in", [aft(-.27, 1.95, -.028), aft(-.27, 1.95, -.075), aft(-.27, 1.77, -.075), aft(-.27, 1.77, -.028)], .010, E, "steel", 8)
    for i, u in enumerate((1.36, 2.50)):
        v.part(f"door_dog_{i}", v.hull([aft(a, u + b, d) for a in (-.345, -.24) for b in (-.020, .020) for d in (.034, .056)]), E, "steel", .004)
    v.part("door_hood", v.hull([aft(l, u, d) for l in (-.44, .44) for u, d in ((2.665, -.01), (2.70, -.01), (2.655, .085), (2.672, .085))]), bevel=.005)
    v.box("door_step", (-3.24, S.deck(-3.24) + .055, 0), (.26, .10, .62), bevel=.010)
    v.box("door_step_grip", (-3.24, S.deck(-3.24) + .107, 0), (.20, .006, .54), colour="floor", bevel=0)

    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
        w = lambda f, u, d=0.0: L(f, u, side(u) + d)                                         # noqa: E731
        # hand rails along the wall and on the roof edge
        v.pipe(f"house_rail_{k}", [w(.05, 1.93, -.01), w(.05, 1.93, .075), w(-1.35, 1.93, .075), w(-2.75, 1.93, .075), w(-2.75, 1.93, -.01)], .014, colour="steel", segs=8)
        for i, f in enumerate((-.88, -1.82)):
            v.cyl(f"house_rail_post_{k}{i}", w(f, 1.93, -.01), w(f, 1.93, .075), .011, colour="steel", segs=7)
        # search light on an arm below the roof's edge, clear of the machine gun
        BP.searchlight(v, f"search_{k}", L(-1.945, 2.66, 1.340), r=.085)
        v.part(f"search_arm_{k}", v.hull([w(-1.945 + a, 2.500 + b, d) for a in (-.045, .045) for b, d in ((-.05, -.02), (.05, -.02))] + [L(-1.945 + a, 2.517 + b, 1.365) for a in (-.03, .03) for b in (-.012, .010)]), colour="dark", bevel=.005)
        v.box(f"nav_box_{k}", w(-2.39, 2.62, .025), (.13, .10, .08), colour="dark", bevel=.008)
        v.turned(f"nav_lamp_{k}", w(-2.325, 2.62, .032), [(.030, 0), (.028, .022), (.014, .032), (0, .034)], (1, 0, 0), colour="red" if s > 0 else "green", segs=14)
        v.part(f"aerial_arm_{k}", v.hull([w(-2.90 + a, 2.12 + b, -.02) for a in (-.07, .07) for b in (-.07, .025)] + [L(-2.90 + a, 2.13 + b, 1.485) for a in (-.05, .05) for b in (-.012, .010)]), bevel=.006)
        # boxes and vents on the plain rear of the sides
        v.part(f"vent_{k}", v.hull([w(f, u, d) for f in (-2.14, -2.62) for u, d in ((2.20, -.01), (2.50, -.01), (2.22, .045), (2.46, .045))]), bevel=.008)
        for i in range(4):
            v.part(f"vent_slat_{k}{i}", v.hull([w(f, 2.255 + i * .055 + b, d) for f in (-2.18, -2.58) for b, d in ((0, .040), (.012, .040), (-.012, .060), (0, .060))]), colour="dark", bevel=0)
        v.part(f"wall_plate_{k}", v.prism(rounded(rect(-.95, 1.24, -2.70, 1.82), .05, 2), lambda f, u: w(f, u, .010), lambda f, u: w(f, u, .034)), bevel=.006)     # spall plate at the crew's legs
        v.bolts(f"wall_plate_bolts_{k}", [(w(f, u, .034), (0, .07, s)) for f in (-1.03, -1.825, -2.62) for u in (1.31, 1.75)], .013, .010, segs=6)
        v.part(f"wall_front_{k}", v.prism(rounded(rect(-.85, 1.24, .05, 1.82), .05, 2), lambda f, u: w(f, u, .010), lambda f, u: w(f, u, .034)), bevel=.006)
        v.bolts(f"wall_front_bolts_{k}", [(w(f, u, .034), (0, .07, s)) for f in (-.77, -.03) for u in (1.31, 1.75)], .013, .010, segs=6)
    low = lambda l, u, d=0.0: (.95 - .20 * (u - LOW) / (MID - LOW) + d, u + d * .2, l)         # noqa: E731
    v.part("front_plate", v.prism(rounded(rect(-.90, 1.30, .90, 1.90), .05, 2), lambda a, b: low(a, b, .010), lambda a, b: low(a, b, .034)), bevel=.006)
    v.bolts("front_plate_bolts", [(low(l, u, .034), (1, .2, 0)) for l in (-.82, -.28, .28, .82) for u in (1.37, 1.83)], .013, .010, segs=6)
    for i, l in enumerate((.0, .62, -.62)):                                                 # wipers parked along the lower edge
        W = f"wiper_{i + 1}"
        q = -1 if l > 0 else 1
        v.cyl(f"wiper_hub_{i}", scr(l, .055, 0), scr(l, .055, .045), .017, W, "dark", 12)
        v.pipe(f"wiper_arm_{i}", [scr(l, .055, .040), scr(l + q * .16, .115, .040)], .0065, W, "dark", 6)
        v.pipe(f"wiper_blade_{i}", [scr(l - q * .06, .118, .030), scr(l + q * .24, .118, .030)], .007, W, "rubber", 6)
    v.pipe("roof_rail_front", [(-.16, R - .01, .72), (-.14, R + .035, .70), (-.14, R + .035, -.70), (-.16, R - .01, -.72)], .012, colour="steel", segs=8)
    v.turned("sat_dome", (-2.52, R - .008, .62), [(0, .12), (.05, .112), (.088, .085), (.105, .045), (.105, .012), (.120, 0), (0, 0)], (0, 1, 0), colour="canister", segs=22)      # navigation antenna, below the machine gun
    v.box("roof_hatch_box", (-2.42, R + .022, -.45), (.40, .060, .46), bevel=.012)
    v.turned("fire_bottle", (-3.07, 1.30, .78), [(0, 0), (.066, 0), (.075, .02), (.075, .36), (.055, .42), (.022, .44), (.022, .49), (0, .49)], (0, 1, 0), colour="red", segs=18)
    for i, u in enumerate((1.40, 1.60)):
        v.box(f"fire_bottle_band_{i}", (-3.055, u, .78), (.165, .025, .165), colour="dark", bevel=.004)
    mast(v, S)
    r = Ring(v)
    roof_gun.ring(r, T, R)
    roof_gun.build(r, T, R)
    for w in whips:
        BP.aerial(v, *w)
    inside(v, S, spec)


def mast(v, S):
    """Frame behind the wheelhouse that carries the radar outside the machine gun's reach (1.86 m from the ring)."""
    f, u = MAST, 3.18
    for k, s in SIDES:
        foot = (-2.885, 2.16, s * 1.02)
        v.pipe(f"mast_leg_{k}", [foot, (f, u - .05, s * .52), (f, u, s * .46), (f, u, 0)], .036, colour="paint", segs=10)
        v.box(f"mast_foot_{k}", (-2.905, 2.15, s * 1.02), (.035, .16, .15), colour="steel", bevel=.005, rot=(0, -10, 0))
        v.pipe(f"mast_stay_{k}", [(-3.03, 1.40, s * 1.12), (-3.408, 2.85, s * .664)], .022, colour="paint", segs=8)
        d = tuple(y - x for x, y in zip(foot, (f, u - .05, s * .52)))
        v.cyl(f"mast_clamp_{k}", tuple(x + y * .665 for x, y in zip(foot, d)), tuple(x + y * .757 for x, y in zip(foot, d)), .044, colour="steel", segs=12, bevel=.004)
        v.box(f"mast_stay_foot_{k}", (-3.055, 1.40, s * 1.12), (.03, .11, .10), colour="steel", bevel=.004)
        v.cyl(f"mast_lamp_post_{k}", (f, u + .02, s * .36), (f, u + .13, s * .36), .017, colour="dark", segs=10)
        v.turned(f"mast_lamp_{k}", (f, u + .12, s * .36), [(0, 0), (.038, 0), (.038, .02), (.032, .024), (.032, .085), (.036, .09), (.024, .105), (0, .105)], (0, 1, 0), colour="lamp" if s > 0 else "amber", segs=14)
    v.turned("radar_foot", (f, u + .025, 0), [(0, 0), (.085, 0), (.085, .045), (.070, .055), (0, .055)], (0, 1, 0), colour="paint", segs=20)
    v.bolts("radar_foot_bolts", [((f + .068 * math.cos(a), u + .078, .068 * math.sin(a)), (0, 1, 0)) for a in (math.tau * i / 6 for i in range(6))], .009, .008)
    M, D = "radar", "radar_dish"
    v.turned("radar_collar", (f, u + .082, 0), [(0, 0), (.052, 0), (.052, .035), (.036, .05), (0, .05)], (0, 1, 0), M, "steel", 18)
    v.cyl("radar_post", (f, u + .12, 0), (f, u + .42, 0), .034, M, "paint", 16)
    v.pipe("radar_cable", [(f - .045, u + .09, 0), (f - .046, u + .18, 0), (f - .044, u + .36, 0), (f - .06, u + .44, 0)], .009, M, "rubber", 6)
    v.part("radar_drive", v.round_edges(v.hull([(f + a, u + b, c) for a in (-.14, .13) for b, w in ((.41, .10), (.525, .085)) for c in (-w, w)]), .016, 2), M, bevel=0)
    v.turned("radar_neck", (f, u + .522, 0), [(0, 0), (.055, 0), (.050, .05), (0, .05)], (0, 1, 0), D, "dark", 18)
    c = u + .665
    v.part("radar_bar", v.round_edges(v.hull([(f + a, c + b, q * l) for q in (1, -1) for a, b, l in ((-.075, -.10, .54), (.045, -.10, .56), (.060, .09, .56), (-.050, .10, .54), (-.085, .0, .52))]), .018, 2), D, bevel=0)
    v.part("radar_face", v.hull([(f + a, c + b, q * .525) for q in (1, -1) for a, b in ((.044, -.078), (.058, -.078), (.055, .070), (.070, .070))]), D, "dark", .004)
    for i, l in enumerate((-.30, .30)):
        v.box(f"radar_rib_{i}", (f - .078, c, l), (.030, .15, .03), D, "dark", .004)


def inside(v, S, spec):
    v.zone = "int"
    FL, R, T = S.FL, S.ROOF, S.T
    hf, hu, hl = spec["seats"]["driver"]
    F2 = hu - .33                                                                            # raised floor under the chairs
    v.part("cab_floor", v.hull([(f, u, l) for f in (-2.97, .39) for u in (FL - .010, FL) for l in (-1.14, 1.14)]), colour="floor", bevel=0)
    v.box("crew_floor", (hf + .33, F2 - .025, 0), (1.33, .050, 2.10), colour="floor", bevel=.006)
    v.part("crew_box", v.hull([(f, u, l) for f in (hf - .32, .36) for u in (FL, F2 - .05) for l in (-1.03, 1.03)]), colour="interior", bevel=.010)
    for i, l in enumerate((-.76, -.25, .25, .76)):                                           # lockers under the raised floor
        v.box(f"locker_{i}", (hf - .328, FL + .20, l), (.014, .32, .44), colour="interior", bevel=.004)
        v.box(f"locker_catch_{i}", (hf - .338, FL + .30, l), (.012, .03, .06), colour="steel", bevel=.002)
    for n in ("driver", "gunner"):
        f, u, l = spec["seats"][n]
        v.box(f"seat_base_{n}", (f + .06, (F2 + u - .17) / 2, l), (.30, u - .17 - F2, .30), colour="dark", bevel=.010)
        cush = v.round_edges(v.hull([(f + .07 + a, u - .105 + b + a * .14, l + c) for a in (-.235, .235) for b in (-.045, .045) for c in (-.21, .21)]), .024, 3)
        v.part(f"seat_cushion_{n}", cush, colour="fabric", bevel=0)
        back = v.round_edges(v.hull([(f - .235 + a - b * .16, u + .24 + b, l + c) for b, w in ((-.30, .20), (.20, .195), (.32, .15)) for a in (-.045, .04) for c in (-w, w)]), .024, 3)
        v.part(f"seat_back_{n}", back, colour="fabric", bevel=0)
        for q in (1, -1):
            v.pipe(f"seat_frame_{n}_{q}", [(f - .17, u - .17, l + q * .20), (f - .245, u - .04, l + q * .215), (f - .335, u + .50, l + q * .19)], .012, colour="dark", segs=7)
            v.box(f"seat_belt_{n}_{q}", (f - .212, u + .30, l + q * .10), (.006, .40, .045), colour="strap", bevel=0, rot=(0, -9, 0))
    # ---- console across the front: driver's instruments left, the turret's screens right
    st, col = spec["steering"]["wheel"], spec["steering"]["column"]
    X, U = hf + 1.25, hu - 1.77                                                              # the transport's proven distances, moved here
    dash = v.hull([(X + f, U + u, l) for l in (-.93, .93) for f, u in ((-.10, 1.86), (-.10, 2.10), (-.40, 2.145), (-.60, 2.115), (-.625, 2.00), (-.50, 1.90))])
    v.part("dash", v.round_edges(dash, .016, 2), colour="interior", bevel=0)
    a = (X - .6125, U + 2.0575)
    face = lambda l, du, d=0.0: (a[0] + du * .212 - d * .977, a[1] + du * .977 + d * .212, l)     # noqa: E731
    tilt = math.degrees(math.atan2(.025, .115))
    v.box("dash_panel", face(.545, 0, .003), (.010, .098, .62), colour="dark", bevel=.002, rot=(0, tilt, 0))
    for i, l in enumerate((.76, .66, .57, .49)):
        r = .040 if i < 2 else .030
        v.turned(f"gauge_{i}", face(l, 0, .008), [(r - .006, .001), (r - .003, .010), (r, .010), (r + .003, 0)], (-.977, .212, 0), colour="steel", segs=18)
        v.turned(f"gauge_face_{i}", face(l, 0, .008), [(0, .002), (r - .005, .002)], (-.977, .212, 0), colour="screen", segs=18)
    for i in range(8):
        v.box(f"switch_{i}", face(.41 - (i % 4) * .036, .022 - .044 * (i // 4), .013), (.016, .020, .014), colour="steel" if i % 5 else "red", bevel=.002, rot=(0, 16, 0))
    # chart screen between them, two screens for the turret's sight in front of the gunner
    for i, (f, u, l, h, w, yaw) in enumerate(((-.500, 2.215, .10, .19, .27, -14), (-.545, 2.205, -.56, .21, .34, 0))):
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        v.box(f"screen_case_{i}", (X + f, U + u, l), (.045, h, w), colour="dark", bevel=.008, rot=(0, -8, yaw))
        v.box(f"screen_face_{i}", (X + f - .0235 * c, U + u + .002, l - .0235 * s_), (.004, h - .035, w - .035), colour="screen", bevel=0, rot=(0, -8, yaw))
        v.cyl(f"screen_post_{i}", (X + f + .02, U + 2.08, l), (X + f + .02, U + 2.17, l), .016, colour="dark", segs=9)
    steering.wheel(v, st, col)
    c = lambda d: (st[0] - d * col[0], st[1] - d * col[1], st[2])                            # noqa: E731
    v.cyl("steering_column", c(.05), c(.34), .024, colour="dark", segs=14)
    v.box("throttle_base", (st[0] + .02, U + 1.90, .245), (.17, .06, .11), colour="dark", bevel=.008)                                                       # one lever for each jet
    v.box("throttle_stand", (st[0] + .10, U + 1.72, .245), (.10, .32, .09), colour="interior", bevel=.008)
    for i, l in enumerate((.225, .265)):
        v.cyl(f"throttle_{i}", (st[0] + .02, U + 1.92, l), (st[0] + .05, U + 2.05, l), .007, colour="steel", segs=8)
        v.turned(f"throttle_knob_{i}", (st[0] + .05, U + 2.045, l), [(0, 0), (.014, .002), (.018, .016), (.014, .032), (0, .037)], (0, 1, 0), colour="red" if i else "dark", segs=12)
    v.box("pedal_throttle", (X - .324, U + 1.5465, .46), (.018, .145, .052), colour="rubber", bevel=.005, rot=(0, 58, 0))
    v.pipe("pedal_throttle_arm", [(X - .315, U + 1.535, .46), (X - .285, U + 1.62, .46), (X - .15, U + 1.90, .46)], .008, colour="steel", segs=7)
    # the gunner's yoke: two upright grips on a post
    f, u, l = spec["yoke"]
    v.box("yoke_stand", (f + .16, (F2 + u) / 2 - .02, l), (.12, u - F2 - .02, .16), colour="interior", bevel=.010)
    v.box("yoke_head", (f + .10, u + .005, l), (.20, .055, .13), colour="dark", bevel=.010)
    v.box("yoke_bar", (f, u, l), (.036, .028, .235), colour="dark", bevel=.006)
    for q in (1, -1):
        v.cyl(f"yoke_grip_{q}", (f, u - .010, l + q * .10), (f + .018, u + .125, l + q * .10), .0165, colour="rubber", segs=12, bevel=.005)
        v.box(f"yoke_trigger_{q}", (f + .030, u + .095, l + q * .10), (.012, .028, .012), colour="red", bevel=.003)
    # ---- the machine gunner's stand under the ring, with a step on the right
    g = R - 1.28
    v.box("gunner_step", (T - .07, g - .025, 0), (.50, .050, .46), colour="dark", bevel=.006)
    for i in range(7):
        v.box(f"gunner_step_rib_{i}", (T - .07 - .21 + i * .070, g + .001, 0), (.012, .004, .42), colour="steel", bevel=0)
    for a_ in (-.27, .13):
        for q in (1, -1):
            v.pipe(f"gunner_stand_leg_{a_}{q}", [(T + a_, g - .04, q * .19), (T + a_, FL + .004, q * .19)], .020, colour="steel", segs=9)
    v.box("cab_step", (T - .02, FL + .36, -.44), (.40, .035, .34), colour="dark", bevel=.005)
    for q in (-.20, .16):
        v.box(f"cab_step_leg_{q}", (T + q, FL + .175, -.44), (.030, .34, .30), colour="dark", bevel=.004)
    v.box("gunner_strap", (T - .175, R - .46, 0), (.18, .02, .38), "mg_ring", "fabric", bevel=.008, rot=(0, 55, 0))
    for q in (1, -1):
        v.box(f"gunner_sling_{q}", (T - .1625, R - .1475, q * .305), (.060, .5628, .006), "mg_ring", "strap", 0, rot=(-q * 25.5, 0, 0))
    # ---- along the walls: ammunition for the roof gun, radios, a locker
    for i in range(4):
        v.box(f"belt_box_{i}", (-2.10 - .36 * (i % 2), FL + .10 + (i // 2) * .205, -.97), (.32, .19, .24), colour="olive", bevel=.007)
    v.box("radio_locker", (-2.40, FL + .33, .95), (.72, .66, .30), colour="interior", bevel=.010)
    for i in range(2):
        v.box(f"radio_{i}", (-2.23 - i * .37, FL + .78, .94), (.33, .19, .26), colour="olive", bevel=.008)
        v.box(f"radio_face_{i}", (-2.23 - i * .37, FL + .78, .806), (.29, .16, .012), colour="dark", bevel=.003)
        v.box(f"radio_screen_{i}", (-2.20 - i * .37, FL + .81, .798), (.09, .045, .004), colour="screen", bevel=0)
    v.box("inner_step", (-2.80, FL + .10, 0), (.26, .20, .60), colour="dark", bevel=.008)
    v.zone = "ext"
