"""Tank stage 07: paint the one texture sheet from the baked data. All patterns are our own generated noise and shapes.

blender -b --python scripts/paint.py -- <asset dir> [half]
Writes textures_master/body_<scheme>.png (base colour), body_orm.png and body_normal.png.
Both sides of the tank share the sheet, so every pattern is the same left and right.
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import paint_lib as PL  # noqa: E402
from paint_lib import fbm, mix, srgb, step  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
ASSET, HALF, T0 = Path(args[0]).resolve(), "half" in args, time.time()
SPEC = json.loads((ASSET / "vehicle.json").read_text())
NAME, OUT, COL, R = SPEC["name"], ASSET / "textures_master", SPEC["colours"], SPEC["running"]
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / f"{NAME}_uv.blend"))
me = bpy.data.objects[NAME].data
PARTS, KEYS = list(me["parts"]), list(me["key_names"])
# colour key: roughness, metalness, share of dust it holds
SURF = {"paint": (0.74, 0, 1), "dark": (0.62, 0, 0.7), "rubber": (0.88, 0, 0.62), "steel": (0.46, 0.75, 0.8), "track": (0.62, 0.55, 0.8), "fabric": (0.94, 0, 0.7), "interior": (0.70, 0, 0.3), "strap": (0.88, 0, 0.5),
        "lens": (0.08, 0, 0.12), "lamp": (0.14, 0, 0.2), "red": (0.30, 0, 0.4), "glass": (0.1, 0, 0)}
METAL = {"steel": (0.25, 0.247, 0.24), "track": (0.105, 0.090, 0.076)}

D = {k: x[::2, ::2] if HALF else x for k, x in np.load(ASSET / "bake" / "body.npz").items()}
mask, n = D["mask"], D["mask"].shape[0]
X, N, ids = D["pos"][mask].astype(np.float32), D["nrm"][mask], np.rint(D["ids"][mask]).astype(int)
P = X.copy()
P[:, 0] = np.abs(P[:, 0])                                                               # left and right alike
ao, edge = np.clip(D["ao"][mask], 0, 1), np.clip(1 - D["edge"][mask], 0, 1)
pid, kid = np.clip(ids[:, 0], 0, len(PARTS) - 1), np.clip(ids[:, 1], 0, len(KEYS) - 1)
is_ = lambda *k: np.isin(kid, [KEYS.index(x) for x in k if x in KEYS])                    # noqa: E731
named = lambda *pre: np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith(pre)])  # noqa: E731
F, U, L, up, aft = -P[:, 1], P[:, 2], P[:, 0], N[:, 2], N[:, 1]
side = 1 - np.abs(up)
fine, mid, big = fbm(P, 0.045, 1), fbm(P, 0.20, 5), fbm(P, 0.9, 9)
runs = fbm(P, (0.022, 0.022, 0.60), 13)                                                  # rain down the sides
base = np.array([METAL.get(k, COL[k]) for k in KEYS], np.float32)[kid]
rough, metal, holds = (np.array([SURF[k][i] for k in KEYS], np.float32)[kid] for i in range(3))
paint, dark, steel, rubber, chain = is_("paint"), is_("dark"), is_("steel"), is_("rubber"), named("track_", "spare_link", "spare_horn", "spare_pad")
wheel = named("wheel_", "idler_rim", "idler_hub", "sprocket_")
inside = is_("interior")
hull, tur = named("hull_upper", "hull_core"), named("turret_body", "turret_bustle")

ao = np.where((named("hull_upper", "turret_bustle", "turret_body") & (up > 0.7)), np.maximum(ao, 0.86), ao)        # both sides share these tops: no shadow of a fitting that stands on one side only

# ---------------------------------------------------------------- weld seams, plate joints and the anti-slip coat
groove, weld = np.zeros(len(P), np.float32), np.zeros(len(P), np.float32)


def seam(sel, x, at, along, bead=True):
    """A weld where coordinate x equals `at`: a raised, rippled bead; or a plain joint."""
    d = x - at + 0.0012 * np.sin(along * 190)
    if bead:
        np.maximum(groove, 0.8 * np.exp(-((np.abs(d) - 0.019) / 0.0055) ** 2) * sel, out=groove)          # dirt along both sides of the bead
        np.maximum(weld, np.exp(-(d / 0.0115) ** 2) * (0.75 + 0.25 * np.sin(along * 420)) * sel, out=weld)
    else:
        np.maximum(groove, np.exp(-(d / 0.0045) ** 2) * sel, out=groove)


top = up > 0.72
body, bustle, upper = named("turret_body"), named("turret_bustle"), named("hull_upper")
seam(body & top & (L < 0.98), F, 0.02, L), seam(body & top & (F < 0.02), L, 0.0, F, False)
seam(body & ~top & (F < 0.3), F, -0.55, U), seam(bustle & ~top, F, -1.62, U)
seam(upper & top, F, 1.18, L), seam(upper & top & (F < -1.42), F, -1.45, L, False), seam(upper & top & (F < -1.45), F, -2.02, L, False), seam(upper & top & (F < -1.45), F, -3.18, L, False)
seam(upper & top & (F < -1.45), L, 1.10, F, False), seam(upper & top & (F > 1.18), L, 0.98, F)
seam(upper & ~top & (side > 0.4), F, 0.60, U), seam(upper & ~top & (side > 0.4), F, -1.45, U)
seam(named("hull_core") & (np.abs(aft) > 0.6), U, 0.78, L)
near_edge = step(edge + 0.10 * (mid - 0.5), 0.02, 0.12)
walk = (body | bustle | upper) & top
walk &= ~(upper & (F > 2.18))
margin = np.zeros(len(P), np.float32)
for sel, lim_f, lim_l in ((body, (-1.0, 0.40), 0.88), (bustle, (-2.10, -1.02), 0.90), (upper, (-3.30, 2.12), 1.49)):
    inner = np.minimum(np.minimum(F - lim_f[0], lim_f[1] - F), lim_l - L)
    margin = np.where(sel, step(inner, -0.004, 0.006), margin)
grip = (walk * margin * (0.55 + 0.45 * step(fbm(P, 0.55, 61, 2) + 0.2 * (fine - 0.5), 0.30, 0.46))) * (1 - np.clip(weld + groove, 0, 1))        # worn thin where boots go
grit = fbm(P, 0.0085, 63, 2)
tint = np.modf(np.abs(np.sin(pid * 12.9898 + 4.1) * 43758.5453))[0].astype(np.float32) - 0.5      # every fitting was painted on another day
tint = np.where(hull | tur | wheel | chain, 0, tint)

# ---------------------------------------------------------------- wear, dirt, soot
touch = named("step_", "commander_hatch", "loader_hatch", "driver_hatch", "cupola_ring", "loader_ring", "basket_", "turret_eye", "lamp_guard", "side_bin_lid", "deck_box_lid", "lift_eye")
low = 1 - step(U + 0.30 * (mid - 0.5), 0.55, 1.45)
wear = step(edge * (0.45 + 1.3 * fine) * (0.65 + 0.75 * mid) * np.where(touch, 1.5, 1), 0.07, 0.20) * np.where(paint | dark, 1.0, 0.7)
wear *= np.where((hull | tur) & (np.abs(up) > 0.93), 0.1, 1)                               # flat tops: only where a fitting is let in, not an edge
wear = np.clip(wear * np.where(named("skirt_", "fender_", "sprocket_ring"), 1.3, 1), 0, 1) * np.where(inside, 0.45, 1)
flakes = fbm(P, 0.020, 21, 2)
wear *= np.where(named("spare_"), 0.25, np.where(named("slot_visor"), 0.4, 1))
flat_top = (hull | tur) & (np.abs(up) > 0.93)
chips = paint & (flakes + np.where(flat_top, 0, 0.9) * np.minimum(edge, 0.3) + 0.07 * touch + 0.05 * low + 0.05 * named("skirt_", "fender_", "side_bin", "glacis", "cheek_") - 0.07 * (edge < 0.04) > 0.90) & (mid > 0.44)
grime = step(1 - ao, 0.30, 0.95)
splash = step(fbm(P, (0.05, 0.05, 0.075), 71, 3), 0.50, 0.74)                              # clods thrown up by the tracks
spray = ~rubber * step(fbm(P, 0.050, 73, 2) + 0.50 * step(1.30 - U, 0.0, 0.7), 0.80, 1.05)              # fine spatter, denser towards the ground
mud = 1 - step(U + 0.34 * (runs - 0.5) + 0.22 * (mid - 0.5) + 0.12 * (big - 0.5), 0.74, 1.12)      # thick at the bottom, ragged upper edge
dust = 0.88 * mud * (0.65 + 0.5 * mid) + 0.22 * low * mid + 0.55 * spray * low + 0.18 * step(up, 0.55, 0.95) * (0.4 + big) + 0.18 * grime * mid
dust += (0.42 * splash * step(1.30 - U + 0.3 * (big - 0.5), 0.0, 0.55) + 0.04) * named("skirt_", "fender_", "mud_flap", "side_plate", "hull_core")
rear = (named("hull_upper", "exhaust_", "rear_", "tail_lamp", "mud_flap", "phone", "hitch", "tow_", "side_plate", "hull_core") & (F < -3.35))
dust += rear * 0.20 * (0.4 + 0.9 * mid)
wu = R["pinUp"] + R["inner"] + R["wheelRadius"]                                            # copies share the first wheel's picture
idl, spr = named("idler_"), named("sprocket_")
cf, cu, cr = (np.where(idl, a, np.where(spr, b, c)) for a, b, c in zip(R["idler"], (*R["sprocket"][:2], 0.31), (R["wheels"][0], wu, R["wheelRadius"])))
r = np.hypot(F - cf, U - cu) / cr
dust = np.where(wheel, 0.16 + 0.55 * step(r + 0.10 * (mid - 0.5), 0.42, 0.92) + 0.50 * grime + 0.08 * (mid - 0.5), dust)
strip = named("skirt_flap", "mud_flap", "fender_flap") & rubber                            # hanging rubber: an even film of dust, thicker at the lower edge
dust = np.where(strip, 0.22 + 0.55 * (1 - step(U, np.where(named("skirt_flap"), 0.60, 0.70), np.where(named("skirt_flap"), 0.77, 1.05))) + 0.20 * (big - 0.5), dust)
dust = np.where(wheel & rubber, 0.34 + 0.40 * mid - 0.25 * (r > 0.985), dust)
dust = np.where(chain, 0.30 + 0.55 * step(1 - ao + 0.7 * (mid - 0.5), 0.10, 0.75), dust)
dust = np.where(chain & (edge > 0.12), dust * 0.35, dust)
dust = np.where(chain & rubber, dust * 0.45, dust)
dust = np.where(inside, 0.10 * grime, dust)
dust = np.clip(dust * holds, 0, 0.88)

soot = named("exhaust_") * (0.55 + 0.5 * mid)
plume = np.exp(-((L / (0.80 + 0.9 * np.clip(U - 1.40, 0, 0.3))) ** 6)) * step(-F + 0.45 * (mid - 0.5), 2.70, 3.36) * step(U + 0.15 * (mid - 0.5), 1.12, 1.32)
soot = np.maximum(soot, 0.95 * plume * (0.55 + 0.6 * mid) * (hull | named("grille_frame", "deck_spine", "rear_can")))              # hot air climbs the rear edge
m = SPEC["turret"]["muzzle"]
soot = np.maximum(soot, named("barrel", "muzzle_mirror") * ~named("barrel_band") * step(F + 0.20 * (mid - 0.5), m - 1.15, m - 0.10) * 0.95)
soot = np.maximum(soot, named("barrel_bore"))
soot = np.maximum(soot, named("mg_brake", "coax_") * 0.7 + named("smoke_tube_") * (0.25 + 0.5 * mid))
grease = named("sprocket_drum", "sprocket_nuts", "wheel_hub", "idler_hub", "final_drive", "arm_pivot", "arm_seat", "fuel_cap", "mg_race", "commander_hatch_pin", "loader_hatch_pin", "driver_hatch_pin", "radar_drive_ring") * step(1 - ao + 0.7 * (mid - 0.5), 0.10, 0.55) * 0.75
spill = np.exp(-(np.hypot(F + 1.76, L) / 0.16) ** 2) * upper * top * step(mid, 0.35, 0.6)          # fuel round the filler cap
grease = np.maximum(grease, spill * 0.7)
drips = step(fbm(P, (0.10, 0.5, 0.45), 67, 2), 0.46, 0.64) * step(runs + 0.10 * (fine - 0.5), 0.60, 0.70) * side * paint * (0.45 + 0.55 * (hull | tur | named("skirt_", "side_bin", "cheek_")))
rust = chain * step(fbm(P, 0.05, 81, 3), 0.45, 0.70) * 0.7 + named("tow_shackle", "tow_pin", "hitch_hook", "cable_", "exhaust_slat") * step(mid + 0.3 * (fine - 0.5), 0.45, 0.70) * 0.6
rust = np.maximum(rust * ~rubber, chips * step(big, 0.45, 0.6) * 0.3)

gun_metal = named("mg_", "coax_", "tow_", "hitch_hook", "arm_")

# ---------------------------------------------------------------- height in metres
h = 0.00045 * fbm(P, 0.42, 31, 2) * paint + 0.00014 * fine * dust - 0.0017 * groove + 0.0042 * weld - 0.00025 * chips + 0.0020 * grip * grit
cloth = is_("fabric", "strap")
fold = 1 - np.abs(2 * fbm(P, (0.10, 0.045, 0.045), 41, 3) - 1)                             # sharp creases across the roll
fold = step(fold, 0.55, 0.98)
weave = 0.5 + 0.25 * np.sin(P[:, 0] * 620) + 0.25 * np.sin((P[:, 1] + P[:, 2]) * 620)
h += cloth * (0.0060 * fold + 0.0050 * fbm(P, 0.18, 45, 2) + 0.0002 * weave) + 0.0030 * splash * step(dust, 0.35, 0.7) * (fine - 0.2) * ~chain
h += rubber * 0.00040 * fine + (dark | chain) * 0.00022 * fbm(P, 0.012, 51, 2)

rgh = rough + 0.12 * (mid - 0.5) + 0.05 * (fine - 0.5) - 0.08 * drips - 0.25 * grease + 0.14 * grip
rgh = rgh + (0.94 - rgh) * dust * 0.90
rgh = rgh + (0.90 - rgh) * np.clip(soot, 0, 1) * 0.8
rgh = np.where(paint & (grease < 0.1), np.maximum(rgh, 0.70), rgh)
rgh = np.where((wear > 0.4) & ~rubber, np.minimum(rgh, 0.52 + 0.2 * fine), rgh)
met = metal * (1 - dust) * (1 - np.clip(soot, 0, 1)) * (1 - 0.8 * rust)
fitted = steel & ~gun_metal                                                              # pins, latches and rods are painted over
met, rgh = np.where(fitted & (wear < 0.5), 0, met), np.where(fitted, np.maximum(rgh, 0.60), rgh)
gun, bare = named("mg_") & (dark | steel), chain & ~named("spare_") & (named("track_horn") | (edge > 0.16)) & (fine > 0.42)
met = np.where(gun, 0.70 * (1 - dust), met)
rgh = np.where(gun, 0.42 + 0.25 * (mid - 0.5) + 0.3 * dust, rgh)
met, rgh = np.where(bare & ~rubber, 0.70, met), np.where(bare & ~rubber, 0.40 + 0.2 * fine, rgh)


def swatches(sheet, table):
    k16 = 16 * n // 2048
    for i, k in enumerate(KEYS):
        sheet[n - k16:, i * k16:(i + 1) * k16] = table[k]
    return sheet


for scheme, S in SPEC["schemes"].items():
    soil, pc = np.array(S["dust"], np.float32), np.array(S["paint"], np.float32)
    col = base.copy()
    col[paint] = pc
    col[is_("fabric")] = np.array(S["canvas"], np.float32)
    col[named("basket_bag")] *= (0.80, 0.86, 0.80)
    col[gun] = (0.070, 0.071, 0.075)
    col[inside] = np.array(COL["interior"], np.float32)
    col[fitted] = pc * 0.85
    col[named("spare_link", "spare_horn")] = (0.060, 0.050, 0.042)
    col = mix(col, col * 0.82, cloth * fold)
    col = mix(col, col * (0.90 + 0.2 * weave)[:, None], cloth * 0.6)
    col[named("basket_roll_strap")] = (0.040, 0.040, 0.030)
    lens = is_("lens")
    col[lens] = (np.array((0.006, 0.015, 0.019)) * (0.5 + 1.6 * step(mid + 0.4 * (big - 0.5), 0.3, 0.8))[:, None])[lens]
    col[is_("lamp")] = (np.array((0.42, 0.42, 0.40)) * (0.55 + 0.6 * ao)[:, None])[is_("lamp")]
    col *= (1 + 0.26 * tint * paint)[:, None]
    col *= (1 + 0.36 * (big - 0.5) + 0.20 * (mid - 0.5) + 0.06 * (fine - 0.5))[:, None]
    col = mix(col, (0.30, 0.295, 0.215), 0.13 * step(up, 0.4, 1.0) * paint * (0.6 + 0.8 * big))          # bleached by the sun on top
    col = mix(col, col * (0.44 + 0.50 * grit)[:, None], grip * 0.90)
    col = mix(col, col * 0.62 + soil * 0.06, drips * 0.55)
    col = mix(col, col * 0.48, grime * np.where(inside, 0.5, 0.75))
    col = mix(col, col * 0.26, groove * 0.85)
    col = mix(col, col * 1.22, weld * 0.7)
    worn = np.where(paint[:, None], col * 1.7 + 0.060, np.where(rubber[:, None], col * 1.4, (0.20, 0.195, 0.185)))
    col = mix(col, worn, wear * 0.85)
    col[chips] = np.array((0.095, 0.078, 0.060)) * (0.7 + 0.5 * fine[chips])[:, None]         # primer
    col = mix(col, np.array((0.100, 0.055, 0.032)) * (0.7 + 0.6 * fine)[:, None], np.clip(rust, 0, 1) * 0.75)
    col = mix(col, np.array((0.018, 0.016, 0.012)), grease * 0.75)
    wet = 1 - 0.24 * splash * step(low, 0.2, 0.8)                                          # fresh mud is darker than dry dust
    soils = np.where((rubber | chain)[:, None], soil * 0.42 + soil.mean() * 0.26, soil) * (0.78 + 0.44 * fine)[:, None] * wet[:, None]
    col = mix(col, soils, dust)
    col = mix(col, np.array((0.013, 0.0125, 0.012)), np.clip(soot, 0, 1) * 0.88)                # smoke settles on top of the dust
    col = mix(col, (0.20, 0.19, 0.18), (bare & ~rubber) * 0.55)                                # links polished by stones and teeth
    col = mix(col, col * 0.45, groove * step(dust, 0.05, 0.3) * 0.7)
    far = np.median(col[chain & ~rubber & ~named("spare_")], 0) * 0.72                          # the belt of the far levels stands for links, gaps and shadow
    dusty = {"track": 0.45, "rubber": 0.3}
    PL.save(OUT, f"body_{scheme}", swatches(PL.fill(mask, srgb(np.clip(col, 0.004, 0.95)), 0.30),
                                             {k: srgb(far) if k == "track" else srgb((1 - dusty.get(k, 0.12)) * np.array(S["paint"] if k in ("paint", "steel") else METAL.get(k, S["canvas"] if k == "fabric" else COL[k])) + dusty.get(k, 0.12) * soil * 0.8) for k in KEYS}), True)
orm = PL.fill(mask, np.stack([0.30 + 0.70 * ao, np.clip(rgh, 0.05, 1), np.clip(met, 0, 1)], 1), (1, 0.8, 0))
PL.save(OUT, "body_orm", swatches(orm, {k: np.array([0.85, min(1, SURF[k][0] + 0.10), 0 if k in ("steel", "track") else SURF[k][1] * 0.6]) for k in KEYS}), False)
PL.save(OUT, "body_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)
print(f"[paint {time.time() - T0:.1f}s] body {n}px, dust {dust.mean():.2f}, worn {wear.mean():.3f}, chips {chips.mean():.4f}, soot {soot.mean():.3f}", flush=True)
