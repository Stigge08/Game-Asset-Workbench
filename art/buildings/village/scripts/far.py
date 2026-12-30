"""Far versions of every block: the same outline, places, surfaces and pattern, about a tenth of the triangles.

What the material draws by itself (joints, stones, slabs, boards) is left to it. What shapes the outline or throws a shadow that
can be seen from 25 m stays: reveals, sills, lintels, shutters, the foot, the roof's edges.
"""
import math
from mathutils import Matrix, Vector
import blocks as K
import finished as F
import game as G
from finished import BED, BOARD, CORE, COVER, FOOT, GLASS, H2, INNER, IRON, LATH, LEDGE, OUTER, PAINT, PITCH, PLANK, RUN, SHEAR, SLAB, STONE, T2, TILE, WOOD


def quad(M, pts, surf, wear=.3, shift=0.0):
    M.flat([M.vert(p, wear) for p in pts], surf, shift)


def face(M, y, hole, surf, cols, rows):
    F.sheet(M, y, hole, surf, cols, rows, F.damp, keep=.2, bulge=0)


def beam(M, lo, hi, surf, along, sides, m=None):
    M.piece(lo, hi, surf, along, m, 0, sides=sides)


def wall(M):
    M.run = lambda p: .85 * max(0, (p.z - 1.9) / .85)                                                              # noqa: E731
    face(M, -T2, None, OUTER, 3, 3); face(M, T2, None, INNER, 1, 2); F.border(M)


def reveal(M, loop, back, surf):
    n = len(loop)
    for i in range(n):
        (a, b), (c, d) = loop[i], loop[(i + 1) % n]; quad(M, [(a, -T2, b), (c, -T2, d), (c, back, d), (a, back, b)], surf, .1)


def window(M, broken=False):
    w, z0, z1 = K.WINDOW; h, t = w / 2, .065; loop = [(-h, z0), (h, z0), (h, z1), (-h, z1)]; M.run = lambda p: .85 * max(0, (p.z - 1.9) / .85)                              # noqa: E731
    face(M, -T2, loop, OUTER, 2, 3); face(M, T2, loop, INNER, 1, 1); reveal(M, loop, T2, OUTER)
    for a, b, c, d, al in ((-h, -h + t, z0, z1, 2), (h - t, h, z0, z1, 2), (-.045, .045, z0, z1, 2), (-h, h, z0, z0 + t, 0), (-h, h, z1 - t, z1, 0)):
        if broken and (a == -.045 or (al == 0 and c == z0)):
            continue
        beam(M, (a, -.022, c), (b, .02, d), WOOD, al, (0,))
    if not broken:
        beam(M, (-h, -.006, z0 + .80), (h, .02, z0 + .83), WOOD, 0, (0,)); quad(M, [(-h, .01, z0), (h, .01, z0), (h, .01, z1), (-h, .01, z1)], GLASS)
    beam(M, (-h - .19, -T2 - .022, z1 - .005), (h + .23, -T2, z1 + .215), WOOD, 0, (0, 4, 5)); beam(M, (-h - .09, -T2 - .055, z0 - .085), (h + .08, .0, z0 + .004), SLAB, 0, (0, 4, 5))
    for s, deg in ((-1, 5), (1, 11)):
        m = Matrix.Translation((s * (h + .035), -T2 - .012, z0 + .03)) @ Matrix.Rotation(math.radians(-s * deg), 4, "Z"); lo, hi = (0, .57) if s > 0 else (-.57, 0)
        M.piece((lo, -.045, 0), (hi, 0, z1 - z0 - .06), PAINT, 2, m, 0, sides=(0, 2 if s < 0 else 3), whole=True)


def door(M, w, top):
    h, a, t = w / 2, w / 2 + .06, top + .07; loop = [(-a, 0), (a, 0), (a, t), (-a, t)]; M.run = lambda p: .85 * max(0, (p.z - 1.9) / .85)                                   # noqa: E731
    face(M, -T2, loop, OUTER, 2, 3); face(M, T2, loop, INNER, 1, 1); reveal(M, [loop[1], loop[2], loop[3], loop[0]], T2, OUTER); g = min(a + .20, H2 - .01)
    for lo, hi, al, sd in (((-a, .02, 0), (-h, .095, t), 2, (0, 1, 3)), ((h, .02, 0), (a, .095, t), 2, (0, 1, 2)), ((-h, .02, top), (h, .095, t), 0, (0, 1, 4))):
        beam(M, lo, hi, WOOD, al, sd)
    beam(M, (-g, -T2 - .022, t - .005), (g, -T2, t + .225), WOOD, 0, (0, 4, 5)); beam(M, (-a, -T2 - .056, -.09), (a, T2, .012), SLAB, 0, (0, 5))


def leaf(M, w, top, barn=False, flip=False):
    k = len(M.v); M.piece((0, -.050, .03), (w, -.018, top + .02), PAINT, 2, None, 0, whole=True)
    for z in (.10, 1.06, top - .24) if barn else (.24, top - .36):
        beam(M, (.01, -.074, z), (w - .01, -.050, z + .15), PAINT, 0, (0,)) if barn else beam(M, (.04, -.018, z), (w - .04, -.002, z + .14), WOOD, 0, (1,))
    if flip:
        for v in M.v[k:]:
            v.x = -v.x


def corner(M):
    """The house's side of it, and the side to the room."""
    M.run = lambda p: .85 * max(0, (p.z - 1.9) / .85); ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]                   # noqa: E731
    for i in range(4):
        (a, b), (c, d) = ring[i], ring[(i + 1) % 4]
        for z0, z1 in ((0, 1.0), (1.0, K.HEIGHT)):
            M.flat([M.vert((x * T2, y * T2, z), F.damp(H2, z)) for x, y, z in ((a, b, z0), (c, d, z0), (c, d, z1), (a, b, z1))], INNER if i == 2 else OUTER)
    quad(M, [(-T2, -T2, K.HEIGHT), (T2, -T2, K.HEIGHT), (T2, T2, K.HEIGHT), (-T2, T2, K.HEIGHT)], CORE)


def trim(M):
    beam(M, (-T2 - .036, -T2 - .036, 0), (-T2 + .20, -T2 + .002, K.HEIGHT), WOOD, 2, (0, 3)); beam(M, (-T2 - .036, -T2 - .036, 0), (-T2 + .002, -T2 + .17, K.HEIGHT), WOOD, 2, (1, 2))


def plane(M, x0, x1, y0, y1, n=1):
    """A piece of floor: boards above, their underside below."""
    for i in range(n):
        for j in range(n):
            a, b, c, d = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * j / n, y0 + (y1 - y0) * (j + 1) / n; quad(M, [(a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0)], BOARD, .5)
    quad(M, [(x0, y1, -.20), (x1, y1, -.20), (x1, y0, -.20), (x0, y0, -.20)], WOOD)


def edge(M, x0, x1, y0, y1, side):
    """What shows of a floor's thickness at the stairwell."""
    beam(M, (x0, y0, -.245), (x1, y1, 0), WOOD, 0 if side < 2 else 1, (side,))


def floor(M):
    M.room = True; plane(M, -H2, H2, -H2, H2, 2)


def floor_stairs(M):
    M.room = True; h, l, a, b, c = H2, 2.85, -.05, -1.90, 2.10; plane(M, -h, a, -l, l); plane(M, a, h, -l, b); plane(M, a, h, c, l); edge(M, a - .05, a, b, c, 3); edge(M, a, h, b - .05, b, 1); edge(M, a, h, c, c + .05, 0)


def floor_cell(M):
    M.room = True; c = G.CELL; plane(M, -c, c, -c, c, 2); M.v = [Vector((v.x, v.y, v.z - G.LOW)) for v in M.v]


def floor_open(M):
    M.room = True; c, x, y = G.CELL, G.WELL_X, G.OPEN_Y; plane(M, x, c, -c, c); plane(M, -c, x, y, c); edge(M, x, x + .05, -c, y, 2); edge(M, -c, x, y, y + .05, 0); M.v = [Vector((v.x, v.y, v.z - G.LOW)) for v in M.v]


def floor_landing(M):
    M.room = True; c, x, y = G.CELL, G.WELL_X, G.LAND_Y; plane(M, x, c, -c, c); plane(M, -c, x, -c, y); edge(M, x, x + .05, y, c, 2); edge(M, -c, x, y - .05, y, 1); M.v = [Vector((v.x, v.y, v.z - G.LOW)) for v in M.v]


def stairs(M):
    M.room = True; x0, x1, y0 = K.STAIR; n = K.STEPS - 1
    for i in range(n):
        y, z = y0 + i * K.GOING, (i + 1) * K.RISE; quad(M, [(x0, y, z), (x1, y, z), (x1, y + K.GOING, z), (x0, y + K.GOING, z)], BOARD, .6); beam(M, (x0, y, z - K.RISE), (x1, y + .02, z), WOOD, 0, (0,))
    s = K.RISE / K.GOING; y1 = y0 + n * K.GOING; top = K.RISE * (n + 1)
    quad(M, [(x0, y1, top - .30), (x1, y1, top - .30), (x1, y0 + .3, 0), (x0, y0 + .3, 0)], WOOD)
    for x, k in ((x0, 1), (x1, -1)):
        quad(M, [(x, y1, top - .30), (x, y0 + .3, 0), (x, y0, K.RISE), (x, y1, top)][::k], WOOD)
    slope, t = math.atan(s), y0 - .10; long = (2.74 - .90 - K.RISE) / s / math.cos(slope); beam(M, (-.036, 0, -.03), (.03, long, .035), PLANK, 1, (2, 3, 5), Matrix.Translation((x0 - .043, t, K.RISE - .10 * s + .87)) @ Matrix.Rotation(slope, 4, "X"))
    beam(M, (x0 - .082, t - .04, 0), (x0 - .002, t + .04, 1.13), WOOD, 2, (0, 1, 2, 3))


def railing(M, length, bays, high=.95, bars=0):
    M.room = True; w = length / 2
    for i in range(bays + 1):
        x = -w + .04 + (length - .08) * i / bays; beam(M, (x - .04, -.04, 0), (x + .04, .04, high - .03), WOOD, 2, (0, 1))
    beam(M, (-w, -.045, high - .06), (w, .045, high), PLANK, 0, (0, 1, 5)); beam(M, (-w, -.022, .10), (w, .022, .16), WOOD, 0, (0, 1)); n = round(length / .4)
    for i in range(n):                                     # every other bar, twice as wide
        x = -w + length * (i + .5) / n; beam(M, (x - .03, 0, .15), (x + .03, .001, high - .05), WOOD, 2, (0, 1))


def band(M):
    B, t = K.BAND, T2 + .010; beam(M, (-H2, -t, 0), (H2, t, B - .004), WOOD, 0, (0, 1, 4)); beam(M, (-H2, -t, B - .02), (H2, t, B), BOARD, 0, (5,))


def joint(M):
    t, B = T2 + .016, K.BAND; beam(M, (-t, -t, -.006), (t, t, B - .006), WOOD, 0, (0, 1, 2, 3, 4)); beam(M, (-t, -t, B - .02), (t, t, B), BOARD, 0, (5,))
    for turn in range(4):
        m = Matrix.Rotation(turn * math.pi / 2, 4, "Z"); beam(M, (-.225, -t - .010, .098), (.225, -t, .142), IRON, 0, (0,), m); beam(M, (-.022, -t - .014, .022), (.022, -t, .215), IRON, 2, (0,), m)


def base(M):
    f = FOOT - .008
    for s in (-1, 1):
        u = lambda p: -s * p[0] / TILE + .5; at = lambda y, z: [(x, s * y, z) for x in (-H2, 0, H2)]                     # noqa: E731,B023
        rows = [at(T2, 0), at(f, LEDGE), at(f, -F.DEEP)]
        for a, b in zip(rows, rows[1:]):
            for i in (0, 1):
                k, l = (i, i + 1) if s < 0 else (i + 1, i); F.rubble(M, b[k], b[l], a[l], a[k], u, u)
    beam(M, (-H2, -T2, -.02), (H2, T2, 0), BOARD, 0, (5,))


def steps_old(M):
    w = .75
    for i in range(4):
        y1, y0, z = -FOOT - i * K.GOING, -FOOT - (i + 1) * K.GOING - .01, -(i + 1) * K.RISE; low = -F.DEEP if i == 3 else z - K.RISE; quad(M, [(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)], SLAB); quad(M, [(-w, y0, low), (w, y0, low), (w, y0, z), (-w, y0, z)], STONE)
        for s in (-1, 1):
            quad(M, [(s * w, y0, -F.DEEP), (s * w, y1, -F.DEEP), (s * w, y1, z), (s * w, y0, z)][::s], STONE)


def slabs(M, x0, x1, y0, y1, off, up=.016):
    """The roof as one sheet; the courses and slabs come from the texture. .5 is the tone between the slabs' own ones."""
    z = lambda y: PITCH * y + BED + up                                                                            # noqa: E731
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; M.face([M.vert((x, y, z(y)), .5) for x, y in p], [((x + off) / TILE, y / F.STEP / 16) for x, y in p], COVER); q = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
    M.face([M.vert((x, y, PITCH * y + LATH), .3) for x, y in q], [(y * 1.2207 / TILE, x / TILE) for x, y in q], WOOD)


def roof(M):
    M.below, M.ground = True, False; slabs(M, -RUN, RUN, 0, RUN, RUN)
    for x in F.RAFTERS:
        quad(M, [(x - .05, RUN, PITCH * RUN), (x + .05, RUN, PITCH * RUN), (x + .05, 0, 0), (x - .05, 0, 0)], WOOD)


def eaves(M):
    M.below, M.ground = True, False; e = .60; slabs(M, -RUN, RUN, -e, 0, RUN); y = -e; quad(M, [(-RUN, y, PITCH * y + LATH), (RUN, y, PITCH * y + LATH), (RUN, y, PITCH * y + BED + .016), (-RUN, y, PITCH * y + BED + .016)], WOOD)
    for x in F.RAFTERS:                                    # their ends make the pattern under the eaves
        beam(M, (x - .05, -e + .05, .004), (x + .05, 0, LATH), WOOD, 1, (0, 4), SHEAR)
    for y, k in ((-T2 - .014, 1), (T2 - .03, -1)):
        quad(M, [(-RUN, y, -.03), (RUN, y, -.03), (RUN, y, PITCH * y + LATH), (-RUN, y, PITCH * y + LATH)][::k], WOOD)


def verge(M, s, low=False):
    M.below, M.ground = True, False; x0, x1 = sorted((0, s * .45)); y0, y1 = (-.60, 0) if low else (0, RUN); slabs(M, x0, x1, y0, y1, 0 if s > 0 else TILE); b = sorted((s * .395, s * .45)); beam(M, (b[0], y0, -.065), (b[1], y1, BED + .016), WOOD, 1, (2, 3, 4), SHEAR)
    if low:
        quad(M, [(x0, y0, PITCH * y0 + LATH), (x1, y0, PITCH * y0 + LATH), (x1, y0, PITCH * y0 + BED + .016), (x0, y0, PITCH * y0 + BED + .016)], WOOD)
    else:
        w = sorted((-s * .02, s * (T2 + .012))); beam(M, (w[0], 0, -.01), (w[1], RUN, LATH + .004), WOOD, 1, (3 if s > 0 else 2,), SHEAR)
        for y in F.PURLINS:
            p = sorted((s * T2, s * .40)); beam(M, (p[0], y - .06, PITCH * y - .105), (p[1], y + .06, PITCH * y + LATH), WOOD, 0, (0, 4))


def ridge(M, x0=-RUN, x1=RUN, end=0):
    M.ground = False; big = [(c, s) for c in range(16) for s in F.SLABS[c] if s["w"] > .27 and s["x"] + s["w"] < TILE]; n = max(1, round((x1 - x0) / .75))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        for k in (-1, 1):
            c, s = M.r.choice(big); u = lambda t: (s["x"] + .006 + (s["w"] - .012) * t) / TILE; v0, v1 = c / 16 + .003, (c + 1) / 16 - .003; o = 1 if k < 0 else -1; top = lambda y, h: BED + h - PITCH * abs(y)             # noqa: E731,B023
            for p, v in (([(a, k * .25, top(.25, .073)), (b, k * .25, top(.25, .073)), (b, 0, top(0, .083)), (a, 0, top(0, .083))], (v0, v1)), ([(a, k * .25, top(.25, .016)), (b, k * .25, top(.25, .016)), (b, k * .25, top(.25, .073)), (a, k * .25, top(.25, .073))], (v0 + .018, v0 + .032))):
                M.face([M.vert(t, 1) for t in p[::o]], [(u(0), v[0]), (u(1), v[0]), (u(1), v[1]), (u(0), v[1])][::o], COVER)
    if end:
        x = x0 if end < 0 else x1
        for k in (-1, 1):
            p = [(x, k * .25, BED + .073 - PITCH * .25), (x, 0, BED + .083), (x, 0, BED - .004), (x, k * .25, BED - .004 - PITCH * .25)]; p = p if (k < 0) == (end < 0) else p[::-1]; M.face([M.vert(t, 1) for t in p], [(.10, .01), (.10, .05), (.11, .05), (.11, .01)], COVER)


def chimney(M):
    M.ground = False; w = .295; ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; along = [lambda p: p[0] / TILE, lambda p: p[1] / TILE + .3, lambda p: -p[0] / TILE + .6, lambda p: -p[1] / TILE + .9]
    for i in range(4):
        (a, b), (c, d) = ring[i], ring[(i + 1) % 4]; p = [(a * w, b * w, 0), (c * w, d * w, 0), (c * w, d * w, 1), (a * w, b * w, 1)]; M.face([M.vert(q, .3) for q in p], [(along[i](q), q[2] / TILE + .2) for q in p], STONE)
    n = len(M.v); e = w + .06; beam(M, (-e, -e, 1.0), (e, e, 1.055), SLAB, 0, (0, 1, 2, 3, 4, 5)); beam(M, (-e, -e, 1.226), (e, e, 1.286), SLAB, 0, (0, 1, 2, 3, 4, 5))
    for i in range(n, len(M.v)):
        M.wear[i] = 1.0
    for x, y in ring:
        beam(M, (x * .215 - .095, y * .215 - .095, 1.05), (x * .215 + .095, y * .215 + .095, 1.23), STONE, 2, (0 if y < 0 else 1, 2 if x < 0 else 3))
    up = lambda y: .345 + PITCH * y; lo, hi = ([(x * k, y * k, up(y * k) + d) for x, y in ring] for k, d in ((w + .075, 0), (w - .012, .085)))                                                                 # noqa: E731
    for i in range(4):
        j = (i + 1) % 4; quad(M, [lo[i], lo[j], hi[j], hi[i]], CORE)


def gable(M, kind):
    M.ground = False; w, h = RUN / 2, RUN * PITCH; s = {"gable_l": 1, "gable_r": -1}.get(kind, 0); top = lambda x: h if not s else h * (s * x + w) / RUN                                 # noqa: E731
    for y, surf in ((-T2, OUTER), (T2, INNER)):
        p = [(-w, -.02), (w, -.02)] + ([(w, h)] if s >= 0 else []) + ([(-w, h)] if s <= 0 else [])
        if s:
            q = p[:3] if s > 0 else [p[0], p[1], p[2]]
            low = (-w, 0) if s > 0 else (w, 0); q = [(-w, -.02), (w, -.02), (w, h), low] if s > 0 else [(-w, -.02), (w, -.02), low, (-w, h)]
        else:
            q = p
        quad(M, [(x, y, z) for x, z in (q if y < 0 else q[::-1])], surf)
    quad(M, [(-w, -T2, top(-w)), (w, -T2, top(w)), (w, T2, top(w)), (-w, T2, top(-w))], CORE)


def inner(M, doorway=False, square=False):
    M.room = True
    if square:
        for i in range(4):
            c = [(-T2, -T2), (T2, -T2), (T2, T2), (-T2, T2)]; (a, b), (d, e) = c[i], c[(i + 1) % 4]; quad(M, [(a, b, 0), (d, e, 0), (d, e, K.CLEAR), (a, b, K.CLEAR)], INNER)
    a, t = K.DOOR[0] / 2 + .065, K.DOOR[2] + .07; loop = [(-a, 0), (a, 0), (a, t), (-a, t)] if doorway else None
    w, y = (T2 + .014, T2 + .014) if square else (H2, G.THIN + .014)
    if not square:
        face(M, -G.THIN, loop, INNER, 2, 2); face(M, G.THIN, loop, INNER, 2, 2); F.border(M, G.THIN)
    for lo, hi in ((-.01, .115), (K.CLEAR - .11, K.CLEAR)):
        for x0, x1 in ([(-w, -a), (a, w)] if doorway and lo < 1 else [(-w, w)]):
            beam(M, (x0, -y, lo), (x1, y, hi), WOOD, 0, (0, 1, 2, 3) if square else (0, 1))
    if doorway:
        h, y = K.DOOR[0] / 2, G.THIN + .016
        for s in (-1, 1):
            x0, x1 = sorted((s * h, s * (a + .045))); beam(M, (x0, -y, 0), (x1, y, t), WOOD, 2, (0, 1, 3 if s < 0 else 2))
        beam(M, (-a - .075, -y, K.DOOR[2]), (a + .075, y, t + .075), WOOD, 0, (0, 1, 4))


def gate(M):
    g = K.GATE[2]; beam(M, (-H2, -T2 - .02, g), (H2, T2 + .02, K.CLEAR), WOOD, 0, (0, 1, 4)); beam(M, (-H2 - .27, -T2 - .052, g + .012), (H2 + .27, -T2, g + .285), WOOD, 0, (0, 2, 3, 4, 5))
    for s in (-1, 1):
        x0, x1 = sorted((s * H2, s * (H2 + .19))); beam(M, (x0, -T2 - .036, 0), (x1, -T2, g), WOOD, 2, (0, 2, 3))


def add_all(add):
    H = F.HANG
    add("wall", 1, wall); add("window", 3, window); add("window_open", 3, window, True); add("glass_bit", 40, F.glass_bit); add("wood_bit", 41, F.wood_bit); add("corner", 5, corner); add("quoin", 7, F.quoin, (), True); add("trim", 8, trim); add("door", 9, door, K.DOOR[0], K.DOOR[2]); add("door_wide", 10, door, K.WIDE[0], K.WIDE[2])
    add("door_leaf", 11, leaf, K.DOOR[0] + 2 * H, K.DOOR[2]); add("door_wide_leaf_l", 12, leaf, K.WIDE[0] / 2 + H - .001, K.WIDE[2], True); add("door_wide_leaf_r", 13, lambda M: F.mirrored(M, leaf, K.WIDE[0] / 2 + H - .001, K.WIDE[2], True, True))
    add("floor", 14, floor); add("floor_stairs", 15, floor_stairs); add("stairs", 16, stairs); add("rail", 17, railing, 1.33, 1, 1.0); add("band", 18, band); add("joint", 19, joint); add("base", 20, base); add("base_corner", 21, F.base_corner, True); add("doorstep", 22, steps_old)
    add("roof", 23, roof); add("eaves", 24, eaves); add("eaves_l", 25, verge, -1, True); add("eaves_r", 26, verge, 1, True); add("verge_l", 27, verge, -1); add("verge_r", 28, verge, 1)
    add("ridge", 29, ridge); add("ridge_l", 30, ridge, -.45, 0, -1); add("ridge_r", 31, ridge, 0, .45, 1); add("chimney", 32, chimney)
    for i, n in enumerate(("gable_l", "gable_r", "gable_fill")):
        add(n, 33 + i, gable, n)
    add("inner_wall", 40, inner); add("inner_door", 41, inner, True); add("inner_post", 42, inner, False, True); add("gate", 43, gate); add("floor_cell", 14, floor_cell); add("floor_open", 45, floor_open); add("floor_landing", 46, floor_landing)
    add("rail_long", 47, railing, 3.88, 3); add("rail_end", 48, railing, 1.30, 1)
    for n in G.STEPS:
        add(f"steps_{n}", 50 + n, G.steps, n, True)
    add("ramp", 60, G.ramp, True)
