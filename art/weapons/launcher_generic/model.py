"""Shoulder-fired rocket launcher: the parts of weapon.launcher_generic, in millimetres from the grip node (kit.py, parts.py)."""
import math

import parts as S
from kit import curve

A, R = 150, 41                                                              # the tube's axis over the grip, and its radius
EYE = 80                                                                    # the scope sits this far left, clear of the helmet


def build(k):
    tube(k)
    wrap(k)
    housing(k)
    breech(k)
    rocket(k)
    scope(k)
    irons(k)


def band(k, name, f, w=12, r=3.6, mat="metal", node=None):
    k.lathe(name, [(f, R - 1), (f, R + r - 1), (f + 1, R + r), (f + w - 1, R + r), (f + w, R + r - 1), (f + w, R - 1)], mat, A, node=node, segs=(64, 26), smooth=25, closed=True)


def tube(k):
    k.lathe("tube", [(-476, R), (384, R), (384, 37.6), (-476, 37.6)], "olive", A, segs=(72, 30), closed=True)
    k.lathe("bore", [(40, 37.5), (384, 37.5), (384, 37.2), (40, 37.2)], "black", A, segs=(48, 24), closed=True)
    k.lathe("muzzle_ring", [(352, R - 1), (352, 47), (355, 50), (374, 50), (376, 52.5), (398, 52.5), (400, 51), (400, 41), (394, 38.2), (352, 38.2)], "metal", A, segs=(72, 30), closed=True, smooth=25)
    for i, (f, w) in enumerate(((-452, 9), (-428, 9), (-318, 13), (-262, 11), (-98, 13), (-20, 13), (206, 30), (290, 11), (318, 9))):
        band(k, f"band{i}", f, w)
    for i, f in enumerate((-412, 338)):
        band(k, f"mark{i}", f, 10, 0.7, "yellow")
    k.text("DANGER", -205, A + 6.5, -1, R + 0.2, 8.5, "ink")
    k.text("BLAST BEHIND", -205, A - 6, -1, R + 0.2, 7, "ink")
    k.text("RL-82", 266, A + 6, -1, R + 0.2, 8, bold=0.06)
    k.text("LOT 0417", 266, A - 5.5, -1, R + 0.2, 5.5, bold=0.07)
    k.text("RL-82", -205, A, 1, R + 0.2, 8)
    # padded rest for the shoulder, on a rail under the tube
    k.box("rest_rail", -456, -326, 104, 113, 13, "metal", ch=1.4, r=2)
    k.prism("rest_pad", [(-458, 107), (-330, 107), (-316, 98, 6), (-318, 72, 6), (-332, 69, 6), (-346, 86, 12), (-372, 92, 14), (-436, 92, 12), (-450, 82, 6), (-462, 81, 5), (-465, 94, 5)], 24, "leather", ch=5, segs=4, n=8)
    for i, f in enumerate((-440, -345)):
        k.pin(f"rest_bolt{i}a", f, 108.5, 1, 3.6, 13, 2.4)
        k.pin(f"rest_bolt{i}b", f, 108.5, -1, 3.6, 13, 2.4)
    for i, f in enumerate((-300, 300)):                                     # sling loops, under the tube
        S.sling_ring(k, f"sling{i}", f, 92, 110)


def wrap(k):
    """Leather sleeve with four buckled straps, so a hot tube can be held, and the carrying handle over it."""
    k.lathe("wrap", [(0, R - 1), (0, R + 2.4), (3, R + 4), (194, R + 4), (197, R + 2.4), (197, R - 1)], "leather", A, segs=(64, 26), smooth=40, closed=True)
    for i in range(4):
        f = 16 + i * 44
        k.lathe(f"strap{i}", [(f, R + 3.4), (f, R + 5.4), (f + 13, R + 5.4), (f + 13, R + 3.4)], "strap", A, segs=(64, 26), smooth=25, closed=True)
        for s in (-1, 1):
            b = k.box(f"buckle{i}{s}", f - 3, f + 16, A - 9, A + 9, 1.8, "steel", left=s * (R + 6.2), ch=0.8, r=2.5)
            k.cut(b, [k.box("c", f + 1.5, f + 11.5, A - 5, A + 5, 6, None, left=s * (R + 6), r=1)])
    for i, f in enumerate((88, 180)):
        k.prism(f"handle_foot{i}", [(f - 10, A + R + 2, 1), (f + 10, A + R + 2, 1), (f + 9, A + R + 14, 3), (f - 9, A + R + 14, 3)], 8, "metal", ch=1.2)
        k.pin(f"handle_pin{i}", f, A + R + 9, -1, 3.2, 8, 1.6, slot=True)
        k.pin(f"handle_pin{i}l", f, A + R + 9, 1, 3.2, 8, 1.6)
    k.sweep("handle_bar", curve([(88, 202, 0), (88, 216, 0), (96, 229, 0), (112, 233, 0), (156, 233, 0), (172, 229, 0), (180, 216, 0), (180, 202, 0)], k.seg(6, 2)), k.ring(4.2, (18, 8)), "steel", up=(0, 0, 1), smooth=50)
    k.lathe("handle_grip", [(104, 0), (104, 7.5), (106, 9.5), (162, 9.5), (164, 7.5), (164, 0)], "leather", 233, segs=(32, 14), smooth=40)


def housing(k):
    h = k.prism("housing", [(-34, 47, 5), (26, 45, 2), (32, 49, 2), (47, 50, 4), (47, 70, 8), (56, 84, 6), (96, 84, 5), (102, 92, 4), (102, 108, 2), (-80, 108, 2), (-80, 94, 5), (-46, 84, 10), (-46, 62, 8)], 13.5, "metal", ch=2.0, segs=3)
    if k.hi:
        for s in (-1, 1):
            k.cut(h, [k.prism("c", [(-38, 88, 4), (88, 88, 4), (88, 101, 4), (-38, 101, 4)], 1.2, None, left=s * 13.5)])
    k.prism("guard_post", [(55, 46, 2), (66, 46, 2), (69, 86), (56, 86)], 5, "metal", ch=1.2)
    k.box("housing_rail", -84, 106, 105, 113, 12, "metal", ch=1.2, r=2)
    S.grip(k)
    S.trigger(k)
    S.selector(k, 13.5, -10, 66, marks=("SAFE", "", "FIRE") if k.hi else ())
    for s in (-1, 1):
        for i, (f, u) in enumerate(((-34, 78), (18, 53), (95, 98), (-62, 99))):
            k.pin(f"pin{i}{s}", f, u, s, 3.2, 13.5, 1.3, slot=i > 1)
    # firing line back to the breech, in clips along the right underside
    r = R + 5
    at = lambda f, a, q=r: (f, A - q * math.cos(math.radians(a)), -q * math.sin(math.radians(a)))      # noqa: E731
    k.sweep("line", curve([(-72, 99, -8), (-92, 100, -14), at(-116, 34), at(-136, 40), at(-250, 40), at(-440, 40), at(-466, 40)], k.seg(6, 2)), k.ring(3.2, (14, 6)), "steel", up=(0, 1, 0.3), smooth=50)
    for i, f in enumerate((-150, -232, -366)):
        c, s = math.cos(math.radians(40)), math.sin(math.radians(40))
        k.sweep(f"line_clip{i}", [(f, A - (r - 1) * c, -(r - 1) * s), (f + 12, A - (r - 1) * c, -(r - 1) * s)], [(-6, -6), (6, -6), (6, 6), (-6, 6)], "metal", ch=1.2, up=(0, c, s))
    # fore grip on its clamp
    k.box("fore_clamp", 203, 237, 97, 112, 12, "metal", ch=1.4, r=2)
    k.prism("fore_foot", [(200, 62, 3), (242, 62, 3), (240, 78, 3), (232, 99, 3), (208, 99, 3), (202, 78, 3)], 14, "metal", ch=1.6)
    for s in (-1, 1):
        k.pin(f"fore_bolt{s}", 221, 90, s, 4, 14, 2, slot=True)
    k.lathe("fore_grip", [(-46, 13), (-42, 16.5), (-32, 17.4), (-20, 15.6), (-8, 17.4), (6, 15.6), (20, 17.4), (34, 16.2), (46, 18.6)], "polymer", 20, segs=(40, 18), d=(0.1, 1, 0), at=219, squash=0.86, smooth=60)


def breech(k):
    """Flared nozzle on the breech node: it swings up on the hinge on top, so a rocket goes in from behind."""
    N = "breech"
    k.lathe("venturi", [(-484, 45), (-498, 42), (-516, 40), (-545, 44), (-578, 54), (-611, 65), (-615, 66), (-615, 63), (-578, 50.5), (-545, 40.5), (-516, 36.5), (-484, 37.6)], "burnt", A, node=N, segs=(72, 30), closed=True, smooth=50)
    k.lathe("venturi_dark", [(-520, 36.4), (-520, 0), (-518, 0), (-518, 36.4)], "black", A, node=N, segs=(40, 20))
    k.lathe("breech_ring", [(-498, 40), (-498, 47), (-496, 49), (-481, 49), (-479, 47), (-479, 38)], "metal", A, node=N, segs=(72, 28), closed=True, smooth=25)
    k.lathe("breech_seat", [(-478, R - 1), (-478, 47), (-476, 49), (-463, 49), (-461, 47), (-461, R - 1)], "metal", A, segs=(72, 28), smooth=25, closed=True)
    k.prism("hinge_arm", [(-500, 196, 2), (-486, 194, 1), (-470, 196, 3), (-470, 207, 5), (-486, 210, 4), (-502, 203, 3)], 8, "metal", N, ch=1.4)
    for s in (-1, 1):
        k.prism(f"hinge_ear{s}", [(-486, 194), (-440, 190), (-440, 198, 4), (-470, 209, 5), (-486, 208, 5)], 3.4, "metal", left=s * 12, ch=1.0)
    k.lathe("hinge_pin", [(-17, 0), (-17, 4), (17, 4), (17, 0)], "steel", 201, 0, segs=(24, 12), d=(0, 0, 1), at=-478)
    k.prism("latch", [(-560, 146, 2), (-520, 144, 3), (-462, 143, 4), (-446, 145, 5), (-446, 155, 5), (-462, 157, 4), (-520, 156, 3), (-560, 153, 2)], 2.6, "steel", N, left=-52.5, ch=1.0)
    k.pin("latch_pin", -489, 150, -1, 5, 53, 3.6, node=N, slot=True)
    k.pin("latch_hook", -454, 150, -1, 3.8, 49, 8)
    k.box("latch_seat", -462, -446, 142, 158, 5, "metal", left=-45, ch=1.0, r=2)


def rocket(k):
    """The whole rocket on its own node: seen in the muzzle, taken out when fired, and flown or loaded by the game and the clips."""
    N = "rocket"
    k.lathe("rocket_head", [(170, 0), (170, 33), (174, 36), (292, 36), (298, 34), (330, 24), (356, 15), (358, 11), (372, 10.5), (378, 7), (379, 0)], "warhead", A, node=N, segs=(48, 22), smooth=40)
    k.lathe("rocket_fuze", [(355, 0), (355, 12.4), (366, 11.6), (377, 8), (381, 4), (382, 0)], "steel", A, node=N, segs=(32, 14), smooth=40)
    k.lathe("rocket_band", [(311, 28), (311, 30.6), (321, 27.5), (321, 25)], "yellow", A, node=N, segs=(48, 22))
    k.lathe("rocket_motor", [(-60, 0), (-60, 19), (-56, 21), (150, 21), (172, 33), (172, 0)], "metal", A, node=N, segs=(40, 18), smooth=40)
    k.lathe("rocket_nozzle", [(-108, 17), (-104, 18), (-78, 13), (-58, 17), (-58, 0), (-90, 0), (-104, 13.5), (-108, 15)], "burnt", A, node=N, segs=(36, 16), smooth=40)
    for i in range(6):                                                      # fixed fins, no wider than the tube
        a = math.radians(30 + 60 * i)
        c, s = math.cos(a), math.sin(a)
        p = lambda f, q: (f, A + q * s, q * c)                              # noqa: E731, B023
        k.sweep(f"rocket_fin{i}", [p(-54, 27), p(34, 27)], [(-1, -8.6), (1, -8.6), (1, 8.8), (-1, 8.8)], "steel", N, up=(0, s, c), ch=0.5)


def scope(k):
    N, U, L = "optic", 195, EYE
    k.prism("bracket_foot", [(18, 167), (74, 167), (72, 181, 3), (20, 181, 3)], 9, "metal", left=42, ch=1.4)
    k.sweep("bracket_arm", [(46, 173, 34), (46, 178, 56), (46, 180, 74), (46, 181, 86)], [(-16, -4), (16, -4), (16, 4), (-16, 4)], "metal", N, ch=1.4, up=(0, 1, 0))
    t = k.lathe("scope_tube", [(-36, 13.6), (-34, 15), (0, 15), (10, 11), (70, 11), (92, 16), (128, 16), (130, 15)], "olive", U, L, N, (56, 24), smooth=30)
    k.cut(t, [k.lathe("c", [(116, 13.4), (140, 13.4)], None, U, L, segs=(56, 24)), k.lathe("c", [(-50, 11.6), (-26, 11.6)], None, U, L, segs=(56, 24))])
    k.lathe("scope_cup", [(-46, 13.2), (-46, 16.4), (-44, 17), (-24, 17), (-22, 15), (-30, 13.2)], "rubber", U, L, N, (56, 24), closed=True, smooth=30)
    k.lathe("scope_glass_front", [(115.5, 13.3), (117, 13.3), (119, 7), (119.6, 0)], "glass", U, L, "lens_front", (40, 24), smooth=80)
    k.lathe("scope_glass_rear", [(-25.5, 11.5), (-27, 11.5), (-28.4, 6), (-28.8, 0)], "glass", U, L, "lens_rear", (40, 24), smooth=80)
    for i, f in enumerate((36, 56)):
        k.lathe(f"scope_ring{i}", [(f - 4, 10), (f - 4, 13.6), (f + 4, 13.6), (f + 4, 10)], "metal", U, L, N, (48, 22), ch=0.5)
        k.box(f"scope_foot{i}", f - 4, f + 4, 180, 187, 6, "metal", N, left=L, ch=0.6)
    k.lathe("scope_turret", [(8, 6.4), (18, 6.4), (18.6, 5.8)], "metal", U, L, N, (28, 14), d=(0, 1, 0), at=22, smooth=25)
    k.lathe("scope_turret_side", [(8, 5.4), (15, 5.4), (15.6, 4.8)], "metal", U, L, N, (28, 14), d=(0, 0, -1), at=22, smooth=25)


def irons(k):
    """Spare sights standing on their bands, on the left of the top."""
    for i, f in enumerate((-14, 296)):
        k.box(f"iron_foot{i}", f - 9, f + 9, 190, 200, 7, "metal", left=6, ch=1.2, r=2)
        p = k.box(f"iron_leaf{i}", f - 2, f + 2, 198, 226, 5.4, "metal", left=6, ch=0.8)
        if k.hi or i == 0:
            k.cut(p, [k.sweep("c", [(f - 6, 216, 6), (f + 6, 216, 6)], [(-2, -5), (2, -5), (2, 5), (-2, 5)], None)])
        k.pin(f"iron_pin{i}", f, 195, -1, 3, 1, 1.4)
