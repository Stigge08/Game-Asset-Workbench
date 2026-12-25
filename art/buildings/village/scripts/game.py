"""The blocks that only the game's own grid needs: inner walls, the gate, floors that fill a whole square, the railing
round its stairwell and the ways down from a door. Measures from Game03's shared/houses.js; axes as in blocks.py.

A block stands at the place given in export/table.json, not at the middle of the cell, unless it says so here.
"""
import math
from mathutils import Matrix, Vector, noise
import blocks as K
import finished as F
from finished import BOARD, CORE, H2, INNER, IRON, OUTER, PLANK, SLAB, STONE, T2, WOOD

THIN = .07                                                 # half an inner wall
CELL, LOW = K.GRID / 2, .004                               # the strip round a floor lies 4 mm lower, so it never flickers against a beam or a sill
WELL_X, OPEN_Y, LAND_Y, GIRDER = -.05, .27, -.58, .055     # the stairwell in the cells' own frame (Blender's y is the game's -z)


def rails_of_wall(M, x0, x1, t, gap=None):
    """Skirting and head plate on both sides of an inner wall. gap: half the width of a doorway."""
    for s in (-1, 1):
        y0, y1 = sorted((s * (t - .01), s * (t + .013)))
        for a, b in ([(x0, x1)] if gap is None else [(x0, -gap), (gap, x1)]):
            M.piece((a, y0, -.012), (b, y1, .115), WOOD, 0, None, .0015, sides=(0 if s < 0 else 1, 5))
        y0, y1 = sorted((s * (t - .01), s * (t + .018))); M.piece((x0, y0, K.CLEAR - .11), (x1, y1, K.CLEAR + .008), WOOD, 0, None, .002, sides=(0 if s < 0 else 1, 4, 5))


def dry(x, z, d=9):
    """Inside the house little plaster has come off."""
    return .55 * F.damp(x, z)


def inner_wall(M):
    M.room = True; F.sheet(M, -THIN, None, INNER, 4, 4, dry, bulge=.006); F.sheet(M, THIN, None, INNER, 4, 4, dry, bulge=.006); F.border(M, THIN); rails_of_wall(M, -H2, H2, THIN)


def inner_door(M):
    """The same with a doorway of 1.30 x 2.20 in a timber frame; no leaf."""
    M.room = True; w, _, top = K.DOOR; h, a, t, y = w / 2, w / 2 + .065, top + .07, THIN + .016; loop = [(-a, 0), (a, 0), (a, t), (-a, t)]
    F.sheet(M, -THIN, loop, INNER, 5, 5, dry, bulge=.006); F.sheet(M, THIN, loop, INNER, 5, 5, dry, bulge=.006); F.border(M, THIN); rails_of_wall(M, -H2, H2, THIN, a + .045)
    for s in (-1, 1):
        x0, x1 = sorted((s * h, s * (a + .045))); M.piece((x0, -y, -.012), (x1, y, t + .02), WOOD, 2, None, .002, sides=(0, 1, 2, 3))
    M.piece((-a - .075, -y - .004, top), (a + .075, y + .004, t + .075), WOOD, 0, None, .003)


def inner_post(M):
    """Where inner walls meet in the middle of the house."""
    M.room = True; zs = [0, .9, 1.8, K.CLEAR]; ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; g = [[(x * (T2 - .004), y * (T2 - .004), z) for x, y in ring] for z in zs]
    for a, b in zip(g, g[1:]):
        for i in range(4):
            j = (i + 1) % 4; M.flat([M.vert(p, F.damp(H2, p[2])) for p in (a[i], a[j], b[j], b[i])], INNER)
    for z0, z1, e in ((-.012, .115, .013), (K.CLEAR - .11, K.CLEAR + .008, .018)):
        r = T2 + e; M.piece((-r, -r, z0), (r, r, z1), WOOD, 0, None, .001, sides=(0, 1, 4, 5)); M.piece((-r, -r, z0), (r, r, z1), WOOD, 1, None, .001, sides=(2, 3))


def gate(M):
    """All that a gateway has besides its two posts: a lining under the beam, boards on the face of posts and beam, and the pins its leaves once hung on. The whole 2.70 x 2.70 is free."""
    g = K.GATE[2]; M.piece((-H2, -T2 - .02, g), (H2, T2 + .02, K.CLEAR + .004), WOOD, 0, None, 0, sides=(0, 1, 4))
    for s in (-1, 1):
        x0, x1 = sorted((s * H2, s * (H2 + .19))); M.piece((x0, -T2 - .036, -.02), (x1, -T2 + .002, g + .02), WOOD, 2, None, .003, sides=(0, 2, 3, 4, 5))
        for z in (.42, 2.18):
            M.piece((s * (H2 + .055) - .028, -T2 - .060, z - .10), (s * (H2 + .055) + .028, -T2 - .034, z + .10), IRON, 2, None, .001, sides=(0, 2, 3, 4, 5)); M.piece((s * (H2 + .055) - .015, -T2 - .105, z - .02), (s * (H2 + .055) + .015, -T2 - .055, z + .11), IRON, 2, None, .001)
    M.piece((-H2 - .27, -T2 - .052, g + .012), (H2 + .27, -T2 + .002, g + .285), WOOD, 0, None, .006, sides=(0, 2, 3, 4, 5))


def border_strip(M, x0, x1, y0, y1, inner):
    """Half a beam along the edge of a square, with one board on it. inner: the side that looks into the bay, 0 -y, 1 +y, 2 -x, 3 +x."""
    al = 0 if inner < 2 else 1; M.piece((x0, y0, -LOW - .02), (x1, y1, -LOW), BOARD, al, None, 0, sides=(5,)); M.piece((x0, y0, -K.BAND + LOW), (x1, y1, -.02), WOOD, al, None, 0, sides=(4, inner))


def girder(M, lo, hi, along, sides):
    """The beams round the stairwell. The one along it runs through the whole square, so the joists of both sides end on it."""
    M.piece((*lo, -.245), (*hi, -.003), WOOD, along, None, .002, sides=sides)


def floor_cell(M):
    """A whole square of 3.00. Origin at its middle, top at 0."""
    M.room = True; h, c = H2, CELL; F.deck(M, -h, h, -h, h, 3, 3); F.loose(M, ((2, -1.08, .54), (9, -.54, 1.08), (12, -1.08, 0)))
    border_strip(M, -c, c, h, c, 0); border_strip(M, -c, c, -c, -h, 1); border_strip(M, h, c, -h, h, 2); border_strip(M, -c, -h, -h, h, 3)


def floor_open(M):
    """The square over the foot of the stairs."""
    M.room = True; h, c, x, y, g = H2, CELL, WELL_X, OPEN_Y, GIRDER; F.deck(M, x, h, -h, h, 1, 3); F.deck(M, -h, x, y, h, 1, 1); F.loose(M, ((9, -1.08, .54),))
    border_strip(M, -c, c, h, c, 0); border_strip(M, x, c, -c, -h, 1); border_strip(M, h, c, -h, h, 2); border_strip(M, -c, -h, y, h, 3)
    girder(M, (x, -c), (x + g, h + .01), 1, (2, 3, 4)); girder(M, (-h, y), (x + g, y + g), 0, (0, 1, 4))


def floor_landing(M):
    """The square where the stairs arrive."""
    M.room = True; h, c, x, y, g = H2, CELL, WELL_X, LAND_Y, GIRDER; F.deck(M, x, h, -h, h, 1, 3); F.deck(M, -h, x, -h, y, 1, 1); F.loose(M, ((10, -.54, 1.08),))
    border_strip(M, x, c, h, c, 0); border_strip(M, -c, c, -c, -h, 1); border_strip(M, h, c, -h, h, 2); border_strip(M, -c, -h, -h, y, 3)
    girder(M, (x, -h - .01), (x + g, c), 1, (2, 3, 4)); girder(M, (-h, y - g), (x + g, y), 0, (0, 1, 4))


def railing(M, length, bays, high=.95):
    """Origin at the middle of its foot."""
    M.room = True; w = length / 2; at = [-w + .04 + (length - .08) * i / bays for i in range(bays + 1)]
    for x in at:
        M.piece((x - .04, -.04, -.006), (x + .04, .04, high - .055), WOOD, 2, None, .002, sides=(0, 1, 2, 3))
    M.piece((-w, -.045, high - .06), (w, .045, high), PLANK, 0, None, .001)
    for a, b in zip(at, at[1:]):
        M.piece((a + .03, -.022, .10), (b - .03, .022, .16), WOOD, 0, None, .002, sides=(0, 1, 4, 5)); n = round((b - a) / .20)
        for i in range(1, n):
            x = a + (b - a) * i / n; M.piece((x - .017, -.016, .15), (x + .017, .016, high - .055), WOOD, 2, None, .003, sides=(0, 1, 2, 3))


STEPS = (2, 3, 4, 6, 8)                                    # how many treads there are to choose from
DOWN = 1.8                                                 # how far out they reach


def steps(M, n, far=False):
    """n stone treads, 1.70 wide, falling 0.176 m each along the game's slope of 1.8 m, whose line runs through their middles. The game scales the height a little."""
    r, w, d, rise = M.r, .85, DOWN / n, K.RISE; low = -1.3 * n * rise; y = lambda k: -T2 - k * d                             # noqa: E731
    for i in range(n):
        z, y1, y0 = -(i + .5) * rise, y(i), y(i + 1); face = min(.15, rise - .02); cut = [-w, w] if far else [-w, r.uniform(-.38, -.16), r.uniform(.14, .40), w] if i % 2 else [-w, r.uniform(-.12, .14), w]
        for a, b in zip(cut, cut[1:]):                     # two or three stones to a tread, joints staggered
            out, up, row = (0, 0, []) if far else (r.uniform(-.012, .010), r.uniform(-.004, .004), []); gap = 0 if far else .004
            for x in (a + gap * (a > -w), b - gap * (b < w)):
                dip = 0 if far else .008 * max(0, 1 - (x / .65) ** 2); c = 0 if far else r.uniform(.012, .030); g = y0 - .012 + out
                p = [(x, y1 + (.03 if i else 0), z), (x, g + c, z - dip + up), (x, g + (0 if far else r.uniform(-.004, .004)), z - dip + up - c), (x, y0 - .004, z - face)]; row.append([M.vert(q, .3) for q in (p[:2] + p[3:] if far else p)])
            for k in range(len(row[0]) - 1):
                M.flat([row[0][k], row[0][k + 1], row[1][k + 1], row[1][k]], SLAB, .17 * i + .31 * a)
            if not far:
                M.flat(row[0][::-1], SLAB); M.flat(row[1], SLAB)
        for s in (-1, 1):
            e = .0 if far else .02; q = [M.vert(p, .3) for p in ((s * (w - e), y0 + .01, low), (s * (w - e), y1 + .01, low), (s * (w - e), y1 + .01, z - .05 * (not far)), (s * (w - e), y0 + .01, z - .05 * (not far)))]; M.flat(q if s > 0 else q[::-1], STONE)
        bottom = low if i == n - 1 else z - rise - .05; M.flat([M.vert(p, .3) for p in ((-w + .02, y0 + .01, bottom), (w - .02, y0 + .01, bottom), (w - .02, y0 + .01, z - face + .01), (-w + .02, y0 + .01, z - face + .01))], STONE)


def ramp(M, far=False):
    """Way up to the gate: laid stone, worn into two tracks and half grown over. It falls 1.0 over 2.70; the game scales its height to the land."""
    nx, ny = (1, 2) if far else (7, 6); w, long, r = H2, 1.5 * DOWN, M.r; g = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            e = 0 < i < nx and 0 < j < ny; x = -w + 2 * w * i / nx + (r.uniform(-.07, .07) if e else 0 if far else -r.uniform(0, .05) * (1 if i else -1) if j and i in (0, nx) else 0); t = j / ny + (r.uniform(-.03, .03) if e else -r.uniform(0, .025) if j == ny and not far else 0); track = max(0, 1 - ((abs(x) - .78) / .34) ** 2)
            row.append(M.vert((x, -T2 - long * t, -t + (r.uniform(-.012, .022) - .035 * track if e else 0)), .62 if far else .72 - .42 * track + (.25 if not 0 < i < nx else 0)))
        g.append(row)
    for a, b in zip(g, g[1:]):
        for i in range(nx):
            M.flat([b[i], b[i + 1], a[i + 1], a[i]], STONE)
    for k, s in ((0, -1), (nx, 1)):
        for a, b in zip(g, g[1:]):
            p, q = M.v[a[k]], M.v[b[k]]; f = [M.vert(v, .7) for v in ((q.x, q.y, -1.3), (p.x, p.y, -1.3), p, q)]; M.flat(f if s > 0 else f[::-1], STONE)
    for a, b in zip(g[-1], g[-1][1:]):
        p, q = M.v[a], M.v[b]; M.flat([M.vert(v, .7) for v in ((p.x, p.y, -1.3), (q.x, q.y, -1.3), q, p)], STONE)


def add_all(add):
    add("inner_wall_whole", 40, inner_wall); add("inner_door_whole", 41, inner_door); add("inner_post_whole", 42, inner_post); add("gate_whole", 43, gate)
    add("floor_cell_whole", 14, floor_cell); add("floor_open_whole", 45, floor_open); add("floor_landing_whole", 46, floor_landing); add("rail_long_whole", 47, railing, 3.88, 3); add("rail_end_whole", 48, railing, 1.30, 1)
    for n in STEPS:
        add(f"steps_{n}_whole", 50 + n, steps, n)
    add("ramp_whole", 60, ramp)
