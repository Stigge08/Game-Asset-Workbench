"""Support machine gun: the parts of weapon.lmg_generic, in millimetres from the grip node (kit.py, parts.py)."""
import math

import parts as S
from kit import curve

B = S.BORE


def build(k):
    receiver(k)
    S.grip(k)
    S.trigger(k)
    S.selector(k, 19, marks=("SAFE", "", "FIRE") if k.hi else ())
    ammo(k)
    front(k)
    bipod(k)
    stock(k)
    S.rail(k, 24, 160, 130)
    S.tube_scope(k, 32, 160, 16.5, 21.5, 19.5, 92, (76, 108), 142.6)


def receiver(k):
    lo = k.prism("receiver", [(-54, 62, 8), (-34, 47, 8), (64, 45, 3), (198, 45, 3), (198, 104, 2), (-54, 104, 2)], 19, "metal", ch=2.0, segs=3)
    if k.hi:
        for s in (-1, 1):                                                   # pressed ribs along the sides
            k.cut(lo, [k.prism("c", [(-44, 74, 4), (14, 74, 4), (14, 82, 4), (-44, 82, 4)], 1.2, None, left=s * 19)])
    k.cut(lo, [S.port(k, 88, 150, 58, 78, 19)])
    k.cut(lo, [k.box("c", 82, 162, 89, 106, 23, None, left=21)])             # where the belt goes in, under the cover
    # Feed cover: a raised lid, hinged in front, latched at the back.
    k.sweep("feed_cover", [(-26, 116, 0), (182, 116, 0)], [(-20.5, -12), (20.5, -12), (20.5, 5), (13, 14.5), (-13, 14.5), (-20.5, 5)], "metal", ch=2.2)
    for i in range(k.seg(3, 0)):
        for s in (-1, 1):
            k.box(f"cover_rib{i}{s}", -14 + i * 12, -8 + i * 12, 107, 119, 1.4, "metal", left=s * 20.4, ch=0.8, r=1.5)
    k.lathe("cover_hinge", [(-21, 0), (-21, 5.2), (21, 5.2), (21, 0)], "steel", 116, 0, segs=(28, 14), d=(0, 0, 1), at=187)
    for s in (-1, 1):
        k.box(f"hinge_ear{s}", 180, 196, 98, 124, 3.0, "metal", left=s * 15, r=5, ch=0.8)
    k.prism("cover_latch", [(-40, 106, 2), (-22, 106, 2), (-22, 121, 3), (-34, 118, 4)], 12, "steel", ch=1.4)
    # Feed tray: the belt goes in on the left.
    k.prism("feed_tray", [(80, 84, 2), (164, 84, 2), (164, 89.5, 1), (80, 89.5, 1)], 10, "metal", left=22, ch=0.9)
    for i, f in enumerate((80, 161)):
        k.box(f"tray_cheek{i}", f, f + 3, 84, 104, 6.5, "metal", left=24.5, ch=0.8, r=2)
    k.box("box_bracket", 70, 192, 39.5, 47, 15, "metal", ch=1.4, r=2)
    k.box("box_hook", 184, 194, 28, 46, 8, "metal", ch=1.4, r=2)
    # Cocking handle on the right, in its slot.
    k.box("slot_dark", 0, 172, 88, 94, 0.6, "black", left=-18.8, r=2.5)
    k.lathe("ch_stem", [(-3, 4), (12, 4)], "steel", 91, -18, "charging_handle", (24, 12), d=(0, 0, -1), at=160)
    k.lathe("ch_knob", [(9, 5.0), (11, 7.4), (30, 7.0), (33, 5.4)], "polymer", 91, -18, "charging_handle", (28, 14), d=(0, 0, -1), at=160, smooth=30)
    k.prism("end_plate", [(-64, 60, 6), (-52, 55, 3), (-52, 112, 3), (-64, 108, 6)], 18.0, "metal", ch=2.0, segs=3)
    for s in (-1, 1):
        for i, (f, u) in enumerate(((-40, 64), (74, 52), (188, 54), (188, 92), (-40, 94))):
            k.pin(f"pin{i}{s}", f, u, s, 3.4, 19, 1.3)
        for i in range(k.seg(4, 0)):
            k.lathe(f"rivet{i}{s}", [(-1, 2.6), (0.8, 2.6), (1.5, 1.4)], "metal", 98, s * 19, segs=(14, 8), d=(0, 0, s), at=-20 + i * 26)
    k.text("7 GN", 40, 78, -1, 19, 5)
    k.text("MG-100", 30, 91, 1, 19, 5)


def ammo(k):
    # Box of 100 on the magazine node, a little to the left, with the belt climbing to the tray.
    L = 9
    b = k.prism("mag_box", [(74, 38, 3), (188, 38, 3), (190, -78, 9), (180, -90, 9), (84, -90, 9), (74, -78, 9)], 35, "drab", "magazine", ch=3.0, left=L, segs=3)
    if k.hi:
        for s in (-1, 1):
            k.cut(b, [k.prism("c", [(86, -74, 5), (178, -74, 5), (178, 20, 5), (86, 20, 5)], 1.8, None, left=L + s * 35)])
            for i in range(3):
                k.prism(f"mag_rib{s}{i}", [(96 + i * 26, -66, 3), (106 + i * 26, -66, 3), (106 + i * 26, 12, 3), (96 + i * 26, 12, 3)], 2.6, "drab", "magazine", left=L + s * 33.4, ch=1.2)
    k.box("mag_lid", 70, 192, 28, 39, 37, "drab", "magazine", left=L, ch=2.0, r=3)
    for i, (f0, f1, half, l) in enumerate(((82, 162, 1.1, 31.0), (82, 162, 1.1, 44.2), (82, 84.2, 7.7, 37.6), (159.8, 162, 7.7, 37.6))):
        k.box(f"mag_slot_lip{i}", f0, f1, 38, 41, half, "drab", "magazine", left=l, ch=0.6)
    k.box("mag_slot", 83, 161, 38, 39.4, 6.0, "black", "magazine", left=37.6)
    k.prism("mag_latch", [(66, 4, 2), (72, 4, 2), (72, 34, 2), (66, 30, 2)], 9, "steel", "magazine", left=L, ch=1.0)
    k.prism("mag_handle", [(92, -86), (170, -86), (164, -92.6, 3), (98, -92.6, 3)], 10, "rubber", "magazine", left=L, ch=1.0)
    k.text("100", 132, -26, 1, L + 36.2, 15, node="magazine")
    path = curve([(122, 41.5, 37.6), (122, 54, 43), (122, 72, 43.5), (122, 88, 37.5), (122, 95.5, 27), (122, 96.4, 15), (122, 96.4, 3)], 12)
    n, run = 9, [0.0]
    for a, b in zip(path, path[1:]):
        run.append(run[-1] + math.dist(a, b))

    def belt(i):                                                            # even pitch along the belt
        s = run[-1] * i / (n - 1)
        j = min(next((x for x in range(len(run) - 1) if run[x + 1] >= s), len(run) - 2), len(run) - 2)
        w = (s - run[j]) / max(run[j + 1] - run[j], 1e-9)
        return [a + (b - a) * w for a, b in zip(path[j], path[j + 1])]
    for i in range(n):                                                      # cartridges lie fore and aft, linked side by side
        _, u, l = belt(i)
        if i:                                                               # the tab that joins it to the round before
            _, u0, l0 = belt(i - 1)
            q = math.hypot(u - u0, l - l0)
            nu, nl = -(l - l0) / q * 5.0, (u - u0) / q * 5.0                # outward
            k.sweep(f"mag_tab{i}", [(110, u0 + nu, l0 + nl), (110, u + nu, l + nl)], [(-0.8, -4), (0.8, -4), (0.8, 4), (-0.8, 4)], "metal", "magazine", up=(1, 0, 0))
        k.lathe(f"mag_round{i}", [(-34, 0), (-34, 4.4), (-33, 5.0), (8, 5.0), (12, 3.4), (16, 3.3)] if k.hi else [(-34, 0), (-34, 5), (8.5, 5), (12, 3.4), (16, 3.3)],
                "brass", u, l, "magazine", (24, 12), at=122, smooth=40)
        k.lathe(f"mag_bullet{i}", [(14, 3.1), (17, 3.0), (24, 2.2), (30, 1.0), (32.5, 0)] if k.hi else [(14, 3.1), (17, 3.0), (25, 2.1), (32.5, 0)], "copper", u, l, "magazine", (24, 10), at=122, smooth=60)
        for j, f in enumerate((100, 113)):                                  # two loops round each case; they meet the next round's
            k.lathe(f"mag_link{i}{j}", [(f, 4.8), (f, 6.0), (f + 7, 6.0), (f + 7, 4.8)], "metal", u, l, "magazine", (24, 12))


def front(k):
    # Lower fore-end for the hand, with the gas tube above it and a slotted shield over the barrel.
    fe = k.sweep("fore_end", [(196, 84, 0), (300, 84, 0), (410, 84, 0), (424, 85, 0)], lambda t: [(x * (1 if t < 0.9 else 0.92), y * (1 if t < 0.9 else 0.9)) for x, y in
                 ((-13, -18.5), (13, -18.5), (23, -9), (23, 10), (19, 17), (-19, 17), (-23, 10), (-23, -9))], "polymer", ch=2.0)
    if k.hi:
        k.cut(fe, [k.prism("c", [(214 + i * 24, 80, 2.4), (228 + i * 24, 80, 2.4), (228 + i * 24, 86, 2.4), (214 + i * 24, 86, 2.4)], 1.4, None, left=s * 23) for s in (-1, 1) for i in range(8)])
        for i in range(16):
            k.box(f"fore_rib{i}", 208 + i * 12, 213 + i * 12, 63.6, 66.4, 11, "polymer", ch=0.8)
    sh = k.lathe("barrel_shield", [(196, 19), (198, 20.5), (424, 20.5), (426, 19)], "metal", B + 6, segs=(56, 22), smooth=30)
    c = []
    for i in range(8):
        f = 236 + i * 23
        for s in (-1, 0, 1) if k.hi else (-1, 1):
            a = math.radians(90 + s * 46)
            c.append(k.sweep("c", [(f, B + 6 + 12 * math.sin(a), 12 * math.cos(a)), (f, B + 6 + 30 * math.sin(a), 30 * math.cos(a))],
                             [(x, y) for x, y in ((-3, -7), (3, -7), (4, -5), (4, 5), (3, 7), (-3, 7), (-4, 5), (-4, -5))], None, up=(1, 0, 0)))
    k.cut(sh, c)
    k.lathe("shield_dark", [(200, 15), (424, 15)], "black", B + 5, segs=(32, 12))
    # Heavy barrel with its gas block, front sight and brake.
    prof = [(418, 12.0), (470, 12.0), (472, 14.8), (500, 14.8), (502, 12.0)]
    b = k.lathe("barrel", [*prof, (622, 12.0), (626, 9.8), (652, 9.8)], "metal", B, segs=(48, 20), smooth=25)
    if k.hi:                                                                # long flutes, rounded at both ends
        k.cut(b, [k.sweep("c", [(508, B + 16 * math.sin(a), 16 * math.cos(a)), (526, B + 12.8 * math.sin(a), 12.8 * math.cos(a)), (600, B + 12.8 * math.sin(a), 12.8 * math.cos(a)),
                                (618, B + 16 * math.sin(a), 16 * math.cos(a))], k.ring(3.0, (12, 6)), None) for a in (2 * math.pi * (i + 0.5) / 8 for i in range(8))])
    k.lathe("gas_tube", [(420, 6.4), (474, 6.4)], "metal", 114, segs=(24, 12))
    k.prism("gas_block", [(470, 84, 2), (502, 84, 2), (502, 112, 3), (496, 122, 3), (470, 122, 3)], 10, "metal", ch=1.6)
    k.lathe("gas_knob", [(500, 6), (508, 6), (509, 5)], "steel", 114, segs=(24, 12))
    k.prism("sight_post_base", [(472, 121, 1), (498, 121, 1), (490, 140, 2), (480, 140, 2)], 6, "metal", ch=1.2)
    k.lathe("sight_post", [(138, 2.0), (152, 1.6)], "steel", segs=(12, 7), d=(0, 1, 0), at=485)
    for s in (-1, 1):
        k.prism(f"sight_ear{s}", [(478, 136, 1), (492, 136, 1), (491, 155, 4), (480, 155, 4)], 1.6, "metal", left=s * 6.2, ch=0.7)
    S.brake(k, 648, 700, 15.5, 4, 5.0, side=True)
    # Carrying handle, leaning to the left out of the sight line.
    k.lathe("handle_band", [(206, 20.6), (206, 24), (207, 24.8), (221, 24.8), (222, 24), (222, 20.6)], "metal", B + 6, segs=(56, 24), smooth=25)
    k.sweep("handle_arm", curve([(214, 118, 8), (217, 132, 14), (228, 147, 22), (250, 153, 26)], k.seg(6, 3)), k.ring(4.6, (18, 8)), "metal", smooth=50, up=(0, 0, 1))
    k.lathe("handle_grip", [(244, 0), (244, 8), (247, 10.5), *([(x, r) for i in range(7) for x, r in ((254 + i * 11, 10.5), (256 + i * 11, 9.2), (259 + i * 11, 9.2), (261 + i * 11, 10.5))] if k.hi else []),
                              (338, 10.5), (341, 8), (341, 0)], "polymer", 153, 26, segs=(32, 14), smooth=30)


def bipod(k):
    # Folded forward under the barrel. Turn the node 100 degrees about its left axis to stand it.
    N = "bipod"
    k.lathe("bipod_collar", [(438, 12.2), (438, 17), (439, 18), (457, 18), (458, 17), (458, 12.2)], "metal", B, segs=(48, 22), smooth=25)
    k.prism("bipod_lug", [(440, 62, 3), (456, 62, 3), (456, 78), (440, 78)], 11, "metal", ch=1.4)
    k.lathe("bipod_axle", [(-21, 0), (-21, 5), (21, 5), (21, 0)], "steel", 68, 0, N, (24, 12), d=(0, 0, 1), at=448)
    for s in (-1, 1):
        k.prism(f"bipod_yoke{s}", [(440, 61, 4), (462, 61, 3), (476, 64, 2), (476, 73, 2), (462, 76, 3), (440, 76, 5)], 3.6, "metal", N, left=s * 15.5, ch=1.0)
        k.lathe(f"bipod_leg{s}", [(0, 5.8), (92, 5.8), (94, 7.0), (102, 7.0), (104, 4.6), (176, 4.6)], "metal", 68, s * 15.5, N, (24, 10), d=(1, -0.01, s * 0.035), at=470, smooth=30)
        k.prism(f"bipod_foot{s}", [(640, 60, 4), (664, 58, 3), (668, 63, 2), (664, 73, 3), (640, 71, 4)], 7.5, "rubber", N, left=s * 21.5, ch=1.6)


def stock(k):
    b = k.prism("stock_body", [(-289, 114, 3), (-160, 114, 12), (-62, 106, 4), (-62, 62, 5), (-112, 56, 14), (-178, 20, 14), (-262, -8, 9), (-289, -8, 2)], 19.5, "polymer", ch=7.0, segs=4, n=8,
                taper=lambda f, u: 1.0 if u > 58 else 0.82)
    if k.hi:
        k.cut(b, [k.prism("c", [(-268, 12, 7), (-196, 34, 9), (-150, 62, 9), (-150, 78, 7), (-268, 78, 7)], 1.8, None, left=s * 19) for s in (-1, 1)])
        for s in (-1, 1):
            for i in range(5):
                k.box(f"stock_rib{s}{i}", -258 + i * 20, -249 + i * 20, 40, 70, 1.6, "polymer", left=s * 16.6, ch=0.8, r=2)
    k.box("cheek_piece", -250, -130, 111, 116.5, 14, "rubber", ch=2.2, r=2)
    k.prism("butt_pad", [(-301, -9, 5), (-287, -11, 2), (-287, 117, 2), (-301, 116, 5)], 19.8, "rubber", ch=2.4, segs=3, taper=lambda f, u: 1.0 if u > 50 else 0.86)
    if k.hi:
        k.cut(k.parts[-1], [k.box("c", -304, -299.4, 4 + i * 8, 7 + i * 8, 30, None) for i in range(13)])
    S.sling_ring(k, "sling_loop", -236, -13, 8)
