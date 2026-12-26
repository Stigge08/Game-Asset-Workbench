"""Wreck views: `on` = settled with every part attached, `off` = loose parts thrown about.

blender -b source/<name>.blend --python wreck_render.py -- <asset dir> <tag> <on|off> <view,view>
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
import vehicle_lib as VL  # noqa: E402
import wreck_settle as WS  # noqa: E402

asset, tag, state, names = sys.argv[sys.argv.index("--") + 1:][:4]
SPEC = VL.load_spec(Path(asset).resolve())
WR = SPEC["wreck"]
VIEWS = WR["views"]                                                                    # name: [kind, target, direction, distance or ortho width]
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH")
me = mesh.data
bones = [g.name for g in mesh.vertex_groups]
grp = np.array([v.groups[0].group for v in me.vertices])
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
fwd = np.stack([-co[:, 1], co[:, 2], co[:, 0]], 1)
loose = WR["loose"] if state == "off" else {}
idx = {b: grp == bones.index(b) for b in bones}
body = np.ones(len(co), bool)
for b in WR.get("hang", []):                                                           # rests on the ground but carries nothing
    body &= ~idx[b]
for b in loose:
    for c in [b, *WR.get("carries", {}).get(b, [])]:                                     # what hangs on a loose part goes with it
        body &= ~idx[c]
drop, pitch, roll = WS.settle(fwd[body], WR["com"])
print(f"[settle {state}] drop {-drop:.3f} pitch {math.degrees(pitch):.2f} roll {math.degrees(roll):.2f}", flush=True)
if state == "off" and "stands" in WR:                                                                      # ground clearance of what still hangs together
    stands = np.any([idx[b] for b in WR["stands"]], axis=0)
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
# thrown parts lie flat on their thin side. lie: (fwd, left), heading, lean in degrees, face up or down, outer face at rest (Blender axes)
for b in loose:
    (f, l), yaw, lean, side, outer, *up = WR["lie"][b]                                  # a sixth value: that direction points up instead of the thin side
    pts = co[np.any([idx[c] for c in [b, *WR.get("carries", {}).get(b, [])]], axis=0)]
    mid = Vector(((pts.max(0) + pts.min(0)) / 2).tolist())
    thin = Vector(np.linalg.svd(pts - pts.mean(0), full_matrices=False)[2][2].tolist())
    if thin.dot(Vector(outer)) < 0:
        thin = -thin
    if up:
        thin = Vector(up[0]).normalized()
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
