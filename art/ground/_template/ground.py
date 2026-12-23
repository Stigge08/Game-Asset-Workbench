"""Shared ground template: models a wrapping patch of ground in real metres and bakes it straight down.

  blender -b --factory-startup --python art/ground/<name>/scripts/build.py -- <ground.json> [--preview] [--reuse-render]

A ground's build.py does `from ground import *`, places its meshes with make() and calls finish().
Every mesh is placed on one tile and the tile is instanced 3x3, so anything that crosses an edge comes
back in on the opposite side and occlusion wraps too. finish() writes masters to <asset>/source/
(gitignored): albedo (sRGB), normal (OpenGL, +Y up), ao, roughness and 16-bit height PNGs.
"""
import json, math, os, sys, time
import bpy
import numpy as np
import OpenImageIO as oiio

argv = sys.argv[sys.argv.index("--") + 1:]
SPEC_PATH = os.path.abspath(argv[0])
PREVIEW = "--preview" in argv
SPEC = json.load(open(SPEC_PATH))
OUT = os.path.join(os.path.dirname(SPEC_PATH), "source")
os.makedirs(OUT, exist_ok=True)
T = SPEC["tileMetres"]
RES = 1024 if PREVIEW else SPEC["resolution"]
SAMPLES = 24 if PREVIEW else SPEC["samples"]
rng = np.random.default_rng(SPEC["seed"])
t0 = time.time()


# ---- periodic fields ---------------------------------------------------------------------
def field(n, beta, lo, hi, seed):
    """Periodic noise on an n x n grid: power-law spectrum between lo and hi cycles per tile; mean 0, std 1."""
    r = np.random.default_rng(seed)
    f = np.fft.rfft2(r.standard_normal((n, n)))
    k = np.hypot(np.fft.fftfreq(n, 1 / n)[:, None], np.fft.rfftfreq(n, 1 / n)[None, :])
    amp = np.where((k >= lo) & (k <= hi), np.maximum(k, 1e-6) ** (-beta / 2), 0)
    g = np.fft.irfft2(f * amp, s=(n, n))
    return (g - g.mean()) / g.std()


def sample(g, xy):
    n = g.shape[0]
    p = (xy / T % 1.0) * n
    i = np.floor(p).astype(int); f = p - i
    x0, y0 = i[:, 0] % n, i[:, 1] % n
    x1, y1 = (x0 + 1) % n, (y0 + 1) % n
    fx, fy = f[:, 0], f[:, 1]
    return (g[y0, x0] * (1 - fx) + g[y0, x1] * fx) * (1 - fy) + (g[y1, x0] * (1 - fx) + g[y1, x1] * fx) * fy


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


POST = {"aoDistance": 0.035, "aoStrength": 0.46, "aoClump": 0.45, "aoSoftTop": 0.86, "clumpRelief": 0.35, "roughness": [0.5, 0.98],
        "flatten": 0.85, "flattenHue": 0.35, "heightLow": 2.0, "gain": [1, 1, 1], **SPEC.get("post", {})}


# ---- mesh helpers ------------------------------------------------------------------------
def make(name, verts, quads=None, tris=None, col=None, rough=None):
    me = bpy.data.meshes.new(name)
    quads = np.zeros((0, 4), int) if quads is None else quads
    tris = np.zeros((0, 3), int) if tris is None else tris
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    loops = np.concatenate([quads.ravel(), tris.ravel()]).astype(np.int32)
    me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops)
    starts = np.concatenate([np.arange(len(quads)) * 4, len(quads) * 4 + np.arange(len(tris)) * 3]).astype(np.int32)
    me.polygons.add(len(starts)); me.polygons.foreach_set("loop_start", starts)
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(starts), bool))
    c = me.attributes.new("alb", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.c_[np.clip(col, 0.003, 0.9), np.ones(len(verts))].astype(np.float32).ravel())
    r = me.attributes.new("rgh", "FLOAT", "POINT")
    r.data.foreach_set("value", np.broadcast_to(rough, len(verts)).astype(np.float32))
    me.materials.append(MAT)
    for ix in (0, -1, 1):
        for iy in (0, -1, 1):
            o = bpy.data.objects.new(f"{name}_{ix}{iy}", me)
            o.location = (ix * T, iy * T, 0)
            bpy.context.scene.collection.objects.link(o)
    print(f"  {name}: {len(verts):,} verts")


def grid_quads(rows, cols, count):
    """Quads of `count` strips, each rows x cols vertices."""
    r, c = np.meshgrid(np.arange(rows - 1), np.arange(cols - 1), indexing="ij")
    a = (r * cols + c).ravel()
    q = np.stack([a, a + 1, a + cols + 1, a + cols], 1)
    return (q[None] + (np.arange(count) * rows * cols)[:, None, None]).reshape(-1, 4)


# ---- material: attributes straight to AOVs -------------------------------------------------
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
MAT = bpy.data.materials.new("ground"); MAT.use_nodes = True
nt = MAT.node_tree; nt.nodes.clear()
nd = lambda t: nt.nodes.new(t)
out, dif = nd("ShaderNodeOutputMaterial"), nd("ShaderNodeBsdfDiffuse")
a, r, geo, sep = nd("ShaderNodeAttribute"), nd("ShaderNodeAttribute"), nd("ShaderNodeNewGeometry"), nd("ShaderNodeSeparateXYZ")
a.attribute_name, r.attribute_name = "alb", "rgh"
nt.links.new(a.outputs["Color"], dif.inputs["Color"]); nt.links.new(dif.outputs[0], out.inputs[0])
nt.links.new(geo.outputs["Position"], sep.inputs[0])
for name, sock in (("a_alb", a.outputs["Color"]), ("a_rgh", r.outputs["Fac"]), ("a_hgt", sep.outputs["Z"])):
    n = nd("ShaderNodeOutputAOV"); n.aov_name = name
    nt.links.new(sock, n.inputs["Color" if name == "a_alb" else "Value"])


# ---- bake and post -------------------------------------------------------------------------------
def finish():
    # ---- bake: orthographic camera over the middle tile -------------------------------------------
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = T; cam.location = (T / 2, T / 2, 2); cam.data.clip_end = 5
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"; prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
    sc.cycles.max_bounces = 0; sc.cycles.pixel_filter_type = "BLACKMAN_HARRIS"; sc.cycles.filter_width = 1.3
    sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
    sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = POST["aoDistance"]
    vl = sc.view_layers[0]; vl.use_pass_normal = True; vl.use_pass_ambient_occlusion = True
    for name in ("a_alb", "a_rgh", "a_hgt"):
        v = vl.aovs.add(); v.name = name; v.type = "COLOR" if name == "a_alb" else "VALUE"
    im = sc.render.image_settings
    if hasattr(im, "media_type"):
        im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"
    exr = os.path.join(OUT, "bake.exr"); sc.render.filepath = exr
    print(f"scene ready {time.time() - t0:.0f}s");
    if "--reuse-render" not in argv:                             # post-processing changes do not need a new bake
        bpy.ops.render.render(write_still=True)
    print(f"rendered {time.time() - t0:.0f}s")

    # ---- post --------------------------------------------------------------------------------------
    layers = {}
    inp = oiio.ImageInput.open(exr); sub = 0
    while inp.seek_subimage(sub, 0):
        sp = inp.spec(); px = inp.read_image(sub, 0, 0, sp.nchannels, "float").reshape(sp.height, sp.width, -1)
        for i, c in enumerate(sp.channelnames):
            layers[c if "." in c else f"{sp.getattribute('name') or ''}.{c}"] = px[..., i]
        sub += 1
    inp.close()
    def grab(key, chans):
        out = []
        for c in chans:
            hit = [k for k in layers if key in k and k.endswith("." + c)]
            if not hit: raise SystemExit(f"pass {key}.{c} not in {sorted(layers)}")
            out.append(layers[hit[0]])
        return np.stack(out, -1)
    val = lambda key: next(layers[k] for k in layers if key in k)
    alb = grab("a_alb", "RGB") if any("a_alb" in k and k.endswith(".R") for k in layers) else grab("a_alb", "rgb")
    nrm = grab("Normal", "XYZ"); ao = next(layers[k] for k in layers if ("AO" in k or "Ambient" in k) and k.endswith(".R"))
    rgh, hgt = np.clip(val("a_rgh"), *POST["roughness"]), val("a_hgt")

    k2 = np.fft.fftfreq(RES, 1 / RES)[:, None] ** 2 + np.fft.rfftfreq(RES, 1 / RES)[None] ** 2
    low = lambda g, cyc: np.fft.irfft2(np.fft.rfft2(g) * np.exp(-k2 / (2 * cyc ** 2)), s=g.shape)
    def flatten(g, amount, cyc=3.5):
        """Even out slow brightness changes, which are what the eye picks up when a tile repeats."""
        l = np.maximum(low(g, cyc), 1e-4); return g * (l.mean() / l) ** amount
    _l = alb @ np.array([0.2126, 0.7152, 0.0722]); alb = alb * (flatten(_l, POST["flatten"]) / np.maximum(_l, 1e-5))[..., None]
    alb = np.stack([flatten(alb[..., i], POST["flattenHue"]) for i in range(3)], -1)   # a little hue evening too
    alb = alb * np.array(POST["gain"])
    clump = low(hgt, 45); px_ = T / RES; nrm[..., 0] -= POST["clumpRelief"] * (np.roll(clump, -1, 1) - np.roll(clump, 1, 1)) / (2 * px_); nrm[..., 1] += POST["clumpRelief"] * (np.roll(clump, -1, 0) - np.roll(clump, 1, 0)) / (2 * px_)   # clump relief; row 0 is the top
    nrm[..., 2] = np.maximum(nrm[..., 2], 0.15); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ao = np.clip(ao, 0, 1); ao = 1 - POST["aoStrength"] * (1 - ao) * (1 - POST["aoClump"] + POST["aoClump"] * np.clip(low(1 - ao, 90) / np.maximum((1 - ao).mean(), 1e-3), 0, 1.6)); top = POST["aoSoftTop"]; ao = np.where(ao > top, top + (ao - top) * .2, ao)   # weight by the clump, not the single leaf
    h = hgt - low(hgt, POST["heightLow"]); lo, hi_ = np.percentile(h, [0.2, 99.8]); height = np.clip((h - lo) / (hi_ - lo), 0, 1)
    srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)

    def save(name, g, bits=8):
        g = g[..., None] if g.ndim == 2 else g
        d = np.round(np.clip(g, 0, 1) * (2 ** bits - 1)).astype(np.uint8 if bits == 8 else np.uint16)
        o = oiio.ImageOutput.create(os.path.join(OUT, name)); o.open(os.path.join(OUT, name), oiio.ImageSpec(d.shape[1], d.shape[0], d.shape[2], d.dtype.name))
        o.write_image(d); o.close()
    save("albedo.png", srgb(alb)); save("normal.png", nrm * 0.5 + 0.5); save("ao.png", ao); save("roughness.png", rgh); save("height.png", height, 16)

    # ---- review images: a lit 4x4 field and a close-up -------------------------------------------
    def lit(sun=(-0.5, 0.45, 0.74), sunc=2.6, sky=0.75):
        s_ = np.array(sun) / np.linalg.norm(sun)
        return alb * (sunc * np.maximum((nrm * s_).sum(-1), 0) * (0.35 + 0.65 * ao) + sky * ao)[..., None]
    L = lit(); q = RES // 256
    small = L[: RES // q * q, : RES // q * q].reshape(256, q, 256, q, 3).mean((1, 3))
    save("review_tiled4x4.png", srgb(np.tile(small, (4, 4, 1))))
    c = RES // 3; save("review_close.png", np.repeat(np.repeat(srgb(L[:c, :c]), 2, 0), 2, 1))
    save("review_seam.png", srgb(np.roll(L, (RES // 2, RES // 2), (0, 1))[RES // 4:3 * RES // 4, RES // 4:3 * RES // 4]))

    # ---- report ------------------------------------------------------------------------------------
    lum = alb @ np.array([0.2126, 0.7152, 0.0722])
    edge = np.abs(lum[:, 0] - lum[:, -1]).mean() / np.abs(np.diff(lum, axis=1)).mean()
    edgev = np.abs(lum[0] - lum[-1]).mean() / np.abs(np.diff(lum, axis=0)).mean()
    rep = {"tileMetres": T, "resolution": RES, "samples": SAMPLES, "meanAlbedoLinear": [round(float(x), 4) for x in alb.mean((0, 1))],
           "seamRatio": [round(float(edge), 3), round(float(edgev), 3)],
           "macroContrast": round(float(low(lum, 4).std() / lum.mean()), 4), "heightRangeMetres": round(float(hi_ - lo), 4),
           "meanNormal": [round(float(x), 3) for x in nrm.mean((0, 1))], "meanAO": round(float(ao.mean()), 3), "seconds": round(time.time() - t0)}
    json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), indent=1); print("REPORT", json.dumps(rep))
