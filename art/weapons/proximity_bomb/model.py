"""Proximity bomb: a flat round case on three feet, with a sensor eye and a small lamp. Millimetres; the origin is on the
ground under its middle, up points away from what it lies on. Made with kit.py."""
import math

from kit import curve

UP = (0, 1, 0)


def build(k):
    k.lathe("case", [(14, 0), (14, 112), (18, 122), (30, 125), (44, 125), (50, 121), (58, 104), (62, 62), (62, 0)], "olive", 0, 0, segs=(96, 28), d=UP)
    k.lathe("band", [(28, 124), (28, 129), (31, 130.5), (39, 130.5), (42, 129), (42, 124)], "rubber", 0, 0, segs=(96, 28), d=UP)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        c, s = math.cos(a), math.sin(a)
        k.sweep(f"rib{i}", [(c * 56, 63.5, s * 56), (c * 98, 59.5, s * 98), (c * 116, 53, s * 116)], [(-4, -3), (4, -3), (3, 3), (-3, 3)], "olive", ch=0.8)
    for i in range(3):
        a = 2 * math.pi * i / 3
        c, s = math.cos(a), math.sin(a)
        k.sweep(f"leg{i}", [(c * 104, 26, s * 104), (c * 134, 24, s * 134), (c * 158, 5, s * 158)], [(-7, -2.5), (7, -2.5), (7, 2.5), (-7, 2.5)], "steel", ch=0.8)
        k.lathe(f"pad{i}", [(0, 0), (0, 12), (3, 13), (6, 10), (6, 0)], "rubber", 0, s * 158, segs=(24, 8), d=UP, at=c * 158)
    # sensor: a turret with a dark window all round
    k.lathe("sensor_foot", [(60, 0), (60, 50), (66, 48), (68, 42), (68, 0)], "black_plastic", 0, 0, segs=(64, 20), d=UP)
    k.lathe("sensor_glass", [(67, 0), (67, 33), (75, 31), (75, 0)], "lens", 0, 0, segs=(64, 20), d=UP)
    k.lathe("sensor_cap", [(74.6, 0), (74.6, 33), (77, 33), (80, 28), (81, 0)], "olive", 0, 0, segs=(64, 20), d=UP)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.box(f"cage{i}", math.cos(a) * 33 - 1.8, math.cos(a) * 33 + 1.8, 66, 76, 1.8, "black_plastic", left=math.sin(a) * 33, ch=0.4)
    # lamp, arming switch, carrying loop
    k.lathe("lamp_rim", [(56, 0), (56, 9), (65, 8.6), (65, 6), (63, 6)], "steel", 0, 72, segs=(28, 10), d=UP, at=28)
    k.lathe("lamp", [(62, 5.8), (66, 5.2), (68.6, 2.8), (69, 0)], "lamp", 0, 72, segs=(20, 8), d=UP, at=28)
    k.lathe("switch_plate", [(56, 0), (56, 13), (63.5, 12.4), (63.5, 0)], "steel", 0, -72, segs=(28, 10), d=UP, at=28)
    k.box("switch", 17, 39, 63, 69, 3.2, "red", left=-72, ch=1.0, r=2.4)
    k.sweep("loop", curve([(-122, 36, -26), (-140, 35, -24), (-152, 33, -10), (-152, 33, 10), (-140, 35, 24), (-122, 36, 26)], k.seg(5, 2)), k.ring(3.0, (12, 6)), "steel", smooth=60)
    if k.hi:
        for i in [n for n in range(12) if n != 6]:                                            # the printing takes one place
            a = 2 * math.pi * i / 12
            k.lathe(f"screw{i}", [(58, 3.2), (60.6, 3.2), (61.2, 2.6), (61.2, 0)], "steel", 0, math.sin(a) * 88, segs=(14, 6), d=UP, at=math.cos(a) * 88)
        k.top_text("KEEP 5 M", -84, 0, 61.2, 6.5)
