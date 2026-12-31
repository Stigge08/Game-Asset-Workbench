"""Attack boat build: rig, hull, gun turret on the foredeck, wheelhouse with the roof machine gun and radar, water jets.

bash art/vehicles/_template/stages/build.sh art/vehicles/attack_boat_generic <render tag> [view,view ...]
Writes source/<name>.blend, source/<name>_raw.glb and source/manifest_base.json.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import boat_parts as BP  # noqa: E402
import bpy  # noqa: E402
import house  # noqa: E402
import hull  # noqa: E402
import roof_gun  # noqa: E402
import turret  # noqa: E402
import vehicle_lib as VL  # noqa: E402

ASSET = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
SPEC = VL.load_spec(ASSET)
v = VL.Vehicle(SPEC, ASSET)
S, G, JET = hull.Shape(SPEC), SPEC["gun"], SPEC["boat"]["jets"]["at"]

# ---------------------------------------------------------------- rig
v.bone("root", (0, 0, 0), None)
v.bone("body", (0, SPEC["tuning"]["cogUp"], 0), "root")
turret.rig(v, G)
WHIPS = house.rig(v, S, SPEC)
for k, s in hull.SIDES:
    BP.jet_rig(v, k, (JET[0], JET[1], s * JET[2]))
    v.bone(f"socket_smoke_exhaust_{k}", (-4.95, .50, s * 1.98))
    v.bone(f"entry_side_{k}", (-3.9, 0, s * 2.35), "root")
v.bone("entry_door", (-3.72, S.deck(-3.72), 0))
v.bone("entry_stern", (S.F0 - .35, .535, 0))
v.bone("socket_fire_engine", (-5.2, 1.35, 0))

# ---------------------------------------------------------------- shape
hull.build(v, S, SPEC)
turret.build(v, S, G)
house.build(v, S, SPEC, WHIPS)

# ---------------------------------------------------------------- output
groups = {}
for o in v.parts:
    g = o.name.split("_")[0].rstrip("0123456789-.")
    groups[g] = groups.get(g, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
print("[triangles] " + ", ".join(f"{k} {n}" for k, n in sorted(groups.items(), key=lambda x: -x[1])[:24]), flush=True)
if "wreck" in SPEC:                                                                      # burnt-out variant: strip, tear and bend the parts
    import wreck
    wreck.apply(v, SPEC)
v.assemble()
tris, bounds = v.triangles(), v.bounds()
deg = lambda b, axis, lo, hi, kind, **k: {"bone": b, "axis": axis, "minDeg": lo, "maxDeg": hi, "kind": kind, **k}            # noqa: E731
box = lambda q: {**q, "centre": VL.gltf(q["centre"]), "size": [q["size"][2], q["size"][1], q["size"][0]]}                      # noqa: E731


def breakable(b, kg):
    """A part that can be shot off: its bone, mass and box (as on the tank)."""
    groups = {g.index for g in v.mesh.vertex_groups if g.name == b or v.bones[g.name]["parent"] == b}
    at, pts = VL.W(*v.bones[b]["pos"]), [q.co for q in v.mesh.data.vertices if q.groups[0].group in groups]
    lo, hi = ([fn(p[i] for p in pts) - at[i] for i in range(3)] for fn in (min, max))
    m, d = [(a + c) / 2 for a, c in zip(lo, hi)], [c - a for a, c in zip(lo, hi)]
    return {"bone": b, "massKg": kg, "box": {"centre": [round(x, 4) for x in (m[0], m[2], -m[1])], "size": [round(x, 4) for x in (d[0], d[2], d[1])], "yawDeg": 0}}


manifest = {
    "manifestVersion": 1, "id": SPEC["id"], "type": "vehicle", "version": SPEC["version"], "vehicleClass": SPEC["vehicleClass"],
    "skeleton": {"root": "root", "boneCount": len(v.bones)},
    "nodes": sorted(n for n in v.bones if n.startswith(("seat_", "entry_", "light_", "socket_", "eye_", "hand_", "foot_", "handle_"))),
    "vehicle": {
        "body": "body", "bounds": bounds,
        "boat": {"waterline": 0, "jets": [{"nozzle": f"jet_{k}", "bucket": f"jet_{k}_bucket", "outlet": f"socket_jet_{k}", "yawDeg": BP.JET["yawDeg"], "bucketDeg": BP.JET["bucketDeg"]} for k in "lr"]},
        "guns": [{"bone": f"barrel_{k}", "recoil": G["recoil"], "muzzle": f"socket_muzzle_{k}"} for k in "lr"],
        "joints": [deg("turret", [0, 1, 0], -G["yawDeg"], G["yawDeg"], "turret"), deg("gun", [1, 0, 0], *G["elevateDeg"], "gun", overHull=G["overHull"], lowest=G["lowest"]), {"bone": "sight_gunner", "axis": [0, 1, 0], "kind": "sensor", "continuous": True},
                   {"bone": "mg_ring", "axis": [0, 1, 0], "kind": "turret", "continuous": True, "minDeg": -180, "maxDeg": 180}, deg("mg_yaw", [0, 1, 0], -roof_gun.YAW, roof_gun.YAW, "turret"), deg("mg_pitch", [1, 0, 0], -roof_gun.UP, roof_gun.DOWN, "gun"),
                   deg("door_rear", [0, 1, 0], -105, 0, "door"), deg("steering_wheel", [0, 1, 0], -450, 450, "steering"),
                   deg("wiper_1", [0, 1, 0], 0, 70, "wiper"), deg("wiper_2", [0, 1, 0], -70, 0, "wiper"), deg("wiper_3", [0, 1, 0], 0, 70, "wiper"),
                   {"bone": "radar_dish", "axis": [0, 1, 0], "kind": "radar", "continuous": True, "rpm": SPEC["radarRpm"]},
                   *(deg(f"jet_{k}", [0, 1, 0], -BP.JET["yawDeg"], BP.JET["yawDeg"], "jet") for k in "lr"), *(deg(f"jet_{k}_bucket", [1, 0, 0], -BP.JET["bucketDeg"], 0, "bucket") for k in "lr")],
        "secondary": [e for w in WHIPS for e in BP.aerial_sway(w[0])] + [{"bones": ["radar"], "kind": "mount", "hz": 4.5, "damping": .08, "leverM": .25, "maxDeg": 2}],
        "breakable": [breakable(b, kg) for b, kg in SPEC["breakable"].items()],
        "seats": [{"name": "driver", "node": "seat_driver", "door": "door_rear", "entry": "entry_door", "eye": "eye_driver", "controls": True}, {"name": "gunner", "node": "seat_gunner", "door": "door_rear", "entry": "entry_door", "eye": "eye_gunner"},
                  {"name": "machine_gunner", "node": "seat_machine_gunner", "door": "door_rear", "entry": "entry_door"}],
        "collision": [box(q) for q in SPEC["collision"]], "tuning": SPEC["tuning"]},
    "triangles": tris,
    "provenance": {"sources": [f"Authored in this repo by script (art/vehicles/{ASSET.name}/scripts)"], "license": "Project-owned", "authoredWith": f"Blender {bpy.app.version_string}", "notes": ["Our own fictional design; geometry, textures and paint patterns are generated by our own scripts."]}}
(v.source / "manifest_base.json").write_text(json.dumps(manifest, indent=2) + "\n")
v.save()
bpy.ops.export_scene.gltf(filepath=str(v.source / f"{SPEC['name']}_raw.glb"), export_format="GLB", export_yup=True, export_animations=False, export_def_bones=False, export_influence_nb=4)
print(f"[{SPEC['name']}] tris {tris} bones {len(v.bones)} parts {len(v.meta)} bounds {bounds}", flush=True)
