"""Tank turret: wedge armour, gun, commander's cupola with machine gun, sights, smoke tubes and rear basket."""
import math

from vehicle_lib import between, rounded

SIDES = (("l", 1), ("r", -1))
BASE, ROOF = 1.625, 2.42
CUP = (-.32, -.50)                                                                        # commander's cupola (fwd, left)
LOAD = (-.42, .52)                                                                        # second roof hatch
WHIP = [2.40, 2.74, 3.10, 3.46, 3.82, 4.18]                                              # joints of a whip aerial, going up
RADAR = (-2.08, .46)                                                                      # the turning dish stays outside the machine gun's reach (1.75 m)
SIGHT = (.42, .17)                                                                        # commander's own turning sight


def rig(v, T):
    f, u = T["ring"]
    v.bone("turret", (f, u, 0))
    gf, gu = T["gunPivot"]
    v.bone("gun", (gf, gu, 0), "turret")
    v.bone("gun_barrel", (gf + .9, gu, 0), "gun")                                              # slides back when firing
    v.bone("socket_muzzle", (T["muzzle"] + .02, gu, 0), "gun_barrel")
    v.bone("socket_coax", (gf + .90, gu + .03, -.205), "gun")
    v.bone("hatch_commander", (CUP[0] - .375, ROOF + .11, CUP[1]), "turret")
    v.bone("handle_commander", (CUP[0] + .10, ROOF + .18, CUP[1]), "hatch_commander")
    v.bone("hatch_loader", (LOAD[0] - .345, ROOF + .02, LOAD[1]), "turret")
    v.bone("sight_commander", (*SIGHT[:1], ROOF + .10, SIGHT[1]), "turret")
    v.bone("socket_sight", (SIGHT[0] + .20, ROOF + .268, SIGHT[1]), "sight_commander")
    v.bone("mg_yaw", (CUP[0], ROOF + .10, CUP[1]), "turret")                                     # runs round the cupola
    v.bone("mg_pitch", (CUP[0] + .62, ROOF + .43, CUP[1]), "mg_yaw")
    v.bone("socket_mg_muzzle", (CUP[0] + 1.75, ROOF + .47, CUP[1]), "mg_pitch")
    for i, l in enumerate((.92, -.92), 1):                                                   # whip aerials: a chain of bones that bends
        for q, u in enumerate(WHIP[:-1]):
            v.bone(f"antenna_{i}" + (f"_{q + 1}" if q else ""), (-2.02, u, l), "turret" if q == 0 else f"antenna_{i}" + (f"_{q}" if q > 1 else ""))
    for n, l in (("roll", -.42), ("box", .42), ("bag", .85)):                                 # stowage in the basket shifts on its floor
        v.bone(f"gear_{n}", (-2.41, 1.845, l), "turret")
    v.bone("radar", (RADAR[0], ROOF + .10, RADAR[1]), "turret")                                # breaks off here
    v.bone("radar_dish", (RADAR[0], ROOF + .60, RADAR[1]), "radar")                            # keeps turning
    for k, s in SIDES:
        v.bone(f"socket_smoke_{k}", (.42, 2.18, s * 1.62), "turret")


def build(v, T):
    B = "turret"
    gf, gu = T["gunPivot"]
    m = lambda pts: v.hull(pts, True)                                                      # noqa: E731
    body = m([(1.05, BASE, .40), (.70, BASE, 1.08), (-1.05, BASE, 1.12),
              (1.76, 1.86, .36), (1.68, 1.86, .52), (.98, 1.86, 1.45), (-1.20, 1.86, 1.45),
              (.66, ROOF, .36), (.42, ROOF, .98), (-1.30, ROOF - .01, 1.04)])
    v.round_edges(body, .016, 2, min_deg=16)
    slot = v.hull([(f, u, l) for f in (.69, 2.2) for u in (1.715, 2.6) for l in (.315, -.315)])
    wells = [v.drum(CUP, .285, 1.72, 2.6, 40), v.drum(LOAD, .265, 1.78, 2.6, 36)]
    v.part("turret_body", v.halve(v.boolean(body, [slot, *wells])), B, "paint", .004)
    bustle = m([(-1.0, 1.75, .98), (-2.12, 1.80, .98), (-1.0, 1.92, 1.24), (-2.20, 1.94, 1.20), (-1.0, ROOF - .012, 1.02), (-2.18, ROOF - .03, 1.00)])
    v.part("turret_bustle", v.halve(v.round_edges(bustle, .016, 2, min_deg=16)), B)
    v.turned("turret_ring", (0, 1.545, 0), [(0, 0), (1.06, 0), (1.06, .09), (0, .09)], (0, 1, 0), B, "dark", 48)
    # slot lining so that nothing shows through beside the gun
    v.box("slot_back", (.692, 2.0, 0), (.012, .74, .64), B, "dark", 0)
    v.part("slot_visor", v.hull([(f, u, q * l) for q in (1, -1) for f, u, l in ((.62, ROOF - .03, .385), (.62, ROOF + .006, .385), (1.03, ROOF - .032, .385), (1.03, ROOF - .050, .385))]), B, "paint", .006)      # plate over the gap behind the mantlet
    v.bolts("slot_visor_bolts", [((f, ROOF + .006 - (f - .62) * .093, q * .315), (.09, 1, 0)) for f in (.68, .82, .96) for q in (1, -1)], .0102, .009, B, "paint")
    # cheek armour modules: a second skin with a visible gap
    for k, s in SIDES:
        L = lambda f, u, l: (f, u, s * l)                                                   # noqa: E731
        low = [L(1.735, 1.885, .56), L(1.02, 1.885, 1.44), L(.72, ROOF - .045, .60), L(.50, ROOF - .045, .96)]
        import mathutils
        a, b, c = (mathutils.Vector(p) for p in low[:3])
        n = (b - a).cross(c - a).normalized()
        n = n if n.y > 0 else -n
        cen = sum((mathutils.Vector(p) for p in low), mathutils.Vector()) / 4
        shr = [cen + (mathutils.Vector(p) - cen) * .97 for p in low]
        mid0, mid1 = shr[0].lerp(shr[1], .5), shr[2].lerp(shr[3], .5)
        for q, quad in enumerate(((shr[0], shr[0].lerp(shr[1], .492), shr[2].lerp(shr[3], .48), shr[2]), (shr[0].lerp(shr[1], .508), shr[1], shr[3], shr[2].lerp(shr[3], .52)))):
            v.part(f"cheek_{k}{q}", v.hull([tuple(p + n * d) for p in quad for d in (-.02, .038)]), B, "paint", .010)
            cc = sum(quad, mathutils.Vector()) / 4
            v.bolts(f"cheek_bolts_{k}{q}", [(tuple(cc + (p - cc) * .82 + n * .038), tuple(n)) for p in quad], .016, .013, B, "paint", 6)
        # smoke tubes in two rows on the side
        v.part(f"smoke_base_{k}", v.hull([L(f, u, l) for f, u, l in ((.62, 1.98, 1.28), (.10, 1.98, 1.36), (.62, 2.14, 1.10), (.10, 2.14, 1.16), (.60, 2.00, 1.40), (.12, 2.00, 1.46), (.60, 2.10, 1.32), (.12, 2.10, 1.38))]), B, "paint", .008)
        for i in range(4):
            yaw, f = math.radians(24 + 16 * i), .56 - .135 * i
            d = (math.cos(yaw) * .94, .30, s * math.sin(yaw) * .94)
            v.turned(f"smoke_socket_{k}{i}", L(f - .02 - d[0] * .10, 2.05, 1.33 + .02 * i - abs(d[2]) * .10), [(0, 0), (.056, 0), (.060, .135), (.044, .150), (0, .150)], d, B, "paint", 16)
            v.turned(f"smoke_tube_{k}{i}", L(f - .02, 2.08, 1.33 + .02 * i), [(0, 0), (.044, 0), (.044, .19), (.050, .19), (.050, .225), (.036, .225), (.036, .10), (0, .10)], d, B, "dark", 18)
        # stowage bins along the side, held by straps
        v.part(f"side_bin_{k}", v.round_edges(v.hull([L(f, u, l) for f, u, l in ((-.42, 1.93, 1.30), (-1.72, 1.95, 1.20), (-.42, 1.93, 1.50), (-1.72, 1.95, 1.50), (-.42, 2.25, 1.08), (-1.72, 2.25, 1.05), (-.42, 2.27, 1.43), (-1.72, 2.27, 1.43))]), .018, 2), B)
        v.part(f"side_bin_lid_{k}", v.hull([L(f, u, l) for f in (-.41, -1.73) for u, l in ((2.265, 1.03), (2.265, 1.445), (2.282, 1.03), (2.282, 1.445))]), B, "paint", .005)
        for q in (-.70, -1.07, -1.44):
            v.box(f"side_bin_latch_{k}{q}", L(q, 2.21, 1.452), (.045, .10, .018), B, "steel", .004)
        for q, f in enumerate((.18, -1.05)):
            v.pipe(f"turret_eye_{k}{q}", [L(f - .06, ROOF - .02, .96), L(f - .05, ROOF + .055, .95), L(f + .05, ROOF + .055, .95), L(f + .06, ROOF - .02, .96)], .014, B, "paint", 8)
        # aerials on sprung bases
        l = s * .92
        i = 1 if s > 0 else 2
        v.turned(f"aerial_base_{k}", (-2.02, ROOF - .045, l), [(0, .07), (.030, .07), (.046, .045), (.060, .02), (.060, 0), (0, 0)], (0, 1, 0), B, "dark", 18)
        for q in range(5):
            v.cyl(f"aerial_{k}{q}", (-2.02, WHIP[q] if q else ROOF + .02, l), (-2.02, WHIP[q + 1], l), .0115 - .0016 * q, f"antenna_{i}" + (f"_{q + 1}" if q else ""), "dark", 7, r2=.0099 - .0016 * q)
        v.cyl(f"aerial_tip_{k}", (-2.02, WHIP[-1] - .012, l), (-2.02, WHIP[-1] + .012, l), .009, f"antenna_{i}_5", "dark", 8)
        v.cyl(f"aerial_spring_{k}", (-2.02, ROOF + .02, l), (-2.02, ROOF + .15, l), .022, f"antenna_{i}", "dark", 12)
    basket(v, B)
    gun(v, T, gf, gu)
    cupola(v, B)
    loader(v, B)
    sights(v, B)
    radar(v, B)


def basket(v, B):
    f0, f1, u0, u1, w = -2.17, -2.66, 1.83, 2.20, 1.10
    for i, u in enumerate((u0, (u0 + u1) / 2, u1)):
        v.pipe(f"basket_rail_{i}", [(f0 + .02, u, w), (f1 + .06, u, w), (f1, u, w - .06), (f1, u, -w + .06), (f1 + .06, u, -w), (f0 + .02, u, -w)], .013, B, "paint", 8)
    for i, l in enumerate(between((-w + .06,), (w - .06,), 8)):
        v.pipe(f"basket_post_{i}", [(f1, u0, l[0]), (f1, u1, l[0])], .009, B, "paint", 6)
        v.pipe(f"basket_floor_{i}", [(f0 + .02, u0, l[0]), (f1, u0, l[0])], .009, B, "paint", 6)
    for s in (1, -1):
        v.pipe(f"basket_side_{s}", [(-2.42, u0, s * w), (-2.42, u1, s * w)], .009, B, "paint", 6)
    ring = lambda l, r, sq: [(-2.42 + r * math.cos(a) * 1.02, u0 + .015 + r * sq + r * sq * math.sin(a), l) for a in [2 * math.pi * i / 16 for i in range(16)]]      # noqa: E731
    v.part("basket_roll", v.loft([ring(-.98, .10, .85), ring(-.95, .135, .92), ring(-.55, .15, .92), ring(-.12, .145, .92), ring(.10, .135, .90), ring(.13, .10, .85)]), "gear_roll", "fabric", 0, 60)     # rolled tarpaulin
    for i, l in enumerate((-.80, -.42, -.02)):
        v.ring(f"basket_roll_strap_{i}", (-2.42, u0 + .015 + .138, l), .150, .008, "left", "gear_roll", "strap", 18, 6)
    for i in range(9):
        v.box(f"basket_slat_{i}", (f0 - .05 - i * .050, u0 - .004, 0), (.024, .006, 2 * w - .10), B, "paint", 0)
    v.box("basket_box_a", (-2.41, u0 + .165, .42), (.34, .30, .42), "gear_box", "paint", .014)
    v.box("basket_box_lid", (-2.41, u0 + .322, .42), (.352, .016, .432), "gear_box", "paint", .004)
    v.box("basket_bag", (-2.41, u0 + .136, .85), (.32, .24, .36), "gear_bag", "fabric", .06)


def radar(v, B):
    """Small search radar at the rear of the roof. Its mast breaks above the foot; foot and torn cable stay on the tank."""
    f, l = RADAR
    M, D = "radar", "radar_dish"
    v.turned("radar_foot", (f, ROOF - .05, l), [(0, .075), (.075, .075), (.085, .065), (.085, 0), (0, 0)], (0, 1, 0), B, "paint", 24)
    v.bolts("radar_foot_bolts", [((f + .064 * math.cos(a), ROOF + .025, l + .064 * math.sin(a)), (0, 1, 0)) for a in [2 * math.pi * i / 6 for i in range(6)]], .009, .008, B, "paint")
    v.cyl("radar_stub", (f, ROOF + .02, l), (f, ROOF + .098, l), .030, B, "dark", 16)
    v.pipe("radar_cable_low", [(f - .10, ROOF - .02, l), (f - .10, ROOF + .02, l), (f - .070, ROOF + .055, l), (f - .040, ROOF + .092, l)], .008, B, "rubber", 6)
    v.turned("radar_collar", (f, ROOF + .102, l), [(0, 0), (.043, 0), (.043, .030), (.028, .042), (0, .042)], (0, 1, 0), M, "steel", 18)
    v.cyl("radar_mast", (f, ROOF + .135, l), (f, ROOF + .50, l), .026, M, "paint", 16)
    v.pipe("radar_cable", [(f - .040, ROOF + .104, l), (f - .036, ROOF + .16, l), (f - .034, ROOF + .42, l), (f - .045, ROOF + .50, l)], .008, M, "rubber", 6)
    for i, u in enumerate((.22, .38)):
        v.turned(f"radar_clip_{i}", (f, ROOF + u, l), [(.025, 0), (.031, 0), (.031, .018), (.025, .018)], (0, 1, 0), M, "dark", 16, closed=True)
    v.box("radar_drive", (f - .01, ROOF + .535, l), (.13, .09, .12), M, "paint", .012)
    v.turned("radar_drive_ring", (f, ROOF + .578, l), [(0, 0), (.050, 0), (.050, .018), (0, .018)], (0, 1, 0), M, "steel", 20)
    c = ROOF + .840
    v.turned("radar_neck", (f, ROOF + .600, l), [(0, 0), (.040, 0), (.034, .05), (0, .05)], (0, 1, 0), D, "dark", 18)
    v.box("radar_electronics", (f - .085, c - .02, l), (.12, .15, .15), D, "paint", .014)
    v.part("radar_arm", v.hull([(f + a, ROOF + u, l + q * .030) for q in (1, -1) for a, u in ((-.035, .63), (.035, .63), (-.10, .78), (-.022, .83))]), D, "paint", .006)
    t = math.radians(8)                                                                       # looks a little upwards
    d = (math.cos(t), math.sin(t), 0)
    p = lambda a, b=0.0, s=0.0: (f + a * d[0] - b * d[1], c + a * d[1] + b * d[0], l + s)       # noqa: E731
    v.turned("radar_bowl", p(-.005), [(0, -.016), (.080, -.008), (.155, .018), (.215, .056), (.224, .064), (.217, .068), (.152, .030), (.078, .006), (0, 0)], d, D, "paint", 30)
    v.turned("radar_horn", p(.150), [(0, 0), (.020, .004), (.026, .030), (.016, .050), (0, .050)], d, D, "dark", 14)
    for i in range(3):
        a = 2 * math.pi * i / 3 + math.pi / 2
        v.pipe(f"radar_strut_{i}", [p(.030, .175 * math.sin(a), .175 * math.cos(a)), p(.175, .014 * math.sin(a), .014 * math.cos(a))], .0055, D, "dark", 6)


def gun(v, T, f, u):
    G, R = "gun", "gun_barrel"
    v.part("mantlet", v.round_edges(v.hull([(f + a, u + b, q * l) for q in (1, -1) for a, b, l in ((-.115, .330, .302), (-.10, -.215, .302), (.10, .345, .302), (.40, .225, .302), (.42, -.215, .302), (.78, .125, .215), (.80, -.135, .215), (.86, 0, .20))]), .020, 2, min_deg=12), G)
    v.turned("mantlet_collar", (f + .80, u, 0), [(0, 0), (.165, 0), (.165, .06), (.145, .10), (.108, .115), (0, .115)], (1, 0, 0), G, "paint", 32)
    v.bolts("mantlet_bolts", [((f + .865, u + .142 * math.sin(a), .142 * math.cos(a)), (1, 0, 0)) for a in [2 * math.pi * i / 10 for i in range(10)]], .0102, .010, G, "paint", 6)
    v.cyl("coax_hole", (f + .70, u + .03, -.205), (f + .855, u + .03, -.205), .030, G, "dark", 16)
    v.cyl("coax_barrel", (f + .72, u + .03, -.205), (f + .895, u + .03, -.205), .014, G, "steel", 12)
    x = f + .88
    m = T["muzzle"]
    e = x + (m - x) * .46                                                                    # fume extractor
    prof = [(.070, 0), (.104, 0), (.104, e - .32 - x), (.120, e - .29 - x), (.143, e - .20 - x), (.143, e + .22 - x), (.118, e + .33 - x), (.092, e + .36 - x), (.084, m - .16 - x), (.098, m - .15 - x), (.098, m - .01 - x), (.092, m - x), (.063, m - x), (.060, m - x - .30), (.0, m - x - .30)]
    v.turned("barrel", (x, u, 0), prof, (1, 0, 0), R, "paint", 32)
    v.cyl("barrel_bore", (m - .31, u, 0), (m - .295, u, 0), .062, R, "rubber", 24)
    for i, q in enumerate((x + .30, x + .86, x + 1.42, e + .62, e + 1.15, e + 1.68)):             # bands around the heat sleeve
        r = .104 if q < e else .092 - .008 * (q - e - .36) / (m - e - .5)
        v.turned(f"barrel_band_{i}", (q, u, 0), [(r - .004, 0), (r + .007, .003), (r + .007, .035), (r - .004, .038)], (1, 0, 0), R, "dark", 28, closed=True)
    v.box("muzzle_mirror", (m - .085, u + .115, 0), (.09, .045, .055), R, "dark", .006)


def cupola(v, B):
    f, l = CUP
    v.turned("cupola_ring", (f, ROOF - .02, l), [(.284, 0), (.415, 0), (.415, .045), (.355, .115), (.284, .115)], (0, 1, 0), B, "paint", 44, closed=True)
    v.turned("cupola_well", (f, 1.73, l), [(.286, .60), (.286, 0), (0, 0)], (0, 1, 0), B, "interior", 36).data.flip_normals()
    for i in range(8):                                                                        # vision blocks all round
        a = 2 * math.pi * (i + .5) / 8
        if abs(math.cos(a) + 1) < .1:
            continue
        d = (math.cos(a), math.sin(a))
        yaw = math.degrees(a)
        v.box(f"cupola_block_{i}", (f + d[0] * .368, ROOF + .065, l + d[1] * .368), (.085, .10, .165), B, "paint", .010, (0, 0, yaw), (.8, .95))
        v.box(f"cupola_glass_{i}", (f + d[0] * .4085, ROOF + .068, l + d[1] * .4085), (.008, .045, .125), B, "lens", 0, (0, 0, yaw))
    H = "hatch_commander"
    v.turned("commander_hatch", (f, ROOF + .097, l), [(0, .050), (.200, .046), (.285, .022), (.300, .010), (.300, 0), (0, 0)], (0, 1, 0), H, "paint", 40)
    v.turned("commander_hatch_pad", (f, ROOF + .098, l), [(0, 0), (.21, 0), (.20, -.030), (0, -.034)], (0, 1, 0), H, "fabric", 28)
    v.box("commander_latch", (f + .06, ROOF + .058, l), (.24, .016, .035), H, "steel", .004)
    v.pipe("commander_latch_grip", [(f + .02, ROOF + .058, l - .055), (f + .02, ROOF + .018, l - .055), (f + .02, ROOF + .018, l + .055), (f + .02, ROOF + .058, l + .055)], .011, H, "dark", 8)
    v.box("commander_hatch_arm", (f - .32, ROOF + .115, l), (.17, .032, .16), H, "paint", .008)
    v.cyl("commander_hatch_pin", (f - .375, ROOF + .11, l - .13), (f - .375, ROOF + .11, l + .13), .026, B, "steel", 14)
    for q in (-.105, .105):
        v.box(f"commander_hinge_{q}", (f - .372, ROOF + .058, l + q), (.066, .12, .035), B, "paint", .006)
    v.pipe("commander_hatch_grip", [(f + .02, ROOF + .130, l - .13), (f + .02, ROOF + .190, l - .13), (f + .18, ROOF + .190, l - .13), (f + .18, ROOF + .115, l - .13)], .013, H, "dark", 8)
    # machine gun on an arm that runs round the cupola
    Y, P = "mg_yaw", "mg_pitch"
    v.turned("mg_race", (f, ROOF + .015, l), [(.418, 0),(.446, 0), (.446, .030), (.418, .030)], (0, 1, 0), Y, "dark", 44, closed=True)
    for i in range(8):                                                                        # brackets that carry the ring
        a = 2 * math.pi * i / 8
        v.box(f"mg_race_foot_{i}", (f + .405 * math.cos(a), ROOF + .004, l + .405 * math.sin(a)), (.050, .040, .050), B, "paint", .004, (0, 0, math.degrees(a)))
    pf, pu = f + .62, ROOF + .43
    v.box("mg_carriage", (f + .502, ROOF + .060, l), (.130, .085, .235), Y, "dark", .012)
    for q in (1, -1):
        v.cyl(f"mg_roller_{q}", (f + .49, ROOF + .103, l + q * .085), (f + .49, ROOF + .116, l + q * .085), .024, Y, "steel", 14)
    v.box("mg_cradle", (pf + .06, pu - .032, l), (.42, .016, .094), P, "dark", .004)
    v.box("mg_tray", (pf - .01, pu - .092, l + .156), (.29, .014, .132), P, "dark", .004)
    v.box("mg_tray_arm", (pf + .11, pu - .062, l + .070), (.045, .060, .11), P, "dark", .004)
    v.box("mg_tray_lip", (pf - .01, pu - .070, l + .217), (.29, .045, .010), P, "dark", .002)
    v.part("mg_post", v.hull([(pf + a, u, l + q * w) for q in (1, -1) for a, u, w in ((-.175, ROOF + .095, .080), (-.055, ROOF + .060, .080), (-.060, ROOF + .30, .072), (.055, ROOF + .30, .072), (-.02, ROOF + .20, .075), (.02, ROOF + .20, .075))]), Y, "dark", .008)
    for q in (1, -1):
        v.part(f"mg_fork_{q}", v.hull([(pf + a, u, l + q * w) for a, u in ((-.055, ROOF + .29), (.055, ROOF + .29), (-.030, pu + .035), (.030, pu + .035)) for w in (.052, .070)]), Y, "dark", .005)
    v.cyl("mg_pin", (pf, pu, l - .085), (pf, pu, l + .085), .018, Y, "steel", 14)
    gu = pu + .04
    v.box("mg_receiver", (pf - .02, gu, l), (.46, .115, .088), P, "dark", .008)
    v.box("mg_cover", (pf + .03, gu + .066, l), (.30, .026, .082), P, "dark", .008)
    v.box("mg_foot", (pf, gu - .060, l), (.13, .05, .060), P, "dark", .006)
    v.cyl("mg_jacket", (pf + .20, gu, l), (pf + .52, gu, l), .033, P, "dark", 18)
    for i in range(6):
        v.ring(f"mg_jacket_ring_{i}", (pf + .245 + .045 * i, gu, l), .034, .0045, "fwd", P, "dark", 14, 5)
    v.cyl("mg_barrel", (pf + .50, gu, l), (pf + 1.08, gu, l), .017, P, "steel", 14)
    v.turned("mg_brake", (pf + 1.02, gu, l), [(.016, 0), (.028, .008), (.028, .095), (.010, .105), (.010, .03)], (1, 0, 0), P, "dark", 16)
    v.box("mg_ammo", (pf - .01, gu - .035, l + .150), (.27, .19, .12), P, "paint", .008)
    v.box("mg_ammo_lid", (pf - .01, gu + .066, l + .150), (.28, .014, .13), P, "paint", .004)
    v.box("mg_feed", (pf + .02, gu + .070, l + .070), (.085, .018, .10), P, "steel", .003)
    for q in (1, -1):
        v.cyl(f"mg_grip_{q}", (pf - .315, gu - .062, l + q * .055), (pf - .315, gu + .052, l + q * .055), .016, P, "rubber", 12)
    v.box("mg_grip_bar", (pf - .285, gu + .046, l), (.075, .018, .145), P, "dark", .004)
    v.box("mg_grip_bar_low", (pf - .285, gu - .052, l), (.075, .018, .145), P, "dark", .004)
    v.box("mg_sight_front", (pf + .50, gu + .055, l), (.012, .05, .010), P, "dark", .002)
    v.box("mg_sight_rear", (pf - .13, gu + .100, l), (.012, .045, .045), P, "dark", .002)
    v.bone("hand_mg_l", (pf - .315, gu, l + .055), P)
    v.bone("hand_mg_r", (pf - .315, gu, l - .055), P)


def loader(v, B):
    f, l = LOAD
    H = "hatch_loader"
    v.turned("loader_ring", (f, ROOF - .015, l), [(.264, 0), (.335, 0), (.330, .034), (.264, .034)], (0, 1, 0), B, "paint", 40, closed=True)
    v.turned("loader_well", (f, 1.79, l), [(.266, .53), (.266, 0), (0, 0)], (0, 1, 0), B, "interior", 32).data.flip_normals()
    v.turned("loader_hatch", (f, ROOF + .020, l), [(0, .040), (.240, .036), (.296, .016), (.296, 0), (0, 0)], (0, 1, 0), H, "paint", 40)
    v.box("loader_hatch_arm", (f - .29, ROOF + .035, l), (.15, .026, .15), H, "paint", .007)
    v.cyl("loader_hatch_pin", (f - .345, ROOF + .028, l - .12), (f - .345, ROOF + .028, l + .12), .022, B, "steel", 14)
    for q in (-.095, .095):
        v.box(f"loader_hinge_{q}", (f - .345, ROOF + .012, l + q), (.075, .055, .035), B, "paint", .006)
    v.turned("loader_hatch_pad", (f, ROOF + .021, l), [(0, 0), (.225, 0), (.215, -.026), (0, -.030)], (0, 1, 0), H, "fabric", 28)
    v.box("loader_latch", (f + .06, ROOF - .014, l), (.24, .016, .035), H, "steel", .004)
    v.pipe("loader_latch_grip", [(f + .02, ROOF - .015, l - .055), (f + .02, ROOF - .055, l - .055), (f + .02, ROOF - .055, l + .055), (f + .02, ROOF - .015, l + .055)], .011, H, "dark", 8)
    v.pipe("loader_hatch_grip", [(f + .02, ROOF + .045, l + .13), (f + .02, ROOF + .105, l + .13), (f + .18, ROOF + .105, l + .13), (f + .18, ROOF + .040, l + .13)], .013, H, "dark", 8)
    v.box("loader_scope", (f + .40, ROOF + .035, l), (.10, .10, .19), B, "paint", .010, (0, 0, 0), (.75, 1))
    v.box("loader_scope_glass", (f + .449, ROOF + .040, l), (.008, .045, .14), B, "lens", 0)


def sights(v, B):
    # gunner's sight: an armoured box in the left front of the roof with its doors open
    f, l = .30, .61
    v.part("gunner_sight", v.round_edges(v.hull([(f + a, u, l + q * w) for q in (1, -1) for a, u, w in ((.30, ROOF - .20, .17), (-.24, ROOF - .02, .15), (.26, ROOF + .20, .155), (-.12, ROOF + .20, .14), (-.24, ROOF + .10, .15))]), .014, 2, min_deg=14), B)
    v.box("gunner_sight_mouth", (f + .283, ROOF + .085, l), (.012, .15, .235), B, "rubber", 0, (0, -7, 0))
    v.box("gunner_sight_lens", (f + .290, ROOF + .085, l + .045), (.010, .11, .115), B, "lens", .003, (0, -7, 0))
    v.box("gunner_sight_lens_b", (f + .290, ROOF + .085, l - .068), (.010, .07, .070), B, "lens", .003, (0, -7, 0))
    for q in (1, -1):
        v.box(f"gunner_sight_door_{q}", (f + .325, ROOF + .085, l + q * .150), (.095, .155, .012), B, "paint", .003, (0, -7, -q * 18))
    # commander's sight: a head that turns on its own
    f, l = SIGHT
    S = "sight_commander"
    v.turned("pano_base", (f, ROOF - .03, l), [(0, .13), (.130, .13), (.155, .10), (.175, .0), (0, 0)], (0, 1, 0), B, "paint", 32)
    v.turned("pano_neck", (f, ROOF + .10, l), [(0, 0), (.115, 0), (.115, .045), (0, .045)], (0, 1, 0), S, "dark", 28)
    v.part("pano_head", v.round_edges(v.prism(rounded([(-.17, -.105), (-.17, .105), (.10, .150), (.16, .150), (.16, -.150), (.10, -.150)], .03, 3), lambda a, b: (f + a, ROOF + .135, l + b), lambda a, b: (f + a * .96, ROOF + .350, l + b * .94)), .014, 2, min_deg=40), S)
    v.box("pano_mouth", (f + .160, ROOF + .262, l), (.008, .165, .235), S, "rubber", 0, (0, -1.5, 0))
    v.box("pano_lens", (f + .164, ROOF + .268, l + .040), (.010, .125, .125), S, "lens", .004, (0, -1.5, 0))
    v.cyl("pano_lens_b", (f + .155, ROOF + .262, l - .072), (f + .170, ROOF + .262, l - .072), .036, S, "lens", 20)
    v.box("pano_visor", (f + .185, ROOF + .346, l), (.09, .012, .27), S, "paint", .003)
    # weather mast at the rear of the roof
    v.turned("mast_base", (-1.55, ROOF - .05, .78), [(0, .06), (.035, .06), (.050, .03), (.050, 0), (0, 0)], (0, 1, 0), B, "dark", 18)
    v.cyl("mast_rod", (-1.55, ROOF, .78), (-1.55, ROOF + .30, .78), .014, B, "dark", 10)
    v.cyl("mast_head", (-1.55, ROOF + .30, .78), (-1.55, ROOF + .37, .78), .030, B, "dark", 16)
    for k, s in SIDES:                                                                       # plates on the plain rear sides
        v.part(f"bustle_plate_{k}", v.hull([(a, u, s * (1.02 + (ROOF - .012 - u) * .43 - .026 * (-a - 1) / 1.18 + d)) for a in (-1.80, -2.13) for u in (ROOF - .10, ROOF - .36) for d in (-.03, .010)]), B, "paint", .004)
    v.box("roof_vent", (-1.35, ROOF + .035, -.05), (.34, .08, .34), B, "paint", .018)
    v.box("roof_panel", (-1.85, ROOF - .012, -.42), (.46, .016, .62), B, "paint", .005)
    v.bolts("roof_panel_bolts", [((-1.85 + a, ROOF - .004, -.42 + b), (0, 1, 0)) for a in (-.19, .19) for b in (-.27, 0, .27)], .010, .008, B)
