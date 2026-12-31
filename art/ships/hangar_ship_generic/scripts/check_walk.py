"""Walks the walking surface like a soldier (0.35 m wide each way, 1.9 m tall, 0.35 m step) and tells what cannot be reached.

  blender -b --factory-startup --python scripts/check_walk.py
"""
import bpy, json, math, sys
from collections import deque
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

E = Path(__file__).resolve().parents[1] / "export"
M = json.loads((E / "manifest.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(E / M["files"]["walk"]))
v, f = [], []
for o in bpy.data.objects:
    if o.type != "MESH": continue
    k = len(v); v += [o.matrix_world @ p.co for p in o.data.vertices]; f += [[k + i for i in p.vertices] for p in o.data.polygons]
t = BVHTree.FromPolygons(v, f)
G, R, TALL, STEP = .25, .35, 1.9, .35
UP, DOWN = V((0, 0, 1)), V((0, 0, -1))
floors = {}


def at(i, j):
    if (i, j) not in floors:
        x, y, z, got = i * G + .013, j * G + .017, 40.0, []
        while True:
            p, n, _, _ = t.ray_cast(V((x, y, z)), DOWN)
            if p is None: break
            z = p.z - .01
            if n.z < .7: continue
            h = t.ray_cast(p + UP * .02, UP)[3]
            if h is not None and h < TALL: continue
            a = p + UP * .9
            if any((q := t.ray_cast(a, V((math.cos(k), math.sin(k), 0)))[3]) is not None and q < R for k in (0, .785, 1.571, 2.356, 3.142, 3.927, 4.712, 5.498)): continue
            got.append(p.z)
        floors[i, j] = got
    return floors[i, j]


def near(p):
    x, y, z = p[0], -p[2], p[1]
    c = [(math.hypot(i * G - x, j * G - y), i, j, k) for i in range(int(x / G) - 6, int(x / G) + 7) for j in range(int(y / G) - 6, int(y / G) + 7) for k in at(i, j) if abs(k - z) < .5]
    return min(c)[1:] if c else None


start = near(M["places"]["spawn_1"]["position"])
seen, todo = {start}, deque([start])
while todo:
    i, j, z = todo.popleft()
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in at(i + a, j + b):
            q = (i + a, j + b, k)
            if q not in seen and abs(k - z) <= STEP: seen.add(q); todo.append(q)
bad = [n for n, p in M["places"].items() if not n.startswith("place_boat") and near(p["position"]) not in seen]
lv = {}
for _, _, z in seen: lv[round(z, 1)] = lv.get(round(z, 1), 0) + 1
print("WALKED", len(seen), "floors (m2)", {k: round(n * G * G) for k, n in sorted(lv.items()) if n * G * G > 20})
print("NOT REACHED", bad)
sys.exit(1 if bad else 0)
