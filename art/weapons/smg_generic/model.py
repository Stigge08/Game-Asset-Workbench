"""Medic's compact automatic: the parts of weapon.smg_generic, in millimetres from the grip node (kit.py, parts.py)."""
import math

import parts as S
from kit import curve

B = S.BORE


def build(k):
    body(k)
    S.grip(k, "olive")
    S.trigger(k, square=True, mat="olive")
    S.selector(k, 17.6)
    S.catches(k, 17.6, 66)
    S.box_magazine(k, 48, -128, 47, 11.5, "smoke", 7, 0.09, across=True)
    front(k)
    stock(k)
    S.rail(k, 40, 170, 118)
    S.window_sight(k, 72, 130, 130.6)


def body(k):
    up = k.sweep("upper", [(-50, 97, 0), (190, 97, 0)], [(-17, -21), (17, -21), (17, 12), (10, 22), (-10, 22), (-17, 12)], "metal", ch=2.0)
    k.cut(up, [S.port(k, 74, 124, 84, 103, 17)])
    lo = k.prism("lower", [(-52, 60, 7), (-30, 47, 8), (62, 46, 3), (192, 46, 6), (196, 58, 5), (196, 80, 2), (-52, 80, 2)], 17.6, "olive", ch=2.6, segs=3, n=8)
    if k.hi:                                                                # shallow panels moulded into the sides
        for s in (-1, 1):
            k.cut(lo, [k.prism("c", [(148, 53, 3), (186, 53, 3), (186, 73, 3), (148, 73, 3)], 1.0, None, left=s * 17.6),
                       k.prism("c", [(-46, 64, 2), (-14, 56, 2), (-14, 73, 2), (-46, 73, 2)], 1.0, None, left=s * 17.6)])
        for s in (-1, 1):
            for i in range(4):
                k.box(f"lower_line{s}{i}", 152 + i * 8, 156 + i * 8, 56, 70, 0.8, "olive", left=s * 16.8, ch=0.4)
    w = k.prism("magwell", [(78, 26, 3), (144, 23, 3), (147, 60), (76, 60)], 18.4, "olive", ch=2.0, segs=3)
    k.cut(w, [k.prism("c", [(85, 10), (138, 10), (134, 44), (83, 44)], 12.6, None)])
    for s in (-1, 1):
        for i, (f, u) in enumerate(((-38, 68), (70, 66), (182, 63))):
            k.pin(f"pin{i}{s}", f, u, s, 3.2, 17.6, 1.2)
    # Charging handle on the left, in a slot along the upper.
    k.box("slot_dark", 20, 176, 100.5, 105.5, 0.6, "black", left=16.8, r=2)
    k.lathe("ch_knob", [(-3, 3.0), (6, 3.0), (7, 5.2), (22, 6.4), (24, 5.4)], "steel", 103, 17, "charging_handle", (28, 14), d=(0, 0, 1), at=166, smooth=30)
    k.prism("rear_cap", [(-58, 62, 5), (-48, 58, 3), (-48, 117, 3), (-58, 112, 5)], 17.0, "metal", ch=2.0, segs=3)
    k.text("9 GN", 40, 88, -1, 17.0, 5.0)
    k.text("CS-30", 40, 90, 1, 17.0, 5.0)


def front(k):
    # Moulded fore-end, waisted for the hand, with a stop ahead of it.
    fe = k.sweep("fore_end", curve([(190, 88, 0), (225, 88, 0), (268, 88, 0), (320, 90, 0)], k.seg(6, 2)),
                 lambda t: [(x * (1.0 if t < 0.05 else 1.06 - 0.12 * t), y * (1 - 0.16 * t)) for x, y in ((-13, -24), (13, -24), (21, -14), (21, 14), (13, 25), (-13, 25), (-21, 14), (-21, -14))],
                 "olive", ch=2.2, smooth=36)
    c = []
    for s in (-1, 1):
        for i in range(4):
            f = 208 + i * 26
            c.append(k.prism("c", [(f, 92, 3), (f + 15, 92, 3), (f + 19, 103, 3), (f + 4, 103, 3)], 5, None, left=s * 21))
    k.cut(fe, c)
    k.prism("hand_stop", [(292, 74), (314, 74), (312, 46, 4), (304, 44, 4)], 9, "olive", ch=2.0, segs=3)
    if k.hi:
        for i in range(8):
            f = 206 + i * 10
            u = 64 + 3.84 * (f - 190) / 130                                 # the underside rises a little forward
            k.box(f"fore_rib{i}", f, f + 5, u - 2, u + 3, 11, "olive", ch=0.8)
    k.lathe("nose_ring", [(314, 14), (320.6, 14), (320.6, 19.2), (321.4, 20), (327, 20), (330, 16), (330, 8)], "metal", B, segs=(56, 26), smooth=25)
    k.lathe("barrel", [(320, 8.4), (348, 8.4)], "metal", B, segs=(40, 20))
    S.brake(k, 344, 392, 12.5, 6)


def stock(k):
    # Wire stock: two rods on top, a bent strut below, and a curved shoulder plate.
    for s in (-1, 1):
        k.sweep(f"stock_rod{s}", [(-54, 104, s * 10), (-150, 104, s * 10), (-288, 104, s * 10)], k.ring(4.4, (18, 8)), "metal", smooth=50)
        k.lathe(f"rod_collar{s}", [(-66, 5.2), (-65, 6.6), (-54, 6.6)], "steel", 104, s * 10, segs=(28, 12))
    k.box("stock_latch", -60, -50, 84, 95, 20.0, "steel", ch=1.4, r=3)
    for s in (-1, 1):
        k.lathe(f"plate_collar{s}", [(-287, 6.4), (-277, 6.4), (-276, 5.2)], "metal", 104, s * 10, segs=(28, 12))
    p = curve([(-54, 72, 0), (-120, 72, 0), (-205, 66, 0), (-268, 26, 0), (-288, 18, 0)], k.seg(14, 10))
    k.sweep("stock_strut", p, k.ring(5.0, (18, 8)), "metal", smooth=50)
    k.lathe("strut_collar", [(-66, 6.2), (-65, 7.6), (-54, 7.6)], "steel", 72, segs=(28, 12))
    k.box("cheek_piece", -236, -120, 105, 114, 15.5, "olive", ch=3.6, r=3, segs=3)
    if k.hi:
        for i in range(6):
            k.box(f"cheek_rib{i}", -226 + i * 17, -220 + i * 17, 112, 115, 12, "olive", ch=0.8)
    pl = k.prism("butt_plate", [(-296, 8, 4), (-284, 6, 3), (-280, 60, 30), (-284, 116, 3), (-296, 117, 4), (-292, 62, 40)], 17.0, "metal", ch=1.6, segs=3)
    k.cut(pl, [k.box("c", -310, -270, 40, 84, 8, None, r=0)])
    k.prism("butt_pad", [(-301, 6, 3), (-294, 5, 2), (-290.5, 62, 40), (-294, 119, 2), (-301, 118, 3), (-297, 62, 40)], 17.4, "rubber", ch=1.6)
