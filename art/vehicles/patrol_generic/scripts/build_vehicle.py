"""Patrol truck build: rig, exterior (exterior.py), interior, running gear, export and manifest.

Run: npm run blender -- art/vehicles/patrol_generic/scripts/build_vehicle.py -- <asset dir>
Writes source/<name>.blend, source/kinematics.json and source/manifest_base.json (export.py writes the package).
Renders are a separate step (render.py), so views can run side by side.
"""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import exterior  # noqa: E402
import interior  # noqa: E402
import roof_gun  # noqa: E402
import running_gear  # noqa: E402
import suspension as SU  # noqa: E402
import vehicle_lib as VL  # noqa: E402
from vehicle_lib import grow  # noqa: E402

import bpy  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSET = Path(args[0]).resolve() if args else HERE.parent
SPEC = VL.load_spec(ASSET)
S, D, WH = SPEC["suspension"], SPEC["dimensions"], SPEC["wheel"]
v = VL.Vehicle(SPEC, ASSET)

HB, HT = D["wheelbase"] / 2, D["track"] / 2
R, TW = WH["radius"], WH["width"]
ROOF, BELT = D["roof"], 1.375
CORNERS = {"fl": (HB, 1), "fr": (HB, -1), "rl": (-HB, 1), "rr": (-HB, -1)}
SIDES = {"l": 1, "r": -1}


def half(u):
    """Half width of the body side at height u: near-vertical below the belt, leaning in above it."""
    return 1.07 if u <= BELT else 1.07 - 0.17 * (u - BELT) / (ROOF - BELT)


# ---------------------------------------------------------------- rig
v.bone("root", (0, 0, 0), None)
v.bone("body", (0, 0.70, 0), "root")
DOORS = {"fl": (0.87, 1), "fr": (0.87, -1), "rl": (-0.32, 1), "rr": (-0.32, -1)}
for k, (f, s) in DOORS.items():
    v.bone(f"door_{k}", (f, 1.2, s * 1.075))
v.bone("hood", (0.99, 1.38, 0))
v.bone("turret", (-0.42, ROOF, 0))
v.bone("socket_turret_weapon", (0.05, 2.16, 0), "turret")
roof_gun.rig(v, -0.42, ROOF)
STEER, COLUMN = (0.34, 1.28, 0.50), (-0.722, 0.692)          # wheel centre; column direction (fwd, up), square to the rim
v.bone("steering_wheel", STEER, axis=(*COLUMN, 0))
for k, s in SIDES.items():
    v.bone(f"wiper_{k}", (0.95, 1.40, s * 0.62), axis=(0.69, 0.72, 0))
    v.bone(f"mirror_{k}", (0.80, 1.50, s * 1.05))
    v.bone(f"jerrycan_{k}", (-2.40, 0.80, s * 0.68))
    v.bone(f"shackle_f{k}", (2.63, 0.71, s * 0.46))
    v.bone(f"shackle_r{k}", (-2.60, 0.68, s * 0.50))
v.bone("spare_wheel", (-2.38, 1.04, 0))
v.bone("cargo_box", (-2.02, 1.47, -0.42))
v.bone("cargo_bag", (-2.04, 1.47, 0.40))
v.bone("cargo_roll", (-1.60, 1.47, 0))
ANT = [(-1.33, 1.42, 1.03), (-1.34, 1.80, 1.03), (-1.36, 2.18, 1.03), (-1.45, 2.48, 1.03), (-1.54, 2.78, 1.03), (-1.63, 3.07, 1.03)]
for i in range(5):
    v.bone(f"antenna_{i + 1:02d}", ANT[i], "body" if i == 0 else f"antenna_{i:02d}")
v.bone("steering_rack", (HB - S["tieOffset"], S["tieUp"], 0))
v.bone("propshaft_f", (0.35, 0.52, 0), axis=(1, 0, 0))
v.bone("propshaft_r", (-0.35, 0.52, 0), axis=(1, 0, 0))

kp, links, wheels = S["kingpinLeft"], [], []
lp_u, lp_l = S["lowerPivot"]
up_u, up_l = S["upperPivot"]
cb_u, cb_l = S["coilBottom"]
ct_u, ct_l = S["coilTop"]
for k, (f, s) in CORNERS.items():
    front = k[0] == "f"
    e = -1 if front else 1                       # coils and toe links sit on the cabin side of each axle
    v.bone(f"arm_lower_{k}", (f, lp_u, s * lp_l))
    v.bone(f"arm_upper_{k}", (f, up_u, s * up_l))
    v.bone(f"upright_{k}", (f, R, s * kp))
    v.bone(f"wheel_{k}", (f, R, s * HT), f"upright_{k}")
    for t in () if "wreck" in SPEC else ("tyre", "flat"):                              # the rubber can sink or come off: one of the two has size 1, the other 0
        v.bone(f"wheel_{k}_{t}", (f, R, s * HT), f"wheel_{k}")
    top, bot = (f + e * S["coilOffset"], ct_u, s * ct_l), (f + e * S["coilOffset"], cb_u, s * cb_l)
    v.bone(f"damper_body_{k}", top)
    v.bone(f"damper_rod_{k}", bot, f"arm_lower_{k}")
    v.bone(f"spring_{k}", top, axis=tuple(b - a for a, b in zip(top, bot)))
    v.bone(f"halfshaft_{k}", (f, 0.52, s * 0.16), axis=(0, R - 0.52, s * 0.60))
    v.bone(f"target_shaft_{k}", (f, R, s * 0.76), f"upright_{k}")
    tie = f + e * S["tieOffset"]
    v.bone(f"tie_rod_{k}", (tie, S["tieUp"], s * S["tieInner"]), "steering_rack" if front else "body", axis=(0, 0, s))
    v.bone(f"target_tie_{k}", (tie, S["tieUp"], s * 0.76), f"upright_{k}")
    links += [{"bone": f"damper_body_{k}", "target": f"damper_rod_{k}"}, {"bone": f"damper_rod_{k}", "target": f"damper_body_{k}"},
              {"bone": f"spring_{k}", "target": f"damper_rod_{k}", "stretch": True},
              {"bone": f"halfshaft_{k}", "target": f"target_shaft_{k}", "stretch": True},
              {"bone": f"tie_rod_{k}", "target": f"target_tie_{k}", "stretch": True}]
    wheels.append({"name": k, "wheel": f"wheel_{k}", "upright": f"upright_{k}", "armLower": f"arm_lower_{k}", "armUpper": f"arm_upper_{k}",
                   "side": s, "steer": front, "drive": True, "handbrake": not front, "centre": VL.gltf((f, R, s * HT)), "radius": R, "width": TW,
                   **({} if "wreck" in SPEC else {"tyre": f"wheel_{k}_tyre", "flat": f"wheel_{k}_flat", "flatRadius": round(R * 0.775, 3), "rimRadius": round(WH["rimRadius"] + 0.012, 3)})})

# Interaction frames: seats (hip point), hands, feet, grips and door-side standing points for the enter and exit clips.
# Placed with seat_check.py. The gunner hangs from the turret ring and turns with it.
SEATS = {"driver": (-0.10, 0.95, 0.50, "fl"), "passenger": (-0.10, 0.95, -0.50, "fr"),
         "rear_l": (-0.88, 0.95, 0.60, "rl"), "rear_r": (-0.88, 0.95, -0.60, "rr"), "gunner": (-0.55, 1.61, 0, None)}
seats = []
for n, (f, u, l, door) in SEATS.items():
    v.bone(f"seat_{n}", (f, u, l), "turret" if n == "gunner" else "body")
    seats.append({"name": n, "node": f"seat_{n}", "door": f"door_{door}" if door else None, "entry": f"entry_{door}" if door else None})
for k, (hf, s) in DOORS.items():
    rear = hf - (0.99 if k[0] == "f" else 0.72)
    v.bone(f"handle_{k}", (rear, 1.28, s * 1.11), f"door_{k}")
    v.bone(f"entry_{k}", (rear + 0.35, 0, s * 1.65), "root")
    v.bone(f"step_{k}", (rear + 0.45, 0.52, s * 1.02))
    v.bone(f"grab_{k}", ((0.40, 1.72, s * 0.86) if k[0] == "f" else (-0.33, 1.70, s * 0.88)))
for k, s in SIDES.items():
    v.bone(f"hand_wheel_{k}", (STEER[0], STEER[1], STEER[2] + s * 0.19), "steering_wheel")
    v.bone(f"light_head_{k}", (2.36, 0.99, s * 0.78))
v.bone("foot_throttle", (0.825, 0.725, 0.40))
v.bone("foot_brake", (0.81, 0.78, 0.52))

# ---------------------------------------------------------------- body shell
ARCH_T, ARCH_B, ARCH_U = 0.38, 0.70, (1.12, 0.58)       # wheel opening: half length at top and bottom, heights
fa, ra = HB, -HB
WIN = {"f": [(-0.21, 1.82), (0.29, 1.82), (0.68, 1.43), (-0.21, 1.43)], "r": [(-1.06, 1.82), (-0.39, 1.82), (-0.39, 1.43), (-1.06, 1.43)]}
OPEN = {"f": [(-0.27, 1.88), (0.33, 1.88), (0.87, 1.36), (0.87, 0.68), (-0.27, 0.68)],
        "r": [(-1.13, 1.88), (-0.32, 1.88), (-0.32, 0.68), (-0.94, 0.68), (-1.13, 0.99)]}


def WIPE(l, b, s):
    """Point just off the outside of the windscreen (b 0 top .. 1 bottom). Parked, the wipers lie along the lower edge."""
    return (0.36 + 0.64 * b + 0.018, ROOF - 0.62 * b + 0.018, s * l)


exterior.build(v, SimpleNamespace(ROOF=ROOF, BELT=BELT, SIDES=SIDES, DOORS=DOORS, WIN=WIN, OPEN=OPEN, WRECK="wreck" in SPEC, half=half, grow=grow, WIPE=WIPE, ANT=ANT,
                                  fa=fa, ra=ra, ARCH_T=ARCH_T, ARCH_B=ARCH_B, TURRET=-0.42))

interior.build(v, SimpleNamespace(SEATS=SEATS, SIDES=SIDES, DOORS=DOORS, STEER=STEER, COLUMN=COLUMN, ROOF=ROOF, half=half, grow=grow, WIN=WIN))

# ---------------------------------------------------------------- chassis and running gear
running_gear.chassis(v, HB, S)
running_gear.engine_bay(v)
v.cyl("rack_bar", (HB - S["tieOffset"], S["tieUp"], -S["tieInner"]), (HB - S["tieOffset"], S["tieUp"], S["tieInner"]), 0.016, "steering_rack", "shaft", 10)
v.cyl("rack_tube", (HB - S["tieOffset"], S["tieUp"], -0.22), (HB - S["tieOffset"], S["tieUp"], 0.22), 0.03, colour="steel")

for k, (f, s) in CORNERS.items():
    front = k[0] == "f"
    e = -1 if front else 1
    running_gear.wheel(v, f"wheel_{k}", (f, R, s * HT), f"wheel_{k}", s, R, TW, WH["rimRadius"], None if "wreck" in SPEC else f"wheel_{k}_tyre")
    if "wreck" not in SPEC:
        running_gear.flat_tyre(v, f"wheel_{k}", (f, R, s * HT), f"wheel_{k}_flat", s, R, TW, WH["rimRadius"])
    L = lambda u, l: (f, u, s * l)                                                      # noqa: E731
    sp, su = S["lowerSpread"], S["upperSpread"]
    lb, ub = S["lowerBallUp"], S["upperBallUp"]
    for g in (1, -1):
        v.pipe(f"lower_{k}{g}", [(f + g * sp, lp_u, s * lp_l), (f + g * 0.02, lb, s * kp)], 0.024, f"arm_lower_{k}", "steel")
        v.pipe(f"upper_{k}{g}", [(f + g * su, up_u, s * up_l), (f + g * 0.02, ub, s * kp)], 0.017, f"arm_upper_{k}", "steel")
        v.cyl(f"lower_bush_{k}{g}", (f + g * sp - .035, lp_u, s * lp_l), (f + g * sp + .035, lp_u, s * lp_l), 0.036, f"arm_lower_{k}", "rubber", 12)
        v.cyl(f"upper_bush_{k}{g}", (f + g * su - .03, up_u, s * up_l), (f + g * su + .03, up_u, s * up_l), 0.028, f"arm_upper_{k}", "rubber", 12)
        v.box(f"lower_mount_{k}{g}", (f + g * sp, 0.52, s * (lp_l - .015)), (0.085, 0.22, 0.05), colour="dark")
        v.box(f"upper_mount_{k}{g}", (f + g * su, up_u, s * (up_l - .03)), (0.08, 0.07, 0.06), colour="dark")
    v.box(f"lower_plate_{k}", (f + e * 0.05, cb_u - .012, s * cb_l), (0.20, 0.02, 0.09), f"arm_lower_{k}", "steel")
    v.box(f"knuckle_{k}", L((lb + ub) / 2, kp - .012), (0.09, ub - lb + .03, 0.05), f"upright_{k}", "steel", 0.012)
    v.cyl(f"brake_disc_{k}", L(R, kp + .035), L(R, kp + .055), 0.214, f"wheel_{k}", "steel", 18)
    v.box(f"caliper_{k}", (f - e * 0.17, R + .02, s * (kp + .045)), (0.08, 0.15, 0.06), f"upright_{k}", "dark", 0.012)
    v.cyl(f"dust_shield_{k}", L(R, kp + .018), L(R, kp + .026), 0.232, f"upright_{k}", "dark", 20)            # closes the view through the rim
    v.weighted(v.lathe(f"drum_{k}", L(R, kp), [(0.232, .022), (0.232, HT - kp - .012), (0.228, HT - kp - .012), (0.228, .022)], f"upright_{k}", "dark", 20, s))
    v.cyl(f"stub_{k}", L(R, kp - .05), L(R, HT), 0.04, f"wheel_{k}", "steel")
    # coilover: body above, rod below, coil stretches between them
    top, bot = (f + e * S["coilOffset"], ct_u, s * ct_l), (f + e * S["coilOffset"], cb_u, s * cb_l)
    at = lambda t: tuple(a + (b - a) * t for a, b in zip(top, bot))                       # noqa: E731
    v.cyl(f"damper_tube_{k}", at(0), at(.60), 0.028, f"damper_body_{k}", "dark", 14)
    v.cyl(f"damper_seat_{k}", at(.02), at(.045), 0.062, f"damper_body_{k}", "steel", 18)
    v.cyl(f"damper_rod_m_{k}", at(.42), at(1), 0.012, f"damper_rod_{k}", "lamp", 10)
    v.cyl(f"damper_cup_{k}", at(.90), at(.925), 0.062, f"damper_rod_{k}", "steel", 18)
    v.box(f"coil_tower_{k}", (top[0], ct_u + .01, s * (ct_l - .02)), (0.17, 0.05, 0.14), colour="dark", bevel=0.01)
    A, B = VL.W(*at(.045)), VL.W(*at(.90))
    ax = (B - A).normalized()
    x = ax.orthogonal().normalized()
    y = ax.cross(x)
    pts = []
    for i in range(6 * 7 + 1):
        p = A + (B - A) * i / 42 + (x * math.cos(i * math.pi / 3.5) + y * math.sin(i * math.pi / 3.5)) * S["coilRadius"]
        pts.append((-p.y, p.z, p.x))
    v.pipe(f"coil_{k}", pts, 0.0085, f"spring_{k}", "spring", 5)
    v.cyl(f"shaft_{k}", (f, 0.52, s * 0.16), L(R, 0.76), 0.02, f"halfshaft_{k}", "shaft", 12)
    v.cyl(f"boot_i_{k}", (f, 0.52, s * 0.15), (f, 0.517, s * 0.24), 0.048, f"halfshaft_{k}", "rubber", 14, r2=0.026)
    v.cyl(f"boot_o_{k}", (f, 0.494, s * 0.67), L(R, 0.76), 0.026, f"halfshaft_{k}", "rubber", 14, r2=0.045)
    tie = f + e * S["tieOffset"]
    v.cyl(f"tie_{k}", (tie, S["tieUp"], s * S["tieInner"]), (tie, S["tieUp"], s * 0.76), 0.012, f"tie_rod_{k}", "shaft", 10)
    v.box(f"steer_arm_{k}", (f + e * S["tieOffset"] / 2, S["tieUp"], s * 0.77), (S["tieOffset"] + .03, 0.03, 0.03), f"upright_{k}", "steel")
# spare: outer face to the rear
running_gear.wheel(v, "spare", (0, 0, 0), "spare_wheel", 1, R, TW, WH["rimRadius"])
v.cyl("spare_back", (0, 0, -0.06), (0, 0, -0.05), 0.225, "spare_wheel", "dark", 24)
from mathutils import Matrix  # noqa: E402
for o in v.parts:
    if o.name.startswith("spare_"):
        o.data.transform(Matrix.Translation(VL.W(-2.59, 1.04, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
v.box("spare_bracket", (-2.41, 1.04, 0), (0.08, 0.26, 0.26), colour="dark")

if "wreck" in SPEC:                                                                    # burnt-out variant: strip, tear and bend the parts
    import wreck  # noqa: E402
    wreck.apply(v, SPEC)

# ---------------------------------------------------------------- output
groups = {}
for o in v.parts:                                                                      # where the triangles go
    g = o.name.split("_")[0].rstrip("0123456789-.")
    groups[g] = groups.get(g, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
big = sorted(((sum(len(p.vertices) - 2 for p in o.data.polygons), o.name) for o in v.parts), reverse=True)[:14 if "all" not in sys.argv else 90]
print("[largest] " + ", ".join(f"{n} {k}" for k, n in big), flush=True)
print("[triangles] " + ", ".join(f"{k} {n}" for k, n in sorted(groups.items(), key=lambda x: -x[1])[:26]), flush=True)
v.assemble()
tris, bounds = v.triangles(), v.bounds()
glb = f"{SPEC['name']}_lod0.glb"
v.save()
(v.source / "kinematics.json").write_text(json.dumps(SU.table(S, R)))

kin = SU.table(S, R)
deg = lambda b, axis, lo, hi, **k: {"bone": b, "axis": axis, "minDeg": lo, "maxDeg": hi, **k}            # noqa: E731
joints = [deg(f"door_{k}", [0, 1, 0], *((0, 68) if s < 0 else (-68, 0)), kind="door") for k, (_, s) in DOORS.items()]
joints += [deg("hood", [1, 0, 0], -55, 0, kind="hood"), deg("turret", [0, 1, 0], -180, 180, kind="turret", continuous=True),
           deg("mg_yaw", [0, 1, 0], -roof_gun.YAW, roof_gun.YAW, kind="turret"), deg("mg_pitch", [1, 0, 0], -roof_gun.UP, roof_gun.DOWN, kind="gun"),
           deg("steering_wheel", [0, 1, 0], -450, 450, kind="steering"),
           deg("wiper_l", [0, 1, 0], -80, 0, kind="wiper"), deg("wiper_r", [0, 1, 0], 0, 80, kind="wiper")]
swing = lambda b, hz, z, lever, lim, kind="mount": {"bones": [b], "kind": kind, "hz": hz, "damping": z, "leverM": lever, "maxDeg": lim}  # noqa: E731
secondary = [{"bones": [f"antenna_{i:02d}" for i in range(1, 6)], "weights": [0.10, 0.16, 0.22, 0.26, 0.26], "kind": "whip", "hz": 1.25, "damping": 0.07, "leverM": 1.1, "maxDeg": 60},
             {"bones": [f"antenna_{i:02d}" for i in range(1, 6)], "weights": [0.5, 0.35, -0.35, -0.75, -0.75], "kind": "whip", "hz": 4.6, "damping": 0.06, "leverM": 0.45, "maxDeg": 14}]
secondary += [swing(f"mirror_{k}", 9.0, 0.10, 0.18, 1.6) for k in "lr"]
secondary += [swing(f"shackle_{a}{b}", 2.1, 0.22, 0.056, 50, "hang") for a in "fr" for b in "lr"]
secondary += [swing(f"jerrycan_{k}", 6.0, 0.18, 0.25, 2.0) for k in "lr"]
secondary += [swing("spare_wheel", 7.5, 0.15, 0.25, 0.8), swing("cargo_box", 4.5, 0.25, 0.2, 2.0), swing("cargo_bag", 3.2, 0.25, 0.15, 5.0), swing("cargo_roll", 3.8, 0.25, 0.15, 4.0)]
manifest = {
    "manifestVersion": 1, "id": SPEC["id"], "type": "vehicle", "version": SPEC["version"], "vehicleClass": SPEC["vehicleClass"],
    "files": {"lods": [{"level": 0, "file": glb}]},
    "skeleton": {"root": "root", "boneCount": len(v.bones)},
    "nodes": sorted(n for n in v.bones if n.startswith(("seat_", "entry_", "handle_", "step_", "grab_", "hand_", "foot_", "light_", "socket_"))),
    "vehicle": {
        "body": "body", "wheelbase": D["wheelbase"], "track": D["track"], "bounds": bounds,
        "wheels": wheels,
        "suspension": {"type": S["type"], "bump": S["bump"], "droop": S["droop"], "steerMaxDeg": S["steerMaxDeg"], "kinematics": kin,
                       "steering": {"rack": "steering_rack", "armM": S["tieOffset"], "wheel": "steering_wheel", "wheelRatio": 14}},
        "links": links, "propshafts": [{"bone": "propshaft_f", "ratio": 3.9}, {"bone": "propshaft_r", "ratio": 3.9}],
        "joints": joints, "secondary": secondary, "seats": seats, "tuning": SPEC["tuning"]},
    "triangles": tris,
    "provenance": {"sources": [f"Authored in this repo by script (art/vehicles/{ASSET.name}/scripts)"], "license": "Project-owned",
                   "authoredWith": f"Blender {bpy.app.version_string}", "notes": ["Geometry, textures and paint patterns are generated by our own scripts; reference images were only looked at."]}}
(v.source / "manifest_base.json").write_text(json.dumps(manifest, indent=2) + "\n")               # export.py adds the files
print(f"[{SPEC['name']}] tris {tris} bones {len(v.bones)} parts bounds {bounds}", flush=True)
