"""Shared set-up for the weapon stages: paths, spec, model build and review renders."""
import importlib.util
import json
import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit  # noqa: E402

ASSET = HERE.parents[1] / os.environ["WEAPON"]
NAME = ASSET.name
VARIANT = os.environ.get("VARIANT", "")                 # another state of the same asset, such as "wreck": its own sources and renders
SOURCE, RENDERS, EXPORT = ASSET / "source" / VARIANT, ASSET / "renders" / VARIANT, ASSET / "export"
MAPS = SOURCE / "maps"
for d in (SOURCE, RENDERS, EXPORT, MAPS):
    d.mkdir(parents=True, exist_ok=True)
spec = json.loads(next(p for p in (ASSET / "weapon.json", ASSET / "emplacement.json") if p.exists()).read_text())


def merge(a, b):
    """b over a: objects are merged key by key, everything else is replaced."""
    return {**a, **{k: merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v for k, v in b.items()}}


spec = merge(spec, spec.get("variants", {}).get(VARIANT, {}))


def build(hi):
    """A fresh scene with the weapon built from its model.py."""
    ms = importlib.util.spec_from_file_location("model", ASSET / "model.py")
    model = importlib.util.module_from_spec(ms)
    ms.loader.exec_module(model)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k = kit.Kit(hi)
    k.variant = VARIANT
    for key, m in spec["materials"].items():
        k.material(key, m["colour"], m["rough"], m["metal"])
    for n, d in spec["nodes"].items():
        k.node(n, d["at"], d.get("fwd", (1, 0, 0)), d.get("up", (0, 1, 0)))
    model.build(k)
    k.finish()
    bpy.context.view_layer.update()
    return k


def bounds(objects=None):
    v = [o.matrix_world @ x.co for o in (objects or [o for o in bpy.data.objects if o.type == "MESH"]) for x in o.data.vertices]
    ax = {"fwd_m": [-p.y for p in v], "up_m": [p.z for p in v], "left_m": [p.x for p in v]}
    return {k: [round(min(a), 3), round(max(a), 3)] for k, a in ax.items()}


def look(o, pos, at, up=Vector((0, 0, 1))):
    d = (pos - at).normalized()
    x = up.cross(d).normalized()
    o.matrix_world = Matrix.Translation(pos) @ Matrix((x, d.cross(x), d)).transposed().to_4x4()


def render(stage):
    """Review renders to renders/<stage>_<view>.png. env VIEWS, NO_RENDER, ENGINE=CYCLES."""
    if os.environ.get("NO_RENDER"):
        return
    sc = bpy.context.scene
    if os.environ.get("ENGINE") == "CYCLES":        # slower, with the shaded edge rounding; processor only
        sc.render.engine, sc.cycles.device = "CYCLES", "CPU"
        sc.cycles.samples, sc.cycles.use_denoising = 32, True
    else:
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = 48
        sc.eevee.use_raytracing = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = spec.get("exposure", 0.0)
    w = sc.world = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.31, 0.33, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    b = bounds()
    C = Vector((sum(b["left_m"]) / 2, -sum(b["fwd_m"]) / 2, sum(b["up_m"]) / 2))
    L = b["fwd_m"][1] - b["fwd_m"][0]
    F = max(L, 1.95 * (b["up_m"][1] - b["up_m"][0]))                        # frame width: a short, tall weapon needs more
    rig = []
    for n, d, e, s in (("key", (-0.9, -0.7, 1.5), 22, 0.7), ("fill", (-1.4, 0.9, 0.3), 7, 1.2), ("rim", (1.1, 0.4, 1.3), 24, 0.5),
                       ("low", (-0.3, -1.2, -0.8), 5, 1.0)):
        li = bpy.data.objects.new(n, bpy.data.lights.new(n, "AREA"))
        li.data.energy, li.data.size = e * L * L, s * L
        sc.collection.objects.link(li)
        rig.append((li, Vector(d)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_start = 0.01
    want = os.environ.get("VIEWS", "").split(",") if os.environ.get("VIEWS") else None
    # view: direction from the weapon to the camera (left, back, up), frame width m, centre (f, u, l) mm or None, lens or ortho
    views = {"ref": ((-1, -0.62, 0.42), F * 1.02, None, 70), "right": ((-1, 0, 0), F * 1.15 if F > L else L * 1.06, None, 0),
             "left": ((1, 0, 0), F * 1.15 if F > L else L * 1.06, None, 0), "top": ((0, 0, 1), L * 1.06, None, 0),
             "left34": ((1, -0.6, 0.4), F * 1.02, None, 70)}
    for n, v in spec.get("views", {}).items():
        views[n] = (v["dir"], v["width"], v["at"], v.get("lens", 70))
    for n, (d, width, at, lens) in views.items():
        if want and n not in want:
            continue
        d = Vector(d).normalized()
        t = kit.P(*at) if at else C
        up = Vector((1, 0, 0)) if abs(d.z) > 0.95 else Vector((0, 0, 1))
        sc.render.resolution_x, sc.render.resolution_y = (1800, 860) if n in ("right", "left", "top") else (1600, 1000)
        if lens:
            cam.data.type, cam.data.lens = "PERSP", lens
            look(cam, t + d * width * lens / 36, t, up)
        else:
            cam.data.type, cam.data.ortho_scale = "ORTHO", width
            look(cam, t + d * 3, t, up)
        m = -1 if d.x > 0.1 else 1                   # the lights stay on the camera's side
        for li, p in rig:
            look(li, C + Vector((p.x * m, p.y, p.z)) * L, C)
        sc.render.filepath = str(RENDERS / f"{stage}_{n}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[{stage}] rendered", n, flush=True)
