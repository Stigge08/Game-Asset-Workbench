"""How far down the roof gun can point at every heading before it touches the truck, and whether it clears its own shield.
blender -b source/patrol_generic.blend --python scripts/gun_clearance.py -- .
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import roof_gun  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
truck = next(o for o in bpy.data.objects if o.type == "MESH" and o.get("parts"))
names, me, bones = list(truck["parts"]), truck.data, rig.data.bones
part = [d.value for d in me.attributes["part"].data]
group = {g.index: g.name for g in truck.vertex_groups}
under = lambda b, top: any(p.name == top for p in [bones[b], *bones[b].parent_recursive])       # noqa: E731
sets = {"gun": [], "head": [], "turret": [], "body": []}
for p in me.polygons:
    b = group[max(me.vertices[p.vertices[0]].groups, key=lambda g: g.weight).group]
    k = "gun" if under(b, "mg_pitch") else "head" if under(b, "mg_yaw") else "turret" if under(b, "turret") else "body"
    if not b.startswith("antenna"):                                                               # bends out of the way
        sets[k].append(p)


def tree(polys):
    ix = {v: i for i, v in enumerate(sorted({v for p in polys for v in p.vertices}))}
    return [me.vertices[v].co.copy() for v in ix], [[ix[v] for v in p.vertices] for p in polys]


V = {k: tree(p) for k, p in sets.items()}
fixed = {k: BVHTree.FromPolygons(*V[k]) for k in ("turret", "body")}
at = {b: bones[b].head_local for b in ("turret", "mg_yaw", "mg_pitch")}
turn = lambda b, a, ax: Matrix.Translation(at[b]) @ Matrix.Rotation(math.radians(a), 4, ax) @ Matrix.Translation(-at[b])      # noqa: E731


def hits(ring, yaw, pitch, what):
    M = turn("turret", ring, "Z") @ turn("mg_yaw", yaw, "Z") @ turn("mg_pitch", pitch, "X")      # + pitch is down
    if what == "turret":
        M = turn("turret", ring, "Z").inverted() @ M
    t = BVHTree.FromPolygons([M @ v for v in V["gun"][0]], V["gun"][1])
    return {(names[part[sets["gun"][a].index]], names[part[sets[what][b].index]]) for a, b in t.overlap(fixed[what])}


# the direction the muzzle moves for + pitch, so the sign is not guessed
tip = bones["socket_mg_muzzle"].head_local
assert (turn("mg_pitch", 10, "X") @ tip).z < tip.z, "+ pitch must be down"
for yaw in (-roof_gun.YAW, 0, roof_gun.YAW):
    for pitch in (-roof_gun.UP, -20, 0, roof_gun.DOWN):
        for a, b in sorted(hits(0, yaw, pitch, "turret")):
            print(f"SHIELD yaw {yaw} pitch {pitch}: {a} in {b}")
for ring in range(0, 360, 10):
    low, why = roof_gun.DOWN, set()
    while low > -6 and (h := hits(ring, 0, low, "body")):
        low, why = low - 2, h
    if why:
        print(f"HEADING {ring} deg left: down to {low} (then {sorted({b for _, b in why})[:4]} by {sorted({a for a, _ in why})[:3]})")
print("gun clearance done")
