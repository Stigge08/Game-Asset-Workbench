"""The kit's seamless surfaces, 3 x 3 m each: stone, plaster, boards, core (the inside of a broken wall), slate and shingle.

    blender -b --factory-startup --python art/buildings/village/scripts/surfaces.py -- art/buildings/village/surfaces/<name>/surface.json [--preview]

Each is a height field modelled in metres, laid flat and baked by the shared ground template (art/ground/_template).
Image up is up on the wall. Colours stay close to neutral, because the game tints them per house.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "ground", "_template"))
from ground import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roofing import COURSES, layout

N = 1024 if PREVIEW else 2048                              # vertices per side
S = SPEC["seed"]
u = np.arange(N) / N * T
X, Y = np.meshgrid(u, u)
ff = lambda beta, lo, hi, k: field(N, beta, lo, hi, S + k).astype(np.float32)                                    # noqa: E731
mix = lambda a, b, k: a + (b - a) * (k[..., None] if np.ndim(k) == 2 and np.ndim(a + b) != 2 else k)             # noqa: E731
rgb = lambda *c: np.array(c, np.float32)                                                                       # noqa: E731


def cuts(r, n, spread):
    """n uneven stretches around the tile, as end points between 0 and 1."""
    w = np.exp(r.normal(0, spread, n))
    return np.sort((np.cumsum(w) / w.sum() + r.random()) % 1)


def pieces(name, rects):
    """Where single stones or boards lie in the tile (x, y, width, height in m, y up), for the kit's sills, quoins and beams."""
    json.dump({"tileMetres": T, "pieces": [[round(float(v), 4) for v in q] for q in rects]}, open(os.path.join(os.path.dirname(SPEC_PATH), "pieces.json"), "w"), indent=1)


def cells(gx, gy, warp, seed, jit=.9, drop=0.0):
    r = np.random.default_rng(S + seed); site = (np.stack(np.meshgrid(np.arange(gx), np.arange(gy)), -1) + .5 + jit * (r.random((gy, gx, 2)) - .5)) * [T / gx, T / gy]
    px, py = X + warp[0], Y + warp[1]; cx, cy = np.floor(px / T * gx).astype(int), np.floor(py / T * gy).astype(int); near = []
    for oy in (-2, -1, 0, 1, 2):
        for ox in (-2, -1, 0, 1, 2):
            ix, iy = cx + ox, cy + oy; s = site[iy % gy, ix % gx]
            near.append((s[..., 0] + np.floor_divide(ix, gx) * T - px, s[..., 1] + np.floor_divide(iy, gy) * T - py, (iy % gy) * gx + ix % gx))
    gone = r.random(gx * gy) < drop; near = [(dx + 9 * gone[i], dy, i) for dx, dy, i in near]
    best = np.full((N, N), 1e9); bx, by, bid = best.copy(), best.copy(), np.zeros((N, N), int)
    for dx, dy, i in near:
        d = dx * dx + dy * dy; m = d < best; best[m] = d[m]; bx[m] = dx[m]; by[m] = dy[m]; bid[m] = i[m]
    edge = np.full((N, N), 1e9)
    for dx, dy, i in near:
        ex, ey = dx - bx, dy - by; l = np.hypot(ex, ey); edge = np.where(l > 1e-5, np.minimum(edge, (.5 * (dx + bx) * ex + .5 * (dy + by) * ey) / np.maximum(l, 1e-5)), edge)
    return bid, -bx, -by, edge, gx * gy


def stone_face(bid, dx, dy, n, seed, depth, tilt):
    """Split faces: every stone stands out by its own amount, leans a little and has a rough, chipped skin."""
    r = np.random.default_rng(S + seed); o, a, b = r.uniform(-depth, depth, n), r.normal(0, tilt, n), r.normal(0, tilt, n)
    ph = r.uniform(0, 1, (n, 2)); g = ff(2.4, 3, 60, seed + 1)
    i, j = ((np.arange(N)[:, None] + ph[bid, 0] * N).astype(int) % N), ((np.arange(N)[None] + ph[bid, 1] * N).astype(int) % N)
    skin = g[i, j]                                         # the noise jumps from stone to stone, as split faces do
    chips = np.round(skin * 1.6 + ff(1.4, 20, 200, seed + 2) * .25) / 1.6
    return o[bid] + a[bid] * dx + b[bid] * dy + .0032 * skin + .0026 * chips + .0009 * ff(1.0, 60, 500, seed + 3)


def lime(seed, rough=.0016):
    return rough * ff(1.6, 12, 400, seed) + .0035 * ff(2.6, 2, 16, seed + 1)


def stone():
    """Rubble: split stones of 15 to 45 cm as they were found, bedded roughly flat, with sunken lime mortar and small wedges."""
    wx, wy = .030 * ff(2.6, 2, 16, 1) + .006 * ff(2, 16, 90, 31), .022 * ff(2.6, 2, 16, 2) + .006 * ff(2, 16, 90, 32)
    A = cells(12, 19, (wx, wy), 3, 1.0, .26); bid, dx, dy, d, n = A; r = np.random.default_rng(S + 9); W = cells(46, 52, (wx, wy), 33, 1.0); wedge = (r.random(W[4]) < .45)[W[0]]
    q = []
    for i in range(n):                                     # the largest upright rectangle inside a stone, for dressed stones
        m = np.flatnonzero((bid == i) & (d > .022))
        if len(m) > 800:
            xs, ys = X.flat[m], Y.flat[m]; xm, ym = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
            if np.ptp(xs) < .8 and np.ptp(ys) < .6:
                M = (bid == i) & (d > .022)
                for k in np.arange(.95, .3, -.05):
                    a, b = np.ptp(xs) * k, np.ptp(ys) * k
                    if M[(abs(X - xm) < a / 2) & (abs(Y - ym) < b / 2)].all():
                        q.append((xm - a / 2, ym - b / 2, a, b)); break
    pieces("stone", sorted(q, key=lambda v: -v[2] * v[3])[:12])
    d = d + .004 * ff(1.8, 20, 160, 4)
    face = .030 + stone_face(bid, dx, dy, n, 5, .009, .07) - .020 * (1 - smooth(.004, .060, d)) ** 2
    fill = r.uniform(-.006, .008, n)[bid]; mortar = .004 + lime(11) + fill * .5; k = smooth(.009, .020, d)
    small = .012 + stone_face(W[0], W[1], W[2], W[4], 40, .004, .2) - .010 * (1 - smooth(0, .016, W[3])) ** 2; mortar = np.maximum(mortar, np.where(wedge & (W[3] > .004), small, -1)); chip = mortar == small
    H = np.maximum(mortar, mix(mortar - .008, face, k)); is_m = 1 - smooth(-.0015, .0015, face * k + (1 - k) * -1 - mortar)
    base = np.array([[.120, .112, .098], [.165, .148, .120], [.205, .172, .128], [.085, .083, .080], [.150, .122, .094], [.235, .212, .172]], np.float32)
    c = base[r.choice(6, n, p=[.26, .22, .17, .15, .12, .08])] * r.uniform(.72, 1.22, (n, 1)); c = c[bid]
    c = c * (1 + .14 * ff(1.8, 6, 200, 12) + .08 * ff(.8, 100, 700, 13))[..., None]
    c = mix(c, c * rgb(1.12, .96, .76), .6 * smooth(.4, 1.5, ff(2.2, 3, 30, 14)))                                       # iron stains
    c = mix(c, rgb(.27, .265, .20) * (1 + .1 * ff(1, 60, 500, 15))[..., None], .7 * smooth(1.45, 1.8, ff(1.9, 10, 90, 16)))  # pale lichen
    m = rgb(.180, .162, .130) * (1 + .12 * ff(1.5, 8, 300, 17))[..., None]; m = np.where(chip[..., None], base[W[0] % 6] * (1 + .12 * ff(1.5, 8, 300, 34))[..., None], m); m = mix(m, rgb(.055, .050, .040), .8 * smooth(.4, -1.3, fill / .006 + .4 * ff(2, 4, 40, 18)))
    c = mix(c, m, is_m); c = mix(c, c * .50, .7 * smooth(.022, .0, d) * (1 - .3 * is_m))
    return H, c, .86 + .08 * is_m


def plaster():
    H = .0026 * ff(2.8, 2, 14, 1) + .0013 * ff(1.9, 14, 90, 2) + .0006 * ff(1.0, 90, 600, 3)
    a = np.abs(ff(2.6, 3, 40, 4)); b = np.abs(ff(2.4, 3, 60, 5)); zone = smooth(.2, 1.2, ff(2.8, 1, 5, 6))                  # hair cracks, only in places
    crack = np.maximum(smooth(.020, .004, a) * zone, .8 * smooth(.016, .003, b) * smooth(.3, 1.3, ff(2.8, 1, 5, 7)))
    coat = .8 * smooth(.9, 1.25, ff(2.9, 2, 200, 8) + .25 * ff(1.6, 20, 300, 18))           # the thin limewash has come off here and there
    H = H - .0035 * crack - .0016 * coat
    c = rgb(.400, .375, .325) * (1 + .045 * ff(2.2, 3, 40, 9) + .035 * ff(1.0, 60, 600, 10))[..., None]
    c = mix(c, rgb(.300, .262, .205) * (1 + .08 * ff(1, 60, 500, 11))[..., None], coat)
    g = ff(2.4, 2, 60, 12); k = np.fft.fft2(g) * np.exp(-((np.fft.fftfreq(N, 1 / N)[:, None] / 5) ** 2)); run = np.fft.ifft2(k).real; run = run / run.std()    # drawn out downwards by rain
    c = mix(c, c * rgb(.66, .62, .54), .25 * smooth(.5, 2.0, run)); c = mix(c, c * rgb(.80, .77, .68), .5 * smooth(.4, 1.8, ff(2.4, 2, 12, 13)))
    c = mix(c, rgb(.15, .14, .12), .8 * crack)
    return H, c, .93 - .04 * coat


def boards():
    r = np.random.default_rng(S); n = 16; e = cuts(r, n, .16); q = (X + .0016 * ff(2.6, 1, 10, 1)) / T % 1; j = np.searchsorted(e, q.ravel()).reshape(q.shape) % n
    x = (q - e[j - 1]) % 1 * T; w = ((e - np.roll(e, 1)) % 1)[j] * T; d = np.minimum(x, w - x); t = (x / w - .5) * 2
    pieces("boards", [(e[k - 1] * T, 0, ((e[k] - e[k - 1]) % 1) * T, T) for k in range(1, n)])
    ph = r.integers(0, N, n)[j]; I = np.arange(N)[:, None]
    def grain(beta, lo, hi, k, stretch):                   # long fibres: noise with little change along the board
        g = np.random.default_rng(S + k).standard_normal((N, N)); fy, fx = np.fft.fftfreq(N, 1 / N)[:, None], np.fft.rfftfreq(N, 1 / N)[None]
        z = np.hypot(fy * stretch, fx); a = np.where((z >= lo) & (z <= hi), np.maximum(z, 1e-6) ** (-beta / 2), 0); g = np.fft.irfft2(np.fft.rfft2(g) * a, s=(N, N)); g /= g.std()
        return g[(I + ph) % N, np.arange(N)[None]]
    fib, fine = grain(1.0, 10, 500, 2, 15), grain(.4, 160, 1000, 3, 18); line = smooth(.10, .02, np.abs(grain(1.4, 20, 300, 9, 34))) * smooth(-.3, .9, grain(2.4, 2, 30, 10, 5))        # line: thin open grain
    ring = np.sin((x * r.uniform(150, 260, n)[j] + 2.6 * grain(2.6, 1, 30, 4, 9)))
    knot = np.zeros((N, N)); kr = np.full((N, N), 9.0)
    for i in range(n):
        for _ in range(r.integers(1, 4)):
            cx, cy = r.uniform(.25, .75), r.uniform(0, T); m = j == i; dy = (Y - cy + T / 2) % T - T / 2; kr = np.where(m, np.minimum(kr, np.hypot((x - cx * w), dy * .55) / r.uniform(.010, .020)), kr)
    knot = smooth(1.25, .8, kr); halo = smooth(3.2, 1.0, kr)
    split = smooth(.035, .01, np.abs(grain(2.4, 2, 30, 6, 40))) * smooth(.8, 1.6, grain(2.6, 1, 8, 7, 3))
    H = r.uniform(-.004, .004, n)[j] - .0035 * t * t * r.choice([1, -.6], n, p=[.7, .3])[j] + .0011 * fib + .0005 * fine + .0006 * ring - .0016 * line - .005 * split - .0012 * knot
    H = np.where(d < .0035, -.022, H - .006 * smooth(.011, .003, d))
    base = np.array([[.150, .112, .078], [.185, .145, .105], [.175, .158, .135], [.120, .088, .062], [.205, .172, .130]], np.float32)[r.choice(5, n, p=[.28, .24, .2, .14, .14])] * r.uniform(.72, 1.0, (n, 1))
    c = base[j] * (1 + .16 * fib + .08 * fine + .07 * ring)[..., None]; c = mix(c, rgb(.215, .205, .185) * (1 + .12 * fib)[..., None], .7 * smooth(-.2, 1.5, grain(2.4, 1, 40, 8, 14)))     # greyed by weather
    c = mix(c, c * .50, .65 * line); c = mix(c, c * .55, .7 * halo); c = mix(c, rgb(.05, .036, .026), .8 * knot); c = mix(c, rgb(.02, .016, .012), np.maximum(.9 * split, 1.0 * (d < .0035)))
    for yy in (.35, 1.85):                                # two rows of nails with rust runs
        for i in range(n):
            wi = ((e - np.roll(e, 1)) % 1)[i] * T; dx, dy = x - wi * r.uniform(.35, .65), (Y - yy - r.normal(0, .012) + T / 2) % T - T / 2; m = j == i; h = m & (np.hypot(dx, dy) < .0055)
            H = np.where(h, H + .002, H); c = mix(c, rgb(.075, .05, .035), np.where(m, .55 * np.exp(-(dx / .006) ** 2) * smooth(-.16, -.005, dy) * (dy < 0), 0)); c = np.where(h[..., None], rgb(.06, .045, .038), c)
    return H, np.maximum(c, .008), .82 + .06 * np.clip(fib, -1, 1)


def core():
    wx, wy = .02 * ff(2.4, 2, 30, 1), .02 * ff(2.4, 2, 30, 2); A = cells(11, 15, (wx, wy), 3); B = cells(34, 38, (wx, wy), 4); r = np.random.default_rng(S)
    fa = .045 + stone_face(A[0], A[1], A[2], A[4], 5, .022, .22) - .03 * (1 - smooth(.0, .05, A[3])) ** 2; fb = .018 + stone_face(B[0], B[1], B[2], B[4], 9, .010, .25) - .012 * (1 - smooth(0, .02, B[3])) ** 2
    ka = (r.random(A[4]) < .62)[A[0]] * smooth(.006, .014, A[3]); kb = (r.random(B[4]) < .55)[B[0]] * smooth(.003, .008, B[3])
    m = .012 + lime(20, .0016) + .005 * ff(2.2, 8, 200, 22); H = np.maximum(m, np.where(kb > .5, fb, -1)); H = np.maximum(H, np.where(ka > .5, fa, -1)); is_a, is_b = (H == fa) & (ka > .5), (H == fb) & (kb > .5)
    c = rgb(.33, .295, .235) * (1 + .12 * ff(1.5, 6, 300, 23))[..., None]; pal = np.array([[.20, .19, .175], [.25, .225, .185], [.165, .16, .155], [.29, .265, .22]], np.float32)
    ca, cb = pal[r.integers(0, 4, A[4])] * r.uniform(.8, 1.2, (A[4], 1)), pal[r.integers(0, 4, B[4])] * r.uniform(.8, 1.2, (B[4], 1)); g = (1 + .12 * ff(1.6, 8, 300, 24))[..., None]
    c = np.where(is_b[..., None], cb[B[0]] * g, c); c = np.where(is_a[..., None], ca[A[0]] * g, c); c = mix(c, rgb(.36, .325, .265), .45 * smooth(.1, 1.5, ff(1.9, 6, 120, 25)))              # lime dust
    return H, c, np.full((N, N), .95)


def courses(split):
    """The slabs of roofing.py: number, distance from the left edge, width and height above the lower edge (0 to 1) for every point."""
    row = np.floor(Y / T * COURSES).astype(int) % COURSES; t = Y / T * COURSES % 1; bid, x, w, base = np.zeros((N, N), int), np.zeros((N, N)), np.zeros((N, N)), 0; lift = np.zeros((N, N))
    for c, slabs in enumerate(layout()):
        m = row == c
        for s in slabs:
            cuts_ = [0] + (s["splits"] if split else []) + [1]; q = (X - s["x"]) % T
            for a, b in zip(cuts_, cuts_[1:]):
                k = m & (q >= a * s["w"]) & (q < b * s["w"]); bid[k] = base; x[k] = q[k] - a * s["w"]; w[k] = (b - a) * s["w"]; base += 1
            k = m & (q < s["w"]); lift[k] = s["lift"][0] + (s["lift"][1] - s["lift"][0]) * q[k] / s["w"]
    return bid, x, w, t, lift, base


def slate():
    """Split slates: layered skin, chipped lower edges, blue grey with some brown and rusty ones, pale lichen."""
    bid, x, w, t, lift, n = courses(False); r = np.random.default_rng(S); d = np.minimum(x, w - x); low = t * T / COURSES
    skin = stone_face(bid, x - w / 2, low, n, 5, .002, .012); leaf = ff(2.2, 4, 90, 3) + .35 * ff(1.6, 60, 300, 4); step = np.floor(leaf * 1.3) / 1.3
    chip = .0045 + .0032 * ff(2.0, 14, 160, 6) + .014 * smooth(1.6, 2.4, ff(2.2, 8, 60, 7)); gap = np.maximum(smooth(.0028, .0016, d), smooth(1.0, .6, low / np.maximum(chip, .0012)))
    H = lift * (1 - t) + .55 * skin + .0011 * step + .0004 * ff(1, 80, 600, 8) - .004 * (1 - smooth(0, .016, np.minimum(d, low + .004))) ** 2; H = H - .016 * gap
    base = np.array([[.098, .108, .118], [.122, .130, .138], [.080, .088, .100], [.140, .140, .136], [.125, .112, .096], [.104, .118, .112]], np.float32)
    c = (base[r.choice(6, n, p=[.28, .24, .18, .12, .08, .10])] * r.uniform(.72, 1.28, (n, 1)))[bid]
    c = c * (1 + .10 * step + .08 * ff(1.4, 20, 500, 9))[..., None]; c = mix(c, c * rgb(1.5, 1.08, .70), .7 * smooth(.9, 1.9, ff(2.2, 3, 60, 10)))
    c = mix(c, rgb(.235, .240, .205) * (1 + .12 * ff(1, 60, 500, 11))[..., None], .42 * smooth(1.5, 2.3, ff(2.0, 7, 90, 12) + .45 * ff(1.0, 60, 500, 15)))
    c = mix(c, rgb(.19, .145, .062), .45 * smooth(2.3, 2.9, ff(1.8, 12, 120, 13) + .4 * ff(1.0, 60, 500, 16)))                                     # yellow lichen, rare
    c = mix(c, c * .62, .6 * smooth(.80, 1.0, t)); c = mix(c, c * 1.18, .6 * smooth(.022, .006, low) * (1 - gap)); c = mix(c, rgb(.018, .018, .018), .9 * gap)
    return H, np.maximum(c, .008), .70 + .10 * np.clip(ff(2, 6, 200, 14), -1, 1)


def shingle():
    """Split larch shingles: raised grain, ends worn thin and dark, silver grey over brown, some cupped, some newer."""
    bid, x, w, t, lift, n = courses(True); r = np.random.default_rng(S); d = np.minimum(x, w - x); low = t * T / COURSES; ph = r.integers(0, N, n)[bid]; I = np.arange(N)[:, None]; s = (x / w - .5) * 2
    def grain(beta, lo, hi, k, stretch):
        g = np.random.default_rng(S + k).standard_normal((N, N)); fy, fx = np.fft.fftfreq(N, 1 / N)[:, None], np.fft.rfftfreq(N, 1 / N)[None]
        z = np.hypot(fy * stretch, fx); a = np.where((z >= lo) & (z <= hi), np.maximum(z, 1e-6) ** (-beta / 2), 0); g = np.fft.irfft2(np.fft.rfft2(g) * a, s=(N, N)); g /= g.std()
        return g[(I + ph) % N, np.arange(N)[None]]
    fib, fine = grain(1.0, 16, 500, 2, 13), grain(.4, 160, 1000, 3, 16); split = smooth(.05, .015, np.abs(grain(2.2, 4, 40, 4, 26))) * smooth(.7, 1.4, grain(2.6, 1, 10, 5, 3)) * smooth(.9, .3, t)
    end = .004 + .004 * np.abs(grain(1.2, 40, 400, 6, 30)) + r.uniform(0, .007, n)[bid]; gap = np.maximum(smooth(.0042, .0026, d), smooth(1.0, .7, low / end))
    H = lift * (1 - t) + r.uniform(-.003, .003, n)[bid] + .004 * s * s * r.choice([1, -.5], n, p=[.6, .4])[bid] * (1 - t) + .0013 * fib + .0005 * fine - .004 * split - .003 * (1 - smooth(0, .010, d)) ** 2; H = H - .016 * gap
    base = np.array([[.165, .150, .128], [.190, .178, .158], [.135, .112, .086], [.120, .108, .094], [.200, .150, .098]], np.float32)
    c = (base[r.choice(5, n, p=[.30, .26, .19, .17, .08])] * r.uniform(.70, 1.22, (n, 1)))[bid]; c = c * (1 + .17 * fib + .08 * fine)[..., None]
    c = mix(c, rgb(.205, .200, .188) * (1 + .13 * fib)[..., None], .55 * smooth(-.2, 1.6, grain(2.4, 1, 40, 8, 10)))
    c = mix(c, c * .52, .75 * smooth(.055, .0, low + .012 * fib) * r.uniform(.3, 1, n)[bid]); c = mix(c, c * .66, .6 * smooth(.80, 1.0, t)); c = mix(c, c * .4, .8 * split)
    c = mix(c, rgb(.225, .230, .185), .35 * smooth(1.7, 2.5, ff(1.8, 12, 130, 12) + .4 * ff(1.0, 60, 500, 15))); c = mix(c, rgb(.016, .014, .012), .92 * gap)
    return H, np.maximum(c, .008), .86 + .05 * np.clip(fib, -1, 1)


H, col, rough = {"slate": slate, "shingle": shingle, "stone": stone, "plaster": plaster, "boards": boards, "core": core}[SPEC["name"]]()
i = np.arange(N + 1) % N                                   # the edge row is repeated, so the copies meet
g = lambda a: a[np.ix_(i, i)]                                                                                  # noqa: E731
gx, gy = np.meshgrid(np.arange(N + 1) / N * T, np.arange(N + 1) / N * T)
make(SPEC["name"], np.c_[gx.ravel(), gy.ravel(), g(H).ravel()], quads=grid_quads(N + 1, N + 1, 1), col=np.stack([g(col[..., k]) for k in range(3)], -1).reshape(-1, 3), rough=g(np.broadcast_to(rough, (N, N))).ravel())
finish()
