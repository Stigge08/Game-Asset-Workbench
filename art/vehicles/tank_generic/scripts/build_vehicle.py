"""Tank build: rig, hull, running gear, tracks and turret.

bash art/vehicles/_template/stages/build.sh art/vehicles/tank_generic <render tag> [view,view ...]
Writes source/<name>.blend, source/<name>_raw.glb and source/manifest_base.json.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import bpy  # noqa: E402
import hull  # noqa: E402
import running_gear  # noqa: E402
import tracks as TK  # noqa: E402
import turret  # noqa: E402
import vehicle_lib as VL  # noqa: E402

ASSET = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
SPEC = VL.load_spec(ASSET)
R, T = SPEC["running"], SPEC["turret"]
v = VL.Vehicle(SPEC, ASSET)

# ---------------------------------------------------------------- rig
v.bone("root", (0, 0, 0), None)
v.bone("body", (0, SPEC["tuning"]["cogUp"], 0), "root")
gear = running_gear.rig(v, R)
turret.rig(v, T)
for n, p in SPEC["seats"].items():
    v.bone(f"seat_{n}", p, "body" if n == "driver" else "turret")
for n, p in {"driver": (2.0, 0, 2.35), "gunner": (-0.7, 0, -2.35), "commander": (-1.6, 0, -2.35)}.items():
    v.bone(f"entry_{n}", p, "root")
for k, s in (("l", 1), ("r", -1)):
    v.bone(f"step_{k}1", (-.25, .84, s * 1.80))
    v.bone(f"step_{k}2", (-.25, 1.55, s * 1.62))
    v.bone(f"light_head_{k}", (3.07, 1.36, s * 1.215))
    v.bone(f"light_tail_{k}", (-3.56, 1.30, s * 1.555))
    v.bone(f"socket_dust_{k}", (R["sprocket"][0] - .1, .10, s * R["trackLeft"]))
v.bone("socket_exhaust", (-3.60, 1.375, 0))
v.bone("socket_fire_engine", (-2.6, 1.60, 0))

# ---------------------------------------------------------------- shape
hull.build(v)
pitch = running_gear.build(v, R, gear)
turret.build(v, T)

# ---------------------------------------------------------------- output
v.mats["body"].use_backface_culling = True                                                # closed parts: no back faces to draw
if "wreck" in SPEC:                                                                      # burnt-out variant: strip, tear and bend the parts
    import wreck
    wreck.apply(v, SPEC)
v.assemble()
if "wreck" not in SPEC:
    TK.shape_keys(v)
tris, bounds = v.triangles(), v.bounds()
deg = lambda b, axis, lo, hi, kind: {"bone": b, "axis": axis, "minDeg": lo, "maxDeg": hi, "kind": kind}            # noqa: E731
box = lambda q: {**q, "centre": VL.gltf(q["centre"]), "size": [q["size"][2], q["size"][1], q["size"][0]]}            # noqa: E731
side = lambda k, s: {                                                                     # noqa: E731
    "side": s, "roll": f"track_{k}", "pitch": round(pitch, 5), "links": gear["count"], "sprocket": f"sprocket_{k}", "teeth": R["teeth"], "idler": f"idler_{k}", "idlerRadius": round(R["idler"][2] + R["inner"], 4),
    "wheels": [{"wheel": f"wheel_{k}{i}", "arm": f"arm_{k}{i}", "track": f"track_{k}{i}", "centre": VL.gltf((f, gear["wheelUp"], s * R["trackLeft"])), "radius": R["wheelRadius"]} for i, f in enumerate(R["wheels"], 1)]}
swing = lambda b, kind, hz, z, lever, lim, roll=None: {"bones": [b], "kind": kind, "hz": hz, "damping": z, "leverM": lever, "maxDeg": lim, **({} if roll is None else {"maxRollDeg": roll})}  # noqa: E731
secondary = []
for i in (1, 2):                                                                          # aerials: a slow bend and a quick wriggle
    chain = [f"antenna_{i}"] + [f"antenna_{i}_{q}" for q in range(2, 6)]
    hz = 1.35 if i == 1 else 1.5                                                           # not in step with each other
    secondary += [{"bones": chain, "weights": [.10, .16, .22, .26, .26], "kind": "whip", "hz": hz, "damping": .07, "leverM": .75, "maxDeg": 50},
                  {"bones": chain, "weights": [.5, .35, -.35, -.75, -.75], "kind": "whip", "hz": hz * 3.7, "damping": .06, "leverM": .40, "maxDeg": 12}]
secondary += [swing("gear_roll", "mount", 4.2, .22, .10, 1.6, .3), swing("gear_box", "mount", 5.0, .22, .12, 2.0), swing("gear_bag", "mount", 3.2, .22, .10, 4.0), swing("radar", "mount", 4.5, .08, .25, 3.0)]
for k in "lr":
    secondary += [swing(f"flap_front_{k}", "hang", 2.4, .18, .13, 14, 2), swing(f"flap_rear_{k}", "hang", 1.7, .16, .27, 11, 2), swing(f"bin_rear_{k}", "mount", 6.0, .18, .20, 1.5)]
    secondary += [swing(f"shackle_{e}_{k}", "hang", 2.1, .22, .056, lim, 2) for e, lim in (("front", 30), ("rear", 14))]     # the lugs hold them sideways


def breakable(b, kg):
    """A part that can be shot off: its bone, mass and box, measured like a wreck's loose parts."""
    groups = {g.index for g in v.mesh.vertex_groups if g.name == b or v.bones[g.name]["parent"] == b}
    at, pts = VL.W(*v.bones[b]["pos"]), [q.co for q in v.mesh.data.vertices if q.groups[0].group in groups]
    lo, hi = ([fn(p[i] for p in pts) - at[i] for i in range(3)] for fn in (min, max))
    m, d = [(a + c) / 2 for a, c in zip(lo, hi)], [c - a for a, c in zip(lo, hi)]
    return {"bone": b, "massKg": kg, "box": {"centre": [round(x, 4) for x in (m[0], m[2], -m[1])], "size": [round(x, 4) for x in (d[0], d[2], d[1])], "yawDeg": 0}}


manifest = {
    "manifestVersion": 1, "id": SPEC["id"], "type": "vehicle", "version": SPEC["version"], "vehicleClass": SPEC["vehicleClass"],
    "skeleton": {"root": "root", "boneCount": len(v.bones)},
    "nodes": sorted(n for n in v.bones if n.startswith(("seat_", "entry_", "handle_", "step_", "light_", "socket_", "hand_"))),
    "vehicle": {
        "body": "body", "bounds": bounds,
        "tracks": [side("l", 1), side("r", -1)],
        "suspension": {"bump": R["bump"], "droop": R["droop"], "armLength": R["arm"]["ahead"], "armRise": round(R["arm"]["pivotUp"] - gear["wheelUp"], 4)},
        "gun": {"bone": "gun_barrel", "recoil": T["recoil"], "muzzle": "socket_muzzle"},
        "joints": [{"bone": "turret", "axis": [0, 1, 0], "kind": "turret", "continuous": True}, {**deg("gun", [1, 0, 0], *T["elevateDeg"], "gun"), "overHull": T["overHull"]}, {"bone": "sight_commander", "axis": [0, 1, 0], "kind": "sensor", "continuous": True},
                   {"bone": "mg_yaw", "axis": [0, 1, 0], "kind": "turret", "continuous": True}, deg("mg_pitch", [1, 0, 0], -35, 10, "gun"),
                   deg("hatch_commander", [1, 0, 0], -92, 0, "door"), deg("hatch_loader", [1, 0, 0], -100, 0, "door"), deg("hatch_driver", [0, 1, 0], -105, 0, "door"),
                   {"bone": "radar_dish", "axis": [0, 1, 0], "kind": "radar", "continuous": True, "rpm": T["radarRpm"]}],
        "secondary": secondary, "breakable": [breakable(b, kg) for b, kg in SPEC["breakable"].items()],
        "seats": [{"name": n, "node": f"seat_{n}", "door": {"driver": "hatch_driver", "gunner": "hatch_loader", "commander": "hatch_commander"}[n], "entry": f"entry_{n}", "controls": n == SPEC["controls"], "hidden": n != "commander"} for n in SPEC["seats"]],
        "collision": [box(q) for q in SPEC["collision"]], "tuning": SPEC["tuning"]},
    "triangles": tris,
    "provenance": {"sources": [f"Authored in this repo by script (art/vehicles/{ASSET.name}/scripts)"], "license": "Project-owned",
                   "authoredWith": f"Blender {bpy.app.version_string}", "notes": ["Our own fictional design; geometry, textures and paint patterns are generated by our own scripts."]}}
(v.source / "manifest_base.json").write_text(json.dumps(manifest, indent=2) + "\n")
v.save()
bpy.ops.export_scene.gltf(filepath=str(v.source / f"{SPEC['name']}_raw.glb"), export_format="GLB", export_yup=True, export_animations=False, export_def_bones=False, export_influence_nb=4, export_morph_normal=True)
names, own_, cost = list(v.mesh.data["parts"]), v.mesh.data.attributes["part"].data, {}
for p in v.mesh.data.polygons:                                                            # where the triangles go
    k = names[own_[p.index].value].split("_")[0]
    cost[k] = cost.get(k, 0) + len(p.vertices) - 2
print("[cost]", dict(sorted(cost.items(), key=lambda x: -x[1])[:16]))
print(f"[{SPEC['name']}] tris {tris} bones {len(v.bones)} parts {len(v.meta)} links {gear['count']} pitch {pitch:.4f} sprocket {gear['sprocketRadius']:.4f} bounds {bounds}", flush=True)
