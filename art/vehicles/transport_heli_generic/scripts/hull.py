"""Hull of the transport helicopter: a rounded shell with the hold and the cockpit cut out of it, glass, ramp, sliding side doors, rotor pylons and engines."""
import math

import bmesh
from mathutils import Matrix
from vehicle_lib import W, rounded

SIDES = (("l", 1), ("r", -1))
N = 36
NOSE = 2.65             # the nose and cockpit are written around fwd 2.3 to 5.3 and sit this much further forward
# fwd, half width, underside, top, roundness: nose to tail. Squarer over the hold, whose corners must stay inside the skin.
OUTER = [(f + NOSE, *s) for f, *s in ((5.27, .16, 1.10, 1.34, .85), (5.22, .34, .97, 1.46, .72), (5.08, .62, .81, 1.64, .58), (4.78, .92, .62, 1.92), (4.25, 1.16, .50, 2.32), (3.62, 1.33, .44, 2.76, .42), (2.80, 1.43, .42, 2.97, .33), (2.20, 1.45, .42, 3.02, .29))] + [
         (-4.90, 1.45, .42, 3.02, .29), (-5.80, 1.43, 1.34, 3.06, .31), (-6.90, 1.36, 2.50, 3.18, .38), (-7.90, 1.22, 2.69, 3.30, .42), (-9.00, .96, 2.87, 3.40), (-9.60, .67, 2.98, 3.41), (-9.88, .42, 3.07, 3.37), (-10.0, .20, 3.15, 3.29)]
COCKPIT = [(f + NOSE, *s) for f, *s in ((5.14, .28, 1.00, 1.42, .75), (5.00, .56, .87, 1.58, .58), (4.74, .86, .69, 1.85), (4.23, 1.10, .57, 2.25), (3.61, 1.27, .51, 2.67), (2.60, 1.37, .50, 2.84))]


def forward(v, first, d=NOSE):
    """Move the parts made since the first-th forward."""
    for o in v.parts[first:]:
        o.data.transform(Matrix.Translation(W(d, 0, 0)))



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


SKIN = dense(OUTER, lambda a, b: 1 if a > 5.1 + NOSE else 3 if a > 2.3 + NOSE else 2 if a < -5.7 else 1)


def depth(f, u, l):
    """1 on the outer skin, less inside it."""
    i = next((i for i in range(len(SKIN) - 2) if SKIN[i + 1][0] <= f), len(SKIN) - 2)
    A, B = SKIN[i], SKIN[i + 1]
    t = min(1, max(0, (A[0] - f) / (A[0] - B[0])))
    w, u0, u1, e = (A[c] + (B[c] - A[c]) * t for c in range(1, 5))
    return ((abs(l) / w) ** (2 / e) + (abs(u - (u0 + u1) / 2) / ((u1 - u0) / 2)) ** (2 / e)) ** (e / 2)


def on_nose(u, l, out=0.0):
    """The point of the nose or windscreen at this height and side, moved forward by out, before the shift by NOSE."""
    a, b = 2.6, 5.27
    for _ in range(40):
        m = (a + b) / 2
        a, b = (m, b) if depth(m + NOSE, u, l) < 1 else (a, m)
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
        if f.normal.dot((m.x, m.y + 2.6 + NOSE, m.z - 1.5)) < 0:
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


REAR_WINDOWS = (-3.05, -4.0)


def outline(o, grow=0.0):
    """Corners of an opening from its spec."""
    (f0, f1), u0, u1 = o["fwd"], o["sill"], o["top"]
    return [(f0 - grow, u0 - grow), (f1 + grow, u0 - grow), (f1 + grow, u1 + grow), (f0 - grow, u1 + grow)]


def side(v, poly, l0, l1):
    return v.prism(poly, lambda f, u: (f, u, l0), lambda f, u: (f, u, l1))


def build(v, SPEC):
    H, D, GW = SPEC["hold"], SPEC["sideDoor"], SPEC["gunWindow"]
    shell = v.loft([ring(*s) for s in SKIN])
    lo = H["floor"] - .04
    a = ramp_point(H, 1.0, -.02)
    cavity = [v.loft([ring(*s) for s in dense(COCKPIT, lambda a, b: 3)]),
              v.hull([(f, u, l) for f in (H["front"], H["hinge"] - .001) for u in (lo, H["ceiling"]) for l in (H["wall"], -H["wall"])]),
              side(v, [(H["hinge"] + .002, lo), (H["hinge"] + .002, H["ceiling"]), (a[0], H["ceiling"] + .06), (a[0] - .02, a[1]), (a[0] - .5, a[1] - .5), (H["hinge"] - .3, .1), (H["hinge"] + .002, .1)], H["rampHalf"] + .012, -H["rampHalf"] - .012),
              side(v, rounded([(NOSE + a, u) for a, u in ((2.25, H["floor"]), (2.25, 2.58), (2.7, 2.58), (2.7, H["floor"]))], .01, 1), .34, -.34)]
    v.boolean(shell, cavity)
    for hole in (rounded(outline(GW), .10, 4), rounded(outline(D), .06, 3)):
        v.boolean(shell, [side(v, hole, 1.1, 1.7), side(v, hole, -1.1, -1.7)])
    # windows: the pieces the cutters take out of the shell become the glass
    front = [(.045, 1.80), (.76, 1.78), (.93, 2.22), (.84, 2.56), (.045, 2.62)]
    look = [(4.20, 1.60), (3.98, 2.08), (3.60, 2.42), (3.02, 2.42), (3.02, 1.50)]
    foot = [(4.72, .98), (4.42, 1.36), (4.20, 1.36), (4.20, .90)]
    look, foot = ([(NOSE + f, u) for f, u in p] for p in (look, foot))
    square = lambda f: [(f - .24, 1.98), (f + .24, 1.98), (f + .24, 2.42), (f - .24, 2.42)]                    # noqa: E731
    cutters = {}
    for k, s in SIDES:
        cutters[f"windscreen_{k}"] = lambda s=s: v.prism(rounded(front, .05, 3), lambda l, u: (NOSE + 3.45, u, s * l), lambda l, u: (NOSE + 5.4, u, s * l))
        cutters[f"window_side_{k}"] = lambda s=s: side(v, rounded(look, .07, 3), s * 1.0, s * 1.7)
        cutters[f"window_foot_{k}"] = lambda s=s: side(v, rounded(foot, .05, 3), s * .70, s * 1.5)
        for i, f in enumerate(REAR_WINDOWS):
            cutters[f"window_hold_{k}{i}"] = lambda s=s, f=f: side(v, rounded(square(f), .09, 4), s * 1.2, s * 1.7)
    for n, make in cutters.items():
        pane(v, n, v.boolean(v.copy(shell), make(), "INTERSECT"))
    v.boolean(shell, [m() for m in cutters.values()])
    v.part("hull_shell", v.slice(shell, (3.12, 1.25, -1.30, -3.20)), bevel=0, smooth=32)
    ramp(v, H)
    gun_windows(v, GW)
    side_doors(v, D)
    rope_beams(v, SPEC["ropes"])
    top(v, SPEC)
    outside(v)


def ramp(v, H):
    w = H["rampHalf"]
    face = lambda t0, t1, o0, o1, l0, l1: v.hull([ramp_point(H, t, o, l) for t in (t0, t1) for o in (o0, o1) for l in (l0, l1)])           # noqa: E731
    v.part("ramp_plate", v.slice(face(.0155, 1, 0, .035, w, -w), ()), "ramp", "floor", .006)
    v.part("ramp_skin", v.slice(face(.022, .985, .035, .10, w - .02, -w + .02), ()), "ramp", "paint", .015)
    for q in (1, -1):
        v.part(f"ramp_rim_{q}", face(.02, .98, -.05, .03, q * w, q * (w - .045)), "ramp", "interior", .008)
    for i in range(9):
        v.part(f"ramp_tread_{i}", face(.10 + i * .10, .118 + i * .10, -.010, .002, w - .16, -w + .16), "ramp", "dark", 0)
    v.part("ramp_lip", face(.97, 1.012, -.005, .06, w - .01, -w + .01), "ramp", "steel", .006)
    v.cyl("ramp_hinge", (H["hinge"], H["floor"] - .035, 1.18), (H["hinge"], H["floor"] - .035, -1.18), .022, "body", "steel", 14)
    for q in (1, -1):                                                                     # turning motors at the hinge, instead of rams across the way in
        v.cyl(f"ramp_motor_{q}", (H["hinge"] + .03, H["floor"] + .055, q * 1.30), (H["hinge"] + .03, H["floor"] + .055, q * 1.215), .075, "body", "dark", 20, bevel=.008)
        v.box(f"ramp_stop_{q}", ramp_point(H, .93, -.03, q * 1.17), (.10, .10, .05), "ramp", "steel", .008, rot=(0, 43, 0))


def gun_windows(v, GW):
    for k, s in SIDES:
        v.pipe(f"gun_window_frame_{k}", [(f, u, s * 1.40) for f, u in rounded(outline(GW, .03), .12, 4)], .028, colour="dark", segs=8, closed=True)


def side_doors(v, D):
    """The wide doors for the ropes. Shut at rest; each slides straight back along its rails, outside the hull."""
    f0, f1 = D["fwd"]
    u0, u1, mid = D["sill"], D["top"], (f0 + f1) / 2
    for k, s in SIDES:
        B = f"door_{k}"
        P = lambda f, u, l, s=s: (f, u, s * l)                                          # noqa: E731
        panes = [rounded([(c - .30, 1.70), (c + .30, 1.70), (c + .30, 2.36), (c - .30, 2.36)], .09, 4) for c in (mid - .58, mid + .58)]
        body = side(v, rounded(outline(D, .03), .09, 4), s * 1.462, s * 1.507)
        v.part(f"door_panel_{k}", v.boolean(body, [side(v, p, s * 1.40, s * 1.60) for p in panes]), B, "paint", .006)
        v.zone = "int"                                                                   # padded like the walls: painted on the sheet of the hold
        inner = side(v, rounded(outline(D, -.03), .06, 3), s * 1.455, s * 1.4615)
        v.part(f"door_inside_{k}", v.boolean(inner, [side(v, p, s * 1.40, s * 1.60) for p in panes]), B, "interior", 0)
        v.zone = "ext"
        for i, p in enumerate(panes):
            v.sheet(f"door_glass_{k}{i}", p, lambda f, u: P(f, u, 1.492), (0, 0, -s), .006, B, "glass", bevel=0)
            v.pipe(f"door_glass_rim_{k}{i}", [P(f, u, 1.508) for f, u in p], .011, B, "rubber", 6, closed=True)
        for i, u in enumerate((1.02, 1.36)):                                             # pressed stiffeners across the lower half
            v.box(f"door_press_{k}{i}", P(mid, u, 1.510), (f1 - f0 - .30, .07, .014), B, "paint", .005)
        v.box(f"door_handle_{k}", P(f1 - .10, 1.50, 1.522), (.05, .18, .03), B, "dark", .008)
        for i, u in enumerate((u0 - .055, u1 + .065)):
            v.box(f"door_rail_{k}{i}", P((f0 - D["slide"] + f1) / 2, u, 1.440), (f1 - f0 + D["slide"] + .06, .040, .10), colour="dark", bevel=.006)
        v.pipe(f"door_seal_{k}", [P(f, u, 1.429) for f, u in rounded(outline(D, .0), .07, 3)], .022, colour="rubber", segs=8, closed=True)
        v.box(f"door_sill_{k}", P(mid, u0 + .003, 1.383), (f1 - f0 - .02, .022, .128), colour="steel", bevel=.004)


def rope_beams(v, R):
    """A beam over each side door, out past the hull, with two eyes for the ropes."""
    f0, f1 = R["fwd"]
    for k, s in SIDES:
        for i, f in enumerate((f0 - .22, f1 + .22)):
            v.part(f"rope_arm_{k}{i}", v.hull([(f + q * w, u, s * l) for q in (-1, 1) for l, u, w in ((1.12, 2.78, .10), (1.12, 3.03, .10), (R["out"] + .04, 2.82, .04), (R["out"] + .04, 2.92, .04))]), colour="dark", bevel=.010)
        v.cyl(f"rope_beam_{k}", (f0 - .28, 2.87, s * R["out"]), (f1 + .28, 2.87, s * R["out"]), .034, colour="steel", segs=14)
        for i, f in enumerate((f0, f1)):
            v.cyl(f"rope_collar_{k}{i}", (f - .05, 2.87, s * R["out"]), (f + .05, 2.87, s * R["out"]), .050, colour="dark", segs=16, bevel=.006)
            v.ring(f"rope_eye_{k}{i}", (f, 2.785, s * R["out"]), .038, .010, "fwd", "body", "steel", 16, 6)


def top(v, SPEC):
    """The front rotor's pylon, the shaft tunnel along the roof, the tall rear pylon, and an engine on each side of it."""
    R = lambda f, w, u0, u1, e=.6: ring(f, w, u0, u1, e)                                   # noqa: E731
    spine = [R(6.42, .24, 2.52, 2.65), R(6.33, .35, 2.55, 2.82), R(6.18, .42, 2.58, 3.01), R(5.98, .47, 2.63, 3.24), R(5.70, .505, 2.72, 3.50), R(5.35, .52, 2.80, 3.65), R(4.80, .52, 2.82, 3.65), R(4.20, .46, 2.82, 3.49), R(3.60, .39, 2.82, 3.35), R(3.00, .34, 2.82, 3.27), R(2.30, .31, 2.82, 3.24), R(-4.2, .31, 2.82, 3.24), R(-6.0, .30, 2.90, 3.30)]
    cab = v.loft([ring(f, w + .03, u0, u1 + .03, *e) for f, w, u0, u1, *e in dense(COCKPIT, lambda a, b: 3)])          # keep it out of the cockpit
    v.part("front_pylon", v.slice(v.boolean(v.loft(spine), cab), (1.2, -0.6, -2.4)), bevel=0, smooth=40)
    sec = lambda u, f0, f1, t: [(f0 + (f1 - f0) * x, u, y * t) for x, y in ((0, .0), (.02, .30), (.07, .60), (.16, .86), (.30, 1), (.46, .98), (.64, .78), (.82, .46), (1, .10), (1, -.10), (.82, -.46), (.64, -.78), (.46, -.98), (.30, -1), (.16, -.86), (.07, -.60), (.02, -.30))]       # noqa: E731
    v.part("rear_pylon", v.slice(v.loft([sec(3.00, -4.32, -9.20, .62), sec(3.35, -4.95, -9.85, .58), sec(3.90, -5.65, -9.70, .54), sec(4.45, -6.20, -9.55, .52), sec(4.88, -6.60, -9.40, .51), sec(5.02, -6.80, -9.25, .46)]), ()), bevel=0, smooth=40)
    df, C = -6.60, 3.62
    for k, s in SIDES:
        cl = s * .90
        o = lambda f, w, h, dl=0.0, c=C: [(f + df, u, cl + s * dl + l) for _, u, l in ring(f, w, c - h, c + h, .92)]                     # noqa: E731
        body = v.loft([o(1.20, .30, .30), o(1.02, .37, .37), o(.2, .41, .41), o(-1.3, .41, .41), o(-1.85, .34, .35, .04), o(-2.05, .30, .31, .07)])
        mouth = v.loft([o(1.35, .26, .26), o(.72, .22, .22)])
        v.part(f"engine_{k}", v.boolean(body, mouth), bevel=0, smooth=40)
        v.turned(f"engine_lip_{k}", (1.20 + df, C, cl), [(.346, -.06), (.334, -.004), (.308, .022), (.272, .022), (.246, -.004), (.236, -.06)], (1, 0, 0), colour="steel", segs=36, closed=True)
        v.turned(f"engine_fan_{k}", (.86 + df, C, cl), [(0, .24), (.07, .16), (.10, .03), (.235, .0), (.235, -.03), (0, -.03)], (1, 0, 0), colour="dark", segs=28)
        v.part(f"engine_exhaust_{k}", v.loft([o(-1.95, .25, .25, .08), o(-2.36, .23, .23, .26)]), colour="dark", bevel=0, smooth=40)
        v.part(f"engine_hot_{k}", v.loft([o(-2.355, .19, .19, .258), o(-2.366, .19, .19, .262)]), colour="rubber", bevel=0)
        v.box(f"engine_fairing_{k}", (-.35 + df, 3.24, s * .74), (2.5, .36, .52), bevel=.06)
        for i in range(4):
            v.box(f"engine_louvre_{k}{i}", (-.45 - i * .17 + df, C + .04, cl + s * .405), (.09, .30, .03), colour="dark", bevel=.004)
    v.cyl("nav_tail_bezel", (-9.95, 3.22, 0), (-10.015, 3.22, 0), .056, colour="dark", segs=16, bevel=.008)
    v.cyl("nav_tail", (-9.97, 3.22, 0), (-10.03, 3.22, 0), .035, colour="lamp", segs=12)
    v.box("aerial_top", (-2.6, 3.33, 0), (.24, .26, .03), top=(.6, 1), bevel=.006, colour="dark")


def outside(v):
    for k, s in SIDES:                                                                    # sponsons over the main wheels, with the fuel
        sp = lambda f, w, u0, u1: [(f, u, s * (1.36 + max(0, l + w) * .5)) for _, u, l in ring(f, w, u0, u1, .6)]                       # noqa: E731
        body = v.loft([sp(-2.47, .10, .72, .98), sp(-2.62, .40, .58, 1.18), sp(-2.98, .60, .50, 1.28), sp(-4.15, .60, .50, 1.28), sp(-4.72, .40, .62, 1.18), sp(-5.0, .08, .80, 1.0)])
        well = v.hull([(f, u, s * l) for f in (-3.12, -4.08) for u in (.2, .98) for l in (1.30, 1.70)])
        v.part(f"sponson_{k}", v.boolean(body, well), bevel=0, smooth=40)
        v.cyl(f"nav_{k}", (-3.35, 1.05, s * 1.94), (-3.35, 1.05, s * 1.985), .035, colour="red" if s > 0 else "green", segs=12)
        v.box(f"flare_mount_{k}", (-7.60, 2.90, s * 1.20), (.46, .32, .22), top=(.9, 1), bevel=.03)
        v.box(f"flare_box_{k}", (-7.60, 2.90, s * 1.305), (.36, .24, .03), colour="dark", bevel=.006)
        for i in range(12):
            v.box(f"flare_cell_{k}{i}", (-7.735 + (i % 4) * .09, 2.83 + (i // 4) * .07, s * 1.322), (.068, .050, .008), colour="rubber", bevel=0)
        first = len(v.parts)
        v.box(f"step_{k}", (3.42, .62, s * 1.42), (.44, .035, .20), colour="dark", bevel=.006)
        for i, f in enumerate((3.28, 3.56)):
            v.pipe(f"step_arm_{k}{i}", [(f, .74, s * 1.26), (f, .62, s * 1.36), (f, .62, s * 1.46)], .022, segs=8)
        v.pipe(f"step_brace_{k}", [(3.28, .73, s * 1.27), (3.56, .625, s * 1.38)], .013, segs=6)
        v.pipe(f"pilot_door_{k}", [(f, u, s * (1.437 if f < 3.4 else 1.40 - (f - 3.4) * .20)) for f, u in rounded([(2.92, 1.02), (3.70, 1.02), (3.70, 1.44), (2.92, 1.44)], .05, 2)], .007, segs=5, closed=True)
        v.pipe(f"wiper_arm_{k}", [on_nose(1.775, s * .60, .01), on_nose(1.80, s * .58, .035), on_nose(1.93, s * .36, .035)], .010, segs=6)
        v.pipe(f"wiper_{k}", [on_nose(u, s * l, .022) for u, l in ((1.83, .16), (1.93, .36), (2.03, .56))], .011, colour="rubber", segs=6)
        v.cyl(f"wiper_pivot_{k}", on_nose(1.775, s * .60, -.02), on_nose(1.775, s * .60, .03), .024, segs=12)
        v.box(f"mirror_{k}", (5.06, 1.22, s * 1.06), (.05, .20, .13), colour="dark", bevel=.015)
        v.pipe(f"mirror_arm_{k}", [(4.80, 1.12, s * .82), (5.03, 1.14, s * 1.00), (5.06, 1.20, s * 1.05)], .013, segs=6)
        forward(v, first)
    first = len(v.parts)
    v.turned("landing_lamp", (4.40, .545, 0), [(0, -.02), (.09, -.02), (.10, .03), (.085, .05), (0, .055)], (0.2, -1, 0), colour="lens", segs=24)
    v.part("aerial_low", v.hull([(f, u, l) for f, u, l in ((.60, .43, .012), (.60, .43, -.012), (.28, .43, .012), (.28, .43, -.012), (.38, .19, .005), (.38, .19, -.005), (.24, .19, .005), (.24, .19, -.005))]), colour="dark", bevel=.003)
    v.turned("nose_ball", (4.92, .66, 0), [(0, -.06), (.13, -.05), (.17, .04), (.15, .14), (.08, .19), (0, .20)], (.35, -1, 0), colour="dark", segs=24)
    v.cyl("nose_eye", (5.03, .60, .03), (5.10, .57, .03), .055, colour="lens", segs=18)
    forward(v, first)
