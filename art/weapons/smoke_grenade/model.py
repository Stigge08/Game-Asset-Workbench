"""Smoke grenade: a tall pale can with a yellow band and vents in its top. Millimetres; the origin is the middle of the
closed hand, up along the can, the lever lies in front. Made with kit.py."""
import math

UP = (0, 1, 0)


def build(k):
    k.lathe("can", [(-68, 0), (-68, 23), (-66, 25.4), (-63, 25.8), (-62, 25), (32, 25), (33, 25.8), (36, 25.4), (38, 23), (38, 0)], "pale", 0, 0, segs=(64, 24), d=UP)
    k.lathe("band", [(-14, 0), (-14, 25.35), (14, 25.35), (14, 0)], "yellow", 0, 0, segs=(64, 24), d=UP)
    k.lathe("band_low", [(-50, 0), (-50, 25.3), (-44, 25.3), (-44, 0)], "yellow", 0, 0, segs=(64, 24), d=UP)
    if k.hi:                                                                 # vents in the top
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            k.lathe(f"vent{i}", [(37, 0), (37, 3.6), (38.3, 3.6), (38.3, 0)], "black", 0, 18 * math.sin(a), segs=(18, 6), d=UP, at=18 * math.cos(a))
    # fuse: neck, head, lever over the shoulder and down the front, ring on its pin
    k.lathe("neck", [(37, 0), (37, 13), (41, 13), (43, 10.5), (52, 10.5), (52, 0)], "metal", 0, 0, segs=(32, 14), d=UP)
    k.box("head", -9, 12, 50, 64, 8, "metal", ch=1.6, r=2)
    k.sweep("lever", [(-7, 65, 0), (11, 65.4, 0), (20, 62, 0), (27.5, 52, 0), (29, 38, 0), (29, -4, 0), (31.5, -22, 0)], [(-6.5, -0.9), (6.5, -0.9), (6.5, 0.9), (-6.5, 0.9)], "metal", up=(1, 0.5, 0), smooth=40)
    k.lathe("pin", [(-12, 0), (-12, 1.5), (12, 1.5), (12, 0)], "steel", 58, 0, segs=(12, 6), d=(0, 0, 1), at=4)
    n = k.seg(28, 12)
    k.sweep("ring", [(4 + 12 * math.cos(2 * math.pi * i / n), 46.5 + 12 * math.sin(2 * math.pi * i / n), 13.4) for i in range(n)], k.ring(1.3, (10, 5)), "steel", closed=True, up=(0, 0, 1), smooth=60)
    for turn in (62, 180, -62):                                              # the word three times round the can, laid on its curve
        t = k.text("SMOKE", 0, 0, 1, 0, 6.5, "ink_dark")
        for v in t.data.vertices if t else ():
            a, r = math.radians(turn) + v.co.y / 0.0254, 0.02545 + v.co.x      # a: from the lever, + to the left
            v.co.y, v.co.x = -r * math.cos(a), r * math.sin(a)
