"""The canopy on the ground as light meshes, with some moments of its fall (shape keys), from the simulation in ground.py.
Points are (fwd, up, left) from the ground under the place where the risers were when he let go."""
import math

import numpy as np

import canopy

A, smooth = np.array, canopy.smooth


class Heap:
    def __init__(self, spec, fall, lv):
        G = self.G = spec["ground"]
        self.C, self.lv, self.fill = spec["canopy"], lv, 1.0
        P = fall.astype(float).copy()
        for f in range(len(P)):                                             # the wind carries it back, clear of the man, until it lies
            P[f, ..., 0] -= G["back"] * smooth(f / G["calm"])
        P[..., 1] = np.maximum(P[..., 1] - 0.03, 0.004)                     # the simulation keeps a little air under the cloth
        self.P, self.at = P, [f - 1 for f in G["moments"]] + [len(P) - 1]   # moments of the fall, the last one is how it lies
        self.wing = canopy.Canopy(self.C, {"brake": (1, 1)})
        self.form = [[] for _ in self.at]
        self.t, self.f, self.part, self.across = [], [], [], []

    def cloth(self, m, u, v):
        """Place on the cloth at moment m: u across -1..1, v along 0..1."""
        g = self.P[self.at[m]]
        x, y = (u + 1) / 2 * (g.shape[0] - 1), v * (g.shape[1] - 1)
        i, k = min(int(x), g.shape[0] - 2), min(int(y), g.shape[1] - 2)
        a, b = x - i, y - k
        return (g[i, k] * (1 - b) + g[i, k + 1] * b) * (1 - a) + (g[i + 1, k] * (1 - b) + g[i + 1, k + 1] * b) * a

    def add(self, pts, faces, part, t, across=None):
        """pts: for every moment the places of the same points."""
        o = len(self.form[0])
        for q, p in zip(self.form, pts):
            assert len(p) == len(t), part
            q += [A(x, float) for x in p]
        self.t += t
        self.across += list(across) if across is not None else [0.0] * len(t)
        self.f += [[o + i for i in q] for q in faces]
        self.part += [part] * len(faces)

    def sheet(self):
        n = self.C["cells"] * 2
        U, W = n * self.lv["across"], self.lv["along"]
        us, vs = [i / U * 2 - 1 for i in range(U + 1)], [k / W for k in range(W + 1)]
        wave = [abs((i / self.lv["across"] + 1) % 2 - 1) for i in range(U + 1)]
        q = [[i * (W + 1) + k, (i + 1) * (W + 1) + k, (i + 1) * (W + 1) + k + 1, i * (W + 1) + k + 1] for i in range(U) for k in range(W)]
        self.add([[self.cloth(m, u, v) for u in us for v in vs] for m in range(len(self.at))], q, "top", [("top", w, v) for w in wave for v in vs], [u for u in us for _ in vs])

    def ribbon(self, ways, w, part, kind):
        """A flat band along a way, for every moment one."""
        pts, n = [], len(ways[0])
        for way in ways:
            out = []
            for i, p in enumerate(way):
                d = way[min(n - 1, i + 1)] - way[max(0, i - 1)]
                x = np.cross(d, [0, 1, 0]) if abs(d[1]) < 0.9 * np.linalg.norm(d) else np.cross(d, [1, 0, 0])
                x *= w / 2 / max(1e-6, np.linalg.norm(x))
                out += [p - x, p + x]
            pts.append(out)
        far = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(ways[0], ways[0][1:])])])
        self.add(pts, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n - 1)], part, [(kind, k, float(s)) for s in far for k in (0, 1)])

    def riser(self, m, s, back, q):
        """A point on one riser, q 0 at his shoulder, 1 where the lines begin: first upright, then lying on the ground, the end thrown towards the cloth."""
        foot = A([0, self.G["foot"], s * self.C["riser"]["at"][2]])
        top = self.wing.riser_top(s, back) + [0, self.G["foot"], 0]
        up = foot + (top - foot) * q
        a = {(-1, False): 0.5, (-1, True): -0.35, (1, False): -0.6, (1, True): 0.2}[(s, back)]
        lie = A([-0.10 - 0.50 * q - (0.12 if back else 0), 0.012 + 0.03 * math.sin(math.pi * q), s * (0.17 + 0.10 * back) + a * q * 0.45 + 0.055 * math.sin(6.5 * q + 2 * s + back)])
        w = self.down(m)
        return up * (1 - w) + lie * w

    def down(self, m):
        """0 while the risers are still up, 1 when they lie: they fall first."""
        return smooth(self.at[m] / 24)

    def line(self, s, back, u, v, n):
        ways = []
        for m in range(len(self.at)):
            a, b = self.riser(m, s, back, 1.0), self.cloth(m, u, v)
            w = self.down(m)
            way = []
            for i in range(n + 1):
                q = i / n
                p = a + (b - a) * q
                side = 0.34 * math.sin(math.pi * q) * math.sin(6.5 * q + 9 * u + 3 * back)
                p = p + A([0.4 * side, 0, side]) * w
                p[1] = p[1] * (1 - w) + w * max(0.010 + 0.004 * ((i + int(9 * u)) % 3), b[1] * smooth(q, 0.75, 1.0) if m == len(self.at) - 1 else p[1] * q ** 1.5)
                way.append(p)
            ways.append(way)
        self.ribbon(ways, self.lv["wide"], "line", "cord")

    def fittings(self):
        M = range(len(self.at))
        n = 7 if self.lv["small"] else 2
        for s in (-1, 1):
            for back in (False, True):
                self.ribbon([[self.riser(m, s, back, i / n) for i in range(n + 1)] for m in M], 0.042, "riser", "web")
            if self.lv["small"]:                                             # the red handle on the rear riser
                pts = []
                for m in M:
                    a, b = self.riser(m, s, True, 0.55), self.riser(m, s, True, 0.80)
                    d = (b - a) / np.linalg.norm(b - a) * 0.065
                    x = np.cross(d, [0.3, 1, 0.1])
                    x *= 0.016 / np.linalg.norm(x)
                    y = np.cross(d, x)
                    y *= 0.008 / np.linalg.norm(y)
                    c = (a + b) / 2 + A([0.0, 0.016, s * 0.03])
                    pts.append([c + e * d + i * x + j * y for e in (-1, 1) for i, j in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
                self.add(pts, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [3, 2, 1, 0], [4, 5, 6, 7]], "toggle", [("handle", k, q) for q in (0, 1) for k in (1, 1, 0, 0)])
        lift = A([0, 0.03, 0])                                               # the pilot chute with its band, limp over the back edge
        ends = [self.cloth(m, 0, 1.0) for m in M]
        out = [e + (A([-0.55, 0, 0.15]) * (1 - self.down(m)) + A([-0.60, 0, 0.42]) * self.down(m)) for m, e in zip(M, ends)]
        for m in M:
            out[m][1] = max(0.05, out[m][1] - 0.2) if m < len(self.at) - 1 else 0.05
        self.ribbon([[self.cloth(m, 0, 0.40) + lift, self.cloth(m, 0, 0.7) + lift, ends[m] + lift, out[m]] for m in M], 0.03, "riser", "web")
        n = 9 if self.lv["small"] else 6
        pts = []
        for m in M:
            ring = [out[m] + A([math.cos(g) * r, 0, math.sin(g) * r]) for g, r in ((2 * math.pi * i / n, 0.27 + 0.035 * math.sin(3.7 * i)) for i in range(n))]
            inner = [out[m] + (p - out[m]) * 0.55 + A([0, 0.075 + 0.02 * math.sin(2.9 * i), 0]) for i, p in enumerate(ring)]
            for p in ring:
                p[1] = max(0.004, p[1] - 0.05)
            pts.append(ring + inner + [out[m] + A([0.02, 0.085, 0.01])])
        self.add(pts, [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)] + [[n + i, 2 * n, n + (i + 1) % n] for i in range(n)], "pilot",
                 [("pilot", abs(2 * i / n - 1), h) for h in (0, 0.6) for i in range(n)] + [("pilot", 0.5, 1)])

    def make(self):
        self.sheet()
        for s in (-1, 1):
            for back in (False, True):
                for u in self.lv["lines"]:
                    self.line(s, back, s * u, 0.71 if back else 0.18, self.lv["bends"])
        if self.lv["lines"]:
            self.fittings()
        self.v = self.form[-1]
        return self


def darkness(heap, tree, ground=0.0):
    """How much sky each point sees as it lies, 0..1, from rays against the simulated cloth (tree.ray_cast in the same axes)."""
    rng = np.random.default_rng(3)
    rays = rng.normal(size=(48, 3))
    rays[:, 1] = np.abs(rays[:, 1]) + 0.05
    rays /= np.linalg.norm(rays, axis=1)[:, None]
    return [1 - 0.62 * sum(tree(p + r * 0.03, r) for r in rays) / len(rays) for p in heap.v]
