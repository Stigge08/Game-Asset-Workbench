"""Transport helicopter stage 06: paint one texture sheet from the baked data. All patterns are our own generated noise and shapes.

blender -b --python scripts/paint.py -- <asset dir> <ext|int> [half]
Writes textures_master/<sheet>_<scheme>.png (base colour), <sheet>_orm.png, <sheet>_normal.png and, with ext, blur.png (rotor discs).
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
ASSET, SHEET, HALF, T0 = Path(args[0]).resolve(), args[1], "half" in args, time.time()
SPEC = json.loads((ASSET / "vehicle.json").read_text())
NAME, OUT, COL, H = SPEC["name"], ASSET / "textures_master", SPEC["colours"], SPEC["hold"]
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / f"{NAME}_uv.blend"))
me = bpy.data.objects[NAME].data
PARTS, KEYS = list(me["parts"]), list(me["key_names"])
COL["glass"] = [0.02, 0.03, 0.035]
# colour key: roughness, metalness, share of dust it holds
SURF = {"paint": (0.72, 0, 1), "dark": (0.64, 0, 0.8), "rubber": (0.88, 0, 1), "steel": (0.46, 0.75, 0.7), "interior": (0.76, 0, 0.6), "floor": (0.80, 0, 1), "fabric": (0.94, 0, 0.6), "webbing": (0.90, 0, 0.5), "lens": (0.08, 0, 0.1),
        "lamp": (0.25, 0, 0.2), "red": (0.32, 0, 0.3), "green": (0.32, 0, 0.3), "strip": (0.55, 0, 0.5), "screen": (0.16, 0, 0.1), "blur": (0.9, 0, 0), "glass": (0.1, 0, 0)}
METAL = {"steel": (0.25, 0.247, 0.24)}

D = {k: x[::2, ::2] if HALF else x for k, x in np.load(ASSET / "bake" / f"{SHEET}.npz").items()}
mask, n = D["mask"], D["mask"].shape[0]
X, N, ids = D["pos"][mask].astype(np.float32), D["nrm"][mask], np.rint(D["ids"][mask]).astype(int)
P = X.copy()
P[:, 0] = np.abs(P[:, 0])                                                               # left and right alike
ao, edge = np.clip(D["ao"][mask], 0, 1), np.clip(1 - D["edge"][mask], 0, 1)
pid, kid = np.clip(ids[:, 0], 0, len(PARTS) - 1), np.clip(ids[:, 1], 0, len(KEYS) - 1)
is_ = lambda *k: np.isin(kid, [KEYS.index(x) for x in k if x in KEYS])                    # noqa: E731
named = lambda *pre: np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith(pre)])  # noqa: E731
holding = lambda *mid_: np.isin(pid, [i for i, x in enumerate(PARTS) if any(k in x for k in mid_)])      # noqa: E731
F, U, L, up = -P[:, 1], P[:, 2], P[:, 0], N[:, 2]
side = 1 - np.abs(up)
fine, mid, big = fbm(P, 0.045, 1), fbm(P, 0.20, 5), fbm(P, 0.9, 9)
runs = fbm(P, (0.040, 0.040, 0.55), 13)                                                  # rain and oil down the sides
flow = fbm(P, (0.13, 1.6, 0.13), 17)                                                     # and back along the body in flight
base = np.array([METAL.get(k, COL[k]) for k in KEYS], np.float32)[kid]
rough, metal, holds = (np.array([SURF[k][i] for k in KEYS], np.float32)[kid] for i in range(3))
paint, dark, steel, rubber = is_("paint"), is_("dark"), is_("steel"), is_("rubber")
wheel, INT = named("wheel_"), SHEET == "int"
none = np.zeros(len(P), np.float32)
S = PL.Seams(len(P))
S.WIDTH, S.OFF, S.PITCH, S.HEAD = 0.0060, 0.032, 0.090, 0.0095                              # about 8 mm to a pixel: finer rivets would smudge
flat = np.abs(up) > 0.72
across = np.where(flat, L, U)                                                            # the direction a frame line runs in
shell, spine, pylon, cowl, pods = named("hull_shell"), named("front_pylon"), named("rear_pylon"), named("engine_l", "engine_r") & paint, named("sponson_")
cell, soot, grease, walk, stripe, tip, quilt = (none.copy() for _ in range(7))

if not INT:
    # ------------------------------------------------------------ panel seams and rivets
    frames = (6.95, 6.25, 5.45, 4.85, 3.12, 2.72, 1.25, -0.18, -1.30, -2.42, -3.52, -4.62, -5.70, -6.80, -7.90, -8.95)
    for i, f in enumerate(frames):
        S.line(shell, F, f, across)
        cell += shell * (F < f) * (0.37 + 0.61 * (i % 3))
    for u in (0.98, 1.42, 2.72):
        S.line(shell & ~flat & (F < 4.85) & (F > -4.9), U, u, F)
    S.line(shell & ~flat & (F > 4.85) & (F < 7.2), U, 1.34, F)
    S.line(shell & flat & (up > 0), L, 0.95, F)
    S.line(shell & flat & (up < 0), L, 0.62, F)
    for f in (5.62, 4.45, 3.10, 1.60, 0.10, -1.40, -2.90):
        S.line(spine, F, f, across)
    S.line(spine & ~flat & (F > 3.3), U, 3.22, F)
    for u in (3.45, 4.12, 4.80):
        S.line(pylon & ~flat, U, u, F)
    for f in (-6.55, -7.35, -8.55):
        S.line(pylon & ~flat, F, f, U)
    for f in (-5.75, -6.95, -8.30):
        S.line(cowl, F, f, np.arctan2(U - 3.62, L - 0.90) * 0.41, (1, -1), 0.0859)
    for f in (-3.02, -4.18):
        S.line(pods, F, f, across)
    S.box(pods & ~flat, F, U, -2.94, -2.70, 0.80, 1.04)                                    # fuel cap, hatches along the nose and the pylon
    S.box(shell & ~flat, F, U, 6.45, 6.92, 0.72, 0.92)
    S.box(shell & ~flat, F, U, -2.30, -1.60, 0.52, 0.66)
    S.box(pylon & ~flat, F, U, -8.45, -7.50, 4.22, 4.70)
    for i, f in enumerate((4.5, 2.0, 0.4, -2.2)):
        S.box(shell & (up < -0.8), F, L, f - 0.36, f + 0.36, 0.10, 0.44)
    walk = ((shell & (up > 0.80) & (L < 0.93) & (F < 2.6) & (F > -4.4)) | (named("engine_fairing") & (up > 0.8))).astype(np.float32)          # dark non-slip path on the roof
    # ------------------------------------------------------------ soot, grease, yellow
    back = -F
    soot = 0.85 * step(back + 0.4 * (mid - 0.5), 8.75, 9.35) * (pylon | shell) * step(U + 0.2 * (mid - 0.5), 3.02, 3.30) * (1 - step(U, 4.0, 4.6)) * (0.35 + 0.65 * step(flow, 0.30, 0.70))
    soot = np.maximum(soot, named("engine_exhaust") * (0.10 + 0.75 * step(back + 0.15 * (mid - 0.5), 8.66, 8.92)))
    soot = np.maximum(soot, named("engine_hot") * 0.95)
    soot = np.maximum(soot, 0.35 * cowl * step(back + 0.3 * (mid - 0.5), 8.25, 8.65))
    soot = np.maximum(soot, 0.55 * shell * np.exp(-((F - 4.0) / 0.55) ** 2) * step(U, 1.0, 1.35) * (1 - step(U, 1.52, 1.9)) * step(mid + 0.3 * (fine - 0.5), 0.40, 0.65))       # powder below the guns
    for r in SPEC["rotors"]:
        f0, u0, a = *r["at"], named(r["name"])
        near = np.hypot(F - f0, L) + 0.5 * (mid - 0.5)
        grease = np.maximum(grease, (spine | pylon | named(f"{r['name']}_fairing")) * (1 - step(near, 0.40, 1.15)) * step(U, u0 - 1.7, u0 - 0.8) * (0.30 + 0.60 * step(mid, 0.40, 0.62)))
        grease = np.maximum(grease, a & holding("_swash", "_hub", "_mast", "_link", "_grip", "_horn", "_arm_")) * np.where(a & ~holding("_fairing"), step(1 - ao + 0.4 * (mid - 0.5), 0.20, 0.7) * 0.8, 1)
        tip = np.maximum(tip, (a & holding("_blade_")) * step(np.hypot(F - f0, L), SPEC["rotor"]["radius"] - 0.255, SPEC["rotor"]["radius"] - 0.245))
    drain = none.copy()
    for f in (3.9, 1.7, -0.4, -2.6):                                                      # drains along the keel
        aft = f - F
        drain = np.maximum(drain, 0.8 * (shell & (up < -0.7)) * (aft > 0) * np.exp(-((L - 0.05) / (0.014 + 0.03 * np.clip(aft, 0, 2))) ** 2) * (1 - step(aft, 0.2, 1.4)) * (0.4 + 0.8 * mid))
    grease = np.maximum(grease, drain)
    band = np.modf((L * 0.707 + (F + U) * 0.707) / 0.14 + 40)[0] < 0.5
    stripe = (named("ramp_lip", "door_sill") & band).astype(np.float32)
else:
    # ------------------------------------------------------------ hold: quilted blankets on the walls, plates on the floor
    wall, roof, deck = named("lining_"), named("ceiling"), named("floor") & ~named("floor_ring", "floor_lane")
    for sel, a, b, w in ((wall, F, U - H["floor"], 0.30), (roof, F, L, 0.40)):
        qa, qb = (np.abs((t / w) - np.rint(t / w)) * w for t in (a, b))
        seam = np.minimum(qa, qb)
        S.groove = np.maximum(S.groove, 0.75 * np.exp(-(seam / 0.006) ** 2) * sel)
        quilt += sel * np.clip(seam / (w / 2), 0, 1) ** 0.5
    for f in (4.0, 2.75, 1.25, -0.25, -1.75, -3.25, -4.6):
        S.line(deck, F, f, L)
    S.line(deck, L, 0.86, F)
    for f in (3.7, 1.9):
        S.line(named("cab_floor"), F, f + 2.0, L)
    for u in (1.20, 2.30):
        S.line(named("bulkhead_", "cab_back"), U, u, L)
    treadplate = (deck | named("ramp_plate")).astype(np.float32)

groove, rivet = S.groove, S.rivet
tint = np.modf(np.abs(np.sin(pid * 12.9898 + 4.1) * 43758.5453))[0].astype(np.float32) - 0.5      # every hatch was painted on another day
ao = np.where(named("bulkhead_", "rib_", "lining_", "cab_back"), np.maximum(ao, 0.78), ao)     # both sides share the picture: no shadow of what only one of them carries
tint = np.where(shell, np.modf(cell * 1.618)[0] - 0.5, tint)
ao = np.where(shell | spine | pylon | cowl, np.maximum(ao, 0.80), ao)                      # skin under a fitting shows once a far level drops the fitting: keep it light

# ---------------------------------------------------------------- wear and dirt
gun, blade = named("gun_") & ~paint, holding("_blade_", "_cuff_") & named("rotor_")
touch = named("step_", "door_handle", "lever", "stick_grip", "gun_grip", "ramp_lip", "door_sill", "hand_rail", "seat_pan_bar", "seat_frame", "pedal")
wear = step(edge * (0.40 + 1.2 * fine) * (0.7 + 0.6 * mid), 0.12, 0.27) * np.where(touch, 1.4, np.where(paint | is_("interior"), 1.0, 0.7))
wear = np.clip(wear, 0, 1) * (0.6 if INT else 1)
flakes = fbm(P, 0.020, 21, 2)
near_door = shell & (F > -0.1) & (F < 2.6) & (U < 0.95)
chips = paint & (flakes + 0.75 * edge + 0.05 * (touch | near_door | named("door_panel")) + 0.05 * (U < 1.0) > 0.93) & (mid > 0.48) & (rivet < 0.1)
chips |= paint & (rivet > 0.5) & (mid > 0.66) & (fine > 0.55)                              # paint gone from some rivet heads
grime = step(1 - ao, 0.30, 0.95)
if INT:
    feet = step(up, 0.6, 0.95) * (is_("floor") | named("floor_lane"))
    trail = np.maximum(1 - step(L, 0.25, 0.95), (np.abs(F - 1.25) < 1.3) * 0.9)             # down the middle and out of the side doors
    dust = feet * (0.05 + 0.30 * trail * (0.3 + 0.9 * mid)) + 0.05 * step(up, 0.6, 0.95) * mid + 0.10 * grime
    low = (1 - step(U + 0.3 * (mid - 0.5), H["floor"] + 0.05, H["floor"] + 0.55)) * side * (F < 5.1)
    dust = np.maximum(dust, 0.40 * low * (0.3 + 0.8 * mid))                                 # boots against the walls
else:
    low = 1 - step(U + 0.25 * (mid - 0.5), 0.55, 1.25)
    dust = 0.62 * low * (1 - 0.35 * step(-up, 0.6, 0.9)) * (0.3 + 0.9 * mid) + 0.10 * step(up, 0.55, 0.95) * big + 0.14 * grime * mid
    dust = np.maximum(dust, (named("ramp_plate", "ramp_tread", "ramp_rim") * (0.08 + 0.42 * mid)))
    dust = np.maximum(dust, 0.45 * shell * step(-F, 5.0, 5.6) * (1 - step(U, 1.6, 2.7)) * mid)   # thrown up behind the wheels
    G = SPEC["gear"]
    nose = named("wheel_nose")
    RW, cf = np.where(nose, G["nose"]["radius"], G["main"]["radius"]), np.where(nose, G["nose"]["at"][0], G["main"]["at"][0])
    dust = np.where(wheel, 0.14 + 0.26 * step(np.hypot(F - cf, U - RW) / RW, 0.7, 0.98) + 0.16 * grime, dust)
dust = np.clip(dust * holds, 0, 0.8) * np.where(blade | gun | named("nose_ball", "nose_eye", "landing_lamp", "aerial_low"), 0.3, 1)
drips = step(fbm(P, (0.10, 0.5, 0.45), 61, 2), 0.42, 0.62) * step(runs + 0.10 * (fine - 0.5), 0.57, 0.72) * side * paint * (0.0 if INT else 1)

# ---------------------------------------------------------------- height in metres
h = 0.00030 * fbm(P, 0.38, 31, 2) * paint + 0.00010 * fine * dust - 0.0016 * groove + 0.0011 * rivet - 0.00025 * chips
h += is_("fabric", "webbing") * (0.0011 * fbm(P, 0.055, 41, 3) + 0.0030 * fbm(P, 0.18, 45, 2)) + 0.0006 * walk * fbm(P, 0.012, 47, 2)
h += rubber * 0.00035 * fine + dark * 0.00007 * fbm(P, 0.012, 51, 2) + is_("interior") * 0.00015 * fine
if INT:
    h += 0.010 * quilt + 0.0016 * quilt * fbm(P, 0.10, 57, 2)
    ga, gb = np.modf((F + L) / 0.052 + 400)[0] - 0.5, np.modf((F - L) / 0.052 + 400)[0] - 0.5
    stud = np.where((np.floor((F + L) / 0.052) + np.floor((F - L) / 0.052)) % 2 == 0, np.hypot(ga * 1.0, gb * 3.0), np.hypot(ga * 3.0, gb * 1.0))
    h += 0.0011 * treadplate * (1 - step(stud, 0.28, 0.46))

rgh = rough + 0.12 * (mid - 0.5) + 0.05 * (fine - 0.5) - 0.10 * drips - 0.22 * grease + 0.14 * walk
rgh = rgh + (0.93 - rgh) * dust * 0.85
rgh = rgh + (0.88 - rgh) * soot * 0.8
rgh = np.where(wear > 0.4, np.minimum(rgh, 0.50 + 0.2 * fine), rgh)
heated = named("engine_exhaust")
rims = holding("wheel_") & holding("_rim") | named("gear_axle", "gear_pin")
met = np.where(rims, 0, metal) * (1 - dust) * (1 - soot)
met = np.where(gun & ~rubber, 0.70 * (1 - dust) * (1 - soot), np.where(heated, 0.65 * (1 - soot), met)) * (1 - stripe)
rgh = np.where(gun & ~rubber, 0.42 + 0.25 * (mid - 0.5) + 0.3 * dust, np.where(blade, np.maximum(rgh, 0.84), np.where(stripe > 0, 0.7, rgh)))
soak = step(-F, 8.50, 8.98) + 0.25 * (mid - 0.5)                                          # how hot the exhaust ran


# ---------------------------------------------------------------- cockpit screens
def picture(k, a, b):
    """a runs right, b up, both -1..1. Screens 0 and 1 of each seat: horizon and engines; map and systems."""
    c = np.tile(np.array((0.005, 0.009, 0.010), np.float32), (len(a), 1))
    put = lambda m, rgb: c.__setitem__(m, rgb)                                           # noqa: E731
    green, amber, white = (0.05, 0.40, 0.15), (0.50, 0.26, 0.03), (0.40, 0.44, 0.44)
    if k == "horizon":
        t = b - 0.06 * a
        put(t > 0, (0.030, 0.10, 0.19)), put(t <= 0, (0.095, 0.054, 0.024)), put(np.abs(t) < 0.025, white)
        for y in (-0.5, -0.25, 0.25, 0.5):
            put((np.abs(t - y) < 0.018) & (np.abs(a) < 0.22), white)
        put(np.abs(a) > 0.68, (0.005, 0.009, 0.010)), put((np.abs(a) > 0.72) & (np.abs(a) < 0.90) & (np.modf((b + 2) * 6)[0] < 0.30), green)
        put((np.abs(b) < 0.035) & (np.abs(a) < 0.36) & (np.abs(a) > 0.14), amber)
    elif k == "engines":                                                                 # two engines and two rotors as upright bars
        for i, v in enumerate((0.62, 0.58, 0.80, 0.80)):
            x = -0.72 + i * 0.48
            put((np.abs(a - x) < 0.13) & (np.abs(b) < 0.72), (0.02, 0.035, 0.035)), put((np.abs(a - x) < 0.10) & (b > -0.70) & (b < -0.70 + 1.4 * v), green)
            put((np.abs(a - x) < 0.16) & (np.abs(b - 0.50) < 0.018), amber)
        put((b > 0.82) & (b < 0.93) & (np.modf((a + 2) * 4)[0] < 0.5), white)
    else:                                                                                # moving map with the route
        land = fbm(np.stack([a, b, np.zeros(len(a))], 1).astype(np.float32), 0.55, 77, 3)
        c[:] = mix(np.tile(np.array((0.012, 0.045, 0.024), np.float32), (len(a), 1)), (0.030, 0.105, 0.045), step(land, 0.40, 0.62))
        put(np.abs(land - 0.50) < 0.012, (0.09, 0.24, 0.10)), put(np.abs(np.hypot(a, b + 0.25) - 0.62) < 0.022, green)
        put((np.abs(a + 0.30 * (b + 0.25)) < 0.026) & (b > -0.25), amber)
        put((np.abs(a) < 0.55 * (-0.05 - b)) & (b < -0.05) & (b > -0.33), white)
    return c


glow = np.full((len(P), 3), np.nan, np.float32)
SHOW = {"screen_l0": "engines", "screen_l1": "horizon", "screen_r0": "horizon", "screen_r1": "map"}
for i, name in enumerate(PARTS):
    s = np.flatnonzero((pid == i) & (N[:, 1] > 0.5)) if name in SHOW else ()               # the face towards the crew
    if len(s) < 300 * (n / 2048) ** 2:
        continue
    q = X[s]
    a, b = ((q[:, k] - e.mean()) / (np.ptp(e) / 2) for k, e in ((k, np.percentile(q[:, k], (1.5, 98.5))) for k in (0, 2)))
    dot = 0.5 * np.sqrt(4 / len(s))                                                      # half a pixel, to smooth the lines
    glow[s] = sum(picture(SHOW[name], -a + dx * dot, b + dy * dot) for dx, dy in ((-.5, -.25), (.25, -.5), (.5, .25), (-.25, .5))) / 4


def swatches(sheet, table):
    k16 = 16 * n // 2048
    for i, k in enumerate(KEYS):
        sheet[n - k16:, i * k16:(i + 1) * k16] = table[k]
    return sheet


for scheme, C in SPEC["schemes"].items():
    soil, pc = np.array(C["dust"], np.float32), np.array(C["paint"], np.float32)
    col = base.copy()
    col[paint] = pc
    col[gun & ~rubber] = (0.085, 0.086, 0.090)
    col[blade] = (0.017, 0.018, 0.018)
    col[rims] = pc * 0.62
    hot = np.stack([np.interp(soak, (0, 0.3, 0.5, 0.72, 1), v) for v in ((0.13, 0.135, 0.095, 0.060, 0.04), (0.125, 0.112, 0.070, 0.057, 0.04), (0.115, 0.080, 0.054, 0.064, 0.042))], 1)
    col[heated] = hot[heated]
    col = mix(col, col * 0.38, walk * (0.80 + 0.3 * mid))
    col = mix(col, (0.44, 0.255, 0.015), tip * (1 - 0.35 * mid))                            # yellow rotor tips, so nobody walks into them
    col = mix(col, (0.40, 0.235, 0.018), stripe * (1 - 0.6 * step(mid, 0.5, 0.75)))
    col *= (1 + 0.32 * tint * paint)[:, None]
    col *= (1 + 0.34 * (big - 0.5) + 0.18 * (mid - 0.5) + 0.06 * (fine - 0.5))[:, None]
    if INT:
        col *= (1 - 0.16 * (1 - quilt) * (wall | roof))[:, None]
    else:
        col = mix(col, (0.33, 0.335, 0.27), 0.085 * step(up, 0.4, 1.0) * paint * (0.6 + 0.8 * big))      # bleached by the sun on top
    col = mix(col, col * 0.62, drips * 0.70)
    col = mix(col, col * 0.50, grime * (0.45 if INT else 0.70))
    col = mix(col, col * 0.30, groove * (0.55 if INT else 0.80))
    col = mix(col, col * 1.18, rivet * 0.45)
    worn = np.where(paint[:, None], col * 1.5 + 0.040, np.where(rubber[:, None] | is_("interior", "fabric", "webbing")[:, None], col * 1.4, (0.17, 0.167, 0.160)))
    col = mix(col, worn, wear * 0.72)
    col[chips] = np.array((0.100, 0.098, 0.080)) * (0.7 + 0.5 * fine[chips])[:, None]         # primer
    col = mix(col, np.array((0.012, 0.0115, 0.011)), soot * 0.85)
    col = mix(col, np.array((0.016, 0.014, 0.011)), grease * 0.70)
    soils = np.where(rubber[:, None], soil * 0.55 + soil.mean() * 0.25, soil)
    col = mix(col, soils * (0.80 + 0.40 * fine)[:, None], dust)
    col = mix(col, col * 0.45, groove * step(dust, 0.05, 0.3) * 0.8)                          # seams stay dark under the dust
    lit = ~np.isnan(glow[:, 0])
    col[lit] = glow[lit]
    PL.save(OUT, f"{SHEET}_{scheme}", swatches(PL.fill(mask, srgb(np.clip(col, 0.004, 0.95)), 0.30), {k: srgb(np.array(METAL.get(k, C["paint"] if k == "paint" else COL[k])) * 0.9 + soil * 0.05) for k in KEYS}), True)
orm = PL.fill(mask, np.stack([0.30 + 0.70 * ao, np.clip(rgh, 0.05, 1), np.clip(met, 0, 1)], 1), (1, 0.8, 0))
PL.save(OUT, f"{SHEET}_orm", swatches(orm, {k: np.array([0.85, min(1, SURF[k][0] + 0.08), SURF[k][1] * 0.8]) for k in KEYS}), False)
PL.save(OUT, f"{SHEET}_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)
if not INT:
    PL.save_discs(OUT, "blur", [PL.disc(SPEC["rotor"]["blades"], 0.07, 0.13, 0.20, 0.035)] * 2)
print(f"[paint {time.time() - T0:.1f}s] {SHEET} {n}px, dust {dust.mean():.2f}, worn {wear.mean():.3f}, chips {chips.mean():.4f}, soot {soot.mean():.3f}", flush=True)
