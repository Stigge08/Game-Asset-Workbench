"""Spruce bark: thin overlapping scales, grey-brown, wrapping in both directions. Pure numpy, a few seconds.

  blender -b --factory-startup --python 02_bark.py -- <tree.json>

One tile covers 0.6 m around by 1.2 m up the trunk. Writes source/bark_{albedo,normal,ao}.png and review_bark.png.
"""
import json, os, sys, time
import numpy as np
import OpenImageIO as oiio
SPEC_PATH = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); SPEC = json.load(open(SPEC_PATH)); OUT = os.path.join(os.path.dirname(SPEC_PATH), "source")
W, HH = 512, 1024; MX, MY = 0.6, 1.2; rng = np.random.default_rng(SPEC["seed"] + 9); t0 = time.time()

def field(beta, lo, hi, stretch=1.0):
    f = np.fft.rfft2(rng.standard_normal((HH, W)))
    k = np.hypot(np.fft.fftfreq(HH, 1 / HH)[:, None] / MY * stretch, np.fft.rfftfreq(W, 1 / W)[None] / MX)
    g = np.fft.irfft2(f * np.where((k >= lo) & (k <= hi), np.maximum(k, 1e-6) ** (-beta / 2), 0), s=(HH, W)); return (g - g.mean()) / g.std()

sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
fine = field(1.2, 60, 420, .55); slow = field(2.5, 1.7, 9); rag = field(1.7, 14, 200)

# Flakes laid over each other, oldest first. Each is a thin plate, held at its top edge and lifting at the
# bottom, with a ragged outline; where it is higher than what lies under it, it covers it.
h = .0012 * field(2.2, 3, 60, .6); rim = np.zeros(h.shape); tone = np.full(h.shape, .25); lip = np.zeros(h.shape)
PX = MX / W
for sizes, count, thick in (((.034, .068), 420, .0042), ((.018, .040), 900, .0030), ((.007, .015), 700, .0012)):
    for _ in range(count):
        rx = rng.uniform(*sizes) * .5; ry = rx * rng.uniform(1.25, 2.3); c = int(max(rx, ry) * 1.5 / PX) + 2
        x0, y0 = rng.integers(0, W), rng.integers(0, HH)
        if (slow[y0, x0] > 0) != (sizes[0] > .01) and rng.random() < .6: continue                     # large and small scales gather in patches
        ix = (x0 + np.arange(-c, c + 1)) % W; iy = (y0 + np.arange(-c, c + 1)) % HH; g = np.ix_(iy, ix)
        v, u = np.meshgrid(np.arange(-c, c + 1) * PX, np.arange(-c, c + 1) * PX, indexing="ij"); q = rng.normal(0, .3)
        a, b = (u * np.cos(q) - v * np.sin(q)) / rx, (u * np.sin(q) + v * np.cos(q)) / ry                      # b: -1 top, +1 bottom
        r = (np.abs(a) ** 2.6 + np.abs(b) ** 2.6) ** (1 / 2.6) + .085 * rag[g] + .025 * fine[g]
        top = h[y0, x0] * .55 + thick * rng.uniform(.5, 1.2) * (.45 + .55 * np.clip(b, -1, 1)) - .10 * rx * a ** 2 * .3
        on = (r < 1) & (top > h[g]); edge = sm(1.0, .90, r)
        h[g] = np.where(on, h[g] + (top - h[g]) * edge, h[g]); tone[g] = np.where(on, tone[g] + (rng.random() - tone[g]) * edge, tone[g]); rim[g] = np.where(on, sm(.80, 1.0, r), rim[g]); lip[g] = np.where(on, sm(.72, .98, r) * (b > -.2), lip[g])
h += .00016 * fine
gy, gx = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * MY / HH), (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * MX / W)
n = np.dstack([-gx * 1.5, gy * 1.5, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)                                            # row 0 is the top
ky, kx = np.fft.fftfreq(HH, MY / HH)[:, None], np.fft.rfftfreq(W, MX / W)[None]
blur = lambda g, sig: np.fft.irfft2(np.fft.rfft2(g) * np.exp(-2 * (np.pi * sig) ** 2 * (kx ** 2 + ky ** 2)), s=g.shape)
ao = np.clip(1 - 190 * np.maximum(blur(h, .004) - h, 0) - 90 * np.maximum(blur(h, .012) - h, 0), .25, 1)
under, grey, red = np.array([.026, .019, .015]), np.array([.096, .088, .080]), np.array([.076, .060, .049])
k = sm(.15, .95, tone + .16 * slow)[..., None]
c = (grey * k + red * (1 - k)) * np.exp(.07 * fine + .22 * (tone - .5))[..., None]
deep = sm(.0002, .0016, blur(h, .010) - h)[..., None]; c = c * (1 - .75 * deep) + under * .75 * deep; c *= (1 - .42 * rim - .22 * lip)[..., None]   # dark scale edges
lichen = sm(1.5, 2.3, field(1.6, 5, 60) + .3 * fine)[..., None] * .10; c = c * (1 - lichen) + np.array([.185, .200, .150]) * lichen
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def save(name, g):
    g = g[..., None] if g.ndim == 2 else g; d = np.round(np.clip(g, 0, 1) * 255).astype(np.uint8); f = os.path.join(OUT, name)
    o = oiio.ImageOutput.create(f); o.open(f, oiio.ImageSpec(d.shape[1], d.shape[0], d.shape[2], "uint8")); o.write_image(d.copy()); o.close()
save("bark_albedo.png", srgb(c)); save("bark_normal.png", n * .5 + .5); save("bark_ao.png", ao)
s_ = np.array([-.6, .4, .7]); s_ /= np.linalg.norm(s_); lit = c * (2.8 * np.maximum((n * s_).sum(-1), 0) * (.3 + .7 * ao) + .8 * ao)[..., None]
save("review_bark.png", srgb(np.tile(lit, (1, 2, 1)))); print(f"REPORT bark mean {c.mean((0, 1)).round(3).tolist()} relief {np.ptp(h) * 1000:.1f} mm {time.time() - t0:.0f}s")
