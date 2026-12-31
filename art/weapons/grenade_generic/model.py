"""Hand grenade: a round steel body of two pressed halves with a bead where they meet, a cast fuze, a lever over the
shoulder and a pull ring. Millimetres; the origin is the middle of the closed hand, up is the fuze, the lever lies in
front. Made with kit.py."""
import math

import kit

UP = (0, 1, 0)
MID, HIGH, WIDE, POW = -1.5, 34.5, 31.2, 2.25                               # the body's outline: a slightly squared egg


def radius(u):
    return WIDE * max(0.0, 1 - (abs(u - MID) / HIGH) ** POW) ** (1 / POW)


def build(k):
    n = k.seg(36, 14)
    body = []
    for i in range(1, n):
        t = -math.pi / 2 + math.pi * i / n
        u = MID + HIGH * math.copysign(abs(math.sin(t)) ** (2 / POW), math.sin(t))
        if -34.6 < u < 30.5:
            body.append((u, radius(u)))
    if k.hi:                                                                 # the bead at the seam
        body = [p for p in body if abs(p[0] - MID) > 2.6] + [(MID + a, radius(MID + a) + b) for a, b in ((-2.4, 0), (-1.7, 0.1), (-1.1, 0.62), (0, 0.85), (1.1, 0.62), (1.7, 0.1), (2.4, 0))]
        body.sort()
    foot = body[0][1]
    body = [(-35.6, 0), (-35.6, foot - 2.2), (-35.2, foot - 1), *body, (31.4, 13.2), (32.2, 12.6), (32.2, 0)]
    k.lathe("body", body, "olive", 0, 0, segs=(96, 32), d=UP, smooth=50)
    # fuze: threaded collar, neck, cast head with two cheeks that hold the pin
    k.lathe("collar", [(31, 0), (31, 12), (32.4, 12.4), (36, 12.4), (37, 11.6), (37, 0)], "metal", 0, 0, segs=(48, 14), d=UP)
    if k.hi:
        for i in range(12):                                                  # grooves for a spanner, dark in the bake
            a = 2 * math.pi * (i + 0.5) / 12
            k.lathe(f"notch{i}", [(-0.5, 0), (-0.5, 0.75), (0.25, 0.75), (0.25, 0)], "black", 34.3, 12.4 * math.sin(a), segs=(12, 6), d=(math.cos(a), 0, math.sin(a)), at=12.4 * math.cos(a))
    k.lathe("neck", [(36, 0), (36, 9.6), (45, 9.6), (45, 0)], "metal", 0, 0, segs=(40, 12), d=UP)
    k.prism("head", [(-10.5, 42.5, 1.5), (8.5, 42.5, 1.5), (10.5, 47, 1.5), (8.5, 54.6, 2), (-7.5, 54.6, 3), (-10.5, 50, 2)], 7.4, "metal", ch=1.1)
    # lever: hooked over the head, out over the shoulder and down along the body
    path = [(-6.5, 55.6, 0), (4, 56, 0), (11, 55, 0), (17.5, 50.5, 0), (23.5, 42.5, 0), (28.6, 32, 0), (32, 20.5, 0), (33.4, 8, 0), (33.4, -6, 0), (32.6, -17, 0), (34.4, -23, 0)]
    path = kit.curve(path, k.seg(5, 2))

    def section(t):
        w = 7.2 - 1.5 * max(0.0, t - 0.25) / 0.75
        if not k.hi:
            return [(-w, -0.7), (w, -0.7), (w, 0.7), (-w, 0.7)]
        return [(-w, -1.5), (-w + 1.1, -1.5), (-w + 1.3, -0.6), (w - 1.3, -0.6), (w - 1.1, -1.5), (w, -1.5), (w, 0.2), (w - 0.8, 0.7), (-w + 0.8, 0.7), (-w, 0.2)]
    k.sweep("lever", path, section, "lever", up=(1, 0.5, 0), smooth=40)
    for s in (-1, 1):                                                        # ears of the lever, down over the head, with the pin through them
        k.prism(f"ear{s}", [(-6.2, 46, 2.5), (0.2, 46, 2.5), (2.2, 55.8), (-6.2, 55.8)], 0.5, "lever", left=s * 7.9, n=6)
    # pin through the head, its split end bent open on the right, and the ring on the left
    k.lathe("pin", [(-10.5, 0), (-10.5, 1.2), (12.5, 1.2), (12.5, 0)], "steel", 48.5, 0, segs=(14, 5), d=(0, 0, 1), at=-3)
    if k.hi:
        for s in (-1, 1):
            k.sweep(f"split{s}", [(-3, 48.5 + s * 0.4, -9), (-3, 48.5 + s * 0.9, -10.6), (-3 + s * 0.8, 48.5 + s * 3.4, -11.6)], k.ring(0.6, (8, 4)), "steel", up=(1, 0, 0))
    R = 11.5
    m = k.seg(40, 20)
    k.sweep("ring", [(-3 - 0.4 * R + R * math.cos(2 * math.pi * i / m), 48.5 - 0.85 * R + R * math.sin(2 * math.pi * i / m), 12.8 + 5.4 * (1 - math.sin(2 * math.pi * i / m))) for i in range(m)],
            k.ring(1.15, (10, 5)), "steel", closed=True, up=(0, 0, 1), smooth=60)
    for turn in (100, -100):                                                 # lettering laid on the curve, either side
        for word, u, size in (("FRAG", 9.5, 6.4), ("HAND GRENADE", 3.4, 2.5), ("LOT 07-31", -7.5, 2.3)):
            t = k.text(word, 0, u, 1, 0, size, "yellow_ink")
            for v in t.data.vertices if t else ():
                r = radius(v.co.z * 1000) / 1000
                a = math.radians(turn) + v.co.y / r
                r += 0.00022 + v.co.x
                v.co.y, v.co.x = -r * math.cos(a), r * math.sin(a)
