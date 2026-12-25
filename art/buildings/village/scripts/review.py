"""Review pictures of the finished blocks, put together as house walls with the baked surfaces.

    VIEWS=front,close,hole,inside OUT=<folder> [STAGES=<character stages> CHARACTER=<name>] blender -b --factory-startup --python art/buildings/village/scripts/review.py

STAGES adds the soldier for scale. The surface mixing here is what the game's one material should do.
"""
import importlib, math, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
from mathutils import Matrix, Vector
import blocks as K, finished as F
sc = bpy.context.scene; MAN = "STAGES" in os.environ
if MAN:
    sys.path.insert(0, os.environ["STAGES"]); import common as C
    G = importlib.import_module("08i_getup"); C.load_stage("08i_getup"); rig = bpy.data.objects["rig"]; G.WA.setup(rig); sc = bpy.context.scene
    for o in [o for o in bpy.data.objects if ":" in o.name]:
        bpy.data.objects.remove(o)
    props = G.D.Props(rig); props.place(None, 0); base = [o for o in bpy.data.objects if o.type == "MESH"]
else:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
SRC = F.HERE / "surfaces"


def man(clip, f, at, turn):
    if not MAN:
        return
    class Pair: meta = {"pairedWith": "rifle_generic"}
    a = bpy.data.actions[clip]; G.A.play(rig, a, a.slots[0]); sc.frame_set(f); props.place_08d(Pair, f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for o in [o for o in base if not o.hide_render and o.visible_get()]:
        g = bpy.data.objects.new("man", bpy.data.meshes.new_from_object(o.evaluated_get(dg))); g.matrix_world = m @ o.matrix_world; sc.collection.objects.link(g)


def material(key, layer, tint=(1, 1, 1), over=None, need=1.0, paint=None):
    """One surface; `over` shows through where the wear in the vertex colour and the world noise allow it."""
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; N = t.nodes.new; L = t.links.new
    def math_(op, a, c, d=None):
        n = N("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, c, d)):
            if v is not None:
                L(v, n.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]
    def mix(f, a, c):
        n = N("ShaderNodeMix"); n.data_type = "RGBA"
        for i, v in ((0, f), (6, a), (7, c)):
            L(v, n.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[i], "default_value", v if i == 0 else (*v, 1))
        return n.outputs[2]
    def tex(name, f, colour=False):
        n = N("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(SRC / name / "source" / f"{f}.png"), check_existing=True); n.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"; return n.outputs[0]
    vc = N("ShaderNodeVertexColor"); vc.layer_name = "Color"; sp = N("ShaderNodeSeparateColor"); L(vc.outputs[0], sp.inputs[0]); ao, room, wear = sp.outputs[0], sp.outputs[1], sp.outputs[2]; streak = math_("SUBTRACT", 1.0, vc.outputs[1])
    def layer_(name, tn):
        c = N("ShaderNodeMix"); c.data_type = "RGBA"; c.blend_type = "MULTIPLY"; c.inputs[0].default_value = 1; L(tex(name, "albedo", True), c.inputs[6]); c.inputs[7].default_value = (*tn, 1); return c.outputs[2], tex(name, "normal"), tex(name, "roughness"), tex(name, "ao")
    c, n, r, a = layer_(layer, tint)
    geo = N("ShaderNodeNewGeometry"); no = N("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.3; no.inputs["Detail"].default_value = 7; no.inputs["Roughness"].default_value = .62; L(geo.outputs["Position"], no.inputs["Vector"])
    if paint:                                              # flakes off along the grain
        g = tex(layer, "height"); k = math_("MULTIPLY_ADD", g, .55, math_("MULTIPLY", no.outputs[0], .9)); f = N("ShaderNodeMapRange"); f.inputs[1].default_value = .86; f.inputs[2].default_value = .90; L(k, f.inputs[0]); fade = N("ShaderNodeMix"); fade.data_type = "RGBA"; fade.blend_type = "MULTIPLY"; fade.inputs[0].default_value = .5; fade.inputs[6].default_value = (*paint, 1); L(no.outputs[1], fade.inputs[7]); c = mix(f.outputs[0], fade.outputs[2], c)
    if over:
        c2, n2, r2, a2 = layer_(*over); k = math_("ADD", math_("MULTIPLY", wear, .75), no.outputs[0]); f = N("ShaderNodeMapRange"); f.inputs[1].default_value = need; f.inputs[2].default_value = need + .02; L(k, f.inputs[0]); f = f.outputs[0]
        edge = N("ShaderNodeMapRange"); edge.inputs[1].default_value = need - .05; edge.inputs[2].default_value = need; L(k, edge.inputs[0])
        c = mix(math_("MULTIPLY", edge.outputs[0], .45), c, tuple(v * .5 for v in tint)); c, n, r, a = mix(f, c, c2), mix(f, n, n2), mix(f, r, r2), mix(f, a, a2)
    def ramp(v, lo, hi, a=0.0, e=1.0):
        q = N("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"
        for i, x in enumerate((lo, hi, a, e)):
            q.inputs[i + 1].default_value = x
        L(v, q.inputs[0]); return q.outputs[0]
    def noise(scale, detail=4):
        q = N("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = 1; q.inputs["Detail"].default_value = detail; vm = N("ShaderNodeVectorMath"); vm.operation = "MULTIPLY"; vm.inputs[1].default_value = scale; L(geo.outputs["Position"], vm.inputs[0]); L(vm.outputs[0], q.inputs["Vector"]); return q.outputs[0]
    z = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], z.inputs[0]); out = math_("SUBTRACT", 1.0, room); h = math_("SUBTRACT", z.outputs[2], math_("MULTIPLY", math_("SUBTRACT", no.outputs[0], .5), 1.3))
    big = noise((.55, .55, .55), 3); c = mix(math_("MULTIPLY", ramp(big, .35, .65), .9), c, mix(1.0, c, c)); v = N("ShaderNodeMix"); v.data_type = "RGBA"; v.blend_type = "MULTIPLY"; v.inputs[0].default_value = 1; L(c, v.inputs[6]); L(mix(ramp(big, .32, .68), (.74, .72, .70), (1.08, 1.06, 1.02)), v.inputs[7]); c = v.outputs[2]      # large patches, so the 3 m tile does not show
    run = math_("MULTIPLY", out, ramp(math_("ADD", noise((12, 12, .30)), math_("MULTIPLY", streak, .30)), .74, .92)); v = N("ShaderNodeMix"); v.data_type = "RGBA"; v.blend_type = "MULTIPLY"; L(math_("MULTIPLY", run, .8), v.inputs[0]); L(c, v.inputs[6]); v.inputs[7].default_value = (.62, .59, .52, 1); c = v.outputs[2]
    wet = math_("MULTIPLY", ramp(h, .85, .05), math_("MULTIPLY_ADD", out, .7, .3)); v = N("ShaderNodeMix"); v.data_type = "RGBA"; v.blend_type = "MULTIPLY"; L(wet, v.inputs[0]); L(c, v.inputs[6]); v.inputs[7].default_value = (.56, .53, .46, 1); c = v.outputs[2]
    moss = math_("MULTIPLY", math_("MULTIPLY", ramp(h, .75, .15), out), ramp(math_("SUBTRACT", noise((5, 5, 5)), math_("MULTIPLY", a, .22)), .30, .42)); c = mix(math_("MULTIPLY", moss, .5), c, (.075, .088, .036)); c = mix(math_("MULTIPLY", ramp(h, .25, -.20), math_("MULTIPLY", out, .6)), c, (.105, .092, .068))
    dirt = N("ShaderNodeMix"); dirt.data_type = "RGBA"; dirt.blend_type = "MULTIPLY"; dirt.inputs[0].default_value = 1; L(c, dirt.inputs[6]); shade = math_("MULTIPLY", a, math_("MULTIPLY_ADD", ao, .75, .25)); L(shade, dirt.inputs[7])
    L(dirt.outputs[2], b.inputs["Base Color"]); L(r, b.inputs["Roughness"]); nm = N("ShaderNodeNormalMap"); nm.uv_map = "UVMap"; L(n, nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"]); return m


def plain(key, colour, rough):
    m = bpy.data.materials.get(key) or bpy.data.materials.new(key); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*colour, 1), rough
    return m


def glass():
    if "glass" in bpy.data.materials:
        return bpy.data.materials["glass"]
    m = plain("glass", (.010, .013, .014), .04); t = m.node_tree; N = t.nodes.new; b = t.nodes["Principled BSDF"]; n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.5; n.inputs["Detail"].default_value = 6; g = N("ShaderNodeNewGeometry"); t.links.new(g.outputs["Position"], n.inputs["Vector"])
    for name, lo, hi in (("Base Color", (.006, .009, .010, 1), (.024, .024, .021, 1)), ("Roughness", (.03,) * 3 + (1,), (.30,) * 3 + (1,))):
        r = N("ShaderNodeValToRGB"); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .42, .75; r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lo, hi; t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs[name])
    return m


LOOKS = {"stone": dict(outer=("stone", (1.75, 1.76, 1.80)), paint=(.045, .105, .078)), "plaster": dict(outer=("plaster", (1.38, 1.30, 1.12), ("stone", (1.75, 1.74, 1.74)), .75), paint=(.20, .042, .030)), "boards": dict(outer=("boards", (1.45, 1.36, 1.24)), paint=(.13, .145, .15))}


def dress(me, look):
    q = LOOKS[look]; me = me.copy(); wood = look == "boards"
    slots = [material(f"outer_{look}", *q["outer"]), material("inner", "plaster", (1.25, 1.24, 1.18), ("core", (.9, .9, .9)), .98), material("wood", "boards", (.58, .47, .38)), material(f"paint_{look}", "boards", (1.4, 1.3, 1.2), paint=q["paint"]),
             material("splinter" if wood else "core", "boards" if wood else "core", (1.3, 1.1, .85) if wood else (.8, .77, .72)), material("cut_stone", "stone", (1.75, 1.76, 1.78)), glass(), plain("iron", (.026, .021, .019), .7), material("slab", "plaster", (.62, .64, .67)), material("plank", "boards", (1.12, 1.0, .86)), material("board", "boards", (1.0, .92, .82)), material("cover", "shingle" if wood else "slate", (1.15, 1.10, 1.02) if wood else (.84, .92, .93))]
    s = [int(v.value) for v in me.attributes["_SURFACE"].data]
    for m in slots:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", s); return me


BLOCKS = F.build(); GREY = K.build(("band", "base", "base_corner", "floor", "wall", "window", "corner")); made = {}


def put(name, state, look, at, turn=0):
    key = (name, state, look)
    if key not in made:
        made[key] = dress(BLOCKS[f"{name}_{state}"], look)
    o = bpy.data.objects.new(name, made[key]); o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z"); sc.collection.objects.link(o)


def grey(name, at, turn=0, surf="beam"):
    """Blocks that are not finished yet: grey shapes with a surface, so the picture reads as a house."""
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z"); me = GREY[name, "whole"]; M = F.Mesh(9); c = [v.co for v in me.vertices]; lo = [min(v[i] for v in c) for i in range(3)]; hi = [max(v[i] for v in c) for i in range(3)]
    if surf == "beam":
        M.piece((lo[0], lo[1] - .015, lo[2]), (hi[0], hi[1] + .015, hi[2]), F.WOOD, 0, None, .003)
    else:
        for p in me.polygons:
            M.flat([M.vert(me.vertices[i].co, .5) for i in p.vertices], F.OUTER)
    o = bpy.data.objects.new(name, dress(M.build(name), "stone")); o.matrix_world = m; sc.collection.objects.link(o)


def bay(look, x, front, side="wall"):
    """A house corner 2 squares wide and 1 deep."""
    n = len(front)
    for i, (b, s) in enumerate(front):
        put(b, s, look, (x + 1.5 + 3 * i, 0, 0)); grey("band", (x + 1.5 + 3 * i, 0, K.CLEAR)); grey("base", (x + 1.5 + 3 * i, 0, 0), 0, "stone")
    for i in range(n + 1):
        put("corner", "damaged" if front[-1][1] == "damaged" and i == n else "whole", look, (x + 3 * i, 0, 0), 90 if i == n else 0); grey("base_corner", (x + 3 * i, 0, 0), 0, "stone")
    for c in ("trim" if look == "boards" else "quoin",):
        put(c, "whole", look, (x, 0, 0)); put(c, "damaged" if front[-1][1] == "damaged" else "whole", look, (x + 3 * n, 0, 0), 90)
    for xx, t in ((x, -90), (x + 3 * n, 90)):
        put(side, "whole", look, (xx, 1.5, 0), t); grey("band", (xx, 1.5, K.CLEAR), t); put("corner", "whole", look, (xx, 3, 0)); grey("base", (xx, 1.5, 0), t, "stone")
    for i in range(1, n):
        put("corner", "whole", look, (x + 3 * i, 3, 0), 180)
    for i in range(n):
        grey("floor", (x + 1.5 + 3 * i, 1.5, 0), 0, "floor"); put("wall", "whole", look, (x + 1.5 + 3 * i, 3, 0), 180); grey("band", (x + 1.5 + 3 * i, 3, K.CLEAR), 180)
        if front[-1][1] != "damaged":
            grey("floor", (x + 1.5 + 3 * i, 1.5, K.HEIGHT), 0, "floor")


bay("stone", 0, [("wall", "whole"), ("window", "whole")]); bay("plaster", 8, [("window", "whole"), ("wall", "whole")]); bay("boards", 16, [("wall", "whole"), ("window", "whole")])
BROKEN = "broken" in os.environ.get("VIEWS", "") or any(v in os.environ.get("VIEWS", "") for v in ("hole", "corner", "timber"))
if BROKEN:
    bay("stone", 0 + 26, [("window", "damaged"), ("wall", "damaged")]); bay("plaster", 8 + 26, [("wall", "damaged"), ("window", "damaged")]); bay("boards", 16 + 26, [("window", "damaged"), ("wall", "damaged")])
man("ready_medium", 0, (7.0, -1.1, -.12), 15)
if BROKEN:
    man("crouch_idle", 0, (33.0, -1.3, -.12), 175); man("ready_medium", 0, (37.3, 1.7, 0), -25)
if MAN:
    for o in base:
        o.hide_render = True
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.lower().startswith(("floor.", "ground", "plane")) and o.name != "floor":
            o.hide_render = True
bpy.ops.mesh.primitive_plane_add(size=400, location=(20, 0, -.12)); bpy.context.object.data.materials.append(plain("earth", (.10, .088, .062), 1))
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy, sun.data.angle, sun.data.color = 3.2, .01, (1, .92, .80); sun.rotation_euler = (math.radians(48), 0, math.radians(-38)); sc.collection.objects.link(sun)
w = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value, bg.inputs[1].default_value = (.50, .62, .80, 1), .7; sc.world = w
lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA")); lamp.data.energy, lamp.data.size, lamp.location, lamp.rotation_euler = 60, 2, (2.2, 2.2, 2.6), (math.radians(35), 0, 0); sc.collection.objects.link(lamp)      # only for the picture of the room
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
VIEW = {"front": ((11, -15.5, 2.0), (11, 0, 1.5), 24), "broken": ((37, -15.5, 2.0), (37, 0, 1.5), 24), "close": ((10.6, -2.6, 1.65), (9.35, 0, 1.55), 28), "stone": ((4.0, -2.7, 1.6), (5.2, 0, 1.5), 26), "hole": ((34.6, -2.6, 1.6), (35.7, 0, 1.45), 24), "corner": ((42.0, -3.4, 1.7), (39.7, .2, 1.5), 26), "timber": ((48.9, -3.2, 1.6), (46.2, 0, 1.45), 22), "inside": ((3.1, 2.6, 1.65), (4.7, 0, 1.4), 20), "base": ((9.6, -2.2, 1.2), (8.2, 0, .75), 26), "wood": ((20.6, -3.4, 1.6), (22.0, 0, 1.4), 24)}
EEVEE = os.environ.get("ENGINE", "eevee") == "eevee"; sc.eevee.taa_render_samples = 32; sc.eevee.use_raytracing = True
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices:
    d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = int(os.environ.get("SPP", 40)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", -1.35
sc.render.engine = "BLENDER_EEVEE" if EEVEE else "CYCLES"
sc.render.use_compositing = False; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, int(os.environ.get("PCT", 100)); sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
for v in os.environ.get("VIEWS", "front,close,stone,base,wood,inside").split(","):
    p, t, lens = VIEW[v]; lamp.hide_render = v != "inside"; cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; wide = v in ("front", "broken"); sc.render.resolution_y = 560 if wide else 900
    sc.render.filepath = str(Path(os.environ["OUT"]) / f"finished_{v}.jpg"); bpy.ops.render.render(write_still=True)
