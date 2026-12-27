"""Turn a fixed gun through its joint ranges and name what starts to touch. Parts that already meet at rest (bearings, pins) do not count.

  blender -b --factory-startup --python-exit-code 1 --python art/emplacements/_template/stages/motion.py -- <gun> [wreck]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index("--") + 1:]
ASSET = Path(__file__).resolve().parents[2] / args[0]
SPEC = json.loads((ASSET / "emplacement.json").read_text())
bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / (args[1] if len(args) > 1 else "") / "02_runtime.blend"))
mesh = {}
for o in bpy.data.objects:
    if o.type == "MESH":
        mesh[o.name.removesuffix("_mesh")] = o
at = {n: bpy.data.objects[n].matrix_world.translation.copy() for n in ("turn", "tilt")}
J = SPEC["joints"]


def solid(name, m):
    o = mesh[name]
    v = [m @ o.matrix_world @ x.co for x in o.data.vertices]
    return BVHTree.FromPolygons(v, [tuple(p.vertices) for p in o.data.polygons], epsilon=0.0), v


def parts(name):
    a = mesh[name].data.attributes.get("part")
    return [x.value for x in a.data] if a else [0] * len(mesh[name].data.polygons)


part = {n: parts(n) for n in mesh}


def hits(a, ma, b, mb):
    return {(part[a][i], part[b][j]) for i, j in solid(a, ma)[0].overlap(solid(b, mb)[0])}


def about(p, axis, deg):
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p)


I = Matrix.Identity(4)
bad = 0
T, E = J["turn"], J["tilt"]
yaws = range(0, 360, 15) if T.get("continuous") else [T["minDeg"] + (T["maxDeg"] - T["minDeg"]) * i / 10 for i in range(11)]
tilts = [E["minDeg"] + (E["maxDeg"] - E["minDeg"]) * i / 12 for i in range(13)]
rest = hits("tilt", I, "turn", I)
for t in tilts:
    new = hits("tilt", about(at["tilt"], "X", -t), "turn", I) - rest                         # the muzzle points to -Y, so -X lifts it
    if new:
        bad += 1
        print(f"[motion] tilt {t:.0f}: parts {sorted(new)[:6]}")
rest = hits("turn", I, "foot" if "foot" in mesh else "body", I)
F = "foot" if "foot" in mesh else "body"
for y in yaws:
    new = hits("turn", about(at["turn"], "Z", y), F, I) - rest
    if new:
        bad += 1
        print(f"[motion] turn {y:.0f}: parts {sorted(new)[:6]}")
    for t in tilts[::4]:
        new = hits("tilt", about(at["turn"], "Z", y) @ about(at["tilt"], "X", -t), F, I)
        if new:
            bad += 1
            print(f"[motion] turn {y:.0f} tilt {t:.0f}: gun meets foot, parts {sorted(new)[:6]}")
print(f"[motion] {args[0]}: {'nothing touches' if not bad else str(bad) + ' positions touch'}; tilt {tilts[0]:.0f}..{tilts[-1]:.0f}, turn {yaws[0]}..{yaws[-1]}", flush=True)
