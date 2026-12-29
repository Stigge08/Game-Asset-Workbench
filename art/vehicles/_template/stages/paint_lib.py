"""Shared painting helpers: noise on 3D positions, sheets, normal maps (run inside Blender)."""
from concurrent.futures import ThreadPoolExecutor

import bpy
import numpy as np

POOL = ThreadPoolExecutor(4)


def noise(P, scale, seed):
    """Smooth value noise in 0..1 at points P, feature size `scale` metres (scalar or per axis)."""
    return np.concatenate(list(POOL.map(lambda a: noise_part(P[a:a + 65536], scale, seed), range(0, len(P), 65536))))


def noise_part(P, scale, seed):
    q = (P / np.asarray(scale, np.float32) + np.float32(seed * 17.31)).astype(np.float32)
    i = np.floor(q).astype(np.int32)
    t = (q - i).astype(np.float32)
    t = t * t * (3 - 2 * t)
    out = np.zeros(len(P), np.float32)
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        j = (i + o).astype(np.uint32)
        h = j[:, 0] * np.uint32(374761393) + j[:, 1] * np.uint32(668265263) + j[:, 2] * np.uint32(2147483647) + np.uint32(seed * 1013)
        h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
        h ^= h >> np.uint32(16)
        w = (t[:, 0] if o[0] else 1 - t[:, 0]) * (t[:, 1] if o[1] else 1 - t[:, 1]) * (t[:, 2] if o[2] else 1 - t[:, 2])
        out += w * (h & np.uint32(0xFFFF)).astype(np.float32) / 65535
    return out


def fbm(P, scale, seed, octaves=3):
    a, s, tot = 1.0, np.zeros(len(P), np.float32), 0.0
    for k in range(octaves):
        s += a * noise(P, np.asarray(scale) / 2 ** k, seed + k)
        tot += a
        a *= 0.5
    return s / tot


step = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))          # noqa: E731
mix = lambda A, B, t: A + (np.asarray(B, np.float32) - A) * t[:, None]                    # noqa: E731
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 1e-6, 1) ** (1 / 2.4) - 0.055)               # noqa: E731


def save(out, name, rgb, colour):
    n = rgb.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False, is_data=not colour)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = rgb
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw, img.file_format = str(out / f"{name}.png"), "PNG"
    img.save()


def fill(mask, values, default):
    """Spread chart colours a few pixels into the gaps, so mip levels do not bleed."""
    n = mask.shape[0]
    out, known = np.full((n, n, values.shape[1]), np.nan, np.float32), mask.copy()
    out[mask] = values
    for _ in range(5):
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            s, k = np.roll(out, d, ax), np.roll(known, d, ax)
            t = k & ~known
            out[t] = s[t]
            known |= t
    out[~known] = default
    return out


def slopes(mask, h, P, pid):
    """Normal map from a height field in metres; texel size measured from the baked positions."""
    n = mask.shape[0]
    H, X = np.zeros((n, n), np.float32), np.zeros((n, n, 3), np.float32)
    I = np.full((n, n), -1)
    H[mask], X[mask], I[mask] = h, P, pid
    nx = []
    for ax in (1, 0):
        dh, dp = np.roll(H, -1, ax) - np.roll(H, 1, ax), np.linalg.norm(np.roll(X, -1, ax) - np.roll(X, 1, ax), axis=2)
        ok = (np.roll(I, -1, ax) == I) & (np.roll(I, 1, ax) == I) & (dp > 1e-5) & (dp < 0.06)
        nx.append(np.where(ok, dh / np.maximum(dp, 1e-3), 0))
    G = np.stack([-nx[0], -nx[1], np.ones((n, n))], 2)
    G /= np.linalg.norm(G, axis=2)[..., None]
    if n >= 2048:                                                                          # soft detail: half size is enough and halves the download
        G = (G[::2, ::2] + G[1::2, ::2] + G[::2, 1::2] + G[1::2, 1::2]) / 4
        G /= np.linalg.norm(G, axis=2)[..., None]
    return G


class Seams:
    """Panel seams with rows of rivets, drawn on baked positions (metres). Large vehicles, with fewer pixels per metre, may set the sizes larger."""
    WIDTH, OFF, PITCH, HEAD = 0.0044, 0.024, 0.050, 0.0066

    def __init__(self, count):
        self.groove, self.rivet, self.halo = (np.zeros(count, np.float32) for _ in range(3))      # halo: a hand's width beside the seam, where dirt gathers

    def line(self, sel, x, at, along, rows=(1, -1), pitch=None):
        """A seam where coordinate x equals `at`, with a rivet row on each side."""
        d, pitch = x - at, pitch or self.PITCH
        np.maximum(self.groove, np.exp(-(d / self.WIDTH) ** 2) * sel, out=self.groove)
        np.maximum(self.halo, np.exp(-(d / 0.035) ** 2) * sel, out=self.halo)
        for s in rows:
            t = (along / pitch - np.floor(along / pitch) - 0.5) * pitch
            np.maximum(self.rivet, step(self.HEAD * 1.5 - np.hypot(d - s * self.OFF, t), 0, self.HEAD) * sel, out=self.rivet)

    def box(self, sel, a, b, a0, a1, b0, b1):
        """A hatch: four seams with rivets on the inside."""
        ina, inb = sel & (a > a0) & (a < a1), sel & (b > b0) & (b < b1)
        self.line(ina, b, b0, a, (1,)), self.line(ina, b, b1, a, (-1,)), self.line(inb, a, a0, b, (1,)), self.line(inb, a, a1, b, (-1,))


def disc(blades, thin, hub, ghost, tip, m=512):
    """One spinning rotor, m x m x 4: thin and grey, denser near the hub, a faint ring where the yellow tips pass."""
    y, x = (np.mgrid[0:m, 0:m] + 0.5) / m * 2 - 1
    rr, th = np.hypot(x, y), np.arctan2(y, x)
    ring = np.exp(-((rr - 0.970) / 0.017) ** 2)
    al = thin + hub * np.clip(1 - rr, 0, 1) ** 1.5 + ghost * np.clip(np.cos(th * blades + 1.2 * rr) * 0.5 + 0.5, 0, 1) ** 9 * np.clip(rr * 2, 0, 1)
    al = al * step(rr, 0.045, 0.085) * (1 - step(rr, 0.985, 0.999)) + tip * ring * (rr < 0.995)
    return np.concatenate([srgb(np.array((0.036, 0.037, 0.036)) + ring[..., None] * np.array((0.42, 0.24, 0.0))), al[..., None]], 2)


def save_discs(out, name, discs):
    """Rotor discs side by side in one picture, in part order, as uv_bake.py lays them out."""
    m = discs[0].shape[0]
    img = bpy.data.images.new(name, len(discs) * m, m, alpha=True)
    img.alpha_mode = "CHANNEL_PACKED"
    img.pixels.foreach_set(np.concatenate(discs, 1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = str(out / f"{name}.png"), "PNG"
    img.save()
