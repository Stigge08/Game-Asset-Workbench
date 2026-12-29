"""Vehicle stage 07b: paint the texture sheets from the baked data. All patterns are our own generated noise.

blender -b --python scripts/paint.py -- <asset dir> [ext] [int] [half]     (one sheet per process runs side by side)
Writes textures_master/<atlas>_<scheme>.png (base colour), <atlas>_orm.png and <atlas>_normal.png.
Repainting takes seconds: rerun uv_bake.py only when the geometry changes.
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
from paint_lib import fbm, mix, noise, srgb, step  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
ASSET = Path(args[0]).resolve()
HALF = "half" in args                                       # quick look at half size
SPEC = json.loads((ASSET / "vehicle.json").read_text())
NAME = SPEC["name"]
OUT = ASSET / "textures_master"
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / f"{NAME}_uv.blend"))
me = bpy.data.objects[NAME].data
PARTS, KEYS = list(me["parts"]), list(me["key_names"])
SPEC["colours"]["glass"] = [0.02, 0.025, 0.03]
T0 = time.time()
# colour key: roughness, metalness, share of dust it holds
SURF = {"paint": (0.60, 0, 1), "dark": (0.56, 0, 0.9), "rubber": (0.88, 0, 1), "steel": (0.50, 0.75, 1), "fabric": (0.93, 0, 0.7), "interior": (0.72, 0, 0.5), "spring": (0.45, 0, 1),
        "red": (0.42, 0, 0.7), "lamp": (0.12, 0, 0.15), "amber": (0.16, 0, 0.2), "chrome": (0.14, 1, 0.1), "mirror": (0.05, 1, 0.05), "lining": (0.92, 0, 0.3), "screen": (0.10, 0, 0),
        "strap": (0.88, 0, 0.4), "shaft": (0.36, 0.9, 1), "brass": (0.34, 0.9, 0.4), "olive": (0.62, 0, 0.8)}
SURF["glass"] = (0.1, 0, 0)
METAL = {"steel": (0.27, 0.265, 0.26), "shaft": (0.50, 0.49, 0.47), "chrome": (0.80, 0.81, 0.82), "mirror": (0.72, 0.74, 0.76), "brass": (0.62, 0.45, 0.19)}


for atlas in [a for a in ("ext", "int") if a in args] or ("ext", "int"):
    D = {k: x[::2, ::2] if HALF else x for k, x in np.load(ASSET / "bake" / f"{atlas}.npz").items()}
    mask, n = D["mask"], D["mask"].shape[0]
    P, N, ids = D["pos"][mask].astype(np.float32), D["nrm"][mask], np.rint(D["ids"][mask]).astype(int)
    ao, edge = np.clip(D["ao"][mask], 0, 1), np.clip(1 - D["edge"][mask], 0, 1)
    pid, kid = np.clip(ids[:, 0], 0, len(PARTS) - 1), np.clip(ids[:, 1], 0, len(KEYS) - 1)
    is_ = lambda *k: np.isin(kid, [KEYS.index(x) for x in k if x in KEYS])                # noqa: E731
    named = lambda *pre: np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith(pre)])            # noqa: E731
    seam = np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith("seat_") and "_seam" in x])
    wheel, spare = named("wheel_"), named("spare")
    up = N[:, 2]
    fine, mid, big = fbm(P, 0.035, 1), fbm(P, 0.16, 5), fbm(P, 0.7, 9)
    streak = fbm(P, (0.045, 0.045, 0.60), 13)                                             # rain and dust runs down the sides
    base = np.array([METAL.get(k, SPEC["colours"][k]) for k in KEYS], np.float32)[kid]
    rough = np.array([SURF[k][0] for k in KEYS], np.float32)[kid]
    metal = np.array([SURF[k][1] for k in KEYS], np.float32)[kid]
    holds = np.array([SURF[k][2] for k in KEYS], np.float32)[kid]
    paint, dark, cloth, rubber = is_("paint"), is_("dark"), is_("fabric", "strap", "lining"), is_("rubber")

    # Inside the cab the bodywork keeps its plain colour.
    F, U, L_ = -P[:, 1], P[:, 2], np.abs(P[:, 0])
    cabin = (F > -1.24) & (F < 1.02) & (U > 0.60) & (U < 1.925) & (0.6964 * F + 0.7177 * U < 0.6964 * 0.36 + 0.7177 * 1.95 - 0.016) & (L_ < np.where(U < 1.375, 1.05, 1.05 - 0.17 * (U - 1.375) / 0.575))

    # Worn edges: broken up by noise, stronger low down and where hands and boots go.
    wear = step(edge * (0.45 + 1.2 * fine) * (0.7 + 0.6 * mid), 0.10, 0.24)
    touch = named("board", "door_fl_handle", "door_fr_handle", "door_rl_handle", "door_rr_handle", "bumper", "lug", "winch", "bull", "hood_latch", "steering_rim", "pedal", "lever", "gunner_step", "sill", "can_")
    wear = np.clip(wear * np.where(touch, 1.5, np.where(paint, 0.62, 0.8)) * np.where(np.isin(pid, [i for i, x in enumerate(PARTS) if "seal" in x or "jamb" in x or "inner_frame" in x or "trim" in x]), 0.2, 1), 0, 1)
    gun = named("mg_")
    mount = named("mount_arm", "mount_web", "mount_head", "mount_post", "mount_collar", "mount_beam")
    wear = np.where(gun, np.clip(wear * 2.1, 0, 1), np.where(mount, wear * 0.4, wear))                                  # handled every day: bright edges
    chips = paint & ~wheel & ~cabin & (edge > 0.05) & (fbm(P, 0.012, 21, 2) > 0.72) & (mid > 0.52)
    grime = step(1 - ao, 0.35, 0.95)

    # How much dust lies where. Wheels are even all round because they turn.
    height = np.where(wheel | spare, 0.45, P[:, 2])
    low = 1 - step(height, 0.45, 1.20)
    dust = 0.80 * low * (0.35 + 0.9 * mid) + 0.18 * step(up, 0.55, 0.95) * (0.3 + 0.9 * big) + 0.03 * step(streak, 0.52, 0.80) * (1 - np.abs(up)) + 0.25 * grime * (0.3 + 0.7 * mid)
    # Tyres: caked in the tread, thinning towards the rim; the spare only caught some dust.
    RW, HB_ = SPEC["wheel"]["radius"], SPEC["dimensions"]["wheelbase"] / 2
    r = np.hypot(np.abs(P[:, 1]) - HB_, P[:, 2] - RW)
    dust = np.where(wheel, 0.16 + 0.34 * step(r, RW - 0.13, RW - 0.01) + 0.10 * (mid - 0.5) + 0.22 * grime * (rubber | (r < 0.24)), dust)
    dust = np.where(spare, 0.07 + 0.10 * mid + 0.10 * grime, dust)
    under = is_("dark", "steel", "shaft", "spring", "rubber") & (U < 0.75) & ~wheel & ~named("board", "flare", "bumper", "lug", "winch", "bull", "can_")
    dust = np.where(under, dust * 0.30, dust)
    dust = np.where(gun | mount, dust * 0.45, dust)                                              # kept clean
    soot = gun & (F > 0.17 + 1.10)                                                       # burnt by the muzzle
    base[gun & is_("dark")] *= 0.80
    base[(gun | mount) & is_("steel")] = (0.105, 0.105, 0.108)                                     # blued, not bare
    rough[(gun | mount) & is_("dark", "steel")] = 0.46
    base[gun & is_("red")] = (0.20, 0.022, 0.016)                                        # triggers: old, dull red
    base[soot] *= 0.55
    rough[soot] = 0.80
    bare = under & is_("steel", "shaft")                                                  # running gear: painted black, oily and dull rather than clean metal
    base[bare] = np.where(is_("shaft")[bare][:, None], (0.075, 0.074, 0.072), (0.042, 0.042, 0.043))
    metal[bare], rough[bare] = 0.0, 0.58
    if atlas == "int":
        wear = wear * np.where(touch, 0.7, 0.35)
        floor = 1 - step(P[:, 2], 0.62, 0.86)
        dust = 0.55 * floor * (0.3 + 0.9 * mid) + 0.16 * step(up, 0.6, 0.95) * mid + 0.12 * grime
    dust = np.clip(dust * holds, 0, 0.88)

    # Height field in metres for the normal map.
    h = 0.00022 * fbm(P, 0.30, 31, 2) * paint + 0.00010 * fine * dust + 0.00012 * fine * is_("steel")
    h += cloth * (0.0011 * fbm(P, 0.055, 41, 3) + 0.0030 * fbm(P, 0.20, 45, 2) * (atlas == "ext"))
    h += rubber * 0.00035 * fine + dark * 0.00006 * fbm(P, 0.008, 51, 2) + is_("interior") * 0.00016 * fbm(P, 0.010, 55, 2)
    h -= 0.00020 * chips

    rgh = rough + 0.10 * (mid - 0.5) + 0.05 * (fine - 0.5)
    rgh = rgh + (0.93 - rgh) * dust * 0.85
    rgh = np.where(wear > 0.4, np.minimum(rgh, 0.52 + 0.2 * fine), rgh)
    met = metal * (1 - dust)
    img = np.zeros((n, n, 3), np.float32)

    def swatches(sheet, table):
        for i, k in enumerate(KEYS):
            sheet[n - 16 * n // 2048:, i * 16 * n // 2048:(i + 1) * 16 * n // 2048] = table[k]
        return sheet

    for scheme, S in SPEC["schemes"].items():
        soil = np.array(S["dust"], np.float32)
        pc = np.array(S["paint"], np.float32)
        col = base.copy()
        col[paint] = pc
        if "camo" in S and atlas == "ext":
            # Big crisp shapes, stretched along the vehicle; each colour covers the last.
            Q = P + 0.14 * np.stack([noise(P, 0.24, s) - 0.5 for s in (61, 62, 63)], 1)
            tur = named("shield_")                                                         # the turret has small faces: smaller shapes, shifted so each one mixes colours
            Q[tur] = Q[tur] / 0.6 + np.array((2.28, 1.84, 0.76), np.float32)
            for c, cover, size, seed in S["camo"]:                                    # seeds are picked so every face gets each colour
                f = noise(Q, (size * 0.8, size * 1.35, size * 0.75), seed) * 0.74 + noise(Q, size * 0.42, seed + 3) * 0.26
                t = step(f, 1 - cover - 0.003, 1 - cover + 0.003) * (paint & ~wheel & ~spare & ~cabin)
                col = mix(col, c, t)
        fab = is_("fabric")
        col[fab] = np.array(S["canvas"], np.float32)
        col[seam] = np.array(S["canvas"], np.float32) * 0.62
        soils = np.where(rubber[:, None], soil * 0.55 + soil.mean() * 0.30, soil * (1 - 0.22 * low * paint)[:, None])      # neutral on tyres, damp and darker low on the body
        # sun fading, tonal drift, cloth threads
        col *= (1 + 0.20 * (big - 0.5) + 0.12 * (mid - 0.5) + 0.05 * (fine - 0.5))[:, None]
        col = mix(col, (0.55, 0.52, 0.46), 0.05 * step(up, 0.5, 1.0) * paint)
        col = mix(col, col * 0.55, grime * np.where(cabin, 0.25, 0.70))
        col = mix(col, col * 0.38, named("well") * paint * (0.65 + 0.35 * step(ao, 1.0, 0.2)))
        worn = np.where((paint | is_("olive"))[:, None], col * 1.35 + 0.05, np.where(rubber[:, None], col * 1.5, np.where(gun[:, None], (0.30, 0.295, 0.285), (0.20, 0.195, 0.185))))
        col = mix(col, worn, wear * 0.75)
        col[chips] = col[chips] * 0.45
        col = mix(col, soils * (0.82 + 0.36 * fine)[:, None], dust)
        sheet = PL.fill(mask, srgb(np.clip(col, 0.004, 0.95)), 0.35)
        flat = {k: np.array(METAL.get(k, S["paint"] if k == "paint" else S["canvas"] if k == "fabric" else SPEC["colours"][k])) for k in KEYS}
        flat = {k: srgb(np.array(x) * 0.80 + soil * 0.20) for k, x in flat.items()}
        PL.save(OUT, f"{atlas}_{scheme}", swatches(sheet, flat), True)
    orm = PL.fill(mask, np.stack([np.where(cabin | (atlas == "int"), 0.45 + 0.55 * ao, 0.25 + 0.75 * ao), np.clip(rgh, 0.04, 1), np.clip(met, 0, 1)], 1), (1, 0.8, 0))
    PL.save(OUT, f"{atlas}_orm", swatches(orm, {k: np.array([0.85, min(1, SURF[k][0] + 0.12), SURF[k][1] * 0.8]) for k in KEYS}), False)

    G = PL.slopes(mask, h, P, pid)
    PL.save(OUT, f"{atlas}_normal", G * 0.5 + 0.5, False)
    print(f"[paint {time.time() - T0:.1f}s] {atlas} {n}px, mean dust {dust.mean():.2f}, worn {wear.mean():.3f}", flush=True)
