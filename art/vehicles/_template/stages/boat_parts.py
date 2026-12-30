"""Parts shared by the boats: water jets, cleats, whip aerials, smoke tubes, a lifebuoy, a rope coil and a searchlight.

Vehicle space (fwd, up, left). A boat's zero height is set by the vehicle; nothing here assumes a waterline.
"""
import math

JET = {"yawDeg": 25, "bucketDeg": 70}                                                      # nozzle to each side; the scoop over the outlet for going astern


def jet_rig(v, k, at):
    """Bones for one jet: the nozzle turns about +Y to steer, the scoop swings down about +X to go astern. at = centre of the outlet's root."""
    f, u, l = at
    v.bone(f"jet_{k}", (f, u, l))
    v.bone(f"jet_{k}_bucket", (f - 0.10, u, l), f"jet_{k}")
    v.bone(f"socket_jet_{k}", (f - 0.42, u, l), f"jet_{k}")


def jet(v, k, at, r=0.20, tunnel=0.55):
    """Housing fixed to the stern, nozzle and scoop. r = radius of the outlet; tunnel = how far the housing reaches forward into the hull."""
    f, u, l = at
    J, B = f"jet_{k}", f"jet_{k}_bucket"
    v.turned(f"{J}_housing", (f + tunnel, u, l), [(0, 0), (r * 1.55, 0), (r * 1.55, tunnel - 0.17), (r * 1.42, tunnel - 0.12), (r * 1.26, tunnel - 0.05), (r * 1.20, tunnel - 0.05), (r * 1.18, tunnel - 0.14), (0, tunnel - 0.14)], (-1, 0, 0), colour="paint", segs=28)
    v.turned(f"{J}_flange", (f + 0.20, u, l), [(r * 1.50, 0), (r * 1.78, 0), (r * 1.78, 0.035), (r * 1.50, 0.035)], (-1, 0, 0), colour="steel", segs=28, closed=True)
    v.bolts(f"{J}_flange_bolts", [((f + 0.165, u + r * 1.66 * math.cos(a), l + r * 1.66 * math.sin(a)), (-1, 0, 0)) for a in (math.tau * i / 12 for i in range(12))], 0.011, 0.009, colour="dark")
    v.turned(f"{J}_nozzle", (f + 0.03, u, l), [(r * 1.00, 0), (r * 1.10, 0.03), (r * 1.13, 0.10), (r * 1.08, 0.18), (r, 0.36), (r * 0.90, 0.36), (r * 0.96, 0.12), (r * 0.94, 0)], (-1, 0, 0), J, "steel", 28, closed=True)
    v.turned(f"{J}_throat", (f - 0.10, u, l), [(0, 0), (r * 0.985, 0)], (-1, 0, 0), J, "dark", 28)
    for i in range(5):                                                                     # guide vanes inside the outlet
        a = math.tau * i / 5
        v.box(f"{J}_vane_{i}", (f - 0.19, u + r * 0.46 * math.cos(a), l + r * 0.46 * math.sin(a)), (0.16, r * 0.90, 0.010), J, "dark", 0, (math.degrees(a), 0, 0))
    for s in (1, -1):
        v.cyl(f"{J}_pin_{s}", (f - 0.10, u, l + s * r * 1.00), (f - 0.10, u, l + s * r * 1.42), 0.026, J, "steel", 12)
        v.part(f"{J}_bucket_arm_{s}", v.hull([(f - 0.10 + a, u + b, l + s * w) for w in (r * 1.24, r * 1.33) for a, b in ((0.03, 0.02), (0.02, -0.035), (-0.05, -0.035), *[(-r * 1.90 * math.cos(math.radians(q)), r * 1.90 * math.sin(math.radians(q))) for q in (44, 58, 72, 86)])]), B, "steel", 0.004)
    # the scoop rests above the outlet and swings down behind it
    arc = lambda q, e: (-0.10 - (r * 1.87 + e) * math.cos(math.radians(q)), (r * 1.87 + e) * math.sin(math.radians(q)))      # noqa: E731
    prof, outer = ([arc(q, e) for q in (38, 49, 60, 71, 81, 91)] for e in (0, 0.020))
    v.part(f"{J}_bucket", v.prism([*prof, *reversed(outer)], lambda a, b: (f + a, u + b, l - r * 1.30), lambda a, b: (f + a, u + b, l + r * 1.30)), B, "steel", 0.004)
    v.pipe(f"{J}_ram", [(f + 0.30, u + r * 1.30, l), (f + 0.02, u + r * 1.30, l)], 0.018, colour="dark", segs=8)


def cleat(v, name, at, along=(1, 0, 0), size=1.0, bone="body"):
    """Two-horned mooring cleat on a deck. along = direction of the horns in plan."""
    f, u, l = at
    n = math.hypot(along[0], along[2])
    a, b = along[0] / n, along[2] / n
    p = lambda x, h: (f + a * x * size, u + h * size, l + b * x * size)                       # noqa: E731
    v.part(f"{name}_foot", v.hull([(f + a * x * size + -b * y * size, u + h * size, l + b * x * size + a * y * size) for h, k in ((0, 1), (0.014, 0.9)) for x in (-0.085 * k, 0.085 * k) for y in (-0.032 * k, 0.032 * k)]), bone, "steel", 0.003)
    for x in (-0.04, 0.04):
        v.cyl(f"{name}_leg_{x}", p(x, 0.01), p(x * 0.9, 0.068), 0.015 * size, bone, "steel", 10)
    v.pipe(f"{name}_horn", [p(-0.135, 0.082), p(-0.09, 0.072), p(0.09, 0.072), p(0.135, 0.082)], 0.0165 * size, bone, "steel", 9)


def aerial_rig(v, i, at, height=1.9, parent="body"):
    """Five bones up a whip. Returns the heights of its joints."""
    f, u, l = at
    hs = [u] + [u + 0.16 + (height - 0.16) * q / 5 for q in range(1, 5)] + [u + height]
    for q in range(5):
        v.bone(f"antenna_{i}" + (f"_{q + 1}" if q else ""), (f, hs[q], l), parent if q == 0 else f"antenna_{i}" + (f"_{q}" if q > 1 else ""))
    return hs


def aerial(v, i, at, hs):
    """Whip on a sprung base; hs comes from aerial_rig."""
    f, u, l = at
    v.turned(f"aerial_base_{i}", (f, u - 0.045, l), [(0, .07), (.030, .07), (.046, .045), (.060, .02), (.060, 0), (0, 0)], (0, 1, 0), colour="dark", segs=18)
    v.cyl(f"aerial_spring_{i}", (f, u + .02, l), (f, u + .15, l), .022, f"antenna_{i}", "dark", 12)
    for q in range(5):
        v.cyl(f"aerial_{i}{q}", (f, hs[q] if q else u + .02, l), (f, hs[q + 1], l), .0115 - .0016 * q, f"antenna_{i}" + (f"_{q + 1}" if q else ""), "dark", 7, r2=.0099 - .0016 * q)
    v.cyl(f"aerial_tip_{i}", (f, hs[-1] - .012, l), (f, hs[-1] + .012, l), .009, f"antenna_{i}_5", "dark", 8)


def aerial_sway(i):
    """The whip's two entries for `secondary` in the manifest."""
    b = [f"antenna_{i}" + (f"_{q}" if q > 1 else "") for q in range(1, 6)]
    return [{"bones": b, "weights": [0.10, 0.16, 0.22, 0.26, 0.26], "kind": "whip", "hz": 1.4, "damping": 0.07, "leverM": 1.0, "maxDeg": 50},
            {"bones": b, "weights": [0.5, 0.35, -0.35, -0.75, -0.75], "kind": "whip", "hz": 5.0, "damping": 0.06, "leverM": 0.45, "maxDeg": 12}]


def smoke_tubes(v, name, at, side, n=4, bone="body", yaw0=18, step=15, pitch=.42):
    """A row of smoke dischargers going aft from `at`, each turned further outwards."""
    f, u, l = at
    v.part(f"{name}_base", v.hull([(f + a, u + b, l + side * c) for a in (.07, -.115 * n + .03) for b, c in ((-.05, -.03), (.03, -.03), (-.05, .035), (.01, .035))]), bone, "paint", .005)
    for i in range(n):
        y = math.radians(yaw0 + step * i)
        d, p = (math.cos(y), pitch, side * math.sin(y)), (f - .115 * i, u + .02, l + side * .012)
        v.turned(f"{name}_tube_{i}", p, [(0, 0), (.034, 0), (.034, .165), (.039, .165), (.039, .195), (.029, .195), (.029, .09), (0, .09)], d, bone, "dark", 14)


def lifebuoy(v, name, at, facing, bone="body", colour="buoy", R=0.29, r=0.062):
    """Ring on a wall; facing is 'fwd' or 'left' (the axis through its hole)."""
    v.ring(name, at, R, r, facing, bone, colour, 28, 10)
    f, u, l = at
    for i in range(4):                                                                     # the bands that hold the grab line
        a = math.tau * (i + .5) / 4
        s, c = math.sin(a), math.cos(a)
        d = (0, s, c) if facing == "fwd" else (s, c, 0)
        t = (0, c, -s) if facing == "fwd" else (c, -s, 0)
        mid = tuple(p + q * R for p, q in zip(at, d))
        v.cyl(f"{name}_band_{i}", tuple(p - q * .028 for p, q in zip(mid, t)), tuple(p + q * .028 for p, q in zip(mid, t)), r + .004, bone, "webbing", 12)


def rope_coil(v, name, at, R=0.17, turns=4, r=0.014, bone="body"):
    """Mooring line coiled flat on a deck."""
    pts = []
    for i in range(turns * 14 + 1):
        a, q = math.tau * i / 14, R * (1 - 0.13 * i / 14)
        pts.append((at[0] + q * math.cos(a), at[1] + r + 0.004 * math.sin(a * 3), at[2] + q * math.sin(a)))
    v.pipe(name, pts, r, bone, "webbing", 6)
    v.pipe(f"{name}_top", [(at[0] + R * .92 * math.cos(a), at[1] + r * 2.7, at[2] + R * .92 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], r, bone, "webbing", 6, closed=True)


def searchlight(v, name, at, bone="body", r=0.095):
    """Lamp on a fork; at = its centre, facing forward."""
    f, u, l = at
    v.turned(f"{name}_shell", (f - .07, u, l), [(0, 0), (r * .6, .008), (r * .95, .05), (r, .15), (r * 1.06, .15), (r * 1.06, .175), (r * .92, .175), (r * .92, .15), (r * .5, .06), (0, .05)], (1, 0, 0), bone, "dark", 20)
    v.turned(f"{name}_lens", (f + .075, u, l), [(r * .92, 0), (r * .5, .012), (0, .016)], (1, 0, 0), bone, "lamp", 20)
    for s in (1, -1):
        v.box(f"{name}_fork_{s}", (f, u - r * .62, l + s * r * 1.16), (.034, r * 1.3, .008), bone, "dark", .002)
    v.box(f"{name}_fork_base", (f, u - r * 1.27, l), (.05, .010, r * 2.4), bone, "dark", .002)
    v.cyl(f"{name}_post", (f, u - r * 1.65, l), (f, u - r * 1.25, l), .020, bone, "dark", 12)
