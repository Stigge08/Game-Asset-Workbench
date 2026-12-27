"""The Engineer's sentry gun: a small machine gun on three folding legs that finds its own targets. Millimetres from the
ground under its middle. Made with the weapon kit and fixed.py."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_template" / "stages"))
import fixed as F  # noqa: E402
from kit import curve  # noqa: E402

U = 860.0
UP = (0, 1, 0)
LEGS = (("leg_a", 180), ("leg_b", 300), ("leg_c", 60))


def build(k):
    stand(k)
    head(k)
    gun(k)
    feed(k)
    eye(k)
    if k.variant == "wreck":
        wreck(k)


def stand(k):
    k.lathe("column", [(250, 0), (250, 26), (262, 30), (560, 30), (566, 34), (640, 34), (640, 0)], "metal", 0, 0, segs=(40, 14), d=UP)
    k.lathe("collar", [(520, 32), (520, 52), (526, 56), (590, 56), (596, 52), (596, 32)], "paint", 0, 0, segs=(48, 16), d=UP)
    k.lathe("slider", [(300, 31), (300, 42), (304, 45), (336, 45), (340, 42), (340, 31)], "paint", 0, 0, segs=(48, 16), d=UP)
    k.lathe("slider_knob", [(40, 9), (58, 9), (60, 13), (74, 13), (76, 10), (76, 0)], "rubber", 320, 0, segs=(24, 10), d=(1, 0, 0))
    k.lathe("race", [(636, 0), (636, 64), (642, 70), (668, 70), (674, 62), (674, 0)], "metal", 0, 0, segs=(56, 18), d=UP)
    F.bolts(k, "race_bolt", F.ring_at(8, 62, 0.3), 673, 4.6, 4)
    for n, yaw in LEGS:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        at = lambda r, u, side=0.0: (c * r - s * side, u, s * r + c * side)                                         # noqa: E731
        for q in (-1, 1):
            k.sweep(f"lug_{n}{q}", [at(48, 558, q * 17), at(80, 558, q * 17)], [(-3.5, -20), (3.5, -20), (3.5, 20), (-3.5, 20)], "paint", ch=1.5)
        k.sweep(f"upper_{n}", [at(62, 562), at(228, 300)], [(-12.5, -10), (12.5, -10), (12.5, 10), (-12.5, 10)], "paint", n, ch=3)
        k.sweep(f"lower_{n}", [at(212, 325), at(392, 41)], k.ring(8.5, (20, 8)), "steel", n, smooth=60)
        k.sweep(f"clamp_{n}", [at(219, 314), at(240, 281)], [(-17, -14), (17, -14), (17, 14), (-17, 14)], "metal", n, ch=3.5)
        k.lathe(f"clamp_knob_{n}", [(14, 5), (24, 5), (25, 10), (35, 10), (36, 0)], "rubber", at(229, 298, 0)[1], at(229, 298)[2], n, (20, 8), d=(-s, 0, c), at=at(229, 298)[0])
        k.lathe(f"pin_{n}", [(-23, 0), (-23, 6), (23, 6), (23, 0)], "steel", 560, at(66, 0)[2], None, (18, 8), d=(-s, 0, c), at=at(66, 0)[0])
        k.sweep(f"stay_{n}", [at(42, 320), at(188, 366)], [(-6, -3), (6, -3), (6, 3), (-6, 3)], "steel", n, ch=1)
        k.lathe(f"foot_{n}", [(0, 0), (0, 40), (5, 45), (13, 42), (19, 20), (32, 16), (40, 12), (40, 0)], "rubber", 0, at(400, 0)[2], n, (32, 12), d=UP, at=at(400, 0)[0])


def head(k):
    T = "turn"
    k.lathe("turntable", [(676, 0), (676, 60), (680, 63), (694, 63), (697, 58), (697, 0)], "paint", 0, 0, T, (48, 16), d=UP)
    k.box("yoke_base", -48, 48, 694, 708, 108, "paint", T, ch=3.5, r=6)
    for s in (-1, 1):
        k.prism(f"yoke{s}", [(-48, 696, 5), (48, 696, 5), (46, 730, 14), (27, 838, 10), (24, 874, 18), (-24, 874, 18), (-27, 838, 10), (-46, 730, 14)], 7.5, "paint", T, ch=2.5, left=s * 101)
        k.lathe(f"yoke_cap{s}", [(107, 0), (107, 22), (113, 22), (115, 19), (115, 0)], "steel", U, 0, T, (32, 12), d=(0, 0, s))
    k.lathe("motor", [(0, 0), (0, 20), (26, 20), (29, 17), (29, 0)], "metal", 706, -58, T, (32, 12), d=UP, at=0)
    k.box("battery", -21, 21, 707, 733, 30, "metal", T, left=30, ch=4, r=5)


def gun(k):
    N = "tilt"
    k.lathe("trunnion", [(-94, 0), (-94, 15), (94, 15), (94, 0)], "steel", U, 0, N, (28, 10), d=(0, 0, 1))
    k.prism("housing", [(-190, U - 66, 8), (146, U - 74, 10), (158, U - 58, 8), (158, U + 50, 10), (138, U + 72, 12), (-150, U + 74, 14), (-190, U + 46, 10)], 72, "paint", N, ch=6, segs=3)
    k.prism("lid", [(-146, U + 70, 3), (118, U + 70, 3), (110, U + 90, 7), (-140, U + 92, 7)], 60, "paint", N, ch=4)
    for i in range(k.seg(5, 0)):
        k.box(f"lid_rib{i}", -118 + i * 46, -104 + i * 46, U + 88, U + 95, 46, "paint", N, ch=2, r=2)
    k.box("back_plate", -197, -187, U - 50, U + 40, 54, "metal", N, ch=2.5, r=8)
    for i in range(k.seg(4, 0)):
        k.box(f"vent{i}", -199, -194, U - 34 + i * 17, U - 26 + i * 17, 34, "black", N, r=2)
    k.lathe("jacket", [(150, 34), (158, 36), (170, 31), (318, 28), (326, 32), (338, 32), (340, 24)], "metal", U, 0, N, (36, 12))
    if k.hi:
        j = next(o for o in k.parts if o.name == "jacket")
        for i in range(5):
            for a in range(6):
                t = math.pi / 6 + a * math.pi / 3
                k.cut(j, [k.lathe("c", [(24, 8.5), (40, 8.5)], None, U, 0, segs=(16, 6), d=(0, math.sin(t), math.cos(t)), at=192 + i * 27)])
        k.lathe("liner", [(160, 26.5), (322, 25.5)], "black", U, 0, N, (24, 8))
    k.lathe("barrel", [(336, 16), (560, 14.5)], "metal", U, 0, N, (32, 9))
    k.lathe("brake", [(548, 17), (553, 23), (612, 25), (620, 21), (620, 9), (570, 9), (570, 0)], "metal", U, 0, N, (36, 10))
    if k.hi:
        b = next(o for o in k.parts if o.name == "brake")
        for i in range(3):
            k.cut(b, [k.box("c", 565 + i * 15, 573 + i * 15, U - 12, U + 12, 32, None, r=3)])
    k.box("front_sight", 326, 338, U + 28, U + 50, 5, "metal", N, ch=2)
    # carrying handle on top
    k.sweep("handle", curve([(-70, U + 88, 0), (-66, U + 122, 0), (-40, U + 132, 0), (50, U + 132, 0), (76, U + 122, 0), (80, U + 88, 0)], k.seg(5, 2)), k.ring(9, (20, 7)), "rubber", N, smooth=60)


def feed(k):
    N = "tilt"
    k.box("ammo", -106, 72, U - 112, U + 34, 34, "paint", N, left=172, ch=6, r=10)
    k.box("ammo_lid", -110, 76, U + 30, U + 46, 37, "paint", N, left=172, ch=4, r=6)
    way = curve([(-18, U + 40, 168), (-18, U + 72, 150), (-18, U + 86, 118), (-18, U + 88, 90), (-18, U + 74, 58)], k.seg(6, 3))
    k.sweep("chute", way, [(-7, -32), (7, -32), (7, 32), (-7, 32)], "metal", N, up=(1, 0, 0), smooth=40)
    for i in range(1, len(way) - 1, 2):                                                     # its links, one overlapping the next
        p, q = way[i], way[i + 1]
        k.sweep(f"chute_link{i}", [[a + (b - a) * x for a, b in zip(p, q)] for x in (0.05, 0.95)], [(-10, -37), (10, -37), (10, 37), (-10, 37)], "metal", N, up=(1, 0, 0), ch=1.6)
    k.box("feed_port", -64, 28, U + 80, U + 98, 15, "metal", N, left=50, ch=2, r=4)
    for i, f in enumerate((-101, 56)):                                                      # carries the box, in front of the yoke and behind it
        k.box(f"ammo_arm{i}", f, f + 10, U + 8, U + 28, 36, "metal", N, left=106, ch=1.5)
    for i, f in enumerate((-72, 40)):
        k.box(f"ammo_rib{i}", f - 6, f + 6, U - 100, U + 24, 3, "paint", N, left=207, ch=1.5)
    k.text("160 RDS", -17, U - 30, 1, 206, 16, "ink", N)
    if k.hi:
        k.box("ammo_latch", -32, -2, U + 12, U + 42, 3.5, "steel", N, left=209, ch=1.2, r=3)


def eye(k):
    N = "tilt"
    k.prism("eye_box", [(4, U - 10, 8), (122, U - 10, 8), (122, U + 70, 8), (4, U + 70, 14)], 34, "metal", N, left=-108, ch=4)
    k.prism("eye_hood", [(96, U + 66), (150, U + 66), (150, U + 71), (96, U + 75)], 36, "metal", N, left=-108, ch=1.2)
    k.lathe("lens_rim", [(120, 27), (134, 27), (134, 22), (128, 22), (128, 0)], "steel", U + 36, -114, N, (32, 12))
    k.lathe("lens", [(127, 21.5), (129, 21.5), (131, 12), (131.6, 0)], "lens", U + 36, -114, N, (32, 12))
    k.lathe("laser_rim", [(120, 11), (130, 11), (130, 8), (127, 8), (127, 0)], "steel", U + 6, -90, N, (20, 8))
    k.lathe("laser", [(126, 7.8), (128, 7), (128.4, 0)], "red", U + 6, -90, N, (20, 8))
    F.tube(k, "eye_cable", curve([(6, U + 24, -112), (-26, U + 22, -114), (-46, U + 34, -100), (-52, U + 40, -70)], 3), 6, "rubber", N, (12, 6))
    k.lathe("aerial_foot", [(0, 9), (22, 8), (26, 5), (40, 4.5), (40, 0)], "rubber", U + 70, -48, N, (18, 7), d=UP, at=-150)
    k.sweep("aerial", [(-150, U + 105, -48), (-160, U + 220, -48), (-178, U + 330, -48)], k.ring(2.6, (10, 5)), "rubber", N, smooth=60)
    k.lathe("lamp_rim", [(0, 0), (0, 14), (16, 14), (18, 32), (30, 32), (30, 28), (26, 28)], "steel", U + 88, -24, N, (32, 12), d=UP, at=-122)
    k.lathe("lamp", [(26, 27.5), (56, 26), (74, 17), (81, 0)], "lamp", U + 88, -24, N, (32, 12), d=UP, at=-122)


def wreck(k):
    """Hit from the right: one leg folded under and everything tipped over it, the ammunition box burst, the barrel kinked, the housing torn open.
    It lies as one piece: the game turns the whole wreck, never its head."""
    F.drop(k, ("handle", "lamp", "laser", "eye_hood", "aerial", "lid_rib", "ammo_latch", "ammo_rib1", "chute", "feed_port", "text", "clamp_knob_leg_b", "front_sight", "eye_cable"))
    rim = next(o for o in k.parts if o.name == "lens_rim")
    rim.name = "ring"                                                                       # the ring stays, its glass goes
    F.drop(k, ("lens",))
    k.turned.pop("lens_rim", None)
    by = {o.name: o for o in k.parts}
    N = "tilt"
    # the ammunition box: open, empty, its outer wall blown out and folded down, the lid flung over its inner hinge
    k.cut(by["ammo"], [k.box("c", -97, 63, U - 100, U + 60, 26, None, left=172)])
    F.split(k, ("ammo", "ammo_lid"), 26)
    F.hole(k, "ammo", 6, U + 2, 206, 52, 18, 1, (0, 0, 1))
    F.warp(k, ("ammo", "ammo_rib0"), lambda f, u, l: (f + (f + 17) * 0.26 * max(0, u - U + 60) / 94, u + 6 * math.sin(f * 0.08), l + (34 if l > 172 else -5) * (max(0, u - U + 80) / 114) ** 1.5 * (0.5 + 0.5 * math.cos(f * 0.024)))
           if u > U - 105 else (f, u, l))
    k.sweep("ammo_flap", curve([(8, U - 58, 206), (10, U - 52, 220), (14, U - 58, 242), (18, U - 84, 258), (18, U - 104, 260)], 2), [(-1.6, -31), (1.6, -34), (1.6, 25), (-1.6, 31)], "paint", N, up=(1, 0, 0), smooth=40)

    def flung(f, u, l):
        a = math.radians(104 + 0.22 * f)
        x, y = l - 136, u - (U + 34)
        x *= 1 - 0.12 * math.sin(f * 0.035)
        return f + 0.14 * x, U + 36 + x * math.sin(a) + y * math.cos(a), 139 + x * math.cos(a) - y * math.sin(a)
    F.warp(k, ("ammo_lid",), flung)
    # the barrel: struck twice, two sharp kinks
    F.split(k, ("barrel",), 14)

    def kinked(f, u, l):
        for at_, down, out in ((476, 0.70, 0.10), (398, 0.30, -0.20)):
            if f > at_:
                x, y = f - at_, u - U
                f, u, l = at_ + x * math.cos(down) + y * math.sin(down), U - x * math.sin(down) + y * math.cos(down), l + x * out
        return f, u, l
    F.warp(k, ("barrel", "brake"), kinked)
    # the cover hangs on its rear hinge, curled up and twisted
    F.split(k, ("lid",), 22)
    F.warp(k, ("lid",), lambda f, u, l: (f - 34 * (max(0, f + 120) / 230) ** 2, u + 104 * (max(0, f + 120) / 230) ** 1.7 + l * 0.75 * (max(0, f + 120) / 230) ** 1.5 - 10 * (abs(l) / 60) ** 2 * (max(0, f + 120) / 230), l * (1 - 0.12 * max(0, f + 120) / 230)))
    k.box("hinge", -150, -112, U + 70, U + 80, 46, "steel", N, ch=2)
    # the housing: one large tear with its edges bent out, and two small hits
    F.hole(k, "housing", 60, U + 2, 72, 40, 24, 1, (0, 0, 1))
    F.hole(k, "housing", -90, U + 20, -72, 30, 24, 4, (0, 0, 1))
    F.hole(k, "housing", -20, U - 34, -72, 11, 20, 2, (0, 0, 1))
    F.shards(k, "shard_l", (60, U + 2, 72), 39, 20, (0, 0, 1), N, n=6, w=1.2, seed=1)
    F.shards(k, "shard_r", (-90, U + 20, -72), 29, 16, (0, 0, -1), N, n=6, w=1.2, seed=2)
    # the eye: caved in at the front, its ring knocked askew, wires hanging out
    F.split(k, ("eye_box",), 20)
    F.hole(k, "eye_box", 120, U + 34, -110, 25, 34, 2)

    def caved(f, u, l):
        x = max(0, f - 4) / 118
        return f - 22 * x * (0.5 + 0.5 * math.sin(u * 0.09)), U + 26 + (u - U - 26) * (1 - 0.34 * x) - 20 * x * x, l + (12 * math.sin(f * 0.06) + 0.18 * (u - U - 26)) * x
    F.warp(k, ("eye_box",), caved)
    F.warp(k, ("ring",), lambda f, u, l: (f - 6 + 0.5 * (u - U - 36), u - 24 - 0.3 * (f - 127), l - 9))
    for i, w in enumerate((((60, U + 24, -106), (112, U + 26, -100), (134, U + 4, -96), (140, U - 30, -98), (150, U - 44, -108)), ((60, U + 14, -118), (110, U + 8, -124), (126, U - 16, -130), (124, U - 48, -126)))):
        F.tube(k, f"wire{i}", curve([*w], 3), 3.0, "rubber", N, (8, 4), up=(0, 0.2, 1))
    # leg b has folded at its clamp: all the rest tips 15 degrees over the line between the other two feet
    A, c, s = math.radians(15), math.cos(math.radians(300)), math.sin(math.radians(300))

    def tip(f, u, l):
        d = f * c + l * s + 200
        m = d * math.cos(A) + u * math.sin(A) - d
        return f + c * m, u * math.cos(A) - d * math.sin(A), l + s * m
    knee = tip(c * 215, 320, s * 215)
    far = math.sqrt(336 ** 2 - (knee[1] - 26) ** 2)
    turn = math.radians(300 + 180 - 24)                                 # back under the gun, a little to one side
    end = (knee[0] + far * math.cos(turn), 26.0, knee[2] + far * math.sin(turn))
    ax = [(b - a) / 336 for a, b in zip(knee, end)]
    side = (-math.sin(turn), 0.0, math.cos(turn))
    up_ = (ax[2] * side[1] - ax[1] * side[2], ax[0] * side[2] - ax[2] * side[0], ax[1] * side[0] - ax[0] * side[1])
    old = (180 / 336.2, -284 / 336.2)                                   # along the leg before: outwards, up

    def folded(f, u, l):
        r, q = f * c + l * s, -f * s + l * c
        x, y = r - 212, u - 325
        along, off = x * old[0] + y * old[1], -x * old[1] + y * old[0]
        return tuple(knee[i] + ax[i] * along + up_[i] * off + side[i] * q for i in range(3))
    F.warp(k, ("lower_leg_b",), folded)
    F.warp(k, ("foot_leg_b",), lambda f, u, l: (f - 400 * c + end[0], u, l - 400 * s + end[2]))
    F.warp(k, tuple(o.name for o in k.parts if not o.name.startswith(("lower_leg_b", "foot_leg_"))), tip)
