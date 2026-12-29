"""Proximity bomb: a flat round case on three folding feet, with a sensor eye and a small lamp. Millimetres; the origin is
on the ground under its middle, up points away from what it lies on. Made with kit.py."""
import math

from kit import curve

UP = (0, 1, 0)
RIBS = (0, 45, 135, 225, 315)                                               # degrees; the lamp is at 90, the printing at 180, the switch at 270


def build(k):
    k.lathe("case", [(12, 0), (12, 84), (15, 92), (24, 95), (36, 95), (41, 92), (47, 79), (50, 47), (50, 0)], "olive", 0, 0, segs=(96, 48), d=UP)
    k.lathe("band", [(23, 94), (23, 98), (25.5, 99.5), (33.5, 99.5), (36, 98), (36, 94)], "rubber", 0, 0, segs=(96, 48), d=UP)
    for i, a in enumerate(map(math.radians, RIBS)):
        c, s = math.cos(a), math.sin(a)
        k.sweep(f"rib{i}", [(c * 36, 50.6, s * 36), (c * 76, 48.0, s * 76), (c * 89, 42.6, s * 89)], [(-3.4, -3), (3.4, -3), (2.6, 2.2), (-2.6, 2.2)], "olive", ch=0.7)
    for i in range(3):                                                      # feet: knuckle and pin under the band, leg, pad
        a = 2 * math.pi * i / 3 + math.pi / 6
        c, s = math.cos(a), math.sin(a)
        for t in (-1, 1):
            k.sweep(f"ear{i}{t}", [(c * 78 - s * t * 8, 14, s * 78 + c * t * 8), (c * 101 - s * t * 8, 19, s * 101 + c * t * 8)], [(-1.6, -5), (1.6, -5), (1.6, 4), (-1.6, 4)], "olive", ch=0.5)
        k.lathe(f"knuckle{i}", [(-6, 0), (-6, 5), (6, 5), (6, 0)], "steel", 18, s * 97, segs=(18, 8), d=(-s, 0, c), at=c * 97)
        k.lathe(f"pin{i}", [(-11, 0), (-11, 2.6), (11, 2.6), (11, 0)], "steel", 18, s * 97, segs=(14, 6), d=(-s, 0, c), at=c * 97)
        k.sweep(f"leg{i}", [(c * 97, 18, s * 97), (c * 116, 5, s * 116)], [(-5.4, -1.8), (5.4, -1.8), (5.4, 1.8), (-5.4, 1.8)], "steel", ch=0.6)
        k.lathe(f"pad{i}", [(0, 0), (0, 9.5), (2.5, 10.5), (5.5, 8), (5.5, 0)], "rubber", 0, s * 117, segs=(24, 14), d=UP, at=c * 117)
    # sensor: a turret with a dark window all round, bright rims above and below it
    k.lathe("sensor_foot", [(48, 0), (48, 40), (53, 38.4), (55, 34), (55, 0)], "black_plastic", 0, 0, segs=(64, 32), d=UP)
    k.lathe("sensor_rim", [(54, 0), (54, 28.4), (56, 28.4), (56.6, 27.4), (56.6, 0)], "steel", 0, 0, segs=(64, 32), d=UP)
    k.lathe("sensor_glass", [(56, 0), (56, 26.4), (64, 24.6), (64, 0)], "lens", 0, 0, segs=(64, 32), d=UP)
    k.lathe("sensor_cap", [(63.4, 0), (63.4, 27), (65.6, 27), (68.4, 22.5), (69.2, 0)], "olive", 0, 0, segs=(64, 32), d=UP)
    for i in range(6):
        a = 2 * math.pi * i / 6
        k.box(f"cage{i}", math.cos(a) * 26 - 1.4, math.cos(a) * 26 + 1.4, 55.5, 64.5, 1.4, "black_plastic", left=math.sin(a) * 26, ch=0.3)
    # lamp and arming switch, each on its own raised base
    k.lathe("lamp_rim", [(45, 0), (45, 8.6), (53, 8.2), (53, 5.7), (51, 5.7)], "steel", 0, 60, segs=(28, 16), d=UP)
    k.lathe("lamp", [(50.5, 5.5), (54, 5.0), (56.4, 2.6), (56.8, 0)], "lamp", 0, 60, segs=(20, 14), d=UP)
    k.lathe("switch_plate", [(45, 0), (45, 11.6), (52, 11), (52, 0)], "steel", 0, -60, segs=(28, 16), d=UP)
    k.box("switch", -9.5, 9.5, 51.6, 57.4, 2.8, "red", left=-60, ch=0.9, r=2.2)
    # carrying handle: wide enough for a gloved hand
    k.sweep("loop", curve([(-72, 29.5, -50), (-104, 29, -50), (-121, 28, -43), (-127, 28, -26), (-127, 28, 26), (-121, 28, 43), (-104, 29, 50), (-72, 29.5, 50)], k.seg(5, 2)), k.ring(3.0, (12, 6)), "steel", smooth=60)
    k.sweep("loop_grip", [(-127, 28, -27), (-127, 28, 27)], k.ring(6.2, (20, 12)), "rubber", smooth=60)
    for s in (-1, 1):
        k.box(f"loop_foot{s}", -92, -76, 23, 36, 6, "olive", left=s * 50, ch=1.2, r=3)
    if k.hi:
        for i, a in enumerate(map(math.radians, (22, 66, 114, 153, 207, 246, 294, 338))):
            k.lathe(f"screw{i}", [(45, 2.8), (49.4, 2.8), (49.9, 2.2), (49.9, 0)], "bolt", 0, math.sin(a) * 68, segs=(14, 6), d=UP, at=math.cos(a) * 68)
        k.top_text("KEEP 5 M", -62, 0, 49.3, 6.0)
