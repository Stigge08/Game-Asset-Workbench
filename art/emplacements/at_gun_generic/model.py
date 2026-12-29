"""Anti-tank gun of a base: a long gun on a low fixed pedestal behind a shield, for a bunker with a wide slot. See fixed.py for the units."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_template" / "stages"))
import fixed as F  # noqa: E402
from kit import curve  # noqa: E402

U = 162.0
UP = (0, 1, 0)


def build(k):
    pedestal(k)
    carriage(k)
    shield(k)
    laying(k)
    gun(k)
    if k.variant == "wreck":
        wreck(k)


def pedestal(k):
    F.foot(k)
    k.lathe("column", [(3, 31), (12, 29), (84, 21), (92, 25), (99, 25), (99, 0)], "paint", 0, 0, segs=(48, 16), d=UP)
    for i in range(6):
        F.gusset(k, f"gusset{i}", 26.5, 38, 4, 38, 30 + 60 * i)
    k.lathe("slew_race", [(99, 0), (99, 23), (104, 23), (104, 0)], "steel", 0, 0, segs=(56, 20), d=UP)
    if k.hi:
        for i, (c, s) in enumerate(F.ring_at(56, 23.0)):                      # toothed ring the traverse wheel drives
            k.lathe(f"tooth{i}", [(99.8, 0), (99.8, 0.8), (103.2, 0.8), (103.2, 0)], "steel", 0, s, segs=(4, 4), d=UP, at=c)
    k.box("oil_plate", -7, 7, 42, 62, 3.0, "paint", left=26.0, ch=0.6, r=1.4)


def carriage(k):
    T = "turn"
    k.lathe("turntable", [(104, 0), (104, 27), (107, 29), (114, 29), (116, 27), (116, 0)], "paint", 0, 0, T, (56, 20), d=UP)
    F.bolts(k, "turn_bolt", F.ring_at(16, 26.4, 0.2), 115.6, 1.0, 1.3, node=T)
    for s in (-1, 1):
        k.prism(f"cheek{s}", [(-25, 114, 2), (24, 114, 2), (24, 126, 6), (12, 160, 4), (10, 170, 5), (5, 174, 5), (-5, 174, 5), (-11, 170, 5), (-13, 158, 5), (-25, 128, 6)], 2.7, "paint", T, ch=1.0, left=s * 25.4)
        k.prism(f"cheek_foot{s}", [(-24, 114), (23, 114), (23, 118), (-24, 118)], 4.6, "paint", T, ch=0.7, left=s * 28.5)
        F.side_bolts(k, f"cheek_bolt{s}_", [(-18, 122), (-6, 122), (6, 122), (17, 122)], s * 28.1, 1.1, 1.2, s, node=T)
        k.lathe(f"cap{s}", [(28.0, 0), (28.0, 7.4), (31.0, 7.4), (31.0, 0)], "metal", U, 0, T, (28, 12), d=(0, 0, s), ch=0.5)
        F.side_bolts(k, f"cap_bolt{s}_", [(5.2 * math.cos(a), U + 5.2 * math.sin(a)) for a in [math.pi * i / 3 for i in range(6)]], s * 30.9, 0.8, 0.8, s, node=T)


def shield(k):
    """Two plates with a gap for the gun, a bridge over and under it, and a sight window in the gunner's half."""
    T = "turn"
    lean = lambda u: 37.0 - (u - 128) * 0.12                          # noqa: E731  leans back towards the top
    for s in (-1, 1):
        o = k.prism(f"plate{s}", [(lean(112), 112), (lean(112) + 1.7, 112), (lean(212) + 1.7, 212), (lean(212), 212)], 30.0, "paint", T, left=s * 47.0)
        cut = [corner(k, s, 212, 1), corner(k, s, 112, -1)]
        if s > 0:
            cut.append(k.box("c", 0, 80, 172, 190, 9.5, None, left=45, r=1.5))
        k.cut(o, cut)
        k.chamfer(o, 0.35, 2, 40)
        for i, u in enumerate((124, 200)):
            F.tube(k, f"brace{s}{i}", [(-8 if i else -14, 168 if i else 119, s * 27.5), (lean(u) + 0.4, u, s * 44)], 1.6, "paint", T, (12, 6))
        for i, u in enumerate((132, 162, 196)):
            if k.hi:
                k.lathe(f"plate_bolt{s}{i}", [(-0.4, 1.3), (0.9, 1.3), (1.3, 0.9)], "steel", u, s * 23, T, (6, 6), at=lean(u) + 1.7, smooth=20)
                k.lathe(f"plate_bolt_b{s}{i}", [(-0.4, 1.3), (0.9, 1.3), (1.3, 0.9)], "steel", u, s * 70, T, (6, 6), at=lean(u) + 1.7, smooth=20)
    k.prism("bridge_top", [(lean(196) - 1.6, 196), (lean(196) - 0.1, 196), (lean(212) - 0.1, 212), (lean(212) - 1.6, 212)], 23, "paint", T, ch=0.3)
    k.prism("bridge_low", [(lean(112) - 1.6, 112), (lean(112) - 0.1, 112), (lean(131) - 0.1, 131), (lean(131) - 1.6, 131)], 23, "paint", T, ch=0.3)
    # window frame with thick glass
    for i, (l0, l1, u0, u1) in enumerate(((34, 56, 170, 173), (34, 56, 189, 192), (34, 37, 173, 189), (53, 56, 173, 189))):
        k.prism(f"window{i}", [(lean(u0) - 2.6, u0), (lean(u0) + 0.4, u0), (lean(u1) + 0.4, u1), (lean(u1) - 2.6, u1)], (l1 - l0) / 2, "metal", T, left=(l0 + l1) / 2, ch=0.3)
    k.prism("window_glass", [(lean(172) - 1.2, 172), (lean(172) - 0.2, 172), (lean(190) - 0.2, 190), (lean(190) - 1.2, 190)], 10, "lens", T, left=45)


def corner(k, s, u, q):
    """Cutter for a slanted outer corner of a shield plate."""
    import bmesh
    from kit import P
    bm = bmesh.new()
    tri = [(s * 58, u + q * 2), (s * 80, u + q * 2), (s * 80, u - q * 26)]
    rows = [[bm.verts.new(P(f, y, l)) for l, y in tri] for f in (10, 60)]
    bm.faces.new(rows[0]), bm.faces.new(rows[1][::-1])
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((rows[0][i], rows[0][j], rows[1][j], rows[1][i]))
    return k.add("c", bm, None)


def wheel(k, name, f, u, l, r, d, node):
    """Hand wheel with three spokes and a knob, its axle along d."""
    k.lathe(f"{name}_axle", [(-14, 1.5), (2.4, 1.5), (3, 0)], "steel", u, l, node, (16, 6), d=d, at=f)
    ring = [(-1.2, r), (0, r + 1.2), (1.2, r), (0, r - 1.2)] if not k.hi else [(1.2 * math.cos(t), r + 1.2 * math.sin(t)) for t in [2 * math.pi * i / 12 for i in range(12)]]
    k.lathe(f"{name}_rim", ring, "metal", u, l, node, (40, 14), closed=True, d=d, at=f, smooth=60)
    ax = (0, 0, 1) if d[2] else (1, 0, 0)
    for i in range(3):
        t = 2 * math.pi * i / 3 + 0.5
        end = (f, u + r * math.sin(t), l + r * math.cos(t)) if ax[0] else (f + r * math.cos(t), u + r * math.sin(t), l)
        F.tube(k, f"{name}_spoke{i}", [(f, u, l), end], 0.8, "metal", node, (8, 4))
    t = 1.2
    kn = (f, u + r * math.sin(t), l + r * math.cos(t)) if ax[0] else (f + r * math.cos(t), u + r * math.sin(t), l)
    k.lathe(f"{name}_knob", [(-7, 1.0), (-7.4, 1.5), (-1, 1.7), (0, 1.2)], "rubber", kn[1], kn[2], node, (16, 6), d=d, at=kn[0])


def laying(k):
    """What the gunner holds, on the left: a wheel for turning, one for raising, both on a gearbox."""
    T = "turn"
    k.box("gearbox", -24, -4, 128, 146, 6.5, "paint", T, left=35, ch=1.2, r=2)
    k.lathe("gear_shaft", [(-12, 2.0), (12, 2.0)], "steel", 118, 34, T, (16, 8), d=UP, at=-14)
    wheel(k, "traverse", -38, 137, 37, 11.5, (-1, 0, 0), T)
    wheel(k, "elevate", -14, 137, 52, 10.0, (0, 0, 1), T)


def gun(k):
    N = "tilt"
    k.lathe("trunnion", [(-28.4, 0), (-28.4, 5.6), (28.4, 5.6), (28.4, 0)], "steel", U, 0, N, (32, 12), d=(0, 0, 1))
    k.prism("cradle", [(-34, U - 17, 3), (26, U - 17, 3), (66, U - 12, 2), (66, U - 8, 2), (26, U - 6, 2), (-34, U - 6, 2)], 13, "paint", N, ch=1.0)
    k.prism("cradle_sides", [(-20, U - 12, 2), (20, U - 12, 2), (20, U + 9, 3), (-20, U + 9, 3)], 16.5, "paint", N, ch=1.0)
    b = k.prism("breech", [(-62, U - 14, 3), (-18, U - 14, 3), (-18, U + 14, 3), (-62, U + 14, 3)], 15.0, "metal", N, ch=1.4)
    k.cut(b, [k.lathe("c", [(-70, 6.0), (-46, 6.0)], None, U, 0, segs=(32, 14))])
    k.box("breech_block", -58, -45, U - 21, U - 4.4, 8.6, "steel", N, ch=0.7, r=1)
    k.lathe("chamber", [(-47, 5.9), (-46, 0)], "black", U, 0, N, (24, 12))
    F.tube(k, "breech_lever", curve([(-52, U + 4, -14), (-52, U + 6, -19), (-55, U + 14, -21), (-58, U + 22, -21)], 3), 1.2, "steel", N, (12, 6))
    k.lathe("lever_knob", [(-1, 1.8), (0, 2.2), (2.6, 2.2), (3.6, 1.2), (3.8, 0)], "rubber", U + 21, -21, N, (16, 8), d=(-0.3, 1, 0), at=-57.6)
    # recoil cylinders above the barrel
    for s in (-1, 1):
        k.lathe(f"recoil{s}", [(-30, 0), (-30, 4.4), (-27, 5.0), (52, 5.0), (55, 4.0), (55, 0)], "paint", U + 20, s * 7.0, N, (28, 10))
        k.lathe(f"recoil_rod{s}", [(-56, 0), (-56, 1.7), (-29, 1.7)], "steel", U + 20, s * 7.0, N, (16, 6))
    k.prism("recoil_yoke", [(-60, U + 12, 1), (-54, U + 12, 1), (-54, U + 25, 2), (-60, U + 25, 2)], 12.5, "metal", N, ch=0.8)
    k.box("recoil_band", 26, 32, U - 10, U + 26.5, 13.6, "paint", N, ch=1.0, r=3)
    # curved mantlet that keeps the gap in the shield shut
    k.prism("mantlet", [(49.5, U - 30, 1), (52.5, U - 31, 1), (55.5, U - 10, 6), (51.5, U + 20, 6), (45, U + 37, 1), (42, U + 36, 1)], 21.0, "paint", N, ch=0.7)
    k.lathe("sleeve", [(18, 0), (18, 12.0), (74, 12.0), (80, 10.6), (110, 10.0), (113, 8.2)], "paint", U, 0, N, (40, 14))
    k.lathe("barrel", [(112, 8.0), (192, 7.0), (300, 6.2), (300, 4.5), (244, 4.5), (244, 0)], "metal", U, 0, N, (40, 40 if k.variant == "wreck" else 12))
    k.lathe("extractor", [(186, 7.2), (190, 10.0), (222, 10.0), (228, 6.8)], "paint", U, 0, N, (36, 12))
    if k.hi:
        for i, f in enumerate((193, 219)):
            k.lathe(f"extractor_band{i}", [(f - 1.4, 9.9), (f - 1.4, 10.5), (f + 1.4, 10.5), (f + 1.4, 9.9)], "metal", U, 0, N, (36, 12), closed=True)
    m = k.lathe("brake", [(296, 6.4), (298, 9.0), (302, 11.0), (328, 11.0), (330, 10.2), (330, 4.6), (300, 4.6), (300, 0)], "metal", U, 0, N, (40, 14))
    for i, f in enumerate((306, 318)):
        k.cut(m, [k.box("c", f, f + 7.5, U - 5.8, U + 5.8, 14, None, r=2)])
        k.turned.pop("brake", None)
    k.lathe("brake_core", [(301, 4.5), (329, 4.5), (329, 3.9), (303, 3.9), (303, 0)], "black", U, 0, N, (24, 10))
    # guard rails behind the breech, with a tray for the shell
    for s in (-1, 1):
        F.tube(k, f"guard{s}", [(-22, U - 6, s * 18), (-90, U - 6, s * 18), (-94, U - 9, s * 18), (-94, U - 20, s * 18), (-30, U - 16, s * 14)], 1.3, "paint", N, (10, 5), up=(0, 0, 1))
    k.sweep("tray", [(-64, U - 7.6, 0), (-92, U - 7.6, 0)], [(-9, 2.8), (-6, -1.2), (6, -1.2), (9, 2.8), (8, 3.2), (5.6, 0), (-5.6, 0), (-8, 3.2)], "steel", N)
    k.box("tray_bar", -92, -88, U - 11.5, U - 8, 18.5, "paint", N, ch=0.5)
    # sight: reaches over the left cheek to the window
    k.prism("sight_arm", [(-14, U + 6), (-6, U + 6), (-6, U + 21), (-14, U + 21)], 2.0, "metal", N, left=17.5, ch=0.5)
    k.box("sight_bridge", -14, -6, U + 16.5, U + 20.5, 12.5, "metal", N, left=30, ch=0.6)
    k.lathe("scope", [(-26, 0), (-26, 3.4), (-18, 3.4), (-17, 2.7), (8, 2.7), (10, 3.6), (22, 3.6), (22, 3.0), (20.6, 3.0), (20.6, 0)], "metal", U + 20, 44, N, (28, 10))
    k.lathe("scope_lens", [(20.2, 3.0), (21.0, 2.8), (21.3, 0)], "lens", U + 20, 44, N, (24, 10))
    k.lathe("scope_cup", [(-31, 3.0), (-31, 4.0), (-26, 3.2), (-25, 2.8), (-28, 2.4)], "rubber", U + 20, 44, N, (24, 10), closed=True)
    # lamp that tells whose it is: the game lights it
    k.box("lamp_base", -86.5, -73.5, U + 17.5, U + 19.5, 6.2, "metal", N, ch=0.4, r=0.8)
    k.prism("lamp_arm", [(-87, U + 17.6), (-58, U + 13), (-58, U + 19), (-87, U + 19)], 2.2, "metal", N, ch=0.4)
    k.lathe("lamp", [(0, 5.6), (5.0, 5.3), (8.2, 3.4), (9.4, 0)], "lamp", U + 19.4, 0, N, (24, 10), d=UP, at=-80)


def wreck(k):
    """Hit through the shield: a hole in the gunner's half, the barrel burst open near the end, wheels and sight gone."""
    F.drop(k, ("scope", "lamp", "plate_bolt_b", "window_glass", "window2", "traverse_knob", "traverse_rim", "traverse_spoke", "elevate", "brake", "tray", "lever_knob", "extractor_band1"))
    F.split(k, ("barrel",), 7)
    F.split(k, ("plate", "bridge_top"), 0.8)

    def burst(f, u, l):                                             # split into five tongues of uneven length
        t = max(0, f - 238) / 62
        a = math.atan2(u - U, l)
        r = math.hypot(u - U, l)
        a += 0.16 * math.sin(2 * a + 1)
        petal = min(1, 1.35 * abs(math.cos(a * 2.5 + 0.6)) ** 0.7)
        wild = 0.55 + 0.45 * math.sin(a * 1.6 + 2.2)                 # the long ones curl back
        r += t * t * (4 + 20 * wild * petal)
        f -= t * (54 * (1 - petal) + 8 * petal + 30 * wild * wild * max(0, t - 0.55) * petal)
        w = max(0, f - 130) / 170
        return f, U + math.sin(a) * r - 13 * w * w, math.cos(a) * r + 7 * w * w
    F.warp(k, ("barrel",), burst)
    F.hole(k, "plate1", 34, 158, 56, 10.5, 12, 3)
    F.hole(k, "plate-1", 34, 188, -40, 4.0, 12, 1)
    F.hole(k, "extractor", 206, U + 9, 4, 5, 5, 2, (0, 1, 0.3))
    F.hole(k, "breech", -40, U + 10, 13, 6, 6, 5, (0, 0.5, 1))
    F.warp(k, ("plate1", "window"), lambda f, u, l: (f - 0.006 * max(0, l - 38) ** 2 * (0.5 + max(0, u - 150) / 90), u, l))
    F.warp(k, ("plate-1",), lambda f, u, l: (f + 9 * (max(0, u - 170) / 42) ** 2 * max(0, -l - 20) / 50, u, l))
    F.warp(k, ("guard1",), lambda f, u, l: (f, u - 14 * (max(0, -f - 40) / 54) ** 2, l + 10 * (max(0, -f - 40) / 54) ** 2))
    F.warp(k, ("recoil_rod1",), lambda f, u, l: (f, u + 7 * (max(0, -f - 30) / 26) ** 2, l))
    F.shards(k, "tear", (33.6, 158, 56), 10.5, 7.5, (-1, 0, 0), "turn", w=0.5, seed=1)
    F.shards(k, "tear_r", (30, 188, -40), 4.2, 3.0, (-1, 0, 0), "turn", w=0.4, n=5, seed=3)
    # what is left of the wheels and the sight
    F.tube(k, "rim_left", [(-38 - 5 * i / 9, 137 + (11.5 + 3 * math.sin(i * 0.5)) * math.sin(3.4 + 0.26 * i), 37 + (11.5 + 2 * math.sin(i * 0.4)) * math.cos(3.4 + 0.26 * i)) for i in range(10)], 1.2, "metal", "turn", (10, 6))
    F.tube(k, "spoke_left", [(-38, 137, 37), (-39, 131, 36), (-40.5, 125.5, 33.5)], 0.8, "metal", "turn", (8, 4))
    k.lathe("elevate_stub", [(-14, 1.5), (2.4, 1.5), (3, 0)], "steel", 137, 52, "turn", (16, 6), d=(0, 0, 1), at=-14)
    F.tube(k, "spoke_stub", [(-14, 137, 52), (-13, 142, 52.6), (-10, 145.5, 54)], 0.8, "metal", "turn", (8, 4))
    F.split(k, ("sight_bridge",), 3)
    F.warp(k, ("sight_bridge",), lambda f, u, l: (f - 0.010 * max(0, l - 22) ** 2, u - 0.030 * max(0, l - 22) ** 2, l - 0.02 * max(0, l - 30) ** 2))
