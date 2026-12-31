"""Amphibious transport build: rig, hull with its ramp and well, cab, roof gun, retracting wheels and water jets.

bash art/vehicles/_template/stages/build.sh art/vehicles/amphib_transport_generic <render tag> [view,view ...]
Writes source/<name>.blend, source/<name>_raw.glb and source/manifest_base.json.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import boat_parts as BP  # noqa: E402
import bpy  # noqa: E402
import cab  # noqa: E402
import hull  # noqa: E402
import roof_gun  # noqa: E402
import running  # noqa: E402
import vehicle_lib as VL  # noqa: E402
import well  # noqa: E402

ASSET = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
SPEC = VL.load_spec(ASSET)
v = VL.Vehicle(SPEC, ASSET)
S = hull.Shape(SPEC)
SU, JET, P = SPEC["suspension"], SPEC["boat"]["jets"]["at"], SPEC["seats"]["passengers"]

# ---------------------------------------------------------------- rig
v.bone("root", (0, 0, 0), None)
v.bone("body", (0, SPEC["tuning"]["cogUp"], 0), "root")
wheels = running.rig(v, SPEC)
v.bone("ramp", (*S.h, 0))
v.bone("socket_ramp_edge", S.ramp(S.len, 0, 0), "ramp")
links, WHIPS = [], []
for k, s in hull.SIDES:
    a, b = hull.ram_points(S, s)
    v.bone(f"ram_{k}", a, axis=tuple(y - x for x, y in zip(a, b)))
    v.bone(f"ram_rod_{k}", b, "ramp", axis=tuple(x - y for x, y in zip(a, b)))
    links += [{"bone": f"ram_{k}", "target": f"ram_rod_{k}"}, {"bone": f"ram_rod_{k}", "target": f"ram_{k}"}]
    BP.jet_rig(v, k, (JET[0], JET[1], s * JET[2]))
    v.bone(f"socket_smoke_exhaust_{k}", (-2.72, S.DECK + .80, s * 1.32))
    v.bone(f"socket_smoke_{k}", (-1.80, S.ROOF + .02, s * 1.20))
    v.bone(f"entry_side_{k}", (-1.37, 0, s * 2.05), "root")
    v.bone(f"light_tail_{k}", (-4.33, 1.66, s * 1.20))
    at = (-2.36, S.DECK + .045, s * 1.12)
    WHIPS.append((1 if s > 0 else 2, at, BP.aerial_rig(v, 1 if s > 0 else 2, at, 2.5)))
v.bone("entry_ramp", (5.6, 0, 0), "root")
cab.rig(v, S, SPEC)
well.rig(v, P, S)

# ---------------------------------------------------------------- shape
hull.build(v, S, SPEC)
well.build(v, S, P)
cab.build(v, S, SPEC)
running.build(v, SPEC)
for w in WHIPS:
    BP.aerial(v, *w)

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
down = round(SPEC["ramp"]["shutDeg"] + math.degrees(math.asin((S.h[1] - .014) / S.len)), 1)
sway = lambda b, hz, z, lever, lim, kind="mount": {"bones": [b], "kind": kind, "hz": hz, "damping": z, "leverM": lever, "maxDeg": lim}  # noqa: E731
passengers = [f"{k}{i + 1}" for k in "lr" for i in range(len(P["fwd"]))]
manifest = {
    "manifestVersion": 1, "id": SPEC["id"], "type": "vehicle", "version": SPEC["version"], "vehicleClass": SPEC["vehicleClass"],
    "skeleton": {"root": "root", "boneCount": len(v.bones)},
    "nodes": sorted(n for n in v.bones if n.startswith(("seat_", "entry_", "stand_", "light_", "socket_", "eye_", "hand_", "foot_"))),
    "vehicle": {
        "body": "body", "wheelbase": SPEC["dimensions"]["wheelbase"], "track": SPEC["dimensions"]["track"], "bounds": bounds, "wheels": wheels,
        "suspension": {k: SU[k] for k in ("type", "bump", "droop", "retract", "steerMaxDeg")} | {"steering": {"wheel": "steering_wheel", "wheelRatio": 18}},
        "links": links,
        "boat": {"waterline": SPEC["boat"]["waterline"], "dry": [S.dry()], "jets": [{"nozzle": f"jet_{k}", "bucket": f"jet_{k}_bucket", "outlet": f"socket_jet_{k}", "yawDeg": BP.JET["yawDeg"], "bucketDeg": BP.JET["bucketDeg"]} for k in "lr"]},
        "joints": [deg("ramp", [1, 0, 0], 0, down, "ramp", levelDeg=SPEC["ramp"]["shutDeg"]), deg("turret", [0, 1, 0], -180, 180, "turret", continuous=True), deg("mg_yaw", [0, 1, 0], -roof_gun.YAW, roof_gun.YAW, "turret"),
                   deg("mg_pitch", [1, 0, 0], -roof_gun.UP, roof_gun.DOWN, "gun"), deg("steering_wheel", [0, 1, 0], -450, 450, "steering"), deg("wiper_l", [0, 1, 0], -70, 0, "wiper"), deg("wiper_r", [0, 1, 0], 0, 70, "wiper"),
                   *(deg(f"upright_{w['name']}", [0, 1, 0], -SU["steerMaxDeg"], SU["steerMaxDeg"], "steer") for w in wheels),
                   *(deg(f"jet_{k}", [0, 1, 0], -BP.JET["yawDeg"], BP.JET["yawDeg"], "jet") for k in "lr"), *(deg(f"jet_{k}_bucket", [1, 0, 0], -BP.JET["bucketDeg"], 0, "bucket") for k in "lr")],
        "slides": [{"bone": f"carrier_{w['name']}", "axis": [0, 1, 0], "min": -SU["droop"], "max": SU["retract"], "kind": "wheel"} for w in wheels],
        "secondary": [e for i, _, _ in WHIPS for e in BP.aerial_sway(i)] + [sway(f"mirror_{k}", 9.0, .10, .20, 1.6) for k in "lr"] + [sway(f"shackle_{a}{k}", 2.1, .22, .055, 40, "hang") for a in "fr" for k in "lr"],
        "seats": [{"name": "driver", "node": "seat_driver", "entry": "entry_cab", "eye": "eye_driver", "controls": True}, {"name": "gunner", "node": "seat_gunner", "entry": "entry_cab"},
                  *({"name": n, "node": f"seat_{n}", "entry": "entry_ramp", "faces": "right" if n[0] == "l" else "left"} for n in passengers)],
        "collision": [{**q, "centre": VL.gltf(q["centre"]), "size": [q["size"][2], q["size"][1], q["size"][0]]} for q in SPEC["collision"]],
        "tuning": SPEC["tuning"]},
    "triangles": tris,
    "provenance": {"sources": [f"Authored in this repo by script (art/vehicles/{ASSET.name}/scripts)"], "license": "Project-owned", "authoredWith": f"Blender {bpy.app.version_string}", "notes": ["Our own fictional design; geometry, textures and paint patterns are generated by our own scripts."]}}
(v.source / "manifest_base.json").write_text(json.dumps(manifest, indent=2) + "\n")
v.save()
bpy.ops.export_scene.gltf(filepath=str(v.source / f"{SPEC['name']}_raw.glb"), export_format="GLB", export_yup=True, export_animations=False, export_def_bones=False, export_influence_nb=4)
print(f"[{SPEC['name']}] tris {tris} bones {len(v.bones)} parts {len(v.meta)} ramp opens {down} deg, bounds {bounds}", flush=True)
