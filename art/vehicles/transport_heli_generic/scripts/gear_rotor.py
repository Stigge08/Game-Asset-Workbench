"""Rotors and landing gear of the transport helicopter. The two rotors are alike, turn opposite ways and share one timing, so their blades pass between each other."""
import math

from mathutils import Vector

import vehicle_lib as VL

SIDES = (("l", 1), ("r", -1))


def rig(v, SPEC):
    RO, GE = SPEC["rotor"], SPEC["gear"]
    for r in SPEC["rotors"]:
        n, (f, U) = r["name"], r["at"]
        v.bone(f"{n}_tilt", (f, U - .10, 0))
        v.bone(n, (f, U, 0), f"{n}_tilt")
        for i in range(RO["blades"]):
            a = math.radians(r["phaseDeg"] + 360 / RO["blades"] * i)
            d = (math.cos(a), 0, math.sin(a))
            v.bone(f"{n}_blade_{i + 1}", (f + d[0] * RO["root"], U, d[2] * RO["root"]), n, axis=d)
        v.bone(f"{n}_blur", (f, U, 0), f"{n}_tilt")
    wheels, m, n = [], GE["main"], GE["nose"]
    for k, s in SIDES:
        v.bone(f"gear_{k}", (*m["pivot"], s * m["at"][1]))
        v.bone(f"wheel_{k}", (m["at"][0], m["radius"], s * m["at"][1]), f"gear_{k}")
        wheels.append({"name": k, "wheel": f"wheel_{k}", "arm": f"gear_{k}", "centre": VL.gltf((m["at"][0], m["radius"], s * m["at"][1])), "radius": m["radius"], "width": m["width"]})
    v.bone("gear_nose", (n["at"][0], 1.0, 0))
    v.bone("caster_nose", (n["at"][0] + .06, .62, 0), "gear_nose")
    v.bone("wheel_nose", (n["at"][0], n["radius"], 0), "caster_nose")
    wheels.append({"name": "nose", "wheel": "wheel_nose", "arm": "gear_nose", "caster": "caster_nose", "centre": VL.gltf((n["at"][0], n["radius"], 0)), "radius": n["radius"], "width": n["width"]})
    return wheels


def tyre(v, name, c, bone, rad, w, s=1):
    h = w / 2
    v.lathe(f"{name}_tyre", c, [(rad * .56, -h * .8), (rad * .84, -h), (rad * .96, -h * .74), (rad, -h * .35), (rad, h * .35), (rad * .96, h * .74), (rad * .84, h), (rad * .56, h * .8)], bone, "rubber", 32, s, closed=True)
    v.lathe(f"{name}_rim", c, [(0, h * .55), (rad * .20, h * .55), (rad * .28, h * .15), (rad * .48, h * .30), (rad * .58, h * .80), (rad * .58, -h * .80), (rad * .3, -h * .5), (0, -h * .5)], bone, "steel", 24, s)


def rotor(v, r, RO):
    n, (f, U), spin = r["name"], r["at"], r["spin"]
    v.turned(f"{n}_fairing", (f, U - .95, 0), [(0, 0), (.46, 0), (.40, .18), (.27, .36), (0, .36)], (0, 1, 0), colour="paint", segs=28)
    v.cyl(f"{n}_mast", (f, U - .80, 0), (f, U - .10, 0), .15, f"{n}_tilt", "steel", 24)
    v.turned(f"{n}_swashplate", (f, U - .57, 0), [(.15, 0), (.34, 0), (.36, .05), (.34, .10), (.15, .10)], (0, 1, 0), n, "dark", 28)
    v.turned(f"{n}_hub", (f, U, 0), [(0, -.17), (.26, -.17), (.33, -.09), (.33, .08), (.22, .16), (0, .19)], (0, 1, 0), n, "dark", 28)
    for i in range(RO["blades"]):
        a = math.radians(r["phaseDeg"] + 360 / RO["blades"] * i)
        d, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a))) * spin          # t is the way the blade moves
        q = lambda R_, w, h: tuple(d * R_ + t * w + Vector((f, U + h, 0)))                   # noqa: E731
        v.part(f"{n}_arm_{i}", v.hull([q(R_, w, h) for R_ in (.12, RO["root"] + .08) for w in (-.085, .085) for h in (-.055, .055)]), n, "dark", .012)
        v.part(f"{n}_grip_{i}", v.hull([q(R_, w, h) for R_ in (.44, .92) for w in (-.115, .115) for h in (-.08, .08)]), n, "dark", .02)
        v.part(f"{n}_horn_{i}", v.hull([q(R_, w, h) for R_, w in ((.46, .10), (.64, .10), (.50, .22), (.58, .22)) for h in (-.05, .025)]), n, "dark", .008)
        v.cyl(f"{n}_link_{i}", q(.30, .15, -.51), q(.54, .175, -.02), .026, n, "steel", 8)
        ch, tip, root = RO["chord"], RO["radius"], RO["root"]
        foil = lambda R_, w, h, back=0.0: [q(R_, x * w - back, y * h) for x, y in ((.5, 0), (.40, .55), (.15, 1), (-.2, .72), (-.5, .06), (-.5, -.06), (-.2, -.45), (.15, -.6), (.40, -.42))]     # noqa: E731
        v.part(f"{n}_cuff_{i}", v.loft([foil(root, .17, .055), foil(1.15, .19, .05), foil(1.65, ch, .034)]), f"{n}_blade_{i + 1}", "dark", 0, 45)
        v.part(f"{n}_blade_{i}", v.loft([foil(1.65, ch, .034), foil(tip - .50, ch, .032), foil(tip, ch * .55, .018, .18)]), f"{n}_blade_{i + 1}", "dark", 0, 45)
    v.cyl(f"{n}_disc", (f, U, 0), (f, U + .01, 0), RO["radius"], f"{n}_blur", "blur", 64)


def build(v, SPEC):
    GE = SPEC["gear"]
    for r in SPEC["rotors"]:
        rotor(v, r, SPEC["rotor"])
    # main gear: a trailing arm out of the sponson, wheel half inside it
    m, n = GE["main"], GE["nose"]
    for k, s in SIDES:
        at, pv, l = m["at"], m["pivot"], m["at"][1]
        P = lambda f, u, x, s=s: (f, u, s * x)                                              # noqa: E731
        i0 = l + m["width"] / 2 + .035
        v.part(f"gear_arm_{k}", v.hull([P(f, u, x) for x in (i0, i0 + .07) for f, u in ((pv[0] + .07, pv[1] + .06), (pv[0] + .07, pv[1] - .07), (pv[0] - .02, pv[1] + .08), (at[0] + .07, m["radius"] - .06), (at[0] - .06, m["radius"] - .05), (at[0] - .06, m["radius"] + .06))]), f"gear_{k}", "dark", .015)
        v.cyl(f"gear_pin_{k}", P(*pv, l - .18), P(*pv, i0 + .09), .045, f"gear_{k}", "steel", 16)
        v.cyl(f"gear_axle_{k}", P(at[0], m["radius"], l - .08), P(at[0], m["radius"], i0 + .085), .038, f"gear_{k}", "steel", 14)
        tyre(v, f"wheel_{k}", P(at[0], m["radius"], l), f"wheel_{k}", m["radius"], m["width"], s)
    f = n["at"][0]
    v.cyl("nose_leg", (f + .06, .60, 0), (f + .06, 1.0, 0), .055, "gear_nose", "paint", 18)
    v.cyl("nose_piston", (f + .06, .52, 0), (f + .06, .66, 0), .036, "caster_nose", "lamp", 16)
    v.box("nose_yoke", (f + .05, .60, 0), (.14, .05, .27), "caster_nose", "dark", .01)
    for q in (1, -1):
        v.part(f"nose_fork_{q}", v.hull([(a, u, q * x) for a, u in ((f + .11, .61), (f + .01, .61), (f + .04, n["radius"] - .04), (f - .04, n["radius"] - .04)) for x in (.108, .136)]), "caster_nose", "dark", .006)
    v.cyl("nose_axle", (f, n["radius"], -.145), (f, n["radius"], .145), .024, "caster_nose", "steel", 12)
    tyre(v, "wheel_nose", (f, n["radius"], 0), "wheel_nose", n["radius"], n["width"])
