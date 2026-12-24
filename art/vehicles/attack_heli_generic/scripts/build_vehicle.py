"""Attack helicopter build: rig, body, canopy, rotors, gun, wings and landing gear.

bash art/vehicles/_template/stages/build.sh art/vehicles/attack_heli_generic <render tag> [view,view ...]
Writes source/<name>.blend, source/<name>_raw.glb (preview page) and source/manifest_base.json.
"""
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "_template" / "stages")]
import bpy  # noqa: E402
import exterior  # noqa: E402
import vehicle_lib as VL  # noqa: E402
from mathutils import Vector  # noqa: E402
from vehicle_lib import grow, rounded  # noqa: E402

ASSET = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
SPEC = VL.load_spec(ASSET)
RO, TR, GUN, SEN, GE, WI = (SPEC[k] for k in ("rotor", "tailRotor", "gun", "sensor", "gear", "wing"))
v = VL.Vehicle(SPEC, ASSET)
SIDES = {"l": 1, "r": -1}

# ---------------------------------------------------------------- rig
v.bone("root", (0, 0, 0), None)
v.bone("body", (0, SPEC["tuning"]["cogUp"], 0), "root")
v.bone("rotor_tilt", (0, RO["up"] - 0.10, 0))                                            # leans the whole disc with the controls
v.bone("main_rotor", (0, RO["up"], 0), "rotor_tilt")
BLADES = [math.radians(45 + 360 / RO["blades"] * i) for i in range(RO["blades"])]
for i, a in enumerate(BLADES):                                                           # local +Y along the blade: turn about its flat axis to droop or cone
    d = (math.cos(a), 0, math.sin(a))
    v.bone(f"blade_{i + 1}", (d[0] * RO["root"], RO["up"], d[2] * RO["root"]), "main_rotor", axis=d)
v.bone("main_rotor_blur", (0, RO["up"], 0), "rotor_tilt")
v.bone("tail_rotor", TR["centre"])
v.bone("tail_rotor_blades", TR["centre"], "tail_rotor")
v.bone("tail_rotor_blur", TR["centre"])
gy = GUN["yaw"]
v.bone("gun_yaw", gy)
v.bone("gun_pitch", (gy[0], GUN["pitchUp"], 0), "gun_yaw")
v.bone("gun_barrel", (gy[0] + 0.35, GUN["pitchUp"], 0), "gun_pitch")                       # slides back when firing
v.bone("socket_muzzle", (GUN["muzzle"], GUN["pitchUp"], 0), "gun_barrel")
v.bone("sensor_yaw", SEN["at"])
v.bone("sensor_pitch", SEN["at"], "sensor_yaw")
v.bone("socket_sight", (SEN["at"][0] + 0.20, SEN["at"][1], 0), "sensor_pitch")                 # just in front of the lenses


def hw(u):
    """Half width of the canopy sides at height u: they lean in towards the roof."""
    return 0.560 - 0.135 * (u - 2.0)


SILL = {"gunner": 2.03, "pilot": 2.12}
G = {"base": (4.12, 2.005), "brow": (3.42, 2.68), "roof": (2.66, 2.76), "foot": (2.66, 2.005)}          # gunner: side outline (fwd, up)
P = {"base": (2.54, 2.78), "low": (2.54, 2.015), "brow": (1.95, 3.32), "roof": (1.115, 3.39), "foot": (1.115, 2.09)}
HINGE = {"gunner": (G["brow"], G["roof"]), "pilot": (P["brow"], P["roof"])}
for n, (a, b) in HINGE.items():
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    v.bone(f"canopy_{n}", (*m, hw(m[1])))
    v.bone(f"handle_{n}", (m[0], SILL[n] + 0.07, hw(SILL[n]) + 0.03), f"canopy_{n}")
for n, p in SPEC["seats"].items():
    v.bone(f"seat_{n}", p)
v.bone("entry_gunner", (2.95, 0, 1.75), "root")
v.bone("entry_pilot", (1.45, 0, 1.65), "root")                                             # ahead of the rocket pods, beside the wheel
for n, p in SPEC["eyes"].items():                                                        # measured by the seat check
    v.bone(f"eye_{n}", p)
for n in SPEC["seats"]:                                                                  # contact points of the sitting pose
    ps = SPEC["seating"][n]
    v.bone(f"hand_stick_{n}", ps["hands"]["r"]["palm"])
    v.bone(f"hand_left_{n}", ps["hands"]["l"]["palm"])
    for k in SIDES:
        v.bone(f"foot_{n}_{k}", ps["legs"][k]["heel"])
STEPS = {"gunner_1": (2.50, 0.62, 0.80), "gunner_2": (2.72, 1.18, 0.66), "pilot_1": (1.55, 0.86, 1.05), "pilot_2": (1.30, 1.45, 0.72)}
for n, p in STEPS.items():
    v.bone(f"step_{n}", p)
gm, gt = GE["main"], GE["tail"]
links, wheels = [], []
for k, s in SIDES.items():
    pv, wh = gm["pivot"], gm["wheel"]
    v.bone(f"gear_{k}", (pv[0], pv[1], s * pv[2]))
    v.bone(f"wheel_{k}", (wh[0], wh[1], s * wh[2]), f"gear_{k}")
    top, bot = (1.55, 1.62, s * 0.60), (1.66, 0.56, s * 0.84)
    v.bone(f"strut_{k}", top)
    v.bone(f"piston_{k}", bot, f"gear_{k}")
    links += [{"bone": f"strut_{k}", "target": f"piston_{k}"}, {"bone": f"piston_{k}", "target": f"strut_{k}"}]
    wheels.append({"name": k, "wheel": f"wheel_{k}", "arm": f"gear_{k}", "centre": VL.gltf((wh[0], wh[1], s * wh[2])), "radius": wh[1], "width": gm["width"]})
v.bone("gear_tail", gt["pivot"])
v.bone("caster_tail", (-6.22, 0.62, 0), "gear_tail")
v.bone("wheel_tail", gt["wheel"], "caster_tail")
wheels.append({"name": "tail", "wheel": "wheel_tail", "arm": "gear_tail", "caster": "caster_tail", "centre": VL.gltf(gt["wheel"]), "radius": gt["wheel"][1], "width": gt["width"]})
PODS = {f"{k}{i + 1}": s * l for k, s in SIDES.items() for i, l in enumerate(WI["pods"])}
for n, l in PODS.items():
    v.bone(f"pod_{n}", (0, WI["up"] - 0.10, l))
    v.bone(f"socket_rocket_{n}", (WI["podFwd"][1] + 0.02, WI["podUp"], l), f"pod_{n}")
for k, s in SIDES.items():
    v.bone(f"socket_smoke_engine_{k}", (-2.22, 3.06, s * 1.16))
    v.bone(f"light_nav_{k}", (0.30, WI["up"], s * (WI["span"] + 0.03)))
v.bone("socket_smoke_tail", (-5.9, 2.35, 0))
v.bone("light_nav_tail", (-7.90, 3.70, 0))
v.bone("light_landing", (2.55, 0.86, 0))
for k, s in SIDES.items():
    v.bone(f"socket_flare_{k}", (-3.32, 1.80, s * 0.45))                                      # in front of the flare box, fires outwards

# ---------------------------------------------------------------- body: flat-sided shells through stations along the length


def shell(name, rows, width=0.05, colour="paint"):
    """rows: (fwd, bottom up, half width) (lower edge up, half width) (upper edge up, half width) (top up, half width), nose to tail."""
    rings = []
    for f, ub, wb, ul, wl, us, ws, ut, wt in rows:
        half = [(ub, wb), (ul, wl), (us, ws), (ut, wt)]
        rings.append([(f, u, l) for u, l in half] + [(f, u, -l) for u, l in reversed(half)])
    return v.round_edges(v.loft(rings), width, 3, min_deg=17)


tub = shell("body_tub", [
    (4.86, 1.26, .13, 1.36, .22, 1.62, .22, 1.72, .15), (4.62, 1.09, .23, 1.24, .37, 1.74, .37, 1.88, .29), (4.14, 0.95, .35, 1.12, .535, 1.90, .545, 2.03, .515),
    (3.42, 0.90, .41, 1.09, .585, 1.93, .60, 2.03, .555), (2.62, 0.88, .43, 1.08, .625, 1.97, .635, 2.04, .555), (1.05, 0.87, .45, 1.07, .665, 2.02, .665, 2.12, .60),
    (-0.90, 0.90, .45, 1.09, .665, 2.10, .655, 2.30, .56), (-1.95, 0.99, .40, 1.20, .59, 2.15, .58, 2.40, .47), (-2.90, 1.30, .28, 1.46, .43, 2.18, .43, 2.42, .33),
    (-4.40, 1.52, .20, 1.63, .31, 2.18, .31, 2.36, .22), (-6.12, 1.78, .12, 1.86, .20, 2.18, .20, 2.30, .14)])
SKINS = {"tub": exterior.Skin(v, tub)}                                                      # uncut shells for the detail pass
cut = [v.hull([(f, u, l) for f, u in ((3.92, 1.20), (3.92, 1.95), (3.98, 2.2), (2.74, 2.2), (2.74, 1.20)) for l in (.44, -.44)]),
       v.hull([(f, u, l) for f, u in ((2.48, 1.86), (2.48, 2.25), (1.16, 2.25), (1.16, 1.86)) for l in (.47, -.47)])]
sr = SEN["radius"] + 0.012                                                               # socket for the sensor ball
socket = v.loft([[(SEN["at"][0] - sr * math.cos(b), SEN["at"][1] + sr * math.sin(b) * math.cos(a), sr * math.sin(b) * math.sin(a)) for a in [2 * math.pi * i / 32 for i in range(32)]] for b in [math.radians(x) for x in (4, 15, 28, 42, 56, 70, 84, 100)]])
v.part("body_tub", v.boolean(tub, [*cut, socket]))
spine = shell("body_spine", [
    (1.085, 2.00, .45, 2.08, .545, 2.14, .541, 3.40, .372), (0.35, 2.00, .45, 2.10, .56, 2.30, .55, 3.56, .33), (-1.10, 2.00, .45, 2.10, .56, 2.40, .55, 3.50, .33),
    (-2.10, 2.05, .40, 2.15, .50, 2.40, .48, 3.12, .27), (-3.35, 2.10, .22, 2.20, .32, 2.30, .31, 2.46, .20)], 0.07)
SKINS["spine"] = exterior.Skin(v, spine)
v.part("body_spine", spine)
for k, s in SIDES.items():                                                               # engines on the shoulders
    rows = [(0.72, .36, .25), (0.45, .43, .32), (-1.35, .43, .32), (-1.82, .35, .28)]
    ring = lambda f, h, w, cu, cl: [(f, cu + h * y, s * (cl + w * x)) for x, y in rounded([(-1, -.75), (-.6, -1), (.7, -1), (1, -.6), (1, .45), (.55, 1), (-.6, 1), (-1, .8)], .18, 2)]     # noqa: E731
    nac = v.loft([ring(f, h, w, 2.98 - 0.02 * i, 0.80 if f > -1.7 else 0.74) for i, (f, h, w) in enumerate(rows)])
    SKINS[f"engine_{k}"] = exterior.Skin(v, nac)
    hole = v.loft([[(f, 2.98 + r * math.cos(a), s * 0.82 + r * math.sin(a)) for a in [2 * math.pi * i / 24 for i in range(24)]] for f, r in ((0.80, .225), (0.30, .19))])
    v.turned(f"engine_face_{k}", (0.32, 2.98, s * 0.82), [(0, 0.16), (0.07, 0.10), (0.085, 0.0), (0.20, 0.0)], (1, 0, 0), colour="dark", segs=24).data.flip_normals()          # open at the back: must face forward
    duct_ = lambda i, a: [(f, u, s * l) for f, (u0, u1), (l0, l1) in ((-1.50, (2.76, 3.13), (.60, 1.02)), (-2.22, (2.88, 3.24), (1.00, 1.32)))[a:] for u in (u0 + i, u1 - i) for l in (l0 + i, l1 - i)]            # noqa: E731
    mouth = [(f, u, s * l) for f, i, d in ((-2.30, .035, .045), (-1.95, .06, -.15)) for u in (2.88 + i, 3.24 - i) for l in (1.00 + i + d, 1.32 - i + d)]
    cowl = v.hull([(f, u, s * l) for f, ui, li in ((-1.54, 2.20, .20), (-2.30, 2.20, .20)) for u in (ui, 3.8) for l in (li, 1.7)])        # the cowl ends flat, the duct comes out of that face
    v.part(f"engine_{k}", v.boolean(nac, [hole, cowl]))
    v.part(f"exhaust_{k}", v.boolean(v.round_edges(v.hull(duct_(0, 0)), 0.03, 2), v.hull(mouth)), colour="dark", bevel=0)
    v.box(f"exhaust_mouth_{k}", (-1.955, 3.06, s * 1.01), (0.02, 0.26, 0.24), colour="rubber")
    v.box(f"engine_mount_{k}", (-0.45, 2.52, s * 0.62), (1.7, 0.18, 0.34), bevel=0.03)

# ---------------------------------------------------------------- canopy


def pane(name, pts, inward, bone="body", frame=0.05, glass=True):
    """Flat window through points: a painted frame with glass set into it."""
    p = [Vector(q) for q in pts]
    x = (p[1] - p[0]).normalized()
    n = max(((p[i] - p[0]).cross(p[1] - p[0]) for i in range(2, len(p))), key=lambda c: c.length).normalized()
    y = n.cross(x)
    flat = [((q - p[0]).dot(x), (q - p[0]).dot(y)) for q in p]
    to = lambda a, b: tuple(p[0] + x * a + y * b)                                       # noqa: E731
    inner = rounded(grow(flat, -frame), 0.045, 3)
    v.sheet(f"{name}_frame", flat, to, inward, 0.032, bone, "paint", [inner], bevel=0)
    i = Vector(inward).normalized() * 0.010
    v.sheet(f"{name}_glass", rounded(grow(flat, -frame + 0.008), 0.045, 3), lambda a, b: tuple(Vector(to(a, b)) + i), inward, 0.008, bone, "glass", bevel=0)


at = lambda p, s: (p[0], p[1], s * hw(p[1]))                                             # noqa: E731
for k, s in SIDES.items():
    door = {"gunner": f"canopy_gunner", "pilot": f"canopy_pilot"} if k == "l" else {"gunner": "body", "pilot": "body"}
    pane(f"side_gunner_{k}", [at(G[q], s) for q in ("foot", "base", "brow", "roof")], (0, 0, -s), door["gunner"])
    pane(f"side_pilot_{k}", [at(P[q], s) for q in ("foot", "low", "base", "brow", "roof")], (0, 0, -s), door["pilot"])
    v.box(f"grip_gunner_{k}", (3.05, SILL["gunner"] + 0.05, s * (hw(2.08) + 0.012)), (0.13, 0.03, 0.03), door["gunner"], "dark")
    v.box(f"grip_pilot_{k}", (1.52, SILL["pilot"] + 0.05, s * (hw(2.17) + 0.012)), (0.13, 0.03, 0.03), door["pilot"], "dark")
quad = lambda a, b: [at(a, 1), at(a, -1), at(b, -1), at(b, 1)]                           # noqa: E731
pane("front_gunner", quad(G["base"], G["brow"]), (-1, -1, 0))
pane("roof_gunner", quad(G["brow"], G["roof"]), (0, -1, 0))
pane("front_pilot", quad(P["base"], P["brow"]), (-1, -1, 0))
pane("roof_pilot", quad(P["brow"], P["roof"]), (0, -1, 0))
v.part("canopy_bulkhead", v.hull([(f, u, s * hw(u)) for f in (2.66, 2.54) for u in (2.02, 2.765) for s in (1, -1)]), colour="paint", bevel=0.01)

v.part("pilot_bulkhead", v.hull([(f, u, s * (hw(u) - d)) for f in (1.06, 1.15) for u, d in ((2.02, .036), (3.10, .040), (3.335, .085)) for s in (1, -1)]), colour="interior", bevel=0.005)      # closes the seam behind the pilot

# ---------------------------------------------------------------- cockpit: what shows through the glass
for n, (f, u, _) in SPEC["seats"].items():
    fl = 1.20 if n == "gunner" else 1.86
    v.box(f"seat_pan_{n}", (f + 0.10, u - 0.105, 0), (0.46, 0.10, 0.46), colour="fabric", bevel=0.03)
    v.box(f"seat_back_{n}", (f - 0.235, u + 0.30, 0), (0.10, 0.78, 0.46), colour="fabric", bevel=0.03, rot=(0, -10, 0))
    v.box(f"seat_back_{n}_pad", (f - 0.145, u + 0.13, 0), (0.05, 0.20, 0.34), colour="fabric", bevel=0.02, rot=(0, -10, 0))
    v.box(f"seat_head_{n}", (f - 0.305, u + 0.76, 0), (0.09, 0.20, 0.26), colour="dark", bevel=0.03)
    v.box(f"seat_base_{n}", (f + 0.02, (fl + u - 0.15) / 2, 0), (0.30, u - 0.15 - fl, 0.34), colour="dark")
    v.box(f"dash_{n}", (f + 0.80, u + 0.24, 0), (0.12, 0.34, 0.72), colour="interior", bevel=0.02, rot=(0, -18, 0))
    v.box(f"dash_hood_{n}", (f + 0.77, u + 0.43, 0), (0.26, 0.03, 0.76), colour="dark", bevel=0.01)
    for q in (1, -1):
        v.box(f"console_{n}{q}", (f + 0.15, u + 0.02, q * 0.36), (0.80, 0.10, 0.13), colour="interior", bevel=0.01)
        v.box(f"screen_{n}{q}", (f + 0.735, u + 0.26, q * 0.17), (0.02, 0.20, 0.24), colour="lens", rot=(0, -18, 0))
    v.cyl(f"stick_{n}", (f + 0.40, fl, 0), (f + 0.357, u + 0.40, 0), 0.016, colour="dark")

# ---------------------------------------------------------------- tail: boom end, enclosed rotor, fin and stabiliser
c, r = TR["centre"], TR["radius"]
ri, ro = r + 0.025, r + 0.27
duct = v.loft([[(c[0] + (ri + .03) * math.sin(a), c[1] + (ri + .03) * math.cos(a), l) for a in [2 * math.pi * i / 48 for i in range(48)]] for l in (-.4, .4)])
chord = lambda u, f0, f1, t: [(f0 + (f1 - f0) * x, u, y * t) for x, y in ((0, 0), (.015, .45), (.05, .80), (.13, 1), (.72, .96), (.90, .55), (1, .16), (1, -.16), (.90, -.55), (.72, -.96), (.13, -1), (.05, -.80), (.015, -.45))]     # noqa: E731
FIN = ((1.10, -6.98, -7.46, .035), (1.34, -6.66, -7.66, .085), (1.55, -6.34, -7.80, .145), (1.72, -5.98, -7.88, .180), (1.84, -5.62, -7.92, .195), (2.22, -5.30, -7.95, .200), (2.33, -5.48, -7.95, .200), (2.44, -5.82, -7.95, .200),
                                  (2.62, -6.06, -7.93, .190), (2.88, -6.24, -7.90, .165), (3.12, -6.44, -7.88, .130), (3.40, -6.66, -7.88, .095), (3.96, -7.06, -7.90, .055), (4.00, -7.12, -7.88, .035))
tail = v.loft([chord(*q) for q in FIN])


def fin_face(s, d):
    """(fwd, up) to a point d above the flat middle of the fin's side."""
    def at(f, u):
        for a, b in zip(FIN, FIN[1:]):
            if a[0] <= u <= b[0]:
                return (f, u, s * ((a[3] + (b[3] - a[3]) * (u - a[0]) / (b[0] - a[0])) + d))
    return at


v.part("tail_body", v.boolean(tail, duct), bevel=0, smooth=50)
v.weighted(v.lathe("tail_lip", c, [(ri, -.18), (ri, .18), (ri + .015, .205), (ri + .05, .205), (ri + .07, .18), (ri + .07, -.18), (ri + .05, -.205), (ri + .015, -.205)], "body", "paint", 48, closed=True))
for i in range(3):                                                                       # fixed arms that hold the gearbox in the duct
    a = math.radians(90 + 120 * i)
    v.cyl(f"tail_arm_{i}", (c[0], c[1], -0.10), (c[0] + ri * math.sin(a), c[1] + ri * math.cos(a), -0.10), 0.035, colour="dark", segs=8)
v.turned("tail_gearbox", c, [(0, -.17), (.12, -.17), (.15, -.12), (.15, -.02), (0, -.02)], (0, 0, 1), colour="dark", segs=24)
v.turned("tail_hub", c, [(0, .14), (.07, .13), (.14, .07), (.15, 0), (0, 0)], (0, 0, 1), "tail_rotor", "steel", 24)
for i in range(TR["blades"]):
    a = 2 * math.pi * i / TR["blades"]
    d, t = Vector((math.sin(a), math.cos(a), 0)), Vector((math.cos(a), -math.sin(a), 0))
    q = lambda R_, w, x: tuple(Vector(c) + d * R_ + t * w + Vector((0, 0, x)))           # noqa: E731
    v.part(f"tail_blade_{i}", v.hull([q(.12, -.045, .06), q(.12, .045, .02), q(.12, .0, .055), q(r, -.055, .055), q(r, .055, .025), q(r, 0, .053)]), "tail_rotor_blades", "dark", 0)
v.cyl("tail_blur", (c[0], c[1], .035), (c[0], c[1], .040), r, "tail_rotor_blur", "blur", 32)
for s in (1, -1):
    v.part(f"stabiliser_{s}", v.round_edges(v.hull([(f, 2.02 + h, s * l) for l, f0, f1, t in ((.15, -4.70, -5.52, .07), (1.62, -4.98, -5.52, .05)) for f, h in ((f0, t * .35), (f0, -t * .35), (f0 - .16, t), (f0 - .16, -t), (f1, 0.014), (f1, -0.014))]), 0.02, 3))

# ---------------------------------------------------------------- main rotor
U = RO["up"]
v.turned("mast_fairing", (0, 3.42, 0), [(0, 0), (.40, 0), (.34, .16), (.20, .22), (0, .22)], (0, 1, 0), colour="paint", segs=28)
v.cyl("mast", (0, 3.55, 0), (0, U - 0.10, 0), 0.13, "rotor_tilt", "steel", 24)
v.turned("swashplate", (0, 3.72, 0), [(0.13, 0), (.29, 0), (.31, .045), (.29, .09), (.13, .09)], (0, 1, 0), "main_rotor", "dark", 28)
v.turned("rotor_hub", (0, U, 0), [(0, -.14), (.20, -.14), (.25, -.08), (.25, .07), (.16, .13), (0, .15)], (0, 1, 0), "main_rotor", "dark", 28)
for i, a in enumerate(BLADES):
    d, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
    q = lambda R_, w, h: tuple(d * R_ + t * w + Vector((0, U + h, 0)))                   # noqa: E731
    v.part(f"hub_arm_{i}", v.hull([q(R_, w, h) for R_ in (.10, RO["root"] + .06) for w in (-.075, .075) for h in (-.045, .045)]), "main_rotor", "dark", 0.012)                  # arm, grip, horn and link stay when the blades are swapped for the disc
    v.part(f"blade_grip_{i}", v.hull([q(R_, w, h) for R_ in (.34, .74) for w in (-.10, .10) for h in (-.068, .068)]), "main_rotor", "dark", 0.02)
    v.part(f"pitch_horn_{i}", v.hull([q(R_, w, h) for R_, w in ((.36, .08), (.52, .08), (.385, .185), (.455, .185)) for h in (-.045, .02)]), "main_rotor", "dark", 0.008)
    v.cyl(f"pitch_link_{i}", q(.25, .13, 3.78 - U), q(.42, .145, -.02), 0.024, "main_rotor", "steel", 8)
    ch, tip, root = RO["chord"], RO["radius"], RO["root"]
    foil = lambda R_, w, h, back=0.0: [q(R_, x * w - back, y * h) for x, y in ((.5, 0), (.40, .55), (.15, 1), (-.2, .72), (-.5, .06), (-.5, -.06), (-.2, -.45), (.15, -.6), (.40, -.42))]     # noqa: E731
    v.part(f"blade_cuff_{i}", v.loft([foil(root, .15, .05), foil(.95, .17, .045), foil(1.35, ch, .032)]), f"blade_{i + 1}", "dark", 0, 45)
    v.part(f"blade_m_{i}", v.loft([foil(1.35, ch, .032), foil(tip - .42, ch, .030), foil(tip, ch * .55, .016, .17)]), f"blade_{i + 1}", "dark", 0, 45)
v.cyl("rotor_blur", (0, U, 0), (0, U + 0.01, 0), RO["radius"], "main_rotor_blur", "blur", 64)

# ---------------------------------------------------------------- nose sensor and gun
f, u, _ = SEN["at"]
R = SEN["radius"]
v.box("sensor_mount", (f - 0.31, u, 0), (0.12, 0.20, 0.20), colour="dark", bevel=0.02)
ball = [(math.sqrt(max(0, R * R - x * x)), x) for x in [-R + (R + .17) * i / 12 for i in range(13)]] + [(.150, .17), (.146, .163), (0, .163)]            # flat face in front for the lenses
v.turned("sensor_ball", (f, u, 0), ball, (1, 0, 0), "sensor_pitch", "dark", 28)
for i, (l, z, r_) in enumerate(((.062, .012, .070), (-.075, .045, .046), (-.055, -.066, .036))):
    v.cyl(f"sensor_bezel_{i}", (f + .15, u + z, l), (f + .180, u + z, l), r_, "sensor_pitch", "dark", 24, bevel=0.004)
    v.cyl(f"sensor_lens_{i}", (f + .15, u + z, l), (f + .182, u + z, l), r_ * .80, "sensor_pitch", "lens", 24)
g = GUN["pitchUp"]
v.turned("gun_ring", (gy[0], 0.90, 0), [(0, -.105), (.20, -.105), (.255, -.075), (.265, .03), (0, .03)], (0, 1, 0), "gun_yaw", "dark", 32)
for q in (1, -1):
    v.part(f"gun_fork_{q}", v.hull([(gy[0] + a, b, q * l) for a, b in ((-.15, .82), (.15, .82), (.075, g - .07), (-.075, g - .07), (.09, g), (-.09, g)) for l in (.098, .150)]), "gun_yaw", "dark", 0.012)
    v.cyl(f"gun_trunnion_{q}", (gy[0], g, q * .09), (gy[0], g, q * .172), 0.050, "gun_yaw", "steel", 18, bevel=0.006)
v.box("gun_receiver", (gy[0] + 0.09, g, 0), (0.58, 0.17, 0.20), "gun_pitch", "dark", 0.02)
v.box("gun_feed", (gy[0] + 0.24, g + 0.10, 0), (0.18, 0.05, 0.14), "gun_pitch", "steel", 0.015)
v.cyl("gun_sleeve", (gy[0] + .36, g, 0), (gy[0] + .62, g, 0), 0.055, "gun_pitch", "dark", 20)
v.cyl("gun_barrel_m", (gy[0] + .36, g, 0), (GUN["muzzle"] - .14, g, 0), 0.030, "gun_barrel", "steel", 18)
v.turned("gun_brake", (GUN["muzzle"] - .16, g, 0), [(.030, 0), (.048, .01), (.048, .15), (.022, .16), (.022, .02)], (1, 0, 0), "gun_barrel", "dark", 20)

# ---------------------------------------------------------------- wings and rocket pods
for k, s in SIDES.items():
    sec = lambda l, f0, f1, t: [(f0 + (f1 - f0) * x, WI["up"] + y * t, s * l) for x, y in ((0, 0), (.08, .7), (.35, 1), (1, .12), (1, -.12), (.35, -.8), (.08, -.6))]   # noqa: E731
    wing = v.loft([sec(.50, .60, -.58, .10), sec(WI["span"] - .04, .42, -.42, .07), sec(WI["span"], .36, -.38, .045)])
    SKINS[f"wing_{k}"] = exterior.Skin(v, wing)
    v.part(f"wing_{k}", wing, smooth=30)
    v.cyl(f"nav_{k}", (0.20, WI["up"], s * WI["span"]), (0.32, WI["up"], s * WI["span"]), 0.028, colour="red" if s > 0 else "green", segs=12)
hexes = [(0, 0)] + [(math.cos(math.radians(60 * i)), math.sin(math.radians(60 * i))) for i in range(6)]
for n, l in PODS.items():
    b, (f0, f1), pu, pr = f"pod_{n}", WI["podFwd"], WI["podUp"], WI["podRadius"]
    v.part(f"pylon_{n}", v.hull([(f, u, l + q * w) for f, u, w in ((.34, 2.03, .045), (-.36, 2.03, .045), (.44, 1.70, .035), (-.40, 1.70, .035)) for q in (1, -1)]), b, "paint", 0.012)
    v.turned(f"pod_body_{n}", (0, pu, l), [(0, f0), (pr * .82, f0), (pr, f0 + .08), (pr, f1 - .05), (pr * .95, f1), (0, f1)], (1, 0, 0), b, "paint", 32)
    for i, (x, y) in enumerate(hexes):
        v.cyl(f"tube_{n}_{i}", (f1 - .01, pu + y * pr * .60, l + x * pr * .60), (f1 + .004, pu + y * pr * .60, l + x * pr * .60), pr * .23, b, "rubber", 14)
    v.ring(f"pod_band_{n}", (0.25, pu, l), pr + .002, 0.012, "fwd", b, "dark", 28, 6)

# ---------------------------------------------------------------- landing gear


def tyre(name, c, bone, rad, w, s=1):
    h = w / 2
    v.lathe(f"{name}_tyre", c, [(rad * .60, -h * .8), (rad * .86, -h), (rad * .97, -h * .72), (rad, -h * .35), (rad, h * .35), (rad * .97, h * .72), (rad * .86, h), (rad * .60, h * .8)], bone, "rubber", 32, s, closed=True)
    v.lathe(f"{name}_rim", c, [(0, h * .45), (rad * .22, h * .45), (rad * .30, h * .15), (rad * .52, h * .30), (rad * .62, h * .78), (rad * .62, -h * .78), (rad * .3, -h * .5), (0, -h * .5)], bone, "steel", 24, s)


for k, s in SIDES.items():
    pv, wh = gm["pivot"], gm["wheel"]
    L = lambda f, u, l: (f, u, s * l)                                                    # noqa: E731
    v.part(f"gear_arm_{k}", v.hull([L(f, u, l) for f, u, l in ((pv[0] + .08, pv[1] + .06, pv[2] - .02), (pv[0] + .05, pv[1] - .08, pv[2] - .02), (pv[0] + .08, pv[1] + .06, pv[2] + .21), (pv[0] + .05, pv[1] - .08, pv[2] + .21), (pv[0] - .02, pv[1] + .09, pv[2] + .21), (pv[0] - .02, pv[1] + .09, pv[2] - .02),
                                                              (wh[0] + .06, wh[1] + .06, .87), (wh[0] + .04, wh[1] - .055, .87), (wh[0] - .06, wh[1] + .05, .92), (wh[0] - .05, wh[1] - .05, .92))]), f"gear_{k}", "dark", 0.02)
    v.cyl(f"gear_pin_{k}", L(pv[0], pv[1], pv[2] - .10), L(pv[0], pv[1], pv[2] + .235), 0.050, f"gear_{k}", "steel", 16)
    v.cyl(f"gear_knuckle_{k}", L(wh[0], wh[1], .83), L(wh[0], wh[1], .955), 0.080, f"gear_{k}", "steel", 20, bevel=0.008)
    v.cyl(f"gear_axle_{k}", L(wh[0], wh[1], .86), L(wh[0], wh[1], wh[2]), 0.045, f"gear_{k}", "steel", 14)
    top, bot = (1.55, 1.62, .60), (1.66, 0.56, .84)
    mid = lambda t: L(*(a + (b - a) * t for a, b in zip(top, bot)))                      # noqa: E731
    v.cyl(f"strut_m_{k}", mid(0), mid(.62), 0.055, f"strut_{k}", "paint", 18)
    v.cyl(f"strut_collar_{k}", mid(.57), mid(.63), 0.065, f"strut_{k}", "dark", 18)
    v.cyl(f"piston_m_{k}", mid(.35), mid(1), 0.034, f"piston_{k}", "lamp", 16)
    tyre(f"wheel_{k}", L(*wh), f"wheel_{k}", wh[1], gm["width"], s)
    v.part(f"strut_foot_{k}", v.hull([L(f, u, l) for f, u, l in ((1.86, 1.30, .64), (1.24, 1.30, .64), (1.72, 1.82, .63), (1.38, 1.82, .63), (1.66, 1.44, .70), (1.44, 1.44, .70), (1.62, 1.72, .69), (1.48, 1.72, .69))]), bevel=0.02)
pv, wh = gt["pivot"], gt["wheel"]
for q in (1, -1):
    v.pipe(f"tail_leg_{q}", [(pv[0], pv[1] + .04, q * .13), (-6.22, 0.66, q * .035)], 0.042, "gear_tail", "dark", 12)
    v.part(f"tail_fork_{q}", v.hull([(f, u, q * l) for f, u in ((-6.17, .60), (-6.30, .60), (wh[0] + .04, wh[1] - .03), (wh[0] - .04, wh[1] - .03)) for l in (.085, .110)]), "caster_tail", "dark", 0.006)
v.cyl("tail_swivel", (-6.22, .55, 0), (-6.22, .76, 0), 0.065, "gear_tail", "steel", 16)
v.box("tail_yoke", (-6.235, .595, 0), (0.15, 0.05, 0.22), "caster_tail", "dark", 0.01)
v.cyl("tail_axle", (*wh[:2], -.11), (*wh[:2], .11), 0.02, "caster_tail", "steel", 12)
tyre("wheel_tail", wh, "wheel_tail", wh[1], gt["width"])
for n, p in STEPS.items():                                                               # footholds up the left side
    if n != "pilot_1":                                                                   # that one is the wheel
        v.pipe(f"step_m_{n}", [(p[0] - .11, p[1] + .16, .56), (p[0] - .11, p[1], p[2]), (p[0] + .11, p[1], p[2]), (p[0] + .11, p[1] + .16, .56)] if n != "gunner_1" else
               [(p[0] - .11, .98, .42), (p[0] - .11, p[1], p[2] - .1), (p[0] + .11, p[1], p[2] - .1), (p[0] + .11, .98, .42)], 0.020, colour="dark", segs=8)
v.turned("landing_lamp", (2.55, .888, 0), [(.077, .01), (.077, -.022), (.060, -.032), (.034, -.038), (0, -.040)], (0, 1, 0), colour="lens", segs=24)
v.cyl("landing_bulb", (2.55, .88, 0), (2.55, .846, 0), .024, colour="lamp", segs=14)
v.box("aerial_top", (-2.35, 3.05, 0), (0.22, 0.26, 0.025), top=(.6, 1), bevel=0.006)
v.box("aerial_low", (-1.70, 0.86, 0), (0.24, 0.26, 0.025), top=(1.5, 1), bevel=0.006)

# ---------------------------------------------------------------- surface detail
exterior.build(v, SimpleNamespace(skins=SKINS, SIDES=SIDES, G=G, P=P, hw=hw, SPEC=SPEC, TR=TR, GUN=GUN, WI=WI, SEN=SEN, RO=RO, BLADES=BLADES, PODS=PODS, fin_face=fin_face))

# ---------------------------------------------------------------- output
v.mats["body"].use_backface_culling = True                                                # closed parts: no back faces to draw
v.assemble()
tris, bounds = v.triangles(), v.bounds()
deg = lambda b, axis, lo, hi, kind: {"bone": b, "axis": axis, "minDeg": lo, "maxDeg": hi, "kind": kind}            # noqa: E731
arm = Vector(gm["wheel"]) - Vector(gm["pivot"])
swing = lambda dz, a: math.degrees(dz / a)                                               # noqa: E731
box = lambda q: {**q, "centre": VL.gltf(q["centre"]), "size": [q["size"][2], q["size"][1], q["size"][0]]}            # noqa: E731


def pose(n):
    """The checked sitting pose: joint angles, and where hands and feet go (glTF axes)."""
    p = SPEC["seating"][n]
    hand = lambda k, node: {"node": f"{node}_{n}", "fingers": VL.gltf(p["hands"][k]["fingers"]), "thumb": VL.gltf(p["hands"][k]["thumb"]), "curlDeg": p["hands"][k]["curl"]}      # noqa: E731
    return {"pelvisDeg": p["pelvis"], "spineDeg": p["spine"], "shouldersFwdDeg": p["shoulders_fwd"], "handR": hand("r", "hand_stick"), "handL": hand("l", "hand_left"),
            **{f"foot{k.upper()}": {"node": f"foot_{n}_{k}", "toesUpDeg": p["legs"][k]["toes_up"]} for k in ("r", "l")}}


manifest = {
    "manifestVersion": 1, "id": SPEC["id"], "type": "vehicle", "version": SPEC["version"], "vehicleClass": SPEC["vehicleClass"],
    "skeleton": {"root": "root", "boneCount": len(v.bones)},
    "nodes": sorted(n for n in v.bones if n.startswith(("seat_", "entry_", "handle_", "step_", "light_", "socket_", "eye_", "hand_", "foot_"))),
    "vehicle": {
        "body": "body", "bounds": bounds, "wheels": wheels, "links": links,
        "gear": {"bump": GE["bump"], "droop": GE["droop"]},
        "rotors": [{"bone": "main_rotor", "axis": [0, 1, 0], "rpm": RO["rpm"], "radius": RO["radius"], "blades": [f"blade_{i + 1}" for i in range(RO["blades"])], "blur": "main_rotor_blur",
                    "tilt": "rotor_tilt", "tiltDeg": RO["tiltDeg"], "droopDeg": RO["droopDeg"], "coneDeg": RO["coneDeg"]},
                   {"bone": "tail_rotor", "axis": [1, 0, 0], "rpm": TR["rpm"], "radius": TR["radius"], "blades": ["tail_rotor_blades"], "blur": "tail_rotor_blur"}],
        "joints": [deg("gun_yaw", [0, 1, 0], *GUN["yawDeg"], "turret"), deg("gun_pitch", [1, 0, 0], *GUN["pitchDeg"], "gun"),
                   deg("sensor_yaw", [0, 1, 0], *SEN["yawDeg"], "sensor"), deg("sensor_pitch", [1, 0, 0], *SEN["pitchDeg"], "sensor"),
                   deg("canopy_gunner", [0, 0, 1], 0, 78, "door"), deg("canopy_pilot", [0, 0, 1], 0, 78, "door"),
                   *(deg(f"gear_{k}", [1, 0, 0], round(-swing(GE["droop"], a), 1), round(swing(GE["bump"], a), 1), "gear") for k, a in (("l", -arm.x), ("r", -arm.x), ("tail", gt["pivot"][0] - gt["wheel"][0]))), deg("caster_tail", [0, 1, 0], -180, 180, "caster")],
        "seats": [{"name": n, "node": f"seat_{n}", "door": f"canopy_{n}", "entry": f"entry_{n}", "eye": f"eye_{n}", "controls": n == SPEC["controls"], "pose": pose(n)} for n in SPEC["seats"]],
        "collision": [box(q) for q in SPEC["collision"]], "tuning": SPEC["tuning"]},
    "triangles": tris}
(v.source / "manifest_base.json").write_text(json.dumps(manifest, indent=2) + "\n")
v.save()
bpy.ops.export_scene.gltf(filepath=str(v.source / f"{SPEC['name']}_raw.glb"), export_format="GLB", export_yup=True, export_animations=False, export_def_bones=False, export_influence_nb=4)
print(f"[{SPEC['name']}] tris {tris} bones {len(v.bones)} parts {len(v.parts)} bounds {bounds}", flush=True)
