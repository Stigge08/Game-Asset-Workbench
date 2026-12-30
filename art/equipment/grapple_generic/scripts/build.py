"""Launcher, folding hook and rope pieces (asset contract section 15), with review pictures.

blender -b --factory-startup --python scripts/build.py -- <asset dir> [tag] [views,...]
Run scripts/paint.mjs first for the painted look (CLAY=1: plain colours).  RAW=1: also source/raw/grapple.glb for the export;  NO_RENDER=1: no pictures."""
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:] + ["", ""]
ASSET, TAG, WANT = Path(args[0]).resolve(), args[1] or "01", [v for v in args[2].split(",") if v]
sys.path.insert(0, str(ASSET.parent / "_template"))
import meshkit as K  # noqa: E402

S = json.loads((ASSET / "equipment.json").read_text())
V, TAU = Vector, 2 * math.pi
K.STRIP.update(rope=(.01, .23, .10), black=(.25, .49, .25), green=(.51, .75, .25), steel=(.77, .99, .25))
CLAY = {"rope": (.16, .15, .11), "black": (.028, .029, .031), "green": (.085, .095, .060), "steel": (.30, .31, .32)}
L_, H_, R_ = S["launcher"], S["hook"], S["rope"]
BORE = L_["bore"]


def P(fwd, up, left=0.0):
    return V((left, -fwd, up))


TEX = (ASSET / "textures_master" / "colour.png").exists() and not os.environ.get("CLAY")      # painted: one material for everything


def painted():
    m = bpy.data.materials.get("M_grapple")
    if m:
        return m
    m = bpy.data.materials.new("M_grapple")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]

    def image(file, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(ASSET / "textures_master" / file))
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n.outputs["Color"]
    vc, mul, sep, nm = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    vc.layer_name, mul.data_type, mul.blend_type = "dark", "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1
    nt.links.new(image("colour.png", False), mul.inputs[6])
    nt.links.new(vc.outputs["Color"], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    nt.links.new(image("orm.png", True), sep.inputs[0])
    nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    nt.links.new(image("normal.png", True), nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def material(kind):
    if TEX:
        return painted()
    m = bpy.data.materials.get(kind)
    if not m:
        m = bpy.data.materials.new(kind)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*CLAY[kind], 1)
        b.inputs["Roughness"].default_value = {"steel": .38, "black": .55, "green": .6, "rope": .9}[kind]
        b.inputs["Metallic"].default_value = .85 if kind == "steel" else 0
    return m


def lathe(m, prof, up, sides, kind, dark=None, caps=True):
    """Turned about a line along the bore at height `up`; prof: (fwd, radius)."""
    m.tube([P(f, up) for f, _ in prof], [r for _, r in prof], sides, kind, up=(0, 0, 1), caps=caps, dark=dark, turn=.5)


def box(m, rows, kind, bevel=.18):
    """A body along the bore: rows of (fwd, low, high, half width), corners cut by `bevel` of the half width."""
    rings = []
    for f, lo, hi, w in rows:
        c = w * bevel
        rings.append([P(f, lo, w - c), P(f, lo + c, w), P(f, hi - c, w), P(f, hi, w - c), P(f, hi, c - w), P(f, hi - c, -w), P(f, lo + c, -w), P(f, lo, c - w)])
    m.block(rings, kind)


def launcher(level):
    q, m = S["levels"][level], K.Mesh()
    n, near = q["sides"], level == 0
    b, t, r, g = L_["barrel"], L_["bottle"], L_["reel"], L_["grip"]
    rb = b["radius"]
    # barrel with its muzzle ring; the hollow end is a dark disc behind the hook
    f0, f1 = b["from"], b["to"]
    prof = [(f0, rb), (f1 - .012, rb), (f1 - .010, rb + .0015), (f1 - .001, rb + .0015), (f1, rb)] if near else [(f0, rb), (f1, rb + .003)]
    lathe(m, prof, BORE, n, "black")
    if near:
        lathe(m, [(f0 + .118, rb + .001), (f0 + .120, rb + .003), (f0 + .134, rb + .003), (f0 + .136, rb + .001)], BORE, n, "steel")
    # air bottle at the back, screwed in
    a0, a1, ra = t["from"], t["to"], t["radius"]
    lathe(m, [(a0, ra * .45), (a0 + .006, ra * .85), (a0 + .014, ra), (a1 - .008, ra), (a1, ra * .8)] if near else [(a0, ra * .7), (a0 + .012, ra), (a1, ra)], BORE, n, "steel")
    if near:
        lathe(m, [(a0 - .010, .006), (a0 + .002, .006)], BORE, 8, "black")                    # filling valve
    # frame over the grip, down to the reel's bracket
    w = .017
    if level < 2:
        box(m, [(-.048, BORE - .030, BORE + .023, w), (-.040, BORE - .034, BORE + .026, w + .003), (.050, BORE - .034, BORE + .026, w + .003), (.074, BORE - .030, BORE + .022, w)], "green")
    else:
        box(m, [(-.048, BORE - .034, BORE + .024, w + .002), (.074, BORE - .032, BORE + .024, w + .002)], "green")
    # reel under the barrel: two flanges with the rope laid between them
    z0, z1, zc = r["from"], r["to"], r["up"]
    if level < 2:
        for c in (z0, z1 - .008):
            lathe(m, [(c, r["flange"] - .002), (c + .002, r["flange"]), (c + .006, r["flange"]), (c + .008, r["flange"] - .002)] if near else [(c, r["flange"]), (c + .008, r["flange"])], zc, n + (6 if near else 0), "black")
        rr, k = r["rope"], q["turns"]
        a, c = z0 + .008, z1 - .008
        if near:                                                                              # the turns of rope as ridges
            prof, d = [], (c - a) / k
            for i in range(k):
                prof += [(a + d * i + d * .04, rr - R_["radius"] * .75), (a + d * (i + .5), rr)]
            lathe(m, prof + [(c - d * .04, rr - R_["radius"] * .75)], zc, n + 6, "rope", dark=[.45, 1] * k + [.45], caps=False)
        else:
            lathe(m, [(a, rr), (c, rr)], zc, n, "rope", caps=False)
        box(m, [(z0 - .012, zc - .012, BORE - .010, .008), (z0 - .001, zc - .012, BORE - .010, .008)], "green")      # bracket at the back
        box(m, [(z1 + .001, zc - .012, BORE - .012, .008), (z1 + .010, zc - .012, BORE - .012, .008)], "green")      # and in front
        lathe(m, [(z0 - .017, .010), (z1 + .014, .010)], zc, 8 if near else 5, "steel")                               # the axle
    else:
        lathe(m, [(z0, r["flange"] - .002), (z1, r["flange"] - .002)], zc, 7, "rope")
        box(m, [(z0 - .012, zc - .010, BORE, .008), (z0, zc - .010, BORE, .008)], "green")
    # grip, raked as the pistol's
    tan, d0, d1 = math.tan(math.radians(g["rake"])), BORE - .030, -g["down"]
    rows = []
    zs = (d0, .010, -.020, -.055, d1 + .006, d1) if near else (d0, d1)
    for z in zs:
        c = z * tan - .004
        s = 1.06 if z < d1 + .007 else 1.0
        h, wi = g["depth"] / 2 * s, g["width"] / 2 * s
        if near:
            pr = [(h, wi * .45), (h * .6, wi), (-h * .55, wi), (-h, wi * .5), (-h, -wi * .5), (-h * .55, -wi), (h * .6, -wi), (h, -wi * .45)]
            pr = [(x + (.0025 * math.sin(-z * 160) if x > 0 else 0), y) for x, y in pr]          # places for the fingers
        else:
            pr = [(h, wi), (-h, wi), (-h, -wi), (h, -wi)]
        rows.append([P(c + x, z, y) for x, y in pr])
    m.block(rows, "black")
    # trigger and guard
    if level < 2:
        top, lo = BORE - .033, -.008
        gd = [P(.071, top + .006), P(.070, lo + .012), P(.062, lo), P(.036, lo - .002), P(.012, lo + .002)]
        m.tube(gd, 0, 4, "green", up=(1, 0, 0), flat=(.006, .0018), caps=True)
    if near:
        m.tube([P(.044, top + .002), P(.041, top - .010), P(.043, top - .020), P(.048, top - .026)], 0, 4, "steel", up=(1, 0, 0), flat=(.0035, .0028), caps=True)
        # a notch to aim through; the hook's upper prong is the front sight
        for x in (-1, 1):
            m.block([[P(f, z, x * .0075 + y) for z, y in ((BORE + .024, .003), (BORE + .036, .003), (BORE + .036, -.003), (BORE + .024, -.003))] for f in (-.036, -.024)], "black")
        # ring at the end of the grip's back strap: it hangs from the belt by the loop on the frame's rear
        c = P(-.056, BORE + .030)
        m.tube([c + P(.014 * math.cos(TAU * i / 12), .014 * math.sin(TAU * i / 12)) for i in range(12)], .0025, 6, "steel", closed=True, up=(1, 0, 0))
    return m


def hook(level):
    """Origin: ring at the tail. It flies along +fwd. Returns the folded mesh and the points of the open one."""
    q, m, o = S["levels"][level], K.Mesh(), K.Mesh()
    ln, w, hd = H_["prong"], H_["wire"], H_["head"]
    top = ln + .020                                              # the hinges, from the ring
    for x in (m, o):
        lathe(x, [(.004, .005), (.012, .0075), (top - .012, .0075), (top - .006, .0145), (top + .008, .0165), (top + .016, .010), (top + hd * .7, .0055), (top + hd, .0015)] if level == 0 else [(.004, .007), (top, .008), (top + .004, .016), (top + hd, .002)], 0, 8 if level == 0 else q["wire"], "steel")
        if level == 0:                                          # ring for the rope
            x.tube([P(-.006 + .011 * math.cos(TAU * i / 10), 0, .011 * math.sin(TAU * i / 10)) for i in range(10)], .0026, 6, "steel", closed=True, up=(0, 0, 1))
        for i in range(H_["prongs"]):
            a = TAU * i / H_["prongs"]
            side = V((math.sin(a), 0, math.cos(a)))
            turn = math.radians(H_["open"]) if x is o else math.radians(-2.0)
            pts = [(0, .0165), (.030, .0195), (.075, .0195), (ln - .026, .0205), (ln - .012, .0215), (ln, .0195)] if level == 0 else [(0, .0165), (ln - .026, .0205), (ln, .0195)]
            path = []
            for s, h in pts:                                    # s back along the shaft, h out from it, turned about the hinge
                c_, s_ = math.cos(turn), math.sin(turn)
                dh = h - .0165
                path.append(P(top - (s * c_ - dh * s_), 0) + side * (.0165 + s * s_ + dh * c_))
            if x is o:                                          # the claws bend back towards the rope
                b = path[-1] - path[-2]
                path[-1] = path[-2] + (b.normalized() * .25 + V((0, 1, 0)) * 1.0).normalized() * b.length * 2.6
                if level == 0:
                    path[-2] = path[-2] + V((0, 1, 0)) * .004
            rs = [w * 1.25, w * 1.1, w, w, w * .9, w * .35] if level == 0 else [w * 1.3, w * 1.1, w * .5]
            x.tube(path, rs, q["wire"], "steel", up=tuple(side.cross(V((0, 1, 0)))), caps=True)
    return m, o


def piece(sides, n, o):
    m = K.Mesh()
    m.tube([(0, 0, o), (0, 0, -n - o)], R_["radius"] * {8: 1.0, 5: 1.25, 3: 1.7}.get(sides, 1.0),       # thicker far off, or it would vanish
           sides, "rope", up=(1, 0, 0))
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
made = {}
for i in range(3):
    made[f"launcher_lod{i}"] = launcher(i).build(f"launcher_lod{i}", material)
    a, b = hook(i)
    made[f"hook_lod{i}"] = a.build(f"hook_lod{i}", material, ("open", b.v))
for i, n in enumerate((8, 5, 3)):
    made[f"rope_lod{i}"] = piece(n, R_["piece"], .003).build(f"rope_lod{i}", material)
    made[f"short_lod{i}"] = piece(n, R_["short"], .002).build(f"short_lod{i}", material)
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)      # noqa: E731
for n, o in made.items():
    d = o.dimensions
    print(f"PART {n:14s} {tri(o):5d} triangles  {d.x * 1000:.0f} x {d.y * 1000:.0f} x {d.z * 1000:.0f} mm")
TAIL = L_["barrel"]["to"] - H_["prong"] - .020 + .012            # where the hook's ring sits in the loaded launcher: the prongs lie outside the barrel
places = {"hookLoaded": [round(TAIL, 4), BORE, 0], "ropeOut": [round(L_["reel"]["to"] + .012, 4), L_["reel"]["up"] + L_["reel"]["rope"], 0]}
print("PLACES", json.dumps(places))
if os.environ.get("RAW"):
    raw = ASSET / "source" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / "places.json").write_text(json.dumps(places))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(raw / "grapple.glb"), export_format="GLB", export_yup=True, export_morph=True, export_morph_normal=True, export_vertex_color="NAME", export_vertex_color_name="dark",
                              export_materials="EXPORT", export_image_format="NONE", export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(ASSET / "source" / "grapple.blend"), compress=True)

# ------------------------------------------------------------------ pictures
sc = bpy.context.scene
for o in made.values():
    o.hide_render = True
shown = []


def show(name, at=(0, 0, 0), open_=0.0, m=None):
    o = made[name].copy()
    o.data = o.data.copy()
    sc.collection.objects.link(o)
    o.hide_render = False
    o.matrix_world = m or Matrix.Translation(P(*at))
    if o.data.shape_keys:
        o.data.shape_keys.key_blocks["open"].value = open_
    shown.append(o)


def loaded(level=0, dx=0.0):
    show(f"launcher_lod{level}", (0, 0, dx))
    h = places["hookLoaded"]
    show(f"hook_lod{level}", (h[0], h[1], dx))


SHOTS = {
    "side": (loaded, (1.3, -.06, .02), (0, -.07, .015), 95, (1500, 900)), "quarter": (loaded, (.62, -.62, .34), (0, -.08, .015), 75, (1400, 1000)), "back": (loaded, (-.50, .62, .30), (0, -.06, .015), 75, (1400, 1000)),
    "front": (loaded, (.10, -1.2, .12), (0, 0, .02), 100, (900, 900)), "open": (lambda: show("hook_lod0", (0, 0, 0), 1.0), (.42, .30, .26), (0, -.09, 0), 65, (1200, 1000)),
    "levels": (lambda: [loaded(i, .30 - .30 * i) for i in range(3)], (.1, -1.5, 1.0), (0, -.08, 0), 62, (1600, 900)),
}
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 32
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .65, .70, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .9
sc.world = w
for e, rx, rz in ((3.6, 48, 35), (2.0, 65, -120)):
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.angle, s.rotation_euler = e, .1, (math.radians(rx), 0, math.radians(rz))
    sc.collection.objects.link(s)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.clip_start = .01
sc.collection.objects.link(cam)
sc.camera = cam
for name, (setup, at, to, lens, size) in SHOTS.items():
    if os.environ.get("NO_RENDER") or (WANT and name not in WANT):
        continue
    setup()
    cam.location, cam.data.lens = at, lens
    cam.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(ASSET / "renders" / f"{TAG}_{name}.png")
    bpy.ops.render.render(write_still=True)
    for o in shown:
        bpy.data.objects.remove(o)
    shown.clear()
print("GRAPPLE DONE")
