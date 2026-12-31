"""Walks the walking surface like a soldier (0.35 m wide each way, 1.9 m tall, 0.35 m step) and tells what cannot be reached.

  blender -b --factory-startup --python scripts/check_walk.py
"""
import bpy, heapq, json, math, sys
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


def walk(place):
    """Shortest way in metres from a place to every spot that can be reached."""
    start = near(M["places"][place]["position"])
    far, todo = {start: 0.0}, [(0.0, start)]
    while todo:
        d, (i, j, z) = heapq.heappop(todo)
        if d > far[i, j, z]: continue
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if not (a or b): continue
                for k in at(i + a, j + b):
                    q, e = (i + a, j + b, k), d + math.sqrt((a * a + b * b) * G * G + (k - z) ** 2)
                    if abs(k - z) <= STEP and e < far.get(q, 1e9): far[q] = e; heapq.heappush(todo, (e, q))
    return far


seen = walk("spawn_boats_4")
deck = walk("spawn_deck_4")
bad = [n for n, p in M["places"].items() if not n.startswith("place_boat") and near(p["position"]) not in seen]
for n in ("spawn_deck_4", "post_2", "hangar_floor", "place_pad_1", "place_pad_2", "place_pad_3", "place_fighter_1", "place_fighter_2", "place_bomber", "place_transport_1", "place_aa_1", "place_aa_2", "place_aa_3", "place_aa_4"):
    k = near(M["places"][n]["position"])
    print(f"METRES {n:20s} from the boats {seen.get(k, -1):5.0f}   from the deck {deck.get(k, -1):5.0f}")
lv = {}
for _, _, z in seen: lv[round(z, 1)] = lv.get(round(z, 1), 0) + 1
print("WALKED", len(seen), "floors (m2)", {k: round(n * G * G) for k, n in sorted(lv.items()) if n * G * G > 20})
print("NOT REACHED", bad)
sys.exit(1 if bad else 0)
