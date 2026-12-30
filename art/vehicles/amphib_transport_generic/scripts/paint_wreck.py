"""Paint the burnt surface of the transport's wreck: scorched paint, rust, ash and soot from the baked data. One sheet, own generated noise.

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
pid = np.clip(ids[:, 0], 0, len(PARTS) - 1)
named = lambda *pre: np.isin(pid, [i for i, x in enumerate(PARTS) if x.startswith(pre)])                # noqa: E731
F, U, LS, up = -P[:, 1], P[:, 2], P[:, 0], N[:, 2]
L, full = np.abs(LS), len(P)
out = N[:, 0] * np.sign(LS)                                                               # how much a face looks away from the middle line
flat = lambda c: np.repeat(np.array(c, np.float32)[None], full, 0)                        # noqa: E731
fine, mid, big = fbm(P, 0.035, 1, 4), fbm(P, 0.18, 5, 3), fbm(P, 1.10, 9, 3)
ragged = 0.42 * (fbm(P, 0.34, 63, 4) - 0.5) + 0.22 * (fine - 0.5)                          # metres: breaks the edge of every zone

wheel = named("wheel_", "cord_", "hub_", "leg_", "carrier_")
gun = named("mg_", "mount_", "turret_ring", "shield_")
engine = named("engine_block", "engine_sump", "engine_head", "engine_pipe", "engine_stub", "engine_wheel", "wire_")
inside = named("inner_")
hull, cab, ramp = named("hull_shell"), named("cab_shell"), named("ramp_")
plate = named("side_plate")
fit = named("bench_", "seat_", "stow_", "liner_", "kick_", "well_", "driver_", "dash", "gunner_", "cab_floor", "cab_step", "cab_sill", "belt_box", "steering", "fire_")
well = (hull & (L < .945) & (F > -.3) & (U > .83)) | (fit & (F > -.25))
indoors = (cab & (ao < .62) & (out < .2) & (up < .5)) | (hull & (L < .93) & (F < -.2) & (F > -2.15)) | (fit & (F <= -.25))
skin = (hull | cab | ramp | plate | named("engine_cover", "arch_lip", "rail", "jet_guard", "deck_hatch", "tail_box", "jerrycan", "smoke", "lamp_", "search")) & ~well & ~indoors


def box(f0, f1, u0, u1, l0, l1):
    """Metres from a box."""
    d = np.stack([np.maximum(np.maximum(f0 - F, F - f1), 0), np.maximum(np.maximum(u0 - U, U - u1), 0), np.maximum(np.maximum(l0 - LS, LS - l1), 0)], 1)
    return np.linalg.norm(d, axis=1)


# Where it burnt: metres from each opening the flames came out of.
eng = np.minimum(box(-3.9, -2.86, 1.9, 2.3, .41, .95), box(-3.9, -2.86, 1.9, 2.3, -.95, -.41))
win = np.minimum.reduce([box(-1.86, -.49, 2.20, 2.69, 1.0, 1.25), box(-1.86, -.49, 2.20, 2.69, -1.25, -1.0), box(-.6, -.2, 2.16, 2.73, -1.04, 1.04), box(-2.3, -2.1, 2.3, 2.66, -.3, .3)])
hatch = np.maximum(np.hypot(F + 1.54, LS) - .46, 0) + np.abs(U - 2.75) * .4
brim = np.where((up > .5) & (U > 1.9), np.maximum(L - .93, 0) + np.maximum(F - 2.5, 0) * .8 + np.maximum(-F - .1, 0), 9)      # the edge of the well
hit = np.sqrt((F - .36) ** 2 + ((U - 1.26) * 1.1) ** 2 + np.where(LS < 0, 0, 9))
arch = np.where(L > .9, np.minimum(np.hypot(F - 2.20, (U - 1.0) * .8), np.hypot(F + 2.45, (U - 1.0) * .8)) - .42, 9)
arch = np.maximum(arch, 0)
near_ = np.minimum.reduce([eng, np.where(cab | (U > 1.95), np.minimum(win, hatch), 9), brim * 1.2, np.maximum(hit - .55, 0), arch * 1.5])
fire = np.clip(1.10 - .72 * (near_ + ragged), 0, 1.2)
fire = np.where(well, np.clip(1.05 - .34 * np.maximum(F - 1.4, 0) + .5 * ragged, .2, 1.1), fire)
fire = np.where(ramp, np.clip(.62 - .55 * np.maximum(F - 3.5, 0) + 1.5 * ragged, 0, .8), fire)
fire = np.where(indoors | engine | inside, 1.0, fire)
fire = np.where(wheel | gun, .8, fire)
fire = np.where(hull & (out > -.2), fire * (1 - .45 * (1 - step(U + ragged, .80, 1.25))), fire)        # low on the hull it stayed cooler
fire = np.where(skin, np.maximum(fire, .06 + .55 * step(fbm(P, .62, 151, 4) + .25 * (fine - .5), .46, .66) * (1 - .8 * step(F + ragged, 2.9, 3.6)) * step(U + ragged, .7, 1.3)), fire)      # smoke and heat blew over all of it, the bow least

# Bare steel, part by part a little different, with rust that began the next day: broad fields, runs and edges.
tone = (np.sin((pid + 1) * 12.9898) * 43758.5) % 1
col = mix(flat((0.064, 0.058, 0.054)), (0.105, 0.095, 0.086), np.clip(.5 * tone + .6 * (fine - .3), 0, 1))
grit = step(fbm(P, 0.045, 27, 4), 0.36, 0.64)
rusty = mix(flat((0.080, 0.036, 0.020)), (0.170, 0.074, 0.033), grit)
run = step(fbm(np.stack([P[:, 0], P[:, 1], P[:, 2] / 18], 1).astype(np.float32), 0.075, 41, 3) + 0.10 * (fine - 0.5), 0.50, 0.62) * step(0.75 - np.abs(up), 0.0, 0.3)
field = step(big + 0.12 * (fine - 0.5) + 0.10 * (tone - 0.5), 0.46, 0.62)
rust = 0.10 + 0.22 * field + 0.30 * run + 0.42 * step(fire + .5 * ragged, .55, .85) * (1 - .6 * step(fire + .5 * ragged, 1.0, 1.15)) + 0.55 * step(edge + 0.4 * (fine - 0.5), 0.12, 0.40)
rust = np.where(wheel, 0.24 + 0.36 * grit * (0.5 + field), rust)
col = mix(col, rusty, np.clip(rust, 0, .92))

# Old paint where the fire did not reach: olive above the waterline, a green stained band below, brown and blistered at its edges.
olive = np.array(VL.load_spec(HERE.parent)["schemes"]["olive"]["paint"], np.float32)
paint = skin * (1 - step(fire + .10 * step(up, .6, 1.0), .30, .44))
wet = (hull | plate) * (1 - step(U + .10 * (mid - .5), 1.08, 1.16)) * (out > .1)
old = mix(flat(olive * .40 + olive.mean() * .26 + np.array((.010, .003, -.001), np.float32)), (0.046, 0.052, 0.034), wet * .55)
old = mix(old, (0.050, 0.038, 0.025), .12 + .75 * step(fire + .20 * (mid - .5), .02, .36))
old = old * (.78 + .45 * mid)[:, None]
paint = paint * (1 - step(fbm(P, (0.26, 0.26, 0.42), 33, 4) + .5 * edge + .30 * step(fire, .02, .34), .66, .70))
col = mix(col, old, paint)
col = mix(col, (0.036, 0.026, 0.020), .65 * skin * step(fire, .25, .33) * (1 - step(fire, .48, .62)))      # charred rim round what paint is left

# Ash: pale powder of burnt paint, seats and tyres, gathered where it can lie.
lies = step(up, .55, .92)
ash = lies * np.exp(-((near_ + 1.0 * ragged - .48) / .22) ** 2) * (.35 + .6 * step(fbm(P, .10, 45, 3), .40, .58)) * step(fbm(P, .50, 47, 3), .36, .54) * skin
floor = (well | indoors) * lies
drift = step(fbm(P, .36, 49, 4) + .25 * step(L, .35, .8) + .15 * (fine - .5), .50, .68)           # under the burnt seats and in corners
ash = np.maximum(ash, floor * drift * (.45 + .35 * fine))
ash = np.where(wheel, lies * .18 * step(ao, .2, .6), ash)
col = mix(col, mix(flat((0.115, 0.104, 0.094)), (0.205, 0.190, 0.172), fine), .78 * np.clip(ash, 0, .95))

# Soot, painted last: black round every opening, flakes and tongues further out.
tongue = 2.1 * (fbm(P, (0.21, 0.21, 4.0), 71, 2) - .5) + .16 * ragged                       # narrow and tall: flames leave stripes
wall = np.abs(up) < .55
scorch = step(fbm(P, .55, 83, 4) + .18 * (fine - .5), .40, .62)
soot = np.zeros(full, np.float32)


def black(who, d, reach):
    """Solid close to the opening, breaking up over `reach` metres."""
    global soot
    q = d + 1.1 * ragged - .30 * np.clip(tongue, 0, 1) * wall
    soot = np.maximum(soot, who * np.maximum(.96 * (1 - step(q, .08, .24)), (.38 + .5 * scorch) * (1 - step(q, .3 * reach, reach))))


black(named("engine_cover", "engine_louvre", "engine_bar", "deck_hatch", "hull_shell", "exhaust", "jerrycan", "cab_shell") & (F < -2.1), eng, .75)
above = np.where(U > 2.45, .40, 1.35)                                                      # flames climb: more soot over a window than under it
black(cab, win * above, .55)
plume = step(fbm(P, (.13, .13, 2.4), 171, 2) + .15 * (fine - .5), .42, .56)                 # tongues from the engine openings up the back of the cab
soot = np.maximum(soot, cab * (F < -1.9) * (.35 + .6 * plume) * (1 - step(np.minimum(np.abs(LS - .68), np.abs(LS + .68)) + .5 * ragged, .38, .62)))
black(cab | named("roof_rail", "smoke"), hatch, .60)
black((hull | named("rail")) & (up > .4) & (U > 1.9), brim, .55)
burst = named("strake_rail_r", "flap_", "rung_r", "side_plate_r", "rail_r", "hull_shell", "arch_lip_r") & (LS < -1.0)      # blast halo: solid black, then streaks thrown outwards
ray = fbm(np.stack([np.arctan2(U - 1.26, F - .36) * .55, hit * .12, np.zeros(full)], 1).astype(np.float32), .085, 151, 3)
soot = np.maximum(soot, burst * np.maximum(1 - step(hit + .7 * ragged, .66, .88), .88 * wall * (1 - step(hit / (.75 + 1.5 * step(ray, .44, .62)) + .4 * ragged, .62, .95))))
black(hull & (L > .9), arch * np.where(U > 1.2, .8, 1.6), .65)
stripe = step(fbm(P, (0.16, 0.16, 3.0), 95, 3) + .12 * (fine - .5), .50, .62) * wall
soot = np.maximum(soot, .60 * stripe * hull * (out > .2) * step(U + .6 * ragged, 1.45, 1.9) * (1 - step(F, 1.2, 2.4)))      # smoke that ran down from the deck edge
rear = hull * (N[:, 1] > .5) * (F < -3.8) * step(U + .7 * tongue, 1.35, 1.8) * .85
soot = np.maximum(soot, rear)
grime = step(fbm(P, .30, 97, 3) + .35 * ragged, .40, .60)
soot = np.maximum(soot, well * np.clip(np.where(up > .5, .18 + .40 * grime, .50 * grime + .55 * step(U + .5 * tongue, 1.15, 1.8)) * (1 - .55 * step(F + ragged, 2.4, 3.4)), 0, .94) * (1 - .8 * np.clip(ash, 0, 1)))
soot = np.maximum(soot, indoors * np.clip(.45 + .35 * grime + .4 * step(U, 1.7, 2.4), 0, .97) * (1 - .7 * np.clip(ash, 0, 1)))
soot = np.maximum(soot, ramp * .55 * step(fire + .6 * ragged, .30, .62) * grime)
soot = np.maximum(soot, engine * np.clip(.40 + .45 * grime + .4 * step(1 - ao, .4, .8), 0, .95))
soot = np.maximum(soot, inside * (.55 + .35 * grime))
soot = np.maximum(soot, gun * np.clip(1.0 - 1.1 * step(U + .5 * tongue, 2.95, 3.35) + .9 * (fbm(P, .25, 109, 3) - .5), .05, .95))
soot = np.maximum(soot, named("exhaust") * .75 * step(fbm(P, .14, 111, 3), .40, .55))
hollow = hull & (out < -.3) & (L > .98)                                                     # inside of the torn side
soot = np.maximum(soot, hollow * .92)
tyre = named("cord_") | (named("wheel_") & (np.hypot(np.where(F > 0, F - 2.2, F + 2.45), U - np.where(F > 0, .72, .68)) > .33))
col = mix(col, mix(rusty * .9, (0.170, 0.152, 0.135), .75 * step(fbm(P, .10, 141, 3), .44, .60)), .8 * tyre)
soot = np.maximum(soot, wheel * np.where(tyre, .10, .50) * step(fbm(P, .16, 143, 3), .44, .62))
soot = np.clip(soot + np.where(wheel, .10, .32) * step(1 - ao, .55, 1.0), 0, 1) * (.94 + .12 * (fine - .5))
coal = np.array((0.0098, 0.0091, 0.0087)) * (.7 + .9 * fine)[:, None]
col = mix(col, coal, np.clip(soot, 0, 1) * .955)

# Torn edges at the hit show clean steel that has begun to rust.
torn = np.maximum(step(edge + .25 * (fine - .5), .16, .34) * (hit < .95) * (hull | plate | named("strake_rail_r")), named("flap_") * .9 * step(edge + .3 * (fine - .5), .16, .36))
torn = np.maximum(torn, .45 * step(edge + .45 * (fine - .5), .45, .62) * named("engine_cover", "shield_", "ramp_", "bench_", "rail", "cleat", "side_plate"))
col = mix(col, (0.265, 0.205, 0.160), np.clip(torn, 0, 1) * .62)
col *= (.90 + .20 * fine)[:, None] * (.62 + .38 * step(ao, 0.0, .7))[:, None]

rough = .82 + .10 * rust + .12 * ash - .04 * paint + .14 * (fine - .5)
rough = rough + (.98 - rough) * soot
rough = np.where(torn > .4, .62, rough)
blister = fbm(P, .09, 107, 2)
h = .0060 * (blister - .5) * (1 - .6 * wheel) + .0050 * (fbm(P, .26, 55, 3) - .5) + .0016 * paint - .0024 * step(fbm(P, .07, 51, 3), .54, .66) + .0014 * fine


def swatches(sheet, value):
    sheet[n - 16:, :len(KEYS) * 16] = value                                               # wires too thin for their own texels
    return sheet


PL.save(OUT, "ext_burnt", swatches(PL.fill(mask, srgb(np.clip(col, 0.004, 0.9)), 0.22), srgb(np.array((0.070, 0.042, 0.028)))), True)
PL.save(OUT, "ext_orm", swatches(PL.fill(mask, np.stack([.25 + .75 * ao, np.clip(rough, .55, 1), np.zeros(full)], 1), (1, .9, 0)), np.array((.8, .9, 0))), False)
PL.save(OUT, "ext_normal", PL.slopes(mask, h, P, pid) * .5 + .5, False)
print(f"[paint {time.time() - T0:.1f}s] burnt {n}px, rust {rust.mean():.2f}, soot {soot.mean():.2f}, ash {ash.mean():.2f}, paint left {paint.mean():.3f}", flush=True)
