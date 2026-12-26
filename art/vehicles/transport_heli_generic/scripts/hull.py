"""Hull of the transport helicopter: a rounded shell with the hold and the cockpit cut out of it, glass, ramp, tail and engines."""
import math

import bmesh
from vehicle_lib import rounded

SIDES = (("l", 1), ("r", -1))
N = 36
# fwd, half width, underside, top, roundness: nose to tail. Squarer over the hold, whose corners must stay inside the skin.
OUTER = [(5.27, .16, 1.10, 1.34, .85), (5.22, .34, .97, 1.46, .72), (5.08, .62, .81, 1.64, .58), (4.78, .92, .62, 1.92), (4.25, 1.16, .50, 2.32), (3.62, 1.33, .44, 2.76, .42), (2.80, 1.43, .42, 2.97, .33), (2.20, 1.45, .42, 3.02, .29),
         (-2.80, 1.45, .42, 3.02, .29), (-3.70, 1.43, 1.34, 3.06, .31), (-4.80, 1.36, 2.50, 3.16, .38), (-5.80, .84, 2.62, 3.32), (-7.30, .46, 2.80, 3.36), (-9.00, .27, 2.98, 3.37), (-9.75, .15, 3.08, 3.34)]
COCKPIT = [(5.14, .28, 1.00, 1.42, .75), (5.00, .56, .87, 1.58, .58), (4.74, .86, .69, 1.85), (4.23, 1.10, .57, 2.25), (3.61, 1.27, .51, 2.67), (2.60, 1.37, .50, 2.84)]



def dense(stations, parts):
    """More stations along the length, on a smooth curve through the given ones that never bulges past them. parts(front, back) counts the pieces."""
    S = [(*s, .46)[:5] for s in stations]

    def slope(i, c):
        if i in (0, len(S) - 1):
            j = min(i, len(S) - 2)
            return (S[j + 1][c] - S[j][c]) / (S[j + 1][0] - S[j][0])
        a, b = ((S[j + 1][c] - S[j][c]) / (S[j + 1][0] - S[j][0]) for j in (i - 1, i))
        return 0 if a * b <= 0 else 2 * a * b / (a + b)
    out = [S[0]]
    for i in range(len(S) - 1):
        A, B, n = S[i], S[i + 1], parts(S[i][0], S[i + 1][0])
        d = B[0] - A[0]
        for k in range(1, n + 1):
            t = k / n
            out.append((A[0] + d * t, *((2 * t ** 3 - 3 * t * t + 1) * A[c] + (t ** 3 - 2 * t * t + t) * d * slope(i, c) + (3 * t * t - 2 * t ** 3) * B[c] + (t ** 3 - t * t) * d * slope(i + 1, c) for c in range(1, 5))))
    return out


def ring(f, w, u0, u1, e=.46):
    """A rounded box section: e near 0 is square, 1 is round."""
    c, h = (u0 + u1) / 2, (u1 - u0) / 2
    out = []
    for i in range(N):
        a = 2 * math.pi * (i + .5) / N
        x, y = math.cos(a), math.sin(a)
        out.append((f, c + h * math.copysign(abs(y) ** e, y), w * math.copysign(abs(x) ** e, x)))
    return out


SKIN = dense(OUTER, lambda a, b: 1 if a > 5.1 else 3 if a > 2.3 else 2 if a < -4.7 else 1)


def depth(f, u, l):
    """1 on the outer skin, less inside it."""
    i = next((i for i in range(len(SKIN) - 2) if SKIN[i + 1][0] <= f), len(SKIN) - 2)
    A, B = SKIN[i], SKIN[i + 1]
    t = min(1, max(0, (A[0] - f) / (A[0] - B[0])))
    w, u0, u1, e = (A[c] + (B[c] - A[c]) * t for c in range(1, 5))
    return ((abs(l) / w) ** (2 / e) + (abs(u - (u0 + u1) / 2) / ((u1 - u0) / 2)) ** (2 / e)) ** (e / 2)


def on_nose(u, l, out=0.0):
    """The point of the nose or windscreen at this height and side, moved forward by out."""
    a, b = 2.6, 5.27
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if depth(m, u, l) < 1 else (a, m)
    return (a + out, u, l)


def pane(v, name, o):
    """One thin sheet of glass on the skin, dark from outside and clear from inside, out of the piece the window's cutter took."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(depth(-x.co.y, x.co.z, x.co.x) for x in f.verts) < .978], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    n = len(o.data.polygons)
    assert n, name
    p = v.part(name, o, colour="glass", bevel=0)
    bm = bmesh.new()
    bm.from_mesh(p.data)
    for f in bm.faces:
        m = f.calc_center_median()
        if f.normal.dot((m.x, m.y + 2.6, m.z - 1.5)) < 0:
            f.normal_flip()
    copy = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])["geom"]
    back = [f for f in copy if isinstance(f, bmesh.types.BMFace)]
    bmesh.ops.reverse_faces(bm, faces=back)
    for f in back:
        f.material_index = 1
    bm.to_mesh(p.data)
    bm.free()
    p.data.materials.append(v.mats["glass_in"])


def ramp_point(H, t, out=0.0, l=0.0):
    """A point on the shut ramp: t from hinge to edge, out below its walking face."""
    a = math.atan(H["shutSlope"])
    L = math.hypot(H["hinge"] - H["edge"], H["floor"] - .04)
    return (H["hinge"] - math.cos(a) * L * t - math.sin(a) * out, H["floor"] + math.sin(a) * L * t - math.cos(a) * out, l)


def side(v, poly, l0, l1):
    return v.prism(poly, lambda f, u: (f, u, l0), lambda f, u: (f, u, l1))


def build(v, SPEC):
    H, D = SPEC["hold"], SPEC["door"]
    shell = v.loft([ring(*s) for s in SKIN])
    lo = H["floor"] - .04
    a = ramp_point(H, 1.0, -.02)
    cavity = [v.loft([ring(*s) for s in dense(COCKPIT, lambda a, b: 3)]),
              v.hull([(f, u, l) for f in (H["front"], H["hinge"] - .001) for u in (lo, H["ceiling"]) for l in (H["wall"], -H["wall"])]),
              side(v, [(H["hinge"] + .002, lo), (H["hinge"] + .002, H["ceiling"]), (a[0], H["ceiling"] + .06), (a[0] - .02, a[1]), (a[0] - .5, a[1] - .5), (H["hinge"] - .3, .1), (H["hinge"] + .002, .1)], H["rampHalf"] + .012, -H["rampHalf"] - .012),
              side(v, rounded([(2.25, H["floor"]), (2.25, 2.58), (2.7, 2.58), (2.7, H["floor"])], .01, 1), .34, -.34)]
    v.boolean(shell, cavity)
    door = rounded([(D["fwd"][0], D["sill"]), (D["fwd"][1], D["sill"]), (D["fwd"][1], D["top"]), (D["fwd"][0], D["top"])], .10, 4)
    v.boolean(shell, [side(v, door, 1.1, 1.7), side(v, door, -1.1, -1.7)])
    # windows: the pieces the cutters take out of the shell become the glass
    front = [(.045, 1.80), (.76, 1.78), (.93, 2.22), (.84, 2.56), (.045, 2.62)]
    look = [(4.20, 1.60), (3.98, 2.08), (3.60, 2.42), (3.02, 2.42), (3.02, 1.50)]
    foot = [(4.72, .98), (4.42, 1.36), (4.20, 1.36), (4.20, .90)]
    square = lambda f: [(f - .24, 1.98), (f + .24, 1.98), (f + .24, 2.42), (f - .24, 2.42)]                    # noqa: E731
    cutters = {}
    for k, s in SIDES:
        cutters[f"windscreen_{k}"] = lambda s=s: v.prism(rounded(front, .05, 3), lambda l, u: (3.45, u, s * l), lambda l, u: (5.4, u, s * l))
        cutters[f"window_side_{k}"] = lambda s=s: side(v, rounded(look, .07, 3), s * 1.0, s * 1.7)
        cutters[f"window_foot_{k}"] = lambda s=s: side(v, rounded(foot, .05, 3), s * .70, s * 1.5)
        for i, f in enumerate((-1.05, -1.95)):
            cutters[f"window_hold_{k}{i}"] = lambda s=s, f=f: side(v, rounded(square(f), .09, 4), s * 1.2, s * 1.7)
    for n, make in cutters.items():
        pane(v, n, v.boolean(v.copy(shell), make(), "INTERSECT"))
    v.boolean(shell, [m() for m in cutters.values()])
    v.part("hull_shell", shell, bevel=0, smooth=32)
    ramp(v, H)
    doors(v, D)
    top(v)
    tail(v, SPEC)
    outside(v)


def ramp(v, H):
    w = H["rampHalf"]
    face = lambda t0, t1, o0, o1, l0, l1: v.hull([ramp_point(H, t, o, l) for t in (t0, t1) for o in (o0, o1) for l in (l0, l1)])           # noqa: E731
    v.part("ramp_plate", face(.004, 1, 0, .035, w, -w), "ramp", "floor", .006)
    v.part("ramp_skin", face(.012, .985, .035, .10, w - .02, -w + .02), "ramp", "paint", .015)
    for q in (1, -1):
        v.part(f"ramp_rim_{q}", face(.02, .98, -.05, .03, q * w, q * (w - .045)), "ramp", "interior", .008)
    for i in range(9):
        v.part(f"ramp_tread_{i}", face(.10 + i * .10, .118 + i * .10, -.010, .002, w - .16, -w + .16), "ramp", "dark", 0)
    v.part("ramp_lip", face(.97, 1.012, -.005, .06, w - .01, -w + .01), "ramp", "steel", .006)
    v.cyl("ramp_hinge", (H["hinge"], H["floor"] - .035, 1.18), (H["hinge"], H["floor"] - .035, -1.18), .03, "body", "steel", 14)
    for q in (1, -1):                                                                     # turning motors at the hinge, instead of rams across the way in
        v.cyl(f"ramp_motor_{q}", (H["hinge"] + .03, H["floor"] + .055, q * 1.30), (H["hinge"] + .03, H["floor"] + .055, q * 1.215), .075, "body", "dark", 20, bevel=.008)
        v.box(f"ramp_stop_{q}", ramp_point(H, .93, -.03, q * 1.17), (.10, .10, .05), "ramp", "steel", .008, rot=(0, 43, 0))


def doors(v, D):
    """Sliding doors, pushed back along their rails beside the opening."""
    f0, f1 = D["fwd"]
    for k, s in SIDES:
        P = lambda f, u, l=1.47, s=s: (f, u, s * l)                                     # noqa: E731
        v.part(f"door_{k}", v.prism(rounded([(f0 - 1.36, D["sill"] - .02), (f0 - .05, D["sill"] - .02), (f0 - .05, D["top"] + .03), (f0 - 1.36, D["top"] + .03)], .10, 4), lambda f, u: P(f, u, 1.462), lambda f, u: P(f, u, 1.505)), colour="paint", bevel=.006)
        v.part(f"door_window_{k}", v.prism(rounded([(f0 - .99, 1.98), (f0 - .42, 1.98), (f0 - .42, 2.42), (f0 - .99, 2.42)], .09, 4), lambda f, u: P(f, u, 1.504), lambda f, u: P(f, u, 1.508)), colour="glass", bevel=0)
        v.pipe(f"door_window_rim_{k}", [P(f, u, 1.507) for f, u in rounded([(f0 - 1.0, 1.97), (f0 - .41, 1.97), (f0 - .41, 2.43), (f0 - 1.0, 2.43)], .09, 4)], .011, colour="rubber", segs=6, closed=True)
        v.box(f"door_handle_{k}", P(f0 - .17, 1.86, 1.52), (.05, .16, .03), colour="dark", bevel=.008)
        for i, u in enumerate((D["sill"] - .05, D["top"] + .06)):
            v.box(f"door_rail_{k}{i}", P((f0 - 1.42 + f1) / 2, u, 1.462), (f1 - f0 + 1.5, .045, .05), colour="dark", bevel=.006)
        frame = rounded([(f0 - .03, D["sill"] - .03), (f1 + .03, D["sill"] - .03), (f1 + .03, D["top"] + .03), (f0 - .03, D["top"] + .03)], .12, 4)
        v.pipe(f"door_frame_{k}", [P(f, u, 1.40) for f, u in frame], .028, colour="dark", segs=8, closed=True)


def top(v):
    """Gearbox housing and two engines on the roof."""
    R = lambda f, w, u0, u1, e=.6: ring(f, w, u0, u1, e)                                   # noqa: E731
    v.part("deck_house", v.loft([R(2.05, .16, 2.86, 3.02), R(1.70, .36, 2.84, 3.42), R(1.05, .46, 2.82, 3.84), (R(-.75, .50, 2.82, 3.92)), R(-1.9, .46, 2.84, 3.70), R(-3.3, .34, 2.90, 3.45), R(-4.7, .20, 3.0, 3.30)]), bevel=0, smooth=40)
    for k, s in SIDES:
        cl = s * .80
        o = lambda f, w, h, dl=0.0, c=3.32: [(f, u, cl + s * dl + l) for _, u, l in ring(f, w, c - h, c + h, .92)]                     # noqa: E731
        body = v.loft([o(1.20, .30, .30), o(1.02, .37, .37), o(.2, .41, .41), o(-1.3, .41, .41), o(-1.85, .34, .35, .04), o(-2.05, .30, .31, .07)])
        mouth = v.loft([o(1.35, .26, .26), o(.72, .22, .22)])
        v.part(f"engine_{k}", v.boolean(body, mouth), bevel=0, smooth=40)
        v.turned(f"engine_fan_{k}", (.74, 3.32, cl), [(0, .24), (.07, .16), (.10, .03), (.235, .0), (.235, -.03), (0, -.03)], (1, 0, 0), colour="dark", segs=28)
        v.part(f"engine_exhaust_{k}", v.loft([o(-1.95, .25, .25, .08), o(-2.36, .23, .23, .26)]), colour="dark", bevel=0, smooth=40)
        v.part(f"engine_hot_{k}", v.loft([o(-2.355, .19, .19, .258), o(-2.366, .19, .19, .262)]), colour="rubber", bevel=0)
        v.box(f"engine_fairing_{k}", (-.35, 2.96, cl), (2.6, .30, .62), bevel=.06)
        for i in range(4):
            v.box(f"engine_louvre_{k}{i}", (-.45 - i * .17, 3.36, cl + s * .405), (.09, .30, .03), colour="dark", bevel=.004)


def tail(v, SPEC):
    c, r = SPEC["tailRotor"]["centre"], SPEC["tailRotor"]["radius"]
    sec = lambda u, f0, f1, t: [(f0 + (f1 - f0) * x, u, y * t) for x, y in ((0, 0), (.06, .7), (.3, 1), (.7, .62), (1, .06), (1, -.06), (.7, -.62), (.3, -1), (.06, -.7))]       # noqa: E731
    v.part("fin", v.loft([sec(3.05, -7.95, -9.80, .13), sec(3.45, -8.45, -9.82, .13), sec(5.12, -9.12, -9.92, .085), sec(5.18, -9.22, -9.90, .05)]), bevel=0, smooth=40)
    for k, s in SIDES:
        wing = lambda l, f0, f1, t: [(f0 + (f1 - f0) * x, 3.20 + y * t, s * l) for x, y in ((0, 0), (.06, .7), (.3, 1), (.7, .62), (1, .06), (1, -.06), (.7, -.62), (.3, -1), (.06, -.7))]       # noqa: E731
        v.part(f"stabiliser_{k}", v.loft([wing(.12, -7.75, -8.55, .06), wing(1.85, -8.0, -8.5, .045), wing(1.90, -8.08, -8.46, .025)]), bevel=0, smooth=40)
    v.part("tail_gearbox", v.loft([[(c[0] + q * math.cos(a), c[1] + q * math.sin(a), l) for a in [2 * math.pi * i / 20 for i in range(20)]] for l, q in ((-.14, .10), (-.10, .17), (.12, .17), (.18, .12))]), bevel=0, smooth=45)
    v.pipe("tail_guard", [(-9.2, 3.12, 0), (-9.72, 2.78, 0), (-9.95, 2.72, 0)], .028, segs=8)
    v.cyl("nav_tail", (-9.88, 5.05, 0), (-9.95, 5.05, 0), .035, colour="lamp", segs=12)


def outside(v):
    for k, s in SIDES:                                                                    # sponsons over the main wheels, with the fuel
        sp = lambda f, w, u0, u1: [(f, u, s * (1.36 + max(0, l + w) * .5)) for _, u, l in ring(f, w, u0, u1, .6)]                       # noqa: E731
        body = v.loft([sp(.30, .10, .72, .98), sp(.05, .42, .58, 1.18), sp(-.5, .60, .50, 1.28), sp(-2.0, .60, .50, 1.28), sp(-2.6, .40, .62, 1.18), sp(-2.9, .08, .80, 1.0)])
        well = v.hull([(f, u, s * l) for f in (-1.02, -1.98) for u in (.2, .98) for l in (1.30, 1.70)])
        v.part(f"sponson_{k}", v.boolean(body, well), bevel=0, smooth=40)
        v.cyl(f"nav_{k}", (-.95, 1.05, s * 1.94), (-.95, 1.05, s * 1.985), .035, colour="red" if s > 0 else "green", segs=12)
        v.box(f"step_{k}", (3.42, .62, s * 1.42), (.44, .035, .20), colour="dark", bevel=.006)
        for i, f in enumerate((3.28, 3.56)):
            v.pipe(f"step_arm_{k}{i}", [(f, .74, s * 1.26), (f, .62, s * 1.36), (f, .62, s * 1.46)], .022, segs=8)
        v.pipe(f"step_brace_{k}", [(3.28, .73, s * 1.27), (3.56, .625, s * 1.38)], .013, segs=6)
        v.pipe(f"pilot_door_{k}", [(f, u, s * (1.437 if f < 3.4 else 1.40 - (f - 3.4) * .20)) for f, u in rounded([(2.92, 1.02), (3.70, 1.02), (3.70, 1.44), (2.92, 1.44)], .05, 2)], .007, segs=5, closed=True)
        v.pipe(f"wiper_arm_{k}", [on_nose(1.775, s * .60, .01), on_nose(1.80, s * .58, .035), on_nose(1.93, s * .36, .035)], .010, segs=6)
        v.pipe(f"wiper_{k}", [on_nose(u, s * l, .022) for u, l in ((1.83, .16), (1.93, .36), (2.03, .56))], .011, colour="rubber", segs=6)
        v.cyl(f"wiper_pivot_{k}", on_nose(1.775, s * .60, -.02), on_nose(1.775, s * .60, .03), .024, segs=12)
        v.box(f"flare_mount_{k}", (-5.05, 2.93, s * 1.10), (.46, .32, .22), top=(.9, 1), bevel=.03)
        v.box(f"flare_box_{k}", (-5.05, 2.93, s * 1.205), (.36, .24, .03), colour="dark", bevel=.006)
        for i in range(12):
            v.box(f"flare_cell_{k}{i}", (-5.185 + (i % 4) * .09, 2.86 + (i // 4) * .07, s * 1.222), (.068, .050, .008), colour="rubber", bevel=0)
        v.box(f"mirror_{k}", (5.06, 1.22, s * 1.06), (.05, .20, .13), colour="dark", bevel=.015)
        v.pipe(f"mirror_arm_{k}", [(4.80, 1.12, s * .82), (5.03, 1.14, s * 1.00), (5.06, 1.20, s * 1.05)], .013, segs=6)
    v.turned("landing_lamp", (4.40, .545, 0), [(0, -.02), (.09, -.02), (.10, .03), (.085, .05), (0, .055)], (0.2, -1, 0), colour="lens", segs=24)
    v.part("aerial_low", v.hull([(f, u, l) for f, u, l in ((.60, .43, .012), (.60, .43, -.012), (.28, .43, .012), (.28, .43, -.012), (.38, .19, .005), (.38, .19, -.005), (.24, .19, .005), (.24, .19, -.005))]), colour="dark", bevel=.003)
    v.box("aerial_top", (-5.4, 3.38, 0), (.24, .26, .03), top=(.6, 1), bevel=.006, colour="dark")
    v.turned("nose_ball", (4.92, .66, 0), [(0, -.06), (.13, -.05), (.17, .04), (.15, .14), (.08, .19), (0, .20)], (.35, -1, 0), colour="dark", segs=24)
    v.cyl("nose_eye", (5.03, .60, .03), (5.10, .57, .03), .055, colour="lens", segs=18)
