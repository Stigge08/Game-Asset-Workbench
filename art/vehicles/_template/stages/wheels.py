"""Road wheels shared by the wheeled vehicles: a bolted steel rim with a lugged tyre, and the same tyre without air."""
import math
import random

import bmesh
from mathutils import Matrix, Vector

import vehicle_lib as VL


def circle(r, n, x=0.0, y=0.0, a0=0.0):
    return [(x + r * math.cos(a0 + math.tau * i / n), y + r * math.sin(a0 + math.tau * i / n)) for i in range(n)]


def flat_tyre(v, name, c, bone, s, R, TW, rr):
    """A tyre without air: slumped onto the rim, its outer wall torn away in three places so the rim's flange shows, ragged flaps at the tears, and what is left of the tread blocks. It turns with the wheel."""
    hw, n, bm, rnd = TW / 2, 44, bmesh.new(), random.Random(7)
    P = lambda a, q, x: bm.verts.new(VL.W(c[0] + q * math.sin(a), c[1] + q * math.cos(a), c[2] + s * x))        # noqa: E731
    TEARS = ((0.55, 0.42), (2.75, 0.20), (4.45, 0.46))                                      # middle and half width, radians
    gap = lambda a: max(1 - abs((a - m + math.pi) % math.tau - math.pi) / w for m, w in TEARS)                  # noqa: E731
    lump = [rnd.uniform(-1, 1) for _ in range(11)]

    def tread(a):                                                                          # slack rubber: a few broad dents of uneven size
        k = a / math.tau * 11
        i, u = int(k) % 11, k % 1
        u = u * u * (3 - 2 * u)
        return R * 0.735 + 0.013 * (lump[i] * (1 - u) + lump[(i + 1) % 11] * u)
    rows = []
    for i in range(n):
        a, g = math.tau * i / n, gap(math.tau * i / n)
        r, j = tread(a), rnd.uniform(-1, 1)
        back, mid = hw + 0.020 + 0.008 * rnd.uniform(-1, 1), (r + rr) / 2
        pro = [(rr - .004, -hw * .80), (rr + .012, -hw * .98), (mid - .006, -back), (r - .018, -hw * .97), (r, -hw * .80), (r, 0)]
        if g > 0:                                                                          # torn: the tread ends in a ragged edge over the bare flange
            e = hw * (0.52 + 0.14 * j - 0.16 * min(1, g * 2))
            pro += [(r - .002, e * .6), (r - .008 - .008 * abs(j), e), (r - .024, e - .006), (r - .030, e * .5), (rr + .004, e * .4), (rr - .002, e * .3)]
        else:
            out = hw + 0.026 + 0.010 * j
            pro += [(r, hw * .80), (r - .018, hw * .99), (mid + .012, out), (mid - .004, out + .001), (rr + .016, hw * 1.0), (rr - .004, hw * .80)]
        rows.append([P(a, *q) for q in pro])
    for i in range(n):
        A, B = rows[i], rows[(i + 1) % n]
        for j in range(len(A) - 1):
            bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    v.weighted(v._add(f"{name}_flat", bm, bone, "rubber", 0, 40))
    bm = bmesh.new()
    for i in range(26):                                                                    # tread blocks, worn and some gone
        for row in (1, -1):
            a = math.tau * (i + (0.5 if row < 0 else 0)) / 26
            if rnd.random() < 0.22 or (row > 0 and gap(a) > -0.25):
                continue
            x0, x1, da, h, k = row * hw * .06, row * hw * .80, 0.066, 0.016 + 0.003 * rnd.random(), 0.03 * rnd.uniform(-1, 1)
            lo = [(a - da, x0), (a + da, x0), (a + da + k, x1), (a - da + k, x1)]
            top = [P(p, tread(p % math.tau) + h, x) for p, x in ((a - da * .8, x0 * 1.6), (a + da * .8, x0 * 1.6), (a + da * .8 + k, x1 * .97), (a - da * .8 + k, x1 * .97))]
            low = [P(p, tread(p % math.tau) - .004, x) for p, x in lo]
            bm.faces.new(top)
            for j in range(4):
                bm.faces.new((low[j], low[(j + 1) % 4], top[(j + 1) % 4], top[j]))
    for m, w in TEARS:                                                                     # strips of the wall hanging at both ends of a tear
        for e in (-1, 1):
            a, L, tw = m + e * (w + 0.13), rnd.uniform(.06, .10), rnd.uniform(.08, .11)
            q0, q1, x = rr + .020, tread(a % math.tau) - .016, hw + .014
            ring = [[P(a, q0, x), P(a, q1, x), P(a, q1, x + .009), P(a, q0, x + .009)],
                    [P(a - e * tw * 2, q0 + .012, x + L * .30), P(a - e * tw * 2, q1 - .016, x + L * .22), P(a - e * tw * 2, q1 - .016, x + L * .22 + .008), P(a - e * tw * 2, q0 + .012, x + L * .30 + .008)]]
            m0, h2 = (q0 + q1) / 2 + rnd.uniform(-.015, .015), (q1 - q0) * .36                  # blunt, torn end
            ring.append([P(a - e * tw * 2.7, m0 + dq, x + L * .36 + dx) for dq, dx in ((-h2, 0), (h2, 0), (h2, .013), (-h2, .013))])
            for j in range(4):
                k = (j + 1) % 4
                bm.faces.new((ring[0][j], ring[0][k], ring[1][k], ring[1][j]))
                bm.faces.new((ring[1][j], ring[1][k], ring[2][k], ring[2][j]))
            bm.faces.new(ring[0][::-1])
            bm.faces.new(ring[2])
    v._add(f"{name}_flat_rags", bm, bone, "rubber", 0, 30)


def wheel(v, name, c, bone, s, R, TW, rr, tyre=None):
    """Tyre with two rows of lugs on a dished, bolted steel rim. The outer face points along s x left. tyre: a bone of its own for the rubber."""
    hw = TW / 2
    P = lambda a, b, d: (c[0] + a, c[1] + b, c[2] + s * d)                              # noqa: E731
    rib = lambda r, x: [(r - .006, x), (r, x + .004), (r + .006, x)]                    # noqa: E731
    outer = [*rib(rr + .055, hw * .985), *rib(R - .100, hw * .995)]
    prof = [(rr - .004, -hw * .80), (rr + .03, -hw * .97), (R - .10, -hw), (R - .035, -hw * .90), (R - .024, -hw * .5), (R - .024, hw * .5), (R - .035, hw * .90),
            *[(r, x) for r, x in reversed(outer)], (rr + .03, hw * .965), (rr + .008, hw * .88), (rr - .004, hw * .80)]
    v.weighted(v.lathe(f"{name}_carcass", c, prof, tyre or bone, "rubber", 34, s, 32))
    n, bm = 26, bmesh.new()
    for i in range(n):
        for row in (1, -1):
            a = math.tau * (i + (0.5 if row < 0 else 0)) / n
            t = R * math.pi / n * 0.64
            pro = [(row * -0.010, R - .03, 0), (row * -0.010, R - .003, -.004), (row * 0.006, R, -.006), (row * hw * .84, R - .004, -.008), (row * hw * .95, R - .014, -.010), (row * hw * 1.0, R - .045, -.010),
                   (row * hw * 1.0, R - .088, -.013), (row * hw * .9, R - .06, 0)]
            rot = Matrix.Rotation(a, 4, "X")
            slant = lambda x: 0.10 * x * row                                            # noqa: E731
            f1 = [bm.verts.new(VL.W(*c) + rot @ Vector((s * x, -(t + k) + slant(x), z))) for x, z, k in pro]
            f2 = [bm.verts.new(VL.W(*c) + rot @ Vector((s * x, (t + k) + slant(x), z))) for x, z, k in pro]
            bm.faces.new(f1)
            bm.faces.new(f2)
            for j in range(7):                                                         # the hidden underside stays open
                bm.faces.new((f1[j], f1[j + 1], f2[j + 1], f2[j]))
    v._add(f"{name}_lugs", bm, tyre or bone, "rubber", 0, 30)
    # Rim: bead ring, barrel, dish with eight open holes, centre.
    v.lathe(f"{name}_rim", c, [(rr - .035, -hw * .55), (rr + .006, -hw * .80), (rr + .012, -hw * .86), (rr - .012, -hw * .86), (rr - .045, -hw * .50), (rr - .050, hw * .20), (rr - .052, hw * .33),
                               (rr - .060, hw * .345)], bone, "paint", 32, s, 30)
    v.lathe(f"{name}_bead", c, [(rr - .050, hw * .25), (rr - .034, hw * .80), (rr - .030, hw * .86), (rr + .004, hw * .88), (rr + .010, hw * .82), (rr + .002, hw * .70)], bone, "paint", 32, s, 30)
    # Dish: rolls in from the barrel, a flat band with the holes, then a cone out to the hub.
    d0, d = hw * .10, hw * .34
    v.weighted(v.lathe(f"{name}_dish_out", c, [(rr - .053, hw * .30), (rr - .058, hw * .20), (rr - .066, d0 + .006), (rr - .078, d0)], bone, "paint", 32, s, 60))
    v.sheet(f"{name}_dish", circle(rr - .078, 32), lambda a, b: P(a, b, d0), (0, 0, -s), 0.010, bone, "paint",
            holes=[circle(0.142, 32)] + [circle(0.026, 10, 0.177 * math.sin(math.tau * (i + .5) / 8), 0.177 * math.cos(math.tau * (i + .5) / 8)) for i in range(8)], bevel=0)
    v.weighted(v.lathe(f"{name}_centre", c, [(0.142, d0), (0.134, d0 + .002), (0.124, d0 + .010), (0.112, d - .004), (0.104, d), (0.068, d)], bone, "paint", 32, s, 60))
    v.lathe(f"{name}_hub", c, [(0.072, d + .004), (0.072, d + .030), (0.066, d + .036), (0.050, d + .036), (0.048, d + .052)], bone, "steel", 20, s, 30)
    v.lathe(f"{name}_cap", c, [(0.047, d + .034), (0.047, d + .058), (0.041, d + .064), (0, d + .066)], bone, "paint", 20, s, 30)
    v.bolts(f"{name}_nuts", [(P(0.088 * math.sin(math.tau * i / 8), 0.088 * math.cos(math.tau * i / 8), d - .001), (0, 0, s)) for i in range(8)], 0.011, 0.016, bone, "steel", 6)
    v.bolts(f"{name}_ring_bolts", [(P((rr - .013) * math.sin(math.tau * i / 16), (rr - .013) * math.cos(math.tau * i / 16), hw * .865), (0, 0, s)) for i in range(16)], 0.0085, 0.007, bone, "steel", 6)
    v.cyl(f"{name}_valve", P(0.203, 0.0, hw * .10), P(0.206, 0.0, hw * .30), 0.0075, bone, "rubber", 6)
