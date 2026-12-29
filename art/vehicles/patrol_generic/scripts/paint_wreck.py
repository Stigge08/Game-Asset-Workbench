"""Paint the burnt surface of a wreck: oxide scale, rust, ash and soot from the baked data. One sheet, own generated noise.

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
F, U, L, up = -P[:, 1], P[:, 2], np.abs(P[:, 0]), N[:, 2]
wheel = named("wheel_", "spare", "brake_disc", "drum", "dust")
LS = P[:, 0]
fine, mid, big = fbm(P, 0.022, 1, 4), fbm(P, 0.11, 5, 3), fbm(P, 0.80, 9, 2)
ragged = 0.55 * (fbm(P, 0.09, 61, 4) - 0.5) + 0.30 * (fine - 0.5)                                         # breaks the edge of every zone
side = 1 - np.abs(up)
body = ~wheel
cabin = (F > -1.24) & (F < 1.0) & (U > 0.58) & (U < 1.93) & (L < np.where(U < 1.375, 1.02, 1.02 - 0.17 * (U - 1.375) / 0.575))
roof = (U > 1.66) & (up > 0.4) & body                                                    # outer skin, not part of the cab's inside
cabin &= ~roof
bell = lambda d, w: np.exp(-(d / w) ** 2)                                                 # noqa: E731
heavy = ~named("door_") & np.isin(kid, [KEYS.index(k) for k in ("dark", "steel", "shaft", "rubber", "interior") if k in KEYS])

# Where it was hot: engine bay, cab, tyres and the blast. Everything below follows from this.
BL = np.array(SPEC["wreck"]["blast"]["at"], np.float32)
to_blast = np.stack([F - BL[0], U - BL[1], LS - BL[2]], 1)
blast_d = np.linalg.norm(to_blast, axis=1)
axle = np.where(F > 0, 1.65, -1.65)
arch_r = np.hypot(F - axle, U - 0.49)
heat = np.clip(bell(np.hypot(F - 1.55, (U - 1.15) * 0.8), 0.75) + bell(np.hypot(F + 0.15, (U - 1.45) * 0.9), 0.85) + 0.7 * bell(arch_r, 0.62) * body + 0.8 * bell(blast_d, 0.7), 0, 1.4)

# Bare steel: blue-grey, paler where the scale is thick. One broad tone per panel.
col = mix(np.repeat(np.array((0.074, 0.075, 0.078), np.float32)[None], len(P), 0), (0.172, 0.166, 0.156), step(big + 0.25 * ragged, 0.36, 0.66))
col = mix(col, col * 0.66, heavy * 0.8)
# Rust: a halo round the heat, a band along the lower edges, and runs below the window sills and seams.
halo = step(heat + 0.9 * (big - 0.5) + 0.8 * ragged, 0.52, 0.80) * (1 - 0.8 * step(heat + 0.4 * ragged, 0.95, 1.2))
low = step(0.80 - U + 0.5 * ragged + 0.25 * (big - 0.5), 0.02, 0.20) * side * body * 0.8
runs = step(fbm(P, (0.055, 0.055, 1.6), 13, 2) + 0.12 * (fine - 0.5), 0.56, 0.68) * side * step(L, 0.85, 1.0)
runs = runs * (step(U, 0.80, 1.05) * (1 - step(U, 1.34, 1.42))) * (0.35 + 0.65 * step(U, 0.9, 1.35))
rust = np.clip(np.maximum(halo * 0.85, low) + 0.75 * runs + 0.35 * step(edge * (0.5 + fine), 0.12, 0.30), 0, 1) * np.where(cabin, 0.7, 1)
tone = step(fbm(P, 0.045, 27, 4), 0.34, 0.66)
rusty = mix(np.repeat(np.array((0.066, 0.031, 0.018), np.float32)[None], len(P), 0), (0.165, 0.074, 0.033), tone)
col = mix(col, rusty, rust * 0.88)
# A few dull flakes of the old paint in sheltered places.
flakes = fbm(P, (0.10, 0.16, 0.07), 33, 4) + 0.12 * (fine - 0.5) - 0.35 * step(heat, 0.10, 0.45) - 0.6 * cabin - 0.6 * wheel - 0.4 * heavy
left = step(flakes, 0.600, 0.612)
col = mix(col, np.array((0.092, 0.088, 0.072)) * (0.75 + 0.5 * fine)[:, None], left * 0.9)
# Ash: broad pale drifts on what faces up.
ash = step(up, 0.35, 0.95) * step(big + 0.35 * (mid - 0.5), 0.34, 0.74) * step(ao, 0.1, 0.6)
col = mix(col, (0.255, 0.243, 0.225), ash * (0.34 + 0.18 * fine))
seats = named("seat_")
col = mix(col, rusty * 1.15, seats * step(fbm(P, 0.13, 103, 3) + 0.4 * ragged, 0.42, 0.60) * 0.85)

col = mix(col, (0.200, 0.192, 0.180), roof * step(fbm(P, 0.62, 91, 2) + 0.30 * ragged, 0.46, 0.62) * (0.55 + 0.3 * fine))

plate = np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith("door_") and x.endswith("_plate")])
col = np.where(plate[:, None], col * 0.72, col)
engine = named("engine", "intake", "manifold", "air_", "radiator", "battery")
col = mix(col, rusty * 1.1, engine * step(fbm(P, 0.12, 113, 3) + 0.4 * ragged, 0.46, 0.62) * 0.8)
col = mix(col, (0.235, 0.225, 0.208), engine * step(up, 0.5, 0.9) * step(fbm(P, 0.16, 117, 3) + 0.3 * ragged, 0.44, 0.60) * 0.7)

# Soot, painted last: tongues that rise from every opening.
tongue = 0.95 * (fbm(P, (0.24, 0.24, 2.6), 71, 2) - 0.5) + 0.25 * ragged                                  # tall and narrow: flames leave stripes
span = lambda x, a, b, e: step(x, a - e, a + e) * (1 - step(x, b - e, b + e))              # noqa: E731
def rise(base, reach, lateral):                                                           # noqa: E302
    """Black from just under `base` upwards, thinning over `reach` metres."""
    return lateral * step(U + 0.25 * ragged, base - 0.12, base + 0.02) * (1 - step((U - base) / reach + 1.5 * tongue, 0.55, 1.15))
win = np.maximum(span(F, -1.14, -0.33, 0.07), span(F, -0.27, 0.74, 0.07))
sides = step(L, 0.72, 0.84)
s_win = rise(1.38, 1.1, win * sides)
s_door = span(F + 0.4 * ragged, -1.16, 0.9, 0.08) * sides * step(U + 0.5 * tongue, 1.18, 1.42) * 0.75
s_screen = span(F, 0.25, 1.12, 0.06) * step(1.16 - np.abs(0.6964 * F + 0.7177 * U - 1.65) * 6 + 0.8 * ragged, 0.35, 0.9) * (L < 1.0) * step(U, 1.2, 1.35) * 0.85
s_arch = np.where(body & (L > 0.40), step(U, 0.70, 0.95) * (1 - step(arch_r / 0.95 + 1.1 * tongue, 0.72, 1.18)), 0) * np.where(L > 1.0, 1, 0.9)
s_bay = span(F, 0.98, 2.32, 0.05) * step(U + 0.9 * tongue, 1.10, 1.34) * 0.92
hatch = np.hypot(F + 0.42, LS)
bare = step(fbm(P, 0.62, 91, 2) + 0.30 * ragged, 0.44, 0.60)                                               # broad places where the roof burnt clean
s_roof = step(U, 1.62, 1.75) * np.maximum.reduce([1 - step(hatch + 0.9 * ragged, 0.50, 0.74), step(L + 0.7 * ragged, 0.76, 0.96), 0.85 * (1 - bare)]) * 0.94
s_rear = (F < -1.2) * (F > -1.42) * step(U + 0.8 * tongue, 1.45, 1.75) * 0.85
ceiling = step(-up, 0.2, 0.7) * step(U, 1.3, 1.65)
inside = cabin | ((F > 0.95) & (F < 2.45) & (L < 0.86) & (U > 0.45) & (U < 1.32) & body)                    # cab and engine bay: dirt lies in patches and corners
grime = step(fbm(P, 0.24, 97, 3) + 0.35 * ragged, 0.40, 0.58)
s_cab = np.maximum(cabin * step(U + 0.7 * tongue + 0.3 * ragged, 0.98, 1.36) * 0.94, inside * np.clip(0.38 + 0.50 * grime + 0.45 * step(1 - ao, 0.25, 0.7), 0, 0.95) * ~roof)
way = to_blast / np.maximum(blast_d, 1e-3)[:, None]                                                       # scorch: black core, a few uneven streaks thrown up and back
throw = 0.30 + 0.75 * step(fbm(way, 0.62, 83, 3), 0.42, 0.70) + 0.30 * np.clip(way[:, 1], 0, 1) - 0.30 * way[:, 0]
s_blast = np.maximum(1 - step(blast_d + 0.55 * ragged + 0.25 * (mid - 0.5), 0.50, 0.70), 0.85 * (1 - step(blast_d / np.clip(throw, 0.35, 1.4) + 0.7 * ragged, 0.45, 1.05)))
soot = np.clip(np.maximum.reduce([s_win, s_door, s_screen, s_arch, s_bay, s_roof, s_rear, ceiling, s_cab, s_blast]) + 0.40 * step(1 - ao, 0.5, 1.0), 0, 1)
turret = named("shield_", "turret_ring", "mount", "mg_")
soot = np.where(turret, np.clip(1.15 - 1.5 * step(U + 0.6 * tongue, 1.95, 2.50) + 1.3 * (fbm(P, 0.33, 109, 3) - 0.5), 0.05, 1), soot)
gun = named("mg_")                                                                         # the gun burnt like the roof under it: rust in patches, ash on top
col = mix(col, rusty * 1.1, gun * step(fbm(P, 0.09, 127, 3) + 0.4 * ragged, 0.46, 0.62) * 0.8)
col = mix(col, (0.255, 0.243, 0.225), gun * step(up, 0.3, 0.9) * step(fbm(P, 0.12, 131, 3), 0.45, 0.65) * 0.45)
soot = np.where(gun, np.clip(0.75 * step(fbm(P, 0.14, 137, 3), 0.40, 0.62) + 0.5 * step(1 - ao, 0.4, 0.9), 0, 0.9), soot)
doors = named("door_")                                                                                    # smears that ignore the pressed panel's border
soot = np.where(doors, np.maximum(soot, 0.80 * step(fbm(P, (0.2, 0.30, 0.42), 101, 3) + 0.4 * ragged, 0.42, 0.58)), soot)
hood = named("hood_")
soot = np.where(hood, np.clip(np.maximum(s_blast, 0.95 * step(np.abs(LS) + 0.9 * ragged, 0.42, 0.74)) + 0.5 * step(-up, 0.2, 0.7), 0, 1), soot)
soot = np.where(engine, np.clip(0.75 * step(fbm(P, 0.19, 119, 3) + 0.3 * ragged, 0.44, 0.60) + 0.7 * step(1 - ao, 0.3, 0.75), 0, 0.95), soot)
soot *= 0.90 + 0.25 * (fine - 0.5)
# Rims: tyre ash in the barrel, soot in the dish, rust on the flanges.
centre = np.where(named("spare"), np.hypot(LS, U - 1.04), np.hypot(F - axle, U - 0.49))
ring = step(centre, 0.262, 0.296)
wc = mix(np.repeat(np.array((0.098, 0.095, 0.091), np.float32)[None], len(P), 0), (0.030, 0.028, 0.027), step(0.21 - centre + 0.5 * ragged + 0.2 * (big - 0.5), -0.05, 0.06) * 0.85)
wc = mix(wc, rusty * 0.8, np.clip(ring * 0.6 + 0.6 * step(ragged + 0.5 * (mid - 0.5), 0.05, 0.16), 0, 0.9))
col = np.where(wheel[:, None], wc, col)
hub_u = np.where(named("spare"), 1.04, 0.49)
soot = np.where(wheel, np.clip(0.45 * step(1 - ao, 0.2, 0.8) + 0.60 * step(hub_u - U + 0.9 * ragged + 0.5 * (big - 0.5), -0.05, 0.16), 0, 0.85), soot)
black = np.array((0.0105, 0.0100, 0.0098)) * (0.7 + 0.9 * fine)[:, None]
col = mix(col, black, soot * 0.95)
# Torn edges at the blast show clean steel.
torn = step(edge + 0.3 * ragged, 0.14, 0.30) * step(blast_d, 0.26, 0.40) * (1 - step(blast_d, 0.45, 0.85)) * body
torn = np.maximum(torn, named("flap_") * step(edge + 0.2 * ragged, 0.06, 0.2))
col = mix(col, (0.230, 0.226, 0.220), torn * 0.75)
col *= (0.90 + 0.20 * fine)[:, None] * (0.66 + 0.34 * step(ao, 0.0, 0.7))[:, None]

rough = 0.64 + 0.24 * rust + 0.24 * ash + 0.08 * (fine - 0.5)
rough = rough + (0.97 - rough) * soot
blister = fbm(P, 0.075, 107, 2)
rough += 0.16 * (blister - 0.5) + 0.10 * (mid - 0.5)
rough = np.where(torn > 0.4, 0.50, rough)
# Height in metres: pits, lifted scale, blisters. Broad enough to survive the final texture size.
pits = step(fbm(P, 0.050, 51, 3), 0.54, 0.66)
h = -0.0024 * pits * (0.4 + 0.6 * rust) + 0.0009 * left + 0.0008 * (fbm(P, 0.026, 57, 2) - 0.5) + 0.0070 * (blister - 0.5) + 0.0060 * (fbm(P, 0.15, 55, 3) - 0.5) * (1 - 0.7 * wheel)

def swatches(sheet, value):
    sheet[n - 16:, :len(KEYS) * 16] = value                                                               # wires and bolts too thin for their own texels
    return sheet


sheet = PL.fill(mask, srgb(np.clip(col, 0.004, 0.9)), 0.22)
PL.save(OUT, "ext_burnt", swatches(sheet, srgb(np.array((0.090, 0.044, 0.024)))), True)
PL.save(OUT, "ext_orm", swatches(PL.fill(mask, np.stack([0.25 + 0.75 * ao, np.clip(rough, 0.5, 1), np.zeros(len(P))], 1), (1, 0.9, 0)), np.array((0.8, 0.9, 0))), False)
PL.save(OUT, "ext_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)
print(f"[paint {time.time() - T0:.1f}s] burnt {n}px, rust {rust.mean():.2f}, soot {soot.mean():.2f}, ash {ash.mean():.2f}, paint left {left.mean():.3f}", flush=True)
