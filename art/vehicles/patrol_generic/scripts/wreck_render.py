"""Wreck views: `on` = settled with every part attached, `off` = loose parts thrown about.

blender -b source/<name>.blend --python wreck_render.py -- <asset dir> <tag> <on|off> <view,view>
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import vehicle_lib as VL  # noqa: E402
import wreck_settle as WS  # noqa: E402

asset, tag, state, names = sys.argv[sys.argv.index("--") + 1:][:4]
SPEC = VL.load_spec(Path(asset).resolve())
VIEWS = {
    "hero": ("persp", (0.2, 0.75, 0), (1.0, 0.24, -0.95), 9.0), "hero_l": ("persp", (0.1, 0.75, 0), (1.0, 0.24, 0.95), 9.0),
    "rear34": ("persp", (-0.1, 0.8, 0), (-1.0, 0.32, 0.95), 9.0), "rear_r": ("persp", (-0.1, 0.8, 0), (-1.0, 0.32, -0.95), 9.0), "top": ("persp", (0, 0.7, 0), (0.25, 1.0, -0.3), 10.5),
    "right": ("ortho", (0, 1.2, 0), (0, 0, -1), 6.4), "left": ("ortho", (0, 1.2, 0), (0, 0, 1), 6.4), "front": ("ortho", (0, 1.2, 0), (1, 0, 0), 5.2),
    "blast": ("persp", (1.7, 0.7, -0.7), (0.75, 0.30, -0.9), 3.4), "cab": ("persp", (-0.1, 0.95, 0.2), (0.25, 0.35, 1.0), 3.0), "parts": ("persp", (0.3, 0.2, 2.6), (0.35, 0.65, 1.0), 5.2),
    "low": ("persp", (0.4, 0.35, -0.2), (0.75, 0.035, -1.0), 7.6), "engine": ("persp", (1.6, 1.0, 0), (0.75, 0.85, -0.35), 3.2),
    "rim": ("persp", (1.65, 0.35, 0.95), (0.45, 0.10, 1.0), 2.4), "roof": ("persp", (-0.4, 1.8, 0), (-0.7, 0.75, -0.6), 3.6),
}
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH")
me = mesh.data
bones = [g.name for g in mesh.vertex_groups]
grp = np.array([v.groups[0].group for v in me.vertices])
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
fwd = np.stack([-co[:, 1], co[:, 2], co[:, 0]], 1)
loose = SPEC["wreck"]["loose"] if state == "off" else {}
idx = {b: grp == bones.index(b) for b in bones}
body = np.ones(len(co), bool)
for b in loose:
    body &= ~idx[b]
drop, pitch, roll = WS.settle(fwd[body])
print(f"[settle {state}] drop {-drop:.3f} pitch {math.degrees(pitch):.2f} roll {math.degrees(roll):.2f}", flush=True)
if state == "off":                                                                      # ground clearance of what still hangs together
    stands = idx["wheel_fl"] | idx["wheel_rr"] | idx["arm_lower_fr"]
    hull = fwd[body & ~stands] @ WS.rot(pitch, roll).T
    hull[:, 1] -= drop
    low = hull[hull[:, 1].argmin()]
    print(f"[clearance] flat or evenly sloped: lowest {low[1] * 100:.1f} cm at fwd {low[0]:.2f} left {low[2]:.2f}", flush=True)
    for radius in (60, 30, 15):                                                         # crest under the middle, ground falling away towards the wheels
        g = -(hull[:, 0] ** 2) / (2 * radius) + 1.65 ** 2 / (2 * radius)
        h = hull[:, 1] - g
        i = h.argmin()
        print(f"[clearance] crest of radius {radius} m: {h[i] * 100:.1f} cm at fwd {hull[i][0]:.2f} left {hull[i][2]:.2f}", flush=True)
C = np.array([[0, 0, 1], [-1, 0, 0], [0, 1, 0]])                                        # (fwd, up, left) to Blender
M = Matrix((C @ WS.rot(pitch, roll) @ C.T).tolist()).to_4x4()
M = Matrix.Translation((0, 0, -drop)) @ M
rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}


def place(name, m):
    """Move a bone by m from its rest place; children follow."""
    pb = arm.pose.bones[name]
    pb.matrix = m @ rest[name]
    bpy.context.view_layer.update()


place("root", M)
# thrown parts lie flat on their thin side: (fwd, left), heading, lean in degrees, face up or down
LIE = {"hood": ((3.3, -2.0), 25, 4, 1), "door_fl": ((0.9, 2.7), 20, 3, 1), "door_fr": ((0.1, -2.7), -35, 3, -1), "door_rl": ((-1.5, 2.5), 70, 2, -1), "door_rr": ((-2.3, -2.4), 15, 4, 1),
       "wheel_fr": ((2.0, -2.6), 0, 5, 1), "wheel_rl": ((-2.7, 2.0), 40, 3, -1)}
OUT = {"hood": (0, 0, 1), "door_fl": (1, 0, 0), "door_fr": (-1, 0, 0), "door_rl": (1, 0, 0), "door_rr": (-1, 0, 0), "wheel_fr": (-1, 0, 0), "wheel_rl": (1, 0, 0)}     # outer face at rest
for b in loose:
    (f, l), yaw, lean, side = LIE[b]
    pts = co[idx[b]]
    mid = Vector(((pts.max(0) + pts.min(0)) / 2).tolist())
    thin = Vector(np.linalg.svd(pts - pts.mean(0), full_matrices=False)[2][2].tolist())
    if thin.dot(Vector(OUT[b])) < 0:
        thin = -thin
    R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(lean), 4, "X") @ (thin * side).rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()
    z = min((R.to_3x3() @ (Vector(p) - mid)).z for p in pts.tolist())
    place(b, Matrix.Translation(VL.W(f, -z, l)) @ R @ Matrix.Translation(-mid))
if "ship" in sys.argv:                                                                 # look at the textures at the size that ships
    for im in bpy.data.images:
        if im.size[0] > 1024:
            im.scale(1024, 1024)
v = VL.Vehicle.__new__(VL.Vehicle)
v.renders = Path(asset).resolve() / "renders"
v.renders.mkdir(exist_ok=True)
v.render_views(f"{tag}_{state}", {n: VIEWS[n] for n in names.split(",")}, size=(1400, 875), hood=False)
