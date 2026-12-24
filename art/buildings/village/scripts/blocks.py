"""Grey blocks for the village building kit: right measures, names, sockets and states, no finished models.

    blender -b --factory-startup --python art/buildings/village/scripts/blocks.py

Writes greybox/village_greybox.glb (one node per block and state) and greybox/blocks.json. See
docs/buildings-proposal.md. Blender axes: a wall's outside faces -Y (glTF +Z), Z is up.
Everything a panel owns lies between two posts, so a broken panel never cuts into its neighbour.
"""
import json, math, random, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

GRID, HEIGHT, POST, BAND = 3.0, 3.00, 0.30, 0.25          # bay, floor to floor, wall and post thickness, floor zone
LEN, CLEAR = GRID - POST, HEIGHT - BAND                    # wall panel 2.70 x 2.75
RISE, GOING, STEPS = HEIGHT / 17, 0.26, 17                 # 17 risers, 16 treads: inside the range of the asset contract, section 8
RUN, PITCH, ROOF = 1.5, 0.7, 0.24                          # roof block: 1.5 m in plan, 35 degrees, thickness measured upright
DOOR, WINDOW, WIDE = (1.30, 0.0, 2.20), (1.20, 1.00, 2.25), (2.20, 0.0, 2.30)       # width, bottom, top
GATE = (2.70, 0.0, 2.70)                                   # the whole panel between two corners, for vehicles
HOLE = (1.20, 0.50, 2.30)                                  # climb-through hole: its lower edge fits vault_low
STATES = ("whole", "damaged", "gone")


def rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def span(o):
    return rect(-o[0] / 2, o[0] / 2, o[1], o[2])


def jag(points, seed, step=0.16, amp=0.05, keep=lambda a, b: False):
    """Break every edge of a closed outline up; keep(a, b) leaves an edge straight."""
    rnd, out = random.Random(seed), []
    for a, b in zip(points, points[1:] + points[:1]):
        out.append(a)
        if keep(a, b):
            continue
        d = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(d / step)); nx, nz = (b[1] - a[1]) / d, (a[0] - b[0]) / d
        for i in range(1, n):
            t, e = (i + rnd.uniform(-0.3, 0.3)) / n, rnd.uniform(0, amp)           # only outward: the clear size stays
            out.append((a[0] + (b[0] - a[0]) * t + nx * e, a[1] + (b[1] - a[1]) * t + nz * e))
    return out


def hole(o, seed):
    """Broken hole that keeps o clear: outline just outside it."""
    return jag(span(o), seed, amp=0.10)


def stub(seed, length=LEN, low=0.10, high=0.33):
    rnd, n = random.Random(seed), 12
    top = [(length / 2 - length * i / n, rnd.uniform(low, high)) for i in range(n + 1)]
    return [(-length / 2, 0.0), (length / 2, 0.0)] + top


class Part:
    """Pieces of one block in one state: meshes with a surface tag, and collision boxes."""
    def __init__(self):
        self.mesh, self.boxes, self.ramps = [], [], []

    def slab(self, outline, holes=(), thick=POST, tag="wall", m=None):
        """Outline in (x, z), extruded along y, centred on y = 0."""
        cu = bpy.data.curves.new("p", "CURVE"); cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", thick / 2
        for loop in (outline, *holes):
            s = cu.splines.new("POLY"); s.points.add(len(loop) - 1); s.use_cyclic_u = True
            for p, (x, z) in zip(s.points, loop):
                p.co = (x, z, 0, 1)
        o = bpy.data.objects.new("p", cu); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
        me.transform((m or Matrix()) @ Matrix.Rotation(math.pi / 2, 4, "X")); self.mesh.append((me, tag))
        return self

    def box(self, lo, hi, tag="wall", solid=True, m=None):
        v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        me = bpy.data.meshes.new("b"); me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        if m:
            me.transform(m)
        self.mesh.append((me, tag))
        if solid:
            self.hit(lo, hi)
        return self

    def hit(self, lo, hi):
        if all(b - a > 0.02 for a, b in zip(lo, hi)):
            self.boxes.append([[round(v, 3) for v in lo], [round(v, 3) for v in hi]])
        return self

    def ramp(self, a, b, width, thick):
        """Sloping collision: the middle of its top edge runs from a to b."""
        self.ramps.append((a, b, width, thick))
        return self

    def around(self, o, length=LEN, height=CLEAR, thick=POST):
        """Collision of a wall with one opening."""
        w, z0, z1, t, h = o[0] / 2, o[1], o[2], thick / 2, length / 2
        for lo, hi in (((-h, -t, 0), (-w, t, height)), ((w, -t, 0), (h, t, height)), ((-w, -t, 0), (w, t, z0)), ((-w, -t, z1), (w, t, height))):
            self.hit(lo, hi)
        return self


def wall(opening=None, broken=HOLE, seed=1, thick=POST, tag="wall"):
    out, h, t = rect(-LEN / 2, LEN / 2, 0, CLEAR), LEN / 2, thick / 2
    # a door opening touches the floor, so it is cut from the outline, not a hole in it
    def cut(o, loop):
        if o[1] > 0:
            return Part().slab(out, [loop], thick, tag).around(o, thick=thick)
        a = sorted([p for p in loop if p[1] > 0.001 and p[0] < 0], key=lambda p: p[1])
        top = sorted([p for p in loop if p[1] >= o[2] - 0.001], key=lambda p: p[0])
        b = sorted([p for p in loop if p[1] > 0.001 and p[0] > 0], key=lambda p: -p[1])
        seq = [p for p in a if p not in top] + top + [p for p in b if p not in top]
        return Part().slab([(-h, 0), (-o[0] / 2, 0)] + seq + [(o[0] / 2, 0), (h, 0), (h, CLEAR), (-h, CLEAR)], (), thick, tag).around(o, thick=thick)
    whole = cut(opening, span(opening)) if opening else Part().slab(out, (), thick, tag).hit((-h, -t, 0), (h, t, CLEAR))
    return whole, cut(broken, hole(broken, seed)), Part().slab(stub(seed + 50), (), thick, tag).hit((-h, -t, 0), (h, t, 0.25))


def joint():
    """Where beams meet inside the house without a post under them."""
    t = POST / 2
    a = lambda k: Part().box((-t * k, -t * k, 0), (t * k, t * k, BAND), "timber")          # noqa: E731
    return a(1), a(0.9), Part()


def gate():
    """Nothing but a lining under the band: the corners are its posts and the band its lintel."""
    h, t = LEN / 2, POST / 2
    a = Part().box((-h, -t, GATE[2]), (h, t, CLEAR), "timber")
    b = Part()
    for x0, x1 in ((-h, -0.55), (0.80, h)):                # a stretch of the lining is torn out
        b.box((x0, -t, GATE[2]), (x1, t, CLEAR), "timber")
    return a, b, Part()


def beam(length=LEN, z0=0.0, z1=BAND, tag="timber", seed=3):
    h, t = length / 2, POST / 2
    a = Part().box((-h, -t, z0), (h, t, z1), tag)
    b = Part().slab(jag(rect(-h, h, z0, z1), seed, 0.2, -0.05, lambda p, q: p[0] == q[0]), (), POST, tag).hit((-h, -t, z0), (h, t, z1))
    c = Part()
    for s in (-1, 1):
        e = s * (h - 0.35)
        c.slab([(s * h, z0), (e, z0 + 0.04), (e + s * 0.08, (z0 + z1) / 2), (e - s * 0.06, z1), (s * h, z1)], (), POST, tag).hit((min(s * h, e), -t, z0), (max(s * h, e), t, z1))
    return a, b, c


def post():
    t = POST / 2
    a = Part().box((-t, -t, 0), (t, t, HEIGHT), "stone")
    b = Part().slab(jag(rect(-t, t, 0, HEIGHT), 9, 0.2, -0.06, lambda p, q: p[1] == q[1]), (), POST * 0.94, "stone").hit((-t, -t, 0), (t, t, HEIGHT))
    return a, b, Part().slab([(-t, 0), (t, 0), (t, 0.25), (0.03, 0.33), (-0.05, 0.2), (-t, 0.3)], (), POST, "stone").hit((-t, -t, 0), (t, t, 0.25))


FLAT = Matrix.Translation((0, 0, -BAND / 2)) @ Matrix.Rotation(-math.pi / 2, 4, "X")     # a slab in (x, z) laid down as (x, y)


def floor(lx=LEN, ly=LEN, opening=None):
    x, y = lx / 2, ly / 2
    def part(holes, boxes):
        p = Part().slab(rect(-x, x, -y, y), holes, BAND, "floor", FLAT)
        for b in boxes:
            p.hit((b[0], b[2], -BAND), (b[1], b[3], 0))
        return p
    def ring(o):
        return [(-x, x, -y, o[2]), (-x, x, o[3], y), (-x, o[0], o[2], o[3]), (o[1], x, o[2], o[3])]
    flip = lambda o: rect(o[0], o[1], o[2], o[3])                                          # noqa: E731
    rim = 0.45
    gone = part([jag(rect(-x + rim, x - rim, -y + rim, y - rim), 21, 0.3 if ly < 3 else 0.6, 0.22)], ring((-x + rim, x - rim, -y + rim, y - rim)))
    if opening:
        near = (opening[0], opening[1], opening[2] - 0.8, opening[3])
        return part([flip(opening)], ring(opening)), part([jag(flip(near), 22, 0.25, 0.10, lambda a, b: a[0] == b[0] == opening[1])], ring(near)), gone
    o = (-0.6, 0.6, -0.6, 0.6)
    return part([], [(-x, x, -y, y)]), part([jag(flip(o), 23, 0.2, 0.15)], ring(o)), gone


STAIR = (0.05, 1.35, -2.08)                                # x from, x to, y of the first riser; climbs towards +y


def stairs():
    x0, x1, y0 = STAIR
    def flight(steps):
        p = Part()
        for i in steps:
            y, z = y0 + i * GOING, (i + 1) * RISE
            p.box((x0, y, z - 0.06), (x1, y + GOING + 0.02, z), "timber", False).box((x0, y, max(0, z - RISE - 0.10)), (x1, y + 0.03, z - 0.06), "timber", False)
        runs = []
        for i in steps:                                    # one ramp along the step edges per unbroken run
            if runs and runs[-1][1] == i - 1:
                runs[-1][1] = i
            else:
                runs.append([i, i])
        for a, b in runs:
            p.ramp(((x0 + x1) / 2, y0 + (a - 1 if a == 0 else a) * GOING, a * RISE if a == 0 else (a + 1) * RISE), ((x0 + x1) / 2, y0 + b * GOING, (b + 1) * RISE), x1 - x0, 0.25)
        return p
    n = STEPS - 1                                          # the last riser is the upper floor itself
    return flight(range(n)), flight([i for i in range(n) if i not in (6, 7, 8)]), flight(range(3))


def roof(kind):
    """Pitched blocks: origin on the grid line at the lower edge, underside through the origin, rising to +y."""
    z = lambda y: PITCH * y                                                                # noqa: E731
    def sheet(x0, x1, y0, y1, holes=(), outline=None, tag="roof"):
        s = math.hypot(1, PITCH); m = Matrix(((1, 0, 0, 0), (0, 0, 1 / s, 0), (0, 1, PITCH / s, 0), (0, 0, 0, 1)))
        # outline in (x, y measured in plan); built flat and sheared onto the slope so both edges stay upright
        p = Part().slab(outline or rect(x0, x1, y0, y1), holes, ROOF, tag, Matrix.Translation((0, 0, ROOF / 2)) @ Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, PITCH, 1, 0), (0, 0, 0, 1))) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
        k = 3
        for i in range(k):
            a, b = y0 + (y1 - y0) * i / k, y0 + (y1 - y0) * (i + 1) / k
            if not holes and not outline:
                p.hit((x0, a, z(a)), (x1, b, z(b) + ROOF))
        return p
    if kind == "slope":
        x = GRID / 2
        d = sheet(-x, x, 0, RUN, [jag(rect(-0.65, 0.65, 0.15, 1.30), 31, 0.2, 0.10)])
        for sx in (-1, 1):
            d.hit((min(sx * 0.7, sx * x), 0, 0.0), (max(sx * 0.7, sx * x), RUN / 2, z(RUN / 2) + ROOF)).hit((min(sx * 0.7, sx * x), RUN / 2, z(RUN / 2)), (max(sx * 0.7, sx * x), RUN, z(RUN) + ROOF))
        g = Part()
        for i, (c, e) in enumerate(((-1.4, 1.5), (-0.45, 0.8), (0.5, 1.5), (1.4, 0.55))):
            g.slab(rect(c - 0.05, c + 0.05, 0, e), (), 0.16, "timber", Matrix.Translation((0, 0, 0.08)) @ Matrix(((1, 0, 0, 0), (0, 1, 0, 0), (0, PITCH, 1, 0), (0, 0, 0, 1))) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
        return sheet(-x, x, 0, RUN), d, g
    if kind == "eaves":
        x, e = GRID / 2, 0.60
        return (sheet(-x, x, -e, 0), sheet(0, 0, 0, 0, (), jag(rect(-x, x, -e, 0), 33, 0.25, -0.22, lambda a, b: not (a[1] == b[1] == -e))), Part())
    if kind in ("eaves_l", "eaves_r"):                     # closes the corner between eaves and verge
        x0, x1 = (-0.45, 0) if kind == "eaves_l" else (0, 0.45)
        return sheet(x0, x1, -0.60, 0), sheet(0, 0, 0, 0, (), jag(rect(x0, x1, -0.60, 0), 34, 0.25, -0.14, lambda a, b: not (a[1] == b[1] == -0.60))), Part()
    s = -1 if kind == "verge_l" else 1
    x0, x1 = sorted((0.0, s * 0.45))
    return (sheet(x0, x1, 0, RUN), sheet(0, 0, 0, 0, (), jag(rect(x0, x1, 0, RUN), 35, 0.25, -0.16, lambda a, b: not (a[0] == b[0] == s * 0.45))), Part())


def ridge(length=GRID):
    x = length / 2
    def cap(x0, x1):
        m = Matrix.Rotation(math.pi / 2, 4, "Z")
        o = [(-0.24, ROOF - 0.24 * PITCH), (0.24, ROOF - 0.24 * PITCH), (0.24, ROOF - 0.24 * PITCH + 0.07), (0, ROOF + 0.09), (-0.24, ROOF - 0.24 * PITCH + 0.07)]
        return Part().slab(o, (), x1 - x0, "roof", Matrix.Translation(((x0 + x1) / 2, 0, 0)) @ m).hit((x0, -0.24, ROOF - 0.17), (x1, 0.24, ROOF + 0.09))
    d = cap(-x, -0.35); e = cap(0.55, x); d.mesh += e.mesh; d.boxes += e.boxes
    return cap(-x, x), d, Part()


def rail():
    """Around the stairwell: three along its side, one across its low end."""
    w = 1.33 / 2
    def part(xs, top):
        p = Part()
        for x in xs:
            p.box((x - 0.04, -0.04, 0), (x + 0.04, 0.04, 1.0), "timber", False)
        if top:
            p.box((top[0], -0.04, 0.92), (top[1], 0.04, 1.0), "timber", False).box((top[0], -0.02, 0.45), (top[1], 0.02, 0.53), "timber", False)
            p.hit((top[0], -0.04, 0), (top[1], 0.04, 1.0))
        return p
    return part((-w + 0.04, 0, w - 0.04), (-w, w)), part((-w + 0.04, 0), (-w, 0.1)), Part()


def gable(kind):
    h, w = RUN * PITCH, RUN / 2
    s = {"gable_l": 1, "gable_r": -1}.get(kind)
    out = [(-s * w, 0), (s * w, 0), (s * w, h)] if s else rect(-w, w, 0, h)
    a = Part().slab(out, (), POST, "gable")
    if s:
        for i in range(3):
            p, q = sorted((-s * w + s * RUN * i / 3, -s * w + s * RUN * (i + 1) / 3)); a.hit((p, -POST / 2, 0), (q, POST / 2, h * (i + 0.5) / 3))
        b = Part().slab([(-s * w, 0), (-s * 0.1, 0), (-s * 0.18, 0.2), (0.0, 0.33), (s * 0.12, 0.6), (s * w, 0.72), (s * w, h), ], (), POST, "gable").hit((min(-s * w, -s * 0.1), -POST / 2, 0), (max(-s * w, -s * 0.1), POST / 2, 0.3))
    else:
        a.hit((-w, -POST / 2, 0), (w, POST / 2, h)); o = (0.8, 0.2, 0.85)
        b = Part().slab(out, [hole(o, 41)], POST, "gable").around(o, RUN, h)
    return a, b, Part().slab(stub(43, RUN, 0.05, 0.22), (), POST, "gable").hit((-w, -POST / 2, 0), (w, POST / 2, 0.12))


def foundation(x):
    t, d = 0.20, HEIGHT / 2
    a = lambda tag="stone": Part().box((-x, -t, -d), (x, t, 0), tag)                       # noqa: E731
    return a(), None, None


def steps():
    p = Part()
    for i in range(4):
        p.box((-0.75, -0.20 - (i + 1) * GOING, -HEIGHT / 2), (0.75, -0.20 - i * GOING, -(i + 1) * RISE), "stone")
    return p, None, None


def chimney():
    w = 0.30
    top = Part().box((-w, -w, 0), (w, w, 1.2), "stone").box((-w - 0.06, -w - 0.06, 1.2), (w + 0.06, w + 0.06, 1.3), "stone")
    b = Part().slab([(-w, 0), (w, 0), (w, 0.55), (0.1, 0.8), (-0.05, 0.62), (-w, 0.95)], (), 2 * w, "stone").hit((-w, -w, 0), (w, w, 0.6))
    return top, b, Part().slab([(-w, 0), (w, 0), (w, 0.1), (0, 0.2), (-w, 0.08)], (), 2 * w, "stone")


def heap(size, seed):
    """Rubble: a mound with a flat, straight front top edge to take cover behind."""
    lx, ly, h = size; rnd = random.Random(seed); nx, ny = 14, 8; v, f = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            a, b = 2 * i / nx - 1, 2 * j / ny - 1
            k = min(1, (1 - abs(a) ** 4) * 1.5) * min(1, (1 - abs(b) ** 2.2) * 1.6)
            v.append((a * lx / 2 + rnd.uniform(-.04, .04), b * ly / 2 + rnd.uniform(-.04, .04), max(0, h * k - (rnd.uniform(0, .10) if 0 < k < 1 else 0))))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; f.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new("h"); me.from_pydata(v, [], f); p = Part(); p.mesh.append((me, "rubble"))
    p.hit((-lx * .42, -ly * .3, 0), (lx * .42, ly * .3, h)).hit((-lx / 2, -ly * .45, 0), (lx / 2, ly * .45, h * .5))
    return p, None, None


CATALOGUE = {                                              # name: (where it sits on the grid, builder, what it carries)
    "base": ("edge", lambda: foundation(LEN / 2), "wall"), "base_corner": ("vertex", lambda: foundation(0.20), "corner"), "doorstep": ("edge", steps, None),
    "wall": ("edge", lambda: wall(), "band"), "window": ("edge", lambda: wall(WINDOW, seed=2), "band"),
    "door": ("edge", lambda: wall(DOOR, (1.80, 0.0, 2.38), 3), "band"), "door_wide": ("edge", lambda: wall(WIDE, (2.40, 0.0, 2.42), 4), "band"),
    "gate": ("edge", gate, "band"),
    "corner": ("vertex", post, "corner"), "band": ("edge", beam, "floor"), "joint": ("vertex", joint, "band"),
    "inner_wall": ("edge", lambda: wall(None, HOLE, 5, 0.14, "inner"), None), "inner_door": ("edge", lambda: wall(DOOR, (1.80, 0.0, 2.38), 6, 0.14, "inner"), None),
    "floor": ("cell", floor, None), "floor_stairs": ("cells 1x2", lambda: floor(LEN, 2 * GRID - POST, (-0.05, 1.34, -1.90, 2.10)), None), "stairs": ("cells 1x2", stairs, None), "rail": ("floor_stairs", rail, None),
    "gable_l": ("half edge", lambda: gable("gable_l"), "roof"), "gable_r": ("half edge", lambda: gable("gable_r"), "roof"), "gable_fill": ("half edge", lambda: gable("gable_fill"), "gable"),
    "roof": ("half cell", lambda: roof("slope"), None), "eaves": ("edge", lambda: roof("eaves"), None), "eaves_l": ("vertex", lambda: roof("eaves_l"), None), "eaves_r": ("vertex", lambda: roof("eaves_r"), None),
    "verge_l": ("half edge", lambda: roof("verge_l"), None), "verge_r": ("half edge", lambda: roof("verge_r"), None), "ridge": ("edge", ridge, None), "chimney": ("on the roof", chimney, None),
    "rubble_low": ("free", lambda: heap((2.4, 1.2, 0.5), 61), None), "rubble_high": ("free", lambda: heap((2.6, 1.8, 1.15), 62), None),
}
OPENING = {"window": WINDOW, "door": DOOR, "door_wide": WIDE, "gate": GATE, "inner_door": DOOR}


def sockets(name, where):
    """Named points where neighbours meet, in block space (Blender axes)."""
    if where == "edge" and name.startswith(("wall", "inner", "door", "window", "gate")):
        return {"socket_l": (-GRID / 2, 0, 0), "socket_r": (GRID / 2, 0, 0), "socket_top": (0, 0, CLEAR), "socket_bottom": (0, 0, 0)}
    if name in ("band", "base"):
        return {"socket_l": (-GRID / 2, 0, 0), "socket_r": (GRID / 2, 0, 0), "socket_top": (0, 0, BAND if name == "band" else 0)}
    if name == "corner":
        return {"socket_top": (0, 0, HEIGHT), "socket_bottom": (0, 0, 0)}
    if name == "floor_stairs":                             # rail_1 to rail_3 turned 90 degrees, rail_4 not turned
        return {**{f"rail_{i + 1}": (-0.09, -1.90 + 1.333 * (i + 0.5), 0) for i in range(3)}, "rail_4": (0.645, -1.94, 0)}
    if name == "stairs":
        return {"stair_bottom": (0.7, STAIR[2], 0), "stair_top": (0.7, STAIR[2] + (STEPS - 1) * GOING, HEIGHT)}
    if name == "roof":
        return {"socket_low": (0, 0, 0), "socket_high": (0, RUN, RUN * PITCH)}
    return {}


def material():
    m = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
    if not m.use_nodes:
        m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.5, 0.5, 0.5, 1), 0.9
    return m


def build(names=None):
    """{(block, state): mesh}; and the same key in PARTS keeps tags and collision."""
    out = {}
    for name, (_, make, _) in CATALOGUE.items():
        if names and name not in names:
            continue
        for state, part in zip(STATES, make()):
            if part is None:
                continue
            PARTS[name, state] = part
            me = bpy.data.meshes.new(f"{name}_{state}"); v, f = [], []
            for src, _ in part.mesh:
                k = len(v); v += [q.co.copy() for q in src.vertices]; f += [[i + k for i in p.vertices] for p in src.polygons]
            me.from_pydata(v, [], f); me.materials.append(material())
            me.validate(); me.update(); out[name, state] = me
    return out


PARTS = {}
TRIANGLES = [("window", 600), ("door", 600), ("inner_d", 600), ("floor", 150), ("stairs", 500), ("roof", 500)]       # near level, the game's limits
EDGE = "one grid edge between two vertices"


def info(takes, joins, carries, needs, unless=""):
    return {"takes": takes, "joins": joins, "carries": carries, "carriedBy": needs, **({"note": unless} if unless else {})}


_wall = lambda up, note="": info(EDGE, ["corner left", "corner right", "band above", "base or band below"], up, ["base", "band"], note)       # noqa: E731
INFO = {
    "base": info(EDGE, ["base_corner left", "base_corner right"], ["wall", "window", "door", "door_wide", "floor"], [], "1.50 m deep; stack another one 1.50 m lower on a slope"),
    "base_corner": info("one grid vertex", ["base, up to 4"], ["corner"], []),
    "doorstep": info("free ground outside a door, 1.24 m out", ["door above"], [], [], "origin on the wall line; stack 0.706 m lower and 1.04 m further out for more steps"),
    "wall": _wall(["band"]), "window": _wall(["band"]), "door": _wall(["band"]), "door_wide": _wall(["band"], "barn door or shop front"),
    "gate": _wall([], "opening for vehicles, 2.70 x 2.70 m; the two corners and the band above are its posts and lintel, so the band must hold by its corners"),
    "corner": info("one grid vertex, one storey", ["walls and bands, up to 4"], ["corner", "band", "joint"], ["base_corner", "corner"], "stands on every vertex of the outer wall"),
    "band": info("one grid edge, the top 0.25 m of a storey", ["corner or joint left", "corner or joint right"], ["wall", "window", "door", "door_wide", "gate", "floor", "floor_stairs", "gable_l", "gable_r", "gable_fill", "roof"], ["corner", "joint", "wall"], "holds if both ends hold, or the wall under it stands"),
    "joint": info("one grid vertex, the top 0.25 m of a storey", ["bands, up to 4"], [], ["band"], "inside the house where no corner stands"),
    "inner_wall": info(EDGE, ["corner or joint left", "corner or joint right"], [], ["floor", "base"], "0.14 m thick"), "inner_door": info(EDGE, ["corner or joint left", "corner or joint right"], [], ["floor", "base"], "0.14 m thick"),
    "floor": info("one cell; also the ceiling of the cell below", ["bands or bases on 4 sides"], ["inner_wall", "inner_door"], ["band", "base"], "holds while two opposite sides hold; the top is the storey's zero"),
    "floor_stairs": info("two cells in a row", ["bands on 6 sides"], [], ["band"], "goes above stairs, same position and turn, one storey up"),
    "stairs": info("two cells in a row, one storey", ["floor_stairs above"], [], ["floor", "base"], "starts 0.77 m inside the first cell; keep the cells before the foot and after the top open"),
    "rail": info("1.33 m on the floor", ["rail_1 to rail_4 of floor_stairs"], [], ["floor_stairs"], "rail_1 to rail_3 are turned 90 degrees, rail_4 is not"),
    "gable_l": info("half a grid edge, 1.05 m high", ["roof above", "gable_fill or band below"], ["roof"], ["band", "gable_fill"], "rises to its +X; seen from outside"),
    "gable_r": info("half a grid edge, 1.05 m high", ["roof above", "gable_fill or band below"], ["roof"], ["band", "gable_fill"], "rises to its -X; seen from outside"),
    "gable_fill": info("half a grid edge, 1.05 m high", ["gable blocks around it"], ["gable_l", "gable_r", "gable_fill"], ["band", "gable_fill"]),
    "roof": info("half a cell: 3.0 m along the ridge, 1.5 m in plan, rises 1.05 m", ["roof left, right, above, below"], ["ridge", "chimney"], ["band", "roof"], "the lowest row lies on the band, each further row on the one below; it falls when that falls. Draw the bare rafters of gone only while the row below stands"),
    "eaves": info("0.60 m outside a wall line", ["lowest roof"], [], ["roof"]),
    "eaves_l": info("0.45 x 0.60 m outside a house corner", ["eaves at its +X", "verge_l above"], [], ["roof"], "origin on the corner of the grid"), "eaves_r": info("0.45 x 0.60 m outside a house corner", ["eaves at its -X", "verge_r above"], [], ["roof"], "origin on the corner of the grid"),
    "verge_l": info("0.45 m outside a gable, 1.5 m in plan", ["roof at its +X"], [], ["roof"]), "verge_r": info("0.45 m outside a gable, 1.5 m in plan", ["roof at its -X"], [], ["roof"]),
    "ridge": info("3.0 m along the ridge", ["highest roof on both sides"], [], ["roof"], "holds if one side holds"),
    "chimney": info("0.60 x 0.60 m through the roof", ["roof"], [], ["roof"], "sink it until it passes the roof"),
    "rubble_low": info("2.4 x 1.2 m", [], [], [], "vault_low clears it"), "rubble_high": info("2.6 x 1.8 m", [], [], [], "cover for a crouched soldier"),
}


def passages(name, state):
    """Openings a soldier can use, in block space: across is the block's X, z is its Y in glTF."""
    out, o = [], OPENING.get(name)
    if state == "gone" and name in ("wall", "window", "door", "door_wide", "inner_wall", "inner_door"):
        return [{"kind": "gone", "width": LEN, "bottom": 0.33, "top": CLEAR, "use": "step over"}]
    if state == "damaged" and name in ("wall", "window", "inner_wall"):
        return [{"kind": "hole", "width": HOLE[0], "bottom": HOLE[1], "top": HOLE[2], "use": "vault_low"}]
    if name == "gate":
        return [{"kind": "gate", "width": GATE[0], "bottom": 0.0, "top": GATE[2] if state == "whole" else CLEAR, "use": "drive"}]
    if o:
        w, a, b = {"door": (1.80, 0.0, 2.38), "inner_door": (1.80, 0.0, 2.38), "door_wide": (2.40, 0.0, 2.42)}[name] if state == "damaged" else o
        return [{"kind": "window" if a else "door", "width": w, "bottom": a, "top": b, "use": "vault_medium" if a else "run"}]
    if name == "floor" and state != "whole":
        return [{"kind": "drop", "width": 1.2 if state == "damaged" else 1.8, "use": "fall through"}]
    return out


def house(nx, ny, storeys, openings, stair=None):
    """Tiny generator, to prove that the blocks meet: yields (block, position, turn in degrees, storey, key)."""
    W, D = nx * GRID, ny * GRID
    sides = {"front": (nx, lambda i: ((i + .5) * GRID, 0), 0), "back": (nx, lambda i: ((i + .5) * GRID, D), 180), "left": (ny, lambda i: (0, (i + .5) * GRID), -90), "right": (ny, lambda i: (W, (i + .5) * GRID), 90)}
    edge = [(i, j) for i in range(nx + 1) for j in range(ny + 1) if i in (0, nx) or j in (0, ny)]
    for i, j in edge:
        yield "base_corner", (i * GRID, j * GRID, 0), 0, -1, f"fp{i}{j}"
    for k in range(-1, storeys):
        z = k * HEIGHT
        for side, (n, at, turn) in sides.items():
            for i in range(n):
                x, y = at(i)
                if k < 0:
                    yield "base", (x, y, 0), turn, -1, f"f{side}{i}"
                else:
                    yield openings.get((side, i, k), "wall"), (x, y, z), turn, k, f"{side}{i}_{k}"
                    yield "band", (x, y, z + CLEAR), turn, k, f"b{side}{i}_{k}"
        for i in range(nx + 1):
            for j in range(ny + 1):
                if k >= 0 and (i, j) in edge:
                    yield "corner", (i * GRID, j * GRID, z), 0, k, f"p{i}{j}_{k}"
                elif (i, j) not in edge and k < storeys - 1:
                    yield "joint", (i * GRID, j * GRID, z + CLEAR), 0, k, f"j{i}{j}_{k}"
        if k < storeys - 1:                                # the floor of storey k + 1 and the beams it lies on
            for i in range(nx):
                for j in range(ny):
                    if stair and k >= 0 and i == stair[0] and j in (stair[1], stair[1] + 1):
                        continue
                    yield "floor", ((i + .5) * GRID, (j + .5) * GRID, z + HEIGHT), 0, k + 1, f"fl{i}{j}_{k + 1}"
                    if j:
                        yield "band", ((i + .5) * GRID, j * GRID, z + CLEAR), 0, k, f"bx{i}{j}_{k}"
            for i in range(1, nx):
                for j in range(ny):
                    yield "band", (i * GRID, (j + .5) * GRID, z + CLEAR), 90, k, f"by{i}{j}_{k}"
            if stair and k >= 0:
                p = ((stair[0] + .5) * GRID, (stair[1] + 1) * GRID)
                yield "floor_stairs", (*p, z + HEIGHT), 0, k + 1, f"fs_{k + 1}"
                yield "stairs", (*p, z), 0, k, f"st_{k}"
                for n, q in sockets("floor_stairs", "").items():
                    yield "rail", (p[0] + q[0], p[1] + q[1], z + HEIGHT), 0 if n == "rail_4" else 90, k + 1, f"{n}_{k + 1}"
    top, half = storeys * HEIGHT, ny                       # ridge along x; every slope is ny blocks of 1.5 m
    for s, turn, y0, d in (("a", 0, 0, 1), ("b", 180, D, -1)):
        for i in range(nx):
            yield "eaves", ((i + .5) * GRID, y0, top), turn, storeys, f"e{s}{i}"
            for r in range(half):
                yield "roof", ((i + .5) * GRID, y0 + d * r * RUN, top + r * RUN * PITCH), turn, storeys, f"r{s}{i}{r}"
        for r in range(half):
            for x, side in ((0, "l"), (W, "r")):
                name = "verge_" + (side if s == "a" else "lr"[side == "l"])
                if not r:
                    yield name.replace("verge", "eaves"), (x, y0, top), turn, storeys, f"ec{s}{side}"
                yield name, (x, y0 + d * r * RUN, top + r * RUN * PITCH), turn, storeys, f"v{s}{side}{r}"
                t = -90 if side == "l" else 90
                y = y0 + d * (r + .5) * RUN
                yield ("gable_l" if (d < 0) == (side == "l") else "gable_r"), (x, y, top + r * RUN * PITCH), t, storeys, f"g{s}{side}{r}"
                for q in range(r):
                    yield "gable_fill", (x, y, top + q * RUN * PITCH), t, storeys, f"gf{s}{side}{r}{q}"
    for i in range(nx):
        yield "ridge", ((i + .5) * GRID, D / 2, top + half * RUN * PITCH), 0, storeys, f"ri{i}"


def place(meshes, item, state="whole", origin=(0, 0, 0)):
    name, p, turn, _, key = item
    if (name, state) not in meshes:
        state = "whole"
    o = bpy.data.objects.new(f"{key}:{name}_{state}", meshes[name, state]); o.matrix_world = Matrix.Translation(Vector(p) + Vector(origin)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    bpy.context.scene.collection.objects.link(o)
    return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    here = Path(__file__).resolve().parents[1]; out = here / "greybox"; out.mkdir(exist_ok=True)
    meshes, spec, gltf = build(), {}, lambda v: [round(v[0], 3), round(v[2], 3), round(-v[1], 3) + 0.0]
    for (name, state), me in meshes.items():
        where, _, holds = CATALOGUE[name]
        if me.vertices:
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(f"{name}_{state}", me))
        s = spec.setdefault(name, {**INFO[name], "sits": where, "breaks": (name, "gone") in meshes,
                                   "sockets": {k: gltf(v) for k, v in sockets(name, where).items()}, "states": {}})
        c, p = [q.co for q in me.vertices], PARTS[name, state]
        box = lambda lo, hi: {"min": gltf((lo[0], hi[1], lo[2])), "max": gltf((hi[0], lo[1], hi[2]))}           # noqa: E731
        s["states"][state] = {"node": f"{name}_{state}" if c else None, "triangles": sum(len(q.vertices) - 2 for q in me.polygons),
                              "bounds": box([min(q[i] for q in c) for i in range(3)], [max(q[i] for q in c) for i in range(3)]) if c else None,
                              "passages": passages(name, state), "collision": [box(lo, hi) for lo, hi in p.boxes],
                              "ramps": [{"from": gltf(a), "to": gltf(b), "width": round(w, 3), "thickness": t} for a, b, w, t in p.ramps]}
        limit = 8 if state == "damaged" else 6
        if len(p.boxes) + len(p.ramps) > limit:
            raise SystemExit(f"{name}_{state}: {len(p.boxes)} collision boxes, limit {limit}")
        tri = next((t for k, t in TRIANGLES if name.startswith(k)), 300) * (1.5 if state == "damaged" else 1)
        if s["states"][state]["triangles"] > tri:
            raise SystemExit(f"{name}_{state}: too many triangles")
    data = {"id": "buildings.village", "version": "0.2.0", "status": "greybox", "model": "village_greybox.glb", "units": "m",
            "axes": "glTF: +Y up, +Z out of the house, +X to the right seen from outside",
            "origin": "same for all states of a block, y = 0 at the storey's finished floor (roof, band: at their underside). edge: middle of the grid edge. half edge: middle of its half. vertex: the vertex. cell: middle of the cell(s). half cell (roof): middle of its lower edge",
            "grid": {"bay": GRID, "storey": HEIGHT, "corner": POST, "band": BAND, "wallPanel": [LEN, CLEAR], "roofRun": RUN, "roofRise": round(RUN * PITCH, 3), "stairRise": RISE, "stairGoing": GOING}, "blocks": spec}
    (out / "blocks.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    bpy.ops.export_scene.gltf(filepath=str(out / "village_greybox.glb"), export_format="GLB", export_yup=True, export_animations=False)
    print("BLOCKS", len(spec), "nodes", len(meshes))
    for n, s in spec.items():
        print("BLOCK", n, s["sits"], {k: (v["triangles"], len(v["collision"]) + len(v["ramps"])) for k, v in s["states"].items()})


if __name__ == "__main__":
    main()
