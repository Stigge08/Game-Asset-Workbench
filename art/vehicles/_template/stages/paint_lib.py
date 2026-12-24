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
