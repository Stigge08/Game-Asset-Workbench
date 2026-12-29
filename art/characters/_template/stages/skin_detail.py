"""Face, eye and hair painting for stage 05 (template 1.6). Everything is generated: colour, relief
and single hairs are functions of the rest position, so nothing depends on the UV layout.

Positions are millimetres in the face frame (see face_sculpt.py): x to the character's left, y
backwards, z up. Where features sit comes from `face.sculpt.landmarks`, with defaults for a face that
is not sculpted; beard, brows, marks and dirt from `face.skin` in character.json."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np

import skin_layout as SL

DEFAULT_LM = {
    "glabella": [0, -23, 16], "nasion": [0, -20, 0], "tip": [0, -44, -42], "subnasale": [0, -28, -57],
    "lip_top": [0, -30, -66.7], "cupid": [4.6, -29, -65.2], "lip_top_mid": [10.9, -27, -66.3], "lip_top_side": [14.5, -25, -67.4],
    "lip_top_out": [20.8, -20, -69.8], "mouth_corner": [25.8, -11, -75.7], "lip_bottom_side": [19.5, -17, -81.1],
    "lip_bottom_mid": [14, -21, -80.1], "lip_bottom_near": [7.1, -22, -83], "lip_bottom": [0, -24, -83.6],
    "lip_line_low": [0, -23, -75], "ala": [17.7, -17, -45], "ala_low": [14.8, -20, -47.7], "chin": [0, -23, -104], "menton": [0, -7, -120],
}
DEFAULT_SKIN = {
    # brow centre line (x, z), half thickness; from the nose outwards
    "brow": [[10, 11.5, 4.0], [24, 13.5, 4.0], [42, 16.0, 3.2], [55, 11.5, 1.4]],
    "brow_density": 1.0,
    # upper edge of the dense beard by depth y; it thins out over beard_fade mm above that
    "beard_line": [[-35, -50], [-15, -55], [10, -50], [30, -38], [50, -22], [64, -6]],
    "beard_fade": 15, "beard": 1.0, "beard_neck": [-122, -148],
    "forehead_lines": [[38, 40, 0.9], [51, 36, 1.0], [62, 26, 0.5]],       # height, half length, strength
    "frown": [[5.6, 8, 27, 1.0], [-6.2, 9, 24, 0.8]],                        # x, z from, z to, strength
    "marks": [], "smudges": [], "dirt": 0.35, "redness": 1.0, "age": 1.0,
    "flecks": 1.0, "soft_hairline": False,             # strength of the small dark splashes; a cropped head whose hair thins out at its edge
}


# ------------------------------------------------------------------ small tools
_LAT = np.random.default_rng(77).random(64 ** 3 + 4096, dtype=np.float32)      # value-noise lattice, tiles every 64 cells


def _vnoise(p, seed):
    i = np.floor(p).astype(np.int32)
    f = p - i
    f = f * f * (3 - 2 * f)
    i &= 63
    j = (i + 1) & 63
    off = (seed * 911) % 4096
    x0, x1, y0, y1 = i[:, 0] * 4096, j[:, 0] * 4096, i[:, 1] * 64, j[:, 1] * 64
    z0, z1 = i[:, 2] + off, j[:, 2] + off
    fx, fy, fz = f.T
    a = _LAT[x0 + y0 + z0]; a += (_LAT[x0 + y0 + z1] - a) * fz      # noqa: E702
    b = _LAT[x0 + y1 + z0]; b += (_LAT[x0 + y1 + z1] - b) * fz      # noqa: E702
    a += (b - a) * fy
    c = _LAT[x1 + y0 + z0]; c += (_LAT[x1 + y0 + z1] - c) * fz      # noqa: E702
    b = _LAT[x1 + y1 + z0]; b += (_LAT[x1 + y1 + z1] - b) * fz      # noqa: E702
    c += (b - c) * fy
    return a + (c - a) * fx


def fbm(p, freq, seed, octaves=4, stretch=(1.0, 1.0, 1.0)):
    """Fractal value noise 0..1 at points p (metres), like stage 05's but quick enough for a face at 0.2 mm."""
    k = np.asarray(stretch, np.float32) * freq

    def part(q):
        q = q * k
        tot, amp, norm = 0.0, 1.0, 0.0
        for o in range(octaves):
            tot = tot + _vnoise(q * np.float32(2.0 ** o) + o * 7.31, seed + o * 17) * np.float32(amp)
            norm += amp
            amp *= 0.5
        return (tot / norm).astype(np.float32)
    p = np.asarray(p, np.float32)
    n = 1 << 16
    if len(p) <= n:
        return part(p)
    with ThreadPoolExecutor(4) as ex:
        return np.concatenate(list(ex.map(part, [p[i:i + n] for i in range(0, len(p), n)])))


def lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def g(x, s):
    return np.exp(-(x / s) ** 2)


def blend(a, b, t):
    return a + (np.asarray(b, np.float32) - a) * np.asarray(t, np.float32)[..., None]


def poly_dist(x, z, pts):
    """Distance to an open polyline and the position along it (0..1)."""
    pts = np.asarray(pts, np.float32)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    acc = np.r_[0, np.cumsum(seg)]
    best, at = np.full(x.shape, 1e9, np.float32), np.zeros(x.shape, np.float32)
    for i in range(len(seg)):
        e = pts[i + 1] - pts[i]
        t = np.clip(((x - pts[i, 0]) * e[0] + (z - pts[i, 1]) * e[1]) / max(seg[i] ** 2, 1e-9), 0, 1)
        d = np.hypot(x - pts[i, 0] - t * e[0], z - pts[i, 1] - t * e[1])
        k = d < best
        best = np.where(k, d, best)
        at = np.where(k, (acc[i] + t * seg[i]) / acc[-1], at)
    return best, at


class Surface:
    """Texel-space view of the painted meshes: positions in mm, steps per mm, and hair drawing."""

    def __init__(self, pos_mm, ok):
        self.ok, self.P = ok, pos_mm
        self.n = pos_mm.shape[0]
        r, l_ = np.roll(pos_mm, -1, 1), np.roll(pos_mm, 1, 1)
        u, d = np.roll(pos_mm, -1, 0), np.roll(pos_mm, 1, 0)
        self.du = ((r - l_) / 2).astype(np.float32)               # mm per texel along the columns
        self.dv = ((u - d) / 2).astype(np.float32)
        lu, lv = np.linalg.norm(self.du, axis=2), np.linalg.norm(self.dv, axis=2)
        self.edge = ok & np.roll(ok, -1, 1) & np.roll(ok, 1, 1) & np.roll(ok, -1, 0) & np.roll(ok, 1, 0) & (lu < 4) & (lv < 4) & (lu > 1e-4) & (lv > 1e-4)
        n = np.cross(self.du, self.dv)
        self.area = np.where(self.edge, np.linalg.norm(n, axis=2), 0)
        self.nrm = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)

    def hairs(self, density, per_cm2, length, direction, rng, width=1.0, spread=0.25, curl=0.15, taper=0.35):
        """Draw single hairs. density: 0..1 per texel; direction(P, N) -> 3D growth direction.
        Returns coverage 0..1 and a random tone per hair (last drawn wins)."""
        n = self.n
        w = np.where(self.edge, density, 0) * self.area
        tot = float(w.sum())
        cov, tone = np.zeros(n * n, np.float32), np.zeros(n * n, np.float32)
        count = int(tot / 100.0 * per_cm2)
        if count < 1:
            return cov.reshape(n, n), tone.reshape(n, n)
        idx = np.flatnonzero(w)
        pick = rng.choice(idx, size=count, p=w.ravel()[idx] / w.ravel()[idx].sum())
        rowf, colf = (pick // n).astype(np.float32) + rng.random(count) - 0.5, (pick % n).astype(np.float32) + rng.random(count) - 0.5
        P, N = self.P.reshape(-1, 3)[pick], self.nrm.reshape(-1, 3)[pick]
        d = direction(P, N)
        d = d + rng.normal(0, spread, d.shape)
        bend = rng.normal(0, curl, d.shape)
        L = length * np.exp(rng.normal(0, 0.28, count))
        tn = rng.random(count).astype(np.float32)
        step = 0.7                                                   # texels
        px_mm = np.sqrt(np.median(self.area[self.area > 0]))
        steps = int(np.ceil(length * 1.7 / px_mm / step))
        alive = np.ones(count, bool)
        thin = np.clip(0.26 / np.sqrt(np.maximum(self.area.ravel()[pick], 1e-6)), 0, 1)   # coarse texels: a fainter hair, not a fat one
        gone = np.zeros(count, np.float32)
        for s in range(steps):
            r, c = np.clip(np.rint(rowf).astype(int), 1, n - 2), np.clip(np.rint(colf).astype(int), 1, n - 2)
            f = r * n + c
            alive &= self.edge.ravel()[f] & (gone < L)
            if not alive.any():
                break
            t = gone / L
            a = np.where(alive, np.clip((1.0 - ss(1 - taper, 1.0, t)) * width * thin, 0, 1), 0).astype(np.float32)
            r0, c0 = np.floor(rowf).astype(int), np.floor(colf).astype(int)
            fr, fc = rowf - r0, colf - c0
            for dr, dc, k in ((0, 0, (1 - fr) * (1 - fc)), (0, 1, (1 - fr) * fc), (1, 0, fr * (1 - fc)), (1, 1, fr * fc)):
                q = np.clip(r0 + dr, 0, n - 1) * n + np.clip(c0 + dc, 0, n - 1)
                v = np.clip(a * k * 1.5, 0, 1)
                np.maximum.at(cov, q, v)
                m = v > 0.25
                tone[q[m]] = tn[m]
            du, dv = self.du.reshape(-1, 3)[f], self.dv.reshape(-1, 3)[f]
            e, ff, gg = (du * du).sum(1), (du * dv).sum(1), (dv * dv).sum(1)
            dd = d + bend * (gone / np.maximum(L, 0.1))[:, None] * 2
            p, q_ = (dd * du).sum(1), (dd * dv).sum(1)
            det = np.maximum(e * gg - ff * ff, 1e-9)
            sc, sr = (p * gg - q_ * ff) / det, (q_ * e - p * ff) / det
            ln = np.maximum(np.hypot(sc, sr), 1e-6)
            colf = colf + sc / ln * step
            rowf = rowf + sr / ln * step
            gone = gone + step * np.linalg.norm(du * (sc / ln)[:, None] + dv * (sr / ln)[:, None], axis=1)
        return cov.reshape(n, n), tone.reshape(n, n)


# ------------------------------------------------------------------ head skin
def beard_density(P, K, LM, noise):
    """0..1: how densely the beard grows at P (mm)."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    line = np.array(K["beard_line"], np.float32)
    top = np.interp(y, line[:, 0], line[:, 1])
    f = K["beard_fade"]
    e = z - top + (noise - 0.5) * 14
    d = 0.82 * ss(4, -10, e) + 0.18 * ss(f, 0, e)                        # dense below the line, thin above it
    back = np.interp(z, [-130, -95, -70, -45, 0], [48, 66, 76, 72, 70])
    d *= ss(6, -12, y - back + (noise - 0.5) * 16)                                # not behind the ear and jaw angle
    zt, zb = K["beard_neck"]
    d *= 0.12 * ss(zb - 6, zb + 4, z) + 0.88 * ss(zb + 4, zt, z - 0.10 * np.maximum(y, 0))
    lt, sub = LM["lip_top"][2], LM["subnasale"][2]
    c = LM["mouth_corner"]
    # nose to lip: moustache, thinner in the philtrum, a paler gap beside it along the nasolabial fold
    mid = ss(c[0] + 10, c[0] + 1, x + (noise - 0.5) * 6) * ss(sub + 3, sub - 4, z + 0.10 * x + 0.016 * np.maximum(x - 10, 0) ** 2 + (noise - 0.5) * 5) * ss(lt - 22, lt - 6, z)
    d = np.maximum(d, mid * (1.0 - 0.28 * g(x, 2.8)) * 1.30)
    gap = g(np.hypot((x - (c[0] + 10)) / 6.0, (z - (sub - 11)) / 12.0), 1.0)
    d *= 1 - 0.40 * gap
    low = LM["lip_bottom"][2]
    d *= 1 - 0.72 * g(np.hypot((x - 15) / 8.0, (z - low + 5) / 4.5), 1.0)   # bare beside the soul patch
    d *= 1 - 0.50 * g(np.hypot((x - 7) / 5.0, (z - low + 2.5) / 2.0), 1.0)
    chin = ss(34, 14, x) * ss(low - 6, low - 14, z)
    d = np.maximum(d, chin * 1.25 * ss(zt - 10, zt + 2, z))
    side = ss(26, 52, x) * ss(-100, -80, z)
    d *= 1 - 0.50 * side                                                # cheeks: thinner than chin and lip
    return np.clip(d, 0, 1.3) * (0.55 + 0.75 * noise)


def lip_mask(x, z, y, LM):
    """0..1 inside the lips, and height within them (0 at the mouth line, +1 top edge, -1 bottom edge)."""
    up = np.array([LM[k] for k in ("lip_top", "cupid", "lip_top_mid", "lip_top_side", "lip_top_out", "mouth_corner")], np.float32)
    lo = np.array([LM[k] for k in ("lip_bottom", "lip_bottom_near", "lip_bottom_mid", "lip_bottom_side", "mouth_corner")], np.float32)
    ax = np.abs(x)
    zt, zb = np.interp(ax, up[:, 0], up[:, 2]), np.interp(ax, lo[:, 0], lo[:, 2])
    cx = LM["mouth_corner"][0]
    zl = np.interp(ax, [0, cx * 0.5, cx], [LM["lip_line_low"][2] + 0.3, LM["lip_line_low"][2] + 0.1, LM["mouth_corner"][2]])
    front = ss(6, -2, y)
    m = ss(-0.6, 0.9, zt - z) * ss(-0.6, 0.9, z - zb) * ss(cx + 0.5, cx - 2.0, ax) * front
    h = np.where(z > zl, (z - zl) / np.maximum(zt - zl, 0.5), (z - zl) / np.maximum(zl - zb, 0.5))
    return m, np.clip(h, -1.3, 1.3), zl


def paint_head(S, sel, body, ao, col, rough, relief, over, spec, pal, target, seed=5):
    """Repaint the head and neck. S: Surface; sel: texel mask the 1-D arrays belong to; body: skin
    texels among them; over: metres above the hairline."""
    LM = {**DEFAULT_LM, **spec.get("sculpt", {}).get("landmarks", {})}
    K = {**DEFAULT_SKIN, **spec.get("skin", {})}
    eye = np.array(spec.get("sculpt", {}).get("eye", {}).get("centre", [30.5, 0, 0]), float)
    rng = np.random.default_rng(seed)
    Pa = S.P[sel]
    hd = body & (Pa[:, 2] > -260) & (np.abs(Pa[:, 0]) < 150)
    if not hd.any():
        return {}
    P = Pa[hd]
    N = S.nrm[sel][hd]
    x, y, z = P.T
    ax = np.abs(x)
    M = P / 1000.0 + 3.0                                             # metres, for noise
    fb = lambda f, s, o=3, st=(1, 1, 1): fbm(M, f, s, o, stretch=st)   # noqa: E731
    front = ss(0.15, 0.55, -N[:, 1]) * ss(62, 40, y)
    c0 = lin(target)
    n_big, n_mid, n_small = fb(22, 401), fb(75, 403), fb(260, 405, 2)
    pores = fb(1250, 407, 1)

    # 1. base tone: living skin is red over blood, yellow over bone, never one colour
    c = np.broadcast_to(c0, P.shape).astype(np.float32).copy()
    c *= (1 + 0.34 * (n_big - 0.5) + 0.26 * (n_mid - 0.5) + 0.16 * (n_small - 0.5))[:, None]
    ears = ss(66, 74, ax) * ss(56, 66, y) * ss(114, 106, y) * ss(-66, -58, z) * ss(10, 2, z)
    tx, tz = LM["tip"][0], LM["tip"][2]
    red = np.maximum.reduce([
        1.00 * g(np.hypot(x / 17, (z - tz - 2) / 15), 1.0) * front, 0.45 * g(np.hypot(x / 9, (z + 12) / 16), 1.0) * front,
        0.80 * g(np.hypot((ax - 45) / 19, (z + 27) / 13), 1.0) * front, 0.55 * ears,
        0.35 * g(np.hypot(x / 16, (z - LM["chin"][2]) / 10), 1.0) * front, 0.30 * ss(-125, -150, z)])
    red *= K["redness"] * (0.70 + 0.95 * n_mid)
    c = blend(c, c * np.array([1.05, 0.69, 0.65], np.float32), np.clip(red, 0, 1))
    pale = front * np.maximum(g(np.hypot(x / 40, (z - 45) / 20), 1.0) * 0.5, 0.0)
    c = blend(c, c * np.array([1.08, 1.05, 0.96], np.float32), pale)
    # 2. eye sockets: thin, violet-brown skin, deepest at the inner corner; lids and lash line
    ex, ez = ax - eye[0], z - eye[2]
    orbit = g(np.hypot((ex + 1) / 23, (ez + 3) / 15), 1.0)
    orbit = np.maximum(orbit * 0.75, 1.0 * g(np.hypot((ex + 15) / 8, (ez + 3) / 10), 1.0)) * front.clip(0.3, 1)
    c = blend(c, c * np.array([0.66, 0.54, 0.52], np.float32), np.clip(orbit * 0.80, 0, 1) * ss(12, 5, ez))
    bag = g(ez + 13.5 - ((ex) / 15) ** 2 * 3.5, 1.5) * ss(-17, -9, ex) * ss(17, 9, ex) * front
    c = blend(c, c * np.array([0.74, 0.60, 0.58], np.float32), bag * 0.85)
    crook = g(np.hypot((ex + 15.5) / 5.5, (ez + 1.0) / 6.5), 1.0) * front.clip(0.3, 1)        # inner corner
    c = blend(c, c * np.array([0.52, 0.42, 0.41], np.float32), crook * 0.70)
    lidfold = g(ez - 7.0 + (ex / 15) ** 2 * 3.0, 2.1) * ss(-18, -10, ex) * ss(21, 12, ex)
    c = blend(c, c * np.array([0.52, 0.43, 0.41], np.float32), lidfold * 0.75)
    under = g(ez + 10.5 - (ex / 15) ** 2 * 3.0, 4.2) * ss(-19, -9, ex) * ss(18, 6, ex) * front
    c = blend(c, c * np.array([0.66, 0.55, 0.56], np.float32), under * 0.60)
    ball = np.sqrt((ex / 1.24) ** 2 + (y - eye[1]) ** 2 + ez ** 2)
    rim = ss(15.8, 14.0, ball) * front.clip(0.4, 1)
    c = blend(c, lin((0.33, 0.19, 0.16)), rim * 0.45)

    # 3. lines (colour and depth)
    wob = (fb(38, 411, 2) - 0.5) * 9.0
    brk = 0.35 + 0.65 * ss(0.30, 0.60, fb(60, 413))
    deep = np.zeros(len(P), np.float32)
    fine = np.zeros(len(P), np.float32)
    folds = np.zeros(len(P), np.float32)                            # the soft shade either side of a crease
    age = K["age"]
    for h, half, s in K["forehead_lines"]:
        q = z - h - wob + (ax / half) ** 2 * 3.0
        gap_ = ss(0.30, 0.52, fb(24, 419 + int(h), 2, (1, 1, 0.4)))                 # broken, never one ruled line
        deep = np.maximum(deep, g(q, 0.9 + 1.5 * fb(33, 423 + int(h), 2)) * ss(half * 1.2, half * 0.35, ax + wob * 2) * s * brk * gap_ * 0.70)
        folds = np.maximum(folds, g(q - 0.5, 3.4) * ss(half * 1.2, half * 0.4, ax) * s * (0.35 + 0.65 * gap_))
        for off, k in ((4.2, 0.65), (-3.6, 0.5), (7.5, 0.4)):
            fine = np.maximum(fine, g(q - off + wob * 0.35, 0.65) * ss(half * 0.95, half * 0.3, ax) * s * k * brk * (1.2 - gap_))
    for fx, z0, z1, s in K["frown"]:
        q = x - fx - np.sign(fx) * (z - z0) * 0.10 - wob * 0.18
        deep = np.maximum(deep, g(q, 1.3 + 1.3 * fb(45, 425, 2)) * ss(z0 - 5, z0 + 5, z) * ss(z1 + 4, z1 - 13, z) * s * 0.85)
        folds = np.maximum(folds, g(q, 3.6) * ss(z0 - 6, z0 + 5, z) * ss(z1 + 5, z1 - 12, z) * s)
    ala, mc = LM["ala"], LM["mouth_corner"]
    nl = [[ala[0] + 1.5, ala[2] + 3], [ala[0] + 7, ala[2] - 9], [mc[0] + 5.5, (ala[2] + mc[2]) / 2 - 5], [mc[0] + 7.5, mc[2] + 1]]
    d_nl, t_nl = poly_dist(ax, z, nl)
    deep = np.maximum(deep, g(d_nl, 1.2) * ss(1.0, 0.6, t_nl) * 0.45 * front * (0.4 + 0.6 * brk))
    marion, tm = poly_dist(ax, z, [[mc[0] + 1.5, mc[2] - 2], [mc[0] + 4, mc[2] - 10]])
    deep = np.maximum(deep, g(marion, 1.3) * ss(1.0, 0.3, tm) * 0.4 * front)
    ml = LM["mentolabial"][2] if "mentolabial" in LM else LM["lip_bottom"][2] - 5
    deep = np.maximum(deep, g(z - ml - ax * 0.12, 1.7) * ss(19, 8, ax) * 0.45 * front)
    ox = eye[0] + 16.5
    for k in (-2, -1, 0, 1, 2):                                       # crow's feet
        q = ez + 1.0 - k * 3.2 - (ax - ox) * 0.42 * k - wob * 0.12
        fine = np.maximum(fine, g(q, 0.5) * ss(ox - 1, ox + 3, ax) * ss(ox + 13, ox + 6, ax) * 0.9 * brk)
    for k, dz in enumerate((-9.6, -12.8, -16.5)):                     # under the eye
        q = ez - dz - (ex / 15) ** 2 * (2.2 + k) - wob * 0.10
        fine = np.maximum(fine, g(q, 0.55) * ss(-16, -9, ex) * ss(17, 8, ex) * (0.9 - 0.2 * k) * front * brk)
    crease = g(ez - 6.2 + (ex / 15) ** 2 * 3.0, 0.8) * ss(-15, -9, ex) * ss(18, 12, ex)
    deep = np.maximum(deep, crease * 0.8)
    for k, h in enumerate((-134, -147, -163)):                        # neck rings
        fine = np.maximum(fine, g(z - h - wob * 0.6 - (x / 60) ** 2 * 6, 0.8) * 0.6 * brk * ss(50, 20, y))
    lines = np.clip((deep + 0.55 * fine) * age, 0, 1)
    # broad shade around the frown and beside the fold: the skin bunches up there
    soft = np.maximum.reduce([0.55 * g(np.hypot((ax - 6) / 5.5, (z - 16) / 10), 1.0), 0.50 * g(d_nl, 4.5) * ss(1.0, 0.7, t_nl), 0.35 * g(z - ml - ax * 0.12, 4.5) * ss(24, 8, ax)]) * front
    c = blend(c, c * np.array([0.66, 0.55, 0.52], np.float32), np.clip(soft * age, 0, 1))
    c = blend(c, c * np.array([0.70, 0.64, 0.61], np.float32), np.clip(folds * front * age, 0, 1) * 0.55)
    c = blend(c, c * np.array([0.50, 0.44, 0.42], np.float32), lines * 0.72)
    r = -0.00062 * deep * age - 0.00020 * fine * age - 0.00028 * folds * front * age
    r = r + 0.00007 * (fb(330, 415, 2) - 0.5) * (0.6 + 0.4 * front)
    r = r - 0.000085 * ss(0.52, 0.80, pores) * ss(0.2, 1, 0.4 + red + front * 0.5)
    c *= (1 - 0.10 * ss(0.5, 0.85, pores))[:, None]
    # freckles and sun spots
    spots = ss(0.70, 0.78, fb(190, 417, 2)) * ss(0.35, 0.6, n_big)
    c = blend(c, c * np.array([0.72, 0.60, 0.52], np.float32), spots * 0.45)

    # 4. lips
    lip, lh, zl = lip_mask(x, z, y, LM)
    crack = fb(900, 421, 2, (1.0, 0.25, 0.10))
    lipc = lin((0.53, 0.355, 0.33)) * (0.80 + 0.40 * crack)[:, None]
    lipc = np.where((lh > 0)[:, None], lipc * 0.66, lipc)             # the upper lip faces down
    c = blend(c, lipc, lip * 0.80)
    slit = g(z - zl, 0.75) * ss(mc[0] + 2.0, mc[0] - 2, ax) * ss(6, -2, y)
    c = blend(c, lin((0.12, 0.055, 0.05)), slit * 0.85)
    inner = ss(-24.0, -20.0, y) * ss(mc[0] + 1, mc[0] - 3, ax) * g(z - zl, 2.6)
    c = blend(c, lin((0.09, 0.04, 0.035)), inner * 0.9)
    c = blend(c, c * 0.72, g(np.hypot((ax - mc[0] - 0.5) / 2.6, (z - mc[2]) / 2.2), 1.0) * front * 0.7)
    r = r - lip * 0.00010 * ss(0.5, 0.8, crack) + lip * 0.0
    # 5. nostrils and occlusion
    al = LM["ala_low"]
    holes = g(np.hypot((ax - al[0] * 0.58) / 4.4, (z - al[2] - 0.4) / 3.0), 1.0) * ss(0.25, 0.75, -N[:, 2]) * ss(10, -10, y)
    slot = g((z - al[2] - 1.6 + 0.10 * (ax - 9)) / 1.5, 1.0) * ss(al[0] * 0.28, al[0] * 0.40, ax) * ss(al[0] * 0.92, al[0] * 0.74, ax) * ss(-14, -20, y) * ss(0.02, 0.3, -N[:, 2])
    holes = np.maximum(holes, slot)
    c = blend(c, lin((0.09, 0.045, 0.038)), np.clip(holes * 1.4, 0, 1) * 0.94)
    a_ = ao[hd]
    c = blend(c, c * np.array([0.62, 0.45, 0.40], np.float32), ss(0.85, 0.25, a_) * 0.55)

    # 6. wounds: scrapes, cuts and a bruise, from character.json (at, r, kind)
    ro = np.full(len(P), 0.56, np.float32) + (fb(30, 431, 2) - 0.5) * 0.14 + (n_small - 0.5) * 0.10
    ro -= 0.10 * front * np.maximum(g(np.hypot(x / 12, (z + 18) / 26), 1.0), g(np.hypot(x / 34, (z - 42) / 22), 1.0))     # oilier nose and brow
    ro = ro + (0.40 - ro) * lip * 0.8
    ro = ro + (0.95 - ro) * np.clip(np.maximum(slit * 1.3, inner), 0, 1)
    for mk in K["marks"]:
        mx, mz = mk["at"]
        an = np.radians(mk.get("angle", 0))
        u = (x - mx) * np.cos(an) + (z - mz) * np.sin(an)
        v = -(x - mx) * np.sin(an) + (z - mz) * np.cos(an)
        rr, k = mk["r"], mk.get("amount", 1.0)
        rw, asp = fb(150, 433 + int(abs(mx)), 3) - 0.5, mk.get("aspect", 0.5)
        fr = ss(0.02, 0.35, -N[:, 1] + 0.25)
        if mk["kind"] == "bruise":
            q = np.hypot(u / rr, v / (rr * asp)) + rw * 1.1
            c = blend(c, c * np.array([0.70, 0.42, 0.44], np.float32), ss(1.25, 0.2, q) * 0.75 * k * fr)
            c = blend(c, c * np.array([0.55, 0.45, 0.56], np.float32), ss(0.65, 0.05, q + rw) * 0.75 * k * fr)
        elif mk["kind"] == "scrape":
            q = np.hypot(u / rr, v / (rr * asp)) + rw * 1.3
            c = blend(c, c * np.array([0.98, 0.55, 0.48], np.float32), ss(1.3, 0.3, q) * 0.70 * k * fr)
            st = ss(0.50, 0.66, fbm(np.stack([u, v * 5, u * 0], 1) / 1000 + 3, 330.0, 435, 2)) * ss(1.0, 0.4, q)
            c = blend(c, lin((0.30, 0.085, 0.065)), st * 0.75 * k * fr)
            r = r + 0.00010 * st * fr
        else:                                                        # cut
            vv = v + rw * 1.6
            body_ = ss(rr, rr * 0.55, np.abs(u))
            c = blend(c, c * np.array([1.0, 0.52, 0.46], np.float32), g(vv, 2.6) * ss(rr * 1.4, rr * 0.5, np.abs(u)) * 0.75 * k * fr)
            cut = g(vv, 0.62 * mk.get("width", 1.0)) * body_ * fr * k
            c = blend(c, lin((0.24, 0.045, 0.035)), np.clip(cut * 1.2, 0, 1) * 0.9)
            r = r - 0.00022 * cut + 0.00016 * g(np.abs(vv) - 1.3, 0.6) * body_ * fr * k
            ro = ro + (0.32 - ro) * np.clip(cut, 0, 1) * 0.6

    # 7. dirt: soot rubbed into patches with grain, and fine splashes
    zone = ss(0.50, 0.66, fb(26, 441, 3) * 0.75 + n_mid * 0.25)
    for sm in K["smudges"]:
        q = np.hypot((x - sm["at"][0]) / sm["r"], (z - sm["at"][1]) / (sm["r"] * sm.get("aspect", 1.0)))
        zone = np.maximum(zone, ss(1.25, 0.3, q + (n_mid - 0.5) * 1.5) * sm.get("amount", 1.0) * ss(0.0, 0.3, -N[:, 1] + 0.2))
    grain = 0.34 + 0.40 * ss(0.15, 0.85, fb(160, 445, 3)) + 0.45 * ss(0.45, 0.62, fb(620, 443, 2)) * ss(0.35, 0.6, fb(90, 446, 2)) * K["flecks"]
    grain = grain if K["flecks"] >= 1 else 0.30 + 0.34 * ss(0.10, 0.90, fb(70, 445, 3)) + 0.5 * (grain - 0.34) * K["flecks"]
    dirt = np.clip(zone * grain * K["dirt"] * 1.5, 0, 0.8)
    fleck = np.maximum(ss(0.70, 0.80, fb(520, 447, 2)), ss(0.76, 0.80, fb(170, 449, 3)) * 0.8) * ss(0.45, 0.62, fb(30, 451, 2))
    fleck *= np.clip(0.32 / np.sqrt(np.maximum(S.area[sel][hd], 1e-6)), 0.15, 1)     # coarse texels would make blots
    dirt = np.maximum(dirt, fleck * min(1.0, K["dirt"] * 2.2) * 0.80 * K["flecks"])
    dirt *= 1 - 0.7 * lip
    c = blend(c, lin(pal["soot"]) if "soot" in pal else lin((0.20, 0.145, 0.115)), dirt)
    ro = ro + (0.86 - ro) * dirt

    # 8. beard: the shadow of the roots, then single hairs
    bn = fb(45, 461, 3)
    b = beard_density(P, K, LM, bn) * K["beard"] * (1 - ss(0.1, 0.5, lip)) * (1 - ss(0.2, 0.6, slit)) * (1 - ears)
    b *= 1 - 0.8 * np.clip(holes, 0, 1)
    b *= 0.50 + 0.62 * ss(0.32, 0.62, fb(85, 463, 3) * 0.6 + n_big * 0.4)                    # grows in patches
    dark = lin(pal["stubble"])
    c = blend(c, c * np.array([0.44, 0.42, 0.44], np.float32) + dark * 0.18, np.clip(b, 0, 1.25) * 0.56)

    full = np.zeros(S.ok.shape, np.float32)
    ix = np.flatnonzero(sel.ravel())[hd]

    def grid(v):
        full[...] = 0
        full.ravel()[ix] = v
        return full

    def lay(cov, tone, shade, strength, height):
        nonlocal c, r, ro
        k, t = cov.ravel()[ix], tone.ravel()[ix]
        cc = shade[None, :] * (0.55 + 1.0 * t ** 2)[:, None]
        c = blend(c, cc, k * strength)
        r = r + k * height
        ro = ro + (0.62 - ro) * k * 0.6

    def beard_dir(p, n):
        d = np.zeros_like(p)
        sx = np.sign(p[:, 0])
        side = ss(12, 45, np.abs(p[:, 0]))
        neck = ss(-120, -140, p[:, 2])
        d[:, 0] = sx * (0.45 * (1 - side) + 0.05)
        d[:, 1] = -0.15 - 0.35 * side + 0.6 * neck
        d[:, 2] = -1.0 + 0.5 * neck
        return d
    lay(*S.hairs(grid(b), 150, 1.5, beard_dir, rng, width=0.95), dark, 0.80, 0.00004)
    lay(*S.hairs(grid(np.clip(b, 0, 1) ** 1.5), 120, 2.7, beard_dir, rng, width=1.0), lin(pal["hair"]) * 1.15, 0.92, 0.00007)
    lay(*S.hairs(grid(np.clip(b, 0, 1) ** 1.5), 26, 2.4, beard_dir, rng, width=1.0), lin((0.46, 0.36, 0.28)), 0.55, 0.00006)

    # 9. brows
    bw = np.array(K["brow"], np.float32)
    d_b, _ = poly_dist(ax, z, bw[:, :2])
    zc, th = np.interp(ax, bw[:, 0], bw[:, 1]), np.interp(ax, bw[:, 0], bw[:, 2])
    inside = ss(1.35, 0.35, np.abs(z - zc) / (th * np.where(z > zc, 1.2, 1.0)) + (bn - 0.5) * 0.6) * ss(bw[0, 0] - 5, bw[0, 0] + 2, ax) * ss(bw[-1, 0] + 3, bw[-1, 0] - 5, ax) * ss(60, 40, y)
    c = blend(c, lin(pal["brow"]) * 1.1 + c * 0.12, np.clip(inside, 0, 1) * 0.26 * min(1.0, K["brow_density"]))

    def brow_dir(p, n):
        a = np.abs(p[:, 0])
        t = np.clip((a - bw[0, 0]) / (bw[-1, 0] - bw[0, 0]), 0, 1)
        up = np.interp(t, [0, 0.12, 0.35, 0.7, 1.0], [2.2, 1.0, 0.40, -0.10, -0.45])
        mid = np.interp(a, bw[:, 0], bw[:, 1])
        up = up - 0.09 * (p[:, 2] - mid)                             # hairs lie towards the centre line
        d = np.stack([np.sign(p[:, 0]), np.full(len(p), 0.1), up], 1)
        return d / np.linalg.norm(d, axis=1, keepdims=True)
    q = grid(np.clip(inside, 0, 1))
    lay(*S.hairs(q, 150 * K["brow_density"], 5.5, brow_dir, rng, width=1.0, spread=0.16), lin(pal["brow"]), 0.94, 0.00010)
    lay(*S.hairs(grid(np.clip(inside, 0, 1) ** 2), 40, 5.5, brow_dir, rng, width=1.0, spread=0.2), lin(pal["brow"]) * 2.0, 0.6, 0.00010)

    # 10. scalp under the hair, and single hairs that break the hairline up
    ov = over[hd] * 1000.0 + (bn - 0.5) * 9.0
    sc = ss(-1.0, 7.0, ov) * (1 - ears * ss(9.0, 4.0, ov))
    if K["soft_hairline"]:
        sc = ss(-5.0, 21.0, ov + (fb(330, 493, 2) - 0.5) * 13.0) * (1 - ears * ss(9.0, 4.0, ov))
        r = r * (1 - sc)                                             # the lines of the face have no place on the scalp
        c = blend(c, np.broadcast_to(c0, c.shape), ss(0.5, 1.0, sc) * 0.8)
    c = blend(c, lin(pal["hair"]) * (0.75 + 0.5 * n_small)[:, None], sc * 0.93)
    ro = ro + (0.8 - ro) * sc

    def scalp_dir(p, n):
        d = np.stack([np.sign(p[:, 0]) * 0.15, -0.2 + 0.7 * ss(0, 70, p[:, 1]), np.full(len(p), -1.0)], 1)
        return d
    if spec.get("cropped"):                           # no hair mesh: short hairs all over the scalp
        lay(*S.hairs(grid(sc), 90, 5.0, scalp_dir, rng, width=1.0, spread=0.30), lin(pal["hair"]) * 2.1, 0.42, 0.00008)
        # Single hairs vanish at the shipped size: tufts of about 2 mm that lie downwards, thin to the skin at the sides
        # and nape, and no shine.
        tuft = fb(520, 491, 3, (1.0, 1.0, 0.45))
        fade = ss(75, 15, z)
        c = c * (1 + sc * (1.7 * ss(0.15, 0.85, tuft) - 0.85) * 0.75)[:, None]
        c = blend(c, c0, sc * (0.04 + 0.16 * fade) * ss(0.80, 0.25, tuft))
        r = r + sc * 0.00035 * tuft
        ro = ro + (0.95 - ro) * sc
    edge = ss(-7.0, 1.0, ov) * ss(12.0, 4.0, ov) * (1 - ears) * ss(-75, -60, z)
    if K["soft_hairline"]:                                          # thinner and thinner towards the skin
        edge = ss(-11.0, 14.0, ov) * ss(22.0, 10.0, ov) * (1 - ears) * ss(-75, -60, z) * 0.6
    lay(*S.hairs(grid(edge), 150, 6.5, scalp_dir, rng, width=1.0, spread=0.35), lin(pal["hair"]), 0.55 if K["soft_hairline"] else 0.9, 0.00006)

    col[hd] = np.clip(c, 0.004, 1)
    rough[hd] = np.clip(ro, 0.3, 0.95)
    relief[hd] = r
    lum = np.array([0.2126, 0.7152, 0.0722])
    return {"face_texels": int(hd.sum()), "beard_texels": int((b > 0.5).sum()), "head_luminance": round(float((c @ lum).mean()), 4)}


# ------------------------------------------------------------------ eyes
def paint_eyes(S, sel, eye_t, col, rough, spec, iris_srgb):
    """Sclera, iris and pupil by the distance from the optical axis (the ball may be stretched)."""
    c1 = np.array(spec.get("sculpt", {}).get("eye", {}).get("centre", [30.5, 0, 0]), float)
    k = float(spec.get("sculpt", {}).get("eye", {}).get("scale", 1.0))
    P = S.P[sel]
    for sx in (1, -1):
        e = eye_t & (P[:, 0] * sx > 0)
        if not e.any():
            continue
        q = P[e]
        dx, dz = q[:, 0] - c1[0] * sx, q[:, 2] - c1[2]
        fr = q[:, 1] < c1[1]
        r = np.where(fr, np.hypot(dx, dz), 99.0)
        an = np.arctan2(dz, dx)
        M = np.stack([np.cos(an) * 0.02, np.sin(an) * 0.02, r * 0.0], 1) + 2.0
        R, PUP = 6.15 * k, 2.35 * k
        red = ss(6.5, 15, r)
        c = np.broadcast_to(lin((0.53, 0.475, 0.44)), q.shape).astype(np.float32).copy()
        c = blend(c, lin((0.47, 0.30, 0.26)), red * 0.60)
        vein = ss(0.60, 0.70, fbm(q / 1000 + 2, 420.0, 471, 3, stretch=(0.35, 1.0, 1.6))) * ss(7, 10, r)
        c = blend(c, lin((0.50, 0.20, 0.17)), vein * 0.35)
        c = blend(c, lin((0.45, 0.24, 0.20)), ss(-13.5, -16.0, dx * sx) * 0.8)       # caruncle
        ir = lin(iris_srgb)
        fib = fbm(M, 900.0, 473, 2)
        t = np.clip((r - PUP) / (R - PUP), 0, 1)
        ic = ir * (0.55 + 1.0 * fib)[:, None] * (1.25 - 0.45 * t)[:, None]
        ic = blend(ic, ir * np.array([1.9, 1.5, 1.0], np.float32), g(t - 0.22, 0.16) * 0.55 * fib)
        ic = blend(ic, ir * 0.18, ss(0.72, 1.0, t) * 0.85)
        c = blend(c, ic, ss(R + 0.35, R - 0.35, r))
        c = blend(c, lin((0.012, 0.010, 0.010)), ss(PUP + 0.25, PUP - 0.25, r))
        up, lo = float(spec.get("sculpt", {}).get("eye", {}).get("lid_up", 0.0)), -6.5
        shade = 0.90 - 0.72 * ss(up - 5.0, up + 0.8, dz) - 0.30 * ss(lo + 2.2, lo - 1.0, dz)     # lids and lashes shade the ball
        shade *= 1 - 0.35 * ss(9, 16, np.abs(dx))
        col[e] = c * np.clip(shade, 0.12, 1)[:, None]
        rough[e] = np.where(r < R + 1.0, 0.06, 0.16)


def paint_lashes(S, sel, lash, spec):
    """Alpha of the lash cards: single lashes growing away from the lid margin, sparse and short below."""
    E = spec.get("sculpt", {}).get("eye", {})
    c1, k = np.array(E.get("centre", [30.5, 0, 0]), float), float(E.get("scale", 1.0))
    P = S.P[sel][lash]
    dx, dy, dz = np.abs(P[:, 0]) - c1[0], P[:, 1] - c1[1], P[:, 2] - c1[2]
    up = dz > np.interp(dx, [-14, 0, 14], [-4.5, -2.5, -1.5])
    r = np.sqrt((dx / float(E.get("widen", 1.0))) ** 2 + dy ** 2 + dz ** 2)
    out = np.clip(r - 12.9 * k - 0.4, 0, None)                      # mm away from the ball
    pitch, length = np.where(up, 0.62, 1.25), np.where(up, 5.5, 2.6)
    w = dx / pitch + out * dx * 0.012
    i = np.floor(w)
    h = np.modf(np.abs(np.sin(i * 12.9898 + up * 3.1) * 43758.5))[0]
    t = out / (length * (0.65 + 0.5 * h))
    half = 0.36 * (1 - t) * np.where(up, 1.0, 0.6)
    a = np.clip((half - np.abs(w - i - 0.5 - (h - 0.5) * 0.3)) / 0.12 + 0.5, 0, 1) * (t < 1)
    return np.where(up & (out < 0.7), 1.0, a)


# ------------------------------------------------------------------ hair and brow strips
SHEET = {"dense": (0, 5), "wisp": (5, 7), "brow": (7, 8)}
COLS = 8


def strand_sheet(h, w, seed=11):
    """Painted strands: alpha, tone (0..1) and height, h rows from root (0) to tip, w columns."""
    rng = np.random.default_rng(seed)
    al, tn, ht = (np.zeros((h, w), np.float32) for _ in range(3))
    cw = w / COLS
    px = max(1.0, 0.8 * w / (SL.STRANDS[2] * 1024))                # strand widths follow the texture size
    v = (np.arange(h) + 0.5) / h
    xs = np.arange(w) + 0.5
    for kind, (c0, c1) in SHEET.items():
        for ci in range(c0, c1):
            x0 = ci * cw
            count = {"dense": 44, "wisp": 15, "brow": 9}[kind]
            clump = rng.normal(0, 0.10)
            lift_ = {0: -0.13, 1: 0.01, 2: 0.15, 3: -0.06, 4: 0.08}.get(ci, 0.05)      # locks differ in tone
            for i in range(count):
                back = i < count * 0.45
                r0 = rng.uniform(0.08, 0.92)
                conv = rng.uniform(0.1, 0.65) if kind == "dense" else rng.uniform(0.0, 0.35)
                r1 = r0 + (0.5 + clump * 2 - r0) * conv + rng.normal(0, 0.16 if kind == "dense" else 0.13)
                end = rng.uniform(0.50, 0.99) if kind == "dense" else rng.uniform(0.50, 0.98)
                bow, ph = rng.normal(0, 0.07), rng.uniform(0, 6.28)
                amp = 0.0 if kind == "brow" else 0.055
                cx = r0 + (r1 - r0) * v ** 1.4 + bow * np.sin(v * 3.1) + amp * v * np.sin(v * rng.uniform(5, 9) + ph)
                cx = x0 + np.clip(cx, 0.03, 0.97) * cw
                wd = (rng.uniform(1.2, 2.3) if kind == "dense" else rng.uniform(1.0, 1.7) if kind == "wisp" else rng.uniform(1.5, 2.4))
                wd *= px if kind != "brow" else max(1.0, 0.6 * px)
                if back:
                    wd *= 1.6
                hw = wd * (1 - 0.75 * ss(end * 0.45, end, v))
                on = (v < end)
                tone = np.clip(rng.normal(0.36 if back else 0.60, 0.17) + lift_, 0.05, 1) * (0.62 + 0.45 * ss(0, 0.6, v))
                d = np.abs(xs[None, :] - cx[:, None])
                cov = np.clip(hw[:, None] - d + 0.5, 0, 1) * on[:, None]
                m = cov > 0.30
                prof = np.sqrt(np.clip(1 - (d / np.maximum(hw[:, None] + 0.5, 0.6)) ** 2, 0, 1))
                tn[m] = (tone[:, None] * (0.72 + 0.28 * prof))[m]
                ht[m] = (prof * 0.6 + 0.4 * i / count)[m]
                al = np.maximum(al, cov)
    return al, tn, ht


def paint_strips(out_rgb, out_a, out_r, rough, ao, hair_lin, n, brow_lin=None):
    """Fill the strand cell of the finished maps (row 0 at V = 0)."""
    u0, v0, w, h = SL.STRANDS
    c0, r0 = int(round(u0 * n)), int(round(v0 * n))
    cw, rh = int(round(w * n)), int(round(h * n))
    al, tn, ht = strand_sheet(rh, cw)
    sl = (slice(r0, r0 + rh), slice(c0, c0 + cw))
    shade = (0.40 + 1.35 * tn)                                       # no near-black: undersides are dark already
    base = np.broadcast_to(hair_lin, (rh, cw, 3)).astype(np.float32).copy()
    if brow_lin is not None:
        base[:, int(cw * SHEET["brow"][0] / COLS):] = brow_lin
    warm = blend(base, base * np.array([1.06, 1.0, 0.92], np.float32), ss(0.5, 0.9, tn))
    out_rgb[sl] = np.where((al > 0.02)[..., None], warm * shade[..., None], base * 0.8)
    out_a[sl] = np.clip(al * 1.35, 0, 1)
    out_r[sl] = ht * 0.00035
    rough[sl] = 0.84
    root = ss(0.0, 0.45, (np.arange(rh) + 0.5) / rh)[:, None]
    ao[sl] = 0.74 + 0.26 * root
    return sl
