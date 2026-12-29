"""Pack and harness, fitted to one character: always the same vertices, laid on that one's clothes.
Points are (fwd, up, left) in metres from the ground between the feet, in the characters' rest pose."""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = np.array
W = lambda p: Vector((p[2], -p[0], p[1]))                                    # noqa: E731
F = lambda v: A([-v.y, v.z, v.x])                                            # noqa: E731


class Hull:
    """The clothed bodies, without arms and heads: where a strap can lie."""
    def __init__(self, bodies):
        self.trees = {}
        for key in ("torso", "l", "r"):
            co, fa = [], []
            for pts, faces, lead in bodies:
                if key == "torso":
                    ok = [not any(k in g for k in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky", "head", "neck")) for g in lead]
                else:
                    ok = [p[0] * (1 if key == "l" else -1) > -0.02 and p[2] < 1.12 and not any(k in g for k in ("arm", "hand", "thumb", "index", "middle", "ring", "pinky")) for g, p in zip(lead, pts)]       # with coat tails
                o = len(co)
                co += [Vector(p) for p in pts]
                fa += [[o + i for i in f] for f in faces if all(ok[i] for i in f)]
            self.trees[key] = BVHTree.FromPolygons(co, fa)

    def out(self, key, c, d, far=0.6):
        """How far the outermost surface is from c along d."""
        d = d / np.linalg.norm(d)
        h = self.trees[key].ray_cast(W(c + d * far), W(-d), far)
        return far - h[3] if h[0] is not None else 0.02


def spread(points, step=0.022):
    """A smooth curve through the points, in even steps."""
    P = [A(p, float) for p in points]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    fine = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, 24, endpoint=i == len(P) - 3):
            a, b, c, d = P[i - 1:i + 3]
            fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    s = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(fine, fine[1:])])])
    n = max(3, round(s[-1] / step))
    return [A([np.interp(q, s, [p[k] for p in fine]) for k in range(3)]) for q in np.linspace(0, s[-1], n + 1)]


def drape(hull, key, points, centre, gap, loop=False, far=0.6):
    """Lay a line on the body: outermost surface as seen from centre(p), bridging hollows as tight webbing does.
    far: what stands out further, such as a pouch, is left on top of the strap."""
    P = spread(points)
    if loop:
        P = P[:-1]
    c = [A(centre(p), float) for p in P]
    d = [(p - q) / np.linalg.norm(p - q) for p, q in zip(P, c)]
    r0 = [max(hull.out(key, q + t, e, far) for t in ([0, 0, 0], [0, 0.018, 0], [0, -0.018, 0])) + gap for q, e in zip(c, d)]
    r = list(r0)
    n = len(r)
    for _ in range(14):
        r = [max(r0[i], (r[i - 1 if i or loop else 0] + r[(i + 1) % n if loop else min(n - 1, i + 1)]) / 2) for i in range(n)]
    return [q + e * k for q, e, k in zip(c, d, r)], d


class Kit:
    def __init__(self):
        self.v, self.f, self.part = [], [], []

    def add(self, pts, faces, part):
        o = len(self.v)
        self.v += [A(p, float) for p in pts]
        self.f += [[o + i for i in f] for f in faces]
        self.part += [part] * len(faces)

    def ribbon(self, P, N, w, t, part, loop=False):
        n, pts = len(P), []
        for i in range(n):
            a, b = P[i - 1 if i or loop else 0], P[(i + 1) % n if loop else min(n - 1, i + 1)]
            d = (b - a) / np.linalg.norm(b - a)
            u = N[i] - d * d.dot(N[i])
            u /= np.linalg.norm(u)
            x = np.cross(d, u)
            pts += [P[i] + x * w / 2, P[i] + x * w / 2 + u * t, P[i] - x * w / 2 + u * t, P[i] - x * w / 2]
        q = [[4 * i + k, 4 * i + (k + 1) % 4, 4 * ((i + 1) % n) + (k + 1) % 4, 4 * ((i + 1) % n) + k] for i in range(n if loop else n - 1) for k in range(4)]
        self.add(pts, q + ([] if loop else [[3, 2, 1, 0], [4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1]]), part)

    def loft(self, rings, part, caps=True):
        n = len(rings[0])
        q = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(len(rings) - 1) for i in range(n)]
        self.add([p for r in rings for p in r], q + ([list(range(n))[::-1], [(len(rings) - 1) * n + i for i in range(n)]] if caps else []), part)

    def slab(self, c, x, y, size, part, r=0.25):
        """A cushion-edged slab at c, its face spanned by x and y."""
        c, x, y = A(c, float), A(x, float), A(y, float)
        x /= np.linalg.norm(x)
        y = y - x * x.dot(y)
        y /= np.linalg.norm(y)
        z = np.cross(x, y)
        a, b, t = size[0] / 2, size[1] / 2, size[2]
        k = r * min(a, b)
        out = [(a - k, b), (-a + k, b), (-a, b - k), (-a, -b + k), (-a + k, -b), (a - k, -b), (a, -b + k), (a, b - k)]
        self.loft([[c + x * p * s + y * q * s + z * h for p, q in out] for h, s in ((0, 1), (t * 0.6, 1), (t, 0.88))], part)


def make(spec, hull, empty=0.0):
    """empty 1: the canopy is out, the lower half of the pack hangs open and flat."""
    k, H, P = Kit(), spec["harness"], spec["pack"]
    gap = H["gap"]
    torso = lambda p: (0.02 if p[0] > 0 else -0.02, min(p[1], 1.40), p[2] * 0.35 if p[1] < 1.40 else p[2] * 0.8)          # noqa: E731
    marks = {}
    for s, n in ((1, "l"), (-1, "r")):
        web, N = drape(hull, "torso", [(-0.17, 1.47, s * 0.12), (-0.07, 1.57, s * 0.145), (0.03, 1.59, s * 0.150), (0.13, 1.52, s * 0.155), (0.21, 1.40, s * 0.155), (0.22, 1.26, s * 0.160), (0.18, 1.13, s * 0.175), (0.09, 1.04, s * 0.205)], torso, gap)
        k.ribbon(web, N, H["web"], H["thick"], "web")
        yoke = range(1, round(len(web) * 0.42))
        k.ribbon([web[i] - N[i] * 0.005 for i in yoke], [N[i] for i in yoke], 0.078, 0.008, "pad")                                   # padding under the strap on the shoulder
        top = round(len(web) * 0.30)
        marks[f"riser_{n}"] = web[top] + N[top] * 0.012
        at = lambda up: round(len(web) * 0.36) if up > 1.2 else len(web) - 3
        for up, size in ((marks[f"riser_{n}"][1] - 0.035, (0.056, 0.050, 0.012)), (1.05, (0.060, 0.060, 0.010))):               # steel: where the risers sit, and at the hip
            i = at(up)
            k.slab(web[i] + N[i] * H["thick"], web[min(i + 1, len(web) - 1)] - web[i - 1], np.cross(N[i], web[min(i + 1, len(web) - 1)] - web[i - 1]), size, "metal")
        i = round(len(web) * 0.66)
        k.slab(web[i] + N[i] * 0.003, web[i + 1] - web[i - 1], np.cross(N[i], web[i + 1] - web[i - 1]), (0.115, 0.048, 0.042), "handle" if s < 0 else "handle2", 0.5)
        hip, N = drape(hull, "torso", [(0.09, 1.04, s * 0.205), (0.0, 1.045, s * 0.23), (-0.09, 1.07, s * 0.19), (-0.16, 1.10, s * 0.14), (-0.18, 1.12, s * 0.09)], torso, gap, far=0.165)
        k.ribbon(hip, N, H["web"], H["thick"], "web")
        q = [2 * math.pi * i / 16 for i in range(17)]
        leg, N = drape(hull, n, [(0.16 * math.cos(a), 0.925 + 0.050 * math.sin(a) + 0.045 * math.cos(a), s * (0.105 + 0.16 * math.sin(a))) for a in q], lambda p: (0.0, p[1], s * 0.105), gap, loop=True, far=0.165)
        leg = [A([p[0], p[1], s * max(0.030, p[2] * s)]) for p in leg]        # one loop for each thigh, side by side
        k.ribbon(leg, N, H["web"] * 1.25, H["thick"] * 2, "pad", loop=True)
        i = 2
        k.slab(leg[i] + N[i] * 0.008, np.cross(N[i], [0, 1, 0]), (0, 1, 0), (0.05, 0.056, 0.010), "metal")
    chest, N = drape(hull, "torso", [(0.2, 1.375, 0.155), (0.23, 1.37, 0.08), (0.24, 1.37, 0), (0.23, 1.37, -0.08), (0.2, 1.375, -0.155)], torso, gap + 0.003)
    k.ribbon(chest, N, H["web"], H["thick"], "web")
    i = len(chest) // 2 + 2
    k.slab(chest[i] + N[i] * 0.004, chest[i + 1] - chest[i - 1], (0, 1, 0), (0.05, 0.056, 0.010), "metal")

    # -------------------------------------------------------- the pack, against the backs
    ups = np.linspace(P["bottom"], P["top"], 15)
    back = [max(hull.out("torso", A([-0.02, u, x]), A([-1, 0, 0])) for x in (-0.12, -0.06, 0, 0.06, 0.12)) + 0.02 + P["gap"] for u in ups]
    line = np.poly1d(np.polyfit(ups, back, 2))
    snug = [min(back[max(0, i - 1):i + 2]) - 0.006 for i in range(len(back))]          # the padded side lies against him
    lift = max(b - line(u) for u, b in zip(ups, back))
    face = lambda u: -(line(u) + lift * 0.25)                                 # noqa: E731  a smooth curve that follows the backs

    def body(u0, u1, w0, w1, d0, d1, part, n=9, puff=0.018, ends=(1, 1), close=False):
        rings = []
        for j in range(n):
            t = j / (n - 1)
            u, w, d = u0 + (u1 - u0) * t, w0 + (w1 - w0) * t, d0 + (d1 - d0) * t
            e = min(1, 4.2 * t if ends[0] else 0.62 + 3 * t, 4.2 * (1 - t) if ends[1] else 0.62 + 3 * (1 - t))      # an inner end is only a shallow crease
            e = 0.62 + 0.38 * math.sin(e * math.pi / 2)                      # round top and bottom edge
            w, d, f = w / 2 * (0.90 + 0.10 * e), d * e, face(u)
            c = min(0.045, d * 0.42)
            bulge = puff * math.sin(math.pi * t)
            half = [(0, w - 0.012), (-0.012, w), (-d + c, w), (-d + c * 0.3, w - c * 0.35), (-d - bulge * 0.45, w - c * 1.1), (-d - bulge, w * 0.36)]
            if close:                                                        # the first point is the side towards him
                half[0] = (-float(np.interp(u, ups, snug)) - f, half[0][1])
            rings.append([A([f + a, u, b]) for a, b in half] + [A([f + a, u, -b]) for a, b in half[::-1]])
        k.loft([r[::-1] for r in rings], part)

    D, S = P["depth"], P["split"]
    body(P["bottom"] + 0.006, P["top"] - 0.004, P["width"][1] * 0.95, P["width"][1] * 0.95, 0.05, 0.05, "pad", n=15, puff=0, close=True)                  # the back they are both sewn to
    body(P["bottom"], S + 0.004, P["width"][0], P["width"][1], D[0] * (1 - 0.62 * empty), D[0] * (1 - 0.62 * empty), "pack", puff=0.018 * (1 - empty), ends=(1, 0))
    body(S - 0.004, P["top"], P["width"][1], P["width"][0] * 0.94, D[0], D[1], "pack2", ends=(0, 1))
    back_ = lambda u, d: face(u) - d                                          # noqa: E731
    X, Y = A([0, 0, 1.0]), A([0, 1.0, 0])
    lean = lambda u, by=0.0: A([(face(u + 0.05) - face(u - 0.05)) / 0.1 + by, 1.0, 0])                  # noqa: E731  along the pack's outer side
    m = (P["bottom"] + S) / 2
    if not empty:                                                            # flaps folded over each other, shut with a pin, and the handle under the bottom
        k.slab((back_(m, D[0] + 0.010), m, 0), -X, lean(m), (0.250, 0.200, 0.010), "flap", 0.18)
        k.slab((back_(m + 0.03, D[0] + 0.019), m + 0.03, 0), -X, lean(m), (0.120, 0.120, 0.008), "flap", 0.3)
    else:                                                                    # one flap hangs down, the others stand out to the sides
        d = D[0] * 0.40
        k.slab((back_(P["bottom"], d) + 0.012, P["bottom"] - 0.075, 0), -X, A([0.10, 1, 0]), (0.250, 0.200, 0.010), "flap", 0.18)
        for s in (-1, 1):
            out = A([-0.60, 0, s * 0.80])
            hinge = A([back_(m, d) + 0.022, m, s * 0.158])
            k.slab(hinge + out * 0.055, out * s, Y, (0.130, 0.190, 0.009), "flap", 0.3)
    m = (S + P["top"]) / 2
    k.slab((back_(m, (D[0] + D[1]) / 2 + 0.009), m, 0), -X, lean(m, 0.115), (0.230, 0.170, 0.010), "flap", 0.18)
    k.slab((back_(m - 0.035, (D[0] + D[1]) / 2 + 0.021), m - 0.035, 0), -X, lean(m, 0.115), (0.110, 0.095, 0.008), "flap", 0.3)
    if not empty:                                                            # it leaves with the little parachute
        k.slab((face(P["bottom"]) - 0.055, P["bottom"] + 0.016, -0.10), X, A([-1, 0, 0]), (0.11, 0.05, 0.03), "handle2", 0.9)
    return k, marks
