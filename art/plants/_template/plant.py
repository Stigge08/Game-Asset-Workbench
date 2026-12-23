"""Shared code for bushes and ground plants: one leaf sheet and one material for every plant in a family.

A family's scripts/build.py models its leaves in metres (`sheet`), grows its plants from cards cut close to those
leaves (`Build.card`), and calls `finish`, which adds far cards and shadow shapes and writes source/.
"""
import json, math, os, sys, time
import bpy
import numpy as np
import OpenImageIO as oiio

argv = sys.argv[sys.argv.index("--") + 1:]
SPEC_PATH = os.path.abspath(argv[0]); SPEC = json.load(open(SPEC_PATH)); OUT = os.path.join(os.path.dirname(SPEC_PATH), "source"); os.makedirs(OUT, exist_ok=True)
RES, NAME, KEEP = SPEC["sheet"], SPEC["name"], "--keep-sheet" in argv; t0 = time.time(); sc = bpy.context.scene
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)


# ---- leaf sheet -------------------------------------------------------------------------------------------------
class Item:
    """One leaf on the sheet. `rect` is column, row (from the bottom), width and height in eighths of the sheet; `metres` is the height it covers. Local origin: stem base."""
    def __init__(s, id, rect, metres, full=False):
        s.id, s.rect, s.metres, s.full = id, rect, metres, full; s.k = rect[3] / 4 / metres; s.x = (rect[0] + rect[2] / 2) / 4; s.y = rect[1] / 4 + (0 if full else .012); s.w = rect[2] / 4 / s.k
    def place(s, V): return V * s.k + np.array([s.x, s.y, 0])
    def uv(s, x, y): return (s.x + x * s.k) / 2, (s.y + y * s.k) / 2


def leaf_material():
    m = bpy.data.materials.get("sheet") or bpy.data.materials.new("sheet"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out, dif, a, aov = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfDiffuse", "ShaderNodeAttribute", "ShaderNodeOutputAOV"))
    a.attribute_name = "alb"; aov.aov_name = "a_alb"; nt.links.new(a.outputs["Color"], dif.inputs[0]); nt.links.new(dif.outputs[0], out.inputs[0]); nt.links.new(a.outputs["Color"], aov.inputs["Color"]); return m


def solid(item, V, F, C):
    """Leaf geometry in the item's own metres, with linear colour per vertex."""
    if not item.full: wide = np.abs(V[:, 0]).max() / (item.w * .475); V = V / [max(wide, 1), 1, 1]                         # never spill into the neighbour's place
    V = item.place(V); me = bpy.data.meshes.new(item.id); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * F.shape[1]).astype(np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.attributes.new("alb", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[np.clip(C, .003, .9), np.ones(len(V))].astype(np.float32).ravel())
    me.materials.append(leaf_material()); sc.collection.objects.link(bpy.data.objects.new(item.id, me))


def tubes(P, R, C, k=6):
    """P (n, s, 3) centre lines, R (n, s) radii, C (n, s, 3) colours."""
    n, s, _ = P.shape; d = unit(np.gradient(P, axis=1)); u = unit(np.cross(d, [0, 0, 1.0])); v = np.cross(u, d); q = np.arange(k) / k * 2 * math.pi
    V = P[:, :, None] + R[:, :, None, None] * (u[:, :, None] * np.cos(q)[None, None, :, None] + v[:, :, None] * np.sin(q)[None, None, :, None])
    i, j = np.meshgrid(np.arange(s - 1), np.arange(k), indexing="ij"); j2 = (j + 1) % k
    f = np.stack([i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j], -1).reshape(-1, 4)
    return V.reshape(-1, 3), (f[None] + (np.arange(n) * s * k)[:, None, None]).reshape(-1, 4), np.repeat(C[:, :, None], k, 2).reshape(-1, 3)


def cycles(samples):
    sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices: d.use = d.type == "OPTIX"
    cy = sc.cycles; cy.device = "GPU"; cy.samples = samples; cy.use_denoising = False; cy.use_adaptive_sampling = False; cy.max_bounces = 0; cy.transparent_max_bounces = 48; cy.filter_width = 1.2
    sc.render.film_transparent = True; sc.render.resolution_percentage = 100
    im = sc.render.image_settings
    if hasattr(im, "media_type"): im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "32"


def render(size, aovs):
    vl = sc.view_layers[0]; vl.use_pass_normal = vl.use_pass_ambient_occlusion = True
    for n in aovs:
        if n not in vl.aovs: v = vl.aovs.add(); v.name = n; v.type = "COLOR"
    sc.render.resolution_x, sc.render.resolution_y = size; f = os.path.join(OUT, "pass.exr"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); L = {}; inp = oiio.ImageInput.open(f); sub = 0
    while inp.seek_subimage(sub, 0):
        sp = inp.spec(); px = inp.read_image(sub, 0, 0, sp.nchannels, "float").reshape(sp.height, sp.width, -1)
        for i, c in enumerate(sp.channelnames): L[c if "." in c else f"{sp.getattribute('name') or ''}.{c}"] = px[..., i]
        sub += 1
    inp.close(); os.remove(f); return lambda key, ch: np.stack([next(L[q] for q in L if key in q and q.lower().endswith("." + c)) for c in ch], -1)


def ortho(width, loc, rot=(0, 0, 0)):
    cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = width; cam.location = loc; cam.rotation_euler = rot; cam.data.clip_end = 60


def dilate(g, m):
    """Fill empty texels from covered neighbours at growing scales, so mips never pull in black."""
    acc, w = g * m[..., None], m.copy(); lv = [(acc, w)]
    while acc.shape[0] > 4: acc = acc.reshape(acc.shape[0] // 2, 2, -1, 2, acc.shape[2]).sum((1, 3)); w = w.reshape(w.shape[0] // 2, 2, -1, 2).sum((1, 3)); lv.append((acc, w))
    cur = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)[..., None]
    for acc, w in reversed(lv[:-1]): k = np.clip(w, 0, 1)[..., None]; cur = acc / np.maximum(w, 1e-6)[..., None] * k + np.repeat(np.repeat(cur, 2, 0), 2, 1) * (1 - k)
    return cur


def save(name, g):
    g = g[..., None] if g.ndim == 2 else g; d = np.round(np.clip(g, 0, 1) * 255).astype(np.uint8); f = os.path.join(OUT, name); sp = oiio.ImageSpec(d.shape[1], d.shape[0], d.shape[2], "uint8"); sp.attribute("oiio:UnassociatedAlpha", 1)
    o = oiio.ImageOutput.create(f); o.open(f, sp); o.write_image(d.copy()); o.close()


SHEET = {}                                                                       # albedo (linear, contact shade included), normal, alpha; row 0 at the bottom
def sheet(items, draw):
    """Bake every item flat, then trace a close outline of each at six stations along its stem."""
    f = os.path.join(OUT, "sheet.npz")
    if KEEP and os.path.exists(f): SHEET.update(np.load(f))
    else:
        draw(); cycles(SPEC["samples"]); sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = .06; ortho(2, (1, 1, 3)); g = render((RES, RES), ["a_alb"])
        a = np.clip(g("Combined", "a")[..., 0], 0, 1); m = np.where(a > .02, a, 0); cov = np.maximum(m, 1e-6)[..., None]; pick = lambda x: dilate(np.where(m[..., None] > 0, x / cov, 0), m)
        n = pick(g("Normal", "xyz")); n[..., 2] = np.maximum(n[..., 2], .2); ao = pick(np.repeat(next(g(k, "r") for k in ("AO", "Ambient") if _has(g, k)), 3, 2)); k = SPEC.get("contact", .9)
        SHEET.update(alb=(pick(g("a_alb", "rgb")) * np.maximum(1 - k + k * ao, .12))[::-1], nrm=unit(n)[::-1], a=a[::-1]); np.savez(f, **SHEET)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for it in items:
        if it.full: continue
        c, r, w, h = (int(v * RES / 8) for v in it.rect); A = SHEET["a"][r:r + h, c:c + w] > .3; px = it.metres / h; rows = np.where(A.any(1))[0]; lo, hi = rows[0], rows[-1]; ed = np.linspace(lo, hi + 1, 6).astype(int); L_, R_ = [], []
        for e in range(6):
            i0, i1 = max(lo, (ed[max(e - 1, 0)] + ed[e]) // 2), min(hi, (ed[min(e + 1, 5)] + ed[e]) // 2); cols = np.where(A[i0:i1 + 1].any(0))[0]; L_.append((cols[0] - w / 2 - 1) * px); R_.append((cols[-1] + 2 - w / 2) * px)
        it.y_ = ed * px - .012 / it.k; it.left, it.right, it.length = np.array(L_), np.array(R_), float(it.y_[-1])
        ar = sum((R_[j] - L_[j] + R_[j + 1] - L_[j + 1]) / 2 * (ed[j + 1] - ed[j]) * px for j in range(5)); print(f"SHEET {it.id}: {it.length:.2f} m, fill {A.sum() * px * px / ar:.2f}, colour {SHEET['alb'][r:r + h, c:c + w][A].mean(0).round(3)}")
    print(f"sheet {time.time() - t0:.0f}s", flush=True)
def _has(g, k):
    try: g(k, "r"); return True
    except StopIteration: return False


# ---- plants -----------------------------------------------------------------------------------------------------
class Build:
    """Collects one mesh. Set `shade(p)` (0..1) and `crown(p, card_normal)` first; sway is how far the wind moves the plant, as a share of a tree."""
    def __init__(s, height, shade, crown, sway=.35): s.h, s.shade, s.crown, s.sway = height, shade, crown, sway; s.v, s.n, s.uv, s.w, s.c, s.f, s.k = [], [], [], [], [], [], 0
    def add(s, v, n, uv, w, c, f): s.v.append(np.array(v)); s.n.append(np.array(n)); s.uv.append(np.array(uv)); s.w.append(np.array(w)); s.c.append(np.array(c)); s.f.append(np.array(f) + s.k); s.k += len(v)
    tris = property(lambda s: sum(len(f) for f in s.f))

    def card(s, it, p, D, N, size=1.0, bend=0.0, st=(0, 2, 5), fold=0.0, tone=1.0, widen=1.0, phase=0.0, flex=1.0, curl=1.0):
        """A leaf from point p along D, facing N, curving away from N by `bend` radians toward the tip; curl > 1 keeps the base straight. fold > 0 adds a midrib."""
        D = unit(D); N = unit(N - D * float(N @ D)); X = np.cross(D, N); y = it.y_[list(st)]; lf, rt = (_widest(it, side, st) for side in ("left", "right")); pos = p + D * y[0] * size; vv, nn, uu, ww, cc = [], [], [], [], []
        for m in range(len(st)):
            f = max(y[m], 0) / y[-1]; an = bend * f ** curl; dd = D * math.cos(an) - N * math.sin(an); nm = N * math.cos(an) + D * math.sin(an)
            if m: a2 = bend * ((f + max(y[m - 1], 0) / y[-1]) / 2) ** curl; pos = pos + (D * math.cos(a2) - N * math.sin(a2)) * (y[m] - y[m - 1]) * size
            for x in ((lf[m], 0.0, rt[m]) if fold else (lf[m], rt[m])):
                v = pos + (X * math.cos(fold) * x + nm * math.sin(fold) * abs(x)) * size * widen; vv.append(v); nn.append(unit(s.crown(v, nm))); uu.append(it.uv(x, y[m])); cc.append(min(s.shade(v) * tone, 1)); q = max(v[2], 0) / s.h; ww.append((min(q, 1) * s.sway, f * flex, .25 + .75 * f, phase))
        w = 3 if fold else 2; s.add(vv, nn, uu, ww, cc, [t for m in range(len(st) - 1) for g in range(w - 1) for t in ((w * m + g, w * m + g + 1, w * m + g + w + 1), (w * m + g, w * m + g + w + 1, w * m + g + w))])

    def stem(s, it, P, R, sides=3, tone=1.0):
        """A closed-looking tube along points P with radii R, textured from the bark item."""
        P = np.array(P); d = unit(np.gradient(P, axis=0)); vv, nn, uu, ww, cc = [], [], [], [], []
        for m in range(len(P)):
            x = unit(np.cross(d[m], [.31, .17, .93])); y = np.cross(x, d[m]); L = np.linalg.norm(P[m] - P[0])
            for g in range(sides + 1):
                a = g / sides * 2 * math.pi; nr = x * math.cos(a) + y * math.sin(a); vv.append(P[m] + nr * R[m]); nn.append(nr); uu.append(it.uv((g / sides - .5) * it.w * .7, it.metres * (.15 + .7 * min(L / .9, 1)))); ww.append((min(max(P[m][2], 0) / s.h, 1) * s.sway, 0, 0, 0)); cc.append(min(s.shade(P[m]) * tone, 1))
        k = sides + 1; s.add(vv, nn, uu, ww, cc, [t for m in range(len(P) - 1) for g in range(sides) for t in ((m * k + g, m * k + g + k + 1, m * k + g + 1), (m * k + g, m * k + g + k, m * k + g + k + 1))])


def _widest(it, side, st):
    """Half-widths at the chosen stations, widened so the straight edges still hold every skipped station."""
    y, sg = it.y_, -1 if side == "left" else 1; w = getattr(it, side) * sg; k = w[list(st)].copy()
    for a in range(len(st) - 1):
        for j in range(st[a] + 1, st[a + 1]):
            f = (y[j] - y[st[a]]) / (y[st[a + 1]] - y[st[a]]); lack = w[j] - (k[a] * (1 - f) + k[a + 1] * f)
            if lack > 0: q = f * f + (1 - f) ** 2; k[a] += lack * (1 - f) / q; k[a + 1] += lack * f / q
    return np.minimum(k, it.w / 2) * sg


def to_mesh(name, b, mat):
    v, f = np.vstack(b.v), np.vstack(b.f); me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", (np.arange(len(f)) * 3).astype(np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.materials.append(mat)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.vstack(b.uv)[f.ravel()].astype(np.float32).ravel()); c = np.concatenate(b.c)
    me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.stack([c ** .92, c, c ** 1.12, np.ones_like(c)], 1).astype(np.float32).ravel())
    me.attributes.new("_WIND", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.clip(np.vstack(b.w), 0, 1).astype(np.float32).ravel())
    me.normals_split_custom_set_from_vertices(unit(np.vstack(b.n))); me.validate(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def cards_material():
    """The game's single material, plus the passes the far view is baked from."""
    save("leaf_color.png", np.dstack([srgb(SHEET["alb"]), SHEET["a"]])[::-1]); m = bpy.data.materials.new(f"{NAME}_leaves"); m.use_nodes = True; nt = m.node_tree; add = nt.nodes.new; nt.nodes.clear()
    t, vc, mx, ov, d, tr, ms, gt, out = (add(x) for x in ("ShaderNodeTexImage", "ShaderNodeVertexColor", "ShaderNodeMix", "ShaderNodeOutputAOV", "ShaderNodeBsdfDiffuse", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMath", "ShaderNodeOutputMaterial"))
    t.image = bpy.data.images.load(os.path.join(OUT, "leaf_color.png"), check_existing=False); vc.layer_name = "Color"; mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; ov.aov_name = "a_far"; gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .5; L = nt.links.new
    L(t.outputs[0], mx.inputs[6]); L(vc.outputs[0], mx.inputs[7]); L(mx.outputs[2], ov.inputs[0]); L(mx.outputs[2], d.inputs[0]); L(t.outputs[1], gt.inputs[0]); L(gt.outputs[0], ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(d.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs[0]); return m


def dome(b, V, rings=3, seg=11):
    """Shadow shape: a closed, uneven dome well inside the leaves, so no smooth edge shows beyond them."""
    r_ = np.random.default_rng(2)
    az = np.arctan2(V[:, 1], V[:, 0]); rad = np.hypot(V[:, 0], V[:, 1]); top = np.quantile(V[:, 2], .96) * .93; vv = []; u, w = b.bark.uv(0, b.bark.metres / 2)
    for r in range(rings):
        z = top * (0, .45, .82)[r]
        for g in range(seg):
            a = g / seg * 2 * math.pi - math.pi; near = np.abs((az - a + math.pi) % (2 * math.pi) - math.pi) < .5; lv = near & (np.abs(V[:, 2] - z) < top * .28); q = (np.quantile(rad[lv], .62) if lv.sum() > 3 else .3 * rad.max()) * r_.uniform(.78, 1.12); vv.append((q * math.cos(a), q * math.sin(a), z if r else -.05))
    vv.append((0, 0, top)); f = [t for r in range(rings - 1) for g in range(seg) for t in ((r * seg + g, r * seg + (g + 1) % seg, (r + 1) * seg + (g + 1) % seg), (r * seg + g, (r + 1) * seg + (g + 1) % seg, (r + 1) * seg + g))]
    f += [((rings - 1) * seg + g, (rings - 1) * seg + (g + 1) % seg, rings * seg) for g in range(seg)]; n = len(vv); vv = np.array(vv); b.add(vv, unit(vv + [0, 0, .1]), [(u, w)] * n, [(0, 0, 0, 0)] * n, [1] * n, f)


def finish(plants, far, bark):
    """plants: list of dicts with id, species, kind, build(level) -> Build, collision. far: species -> sheet Item for its far view."""
    mat = cards_material(); objs, info = {}, []
    for p in plants:
        lods = []
        for l in range(2): b = p["build"](l); n = f"{NAME}_{p['id']}_lod{l}"; objs[n] = to_mesh(n, b, mat); lods.append({"node": n, "triangles": b.tris})
        V = np.array([v.co for v in objs[lods[0]["node"]].data.vertices]); e = dict(id=p["id"], species=p["species"], kind=p["kind"], height=round(float(V[:, 2].max()), 3), radius=round(float(np.hypot(V[:, 0], V[:, 1]).max()), 3), lods=lods, collision=p.get("collision", []),
                 bounds={"min": [round(float(x), 3) for x in (V[:, 0].min(), V[:, 2].min(), -V[:, 1].max())], "max": [round(float(x), 3) for x in (V[:, 0].max(), V[:, 2].max(), -V[:, 1].min())]}); p["V"] = V; info.append(e)
    cycles(32); sc.world = bpy.data.worlds.get("w") or bpy.data.worlds.new("w"); done = set()
    for p, e in zip(plants, info):
        if p["kind"] != "bush": continue
        it = far[p["species"]]; V = p["V"]; hw = np.abs(V[:, 0]).max() * 1.03; top = e["height"] * 1.02
        if p["species"] not in done:                                              # one side view, shared by the plant's shapes
            done.add(p["species"]); c, r, w, h = (int(v * RES / 8) for v in it.rect); pad = 10; W, H = w - 2 * pad, h - 2 * pad; it.k = min(W / (2 * hw), H / top) / RES * 2; it.y = (r + pad) / RES * 2; span = max(W, H) / RES * 2 / it.k
            for o in bpy.data.objects: o.hide_render = o.name != e["lods"][0]["node"]
            ortho(span, (0, -20, H / RES * 2 / it.k / 2), (math.pi / 2, 0, 0)); g = render((W * 2, H * 2), ["a_alb", "a_far"]); down = lambda x: x.reshape(H, 2, W, 2, -1).mean((1, 3))[::-1]; a = down(g("Combined", "a")); al = down(g("a_far", "rgb")) / np.maximum(a, 1e-3); s = np.s_[r + pad:r + pad + H, c + pad:c + pad + W]
            box = np.s_[r:r + h, c:c + w]; mean = (al * a).sum((0, 1)) / a.sum(); SHEET["a"][box] = 0; SHEET["alb"][box] = mean; SHEET["nrm"][box] = (0, 0, 1); SHEET["a"][s] = a[..., 0]; SHEET["alb"][s] = np.where(a > .05, al, mean); SHEET["alb"][box] *= SPEC.get("farTint", [1, 1, 1])
        b = Build(e["height"], lambda q: 1.0, p["crown"], p.get("sway", .35)); vv, nn, uu, ww, ff = [], [], [], [], []
        for i in range(2):                                                         # two upright crossed cards: seen from anywhere, and lit like the bush
            a = i * math.pi / 2 + .3; X = np.array([math.cos(a), math.sin(a), 0]); k = np.abs(V[:, :2] @ X[:2]).max() / hw
            for x, z in ((-hw, 0), (hw, 0), (hw * .82, top), (-hw * .82, top)): q = X * x * k + [0, 0, z]; vv.append(q); nn.append(unit(p["crown"](q, np.array([0, 0, 1.0])))); uu.append(it.uv(x, z)); ww.append((z / top * p.get("sway", .35), 0, .3, 0))
            ff += [(4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3)]
        b.add(vv, nn, uu, ww, [SPEC.get("farTone", 1)] * 8, ff); n = f"{NAME}_{p['id']}_lod2"; objs[n] = to_mesh(n, b, mat); e["lods"].append({"node": n, "triangles": 4})
        b = Build(1, None, None); b.bark = bark; dome(b, V); n = f"{NAME}_{p['id']}_shadow"; objs[n] = to_mesh(n, b, mat); e["shadow"] = {"node": n, "triangles": b.tris}
    save("leaf_color.png", np.dstack([srgb(SHEET["alb"]), SHEET["a"]])[::-1]); save("leaf_normal.png", SHEET["nrm"][::-1] * .5 + .5)
    for e in info: print("PLANT", e["id"], [x["triangles"] for x in e["lods"]], e.get("shadow", {}).get("triangles"), e["height"], e["radius"])
    json.dump({"variants": info}, open(os.path.join(OUT, "plant.json"), "w"), indent=1); cam = bpy.data.objects.get("cam"); cam and bpy.data.objects.remove(cam)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "plant_raw.glb"), export_format="GLB", export_materials="EXPORT", export_image_format="NONE", export_attributes=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_normals=True, export_yup=True, export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "plant.blend")); print(f"done {time.time() - t0:.0f}s")
