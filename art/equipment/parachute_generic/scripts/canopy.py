"""The canopy with its lines, risers and slider, in any state (open, packed, half, turning), always with the same vertices, so
the states can be shape keys and the lines never leave the cloth. Points are (fwd, up, left) from between the shoulders."""
import math

import numpy as np

A = np.array


def smooth(x, a=0.0, b=1.0):
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


class Canopy:
    def __init__(self, C, state=None):
        s = state or {}
        self.C, self.fill, self.brake, self.bow = C, s.get("fill", 1.0), s.get("brake", (0, 0)), s.get("bow", (0, 0))
        self.L = C["lines"] + C["riser"]["length"]                          # every line is about as long: the arc's radius
        self.half = C["span"] / 2 / self.L
        self.across = []                                                    # -1 right to 1 left, for the darker cells
        self.t, self.v, self.f, self.part = [], [], [], []                              # part: name of the piece each face belongs to

    # ------------------------------------------------------------ the cloth
    def section(self, v, up):
        """Height of the skins over the chord line at v (0 front, 1 back), as a share of the chord."""
        C = self.C
        if not up:
            return -0.012 * math.sin(math.pi * v)
        lip, t = C["intake"][1] * C["thick"] * 1.9, C["thick"]
        x = max(v, 1e-4)
        wing = t / 0.2 * (0.2969 * math.sqrt(x) - 0.126 * x - 0.3516 * x * x + 0.2843 * x ** 3 - 0.1036 * x ** 4) * 1.55
        return max(wing, lip * (1 - v / 0.25)) if v < 0.25 else wing

    def at(self, u, v, up):
        """u across, -1 (right) to 1 (left); v from front to back; up: the top skin."""
        C, w = self.C, self.fill
        n = C["cells"] * 2
        cell = abs(math.sin((u + 1) / 2 * n * math.pi))                     # 0 at every rib, 1 between them
        loaded = abs(math.sin((u + 1) / 2 * C["cells"] * math.pi))          # 0 where lines pull, 1 in the middle of a cell
        chord = C["chord"] * (1 - C["taper"] * u * u)
        x = v if up else C["intake"][0] + v * (1 - C["intake"][0])
        h = self.section(v, up) * chord
        edge = min(1, v * 9 + (0.3 if up else 0.4)) * min(1, (1 - v) * 5 + 0.15)
        h += (C["bulge"][0] * math.sqrt(cell) if up else -C["bulge"][1] * math.sqrt(cell) + 0.05 * loaded * edge) * edge
        fwd = C["nose"] - x * C["chord"] + (C["taper"] * u * u) * C["chord"] * (x - 0.4)
        side = self.brake[0] * smooth(u, -0.15, 0.55) + self.brake[1] * smooth(-u, -0.15, 0.55)
        tail = max(0, x - 0.55) / 0.45
        h -= side * C["brakeDrop"] * tail ** 1.8
        fwd += side * 0.16 * tail
        r = self.L + h - 0.02
        if w < 1:                                                           # not full yet: narrow, folded between the lines, the cloth streaming up
            fold = (1 - w) ** 1.2
            r = self.L + h * (0.25 + 0.75 * w) + fold * (0.16 * cell - 0.10 * loaded) + fold ** 2 * (x * 1.9 + 0.10 * math.sin(9 * x + 5 * u))
            r += fold * w * 2.0 * (0.22 * (1 - u * u) - 0.55 * u * u) + fold ** 3 * 0.10 * math.sin(7 * u + 4 * x)       # the middle fills first, the ends hang
            fwd *= 0.07 + 0.93 * w ** 0.8
            fwd += fold ** 3 * 0.13 * math.sin(11 * u + 2 * x)
            fwd += fold * 0.05 * math.cos((u + 1) * n * math.pi / 2 + 3 * x)
        a = u * self.half * (0.055 + 0.945 * w)
        t = math.radians(C["trimDeg"]) * w
        p = A([fwd, math.cos(a) * r, math.sin(a) * r])
        k = p[1] - self.L * math.cos(a)                                     # the whole wing leans a little nose down
        p[1] = self.L * math.cos(a) + k * math.cos(t) - p[0] * math.sin(t)
        return p

    def add(self, pts, faces, part, t, across=None):
        o = len(self.v)
        assert len(t) == len(pts), part
        self.t += t
        self.across += list(across) if across is not None else [0.0] * len(pts)
        self.v += [A(p, float) for p in pts]
        self.f += [[o + i for i in q] for q in faces]
        self.part += [part] * len(faces)

    def skins(self, lv):
        C, U, W = self.C, self.C["cells"] * 2 * lv["across"], lv["along"]
        vs = [(k / W) ** 1.25 for k in range(W + 1)]
        for up in (True, False):
            pts = [self.at(i / U * 2 - 1, v, up) for i in range(U + 1) for v in vs]
            o = len(self.v)
            q = []
            for i in range(U):
                for k in range(W):
                    a, b = i * (W + 1) + k, (i + 1) * (W + 1) + k
                    q.append([a, b, b + 1, a + 1] if up else [a, a + 1, b + 1, b])
            wave = [abs((i / lv["across"] + 1) % 2 - 1) for i in range(U + 1)]           # each half cell mirrors the one before
            self.add(pts, q, "top" if up else "bottom", [("top" if up else "bottom", wave[i], v) for i in range(U + 1) for v in vs], [i / U * 2 - 1 for i in range(U + 1) for v in vs])
        n = (U + 1) * (W + 1)
        for i, flip in ((0, False), (U, True)):                             # the end walls
            q = [[o - n + i * (W + 1) + k, o - n + i * (W + 1) + k + 1, o + i * (W + 1) + k + 1, o + i * (W + 1) + k] for k in range(W)]
            self.f += [f[::-1] if flip else f for f in q]
            self.part += ["side"] * W
        q = [[o - n + i * (W + 1) + W, o - n + (i + 1) * (W + 1) + W, o + (i + 1) * (W + 1) + W, o + i * (W + 1) + W] for i in range(U)]
        self.f += q                                                         # the back edge is sewn shut
        self.part += ["top"] * U
        if lv["ribs"]:                                                      # walls between the cells, seen through the open front
            for i in range(1, C["cells"] * 2):
                u = i / (C["cells"] * 2) * 2 - 1
                e = vs[:lv["along"] // 2 + 1]                                    # at the skins' own points, a little inside them
                t, b = [self.at(u, v, True) * 0.9965 for v in e], [self.at(u, v, False) * 1.001 for v in e]
                t[0][0] -= 0.02
                m = len(e)
                self.add(t + b, [[i, i + 1, i + m + 1, i + m] for i in range(m - 1)], "rib", [("bottom", 0.5, v) for v in e] * 2)
        for s in (-1, 1):                                                   # flaps that hang from both ends
            e = vs                                  # along the skins' own points, so no slit opens
            t = [self.at(s, v, False) for v in e]
            low = [self.hem(s, v) for v in e]
            m = len(e)
            self.add(t + low, [[i, i + 1, i + m + 1, i + m] for i in range(m - 1)], "flap", [("bottom", 0.04, v) for v in e] + [("bottom", 0.96, v) for v in e], [s] * (2 * m))

    def hem(self, s, v):
        """Lower edge of the flap at one end: deepest in the middle, nothing at the front and back corner."""
        p = self.at(s, v, False)
        return p - p / np.linalg.norm(p) * self.C["stabiliser"] * (0.15 + 0.85 * self.fill) * math.sin(math.pi * min(1, v * 1.02)) ** 0.6

    # ------------------------------------------------------------ lines
    def cord(self, a, b, part, r=0.0022, n=3):
        a, b = A(a, float), A(b, float)
        d = (b - a) / max(1e-6, np.linalg.norm(b - a))
        x = np.cross(d, [0.31, 0.05, 0.95])
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        ring = [x * math.cos(q) * r + y * math.sin(q) * r for q in (2 * math.pi * i / n for i in range(n))]
        self.add([a + p for p in ring] + [b + p for p in ring], [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], part, [("cord", i / n, 0) for i in range(n)] + [("cord", i / n, float(np.linalg.norm(b - a))) for i in range(n)])

    def riser_top(self, s, back):
        R = self.C["riser"]
        w = self.fill
        return A([(-R["gap"] / 2 if back else R["gap"] / 2) - 0.01, R["length"], s * (0.10 + (R["top"] - 0.10) * w)])

    def slider_at(self):
        C, w = self.C, self.fill
        up = C["slider"]["up"] + (self.L - 0.55 - C["slider"]["up"]) * (1 - smooth(w, 0.1, 1.0))
        up += (C["riser"]["length"] + 0.05 - up) * self.stowed()
        return up, 0.35 + 0.65 * smooth(w, 0.4, 1)

    def stowed(self):
        """Once the canopy is full he pulls the slider down behind his neck, out of his view."""
        return smooth(self.fill, 0.7, 1.0)

    def lines(self, lv):
        C, N = self.C, self.C["cells"]
        up, k = self.slider_at()
        sx, sy = C["slider"]["size"][0] / 2 * k, C["slider"]["size"][1] / 2 * k
        for s in (-1, 1):
            for back in (False, True):
                top = self.riser_top(s, back)
                ring = A([(-sx if back else sx) - 0.01, up, s * sy]) * (1 - self.stowed()) + (top + A([0, 0.05, 0])) * self.stowed()
                for i in range(N + 1):
                    u = i / N * 2 - 1
                    if u * s <= 0:
                        continue
                    a, b = (self.hem(s, v) if i in (0, N) else self.at(u, v, False) for v in C["rows"][2 * back:2 * back + 2])
                    mid = (a + b) / 2
                    d = ring - mid
                    j = mid + d / np.linalg.norm(d) * C["join"] * (0.5 + 0.5 * self.fill)
                    for p in (a, b):
                        self.cord(p, j, "line")
                    self.cord(j, ring, "line")
                self.cord(ring, top, "line", 0.006)
            pull = self.brake[0 if s > 0 else 1]
            j = sum(self.at(s * u, 0.985, False) for u in (0.45, 0.62, 0.79, 0.96)) / 4 * 0.62 + A([-sx, up, s * sy]) * 0.38; q = self.stowed(); eye = A([-sx - 0.01, up, s * sy]) * (1 - q) + (self.riser_top(s, True) + A([-0.01, 0.02, 0])) * q           # the brake lines, from the back edge to one handle
            for u in (0.45, 0.62, 0.79, 0.96):
                self.cord(self.at(s * u, 0.985, False), j, "line")
            hand = self.toggle(s, pull)
            self.cord(j, eye, "line")
            self.cord(eye, hand + A([0, 0.055, 0]), "line", 0.003)

    def far_lines(self):
        """From afar: one flat strip for each group of lines, so the man still hangs in something."""
        N = self.C["cells"]
        for s in (-1, 1):
            foot = A([self.C["riser"]["at"][0], self.C["riser"]["at"][1], s * self.C["riser"]["at"][2]])
            for back in (False, True):
                top = self.riser_top(s, back)
                self.strip(foot, top, 0.045, "riser", "web")
                for i in range(N + 1):
                    u = i / N * 2 - 1
                    if u * s > 0:
                        r = self.C["rows"][2 * back:2 * back + 2]
                        self.strip(top, self.at(u, sum(r) / 2, False), 0.010, "line", "cord")

    def strip(self, a, b, w, part, kind):
        d = (b - a) / np.linalg.norm(b - a)
        x = np.cross(d, [0.6, 0, 0.8]) * w / 2                              # seen from the front, the back and the sides alike
        self.add([a - x, a + x, b + x, b - x], [[0, 1, 2, 3]], part, [(kind, 0, 0), (kind, 1, 0), (kind, 1, 1), (kind, 0, 1)])

    def toggle(self, s, pull):
        t, k = self.riser_top(s, True), self.bow[0 if s > 0 else 1]
        fwd, down, out = self.C["riser"]["pull"]                              # how far a pulled handle comes, to the side of the chest
        b = [k * v for v in self.C["riser"]["bow"]]                           # and halfway down, where the hand swings out round the shoulder
        return A([t[0] - 0.02 + fwd * pull + b[0], t[1] - self.C["riser"]["hold"] - down * pull + b[1], t[2] + s * (0.02 + out * pull + b[2])])

    def strap(self, a, b, w, t, part, wide=(1, 0, 0)):
        a, b = A(a, float), A(b, float)
        kind = {"toggle": "handle", "metal": "metal"}.get(part, "web")
        d = (b - a) / np.linalg.norm(b - a)
        x = A(wide, float)
        x -= d * d.dot(x)
        x *= w / 2 / np.linalg.norm(x)
        y = np.cross(d, x)
        y *= t / 2 / np.linalg.norm(y)
        c = [x + y, x - y, -x - y, -x + y]
        self.add([a + p for p in c] + [b + p for p in c], [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [3, 2, 1, 0], [4, 5, 6, 7]], part, [(kind, k, q * float(np.linalg.norm(b - a) if kind == "web" else 1)) for q in (0, 1) for k in (1, 1, 0, 0)])

    def fittings(self, lv):
        C = self.C
        R = C["riser"]
        up, k = self.slider_at()
        sx, sy = C["slider"]["size"][0] / 2 * k, C["slider"]["size"][1] / 2 * k
        n = 4 if lv["small"] else 2
        pts = [A([sx - 0.01 - 2 * sx * i / n, up + 0.05 * math.sin(math.pi * i / n) * math.sin(math.pi * j / n), sy - 2 * sy * j / n]) for i in range(n + 1) for j in range(n + 1)]
        q = self.stowed()
        back = [A([-0.15 - 0.05 * i / n, 0.10 + 0.05 * math.sin(math.pi * i / n) - 0.05 * math.sin(math.pi * j / n), 0.15 - 0.30 * j / n]) for i in range(n + 1) for j in range(n + 1)]
        pts = [a * (1 - q) + b * q for a, b in zip(pts, back)]
        self.add(pts, [[i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j] for i in range(n) for j in range(n)], "slider", [("bottom", 0.15 + 0.7 * i / n, 0.12 + 0.15 * j / n) for i in range(n + 1) for j in range(n + 1)])
        for s in (-1, 1):
            foot = A([R["at"][0], R["at"][1], s * R["at"][2]])
            for back in (False, True):
                self.strap(foot + A([-0.012 if back else 0.012, 0, 0]), self.riser_top(s, back), 0.038, 0.004, "riser")
            if lv["small"]:
                h = self.toggle(s, self.brake[0 if s > 0 else 1])
                self.strap(h + A([0, 0.06, 0]), h - A([0, 0.07, 0]), 0.03, 0.012, "toggle")
                self.strap(foot + A([0, 0.035, 0]), foot - A([0, 0.02, 0]), 0.05, 0.014, "metal")
        P = C["pilot"]
        q = smooth(self.fill, 0.6, 1.0)                                    # taut above it while it opens, then limp along the top and off the back edge
        a = self.at(0, 0.34, True)
        up = A([-0.35, 1, 0.03]) / math.hypot(0.35, 1)
        m = 5
        flat = [self.at(0, 0.34 + 0.66 * i / (m - 1), True) + A([0, 0.03, 0.03 * math.sin(2.2 * i)]) for i in range(m)]
        flat.append(flat[-1] + A([-0.30, -0.10, 0.03]))
        way = [(a + up * P["bridle"] * i / m) * (1 - q) + p * q for i, p in enumerate(flat)]
        for i in range(m):
            self.strap(way[i], way[i + 1], 0.03, 0.010, "riser", (0, 0, 1))
        b = way[-1]
        d = up * (1 - q) + A([-0.94, -0.34, 0]) * q
        d /= np.linalg.norm(d)
        n, r = (10 if lv["small"] else 6), P["radius"]                     # the little one that pulls it out, limp behind it once the canopy is full
        x = np.cross(d, [0, 0, 1])
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        size = 1 - 0.68 * q
        rows = [(0.0, 0.03), (0.42, 0.95), (0.62, 0.80), (0.74, 0.40)]
        pts = [b + d * h * r * 1.5 + (x * math.cos(g) + y * math.sin(g)) * r * w * size * (1 + 0.12 * math.sin(3 * g) * q) for h, w in rows for g in (2 * math.pi * i / n for i in range(n))]
        pts.append(b + d * 0.78 * r * 1.5)
        f = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(3) for i in range(n)]
        self.add(pts, f + [[3 * n + i, 3 * n + (i + 1) % n, 4 * n] for i in range(n)], "pilot", [("pilot", abs(2 * i / n - 1), j / 4) for j in range(4) for i in range(n)] + [("pilot", 0.5, 1)])

    def make(self, lv):
        self.skins(lv)
        if lv["lines"]:
            self.lines(lv)
            self.fittings(lv)
        else:
            self.far_lines()
        return self


def triangles(c, part=None):
    return sum(len(f) - 2 for f, p in zip(c.f, c.part) if part in (None, p))
