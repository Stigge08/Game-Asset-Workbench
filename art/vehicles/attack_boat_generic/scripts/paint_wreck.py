"""Paint the burnt surface of the attack boat's wreck: scorched paint, rust, ash and soot from the baked data. One sheet, own generated noise.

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

HF, HU = -1.18, .53                                                                       # the hit in the side, and the one in the wheelhouse
SF, SU = -2.12, 1.68
WELL = 2.75
hull, house = named("hull_shell"), named("house_shell", "house_skirt")
turret = named("gunhouse", "cheek_", "slot_", "cradle", "gun_", "ammo_", "rear_box", "roof_vent", "sight_", "lift_eye", "case_port", "smoke_")
barrel = named("gun_barrel", "gun_brake", "gun_spring", "gun_collar", "gun_tie")
gun = named("mg_", "mount_", "turret_ring", "shield_")
engine = named("engine_block", "engine_sump", "engine_head", "engine_pipe", "engine_stub", "engine_wheel", "engine_air", "engine_turbo", "engine_shaft", "engine_scrap", "wire_")
inside = named("inner_")
cover = named("engine_cover", "engine_louvre", "engine_bar", "engine_grip")
plate = named("side_plate", "wall_", "front_plate")
into = (N[:, 0] * -P[:, 0] - N[:, 1] * (-1.2 - F) + up * (1.9 - U)) > .02                 # does the wall look into the cabin?
cabin = (house & into) | (hull & (L < 1.20) & (F > -3.02) & (F < .45) & (U > .80) & into) | named("cab_", "crew_", "locker", "seat_", "dash", "yoke_", "steering", "belt_box", "radio_", "gunner_", "throttle", "inner_step")
hollow = hull & ~cabin & (((L < 1.09) & (F > -5.86) & (F < -4.48) & (U < 1.02) & (U > -.02)) | (np.hypot(F - WELL, LS) < .88) & (U < 1.24) & (U > .04) | (LS < -1.18) & (F > -2.42) & (F < .22) & (U < .97) & (U > .02) & (out < .3))
skin = (hull | house | plate | turret & ~barrel | cover | named("plinth", "strake_rail", "chine_rail", "toe_rail", "platform", "scoop", "exhaust", "door_", "mast_", "radar", "rail", "house_rail", "fore_hatch", "deck_hatch", "vent", "stern", "tail_box", "search", "nav_box", "roof_hatch", "raft_cradle", "aerial_arm", "cleat", "tow_eye")) & ~cabin & ~hollow


def box(f0, f1, u0, u1, l0, l1):
    """Metres from a box."""
    d = np.stack([np.maximum(np.maximum(f0 - F, F - f1), 0), np.maximum(np.maximum(u0 - U, U - u1), 0), np.maximum(np.maximum(l0 - LS, LS - l1), 0)], 1)
    return np.linalg.norm(d, axis=1)


# Where it burnt: metres from each opening the flames came out of.
eng = np.minimum(box(-5.74, -4.60, 1.0, 1.35, .12, 1.0), box(-5.74, -4.60, 1.0, 1.35, -1.0, -.12))
win = np.minimum.reduce([box(-1.78, -.05, 2.10, 2.62, .95, 1.40), box(-1.78, -.05, 2.10, 2.62, -1.40, -.95), box(-.05, .95, 2.08, 2.62, -1.0, 1.0)])
door = box(-3.25, -2.75, 1.24, 2.55, -.33, .33)
hatch = np.maximum(np.hypot(F + 1.55, LS) - .44, 0) + np.abs(U - 2.72) * .4
well = np.maximum(np.hypot(F - WELL, LS) - .95, 0) + np.maximum(U - 1.75, 0)
hit = np.sqrt(((F - HF) / 1.30) ** 2 + ((U - HU) * 1.35) ** 2 + np.where(LS < -1.0, 0, 9))
shot = np.sqrt((F - SF) ** 2 + (U - SU) ** 2 + np.where(LS < -.95, 0, 9))
near_ = np.minimum.reduce([eng, np.where(house | (U > 1.95), np.minimum(win, hatch), 9), door, np.where(turret, 9, well), np.maximum(hit - .75, 0), np.maximum(shot - .33, 0)])
low = step(U + .55 * ragged + .10 * (mid - .5), .02, .34)                                 # below the water nothing burnt
fire = np.clip(1.10 - .70 * (near_ + ragged), 0, 1.2)
fire = np.where(skin, np.maximum(fire, (.10 + .62 * step(fbm(P, .70, 151, 4) + .25 * (fine - .5), .42, .62)) * (1 - .9 * step(F + 1.6 * ragged, 3.7, 4.9))), fire)
fire = np.where(turret, np.maximum(fire, .52 + .9 * ragged + .35 * step(-up, -.2, .5)), fire)
fire = np.where(cabin | hollow | engine | inside, 1.0, np.where(gun | barrel, .8, fire))
below = (hull | named("chine_rail", "jet_", "intake_", "platform_web", "strake")) & ~hollow & ~cabin
fire = np.where(below, fire * low, fire)

# Bare steel, part by part a little different, with rust that began the next day: broad fields, runs and edges.
tone = (np.sin((pid + 1) * 12.9898) * 43758.5) % 1
col = mix(flat((0.064, 0.058, 0.054)), (0.105, 0.095, 0.086), np.clip(.5 * tone + .6 * (fine - .3), 0, 1))
grit = step(fbm(P, 0.045, 27, 4), 0.36, 0.64)
rusty = mix(flat((0.080, 0.036, 0.020)), (0.170, 0.074, 0.033), grit)
run = step(fbm(np.stack([P[:, 0], P[:, 1], P[:, 2] / 18], 1).astype(np.float32), 0.075, 41, 3) + 0.10 * (fine - 0.5), 0.50, 0.62) * step(0.75 - np.abs(up), 0.0, 0.3)
field = step(big + 0.12 * (fine - 0.5) + 0.10 * (tone - 0.5), 0.46, 0.62)
rust = 0.10 + 0.22 * field + 0.30 * run + 0.42 * step(fire + .5 * ragged, .55, .85) * (1 - .6 * step(fire + .5 * ragged, 1.0, 1.15)) + 0.55 * step(edge + 0.4 * (fine - 0.5), 0.12, 0.40)
rust = np.where(barrel, .16 + .30 * field * grit, rust)
col = mix(col, rusty, np.clip(rust, 0, .92))

# Old paint where the fire did not reach: olive on the bow and in patches, dark bottom paint under water with a film of green and a pale line of salt.
olive = np.array(VL.load_spec(HERE.parent)["schemes"]["olive"]["paint"], np.float32)
paint = skin * (1 - step(fire + .10 * step(up, .6, 1.0), .30, .44))
old = mix(flat(olive * .46 + olive.mean() * .24 + np.array((.010, .003, -.001), np.float32)), (0.050, 0.038, 0.025), .10 + .75 * step(fire + .20 * (mid - .5), .04, .38))
wl = U - .07 - .012 * (mid - .5)
bottom = below * (1 - step(wl, -.008, .008))
hull_low = mix(flat((0.026, 0.034, 0.026)), (0.044, 0.062, 0.034), .75 * step(fbm(P, .42, 133, 4) + .5 * np.exp(-np.clip(-wl, 0, 3) / .16), .50, .78))
scrape = step(fbm(np.stack([P[:, 0], P[:, 1] / 9, P[:, 2]], 1).astype(np.float32), .06, 211, 3) + .50 * (fbm(P, .9, 213, 2) - .5) + .10 * step(-U, .25, .60), .69, .75)      # where it slid over the ground
scrape = scrape * step(-U + .5 * (fbm(P, .9, 217, 2) - .5), .46, .56) * step(fbm(P, 1.3, 219, 2), .46, .56)
hull_low = mix(hull_low, (0.105, 0.075, 0.052), .60 * scrape)
hull_low = mix(hull_low, (0.095, 0.045, 0.022), (.15 + .80 * np.exp(-((F - HF) / .9) ** 2) * (LS < 0)) * run * step(-wl, -.02, .10) * (1 - step(-wl, .35, .75)))              # rust that ran down past the waterline
old = mix(old, hull_low, bottom)
old = mix(old, (0.200, 0.195, 0.180), .55 * below * np.exp(-((wl - .035) / .022) ** 2) * step(mid, .35, .60) * (1 - step(fire, .1, .4)))
old = old * (.78 + .45 * mid)[:, None]
paint = np.maximum(paint, bottom * (1 - step(fire, .35, .60)))
paint = paint * (1 - step(fbm(P, (0.26, 0.26, 0.42), 33, 4) + .5 * edge + .30 * step(fire, .02, .34), .66 + .06 * bottom, .70 + .06 * bottom))
col = mix(col, old, paint)
col = mix(col, (0.036, 0.026, 0.020), .65 * skin * step(fire, .25, .33) * (1 - step(fire, .48, .62)))      # charred rim round what paint is left

# Ash: pale powder of burnt paint, seats and wood, gathered where it can lie. The boat leans to its left.
lies = step(up + .25 * N[:, 0], .55, .92)
ash = lies * np.exp(-((near_ + 1.0 * ragged - .48) / .22) ** 2) * (.35 + .6 * step(fbm(P, .10, 45, 3), .40, .58)) * step(fbm(P, .50, 47, 3), .36, .54) * skin
floor = (cabin | hollow) * lies
drift = step(fbm(P, .36, 49, 4) + .25 * step(LS, .2, .9) + .15 * (fine - .5), .50, .68)
ash = np.maximum(ash, floor * drift * (.45 + .35 * fine))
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


ring = np.zeros(full, np.float32)


def halo(who, d, f, u, r):
    """A blast: an unbroken black ring round the hole, then a brown haze."""
    global soot
    ring[:] = np.maximum(ring, who * (1 - step(d + .30 * ragged, r * 1.16, r * 1.42)))
    soot = np.maximum(soot, .75 * who * (1 - step(d + .5 * ragged, r * 1.3, r * 1.9)))


black(skin & (F < -4.0), eng, .80)
above = np.where(U > 2.35, .40, 1.35)                                                      # flames climb: more soot over a window than under it
black(house & ~cabin, win * above, .55)
black(house & ~cabin, door * np.where(U > 2.4, .5, 1), .60)
black((house & ~cabin) | named("roof_rail", "roof_hatch"), hatch, .60)
black((hull & (up > .4)) | named("plinth"), well, .75)
plume = step(fbm(P, (.13, .13, 2.4), 171, 2) + .15 * (fine - .5), .42, .56)                 # tongues from the engine openings up the back of the wheelhouse
soot = np.maximum(soot, house * ~cabin * (F < -2.7) * (.35 + .6 * plume))
halo(skin & (LS < -1.0) & (U < 1.35), hit, HF, HU, .72)
halo(skin & (LS < -.95) & (U > 1.0), shot, SF, SU, .46)
# smoke that climbed from both hits and out of the windows: one dark column each, frayed at its sides
lick = fbm(P, (.15, .15, 2.6), 191, 3) - .5
for who, f0, u0, wide, top in ((skin & (LS < -1.0) & (U < 2.0), HF, HU, .72, 2.1), (house & ~cabin & (LS < -.8), SF, SU, .40, 3.0)):
    rise = np.clip(U - u0, 0, None)
    k = rise / (top - u0)
    col_ = 1 - step(np.abs(F - f0 + .22 * rise) - wide * (1 - .42 * k) + .35 * lick * (.4 + k) + .20 * ragged, -.10, .12)
    ring = np.maximum(ring, who * (U > u0) * col_ * (1 - .45 * step(k, .55, 1.0)))
    soot = np.maximum(soot, who * (U > u0) * col_)
soot = np.maximum(soot, house * ~cabin * .95 * (1 - step(win - .30 * np.clip(1.6 * lick, -.3, 1) + .4 * ragged - .20 * (U > 2.55), .05, .22)))
stripe = step(fbm(P, (0.16, 0.16, 3.0), 95, 3) + .12 * (fine - .5), .50, .62) * wall
soot = np.maximum(soot, .60 * stripe * (hull | plate) * (out > .2) * step(U + .6 * ragged, .45, .95) * (1 - step(F, 1.6, 3.4)))      # smoke that ran down from the deck edge
soot = np.maximum(soot, hull * (N[:, 1] > .5) * (F < -6.0) * step(U + .5 * tongue, .45, .95) * .85)
grime = step(fbm(P, .30, 97, 3) + .35 * ragged, .40, .60)
soot = np.maximum(soot, turret * ~barrel * np.clip(.80 * step(fbm(P, .45, 201, 4) + .22 * step(-up, -.3, .6) + .10 * (fine - .5), .42, .60), 0, .92))
soot = np.maximum(soot, cabin * np.clip(.45 + .35 * grime + .4 * step(U, 1.5, 2.3), 0, .97) * (1 - .7 * np.clip(ash, 0, 1)))
soot = np.maximum(soot, hollow * np.clip(.62 + .34 * grime, 0, .95) * (1 - .6 * np.clip(ash, 0, 1)))
soot = np.maximum(soot, hull * hollow * (np.hypot(F - WELL, LS) < .90) * (.86 + .10 * grime))
soot = np.maximum(soot, engine * np.clip(.18 + .30 * tone + .45 * grime + .5 * step(1 - ao, .4, .8), 0, .95))
soot = np.maximum(soot, named("flap_") * (.62 + .30 * grime))
soot = np.maximum(soot, inside * (.50 + .35 * grime))
soot = np.maximum(soot, gun * np.clip(1.0 - 1.1 * step(U + .5 * tongue, 2.95, 3.35) + .9 * (fbm(P, .25, 109, 3) - .5), .05, .95))
soot = np.maximum(soot, barrel * np.clip(.35 + 1.2 * (fbm(P, .28, 113, 3) - .5) + .6 * step(F, 6.2, 6.8), .05, .9))
soot = np.maximum(soot, named("mast_", "radar") * np.clip(.92 - .55 * step(U + .4 * tongue, 2.8, 3.4), 0, .95) * (.55 + .45 * grime))
soot = np.maximum(soot, named("exhaust") * .75 * step(fbm(P, .14, 111, 3), .40, .55))
soot = np.where(below, soot * low, soot)
soot = np.clip(soot + .32 * step(1 - ao, .55, 1.0) * np.where(bottom > .5, .4, 1), 0, 1) * (.94 + .12 * (fine - .5))
coal = np.array((0.0098, 0.0091, 0.0087)) * (.7 + .9 * fine)[:, None]
col = mix(col, coal, np.clip(soot, 0, 1) * .955)
col = mix(col, coal * .62, np.where(below, ring * low, ring) * .97)

# A burst of bare, heat-bleached metal right at the edge of each hole.
bare = step(.5 * ragged, -.10, .04) * ((1 - step(hit, .58, .67)) * (LS < -1.0) * (U < 1.0) + (1 - step(shot, .33, .40)) * (LS < -.95)) * (hull & (out > .3) | house | plate) * ~cabin * ~hollow
col = mix(col, (0.105, 0.090, 0.078), .50 * np.clip(bare, 0, 1))

# Torn edges at the hits show clean steel that has begun to rust.
torn = np.maximum(step(edge + .25 * (fine - .5), .16, .34) * ((hit < 1.1) | (shot < .55)) * (hull | house | plate | named("strake_rail_r")), named("flap_") * .8 * step(edge + .3 * (fine - .5), .40, .58))
torn = np.maximum(torn, .45 * step(edge + .45 * (fine - .5), .45, .62) * (cover | plate | turret | named("shield_", "rail", "cleat", "platform", "plinth")))
col = mix(col, (0.265, 0.205, 0.160), np.clip(torn, 0, 1) * .62)
col *= (.90 + .20 * fine)[:, None] * (.62 + .38 * step(ao, 0.0, .7))[:, None]

rough = .82 + .10 * rust + .12 * ash - .04 * paint + .14 * (fine - .5)
rough = rough + (.98 - rough) * soot
rough = np.where(torn > .4, .62, rough)
blister = fbm(P, .09, 107, 2)
h = .0060 * (blister - .5) * (1 - .8 * bottom) + .0050 * (fbm(P, .26, 55, 3) - .5) + .0016 * paint - .0024 * step(fbm(P, .07, 51, 3), .54, .66) + .0014 * fine


def swatches(sheet, value):
    sheet[n - 16:, :len(KEYS) * 16] = value                                               # wires too thin for their own texels
    return sheet


PL.save(OUT, "ext_burnt", swatches(PL.fill(mask, srgb(np.clip(col, 0.004, 0.9)), 0.22), srgb(np.array((0.070, 0.042, 0.028)))), True)
PL.save(OUT, "ext_orm", swatches(PL.fill(mask, np.stack([.25 + .75 * ao, np.clip(rough, .55, 1), np.zeros(full)], 1), (1, .9, 0)), np.array((.8, .9, 0))), False)
PL.save(OUT, "ext_normal", PL.slopes(mask, h, P, pid) * .5 + .5, False)
print(f"[paint {time.time() - T0:.1f}s] burnt {n}px, rust {rust.mean():.2f}, soot {soot.mean():.2f}, ash {ash.mean():.2f}, paint left {paint.mean():.3f}", flush=True)
