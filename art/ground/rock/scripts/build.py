"""Rock: weathered, jointed grey gneiss for cliffs and outcrops. Shared code: art/ground/_template/ground.py.

One height field. Long, nearly level beds are cut by cross joints that stop at the bed borders, at two sizes, so blocks
are uneven slabs and not closed cells. Small shattered cells appear only in patches; the calm faces between carry the fine
banding of gneiss. Image up is up on a wall. Dust and lichen settle by height and slope.
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from ground import *

N = 1024 if PREVIEW else 2048
S = SPEC["seed"]
u = np.arange(N) / N * T
X, Y = np.meshgrid(u, u)
ff = lambda beta, lo, hi, k: field(N, beta, lo, hi, S + k).astype(np.float32)


def cells(gx, gy, warp, seed, shear=0, jit=0.85):
    """Periodic Voronoi cells on a gx x gy grid. Returns the cell id, offset from its site and distance to the border (m)."""
    r = np.random.default_rng(S + seed)
    site = (np.stack(np.meshgrid(np.arange(gx), np.arange(gy)), -1) + 0.5 + jit * (r.random((gy, gx, 2)) - 0.5)) * [T / gx, T / gy]
    px, py = (X + warp[0] + shear * Y).astype(np.float32), (Y + warp[1]).astype(np.float32)
    cx, cy = np.floor(px / T * gx).astype(int), np.floor(py / T * gy).astype(int)
    near = []                                                # corners of the 5 x 5 block can never be nearest
    for oy in (-2, -1, 0, 1, 2):
        for ox in (-2, -1, 0, 1, 2):
            if abs(ox * oy) == 4: continue
            ix, iy = cx + ox, cy + oy
            s_ = site[iy % gy, ix % gx]
            near.append(((s_[..., 0] + np.floor_divide(ix, gx) * T - px).astype(np.float32),
                         (s_[..., 1] + np.floor_divide(iy, gy) * T - py).astype(np.float32), (iy % gy) * gx + ix % gx))
    best = np.full((N, N), 1e9, np.float32); bx, by, bid = best.copy(), best.copy(), np.zeros((N, N), int)
    for dx, dy, i in near:
        d = dx * dx + dy * dy; m = d < best
        best[m] = d[m]; bx[m] = dx[m]; by[m] = dy[m]; bid[m] = i[m]
    edge = np.full((N, N), 1e9, np.float32)
    for dx, dy, i in near:
        ex, ey = dx - bx, dy - by; l = np.hypot(ex, ey)
        edge = np.where(l > 1e-5, np.minimum(edge, (0.5 * (dx + bx) * ex + 0.5 * (dy + by) * ey) / np.maximum(l, 1e-5)), edge)
    return bid, -bx, -by, edge, gx * gy


def faces(c, depth, tilt, seed, loose=.35):
    """Each cell a plane at its own depth. Slopes come from three joint directions, so faces catch the light in groups."""
    bid, dx, dy, _, n = c
    r = np.random.default_rng(S + seed)
    sets = np.array([[.15, -1.0], [.95, .45], [-.80, .55]]) * tilt
    g = sets[r.choice(3, n, p=[.42, .30, .28])] * r.uniform(.35, 1.25, (n, 1)) + r.normal(0, tilt * loose, (n, 2))
    o = r.uniform(-1, 1, n) * depth
    return (o[bid] + g[bid, 0] * dx + g[bid, 1] * dy).astype(np.float32)


def blur(g, metres):
    k2 = np.fft.fftfreq(N, 1 / N)[:, None] ** 2 + np.fft.rfftfreq(N, 1 / N)[None] ** 2
    return np.fft.irfft2(np.fft.rfft2(g) * np.exp(-2 * (math.pi * metres / T) ** 2 * k2), s=g.shape).astype(np.float32)


def beds(count, length, warp, seed, spread, slant, dip=0):
    """Slabs: `count` beds of uneven thickness across the tile (dip 1 or -1 turns them by 45 degrees), each cut into blocks about `length` metres long.
    Returns block id, bed id, offset from the block centre, distance to the bed border and to the cross joint (m), block count."""
    r = np.random.default_rng(S + seed)
    def cuts(n):
        w = np.exp(r.normal(0, spread, n)); c = np.cumsum(w) / w.sum()
        return np.sort((c + r.random()) % 1)
    top = cuts(count)
    v = ((Y + warp[1] + dip * X) / T % 1).astype(np.float32)
    k = np.searchsorted(top, v.ravel()).reshape(v.shape) % count
    lo = top[k - 1]; thick = (top - np.roll(top, 1)) % 1
    y = (v - lo) % 1 * T; h = thick[k] * T
    bid, dx, along = np.zeros((N, N), int), np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)
    first = 0
    for i in range(count):
        m = k == i; n = max(2, int(round(T / length * r.uniform(.65, 1.4)))); c = cuts(n); lean = r.normal(0, slant)
        q = ((X + warp[0])[m] + lean * y[m]) / T % 1
        j = np.searchsorted(c, q) % n; wide = (c - np.roll(c, 1)) % 1
        x = (q - c[j - 1]) % 1 * T; w = wide[j] * T
        bid[m] = first + j; dx[m] = x - w / 2; along[m] = np.minimum(x, w - x) / math.hypot(1, lean); first += n
    return bid, k, dx, (y - h / 2).astype(np.float32), np.minimum(y, h - y).astype(np.float32), along, first


def banding(lo, hi, stretch, seed):
    """Noise drawn out along the beds."""
    f = np.fft.rfft2(np.random.default_rng(S + seed).standard_normal((N, N)))
    k = np.hypot(np.fft.fftfreq(N, 1 / N)[:, None], stretch * np.fft.rfftfreq(N, 1 / N)[None])
    g = np.fft.irfft2(f * np.where((k >= lo) & (k <= hi), np.maximum(k, 1) ** -.7, 0), s=(N, N))
    return (g / g.std()).astype(np.float32)


def bend(g, warp):
    """Shift a wrapping image by a warp in metres (nearest pixel)."""
    i = np.arange(N); return g[(i[:, None] + np.round(warp[1] / T * N).astype(int)) % N, (i[None] + np.round(warp[0] / T * N).astype(int)) % N]


# ---- shape -----------------------------------------------------------------------------------
w1, w2 = (ff(3.2, 1, 9, 1), ff(3.2, 1, 9, 2)), (ff(2.2, 14, 220, 3), ff(2.2, 14, 220, 4))
w3 = ff(1.6, 7, 45, 28), ff(1.6, 7, 45, 29)                   # chunky irregular edges, 10-70 cm
warp = lambda a, b, c=0: tuple(w1[i] * a + w2[i] * b + w3[i] * c for i in (0, 1))
with ThreadPoolExecutor(2) as pool:
    sml, chip = pool.map(lambda a: cells(*a), ((30, 62, warp(.02, .0030), 12, -1, .95), (105, 150, warp(.012, .0022), 13, 0, .9)))
big = beds(7, 1.25, warp(.075, .0040, .008), 43, .60, .80)
mid = beds(16, .55, warp(.075, .0035, .006), 11, .60, .80)
dipped = beds(9, .80, warp(.080, .0040, .008), 14, .60, .90, dip=-1)
print(f"cells {time.time() - t0:.0f}s")
r = np.random.default_rng(S + 20)
def slabs(b, bed_depth, depth, tip, tilt):
    """Blocks at their own depth. Most lean out toward their foot, which leaves a shaded underside at the bed border."""
    bid, k, dx, dy, _, _, n = b
    o = r.normal(0, bed_depth, k.max() + 1)[k] + r.uniform(-1, 1, n)[bid] * depth
    return (o - r.normal(tip, tilt, n)[bid] * dy + r.normal(0, tilt * .8, n)[bid] * dx).astype(np.float32)
broken = smooth(.35, 1.4, ff(1.8, 3, 16, 5))                  # shattered patches, about a quarter of the face
layered = smooth(-.5, .8, ff(1.8, 2, 12, 17))                  # where the thin beds have split open
slanted = smooth(.0, 1.0, ff(1.8, 2, 9, 26))                    # where slanted breaks cut across the beds
H = blur(slabs(big, .010, .038, .075, .11), .005) + blur(slabs(mid, .004, .009, .05, .05), .004) * (.15 + .85 * layered) * (1 - .7 * slanted) \
    + blur(slabs(dipped, .004, .011, .03, .08), .005) * slanted
H += (faces(sml, .0050, .26, 22) + faces(chip, .0008, .20, 23)) * broken
H += .012 * ff(2.8, 4, 40, 6) + .0010 * ff(1.7, 60, 700, 7)
folia, fine_folia = bend(banding(30, 260, 9, 18), warp(.075, .004, .006)), bend(banding(120, 900, 7, 19), warp(.075, .002, .006))
H += (.0011 * folia + .0004 * fine_folia) * (1 - .6 * broken)
# Joints: open for part of their length and of uneven width.
gap = np.exp(.55 * ff(1.8, 4, 60, 24))
open_b, open_x, open_d = smooth(.3, 1.2, ff(1.6, 3, 18, 8)), smooth(.3, 1.2, ff(1.6, 3, 20, 9)), smooth(1.0, 1.9, ff(1.6, 3, 20, 27)) * slanted
open_m = smooth(.9, 1.9, ff(1.8, 4, 30, 25)) * layered
j1 = np.maximum(np.exp(-(big[4] / (.005 * gap)) ** 2) * open_b, np.exp(-(big[5] / (.0045 * gap)) ** 2) * open_x)
j1 = np.maximum(j1, .8 * np.exp(-(np.minimum(dipped[4], dipped[5] * 1.5) / (.005 * gap)) ** 2) * open_d)
j2 = np.exp(-(np.minimum(mid[4], mid[5] * 1.6) / (.0035 * gap)) ** 2) * open_m * (1 - slanted)
H -= .019 * j1 + .010 * j2
for r_, lim in ((.020, .007), (.006, .0016)):                    # wear: edges that stand proud are blunted, hollows stay sharp
    b = blur(H, r_); d = H - b; H = np.where(d > lim, b + lim + (d - lim) * .45, H)
H += .00030 * ff(.6, 250, 1000, 15)

# ---- colour ----------------------------------------------------------------------------------
cav = np.clip((blur(H, .035) - H) / .012, -1.5, 2.5)              # above 0 in hollows
deep = np.clip((blur(H, .14) - H) / .055, 0, 1.3)                 # under ledges
fine = np.clip((blur(H, .008) - H) / .0025, -.3, 2.5)
r = np.random.default_rng(S + 30)
tone = r.normal(0, .06, big[6])[big[0]] + r.normal(0, .07, mid[6])[mid[0]] * layered + r.normal(0, .08, dipped[6])[dipped[0]] * slanted
warm = np.clip(.16 + .24 * ff(2.4, 4, 30, 31) + r.normal(0, .10, big[6])[big[0]], 0, 1)[..., None]
alb = np.array([.168, .172, .172]) * (1 - warm) + np.array([.186, .176, .160]) * warm
alb = alb * np.exp(tone + .10 * folia + .07 * fine_folia + .11 * ff(.2, 330, 1000, 32) + .07 * ff(1.2, 40, 400, 33))[..., None]
mix = lambda a, c, w: a * (1 - w[..., None]) + np.array(c) * w[..., None]
rust = smooth(.9, 2.3, ff(2.2, 5, 60, 34) + .75 * np.clip(blur(cav, .02), -.5, 1.5)) * .28
alb = mix(alb, [.150, .098, .058], rust)
dirt = np.clip(smooth(.5, 2.0, cav + .35 * ff(1.2, 30, 300, 35)) * .60 + .60 * np.maximum(j1, j2 * .25), 0, .88)
alb = mix(alb, [.046, .042, .036], dirt)
alb = alb * np.exp(-.14 * np.clip(fine, -.3, 1.6) - .18 * deep)[..., None]
ledge = smooth(.25, 1.0, deep + .22 * ff(1.4, 8, 120, 36))
alb = mix(alb, [.066, .054, .038], ledge * .62)                   # soil and moss that gather under ledges
# Lichen: few, large crusts with crisp broken edges on the open faces. Dark kind and pale grey-green kind.
flat = smooth(.7, -.2, cav)
for k, (c, lo, amt, a, b_) in enumerate((([.034, .036, .035], 1.05, .85, 9, 50), ([.262, .275, .238], 1.0, .85, 10, 70))):
    crust = ff(2.0, a, b_, 40 + k) + .30 * ff(1.0, 60, 420, 50 + k)
    patch = smooth(lo, lo + .16, crust - 1.1 * smooth(.75, -.2, ff(1.4, 2, 9, 44 + k))) * flat * (.72 + .28 * smooth(-.8, .6, ff(.5, 150, 900, 60 + k)))
    alb = mix(alb, c, patch * amt)
rough = np.clip(.84 + .05 * ff(1.0, 20, 300, 70) + .09 * dirt - .06 * smooth(.2, -.9, cav), .6, .97)

M = N + 1
wrap = lambda g: np.pad(g, ((0, 1), (0, 1)) + ((0, 0),) * (g.ndim - 2), mode="wrap")
ax = np.arange(M) / N * T
XX, YY = np.meshgrid(ax, ax)
make("rock", np.stack([XX, YY, wrap(H)], -1).reshape(-1, 3), quads=grid_quads(M, M, 1), col=wrap(alb).reshape(-1, 3), rough=wrap(rough).ravel())

finish()
