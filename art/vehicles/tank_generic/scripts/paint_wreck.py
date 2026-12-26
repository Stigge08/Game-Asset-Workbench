"""Paint the burnt surface of the tank wreck: bare armour steel with fresh rust, soot from every opening, pale ash where it burnt
longest, and old olive paint where the fire did not reach. One sheet, own generated noise.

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


def at(*pre):
    """Middle of some parts, as (fwd, up, left)."""
    q = P[named(*pre)]
    return -q[:, 1].mean(), q[:, 2].mean(), q[:, 0].mean()


def near(c, r):
    return bell(np.sqrt((F - c[0]) ** 2 + (U - c[1]) ** 2 + (LS - c[2]) ** 2), r)


turret = named("turret_", "ring_turret", "cheek_", "side_bin", "cupola", "commander", "loader", "gunner", "pano", "smoke", "roof", "bustle", "basket", "flap_", "mg_", "aerial", "radar", "slot_", "mantlet", "barrel", "breech", "lift_eye", "barrel_")
gun = named("barrel", "mantlet", "muzzle")
track = named("track_", "belt_")
gear = named("wheel_", "arm_", "idler", "sprocket", "roller", "damper", "final_drive", "hitch", "tow_")
hull = ~(turret | track | gear)
plate = named("skirt_", "fender_", "deck_hatch", "deck_box", "side_plate")
inner = named("engine_", "bulkhead", "floor", "rack_", "wire", "breech")
skin = ~(track | inner | named("wire", "cable", "mg_", "aerial", "ring_hull", "ring_turret", "sprocket", "roller"))
ammo, ring, engine = at("flap_hinge"), (0.0, 1.55, 0.0), (-2.45, 1.6, 0.0)

# Where it burnt: how far a place is from each opening, in metres, decides everything. Noise only makes the borders ragged.
wind = np.array((-0.42, -0.10, 0.24))                                                                    # the smoke drew back and to the left


def away(c, r, reach=1.0):
    """Metres from the rim of an opening of radius r, stretched downwind."""
    d = np.stack([F - c[0], U - c[1], LS - c[2]], 1)
    lee = np.clip(d @ (wind / np.linalg.norm(wind)), 0, None)
    return np.maximum(np.linalg.norm(d, axis=1) - r - 0.45 * lee, 0) / reach


holes = {"ring": (hull | inner, away(ring, 1.12)), "ammo": (turret, np.minimum(away(ammo, 0.42), away(at("flap_2", "flap_3"), 0.22))), "cupola": (turret, away(at("cupola_ring"), 0.27)), "loader": (turret, away(at("loader_ring"), 0.25)),
         "under": (turret, away(at("ring_turret"), 1.0)), "driver": (hull, away((1.86, 1.55, 0.55), 0.24)), "engine_l": (hull, np.hypot(np.maximum(np.abs(F + 2.5) - 0.62, 0), np.hypot(np.maximum(np.abs(LS - 0.6) - 0.45, 0), U - 1.56))),
         "engine_r": (hull, np.hypot(np.maximum(np.abs(F + 2.5) - 0.62, 0), np.hypot(np.maximum(np.abs(LS + 0.6) - 0.45, 0), U - 1.56))), "rear": (hull, np.hypot(np.maximum(np.abs(LS) - 0.76, 0), np.hypot(U - 1.42, np.minimum(F + 3.5, 0.4))))}
near_ = np.full(full, 9.0, np.float32)
for who, d in holes.values():
    near_ = np.where(who, np.minimum(near_, d), near_)
ragged2 = 0.42 * (fbm(P, 0.34, 63, 4) - 0.5) + 0.22 * (fine - 0.5)                                        # metres
fire = np.clip(1.15 - 0.62 * (near_ + ragged2), 0.0, 1.2)
fire = np.where(turret, np.maximum(fire, 0.60), fire)                                                     # the whole turret glowed
fire = np.where(hull & (F > 1.9), fire * (1 - 0.75 * step(F + 1.1 * ragged2, 2.15, 2.75)), fire)              # the nose is far from every opening
fire = np.where(gun, np.clip(1.0 - 0.27 * np.hypot(F - 0.2, LS + 0.6) + 0.5 * ragged2, 0.05, 1), fire)
fire = np.where(gear | track, 0.75, fire)                                                                 # rubber burnt here
fire = np.where(plate & (U < 1.45), np.clip(0.95 * step(U + 1.3 * ragged2 - 0.22 * step(F, 1.0, 2.6), 0.92, 1.24), 0.08, 1), fire)
heat = fire

# Bare armour steel, plate by plate a little different, with rust that began the next day: broad fields, runs and edges.
tone = (np.sin((pid + 1) * 12.9898) * 43758.5) % 1
col = mix(flat((0.060, 0.052, 0.047)), (0.092, 0.080, 0.070), np.clip(0.5 * tone + 0.6 * (fine - 0.3), 0, 1))
grit = step(fbm(P, 0.045, 27, 4), 0.36, 0.64)
rusty = mix(flat((0.088, 0.038, 0.020)), (0.165, 0.070, 0.031), grit)
run = step(fbm(np.stack([P[:, 0], P[:, 1], P[:, 2] / 18], 1).astype(np.float32), 0.075, 41, 3) + 0.10 * (fine - 0.5), 0.50, 0.62) * step(0.75 - np.abs(up), 0.0, 0.3)
field = step(big + 0.10 * (fine - 0.5) + 0.10 * (tone - 0.5), 0.46, 0.60)                                  # metres wide
rust = 0.26 + 0.34 * field + 0.42 * run + 0.55 * step(edge + 0.4 * (fine - 0.5), 0.12, 0.40)
rust = np.where(track, 0.22 + 0.34 * grit + 0.22 * field, rust)
rust = np.where(named("wheel_", "arm_", "idler", "roller"), 0.24 + 0.32 * grit * (0.5 + field), rust)
rust = np.clip(rust, 0, 0.95)
col = mix(col, rusty, rust)

# Old paint: blistered, brown at its edges, gone in the heat.
olive = np.array(next(iter(s["paint"] for s in SPEC["schemes"].values() if "paint" in s), (0.066, 0.070, 0.040)), np.float32)
paint = skin * (1 - step(heat + 0.10 * step(up, 0.6, 1.0), 0.30, 0.42))
old = mix(flat(olive * 0.50 + olive.mean() * 0.36 + np.array((0.012, 0.004, -0.004), np.float32)), (0.050, 0.038, 0.025), 0.18 + 0.75 * step(heat + 0.20 * (mid - 0.5), 0.02, 0.34))
old = old * (0.78 + 0.45 * mid)[:, None]
paint = paint * (1 - step(fbm(P, (0.26, 0.26, 0.42), 33, 4) + 0.5 * edge + 0.30 * step(heat, 0.02, 0.34), 0.66, 0.70))
col = mix(col, old, paint)
col = mix(col, (0.038, 0.027, 0.020), 0.65 * skin * step(heat, 0.24, 0.32) * (1 - step(heat, 0.46, 0.60)))      # charred rim round what paint is left

# Ash: burnt paint turns to pale powder. It lies in a ring just outside the soot of the big openings, and as dust on the wheels.
big_hole = np.minimum(np.where(hull, np.minimum(holes["ring"][1], np.minimum(holes["engine_l"][1], holes["engine_r"][1])), 9), np.where(turret, holes["ammo"][1], 9))
band = np.exp(-((big_hole + 1.2 * ragged2 - 0.62) / 0.26) ** 2) * step(up, 0.55, 0.92)                       # it only stays where it can lie
ash = np.clip(band * (0.12 + 0.75 * step(fbm(P, 0.10, 45, 3) + 0.3 * (fine - 0.5), 0.40, 0.56)), 0, 0.9)
ash = ash * step(fbm(P, 0.42, 47, 3), 0.40, 0.58)                                                          # gathered in a few places
ash = np.where(gear | track, step(up, 0.55, 0.95) * 0.16 * step(ao, 0.2, 0.6), ash)
col = mix(col, mix(flat((0.120, 0.107, 0.096)), (0.200, 0.184, 0.166), fine), 0.72 * ash)

# Soot, painted last: solid black round every opening, breaking up into flakes and tongues further out.
tongue = 2.1 * (fbm(P, (0.21, 0.21, 4.0), 71, 2) - 0.5) + 0.16 * ragged                                     # narrow and tall: flames leave stripes
reach = np.where(up > 0.35, 0.40, 0.55)
soot = np.zeros(full, np.float32)
scorch = step(fbm(P, 0.55, 83, 4) + 0.18 * (fine - 0.5) + 0.12 * (tone - 0.5), 0.40, 0.62)                 # further out the plate is scorched brown-grey, not black
for name, (who, d) in holes.items():
    w = 0.62 if name in ("cupola", "loader", "driver") else 1.0
    q = d + 1.15 * ragged2 - 0.30 * np.clip(tongue, 0, 1) * (np.abs(up) < 0.5) * (U > 1.0)
    soot = np.maximum(soot, who * np.maximum(0.96 * (1 - step(q, 0.10 * w, 0.10 * w + 0.16)), (0.42 + 0.50 * scorch) * (1 - step(q, 0.45 * w, (0.55 + reach) * w))))
stripe = step(fbm(P, (0.16, 0.16, 3.0), 95, 3) + 0.12 * (fine - 0.5), 0.50, 0.62) * (np.abs(up) < 0.6)
soot = np.maximum(soot, turret * 0.72 * stripe * step(U + 0.5 * ragged2, 1.95, 2.5))                       # runs of smoke down the turret's sides
lick = np.zeros(full, np.float32)                                                                          # burning tyres: a black tongue over each wheel
for i, f0 in enumerate(SPEC["running"]["wheels"]):                                                         # no two tyres burnt alike, and neighbours ran together
    for side in (-1, 1):
        a, b, c = (np.sin((i * 2 + (side > 0) + 1) * np.array((12.9898, 78.233, 37.719))) * 43758.5) % 1
        lick = np.maximum(lick, (LS * side > 0) * (0.25 + 0.75 * a) * np.exp(-((F - f0 - 0.5 * (b - 0.5)) / (0.34 + 0.55 * c)) ** 2))
soot = np.maximum(soot, (hull & ~plate | plate & (U < 1.45)) * (np.abs(up) < 0.6) * (L > 1.0) * step(lick + 1.5 * ragged2 - 0.9 * np.clip(U - 1.05, 0, 1) + 0.20 * tongue, 0.25, 0.85) * step(F, -3.2, -2.6) * (1 - step(F, 1.7, 2.5)) * 0.80)
wheel = named("wheel_")
rim, seat = np.zeros(full, np.float32), np.zeros(full, np.float32)
for i in np.unique(pid[wheel]):
    q = pid == i
    r = np.hypot(F[q] - (F[q].max() + F[q].min()) / 2, U[q] - (U[q].max() + U[q].min()) / 2) if np.ptp(LS[q]) < np.ptp(F[q]) else 0
    rim[q] = step(r / 0.31, 0.80, 0.84) * (1 - step(r / 0.31, 0.87, 0.92)) if PARTS[i].startswith("wheel_rim_out") else 0
    seat[q] = step(r / 0.31, 0.86, 0.93) if PARTS[i].startswith("wheel_rim_out") else 0
soot = np.maximum(soot, 0.85 * rim * step(mid, 0.38, 0.52) + 0.25 * wheel * step(mid, 0.45, 0.65))         # a thin broken black line where the tyre sat
tread = np.maximum(seat, named("wheel_tyre", "wheel_band") * 1.0)
col = mix(col, mix(rusty * 0.85, (0.170, 0.150, 0.132), 0.75 * step(fbm(P, 0.10, 141, 3), 0.44, 0.60)), 0.85 * tread)      # rust and patchy ash of burnt rubber outside it
soot = np.maximum(soot, inner * (0.80 + 0.15 * fine))
soot = np.maximum(soot, gun * step(1.05 - 0.42 * np.hypot(F - 0.2, LS + 0.6) + 1.2 * ragged2, 0.42, 0.62) * 0.85)
inward = named("hull_") * (L < 1.60) * step(-(N[:, 0] * LS / np.maximum(L, 1e-3)), 0.4, 0.8) + named("hull_") * step(-up, 0.6, 0.9) * (U > 0.9) + named("ring_hull", "ring_turret") * step(-(N[:, 0] * (LS - (LS * 0)) - N[:, 1] * F) / np.maximum(np.hypot(F, LS), 1e-3), 0.3, 0.7) + named("turret_body", "turret_bustle") * step(0.35 - ao, 0.0, 0.2)
soot = np.maximum(soot, 0.96 * np.clip(inward, 0, 1))
hit = np.hypot(F + 0.60, (U - 1.31) * 1.15)
side_hit = named("hull_", "skirt_rail_r") * (LS < -1.45)
spatter = step(fbm(np.stack([np.arctan2(U - 1.31, F + 0.6) * 0.5, hit * 0.10, np.zeros(full)], 1).astype(np.float32), 0.075, 151, 2), 0.50, 0.58)
soot = np.maximum(soot, side_hit * np.maximum(1 - step(hit + 0.45 * ragged2, 0.22, 0.34), spatter * (1 - step(hit, 0.38, 0.72))) * 0.98)
soot = np.clip(soot + np.where(wheel, 0.08, 0.35) * step(1 - ao, 0.55, 1.0), 0, 1) * (0.94 + 0.12 * (fine - 0.5))
black = np.array((0.0095, 0.0088, 0.0084)) * (0.7 + 0.9 * fine)[:, None]
col = mix(col, black, np.clip(soot, 0, 1) * 0.96)

# Thin bare edges: the lip of the hit, the cracked ring and torn plates.
bare = np.clip(side_hit * step(edge + 0.2 * (fine - 0.5), 0.20, 0.40) * (hit < 0.24) * 1.4 + named("ring_hull", "ring_turret", "cupola_ring", "loader_ring", "grille_frame", "grille_slat", "driver_", "turret_bustle", "flap_", "skirt_", "fender_", "cheek_", "side_bin", "glacis_plate") * step(edge + 0.45 * (fine - 0.5), 0.42, 0.60) * 0.6, 0, 1)
col = mix(col, (0.290, 0.225, 0.175), bare * 0.65)
lip = named("ring_hull", "cupola_ring", "loader_ring", "grille_frame", "driver_") * step(up, 0.6, 0.9) * step(edge + 0.35 * (fine - 0.5), 0.10, 0.35) * 0.55
rays = 0.55 * side_hit * bell(hit + 0.25 * ragged2 - 0.175, 0.022) * step(mid, 0.36, 0.56)                # a broken rusty rim
col = mix(col, (0.190, 0.095, 0.050), np.clip(np.maximum(lip, rays), 0, 0.85))
col *= (0.90 + 0.20 * fine)[:, None] * (0.62 + 0.38 * step(ao, 0.0, 0.7))[:, None]

rough = 0.84 + 0.10 * rust + 0.10 * ash + 0.02 * paint + 0.14 * (fine - 0.5)
rough = rough + (0.98 - rough) * soot
rough = np.where(bare > 0.4, 0.66, rough)
h = 0.0040 * (fbm(P, 0.12, 107, 2) - 0.5) + 0.0050 * (fbm(P, 0.30, 55, 3) - 0.5) + 0.0018 * paint - 0.0024 * step(fbm(P, 0.07, 51, 3), 0.54, 0.66) + 0.0016 * fine      # armour does not buckle: only scale and blisters


def swatches(sheet, value):
    sheet[n - 16:, :len(KEYS) * 16] = value                                                               # wires too thin for their own texels
    return sheet


PL.save(OUT, "ext_burnt", swatches(PL.fill(mask, srgb(np.clip(col, 0.004, 0.9)), 0.22), srgb(np.array((0.070, 0.042, 0.028)))), True)
PL.save(OUT, "ext_orm", swatches(PL.fill(mask, np.stack([0.25 + 0.75 * ao, np.clip(rough, 0.6, 1), np.zeros(full)], 1), (1, 0.9, 0)), np.array((0.8, 0.9, 0))), False)
PL.save(OUT, "ext_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)
print(f"[paint {time.time() - T0:.1f}s] burnt {n}px, rust {rust.mean():.2f}, soot {soot.mean():.2f}, ash {ash.mean():.2f}, paint left {paint.mean():.3f}", flush=True)
