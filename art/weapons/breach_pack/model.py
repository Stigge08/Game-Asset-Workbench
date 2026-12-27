"""Breach pack: three blocks of explosive in canvas on a sticky sheet, with a fuse box. Millimetres; the origin is the
middle of its back, up points out from the wall, forward up along it. Made with kit.py."""
import math

from kit import curve

UP = (0, 1, 0)


def build(k):
    k.box("sheet", -185, 185, 0.6, 9, 135, "rubber", ch=2.5, r=16)
    k.box("foam", -178, 178, 0, 4, 128, "foam", ch=0.8, r=12)
    for i, l in enumerate((-84, 0, 84)):
        b = k.box(f"block{i}", -164, 164, 8, 60, 38.5, "canvas", left=l, ch=9, r=9, segs=4)
        for v in b.data.vertices:                                       # filled canvas: a little fuller in the middle
            f, u = -v.co.y * 1000, v.co.z * 1000
            v.co.z += 0.0035 * max(0, 1 - (f / 170) ** 2) * (u > 40) * max(0, 1 - ((v.co.x * 1000 - l) / 40) ** 2)
        k.box(f"label{i}", -58, 58, 61.0, 64.6, 24, "sand", left=l, ch=0.6, r=4) if i != 1 else None
        for s in (-1, 1):                                               # folded ends
            k.box(f"fold{i}{s}", s * 159 - 6, s * 159 + 6, 20, 52, 30, "canvas", left=l, ch=3, r=3)
    for i, f in enumerate((-108, 108)):
        path = curve([(f, 7, -131), (f, 34, -129), (f, 56, -118), (f, 64.5, -90), (f, 65.5, -45), (f, 65.2, 0), (f, 65.5, 45), (f, 64.5, 90), (f, 56, 118), (f, 34, 129), (f, 7, 131)], k.seg(5, 2))
        k.sweep(f"strap{i}", path, [(-1.3, -16), (1.3, -16), (1.3, 16), (-1.3, 16)], "strap", up=(1, 0, 0), smooth=40)
        k.box(f"buckle{i}", f - 21, f + 21, 63, 70, 16, "steel", left=84, ch=1.6, r=4)
        k.box(f"buckle_bar{i}", f - 15, f + 15, 69, 71.6, 3, "strap", left=84, ch=0.8)
    # carrying loop at the top
    k.sweep("loop", curve([(180, 8, -34), (204, 13, -32), (220, 16, -14), (220, 16, 14), (204, 13, 32), (180, 8, 34)], k.seg(6, 3)), [(-13, -1.4), (13, -1.4), (13, 1.4), (-13, 1.4)], "strap", smooth=40)
    # fuse box: arming key, lamp, aerial, two wires to the outer blocks
    k.box("fuse_box", -58, 58, 58, 84, 45, "black_plastic", ch=3, r=9, segs=3)
    k.box("fuse_lid", -52, 22, 83, 86.6, 39, "olive", ch=1.2, r=7)
    k.lathe("key_ring", [(83, 0), (83, 12), (87, 12), (88, 11), (88, 0)], "steel", 0, -20, segs=(28, 12), d=UP, at=39)
    k.box("key", 28, 50, 87, 92.5, 2.4, "red", left=-20, ch=0.8, r=2)
    k.lathe("lamp_rim", [(83, 0), (83, 8), (87, 8), (87, 5.6), (85.6, 5.6)], "steel", 0, 26, segs=(24, 10), d=UP, at=39)
    k.lathe("lamp", [(85, 5.4), (87.5, 5.0), (89.6, 2.6), (90, 0)], "lamp", 0, 26, segs=(20, 8), d=UP, at=39)
    for i, (f, l) in enumerate(((-46, -33), (-46, 33), (50, -39), (50, 39))):
        if k.hi:
            k.lathe(f"screw{i}", [(83.4, 3.4), (87.4, 3.4), (87.9, 2.8), (87.9, 0)], "steel", 0, l, segs=(16, 6), d=UP, at=f)
    for s, m in ((-1, "red"), (1, "sand")):
        k.sweep(f"wire{s}", curve([(-52, 74, s * 20), (-70, 72, s * 26), (-88, 71, s * 44), (-82, 72, s * 66), (-66, 70, s * 80), (-62, 62, s * 84)], k.seg(5, 3)), k.ring(2.0, (10, 5)), m, smooth=60)
        k.lathe(f"cap{s}", [(56, 5.5), (66, 5.5), (69, 3.4), (69, 0)], "steel", 0, s * 84, segs=(20, 8), d=UP, at=-62)
    k.sweep("aerial", [(54, 78, 36), (84, 80, 38), (150, 72, 40)], k.ring(1.6, (8, 5)), "black_plastic", smooth=60)
    if k.hi:
        k.top_text("THIS SIDE OUT", -15, 0, 86.7, 6.2)
        k.top_text("2.5 KG", 0, 84, 64.7, 9, "ink_dark")
        k.top_text("2.5 KG", 0, -84, 64.7, 9, "ink_dark")
