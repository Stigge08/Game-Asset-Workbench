"""Paint the burnt surface of the helicopter wreck: scorched light alloy, soot, ash, rust on what is steel, and old paint where
the fire did not reach. One sheet, own generated noise.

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

blade, pod = named("blade_m", "blade_cuff"), named("pod_", "pylon", "tube_")
tail = named("tail_", "stab", "duct")
wing = named("wing")
steel = named("engine_core", "engine_pipe", "engine_box", "gun_", "gear_", "wheel_", "brake", "strut_", "mast", "rotor_hub", "hub_", "swash", "servo", "pitch_", "damper", "blade_grip", "gearbox", "seat_frame", "seat_wire", "tail_drive", "tail_hub", "sensor_bezel")
skin = named("body_", "engine_l", "engine_r", "tail_b", "tail_shaft", "shaft_", "wing", "stab", "flap_", "side_", "front_", "roof_", "canopy_", "pylon", "pod_body", "exhaust", "strut_foot")
inner = named("frame_", "stringer", "tank", "deck", "seat_", "dash", "console", "lever", "stick", "pilot_bulkhead")

# Where it burnt: both engines, the fuel behind the pilot and the cockpits. The nose, the tail and the wing tips kept some paint.
fire = np.clip(bell(np.hypot((F + 0.55) / 1.5, (U - 2.95) / 0.75), 1) + bell(np.hypot((F + 0.35) / 1.45, (U - 1.7) / 0.75), 1) * np.where(LS < 0, 1.15, 0.75)
               + 0.95 * bell(np.hypot((F - 2.1) / 1.15, (U - 2.45) / 0.65), 1), 0, 1.5)
fire = np.where(tail, 0.85 * bell(F + 4.35, 0.55), fire + 0.75 * bell(F + 4.35, 0.45))                                                    # only the broken end is scorched
# Flames out of the hole in the nose and over the front sill: dark soot hardly shows on dark paint, so the paint burns off round it.
fire += ~(tail | pod | wing | blade) * (0.95 * bell(np.hypot((F - 3.28) / 0.62, (U - 1.92) / 0.40), 1) * (LS < -0.2) + 0.62 * span(F, 0.9, 4.0, 0.15) * step(U - 0.08 * np.maximum(F - 1, 0) + 0.5 * ragged, 1.86, 2.02))
fire = np.where(pod, 0.55 + 0.35 * (big - 0.5), fire)
fire = np.where(wing, np.clip(0.95 - 0.42 * (L - 0.6), 0.1, 1), fire)
heat = fire + 0.55 * (big - 0.5) + 0.40 * ragged + 0.30 * (fbm(P, (0.5, 0.5, 2.2), 15, 2) - 0.5)            # the edge runs up and down like flames

# Light alloy without its paint: dull grey, straw and brown where it nearly melted.
col = mix(flat((0.056, 0.055, 0.054)), (0.128, 0.123, 0.115), step(big + 0.3 * ragged, 0.36, 0.64))
col = mix(col, (0.098, 0.070, 0.045), 0.60 * step(fbm(P, 0.55, 21, 3) + 0.4 * ragged, 0.50, 0.66))
cell = np.floor((F + 8) / 0.62) * 7 + np.floor(U / 0.52) * 13 + (LS > 0) * 3                              # sheets of the skin differ a little
col *= (0.90 + 0.22 * ((np.sin(cell * 12.9898) * 43758.5) % 1) * skin)[:, None]
# Old paint: blistered, brown at its edges, gone in the heat.
paint = skin * (1 - step(heat + 0.10 * step(up, 0.6, 1.0), 0.34, 0.50))
green = np.array(SPEC["schemes"].get("dark_green", {}).get("paint", (0.054, 0.065, 0.038)), np.float32)
old = mix(flat(green * 0.75 + green.mean() * 0.20), (0.048, 0.038, 0.026), 0.92 * step(heat, 0.02, 0.38))       # dulled by smoke, brown and then black towards the fire
old = old * (0.78 + 0.45 * mid)[:, None]
chips = step(fbm(P, (0.26, 0.26, 0.42), 33, 4) + 0.5 * edge + 0.24 * step(heat, 0.05, 0.42), 0.71, 0.75)
paint = paint * (1 - chips)
col = mix(col, old, paint)
lip = skin * span(heat, 0.34, 0.60, 0.08)                                                                 # charred rim round the paint that is left
col = mix(col, (0.040, 0.030, 0.022), lip * 0.70)
# Rust only on steel.
rusty = mix(flat((0.066, 0.031, 0.018)), (0.175, 0.080, 0.036), step(fbm(P, 0.06, 27, 4), 0.34, 0.66))
rust = np.where(steel, 0.30 + 0.70 * step(fbm(P, 0.17, 113, 3) + 0.4 * ragged, 0.40, 0.60), 0)
rust = np.where(inner, 0.55 * step(fbm(P, 0.24, 115, 3) + 0.4 * ragged, 0.46, 0.62), rust)
col = mix(col, rusty, rust * 0.9)
# Blades: charred resin with grey glass fibre showing in long streaks.
cross, along = np.zeros(full, np.float32), np.zeros(full, np.float32)
for i in range(4):
    b = named(f"blade_m_{i}", f"blade_cuff_{i}", f"hub_stub_{i}")
    if b.any():
        d = np.array([F[b].mean(), LS[b].mean()]) / np.hypot(F[b].mean(), LS[b].mean())
        cross[b], along[b] = LS[b] * d[0] - F[b] * d[1], F[b] * d[0] + LS[b] * d[1] - U[b] + 9 * i
fibre = fbm(np.stack([cross, along / 14, np.zeros(full)], 1).astype(np.float32), 0.042, 41, 3)          # long streaks along the span
blade |= named("hub_stub")
col = np.where(blade[:, None], mix(flat((0.028, 0.027, 0.026)), (0.150, 0.142, 0.128), step(fibre + 0.30 * ragged, 0.48, 0.62) * (0.25 + 0.65 * step(fbm(P, 0.70, 43, 2) + 0.06 * (np.hypot(F, LS) - 3), 0.42, 0.66))), col)

# Ash: pale drifts on what faces up in the burnt middle.
ash = step(up, 0.30, 0.95) * step(big + 0.45 * (mid - 0.5), 0.36, 0.66) * step(ao, 0.1, 0.6) * step(fire, 0.25, 0.8) * ~blade
col = mix(col, (0.250, 0.240, 0.224), ash * (0.38 + 0.30 * fine))

# Soot, painted last: tongues that rise from every opening.
tongue = 2.1 * (fbm(P, (0.21, 0.21, 4.0), 71, 2) - 0.5) + 0.16 * ragged                                     # narrow and tall: flames leave stripes


def rise(base, reach, lateral):
    """Black from just under `base` upwards, thinning over `reach` metres."""
    return lateral * step(U + 0.30 * ragged, base - 0.14, base + 0.03) * (1 - step((U - base) / reach + 1.5 * tongue, 0.50, 1.15))


hull = ~(tail | pod | wing | blade)
right, left = LS < -0.2, LS > 0.2
s_hole = np.maximum(rise(2.15, 1.1, span(F, -1.85, 0.95, 0.15) * right), rise(1.85, 1.2, span(F, -1.30, 0.30, 0.12) * left)) * hull
s_cow = np.maximum(rise(2.95, 0.9, span(F, -1.55, 0.35, 0.12)), 0.8 * span(F, -2.6, -1.35, 0.2) * step(U + 0.6 * tongue, 2.15, 2.65)) * hull
sill = span(F + 0.35 * ragged, 1.0, 3.95, 0.12) * hull
s_cab = np.maximum(sill * step(U - 0.08 * np.maximum(F - 1, 0) + 0.10 * tongue + 0.15 * ragged, 1.92, 2.01) * 0.95, 0.95 * (1 - step(np.hypot((F - 3.22) / 0.62, (U - 1.98) / np.where(U > 1.98, 0.60, 0.42)) + 0.34 * tongue + 0.5 * ragged, 0.62, 1.10)) * right * hull)
s_exh = named("exhaust") * 0.85
s_break = bell(F + 4.35 + 0.9 * ragged, 0.42) * 0.95 * ~(wing | blade | pod)
s_spine = hull * step(U + 0.3 * tongue, 2.2, 2.7) * step(fire, 0.15, 0.5) * step(fbm(P, 0.8, 91, 2) + 0.3 * ragged, 0.34, 0.54) * 0.85
s_wash = 0.30 * step(heat, 0.30, 0.62) * step(fbm(P, (0.40, 0.40, 1.3), 93, 3) + 0.3 * ragged, 0.38, 0.60)         # smoke over everything near the fire
s_ball = np.maximum(named("sensor_ball") * 0.80, (tail | hull) * np.where(tail, 0.50, 0.24) * (0.3 + 0.7 * step(big, 0.40, 0.62)) * step(fbm(np.stack([P[:, 0], P[:, 1] + 0.35 * P[:, 2], P[:, 2]], 1), (0.13, 0.13, 3.0), 95, 3) + 0.12 * ragged + 0.10 * (big - 0.5), 0.46, 0.72))
s_under = step(-up, 0.35, 0.8) * step(fire, 0.3, 0.7) * 0.7
s_wing = wing * np.clip(1.30 - 0.55 * (L - 0.5) + 1.1 * tongue + 0.6 * (mid - 0.5), 0, 0.9) * (fire > 0.3)
s_pod = pod * (0.35 + 0.55 * step(fbm(P, 0.36, 97, 3) + 0.5 * ragged, 0.40, 0.60))
s_in = (inner | steel) * np.clip(0.25 + 0.35 * named("rotor_hub", "hub_", "blade_grip", "mast", "swash", "gearbox", "engine_core") + 0.45 * step(fbm(P, 0.26, 119, 3) + 0.3 * ragged, 0.42, 0.60), 0, 0.9)
side_c, up_c = np.where(named("engine_l"), 0.80, np.where(named("engine_r"), -0.85, 0.0)), np.where(named("engine_l", "engine_r"), 2.70, 1.75)
inward = named("body_", "engine_l", "engine_r", "tail_boom") * step(-(N[:, 0] * (LS - side_c) + N[:, 2] * (U - up_c)), 0.03, 0.16) * ((F < 1.02) & (F > -5.4))      # the inside of the shell
cavity = np.maximum(hull * step(1 - ao, 0.35, 0.75) * step(fire, 0.2, 0.5), inward)
soot = np.clip(np.maximum.reduce([s_hole, s_cow, s_cab, s_exh, s_break, s_spine, s_under, s_wing, s_pod, s_in, s_wash, s_ball, 0.95 * cavity]) + 0.35 * step(1 - ao, 0.5, 1.0), 0, 1)
soot = np.where(blade, 0.55 * step(1.6 - np.hypot(F, LS) + 1.2 * ragged, -0.4, 0.8), soot)
clean = (skin | pod) * (1 - step(cavity, 0.1, 0.4)) * step(fire, 0.32, 0.62) * step(fbm(P, (0.75, 0.75, 1.1), 131, 3) + 0.30 * ragged + 0.10 * step(up, 0.2, 0.8) - 0.16 * step(-up, 0.2, 0.7), 0.50, 0.60)       # hottest places: soot burnt off again, pale alloy and ash
col = mix(col, mix(flat((0.170, 0.163, 0.152)), (0.300, 0.290, 0.272), step(mid + 0.3 * ragged + 0.12 * up, 0.42, 0.68)), 0.88 * clean)
soot = soot * (1 - 0.72 * clean * (1 - 0.8 * step(tongue, 0.05, 0.30))) * (0.92 + 0.25 * (fine - 0.5))
black = np.array((0.0110, 0.0104, 0.0100)) * (0.7 + 0.9 * fine)[:, None]
col = mix(col, black, np.clip(soot, 0, 1) * 0.95)

# Torn edges show clean metal.
rim = np.zeros((n, n), np.float32)
rim[mask] = np.where(skin, edge, 0)
for _ in range(2):                                                                                        # the bake marks one centimetre: widen it to about four
    rim = np.maximum.reduce([rim] + [np.roll(rim, s, a) for a in (0, 1) for s in (1, -1)])
torn = skin * step(rim[mask] + 0.5 * ragged, 0.14, 0.30) * step(fire + 0.5 * ragged, 0.18, 0.45) * step(fbm(P, 0.20, 151, 2), 0.36, 0.52)
col = mix(col, (0.310, 0.303, 0.290), torn * 0.72)
seam = np.minimum(np.abs(((F + 8) / 0.62 + 0.5) % 1 - 0.5) * 0.62, np.abs((U / 0.52 + 0.5) % 1 - 0.5) * 0.52)   # joints between the sheets
line = named("body_", "tail_bo", "engine_l", "engine_r") * (1 - step(seam, 0.006, 0.020)) * (1 - soot) * step(fbm(P, 0.5, 141, 2), 0.36, 0.60)
col *= (1 - 0.30 * line)[:, None]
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
