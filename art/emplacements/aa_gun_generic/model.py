"""Anti-air gun of a base: two light cannons on a tall fixed mast, worked from a console at its foot. See fixed.py for the units."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_template" / "stages"))
import fixed as F  # noqa: E402
from kit import curve  # noqa: E402

PIVOT = 425.0
SIDE = 17.0                                                 # each barrel from the middle
UP = (0, 1, 0)


def build(k):
    mast(k)
    console(k)
    head(k)
    guns(k)
    if k.variant == "wreck":
        wreck(k)


def mast(k):
    F.foot(k)
    k.lathe("mast", [(3, 19), (150, 17.5), (330, 15.5)], "paint", 0, 0, segs=(40, 14), d=UP)
    for i, u in enumerate((118, 226)):
        k.lathe(f"mast_flange{i}", [(u - 3.2, 0), (u - 3.2, 23.0), (u + 3.2, 23.0), (u + 3.2, 0)], "paint", 0, 0, segs=(40, 14), d=UP, ch=0.6)
        F.bolts(k, f"flange_bolt{i}_", F.ring_at(10, 20.6), u + 3.2, 1.1, 1.2)
    for i, yaw in enumerate((45, 135, 225, 315)):
        F.gusset(k, f"gusset{i}", 18, 36, 4, 46, yaw)
        F.gusset(k, f"gusset_top{i}", 15.5, 24, 338, 306, yaw)
    k.lathe("mast_head", [(326, 0), (326, 19), (334, 25), (341, 25), (341, 0)], "paint", 0, 0, segs=(48, 18), d=UP)
    k.lathe("slew_race", [(341, 0), (341, 22.5), (346, 22.5), (346, 0)], "steel", 0, 0, segs=(48, 18), d=UP)
    # rungs up the left side, for the crew that looks after the head
    for i in range(9):
        u = 62 + i * 30
        F.tube(k, f"rung{i}", [(-8, u, 15.5), (-8, u, 26), (8, u, 26), (8, u, 15.5)], 1.15, "steel", n=(10, 5))
    # cable up the mast, in clips
    F.tube(k, "cable", curve([(-25, 127, -9), (-21.5, 127.5, -9), (-19.6, 133, -9), (-19, 150, -9), (-18, 170, -9), (-17, 310, -8), (-18, 330, -7)], 3), 1.7, "rubber", n=(12, 6), up=(0, 0, 1))
    k.lathe("cable_gland", [(-23, 0), (-23, 3.0), (-20.8, 3.0), (-20.2, 2.4), (-20.2, 0)], "metal", 127.3, -9, segs=(18, 8))
    for i, u in enumerate((172, 208, 248, 288)):
        k.box(f"cable_clip{i}", -21, -14, u - 1.6, u + 1.6, 3.4, "metal", left=-8.6, ch=0.4)
    k.box("junction", -7, 9, 62, 92, 4.5, "paint", left=-22.5, ch=0.9, r=1.6)
    k.box("junction_lid", -5.6, 7.6, 63.6, 90.4, 0.8, "paint", left=-27.4, ch=0.35, r=1.4)
    k.text("400 V", 1, 78, -1, 28.2, 3.4, "ink")
    F.tube(k, "junction_cable", curve([(1, 63, -22), (1, 46, -23), (0, 26, -26), (0, 4, -30)], 3), 1.4, "rubber", n=(10, 5))


def console(k):
    """Behind the mast at chest height: screen, two grips with triggers, a hood against the sun."""
    k.prism("console_arm", [(-14, 96, 2), (-28, 106, 2), (-28, 116, 2), (-14, 116, 2)], 7, "paint", ch=0.8)
    k.prism("console", [(-22, 104, 2), (-36, 104, 2), (-40, 112, 2), (-31, 137, 2), (-22, 137, 2)], 19, "paint", ch=1.0)
    n = (math.cos(math.radians(20)), math.sin(math.radians(20)))        # the slope of its face, towards the gunner's eyes
    a, b = (-40, 112), (-31, 137)
    at = lambda t, out: (a[0] + (b[0] - a[0]) * t - n[0] * out, a[1] + (b[1] - a[1]) * t + n[1] * out)      # noqa: E731
    k.prism("screen_frame", [at(0.24, -0.5), at(0.24, 1.0), at(0.92, 1.0), at(0.92, -0.5)], 13.5, "metal", ch=0.35)
    k.prism("screen", [at(0.30, 0.2), at(0.30, 1.25), at(0.86, 1.25), at(0.86, 0.2)], 12.0, "screen")
    for i, (t0, t1, half, l) in enumerate(((0.572, 0.588, 5.0, 6.2), (0.572, 0.588, 5.0, -6.2)) if k.hi else ()):          # aiming mark and readings on the screen
        k.prism(f"glow{i}", [at(t0, 1.0), at(t1, 1.0), at(t1, 1.45), at(t0, 1.45)], half - 1.6, "glow", left=l)
    for i, (t0, t1, half, l) in enumerate(((0.40, 0.53, 0.18, 0), (0.63, 0.76, 0.18, 0), (0.79, 0.82, 2.6, 8.4), (0.34, 0.37, 1.8, 9.2), (0.34, 0.37, 3.4, -7.4)) if k.hi else ()):
        k.prism(f"glow_{i}", [at(t0, 1.0), at(t1, 1.0), at(t1, 1.45), at(t0, 1.45)], half, "glow", left=l)
    k.prism("hood", [(-22, 136), (-22, 139), (-43, 144.5), (-43, 143.2)], 19.5, "paint", ch=0.3)
    for s in (-1, 1):
        k.prism(f"hood_side{s}", [(-24, 136), (-24, 139), (-43, 144), (-34, 128)], 0.6, "paint", left=s * 19.2, ch=0.2)
        F.tube(k, f"grip_bar{s}", curve([(-36, 108, s * 17), (-43, 108, s * 19), (-48, 111, s * 21), (-49.5, 116, s * 21)], 3), 1.3, "metal", n=(12, 6))
        k.lathe(f"grip{s}", [(0, 2.0), (1, 2.3), (6, 2.0), (11, 2.3), (13, 1.8)], "rubber", 113, s * 21, segs=(20, 8), d=(0.1, 1, 0), at=-49.2)
        k.box(f"trigger{s}", -47.2, -46.0, 120, 123.4, 0.8, "red", left=s * 21, ch=0.2)
    if k.hi:
        for i in range(5):
            k.lathe(f"button{i}", [(-0.2, 0.9), (0.9, 0.9), (1.1, 0.6)], "red" if i == 0 else "metal", at(0.12, 0)[1], -9 + i * 4.5, segs=(14, 6), d=(-n[0], n[1], 0), at=at(0.12, 0)[0])
    k.box("key_box", -33, -23, 108, 126, 2.4, "metal", left=20.6, ch=0.5, r=1)


def head(k):
    T = "turn"
    k.lathe("turntable", [(346, 0), (346, 26), (350, 28.5), (357, 28.5), (359, 26.5), (359, 0)], "paint", 0, 0, T, (56, 20), d=UP)
    F.bolts(k, "turn_bolt", F.ring_at(16, 26.6, 0.2), 358.4, 1.0, 1.4, node=T)
    k.box("beam", -16.4, 16.4, 358, 369, 35, "paint", T, ch=1.6, r=1.5)
    for s in (-1, 1):
        k.prism(f"arm{s}", [(-15, 362, 2), (15, 362, 2), (15, 378, 6), (10.5, 418, 4), (10.5, 427, 10), (6, 436, 8), (-6, 436, 8), (-10.5, 427, 10), (-10.5, 418, 4), (-15, 378, 6)], 3.0, "paint", T, ch=1.1, left=s * 31.5)
        k.lathe(f"arm_boss{s}", [(27.6, 0), (27.6, 10.5), (28.6, 12.6), (35.0, 12.6), (36.0, 11.4), (36.0, 0)], "paint", PIVOT, 0, T, (40, 16), d=(0, 0, s))      # the bearing the guns tilt in
        F.side_bolts(k, f"boss_bolt{s}_", [(9.4 * math.cos(i * math.pi / 4), PIVOT + 9.4 * math.sin(i * math.pi / 4)) for i in range(8)], s * 27.6, 1.0, 1.0, -s, node=T)
        k.prism(f"arm_rib{s}", [(-1.4, 368), (1.4, 368), (1.4, 412), (-1.4, 412)], 1.1, "paint", T, ch=0.4, left=s * 35.0)
        k.prism(f"arm_web{s}", [(-10, 368), (10, 368), (6, 392), (-6, 392)], 0.9, "paint", T, left=s * 27.9, ch=0.3)
        F.side_bolts(k, f"arm_bolt{s}_", [(-11, 366), (-4, 366), (4, 366), (11, 366)], s * 34.5, 1.1, 1.2, s, node=T)
    k.lathe("slew_motor", [(0, 0), (0, 7.2), (7.4, 7.2), (9, 6), (9, 0)], "metal", 369, 14, T, (28, 12), d=UP, at=-1)
    k.box("servo", -10, 10, 368, 378, 7.5, "paint", T, left=-13, ch=1.0, r=1.4)
    F.tube(k, "head_cable", curve([(-9, 374, -13), (-16, 374, -14), (-18, 366, -10), (-16, 358, -6)], 3), 1.2, "rubber", T, (10, 5))


def guns(k):
    N, U = "tilt", PIVOT
    k.lathe("trunnion", [(-37, 0), (-37, 6.4), (37, 6.4), (37, 0)], "steel", U, 0, N, (32, 12), d=(0, 0, 1))
    k.prism("cradle", [(-34, U - 9, 3), (26, U - 12, 3), (58, U - 5, 3), (58, U + 5, 3), (26, U + 11, 3), (-34, U + 9, 3)], 8.0, "paint", N, ch=1.2)
    for s in (-1, 1):
        L = s * SIDE
        k.prism(f"receiver{s}", [(-44, U - 7, 2), (34, U - 9.5, 2), (38, U - 6, 2), (38, U + 7, 2), (-40, U + 9, 2), (-44, U + 5, 2)], 7.4, "metal", N, ch=1.0, left=L)
        k.prism(f"cover{s}", [(-30, U + 8.0, 1.5), (18, U + 8.0, 1.5), (18, U + 12, 2), (-26, U + 12.4, 2)], 6.0, "metal", N, ch=0.8, left=L)
        k.lathe(f"jacket{s}", [(36, 7.0), (40, 7.2), (40, 5.7), (104, 5.4), (106, 6.4), (112, 6.4), (113, 4.6)], "metal", U, L, N, (32, 10))
        if k.hi:
            jacket = next(o for o in k.parts if o.name == f"jacket{s}")
            for i in range(6):                                      # cooling slots, seen as dark ovals
                for a in range(4):
                    t = math.pi / 4 + a * math.pi / 2
                    k.cut(jacket, [k.lathe("c", [(4.7, 1.8), (9, 1.8)], None, U, L, segs=(12, 6), d=(0, math.sin(t), math.cos(t)), at=48 + i * 10)])
            k.lathe(f"liner{s}", [(38, 4.9), (106, 4.7)], "black", U, L, N, (24, 8))
        k.lathe(f"barrel{s}", [(112, 3.9), (170, 3.5), (171, 3.1), (246, 2.8)], "metal", U, L, N, (28, 8))
        k.lathe(f"brake{s}", [(242, 3.4), (244, 4.7), (266, 5.6), (270, 5.0), (270, 2.0), (258, 2.0), (258, 0)], "metal", U, L, N, (32, 10))
        if k.hi:
            brake = next(o for o in k.parts if o.name == f"brake{s}")
            for i in range(3):
                k.cut(brake, [k.box("c", 247 + i * 6, 250 + i * 6, U - 2.6, U + 2.6, 7, None, left=L, r=1.2)])
        for i, f in enumerate((62, 98)):
            k.lathe(f"collar{s}{i}", [(f - 3, 0), (f - 3, 7.4), (f + 3, 7.4), (f + 3, 0)], "paint", U, L, N, (32, 10), ch=0.5)
        # feed: a box outside each arm, a chute over the arm into the gun
        k.box(f"ammo{s}", -24, 24, U - 25, U + 13, 9.0, "paint", N, left=s * 47, ch=1.6, r=2)
        k.box(f"ammo_lid{s}", -25, 25, U + 12, U + 15.5, 9.8, "paint", N, left=s * 47, ch=0.9, r=1.2)
        for i, f in enumerate((-13, 13)):
            k.box(f"ammo_rib{s}{i}", f - 1.4, f + 1.4, U - 22, U + 10, 0.8, "paint", N, left=s * 56.2, ch=0.4)
        k.box(f"ammo_latch{s}", -3, 3, U + 5, U + 14, 1.0, "steel", N, left=s * 57.2, ch=0.3, r=0.8)
        if k.hi:
            k.text("300 x HE", 0, U - 7, s, 56.05, 4.2, "ink")
        way = curve([(8, U + 13, s * 47), (8, U + 18.4, s * 42), (8, U + 19.4, s * 32), (8, U + 17, s * 23), (8, U + 9, s * 17.5)], 3)
        k.sweep(f"chute{s}", way, [(-2.3, -6.6), (2.3, -6.6), (2.3, 6.6), (-2.3, 6.6)], "metal", N, up=(1, 0, 0), smooth=30)
        for i in range(1, len(way) - 1, 2):                              # its links, one overlapping the next
            p, q = way[i], way[i + 1]
            k.sweep(f"chute_link{s}{i}", [[a + (b - a) * t for a, b in zip(p, q)] for t in (0.05, 0.95)], [(-3.0, -7.4), (3.0, -7.4), (3.0, 7.4), (-3.0, 7.4)], "metal", N, up=(1, 0, 0), ch=0.4)
        k.box(f"chute_foot{s}", -1.5, 17.5, U + 10, U + 15, 5.2, "metal", N, left=L + s * 0.5, ch=0.8, r=1)
        k.lathe(f"hub{s}", [(34.4, 0), (34.4, 7.6), (38.2, 7.6), (38.2, 0)], "steel", U, 0, N, (28, 12), d=(0, 0, s))
        k.box(f"charger{s}", -26, -14, U - 2, U + 3, 1.6, "steel", N, left=L + s * 8.2, ch=0.4, r=1)
    for i, f in enumerate((62, 98)):
        k.box(f"tie{i}", f - 2.2, f + 2.2, U - 4, U + 4, SIDE - 5, "paint", N, ch=0.6)
    # aiming head between the guns: day camera, heat camera and range finder behind their own windows
    k.box("optic_stem", -4, 8, U + 9, U + 22, 3.4, "paint", N, ch=0.6)
    k.prism("optic", [(-16, U + 20, 2.5), (18, U + 20, 2.5), (18, U + 38, 2.5), (-10, U + 38, 4), (-16, U + 32, 3)], 11.5, "paint", N, ch=1.3)
    k.prism("optic_brow", [(8, U + 37.4), (24, U + 37.4), (24, U + 38.8), (8, U + 39.6)], 12.2, "paint", N, ch=0.3)
    for i, (l, u, r) in enumerate(((5.2, U + 29, 4.4), (-5.4, U + 31.5, 3.0), (-5.4, U + 24.6, 2.2))):
        k.lathe(f"lens_rim{i}", [(17, r + 0.9), (20, r + 0.9), (20, r), (18.6, r), (18.6, 0)], "metal", u, l, N, (28, 10))
        k.lathe(f"lens{i}", [(18.4, r), (18.9, r), (19.3, r * 0.6), (19.4, 0)], "lens", u, l, N, (28, 10))
    # lamp that tells whose it is: the game lights it
    k.lathe("lamp_stem", [(0, 2.6), (7, 2.6)], "metal", U + 11, 0, N, (16, 8), d=UP, at=-38)
    k.box("lamp_base", -45, -28, U + 8, U + 12.4, 6.0, "metal", N, ch=0.6, r=1)
    k.lathe("lamp", [(0, 6.6), (6.0, 6.3), (9.6, 4.2), (11, 0)], "lamp", U + 17.0, 0, N, (24, 10), d=UP, at=-38)


def wreck(k):
    """Hit on the head: one box burst with its lid thrown open, that gun torn off, the other bent, the aiming head crushed, the console smashed."""
    U = PIVOT
    F.drop(k, ("optic_brow", "lens", "lamp", "brake1", "text_300", "text_400", "chute1", "chute_link1", "ammo_latch1", "hood", "trigger", "button", "glow", "grip1", "ammo_rib11", "head_cable"))
    by = {o.name: o for o in k.parts}
    # the box: open at the top, empty, its outer wall blown out and folded down
    k.cut(by["ammo1"], [k.box("c", -21.5, 21.5, U - 22, U + 20, 6.8, None, left=47)])
    F.split(k, ("ammo1", "ammo_lid1"), 8)
    F.hole(k, "ammo1", 5, U + 2, 56, 15, 5, 1, (0, 0, 1))
    F.warp(k, ("ammo1", "ammo_rib10"), lambda f, u, l: (f * (1 + 0.24 * max(0, u - U + 12) / 25), u + 1.6 * math.sin(f * 0.31), l + (9 if l > 47 else -1.5) * (max(0, u - U + 18) / 31) ** 1.5 * (0.5 + 0.5 * math.cos(f * 0.09))))
    k.sweep("ammo_flap", curve([(6, U - 15, 56.4), (6.5, U - 13, 60), (8, U - 15, 66), (9, U - 22, 71), (9, U - 27, 71.5)], 2), [(-0.45, -8.5), (0.45, -9.5), (0.45, 7.0), (-0.45, 8.5)], "paint", "tilt", up=(1, 0, 0), smooth=40)

    def flung(f, u, l):                                             # the lid stands open on its inner hinge, twisted
        a = math.radians(98 + 0.9 * f)
        x, y = l - 37.4, u - (U + 12)
        x *= 1 - 0.10 * math.sin(f * 0.13)
        return f + 0.12 * x, U + 12.5 + x * math.sin(a) + y * math.cos(a), 38.4 + x * math.cos(a) - y * math.sin(a)
    F.warp(k, ("ammo_lid1",), flung)
    # the gun beside it: torn off, the stump split open
    k.cut(by["barrel1"], [k.box("c", 168, 320, U - 20, U + 20, 14, None, left=SIDE), k.lathe("c", [(140, 2.5), (175, 2.5)], None, U, SIDE, segs=(28, 8))])
    k.turned.pop("barrel1", None)
    F.split(k, ("barrel", "jacket", "liner"), 6)

    def torn(f, u, l):
        if f > 146:
            a, r, t = math.atan2(u - U, l - SIDE), math.hypot(u - U, l - SIDE), (f - 146) / 22
            petal = 0.5 + 0.5 * math.cos(a * 4 + 0.5)
            wild = 0.55 + 0.45 * math.sin(a * 1.5 + 0.8)
            r += t * t * (1.0 + 8.5 * petal * wild)
            f -= t * (9 * petal * wild + 13 * (1 - petal))
            u, l = U + math.sin(a) * r, SIDE + math.cos(a) * r
        t = max(0, f - 60) / 100
        return f, u + 3 * t * t, l + 6 * t * t
    F.warp(k, ("barrel1", "jacket1", "liner1", "collar11"), torn)

    def kinked(f, u, l):                                            # two sharp kinks where it was struck
        for at_, down, out in ((214, 0.62, 0.10), (152, 0.24, -0.16)):
            if f > at_:
                x, y = f - at_, u - U
                f, u, l = at_ + x * math.cos(down) - y * math.sin(-down) * 1.0, U - x * math.sin(down) + y * math.cos(down), l + x * out
        return f, u, l
    F.warp(k, ("barrel-1", "brake-1"), kinked)
    F.warp(k, ("tie1",), lambda f, u, l: (f + l * 0.25, u + l * 0.12, l))
    F.split(k, ("cover1",), 7)
    F.warp(k, ("cover1",), lambda f, u, l: (f - 9 * (max(0, f + 28) / 46) ** 2, u + 17 * (max(0, f + 28) / 46) ** 1.7 + (l - SIDE) * 0.9 * (max(0, f + 28) / 46) ** 2, l + 3 * (max(0, f + 28) / 46) ** 2))
    F.warp(k, ("arm_rib1", "arm1", "arm_boss1"), lambda f, u, l: (f, u, l + 4.0 * (max(0, u - 380) / 56) ** 2))
    # the aiming head: front broken open, pushed back and over on its bent post, wires hanging out
    F.hole(k, "optic", 14, U + 31, 3, 9.0, 13, 3)

    def crushed(f, u, l):
        t = max(0, min(1, (u - U - 9) / 12))
        a = math.radians(27) * t
        y = u - (U + 12)
        u2 = U + 12 + y * math.cos(a) - l * math.sin(a) * 0.8
        l2 = l * math.cos(a) + y * math.sin(a) * 0.9
        if u > U + 34:
            u2 -= 4.5 * (0.5 + 0.5 * math.sin(f * 0.16 + 1.2))
        return f - 0.35 * max(0, y) * t, u2, l2
    F.warp(k, ("optic",), crushed)
    for i, w in enumerate((((4, U + 26, 6), (16, U + 25, 7), (22, U + 19, 6), (24, U + 13.5, 4), (25, U + 12.8, -3)), ((3, U + 28, 10), (15, U + 29, 13), (21, U + 23, 15), (22, U + 16, 15.5)))):
        F.tube(k, f"wire{i}", curve([*w], 3), 0.65, "rubber", "tilt", (8, 4), up=(0, 0.2, 1))
    F.warp(k, ("console", "screen", "key_box"), lambda f, u, l: (f - 2 * max(0, u - 108) / 30, u - 0.16 * max(0, l + 6) * (u > 106), l))
    for n, r in (("console", 8), ("screen", 8.6), ("screen_frame", 8.2)):
        F.hole(k, n, -36, 124, 5, r, 12, 2)
    F.hole(k, "mast", 12, 270, 8, 5.0, 14, 4, (1, 0, 0.7))
