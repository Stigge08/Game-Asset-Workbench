"""Carbine: the parts of weapon.rifle_generic, in millimetres from the grip node (kit.py)."""
import math

BORE = 92
SIGHT = 180


def build(k):
    receiver(k)
    controls(k)
    grip(k)
    magazine(k)
    front(k)
    stock(k)
    optic(k)
    light(k)


def receiver(k):
    # Upper: a flat-sided body with a rounded top, open at the ejection port.
    up = k.sweep("upper", [(-36, 94, 0), (160, 94, 0)], [(-15.5, -24), (15.5, -24), (15.5, 17.5), (10.5, 24), (-10.5, 24), (-15.5, 17.5)], "metal", ch=1.8)
    k.cut(up, [k.box("c", 60, 117, 83, 104, 12, None, left=-15, r=3.5)])
    if k.hi:                                                                # frame around the port
        fr = k.box("port_frame", 57, 120, 80, 107, 1.2, "metal", left=-15.4, r=5, ch=0.4)
        k.cut(fr, [k.box("c", 60, 117, 83, 104, 6, None, left=-15.4, r=3.5)])
    k.lathe("bolt_carrier", [(58, 9.6), (119, 9.6)], "steel", BORE + 1, segs=(32, 16))
    if k.hi:
        k.box("bolt_cut", 101, 107, 89.5, 96.5, 0.5, "metal", left=-9.3, r=2)
        k.box("extractor", 66, 95, 95.5, 98.5, 1.2, "steel", left=-8.4, ch=0.4)
    # Left side: a raised forging step with a pocket, and bosses round the pins.
    st = k.prism("left_step", [(-30, 73, 3), (148, 73, 3), (148, 90, 4), (128, 104, 6), (44, 104, 6), (30, 95, 6), (-30, 95, 4)], 1.5, "metal", left=15.8, ch=1.0)
    k.cut(st, [k.prism("c", [(48, 79, 3), (122, 79, 3), (122, 91, 4), (116, 98, 4), (54, 98, 4), (48, 92, 4)], 4, None, left=17)])
    for i in range(k.seg(5, 0)):
        k.box(f"left_flute{i}", -24 + i * 9, -20 + i * 9, 78, 90, 3.0, "metal", left=15.2, r=1.8, ch=0.4)
    k.lathe("left_boss", [(-1, 6.2), (1.6, 6.2), (2.4, 5.4)], "metal", 84, 16.8, segs=(32, 16), d=(0, 0, 1), at=137)
    k.pin("left_boss_pin", 137, 84, 1, 2.6, 19.2, 0.8)
    # Dust cover, hanging open under the port on its rod.
    k.prism("dust_cover", [(56, 57.5, 2), (121, 57.5, 2), (121, 78, 1), (56, 78, 1)], 1.2, "metal", left=-18.4, ch=0.5)
    if k.hi:
        d = k.box("dust_rib", 62, 115, 62.5, 73, 1.1, "metal", left=-19.8, r=2.5, ch=0.4)
        k.cut(d, [k.box("c", 64.5, 112.5, 65, 70.5, 3, None, left=-19.8, r=1.5)])
    k.lathe("dust_rod", [(50, 1.3), (127, 1.3)], "steel", 79, -17.4, segs=(12, 7))
    # Shell deflector and forward assist behind the port.
    k.prism("deflector", [(38, 84, 2), (54, 86, 1), (54, 106, 1), (38, 101, 2)], 5.5, "metal", left=-17.5, ch=1.4,
            taper=lambda f, u: 1.0 if f > 46 else 0.62)
    k.lathe("assist_body", [(0, 7.2), (34, 7.2), (38, 5.5)], "metal", 93, -17.2, segs=(28, 16), at=0)
    k.lathe("assist_button", [(-11, 0), (-11, 4.6), (-9.8, 5.6), (1, 5.6)], "steel", 93, -17.6, segs=(28, 14), at=0)
    # Rail: a dovetail base and its teeth.
    k.prism("rail_base", [(-24, 116), (160, 116), (160, 123.5), (-24, 123.5)], 8.6, "metal", ch=0.5)
    t = -23.0
    i = 0
    while t < 157:
        k.prism(f"rail_{i}", [(t, 122.5), (t + 5.4, 122.5), (t + 5.4, 128.6), (t, 128.6)], 10.6, "metal", ch=0.9,
                taper=lambda f, u: 1.0 if u < 125 else 0.84)
        t += 10.0
        i += 1
    # Lower: rounded rear, the magazine well drops from its front half.
    k.prism("lower", [(-34, 66, 16), (-20, 50, 12), (62, 46, 4), (160, 46), (160, 71), (-34, 71)], 14.6, "metal", ch=1.8, segs=3, n=8)
    w = k.prism("magwell", [(66, 14, 3), (160, 9, 3), (160, 68), (66, 68)], 18.0, "metal", ch=1.8, segs=3)
    k.cut(w, [k.prism("c", [(73, 0), (147, 0), (144, 40), (74, 40)], 13.0, None)])
    for s in (-1, 1):                                                       # pressed panel on the well
        o = k.box(f"well_rim{s}", 76, 150, 22, 61, 2.2, "metal", left=s * 18.0, r=4, ch=0.8)
        k.cut(o, [k.box("c", 80.5, 145.5, 26.5, 56.5, 4, None, left=s * 18.0, r=2.5)])
    k.box("well_top_step", 68, 160, 63, 71, 17.0, "metal", ch=1.2)
    # Rear plate and castle nut.
    k.prism("end_plate", [(-42, 68, 4), (-34, 61, 2), (-34, 108, 1), (-42, 108, 3)], 14.8, "metal", ch=1.6)
    nut = k.lathe("castle_nut", [(-52, 15.5), (-51, 18.6), (-43, 18.6), (-41, 17.5)], "steel", BORE - 2, segs=(48, 24), ch=0.0)
    if k.hi:
        for i in range(8):
            a = i * math.pi / 4
            k.cut(nut, [k.lathe("c", [(-54, 2.2), (-47, 2.2)], None, BORE - 2 + 19 * math.sin(a), 19 * math.cos(a), segs=(12, 8))])
    # Charging handle: T-bar over the rear plate, latch on the left.
    k.prism("ch_bar", [(-49, 107.5, 2), (-37, 107.5, 1), (-37, 117, 1), (-49, 117, 3)], 22, "metal", "charging_handle", ch=1.2,
            taper=lambda f, u: 1.0 if f < -43 else 0.86)
    k.box("ch_stem", -40, 10, 110, 115.5, 5, "metal", "charging_handle", ch=0.6)
    k.prism("ch_latch", [(-50, 108.5, 1), (-41, 108.5, 1), (-39, 116, 1), (-50, 116, 1)], 5, "steel", "charging_handle", ch=0.8, left=20)


def controls(k):
    for s in (-1, 1):
        for n, f, u, rr in (("a", -20, 63, 5.2), ("b", 33, 55, 4.6), ("c", 54, 60, 4.6)):
            k.lathe(f"boss_{n}{s}", [(-1, rr), (0.5, rr), (0.9, rr - 0.4)], "metal", u, s * 14.6, segs=(28, 14), d=(0, 0, s), at=f)
        k.pin(f"pin_rear{s}", -20, 63, s, 3.2, 14.6, 1.2)
        k.pin(f"pin_trig{s}", 33, 55, s, 2.6, 14.6, 1.0)
        k.pin(f"pin_ham{s}", 54, 60, s, 2.6, 14.6, 1.0)
        k.pin(f"pin_front{s}", 151, 65, s, 3.2, 17.0, 1.4)
    k.pin("selector_r", 8, 59.6, -1, 4.9, 14.6, 1.8)
    k.lathe("selector_l", [(-2, 5), (2.4, 5), (3, 4.4)], "steel", 60, 14.6, segs=(28, 16), d=(0, 0, 1), at=8)
    k.prism("selector_lever", [(4, 56.5, 3), (28, 58, 2), (28, 62, 2), (4, 63.5, 3)], 1.4, "steel", left=18.2, ch=0.8)
    for s, marks in ((-1, (("SAFE", -7.8, 64.6), ("SEMI", 11, 67.0), ("AUTO", 30, 62.6))), (1, (("SAFE", -7.8, 64.6), ("SEMI", 11, 67.2), ("AUTO", 35, 63.4)))):
        for t, f, u in marks:
            k.text(t, f, u, s, 14.6, 2.9)
    # Magazine release: fenced button on the right, paddle for the bolt on the left.
    f = k.box("release_fence", 52, 66.5, 49.5, 58.5, 2.2, "metal", left=-15.6, r=2, ch=0.6)
    k.cut(f, [k.box("c", 54, 64.5, 51, 57, 4, None, left=-18, r=1)])
    k.box("release_button", 54.6, 63.9, 51.6, 56.4, 1.8, "steel", left=-15.8, ch=0.4)
    if k.hi:
        for i in range(4):
            k.box(f"release_rib{i}", 55.5 + i * 2.1, 56.6 + i * 2.1, 52, 56, 0.5, "steel", left=-17.8, ch=0.2)
    k.prism("bolt_catch", [(56, 62, 2), (66, 60, 2), (67, 78, 2), (57, 80, 2)], 1.8, "steel", left=16.6, ch=0.8)
    if k.hi:
        for i in range(4):
            k.box(f"catch_rib{i}", 58, 65, 71 + i * 2.0, 72 + i * 2.0, 0.5, "steel", left=18.5, ch=0.2)
    # Trigger guard bow and trigger.
    n = k.seg(14, 6)
    path = []
    for (f0, u0), (f1, u1), (f2, u2) in (((20, 46), (22, 29), (38, 27)), ((38, 27), (52, 25.5), (68, 25))):
        for i in range(n):
            t = i / n
            path.append(((1 - t) ** 2 * f0 + 2 * t * (1 - t) * f1 + t * t * f2, (1 - t) ** 2 * u0 + 2 * t * (1 - t) * u1 + t * t * u2, 0))
    path.append((68, 25, 0))
    k.sweep("trigger_guard", path, [(-6, -1.7), (6, -1.7), (6, 1.7), (-6, 1.7)], "metal", ch=0.8)
    path = [(39, 50, 0), (40, 45, 0), (39.6, 41, 0), (38.4, 37, 0), (38.2, 34, 0), (39.6, 31.4, 0), (42, 30, 0)]
    k.sweep("trigger", path, [(-3.4, -2.2), (3.4, -2.2), (3.4, 2.2), (-3.4, 2.2)], "steel", ch=0.8, up=(1, 0, 0))


def grip(k):
    s, c = math.sin(math.radians(18)), math.cos(math.radians(18))

    def at(h, d):                                                           # height along the handle, depth forward
        return (h * s + d * c, h * c - d * s)
    levels = [(-54, -19.5, 19.5, 14.2), (-50, -20.5, 20.5, 15.2), (-30, -20.0, 19.4, 15.0), (-8, -18.4, 17.4, 14.8), (12, -17.8, 17.8, 14.8),
              (28, -18.6, 17.4, 14.4), (40, -22.5, 19.0, 14.0), (54, -24.0, 26.0, 13.4)]
    import bmesh
    from kit import P
    bm, rings, S = bmesh.new(), [], k.seg(40, 20)
    for h, back, frontd, half in levels if k.hi else levels[::1]:
        ring = []
        for i in range(S):
            a = 2 * math.pi * (i + 0.5) / S
            ca, sa = math.cos(a), math.sin(a)
            e = 0.62                                                        # a rounded rectangle, not an oval
            x = math.copysign(abs(ca) ** e, ca)
            y = math.copysign(abs(sa) ** e, sa)
            d = (frontd + back) / 2 + (frontd - back) / 2 * x
            f, u = at(h, d)
            ring.append(bm.verts.new(P(f, u, half * y)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for i in range(S):
            bm.faces.new((A[i], A[(i + 1) % S], B[(i + 1) % S], B[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    g = k.add("pistol_grip", bm, "polymer", smooth=55)
    if k.hi:
        m = g.modifiers.new("ss", "SUBSURF")
        m.levels = 2
        k._apply(g, m)
    for sd in (-1, 1):                                                      # rubber side panels
        k.prism(f"grip_panel{sd}", [(*at(-45, -13.5), 5), (*at(-45, 14), 5), (*at(19, 11.5), 5), (*at(19, -12.5), 5)], 1.6, "stipple",
                left=sd * 14.8, ch=1.0)
    k.lathe("grip_plug", [(-55.5, 9), (-53, 10.5)], "rubber", squash=0.8, segs=(24, 14), d=(s, c, 0))


def magazine(k):
    N = k.seg(18, 7)

    def mid(t):                                                             # curved centre line, top to bottom
        return 107.5 + 25.0 * t ** 1.55, 46 - 177 * t

    def sec(half, a, b, r=2.5):
        q = []
        for cx, cy, a0 in ((half - r, b - r, 0), (-half + r, b - r, 90), (-half + r, a + r, 180), (half - r, a + r, 270)):
            for i in range(k.seg(4, 1) + 1):
                g = math.radians(a0 + 90 * i / max(1, k.seg(4, 1)))
                q.append((cx + r * math.cos(g), cy + r * math.sin(g)))
        return q
    path = [(*mid(i / N), 0) for i in range(N + 1)]
    k.sweep("mag_body", path, sec(12.0, -33.0, 33.0), "tan", "magazine", up=(1, 0, 0), smooth=40)
    for sd in (-1, 1):                                                      # four long ribs, following the curve
        for j, off in enumerate((-21, -8, 5, 18)):
            p = []
            for i in range(k.seg(16, 5) + 1):
                t = 0.235 + (0.885 - 0.235) * i / k.seg(16, 5)
                f, u = mid(t)
                p.append((f + off, u + off * -0.16 * t, sd * 12.0))
            h = 2.3
            k.sweep(f"mag_rib{sd}_{j}", p, [(-h, -2.4), (h, -2.4), (h, 2.4), (-h, 2.4)], "tan", "magazine", up=(1, 0, 0), ch=1.1)
    f, u = mid(1.0)
    a = math.radians(12.3)                                                  # square to the curve's end

    def r(x, y):
        return f + x * math.cos(a) - y * math.sin(a), u + x * math.sin(a) + y * math.cos(a)
    k.prism("mag_base", [(*r(-37, -4), 2), (*r(37, -4), 2), (*r(37, 6), 2), (*r(-37, 6), 2)], 15.0, "tan", "magazine", ch=1.4)
    k.prism("mag_follower", [(80, 44), (134, 44), (134, 50), (80, 50)], 7, "black", "magazine", ch=0.6)


def front(k):
    # Slip ring, ribbed round handguard, front cap.
    k.lathe("slip_ring", [(158, 23), (160, 27.0), (173, 27.0), (176, 25.4), (180, 24.6)], "metal", BORE, segs=(56, 28), smooth=25)
    n = 10
    f0, f1 = 180.0, 350.0
    step = (f1 - f0) / n
    prof = [(f0, 21.8)]
    for i in range(n):
        a = f0 + i * step
        lo = 21.8
        prof += [(a + step * 0.16, lo), (a + step * 0.24, lo + 4.8), (a + step * 0.48, lo + 4.8), (a + step * 0.54, lo + 3.4), (a + step * 0.92, lo + 3.2), (a + step, lo)]
    if not k.hi:
        prof = [(f0, 21.8)]
        for i in range(n):
            a = f0 + i * step
            prof += [(a + step * 0.16, 21.8), (a + step * 0.24, 26.6), (a + step * 0.50, 26.4), (a + step * 0.93, 25.0)]
        prof.append((f1, 21.8))
    hg = k.lathe("handguard", prof, "polymer", BORE, segs=(64, 28), smooth=28)
    if k.hi:                                                                # vent holes on top, in the grooves; split line at the sides
        c = []
        for i in range(1, n):
            for s in (-1, 0, 1):
                t = math.radians(90 + s * 38)
                fa, ct, sn = f0 + i * step + step * 0.73, math.cos(t), math.sin(t)
                c.append(k.sweep("c", [(fa, BORE + 14 * sn, 14 * ct), (fa, BORE + 32 * sn, 32 * ct)],
                                 [(2.4 * math.cos(q) , 2.4 * math.sin(q) + math.copysign(2.4, math.sin(q))) for q in (2 * math.pi * (j + 0.5) / 20 for j in range(20))], None, up=(0, -ct, sn)))
        for s in (-1, 1):
            c.append(k.box("c", f0 + 2, f1 - 2, BORE - 0.5, BORE + 0.5, 1.0, None, left=s * 25.4))
        k.cut(hg, c)
        k.lathe("heat_shield", [(182, 19), (348, 19)], "black", BORE, segs=(32, 14))
    k.lathe("handguard_cap", [(348, 22), (350, 26.4), (357, 26.4), (361, 23.0), (361, 10)], "metal", BORE, segs=(56, 28), smooth=25)
    # Barrel with its step, then the flash hider.
    k.lathe("barrel", [(355, 9.2), (424, 9.2), (425, 8.2), (446, 8.2), (447.5, 9.6), (497, 9.6)], "metal", BORE, segs=(40, 24), smooth=25)
    k.lathe("crush_washer", [(496, 10.2), (497, 11.2), (499.5, 11.2), (500.5, 10.2)], "steel", BORE, segs=(40, 16))
    fh = k.lathe("flash_hider", [(500, 10.0), (501, 11.2), (541, 11.2), (545, 9.8), (545, 5.4), (543, 4.2), (510, 4.2), (510, 0)], "metal", BORE,
                 segs=(48, 28), smooth=28)
    if k.hi:
        k.cut(fh, [k.sweep("c", [(509, BORE + 8 * math.sin(a), 8 * math.cos(a)), (537, BORE + 8 * math.sin(a), 8 * math.cos(a))],
                           [(-5, -1.7), (5, -1.7), (5, 1.7), (-5, 1.7)], None, up=(0, -math.cos(a), math.sin(a)))
                   for a in (2 * math.pi * (i + 0.5) / 6 for i in range(6))])
        k.lathe("bore_dark", [(509, 4.6), (537, 4.6)], "black", BORE, segs=(24, 14))
    # Front sight tower on two barrel bands.
    for i, f in enumerate((368, 394)):
        k.lathe(f"gas_band{i}", [(f, 11.8), (f + 1, 12.8), (f + 11, 12.8), (f + 12, 11.8)], "metal", BORE, segs=(40, 20), smooth=25)
        k.prism(f"gas_lug{i}", [(f + 0.5, 74, 2), (f + 11.5, 74, 2), (f + 11.5, 86), (f + 0.5, 86)], 7, "metal", ch=1.0)
    t = k.prism("sight_tower", [(366, 101, 2), (408, 101, 2), (396, 122, 6), (392, 144, 2), (379, 144, 2), (374, 122, 8)], 7.0, "metal", ch=1.4,
                taper=lambda f, u: 1.0 if u < 120 else 0.92)
    k.cut(t, [k.prism("c", [(376, 107, 2.5), (396, 107, 2.5), (388.5, 131, 2), (382.5, 131, 2)], 12, None)])
    k.box("sight_bridge", 366, 407, 98, 104, 8.4, "metal", ch=1.2)
    for s in (-1, 1):                                                       # ears either side of the post
        k.prism(f"sight_ear{s}", [(378, 140, 1), (393, 140, 1), (391, 158, 4), (381, 158, 4)], 1.5, "metal", left=s * 5.6, ch=0.7)
    k.lathe("sight_post", [(143, 1.9), (156.5, 1.5)], "steel", segs=(12, 7), d=(0, 1, 0), at=385.5)
    k.pin("tower_pin_a", 374, 83, -1, 2.0, 7, 1.0), k.pin("tower_pin_b", 400, 83, -1, 2.0, 7, 1.0)
    # Sling loop under the tower.
    R, pts = k.seg(20, 14), []
    for i in range(R):
        a = 2 * math.pi * i / R
        pts.append((400 + 5.0 * math.cos(a), 68 + 8.5 * math.sin(a), 0))
    k.sweep("sling_loop", pts, k.ring(1.5, (10, 5)), "steel", closed=True, up=(0, 0, 1), smooth=60)


def stock(k):
    # Buffer tube with its position rail underneath.
    k.lathe("buffer_tube", [(-262, 14.6), (-44, 14.6)], "metal", BORE - 2, segs=(48, 24))
    br = k.box("tube_rail", -180, -52, 69, 78, 5.2, "metal", ch=0.8)
    if k.hi:
        k.cut(br, [k.lathe("c", [(-10, 2.6), (10, 2.6)], None, 73.2, 0, segs=(16, 14), d=(0, 0, 1), at=f) for f in range(-168, -58, 20)])
    # Body: straight comb, open triangle, toe.
    body = k.prism("stock_body", [(-289, 114, 1), (-142, 114, 14), (-120, 105, 10), (-119, 72, 9), (-132, 59, 7), (-188, 55, 9), (-262, -2, 7), (-289, -3, 1)],
                   19.0, "polymer", ch=5.0, segs=4, n=8, taper=lambda f, u: 1.0 if u > 60 else 0.80)
    k.cut(body, [k.prism("c", [(-276, 57, 5), (-207, 57, 6), (-206, 53, 4), (-270, 5, 5), (-276, 7, 4)], 40, None)])
    # Release lever under the front.
    k.prism("stock_lever", [(-184, 48, 3), (-142, 50, 5), (-138, 62, 2), (-178, 64, 2)], 8.5, "polymer", ch=1.4)
    for s in (-1, 1):
        k.pin(f"stock_pin{s}", -142, 69, s, 3.4, 18.6, 1.2)
        if k.hi:
            g = k.box("c", -268, -164, 84, 90, 2.4, None, left=s * 19.2, r=2.7)     # long groove, then its raised lip
            k.cut(body, [g])
            lip = k.box(f"stock_lip{s}", -271.5, -160.5, 80.5, 93.5, 3.0, "polymer", left=s * 17.0, r=6, ch=0.6)
            k.cut(lip, [k.box("c", -268, -164, 84, 90, 5, None, left=s * 19, r=2.7)])
            for i in range(6):
                k.box(f"stock_tick{s}_{i}", -262 + i * 17, -258.6 + i * 17, 97.5, 106.5, 3.0, "polymer", left=s * 16.7, ch=0.5)
    # Rubber butt pad: a plate with a row of teeth across it.
    k.prism("butt_pad", [(-297.5, -2, 3), (-287, -4.5, 1), (-287, 116, 1), (-297.5, 114.5, 4)], 19.4, "rubber", ch=1.6,
            taper=lambda f, u: 1.0 if u > 50 else 0.86)
    n = k.seg(24, 0)
    for i in range(n):
        u = 2.5 + i * 4.5
        half = 17.6 * (0.86 + 0.14 * min(1, i / n * 1.05))
        k.prism(f"butt_tooth{i}", [(-300, u, 0.6), (-296.5, u - 0.5), (-296.5, u + 3.3), (-300, u + 2.8, 0.6)], half, "rubber", ch=0.4, n=3)
    if not k.hi:
        k.prism("butt_teeth", [(-300, 4, 2), (-296, 2), (-296, 111), (-300, 109, 2)], 16.5, "rubber", taper=lambda f, u: 1.0 if u > 50 else 0.88)


def optic(k):
    # Tube scope: eyepiece, turret block, flared objective.
    prof = [(20, 14.2), (20, 19.0), (22, 20.2), (31, 20.2)]
    for i in range(3):
        a = 32 + i * 6
        prof += [(a, 20.2), (a + 0.8, 18.8), (a + 2.4, 18.8), (a + 3.2, 20.2)]
    prof += [(53, 20.2), (61, 17.6), (110, 17.6), (127, 24.0), (132, 25.0), (169, 25.0), (171, 24.2), (171, 21.6), (158, 18.2)]
    if not k.hi:
        prof = [(20, 14.2), (20, 19.8), (53, 20.2), (61, 17.6), (110, 17.6), (130, 24.8), (171, 24.6), (171, 21.6), (158, 18.2)]
    t = k.lathe("scope_tube", prof[1:-1], "metal", SIGHT, segs=(64, 32), smooth=25)
    k.cut(t, [k.lathe("c", [(157, 21.6), (175, 21.6)], None, SIGHT, segs=(64, 32)), k.lathe("c", [(10, 15.8), (29, 15.8)], None, SIGHT, segs=(64, 32))])
    k.lathe("scope_glass_front", [(156.5, 21.5), (158, 21.5), (161, 11), (161.6, 0)], "glass", SIGHT, node="lens_front", segs=(48, 32), smooth=80)
    k.lathe("scope_glass_rear", [(29.5, 15.7), (28, 15.7), (26.6, 8), (26.2, 0)], "glass", SIGHT, node="lens_rear", segs=(48, 32), smooth=80)
    k.prism("turret_block", [(70, SIGHT - 17, 3), (104, SIGHT - 17, 3), (104, SIGHT + 18.6, 6), (70, SIGHT + 18.6, 6)], 18.6, "metal", ch=3.0, segs=3)
    for n, d, u, l in (("top", (0, 1, 0), SIGHT + 17.6, 0), ("right", (0, 0, -1), SIGHT + 1, -17.8)):
        c = k.lathe(f"turret_{n}", [(-1, 8.2), (2, 8.2), (2.4, 7.2), (7.4, 7.2), (8.4, 6.2)], "metal", u, l, segs=(36, 20), d=d, at=87, smooth=25)
        k.lathe(f"turret_{n}_cap", [(8, 4.6), (9, 4.6), (9.3, 4.2)], "steel", u, l, segs=(28, 14), d=d, at=87)
        if k.hi:
            k.cut(c, [k.lathe("c", [(2.6, 0.7), (9, 0.7)], None, u + (7.5 * math.sin(a) if d[1] == 0 else 0), l + (7.5 * math.sin(a) if d[1] else 0), segs=(8, 8), d=d,
                              at=87 + 7.5 * math.cos(a)) for a in (2 * math.pi * i / 20 for i in range(20))])
    # Bridge mount: skeleton saddle clamped to the rail with two thumb screws.
    m = k.prism("mount", [(52, 127, 1), (124, 127, 1), (124, 139, 3), (119, 143, 3), (117, 170, 2), (59, 170, 2), (57, 143, 3), (52, 139, 3)], 12.5, "metal",
                ch=1.6, segs=3)
    k.cut(m, [k.box("c", 69, 107, 144.5, 156, 30, None, r=5)])
    k.cut(m, [k.lathe("c", [(40, 17.4), (130, 17.4)], None, SIGHT, segs=(48, 24))])
    for f in (60, 115):
        k.box(f"clamp{f}", f - 8, f + 8, 120, 135, 2.6, "metal", left=-12.6, ch=1.0, r=2)
        k.lathe(f"thumb{f}", [(-1, 6.8), (4.6, 6.8), (5.4, 6.0)], "steel", 130, -14.6, segs=(32, 16), d=(0, 0, -1), at=f, smooth=25)
        if k.hi:
            k.cut(k.parts[-1], [k.box("c", f - 0.9, f + 0.9, 120, 140, 1.4, None, left=-20)])
        k.pin(f"clamp_nut{f}", f, 130, 1, 4.6, 11.5, 2.4)
    # Folded rear iron sight at the back of the rail.
    k.box("rear_sight_base", -23, 3, 127, 133, 10.5, "metal", ch=1.0)
    k.prism("rear_sight_leaf", [(-22, 132.5, 1), (6, 132.5, 1), (8, 138, 2), (-20, 138, 2)], 9.0, "metal", ch=1.0)
    k.pin("rear_sight_pin", -8, 131, -1, 2.6, 10.5, 2.4)


def light(k):
    # Weapon light on the right of the handguard, ahead of the support hand.
    U, Lf = BORE - 3, -39.5

    def z(prof):                                                            # sits between the hand and the front cap
        return [(286 + (f - 296) * 0.80, r) for f, r in prof]
    prof = [(300, 0), (300, 7.0), (303, 9.6), (312, 9.8)]
    for i in range(3):
        a = 312 + i * 5
        prof += [(a + 0.8, 8.8), (a + 2.6, 8.8), (a + 3.4, 9.8)]
    prof += [(330, 9.8), (350, 9.8)]
    for i in range(2):
        a = 350 + i * 5
        prof += [(a + 0.8, 8.8), (a + 2.6, 8.8), (a + 3.4, 9.8)]
    prof += [(362, 9.8), (374, 12.6), (394, 12.6), (396, 11.8), (396, 10.6), (391, 10.4), (391, 0)]
    if not k.hi:
        prof = [(300, 0), (300, 8), (305, 9.8), (362, 9.8), (374, 12.6), (396, 12.4), (396, 10.6), (391, 10.4), (391, 0)]
    k.lathe("light_body", z(prof), "metal", U, Lf, segs=(48, 28), smooth=25)
    k.lathe("light_collar", z([(329, 10.2), (330, 11.2), (347, 11.2), (348, 10.2)]), "steel", U, Lf, segs=(48, 28), smooth=25)
    k.lathe("light_lens", z([(391.4, 10.3), (393, 0)]), "glass", U, Lf, segs=(32, 28), smooth=80)
    k.lathe("light_switch", z([(296.5, 0), (296.5, 4.2), (301, 4.8)]), "rubber", U, Lf, segs=(24, 14))
    k.lathe("light_clamp", [(315, 21), (315, 26.4), (315.8, 27), (323.2, 27), (324, 26.4), (324, 21)], "metal", BORE, segs=(56, 24), smooth=25)
    k.box("light_mount", 313, 326, BORE - 9, BORE + 5, 5.0, "metal", left=-28.0, ch=1.4)
    k.pin("light_screw", 319.5, BORE + 5, -1, 2.6, 33.0, 1.2, slot=True)
    k.box("clamp_ear", 314.5, 324.5, BORE - 33, BORE - 24, 4.0, "metal", ch=1.2, r=2)
    k.pin("clamp_bolt", 319.5, BORE - 29, -1, 2.6, 4.0, 2.0)
