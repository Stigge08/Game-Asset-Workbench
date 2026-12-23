"""Far stand-in: bakes LOD0 of every variant from eight sides into one small atlas.

  blender -b source/tree.blend --python 04_impostor.py -- <tree.json>

Columns are views at 45 degree steps (view k is seen from (sin a, cos a) in glTF x/z), rows are variants, first on
top. Normals are in view space (x right, y up, z to the viewer), so they work as a normal map on a card that faces
the camera. The colour holds no light or shade: crown shade goes to its own map (R), with depth toward the viewer (B; 0.5 is
the card, 0 and 1 are depthRange metres behind and in front). Run it after `tree-export.ts --prepare` has written
source/{leaf,bark}_color.png. Writes source/impostor_{albedo,normal,shade}.png and impostor.json.
"""
import json, math, os, sys, time
import bpy
import numpy as np
import OpenImageIO as oiio
SPEC_PATH = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); SPEC = json.load(open(SPEC_PATH)); SRC = os.path.join(os.path.dirname(SPEC_PATH), "source"); t0 = time.time()
VIEWS, CW, CH, SS = 8, 128, 256, 2; SHADE, TONE, vis = .3, np.array(SPEC.get("impostorTone", [1, 1, 1])), []; sc = bpy.context.scene; NAME = SPEC["name"]
for m in bpy.data.materials:
    if not m.name.startswith(NAME + "_"): continue
    nt = m.node_tree; N = nt.nodes; mix = next(n for n in N if n.type == "MIX"); leaf = m.name.endswith("_leaves")
    alb = next(n for n in N if n.type == "TEX_IMAGE" and "albedo" in n.image.name)
    img = bpy.data.images.load(os.path.join(SRC, ("leaf" if leaf else "bark") + "_color.png")); img.colorspace_settings.name = "sRGB"; alb.image = img
    a = N.new("ShaderNodeOutputAOV"); a.aov_name = "a_alb"; nt.links.new(alb.outputs["Color"], a.inputs["Color"])
    vc = next(n for n in N if n.type == "VERTEX_COLOR"); a = N.new("ShaderNodeOutputAOV"); a.aov_name = "a_occ"; nt.links.new(vc.outputs["Color"], a.inputs["Color"])
    gp, a = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeOutputAOV"); a.aov_name = "a_pos"; nt.links.new(gp.outputs["Position"], a.inputs["Color"])
    g, k, s, b = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMath"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeOutputAOV")
    k.operation = "MULTIPLY_ADD"; k.inputs[1].default_value = -2; k.inputs[2].default_value = 1; nt.links.new(g.outputs["Backfacing"], k.inputs[0])       # crown normals: undo the back-face flip
    s.operation = "SCALE"; nt.links.new(g.outputs["Normal"], s.inputs[0]); nt.links.new(k.outputs[0], s.inputs["Scale"]); b.aov_name = "a_nrm"; nt.links.new(s.outputs[0], b.inputs["Color"])
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = d.type == "OPTIX"
cy = sc.cycles; cy.device = "GPU"; cy.samples = 16 if os.environ.get("DRAFT") else 64; cy.use_denoising = False; cy.use_adaptive_sampling = False; cy.max_bounces = 0; cy.transparent_max_bounces = 64
sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = CW * SS, CH * SS, 100; sc.render.use_persistent_data = True
vl = sc.view_layers[0]; vl.use_pass_diffuse_direct = True                     # sky visibility: a flat card cannot shade its own gaps
wd = sc.world or bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; bg = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND")
for l in list(bg.inputs["Color"].links): wd.node_tree.links.remove(l)
bg.inputs["Color"].default_value = (1, 1, 1, 1); bg.inputs["Strength"].default_value = 1
for o in bpy.data.objects:
    if o.type == "LIGHT": o.hide_render = True
for n in ("a_alb", "a_nrm", "a_occ", "a_pos"): v = vl.aovs.add(); v.name = n; v.type = "COLOR"
im = sc.render.image_settings
if hasattr(im, "media_type"): im.media_type = "MULTI_LAYER_IMAGE"
im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "16"
cam = bpy.data.objects.new("icam", bpy.data.cameras.new("icam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.clip_end = 200
rows = len(SPEC["variants"]); A = np.zeros((rows * CH, VIEWS * CW, 4)); M = np.zeros((rows * CH, VIEWS * CW, 3)); E = np.zeros((rows * CH, VIEWS * CW, 3)); meta = []
for r, var in enumerate(SPEC["variants"]):
    ob = bpy.data.objects[f"{NAME}_{var['id']}_lod0"]
    for o in bpy.data.objects: o.hide_render = o is not ob
    co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    h = max(float(co[:, 2].max()), 2 * float(np.hypot(co[:, 0], co[:, 1]).max()) * CH / CW) * 1.07; w = h * CW / CH; meta.append({"id": var["id"], "width": round(w, 3), "height": round(h, 3), "depthRange": round(w / 2, 3)})
    cam.data.ortho_scale = h                                                    # the longer side: height
    for k in range(VIEWS):
        a = k * 2 * math.pi / VIEWS; cam.location = (60 * math.sin(a), -60 * math.cos(a), h / 2); cam.rotation_euler = (math.pi / 2, 0, a)
        f = os.path.join(SRC, "impostor_view.exr"); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        L = {}; inp = oiio.ImageInput.open(f); sub = 0
        while inp.seek_subimage(sub, 0):
            sp = inp.spec(); px = inp.read_image(sub, 0, 0, sp.nchannels, "float").reshape(sp.height, sp.width, -1)
            for i, c in enumerate(sp.channelnames): L[c if "." in c else f"{sp.getattribute('name') or ''}.{c}"] = px[..., i]
            sub += 1
        inp.close(); g = lambda key, ch: np.stack([next(L[q] for q in L if key in q and q.lower().endswith("." + c)) for c in ch], -1)
        down = lambda x: x.reshape(CH, SS, CW, SS, -1).mean((1, 3)); al = down(g("Combined", "a")); sky = g("Diffuse Direct", "rgb").mean(-1, keepdims=True); c = down(g("a_alb", "rgb")); occ = down(g("a_occ", "g") * np.clip(sky, 0, 1) ** SHADE); q = g("a_pos", "rgb"); dep = down((q[..., :1] * math.sin(a) - q[..., 1:2] * math.cos(a)) / w + .5 * g("Combined", "a")); c = c * np.where(c[..., 1:2] > c[..., :1], TONE, 1); vis.append(float((down(sky) * al).sum() / al.sum())); n = down(g("a_nrm", "rgb"))
        n = np.stack([n[..., 0] * math.cos(a) + n[..., 1] * math.sin(a), n[..., 2], n[..., 0] * math.sin(a) - n[..., 1] * math.cos(a)], -1)
        A[r * CH:(r + 1) * CH, k * CW:(k + 1) * CW] = np.dstack([c, al]); M[r * CH:(r + 1) * CH, k * CW:(k + 1) * CW] = n; E[r * CH:(r + 1) * CH, k * CW:(k + 1) * CW] = np.dstack([occ, 0 * occ, dep])
os.remove(f)
al = A[..., 3:]
def fill(x):                                                                    # spread covered colour outward inside each cell; mips stay clean
    out = x.reshape(rows, CH, VIEWS, CW, 3).transpose(0, 2, 1, 3, 4).copy(); w = al.reshape(rows, CH, VIEWS, CW, 1).transpose(0, 2, 1, 3, 4).copy(); acc, W_ = [out], [w]
    while acc[-1].shape[2] % 2 == 0 and acc[-1].shape[3] % 2 == 0:
        q = acc[-1]; s = (q.shape[0], q.shape[1], q.shape[2] // 2, 2, q.shape[3] // 2, 2, -1); acc.append(q.reshape(s).sum((3, 5))); W_.append(W_[-1].reshape(s).sum((3, 5)))
    cur = acc[-1] / np.maximum(W_[-1], 1e-6)
    for q, w in zip(reversed(acc[:-1]), reversed(W_[:-1])): up = cur.repeat(2, 2).repeat(2, 3); t = np.clip(w, 0, 1); cur = q / np.maximum(w, 1e-6) * t + up * (1 - t)
    return cur.transpose(0, 2, 1, 3, 4).reshape(rows * CH, VIEWS * CW, 3)
c, n, e = fill(A[..., :3]), fill(M), fill(E); n[..., 2] = np.maximum(n[..., 2], .1); n /= np.linalg.norm(n, axis=2, keepdims=True); srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def save(name, g):
    d = np.round(np.clip(g, 0, 1) * 255).astype(np.uint8); f = os.path.join(SRC, name); sp = oiio.ImageSpec(d.shape[1], d.shape[0], d.shape[2], "uint8"); sp.attribute("oiio:UnassociatedAlpha", 1); o = oiio.ImageOutput.create(f); o.open(f, sp); o.write_image(d.copy()); o.close()
save("impostor_albedo.png", np.dstack([srgb(c), al])); save("impostor_normal.png", n * .5 + .5); save("impostor_shade.png", e)
json.dump({"views": VIEWS, "rows": rows, "variants": meta}, open(os.path.join(SRC, "impostor.json"), "w"), indent=1); print("REPORT impostor", json.dumps(meta), f"sky {np.mean(vis):.3f} mean alpha {al.mean():.3f} {time.time() - t0:.0f}s")
