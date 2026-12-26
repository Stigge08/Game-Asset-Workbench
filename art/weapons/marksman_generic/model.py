"""Recon's long rifle: the parts of weapon.marksman_generic, in millimetres from the grip node (kit.py, parts.py)."""
import math

import parts as S
from kit import curve

B = S.BORE


def build(k):
    receiver(k)
    S.grip(k, "wood", "stipple")
    S.trigger(k)
    S.catches(k, 16.4, 74)
    S.selector(k, 16.4, marks=("SAFE", "", "FIRE") if k.hi else ())
    S.box_magazine(k, 48, -26, 68, 12, "metal", 3, 0.05, base="metal")
    front(k)
    stock(k)
    S.rail(k, -26, 196, 117)
    S.tube_scope(k, -8, 316, 15.5, 29, 21.5, 122, (62, 180), 129.6)


def receiver(k):
    up = k.sweep("upper", [(-50, 97, 0), (184, 97, 0)], [(-16, -26), (16, -26), (16, 12), (9.5, 21), (-9.5, 21), (-16, 12)], "metal", ch=2.0)
    k.cut(up, [S.port(k, 70, 134, 84, 102, 16)])
    k.prism("lower", [(-50, 60, 6), (-32, 48, 8), (66, 46, 3), (184, 46, 3), (184, 73), (-50, 73)], 16.4, "metal", ch=2.0, segs=3, n=8)
    w = k.prism("magwell", [(66, 37, 3), (152, 35, 3), (152, 60), (66, 60)], 18.2, "metal", ch=1.8, segs=3)
    k.cut(w, [k.box("c", 73, 145, 20, 50, 12.8, None)])
    # Cocking handle on the right, behind the port.
    k.box("slot_dark", 0, 66, 90.5, 95.5, 0.6, "black", left=-15.8, r=2)
    k.lathe("ch_stem", [(-3, 3.6), (18, 3.2)], "steel", 93, -16, "charging_handle", (24, 10), d=(-0.18, -0.12, -1), at=58)
    k.lathe("ch_knob", [(15, 0), (15.5, 4.6), (20, 7.6), (26, 7.8), (31, 4.8), (32, 0)], "steel", 93, -16, "charging_handle", (28, 14), d=(-0.18, -0.12, -1), at=58, smooth=50)
    for s in (-1, 1):
        for i, (f, u) in enumerate(((-36, 62), (56, 58), (172, 60))):
            k.pin(f"pin{i}{s}", f, u, s, 3.2, 16.4, 1.2, slot=i != 1)
        if k.hi:
            k.box(f"side_step{s}", -40, 176, 74.5, 78.5, 0.9, "metal", left=s * 15.8, ch=0.4, r=1.5)
    k.text("7 GN", 6, 83, -1, 16, 4.4)
    k.text("LR-10", 40, 92, 1, 16, 5.0)


def front(k):
    # Slim wooden fore-end that tapers to the band, with a ventilated upper guard.
    pr = [(184, 1.0, 1.0), (230, 1.05, 1.0), (300, 1.0, 0.96), (380, 0.86, 0.82), (408, 0.76, 0.70)]
    secs = [[(x * a, y * b + (8 * (1 - b))) for x, y in ((-10, -26.5), (10, -26.5), (19, -19), (22, -8), (21, 9), (-21, 9), (-22, -8), (-19, -19))] for _, a, b in pr]

    def sec(t):
        x = t * (len(pr) - 1)
        i = min(int(x + 1e-6), len(pr) - 2)
        w = x - i
        return [(a[0] * (1 - w) + b[0] * w, a[1] * (1 - w) + b[1] * w) for a, b in zip(secs[i], secs[i + 1])]
    k.sweep("fore_end", [(f, B, 0) for f, _, _ in pr], sec, "wood", ch=2.6, smooth=50)
    g = k.lathe("hand_guard", [(184, 17), (186, 18.6), (396, 15.6), (400, 14.6)], "metal", B + 4, segs=(48, 20), smooth=30)
    c = []
    for i in range(7):
        for s in (-1, 1):
            a = math.radians(90 + s * 40)
            f = 206 + i * 27
            c.append(k.sweep("c", [(f, B + 4 + 11 * math.sin(a), 11 * math.cos(a)), (f, B + 4 + 26 * math.sin(a), 26 * math.cos(a))],
                             [(-2.4, -8), (2.4, -8), (3.2, -6), (3.2, 6), (2.4, 8), (-2.4, 8), (-3.2, 6), (-3.2, -6)], None, up=(1, 0, 0)))
    k.cut(g, c)
    k.lathe("guard_dark", [(188, 13), (398, 12)], "black", B + 3, segs=(32, 12))
    k.sweep("fore_band", [(402, B - 1, 0), (414, B - 1, 0)], [(-9, -20), (9, -20), (16.5, -12), (17.5, 6), (12, 18), (-12, 18), (-17.5, 6), (-16.5, -12)], "metal", ch=1.6)
    k.pin("band_screw", 408, B - 6, -1, 2.6, 17, 1.4, slot=True), k.pin("band_screw_l", 408, B - 6, 1, 2.6, 17, 1.4, slot=True)
    S.sling_ring(k, "sling_loop", 384, 60, 78)
    # Long barrel with flutes, its gas block and a side-ported brake.
    b = k.lathe("barrel", [(408, 11.2), (470, 11.0), (690, 9.0)], "metal", B, segs=(48, 20), smooth=30)
    if k.hi:
        k.cut(b, [k.sweep("c", [(510, B + 14 * math.sin(a), 14 * math.cos(a)), (530, B + 11.6 * math.sin(a), 11.6 * math.cos(a)), (656, B + 10.4 * math.sin(a), 10.4 * math.cos(a)),
                                (674, B + 13 * math.sin(a), 13 * math.cos(a))], k.ring(2.7, (12, 6)), None) for a in (2 * math.pi * i / 6 for i in range(6))])
    k.lathe("gas_tube", [(398, 5.4), (478, 5.4)], "metal", 111, segs=(24, 10))
    k.prism("gas_block", [(472, 79, 3), (502, 79, 3), (502, 106, 3), (494, 119, 4), (472, 119, 3)], 9.4, "metal", ch=1.6)
    k.lathe("gas_plug", [(500, 5.6), (507, 5.6), (508, 4.6)], "steel", 111, segs=(24, 10))
    S.brake(k, 684, 745, 14.0, 3, 4.4, side=True)


def stock(k):
    # Wooden stock with an open thumb cut, a raised cheek piece and an adjustable pad.
    b = k.prism("stock_body", [(-286, 111), (-240, 113), (-108, 113), (-84, 107), (-43, 107), (-43, 58), (-78, 50), (-104, 37), (-130, 23), (-206, 9), (-286, -4)], 19.5, "wood", ch=9.0,
                segs=5, taper=lambda f, u: (1.0 if u > 56 else 0.80) * (0.9 if -130 < f < -70 else 1.0))
    k.cut(b, [k.prism("c", [(-86, 66, 7), (-68, 78, 7), (-72, 93, 6), (-100, 98, 9), (-150, 90, 9), (-160, 74, 9), (-142, 50, 10), (-118, 46, 10)], 40, None)])
    k.chamfer(b, 2.2, 1, 40)
    k.prism("cheek_piece", [(-246, 110, 3), (-118, 110, 3), (-122, 117, 4), (-242, 117, 4)], 16.5, "rubber", ch=3.2, segs=3)
    for s in (-1, 1):
        k.lathe(f"cheek_knob{s}", [(-1, 7), (4, 7), (5, 6)], "steel", 100, s * 18.6, segs=(28, 14), d=(0, 0, s), at=-196, smooth=25)
        if k.hi:
            k.cut(k.parts[-1], [k.box("c", -197, -195, 90, 110, 1.4, None, left=s * 24.6)])
        k.pin(f"stock_pin{s}", -62, 70, s, 3.0, 18.8, 1.4)
    k.prism("pad_core", [(-296, -3, 3), (-280, -3, 3), (-280, 109, 3), (-296, 109, 3)], 17.2, "rubber", taper=lambda f, u: 1.0 if u > 50 else 0.84)
    for i, f in enumerate((-286, -291)):
        k.prism(f"pad_plate{i}", [(f - 4, -5, 3), (f, -5, 3), (f, 111, 3), (f - 4, 111, 3)], 18.6 if i else 17.6, "metal", ch=1.0, taper=lambda f, u: 1.0 if u > 50 else 0.84)
    k.prism("butt_pad", [(-305, -7, 6), (-294, -9, 2), (-294, 115, 2), (-305, 112, 6), (-301, 60, 60)], 19.0, "rubber", ch=2.2, segs=3, taper=lambda f, u: 1.0 if u > 50 else 0.84)
    S.sling_ring(k, "sling_loop_b", -222, -5, 14)
