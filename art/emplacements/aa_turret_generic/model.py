"""Heavy anti-air gun of a base: two large cannons in a thick, rounded shield that turns as a whole on an armoured column. The shield is a drum round the tilt axis, so the barrels leave it at the same distance at every angle. See fixed.py for the units."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_template" / "stages"))
import fixed as F  # noqa: E402
from kit import curve  # noqa: E402

PIVOT = 425.0
SIDE = 38.0                                                 # each barrel from the middle
UP = (0, 1, 0)
A0, A1 = -40, 130                                           # the shield, from under the barrels to behind the top
S0, S1 = -25, 99                                            # its slots
IN, OUT = SIDE - 18, SIDE + 18
BACK = 34.0


def rad(l):
    t = max(0.0, (abs(l) - 84) / 34)
    return 96 - 26 * t ** 1.8


rad.breaks = (-110, -100, -91, -84, 84, 91, 100, 110)


def build(k):
    column(k)
    F.console(k, BACK)
    base(k)
    shield(k)
    guns(k)


def column(k):
    F.foot(k, 72)
    k.lathe("column", [(3, 60), (22, 58), (34, 48), (60, 45), (262, 41), (286, 46), (308, 62), (326, 66), (326, 0)], "paint", 0, 0, segs=(56, 20), d=UP, ch=0.8)
    for i, u in enumerate((92, 176)):
        k.lathe(f"column_band{i}", [(u - 8, 0), (u - 8, 50.5), (u - 5.5, 53), (u + 5.5, 53), (u + 8, 50.5), (u + 8, 0)], "metal", 0, 0, segs=(56, 20), d=UP, ch=0.5)
        for j, (f, l) in enumerate(F.ring_at(12, 53, 0.26) if k.hi else ()):
            k.lathe(f"band_bolt{i}_{j}", [(-0.6, 2.0), (1.4, 2.0), (2.0, 1.4)], "steel", u, l, segs=(6, 6), d=(f, 0, l), at=f, smooth=20)
    for i in range(8):                                      # long ribs down the column, thicker webs at foot and head
        yaw = 22.5 + i * 45
        F.gusset(k, f"buttress{i}", 44, 68, 4, 78, yaw, 3.2)
        F.gusset(k, f"buttress_top{i}", 41, 62, 322, 250, yaw, 3.2)
    for i, yaw in enumerate((60, 120, 240, 300)):           # rams that carry the head's weight
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        at = lambda r, u, c=c, s=s: (c * r, u, s * r)       # noqa: E731
        F.tube(k, f"ram{i}", [at(51, 188), at(55, 268)], 5.2, "metal", n=(18, 8), up=(-s, 0, c))
        F.tube(k, f"ram_rod{i}", [at(55, 266), at(58, 312)], 3.0, "steel", n=(14, 6), up=(-s, 0, c))
        F.tube(k, f"ram_nut{i}", [at(54.7, 262), at(55.2, 271)], 6.2, "metal", n=(18, 8), up=(-s, 0, c))
    for i, l in enumerate((-9, -14.5)):                     # power cables up the back
        F.tube(k, f"cable{i}", curve([(-BACK - 24, 122, l), (-52, 128, l), (-49.5, 142, l), (-55, 160, l), (-55, 192, l), (-47, 212, l), (-46, 262, l), (-52, 290, l), (-62, 304, l)], 3), 2.2, "rubber", n=(12, 6), up=(0, 0, 1))
    k.box("console_mount", -BACK - 26, -38, 98, 118, 9, "paint", ch=1.4, r=2)
    k.box("junction", -10, 12, 112, 158, 6, "paint", left=-49, ch=1.2, r=2)
    k.box("junction_lid", -8, 10, 114, 156, 1.0, "metal", left=-55.6, ch=0.4, r=2)
    k.text("690 V", 1, 136, -1, 56.7, 5, "ink")
    for i in range(6):                                      # rungs for the crew that looks after the head
        u = 68 + i * 38
        F.tube(k, f"rung{i}", [(-11, u, 43), (-11, u, 60), (11, u, 60), (11, u, 43)], 1.7, "steel", n=(10, 5))


def base(k):
    """What turns under and behind the shield: turntable, side arms, motors and the two ammunition drums."""
    T = "turn"
    k.lathe("race", [(324, 0), (324, 70), (328, 70), (328, 0)], "steel", 0, 0, T, (56, 20), d=UP)
    k.lathe("turntable", [(328, 0), (328, 76), (331, 79), (336, 79), (339, 75), (339, 0)], "paint", 0, 0, T, (64, 24), d=UP, ch=0.4)
    F.bolts(k, "turn_bolt", F.ring_at(24, 74), 338.4, 1.7, 2.0, node=T)
    for s in (-1, 1):
        k.prism(f"arm{s}", [(-34, 337, 3), (34, 337, 3), (30, 378, 8), (22, PIVOT + 6, 12), (12, PIVOT + 22, 8), (-12, PIVOT + 22, 8), (-22, PIVOT + 6, 12), (-30, 378, 8)], 7, "paint", T, ch=1.6, left=s * 68)
        k.prism(f"arm_foot{s}", [(-40, 337, 2), (40, 337, 2), (36, 346, 2), (-36, 346, 2)], 11, "metal", T, ch=0.8, left=s * 66)
        k.lathe(f"bearing{s}", [(55, 0), (55, 20), (58, 23), (62, 23), (62, 0)], "metal", PIVOT, 0, T, (36, 14), d=(0, 0, s))
        # thick hub cap on the side of the drum, in steps
        k.lathe(f"hub{s}", [(74, 0), (74, 66), (108, 69), (112, 77), (120, 77), (125, 72), (125, 54), (120, 51), (120, 36), (131, 32), (134, 28), (134, 12), (130, 10), (130, 0)], "paint", PIVOT, 0, T, (56, 22), d=(0, 0, s), ch=0.7)
        F.side_bolts(k, f"hub_bolt{s}_", [(63 * math.cos(i * math.pi / 8), PIVOT + 63 * math.sin(i * math.pi / 8)) for i in range(16)], s * 125, 2.3, 2.2, s, node=T)
        F.side_bolts(k, f"hub_nut{s}_", [(20 * math.cos(i * math.pi / 3), PIVOT + 20 * math.sin(i * math.pi / 3)) for i in range(6)], s * 134, 2.6, 2.4, s, node=T)
        k.lathe(f"hub_pin{s}", [(128, 0), (128, 9), (137, 9), (139, 7), (139, 0)], "steel", PIVOT, 0, T, (28, 12), d=(0, 0, s))
        for i in range(6):                                  # strengthening webs on the hub
            a = math.radians(30 + 60 * i)
            c, w = math.cos(a), math.sin(a)
            k.prism(f"hub_web{s}{i}", [(c * 30 - w * 3, PIVOT + w * 30 + c * 3), (c * 53 - w * 3, PIVOT + w * 53 + c * 3), (c * 53 + w * 3, PIVOT + w * 53 - c * 3), (c * 30 + w * 3, PIVOT + w * 30 - c * 3)], 4, "paint", T, ch=0.7, left=s * 122)
        # drum of ammunition behind each gun and its belt to the bearing
        D = (-74, PIVOT - 34)
        k.lathe(f"drum{s}", [(18, 0), (18, 22), (20, 25), (56, 25), (58, 22), (58, 0)], "metal", D[1], 0, T, (36, 14), d=(0, 0, s), at=D[0], ch=0.5)
        for i, l in enumerate((26, 38, 50)):
            k.lathe(f"drum_ring{s}{i}", [(l - 1.6, 0), (l - 1.6, 26.6), (l + 1.6, 26.6), (l + 1.6, 0)], "paint", D[1], 0, T, (36, 14), d=(0, 0, s), at=D[0], ch=0.3)
        k.prism(f"drum_mount{s}", [(-92, 337, 2), (-40, 337, 2), (-52, D[1] - 12, 3), (-92, D[1] - 14, 3)], 4, "paint", T, ch=0.8, left=s * 38)
        way = curve([(-60, D[1] + 22, s * 58), (-44, PIVOT + 8, s * 61), (-26, PIVOT + 27, s * 60), (-8, PIVOT + 30, s * 58)], 4)
        k.sweep(f"chute{s}", way, [(-3.2, -4.0), (3.2, -4.0), (3.2, 4.0), (-3.2, 4.0)], "metal", T, up=(0, 0, 1), smooth=30)
        for i in range(0, len(way) - 1, 2):
            p, q = way[i], way[i + 1]
            k.sweep(f"chute_link{s}{i}", [[x + (y - x) * t for x, y in zip(p, q)] for t in (0.1, 0.9)], [(-4.2, -5.0), (4.2, -5.0), (4.2, 5.0), (-4.2, 5.0)], "metal", T, up=(0, 0, 1), ch=0.4)
        F.tube(k, f"hose{s}", curve([(-52, 338, s * 52), (-54, 356, s * 60), (-40, 392, s * 72), (-30, PIVOT - 6, s * 74)], 4), 2.4, "rubber", T, (12, 6), up=(1, 0, 0))
    k.box("sill", -58, -42, 337, 352, 62, "paint", T, ch=1.6, r=2)
    k.lathe("slew_motor", [(0, 0), (0, 12), (20, 12), (23, 9), (28, 9), (28, 0)], "metal", 339, 0, T, (32, 12), d=UP, at=-68, ch=0.4)


def shield(k):
    S = lambda n, *a, **q: F.shell(k, n, *a[:4], rad, *a[4:], node="turn", pivot=PIVOT, **q)                            # noqa: E731
    S("spine", A0, A1, -IN + 4, IN - 4, 0, 9)
    for s in (-1, 1):
        L = lambda a, b: (a, b) if s > 0 else (-b, -a)                                                                    # noqa: E731, B023
        S(f"slot_low{s}", A0, S0, *L(IN + 1, OUT - 1), 0, 9)
        S(f"slot_top{s}", S1, A1, *L(IN + 1, OUT - 1), 0, 9)
        S(f"rim_in{s}", A0 - 1, A1 + 1, *L(IN - 4, IN + 1), 4.5, 15, "metal", ch=1.0)                                  # heavy rims beside the slot
        S(f"rim_out{s}", A0 - 1, A1 + 1, *L(OUT - 1, OUT + 4), 4.5, 15, "metal", ch=1.0)
        for i, (a, b) in enumerate(((A0, 11), (13, 68), (70, A1))):                                                      # three cheek plates with seams between them
            S(f"cheek{s}{i}", a, b, *L(OUT + 4, 112), 2.0 if i == 1 else 0, 9, ch=1.2)
        S(f"backing{s}", A0 + 2, A1 - 2, *L(OUT + 5, 110), -7.5, 2.5, "black", ch=0)
        S(f"cheek_add{s}", 19, 60, *L(66, 85), 7.5, 7, ch=1.6)                                                           # bolted-on armour
        S(f"lip{s}", A0 - 1.5, A0 + 3, *L(OUT + 4, 108), 3.5, 14, "metal", ch=1.0)
        F.drum_bolts(k, f"cheek_bolt{s}_", [(a, s * l) for a in (23, 39.5, 56) for l in (69, 82)], rad, PIVOT, 7.5, 1.9, 1.8)
        F.drum_bolts(k, f"plate_bolt{s}_", [(a, s * l) for a in (-32, 4, 77, 122) for l in (66, 76, 86)], rad, PIVOT, 0, 1.7, 1.6)
        F.drum_bolts(k, f"rim_bolt{s}_", [(a, s * l) for a in range(-32, 128, 16) for l in (OUT + 1.5, IN - 1.5)], rad, PIVOT, 4.5, 1.3, 1.3)
    # over the middle: a hooded sight, and the lamp that tells whose it is
    S("sight_hood", 52, 74, -13, 13, 17, 19, ch=1.8)
    S("sight_face", 48.5, 53, -10.5, 10.5, 13, 14, "metal", ch=0.6)
    for i, l in enumerate((-5.4, 5.4)):
        t = math.radians(50)
        f, u, d = math.cos(t) * 102, PIVOT + math.sin(t) * 102, (math.sin(t), -math.cos(t), 0)
        k.lathe(f"lens_rim{i}", [(-2, 4.6), (2.6, 4.6), (2.6, 3.7), (1.4, 3.7), (1.4, 0)], "metal", u, l, "turn", (24, 10), d=d, at=f)
        k.lathe(f"lens{i}", [(1.2, 3.7), (1.7, 3.7), (2.1, 2.2), (2.2, 0)], "lens", u, l, "turn", (24, 10), d=d, at=f)
    t = math.radians(108)
    f, u = math.cos(t) * 96, PIVOT + math.sin(t) * 96
    k.box("lamp_base", f - 10, f + 10, u - 3, u + 4, 10, "metal", "turn", ch=1.0, r=1.5)
    k.lathe("lamp", [(3, 7.6), (9, 7.3), (13.5, 5.0), (15.5, 0)], "lamp", u, 0, "turn", (24, 10), d=UP, at=f)


def guns(k):
    N, U = "tilt", PIVOT
    k.lathe("trunnion", [(-76, 0), (-76, 13), (76, 13), (76, 0)], "steel", U, 0, N, (32, 12), d=(0, 0, 1))
    k.box("yoke", -14, 26, U - 12, U + 12, 25, "metal", N, ch=1.4, r=2)
    for s in (-1, 1):
        L = s * SIDE
        k.prism(f"receiver{s}", [(-42, U - 13, 3), (66, U - 15, 3), (66, U + 15, 3), (-36, U + 15, 3), (-42, U + 8, 3)], 14.5, "metal", N, ch=1.4, left=L)
        F.shell(k, f"cover{s}", -66, 100, L - 17.4, L + 17.4, lambda_rad, -11.8, 4, "metal", N, U, ch=0.5)                # closes the slot behind the barrel
        k.lathe(f"collar{s}", [(74, 0), (74, 17), (90, 17), (94, 15.6), (94, 0)], "paint", U, L, N, (36, 14), ch=0.7)
        k.lathe(f"sleeve{s}", [(90, 15.2), (102, 15.2), (103.5, 13.6), (111, 13.6), (112.5, 15.2), (120, 15.2), (121.5, 13.6), (129, 13.6), (130.5, 15.2), (138, 15.2), (139.5, 13.6), (147, 13.6), (148.5, 15.6), (170, 15.6), (175, 12.6)], "metal", U, L, N, (36, 12))
        k.lathe(f"barrel{s}", [(168, 12.6), (204, 11.8), (205.5, 13.2), (213, 13.2), (214.5, 11.6), (236, 11.2)], "metal", U, L, N, (32, 12))
        k.lathe(f"brake{s}", [(226, 11.2), (229, 15.4), (233, 16.4), (263, 16.4), (270, 15.2), (270, 8.2), (244, 7.6), (244, 0)], "metal", U, L, N, (36, 14))
        k.lathe(f"bore{s}", [(244.2, 7.5), (244.6, 7.5), (244.6, 0)], "black", U, L, N, (16, 8))
        if k.hi:
            brake = next(o for o in k.parts if o.name == f"brake{s}")
            for i in range(2):
                k.cut(brake, [k.box("c", 238 + i * 14, 246 + i * 14, U - 6.5, U + 6.5, 18, None, left=L, r=2.4)])
        for i, v in enumerate((-1, 1)):                    # recoil rams over and under the barrel, in line with the slot
            F.tube(k, f"recoil{s}{i}", [(70, U + v * 18.6, L), (134, U + v * 18.6, L)], 4.4, "paint", N, (18, 8), up=(0, 0, 1))
            F.tube(k, f"recoil_rod{s}{i}", [(132, U + v * 18.6, L), (162, U + v * 18.6, L)], 2.6, "steel", N, (12, 6), up=(0, 0, 1))
        k.box(f"clamp{s}", 156, 167, U - 24, U + 24, 8, "paint", N, ch=1.2, left=L, r=4)


def lambda_rad(l):
    return 96.0


lambda_rad.breaks = ()
