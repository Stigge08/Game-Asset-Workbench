"""Finished blocks of the village kit, near level: wall, window, corner and quoin, whole and damaged.

    blender -b --factory-startup --python art/buildings/village/scripts/finished.py [-- --review <folder>]

Same names, origins, sizes and openings as the grey blocks (blocks.py). Every face carries a surface number, so one
material draws them all; `outer` becomes stone, plaster or boards per house. Vertex colour: R shade in nooks,
G faces a room, B wear (how readily the plaster has come off there), A clean (1) or streaked by rain (0).
"""
import json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
from mathutils import Matrix, Vector, geometry, noise
from mathutils.bvhtree import BVHTree
import blocks as K
import roofing

HERE = Path(__file__).resolve().parents[1]
OUTER, INNER, WOOD, PAINT, CORE, STONE, GLASS, IRON, SLAB, PLANK, BOARD, COVER = range(12)
TILE, H2, T2 = 3.0, K.LEN / 2, K.POST / 2
PIECES = {n: json.loads((HERE / f"surfaces/{n}/pieces.json").read_text())["pieces"] for n in ("stone", "boards")}


class Mesh:
    def __init__(self, seed):
        self.v, self.f, self.uv, self.s, self.wear, self.r, self.run = [], [], [], [], {}, random.Random(seed), None; self.peel = random.Random(seed + 500); self.room = False; self.below = False; self.ground = True

    def vert(self, p, wear=0.0):
        self.v.append(Vector(p)); self.wear[len(self.v) - 1] = wear
        return len(self.v) - 1

    def face(self, ids, uv, surf):
        self.f.append(ids); self.uv.append(uv); self.s.append(surf)

    def flat(self, ids, surf, shift=0.0):
        """Projected straight on, in metres, so the pattern runs on into the next block."""
        a, b, c = (self.v[i] for i in ids[:3]); n = (b - a).cross(c - a); k = max(range(3), key=lambda i: abs(n[i])); q = []
        for i in ids:
            p = self.v[i]
            q.append(((p.x if n.y < 0 else -p.x) / TILE + shift, p.z / TILE) if k == 1 else ((p.y if n.x > 0 else -p.y) / TILE + shift, p.z / TILE) if k == 0 else (p.x / TILE + shift, p.y / TILE + .21))
        self.face(ids, q, surf)

    def piece(self, lo, hi, surf, along=2, m=None, jitter=.004, chamfer=0.0, sides=(0, 1, 2, 3, 4, 5), whole=False):
        """A beam, bar, board or stone. Wood shows one board of the texture with the grain along it; stone shows one stone."""
        r = self.r; lo, hi = Vector(lo), Vector(hi); m = m or Matrix(); d = hi - lo
        wide = min(d[a] for a in range(3) if a != along) if whole else sorted(d)[1]; fit = PIECES["boards"]; fit = [p for p in fit if p[2] >= wide] or [max(fit, key=lambda p: p[2])]
        worn = self.peel.random() if surf == PAINT and not whole else .3                                            # how far the paint of this board has gone
        q = r.choice(PIECES["stone"] if surf == STONE else fit); off = r.random()
        c = [Vector((lo.x if i & 1 == 0 else hi.x, lo.y if i & 2 == 0 else hi.y, lo.z if i & 4 == 0 else hi.z)) + Vector(r.uniform(-jitter, jitter) for _ in range(3)) for i in range(8)]
        quads = [((0, 1, 5, 4), 1, -1), ((3, 2, 6, 7), 1, 1), ((2, 0, 4, 6), 0, -1), ((1, 3, 7, 5), 0, 1), ((2, 3, 1, 0), 2, -1), ((4, 5, 7, 6), 2, 1)]
        for k in sides:
            ids, ax, _ = quads[k]; ids = [self.vert(m @ c[i], worn) for i in ids]; pts = [c[i] for i in quads[k][0]]; u, v = [a for a in range(3) if a != ax]; uv = []
            if v != along and u == along:
                u, v = v, u
            for p in pts:
                a, b = (p[u] - lo[u]) / max(d[u], 1e-6), p[v] - lo[v]
                if surf == STONE:
                    ku, kv = min(1, d[u] / (q[2] * .84)), min(1, d[v] / (q[3] * .80)); uv.append(((q[0] + q[2] * (.5 + .84 * ku * (a - .5))) / TILE, (q[1] + q[3] * (.5 + .80 * kv * (b / max(d[v], 1e-6) - .5))) / TILE))
                elif whole or surf in (SLAB, IRON):                              # a leaf of several boards, at true size
                    uv.append((off + (p[u] - lo[u]) / TILE, off + b / TILE))
                else:
                    w = min(1, d[u] / q[2]); uv.append(((q[0] + q[2] * (.07 + .86 * (a * w + (1 - w) * .5))) / TILE, off + b / TILE))
            self.face(ids, uv, surf)

    def build(self, name):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); layer = me.uv_layers.new(name="UVMap"); uv = [c for q in self.uv for c in q]
        layer.data.foreach_set("uv", [x for c in uv for x in c]); sa = me.attributes.new("_SURFACE", "FLOAT", "FACE"); sa.data.foreach_set("value", [float(s) for s in self.s])
        me.update(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(32))
        # shade in nooks: rays against the block itself and the floor it stands on
        tris = [t for f in self.f for t in ([f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])])]; bvh = BVHTree.FromPolygons(self.v, tris); r = random.Random(1); dirs = []
        while len(dirs) < 48:
            d = Vector(r.gauss(0, 1) for _ in range(3)).normalized(); dirs.append(d)
        col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER"); val = []
        for p, s in zip(me.polygons, self.s):
            for i in p.vertices:
                o = self.v[i] + p.normal * .004; o = o.lerp(p.center, .02); hit = n = 0
                for d in dirs:
                    w = d.dot(p.normal)
                    if w <= .05:
                        continue
                    n += w; h = bvh.ray_cast(o, d, .5)
                    if h[0] is not None:
                        hit += w * (1 - h[3] / .5) ** .5
                    elif self.ground and d.z < 0 <= o.z and o.z / -d.z < .5:
                        hit += w * (1 - (o.z / -d.z) / .5) * .5
                val.append((max(.80 if s == INNER else .78 if s == OUTER and name.endswith("_far") else .30, 1 - .95 * hit / n), 1.0 if self.room or s == INNER or (self.below and p.normal.z < -.2) or (p.center.y > T2 - .02 and p.normal.y > .5) else 0.0, min(1, self.wear[i]), 1 - (self.run(self.v[i]) if self.run and s == OUTER else 0)))
        col.data.foreach_set("color", [x for c in val for x in c]); me.validate(clean_customdata=False)
        return me


def outline(seed, big, top, low, calm=0):
    """A ragged hole that only grows outwards from the promised opening, as offsets per course. `big` = (side, height, reach) of the
    largest bite, `top` and `low` = (x, reach) of the bites into the lintel zone and the sill; `calm` keeps one side nearly straight."""
    r = random.Random(seed); w, z0, z1 = K.HOLE; h = w / 2; side = []
    for s in (1, -1):
        n = 6; z = [z0 + (z1 - z0) * (i + (r.uniform(-.25, .25) if 0 < i < n else 0)) / n for i in range(n + 1)]; q = []
        for i in range(n):
            m = (z[i] + z[i + 1]) / 2; x = r.uniform(.03, .05 if s == calm else .13)
            if s == big[0]:
                x += big[2] * max(0, 1 - ((m - big[1]) / .75) ** 2)
            x = min(x, .62); q += [(s * (h + x + r.uniform(-.01, .02)), z[i] + .015), (s * (h + x + r.uniform(-.02, .05)), z[i + 1] - r.uniform(.015, .05))]
        side.append(q)
    def ridge(base, peak, reach, sign, xs):
        q = []
        for i, x in enumerate(xs):                         # snapped at uneven lengths
            q.append((x, base + sign * (.02 + reach * max(0, 1 - abs(x - peak) / .75) + (r.uniform(.04, .09) if i % 2 else 0))))
        return q
    f = [.52, .40, .24, .10, -.08, -.22, -.38, -.52]; j = lambda: [x + r.uniform(-.03, .03) for x in f]              # noqa: E731
    return side[0] + ridge(z1, *top, 1, j()) + side[1][::-1] + ridge(z0, *low, -1, j()[::-1])


def inside(p, loop):
    x, y, c = p[0], p[1], False
    for (a, b), (d, e) in zip(loop, loop[1:] + loop[:1]):
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a:
            c = not c
    return c


def sheet(M, y, hole, surf, cols, rows, wear, keep=.09, bulge=.012, halo=0):
    """One face of a panel at depth y, with an optional hole. The border stays exact, so it meets the corners."""
    pts, edge = [], []
    for i in range(cols):
        pts.append((-H2 + K.LEN * i / cols, 0))
    for i in range(rows):
        pts.append((H2, K.CLEAR * i / rows))
    for i in range(cols):
        pts.append((H2 - K.LEN * i / cols, K.CLEAR))
    for i in range(rows):
        pts.append((-H2, K.CLEAR * (1 - i / rows)))
    n = len(pts); edge = [(i, (i + 1) % n) for i in range(n)]
    if hole:
        k = len(pts); pts += hole; edge += [(k + i, k + (i + 1) % len(hole)) for i in range(len(hole))]
    for i in range(1, cols):
        for j in range(1, rows):
            p = (-H2 + K.LEN * i / cols + M.r.uniform(-.05, .05), K.CLEAR * j / rows + M.r.uniform(-.05, .05))
            if not hole or (not inside(p, hole) and min(math.dist(p, q) for q in hole) > keep):
                pts.append(p)
    if halo:                                               # a loose ring around the hole, so the wear can end close to it
        for hx, hz in hole[1::3] if len(hole) > 4 else [q for a, b in zip(hole, hole[1:] + hole[:1]) for q in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))]:
            e = Vector((hx, (hz - 1.4) * .8)).normalized() * halo; p = (hx + e.x, hz + e.y)
            if abs(p[0]) < H2 - .08 and .08 < p[1] < K.CLEAR - .08 and not inside(p, hole) and min(math.dist(p, q) for q in pts) > .10:
                pts.append(p)
    co, _, tri, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in pts], edge, [], 1, 1e-6); s = -1 if y < 0 else 1; ids = []
    for c in co:
        b = min(H2 - abs(c.x), c.y, K.CLEAR - c.y); near = min((math.dist(c, q) for q in hole), default=9) if hole else 9
        d = bulge * min(1, b / .3) * min(1, near / .2) * noise.noise(Vector((c.x * 1.3, c.y * 1.3, 7.7 * s + M.r.seed_ if hasattr(M.r, "seed_") else 7.7 * s)))
        ids.append(M.vert((c.x, y + d, c.y), wear(c.x, c.y, near)))
    for t in tri:
        c = sum((co[i] for i in t), Vector((0, 0))) / 3
        if hole and inside(c, hole):
            continue
        a, b, d = (co[i] for i in t); ccw = (b - a).cross(d - a) > 0; t = list(t) if ccw == (y < 0) else list(t)[::-1]
        M.flat([ids[i] for i in t], surf, .5)                                    # half a tile on, as the posts beside it stand 1.5 m away


def rim(M, rings, surfs, wear=1.0):
    """The thickness of the wall around a hole; rings run from outside to inside with equal point counts."""
    k = [[M.vert(p, wear) for p in q] for q in rings]; n = len(k[0])
    for a, b, s in zip(k, k[1:], surfs):
        for i in range(n):
            j = (i + 1) % n; M.flat([a[i], a[j], b[j], b[i]], s, .13 * (i % 7))


def border(M, t=T2):
    for ids in (((-H2, -t, 0), (-H2, t, 0), (H2, t, 0), (H2, -t, 0)), ((-H2, -t, K.CLEAR), (H2, -t, K.CLEAR), (H2, t, K.CLEAR), (-H2, t, K.CLEAR)),
                ((-H2, t, 0), (-H2, -t, 0), (-H2, -t, K.CLEAR), (-H2, t, K.CLEAR)), ((H2, -t, 0), (H2, t, 0), (H2, t, K.CLEAR), (H2, -t, K.CLEAR))):
        M.flat([M.vert(p, 1) for p in ids], CORE)


def damp(x, z, d=9):
    """Losses low on the wall and at its edges. Depends on the height alone at the edge, so it runs on into the corner."""
    k = min(1, max(0, (H2 - abs(x)) / .4)); n = k * noise.noise(Vector((x * 1.1, z * 1.1, 3))) + (1 - k) * .12
    return max(0, .62 * (1 - z / .95) * (1 + .9 * n), .13 + .26 * n)


def torn(x, z, d):
    """Around a break: a narrow rim everywhere and a few long tongues, so most of the plaster stays."""
    n = noise.noise(Vector((x * 1.5 + 4, z * 1.5, 9))); return max(damp(x, z), min(1, 1.15 - d / (.13 + .42 * max(0, n + .12))))


def broken_wall(M, seed, big, top, low, calm=0, stones=5):
    f = outline(seed, big, top, low, calm); r = M.r; n = len(f); cx, cz = 0, 1.4
    def out(p, k):                                         # moved away from the middle of the opening
        d = Vector((p[0] - cx, (p[1] - cz) * .8)).normalized(); return min(H2 - .04, max(-H2 + .04, p[0] + d.x * k)), min(K.CLEAR - .04, max(.06, p[1] + d.y * k))
    b = [out(p, r.uniform(.0, .07)) for p in f]; m = [out(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), r.uniform(-.004, .03)) for p, q in zip(f, b)]
    sheet(M, -T2, f, OUTER, 4, 4, torn, halo=.21); sheet(M, T2, b, INNER, 3, 3, torn); border(M)
    at = lambda q, y: [(x, y + r.uniform(-.03, .03) * (abs(y) < .1), z) for x, z in q]                                 # noqa: E731
    rim(M, [at(f, -T2), at(m, -.01), at(b, T2)], (CORE, CORE)); k = [i for i in range(12) if i % 2 == 0] + [i for i in range(20, 32) if i % 2 == 0]
    for i in r.sample(k, stones):                          # single stones left sticking out, seated in the break
        (x, z), (x2, z2) = m[i], m[(i + 1) % n]; s = 1 if x > 0 else -1; e = min(abs(x), abs(x2)); y = r.uniform(-.11, 0); l, h = r.uniform(.09, .15), r.uniform(.07, .11); lo, hi = max(h_open, e - r.uniform(.05, .10)), e + .09
        zz = (z + z2) / 2 - h / 2; M.piece((min(s * lo, s * hi), y, zz), (max(s * lo, s * hi), y + l, zz + h), CORE, 0, Matrix.Translation((0, 0, zz)) @ Matrix.Rotation(r.uniform(-.10, .10), 4, "X") @ Matrix.Translation((0, 0, -zz)), .016)
    return f


h_open = K.HOLE[0] / 2 + .02


def wall_whole(M):
    M.run = lambda p: .85 * max(0, (p.z - 1.9) / .85)                                                              # noqa: E731
    sheet(M, -T2, None, OUTER, 6, 6, damp, bulge=.022); sheet(M, T2, None, INNER, 4, 4, damp, bulge=0); border(M)


def shutter(M, m, w, h):
    """Board leaf with two ledges; the hinge side is at x = 0, the leaf runs to x = w, its face towards -y."""
    M.piece((0, -.028, 0), (w, 0, h), PAINT, 2, m, .003, whole=True)
    for z in (.16, h - .26):
        M.piece((.03, -.052, z), (w - .03, -.028, z + .10), PAINT, 0, m, .003, sides=(0, 2, 3, 4, 5))
    for z in (.19, h - .23):                               # iron strap, and the pin in the wall it hangs on
        M.piece((-.02, -.058, z), (w * .66, -.052, z + .030), IRON, 0, m, .001, sides=(0, 3, 4, 5)); M.piece((-.030, -.066, z - .025), (.000, .03, z + .055), IRON, 2, m, .001, sides=(0, 2, 3, 4, 5))


def mirrored(M, fn, *a):
    k = len(M.f); fn(M, *a)
    for i in range(k, len(M.f)):
        M.f[i], M.uv[i] = M.f[i][::-1], M.uv[i][::-1]


def window_whole(M, broken=False):
    """`broken`: glass, bars, middle post and the frame's lower rail are out and the sill is clear; sides and top of the frame stay, with what is stuck in them."""
    M.run = lambda p: max(0, 1 - (abs(p.x) / 1.1) ** 2) * max(0, 1 - (.95 - p.z) / .75) if p.z < 1.02 else .85 * max(0, (p.z - 1.9) / .85)       # noqa: E731
    w, z0, z1 = K.WINDOW; h, e = w / 2, .05; loop = [(-h, z0), (h, z0), (h, z1), (-h, z1)]; inn = [(-h - e, z0), (h + e, z0), (h + e, z1 + .03), (-h - e, z1 + .03)]
    sheet(M, -T2, loop, OUTER, 6, 6, lambda x, z, d: max(damp(x, z), .30 * (1 - d / .35)), bulge=.018); sheet(M, T2, inn, INNER, 5, 5, damp, bulge=0, halo=.16); border(M)
    at = lambda q, y: [(x, y, z) for x, z in q]                                                                    # noqa: E731
    rim(M, [at(loop, -T2), at(loop, .03), at(inn, T2)], (OUTER, INNER), .1)
    a, b, t = -.02, .04, .065                              # frame, middle post, bars
    for lo, hi, al in (((-h, a, z0), (-h + t, b, z1), 2), ((h - t, a, z0), (h, b, z1), 2), ((-h + t, a, z0), (h - t, b, z0 + t), 0), ((-h + t, a, z1 - t), (h - t, b, z1), 0), ((-.045, a - .012, z0 + t), (.045, b, z1 - t), 2)):
        k = len(M.v), len(M.f); M.piece(lo, hi, WOOD, al, None, .002, sides=(0, 1, 2, 3, 4, 5) if al == 2 and lo[0] == -.045 else (0, 1, 3) if lo[0] == -h else (0, 1, 2) if al == 2 else (0, 1, 5) if lo[2] == z0 else (0, 1, 4))
        if broken and (lo[0] == -.045 or (al == 0 and lo[2] == z0)):
            undone(M, k)
    k = len(M.v), len(M.f)
    for s in (-1, 1):
        x0, x1 = sorted((s * .045, s * (h - t))); M.piece((x0, -.006, z0 + .80), (x1, .026, z0 + .83), WOOD, 0, None, .001, sides=(0, 1, 4, 5))
        q = [M.vert(p) for p in ((x0, .01, z0 + t), (x1, .01, z0 + t), (x1, .01, z1 - t), (x0, .01, z1 - t))]; M.flat(q, GLASS)
    if broken:
        undone(M, k); stuck(M, h - t, z1 - t)
    M.piece((-h - .19, -T2 - .022, z1 - .005), (h + .23, -T2 + .08, z1 + .215), WOOD, 0, Matrix.Translation((0, 0, z1)) @ Matrix.Rotation(.010, 4, "Y") @ Matrix.Translation((0, 0, -z1)), .024, sides=(0, 2, 3, 4, 5)); M.piece((-h - .18, T2 - .06, z1 + .03), (h + .15, T2 + .015, z1 + .19), WOOD, 0, None, .006, sides=(1, 2, 3, 4, 5))
    M.piece((-h - .09, -T2 - .055, z0 - .085), (h + .08, .0, z0 + .004), SLAB, 0, None, .009, sides=(0, 2, 3, 4, 5))
    for s, deg in ((-1, 5), (1, 11)):
        m = Matrix.Translation((s * (h + .035), -T2 - .012, z0 + .03)) @ (Matrix.Rotation(math.radians(-deg), 4, "Z") if s > 0 else Matrix.Diagonal((-1, 1, 1, 1)) @ Matrix.Rotation(math.radians(-deg), 4, "Z"))
        (shutter if s > 0 else lambda *q: mirrored(q[0], shutter, *q[1:]))(M, m, .57, z1 - z0 - .06)


def undone(M, k):
    """Takes back what was made since `k` = (points, faces), so all that stays has the same boards and grain as in the whole block."""
    for i in range(k[0], len(M.v)):
        M.wear.pop(i, None)
    del M.v[k[0]:], M.f[k[1]:], M.uv[k[1]:], M.s[k[1]:]


def stuck(M, x, z):
    """What is left in the frame: the splintered end of the post under the top, and glass in the upper corners and along the top. At most 7 cm into the opening."""
    e = [M.vert((sx * .045, y, z)) for sx, y in ((-1, -.032), (1, -.032), (1, .04), (-1, .04))]; q = [M.vert(p) for p in ((-.043, -.030, z - .008), (.030, -.026, z - .070), (.044, .036, z - .020), (-.012, .038, z - .034))]
    for i in range(4):
        j = (i + 1) % 4; M.flat([e[j], e[i], q[i], q[j]], WOOD, .3)
    M.flat(q[::-1], WOOD, .3)
    for p in (((-x, z - .34), (-x + .030, z - .11), (-x + .29, z), (-x, z)), ((x, z - .19), (x, z), (x - .13, z), (x - .028, z - .05)), ((-.10, z), (-.21, z), (-.185, z - .068)), ((.31, z), (.07, z), (.13, z - .045)), ((.375, z), (.33, z), (.345, z - .022))):
        for q in (p, p[::-1]):                             # seen from both sides; points of their own, or one side is dropped as a double
            M.flat([M.vert((a, .01, b)) for a, b in q], GLASS)


def glass_bit(M):
    """One piece of a broken pane, 10 cm: the burst scales it (window_break.json)."""
    M.flat([M.vert(p) for p in ((-.052, 0, -.040), (.050, 0, -.028), (.012, 0, .056))], GLASS)


def wood_bit(M):
    """A splintered length of bar or frame, 20 cm, sharp at both ends."""
    a, b = [M.vert(p) for p in ((-.022, -.015, -.12), (.022, -.015, -.035), (.004, .017, -.060))], [M.vert(p) for p in ((-.022, -.015, .030), (.022, -.015, .125), (.004, .017, .055))]
    for i in range(3):
        j = (i + 1) % 3; M.flat([a[i], a[j], b[j], b[i]], WOOD, .2 * i)
    M.flat(a[::-1], CORE); M.flat(b, CORE)


def window_break():
    """The burst: where each piece of glass and wood starts and how it flies, in glTF axes in the window block's space, for something that comes from outside.
    The game plays the list; from the room outwards it turns the z of `speed` round. Reference: workbench/src/window-break.ts."""
    w, z0, z1 = K.WINDOW; h, t = w / 2, .065; r = random.Random(12); out = []
    def add(node, x, z, size, turn=0.0, hit=(0, 1.45)):
        near = math.exp(-((x - hit[0]) ** 2 + (z - hit[1]) ** 2) / .16); fall = math.sqrt(2 * max(z - z0, .05) / 9.81)
        ahead = max(.9 + 3.0 * near * r.uniform(.6, 1.1), .24 / fall)                       # clear of the sill before it has fallen that far
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        out.append({"node": node, "at": [round(x, 3), round(z, 3), -.01], "turn": round(turn, 2), "size": [round(v, 2) for v in size], "speed": [round(x * 1.3 + r.gauss(0, .35), 2), round(r.uniform(-.2, 1.1) * (.4 + near), 2), round(-ahead, 2)],
                    "axis": [round(v, 2) for v in d], "spin": round(r.uniform(4, 15), 1)})
    for s in (-1, 1):                                       # each half of the pane in 4 x 6 fields
        for i in range(4):
            for j in range(6):
                x = s * (.045 + (h - t - .045) * (i + r.uniform(.3, .7)) / 4); z = z0 + t + (z1 - z0 - 2 * t) * (j + r.uniform(.3, .7)) / 6
                k = r.random(); a, b = (r.uniform(.45, .85), r.uniform(1.6, 3.0)) if k < .6 else (r.uniform(.4, .8), r.uniform(.4, .9)) if k < .82 else (r.uniform(1.6, 2.3), r.uniform(1.7, 2.6)); add("glass_bit", x, z, (a * r.choice((-1, 1)), b, 1), r.uniform(0, 6.28))      # slivers, chips, a few large ones
    for k in range(6):                                      # the post, the two bars, the lower rail
        add("wood_bit", 0, z0 + .16 + .19 * k, (r.uniform(1.3, 2), r.uniform(.8, 1.7), 1.5))
    for s in (-1, 1):
        for k in range(2):
            add("wood_bit", s * (.17 + .24 * k), z0 + .815, (.8, r.uniform(.7, 1.5), .9), 1.571)
        for k in range(3):
            add("wood_bit", s * (.10 + .17 * k), z0 + .05, (r.uniform(.8, 1.5), r.uniform(.6, 1.4), 1.4), 1.571)
    return {"note": "The burst of a breaking window. glTF axes, metres and seconds, in the space of the block `window` (+z out of the house), for a blow from outside; from inside turn the z of speed round. Start: at, turned by turn about z, scaled by size. Then it flies with speed under gravity, turning spin radians a second about axis, lands flat on the floor and stays there until the game takes it away. Swap window for window_open at the same moment.",
            "gravity": 9.81, "whole": "window", "broken": "window_open", "pieces": out}


def window_damaged(M, seed):
    """The bite took the right side: on the left hang a shutter, half the frame, and the ends of the sill and the lintel."""
    broken_wall(M, seed, (1, 1.55, .46), (.30, .22), (.35, .20), calm=-1, stones=4); w, z0, z1 = K.WINDOW; h, o = w / 2, K.HOLE[0] / 2
    tilt = lambda x, z, deg: Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(deg), 4, "Y") @ Matrix.Translation((-x, 0, -z))        # noqa: E731
    M.piece((-h - .19, -T2 - .022, z1 - .005), (-o - .025, -T2 + .16, z1 + .215), WOOD, 0, None, .02); M.piece((o + .10, -T2 - .03, z1 + .03), (o + .42, -T2 + .06, z1 + .24), WOOD, 0, tilt(o + .3, z1, 7), .02)
    M.piece((-h - .09, -T2 - .055, z0 - .085), (-o - .022, .0, z0 + .004), SLAB, 0, None, .016)
    M.piece((-o - .092, -.03, z0), (-o - .025, .04, z0 + .86), WOOD, 2, tilt(-o - .04, z0, -1.5), .008); M.piece((-o - .088, -.028, z0 + .84), (-o - .050, .035, z0 + 1.02), WOOD, 2, tilt(-o - .04, z0, -1.5), .010)       # the jamb, split at the top
    m = tilt(-h - .04, z0 + .2, -9) @ Matrix.Translation((-h - .05, -T2 - .012, z0 + .03)) @ Matrix.Diagonal((-1, 1, 1, 1)) @ Matrix.Rotation(math.radians(-7), 4, "Z"); mirrored(M, shutter, m, .54, z1 - z0 - .06)


BITES = ((.62, -1, -1, .62), (1.78, -1, -1, .80), (2.62, 1, -1, .45))


def corner(M, bites):
    """A pier. Bites are (height, side x, side y, size): pieces shot off its edges. The house's outside corner is -x, -y;
    between two panels the block is turned like them, so its +y side faces the room and is plastered."""
    M.run = lambda p: .85 * max(0, (p.z - 1.9) / .85)                                                              # noqa: E731
    lev = [0] + [K.HEIGHT * i / 9 for i in range(1, 9)] + [K.HEIGHT]; ring = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]; row = []
    if bites:
        lev = sorted({0, K.HEIGHT, *(round(z + s * d, 3) for z, _, _, d in bites for s in (-.58, -.36, 0, .30, .52))})
    for z in lev:
        q = []; g = [M.r.uniform(.75, 1.1) for _ in ring]
        for (x, y), rnd in zip(ring, g):
            p = Vector((x * T2, y * T2, z)); hurt = 0
            for bz, sx, sy, d in bites:
                f = min(1, 2.6 * max(0, 1 - abs(z - bz) / (d * .57))) * rnd
                if f > .05 and 0 < z < K.HEIGHT and x in (sx, 0) and y in (sy, 0):
                    big = x == sx and y == sy; k = (.17 if big else .055) * f; p.x -= sx * k * (x != 0); p.y -= sy * k * (y != 0); hurt = 1
            q.append((p, hurt))
        row.append(q)
    for a, b in zip(row, row[1:]):
        for i in range(8):
            j = (i + 1) % 8; q = (a[i], a[j], b[j], b[i]); n = sum(c[1] for c in q)
            M.flat([M.vert(p, max(damp(H2, p.z), .9 if h else 0)) for p, h in q], CORE if n >= 2 else INNER if i in (4, 5) else OUTER)
    for q, s in ((row[0], -1), (row[-1], 1)):
        ids = [M.vert(p) for p, _ in q]
        for i in range(1, 7):
            t = [ids[0], ids[i], ids[i + 1]]; M.flat(t if s > 0 else t[::-1], CORE)


def quoin(M, bites=(), far=False):
    """Dressed stones on an outside corner of the house (-x, -y): long and short by turns, each a little rounded and uneven. far: the same stones, flat."""
    z, i, r = 0.0, 0, M.r
    while z < K.HEIGHT - .12:
        h = min(r.choice((.22, .27, .32, .38, .43)) + r.uniform(-.02, .02), K.HEIGHT - z)
        if K.HEIGHT - z - h < .18:
            h = K.HEIGHT - z
        l, k = r.uniform(.33, .42), r.uniform(.19, .27); a, b = (l, k) if i % 2 else (k, l); p = r.uniform(.008, .019); mid = z + h / 2; c = .034
        near = min((abs(mid - bz) / bd for bz, sx, sy, bd in bites if (sx, sy) == (-1, -1)), default=9); qs = r.sample(PIECES["stone"], 2); lv = []
        if near > .52:
            for zz, dep in ((z + .003, -.004), (z + c, p), (z + h - c, p), (z + h - .003, -.004)):
                u = lambda: r.uniform(-.009, .007)                                                                   # noqa: E731
                e = 0 if dep > 0 else -.006; t = -T2 - dep; lv.append([(-T2 + .004, -T2 + b + e, zz), (t + u(), -T2 + b - c + e, zz + u()), (t + u() + .006, t + u() + .006, zz + u()), (-T2 + a - c + e, t + u(), zz + u()), (-T2 + a + e, -T2 + .004, zz)])
            run = [b, b - .03, 0, a - .03, a]                      # each leg shows its own stone, at one scale both ways
            if far:
                lv = [[(-T2 - p, -T2 + b, zz), (-T2 - p, -T2 + b, zz), (-T2 - p, -T2 - p, zz), (-T2 + a, -T2 - p, zz), (-T2 + a, -T2 - p, zz)] for zz in (z + .006, z + h - .006)]
            for lo, hi in zip(lv, lv[1:]):
                for j in (1, 2) if far else range(4):
                    q, l = (qs[0], b) if j < 2 else (qs[1], a); ku = kv = min(1, q[2] / l, q[3] / h); f = [(lo, j), (lo, j + 1), (hi, j + 1), (hi, j)]; M.face([M.vert(e[n], .3) for e, n in f], [((q[0] + run[n] * ku) / TILE, (q[1] + (e[n][2] - z) * kv) / TILE) for e, n in f], STONE)
        z += h; i += 1


def trim(M, hurt=False):
    """Boards over the outside corner of a boarded house, in place of the stones."""
    for lo, hi in (((0, 1.35), (1.42, 1.52), (2.2, K.HEIGHT)) if hurt else ((0, K.HEIGHT),)):
        M.piece((-T2 - .036, -T2 - .036, lo), (-T2 + .20, -T2 + .002, hi), WOOD, 2, None, .003); M.piece((-T2 - .036, -T2 + .002, lo), (-T2 + .002, -T2 + .17, hi - (.09 if hurt else 0)), WOOD, 2, None, .003)


HANG = .085                                                # how far the hinge lies outside the opening


def door(M, w, top):
    """Wall with a door frame. The frame stands outside the promised opening, w x top; the leaf is a block of its own."""
    h, a, t, e = w / 2, w / 2 + .06, top + .07, .065; loop = [(-a, 0), (a, 0), (a, t), (-a, t)]; inn = [(-a - e, 0), (a + e, 0), (a + e, t + .03), (-a - e, t + .03)]
    M.run = lambda p: .85 * max(0, (p.z - 1.9) / .85)                                                              # noqa: E731
    sheet(M, -T2, loop, OUTER, 6, 6, lambda x, z, d: max(damp(x, z), .30 * (1 - d / .35)), bulge=.018); sheet(M, T2, inn, INNER, 5, 5, damp, bulge=0); border(M)
    at = lambda q, y: [(x, y, z) for x, z in q]                                                                    # noqa: E731
    rim(M, [at(loop, -T2), at(loop, .05), at(inn, T2)], (OUTER, INNER), .1)
    for s in (-1, 1):
        x0, x1 = sorted((s * h, s * a)); M.piece((x0, .02, 0), (x1, .095, t), WOOD, 2, None, .002, sides=(0, 1, 3) if s < 0 else (0, 1, 2))
    M.piece((-h, .02, top), (h, .095, t), WOOD, 0, None, .002, sides=(0, 1, 4)); g = min(a + .20, H2 - .01)
    M.piece((-g, -T2 - .022, t - .005), (g, -T2 + .08, t + .225), WOOD, 0, Matrix.Translation((0, 0, t)) @ Matrix.Rotation(-.006, 4, "Y") @ Matrix.Translation((0, 0, -t)), .020, sides=(0, 2, 3, 4, 5)); M.piece((-g, T2 - .06, t + .03), (g, T2 + .015, t + .20), WOOD, 0, None, .006, sides=(1, 2, 3, 4, 5))
    step, r = [], M.r                                      # the doorstone, trodden down in the middle and chipped along its edge
    for i in range(8):
        x = (a + .02) * (i / 3.5 - 1); z = .022 - .018 * max(0, 1 - (x / (.8 * h)) ** 2); c = r.uniform(.012, .034)
        step.append([M.vert(q) for q in ((x, T2 - .002, z), (x, -T2 - .060 + c, z + r.uniform(-.003, 0)), (x, -T2 - .060 + r.uniform(-.004, .004), z - c), (x, -T2 - .056, -.09))])
    for p, q in zip(step, step[1:]):
        for i in range(3):
            M.flat([p[i], p[i + 1], q[i + 1], q[i]], SLAB)
    M.flat(step[0][::-1], SLAB); M.flat(step[-1], SLAB)
    for s in (-1, 1) if w > 2 else (-1,):                  # hinge pins, driven into the reveal
        for z in (.31, top - .29):
            M.piece((s * (h + HANG) - .018, .100, z - .055), (s * (h + HANG) + .018, .158, z + .055), IRON, 2, None, .001)


def leaf(M, w, top, barn=False):
    """Plank door. Hinge at the origin, leaf towards +x, its inner face at y = 0. It opens into the room, turning counterclockwise from above."""
    r = M.r; n = max(4, round(w / .165)); k = [r.uniform(.85, 1.15) for _ in range(n)]; x, u, zt = 0.0, sum(k), top + .02
    for q in k:
        b = x + w * q / u; d = r.uniform(-.005, .005); lo = .024 + r.uniform(0, .010); gl, gr = .0045 * (x > 0), .0045 * (b < w - .01)
        M.piece((x + gl, -.050 + d, lo), (b - gr, -.026, zt), PAINT, 2, None, .0015, sides=(0, 2, 3, 4)); M.piece((x + gl, -.026, lo), (b - gr, -.018, zt), PLANK, 2, None, .0015, sides=(1, 4)); x = b
    for y, q in ((-.030, 1), (-.024, -1)):                 # dark in the joints, and no light through them
        M.flat([M.vert(p) for p in ((.005, y, .026), (w - .005, y, .026), (w - .005, y, zt), (.005, y, zt))][::q], IRON)
    z0, z1 = .24, top - .36; span = Vector((w - .16, 0, z1 - z0 - .14)); m = Matrix.Translation((.08, 0, z0 + .13)) @ Matrix.Rotation(-math.atan2(span.z, span.x), 4, "Y")
    for z in (z0, z1):
        M.piece((.04, -.018, z), (w - .04, -.002, z + .14), WOOD, 0, None, .003, sides=(1, 2, 3, 4, 5)); M.piece((-.01, -.003, z + .05), (w * .72, .004, z + .09), IRON, 0, None, .001, sides=(1, 3, 4, 5))
    M.piece((.02, -.018, -.06), (span.length - .02, -.004, .06), WOOD, 0, m, .003, sides=(1, 4, 5))
    if barn:                                               # battens outside as well
        for z in (.10, 1.06, top - .24):
            M.piece((.01, -.074, z), (w - .01, -.050, z + .15), PAINT, 0, None, .004, sides=(0, 2, 3, 4, 5))
    else:
        M.piece((.0, -.078, .035), (w, -.048, .175), PAINT, 0, None, .004, sides=(0, 2, 3, 4, 5))
    c = w - (.10 if barn else .10 + HANG); M.piece((c - .040, -.060, .84), (c + .040, -.045, 1.20), IRON, 2, None, .001, sides=(0, 2, 3, 4, 5)); M.piece((c - .014, -.122, .92), (c + .014, -.100, 1.14), IRON, 2, None, .001)
    for z in (.925, 1.110):
        M.piece((c - .012, -.105, z), (c + .012, -.058, z + .024), IRON, 1, None, 0, sides=(2, 3, 4, 5))
    M.piece((c - .10, -.018, .93), (c + .07, .026, 1.11), IRON, 0, None, .002, sides=(1, 2, 3, 4, 5)); M.piece((c - .06, .026, 1.05), (c - .035, .062, 1.075), IRON, 1, None, .001, sides=(1, 2, 3, 4, 5)); M.piece((c - .17, .050, 1.045), (c - .035, .066, 1.080), IRON, 0, None, .002)     # lock case and latch


def turned(M, w):
    k = len(M.v); leaf(M, w, K.WIDE[2], True)
    for v in M.v[k:]:
        v.x = -v.x


# where a leaf hangs: block, hinge (x, y), largest angle, and the largest angle when a side wall stands next to it.
# The hinge lies .085 outside the opening, so an open leaf with its handle and foot rail leaves all of it free.
LEAVES = {"door_leaf": ("door", (-K.DOOR[0] / 2 - HANG, .145), 170, 105), "door_wide_leaf_l": ("door_wide", (-K.WIDE[0] / 2 - HANG, .145), 170, 95), "door_wide_leaf_r": ("door_wide", (K.WIDE[0] / 2 + HANG, .145), -170, -95)}


def swing_check(meshes):
    """Every leaf, open at both angles: free of the opening, of the wall behind it and of a side wall."""
    for n, (block, (hx, hy), wide, side) in LEAVES.items():
        w, _, top = K.DOOR if block == "door" else K.WIDE
        for deg in (wide, side):
            m = Matrix.Translation((hx, hy, 0)) @ Matrix.Rotation(math.radians(deg), 4, "Z"); p = [m @ v.co for v in meshes[f"{n}_whole"].vertices]
            free = min(abs(q.x) for q in p) - w / 2; wall = min((q.y for q in p if abs(q.x) > w / 2 + .125), default=9) - T2; beside = H2 - max(abs(q.x) for q in p)
            print("SWING", n, deg, "opening free by %.3f, wall behind %.3f" % (free, wall), "side wall %.3f" % beside if deg == side else "", "ok" if free >= 0 and wall >= -.004 and (deg != side or beside >= 0) else "BAD")


DECK, JOIST = .042, (.075, .205)                           # boards; joist width and the depth it reaches below the floor


def deck(M, x0, x1, y0, y1, nx=2, ny=3, first=None, cap=(0, 0)):
    """Boards on joists. The top is flat and at the storey's zero; from below the joists show, 54 cm apart, running along x."""
    r = M.r; xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]; ys = [y0 + (y1 - y0) * i / ny for i in range(ny + 1)]
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            M.flat([M.vert(p, .5 + .8 * noise.noise(Vector((p[0] * .9, p[1] * .9, 5)))) for p in ((a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0))], BOARD)
    n = max(1, round((y1 - y0) / .54)); mid = [y0 + (y1 - y0) * (i + .5) / n for i in range(n)]; edge = [y0] + [v for m in mid for v in (m - JOIST[0] / 2, m + JOIST[0] / 2)] + [y1]
    for a, b in zip(edge[::2], edge[1::2]):                # the boards seen from below, between the joists
        M.flat([M.vert(p) for p in ((x0, b, -DECK), (x1, b, -DECK), (x1, a, -DECK), (x0, a, -DECK))], WOOD)
    for m in mid:
        M.piece((x0, m - JOIST[0] / 2, -JOIST[1] + r.uniform(-.008, .008)), (x1, m + JOIST[0] / 2, -DECK + .006), WOOD, 0, None, .003, sides=(0, 1, 4))


def loose(M, boards):
    """Boards that were replaced: exactly in the lane of a board of the texture, ending on a joist, 3 mm proud."""
    lanes = sorted((p[0] - (TILE if p[0] > H2 else 0), p[2]) for p in PIECES["boards"]); lanes = [q for q in lanes if q[0] > -H2 and q[0] + q[1] < H2]
    for k, y0, y1 in boards:
        x, w = lanes[k % len(lanes)]; M.piece((x + .004, y0 + .003, -.01), (x + w - .004, y1 - .003, .003), BOARD, 1, None, .0006, sides=(0, 1, 2, 3, 5))


def floor(M):
    M.room = True; h = H2; deck(M, -h, h, -h, h, 3, 3); loose(M, ((2, -1.08, .54), (9, -.54, 1.08), (12, -1.08, 0)))


def floor_stairs(M):
    """Two cells with the stairwell: x -0.05 to 1.35, y -1.90 to 2.10."""
    M.room = True; h, l, a, b, c = H2, 2.85, -.05, -1.90, 2.10; t = .055
    deck(M, -h, a, -l, l, 1, 6); deck(M, a, h, -l, b, 1, 1); deck(M, a, h, c, l, 1, 1); loose(M, ((1, -2.0, -.29), (4, .29, 2.0)))
    for lo, hi, al, sd in (((a - t, b - t, -.245), (a, c + t, -.004), 1, (2, 3, 4)), ((a, b - t, -.245), (h, b, -.004), 0, (0, 1, 4)), ((a, c, -.245), (h, c + t, -.004), 0, (0, 1, 4))):
        M.piece(lo, hi, WOOD, al, None, .003, sides=sd)    # beams around the well


def stairs(M):
    """16 trodden steps; the top of each lies at its exact height along the sides and up to 7 mm lower in the middle."""
    M.room = True; r = M.r; x0, x1, y0 = K.STAIR; n = K.STEPS - 1; e = .035; xs = (x0 + e, x0 + .42, x1 - .42, x1 - .01); slope = math.atan2(K.RISE, K.GOING)
    q = [p for p in PIECES["boards"] if p[2] > .16]
    for i in range(n):
        y, z = y0 + i * K.GOING, (i + 1) * K.RISE; b = r.choice(q); off = r.random(); dip = r.uniform(.002, .007); nose = [r.uniform(0, .004), r.uniform(.008, .016), r.uniform(.008, .016), r.uniform(0, .004)]
        low = [0, dip, dip * r.uniform(.6, 1), 0]; back = y + K.GOING + .02
        u = lambda x: off + (x - x0) / TILE                                                                         # noqa: E731,B023
        v = lambda t: (b[0] + b[2] * (.06 + .88 * t)) / TILE                                                       # noqa: E731,B023
        for j in range(3):
            f = [(xs[j], y + nose[j], z - low[j]), (xs[j + 1], y + nose[j + 1], z - low[j + 1])]; g = [(p[0], y + .004 + nose[j] * .3, z - .046) for p in f]; k = [(xs[j + 1], back, z), (xs[j], back, z)]
            M.face([M.vert(p, e_) for p, e_ in zip(f + k, ((.92, 1, 1, .92)[j], (.92, 1, 1, .92)[j + 1], .35, .35))], [(v(0), u(f[0][0])), (v(0), u(f[1][0])), (v(1), u(k[0][0])), (v(1), u(k[1][0]))], BOARD)
            M.face([M.vert(p, e_) for p, e_ in ((g[0], .3), (g[1], .3), (f[1], 1), (f[0], 1))], [(v(0), u(g[0][0])), (v(0), u(g[1][0])), (v(.25), u(f[1][0])), (v(.25), u(f[0][0]))], BOARD)
        M.piece((x0 + e, y, z - .046), (x1 - .01, back, z - .02), WOOD, 0, None, .001, sides=(4,)); M.piece((x0 + e, y + .021, z - K.RISE - .050 * (i > 0)), (x1 - .01, y + .040, z - .040), WOOD, 0, None, .0005, sides=(0, 1, 4))     # reaches down behind the step below, so it is closed from behind
    run = n * K.GOING; m = Matrix.Translation((0, y0, K.RISE)) @ Matrix.Rotation(slope, 4, "X"); long = run / math.cos(slope)
    for a, b, sd in ((x0, x0 + .040, (2, 3, 4, 5)), (x1 - .022, x1 - .001, (2, 4, 5))):                               # side boards; cut off at the floor below
        top, low, ye = .045, -.30, y0 + run - .01; line = lambda y: K.RISE + (y - y0) * K.RISE / K.GOING             # noqa: E731
        prof = [(y0 - .06, .0), (y0 + (.30 - K.RISE + .06) * K.GOING / K.RISE, 0.0), (ye, line(ye) - .36), (ye, line(ye) - .02), (y0 - .06, line(y0 - .06) + .055)]; w = q[0]
        for x, s in ((a, -1), (b, 1)):
            if (2 if s < 0 else 3) not in sd:
                continue
            ids = [M.vert((x, *p), .3) for p in prof]; uv = [((w[0] + w[2] * min(1, max(0, .5 + (p[1] - line(p[0]) + .15) / .52))) / TILE, (p[0] + p[1]) / TILE) for p in prof]
            M.face(ids[::-1] if s < 0 else ids, uv[::-1] if s < 0 else uv, WOOD)
        for i in range(5):
            (ya, za), (yb, zb) = prof[i], prof[(i + 1) % 5]
            if i:
                M.flat([M.vert(p, .3) for p in ((a, ya, za), (a, yb, zb), (b, yb, zb), (b, ya, za))], WOOD)
    # newel, handrail and bars stand outside the walking width; the rail ends under the floor above
    s, t = K.RISE / K.GOING, y0 - .10; line = lambda y: K.RISE + (y - y0) * s; end = y0 + (2.74 - .90 - K.RISE) / s; w = .036                               # noqa: E731
    M.piece((x0 - .082, t - .04, 0), (x0 - .002, t + .04, 1.13), WOOD, 2, None, .003, sides=(0, 1, 2, 3, 5)); ln = (end - t) / math.cos(slope)
    M.piece((-w, 0, -.03), (w * .8, ln, .035), PLANK, 1, Matrix.Translation((x0 - .043, t, line(t) + .87)) @ Matrix.Rotation(slope, 4, "X"), .003, sides=(0, 1, 2, 3, 4, 5))
    M.piece((x0 - .082, end - .04, line(end) - .12), (x0 - .002, end + .04, 2.985), WOOD, 2, None, .002, sides=(0, 1, 2, 3, 4))          # upper post, against the beam of the stairwell
    for i in range(1, 10):
        y = t + (end - t) * i / 10; M.piece((x0 - .058, y - .017, line(y) + .02), (x0 - .025, y + .017, line(y) + .86), WOOD, 2, None, .002, sides=(0, 1, 2, 3))


def rail(M):
    """1.33 m of railing, 1.0 m high; put side by side the end posts meet."""
    M.room = True; w = 1.33 / 2
    for x in (-w + .04, w - .04):
        M.piece((x - .04, -.04, -.002), (x + .04, .04, .945), WOOD, 2, None, .002, sides=(0, 1, 2, 3))
    M.piece((-w - .001, -.045, .94), (w + .001, .045, 1.0), PLANK, 0, None, 0); M.piece((-w + .05, -.022, .10), (w - .05, .022, .16), WOOD, 0, None, .002, sides=(0, 1, 4, 5))
    for i in range(1, 6):
        x = -w + .08 + (2 * w - .16) * i / 6; M.piece((x - .017, -.016, .15), (x + .017, .016, .945), WOOD, 2, None, .003, sides=(0, 1, 2, 3))


def band(M):
    """Hewn beam in the top 0.25 m of a storey. It stands about 12 mm out of the wall; its top, level with the floor, carries two floor boards."""
    r = M.r; B, xs = K.BAND, [-H2, -.88, -.35, .22, .80, H2]; q = max(PIECES["boards"], key=lambda p: p[2]); off = r.random(); run = [0, .02, .115, .21, .24]
    for s in (-1, 1):
        row = []
        for i, x in enumerate(xs):
            e = 0 < i < 5; j = lambda a: r.uniform(-a, a) if e else 0                                                  # noqa: E731  (the ends stay exact and meet the joint)
            row.append([(x, s * (T2 - .012), 0), (x, s * (T2 + .008 + j(.005)), .020 + j(.014)), (x, s * (T2 + .013 + j(.006)), .115 + j(.03)), (x, s * (T2 + .010 + j(.005)), B - .035 + j(.012)), (x, s * T2, B - .004)])
        for (a, b), (x, y) in zip(zip(row, row[1:]), zip(xs, xs[1:])):
            for i in range(4):
                f = [(a, i, x), (b, i, y), (b, i + 1, y), (a, i + 1, x)]; f = f if s < 0 else f[::-1]
                M.face([M.vert(e[n], .3) for e, n, _ in f], [((q[0] + q[2] * (.06 + .88 * run[n] / .24)) / TILE, off + (u + (s > 0) * 1.4) / TILE) for _, n, u in f], WOOD)
        for x, z in ((-H2 + .10, .15), (H2 - .10, .09)):                                                             # the pegs that hold the beam to its joint
            y0, y1 = sorted((s * T2, s * (T2 + .026))); M.piece((x - .016, y0, z - .016), (x + .016, y1, z + .016), WOOD, 0, None, .002, sides=(0 if s < 0 else 1, 2, 3, 4, 5))
    M.piece((-H2, -T2 + .012, 0), (H2, T2 - .012, .05), WOOD, 0, None, 0, sides=(4,))
    for y in (-T2, 0):
        M.piece((-H2, y + .0015, B - .02), (H2, y + T2 - .0015, B), BOARD, 0, None, 0, sides=(5,))
    M.flat([M.vert(p) for p in ((-H2, -T2, B - .004), (H2, -T2, B - .004), (H2, T2, B - .004), (-H2, T2, B - .004))], WOOD)


def joint(M):
    """Where beams meet, or run on along a wall: a block flush with them, with an iron cross bolted on below."""
    t, B = T2 + .016, K.BAND
    M.piece((-t, -t, -.006), (t, t, B - .006), WOOD, 0, None, 0, sides=(0, 1, 4)); M.piece((-t, -t, -.006), (t, t, B - .006), WOOD, 1, None, 0, sides=(2, 3))
    M.piece((-T2, -T2, B - .02), (T2, T2, B), BOARD, 0, None, 0, sides=(5,)); M.flat([M.vert(p) for p in ((-t, -t, B - .006), (t, -t, B - .006), (t, t, B - .006), (-t, t, B - .006))], WOOD)
    M.piece((-.145, -.034, -.014), (.145, .034, -.004), IRON, 0, None, .001, sides=(0, 1, 2, 3, 4)); M.piece((-.034, -.145, -.017), (.034, .145, -.004), IRON, 1, None, .001, sides=(0, 1, 2, 3, 4))
    for turn in range(4):                                  # and iron straps over the seams on the faces; those between two beams are buried in them
        m = Matrix.Rotation(turn * math.pi / 2, 4, "Z"); M.piece((-.225, -t - .010, .098), (.225, -t + .004, .142), IRON, 0, m, .001, sides=(0, 2, 3, 4, 5)); M.piece((-.022, -t - .014, .022), (.022, -t + .004, .215), IRON, 2, m, .001, sides=(0, 2, 3, 4, 5))
        for x in (-.19, .19):
            M.piece((x - .013, -t - .020, .107), (x + .013, -t - .008, .133), IRON, 0, m, .001, sides=(0, 2, 3, 4, 5))
    for x, y in ((0, 0), (.115, 0), (-.115, 0), (0, .115), (0, -.115)):
        M.piece((x - .013, y - .013, -.027), (x + .013, y + .013, -.010), IRON, 0, None, .001, sides=(0, 1, 2, 3, 4))


DEEP, FOOT, LEDGE = K.HEIGHT / 2, .20, -.030                # how far the foot goes down, half its thickness, and how far its ledge falls


def rubble(M, a, b, c, d, u0, u1):
    """A quad of the foot, seen from outside: bottom left, bottom right, top right, top left. The stones run on over the ledge and into the next block; wear 1 at the wall is where soil gathers on it."""
    def v(p, below):
        return (p[2] if below is None else below[2] + math.dist(p, below)) / TILE
    over = c[2] > -.001; M.face([M.vert(p, 1 if p[2] > -.001 else .3) for p in (a, b, c, d)], [(u0(a), v(a, None)), (u1(b), v(b, None)), (u1(c), v(c, b if over else None)), (u0(d), v(d, a if over else None))], STONE)


def base(M):
    """Rubble foot of the wall, 5 cm wider than the wall on both sides. Only the ledge slopes, stone by stone; the middle is a sill board level with the floor."""
    r = M.r; xs = [-H2, -1.06, -.70, -.38, -.02, .33, .68, 1.02, H2]; zs = [LEDGE, -.36, -.85, -DEEP]; n = len(xs) - 1
    for s in (-1, 1):
        g = []
        for j, z in enumerate(zs):
            q = []
            for i, x in enumerate(xs):
                e = 0 < i < n; m = 0 < j < 3
                q.append((x + (r.uniform(-.06, .06) if e else 0), s * (FOOT - .006 + (r.uniform(-.034, .010) if 1 < i < n - 1 and not j else r.uniform(-.014, .012) if 1 < i < n - 1 and j < 3 else 0)), z + (r.uniform(-.055, .006) if e and not j else r.uniform(-.06, .06) if e and m else 0)))
            g.append(q)
        g = [[(p[0], s * T2, 0) for p in g[0]]] + g; u = lambda p: -s * p[0] / TILE + .5                              # noqa: E731
        for a, b in zip(g, g[1:]):
            for i in range(n):
                k, l = (i, i + 1) if s < 0 else (i + 1, i); rubble(M, b[k], b[l], a[l], a[k], u, u)
    for y in (-T2, 0):
        M.piece((-H2, y + .0015, -.02), (H2, y + T2 - .0015, 0), BOARD, 0, None, 0, sides=(5,))


def base_corner(M, far=False):
    """The same under a grid point; square, so it needs no turning. Its faces are flush with the ends of the foot, with the same stones running through."""
    f = FOOT - .0058; zs = [LEDGE, -.36, -.85, -DEEP]; ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    g = [[(x * T2, y * T2, 0) for x, y in ring]]
    for z in (zs[0], zs[-1]) if far else zs:
        g.append([(x * f, y * f, z) for x, y in ring])
    along = [lambda p: p[0] / TILE, lambda p: p[1] / TILE, lambda p: -p[0] / TILE, lambda p: -p[1] / TILE]
    for a, b in zip(g, g[1:]):
        for i in range(4):
            j = (i + 1) % 4; rubble(M, b[i], b[j], a[j], a[i], along[i], along[i])
    M.piece((-T2, -T2, -.02), (T2, T2, 0), BOARD, 0, None, 0, sides=(5,))


def doorstep(M):
    """Four stone steps down from a door, on rubble. Same heights as the stairs; trodden up to 9 mm in the middle."""
    r = M.r; w = .75
    for i in range(4):
        y1, y0, z = -FOOT - i * K.GOING, -FOOT - (i + 1) * K.GOING, -(i + 1) * K.RISE; h = r.uniform(.13, .16); row = []
        for k in range(6):
            x = w * (k / 2.5 - 1) + (r.uniform(-.03, .03) if 0 < k < 5 else 0); d = r.uniform(.006, .009) * max(0, 1 - (x / .6) ** 2); c = r.uniform(.010, .028)
            row.append([M.vert(p, .3) for p in ((x, y1 + .03, z), (x, y0 - .012 + c, z - d), (x, y0 - .012 + r.uniform(-.004, .004), z - d - c), (x, y0 - .008, z - h))])
        for a, b in zip(row, row[1:]):
            for n in range(3):
                M.flat([a[n], a[n + 1], b[n + 1], b[n]], SLAB, .17 * i)
        M.flat(row[0][::-1], SLAB); M.flat(row[-1], SLAB)
        for s in (-1, 1):
            q = [M.vert(p, .3) for p in ((s * (w - .02), y0 + .01, -DEEP), (s * (w - .02), y1 + .01, -DEEP), (s * (w - .02), y1 + .01, z - .06), (s * (w - .02), y0 + .01, z - .06))]; M.flat(q if s > 0 else q[::-1], STONE)
        low = -DEEP if i == 3 else z - K.RISE - .05; M.flat([M.vert(p, .3) for p in ((-w + .02, y0 + .01, low), (w - .02, y0 + .01, low), (w - .02, y0 + .01, z - h + .01), (-w + .02, y0 + .01, z - h + .01))], STONE)


# ---- roof: every block's underside runs through its origin and rises to +y, as in the grey kit -------------------------------
PITCH, RUN, STEP = K.PITCH, K.RUN, K.RUN / 8                # plan depth of one course
SHEAR = Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, PITCH, 1, 0), (0, 0, 0, 1)))
LATH, BED = .125, .150                                      # underside of the boards and top of the bed the slabs lie on, measured upright
SLABS = roofing.layout()


def cover(M, x0, x1, y0, y1, off, edge=0):
    """Slates or shingles, slab by slab, over the bed. off: where x = 0 lies in the tile, m. edge: -1 or 1 shows the slabs' sides at that end."""
    z = lambda y: PITCH * y + BED                                                                                # noqa: E731
    for c in range(math.floor(y0 / STEP + 1e-6), math.ceil(y1 / STEP - 1e-6)):
        cut = c * STEP < y0 - 1e-6; yt = min((c + 1) * STEP, y1); v = lambda y: (y / STEP) / 16                     # noqa: E731
        for s in SLABS[c % 16]:
            for k in (-TILE, 0, TILE):
                a, b = max(s["x"] + k, x0 + off), min(s["x"] + s["w"] + k, x1 + off)
                if b - a < .004:
                    continue
                yb = max(c * STEP, y0); at = lambda pair, m: pair[0] + (pair[1] - pair[0]) * (m - s["x"] - k) / s["w"]; ya, yc = (yb - (.25 if cut else 1) * at(s["drop"], m) for m in (a, b)); h = [.012 + at(s["lift"], m) for m in (a, b)]                                  # noqa: E731
                if max(s["drop"]) > .028 and not cut:    # a slipped slab lies on the one below it
                    h = [t + .020 for t in h]
                p = [(a - off, ya, z(ya) + h[0]), (b - off, yc, z(yc) + h[1]), (b - off, yt, z(yt) + .006), (a - off, yt, z(yt) + .006)]; q = [(a - off, ya, z(ya) - .003), (b - off, yc, z(yc) - .003)]; ua, ub = a / TILE, b / TILE
                own = .5 if b - a < s["w"] - 1e-6 else round(.03 + .42 * M.r.random(), 3)                          # .5: cut by the block's edge, so its tone must stay neutral
                M.face([M.vert(t, own) for t in p], [(ua, v(max(yb, ya)) + .0025), (ub, v(max(yb, yc)) + .0025), (ub, v(yt) - .0002), (ua, v(yt) - .0002)], COVER)
                lo = v(c * STEP) + .018; M.face([M.vert(t, own) for t in (q[0], q[1], p[1], p[0])], [(ua, lo), (ub, lo), (ub, lo + .011), (ua, lo + .011)], COVER)
                if edge and abs((b if edge > 0 else a) - off - (x1 if edge > 0 else x0)) < 1e-6:
                    n = [q[1], (b - off, yt, z(yt) - .003), p[2], p[1]] if edge > 0 else [(a - off, yt, z(yt) - .003), q[0], p[0], p[3]]; e = (ub - .008 if edge > 0 else ua + .002)
                    M.face([M.vert(t, own) for t in n], [(e, lo), (e, lo + .035), (e + .006, lo + .035), (e + .006, lo)], COVER)


def bed(M, x0, x1, y0, y1):
    """What the slabs lie on: a dark bed seen between them, and boards across the rafters, seen from below."""
    M.flat([M.vert(p) for p in ((x0, y0, PITCH * y0 + BED - .004), (x1, y0, PITCH * y0 + BED - .004), (x1, y1, PITCH * y1 + BED - .004), (x0, y1, PITCH * y1 + BED - .004))], IRON)          # as good as black
    p = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]; M.face([M.vert((x, y, PITCH * y + LATH), .3) for x, y in p], [(y * 1.2207 / TILE, x / TILE) for x, y in p], WOOD)


RAFTERS, PURLINS = (-1.125, -.375, .375, 1.125), (.30, 1.41)


def roof(M):
    M.below, M.ground = True, False; cover(M, -RUN, RUN, 0, RUN, RUN); bed(M, -RUN, RUN, 0, RUN)
    for x in RAFTERS:
        M.piece((x - .05, 0, 0), (x + .05, RUN, LATH + .004), WOOD, 1, SHEAR, .002, sides=(2, 3, 4))
    for y in PURLINS:
        M.piece((-RUN, y - .06, PITCH * y - .105), (RUN, y + .06, PITCH * y + .03), WOOD, 0, None, 0, sides=(0, 1, 4))


def eaves(M):
    """0.6 m past the wall: the rafters run out and show their ends."""
    M.below, M.ground = True, False; e = .60; cover(M, -RUN, RUN, -e, 0, RUN); bed(M, -RUN, RUN, -e, 0)
    for x in RAFTERS:
        M.piece((x - .05, -e + .05 + M.r.uniform(-.012, .012), .004), (x + .05, 0, LATH + .004), WOOD, 1, SHEAR, .004, sides=(0, 2, 3, 4))
    y = -e + .004; M.flat([M.vert(p, .3) for p in ((-RUN, y, PITCH * y + LATH), (RUN, y, PITCH * y + LATH), (RUN, y, PITCH * y + BED), (-RUN, y, PITCH * y + BED))], WOOD)
    for y, k in ((-T2 - .014, 1), (T2 - .03, -1)):          # closes the slit over the wall
        q = [M.vert(p, .3) for p in ((-RUN, y, -.03), (RUN, y, -.03), (RUN, y, PITCH * y + LATH + .004), (-RUN, y, PITCH * y + LATH + .004))]; M.flat(q[::k], WOOD)


def verge(M, s, low=False):
    """0.45 m past the gable: slabs, a barge board under their ends and the ends of the purlins. low: the piece at the eaves corner."""
    M.below, M.ground = True, False; x0, x1 = sorted((0, s * .45)); y0, y1 = (-.60, 0) if low else (0, RUN); cover(M, x0, x1, y0, y1, 0 if s > 0 else TILE, s); bed(M, x0, x1, y0, y1)
    b = sorted((s * .395, s * .432)); M.piece((b[0], y0 + (.03 if low else 0), -.065), (b[1], y1, BED - .006), WOOD, 1, SHEAR, .002, sides=(0, 2, 3, 4) if low else (2, 3, 4))
    a, c = sorted((s * .430, s * .45)); M.flat([M.vert((x, y, PITCH * y + BED - .006), .3) for x, y in ((a, y1), (c, y1), (c, y0), (a, y0))], WOOD)
    if low:
        y = y0 + .004; M.flat([M.vert(p, .3) for p in ((x0, y, PITCH * y + LATH), (x1, y, PITCH * y + LATH), (x1, y, PITCH * y + BED), (x0, y, PITCH * y + BED))], WOOD)
        return
    w = sorted((-s * .02, s * (T2 + .012))); M.piece((w[0], 0, -.01), (w[1], RUN, LATH + .004), WOOD, 1, SHEAR, 0, sides=(2, 3))           # the plate on the gable wall
    for y in PURLINS:
        p = sorted((s * T2, s * .40)); M.piece((p[0], y - .06, PITCH * y - .105), (p[1], y + .06, PITCH * y + LATH - .04), WOOD, 0, None, .005, sides=(0, 1, 4))


def ridge(M, x0=-RUN, x1=RUN, end=0):
    """Slabs over the ridge, each lapping the next. end: -1 or 1 closes the gable end."""
    M.ground = False; r = M.r; n = max(2, round((x1 - x0) / .30)); xs = [x0 + (x1 - x0) * (i + (r.uniform(-.12, .12) if 0 < i < n else 0)) / n for i in range(n + 1)]; big = [(c, s) for c in range(16) for s in SLABS[c] if s["w"] > .27 and s["x"] + s["w"] < TILE]
    up = [r.uniform(-.007, .009) for _ in xs]
    for a, b in zip(xs, xs[1:]):
        for k in (-1, 1):
            c, s = r.choice(big); e = up[xs.index(a)]; ha, hb = .084 + e, .062 + e; d = .250 + r.uniform(-.014, .014); top = lambda y, h: BED + h - PITCH * abs(y)                           # noqa: E731
            u = lambda t: (s["x"] + .006 + (s["w"] - .012) * t) / TILE; v0, v1 = c / 16 + .003, (c + 1) / 16 - .003                                                       # noqa: E731
            p = [(a, k * d, top(d, ha)), (b, k * d, top(d, hb)), (b, 0, top(0, hb + .012)), (a, 0, top(0, ha + .006))]; uv = [(u(0), v0), (u(1), v0), (u(1), v1), (u(0), v1)]; o = 1 if k < 0 else -1
            M.face([M.vert(t, 1) for t in p[::o]], uv[::o], COVER)
            q = [(a, k * d, top(d, .020)), (b, k * d, top(d, .020)), p[1], p[0]]; M.face([M.vert(t, 1) for t in q[::o]], [(u(0), v0 + .018), (u(1), v0 + .018), (u(1), v0 + .032), (u(0), v0 + .032)][::o], COVER)
            for x, h, g, t in ((a, ha, .006, -1), *(((b, hb, .012, 1),) if b < x1 or end > 0 else ())):              # the thick end that shows over the slab before it
                f = [(x, k * d, top(d, h)), (x, 0, top(0, h + g)), (x, 0, top(0, -.004)), (x, k * d, top(d, -.004))]; f = f if (k < 0) == (t < 0) else f[::-1]; M.face([M.vert(e, 1) for e in f], [(u(.1), v0), (u(.1), v1), (u(.1) + .01, v1), (u(.1) + .01, v0)], COVER)


def chimney(M):
    """Rubble shaft, a slab, four stones and a cover slab against the rain. +y is up the roof. It stands on two bearers in the attic, 0.55 m from the ridge."""
    M.ground = False; r = M.r; w = .30; zs = [0, .34, .68, 1.0]; ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; along = [lambda p: p[0] / TILE, lambda p: p[1] / TILE + .3, lambda p: -p[0] / TILE + .6, lambda p: -p[1] / TILE + .9]
    g = [[(x * (w - .004 + r.uniform(-.014, .004)), y * (w - .004 + r.uniform(-.014, .004)), z) for x, y in ring] for z in zs]
    for a, b in zip(g, g[1:]):
        for i in range(4):
            j = (i + 1) % 4; q = (a[i], a[j], b[j], b[i]); M.face([M.vert(p, .3) for p in q], [(along[i](p), p[2] / TILE + .2) for p in q], STONE)
    n = len(M.v); tip = lambda a, b: Matrix.Rotation(a, 4, "X") @ Matrix.Rotation(b, 4, "Y")                      # noqa: E731
    M.piece((-w - .055, -w - .055, 1.0), (w + .055, w + .055, 1.055), SLAB, 0, tip(.008, -.006), .014); M.flat([M.vert(p) for p in ((-.2, -.2, 1.072), (.2, -.2, 1.072), (.2, .2, 1.072), (-.2, .2, 1.072))], IRON)
    M.piece((-w - .05, -w - .04, 1.226), (w + .04, w + .05, 1.286), SLAB, 0, tip(-.016, .012), .016)
    for i in range(n, len(M.v)):
        M.wear[i] = 1.0                                    # sooty
    for x, y in ring:
        M.piece((x * .215 - .095, y * .215 - .095, 1.04), (x * .215 + .095, y * .215 + .095, 1.25), STONE, 2, None, .010, sides=(0, 1, 2, 3))
    roof_ = lambda y: .345 + PITCH * y                     # noqa: E731  (the slabs, when the chimney stands where the kit puts it)
    lo, hi = ([(x * k, y * k + (.02 if e else 0), roof_(y * k) + e + r.uniform(-.012, .012)) for x, y in ring] for k, e in ((w + .075, 0), (w - .012, .085)))
    for i in range(4):
        j = (i + 1) % 4; M.flat([M.vert(p, .3) for p in (lo[i], lo[j], hi[j], hi[i])], CORE)
    M.piece((-.36, -.34, -.035), (.36, .34, .012), WOOD, 0, None, .004)
    for y in (-.25, .25):
        M.piece((-.80, y - .055, -.15), (.80, y + .055, -.03), WOOD, 0, None, .004)
    for x in (-.68, .68):                                  # hangs the upper bearer from the rafters
        M.piece((x - .045, .205, -.05), (x + .045, .295, .40), WOOD, 2, None, .003, sides=(0, 1, 2, 3))


def gable(M, kind):
    """Half an edge of gable wall. Its pattern is laid out in the block; the material shifts it by the block's place, so it runs on (surface + 32)."""
    M.ground = False; w, h, n = RUN / 2, RUN * PITCH, 4; s = {"gable_l": 1, "gable_r": -1}.get(kind, 0); xs = [-w + RUN * i / n for i in range(n + 1)]; top = lambda x: h if not s else h * (s * x + w) / RUN       # noqa: E731
    for y, surf in ((-T2, OUTER), (T2, INNER)):
        cols = []
        for i, x in enumerate(xs):
            t = top(x); m = t / 2 + (M.r.uniform(-.06, .06) if 0 < i < n and t > .3 else 0); cols.append([(x, y, z) for z in ((-.02, m, t) if t > 1e-6 else (-.02,))])
        wear = lambda p: .30 if abs(p[0]) > w - 1e-6 or p[2] in (-.02, h) else .30 + .35 * noise.noise(Vector((p[0] * 2, p[2] * 2, y * 9)))                                     # noqa: E731
        for a, b in zip(cols, cols[1:]):
            for q in ([[a[0], b[0], b[1], a[1]], [a[1], b[1], b[2], a[2]]] if len(a) == len(b) == 3 else [[a[0], b[0], b[1]], [a[0], b[1], b[2]]] if len(a) == 1 else [[a[0], b[0], a[1]], [a[1], b[0], a[2]]]):
                M.flat([M.vert(p, wear(p)) for p in (q if y < 0 else q[::-1])], surf)
    M.flat([M.vert(p) for p in ((-w, -T2, top(-w)), (w, -T2, top(w)), (w, T2, top(w)), (-w, T2, top(-w)))], CORE)


def build():
    out = {}
    def add(name, seed, fn, *a):
        M = Mesh(seed); fn(M, *a); out[name] = M.build(name)
    add("wall_whole", 1, wall_whole); add("wall_damaged", 2, broken_wall, 20, (-1, 1.05, .40), (-.30, .26), (-.42, .27)); add("window_whole", 3, window_whole); add("window_damaged", 4, window_damaged, 31)
    add("window_open_whole", 3, window_whole, True); add("glass_bit_whole", 40, glass_bit); add("wood_bit_whole", 41, wood_bit)
    add("corner_whole", 5, corner, ()); add("corner_damaged", 6, corner, BITES); add("quoin_whole", 7, quoin); add("quoin_damaged", 7, quoin, BITES); add("trim_whole", 8, trim); add("trim_damaged", 8, trim, True)
    add("door_whole", 9, door, K.DOOR[0], K.DOOR[2]); add("door_wide_whole", 10, door, K.WIDE[0], K.WIDE[2]); add("door_leaf_whole", 11, leaf, K.DOOR[0] + 2 * HANG, K.DOOR[2])
    add("door_wide_leaf_l_whole", 12, leaf, K.WIDE[0] / 2 + HANG - .001, K.WIDE[2], True); add("door_wide_leaf_r_whole", 13, lambda M: mirrored(M, turned, K.WIDE[0] / 2 + HANG - .001))
    add("floor_whole", 14, floor); add("floor_stairs_whole", 15, floor_stairs); add("stairs_whole", 16, stairs); add("rail_whole", 17, rail)
    add("band_whole", 18, band); add("joint_whole", 19, joint); add("base_whole", 20, base); add("base_corner_whole", 21, base_corner); add("doorstep_whole", 22, doorstep)
    add("roof_whole", 23, roof); add("eaves_whole", 24, eaves); add("eaves_l_whole", 25, verge, -1, True); add("eaves_r_whole", 26, verge, 1, True); add("verge_l_whole", 27, verge, -1); add("verge_r_whole", 28, verge, 1)
    add("ridge_whole", 29, ridge); add("ridge_l_whole", 30, ridge, -.45, 0, -1); add("ridge_r_whole", 31, ridge, 0, .45, 1); add("chimney_whole", 32, chimney)
    for i, n in enumerate(("gable_l", "gable_r", "gable_fill")):
        add(n + "_whole", 33 + i, gable, n)
    import game; game.add_all(add)
    limit = dict(inner=300, gate=150, steps=600, ramp=150, roof=500, eaves=300, verge=250, ridge=200, chimney=300, gable=150, band=150, joint=260, base=150, doorstep=300, floor=150, stairs=500, rail=300, door=600, wall=300, window=600, glass=4, wood=12, corner=300, quoin=300, trim=300)
    for n, me in out.items():
        t = sum(len(p.vertices) - 2 for p in me.polygons); top = limit[n.split("_")[0]] * (2 if n.startswith("floor_") else 1) * (1.5 if n.endswith("damaged") else 1); print("FIN", n, "triangles", t, "limit", int(top), "" if t <= top else "TOO MANY")
        if n in ("wall_damaged", "window_damaged"):        # nothing may stand in the promised opening
            w, z0, z1 = K.HOLE; bad = [v.co for v in me.vertices if abs(v.co.x) < w / 2 - .003 and z0 + .003 < v.co.z < z1 - .003]; print("CLEAR", n, "ok" if not bad else [[round(c, 3) for c in p] for p in bad[:6]])
        if n in ("door_whole", "door_wide_whole"):                # the doorstone may stand up 2.2 cm at its ends
            w, _, t = K.DOOR if n == "door_whole" else K.WIDE; bad = [v.co[:] for v in me.vertices if abs(v.co.x) < w / 2 - .004 and .024 < v.co.z < t - .004]; print("CLEAR", n, "ok" if not bad else bad[:6])
    swing_check(out)
    import far; far.add_all(lambda n, seed, fn, *a: add(n + "_far", seed, fn, *a))
    for n in [n for n in out if n.endswith("_far")]:
        t, w = (sum(len(p.vertices) - 2 for p in out[k].polygons) for k in (n, n.replace("_far", "_whole"))); co = [[v.co for v in out[k].vertices] for k in (n, n.replace("_far", "_whole"))]
        off = max(abs(f(p[i] for p in co[0]) - f(p[i] for p in co[1])) for f in (min, max) for i in range(3)); print("FAR", n, "triangles", t, "of", w, "outline within %.3f" % off, "" if t <= 90 or n.startswith("stairs") else "TOO MANY", "" if off < .12 else "OUTLINE")
    return out


if __name__ == "__main__":
    build()
