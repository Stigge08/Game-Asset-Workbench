"""Stage 07b: paint the two sheets from the baked data. All patterns are our own generated noise.

blender -b --python scripts/paint.py -- <asset dir> [ext] [int] [half]     (one sheet per process runs side by side)
Writes textures_master/<atlas>_<scheme>.png (base colour), <atlas>_orm.png and <atlas>_normal.png.
The hull shares one half between left and right: anything painted by place must look right mirrored (no letters).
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
ASSET = Path(args[0]).resolve()
HALF = "half" in args                                       # quick look at half size
SPEC = json.loads((ASSET / "vehicle.json").read_text())
NAME, C = SPEC["name"], SPEC["colours"]
OUT = ASSET / "textures_master"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / f"{NAME}_uv.blend"))
me = bpy.data.objects[NAME].data
PARTS, KEYS = list(me["parts"]), list(me["key_names"])
C["glass"] = [0.02, 0.025, 0.03]
T0 = time.time()
# colour key: roughness, metalness, share of dirt it holds
SURF = {"paint": (0.70, 0, 1), "dark": (0.56, 0, 0.9), "rubber": (0.88, 0, 1), "steel": (0.52, 0.55, 0.9), "fabric": (0.93, 0, 0.7), "webbing": (0.93, 0, 0.6), "strap": (0.88, 0, 0.4), "interior": (0.72, 0, 0.5),
        "floor": (0.92, 0, 1), "red": (0.42, 0, 0.6), "green": (0.16, 0, 0.2), "lamp": (0.12, 0, 0.15), "amber": (0.16, 0, 0.2), "mirror": (0.05, 1, 0.05), "screen": (0.10, 0, 0), "brass": (0.34, 0.9, 0.4),
        "olive": (0.62, 0, 0.8), "buoy": (0.62, 0, 0.5), "glass": (0.1, 0, 0)}
METAL = {"steel": (0.205, 0.205, 0.20), "mirror": (0.72, 0.74, 0.76), "brass": (0.62, 0.45, 0.19)}
RUST = np.array((0.150, 0.052, 0.018), np.float32)
WL, RW = SPEC["boat"]["waterline"], SPEC["wheel"]["radius"]
D_ = SPEC["dimensions"]


def runs(P, F, U, sel, spots, length=0.42, width=0.026):
    """Rust and dirt that rain washes down from a fitting: narrow streaks under each spot (fwd, up, half width), broken up by noise."""
    out = np.zeros(len(P), np.float32)
    for i, (f, u, half) in enumerate(spots):
        size = (0.35, 1.0, 0.55, 0.2, 0.8, 0.3)[i * 7 % 6]                                   # every run its own length and strength
        if size < 0.25:
            continue
        k = np.flatnonzero(sel & (np.abs(F - f) < half + width) & (U < u + 0.02) & (U > u - 1.3 * length))
        if not len(k):
            continue
        d, below, n = np.abs(F[k] - f) - half, u - U[k], fbm(P[k], (1.0, 0.022, 0.8), int(abs(f) * 100) % 97, 2)
        reach = length * size * (0.4 + 0.9 * n)
        thin = width * np.clip(1.1 - below / (length * size * 1.2), 0.25, 1)
        out[k] = np.maximum(out[k], (0.4 + 0.6 * size) * step(thin - d, 0, thin) * step(below, -0.01, 0.02) * (1 - step(below, reach * 0.25, reach)) * step(n, 0.38, 0.62))
    return out


CO, PART = np.array([v.co for v in me.vertices]), np.empty(len(me.polygons), int)
me.attributes["part"].data.foreach_get("value", PART)
corners = lambda p: CO[list({v for f in np.flatnonzero(PART == p) for v in me.polygons[f].vertices})]                # noqa: E731

for atlas in [a for a in ("ext", "int") if a in args] or ("ext", "int"):
    D = {k: x[::2, ::2] if HALF else x for k, x in np.load(ASSET / "bake" / f"{atlas}.npz").items()}
    mask, n = D["mask"], D["mask"].shape[0]
    P, N, ids = D["pos"][mask].astype(np.float32), D["nrm"][mask], np.rint(D["ids"][mask]).astype(int)
    ao, edge = np.clip(D["ao"][mask], 0, 1), np.clip(1 - D["edge"][mask], 0, 1)
    pid, kid = np.clip(ids[:, 0], 0, len(PARTS) - 1), np.clip(ids[:, 1], 0, len(KEYS) - 1)
    is_ = lambda *k: np.isin(kid, [KEYS.index(x) for x in k if x in KEYS])                # noqa: E731
    named = lambda *pre: np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith(pre)])            # noqa: E731
    F, U, L, up = -P[:, 1], P[:, 2], np.abs(P[:, 0]), N[:, 2]
    fine, mid, big = fbm(P, 0.035, 1), fbm(P, 0.16, 5), fbm(P, 0.7, 9)
    streak = fbm(P, (0.045, 0.045, 0.60), 13)                                             # rain runs down the sides
    base = np.array([METAL.get(k, C[k]) for k in KEYS], np.float32)[kid]
    rough, metal, holds = (np.array([SURF[k][i] for k in KEYS], np.float32)[kid] for i in range(3))
    paint, dark, cloth, rubber, steel, floor = is_("paint"), is_("dark"), is_("fabric", "strap", "webbing"), is_("rubber"), is_("steel"), is_("floor")
    wheel, gun, mount = named("wheel_"), named("mg_"), named("mount_")
    hull, cab, ramp = named("hull_shell"), named("cab_shell"), named("ramp_")
    # Which way does the wall look: into the cab, into the open well, or out?
    into = lambda f, u: (N[:, 0] * -P[:, 0] + -N[:, 1] * (f - F) + up * (u - U)) > 0.02                # noqa: E731
    inner = hull & (L < .915) & (F > -2.13) & (F < D_["wellBack"] - .10) & (U > D_["floor"] - .02) & into(-1.15, 1.5)        # the hull's walls behind the driver's seat
    cabin = (cab & into(-1.25, 2.30) & (L < 1.25)) | inner
    well = (hull & (L < D_["wellHalf"] + .015) & (F > D_["wellBack"] - .02) & (U > D_["floor"] - .02) & into(1.6, 1.5)) | (named("ramp_plate") & (-N[:, 1] < -0.2))
    belly = hull & (up < -0.5)

    # Worn edges: broken up by noise, stronger where hands, boots and the beach go.
    wear = step(edge * (0.45 + 1.2 * fine) * (0.7 + 0.6 * mid), 0.10, 0.24)
    touch = named("rung", "stern_rung", "rail_", "well_rail", "ramp_", "cleat", "tow_", "lever", "pedal", "steering_rim", "gunner_step", "cab_sill", "door_grab", "bench_front", "cab_step", "jerrycan", "deck_grip", "strake_")
    scrape = step(0.80 - U, 0, 0.22) * (hull | ramp | named("skid_"))                      # keel, chines and the ramp's foot run up the beach
    wear = np.clip(wear * np.where(touch, 1.5, np.where(paint, 0.62, 0.8)) + 0.9 * wear * scrape, 0, 1)
    wear = np.where(gun, np.clip(wear * 2.1, 0, 1), np.where(mount, wear * 0.4, wear))                                  # handled every day: bright edges
    scratch = np.zeros(len(P), np.float32)
    if atlas == "ext":                                                                     # long scratches along the hull and the ramp, from sand and jetties
        # Scrapes come in clusters where the hull meets sand and stone: chines, keel corners, the ramp's foot. Two layers at slight angles, of unlike length.
        flank = np.abs(N[:, 0]) > 0.5                                                      # level on the flanks, fore and aft elsewhere
        hot = (hull | ramp) * paint * (step(np.abs(U - D_["bottom"] - 0.10), 0.16, 0.02) + (up < -0.5) * step(L, 1.0, 1.25) + (ramp & (F > 3.2)) * step(1.05 - U, 0, 0.25))
        for tilt, long_, seed, spot in ((0.05, 0.55, 71, 0.55), (-0.11, 0.22, 77, 0.56)):
            across = np.where(flank, U, L) + tilt * F
            q = np.stack([across / 0.013, F / long_, np.where(flank, 7.0, 3.0)], 1).astype(np.float32)
            here = step(fbm(P, (0.35, 0.60, 0.30), seed + 3, 2), spot - 0.06, spot + 0.06)
            scratch = np.maximum(scratch, step(fbm(q, 1.0, seed, 1), 0.72, 0.84) * here * np.clip(hot, 0, 1))
    wear = np.where(named("glass_frame", "ramp_seal"), 0, np.where(named("jet_l_vane", "jet_r_vane"), wear * 0.35, wear))                # rubber lips do not chip to metal
    chips = paint & ~wheel & ~cabin & (edge > 0.05) & (fbm(P, 0.012, 21, 2) > 0.74) & (mid > 0.60)
    grime = step(1 - ao, 0.35, 0.95)

    # Dried sand and mud: low on the hull, on decks and in corners. Wheels are even all round because they turn.
    low = 1 - step(np.where(wheel, 0.45, U), 0.50, 1.00)
    dust = 0.34 * low * (0.25 + 0.9 * mid) + 0.13 * step(up, 0.55, 0.95) * (0.3 + 0.9 * big) + 0.04 * step(streak, 0.56, 0.82) * step(big, 0.42, 0.66) * (1 - np.abs(up)) + 0.22 * grime * (0.3 + 0.7 * mid)
    r = np.hypot(np.minimum(np.abs(F - SPEC["wheel"]["front"]), np.abs(F - SPEC["wheel"]["rear"])), U - RW)
    dust = np.where(wheel, 0.12 + 0.28 * step(r, RW - 0.13, RW - 0.01) + 0.10 * (mid - 0.5) + 0.22 * grime * (rubber | (r < 0.24)), dust)
    dust = np.where(gun | mount, dust * 0.45, dust)                                              # kept clean
    dust = np.where(named("jet_"), dust * 0.25, dust)                                            # washed by its own water
    # The waterline: darker and greenish below it, with a pale line of dried salt at the top that wanders a little.
    outside = (hull & ~well) | named("ramp_plate", "jet_", "side_plate", "skid_", "arch_lip")
    indoors = (L < .95) & (F > -2.13) & (F < 4.4) & (U > D_["floor"] - .02) & ~named("ramp_plate")
    outside &= ~well & ~cabin & ~indoors
    lap = WL + 0.05 * (big - 0.5) + 0.045 * (mid - 0.5)
    wet = step(lap - U, -0.015, 0.05) * outside
    over, grain = U - lap, fbm(P, 0.013, 91, 2)
    salt = step(over, -0.003, 0.004) * np.exp(-np.clip(over, 0, 1) / 0.014) * outside * step(grain, 0.36, 0.60) * step(mid, 0.28, 0.52) + 0.18 * step(big, 0.48, 0.68) * step(streak, 0.64, 0.86) * step(1.9 - U, 0, 0.5) * hull * ~well * ~cabin * ~indoors * (1 - np.abs(up)) * (U > WL)
    rust = np.zeros(len(P), np.float32)
    soot = named("mg_hider") | (gun & named("mg_barrel") & (F > F[named("mg_barrel")].max() - 0.20)) if atlas == "ext" else np.zeros(len(P), bool)
    if atlas == "ext":
        side = hull & ~well & ~cabin & (np.abs(up) < 0.6) & (np.abs(N[:, 1]) < 0.5) & (L > 1.2)
        fittings = [(p, name) for p, name in enumerate(PARTS) if name.startswith(("strake_rail_l", "rung_l", "stern_rung_l", "tow_lug_fl", "tow_lug_rl"))]
        spots = []
        for p, name in fittings:
            vs = corners(p)
            f0, f1, u = -vs[:, 1].max(), -vs[:, 1].min(), vs[:, 2].min()
            spots += [(f0 + .03, u, .004), (f1 - .03, u, .004)] + ([(f, u, .003) for f in np.arange(f0 + .4, f1, .53)] if f1 - f0 > 1 else [])
        rust = runs(P, F, U, side, spots) * 0.75
        rust = np.maximum(rust, 0.55 * grime * steel * ~gun * ~mount * step(fine, 0.45, 0.7))
        rust = np.maximum(rust, named("tow_shackle", "tow_pin", "skid_") * 0.55 * step(mid, 0.45, 0.7))
        rust = np.where(gun | mount | wheel | named("jet_"), 0, rust)
    if atlas == "int":
        # Sand carried in on boots: thick along the middle of the floor, in the corners and under the benches.
        bottom = 1 - step(U, D_["floor"] - .01, D_["floor"] + .16)
        wear = wear * np.where(touch, 0.8, 0.35)
        # Loose sand in grains: it gathers against the ribs, under the benches and in corners; the middle is walked clean.
        ribs = np.array([-corners(p)[:, 1].mean() for p, x in enumerate(PARTS) if x.startswith("floor_rib")])
        gap = np.min(np.abs(F[:, None] - ribs[None]), 1) if len(ribs) else np.ones(len(P))
        gather = 0.30 + 0.45 * grime + 0.30 * step(L, 0.28, 0.62) + 0.30 * step(0.07 - gap, 0, 0.05) * step(L, 0.05, 0.4) + 0.5 * (mid - 0.5) + 0.35 * (big - 0.5)
        dust = bottom * 0.62 * step(gather + 0.45 * (fbm(P, 0.009, 81, 2) - 0.5) + 0.35 * (fine - 0.5), 0.22, 1.05) + bottom * 0.05 * fine + (0.13 * step(up, 0.6, 0.95) * mid + 0.12 * grime) * (1 - bottom)
        dust = np.where(named("driver_floor", "gunner_step"), np.maximum(dust, 0.30 * mid + 0.15 * grime), dust)
        walked = named("well_floor", "floor_rib") * step(0.40 - L, 0, 0.18)
        wear = np.maximum(wear, 1.2 * walked * steel * step(up, 0.5, 0.9) * step(fine, 0.25, 0.6))
        dust = np.where(named("floor_rib") & (up > 0.7), dust * (1 - 0.8 * walked), dust)
        base[named("well_floor")] = mix(base, np.array((0.125, 0.122, 0.108)), walked * (0.35 + 0.5 * mid))[named("well_floor")]           # grit paint worn pale where people walk
    dust = np.clip(dust * holds, 0, 0.85)

    base[named("anchor")] = (0.050, 0.052, 0.052)                                          # painted black
    metal[named("anchor")] = 0
    base[gun & dark] *= 0.80
    base[(gun | mount) & steel] = (0.105, 0.105, 0.108)                                    # blued, not bare
    rough[(gun | mount) & (dark | steel)] = 0.46
    metal[steel & ~gun & ~mount & named("bench_", "well_rail", "rail_foot", "strut_rail", "leg_", "side_spacer", "strake_rail", "gunner_stand", "exhaust_shield")] = 0.25            # galvanised and dull
    base[gun & is_("red")] = (0.022, 0.020, 0.020)                                        # triggers: old, dull red
    base[soot] *= 0.55
    rough[soot] = 0.80
    if atlas == "ext":
        burnt = named("exhaust_l", "exhaust_r") & ~named("exhaust_foot")
        base[burnt] = np.array((0.040, 0.035, 0.032)) + 0.035 * mid[burnt][:, None] * np.array((1.1, 0.7, 0.5))
        rough[burnt] = 0.85
        tip = step(U, U[burnt].max() - 0.28, U[burnt].max() - 0.05)
        base[burnt] *= (1 - 0.65 * tip[burnt])[:, None]                                    # sooty at the mouth, brown where it is hottest
        rust = np.where(burnt, 0.35 * step(fine, 0.48, 0.70) * (1 - tip), rust)
        base[named("tow_shackle", "tow_pin")] = (0.060, 0.058, 0.056)

    # Dials and the camera's picture, drawn in the plane of each glass: across (to the driver's right) and up.
    for p in np.unique(pid[named("gauge_face", "camera_screen", "radio_screen")]):
        name, k = PARTS[p], pid == p
        if name in ("camera_screen_case", "camera_screen_post"):
            continue
        lo, hi = corners(p).min(0), corners(p).max(0)                                      # from the mesh: pixels on a seam can hold a stray place
        d = (P[k] - (lo + hi) / 2) / ((hi - lo) / 2)
        a, b = np.clip(-d[:, 0], -1, 1), np.clip(d[:, 2], -1, 1)
        c = np.full((k.sum(), 3), 0.010, np.float32)
        if name.startswith("gauge_face"):
            rr, turn = np.hypot(a, b), np.degrees(np.arctan2(a, b))                       # 0 is up, + clockwise; the scale runs from -130 to 130
            for every, inner_r, wide in (((65, 0.62, 0.035), (32.5, 0.74, 0.022)) if name[-1] == "2" else ((26, 0.66, 0.030), (13, 0.76, 0.018))):
                off = np.abs(turn / every - np.rint(turn / every)) * np.radians(every) * rr
                c[(off < wide) & (rr > inner_r) & (rr < 0.88) & (np.abs(turn) < 134)] = (0.55, 0.55, 0.50)
            c[(rr > 0.76) & (rr < 0.88) & (turn > 104) & (turn < 131)] = (0.45, 0.03, 0.02)
            q = np.radians({"0": -52, "1": 14, "2": -88}[name[-1]])
            along, off = a * np.sin(q) + b * np.cos(q), np.abs(a * np.cos(q) - b * np.sin(q))
            c[(along > -0.18) & (along < 0.74) & (off < 0.045 - 0.030 * np.clip(along, 0, 1))] = (0.70, 0.22, 0.03)
            c[rr < 0.11] = 0.03
        elif name == "camera_screen":                                                      # what the bow camera sees: sky, a far shore and the ground, with guide lines for the width
            g = np.clip((0.22 - b) / 1.2, 0, 1)[:, None]
            c = np.where((b > 0.22)[:, None], np.array((0.26, 0.31, 0.35)) - 0.05 * b[:, None], np.array((0.17, 0.155, 0.11)) * (0.75 + 0.5 * g) * (0.9 + 0.2 * mid[k][:, None]))
            c[(b > 0.16 + 0.04 * np.sin(a * 5)) & (b < 0.24 + 0.035 * np.sin(a * 9 + 1))] = (0.055, 0.070, 0.045)
            low_ = b < -0.05
            c[low_ & (np.abs(np.abs(a) - (0.34 - 0.42 * b)) < 0.018)] = (0.05, 0.42, 0.10)
            for y, col_ in ((-0.30, (0.42, 0.36, 0.03)), (-0.62, (0.42, 0.05, 0.03))):
                c[(np.abs(b - y) < 0.018) & (np.abs(a) < 0.34 - 0.42 * y)] = col_
            c[(np.abs(a) > 0.96) | (np.abs(b) > 0.95)] = 0.008
        else:
            c[(np.abs(b) < 0.55) & (np.abs(a) < 0.8) & (np.abs((a * 5) % 1 - 0.5) < 0.32)] = (0.05, 0.22, 0.10)
        base[k], dust[k], wear[k] = c, dust[k] * 0.3, 0

    # Height field in metres for the normal map.
    h = 0.00022 * fbm(P, 0.30, 31, 2) * paint + 0.00010 * fine * dust + 0.00012 * fine * steel
    h += cloth * (0.0011 * fbm(P, 0.055, 41, 3) + 0.0012 * fbm(P, 0.20, 45, 2))
    h += rubber * 0.00035 * fine + dark * 0.00006 * fbm(P, 0.008, 51, 2) + is_("interior") * 0.00016 * fbm(P, 0.010, 55, 2)
    h += floor * 0.0011 * fbm(P, 0.013, 57, 2)                                             # non-slip: coarse grit in the paint
    h -= 0.00020 * chips + 0.00012 * scratch

    rgh = rough + 0.10 * (mid - 0.5) + 0.05 * (fine - 0.5) + 0.07 * step(up, 0.6, 0.95) * paint
    rgh = rgh + (0.93 - rgh) * np.maximum(dust * 0.85, np.clip(salt, 0, 1) * 0.6)
    rgh = np.where(wear > 0.4, np.minimum(rgh, 0.52 + 0.2 * fine), rgh)
    rgh = rgh + (0.90 - rgh) * rust
    met = metal * (1 - dust) * (1 - rust)

    def swatches(sheet, table):
        for i, k in enumerate(KEYS):
            sheet[n - 16 * n // 2048:, i * 16 * n // 2048:(i + 1) * 16 * n // 2048] = table[k]
        return sheet

    for scheme, S in SPEC["schemes"].items():
        soil, pc = np.array(S["dust"], np.float32), np.array(S["paint"], np.float32)
        col = base.copy()
        col[paint] = pc
        col[is_("fabric")] = np.array(S["canvas"], np.float32)
        col[cabin] = C["interior"]
        col *= (1 + 0.20 * (big - 0.5) + 0.12 * (mid - 0.5) + 0.05 * (fine - 0.5))[:, None]
        col = mix(col, (0.55, 0.52, 0.46), 0.075 * step(up, 0.5, 1.0) * paint * (0.6 + 0.8 * big))                # bleached by sun and salt
        col = mix(col, col * np.array((0.60, 0.68, 0.62), np.float32), wet * 0.80)
        col = mix(col, (0.040, 0.050, 0.022), wet * step(mid * 0.6 + streak * 0.5, 0.50, 0.75) * step(lap - U, 0.0, 0.16) * 0.35)                # a film of green under the line
        col = mix(col, col * 0.66, is_("fabric") * step(edge, 0.02, 0.10) * (0.5 + 0.7 * mid))                # canvas darkens along its seams and front lip
        col = mix(col, col * 0.55, grime * np.where(cabin, 0.25, 0.65))
        worn = np.where((paint | is_("olive", "buoy"))[:, None], col * 1.35 + 0.05, np.where((rubber | floor)[:, None], col * 1.5, np.where(gun[:, None], (0.30, 0.295, 0.285), (0.25, 0.245, 0.235))))
        col = mix(col, worn, wear * 0.75)
        col = mix(col, col * 0.4 + np.array((0.125, 0.120, 0.105)), scratch * 0.70)
        col[chips] = col[chips] * 0.45
        col = mix(col, RUST * (0.6 + 0.9 * mid)[:, None], rust * 0.65)
        soils = np.where(rubber[:, None], soil * 0.55 + soil.mean() * 0.30, soil * (1 - 0.25 * low * paint)[:, None])      # neutral on tyres, damp and darker low down
        col = mix(col, soils * (0.82 + 0.36 * fine)[:, None], dust)
        col = mix(col, (0.40, 0.39, 0.36), np.clip(salt, 0, 1) * 0.24)
        sheet = PL.fill(mask, srgb(np.clip(col, 0.004, 0.95)), 0.35)
        flat = {k: np.array(METAL.get(k, S["paint"] if k == "paint" else S["canvas"] if k == "fabric" else C[k])) for k in KEYS}
        PL.save(OUT, f"{atlas}_{scheme}", swatches(sheet, {k: srgb(np.array(x) * 0.85 + soil * 0.15) for k, x in flat.items()}), True)
    orm = PL.fill(mask, np.stack([np.where(cabin | well | (atlas == "int"), 0.45 + 0.55 * ao, 0.25 + 0.75 * ao), np.clip(rgh, 0.04, 1), np.clip(met, 0, 1)], 1), (1, 0.8, 0))
    PL.save(OUT, f"{atlas}_orm", swatches(orm, {k: np.array([0.85, min(1, SURF[k][0] + 0.12), SURF[k][1] * 0.8]) for k in KEYS}), False)
    PL.save(OUT, f"{atlas}_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)
    print(f"[paint {time.time() - T0:.1f}s] {atlas} {n}px, mean dirt {dust.mean():.2f}, worn {wear.mean():.3f}, rust {rust.mean():.3f}", flush=True)
