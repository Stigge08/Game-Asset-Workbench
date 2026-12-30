"""The canopy after he has let it go: the cloth falls in a simulation and is kept as places of a grid for some moments of the fall.
blender -b --factory-startup --python scripts/ground.py -- <asset dir>      -> source/ground_fall.npz (build.py makes the meshes from it)
Points are (fwd, up, left) from the ground under the place where the risers were."""
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np

ASSET = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
sys.path.insert(0, str(ASSET / "scripts"))
import canopy  # noqa: E402

spec = json.loads((ASSET / "equipment.json").read_text())
G, FPS = spec["ground"] | json.loads(os.environ.get("SET", "{}")), 30
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, G["frames"]
U, V = G["grid"]
wing = canopy.Canopy(spec["canopy"], {"brake": (1, 1)})
P = np.array([[wing.at(i / U * 2 - 1, k / V, True) + [0, G["foot"], 0] for k in range(V + 1)] for i in range(U + 1)])
to_b = lambda p: np.stack([p[..., 2], -p[..., 0], p[..., 1]], -1)              # noqa: E731   (left, back, up)
from_b = lambda p: np.stack([-p[..., 1], p[..., 2], p[..., 0]], -1)            # noqa: E731

me = bpy.data.meshes.new("cloth")
idx = lambda i, k: i * (V + 1) + k                                            # noqa: E731
me.from_pydata(to_b(P).reshape(-1, 3).tolist(), [], [[idx(i, k), idx(i + 1, k), idx(i + 1, k + 1), idx(i, k + 1)] for i in range(U) for k in range(V)])
o = bpy.data.objects.new("cloth", me)
sc.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=60)
bpy.context.object.modifiers.new("c", "COLLISION")
q = bpy.context.object.collision
q.thickness_outer, q.cloth_friction = 0.02, 40
c = o.modifiers.new("Cloth", "CLOTH")
s, k = c.settings, c.collision_settings
s.quality, s.mass, s.air_damping = 6, G["mass"], G["air"]
s.tension_stiffness, s.compression_stiffness = 12, G["squeeze"]
s.shear_stiffness, s.bending_stiffness = 1.5, G["bend"]
s.tension_damping = s.compression_damping = 3
k.use_collision, k.distance_min, k.collision_quality = True, 0.015, 3
k.use_self_collision, k.self_distance_min, k.self_friction = True, 0.02, 8
c.point_cache.frame_start, c.point_cache.frame_end = 1, G["frames"]


def field(kind, at, strength, **kw):
    bpy.ops.object.effector_add(type=kind, location=at)
    f = bpy.context.object
    f.field.strength = strength
    for a, b in kw.items():
        setattr(f.field, a, b)
    return f


rng = np.random.default_rng(4)
wind = field("WIND", (0, 0, 3), G["wind"])
wind.rotation_euler = (math.radians(-90), 0, math.radians(G["turn"]))                # blows to the back
gust = field("TURBULENCE", (0, 1, 2), G["gusts"], size=1.4, noise=1.0, seed=int(G["seed"]))
pull = field("FORCE", (G["aside"], 2, 0.4), -G["gather"], shape="LINE", falloff_power=0)  # the lines, slack but still tied together, draw both ends in
pull.rotation_euler = (math.radians(90), 0, 0)
out, t0 = [], time.time()
for f in range(1, G["frames"] + 1):
    if f == G["calm"]:
        pull.field.strength = wind.field.strength = gust.field.strength = 0
        s.air_damping = 0.3
    sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = np.empty(len(me.vertices) * 3, np.float32)
    e.data.vertices.foreach_get("co", a)
    out.append(from_b(a.reshape(-1, 3)))
    if f % 15 == 1:
        p = out[-1]
        print("SIM", f, "up %.2f..%.2f fwd %.2f..%.2f left %.2f..%.2f" % (p[:, 1].min(), p[:, 1].max(), p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max()), "%.0f s" % (time.time() - t0), flush=True)
np.savez_compressed(ASSET / "source" / "ground_fall.npz", p=np.array(out).reshape(len(out), U + 1, V + 1, 3))

# a quick look at five moments, side by side
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light, sc.display.shading.show_cavity, sc.display.shading.show_shadows = "STUDIO", True, True
sc.display.shading.single_color = (.35, .4, .25)
sc.display.shading.color_type = "SINGLE"
cam = sc.camera = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.location, cam.data.lens = (7.5, -8.5, 5.2), 34
from mathutils import Vector  # noqa: E402
cam.rotation_euler = (Vector((0, 1.5, 1.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x = sc.render.resolution_y = 700
for f, eye in ((22, 0), (42, 0), (G["frames"], 0), (G["frames"], 1)):
    if eye:
        cam.location = (0, 0.8, 11)
        cam.rotation_euler = (0, 0, 0)
    me2 = bpy.data.meshes.new("x")
    me2.from_pydata(to_b(out[f - 1]).tolist(), [], [list(p.vertices) for p in me.polygons])
    me2.polygons.foreach_set("use_smooth", [True] * len(me2.polygons))
    b = bpy.data.objects.new("x", me2)
    sc.collection.objects.link(b)
    o.hide_render = True
    sc.frame_set(1)
    sc.render.filepath = str(ASSET / "renders" / f"04_sim{os.environ.get('N', '')}_{f:03d}{eye}.png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(b)
