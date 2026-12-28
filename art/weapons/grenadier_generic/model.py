"""Pump-action grenade launcher: the parts of weapon.grenadier_generic, in millimetres from the grip node (kit.py, parts.py).

Rounds are pushed one at a time through the port under the receiver into the tube, as in a pump shotgun. Hands, butt and
sight line are where the medium guns have them, so their clips hold it.
"""
import math

import parts as S
from kit import curve

B, T = 141, 91                                                              # barrel and magazine tube, over the grip


def build(k):
    receiver(k)
    S.grip(k)
    S.trigger(k)
    S.selector(k, 28.4, 14, 70, marks=("SAFE", "", "FIRE") if k.hi else ())
    barrel(k)
    pump(k)
    round_(k)
    sights(k)
    stock(k)


def receiver(k):
    r = k.prism("receiver", [(-54, 66, 8), (-34, 47, 8), (56, 45, 3), (142, 45, 7), (154, 62, 6), (154, 117, 3), (196, 117, 7), (196, 160, 8), (184, 168, 8), (26, 168, 30), (-20, 130, 24), (-54, 116, 10)], 27, "olive", ch=6, segs=5)
    if k.hi:
        for s in (-1, 1):
            k.cut(r, [k.prism("c", [(66, 72, 6), (142, 72, 6), (142, 106, 6), (66, 106, 6)], 0.9, None, left=s * 27)])
    k.cut(r, [k.box("c", 60, 146, 30, 113, 22.5, None, r=4)])                # loading port from below: a round and room to turn it in
    k.cut(r, [k.box("c", 74, 162, B - 21, B + 21, 14, None, left=-27, r=8)])  # where empties leave, on the right
    k.box("eject_dark", 75, 161, B - 20, B + 20, 0.6, "black", left=-13.4)
    k.box("port_dark", 61, 145, 111.6, 112.8, 22, "black")
    k.lathe("tube_mouth", [(145.2, 0), (145.2, 21.4), (145.9, 21.4), (145.9, 0)], "black", T, segs=(40, 18))
    for s in (-1, 1):                                                       # bolted plate over the trigger works
        k.prism(f"side_plate{s}", [(-44, 68, 7), (-30, 53, 7), (54, 52, 5), (54, 106, 8), (24, 120, 14), (-12, 116, 12), (-44, 106, 8)], 1.8, "metal", left=s * 26.6, ch=1.0)
        for i, (f, u) in enumerate(((-36, 72), (47, 58), (45, 102), (-34, 102), (178, 128))):
            k.pin(f"pin{i}{s}", f, u, s, 3.6, 28, 1.4, slot=i == 4)
        k.text("GL-40", 6, 94, s, 28.4, 7)
        k.text("40 MM", 104, 89, s, 26.2, 6)
    k.box("release", 57.5, 64, 50, 68, 1.6, "steel", left=28, ch=0.8, r=2)      # lets the pump go when it is locked
    # sprung plate the round pushes up, on its hinge at the back of the port
    k.prism("lifter", [(61, 50, 1), (128, 54, 3), (134, 52, 1), (134, 55, 1), (128, 57.5, 3), (61, 54, 1)], 15, "steel", "lifter", ch=0.8)
    k.lathe("lifter_pin", [(-22.4, 0), (-22.4, 2.6), (22.4, 2.6), (22.4, 0)], "steel", 52, 0, "lifter", segs=(16, 8), d=(0, 0, 1), at=63)
    # round bolt behind the ejection port: goes back and forward with the pump
    k.lathe("bolt", [(96, 0), (96, 19), (98, 20.4), (150, 20.4), (152, 18.6), (158, 18.6), (160, 20.4), (166, 20.4), (166, 0)], "bolt_steel", B, node="bolt", segs=(48, 22), smooth=30)
    if k.hi:
        k.cut(k.parts[-1], [k.box("c", 103 + i * 6, 105.6 + i * 6, B - 11, B + 11, 3, None, left=-20.4) for i in range(3)])
    k.box("extractor", 122, 164, B - 3.4, B + 3.4, 1.6, "metal", "bolt", left=-20.6, ch=0.6, r=1.5)
    k.prism("end_plate", [(-64, 62, 6), (-52, 57, 3), (-52, 115, 3), (-64, 110, 6)], 20, "metal", ch=2.0, segs=3)


def barrel(k):
    k.lathe("barrel", [(190, 25), (460, 25), (460, 20.6), (190, 20.6)], "metal", B, segs=(64, 26), closed=True)
    k.lathe("bore", [(300, 0), (300, 20.5), (302, 20.5), (302, 0)], "black", B, segs=(40, 20))
    k.lathe("barrel_nut", [(194, 24), (194, 26), (196, 27), (212, 27), (214, 26), (214, 24)], "steel", B, closed=True, segs=(56, 24), smooth=25)
    k.lathe("muzzle_ring", [(440, 24), (440, 28), (442, 29.5), (468, 29.5), (470, 28.5), (470, 21.8), (466, 20.6), (440, 20.6)], "metal", B, segs=(64, 26), closed=True, smooth=25)
    k.lathe("mag_tube", [(150, 0), (150, 23), (424, 23), (424, 0)], "metal", T, segs=(56, 24))
    cap = k.lathe("mag_cap", [(414, 0), (414, 23.6), (416, 24.6), (430, 24.6), (437, 20), (438, 9), (438, 0)], "metal", T, segs=(56, 24), smooth=25)
    if k.hi:
        for i in range(18):
            a = 2 * math.pi * i / 18
            k.cut(cap, [k.sweep("c", [(412, T + 25.6 * math.sin(a), 25.6 * math.cos(a)), (432, T + 25.6 * math.sin(a), 25.6 * math.cos(a))], k.ring(1.8, (8, 6)), None, up=(0, math.cos(a), -math.sin(a)))])
    c = k.box("clamp", 384, 402, 60, 173, 31, "metal", ch=9, segs=5)       # ties barrel and tube together
    k.cut(c, [k.lathe("c", [(370, 22.6), (420, 22.6)], None, T, segs=(40, 20)), k.lathe("c", [(370, 24.6), (420, 24.6)], None, B, segs=(40, 20))])
    for s in (-1, 1):
        k.pin(f"clamp_bolt{s}", 393, 116, s, 4, 29, 2.4, slot=True)
    S.sling_ring(k, "sling_front", 393, 50, 65)
    # heat shield with slots over the barrel, held between the nut and the clamp
    sh = k.lathe("shield", [(213, 26.6), (213, 29.6), (385, 29.6), (385, 26.6)], "metal", B, segs=(64, 26), closed=True, smooth=30)
    k.cut(sh, [k.box("c", 200, 400, B - 40, B - 8, 40, None)])
    k.cut(sh, [k.sweep("c", [(236 + i * 25, B + 20 * math.sin(a), 20 * math.cos(a)), (236 + i * 25, B + 38 * math.sin(a), 38 * math.cos(a))], [(-3, -6.5), (3, -6.5), (3.6, -4), (3.6, 4), (3, 6.5), (-3, 6.5), (-3.6, 4), (-3.6, -4)], None, up=(1, 0, 0))
               for i in range(6) for a in ((math.radians(30), math.radians(150)) if k.hi else ())])


def pump(k):
    """Slides back over the tube by pumpTravelM and forward again, and takes the bolt with it."""
    N = "pump"
    p = k.lathe("pump_grip", [(217.5, 23.3), (217.5, 25.4), (219.5, 26.5), *([(x, r) for i in range(7) for x, r in ((224 + i * 13, 26.5), (226 + i * 13, 24.9), (231 + i * 13, 24.9), (233 + i * 13, 26.5))] if k.hi else []), (322, 26.5), (328, 28), (333, 28), (335, 26.5), (335, 23.3)],
                "ribbed", T, node=N, segs=(56, 24), closed=True, smooth=35)
    k.cut(p, [k.box("c", 190, 350, T + 19, T + 40, 40, None)])              # open on top, under the barrel
    for s in (-1, 1):
        k.box(f"pump_bar{s}", 140, 223.5, T - 5, T + 5, 1.1, "steel", N, left=s * 23.6, ch=0.4)
        k.box(f"pump_side{s}", 223, 326, T + 1, T + 13, 2.2, "polymer", N, left=s * 26.4, ch=1.2, r=4)


def round_(k):
    """One grenade round, lying where it waits behind the tube. The game and the reload clip take it from here."""
    N, f = "round", 64
    k.lathe("round_case", [(f, 0), (f, 20.4), (f + 2.5, 20.4), (f + 3.4, 19), (f + 5, 19.6), (f + 32, 19.6), (f + 34, 18.4), (f + 34, 0)], "shell", T, node=N, segs=(48, 22), smooth=30)
    k.lathe("round_head", [(f + 32, 0), (f + 32, 18.6), (f + 39, 19.4), (f + 50, 19.2), (f + 62, 15.6), (f + 71, 9), (f + 74, 3), (f + 74.4, 0)], "olive", T, node=N, segs=(48, 22), smooth=55)
    k.lathe("round_band", [(f + 35, 18), (f + 35, 19.7), (f + 40, 19.9), (f + 40, 18)], "yellow", T, node=N, segs=(48, 22))
    k.lathe("round_primer", [(f - 0.4, 0), (f - 0.4, 4.4), (f + 1, 4.4)], "brass", T, node=N, segs=(20, 10))


def sights(k):
    """Ladder sight on the receiver, post on the muzzle ring: the eye looks 180 mm over the grip."""
    k.box("leaf_base", 44, 84, 166, 173, 11, "metal", ch=1.4, r=2)
    for s in (-1, 1):
        k.box(f"leaf_side{s}", 58, 62, 171, 206, 2.4, "metal", left=s * 9.4, ch=0.7)
        k.box(f"leaf_guard{s}", 50, 78, 170, 179, 1.6, "metal", left=s * 12.4, ch=0.7, r=3)
    k.box("leaf_top", 58, 62, 203, 207, 11.6, "metal", ch=0.7)
    b = k.box("leaf_bar", 57, 63, 173, 181, 8.4, "steel", ch=0.6)
    k.cut(b, [k.box("c", 40, 80, 177.5, 190, 1.8, None)])
    k.pin("leaf_pin", 60, 174, 1, 2.6, 12, 2.6)
    k.prism("post_base", [(442, 167, 1), (466, 167, 1), (460, 174, 2), (448, 174, 2)], 6, "metal", ch=1.0)
    k.lathe("post", [(171, 1.8), (180, 1.4)], "steel", segs=(12, 7), d=(0, 1, 0), at=454)
    for s in (-1, 1):
        k.prism(f"post_ear{s}", [(447, 169, 1), (461, 169, 1), (460, 184, 4), (450, 184, 4)], 1.5, "metal", left=s * 6.2, ch=0.6)


def stock(k):
    b = k.prism("stock_body", [(-286, 114, 5), (-170, 116, 20), (-62, 110, 6), (-62, 64, 6), (-112, 58, 16), (-186, 24, 16), (-262, -6, 9), (-286, -6, 3)], 19, "polymer", ch=7.5, segs=4, n=8, taper=lambda f, u: 1.0 - 0.16 * (114 - u) / 120)     # linear: the sides stay flat
    if k.hi:
        for s in (-1, 1):
            k.cut(b, [k.prism("c", [(-268, 12, 7), (-214, 33, 8), (-178, 53, 5), (-268, 53, 7)], 1.8, None, left=s * 16)])
    k.prism("butt_pad", [(-301, -9, 7), (-284, -10, 2), (-284, 117, 2), (-301, 116, 8)], 20.5, "rubber", ch=3.4, segs=3, taper=lambda f, u: 1.0 if u > 50 else 0.88)
    if k.hi:
        k.cut(k.parts[-1], [k.box("c", -304, -299, 6 + i * 10, 10 + i * 10, 30, None) for i in range(10)])
    S.sling_ring(k, "sling_rear", -236, -10, 12)
