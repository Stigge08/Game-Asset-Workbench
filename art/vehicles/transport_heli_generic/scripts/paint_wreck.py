"""Paint the burnt surface of the transport helicopter's wreck: scorched light alloy, soot, ash, rust on what is steel, and old paint where
the fire did not reach. One sheet, own generated noise. The method is the attack helicopter's, the places are this one's.

blender -b --python scripts/paint_wreck.py -- <asset dir>
Writes textures_master/ext_burnt.png (base colour), ext_orm.png and ext_normal.png.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import paint_lib as PL  # noqa: E402
import vehicle_lib as VL  # noqa: E402
from paint_lib import fbm, mix, srgb, step  # noqa: E402

ASSET = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
SPEC, T0 = VL.load_spec(ASSET), time.time()
NAME, OUT = SPEC["name"], ASSET / "textures_master"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / f"{NAME}_uv.blend"))
me = bpy.data.objects[NAME].data
PARTS, KEYS = list(me["parts"]), list(me["key_names"])
D = np.load(ASSET / "bake" / "ext.npz")
mask, n = D["mask"], D["mask"].shape[0]
P, N, ids = D["pos"][mask].astype(np.float32), D["nrm"][mask], np.rint(D["ids"][mask]).astype(int)
ao, edge = np.clip(D["ao"][mask], 0, 1), np.clip(1 - D["edge"][mask], 0, 1)
pid, kid = np.clip(ids[:, 0], 0, len(PARTS) - 1), np.clip(ids[:, 1], 0, len(KEYS) - 1)
named = lambda *pre: np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith(pre)])                # noqa: E731
F, U, LS, up = -P[:, 1], P[:, 2], P[:, 0], N[:, 2]
L, full = np.abs(LS), len(P)
flat = lambda c: np.repeat(np.array(c, np.float32)[None], full, 0)                                        # noqa: E731
fine, mid, big = fbm(P, 0.035, 1, 4), fbm(P, 0.18, 5, 3), fbm(P, 1.10, 9, 3)
ragged = 0.55 * (fbm(P, 0.16, 61, 4) - 0.5) + 0.30 * (fine - 0.5)                                         # breaks the edge of every zone
bell = lambda d, w: np.exp(-(d / w) ** 2)                                                                 # noqa: E731
span = lambda x, a, b, e: step(x, a - e, a + e) * (1 - step(x, b - e, b + e))                             # noqa: E731

tail = named("hull_tail", "rear_pylon", "engine_", "tail_", "rotor_rear_")
blade = named("rotor_front_blade", "rotor_front_cuff", "rotor_front_stub", "rotor_rear_blade", "rotor_rear_cuff")
door, ramp, floor = named("door_panel", "door_press"), named("ramp_"), named("floor", "cab_floor")
steel = named("tail_engine", "engine_lip", "engine_fan", "engine_exhaust", "gun_", "gear_", "wheel_", "seat_frame", "seat_pan_bar", "drive_shaft", "front_gearbox", "front_mount", "tail_gearbox", "tail_shaft", "ramp_hinge", "ramp_motor") | (named("rotor_") & ~blade & ~named("rotor_front_fairing", "rotor_rear_fairing"))
skin = named("hull_", "front_pylon", "rear_pylon", "engine_l", "engine_r", "engine_fairing", "sponson", "flap_", "ramp_skin", "rotor_front_fairing", "rotor_rear_fairing") & ~steel | door
inner = named("frame_", "tail_frame", "rib_", "cab_", "dash", "console", "ramp_rim", "ramp_tread", "ramp_plate", "ramp_lip", "stringer", "door_rail", "door_sill", "rope_", "shaft_block") | floor
hull = named("hull_shell", "front_pylon", "sponson", "flap_", "rotor_front_fairing", "rib_", "frame_")

# Where it burnt: the hold and its roof, the cockpit, and the engines on the broken tail. Nose, front walls and fin kept some paint.
fire = 1.25 * bell(np.hypot((F + 2.1) / 2.5, (U - 2.3) / 1.35), 1) * np.where(LS < 0, 1.1, 0.8) + 0.85 * bell(np.hypot((F - 6.1) / 1.15, (U - 2.3) / 0.75), 1) + 0.55 * bell(np.hypot((F - 1.2) / 1.5, (U - 2.8) / 0.6), 1)
fire = np.where(tail, 1.0 * bell(F + 5.8, 0.85) + 0.95 * named("engine_r", "tail_engine") + 0.45 * named("engine_l") + 0.95 * bell(np.hypot((F + 8.6) / 1.7, (U - 2.6) / 0.95), 1) * np.where(LS < 0.1, 1, 0.6), fire)
fire = np.where(door, 0.18 + 0.60 * step(F + 0.8 * ragged, 1.9, 0.6) + 0.35 * (big - 0.5), fire)
fire = np.where(ramp, 0.45 + 0.5 * (big - 0.5), fire)
fire = fire + 0.26 * hull * step(F, 5.2, 2.2) + 0.34 * tail * bell(F + 6.4, 1.7)                                   # a graded border instead of an edge
heat = fire + 0.55 * (big - 0.5) + 0.40 * ragged + 0.30 * (fbm(P, (0.5, 0.5, 2.2), 15, 2) - 0.5)            # the edge runs up and down like flames

# Light alloy without its paint: dull grey, straw and brown where it nearly melted.
col = mix(flat((0.056, 0.055, 0.054)), (0.128, 0.123, 0.115), step(big + 0.3 * ragged, 0.36, 0.64))
col = mix(col, (0.098, 0.070, 0.045), 0.60 * step(fbm(P, 0.55, 21, 3) + 0.4 * ragged, 0.50, 0.66))
cell = np.floor((F + 14) / 0.80) * 7 + np.floor(U / 0.62) * 13 + (LS > 0) * 3                             # sheets of the skin differ a little
col *= (0.90 + 0.22 * ((np.sin(cell * 12.9898) * 43758.5) % 1) * skin)[:, None]
# Old paint: blistered, brown at its edges, gone in the heat.
paint = skin * (1 - step(heat + 0.10 * step(up, 0.6, 1.0), 0.34, 0.50))
green = np.array(SPEC["colours"]["paint"], np.float32) if "paint" in SPEC["colours"] else np.array((0.060, 0.070, 0.043), np.float32)
old = mix(flat(green * 0.80 + green.mean() * 0.16), (0.048, 0.038, 0.026), 0.92 * step(heat, -0.06, 0.38))       # dulled by smoke, brown and then black towards the fire
old = old * (0.78 + 0.45 * mid)[:, None]
chips = step(fbm(P, (0.26, 0.26, 0.42), 33, 4) + 0.5 * edge + 0.24 * step(heat, 0.05, 0.42), 0.71, 0.75)
paint = paint * (1 - chips)
col = mix(col, old, paint)
lip = skin * span(heat, 0.34, 0.60, 0.08)                                                                 # charred rim round the paint that is left
col = mix(col, (0.040, 0.030, 0.022), lip * 0.70)
# Rust only on steel.
rusty = mix(flat((0.066, 0.031, 0.018)), (0.175, 0.080, 0.036), step(fbm(P, 0.06, 27, 4), 0.34, 0.66))
rust = np.where(steel, 0.30 + 0.70 * step(fbm(P, 0.17, 113, 3) + 0.4 * ragged, 0.40, 0.60), 0)
rust = np.where(inner & ~floor, 0.06 * step(fbm(P, 0.24, 115, 3) + 0.4 * ragged, 0.46, 0.62), rust)
col = mix(col, rusty, rust * 0.9)
# Blades: charred resin with grey glass fibre showing in long streaks along each blade.
cross, along, root = np.zeros(full, np.float32), np.zeros(full, np.float32), np.zeros(full, np.float32)
for i, x in enumerate(PARTS):
    b = blade & (pid == i)
    if b.sum() > 50:
        k = 3 if x.startswith("rotor_rear") else 2                                         # seen from above a bent front blade is still straight; the rear ones are straight pieces
        c = P[b][:, :k] - np.median(P[b][:, :k], 0)
        far = np.linalg.norm(c, axis=1)
        good = c[far < 3 * np.median(far)]                                                 # stray texels at chart edges carry a wrong part number
        ax = np.linalg.svd(good[:: max(1, len(good) // 4000)], full_matrices=False)[2]
        along[b], cross[b] = c @ ax[0] + 9 * i + (k == 2) * U[b], c @ ax[1]
fibre = fbm(np.stack([cross, along / 22, np.zeros(full)], 1).astype(np.float32), 0.042, 41, 3)
col = np.where(blade[:, None], mix(flat((0.028, 0.027, 0.026)), (0.150, 0.142, 0.128), step(fibre + 0.08 * ragged, 0.50, 0.64) * (0.30 + 0.50 * step(fbm(P, 1.10, 43, 2), 0.42, 0.66))), col)

# Ash: pale drifts on what faces up in the burnt middle, thick on the floor of the hold with black scraps in it.
ash = step(up, 0.30, 0.95) * step(big + 0.45 * (mid - 0.5), 0.36, 0.66) * step(ao, 0.1, 0.6) * step(fire, 0.25, 0.8) * ~blade
col = np.where(floor[:, None], flat((0.034, 0.031, 0.028)) * (0.7 + 0.6 * mid)[:, None], col)
ash = np.where(floor, step(up, 0.3, 0.9) * 0.75 * step(L + 0.55 * (big - 0.5) + 0.5 * ragged, 0.80, 1.25) * step(fbm(P, 0.6, 161, 3), 0.42, 0.62), 0.6 * ash)
col = mix(col, (0.250, 0.240, 0.224), ash * (0.38 + 0.30 * fine))

# Soot, painted last: tongues that rise from every opening.
tongue = 2.1 * (fbm(P, (0.21, 0.21, 4.0), 71, 2) - 0.5) + 0.16 * ragged                                     # narrow and tall: flames leave stripes


def rise(base, reach, lateral):
    """Black from just under `base` upwards, thinning over `reach` metres."""
    return lateral * step(U + 0.30 * ragged, base - 0.14, base + 0.03) * (1 - step((U - base) / reach + 1.5 * tongue, 0.50, 1.15))


def plume(base, f0, f1, reach):
    """Smoke out of an opening whose top edge is at `base`: black at the edge, up the wall and over the roof, narrower and further aft as it rises."""
    d = np.maximum(0, U - base) + np.maximum(0, 1.25 - L)
    x = F + 0.55 * d + 0.25 * ragged
    return step(U + 0.15 * ragged, base - 0.10, base + 0.02) * span(x, f0 + 0.10 * d, f1 - 0.10 * d, 0.10 + 0.14 * d) * (1 - step(d / reach + 0.38 * tongue, 0.45, 1.10))


right, left = LS < -0.3, LS > 0.3
s_hold = np.maximum(rise(2.00, 1.2, span(F, -4.5, -0.35, 0.18) * right), rise(1.95, 1.2, span(F, -3.6, -1.5, 0.15) * left)) * hull
s_open = np.maximum.reduce([plume(2.42, -0.10, 2.65, 1.7), plume(2.40, 3.20, 4.80, 1.6), plume(2.05, 5.55, 7.05, 1.5)]) * hull
s_open = np.maximum(s_open, hull * (1 - step(np.hypot((F - 6.55) / 0.95, (U - 2.20) / 0.62) + 0.22 * tongue + 0.4 * ragged, 0.70, 1.15)))      # and round the windscreen
scorch = skin * step(np.maximum.reduce([plume(2.30, -0.35, 2.9, 2.6), plume(2.25, 2.95, 5.05, 2.5), plume(1.90, 5.3, 7.3, 2.4)]), 0.05, 0.6) * hull * (1 - s_open)
col = mix(col, (0.052, 0.036, 0.022), 0.75 * scorch)                                                      # browned paint round the smoke      # side doors, gun windows, cockpit
s_sill = 0.55 * hull * (right | left) * step(tongue, 0.05, 0.45) * span(F, 3.3, 6.9, 0.15) * span(U, 0.9, 1.6, 0.15)                                            # runs down from the burnt window rubber
s_roof = hull * step(up, 0.3, 0.8) * step(U, 1.9, 2.3) * (0.35 + 0.60 * step(fbm(P, 0.8, 91, 2) + 0.3 * ragged + 0.25 * step(fire, 0.1, 0.6), 0.40, 0.62))
s_break = np.maximum(bell(F + 4.75 + 0.9 * ragged, 0.45) * hull, bell(F + 5.75 + 0.9 * ragged, 0.70) * tail) * 0.95 * ~blade
s_eng = np.maximum(0.85 * named("engine_exhaust"), named("engine_", "rear_pylon", "hull_tail") * step(fire, 0.25, 0.7) * step(fbm(P, (0.5, 0.5, 0.9), 99, 3) + 0.3 * tongue + 0.3 * ragged, 0.36, 0.60) * 0.9)
s_stack = named("rear_pylon", "hull_tail", "rotor_rear_fairing") * rise(2.15, 1.6, span(F, -10.4, -6.4, 0.3)) * np.where(LS < 0, 0.9, 0.65)          # smoke from the engines up the pylon
s_wash = 0.32 * step(heat, 0.26, 0.60) * step(fbm(P, (0.40, 0.40, 1.3), 93, 3) + 0.3 * ragged, 0.38, 0.60)         # smoke over everything near the fire
s_haze = (skin & ~blade) * 0.34 * (0.3 + 0.7 * step(big, 0.40, 0.62)) * step(fbm(np.stack([P[:, 0], P[:, 1] + 0.35 * P[:, 2], P[:, 2]], 1), (0.16, 0.16, 3.0), 95, 3) + 0.12 * ragged, 0.46, 0.62)
s_in = ((inner & ~floor) | steel) * np.clip(0.25 + 0.30 * named("rotor_", "front_gearbox", "tail_gearbox", "tail_engine") + 0.45 * step(fbm(P, 0.26, 119, 3) + 0.3 * ragged, 0.42, 0.60), 0, 0.9)
s_floor = floor * 0.25 * step(fbm(P, 0.55, 123, 3) + 0.4 * ragged, 0.48, 0.62)
axis = np.where(tail, 2.0 + 0.40 * (F + 5.5), 1.70)
inward = named("hull_shell", "hull_tail", "sponson_r") * step(-(N[:, 0] * LS + N[:, 2] * (U - axis)), 0.05, 0.25) * (F < 7.2) * (L < 1.75)      # the inside of the shell
cavity = np.maximum(hull * step(1 - ao, 0.45, 0.80) * step(fire, 0.2, 0.5), inward)
soot = np.clip(np.maximum.reduce([s_hold, s_open, s_sill, s_roof, s_break, s_eng, s_stack, s_in, s_floor, s_wash, s_haze, 0.90 * cavity]) + 0.35 * step(1 - ao, 0.5, 1.0), 0, 1)
soot = np.where(blade, 0.35 * step(fbm(P, 0.9, 45, 2) + 0.3 * ragged, 0.42, 0.60), soot)
clean = skin * (1 - step(cavity, 0.1, 0.4)) * step(fire + 0.45 * (fbm(P, (1.9, 1.9, 2.4), 131, 2) - 0.5) + 0.20 * ragged + 0.18 * (tongue - 0.1) * (1 - np.abs(up)) - 0.20 * step(-up, 0.2, 0.7), 0.78, 1.20) * (1 - s_open) * (1 - 0.8 * s_break) * ~named("flap_")       # hottest places: soot burnt off again, pale alloy
clean = np.maximum(clean, 0.45 * inward * step(fbm(P, 0.7, 133, 3) + 0.3 * ragged + 0.20 * step(fire, 0.4, 1.0), 0.62, 0.74))
col = mix(col, mix(flat((0.105, 0.098, 0.088)), (0.205, 0.197, 0.183), step(mid + 0.3 * ragged + 0.12 * up, 0.42, 0.68)), 0.80 * clean)
soot = soot * (1 - 0.72 * clean * (1 - 0.8 * step(tongue, 0.05, 0.30))) * (0.92 + 0.25 * (fine - 0.5))
black = np.array((0.0110, 0.0104, 0.0100)) * (0.7 + 0.9 * fine)[:, None]
col = mix(col, black, np.clip(soot, 0, 1) * 0.95)

# Torn edges show clean metal.
rim = np.zeros((n, n), np.float32)
rim[mask] = np.where(skin, edge, 0)
for _ in range(1):                                                                                        # the bake marks one centimetre: widen it to about four
    rim = np.maximum.reduce([rim] + [np.roll(rim, s, a) for a in (0, 1) for s in (1, -1)])
torn = skin * step(rim[mask] + 0.5 * ragged, 0.22, 0.45) * step(fire + 0.5 * ragged, 0.18, 0.45) * step(fbm(P, 0.20, 151, 2), 0.36, 0.52)
col = mix(col, (0.215, 0.208, 0.196), torn * 0.55 * (1 - 0.5 * soot))
near = lambda x, at: np.min([np.abs(x - a) for a in at], 0)                                              # noqa: E731
seam = np.where(tail, np.minimum(near(F - 0.45 * U, (-6.9, -8.3, -9.2, -10.9)), near(U - 0.45 * F, (5.05, 6.6))),
                np.minimum(near(F, (-4.15, -3.2, -1.3, -0.35, 2.75, 3.12, 4.95, 5.45, 6.9)), near(U, (0.92, 2.72))))      # joints between the sheets: frames unevenly spaced, few long seams
line = named("hull_", "front_pylon", "rear_pylon", "engine_l", "engine_r", "sponson") * (1 - step(seam, 0.005, 0.017)) * (1 - 0.9 * soot) * step(fbm(P, 0.5, 141, 2), 0.26, 0.48)
col *= (1 - 0.32 * line)[:, None]
col *= (0.90 + 0.20 * fine)[:, None] * (0.62 + 0.38 * step(ao, 0.0, 0.7))[:, None]

rough = 0.62 + 0.10 * rust + 0.22 * ash + 0.10 * paint + 0.12 * (mid - 0.5)
rough = rough + (0.96 - rough) * soot
rough = np.where(torn > 0.4, 0.50, rough)
blister = fbm(P, 0.12, 107, 2)
h = 0.0080 * (blister - 0.5) + 0.0140 * (fbm(P, 0.30, 55, 3) - 0.5) + 0.0018 * paint - 0.0030 * line - 0.0024 * step(fbm(P, 0.07, 51, 3), 0.54, 0.66)


def swatches(sheet, value):
    sheet[n - 16:, :len(KEYS) * 16] = value                                                               # wires too thin for their own texels
    return sheet


PL.save(OUT, "ext_burnt", swatches(PL.fill(mask, srgb(np.clip(col, 0.004, 0.9)), 0.22), srgb(np.array((0.070, 0.042, 0.028)))), True)
PL.save(OUT, "ext_orm", swatches(PL.fill(mask, np.stack([0.25 + 0.75 * ao, np.clip(rough, 0.45, 1), np.zeros(full)], 1), (1, 0.9, 0)), np.array((0.8, 0.9, 0))), False)
PL.save(OUT, "ext_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)
print(f"[paint {time.time() - T0:.1f}s] burnt {n}px, rust {rust.mean():.2f}, soot {soot.mean():.2f}, ash {ash.mean():.2f}, paint left {paint.mean():.3f}", flush=True)
