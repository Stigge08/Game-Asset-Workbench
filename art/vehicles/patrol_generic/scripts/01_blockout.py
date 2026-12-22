"""Vehicle stage 01: moving blockout. Simple shapes at final proportions on the final rig.

Run: npm run blender -- art/vehicles/patrol_generic/scripts/01_blockout.py -- <asset dir>
Writes source/<name>_blockout.blend, export/<name>_lod0.glb and export/manifest.json.
Renders are a separate step (render.py), so views can run side by side.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import suspension as SU  # noqa: E402
import vehicle_lib as VL  # noqa: E402

import bpy  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSET = Path(args[0]).resolve() if args else HERE.parent
SPEC = json.loads((ASSET / "vehicle.json").read_text())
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
                   "side": s, "steer": front, "drive": True, "handbrake": not front, "centre": VL.gltf((f, R, s * HT)), "radius": R, "width": TW})

# Interaction frames: seats (hip point), hands, feet, grips and door-side standing points for the enter and exit clips.
# Placed with seat_check.py. The gunner hangs from the turret ring and turns with it.
SEATS = {"driver": (-0.10, 0.95, 0.50, "fl"), "passenger": (-0.10, 0.95, -0.50, "fr"),
         "rear_l": (-0.88, 0.95, 0.60, "rl"), "rear_r": (-0.88, 0.95, -0.60, "rr"), "gunner": (-0.50, 1.61, 0, None)}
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


def grow(poly, d):
    """Offset a convex polygon outward by d (negative shrinks it)."""
    import mathutils
    V = mathutils.Vector
    pts = [V(p) for p in poly]
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))
    sg = 1 if area > 0 else -1
    out = []
    for i, p in enumerate(pts):
        a, b = (p - pts[i - 1]).normalized(), (pts[(i + 1) % len(pts)] - p).normalized()
        na, nb = V((a.y, -a.x)) * sg, V((b.y, -b.x)) * sg
        m = (na + nb).normalized()
        q = p + m * d / m.dot(na)
        out.append((q.x, q.y))
    return out


def WIPE(l, b, s):
    """Point just off the outside of the windscreen (b 0 top .. 1 bottom). Parked, the wipers lie along the lower edge."""
    return (0.36 + 0.64 * b + 0.014, ROOF - 0.62 * b + 0.014, s * l)


for k, s in SIDES.items():
    side = lambda a, b, s=s: (a, b, s * half(b))                                     # noqa: E731
    inn = (0, 0, -s)
    cab = [(-1.275, ROOF), (0.36, ROOF), (1.0, 1.33), (1.0, 0.664), (fa - ARCH_B, 0.58), (ra + ARCH_B, 0.58), (-1.27, 1.12), (-1.275, 1.12)]
    v.sheet(f"cab_{k}", cab, side, inn, 0.05, holes=(OPEN["f"], OPEN["r"]), cuts=(BELT,))
    v.sheet(f"bed_{k}", [(-2.38, BELT), (-1.275, BELT), (-1.275, 1.12), (ra - ARCH_T, 1.12), (ra - ARCH_B, 0.58), (-2.38, 0.58)], side, inn, 0.04)
    v.sheet(f"fender_{k}", [(1.0, 1.33), (1.0, 0.664), (fa - ARCH_T, 1.12), (fa + ARCH_T, 1.12), (2.27, 0.715), (2.27, 1.19)], side, inn, 0.04)
    v.box(f"bed_panel_{k}", (-1.86, 1.24, s * 1.072), (0.95, 0.19, 0.012))
    # fender top, wheel-house walls
    v.sheet(f"fender_top_{k}", [(1.0, 0.80), (2.27, 0.80), (2.27, 1.07), (1.0, 1.07)],
            lambda a, b, s=s: (a, 1.33 - 0.14 * (a - 1.0) / 1.27, s * b), (0, -1, 0), 0.03)
    v.box(f"well_f_{k}", (1.62, 0.92, s * 0.445), (1.28, 0.52, 0.02), colour="dark", bevel=0)
    # The rear wheel house stops at its sloped front wall, clear of the rear seats.
    v.sheet(f"well_r_{k}", [(-2.35, 1.16), (-2.35, 0.65), (-0.985, 0.65), (-1.265, 1.13), (-1.265, 1.16)], lambda a, b, s=s: (a, b, s * 0.49), (0, 0, s), 0.02, colour="dark", bevel=0)
    v.box(f"well_top_r_{k}", (-1.81, 1.15, s * 0.77), (1.08, 0.02, 0.56), colour="dark", bevel=0)
    for ax, c, g in (("f", fa, -1), ("r", ra, 1)):                                     # sloped wall between wheel house and cab
        v.sheet(f"well_slope_{ax}{k}", [(0, 0.49), (1, 0.49), (1, 1.05), (0, 1.05)],
                lambda t, b, s=s, c=c, g=g: (c + g * (ARCH_T + (ARCH_B - ARCH_T) * t), 1.13 - 0.55 * t, s * b), (g, 0.6, 0), 0.02, colour="dark", bevel=0)
    for ax, c in (("f", fa), ("r", ra)):                                               # flares
        path = [(c - ARCH_B - 0.02, 0.56), (c - ARCH_T - 0.015, 1.135), (c + ARCH_T + 0.015, 1.135), (c + ARCH_B + 0.02, 0.56)]
        lip = [(c + ARCH_B - 0.035, 0.56), (c + ARCH_T - 0.012, 1.09), (c - ARCH_T + 0.012, 1.09), (c - ARCH_B + 0.035, 0.56)]
        v.sheet(f"flare_{ax}{k}", path + lip, lambda a, b, s=s: (a, b, s * 1.135), (0, 0, -s), 0.09, colour="dark")
    # doors
    for ax in "fr":
        d = f"door_{ax}{k}"
        v.sheet(d, grow(OPEN[ax], -0.007), side, inn, 0.055, bone=d, holes=(WIN[ax],), cuts=(BELT,))
        v.sheet(f"{d}_glass", grow(WIN[ax], 0.012), lambda a, b, s=s: (a, b, s * (half(b) - 0.022)), inn, 0.012, bone=d, colour="glass", bevel=0)
        x0, x1 = (-0.18, 0.80) if ax == "f" else (-0.92, -0.40)
        v.box(f"{d}_plate", ((x0 + x1) / 2, 0.98, s * 1.074), (x1 - x0, 0.44, 0.014), bone=d)
        hx = DOORS[ax + k][0] - (0.99 if ax == "f" else 0.72)
        v.box(f"{d}_handle", (hx, 1.28, s * 1.095), (0.13, 0.025, 0.03), bone=d, colour="dark")
        for u in (0.86, 1.14):
            v.cyl(f"{d}_hinge{u}", (DOORS[ax + k][0] + 0.012, u - 0.05, s * 1.085), (DOORS[ax + k][0] + 0.012, u + 0.05, s * 1.085), 0.016, colour="paint", segs=10)
    # mirrors, running boards, rails, lamps, shackles, jerry cans
    v.pipe(f"mirror_arm_{k}", [(0.80, 1.63, s * 0.98), (0.84, 1.62, s * 1.18)], 0.012, f"mirror_{k}")
    v.pipe(f"mirror_arm2_{k}", [(0.90, 1.40, s * 1.05), (0.84, 1.46, s * 1.18)], 0.012, f"mirror_{k}")
    v.box(f"mirror_head_{k}", (0.84, 1.54, s * 1.23), (0.075, 0.29, 0.18), f"mirror_{k}", "dark", 0.02)
    v.box(f"board_{k}", (0, 0.49, s * 1.02), (1.86, 0.05, 0.20), colour="dark", bevel=0.008)
    for f in (-0.6, 0, 0.6):
        v.box(f"board_arm_{k}{f}", (f, 0.51, s * 0.70), (0.06, 0.04, 0.64), colour="dark")
    v.pipe(f"roof_rail_{k}", [(-1.10, 1.95, s * 0.80), (-1.10, 2.01, s * 0.80), (0.16, 2.01, s * 0.80), (0.16, 1.95, s * 0.80)], 0.013)
    v.pipe(f"bed_rail_{k}", [(-2.28, 1.37, s * 1.0), (-2.28, 1.54, s * 1.0), (-1.34, 1.54, s * 1.0), (-1.34, 1.37, s * 1.0)], 0.014)
    v.pipe(f"bed_rail_mid_{k}", [(-1.82, 1.37, s * 1.0), (-1.82, 1.54, s * 1.0)], 0.012)
    v.box(f"lamp_box_{k}", (2.30, 0.99, s * 0.78), (0.09, 0.27, 0.27), colour="dark", bevel=0.03)
    v.cyl(f"lamp_{k}", (2.32, 0.99, s * 0.78), (2.36, 0.99, s * 0.78), 0.095, colour="lamp", segs=24, bevel=0.01)
    for o in (-0.035, 0.035):
        v.pipe(f"lamp_guard_{k}{o}", [(2.345, 0.86, s * (0.78 + o)), (2.375, 0.88, s * (0.78 + o)), (2.375, 1.10, s * (0.78 + o)), (2.345, 1.12, s * (0.78 + o))], 0.006, segs=6)
    v.box(f"indicator_{k}", (2.275, 0.99, s * 0.985), (0.03, 0.12, 0.065), colour="amber")
    v.box(f"tail_{k}", (-2.39, 0.99, s * 0.96), (0.04, 0.28, 0.14), colour="dark")
    v.box(f"tail_stop_{k}", (-2.413, 1.055, s * 0.96), (0.02, 0.10, 0.10), colour="red")
    v.box(f"tail_ind_{k}", (-2.413, 0.925, s * 0.96), (0.02, 0.10, 0.10), colour="amber")
    v.box(f"spot_{k}", (0.27, 1.99, s * 0.62), (0.08, 0.09, 0.14), colour="dark", bevel=0.015)
    v.cyl(f"spot_lens_{k}", (0.31, 1.99, s * 0.62), (0.316, 1.99, s * 0.62), 0.036, colour="lamp")
    for e, f0, u0, l0, sg in (("f", 2.63, 0.71, 0.46, 1), ("r", -2.60, 0.68, 0.50, -1)):
        v.box(f"lug_{e}{k}", (f0 - sg * 0.02, u0 + 0.02, s * l0), (0.09, 0.09, 0.03), colour="steel")
        v.ring(f"shackle_{e}{k}", (f0, u0 - 0.055, s * l0), 0.05, 0.012, "left", f"shackle_{e}{k}", "red", 16, 8)
    v.box(f"can_{k}", (-2.47, 1.03, s * 0.68), (0.14, 0.44, 0.31), f"jerrycan_{k}", "fabric", 0.025)
    v.box(f"can_handle_{k}", (-2.47, 1.262, s * 0.68), (0.03, 0.03, 0.18), f"jerrycan_{k}", "dark")
    v.box(f"can_tray_{k}", (-2.46, 0.79, s * 0.68), (0.19, 0.025, 0.36), colour="dark")
    v.box(f"can_strap_{k}", (-2.47, 0.95, s * 0.68), (0.155, 0.03, 0.33), colour="dark")
    # wipers, along the glass
    v.pipe(f"wiper_arm_{k}", [WIPE(0.62, 0.915, s), WIPE(0.40, 0.835, s)], 0.006, f"wiper_{k}", segs=6)
    v.pipe(f"wiper_blade_{k}", [WIPE(0.53, 0.852, s), WIPE(0.10, 0.80, s)], 0.007, f"wiper_{k}", "rubber", 6)

v.sheet("roof", [(-1.275, -0.90), (0.36, -0.90), (0.36, 0.90), (-1.275, 0.90)], lambda a, b: (a, ROOF, b), (0, -1, 0), 0.05,
        holes=([(-0.42 + 0.425 * __import__("math").cos(t * 0.19635), 0.425 * __import__("math").sin(t * 0.19635)) for t in range(32)],), bevel=0.012)
ws = lambda a, b: (0.36 + 0.64 * b, ROOF - 0.62 * b, a)                                  # noqa: E731  windscreen plane, b 0 top .. 1 bottom
v.sheet("windscreen_frame", [(-0.90, 0), (0.90, 0), (1.07, 1), (-1.07, 1)], ws, (-0.7, -0.7, 0), 0.05,
        holes=[[(s * 0.05, 0.11), (s * 0.78, 0.11), (s * 0.90, 0.80), (s * 0.05, 0.80)] for s in (1, -1)])
for s in (1, -1):
    v.sheet(f"windscreen_{s}", [(s * 0.04, 0.095), (s * 0.79, 0.095), (s * 0.915, 0.815), (s * 0.04, 0.815)],
            lambda a, b: tuple(x + y for x, y in zip(ws(a, b), (-0.014, -0.014, 0))), (-0.7, -0.7, 0), 0.012, colour="glass", bevel=0)
v.sheet("cab_rear", [(-0.50, 0.60), (0.50, 0.60), (0.50, 1.13), (1.07, 1.13), (1.07, BELT), (0.90, ROOF), (-0.90, ROOF), (-1.07, BELT), (-1.07, 1.13), (-0.50, 1.13)], lambda a, b: (-1.275, b, a), (1, 0, 0), 0.04)
v.box("cab_floor", (-0.13, 0.605, 0), (2.26, 0.03, 1.02), colour="interior", bevel=0)
for s in (1, -1):
    v.box(f"cab_floor_{s}", (0, 0.605, s * 0.78), (1.86, 0.03, 0.54), colour="interior", bevel=0)
v.box("firewall", (0.985, 0.97, 0), (0.03, 0.74, 2.0), colour="interior", bevel=0)
v.sheet("tail_panel", [(-1.07, 0.58), (1.07, 0.58), (1.07, BELT), (-1.07, BELT)], lambda a, b: (-2.38, b, a), (1, 0, 0), 0.04)
v.box("bed_floor", (-1.83, 1.17, 0), (1.08, 0.03, 2.05), bevel=0)
v.box("cargo_pad", (-1.82, 1.32, 0), (0.98, 0.29, 1.90), colour="fabric", bevel=0.03)
# front end
v.sheet("front_panel", [(-1.07, 0.60), (1.07, 0.60), (1.07, 1.19), (0.80, 1.22), (-0.80, 1.22), (-1.07, 1.19)], lambda a, b: (2.27, b, a), (-1, 0, 0), 0.04,
        holes=([(-0.48, 0.88), (0.48, 0.88), (0.48, 1.12), (-0.48, 1.12)],))
for i in range(5):
    v.box(f"grille_{i}", (2.25, 0.905 + i * 0.047, 0), (0.05, 0.012, 0.95), colour="dark", bevel=0, rot=(0, 25, 0))
v.sheet("hood_top", [(1.0, -0.82), (2.10, -0.82), (2.10, 0.82), (1.0, 0.82)], lambda a, b: (a, 1.395 - 0.115 * (a - 1.0) / 1.1, b), (0, -1, 0), 0.03, bone="hood")
v.sheet("hood_nose", [(-0.82, 0), (0.82, 0), (0.82, 1), (-0.82, 1)], lambda a, b: (2.10 + 0.16 * b, 1.28 - 0.055 * b, a), (0, -1, 0), 0.03, bone="hood")
for s in (1, -1):
    v.sheet(f"hood_side_{s}", [(1.0, 0), (2.10, 0), (2.26, 0), (2.26, 1), (2.10, 1), (1.0, 1)],
            lambda a, b, s=s: (a, (1.395 - 0.115 * (a - 1) / 1.1 if a <= 2.1 else 1.28 - 0.055 * (a - 2.1) / 0.16) - b * (0.085 if a < 1.1 else 0.10 if a < 2.2 else 0.06), s * 0.82),
            (0, 0, -s), 0.025, bone="hood")
    v.box(f"hood_latch_{s}", (2.16, 1.275, s * 0.62), (0.10, 0.03, 0.05), "hood", "dark")
v.box("hood_bulge", (1.50, 1.36, 0), (0.92, 0.05, 0.74), "hood", bevel=0.015, rot=(0, 6, 0), top=(0.96, 0.9))
for i in range(6):
    v.box(f"hood_vent_{i}", (1.36 + i * 0.065, 1.392 - i * 0.0068, 0), (0.03, 0.012, 0.58), "hood", "dark", 0)
v.box("cowl", (1.0, 1.345, 0), (0.08, 0.05, 1.98))
# bumpers, winch, bull bar
v.sheet("bumper_f", [(2.27, -1.06), (2.44, -1.06), (2.60, -0.72), (2.60, 0.72), (2.44, 1.06), (2.27, 1.06)], lambda a, b: (a, 0.82, b), (0, -1, 0), 0.27, bevel=0.02)
v.box("winch", (2.60, 0.68, 0), (0.05, 0.14, 0.38), colour="dark", bevel=0.01)
v.cyl("winch_drum", (2.625, 0.68, -0.15), (2.625, 0.68, 0.15), 0.035, colour="steel")
v.pipe("bull_bar", [(2.55, 0.82, 0.36), (2.44, 1.13, 0.34), (2.44, 1.13, -0.34), (2.55, 0.82, -0.36)], 0.022, segs=12)
v.pipe("bull_bar_mid", [(2.495, 0.97, 0.35), (2.495, 0.97, -0.35)], 0.018)
for s in (1, -1):
    v.box(f"bumper_r_{s}", (-2.45, 0.665, s * 0.71), (0.24, 0.20, 0.70), bevel=0.02)
v.box("bumper_r_mid", (-2.38, 0.665, 0), (0.08, 0.20, 0.80), bevel=0.01)       # recessed: the spare hangs in front of it
# snorkel
v.pipe("snorkel", [(1.13, 1.20, -1.07), (1.02, 1.36, -1.10), (0.42, 1.98, -0.94), (0.40, 2.10, -0.94)], 0.038, segs=14)
v.box("snorkel_head", (0.38, 2.14, -0.94), (0.14, 0.14, 0.11), colour="dark", bevel=0.02)
# antenna
v.cyl("antenna_mount", (-1.33, 1.36, 1.03), (-1.33, 1.44, 1.03), 0.022)
for i in range(5):
    v.cyl(f"antenna_seg_{i}", ANT[i], ANT[i + 1], (0.011, 0.009, 0.006, 0.005, 0.004)[i], f"antenna_{i + 1:02d}", segs=8, r2=(0.009, 0.007, 0.005, 0.004, 0.003)[i])
# cargo
v.box("cargo_box_m", (-2.02, 1.59, -0.42), (0.37, 0.24, 0.62), "cargo_box", "paint", 0.015)
v.box("cargo_bag_m", (-2.04, 1.565, 0.40), (0.33, 0.19, 0.72), "cargo_bag", "fabric", 0.07)
v.cyl("cargo_roll_m", (-1.60, 1.585, -0.72), (-1.60, 1.585, 0.72), 0.12, "cargo_roll", "fabric", 20, bevel=0.03)
for l in (-0.42, 0.42):
    v.cyl(f"cargo_strap_{l}", (-1.60, 1.585, l - 0.02), (-1.60, 1.585, l + 0.02), 0.124, "cargo_roll", "dark", 20)
# turret: ring, open-back shield with a gun slot
v.lathe("turret_ring_fixed", (0, 0, 0), [(0.435, 0), (0.525, 0), (0.525, 0.03), (0.435, 0.03)], "body", "dark", 40, closed=True).data.transform(
    __import__("mathutils").Matrix.Translation(VL.W(-0.42, ROOF, 0)) @ __import__("mathutils").Matrix.Rotation(-1.5707963, 4, "Y"))
v.lathe("turret_ring", (0, 0, 0), [(0.43, 0.03), (0.51, 0.03), (0.51, 0.07), (0.43, 0.07)], "turret", "steel", 40, closed=True).data.transform(
    __import__("mathutils").Matrix.Translation(VL.W(-0.42, ROOF, 0)) @ __import__("mathutils").Matrix.Rotation(-1.5707963, 4, "Y"))
PLAN = [(-0.30, 0.55), (0.24, 0.55), (0.53, 0.26), (0.53, 0.10)]
for s in (1, -1):
    for i, (a, b) in enumerate(zip(PLAN, PLAN[1:])):
        import math
        n = (b[1] - a[1], -(b[0] - a[0]))
        ln = math.hypot(*n)
        out = (n[0] / ln, n[1] / ln)                                        # inboard direction in plan
        L = math.dist(a, b)
        fn = lambda t, u, a=a, b=b, L=L, s=s, out=out: (-0.42 + a[0] + (b[0] - a[0]) * t / L + out[0] * 0.08 * (u - 2.02),   # noqa: E731
                                                       u, s * (a[1] + (b[1] - a[1]) * t / L + out[1] * 0.08 * (u - 2.02)))
        win = ([(L / 2 - 0.125, 2.19), (L / 2 + 0.125, 2.19), (L / 2 + 0.125, 2.36), (L / 2 - 0.125, 2.36)],) if L > 0.3 else ()
        v.sheet(f"shield_{s}{i}", [(-0.012, 2.02), (L + 0.012, 2.02), (L + 0.004, 2.41), (-0.004, 2.41)], fn, (out[0], 0, s * out[1]), 0.02, bone="turret", holes=win)
        if win:
            v.sheet(f"shield_glass_{s}{i}", win[0], lambda t, u, fn=fn, out=out, s=s: tuple(x + y * 0.006 for x, y in zip(fn(t, u), (out[0], 0, s * out[1]))),
                    (out[0], 0, s * out[1]), 0.01, bone="turret", colour="glass", bevel=0)
v.box("shield_sill", (0.115, 2.08, 0), (0.02, 0.12, 0.20), "turret")
v.cyl("mount_post", (0.05, 2.02, 0), (0.05, 2.14, 0), 0.03, "turret", "steel")

# ---------------------------------------------------------------- interior blockout
for n, (f, u, l, door) in SEATS.items():
    if n == "gunner":
        v.box("gunner_strap", (f - 0.045, u - 0.12, 0), (0.18, 0.02, 0.38), "turret", "fabric", rot=(0, 55, 0))
        v.box("gunner_step", (f + 0.03, 0.645, 0), (0.46, 0.05, 0.50), colour="dark", bevel=0.01)
        for s in (1, -1):
            v.pipe(f"gunner_sling_{s}", [(f - 0.045, u - 0.12, s * 0.19), (f - 0.02, ROOF + 0.045, s * 0.42)], 0.008, "turret", segs=6)
        continue
    rear = n.startswith("rear")
    base = u - 0.15 - 0.62
    v.box(f"seat_base_{n}", (f + (0.10 if rear else 0.06), 0.62 + base / 2, l), (0.32 if rear else 0.40, base, 0.40), colour="interior", bevel=0.02)
    v.box(f"seat_cushion_{n}", (f + 0.08, u - 0.10, l), (0.48, 0.10, 0.44), colour="fabric", bevel=0.03, rot=(0, -9, 0))
    # Set back far enough for a plate carrier; the rear ones are thinner and steeper, against the cab wall.
    v.box(f"seat_back_{n}", (f - (0.23 if rear else 0.245), u + 0.26, l), (0.06 if rear else 0.09, 0.62, 0.42), colour="fabric", bevel=0.025, rot=(0, -5 if rear else -9, 0), top=(1, 0.86))
v.box("dash", (0.72, 1.20, 0), (0.28, 0.26, 1.92), colour="interior", bevel=0.03)
v.pipe("steering_column", [(STEER[0] - 0.80 * COLUMN[0], STEER[1] - 0.80 * COLUMN[1], 0.50), (STEER[0] - 0.01 * COLUMN[0], STEER[1] - 0.01 * COLUMN[1], 0.50)], 0.022)
rim = v.ring("steering_rim", (0, 0, 0), 0.19, 0.014, "up", "steering_wheel", "dark", 28, 8)
M = __import__("mathutils").Matrix
rim.data.transform(M.Translation(VL.W(*STEER)) @ VL.W(0, 1).rotation_difference(VL.W(*COLUMN)).to_matrix().to_4x4())
v.pipe("steering_spoke", [(STEER[0], 1.28, 0.31), (STEER[0], 1.28, 0.69)], 0.012, "steering_wheel")
v.pipe("steering_spoke2", [STEER, (STEER[0] - 0.19 * COLUMN[1], STEER[1] + 0.19 * COLUMN[0], 0.50)], 0.012, "steering_wheel")
v.box("pedal_throttle", (0.826, 0.7265, 0.40), (0.02, 0.14, 0.05), colour="dark", rot=(0, 58, 0))
v.box("pedal_brake", (0.82, 0.77, 0.52), (0.02, 0.08, 0.09), colour="dark", rot=(0, 50, 0))
v.box("tunnel", (0.55, 0.72, 0), (0.80, 0.20, 0.34), colour="interior", bevel=0.03)

# ---------------------------------------------------------------- chassis and running gear
for s in (1, -1):
    # Rails kick up over both axles: the half shafts and tie rods pass under them through full travel.
    line = [(-2.33, 0.66), (-HB + 0.42, 0.66), (-HB + 0.62, 0.525), (HB - 0.62, 0.525), (HB - 0.42, 0.66), (2.32, 0.66)]
    v.sheet(f"rail_{s}", [(a, b + 0.055) for a, b in line] + [(a, b - 0.055) for a, b in reversed(line)], lambda a, b, s=s: (a, b, s * 0.395), (0, 0, -s), 0.07,
            colour="dark")
for f, u in ((-2.28, 0.66), (-0.8, 0.525), (0, 0.555), (0.85, 0.525), (2.28, 0.66)):
    v.box(f"cross_{f}", (f, u, 0), (0.07, 0.07, 0.68), colour="dark", bevel=0)
for f in (HB, -HB):                                                                    # subframe under each axle, between the lower arm mounts
    for g in (1, -1):
        v.box(f"sub_{f}{g}", (f + g * S["lowerSpread"], 0.425, 0), (0.06, 0.04, 0.70), colour="dark", bevel=0)
v.box("engine", (1.62, 0.93, 0), (1.05, 0.52, 0.62), colour="dark", bevel=0.03)
v.box("gearbox", (0.55, 0.52, 0), (0.70, 0.16, 0.30), colour="steel", bevel=0.03)
v.box("transfer_case", (0.0, 0.50, 0), (0.62, 0.17, 0.32), colour="steel", bevel=0.03)
v.cyl("propshaft_f_m", (0.35, 0.52, 0), (HB - 0.20, 0.52, 0), 0.028, "propshaft_f", "shaft", 10)
v.cyl("propshaft_r_m", (-0.35, 0.52, 0), (-HB + 0.20, 0.52, 0), 0.028, "propshaft_r", "shaft", 10)
for k, b in (("f", 1), ("r", -1)):
    for q in (0.42, HB - 0.24):
        v.box(f"ujoint_{k}{q}", (b * q, 0.52, 0), (0.05, 0.085, 0.04), f"propshaft_{k}", "shaft", 0.004)
v.pipe("exhaust", [(0.9, 0.50, -0.50), (-0.9, 0.50, -0.50), (-1.05, 0.62, -0.25), (-2.2, 0.62, -0.25), (-2.42, 0.50, -0.62), (-2.50, 0.50, -0.62)], 0.032, colour="steel")
v.cyl("muffler", (-0.65, 0.50, -0.50), (0.0, 0.50, -0.50), 0.075, colour="steel", bevel=0.01)
v.cyl("rack_bar", (HB - S["tieOffset"], S["tieUp"], -S["tieInner"]), (HB - S["tieOffset"], S["tieUp"], S["tieInner"]), 0.016, "steering_rack", "shaft", 10)
v.cyl("rack_tube", (HB - S["tieOffset"], S["tieUp"], -0.22), (HB - S["tieOffset"], S["tieUp"], 0.22), 0.03, colour="steel")


def tyre(name, c, bone, s):
    hw, rr = TW / 2, WH["rimRadius"]
    v.lathe(f"{name}_carcass", c, [(rr, -hw * .80), (rr + .05, -hw * .97), (R - .10, -hw), (R - .035, -hw * .90), (R - .022, -hw * .5), (R - .022, hw * .5),
                                 (R - .035, hw * .90), (R - .10, hw), (rr + .05, hw * .97), (rr, hw * .80)], bone, "rubber", 40, s)
    # chunky block tread: two staggered rows of lugs that wrap the shoulder
    import bmesh
    from mathutils import Matrix, Vector
    n = 22
    bm = bmesh.new()
    for i in range(n):
        for row in (1, -1):
            a = 2 * math.pi * (i + (0.5 if row < 0 else 0)) / n
            half_t = R * math.pi / n * 0.62
            prof = [(row * 0.012, R - .03), (row * 0.012, R), (row * hw * .86, R - .004), (row * hw * 1.0, R - .04), (row * hw * 1.0, R - .085), (row * hw * .9, R - .06)]
            skew = [0.012, 0.012, -0.012, -0.012, -0.010, -0.010]
            rot = Matrix.Rotation(a, 4, "X")
            f1 = [bm.verts.new(VL.W(*c) + rot @ Vector((s * x, -(half_t + k), z))) for (x, z), k in zip(prof, skew)]
            f2 = [bm.verts.new(VL.W(*c) + rot @ Vector((s * x, half_t - k, z))) for (x, z), k in zip(prof, skew)]
            bm.faces.new(f1)
            bm.faces.new(f2)
            for j in range(6):
                q = (j + 1) % 6
                bm.faces.new((f1[j], f1[q], f2[q], f2[j]))
    v._add(f"{name}_lugs", bm, bone, "rubber", 0, 30)
    v.lathe(f"{name}_rim", c, [(rr + .012, -hw * .82), (rr - .012, -hw * .78), (rr - .03, hw * .30), (rr - .012, hw * .74), (rr + .014, hw * .80),
                               (rr - .02, hw * .86), (rr - .05, hw * .72), (rr - .075, hw * .30), (.15, hw * .42), (.12, hw * .52), (0, hw * .52)], bone, "paint", 32, s)
    v.cyl(f"{name}_hub", (c[0], c[1], c[2] + s * hw * .5), (c[0], c[1], c[2] + s * hw * .95), 0.062, bone, "steel", 16, bevel=0.008)
    for i in range(8):
        a = 2 * math.pi * i / 8
        p = (c[0] + 0.105 * math.sin(a), c[1] + 0.105 * math.cos(a))
        v.cyl(f"{name}_nut{i}", (*p, c[2] + s * hw * .50), (*p, c[2] + s * hw * .64), 0.012, bone, "steel", 6)
        p = (c[0] + 0.182 * math.sin(a + .39), c[1] + 0.182 * math.cos(a + .39))
        v.cyl(f"{name}_hole{i}", (*p, c[2] + s * hw * .30), (*p, c[2] + s * (hw * .385 + .004)), 0.026, bone, "dark", 12)


for k, (f, s) in CORNERS.items():
    front = k[0] == "f"
    e = -1 if front else 1
    tyre(f"wheel_{k}", (f, R, s * HT), f"wheel_{k}", s)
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
    v.cyl(f"brake_disc_{k}", L(R, kp + .035), L(R, kp + .055), 0.20, f"wheel_{k}", "shaft", 28)
    v.box(f"caliper_{k}", (f - e * 0.17, R + .02, s * (kp + .045)), (0.08, 0.15, 0.06), f"upright_{k}", "red", 0.01)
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
    for i in range(6 * 12 + 1):
        p = A + (B - A) * i / 72 + (x * math.cos(i * math.pi / 6) + y * math.sin(i * math.pi / 6)) * S["coilRadius"]
        pts.append((-p.y, p.z, p.x))
    v.pipe(f"coil_{k}", pts, 0.0085, f"spring_{k}", "spring", 7)
    v.cyl(f"shaft_{k}", (f, 0.52, s * 0.16), L(R, 0.76), 0.02, f"halfshaft_{k}", "shaft", 12)
    v.cyl(f"boot_i_{k}", (f, 0.52, s * 0.15), (f, 0.517, s * 0.24), 0.048, f"halfshaft_{k}", "rubber", 14, r2=0.026)
    v.cyl(f"boot_o_{k}", (f, 0.494, s * 0.67), L(R, 0.76), 0.026, f"halfshaft_{k}", "rubber", 14, r2=0.045)
    tie = f + e * S["tieOffset"]
    v.cyl(f"tie_{k}", (tie, S["tieUp"], s * S["tieInner"]), (tie, S["tieUp"], s * 0.76), 0.012, f"tie_rod_{k}", "shaft", 10)
    v.box(f"steer_arm_{k}", (f + e * S["tieOffset"] / 2, S["tieUp"], s * 0.77), (S["tieOffset"] + .03, 0.03, 0.03), f"upright_{k}", "steel")
for f in (HB, -HB):
    v.cyl(f"diff_{f}", (f, 0.52, -0.15), (f, 0.52, 0.15), 0.115, colour="steel", segs=20, bevel=0.03)
    v.cyl(f"diff_nose_{f}", (f, 0.52, 0), (f - (0.20 if f > 0 else -0.20), 0.52, 0), 0.075, colour="steel", segs=16, r2=0.045)
# spare: outer face to the rear
tyre("spare", (0, 0, 0), "spare_wheel", 1)
from mathutils import Matrix  # noqa: E402
for o in v.parts:
    if o.name.startswith("spare_"):
        o.data.transform(Matrix.Translation(VL.W(-2.59, 1.04, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
v.box("spare_bracket", (-2.41, 1.04, 0), (0.08, 0.26, 0.26), colour="dark")

# ---------------------------------------------------------------- output
v.assemble()
tris, bounds = v.triangles(), v.bounds()
glb = f"{SPEC['name']}_lod0.glb"
v.save("blockout")
(v.source / "kinematics.json").write_text(json.dumps(SU.table(S, R)))
v.export_glb(glb)

kin = SU.table(S, R)
deg = lambda b, axis, lo, hi, **k: {"bone": b, "axis": axis, "minDeg": lo, "maxDeg": hi, **k}            # noqa: E731
joints = [deg(f"door_{k}", [0, 1, 0], *((0, 68) if s < 0 else (-68, 0)), kind="door") for k, (_, s) in DOORS.items()]
joints += [deg("hood", [1, 0, 0], -55, 0, kind="hood"), deg("turret", [0, 1, 0], -180, 180, kind="turret", continuous=True),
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
                   "authoredWith": f"Blender {bpy.app.version_string}", "notes": ["Moving blockout: proportions and rig for approval, not final art."]}}
(v.export / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
print(f"[{SPEC['name']}] tris {tris} bones {len(v.bones)} parts bounds {bounds}", flush=True)
