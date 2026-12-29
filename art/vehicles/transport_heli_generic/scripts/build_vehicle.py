"""Transport helicopter build: rig, hull with its hold and cockpit, ramp, door guns, rotors and landing gear.

bash art/vehicles/_template/stages/build.sh art/vehicles/transport_heli_generic <render tag> [view,view ...]
Writes source/<name>.blend, source/<name>_raw.glb and source/manifest_base.json.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import bpy  # noqa: E402
import gear_rotor  # noqa: E402
import hull  # noqa: E402
import inside  # noqa: E402
import vehicle_lib as VL  # noqa: E402

ASSET = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
SPEC = VL.load_spec(ASSET)
v = VL.Vehicle(SPEC, ASSET)
H, D, ROPES = SPEC["hold"], SPEC["sideDoor"], SPEC["ropes"]

# ---------------------------------------------------------------- rig
v.bone("root", (0, 0, 0), None)
v.bone("body", (0, SPEC["tuning"]["cogUp"], 0), "root")
wheels = gear_rotor.rig(v, SPEC)
v.bone("ramp", (H["hinge"], H["floor"], 0))
v.bone("socket_ramp_edge", hull.ramp_point(H, 1.0, 0.0), "ramp")
v.bone("light_ramp_red", (-4.72, 2.28, 1.20))
v.bone("light_ramp_green", (-4.72, 2.12, 1.20))
g = SPEC["doorGun"]
for k, s in (("l", 1), ("r", -1)):
    f, u, l = g["pivot"]
    v.bone(f"gun_{k}_yaw", (f, u, s * l))
    v.bone(f"gun_{k}_pitch", (f, u, s * l), f"gun_{k}_yaw")
    v.bone(f"socket_muzzle_{k}", (f, u, s * (l + g["muzzle"])), f"gun_{k}_pitch")
    v.bone(f"eye_gunner_{k}", (f, u + 0.27, s * (l - 0.42)), f"gun_{k}_pitch")
    v.bone(f"entry_gunner_{k}", (f, 0, s * 2.3), "root")
    v.bone(f"light_nav_{k}", (-3.35, 1.05, s * 1.98))
    v.bone(f"socket_smoke_engine_{k}", (-9.0, 3.62, s * 1.18))
    v.bone(f"socket_flare_{k}", (-7.6, 2.90, s * 1.33))
    v.bone(f"door_{k}", (sum(D["fwd"]) / 2, D["sill"], s * 1.48))
    v.bone(f"light_side_red_{k}", (2.90, 2.20, s * 1.21))
    v.bone(f"light_side_green_{k}", (2.90, 2.04, s * 1.21))
    for i, f in enumerate(ROPES["fwd"]):                                                  # where a rope hangs from, and where its man stands with his heels on the sill
        v.bone(f"socket_rope_{k}{i + 1}", (f, 2.75, s * ROPES["out"]))
        v.bone(f"stand_rope_{k}{i + 1}", (f, D["sill"], s * 1.30))
for n, p in SPEC["seats"].items():
    v.bone(f"seat_{n}", p)
v.bone("eye_pilot", (6.27, 2.26, 0.48))
v.bone("entry_pilot", (6.25, 0, 2.1), "root")
for i in range(7):                                                                        # people on their feet in the hold, as the game places them
    v.bone(f"stand_{i + 1}", (1.9 - (i // 2) * 1.3, H["floor"], -0.75 if i % 2 else 0.75))
v.bone("light_landing", (7.0, 0.52, 0))
v.bone("light_nav_tail", (-10.03, 3.22, 0))
v.bone("socket_smoke_tail", (-7.8, 4.9, 0))

# ---------------------------------------------------------------- shape
hull.build(v, SPEC)
inside.build(v, SPEC)
gear_rotor.build(v, SPEC)
if "wreck" in SPEC:                                                                      # burnt-out variant: strip, tear and bend the parts
    import wreck
    wreck.apply(v, SPEC)

# ---------------------------------------------------------------- output
v.mats["body"].use_backface_culling = True
v.assemble()
tris, bounds = v.triangles(), v.bounds()
RO = SPEC["rotor"]
deg = lambda b, axis, lo, hi, kind: {"bone": b, "axis": axis, "minDeg": lo, "maxDeg": hi, "kind": kind}            # noqa: E731
open_ = round(math.degrees(math.atan(H["shutSlope"]) + math.atan((H["floor"] - 0.04) / (H["hinge"] - H["edge"]))), 1)
manifest = {
    "manifestVersion": 1, "id": SPEC["id"], "type": "vehicle", "version": SPEC["version"], "vehicleClass": SPEC["vehicleClass"],
    "skeleton": {"root": "root", "boneCount": len(v.bones)},
    "nodes": sorted(n for n in v.bones if n.startswith(("seat_", "entry_", "stand_", "light_", "socket_", "eye_"))),
    "vehicle": {
        "body": "body", "bounds": bounds, "wheels": wheels, "links": [], "gear": {"bump": SPEC["gear"]["bump"], "droop": SPEC["gear"]["droop"]},
        "rotors": [{"bone": r["name"], "axis": [0, r["spin"], 0], "rpm": RO["rpm"], "radius": RO["radius"], "blades": [f"{r['name']}_blade_{i + 1}" for i in range(RO["blades"])], "blur": f"{r['name']}_blur", "tilt": f"{r['name']}_tilt", "tiltDeg": RO["tiltDeg"], "droopDeg": RO["droopDeg"], "coneDeg": RO["coneDeg"]} for r in SPEC["rotors"]],
        "slides": [{"bone": f"door_{k}", "axis": [0, 0, -1], "min": 0, "max": D["slide"], "kind": "door"} for k in "lr"],
        "joints": [{**deg("ramp", [1, 0, 0], -open_, 0, "ramp"), "levelDeg": -round(math.degrees(math.atan(H["shutSlope"])), 1)}, *(deg(f"gun_{k}_yaw", [0, 1, 0], *g["yawDeg"], "turret") for k in "lr"), *(deg(f"gun_{k}_pitch", [0, 0, 1], *(g["pitchDeg"] if k == "l" else [-x for x in reversed(g["pitchDeg"])]), "gun") for k in "lr"), deg("caster_nose", [0, 1, 0], -180, 180, "caster")],
        "seats": [{"name": n, "node": f"seat_{n}", "entry": f"entry_{n}", "eye": f"eye_{n}", "controls": n == SPEC["controls"]} for n in SPEC["seats"]],
        "collision": SPEC["collision"], "tuning": SPEC["tuning"]},
    "triangles": tris,
    "provenance": {"sources": [f"Authored in this repo by script (art/vehicles/{ASSET.name}/scripts)"], "license": "Project-owned", "authoredWith": f"Blender {bpy.app.version_string}", "notes": ["Our own fictional design; geometry, textures and paint patterns are generated by our own scripts."]}}
(v.source / "manifest_base.json").write_text(json.dumps(manifest, indent=2) + "\n")
v.save()
bpy.ops.export_scene.gltf(filepath=str(v.source / f"{SPEC['name']}_raw.glb"), export_format="GLB", export_yup=True, export_animations=False, export_def_bones=False, export_influence_nb=4)
print(f"[{SPEC['name']}] tris {tris} bones {len(v.bones)} parts {len(v.meta)} ramp opens {open_} deg, bounds {bounds}", flush=True)
