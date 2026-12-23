"""Plants of the valley: common juniper and male fern. Sizes follow the photos and floras named in the README."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from plant import *

rng = np.random.default_rng(SPEC["seed"])
JUN = [Item("juniper_1", (0, 4, 2, 4), .72), Item("juniper_2", (2, 4, 2, 4), .66)]
FERN = [Item("fern_1", (4, 4, 1, 4), .96), Item("fern_2", (5, 4, 1, 4), .96)]
BARK = Item("bark", (6, 3, 1, 1), .25, full=True); FAR = {"juniper": Item("juniper_far", (6, 0, 2, 1), 1)}


def plume(it, L, W, n):
    """The end of a juniper branch: shoots at sharp angles, needles in threes with a pale band inside."""
    S = 12; s = np.linspace(0, 1, S); lines, order = [np.stack([.032 * np.sin(s * 5 + rng.uniform(0, 6)) * s, s * L, -.05 * s ** 2], 1)], [0]
    def side(par, t, sg, ln, ang, o):
        i = t * (S - 1); k = min(int(i), S - 2); p = par[k] * (1 - i + k) + par[k + 1] * (i - k); d = par[k + 1] - par[k]; q = math.atan2(d[1], d[0]) + sg * (ang - rng.uniform(.0, .55) * s) + rng.normal(0, .22) * s; st = ln / (S - 1)
        c = p + np.stack([np.r_[0, np.cumsum(np.cos(q[:-1]) * st)], np.r_[0, np.cumsum(np.sin(q[:-1]) * st)], rng.normal(0, .06 if o == 1 else .02) * s - .1 * ln * s ** 2], 1); lines.append(c); order.append(o); return c
    for i in range(n):
        for sg in (-1, 1):
            t = .06 + .90 * (i + .5 * (sg > 0) + rng.uniform(-.45, .45)) / n
            if rng.random() < .08: continue
            ln = max(W * .80 * min(1, .6 + 1.6 * t) * (1 - t) ** .30 * rng.uniform(.50, 1.25), .06); c = side(lines[0], np.clip(t, .02, .96), sg, ln, rng.uniform(.45, 1.15), 1); m = int(ln / .0115)
            for j in range(1, m):
                for g in (-1, 1):
                    tt = (j + rng.uniform(-.4, .4)) / m; l2 = min(ln * .30 * (1 - tt) ** .3 * rng.uniform(.4, 1.6), .062)
                    if l2 > .014: side(c, np.clip(tt, .04, .96), g, l2, rng.uniform(.40, 1.15), 2)
    P, order = np.array(lines), np.array(order); nl = len(P); a = s[None, :, None]; r0 = np.array([.0048, .0021, .0013])[order][:, None]
    solid(it, *tubes(P, r0 * (1 - .7 * s), np.broadcast_to(np.array([.12, .075, .042]) * (1 - a) + np.array([.17, .16, .055]) * a, P.shape)))
    ln = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1); wh = (ln / .0036).astype(int); own = np.repeat(np.arange(nl), wh * 3); j = np.concatenate([np.arange(w * 3) for w in wh]); t = np.clip((j // 3 + .5) / wh[own] + rng.normal(0, .004, len(own)), 0, .999)
    i = t * (S - 1); k = np.minimum(i.astype(int), S - 2); f = (i - k)[:, None]; p = P[own, k] * (1 - f) + P[own, k + 1] * f; d = unit(P[own, k + 1] - P[own, k]); u = unit(np.cross(d, [0, 0, 1.0])); v = np.cross(u, d); N = len(own)
    phi = (j % 3) * 2.0944 + (j // 3 % 2) * 1.0472 + rng.normal(0, .25, N) + own * 1.7; rad = u * np.cos(phi)[:, None] + v * np.sin(phi)[:, None]; sw = np.radians(rng.normal(58, 9, N) - 30 * t ** 4)[:, None]; dr = d * np.cos(sw) + rad * np.sin(sw)
    L_ = rng.uniform(.0095, .0150, N) * (1 - .40 * t ** 3); w = rng.uniform(.00075, .00105, N); inner = unit(d - dr * (d * dr).sum(1, keepdims=True)); sd = np.cross(dr, inner); st = p + rad * .001
    V = np.stack([st - sd * w[:, None], st + sd * w[:, None], st + dr * (L_ * .6)[:, None] + sd * w[:, None], st + dr * (L_ * .6)[:, None] - sd * w[:, None], st + dr * L_[:, None], st + dr * (L_ * .5)[:, None] - inner * (w * .9)[:, None]], 1)
    T = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4], [1, 0, 5], [2, 1, 5], [4, 2, 5], [3, 4, 5], [0, 3, 5]]); fresh = rng.random(nl)[own]; y = np.clip(t ** 2 * (.3 + .7 * fresh) + rng.normal(0, .1, N), 0, 1)[:, None]
    col = (np.array([.066, .128, .062]) * (1 - y) + np.array([.162, .250, .092]) * y) * np.exp(rng.normal(0, .15, (N, 1)) + rng.normal(0, .22, nl)[own][:, None] + 11 * np.clip(p[:, 2:3] + .015, -.06, .045)); dead = rng.random(N) < .006; col[dead] = np.array([.16, .085, .035])
    C = np.repeat(col[:, None], 6, 1) * np.array([.5, .5, 1, 1, 1.25, .62])[None, :, None]; pale = (inner[:, 2] > .25)[:, None]; band = np.array([.19, .245, .19]); C[:, 2:4] = np.where(pale[:, None], C[:, 2:4] * .76 + band * .24, C[:, 2:4])
    solid(it, V.reshape(-1, 3), (T[None] + (np.arange(N) * 6)[:, None, None]).reshape(-1, 3), C.reshape(-1, 3)); print(f"  {it.id}: {nl} shoots, {N:,} needles")


def frond(it, L, W, pairs):
    """A male fern frond from above: pinnae cut into blunt lobes, longest in the middle, short at the base."""
    S = 16; s = np.linspace(0, 1, S); stalk = .13; bow = rng.uniform(-.012, .012); at = lambda t: np.array([bow * math.sin(t * 3), t * L, 0]); R = np.array([at(t) for t in s]); lines, rad, cl = [R], [np.linspace(.0036, .0008, S)], [np.linspace([.16, .10, .035], [.13, .19, .045], S)]
    vv, ff, cc, k = [], [], [], 0; edge = np.linspace(0, 1, 7)
    for i in range(pairs):
        for sg in (-1, 1):
            u = (i + .5 + .22 * sg + rng.uniform(-.1, .1)) / pairs; t = stalk + (1 - stalk) * u ** .93; ln = W / 2 * (float(smooth(-.35, .42, u)) * (1 - max(u - .42, 0) / .58) ** .80 + .012) * rng.uniform(.92, 1.06); ang = 1.38 - .50 * u + rng.normal(0, .045); base = at(t); a = math.pi / 2 - sg * ang + 0; q = a + sg * .16 * s; st = ln / (S - 1); lift = rng.normal(.0, .10)
            c = base + np.stack([np.r_[0, np.cumsum(np.cos(q[:-1]) * st)], np.r_[0, np.cumsum(np.sin(q[:-1]) * st)], lift * ln * s - .10 * ln * s ** 2 + .002], 1); lines.append(c); rad.append(np.linspace(.0011, .0003, S)); cl.append(np.tile([.12, .19, .05], (S, 1))); m = max(int(ln / .0068), 3); tone = math.exp(rng.normal(0, .10)); half = min(.0140, ln * .17 + .003)
            for j in range(m):
                for g in (-1, 1):
                    tt = (j + .5) / m; x = tt * (S - 1); h = min(int(x), S - 2); p = c[h] * (1 - x + h) + c[h + 1] * (x - h); d = unit(c[h + 1] - c[h]); l2 = half * (1 - tt) ** .55 * (1.0 if tt > .08 else .85) * rng.uniform(.9, 1.08) + .0012; w2 = ln / m * .60; o = np.array([-d[1], d[0], 0]) * g; e = unit(o + d * .32)
                    wd = w2 * np.array([.85, 1, 1, .98, .90, .66, 0]); up = np.array([0, 0, 1.0]); tilt = rng.normal(-.05, .16)                          # blunt lobe: wide until close to its end
                    mid = p + e * (edge * l2)[:, None] + up * ((np.sin(edge * 2.6) * .22 + tilt * edge) * l2 + .0012)[:, None]; A, B = mid - d * wd[:, None] - up * (.28 * wd)[:, None], mid + d * wd[:, None] - up * (.28 * wd)[:, None]
                    V = np.concatenate([A, mid, B]); n = 7; F = [(r + z * n, r + 1 + z * n, r + 1 + (z + 1) * n, r + (z + 1) * n) for z in range(2) for r in range(n - 1)]; F = F if sg * g > 0 else F
                    young = u ** 1.5 * .45 + tt * .25; col = (np.array([.036, .078, .021]) * (1 - young) + np.array([.076, .136, .036]) * young) * tone * math.exp(rng.normal(0, .07)); C = np.tile(col, (3 * n, 1)); C[n:2 * n] *= 1.28
                    vv.append(V); cc.append(C); ff.append(np.array(F) + k); k += 3 * n
    solid(it, np.vstack(vv), np.vstack(ff), np.vstack(cc)); solid(it, *tubes(np.array(lines), np.array(rad), np.array(cl))); print(f"  {it.id}: {k // 21:,} lobes")


def draw():
    plume(JUN[0], .66, .27, 13); plume(JUN[1], .60, .25, 12); frond(FERN[0], .90, .215, 31); frond(FERN[1], .86, .195, 29)
    n = 96; x, y = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(0, 1, n)); g = np.zeros((n, n)); r = np.random.default_rng(3)          # grey-brown bark in long strips
    for f in (5, 11, 23, 41): g += np.sin(x * f * 6.28 + 2.2 * np.sin(y * r.uniform(4, 9) + r.uniform(0, 6)) + r.uniform(0, 6)) / f ** .5
    g /= np.abs(g).max(); m = BARK.metres; V = np.stack([x * m, y * m, g * .003], -1).reshape(-1, 3); i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel(); solid(BARK, V, np.stack([i, i + 1, i + n + 1, i + n], 1), (np.array([.112, .108, .102]) * np.exp(g[..., None] * .55)).reshape(-1, 3))


def juniper(var):
    r = np.random.default_rng(var["seed"]); H, R = var["height"], var["radius"]; ph = r.uniform(0, 6.28, 6)
    lobe = lambda a, z: 1 + (.17 * math.sin(2 * a + ph[0]) + .13 * math.sin(3 * a + ph[1]) + .08 * math.sin(5 * a + ph[2] + 3 * z)) * (1 - .4 * z); mid = np.array([0, 0, H * .28])
    leaves = []; reach = [r.uniform(0, 6.28) + j * 2.1 + r.normal(0, .3) for j in range(3)]                 # three low boughs reach out further
    for i in range(128):                                                          # tips spread evenly over a lobed mound; a quarter lie deeper and close the gaps
        deep = i % 4 == 3; z = .02 + .97 * ((i + .5) / 128) ** 1.12; a = i * 2.39996 + r.normal(0, .16); h = math.sqrt(1 - z * z); out = np.array([math.cos(a), math.sin(a), 0]); k = lobe(a, z) * (1 + .12 * max(math.cos(a - q_) for q_ in reach) ** 9 * (z < .55) if max(math.cos(a - q_) for q_ in reach) > 0 else 1) * (r.uniform(.50, .74) if deep else r.uniform(.80, .98)); tip = out * h * R * k + np.array([0, 0, .12 + z * H * .84 * min(k, 1.05) * (1 + .10 * math.sin(2 * a + ph[3]))])
        D = unit(out * (.22 + .58 * h) + np.array([0, 0, .50 + .45 * z]) + np.cross([0, 0, 1.0], out) * r.normal(0, .42)); size = r.uniform(.92, 1.34) * (1 - .22 * z); it = JUN[i % 2]; ln = it.length * size; p = tip - D * ln * .88; p[:2] *= .82 if z < .3 else .92; p[2] = max(p[2], .03); D = unit(tip - p)
        side = np.cross(D, [0, 0, 1.0]); N = np.cross(unit(side), D); g = r.normal(0, .50 if z > .25 else .22); N = N * math.cos(g) + unit(side) * math.sin(g); N = N if N @ (tip - mid) > 0 else -N; leaves.append((it, p, D, N, size, r.uniform(.10, 1.0), r.uniform(.84, 1.16), r.random(), deep))
    stems = []
    for i in range(7):
        a = i * 6.283 / 7 + r.normal(0, .2); e = r.uniform(.25, 1.1); o = np.array([math.cos(a), math.sin(a), 0]); ln = R * lobe(a, .4) * .74 * (.8 + .2 * math.cos(e)); m = o * ln * .42 + [0, 0, .10 + ln * .30 * math.sin(e)]; q = o * ln * (.95 * math.cos(e * .7)) + [0, 0, .16 + H * .62 * math.sin(e)]
        stems.append((np.array([o * .05 + [0, 0, -.1], m * .6 + r.normal(0, .035, 3), (m + q) / 2 * .92 + r.normal(0, .05, 3), q * .82]), np.array([.026, .019, .013, .005]) * r.uniform(.8, 1.2)))
    def edge(p): d = p - np.array([0, 0, .05]); z = min(max(d[2] / H, 0), 1); a = math.atan2(d[1], d[0]); return math.sqrt((math.hypot(d[0], d[1]) / R) ** 2 + (d[2] / H) ** 2) / lobe(a, z)
    shade = lambda p: float((.48 + .52 * smooth(.35, .95, edge(p))) * (.74 + .26 * smooth(0, H * .55, p[2]))); crown = lambda p, n: unit((p - mid) * [1, 1, 1.25]) * .72 + np.array([0, 0, .32]) + n * .38
    def build(l):
        b = Build(H, shade, crown, .38)
        for i, (it, p, D, N, size, bend, tone, phase, deep) in enumerate(leaves):
            if l == 0: b.card(it, p, D, N, size, bend * (.4 if deep else 1), (0, 5) if deep else (0, 2, 5), 0, tone, 1.18, phase, .45)
            elif i % 2 == 0: b.card(it, p - D * .05, D, N, size * 1.20, bend * .5, (0, 5), 0, tone, 1.36, phase, .45)
        for i, (P, q) in enumerate(stems):
            if l == 0: b.stem(BARK, P, q, 3, 1.0)
            elif i % 3 == 0: b.stem(BARK, P[[0, 3]], q[[0, 3]] * 1.2, 3, 1.0)
        return b
    return dict(build=build, crown=crown, sway=.38)


def fern(var):
    r = np.random.default_rng(var["seed"]); n = var["fronds"]; L = var["length"]; fr = []
    for i in range(n):                                                            # an outer ring that arches over and an inner, steeper one
        young = i >= 8; a = i * 6.283 / 8 + r.normal(0, .15) if not young else (i - 8 + .4) * 6.283 / (n - 8) + r.normal(0, .2); e = r.uniform(.95, 1.18) if not young else r.uniform(1.24, 1.42); size = r.uniform(.86, 1.10) * L / .9 * (r.uniform(.72, .92) if young else 1); o = np.array([math.cos(a), math.sin(a), 0]); D = o * math.cos(e) + np.array([0, 0, math.sin(e)]); N = np.array([0, 0, 1.0]) * math.cos(e) - o * math.sin(e); X = np.cross(D, N); g = r.normal(0, .22); N = N * math.cos(g) + X * math.sin(g)
        fr.append((FERN[i % 2], o * .03 + [0, 0, -.03], D, N, size, r.uniform(1.35, 1.85) if not young else r.uniform(.9, 1.3), r.uniform(.88, 1.12), r.random(), young))
    H = L * .84; shade = lambda p: float(.20 + .80 * smooth(.0, .55, math.hypot(p[0], p[1]) * .7 + p[2] * .75)); crown = lambda p, m: (m if m[2] > 0 else -m) * .50 + np.array([p[0], p[1], 0]) * .35 + np.array([0, 0, .70])
    def build(l):
        b = Build(H, shade, crown, .25)
        for it, p, D, N, size, bend, tone, phase, young in fr:
            if l == 0: b.card(it, p, D, N, size, bend, (0, 2, 4, 5) if young else (0, 1, 2, 4, 5), .20, tone, 1.24, phase, .55, 1.5)
            else: b.card(it, p, D, N, size, bend, (0, 2, 5), 0, tone, 1.30, phase, .55, 1.5)
        return b
    return dict(build=build, crown=crown)


sheet(JUN + FERN + [BARK], draw)
finish([dict(v, **{"juniper": juniper, "fern": fern}[v["species"]](v)) for v in SPEC["variants"]], FAR, BARK)
