"""One small set of textures for the whole parachute: cloth, webbing, pack and fittings side by side, painted with numpy.
Every column fills the full height, so webbing can repeat along its length. Two base colours, one for each side.

Columns (share of the width): 0-.25 top cloth of half a cell, .25-.5 the same from below, .5-.5625 webbing, .5625-.625 line and
tape, .625-.875 pack cloth, .875-1 fittings: steel, red handle, dark handle, net of the pilot chute, from the bottom up."""
import numpy as np

N = 1024
COLS = {"top": (0.0, 0.25), "bottom": (0.25, 0.5), "web": (0.5, 0.5625), "cord": (0.5625, 0.625), "pack": (0.625, 0.875)}
BLOCKS = {"metal": 0, "handle": 1, "handle2": 2, "pilot": 3}
SCHEMES = {
    "olive": {"cloth": (.150, .165, .095), "under": (.205, .226, .130), "pack": (.135, .147, .085), "web": (.200, .185, .115), "pilot": (.23, .23, .17)},
    "sand": {"cloth": (.400, .300, .185), "under": (.500, .385, .245), "pack": (.285, .215, .130), "web": (.225, .180, .112), "pilot": (.30, .25, .17)},
}


def noise(rng, h, w, cells_y, cells_x):
    """Soft noise that repeats at the edges, 0 to 1."""
    g = rng.random((cells_y, cells_x))
    y, x = np.arange(h) / h * cells_y, np.arange(w) / w * cells_x
    i, j = y.astype(int), x.astype(int)
    a, b = (y - i)[:, None], (x - j)[None]
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    p = lambda k, m: g[(i + k) % cells_y][:, (j + m) % cells_x]              # noqa: E731
    return (p(0, 0) * (1 - b) + p(0, 1) * b) * (1 - a) + (p(1, 0) * (1 - b) + p(1, 1) * b) * a


def fbm(rng, h, w, y, x, n=4):
    s = sum(noise(rng, h, w, y * 2 ** i, x * 2 ** i) / 2 ** i for i in range(n))
    return s / sum(1 / 2 ** i for i in range(n))


def line(x, at, w):
    return np.clip(1 - np.abs(x - at) / w, 0, 1)


def cloth(rng, w, under):
    """Half a cell: x 0 is the seam the lines pull on, x 1 the seam between; y 0 the front edge, 1 the back edge.
    Returns shade (times the colour) and height in millimetres."""
    y, x = np.mgrid[0:N, 0:w].astype(float)
    y, x = y / N, x / (w - 1)
    mm_x, mm_y = x * 467, y * 3300
    shade = 0.93 + 0.16 * (fbm(rng, N, w, 8, 2) - 0.5)
    h = np.zeros_like(x)
    for edge, wide in ((0, 16), (467, 11)):                                  # sewn seams with their tape and needle rows
        d = np.abs(mm_x - edge)
        t = np.clip((wide - d) / 4, 0, 1)
        shade *= 1 - 0.20 * t
        h += 1.1 * t
        shade *= 1 - 0.30 * line(d, wide + 3, 4)
    pull = fbm(rng, N, w, 70, 1, 3) - 0.5                                    # small puckers that run in from the seams
    for d, reach in ((mm_x, 130), (467 - mm_x, 90)):
        k = np.exp(-d / reach)
        shade *= 1 + 0.36 * pull * k
        h += 5.0 * pull * k
    grid = np.maximum(line(mm_y % 66, 33, 3.5), line(mm_x % 66, 33, 3.0))    # strong threads woven in, as in ripstop
    shade *= 1 + 0.045 * grid
    for at, wide in ((0, 26), (3300, 22)):                                   # hems at the front and back edge
        shade *= 1 - 0.26 * np.clip((wide - np.abs(mm_y - at)) / 6, 0, 1)
    if under:
        for v in (0.05, 0.31, 0.58, 0.84):                                   # patches where a line is sewn on
            d = np.maximum(mm_x / 70, np.abs(mm_y - v * 3300) / (34 + mm_x * 0.7))
            t = np.clip((1 - d) * 7, 0, 1)
            shade *= 1 - 0.11 * t
            h += 1.2 * t
            shade *= 1 - 0.12 * np.clip(1 - np.abs(d - 0.90) / 0.06, 0, 1)
        shade *= 1 - 0.20 * np.exp(-mm_x / 45) - 0.12 * np.exp(-(467 - mm_x) / 35)      # light comes through the cloth, but not through the walls between the cells
        shade *= 1 - 0.10 * line(mm_y, 1000, 14) - 0.10 * line(mm_y, 2150, 14)   # tapes across
    else:
        shade *= 1 - 0.14 * line(mm_y, 1120, 12)
    shade *= 1 - 0.16 * np.exp(-mm_y / 160) + 0.22 * (fbm(rng, N, w, 3, 1, 2) - 0.5)          # the front edge gets dirty, broad stains
    dirt = np.clip(fbm(rng, N, w, 14, 3) - 0.56, 0, 1) * 0.25
    return shade * (1 - 0.55 * dirt), h, np.full_like(x, 0.80 if under else 0.74) + 0.12 * dirt


def webbing(rng, w, cord):
    y, x = np.mgrid[0:N, 0:w].astype(float)
    x = (x + 0.5) / w
    if cord:
        s = 0.95 + 0.14 * np.sin((y / N * 64 + x * 2) * 2 * np.pi)
        return s, 0.4 * s, np.full_like(x, 0.85)
    rib = np.sin((y / N * 170) * 2 * np.pi) * np.sin(x * 11 * np.pi)          # woven ribs, darker edges, two needle rows
    s = 0.96 + 0.03 * rib + 0.12 * (fbm(rng, N, w, 24, 2) - 0.5)
    s *= 1 - 0.32 * np.clip(1 - np.minimum(x, 1 - x) / 0.09, 0, 1)
    for at in (0.2, 0.8):
        s *= 1 + 0.75 * line(x, at, 0.035) * ((y % 16) < 10)
    return s, 0.03 * rib, np.full_like(x, 0.88)


def packcloth(rng, w):
    y, x = np.mgrid[0:N, 0:w].astype(float)
    weave = rng.normal(size=(N, w))
    weave = np.clip((weave + np.roll(weave, 1, 0) + np.roll(weave, 1, 1)) / 2.2, -2, 2)          # coarse, uneven yarn
    big = fbm(rng, N, w, 6, 2) - 0.5
    fold = fbm(rng, N, w, 14, 3, 3) - 0.5
    s = 0.97 + 0.055 * weave + 0.24 * big + 0.26 * fold
    wear = np.clip(fbm(rng, N, w, 20, 5) - 0.62, 0, 1)
    s *= 1 - 0.10 * line(mm := y / N * 700 % 87.5, 44, 3)                    # quilting lines
    return s + 0.35 * wear, 0.10 * weave + 5.0 * fold, np.full_like(s, 0.86) - 0.10 * wear


def make(seed=11):
    """Images as arrays with row 0 at the bottom: {scheme: colour}, normal, orm."""
    rng = np.random.default_rng(seed)
    shade, high, rough, metal = np.ones((N, N)), np.zeros((N, N)), np.full((N, N), 0.85), np.zeros((N, N))
    px = lambda c: slice(round(c[0] * N), round(c[1] * N))                    # noqa: E731
    for n, c in COLS.items():
        s = px(c)
        w = s.stop - s.start
        shade[:, s], high[:, s], rough[:, s] = cloth(rng, w, n == "bottom") if n in ("top", "bottom") else packcloth(rng, w) if n == "pack" else webbing(rng, w, n == "cord")
    s, b = slice(round(0.875 * N), N), N // 4
    w = N - s.start
    for n, i in BLOCKS.items():
        r = slice(i * b, (i + 1) * b)
        f = fbm(rng, b, w, 10, 5)
        shade[r, s] = 0.88 + 0.3 * (f - 0.5)
        if n == "metal":
            rough[r, s], metal[r, s] = 0.52 + 0.20 * f, 1
        if n == "pilot":
            y, x = np.mgrid[0:b, 0:w]
            shade[r, s] *= 1 - 0.42 * (((x // 9) + (y // 9)) % 2)
    out = {}
    for name, c in SCHEMES.items():
        img = np.empty((N, N, 3))
        for n, col in (("top", "cloth"), ("bottom", "under"), ("pack", "pack"), ("web", "web")):
            img[:, px(COLS[n])] = c[col]
        img[:, px(COLS["cord"])] = (.19, .185, .15)
        for n, col in (("metal", (.21, .21, .20)), ("handle", (.36, .035, .02)), ("handle2", (.045, .045, .042)), ("pilot", c["pilot"])):
            i = BLOCKS[n]
            img[i * b:(i + 1) * b, s] = col
        out[name] = np.clip(img * shade[..., None], 0, 1)
    mm = np.ones(N)                                                           # millimetres per pixel across, by column
    for n, c in COLS.items():
        mm[px(c)] = {"top": 467, "bottom": 467, "web": 44, "cord": 20, "pack": 350}[n] / (px(c).stop - px(c).start)
    tall = np.where(np.arange(N) < N / 2, 3300 / N, 700 / N)                  # and up: cloth columns are a whole chord tall, the others 0.7 m
    gx, gy = np.gradient(high, axis=1) / mm, np.gradient(high, axis=0) / tall
    for c in COLS.values():                                                   # no slope across a column's border
        gx[:, px(c).start] = gx[:, px(c).stop - 1] = 0
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return out, n * 0.5 + 0.5, np.stack([np.ones_like(rough), np.clip(rough, 0.05, 1), metal], -1)


# ---------------------------------------------------------------- where each piece lies on the sheet
def uv(part, kind, a, b):
    """a, b: across 0..1 and along (cloth: chord 0..1, straps: metres) for the columns; 0..1 both ways for the blocks."""
    pad = 1.0 / N
    if kind in COLS:
        lo, hi = COLS[kind]
        t = b if kind in ("top", "bottom") else b / 0.70
        if kind in ("top", "bottom"):
            t = 0.003 + 0.994 * t
        return lo + pad + (hi - lo - 2 * pad) * min(1, max(0, a)), t
    i = BLOCKS[kind]
    return 0.875 + 4 * pad + (0.125 - 8 * pad) * min(1, max(0, a)), (i + 0.03 + 0.94 * min(1, max(0, b))) / 4
