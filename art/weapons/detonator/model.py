"""Detonator of the breach packs: a hand grip with a squeeze lever, a guarded button and an aerial. Millimetres from the
grip (the middle of the closed hand). Made with kit.py."""
import math

from kit import curve, fillet

UP = (0, 1, 0)


def build(k):
    k.loft("grip_body", [(-66, -19, 17, 13.5), (-60, -21, 19, 15.5), (-48, -20.5, 16, 15.6), (-36, -20, 19, 15.8), (-24, -19.5, 16, 15.6), (-12, -19, 19, 15.8), (0, -19, 16, 15.6), (12, -19.5, 19, 16), (24, -20, 17, 16), (40, -22, 20, 17), (46, -21, 19, 16)], "black_plastic")
    k.prism("head", [(-18, 40, 5), (32, 40, 5), (38, 52, 5), (38, 78, 6), (22, 86, 5), (-14, 86, 6), (-20, 78, 5)], 21, "olive", ch=3.0, segs=3)
    seam = fillet([(-19.8, -20.8, 4), (37.8, -20.8, 4), (37.8, 20.8, 4), (-19.8, 20.8, 4)], k.seg(6, 2))
    k.sweep("head_seam", [(f, 59.5, l) for f, l in seam], [(-1.1, -1.3), (1.1, -1.3), (1.1, 1.3), (-1.1, 1.3)], "black_plastic", closed=True, smooth=50)     # a lip all round
    # squeeze lever in front of the fingers
    k.sweep("lever", curve([(34, 56, 0), (41, 44, 0), (38, 20, 0), (30, -8, 0), (22, -38, 0), (19, -52, 0)], k.seg(6, 3)), [(-8, -2.0), (8, -2.0), (8, 2.0), (-8, 2.0)], "steel", up=(1, 0, 0), ch=0.7)
    k.lathe("lever_pin", [(-22.4, 0), (-22.4, 3.2), (22.4, 3.2), (22.4, 0)], "steel", 53, 0, segs=(20, 8), d=(0, 0, 1), at=32)
    # button under its guard, on the sloped back edge where the thumb rests
    k.lathe("button_well", [(84, 0), (84, 10.5), (89, 10.5), (89, 8), (87, 8)], "black_plastic", 0, 0, segs=(32, 14), d=UP, at=-4)
    k.lathe("button", [(86, 7.4), (90.6, 7.4), (92, 6), (92.4, 0)], "red", 0, 0, segs=(28, 12), d=UP, at=-4)
    for s in (-1, 1):
        k.prism(f"guard_side{s}", [(-20, 84, 1), (12, 84, 1), (12, 97, 4), (-14, 99, 4)], 1.1, "steel", left=s * 13, ch=0.4)
    k.prism("guard_top", [(9, 86, 0.6), (12, 86, 0.6), (12, 97.5, 1.5), (9, 97.5, 1.5)], 13.6, "steel", ch=0.4)
    # lamp and key switch
    k.lathe("lamp_rim", [(84, 0), (84, 5.4), (87.4, 5.4), (87.4, 3.7)], "steel", 0, 9, segs=(20, 10), d=UP, at=24)
    k.lathe("lamp", [(85, 3.6), (88.6, 3.2), (90, 0)], "lamp", 0, 9, segs=(18, 8), d=UP, at=24)
    k.lathe("key_plate", [(20, 0), (20, 7.5), (23, 7), (23, 0)], "steel", 72, 0, segs=(24, 10), d=(0, 0, 1), at=23)
    k.box("key", 20.6, 25.4, 67, 77, 3, "steel", left=25, ch=0.6, r=1.5)
    # aerial: sprung foot and a thin whip, folded a little back
    k.lathe("aerial_foot", [(0, 5), (12, 4.6), (14, 3.2), (26, 2.8), (26, 0)], "black_plastic", 84, -13, segs=(20, 8), d=UP, at=20)
    k.sweep("aerial", [(20, 108, -13), (17, 160, -13.5), (12, 214, -14)], k.ring(1.5, (10, 5)), "black_plastic", smooth=60)
    k.lathe("aerial_tip", [(0, 0), (0, 2.6), (6, 2.6), (7, 0)], "rubber", 212, -14, segs=(14, 6), d=(-0.09, 1, 0), at=12)
    k.box("lanyard_eye", -25, -18, -66.5, -59, 3.6, "steel", ch=0.8, r=1.6)
    n = k.seg(24, 10)
    k.sweep("lanyard_loop", [(-22 + 9.5 * math.cos(2 * math.pi * i / n), -72 + 9.5 * math.sin(2 * math.pi * i / n), 0) for i in range(n)], k.ring(1.8, (10, 5)), "steel", closed=True, up=(0, 0, 1), smooth=60)
    if k.hi:
        for i in range(7):
            h = -48 + i * 11
            f = h * math.sin(math.radians(18))
            for s in (-1, 1):
                k.box(f"rib{i}{s}", f - 10, f + 10, h * 0.95 - 1.4, h * 0.95 + 1.4, 1.3, "rubber", left=s * 15.4, ch=0.5, r=1.2)
        k.text("ARM", 1, 71, 1, 21, 5.5)
        k.text("CHECK LINE", 9, 71, -1, 21, 5)
