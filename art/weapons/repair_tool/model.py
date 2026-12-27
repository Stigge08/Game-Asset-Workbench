"""Engineer's repair tool: a cordless arc torch for metal, held like a pistol. Millimetres from the grip. Made with kit.py."""
import math

from kit import curve

S, C = math.sin(math.radians(18)), math.cos(math.radians(18))


def at(h, d):
    return (h * S + d * C, h * C - d * S)


def build(k):
    k.loft("grip_body", [(-60, -21, 19, 14.5), (-52, -21, 19, 15.6), (-26, -19, 17.5, 15.8), (0, -18.5, 17, 15.8), (24, -20, 19, 16), (42, -25, 24, 17)], "rubber")
    # battery under the grip
    k.prism("battery", [(*at(-58, -34), 5), (*at(-58, 38), 5), (*at(-96, 38), 7), (*at(-96, -34), 7)], 31, "black_plastic", ch=4, segs=3)
    k.prism("battery_top", [(*at(-53, -30), 3), (*at(-53, 33), 3), (*at(-62, 34), 3), (*at(-62, -30), 3)], 27, "yellow", ch=2)
    for s in (-1, 1):
        k.prism(f"battery_latch{s}", [(*at(-66, -8), 2), (*at(-66, 12), 2), (*at(-78, 12), 2), (*at(-78, -8), 2)], 1.6, "yellow", left=s * 31, ch=0.7)
    # body over the hand
    k.prism("body", [(-64, 46, 9), (-20, 38, 5), (66, 38, 6), (96, 46, 6), (96, 88, 6), (70, 98, 8), (-46, 98, 14), (-64, 84, 12)], 26, "yellow", ch=5, segs=4)
    k.prism("body_band", [(-8, 37, 3), (40, 37, 3), (40, 99, 3), (-8, 99, 3)], 26.8, "black_plastic", ch=2.5)
    for s in (-1, 1):
        for i in range(5):                                              # cooling slots
            k.prism(f"vent{s}{i}", [(-52 + i * 8, 60, 1.5), (-48 + i * 8, 60, 1.5), (-44 + i * 8, 82, 1.5), (-48 + i * 8, 82, 1.5)], 0.7, "black", left=s * 25.8)
    k.box("fan_cover", -69, -62, 54, 82, 18, "black_plastic", ch=1.6, r=6)
    k.prism("trigger", [(22, 34, 2), (32, 36, 2), (31, 20, 3), (25, 12, 3), (21, 16, 2)], 6.5, "red", ch=1.6)
    k.sweep("trigger_guard", curve([(14, 8, 0), (30, 2, 0), (47, 10, 0), (52, 26, 0), (52, 40, 0)], k.seg(6, 3)), [(-7, -1.8), (7, -1.8), (7, 1.8), (-7, 1.8)], "black_plastic", up=(-0.3, 1, 0), ch=0.6)
    # gauge on top, seen by the player
    k.prism("gauge", [(-40, 96, 3), (4, 96, 3), (4, 106, 3), (-40, 114, 3)], 17, "black_plastic", ch=1.8)
    k.prism("gauge_glass", [(-37.6, 112.8), (1.5, 105.6), (1.5, 107.0), (-37.6, 114.2)], 13.5, "screen")
    # torch: collar, heat sleeve, bent copper nozzle
    k.lathe("collar", [(92, 0), (92, 22), (106, 22), (110, 19), (110, 0)], "steel", 67, 0, segs=(48, 16))
    k.lathe("sleeve", [(108, 0), (108, 16.5), (152, 15.0), (156, 12.0), (156, 0)], "metal", 67, 0, segs=(44, 14))
    if k.hi:
        for i in range(5):
            k.lathe(f"sleeve_ring{i}", [(113 + i * 8, 14), (113 + i * 8, 18), (116 + i * 8, 18), (116 + i * 8, 14)], "metal", 67, 0, segs=(44, 14), closed=True)
    k.sweep("neck", curve([(150, 67, 0), (176, 67, 0), (198, 62, 0), (214, 52, 0)], k.seg(6, 3)), k.ring(7.2, (24, 9)), "copper", smooth=60)
    d = (0.82, -0.57, 0)
    k.lathe("nozzle", [(-4, 0), (-4, 10), (8, 10.5), (26, 7.2), (26, 4.2), (14, 4.2), (14, 0)], "copper", 52, 0, segs=(32, 12), d=d, at=214)
    k.lathe("electrode", [(12, 2.0), (29, 1.6), (32, 0)], "steel", 52, 0, segs=(14, 6), d=d, at=214)
    k.prism("spark_guard", [(168, 78, 2), (171, 79, 1), (196, 104, 3), (193, 106, 2)], 30, "metal", ch=0.8)
    k.box("guard_arm", 150, 171, 78, 84, 5, "metal", ch=1, r=2)
    # gas bottle below the front, with its hose
    k.lathe("bottle", [(56, 0), (56, 9), (60, 15), (68, 17), (128, 17), (136, 12), (138, 7), (146, 7), (146, 0)], "gas", 26, 0, segs=(40, 14))
    k.prism("bottle_clip", [(74, 20, 2), (86, 20, 2), (86, 48, 2), (74, 48, 2)], 19, "black_plastic", ch=1.4)
    k.sweep("hose", curve([(144, 26, 0), (158, 25, 4), (166, 36, 10), (160, 52, 13), (148, 58, 12)], k.seg(6, 3)), k.ring(3.4, (14, 6)), "rubber", smooth=60)
    if k.hi:
        for s in (-1, 1):
            for i, (f, u) in enumerate(((-52, 52), (58, 46), (84, 52), (84, 82), (58, 90))):
                k.pin(f"screw{i}{s}", f, u, s, 3.0, 26, 0.8, slot=True)
        k.text("ARC 40", 66, 68, 1, 26, 9, "ink_dark")
        k.text("ARC 40", 66, 68, -1, 26, 9, "ink_dark")
