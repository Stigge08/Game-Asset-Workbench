"""Does a front tyre touch anything through steering and suspension travel? Tests the real meshes.

blender -b source/<name>_blockout.blend --python scripts/clearance.py -- <asset dir>
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

asset = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
spec, kin = json.loads((asset / "vehicle.json").read_text()), json.loads((asset / "source" / "kinematics.json").read_text())
o = bpy.data.objects[spec["name"]]
me, names = o.data, [g.name for g in o.vertex_groups]
bone = [names[v.groups[0].group] for v in me.vertices]
co = [v.co.copy() for v in me.vertices]
arm = bpy.data.objects[f"{spec['name']}_rig"].data.bones
HB, R, K = spec["dimensions"]["wheelbase"] / 2, spec["wheel"]["radius"], spec["suspension"]["kingpinLeft"]
rubber = spec["colours"]["rubber"]
col = me.color_attributes["Color"].data
tyre, body, arms = [], [], {"arm_lower_fl": [], "arm_upper_fl": []}
for p in me.polygons:
    b, v = bone[p.vertices[0]], list(p.vertices)
    if b == "wheel_fl" and abs(col[p.loop_start].color[0] - rubber[0]) < 0.004:
        tyre.append(v)
    elif b in arms:
        arms[b].append(v)
    elif b in ("body", "door_fl", "hood"):
        body.append(v)


def tree(polys, m=None):
    idx = sorted({i for p in polys for i in p})
    at = {i: k for k, i in enumerate(idx)}
    return BVHTree.FromPolygons([(m @ co[i]) if m else co[i] for i in idx], [[at[i] for i in p] for p in polys])


def turn(point, axis, deg):
    p = Vector(point)
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p)


# Blender axes: left +X, forward -Y, up +Z. glTF +Z (forward) rotation = Blender -Y rotation.
static, lim = tree(body), spec["suspension"]["steerMaxDeg"]
cot = 1 / math.tan(math.radians(lim))
t2 = spec["dimensions"]["track"] / 2 / spec["dimensions"]["wheelbase"]
inner, outer = math.degrees(math.atan(1 / (cot - t2))), -math.degrees(math.atan(1 / (cot + t2)))
bad = 0
for i in range(0, len(kin["travel"]), 2):
    t, hub = kin["travel"][i], Vector((K, -HB, R))
    mats = {n: turn(arm[n].head_local, "Y", -kin[c][i]) for n, c in (("arm_lower_fl", "lowerDeg"), ("arm_upper_fl", "upperDeg"))}
    trees = {"body": static, **{n: tree(arms[n], m) for n, m in mats.items()}}
    for s in (inner, inner / 2, 0, outer / 2, outer):
        m = Matrix.Translation((kin["lateral"][i], 0, t)) @ turn(hub, "Y", -kin["camberDeg"][i]) @ turn(hub, "Z", s)
        w = tree(tyre, m)
        for n, tr in trees.items():
            hits = w.overlap(tr)
            if hits:
                bad += 1
                src = body if n == "body" else arms[n]
                c = sum((co[k] for k in src[hits[0][1]]), Vector()) / len(src[hits[0][1]])
                print(f"HIT travel {t * 100:+.0f} cm steer {s:+.0f}: {n}, {len(hits)} faces near fwd {-c.y:.2f} up {c.z:.2f} left {c.x:.2f}")
print(f"[clearance] inner wheel {inner:.1f} deg, outer {-outer:.1f} deg: {'clear' if not bad else f'{bad} poses touch'}", flush=True)
sys.exit(1 if bad else 0)
