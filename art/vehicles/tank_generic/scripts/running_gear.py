"""Tank running gear: road wheels on swing arms, idler, sprocket, support rollers, tracks and side skirts."""
import math

import tracks as TK
import vehicle_lib as VL


def rig(v, R):
    """Bones and the track path. Returns what the manifest needs."""
    ri = R["inner"]
    wu = R["pinUp"] + ri + R["wheelRadius"]
    circles = [(*R["idler"][:2], R["idler"][2] + ri), (R["wheels"][0], wu, R["wheelRadius"] + ri), (R["wheels"][-1], wu, R["wheelRadius"] + ri), (*R["sprocket"][:2], R["sprocket"][2] + ri)]
    circles, path, count = TK.fit(circles, 3, R["teeth"], R["pitch"])
    c = R["trackLeft"]
    for k, s in (("l", 1), ("r", -1)):
        v.bone(f"idler_{k}", (*R["idler"][:2], s * c))
        v.bone(f"sprocket_{k}", (*R["sprocket"][:2], s * c))
        for i, f in enumerate(R["wheels"], 1):
            v.bone(f"arm_{k}{i}", (f + R["arm"]["ahead"], R["arm"]["pivotUp"], s * 1.02))
            v.bone(f"wheel_{k}{i}", (f, wu, s * c), f"arm_{k}{i}")
            v.bone(f"track_{k}{i}", (f, 0, s * c))
    return {"path": path, "count": count, "wheelUp": wu, "sprocketRadius": circles[3][2]}


def build(v, R, G):
    c, path, count, wu = R["trackLeft"], G["path"], G["count"], G["wheelUp"]
    pitch = path.length / count
    shapes = TK.shoe(pitch)
    s0, s1 = path.arcs[3]                                                                # one tooth stands in the middle of a link that lies on the sprocket
    i = math.ceil((s0 + 0.02) / pitch)
    o = path.at(i * pitch)[2]
    tooth = math.atan2(o.y, o.x)
    pr = G["sprocketRadius"]
    for k, s in (("l", 1), ("r", -1)):
        L = lambda f, u, l: (f, u, s * l)                                                # noqa: E731
        TK.lay(v, k, s, c, path, count, shapes, [(f, f"track_{k}{n}") for n, f in enumerate(R["wheels"], 1)], 0.62)
        rw = R["wheelRadius"]
        for n, f in enumerate(R["wheels"], 1):
            b, at = f"wheel_{k}{n}", (f, wu, s * c)
            for m, d in (("out", 1), ("in", -1)):
                seen = d > 0                                                               # the inner half only shows between the wheels
                v.lathe(f"wheel_tyre_{m}_{k}{n}", at, [(rw - .055, .055), (rw, .055), (rw, .202), (rw - .008, .210), (rw - .055, .210)] if seen else [(rw - .055, .055), (rw, .055), (rw, .210), (rw - .055, .210)], b, "rubber", 32, s * d, 35, closed=True)
                v.lathe(f"wheel_rim_{m}_{k}{n}", at, [(rw - .052, .060), (rw - .052, .205), (rw - .075, .205), (rw - .095, .150), (.155, .118), (.140, .150), (.105, .155), (.105, .060)] if seen else [(rw - .052, .060), (rw - .052, .205), (rw - .075, .205), (.105, .130), (.105, .060)], b, "paint", 32 if seen else 24, s * d, 32, closed=True)
            v.lathe(f"wheel_hub_{k}{n}", at, [(0, .232), (.060, .230), (.082, .212), (.088, .170), (.108, .160), (.108, -.215), (0, -.215)], b, "paint", 20, s)
            v.bolts(f"wheel_nuts_{k}{n}", [((f + .126 * math.sin(a), wu + .126 * math.cos(a), s * (c + .146)), (0, 0, s)) for a in [2 * math.pi * q / 10 for q in range(10)]], .0102, .014, b, "steel", 6)
            v.bolts(f"wheel_cap_bolts_{k}{n}", [((f + .070 * math.sin(a), wu + .070 * math.cos(a), s * (c + .220)), (0, 0, s)) for a in [2 * math.pi * q / 6 for q in range(6)]], .008, .008, b, "steel", 6)
            p = (f + R["arm"]["ahead"], R["arm"]["pivotUp"])
            v.part(f"arm_m_{k}{n}", v.hull([L(q[0] + r * math.sin(a), q[1] + r * math.cos(a), l) for q, r in ((p, .095), ((f, wu), .075)) for a in [2 * math.pi * z / 12 for z in range(12)] for l in (1.060, 1.172)]), f"arm_{k}{n}", "paint", .010)
            v.cyl(f"arm_pivot_{k}{n}", L(*p, 1.00), L(*p, 1.185), .070, f"arm_{k}{n}", "steel", 20, bevel=.006)
            v.cyl(f"arm_axle_{k}{n}", L(f, wu, 1.10), L(f, wu, 1.24), .055, f"arm_{k}{n}", "steel", 16)
            v.turned(f"arm_seat_{k}{n}", L(*p, 1.03), [(0, 0), (.150, 0), (.150, .035), (.115, .055), (0, .055)], (0, 0, s), colour="paint", segs=24)
            if n in (1, 2, 6):                                                              # shock absorbers on the outer wheels
                v.cyl(f"damper_{k}{n}", L(f + .10, .97, 1.10), L(f + .24, .80, 1.10), .048, "body", "dark", 14)
        for n, f in enumerate((1.68, 0.0, -1.68)):                                         # support rollers, kept off the chain by 2 mm
            up = path.at(path.arcs[3][1] + (f - R["sprocket"][0]))[0].y - R["inner"] - .002 - .085
            v.lathe(f"roller_{k}{n}", (f, up, s * c), [(0, .19), (.085, .19), (.085, .05), (.045, .05), (.045, -.05), (.085, -.05), (.085, -.19), (0, -.19)], "body", "dark", 20, s)
            v.cyl(f"roller_arm_{k}{n}", L(f, up, 1.04), L(f, up, 1.24), .035, colour="dark", segs=12)
        # idler: a dished wheel in two halves; its crank sits on the hull
        f, u, r = R["idler"]
        for m, d in (("out", 1), ("in", -1)):
            v.lathe(f"idler_rim_{m}_{k}", (f, u, s * c), [(r, .055), (r, .200), (r - .030, .210), (r - .050, .205), (r - .070, .140), (.120, .110), (.105, .150), (.080, .150), (.080, .055), (r - .06, .055)], f"idler_{k}", "paint", 32, s * d, 32, closed=True)
        v.lathe(f"idler_hub_{k}", (f, u, s * c), [(0, .200), (.055, .198), (.085, .170), (.085, -.20), (0, -.20)], f"idler_{k}", "paint", 24, s)
        v.bolts(f"idler_nuts_{k}", [((f + .096 * math.sin(a), u + .096 * math.cos(a), s * (c + .148)), (0, 0, s)) for a in [2 * math.pi * q / 8 for q in range(8)]], .011, .012, f"idler_{k}", "steel", 6)
        v.part(f"idler_crank_{k}", v.hull([L(q[0] + z * math.sin(a), q[1] + z * math.cos(a), l) for q, z in (((f - .30, u + .10), .10), ((f, u), .075)) for a in [2 * math.pi * z_ / 12 for z_ in range(12)] for l in (1.05, 1.15)]), colour="paint", bevel=.01)
        # sprocket: two toothed rings beside the shoes, bolted to a drum
        f, u, _ = R["sprocket"]
        ring = TK.toothed(R["teeth"], pr - .036, pr + .034, .040, .015, tooth)
        for m, d in (("out", 1), ("in", -1)):
            near, far = c + d * .2605, c + d * .2975
            hole = v.prism([(.206 * math.cos(q * math.pi / 16), .206 * math.sin(q * math.pi / 16)) for q in range(32)], lambda a, b: (f + a, u + b, s * (near - .1)), lambda a, b: (f + a, u + b, s * (far + .1)))
            v.part(f"sprocket_ring_{m}_{k}", v.boolean(v.prism(ring, lambda a, b: (f + a, u + b, s * near), lambda a, b: (f + a, u + b, s * far)), hole), f"sprocket_{k}", "paint", .004, 30)
            if d > 0: v.bolts(f"sprocket_hub_bolts_{k}", [((f + .142 * math.sin(a), u + .142 * math.cos(a), s * (c + d * .206)), (0, 0, s * d)) for a in [2 * math.pi * q / 8 for q in range(8)]], .019, .020, f"sprocket_{k}", "steel", 6)
            v.lathe(f"sprocket_disc_{m}_{k}", (f, u, s * c), [(.236, .200), (.236, .262), (.200, .262), (.170, .215), (.110, .205), (.110, .150), (.200, .150), (.215, .200)], f"sprocket_{k}", "paint", 32, s * d, 32, closed=True)
        v.lathe(f"sprocket_drum_{k}", (f, u, s * c), [(0, .275), (.070, .272), (.100, .250), (.112, .215), (.112, -.300), (0, -.300)], f"sprocket_{k}", "paint", 28, s)
        v.bolts(f"sprocket_nuts_{k}", [((f + .218 * math.sin(a), u + .218 * math.cos(a), s * (c + .262)), (0, 0, s)) for a in [2 * math.pi * q / 12 for q in range(12)]], .012, .012, f"sprocket_{k}", "steel", 6)
        v.turned(f"final_drive_{k}", (f, u, s * 1.02), [(0, 0), (.225, 0), (.225, .055), (.190, .085), (0, .085)], (0, 0, s), colour="paint", segs=32)
        skirts(v, k, s)
    return pitch


def skirts(v, k, s):
    """Side plates: thick armour in front, thin sheet behind, a rubber flap along the lower edge, gaps between the plates."""
    top, low, x = 1.36, .74, 1.742
    v.box(f"skirt_rail_{k}", (.13, 1.318, s * 1.730), (5.26, .055, .036), colour="paint", bevel=.004)       # hangs the plates on the hull
    cuts = [3.02, 2.06, 1.10, .20, -.70, -1.60, -2.50]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        a, b, thick = a - .008, b + .008, .072 if i < 2 else .022
        drop = .20 if i == 0 else 0
        poly = [(a - (.16 if i == 0 else 0), top), (b, top), (b, low), (a - drop, low), (a, low + drop)] if i == 0 else [(a, top), (b, top), (b, low), (a, low)]
        if i == len(cuts) - 2:
            poly = [(a, top), (b, top), (b, low + .18), (b + .18, low), (a, low)]
        v.part(f"skirt_{k}{i}", v.prism(poly, lambda f, u: (f, u, s * x), lambda f, u: (f, u, s * (x + thick))), colour="paint", bevel=.010 if i < 2 else .004)
        lo = (b if i < len(cuts) - 2 else b + .20, a - (drop + .01 if i == 0 else 0))
        v.box(f"skirt_flap_{k}{i}", ((lo[0] + lo[1]) / 2, low - .055, s * (x + .012)), (lo[1] - lo[0] - .012, .17, .022), colour="rubber", bevel=0)
        for q in (a - .22, b + .16):                                                       # hinge straps that carry the plate
            v.box(f"skirt_strap_{k}{i}_{q:.2f}", (q, top - .055, s * (x + thick + .006)), (.075, .15, .014), colour="paint", bevel=.004)
            v.bolts(f"skirt_bolts_{k}{i}_{q:.2f}", [((q, top - d, s * (x + thick + .013)), (0, 0, s)) for d in (.025, .085)], .013, .012, colour="paint", segs=6)
        if i < 2:
            v.bolts(f"skirt_rim_bolts_{k}{i}", [((f, u, s * (x + thick)), (0, 0, s)) for u in (low + .06, top - .30) for f in (a - .28, (a + b) / 2, b + .08)], .015, .012, colour="paint", segs=6)
        elif i in (3, 5):                                                                    # foot loop for climbing on
            m = (a + b) / 2
            v.pipe(f"step_loop_{k}{i}", [(m - .13, low + .16, s * (x + thick - .004)), (m - .13, low + .10, s * (x + .075)), (m + .13, low + .10, s * (x + .075)), (m + .13, low + .16, s * (x + thick - .004))], .012, colour="dark", segs=8)
