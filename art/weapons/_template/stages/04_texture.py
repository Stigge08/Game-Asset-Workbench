"""Stage 04: paint the atlas from the baked maps and render the runtime mesh with it.

  env: WEAPON  SIZE=2048 (falls back to the largest bake that exists)  VIEWS  NO_RENDER=1
Writes source/tex/<colour|normal|orm|glass>.png and source/04_texture.blend.
Every pattern is computed here from 3D noise in weapon space, so it runs across UV seams.
Per material (weapon.json "materials"), all optional:
  patina [r,g,b], patina_amount   brown patches        wear [r,g,b], wear_amount, wear_rough   bare edges
  grime                           dirt in the corners  scratch   share of scratches            mottle  tone variation
  grain [height mm, size mm]      fine surface grain   stipple [height mm, cell mm]            leather-like relief
"""
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

SIZE = int(os.environ.get("SIZE", 2048))
TEX = C.SOURCE / "tex"
TEX.mkdir(exist_ok=True)
MATS = C.spec["materials"]
KEYS = list(MATS)
GLASS = C.spec.get("glass", [])
T0 = time.time()


def load(name):
    have = sorted(int(p.stem.split("_")[1]) for p in C.MAPS.glob(f"{name}_*.npy"))
    s = max([h for h in have if h <= SIZE])
    a = np.load(C.MAPS / f"{name}_{s}.npy")
    if s != SIZE:                                                           # bilinear enlargement
        x = (np.arange(SIZE) + 0.5) * s / SIZE - 0.5
        i = np.clip(np.floor(x).astype(int), 0, s - 2)
        t = np.clip(x - i, 0, 1).astype(np.float32)
        t1 = t.reshape(-1, *([1] * (a.ndim - 1)))
        a = a[i] * (1 - t1) + a[i + 1] * t1
        t2 = t.reshape(1, -1, *([1] * (a.ndim - 2)))
        a = a[:, i] * (1 - t2) + a[:, i + 1] * t2
    return a


Nt, ao, wr, mid, pos, nrm = (load(n) for n in ("normal", "ao", "wear", "id", "pos", "nrm"))
on = np.abs(pos).sum(-1) > 1e-6                                             # islands and their margins
mid = np.round(mid[..., 0]).astype(np.int8)[on]
W = np.stack([-pos[..., 1], pos[..., 2], pos[..., 0]], -1)[on] * 1000        # forward, up, left in mm
Nw = (np.stack([-(nrm[..., 1] * 2 - 1), nrm[..., 2] * 2 - 1, nrm[..., 0] * 2 - 1], -1))[on]
ao, edge, cav = ao[..., 0][on], wr[..., 0][on], wr[..., 1][on]
PXMM = C.spec.get("px_per_mm_2048", 2.48) * SIZE / 2048


def h3(i, j, k, s):
    h = (i.astype(np.uint32) * np.uint32(374761393) + j.astype(np.uint32) * np.uint32(668265263) + k.astype(np.uint32) * np.uint32(2147483647 // 3)
         + np.uint32(s * 1274126177 & 0xFFFFFFFF))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    return ((h ^ (h >> np.uint32(16))) & np.uint32(0xFFFF)).astype(np.float32) / 65535


def noise(p, scale, seed=0, octaves=1):
    out, amp, tot = 0, 1.0, 0
    for o in range(octaves):
        q = p / (scale / 2 ** o)
        i = np.floor(q).astype(np.int32)
        f = (q - i).astype(np.float32)
        f = f * f * (3 - 2 * f)
        v = 0
        for a in (0, 1):
            for b in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1])
                l0, l1 = h3(i[:, 0] + a, i[:, 1] + b, i[:, 2], seed + o), h3(i[:, 0] + a, i[:, 1] + b, i[:, 2] + 1, seed + o)
                v = v + w * (l0 + (l1 - l0) * f[:, 2])
        out = out + v * amp
        tot += amp
        amp *= 0.5
    return out / tot


def cells(p, scale, seed=0):
    """Distance between the nearest two of a set of scattered points: small on cell borders."""
    q = p / scale
    i = np.floor(q).astype(np.int32)
    d1 = np.full(len(p), 9.0, np.float32)
    d2 = d1.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                j = i + (a, b, c)
                d = sum((j[:, x] + h3(j[:, 0], j[:, 1], j[:, 2], seed + x) - q[:, x]) ** 2 for x in range(3))
                n = d < d1
                d2 = np.where(n, d1, np.minimum(d2, d))
                d1 = np.where(n, d, d1)
    return np.sqrt(d2) - np.sqrt(d1)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def par(name, dflt):
    v = [m.get(name, dflt) for m in MATS.values()]
    return np.array(v, np.float32)[mid]


big, mott = noise(W, 36, 1, 5), noise(W, 9, 11, 4)
fine = noise(W, 1.6, 21, 3)
print(f"[04] {SIZE}px, {len(W)} texels, noise {time.time() - T0:.0f} s", flush=True)

# ---- scratches: thin straight lines on side and top faces, mostly along the weapon
HOT = np.array(C.spec["hot"], np.float32) if C.spec.get("hot") else None
rng = np.random.default_rng(C.spec.get("seed", 7))
lo_, hi_ = W.min(0), W.max(0)
scr = np.zeros(len(W), np.float32)
side, top = np.abs(Nw[:, 2]) > 0.75, Nw[:, 1] > 0.75
for face, (ax, ay), n in ((side, (0, 1), C.spec.get("scratches", 190)), (top, (0, 2), C.spec.get("scratches", 190) // 5)):
    ix = np.flatnonzero(face)
    ix = ix[np.argsort(W[ix, ax])]
    P, xs, lf = W[ix][:, (ax, ay)], W[ix, ax], np.sign(W[ix, 2])
    for _ in range(n):
        c = np.array((rng.uniform(lo_[ax], hi_[ax]), rng.uniform(lo_[ay], hi_[ay])))
        if HOT is not None and ay == 1 and rng.random() < 0.65:              # most of them where hands and gear rub
            c = HOT[rng.integers(len(HOT))] + rng.normal(0, 16, 2)
        L, a = rng.gamma(2.0, 5.0) + 2, rng.normal(0, 0.35) if rng.random() < 0.7 else rng.uniform(-1.5, 1.5)
        s = rng.choice((-1, 1))
        d = np.array((np.cos(a), np.sin(a)))
        i0, i1 = np.searchsorted(xs, (c[0] - L / 2 - 1, c[0] + L / 2 + 1))
        q = P[i0:i1] - c
        t, e = q @ d, np.abs(q @ (-d[1], d[0]) + rng.normal(0, 0.006) * (q @ d) ** 2)
        w = rng.uniform(0.07, 0.20)
        v = np.clip(1 - e / (w + 0.5 / PXMM), 0, 1) * (1 - np.clip(np.abs(t) * 2 / L, 0, 1)) ** 0.8 * rng.uniform(0.2, 0.65)
        if ay == 1:
            v = v * (lf[i0:i1] == s)
        scr[ix[i0:i1]] = np.maximum(scr[ix[i0:i1]], v)
scr *= step(0.30, 0.55, mott) * par("scratch", 0)
print(f"[04] scratches {time.time() - T0:.0f} s", flush=True)

# ---- colour, roughness, metal
base, patina, wearc = (np.array([m.get(k, m["colour"]) for m in MATS.values()], np.float32)[mid] for k in ("colour", "patina", "wear"))
col = base * (1 + (mott - 0.5)[:, None] * par("mottle", 0.5)[:, None] * 2)
pat = step(0.46, 0.74, big * 0.65 + mott * 0.35) * par("patina_amount", 0)
col += (patina - col) * pat[:, None]
rough = par("rough", 0.5) + (mott - 0.5) * 0.22 + pat * 0.14
metal = par("metal", 0) * (1 - 0.55 * pat)
dirt = step(0.18, 0.75, cav * 0.8 + (1 - ao) * 0.35 + (mott - 0.5) * 0.35) * par("grime", 0.5)
col *= (1 - 0.62 * dirt)[:, None]
rough += 0.15 * dirt
wa = par("wear_amount", 0)
for f0, f1, u0, u1, k in C.spec.get("less_wear", []):                       # areas (mm) where edges stay darker
    wa = np.where((W[:, 0] > f0) & (W[:, 0] < f1) & (W[:, 1] > u0) & (W[:, 1] < u1), wa * k, wa)
halo = step(0.03, 0.36, edge + (big - 0.5) * 0.25) * wa * 0.62                # rubbed shoulder of an edge
core = step(0.19, 0.40, edge + (mott - 0.5) * 0.45 + (fine - 0.5) * 0.25) * wa
chip = step(0.76, 0.84, fine * 0.70 + mott * 0.30 + np.clip(edge * 1.2, 0, 0.14)) * wa * 0.7          # small nicks
bare = np.clip(np.maximum.reduce([core, halo, chip, scr * 0.75]), 0, 1)
col += (wearc - col) * bare[:, None]
rough += (par("wear_rough", 0.4) - rough) * bare
metal += (np.maximum(par("wear_metal", 0), metal) - metal) * bare
col *= ((0.72 + 0.28 * np.clip(ao * 1.15, 0, 1)) * (0.12 + 0.88 * step(0.02, 0.16, ao)))[:, None]      # holes go black

# ---- fine relief, added to the baked normal
ht = np.zeros(len(W), np.float32)
for m, k in enumerate(KEYS):
    s = mid == m
    if not s.any():
        continue
    g, st = MATS[k].get("grain"), MATS[k].get("stipple")
    if g:
        ht[s] += noise(W[s], g[1], 31, 2) * g[0]
    if st:
        b = step(0.02, 0.38, cells(W[s] + (noise(W[s], st[1], 41)[:, None] - 0.5) * st[1] * 0.7, st[1], 51))
        ht[s] += b * st[0]
        col[s] *= (0.55 + 0.55 * b)[:, None]
        rough[s] += (1 - b) * 0.08
ht -= scr * 0.035 + chip * 0.03
H = np.zeros((SIZE, SIZE), np.float32)
H[on] = ht
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * PXMM / 2
gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * PXMM / 2
inn = on & np.roll(on, 1, 0) & np.roll(on, -1, 0) & np.roll(on, 1, 1) & np.roll(on, -1, 1)
n = Nt * 2 - 1
z = np.maximum(n[..., 2:], 0.2)
n = np.concatenate([n[..., :1] / z - (gx * inn)[..., None], n[..., 1:2] / z - (gy * inn)[..., None], np.ones_like(z)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
n[~on] = (0, 0, 1)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x < 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def save(name, rgb, colour):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    im.pixels.foreach_set(np.concatenate([rgb, np.ones((h, w, 1))], -1).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = str(TEX / f"{name}.png"), "PNG"
    im.save()


def full(v, fill):
    a = np.empty((SIZE, SIZE, 3), np.float32)
    a[:] = fill
    a[on] = v
    return a


save("colour", full(srgb(col), srgb(np.array(MATS[KEYS[0]]["colour"]))), True)
save("normal", n * 0.5 + 0.5, False)
save("orm", full(np.stack([np.clip(np.minimum(ao * 1.1, 1.05 - cav * 0.5), 0, 1), np.clip(rough, 0.06, 1), np.clip(metal, 0, 1)], -1), (1, 0.6, 0)), False)
print(f"[04] bare {bare.mean():.0%} patina {pat.mean():.0%} dirt {dirt.mean():.0%}, saved at {time.time() - T0:.0f} s", flush=True)

# ---- lens texture: front coating in the left half, eyepiece picture with its reticle in the right
if GLASS:
    G = 256
    y, x = np.mgrid[0:G, 0:G]
    x, y = (x + 0.5) / G * 2 - 1, (y + 0.5) / G * 2 - 1
    r = np.hypot(x, y)
    a, b = (np.array(c) for c in C.spec.get("lens_colour", [[0.42, 0.17, 0.055], [0.09, 0.030, 0.012]]))
    f = a + (b - a) * step(0.1, 1.0, np.hypot(x + 0.25, y - 0.3))[..., None]
    e = np.array((0.34, 0.37, 0.36)) * (1 - 0.95 * step(0.50, 0.98, r))[..., None]
    w = 1.3 / G * 2
    line = np.minimum(np.where((np.abs(x) > 0.10), np.abs(y), 9), np.where(y < -0.10, np.abs(x), 9))
    thick = np.where((np.abs(x) > 0.5) | (y < -0.5), 0.022, w)
    e = e * (1 - 0.95 * (line < thick))[..., None]
    e = np.where((r < 0.03)[..., None], np.array((0.75, 0.05, 0.02)), e)
    save("glass", srgb(np.concatenate([f, e], 1)), True)

# ---------------------------------------------------------------- runtime materials
bpy.ops.wm.open_mainfile(filepath=str(C.SOURCE / "02_runtime.blend"))
for m in list(bpy.data.materials):
    bpy.data.materials.remove(m)


def tex(nt, name, colour):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(TEX / f"{name}.png"))
    t.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
    return t


def gltf_out():
    g = bpy.data.node_groups.get("glTF Material Output")
    if not g:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        g.nodes.new("NodeGroupInput")
    return g


mt = bpy.data.materials.new(f"M_{C.NAME}")
mt.use_nodes = True
nt = mt.node_tree
bs = nt.nodes["Principled BSDF"]
nt.links.new(tex(nt, "colour", True).outputs[0], bs.inputs["Base Color"])
nm = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(tex(nt, "normal", False).outputs[0], nm.inputs["Color"])
nt.links.new(nm.outputs[0], bs.inputs["Normal"])
sp = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(tex(nt, "orm", False).outputs[0], sp.inputs[0])
nt.links.new(sp.outputs[1], bs.inputs["Roughness"])
nt.links.new(sp.outputs[2], bs.inputs["Metallic"])
go = nt.nodes.new("ShaderNodeGroup")
go.node_tree = gltf_out()
nt.links.new(sp.outputs[0], go.inputs[0])
if GLASS:
    mg = bpy.data.materials.new(f"M_{C.NAME}_glass")
    mg.use_nodes = True
    bg = mg.node_tree.nodes["Principled BSDF"]
    bg.inputs["Roughness"].default_value, bg.inputs["Metallic"].default_value = 0.06, 0.5
    mg.node_tree.links.new(tex(mg.node_tree, "glass", True).outputs[0], bg.inputs["Base Color"])
for o in bpy.data.objects:
    if o.type == "MESH":
        gl = o.name[:-5] in GLASS
        o.data.materials.clear()
        o.data.materials.append(mg if gl else mt)
        if gl:
            uv = o.data.uv_layers[0].data
            off = 0.5 if o.name[:-5].endswith("rear") else 0.0
            for l in uv:
                l.uv.x = l.uv.x / 2 + off
bpy.ops.wm.save_as_mainfile(filepath=str(C.SOURCE / "04_texture.blend"))
C.render("04_texture")
