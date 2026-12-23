"""Spruce leaf atlas: models sprays needle by needle in real metres and bakes them flat.

  blender -b --factory-startup --python 01_atlas.py -- <tree.json> [--preview]

Each spray is one branch end seen from above: a woody stem, side shoots and needles. Eight sprays share a
4x2 atlas of tall cells. Writes source/leaf_{albedo,normal,ao}.png (albedo carries alpha) and source/atlas.json with the
cell of each spray and a tight outline polygon that the tree stage cuts its cards from.
"""
import json, math, os, sys, time
import bpy
import numpy as np
import OpenImageIO as oiio

argv = sys.argv[sys.argv.index("--") + 1:]
SPEC_PATH = os.path.abspath(argv[0]); PREVIEW = "--preview" in argv
SPEC = json.load(open(SPEC_PATH)); OUT = os.path.join(os.path.dirname(SPEC_PATH), "source"); os.makedirs(OUT, exist_ok=True)
RES = 1024 if PREVIEW else SPEC["atlas"]; SAMPLES = 16 if PREVIEW else SPEC["samples"]
rng = np.random.default_rng(SPEC["seed"]); t0 = time.time()
CELL, CW = 1.4, 0.7                              # metres covered by one atlas cell: height, width

sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
MAT = bpy.data.materials.new("spray"); MAT.use_nodes = True
nt = MAT.node_tree; nt.nodes.clear()
out, dif, a, aov = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfDiffuse", "ShaderNodeAttribute", "ShaderNodeOutputAOV"))
a.attribute_name = "alb"; aov.aov_name = "a_alb"
nt.links.new(a.outputs["Color"], dif.inputs[0]); nt.links.new(dif.outputs[0], out.inputs[0]); nt.links.new(a.outputs["Color"], aov.inputs["Color"])


def mesh(name, V, F, C):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * F.shape[1]).astype(np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    c = me.attributes.new("alb", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.c_[np.clip(C, .003, .9), np.ones(len(V))].astype(np.float32).ravel())
    me.materials.append(MAT); sc.collection.objects.link(bpy.data.objects.new(name, me))


def tubes(P, R, C, k=6):
    """P (n, s, 3) centre lines, R (n, s) radii, C (n, s, 3) colours."""
    n, s, _ = P.shape
    d = np.gradient(P, axis=1); d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-9
    u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u, axis=2, keepdims=True) + 1e-9
    v = np.cross(u, d); q = np.arange(k) / k * 2 * math.pi
    V = P[:, :, None] + R[:, :, None, None] * (u[:, :, None] * np.cos(q)[None, None, :, None] + v[:, :, None] * np.sin(q)[None, None, :, None])
    i, j = np.meshgrid(np.arange(s - 1), np.arange(k), indexing="ij"); j2 = (j + 1) % k
    f = np.stack([i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j], -1).reshape(-1, 4)
    return V.reshape(-1, 3), (f[None] + (np.arange(n) * s * k)[:, None, None]).reshape(-1, 4), np.repeat(C[:, :, None], k, 2).reshape(-1, 3)


def shoots(spec):
    """Centre lines of a spray along +Y from the origin: main stem, side shoots, their side shoots."""
    L, W, S = spec["length"], spec["width"], 14
    s = np.linspace(0, 1, S)
    wob = lambda amp: amp * np.sin(s * rng.uniform(3, 6) + rng.uniform(0, 6.3)) * s
    main = np.stack([wob(0.02), s * L, -spec["droop"] * s ** 2 * L * 0.4], 1)
    lines, radius, order, fresh = [main], [np.linspace(0.0085, 0.0022, S)], [0], [1.0]
    comb = spec.get("comb")
    def side(parent, t, sgn, ln, ang, r0, o):
        i = t * (S - 1); k = min(int(i), S - 2); p = parent[k] * (1 - i + k) + parent[k + 1] * (i - k)
        d = parent[k + 1] - parent[k]; base = math.atan2(d[1], d[0])
        q = base + sgn * (ang - (0.12 if comb and o == 1 else 0.35) * s)                                 # shoots curve forward toward the tip
        st = ln / (S - 1)
        x = p[0] + np.concatenate([[0], np.cumsum(np.cos(q[:-1]) * st)]); y = p[1] + np.concatenate([[0], np.cumsum(np.sin(q[:-1]) * st)])
        z = p[2] + rng.normal(0, 0.055) * s - 0.10 * ln * s ** 2                                        # layers: shoots pass over and under each other
        c = np.stack([x, y, z], 1); lines.append(c); radius.append(np.linspace(r0, 0.0013, S)); order.append(o); fresh.append(rng.random())
        return c
    n = spec["side"]
    for i in range(n):
        for sgn in (-1, 1):
            t = 0.10 + 0.86 * (i + 0.5 * (sgn > 0) + rng.uniform(-.42, .42)) / n
            if rng.random() < .06: continue                             # a missing shoot here and there: no fishbone
            env = (math.sin(min(t * 1.55 + 0.42, math.pi / 2)) if t < .5 else 1.0) * (1 - t) ** 0.62 * 1.22
            ln = max(W * 0.5 * env * min(rng.lognormal(-.12, .30), 1.25) / 0.80, 0.05)
            if comb: ln = W * 0.5 * rng.uniform(.42, 1.0) * min((1 - t) * 3 + .35, 1)              # pendulous twigs: near right angles, uneven lengths
            c = side(main, min(t, .97), sgn, ln, rng.normal(1.22, .20) if comb else rng.uniform(0.50, 1.20), 0.0034, 1)
            m = int(ln / 0.060)                                         # a shoot with its needles is 4 cm wide: they overlap into one bushy mass
            for j in range(1, m):
                for sg in (-1, 1):
                    tt = (j - .3 + rng.uniform(-.45, .45)) / m
                    l2 = min(ln * (0.34 if comb else 0.44) * (1 - tt) ** 0.5 * rng.uniform(.5, 1.4), .12)
                    if l2 > 0.022 and rng.random() < 0.93: side(c, np.clip(tt, .05, .95), sg, l2, rng.uniform(.55, 1.05), 0.0020, 2)
    return np.array(lines), np.array(radius), np.array(order), np.array(fresh)


def spray(spec, cell):
    P, R, order, fresh = shoots(spec)
    off = np.array([(cell % 4 + 0.5) * CW, (cell // 4) * CELL + (CELL - spec["length"]) / 2 - 0.0, 0])
    young = np.linspace(0, 1, P.shape[1])[None, :, None]
    bark = np.array([0.075, 0.052, 0.036]) * (1 - young) + np.array([0.125, 0.088, 0.046]) * young
    if spec.get("dead"): bark = np.array([0.080, 0.064, 0.050]) * np.ones_like(young)
    V, F, C = tubes(P + off, R * (1.7 if spec.get("dead") else 1), np.broadcast_to(bark, P.shape))
    mesh(spec["id"] + "_wood", V, F, C)
    # Needles: four-sided, 12-19 mm, swept forward; they part to the sides and thin out below, as on spruce.
    seg = np.linalg.norm(np.diff(P, axis=1), axis=2); ln = seg.sum(1)
    count = (ln * np.where(order == 0, 1900, 1450) * (0.03 if spec.get("dead") else 1)).astype(int); own = np.repeat(np.arange(len(P)), count); n = len(own)
    t = rng.random(n); t = np.where(order[own] == 0, 0.05 + 0.95 * t, t)
    i = t * (P.shape[1] - 1); k = np.minimum(i.astype(int), P.shape[1] - 2); f = (i - k)[:, None]
    p = P[own, k] * (1 - f) + P[own, k + 1] * f
    d = P[own, k + 1] - P[own, k]; d /= np.linalg.norm(d, axis=1, keepdims=True)
    u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(u, d)
    phi = np.where(rng.random(n) < .5, 0, math.pi) + rng.normal(0.35, 0.85, n) * np.where(rng.random(n) < .5, 1, 1)
    phi = np.where(np.cos(phi) < 0, math.pi - (phi - math.pi), phi)
    rad = u * np.cos(phi)[:, None] + v * np.sin(phi)[:, None]
    sweep = np.radians(rng.normal(60, 13, n) - 24 * t ** 3)[:, None]
    dr = d * np.cos(sweep) + rad * np.sin(sweep)
    L = rng.uniform(0.015, 0.030, n) * (1 - 0.35 * t ** 6); w = rng.uniform(0.00095, 0.0013, n)
    sd = np.cross(dr, v); sd /= np.linalg.norm(sd, axis=1, keepdims=True) + 1e-9; up = np.cross(sd, dr)
    V = np.empty((n, 7, 3)); st = p + rad * 0.0012
    for q, (al, sc_) in enumerate(((0.0, .7), (0.65, 1.0))):
        c = st + dr * (L * al)[:, None]
        V[:, q * 3 + 0] = c - sd * (w * sc_)[:, None]; V[:, q * 3 + 1] = c + sd * (w * sc_)[:, None]; V[:, q * 3 + 2] = c + up * (w * sc_)[:, None]
    V[:, 6] = st + dr * L[:, None]
    T = np.array([[0, 2, 5], [0, 5, 3], [2, 1, 4], [2, 4, 5], [1, 0, 3], [1, 3, 4], [3, 5, 6], [5, 4, 6], [4, 3, 6]])
    old, new = np.array([0.022, 0.048, 0.015]), np.array([0.066, 0.112, 0.026])
    y = np.clip(t ** 2.2 * (0.35 + 0.65 * fresh[own]) + rng.normal(0, .10, n), 0, 1)[:, None]
    depth = np.clip((p[:, 2:3] - np.percentile(P[..., 2], 10)) / .08, -.6, 1.4)                           # shoots on top catch the light, those below do not
    col = (old * (1 - y) + new * y) * np.exp(rng.normal(0, .16, (n, 1)) + rng.normal(0, .30, len(P))[own][:, None] + .50 * (depth - .5))
    dead = rng.random(n) < (1.0 if spec.get("dead") else 0.012); col[dead] = np.array([0.17, 0.095, 0.04]) * np.exp(rng.normal(0, .2, (dead.sum(), 1)))
    C = np.repeat(col[:, None], 7, 1) * np.array([.42, .42, .55, 1.0, 1.0, 1.12, 1.45])[None, :, None]
    mesh(spec["id"] + "_needles", V.reshape(-1, 3) + off, (T[None] + (np.arange(n) * 7)[:, None, None]).reshape(-1, 3), C.reshape(-1, 3))
    print(f"  {spec['id']}: {len(P)} shoots, {n:,} needles")

for i, s in enumerate(SPEC["sprays"]): spray(s, i)

W = 2 * CELL
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = W; cam.location = (CELL, CELL, 3); cam.data.clip_end = 6
sc.render.engine = "CYCLES"; prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"; prefs.get_devices()
for d in prefs.devices: d.use = d.type == "OPTIX"
cy = sc.cycles; cy.device = "GPU"; cy.samples = SAMPLES; cy.use_denoising = False; cy.use_adaptive_sampling = False; cy.max_bounces = 0; cy.filter_width = 1.2
sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.resolution_percentage = 100; sc.render.film_transparent = True
sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = 0.09
vl = sc.view_layers[0]; vl.use_pass_normal = True; vl.use_pass_ambient_occlusion = True; v = vl.aovs.add(); v.name = "a_alb"; v.type = "COLOR"
im = sc.render.image_settings
if hasattr(im, "media_type"): im.media_type = "MULTI_LAYER_IMAGE"
im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"; exr = os.path.join(OUT, "leaf.exr"); sc.render.filepath = exr
print(f"scene ready {time.time() - t0:.0f}s"); bpy.ops.render.render(write_still=True)

L = {}; inp = oiio.ImageInput.open(exr); sub = 0
while inp.seek_subimage(sub, 0):
    sp = inp.spec(); px = inp.read_image(sub, 0, 0, sp.nchannels, "float").reshape(sp.height, sp.width, -1)
    for i, c in enumerate(sp.channelnames): L[c if "." in c else f"{sp.getattribute('name') or ''}.{c}"] = px[..., i]
    sub += 1
inp.close()
def grab(key, ch):
    got = [next((L[k] for k in L if key in k and k.lower().endswith("." + c)), None) for c in ch]
    if any(g is None for g in got): raise SystemExit(f"{key} missing in {sorted(L)}")
    return np.stack(got, -1)
alpha = np.clip(grab("Combined", "a")[..., 0], 0, 1); alb = grab("a_alb", "rgb"); nrm = grab("Normal", "xyz")
ao = next(L[k] for k in L if ("AO" in k or "Ambient" in k) and k.endswith(".R"))

def dilate(g, m):
    """Fill empty texels from covered neighbours at growing scales, so mips never pull in black."""
    acc, w = g * m[..., None], m.copy(); levels = [(acc, w)]
    while acc.shape[0] > 4:
        acc = acc.reshape(acc.shape[0] // 2, 2, -1, 2, acc.shape[2]).sum((1, 3)); w = w.reshape(w.shape[0] // 2, 2, -1, 2).sum((1, 3)); levels.append((acc, w))
    cur = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)[..., None]
    for acc, w in reversed(levels[:-1]):
        up = np.repeat(np.repeat(cur, 2, 0), 2, 1); k = np.clip(w, 0, 1)[..., None]; cur = acc / np.maximum(w, 1e-6)[..., None] * k + up * (1 - k)
    return cur
m = np.where(alpha > .02, alpha, 0); cov = np.maximum(m, 1e-6)[..., None]
alb = dilate(np.where(m[..., None] > 0, alb / cov, 0), m); ao = dilate(np.where(m[..., None] > 0, ao[..., None] / cov, 0), m)[..., 0]
nrm = dilate(np.where(m[..., None] > 0, nrm / cov, 0), m); nrm[..., 2] = np.maximum(nrm[..., 2], .2); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def save(name, g):
    g = g[..., None] if g.ndim == 2 else g; d = np.round(np.clip(g, 0, 1) * 255).astype(np.uint8)
    o = oiio.ImageOutput.create(os.path.join(OUT, name)); sp = oiio.ImageSpec(d.shape[1], d.shape[0], d.shape[2], "uint8"); sp.attribute("oiio:UnassociatedAlpha", 1)
    o.open(os.path.join(OUT, name), sp); o.write_image(d.copy()); o.close()
save("leaf_albedo.png", np.dstack([srgb(alb), alpha])); save("leaf_normal.png", nrm * .5 + .5); save("leaf_ao.png", ao)

# ---- tight outline per spray: half-width of the covered area at a few stations along the stem ------
cells = {}
for i, s in enumerate(SPEC["sprays"]):
    half = RES // 2; wide = RES // 4; x0 = (i % 4) * wide; y1 = RES - (i // 4) * half
    A = alpha[y1 - half:y1, x0:x0 + wide][::-1] > .3                       # row 0 = bottom = stem base
    px = CELL / half; rows = np.where(A.any(1))[0]; lo, hi = rows[0], rows[-1]
    ST = 6; edges = np.linspace(lo, hi + 1, ST).astype(int); L_, R_ = [], []
    for e in range(ST):                                                     # widest extent within half a station, so nothing is cut
        a_, b_ = max(lo, (edges[max(e - 1, 0)] + edges[e]) // 2), min(hi, (edges[min(e + 1, ST - 1)] + edges[e]) // 2)
        cols = np.where(A[a_:b_ + 1].any(0))[0]; L_.append((cols[0] - wide / 2 - 1) * px); R_.append((cols[-1] + 2 - wide / 2) * px)
    area = sum((R_[j] - L_[j] + R_[j + 1] - L_[j + 1]) / 2 * (edges[j + 1] - edges[j]) * px for j in range(ST - 1))
    cells[s["id"]] = {"cell": i, "cellMetres": [CW, CELL], "stem": (CELL - s["length"]) / 2, "stations": [float(e * px) for e in edges], "left": [float(x) for x in L_], "right": [float(x) for x in R_],
                      "fill": round(float(A.sum() * px * px / area), 3), "meanAlbedo": [round(float(x), 4) for x in alb[y1 - half:y1, x0:x0 + wide][alpha[y1 - half:y1, x0:x0 + wide] > .5].mean(0)]}
json.dump({"resolution": RES, "sprays": cells}, open(os.path.join(OUT, "atlas.json"), "w"), indent=1)
bg = np.array([.55, .60, .66]); s_ = np.array([-.5, .45, .74]); s_ = s_ / np.linalg.norm(s_)
lit = alb * (2.6 * np.maximum((nrm * s_).sum(-1), 0) + .8 * ao)[..., None]
save("review_atlas.png", srgb(lit * alpha[..., None] + bg * (1 - alpha[..., None])))
print("REPORT", json.dumps({k: (v["fill"], v["meanAlbedo"]) for k, v in cells.items()}), f"{time.time() - t0:.0f}s")
