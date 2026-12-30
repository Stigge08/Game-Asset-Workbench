"""Does any moving part hit something? Turns every joint of the manifest through its range and leans the rotors.

blender -b source/<name>.blend --python _template/stages/motion_check.py -- <asset dir>
Pairs that already touch at rest (hinges, bearings) are ignored; anything new is listed by part name.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

asset = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
m = json.loads((asset / "source" / "manifest_base.json").read_text())
name = m["id"].split(".")[1]
o, rig = bpy.data.objects[name], bpy.data.objects[f"{name}_rig"]
me, parts, groups = o.data, list(o.data["parts"]), [g.name for g in o.vertex_groups]
co = np.array([v.co for v in me.vertices])
bone = np.array([v.groups[0].group for v in me.vertices])
pid = np.empty(len(me.polygons), int)
me.attributes["part"].data.foreach_get("value", pid)
faces = [tuple(p.vertices) for p in me.polygons]
fb = np.array([bone[f[0]] for f in faces])
B = rig.data.bones
gltf = lambda v: Vector((v[0], -v[2], v[1]))                                              # noqa: E731
hidden = {r["blur"] for r in m["vehicle"].get("rotors", [])}
bad = 0


def under(n):
    return {n} | {c.name for c in B[n].children_recursive}


def touching(a, b, moved):
    ta, tb = BVHTree.FromPolygons([tuple(c) for c in moved], [faces[f] for f in a]), b
    return {(parts[pid[a[i]]], parts[pid[still[j]]]) for i, j in ta.overlap(tb)}


sway = [{"bone": s["bones"][0], "axis": a, "minDeg": -lim, "maxDeg": lim} for s in m["vehicle"].get("secondary", []) if len(s["bones"]) == 1 for a, lim in (([1, 0, 0], s["maxDeg"]), ([0, 0, 1], s.get("maxRollDeg", s["maxDeg"])))] if m["vehicle"].get("tracks") else []
slides = [{**s, "minDeg": s["min"], "maxDeg": s["max"], "slide": True} for s in m["vehicle"].get("slides", [])]
for j in m["vehicle"]["joints"] + sway + slides:                                                    # a tank's swaying parts are tested to their limits too
    own = under(j["bone"])
    sel = np.array([groups[g] in own for g in range(len(groups))])
    skip = np.array([groups[g] in hidden for g in range(len(groups))])
    aimed = np.array([g in {x["bone"] for x in m["vehicle"].get("links", [])} for g in groups])    # struts turn to follow, so they are not tested
    move = np.flatnonzero(sel[fb] & ~aimed[fb])
    still = np.flatnonzero(~sel[fb] & ~skip[fb] & ~aimed[fb])
    fixed = BVHTree.FromPolygons([tuple(c) for c in co], [faces[f] for f in still])
    M3 = B[j["bone"]].matrix_local.to_3x3()
    axis, at = (M3 @ Vector(j["axis"])).normalized(), np.array(B[j["bone"]].head_local)
    rest, found, lowest = touching(move, fixed, co), {}, 9.0
    lo, hi, steps = (0, 345, 24) if j.get("continuous") else (j["minDeg"], j["maxDeg"], 9)      # parts that turn all the way round
    for k in range(steps):
        d = lo + (hi - lo) * k / (steps - 1)
        R = np.array(Quaternion(axis, math.radians(d)).to_matrix())
        moved = co.copy()
        v = sel[bone]
        moved[v] = co[v] + np.array(axis) * d if j.get("slide") else (co[v] - at) @ R.T + at
        lowest = min(lowest, moved[v][:, 2].min())
        for pair in touching(move, fixed, moved) - rest:
            found.setdefault(pair, []).append(round(d, 2))
    bad += len(found)
    print(f"[motion] {j['bone']} {lo}..{hi}: " + (", ".join(f"{a} hits {b} at {d}" for (a, b), d in list(found.items())[:6]) if found else "clear") + f", lowest point {lowest:.2f} m", flush=True)

if any("overHull" in j for j in m["vehicle"]["joints"]):                                  # tank or boat: how far the gun may point down, all round the hull
    g, T = (next(j for j in m["vehicle"]["joints"] if j["bone"] == n) for n in ("gun", "turret"))
    up, inner = under("turret"), under("gun")
    move = np.flatnonzero(np.array([n in inner for n in groups])[fb])
    fixed = BVHTree.FromPolygons([tuple(c) for c in co], [faces[f] for f in np.flatnonzero(np.array([n not in up for n in groups])[fb])])
    pg, pt, ax = np.array(B["gun"].head_local), np.array(B["turret"].head_local), B["gun"].matrix_local.to_3x3() @ Vector((1, 0, 0))
    limits = {}
    for yaw in range(0, 360, 10) if T.get("continuous") else range(int(T["minDeg"]), int(T["maxDeg"]) + 1, 5):
        for d in range(int(g["maxDeg"]), -8, -1):
            R = np.array(Quaternion(ax, math.radians(d)).to_matrix())
            Y = np.array(Quaternion((0, 0, 1), math.radians(yaw)).to_matrix())
            moved = (((co - pg) @ R.T + pg) - pt) @ Y.T + pt
            if not BVHTree.FromPolygons([tuple(c) for c in moved], [faces[f] for f in move]).overlap(fixed):
                break
        limits[yaw] = d
    print("[motion] lowest gun angle by turret angle:", {k: d for k, d in limits.items() if d < g["maxDeg"]} or "full range everywhere", flush=True)

for r in m["vehicle"].get("rotors", []):                                                 # the swept disc: blades drooping when still, disc leaning when it turns
    own = under(r["bone"]) | {r["blur"]} | ({r["tilt"]} | under(r["tilt"]) if r.get("tilt") else set())
    for q in m["vehicle"]["rotors"]:                                                      # another large rotor is kept apart by the timing, not by distance
        own |= under(q["tilt"]) if q.get("tilt") else set()
    keep = np.array([groups[g] not in own for g in range(len(groups))])[bone]
    n, at = Vector(gltf(r["axis"])).normalized(), np.array(B[r["bone"]].head_local)
    n = -n if r.get("tilt") and n.z < 0 else n                                            # a large rotor may turn the other way, but what is under it stays under it
    p, worst = co[keep] - at, (9.0, "")
    owner = np.zeros(len(co), int)
    for f, q in zip(faces, pid):
        owner[list(f)] = q
    ids = np.flatnonzero(keep)
    if not r.get("tilt"):                                                                 # enclosed: gap at the blade tips
        x = p @ np.array(n)
        rad = np.linalg.norm(p - np.outer(x, np.array(n)), axis=1)
        near = (np.abs(x) < 0.06) & (rad > r["radius"] * 0.5)
        i = np.argmin(rad[near])
        print(f"[motion] {r['bone']}: {rad[near][i] - r['radius']:.3f} m outside the blade tips to {parts[owner[ids[near][i]]]}", flush=True)
        bad += rad[near][i] <= r["radius"]
        continue
    side = n.orthogonal().normalized()
    for k in range(16):
        ax = Quaternion(n, 2 * math.pi * k / 16) @ side
        for lean, cone in ((r["tiltDeg"], 0.0), (0.0, -r["droopDeg"])):
            q = p @ np.array(Quaternion(ax, math.radians(lean)).to_matrix())
            h = q @ np.array(n)
            rad = np.linalg.norm(q - np.outer(h, np.array(n)), axis=1)
            inside = (rad < r["radius"] + 0.05) & (rad > 0.5)
            gap = rad[inside] * math.tan(math.radians(cone)) - h[inside]
            i = np.argmin(gap)
            worst = min(worst, (float(gap[i]), f"{parts[owner[ids[inside][i]]]} (lean {lean}, droop {-cone})"))
    print(f"[motion] {r['bone']}: blades clear the nearest part by {worst[0]:.2f} m, {worst[1]}", flush=True)
    bad += worst[0] <= 0.10
print("[motion]", "FAIL" if bad else "all clear", flush=True)
sys.exit(1 if bad else 0)
