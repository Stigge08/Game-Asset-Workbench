"""Stage 07b: paint the two sheets from the baked data. All patterns are our own generated noise.

blender -b --python scripts/paint.py -- <asset dir> [ext] [int] [half]     (one sheet per process runs side by side)
Writes textures_master/<atlas>_<scheme>.png (base colour), <atlas>_orm.png and <atlas>_normal.png.
Left and right share one place: anything painted by place must look right mirrored (no letters).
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
        "olive": (0.62, 0, 0.8), "buoy": (0.62, 0, 0.5), "glass": (0.1, 0, 0), "canister": (0.48, 0, 0.7), "lens": (0.08, 0, 0.1)}
METAL = {"steel": (0.205, 0.205, 0.20), "mirror": (0.72, 0.74, 0.76), "brass": (0.62, 0.45, 0.19)}
RUST = np.array((0.150, 0.052, 0.018), np.float32)
WL, FLOOR = SPEC["boat"]["waterline"], SPEC["dimensions"]["floor"]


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
    streak = fbm(P, (0.045, 0.045, 0.60), 13) * step(0.42 - np.abs(up), 0, 0.22)                                             # rain runs down the sides
    base = np.array([METAL.get(k, C[k]) for k in KEYS], np.float32)[kid]
    rough, metal, holds = (np.array([SURF[k][i] for k in KEYS], np.float32)[kid] for i in range(3))
    painted = is_("steel") & named("rail_", "house_rail", "roof_rail", "door_hinge", "door_dog", "mast_foot", "mast_clamp", "mast_stay_foot", "stern_hold", "stern_rung", "ladder", "tow_eye", "engine_grip", "engine_bar", "deck_hatch_grip", "fore_hatch", "raft_cradle", "ammo_", "rear_box_latch", "radar_collar", "scoop_slat")            # steel fittings in the boat's own paint
    rough[painted], metal[painted], holds[painted] = SURF["paint"]
    paint, dark, cloth, rubber, steel, floor = is_("paint") | painted, is_("dark"), is_("fabric", "strap", "webbing"), is_("rubber"), is_("steel") & ~painted, is_("floor")
    gun, mount, cannon = named("mg_"), named("mount_"), named("gun_")                     # machine gun, its mount, the twin cannons
    hull, house = named("hull_shell"), named("house_shell")
    into = lambda f, u: (N[:, 0] * -P[:, 0] + -N[:, 1] * (f - F) + up * (u - U)) > 0.02                # noqa: E731  does the wall look into the cabin?
    cabin = (house & into(-1.1, 1.95) & (F < .95)) | (hull & (L < 1.17) & (F > -3.0) & (F < .42) & (U > FLOOR - .02) & into(-1.3, 1.6))
    outside = (hull | named("side_plate", "chine_rail", "scoop_", "exhaust_guard")) & ~cabin
    side = outside & (np.abs(up) < 0.75) & (np.abs(N[:, 1]) < 0.8)
    deck = hull & ~cabin & (up > 0.7)
    walk = (deck | named("engine_cover", "platform", "deck_grip", "door_step", "fore_hatch", "deck_hatch")) & (up > 0.6)

    # Fittings on one side only would leave a print of their shadow and edges on the other side too, which shares the sheet.
    if atlas == "ext":
        for p, name in enumerate(PARTS):
            if name.startswith(("fire_bottle", "rope", "door_h", "door_dog", "buoy")):
                vs = corners(p)
                lo, hi = vs.min(0) - 0.06, vs.max(0) + 0.06
                a, b = (0, max(-lo[0], hi[0])) if lo[0] < 0 < hi[0] else sorted((abs(lo[0]), abs(hi[0])))
                k = (hull | house) & (L > a) & (L < b) & (-F > lo[1]) & (-F < hi[1]) & (U > lo[2]) & (U < hi[2])
                ao[k], edge[k] = np.maximum(ao[k], 0.88), 0

    # Worn edges: broken up by noise, stronger where hands, boots and the beach go.
    wear = step(edge * (0.45 + 1.2 * fine) * (0.7 + 0.6 * mid), 0.10, 0.24)
    touch = named("stern_rung", "stern_hold", "rail_", "house_rail", "roof_rail", "cleat", "tow_", "throttle_knob", "pedal", "steering_rim", "gunner_step", "cab_step", "door_handle", "door_step", "ladder", "deck_grip", "platform_grip", "strake", "stem_fender", "toe_rail", "lift_eye", "ammo_grip")
    wear = np.clip(wear * np.where(touch, 1.4, np.where(paint, 0.60, 0.8)), 0, 1)
    wear = np.where(gun, np.clip(wear * 2.1, 0, 1), np.where(mount | cannon, wear * 0.5, wear))                          # handled every day: bright edges
    scratch = np.zeros(len(P), np.float32)
    if atlas == "ext":                                                                     # jetties and other boats leave level scratches between the fender and the water; boots scuff the decks
        s = fbm(P, (0.9, 0.55, 0.0085), 71, 2)
        scratch = step(s, 0.75, 0.785) * side * paint * step(U, 0.10, 0.30) * step(big, 0.52, 0.66) * step(mid, 0.42, 0.62) * (F > -6.2) * (1 - step(F, 3.0, 4.5)) * (1 - named("side_plate")) * 0.8
        # Boots: short scuffs in many directions and rubbed spots, where people walk: the side decks, round the door and the aft deck.
        s = np.zeros(len(P), np.float32)
        for i, turn in enumerate(np.radians((12, 57, 103, 151))):
            q = np.stack([P[:, 0] * np.cos(turn) + P[:, 1] * np.sin(turn), P[:, 1] * np.cos(turn) - P[:, 0] * np.sin(turn), P[:, 2]], 1).astype(np.float32)
            s = np.maximum(s, step(fbm(q, (0.011, 0.075, 0.8), 73 + i, 2), 0.70, 0.78) * step(fbm(P, 0.22, 83 + i, 2), 0.54, 0.66))
        path = np.clip(step(0.45 - np.abs(L - 1.55), 0, 0.2) * step(F, -4.4, -4.0) * (1 - step(F, 3.0, 4.2)) + step(-F, 3.0, 3.2) * step(1.45 - L, 0, 0.3) * step(F, -4.7, -4.3) + named("platform", "door_step"), 0, 1)
        scratch = np.maximum(scratch, s * walk * paint * path * 0.6)
    wear = np.where(named("glass_frame", "sight_mouth"), 0, np.where(named("jet_l_vane", "jet_r_vane", "raft_"), wear * 0.35, wear))        # rubber lips do not chip to metal
    chips = paint & ~cabin & (edge > 0.05) & (fbm(P, 0.012, 21, 2) > 0.74) & (mid > 0.60)
    grime = step(1 - ao, 0.35, 0.95)

    # A boat stays clean of mud: salt and dust dry on the decks and in corners, spray washes the bow.
    dust = 0.15 * step(up, 0.55, 0.95) * (0.3 + 0.9 * big) + 0.05 * step(streak, 0.56, 0.82) * step(big, 0.42, 0.66) * (1 - np.abs(up)) + 0.24 * grime * (0.3 + 0.7 * mid)
    dust = np.where(cabin | named("door_"), dust * 0.35, dust)
    dust = np.where(gun | mount | cannon, dust * 0.45, dust)                                    # kept clean
    dust = np.where(named("jet_"), dust * 0.25, dust)                                            # washed by its own water
    # The waterline: dark bottom paint with a crisp edge, a film of green, and a pale line of dried salt above that wanders a little.
    bottom_paint = outside * ~named("side_plate") * step(WL + 0.07 - U, -0.012, 0.012)
    lap = WL + 0.10 + 0.05 * (big - 0.5) + 0.045 * (mid - 0.5)
    wet = step(lap - U, -0.015, 0.05) * (outside | named("jet_"))
    over, grain = U - lap, fbm(P, 0.013, 91, 2)
    salt = step(over, -0.006, 0.006) * np.exp(-np.clip(over, 0, 1) / 0.020) * outside * (0.45 + 0.75 * step(grain, 0.30, 0.65)) * (0.35 + 0.65 * step(mid, 0.25, 0.55)) * 0.9
    salt = salt + 0.16 * step(big, 0.46, 0.68) * step(streak, 0.55, 0.85) * (1 - step(F, 3.5, 5.0)) * side * (U > WL + 0.1)
    salt = salt + 0.30 * step(fbm(P, 0.030, 93, 2), 0.60, 0.74) * step(big, 0.45, 0.65) * deck * step(F, 0.5, 4.0)                  # dried spray on the foredeck
    rust, smoke = np.zeros(len(P), np.float32), np.zeros(len(P), np.float32)
    soot = np.zeros(len(P), bool)
    seam, bead = np.zeros(len(P), np.float32), np.zeros(len(P), np.float32)
    if atlas == "ext":
        soot = named("mg_hider", "gun_brake") | (named("mg_barrel") & (F > F[named("mg_barrel")].max() - 0.20))
        spots = []
        for p, name in enumerate(PARTS):
            if not name.startswith(("strake_rail_l", "side_plate_l", "scoop_l", "exhaust_guard_l", "tow_eye_l", "stern_hold_l")):
                continue
            vs = corners(p)
            f0, f1, u = -vs[:, 1].max(), -vs[:, 1].min(), vs[:, 2].min()
            if name.startswith("strake"):                                                  # the fender rises towards the bow: follow its lower edge
                for f in np.arange(f0 + .3, f1 - 1.2, .43):
                    spots.append((f, vs[np.abs(-vs[:, 1] - f) < 1.2][:, 2].min() + .02, .007))
            else:
                spots += [(f0 + .07, u + .02, .008), (f1 - .07, u + .02, .008)]
        rust = runs(P, F, U, side | (hull & (N[:, 1] > 0.6)), spots, 0.50, 0.032) * 1.0
        rust = np.maximum(rust, 0.55 * grime * steel * ~gun * ~mount * ~cannon * step(fine, 0.45, 0.7))
        rust = np.maximum(rust, named("anchor", "chain_pipe") * np.where(named("anchor"), 0.22, 0.40) * step(mid, 0.45, 0.7))
        rust = np.where(gun | mount | cannon | named("jet_"), 0, rust)
        # Diesel smoke lies on the side round the three pipes and is drawn aft.
        for f in (-5.25, -4.95, -4.65):
            back = f - F
            smoke = np.maximum(smoke, step(0.15 + 0.16 * np.clip(back, 0, 1.6) - np.abs(U - 0.52 - 0.13 * np.clip(back, 0, 2)), 0, 0.13) * step(back, -0.12, 0.04) * np.exp(-np.clip(back, 0, 3) / 0.9))
        smoke = smoke * (side | named("exhaust_guard")) * (0.45 + 0.8 * mid)
        # Welds where the plates meet, on the sides, the decks and the bottom.
        for f in (-4.60, -2.75, -0.60, 1.25, 3.05, 4.75):
            seam = np.maximum(seam, np.exp(-((F - f) / 0.014) ** 2) * hull * ~cabin)
            bead = np.maximum(bead, np.exp(-((F - f) / 0.006) ** 2) * hull * ~cabin)
        for f in (-2.05, -0.72):
            seam = np.maximum(seam, np.exp(-((F - f) / 0.013) ** 2) * house * ~cabin * (U < 2.12))
    if atlas == "int":
        # Boots carry in sand and salt: in the corners of the floor, while the way from the door is walked clean.
        low_floor = 1 - step(U, FLOOR - .01, FLOOR + .16)
        wear = wear * np.where(touch, 0.8, 0.35)
        gather = 0.10 + 0.60 * grime + 0.55 * step(L, 0.32, 0.8) + 0.3 * (mid - 0.5)
        dust = low_floor * 0.45 * step(gather + 0.5 * (fbm(P, 0.007, 81, 2) - 0.5) + 0.35 * (fine - 0.5), 0.25, 1.05) + (0.10 * step(up, 0.6, 0.95) * mid + 0.10 * grime) * (1 - low_floor)
        corner = step(L, 0.55, 1.05) * (0.5 + 0.5 * big) + 0.8 * grime                       # soft dirt along the sides and in corners, one calm tone where people walk
        dust = np.where(floor, 0.05 + 0.24 * np.clip(corner, 0, 1), np.where(named("gunner_step", "inner_step", "cab_step"), 0.08 + 0.12 * grime, dust))
    dust = np.clip(dust * holds, 0, 0.85)

    base[gun & dark] *= 0.80
    base[(gun | mount) & steel] = (0.105, 0.105, 0.108)                                    # blued, not bare
    rough[(gun | mount | cannon) & (dark | steel)] = 0.46
    tube = named("gun_barrel")                                                             # the cannons' barrels: grey phosphate, darker near the muzzle
    base[tube] = (0.080, 0.081, 0.080)
    metal[tube] = 0.35
    metal[steel & named("rail_", "house_rail", "roof_rail", "strake_rail", "mast_", "ladder", "stern_", "raft_cradle", "platform_")] = 0.25            # galvanised and dull
    base[gun & is_("red")] = (0.075, 0.014, 0.011)                                        # triggers: old, dull red
    base[named("yoke_trigger")] = (0.11, 0.016, 0.012)
    jet = named("jet_") & steel
    base[jet] = np.array((0.088, 0.089, 0.086)) * (0.65 + 0.7 * mid[jet])[:, None]
    metal[jet] = 0.35
    base[named("cleat", "ladder", "chain_pipe", "strake_rail", "door_handle", "filler", "rail_foot")] *= 0.62
    base[named("turret_ring", "intake_") & steel] = (0.060, 0.061, 0.060)
    metal[named("turret_ring", "intake_") & steel] = 0.3
    base[named("intake_")] = (0.026, 0.026, 0.025)                                         # under bottom paint like the hull round them
    metal[named("intake_")] = 0
    wear[named("intake_")] *= 0.15
    grit = fbm(P, 0.007, 61, 2)
    base[floor] *= (np.full(len(P), 0.66) + 0.08 * (grit - 0.5) if atlas == "int" else 0.50 + 0.34 * step(grit, 0.30, 0.72))[floor][:, None]                  # dark mat, grit catches the light
    base[named("anchor_") & steel] = (0.085, 0.085, 0.083)
    base[soot] *= 0.55
    rough[soot] = 0.80
    if atlas == "ext":
        pipe = named("exhaust_l", "exhaust_r")
        base[pipe] = np.array((0.040, 0.035, 0.032)) + 0.030 * mid[pipe][:, None] * np.array((1.1, 0.7, 0.5))
        rough[pipe] = 0.85
        rust = np.where(pipe, 0.15 * step(fine, 0.48, 0.70), rust)

    # Dials and screens, drawn in the plane of each glass: across (to the driver's right) and up.
    for p in np.unique(pid[named("gauge_face", "screen_face", "radio_screen")]):
        name, k = PARTS[p], pid == p
        lo, hi = corners(p).min(0), corners(p).max(0)                                      # from the mesh: pixels on a seam can hold a stray place
        d = (P[k] - (lo + hi) / 2) / ((hi - lo) / 2)
        a, b = np.clip(-d[:, 0], -1, 1), np.clip(d[:, 2], -1, 1)
        c = np.full((k.sum(), 3), 0.010, np.float32)
        if name.startswith("gauge_face"):
            rr, turn = np.hypot(a, b), np.degrees(np.arctan2(a, b))                       # 0 is up, + clockwise; the scale runs from -130 to 130
            for every, inner_r, wide in (((65, 0.62, 0.035), (32.5, 0.74, 0.022)) if name[-1] == "3" else ((26, 0.66, 0.030), (13, 0.76, 0.018))):
                off = np.abs(turn / every - np.rint(turn / every)) * np.radians(every) * rr
                c[(off < wide) & (rr > inner_r) & (rr < 0.88) & (np.abs(turn) < 134)] = (0.55, 0.55, 0.50)
            c[(rr > 0.76) & (rr < 0.88) & (turn > 104) & (turn < 131)] = (0.45, 0.03, 0.02)
            q = np.radians({"0": -38, "1": 22, "2": -84, "3": 40}[name[-1]])
            along, off = a * np.sin(q) + b * np.cos(q), np.abs(a * np.cos(q) - b * np.sin(q))
            c[(along > -0.18) & (along < 0.74) & (off < 0.045 - 0.030 * np.clip(along, 0, 1))] = (0.70, 0.22, 0.03)
            c[rr < 0.11] = 0.03
        elif name == "screen_face_0":                                                      # the driver's radar: rings, a coast to one side, a few echoes and the sweep
            x, y = a * 1.45, b
            rr, turn, grain = np.hypot(x, y), np.arctan2(x, y), mid[k]
            c[:] = (0.004, 0.012, 0.014)
            coast = (x > 0.42 + 0.16 * np.sin(y * 4.2) + 0.07 * np.sin(y * 11)) & (rr < 0.93)
            c[coast] = np.array((0.16, 0.12, 0.012)) * (0.55 + 0.9 * grain[coast])[:, None]
            for q in (0.31, 0.62, 0.93):
                c[np.abs(rr - q) < 0.010] = (0.02, 0.20, 0.13)
            c[(np.abs(x) < 0.008) & (y > 0) & (rr < 0.93)] = (0.03, 0.28, 0.18)
            tail = np.mod(turn + 0.9, 2 * np.pi)
            c += (np.clip(1 - (2 * np.pi - tail) / 1.1, 0, 1) * (rr < 0.93) * 0.13)[:, None] * np.array((0.15, 1, 0.6), np.float32)
            for q, w in ((-0.38, 0.50), (-0.62, -0.20), (0.12, -0.55)):
                c[np.hypot(x - q, (y - w) * 1.6) < 0.045] = (0.60, 0.45, 0.04)
            for j in range(6):
                c[(np.abs(x + 1.21) < 0.13 - 0.015 * (j * 5 % 3)) & (np.abs(y - 0.78 + 0.18 * j) < 0.030)] = (0.05, 0.26, 0.20)
        elif name == "screen_face_1":                                                      # the gunner's sight: a grey picture of sea and shore with the aiming mark
            grey = np.where(b > 0.08, 0.20 - 0.05 * b, 0.085 + 0.05 * b + 0.05 * (fbm(np.stack([a * (1.4 + b), b, b * 0], 1).astype(np.float32), (0.16, 0.022, 1), 95, 2) > 0.60))
            grey = np.where((b > 0.06) & (b < 0.13 + 0.05 * np.sin(a * 5 + 1) + 0.03 * np.sin(a * 13)), 0.055, grey)
            c[:] = grey[:, None] * np.array((0.86, 1.0, 0.90))
            mark = ((np.abs(b) < 0.012) & (np.abs(a) > 0.07) & (np.abs(a) < 0.40)) | ((np.abs(a) < 0.007) & (np.abs(b) > 0.10) & (np.abs(b) < 0.42))
            mark |= (np.abs(np.abs(a) - 0.52) < 0.007) & (np.abs(np.abs(b) - 0.52) < 0.14) | (np.abs(np.abs(b) - 0.66) < 0.010) & (np.abs(np.abs(a) - 0.47) < 0.055)
            for j in range(-6, 7):
                mark |= (np.abs(a - j * 0.10) < 0.004) & (b > 0.86) & (b < (0.94 if j % 3 == 0 else 0.90))
            c[mark] = (0.10, 0.62, 0.20)
            c[(np.abs(a) > 0.975) | (np.abs(b) > 0.965)] = 0.006
        else:
            c[(np.abs(b) < 0.55) & (np.abs(a) < 0.8) & (np.abs((a * 5) % 1 - 0.5) < 0.32)] = (0.05, 0.22, 0.10)
        base[k], dust[k], wear[k] = c, dust[k] * 0.3, 0

    # Height field in metres for the normal map.
    h = 0.00022 * fbm(P, 0.30, 31, 2) * paint + 0.00010 * fine * dust + 0.00012 * fine * steel
    h += cloth * (0.0011 * fbm(P, 0.055, 41, 3) + 0.0012 * fbm(P, 0.20, 45, 2))
    h += rubber * 0.00035 * fine + dark * 0.00006 * fbm(P, 0.008, 51, 2) + is_("interior") * 0.00016 * fbm(P, 0.010, 55, 2)
    h += floor * (0.0005 if atlas == "int" else 0.0011) * fbm(P, 0.013, 57, 2)                                             # non-slip: coarse grit in the paint
    h += 0.0022 * bead * (0.7 + 0.6 * fine)                                               # weld beads
    h -= 0.00020 * chips + 0.00012 * scratch

    rgh = rough + 0.10 * (mid - 0.5) + 0.05 * (fine - 0.5) + 0.07 * step(up, 0.6, 0.95) * paint
    rgh = rgh + (0.93 - rgh) * np.maximum(dust * 0.85, np.clip(salt, 0, 1) * 0.6)
    rgh = np.where(wear > 0.4, np.minimum(rgh, 0.52 + 0.2 * fine), rgh)
    rgh = rgh + (0.90 - rgh) * np.maximum(rust, smoke * 0.8)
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
        col *= (1 + 0.20 * (big - 0.5) + 0.12 * (mid - 0.5) * np.where(floor & (atlas == "int"), 0.3, 1) + 0.05 * (fine - 0.5))[:, None]
        col = mix(col, (0.55, 0.52, 0.46), 0.075 * step(up, 0.5, 1.0) * paint * (0.6 + 0.8 * big))                # bleached by sun and salt
        col = mix(col, np.array((0.036, 0.034, 0.032)) * (0.85 + 0.4 * mid)[:, None], bottom_paint)                # bottom paint against growth
        col = mix(col, col * np.array((0.60, 0.68, 0.62), np.float32), wet * 0.55)
        col = mix(col, (0.060, 0.078, 0.026), wet * (0.45 + 0.55 * step(big * 0.6 + mid * 0.5, 0.35, 0.75)) * step(lap - U, 0.0, 0.05) * (1 - step(lap - U + 0.10 * (fine - 0.5), 0.06, 0.32)) * 0.60)                # a film of green under the line
        gear = is_("canister", "buoy", "red") & ~cabin & (atlas == "ext") & ~named("mg_", "tail_", "nav_")
        col[gear] = col[gear] * 0.80
        col = mix(col, (0.16, 0.145, 0.115), gear * (0.10 + 0.40 * step(fbm(P, (0.05, 0.05, 0.5), 97, 2), 0.48, 0.74) + 0.45 * step(1 - ao, 0.2, 0.8) + 0.18 * step(up, 0.6, 1.0) * mid))                # grime runs down the canisters and the buoy
        col = mix(col, col * 0.66, is_("fabric") * step(edge, 0.02, 0.10) * (0.5 + 0.7 * mid))                # canvas darkens along its seams and front lip
        col = mix(col, col * 0.55, grime * np.where(cabin | named("door_"), 0.25, 0.65))
        worn = np.where((paint | is_("olive", "buoy"))[:, None], col * 1.35 + 0.05, np.where((rubber | floor)[:, None], col * 1.5, np.where((gun | cannon)[:, None], (0.30, 0.295, 0.285), (0.25, 0.245, 0.235))))
        col = mix(col, worn, wear * 0.75)
        col = mix(col, col * 0.4 + np.array((0.125, 0.120, 0.105)), scratch * 0.70)
        col[chips] = col[chips] * 0.45
        col = mix(col, RUST * (0.6 + 0.9 * mid)[:, None], rust * 0.65)
        col = mix(col, (0.018, 0.017, 0.016), np.clip(smoke, 0, 1) * 0.80)
        col = mix(col, col * 0.72, step(seam, 0.01, 0.5) * (0.30 + 0.35 * mid))                # dirt along the welds
        soils = np.where(rubber[:, None], soil * 0.55 + soil.mean() * 0.30, soil)
        col = mix(col, soils * (0.82 + 0.36 * fine)[:, None], dust)
        col = mix(col, (0.40, 0.39, 0.36), np.clip(salt, 0, 1) * 0.24)
        sheet = PL.fill(mask, srgb(np.clip(col, 0.004, 0.95)), 0.35)
        flat = {k: np.array(METAL.get(k, S["paint"] if k == "paint" else S["canvas"] if k == "fabric" else C[k])) for k in KEYS}
        PL.save(OUT, f"{atlas}_{scheme}", swatches(sheet, {k: srgb(np.array(x) * 0.85 + soil * 0.15) for k, x in flat.items()}), True)
    orm = PL.fill(mask, np.stack([np.where(cabin | (atlas == "int"), 0.45 + 0.55 * ao, 0.25 + 0.75 * ao), np.clip(rgh, 0.04, 1), np.clip(met, 0, 1)], 1), (1, 0.8, 0))
    PL.save(OUT, f"{atlas}_orm", swatches(orm, {k: np.array([0.85, min(1, SURF[k][0] + 0.12), SURF[k][1] * 0.8]) for k in KEYS}), False)
    PL.save(OUT, f"{atlas}_normal", PL.slopes(mask, h, P, pid) * 0.5 + 0.5, False)
    print(f"[paint {time.time() - T0:.1f}s] {atlas} {n}px, mean dirt {dust.mean():.2f}, worn {wear.mean():.3f}, rust {rust.mean():.3f}", flush=True)
