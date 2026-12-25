"""Attack helicopter stage 06: paint the one texture sheet from the baked data. All patterns are our own generated noise and shapes.

blender -b --python scripts/paint.py -- <asset dir> [half]
Writes textures_master/body_<scheme>.png (base colour), body_orm.png, body_normal.png and blur.png (rotor disc).
Both sides of the aircraft share the sheet, so every pattern is the same left and right.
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
NAME, OUT, COL = SPEC["name"], ASSET / "textures_master", SPEC["colours"]
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / f"{NAME}_uv.blend"))
me = bpy.data.objects[NAME].data
PARTS, KEYS = list(me["parts"]), list(me["key_names"])
COL["glass"] = [0.065, 0.080, 0.092]
# colour key: roughness, metalness, share of dust it holds
SURF = {"paint": (0.70, 0, 1), "dark": (0.66, 0, 0.8), "rubber": (0.86, 0, 1), "steel": (0.46, 0.75, 0.8), "fabric": (0.93, 0, 0.6), "interior": (0.74, 0, 0.5), "strap": (0.88, 0, 0.4), "tread": (0.94, 0, 0.9),
        "lens": (0.08, 0, 0.1), "lamp": (0.14, 0, 0.15), "red": (0.30, 0, 0.4), "green": (0.25, 0, 0.4), "strip": (0.45, 0, 0.4), "blur": (0.9, 0, 0), "glass": (0.1, 0, 0)}
METAL = {"steel": (0.25, 0.247, 0.24)}

D = {k: x[::2, ::2] if HALF else x for k, x in np.load(ASSET / "bake" / "body.npz").items()}
mask, n = D["mask"], D["mask"].shape[0]
X, N, ids = D["pos"][mask].astype(np.float32), D["nrm"][mask], np.rint(D["ids"][mask]).astype(int)
P = X * (1, 1, 1)
P[:, 0] = np.abs(P[:, 0])                                                               # left and right alike
P = P.astype(np.float32)
ao, edge = np.clip(D["ao"][mask], 0, 1), np.clip(1 - D["edge"][mask], 0, 1)
pid, kid = np.clip(ids[:, 0], 0, len(PARTS) - 1), np.clip(ids[:, 1], 0, len(KEYS) - 1)
is_ = lambda *k: np.isin(kid, [KEYS.index(x) for x in k if x in KEYS])                    # noqa: E731
named = lambda *pre: np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith(pre)])  # noqa: E731
F, U, L, up = -P[:, 1], P[:, 2], P[:, 0], N[:, 2]
side = 1 - np.abs(up)
fine, mid, big = fbm(P, 0.045, 1), fbm(P, 0.20, 5), fbm(P, 0.9, 9)
runs = fbm(P, (0.040, 0.040, 0.55), 13)                                                  # rain and oil down the sides
flow = fbm(P, (0.13, 1.6, 0.13), 17)                                                     # and back along the body in flight
base = np.array([METAL.get(k, COL[k]) for k in KEYS], np.float32)[kid]
rough, metal, holds = (np.array([SURF[k][i] for k in KEYS], np.float32)[kid] for i in range(3))
paint, dark, steel, rubber = is_("paint"), is_("dark"), is_("steel"), is_("rubber")
wheel = named("wheel_")
inside = np.isin(pid, [i for i, z in enumerate(me["zones"]) if z == "int"]) | (named("body_tub") & (L < 0.475) & (U > 1.19) & (F > 1.15) & (F < 3.93) & (ao < 0.72) & (N[:, 0] * np.sign(X[:, 0]) < 0.3))
skin = named("body_tub", "body_spine", "tail_body", "engine_l", "engine_r", "wing_l", "wing_r", "stabiliser") & ~inside
ao = np.where(skin | named("wing_walk"), np.maximum(ao, 0.80), ao)                                              # the skin under a hatch shows once a far level drops the hatch: keep it light

# ---------------------------------------------------------------- panel lines and rivet rows on the big skins
groove, rivet = np.zeros(len(P), np.float32), np.zeros(len(P), np.float32)
cell = np.zeros(len(P), np.float32)
W_LINE, OFF, PITCH, R_RIV = 0.0044, 0.024, 0.050, 0.0066


def line(sel, x, at, along, rows=(1, -1), pitch=PITCH):
    """A seam where coordinate x equals `at`, with a rivet row on each side."""
    d = x - at
    g = np.exp(-(d / W_LINE) ** 2) * sel
    np.maximum(groove, g, out=groove)
    for s in rows:
        t = (along / pitch - np.floor(along / pitch) - 0.5) * pitch
        r = np.hypot(d - s * OFF, t)
        np.maximum(rivet, step(R_RIV * 1.5 - r, 0, R_RIV) * sel, out=rivet)


flat = np.abs(up) > 0.72
across = np.where(flat, L, U)                                                            # the direction a frame line runs in
tub, spine, tail = named("body_tub") & ~inside, named("body_spine"), named("tail_body")
for f in (3.72, 2.60, 1.13, 0.38, -0.42, -1.00, -1.74, -2.42, -3.05, -3.86, -4.98, -5.52):
    line(tub, F, f, across)
for i, f in enumerate((3.72, 2.60, 1.13, 0.38, -0.42, -1.00, -1.74, -2.42, -3.05, -3.86, -4.98, -5.52)):
    cell += tub * (F < f) * (0.37 + 0.61 * (i % 3))
line(tub & ~flat & (F > -1.0), U, 1.27, F)
line(tub & ~flat & (F < -1.0), U, 1.66 + 0.052 * -(F + 1.0), F)                            # follows the rising boom
line(tub & flat & (up < 0), L, 0.33, F, (1,))
for f in (0.36, -0.62, -1.42, -2.34, -3.02):
    line(spine, F, f, across)
line(spine & ~flat, U, 2.62, F)
for u in (1.52, 2.98, 3.16, 3.80):
    line(tail & ~flat, U, u, F)
line(tail & ~flat & ((U > 2.98) | (U < 1.52)), F, -7.62, U)
line(tail & ~flat & (np.abs(U - 2.3) < 0.65), F, -6.16, U)
drain = np.zeros(len(P), np.float32)
for f0, f1, l1 in ((2.02, 2.52, 0.20), (1.30, 1.72, 0.15), (0.48, 1.06, 0.21), (-0.90, -0.50, 0.14), (-1.66, -1.10, 0.20), (-2.32, -1.86, 0.13)):                 # access panels along the keel
    keel = tub & (up < -0.72)
    line(keel & (F > f0) & (F < f1), L, l1, F, (-1,)), line(keel & (L < l1), F, f0, L, (1,)), line(keel & (L < l1), F, f1, L, (-1,))
    drain = np.maximum(drain, step(0.009 - np.hypot(F - f0 + 0.07, L - 0.05), 0, 0.004) * keel)
    aft = f0 + 0.07 - F
    drain = np.maximum(drain, 0.75 * keel * (aft > 0) * np.exp(-((L - 0.05) / (0.012 + 0.03 * np.clip(aft, 0, 2))) ** 2) * (1 - step(aft, 0.15, 1.1)) * (0.4 + 0.8 * mid))
wings = named("wing_l", "wing_r")
for l in (0.96, 1.48, 2.26):
    line(wings, L, l, F)
line(wings & (L > 0.96), F, 0.42, L), line(wings & (L > 0.96), F, -0.46, L)
stab = named("stabiliser")
line(stab, L, 0.62, F), line(stab, L, 1.02, F)
cowl = named("engine_l", "engine_r")
line(cowl, F, 0.34, across), line(cowl, F, -1.36, across)
for f in (0.62, -0.62):
    line(named("pod_body"), F, f, np.arctan2(U - SPEC["wing"]["podUp"], L - 2.26) * 0.2, (1,), 0.0785)
tint = np.modf(np.abs(np.sin(pid * 12.9898 + 4.1) * 43758.5453))[0].astype(np.float32) - 0.5      # every hatch was painted on another day
tint = np.where(tub, np.modf(cell * 1.618)[0] - 0.5, tint)

# ---------------------------------------------------------------- wear, dirt, soot
touch = named("step_", "grab_", "grip_", "wing_walk", "pedal", "lever", "stick_grip", "tail_bumper", "handle")
wear = step(edge * (0.40 + 1.2 * fine) * (0.7 + 0.6 * mid), 0.12, 0.27) * np.where(touch, 1.4, np.where(paint, 1.0, 0.7))
sill = paint & named("side_", "roof_", "front_") & (np.abs(U - 2.09) < 0.09)
wear = np.clip(wear * np.where(sill, 1.5, 1), 0, 1) * np.where(inside, 0.45, 1)
flakes = fbm(P, 0.020, 21, 2)
touched = named("step_", "grab_", "wing_walk", "side_", "bay_", "handle") + 0.6 * (named("body_tub") & (U < 1.15))                # where hands, boots and stones reach
chips = paint & ~inside & (flakes + 0.75 * edge + 0.05 * touched > 0.93) & (mid > 0.48) & (rivet < 0.1)
chips |= paint & (rivet > 0.5) & (mid > 0.66) & (fine > 0.55)                              # paint gone from some rivet heads
grime = step(1 - ao, 0.30, 0.95)
low = 1 - step(U + 0.25 * (mid - 0.5), 0.88, 1.50)
dust = (0.62 * low * (1 - 0.45 * step(-up, 0.6, 0.9)) * (0.3 + 0.9 * mid) + 0.10 * step(up, 0.55, 0.95) * big + 0.14 * grime * mid) * ~inside
RW = np.where(named("wheel_tail"), SPEC["gear"]["tail"]["wheel"][1], SPEC["gear"]["main"]["wheel"][1])
cf = np.where(named("wheel_tail"), SPEC["gear"]["tail"]["wheel"][0], SPEC["gear"]["main"]["wheel"][0])
r = np.hypot(F - cf, U - RW) / RW
dust = np.where(wheel, 0.14 + 0.26 * step(r, 0.7, 0.98) + 0.16 * grime, dust)
floor = named("lining_floor", "pedal")
dust = np.where(inside, 0.05 * step(up, 0.6, 0.95) * mid + 0.34 * floor * (0.3 + 0.9 * mid) + 0.08 * grime, dust)
dust = np.clip(dust * holds * np.where(inside | wheel | tub, 1, 0.5), 0, 0.8)

soot = 0.92 * step(-F, 1.75, 2.35) * (1 - step(-F, 3.0, 5.6)) * step(U + 0.2 * (mid - 0.5), 1.80, 2.25) * (0.25 + 0.75 * step(flow + 0.15 * (mid - 0.5), 0.30, 0.75)) * (tub | spine | named("shaft_cover", "boom", "glow_boom"))      # exhaust along the boom
soot = np.maximum(soot, named("exhaust_") * (0.12 + 0.75 * step(-F + 0.15 * (mid - 0.5), 1.75, 2.15)))
soot = np.maximum(soot, 0.80 * step(F, 2.2, 3.3) * (1 - step(F, 4.4, 5.0)) * (1 - step(U, 0.95, 1.30)) * step(mid + 0.3 * (fine - 0.5), 0.35, 0.65) * tub)                                    # gun smoke under the nose
soot = np.maximum(soot, named("pod_body", "pod_nose", "tube_") * step(F + 0.12 * (mid - 0.5), 0.60, 0.95) * (0.70 + 0.4 * fine))
soot = np.maximum(soot, 0.6 * named("pod_body") * step(-F, 0.55, 0.95) * (0.4 + 0.6 * mid))
soot = np.maximum(soot, 0.8 * named("gun_brake", "gun_barrel_m") * step(F, 4.3, 4.85))
grease = named("body_spine", "mast_", "spine_hatch", "spine_band") * (1 - step(np.hypot(F, L) + 0.5 * (mid - 0.5), 0.40, 1.10)) * step(up + 0.3 * mid, 0.1, 0.6)
grease = np.maximum(grease * (0.35 + 0.65 * step(mid, 0.4, 0.6)), named("swash", "rotor_hub", "mast", "pitch_", "link_", "blade_grip", "damper") * step(1 - ao + 0.4 * (mid - 0.5), 0.25, 0.7) * 0.8)
drips = step(fbm(P, (0.10, 0.5, 0.45), 61, 2), 0.42, 0.62) * step(runs + 0.10 * (fine - 0.5), 0.57, 0.72) * side * paint * ~inside * (0.35 + 0.65 * (tub | cowl | spine))

# ---------------------------------------------------------------- height in metres
h = 0.00030 * fbm(P, 0.38, 31, 2) * paint + 0.00010 * fine * dust - 0.0016 * groove + 0.0011 * rivet - 0.00025 * chips
grease = np.maximum(grease, drain)
h += is_("fabric", "strap") * (0.0011 * fbm(P, 0.055, 41, 3) + 0.0035 * fbm(P, 0.18, 45, 2)) + is_("tread") * 0.0010 * fbm(P, 0.016, 47, 2)
h += rubber * 0.00035 * fine + dark * 0.00007 * fbm(P, 0.012, 51, 2) + is_("interior") * 0.00015 * fine

rgh = rough + 0.12 * (mid - 0.5) + 0.05 * (fine - 0.5) - 0.10 * drips - 0.22 * grease
rgh = rgh + (0.93 - rgh) * dust * 0.85
rgh = rgh + (0.88 - rgh) * soot * 0.8
rgh = np.where(wear > 0.4, np.minimum(rgh, 0.50 + 0.2 * fine), rgh)
met = metal * (1 - dust) * (1 - soot)
gun, piston, blade, walk = named("gun_"), named("piston_", "tail_damper_rod"), named("blade_m", "blade_cuff", "tail_blade"), named("wing_walk")
heated = named("exhaust_")
met = np.where(named("wheel_l_rim", "wheel_tail_rim", "wheel_cap", "tail_hub", "gear_pin", "gear_axle", "brake_disc", "brake_caliper"), 0, met)
met = np.where(gun, 0.75 * (1 - dust) * (1 - soot), np.where(heated, 0.65 * (1 - soot), met))
rgh = np.where(gun, 0.42 + 0.25 * (mid - 0.5) + 0.3 * dust, np.where(piston, 0.24 + 0.2 * dust, np.where(blade | walk, np.maximum(rgh, 0.84), np.where(heated & (soot < 0.5), 0.48 + 0.2 * (mid - 0.5), rgh))))
dust = dust * np.where(blade | gun, 0.3, np.where(piston, 0.2, 1))
soak = step(-F, 1.05, 2.15) + 0.25 * (mid - 0.5)                                          # how hot the exhaust ran
rim = np.zeros(len(P), np.float32)
for i in np.flatnonzero([x.startswith("wing_walk") for x in PARTS]):
    s = np.flatnonzero(pid == i)
    if len(s) > 99:
        d = np.min([np.minimum(v - np.percentile(v, 1), np.percentile(v, 99) - v) for v in (F[s], L[s])], 0)
        rim[s] = (d < 0.030) * (0.6 + 0.6 * mid[s])

# ---------------------------------------------------------------- cockpit pictures, one per screen and dial


def picture(name, a, b, left):
    c = np.tile(np.array((0.006, 0.010, 0.011), np.float32), (len(a), 1))
    put = lambda m, rgb: c.__setitem__(m, rgb)                                           # noqa: E731
    green, amber, white = (0.05, 0.42, 0.16), (0.50, 0.26, 0.03), (0.42, 0.46, 0.46)
    if name.startswith("dash_dial"):
        rr, th = np.hypot(a, b), np.arctan2(a, b)
        put((rr > 0.74) & (rr < 0.92) & (np.abs(np.sin(th * 5)) < 0.22), white)
        put((np.abs(np.sin(th - (0.7 if name.endswith("0") else -2.2))) * rr < 0.075) & (np.cos(th - (0.7 if name.endswith("0") else -2.2)) > 0) & (rr < 0.70), white)
        if name.endswith("0"):
            put((rr < 0.5) & (b < -0.12), (0.10, 0.055, 0.025)), put((rr < 0.5) & (b > -0.02), (0.05, 0.12, 0.20))
    elif left:                                                             # horizon, speed and height tapes
        tilt = b - 0.10 * a
        put(tilt > 0, (0.035, 0.11, 0.20)), put(tilt <= 0, (0.105, 0.058, 0.026))
        put(np.abs(tilt) < 0.025, white)
        for k in (-0.5, -0.25, 0.25, 0.5):
            put((np.abs(tilt - k) < 0.018) & (np.abs(a) < (0.26 if abs(k) > 0.3 else 0.16)), white)
        put(np.abs(a) > 0.66, (0.006, 0.010, 0.011))
        put((np.abs(a) > 0.70) & (np.abs(a) < 0.90) & (np.modf((b + 2) * 6)[0] < 0.30), green)
        put((np.abs(b) < 0.035) & (np.abs(a) < 0.34) & (np.abs(a) > 0.12), amber)
    else:                                                                                # moving map with route and own position
        land = fbm(np.stack([a, b, np.zeros(len(a))], 1).astype(np.float32), 0.55, 77, 3)
        c[:] = mix(np.tile(np.array((0.012, 0.045, 0.024), np.float32), (len(a), 1)), (0.030, 0.105, 0.045), step(land, 0.40, 0.62))
        put(np.abs(land - 0.50) < 0.012, (0.09, 0.24, 0.10))
        put(np.abs(np.hypot(a, b + 0.25) - 0.62) < 0.022, green)
        put((np.abs(a - 0.35 * (b + 0.25)) < 0.026) & (b > -0.25), amber)
        put((np.abs(a) < 0.11 * (0.05 - (b + 0.10)) / 0.2 + 0.0) & (b < -0.05) & (b > -0.35), white)
        put(b > 0.84, (0.006, 0.010, 0.011)), put((b > 0.87) & (np.modf((a + 2) * 4)[0] < 0.55), green)
    return c


glow = np.full((len(P), 3), np.nan, np.float32)
for i, name in enumerate(PARTS):
    s = np.flatnonzero(pid == i) if name.startswith(("screen_", "dash_dial_face_")) else ()
    if len(s) < 300 * (n / 1024) ** 2:                                                   # strays from the neighbours
        continue
    q = X[s]
    span = [np.percentile(q[:, k], (1.5, 98.5)) for k in (0, 2)]                          # a few pixels on the rim belong to the neighbour
    a, b = ((q[:, k] - e.mean()) / (np.ptp(e) / 2) for k, e in zip((0, 2), span))
    a = -a                                                                               # right as the crew sees it
    dot = 0.5 * np.sqrt(4 / len(s))                                                      # half a pixel, to smooth the lines
    glow[s] = sum(picture(name, a + dx * dot, b + dy * dot, q[:, 0].mean() > 0) for dx, dy in ((-.5, -.25), (.25, -.5), (.5, .25), (-.25, .5))) / 4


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
    col[gun] = (0.085, 0.086, 0.090)
    col[piston] = (0.17, 0.17, 0.175)
    col[blade] = (0.017, 0.018, 0.018)
    col[walk] = pc * 1.05 * (0.72 + 0.6 * fbm(P[walk], 0.014, 71, 2))[:, None]
    col[named("wheel_l_rim", "wheel_tail_rim", "wheel_cap", "tail_hub", "gear_pin", "gear_axle", "brake_disc", "brake_caliper")] = pc * 0.62
    col = mix(col, (0.21, 0.21, 0.15), np.clip(rim, 0, 1) * 0.22)
    hot = np.stack([np.interp(soak, (0, 0.3, 0.5, 0.72, 1), v) for v in ((0.13, 0.135, 0.095, 0.060, 0.04), (0.125, 0.112, 0.070, 0.057, 0.04), (0.115, 0.080, 0.054, 0.064, 0.042))], 1)
    col[heated] = hot[heated]
    # rotor tips in worn yellow, so nobody walks into them
    tip = named("blade_m", "blade_edge") * step(np.hypot(F, L), SPEC["rotor"]["radius"] - 0.195, SPEC["rotor"]["radius"] - 0.187)
    tc = SPEC["tailRotor"]["centre"]
    tip = np.maximum(tip, named("tail_blade") * step(np.hypot(F - tc[0], U - tc[1]), 0.610, 0.616))
    col = mix(col, (0.44, 0.255, 0.015), tip * (1 - 0.35 * mid))
    col *= (1 + 0.36 * tint * paint * ~inside)[:, None]
    col *= (1 + 0.34 * (big - 0.5) + 0.18 * (mid - 0.5) + 0.06 * (fine - 0.5))[:, None]
    col = mix(col, (0.33, 0.335, 0.27), 0.085 * step(up, 0.4, 1.0) * paint * (0.6 + 0.8 * big))      # bleached by the sun on top
    col = mix(col, col * 0.62, drips * 0.70)
    col = mix(col, col * 0.50, grime * np.where(inside, 0.4, 0.70))
    col = mix(col, col * 0.30, groove * 0.80)
    col = mix(col, col * 1.18, rivet * 0.45)
    worn = np.where(paint[:, None], col * 1.5 + 0.040, np.where(rubber[:, None], col * 1.5, (0.17, 0.167, 0.160)))
    col = mix(col, worn, wear * 0.72)
    col[chips] = np.array((0.100, 0.098, 0.080)) * (0.7 + 0.5 * fine[chips])[:, None]         # primer
    col = mix(col, np.array((0.012, 0.0115, 0.011)), soot * 0.85)
    col = mix(col, np.array((0.016, 0.014, 0.011)), grease * 0.70)
    soils = np.where(rubber[:, None], soil * 0.55 + soil.mean() * 0.25, soil)
    col = mix(col, soils * (0.80 + 0.40 * fine)[:, None], dust)
    col = mix(col, col * 0.45, groove * step(dust, 0.05, 0.3) * 0.8)                          # seams stay dark under the dust
    lit = ~np.isnan(glow[:, 0])
    col[lit] = glow[lit]
    PL.save(OUT, f"body_{scheme}", swatches(PL.fill(mask, srgb(np.clip(col, 0.004, 0.95)), 0.30),
                                             {k: srgb(np.array(METAL.get(k, S["paint"] if k == "paint" else S["canvas"] if k == "fabric" else COL[k])) * 0.9 + soil * 0.05) for k in KEYS}), True)
orm = PL.fill(mask, np.stack([0.30 + 0.70 * ao, np.clip(rgh, 0.05, 1), np.clip(met, 0, 1)], 1), (1, 0.8, 0))
PL.save(OUT, "body_orm", swatches(orm, {k: np.array([0.85, min(1, SURF[k][0] + 0.08), SURF[k][1] * 0.8]) for k in KEYS}), False)
PL.save(OUT, "body_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)

# ---------------------------------------------------------------- the spinning rotor: a thin grey disc, denser near the hub, with a faint ring where the yellow tips pass
m = 512
y, x = (np.mgrid[0:m, 0:m] + 0.5) / m * 2 - 1
rr, th = np.hypot(x, y), np.arctan2(y, x)
ring = np.exp(-((rr - 0.976) / 0.008) ** 2)


def disc(blades, thin, hub, ghost, tip):
    """One spinning rotor: colour and transparency."""
    al = thin + hub * np.clip(1 - rr, 0, 1) ** 1.5 + ghost * np.clip(np.cos(th * blades + 1.2 * rr) * 0.5 + 0.5, 0, 1) ** 9 * np.clip(rr * 2, 0, 1)
    al = al * step(rr, 0.045, 0.085) * (1 - step(rr, 0.985, 0.999)) + tip * ring * (rr < 0.995)
    return np.concatenate([srgb(np.array((0.036, 0.037, 0.036)) + ring[..., None] * np.array((0.15, 0.10, 0.015)) * (1 if tip < 0.1 else 2.2)), al[..., None]], 2)


both = [disc(4, 0.07, 0.13, 0.20, 0.035), disc(9, 0.36, 0.10, 0.16, 0.20)]                 # main rotor, tail fan
both = both if PARTS.index("rotor_blur") < PARTS.index("tail_blur") else both[::-1]
img = bpy.data.images.new("blur", 2 * m, m, alpha=True)
img.alpha_mode = "CHANNEL_PACKED"
img.pixels.foreach_set(np.concatenate(both, 1).astype(np.float32).ravel())
img.filepath_raw, img.file_format = str(OUT / "blur.png"), "PNG"
img.save()
print(f"[paint {time.time() - T0:.1f}s] body {n}px, dust {dust.mean():.2f}, worn {wear.mean():.3f}, chips {chips.mean():.4f}, soot {soot.mean():.3f}", flush=True)
