"""The "rebel" outfit: mixed, improvised military clothing on the class body (stage 03 calls build()).

Chosen by the owner from outline sketches (2026-12-24). An invented force: no real group, flag or symbol.
One outer garment per character (outfit.body: jacket, smock or vest) and one head (outfit.head:
helmet or hood) over the shared shirt, trousers, boots, gloves, belt and holster.

Every part is built twice by the same function: <name>_low for the game and <name>_high for the bake.
Names decide the texture set in stages 04 and 09: rag_* is cloth, everything else is gear.

Heights are metres on the class body, given as offsets from the pelvis or the head bone, so they move
with the skeleton. The character faces -Y; its left is +X. Keep the back inside BACK_Y: the stowed
carbine lies just behind it.
"""
import math

import bmesh
import bpy
from mathutils import Vector, noise

import common as C

BACK_Y = 0.143
UP = Vector((0, 0, 1))
TAU = 2 * math.pi


class Kit:
    """What stage 03 hands over, and where the parts go."""

    def __init__(self, ctx):
        self.__dict__.update(ctx)
        h = self.L.h
        self.pz, self.hz = h["pelvis"].z - 1.0205, h["head"].z - 1.7016   # 0 on the class body

    def add(self, name, tag, obj, colour, thick=0.0, sharp=None):
        obj.name = f"{name}_{tag}"
        if thick:
            m = obj.modifiers.new("thick", "SOLIDIFY")
            m.thickness, m.offset = thick, -1.0
            self.G.apply_modifiers(obj)
        self.assign(obj, self.mats[colour])
        obj.hide_render = False                      # copies of a hidden shell are hidden too
        if sharp:
            obj.data.set_sharp_from_angle(angle=math.radians(sharp))
        (self.low if tag == "low" else self.high).append(obj)
        return obj


# ------------------------------------------------------------------ shapes
def _spline(rows, t):
    """Smooth value of every column of rows at parameter t (0 .. len(rows) - 1)."""
    i = min(int(t), len(rows) - 2)
    u = t - i
    out = []
    for k in range(len(rows[0])):
        p1, p2 = rows[i][k], rows[i + 1][k]
        m1 = (p2 - rows[i - 1][k]) / 2 if i else p2 - p1
        m2 = (rows[i + 2][k] - p1) / 2 if i + 2 < len(rows) else p2 - p1
        out.append((2 * u**3 - 3 * u**2 + 1) * p1 + (u**3 - 2 * u**2 + u) * m1 + (-2 * u**3 + 3 * u**2) * p2 + (u**3 - u**2) * m2)
    return out


def loft(kit, rings, n, sub, fold=None, cut=None, power=2.0, cap=False):
    """Closed tube through oval rings (z, centre y, half width, half depth front, half depth back).

    fold(angle, z) pushes the surface out along its horizontal normal; angle 0 is the wearer's left,
    -pi/2 the front. cut(point) removes faces, for openings. cap closes the top."""
    bm = bmesh.new()
    grid = []
    steps = (len(rings) - 1) * sub
    for j in range(steps + 1):
        z, cy, rx, rf, rb = _spline(rings, j / sub)
        row = []
        for i in range(n):
            a = TAU * i / n
            c, s = math.cos(a), math.sin(a)
            e = 2 / power
            p = Vector((max(rx, 1e-4) * math.copysign(abs(c) ** e, c),
                        cy + max(rf if s < 0 else rb, 1e-4) * math.copysign(abs(s) ** e, s), z))
            if fold:
                d = Vector((c, s, 0))
                p += d * fold(a if a < math.pi else a - TAU, z)
            row.append(bm.verts.new(p))
        grid.append(row)
    for r0, r1 in zip(grid, grid[1:]):
        for i in range(n):
            q = (r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i])
            if not (cut and cut(sum((v.co for v in q), Vector()) / 4)):
                bm.faces.new(q)
    if cap:
        bm.faces.new(grid[-1])
    return _finish(kit, bm)


def _finish(kit, bm):
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return kit.from_bmesh("part", bm)


def straight_edges(obj, near, line, reach):
    """Pull the ragged border of a cut onto a clean line: near(p) selects it, line(p) is its target."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        if v.is_boundary and near(v.co):
            t = line(v.co)
            if (t - v.co).length < reach:
                v.co = t
    bm.to_mesh(obj.data)
    bm.free()


def ribbon(kit, tree, a, d, width, tag, offset, thick, segs=(24, 72), smooth=3, rows=3, reach=0.42, follow=False, above=None):
    """Strap or wrap around the body: a band in the plane through a with normal d. It lies taut, or
    follows the shoulder closely. above cuts away the part below that height."""
    ts = [width * (j / (rows - 1) - 0.5) for j in range(rows)]
    o = kit.band("part", tree, Vector(a), Vector(d), ts, segs[tag == "high"], offset, thick, reach=reach, smooth=smooth, follow=follow)
    if above is not None:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, above)), plane_no=UP, clear_inner=True)
        bm.to_mesh(o.data)
        bm.free()
    return o


def strap(kit, tree, a, d, width, tag, offset, thick, keep=0.3, segs=(64, 192), above=None):
    """A strap round the body in the plane through a with normal d. Each edge takes the outline of the
    body in its own plane; between the points that carry it the strap runs taut, and keep is the part of
    that gap that is left (soft webbing under load, and the stowed weapons need the room behind)."""
    a, d = Vector(a), Vector(d).normalized()
    e1 = (Vector((0, -1, 0)) - d * d.dot(Vector((0, -1, 0)))).normalized()
    e2 = d.cross(e1)
    n, rows = segs[tag == "high"], 2 if tag == "low" else 6
    dirs = [e1 * math.cos(TAU * k / n) + e2 * math.sin(TAU * k / n) for k in range(n)]
    cosd = math.cos(TAU / n)
    chord = lambda x, k: 2 * x[k - 1] * x[(k + 1) % n] * cosd / (x[k - 1] + x[(k + 1) % n])  # noqa: E731  straight between the neighbours

    def outline(t):
        c, raw = a + d * (width * t), []
        for q in dirs:
            hit, *_ = tree.ray_cast(c + q * 0.42, -q, 0.42)
            raw.append((hit - c).dot(q) if hit is not None else None)
        for k in range(n):                                # no body there: carry on from the neighbour
            if raw[k] is None:
                raw[k] = next(raw[(k - s) % n] for s in range(1, n) if raw[(k - s) % n] is not None)
        return c, raw

    m = max(1, n // 64)
    ends = [outline(t)[1] for t in (-0.5, 0.5)]
    swell = [0.0] * n                                     # what bulges between the edges lifts the whole strap
    for t in (-0.35, -0.2, 0.0, 0.2, 0.35):
        mid = outline(t)[1]
        swell = [max(w, x - (lo * (0.5 - t) + hi * (0.5 + t))) for w, x, lo, hi in zip(swell, mid, *ends)]
    swell = [min(0.018, max(swell[(k + s) % n] for s in range(-m, m + 1))) for k in range(n)]
    lines = []
    for j in range(rows):
        c, raw = outline(j / (rows - 1) - 0.5)
        raw = [x + w for x, w in zip(raw, swell)]
        for _ in range(2 * m):
            raw = [max(x, chord(raw, k)) for k, x in enumerate(raw)]
        taut = list(raw)
        for _ in range(12 * m * m + 40):
            taut = [max(raw[k], chord(taut, k)) for k in range(n)]
        line = [x + (y - x) * keep for x, y in zip(raw, taut)]
        slope = [(line[(k + 1) % n] - line[k - 1]) / (2 * TAU / n * line[k]) for k in range(n)]
        lines.append((c, [x + offset * min(1.4, math.sqrt(1 + g * g)) for x, g in zip(line, slope)]))
    for k in range(n):                                    # never turned on edge
        lo = max(x[k] for _, x in lines) - width * 0.8
        for _, x in lines:
            x[k] = max(x[k], lo)
    bm = bmesh.new()
    inner = [[bm.verts.new(c + q * v) for q, v in zip(dirs, x)] for c, x in lines]
    outer = [[bm.verts.new(c + q * (v + thick)) for q, v in zip(dirs, x)] for c, x in lines]
    for k in range(n):
        m = (k + 1) % n
        for j in range(rows - 1):
            bm.faces.new((outer[j][k], outer[j][m], outer[j + 1][m], outer[j + 1][k]))
            bm.faces.new((inner[j][k], inner[j + 1][k], inner[j + 1][m], inner[j][m]))
        bm.faces.new((inner[0][k], inner[0][m], outer[0][m], outer[0][k]))
        bm.faces.new((outer[-1][k], outer[-1][m], inner[-1][m], inner[-1][k]))
    if above is not None:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, above)), plane_no=UP, clear_inner=True)
    return _finish(kit, bm)


def drape(kit, obj, z, reach, front, back):
    """Let the straight lower edge of a collar or hood follow the slope of the chest and the back."""
    for v in obj.data.vertices:
        v.co.z -= dip(v.co, z + kit.pz, reach, front, back)


def dip(p, z, reach, front, back):
    u = max(0.0, min(1.0, 1 - (p.z - z) / reach))
    y = p.y + 0.035
    return u * u * (front * min(1.0, max(0.0, -y / 0.10)) + back * min(1.0, max(0.0, y / 0.10)))


BANDOLIER = (Vector((0.0, -0.030, 1.362)), Vector((0.80, 0.02, 0.60)).normalized())      # its plane, before the class height


def over_strap(kit, lift):
    """Clearance of the hood above the smock: more where the bandolier runs beneath it."""
    c, d = BANDOLIER[0] + Vector((0, 0, kit.pz)), BANDOLIER[1]
    return lambda p: lift + 0.013 * st(0.050, 0.020, abs((p - c).dot(d)))


def lie_on(obj, tree, top, lift):
    """Lay the lower part of a collar or hood on the garment below it. Where it cut into that garment, its
    edge was the jagged line between two coarse meshes; now it is the edge of the cloth itself."""
    me = obj.data
    near = [[] for _ in me.vertices]
    for e in me.edges:
        i, j = e.vertices
        near[i].append(j)
        near[j].append(i)
    moved = set()

    def push():
        for v in me.vertices:
            if v.co.z < top:
                at, nn, _, _ = tree.find_nearest(v.co)
                if at is None:
                    continue
                gap, need = (v.co - at).dot(nn), lift(v.co) if callable(lift) else lift
                if -0.06 < gap < need:
                    v.co += nn * ((need - gap) * st(top, top - 0.025, v.co.z))
                    v.co.y = min(v.co.y, BACK_Y)
                    moved.add(v.index)
    push()
    for _ in range(6 if len(me.vertices) < 4000 else 60):     # even out the hem, then lay it down again
        new = {i: sum((me.vertices[j].co for j in near[i]), Vector()) / len(near[i]) for i in moved if len(near[i]) > 2}
        edge = [i for i in moved if len(near[i]) == 3]        # the open edge is evened along itself
        for i in edge:
            along = [j for j in near[i] if len(near[j]) <= 3]
            if len(along) == 2:
                new[i] = (me.vertices[along[0]].co + me.vertices[along[1]].co) / 2
            else:
                new.pop(i, None)
        for i, co in new.items():
            me.vertices[i].co = me.vertices[i].co.lerp(co, 0.5)
    push()


def st(a, b, x):
    f = max(0.0, min(1.0, (x - a) / (b - a)))
    return f * f * (3 - 2 * f)


def ease(kit, obj, amount):
    """Room in a jacket: it stands off the chest and waist, and blouses over the belt."""
    z = kit.pz
    normals = [v.normal.copy() for v in obj.data.vertices]
    for v, nn in zip(obj.data.vertices, normals):
        p = v.co
        ax = abs(p.x)
        arm = st(0.19, 0.25, ax)
        keep = st(1.088 + z, 1.135 + z, p.z) * (1 - st(1.43 + z, 1.55 + z, p.z))
        pit = 1 - 0.65 * st(0.12, 0.19, ax) * st(1.24 + z, 1.36 + z, p.z)
        waist = 1 + 0.5 * math.exp(-((p.z - z - 1.16) / 0.06) ** 2)
        d = Vector((p.x, p.y + 0.035, 0)).normalized()
        y = p.y
        p += d * (amount * keep * pit * waist * (1 - arm)) + nn * (0.35 * amount * arm * (1 - st(0.42, 0.50, ax)))
        if y < BACK_Y - 0.006:
            p.y = min(p.y, BACK_Y - 0.006)


def placket(kit, over, heights, colour):
    """The flap over a front fastening, on the surface of the named garment."""
    tree = kit.multi_bvh([bpy.data.objects[over]], keep=lambda c: abs(c.x) < 0.1)
    pts = []
    for zz in heights:
        near = []                                    # it bridges the rolls of a quilt instead of dipping into them
        for dz in (-0.036, -0.024, -0.012, 0.0, 0.012, 0.024, 0.036):
            for x in (-0.018, 0.0, 0.018):
                hit, *_ = tree.ray_cast(Vector((x, -0.5, zz + dz + kit.pz)), Vector((0, 1, 0)), 0.6)
                if hit is not None:
                    near.append(hit.y)
        if near:
            pts.append(Vector((0, min(near), zz + kit.pz)))
    for tag, s in (("low", 1), ("high", 6)):
        bm = bmesh.new()
        rows = []
        for j in range((len(pts) - 1) * s + 1):
            p = Vector(_spline([tuple(q) for q in pts], j / s))
            rows.append([bm.verts.new(p + Vector((x, -y, 0))) for x, y in ((-.022, -.004), (-.018, .007), (.018, .007), (.022, -.004))])
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(3):
                bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
        kit.add("rag_placket", tag, _finish(kit, bm), colour)


def ruffle(seed, freq, size):
    """Cloth creases: ridged noise in metres."""
    off = Vector((seed * 7.13, seed * 3.7, seed * 1.9))

    def f(p):
        v = noise.noise(Vector((p.x * freq[0], p.y * freq[1], p.z * freq[2])) + off)
        w = noise.noise(Vector((p.x * freq[0] * 2.3, p.y * freq[1] * 2.3, p.z * freq[2] * 2.3)) + off)
        return size * ((1 - abs(v) * 2.2) * 0.75 + w * 0.5 - 0.3)
    return f


def crease(obj, f):
    me = obj.data
    normals = [v.normal.copy() for v in me.vertices]
    for v, nn in zip(me.vertices, normals):
        v.co += nn * f(obj.matrix_world @ v.co)


def pouch(kit, name, at, n, w, h, d, colour, flap=0.42, tilt=0.0, strap="leather"):
    """A canvas ammunition pouch: soft box, flap with a strap and a stud. at is the centre of its back."""
    n = Vector(n).normalized()
    u = (UP - n * UP.dot(n)).normalized()
    s = u.cross(n).normalized()
    if tilt:
        u, s = u * math.cos(tilt) + s * math.sin(tilt), s * math.cos(tilt) - u * math.sin(tilt)
    at = Vector(at)
    for tag in ("low", "high"):
        hi = tag == "high"
        body = kit.box("part", at, s, u, n, w, h, d)
        lid = kit.box("part", at + u * (h * (0.5 - flap / 2) + 0.003) + n * 0.002, s, u, n, w + 0.006, h * flap, d + 0.003)
        for o, bev in ((body, 0.009), (lid, 0.007)):
            m = o.modifiers.new("bevel", "BEVEL")
            m.width, m.segments = bev, 4 if hi else 1
            if hi:
                m2 = o.modifiers.new("sub", "SUBSURF")
                m2.levels = 2
            kit.G.apply_modifiers(o)
            if hi:
                crease(o, ruffle(at.x * 31 + at.z, (28, 28, 34), 0.0014))
        kit.add(name, tag, body, colour, sharp=None if hi else 50)
        kit.add(f"{name}_flap", tag, lid, colour, sharp=None if hi else 50)
        tab = kit.box("part", at + u * (h * (0.5 - flap) - 0.004) + n * (d + 0.004), s, u, n, 0.020, h * 0.34, 0.003)
        if hi:
            m = tab.modifiers.new("bevel", "BEVEL")
            m.width, m.segments = 0.0012, 2
            kit.G.apply_modifiers(tab)
        kit.add(f"{name}_tab", tag, tab, strap, sharp=40)
    for tag, seg in (("low", 6), ("high", 20)):
        st = kit.lathe("part", at + u * (h * (0.5 - flap) - 0.012) + n * (d + 0.006), n, u, [(0.0065, 0), (0.0065, 0.002), (0.004, 0.0045), (0, 0.005)], seg)
        kit.add(f"{name}_stud", tag, st, "metal", sharp=40)


# ------------------------------------------------------------------ hem of the jacket and the smock
def hem(kit, name, z0, z1, flare, colour, ragged=0.0, gap=(0.01, 0.10)):
    """The part of a coat below the belt: a cloth cone that hangs over the hips (real cloth simulation).

    Two panels: the front edges part from gap[0] to gap[1] (m, half the opening) towards the hem, and
    a vent over the holster leaves the pistol free for the draw clip."""
    G = kit.G
    pants = bpy.data.objects["pants_low"]
    straps = [o for o in kit.low if o.name.startswith(("holster_thigh", "holster_buckle", "kneepad"))]
    tree = kit.multi_bvh([pants, bpy.data.objects["shirt_low"], *straps], keep=lambda c: abs(c.x) < 0.27)
    hol = [o.matrix_world @ v.co for o in kit.low if o.name.startswith(("holster_shell", "holster_platform", "holster_hanger", "holster_hood"))
           for v in o.data.vertices]
    cy = kit.hips_y
    ha = [math.atan2(p.y - cy, p.x) % TAU for p in hol]
    v0, v1 = min(ha) - 0.06, max(ha) + 0.06          # the vent, as angles from the wearer's left
    front = 1.5 * math.pi

    def body_r(a, z):
        d = Vector((math.cos(a), math.sin(a), 0))
        hit, *_ = tree.ray_cast(Vector((0, cy, z)) + d * 0.45, -d, 0.45)
        return (hit - Vector((0, cy, z))).dot(d) if hit is not None else 0.0

    n = 144
    top_r = [max(0.10, body_r(TAU * i / n, z0), body_r(TAU * i / n, z0 - 0.02), body_r(TAU * i / n, z0 - 0.04) - 0.004) + 0.007 for i in range(n)]
    for _ in range(8):
        top_r = [(top_r[i - 1] + 2 * top_r[i] + top_r[(i + 1) % n]) / 4 for i in range(n)]

    def radius(a):
        f = (a % TAU) / TAU * n
        i = int(f) % n
        return top_r[i] * (1 - f % 1) + top_r[(i + 1) % n] * (f % 1)

    rows = 20 if z0 - z1 > 0.3 else 12
    panels = [(lambda g: front + g - TAU, lambda g: v0, 80), (lambda g: v1, lambda g: front - g, 24)]
    pos, cells = {}, []
    for k, (start, end, cols) in enumerate(panels):
        for j in range(rows + 1):
            t = j / rows
            g = (gap[0] + (gap[1] - gap[0]) * t ** 1.3) / 0.17
            for i in range(cols + 1):
                a = start(g) + (end(g) - start(g)) * i / cols
                d = Vector((math.cos(a), math.sin(a), 0))
                back = max(0.0, d.y)
                r = radius(a) + flare * t * (1 - 0.75 * back) + 0.010 * t * math.sin(a * 9 + 0.7) * (1 - 0.6 * back)
                edge = z1 + ragged * (0.5 + 0.9 * noise.noise(Vector((d.x * 2.1, d.y * 2.1, 3.7))))
                edge += 0.022 * math.exp(-(min(i, cols - i) / 2.5) ** 2)          # rounded corners
                pos[k, i, j] = Vector((0, cy, z0 + (edge - z0) * t)) + d * r
        cells += [(k, i, j) for i in range(0, cols, 2) for j in range(0, rows, 2)]

    def grid(step):
        bm = bmesh.new()
        vs = {}
        m = 2 // step
        for k, i, j in cells:
            for di in range(m):
                for dj in range(m):
                    q = []
                    for ii, jj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        key = (k, i + (di + ii) * step, j + (dj + jj) * step)
                        if key not in vs:
                            vs[key] = bm.verts.new(pos[key])
                        q.append(vs[key])
                    bm.faces.new(q)
        bm.verts.index_update()
        return kit.from_bmesh("part", bm), list(vs)

    cloth, keys = grid(1)
    top = z0 - (z0 - z1) * 0.05
    took = G.simulate(cloth, pants, lambda p: 1.0 if p.z > top else 0.0, lambda p: 0.0, expand=0.0)
    kit.report[f"{name}_sim_seconds"] = round(took, 1)
    belt = kit.multi_bvh([kit.belt])
    under = min((kit.belt.matrix_world @ v.co).z for v in kit.belt.data.vertices)

    def tuck(p):
        """Behind the belt, and clear of its lower edge."""
        if p.z > under - 0.035:
            c = Vector((0, cy, p.z))
            d = (p - c).normalized()
            e = Vector((0, cy, max(p.z, under + 0.004)))
            hit, *_ = belt.ray_cast(e + d * 0.4, -d, 0.4)
            if hit is not None:
                most = (hit - e).dot(d) - 0.011 + 0.25 * max(0.0, under - p.z)
                p = p + d * min(0.0, most - (p - c).length)
        return p

    for key, v in zip(keys, cloth.data.vertices):
        p = v.co.copy()
        a = math.atan2(p.y - cy, p.x)
        d = Vector((math.cos(a), math.sin(a), 0))
        out = (p - Vector((0, cy, p.z))).dot(d)
        need = body_r(a, p.z) + 0.012               # stays outside the straps and the trousers
        if out < need < out + 0.05:
            p += d * (need - out)
        p = tuck(p)
        p.y = min(p.y, BACK_Y)
        pos[key] = p
    bpy.data.objects.remove(cloth)
    for _ in range(10):                              # cloth bridges the straps and buckles below it
        new = {}
        for (k, i, j), p in pos.items():
            c = Vector((0, cy, p.z))
            near = [pos[q] for q in ((k, i - 1, j), (k, i + 1, j), (k, i, j - 1), (k, i, j + 1)) if q in pos]
            if len(near) == 4 and p.z < under:
                d = (p - c).normalized()
                mean = sum((q - Vector((0, cy, q.z))).length for q in near) / 4
                p = p + d * max(0.0, mean - (p - c).length)
                p.y = min(p.y, BACK_Y)
            new[k, i, j] = p
        pos.update(new)
    pos.update({q: tuck(p) for q, p in pos.items()})
    low, _ = grid(2)
    high, _ = grid(1)
    G.subdivide(high, 2)
    crease(high, ruffle(2.0, (16, 16, 5), 0.0022))
    kit.add(name, "low", low, colour, thick=0.006)
    kit.add(name, "high", high, colour, thick=0.006)


# ------------------------------------------------------------------ garments
def torso_tree(kit, extra=(), tag="low"):
    names = [f"shirt_{tag}", f"pants_{tag}", *extra]
    objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    return kit.multi_bvh(objs, keep=lambda c: abs(c.x) < 0.205 + max(0.0, c.z - kit.pz - 1.38) * 0.35)


def collar(kit, colour, low=1.0):
    """A soft collar, open at the front and folded down over the shoulders. low: its height, as a share of the full one."""
    z = kit.pz
    R = [(1.545 + z, -.034, .140, .110, .104), (1.582 + z, -.041, .129, .118, .110), (1.616 + z, -.046, .126, .122, .114), (1.627 + z, -.046, .132, .128, .120),
         (1.618 + z, -.045, .141, .137, .129), (1.584 + z, -.041, .152, .147, .137), (1.550 + z, -.038, .162, .156, .143)]
    R = [(1.545 + z + (r[0] - 1.545 - z) * low, *r[1:]) for r in R]
    for tag, n, sub in (("low", 32, 1), ("high", 128, 8)):
        bm = bmesh.new()
        rows = []
        for j in range((len(R) - 1) * sub + 1):
            s = j / sub
            zz, cy, rx, rf, rb = _spline(R, s)
            fall = st(3.0, 6.0, s)
            open_ = 0.36 + 0.10 * st(2.0, 0.0, s) - 0.16 * fall          # radians: the fall ends in two points
            row = []
            for i in range(n + 1):
                a = -math.pi / 2 + open_ + (TAU - 2 * open_) * i / n
                c, d = math.cos(a), math.sin(a)
                front = max(0.0, -d) ** 3
                drop = 0.026 * front * (1 - fall) * st(4.0, 1.0, s) + 0.034 * front * fall + 0.022 * front
                p = Vector((rx * c, cy + (rf if d < 0 else rb) * d, zz - drop))
                p.y = min(p.y, BACK_Y - 0.008)
                row.append(bm.verts.new(p))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(n):
                bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
        o = _finish(kit, bm)
        if tag == "high":
            crease(o, ruffle(5.0, (9, 9, 7), 0.0020))
        kit.add("rag_collar", tag, o, colour, thick=0.005)


def coat_pockets(kit, tree, items, colour, depth=0.012, flap=0.32, grid=(6, 14)):
    """Patch pockets with a flap on the outer garment."""
    for name, at, w, h in items:
        for tag, g in zip(("low", "high"), grid):    # coarser, the garment came through its lower edge
            o = kit.G.surface_pocket(f"rag_{name}_{tag}", tree[tag], Vector(at), UP, w, h, depth, g, flap_h=h * flap, flatness=0.3)
            if tag == "high":
                kit.G.subdivide(o, 1)
                crease(o, ruffle(at[0] * 20, (30, 30, 30), 0.0012))
            kit.add(f"rag_{name}", tag, o, colour)


def grenade_cups(kit, body):
    """An open canvas cup on each flank, under the grenade sockets, so that a stowed grenade sits in something."""
    tree = {t: bpy.data.objects[f"{body}_{t}"] for t in ("low", "high")}
    at = lambda sx: (sx * 0.200, -0.035, 1.243 + kit.pz)  # noqa: E731
    coat_pockets(kit, tree, (("cup_l", at(1), 0.076, 0.070), ("cup_r", at(-1), 0.076, 0.070)), "canvas", depth=0.026, flap=0.0)


def vest(kit, colour):
    """Quilted, sleeveless vest: the shirt's own shell, padded and stitched into rolls."""
    G, z = kit.G, kit.pz
    src = bpy.data.objects["shirt_shell"]
    zb, zt = 1.078 + z, 1.600 + z     # it ends on top of the belt
    pitch = 0.062
    for tag, lv in (("low", 1), ("high", 3)):
        o = G.duplicate(src, "part")
        G.subdivide(o, lv)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        geom = lambda: bm.verts[:] + bm.edges[:] + bm.faces[:]  # noqa: E731
        for sx in (1, -1):                           # armholes: just inside the shoulder joint
            bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=Vector((sx * 0.186, 0, 1.50 + z)), plane_no=Vector((sx, 0, 0.22)), clear_outer=True)
        bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=Vector((0, 0, zt)), plane_no=UP, clear_outer=True)
        bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=Vector((0, 0, zb)), plane_no=UP, clear_inner=True)
        if C.OUTFIT.get("class"):                    # no scarf hides the throat: a clean edge between the ends of the collar
            front = [f for f in bm.faces if f.calc_center_median().y < -0.03]
            bmesh.ops.bisect_plane(bm, geom=list({x for f in front for x in (*f.verts, *f.edges)}) + front, plane_co=Vector((0, 0, 0)), plane_no=Vector((1, 0, 0)))
            for sx in (1, -1):                       # a shallow V that runs in under the collar
                half = [f for f in bm.faces if f.calc_center_median().y < -0.03 and f.calc_center_median().x * sx > 0 and all(abs(v.co.x) < 0.17 for v in f.verts)]
                bmesh.ops.bisect_plane(bm, geom=list({x for f in half for x in (*f.verts, *f.edges)}) + half, plane_co=Vector((0, 0, 1.499 + z)), plane_no=Vector((-0.62 * sx, 0, 1)), clear_outer=True)
        bm.normal_update()
        nn = {v: v.normal.copy() for v in bm.verts}
        for v in bm.verts:
            p = v.co.copy()
            t = (p.z - zb) / pitch
            f = t - math.floor(t)
            roll = math.sin(math.pi * f) ** 0.6
            shoulder = st(1.46 + z, 1.54 + z, p.z)
            back = st(0.0, 0.06, p.y)                # flatter behind: the weapons are stowed there
            wear = noise.noise(p * 9) * 0.003
            full = 0.016 + 0.015 * roll * (1 - 0.65 * shoulder) * (1 - 0.55 * back) + wear
            hem = st(0.010, 0.045, 0.976 * (0.186 - abs(p.x)) - 0.215 * (p.z - 1.50 - z))      # thin at the armhole
            v.co = p + nn[v] * (0.007 + (full - 0.007) * hem)
            v.co.y = min(v.co.y, BACK_Y)
            if tag == "high":                        # a few puckers along the seams
                v.co += nn[v] * 0.0011 * hem * noise.noise(Vector((math.atan2(p.x, -p.y) * 11, 3.1, math.floor(t + 0.5) * 5))) * (1 - roll)
        bm.to_mesh(o.data)
        bm.free()
        if tag == "low":
            kit.decimate(o, 3100)
        kit.add("rag_vest", tag, o, colour, thick=0.010)
    placket(kit, "rag_vest_low", (1.085, 1.13, 1.20, 1.30, 1.40, 1.49), colour)
    for side, sx in (("l", 1), ("r", -1)):           # bound armholes, drawn in to the sleeve
        arm = kit.multi_bvh([bpy.data.objects["shirt_low"]], keep=lambda c, sx=sx: c.x * sx > 0.12)
        for tag in ("low", "high"):
            o = ribbon(kit, arm, (sx * 0.190, -0.022, 1.455 + z), (sx, 0, 0.22), 0.022, tag, 0.007, 0.009, segs=(32, 96), smooth=2, rows=2, reach=0.17, follow=True)
            kit.add(f"rag_armhole_{side}", tag, o, colour)
    # the shirt under the vest is never seen
    prune(bpy.data.objects["shirt_low"], lambda p: abs(p.x) < 0.150 and 1.115 + z < p.z < (1.499 + 0.62 * abs(p.x) if C.OUTFIT.get("class") else 1.500) + z)


def prune(obj, hidden):
    """Remove the faces that lie wholly in the hidden region."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    gone = [f for f in bm.faces if all(hidden(v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


def outward(obj):
    """Every face of a pocket on the outer thigh away from the leg: a few of its sides pointed inwards and baked black."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    left = set(bm.faces)
    while left:
        island, todo = [], [left.pop()]
        while todo:
            f = todo.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:
                        left.discard(g)
                        todo.append(g)
        if sum(f.normal.x * f.calc_area() * f.calc_center_median().x for f in island) < 0:
            bmesh.ops.reverse_faces(bm, faces=island)
    bm.to_mesh(obj.data)
    bm.free()


def stand_collar(kit, colour):
    z = kit.pz
    R = [(1.555 + z, -.036, .132, .112, .106), (1.59 + z, -.041, .130, .126, .116), (1.63 + z, -.046, .130, .132, .122), (1.648 + z, -.046, .127, .129, .119)]
    for tag, n, sub in (("low", 32, 2), ("high", 128, 8)):
        o = loft(kit, R, n, sub, cut=lambda p: p.y < -0.06 and abs(p.x) < 0.040)
        drape(kit, o, 1.555, 0.05, 0.034, 0.014)
        for v in o.data.vertices:                    # lower at the throat
            v.co.z -= 0.030 * st(-0.06, -0.17, v.co.y) * st(1.56 + z, 1.64 + z, v.co.z)
        if C.OUTFIT.get("class"):                    # no scarf over it: its two ends slope down and open outwards instead of standing up like posts
            for v in o.data.vertices:
                w = st(0.115, 0.040, abs(v.co.x)) * st(-0.08, -0.13, v.co.y) * st(1.535 + z, 1.625 + z, v.co.z)
                v.co += Vector((math.copysign(0.012, v.co.x) * w, -0.012 * w, -0.040 * w))
        if tag == "high":
            crease(o, ruffle(8.0, (12, 12, 22), 0.0025))
        free = [v.co.copy() for v in o.data.vertices]
        lie_on(o, kit.multi_bvh([bpy.data.objects[f"rag_vest_{tag}" if f"rag_vest_{tag}" in bpy.data.objects else f"shirt_{tag}"]]), 1.565 + z, 0.012)
        if C.OUTFIT.get("class"):                    # its bare ends grow straight out of the vest: laid on it, they curled up into a hook
            for v, p in zip(o.data.vertices, free):
                v.co = v.co.lerp(p, st(0.125, 0.080, abs(p.x)) * st(-0.05, -0.09, p.y))
        kit.add("rag_collar", tag, o, colour, thick=0.014)


def inside(kit, names, centre, z0, z1, margin=0.005, ramp=0.25, na=120, nz=24):
    """Limit for cloth worn inside a collar or hood: max radius(point) from the axis. Clear of the
    garment's edge the limit rises by ramp (m per radian), so the cloth swells out of the opening."""
    tree = kit.multi_bvh([o for o in kit.low if o.name in names])
    table = []
    for j in range(nz + 1):
        c = Vector((0, centre, z0 + (z1 - z0) * j / nz))
        hits = []
        for i in range(na):
            d = Vector((math.cos(TAU * i / na), math.sin(TAU * i / na), 0))
            hit, *_ = tree.ray_cast(c, d, 0.4)
            hits.append((hit - c).dot(d) - margin if hit is not None else 1.0)
        for _ in range(na // 2):
            hits = [min(v, hits[i - 1] + ramp * TAU / na, hits[(i + 1) % na] + ramp * TAU / na) for i, v in enumerate(hits)]
        table.append(hits)
    rise = 0.5 * (z1 - z0) / nz                      # and no sharp ledge above or below the garment
    for order in (range(1, nz + 1), range(nz - 1, -1, -1)):
        for j in order:
            near = table[j - 1 if order.step > 0 else j + 1]
            table[j] = [min(v, w + rise) for v, w in zip(table[j], near)]

    def limit(p):
        a = (math.atan2(p.y - centre, p.x) % TAU) / TAU * na
        i, u = int(a) % na, a % 1
        s = max(0.0, min(nz - 1e-6, (p.z - z0) / (z1 - z0) * nz))
        j, v = int(s), s % 1
        row = [table[k][i] * (1 - u) + table[k][(i + 1) % na] * u for k in (j, j + 1)]
        return row[0] * (1 - v) + row[1] * v
    return limit


def scarf(kit, colour):
    """A long cloth wound round the neck and over the nose, with its two ends hanging on the chest."""
    z, h = kit.pz, kit.hz
    hooded = C.OUTFIT["head"] == "hood"
    k = 0.020 if hooded else 0.0                     # thinner at the back under a hood
    R = [(1.508 + z, -.048, .088, .092, .060), (1.530 + z, -.046, .108, .122, .090 - k), (1.562 + z, -.049, .110, .124, .102 - k), (1.596 + z, -.051, .103, .110, .100 - k),
         (1.628 + z, -.055, .099, .112, .088 - k), (1.660 + h, -.060, .097, .124, .083 - k / 2), (1.688 + h, -.061, .100, .1305, .083 - k / 2), (1.713 + h, -.062, .102, .1275, .085 - k / 2)]

    def winds(a, zz, fine):
        # three turns that climb round the neck at a slant, each lying over the one below
        t = (zz - 1.51 - z) / 0.074 + 0.80 * math.sin(a + 0.5)
        f = t - math.floor(t)
        layer = 0.016 * (1 - f) ** 0.7 * min(1.0, f / 0.10)
        keep = max(0.0, min(1.0, (1.712 + h - zz) / 0.035))
        out = layer * keep
        if fine:
            p = Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, zz * 17 + 2.2 * math.sin(a + 0.5)))
            out += keep * 0.0042 * (1 - 2.4 * abs(noise.noise(p + Vector((4, 1, 2))))) + 0.0012 * noise.noise(p * 3)
        return out

    limit = inside(kit, ("rag_collar_low", "rag_hood_low"), -0.05, 1.505 + z, 1.735 + h, margin=0.014 if hooded else 0.011)
    for tag, n, sub in (("low", 40, 4), ("high", 192, 18)):
        o = loft(kit, R, n, sub, fold=lambda a, zz, tag=tag: winds(a, zz, tag == "high"))
        for v in o.data.vertices:                    # over the nose, down at the cheeks, up over the ears to the helmet
            deg = abs(math.degrees(math.atan2(v.co.x, -(v.co.y + 0.06))))
            top = 0.004 * math.exp(-(deg / 11) ** 2) - 0.009 * math.exp(-((deg - 36) / 14) ** 2) + 0.044 * st(52, 88, deg) - 0.012 * st(110, 170, deg)
            v.co.z += top * st(1.655 + h, 1.713 + h, v.co.z)
            d = Vector((v.co.x, v.co.y + 0.05, 0))
            most = limit(v.co)
            if d.length > most:
                v.co += d * (most / d.length - 1)
        if not hooded:                               # the helmet comes off: the head must not show through at the nape
            lie_on(o, kit.multi_bvh([bpy.data.objects["body_baked"]]), 9.0, 0.009)
        kit.add("rag_scarf", tag, o, colour, thick=0.004)
    over = kit.multi_bvh([o for o in kit.low if o.name.startswith(("rag_vest", "rag_collar", "rag_placket", "rag_chest", "rag_scarf", "rag_hood", "rig_bandolier", "rig_cartridge"))]
                         + [bpy.data.objects["shirt_low"]], keep=lambda c: abs(c.x) < 0.2 and c.y < 0)
    knot, *_ = over.ray_cast(Vector((0, -0.6, 1.527 + z)), Vector((0, 1, 0)), 0.8)
    for tag, m, sides in (("low", 4, 7), ("high", 32, 32)):
        pts = [Vector((0.030 * (2 * i / m - 1), knot.y - 0.004 + 0.012 * (2 * i / m - 1) ** 2, knot.z + 0.004 * (2 * i / m - 1))) for i in range(m + 1)]
        o = kit.tube("part", pts, 0.017, sides)
        for v in o.data.vertices:
            v.co.z = knot.z + (v.co.z - knot.z) * (1.25 - 9 * abs(v.co.x))
        if tag == "high":
            crease(o, ruffle(3, (14, 40, 60), 0.0022))
        kit.add("rag_scarf_knot", tag, o, colour)
    for k, (x0, x1, w, l) in enumerate(((-0.018, -0.046, 0.078, 0.160), (0.018, 0.036, 0.070, 0.118))):
        top = 1.532 + z
        for tag, cols, rows in (("low", 6, 6), ("high", 40, 48)):
            bm = bmesh.new()
            grid = []
            for j in range(rows + 1):
                t = j / rows
                row = []
                for i in range(cols + 1):
                    u = i / cols - 0.5
                    ww = w * (0.55 + 0.45 * min(1, t * 2.2))
                    x = x0 + (x1 - x0) * t + u * ww
                    zz = top - l * t - 0.018 * u * (1 if k else -1) * t
                    hit, *_ = over.ray_cast(Vector((x, -0.6, zz)), Vector((0, 1, 0)), 0.8)
                    y = (hit.y if hit is not None else -0.17) - (0.022 if hooded else 0.015) - 0.013 * k
                    fold = 0.0055 * math.cos(u * 15 + k + 1.2 * t) * (1 - 0.3 * t)
                    row.append((x, y - fold, zz))
                grid.append(row)
            for _ in range(3 if tag == "low" else 40):     # the cloth bridges the bumps under it
                grid = [grid[0]] + [[(p[0], min(p[1], (grid[j - 1][i][1] + grid[j + 1][i][1]) / 2), p[2]) for i, p in enumerate(grid[j])]
                                    for j in range(1, rows)] + [grid[-1]]
            vs = [[bm.verts.new(p) for p in r] for r in grid]
            for r0, r1 in zip(vs, vs[1:]):
                for i in range(cols):
                    bm.faces.new((r0[i], r1[i], r1[i + 1], r0[i + 1]))
            o = _finish(kit, bm)
            if sum(p.normal.y for p in o.data.polygons) > 0:
                o.data.flip_normals()
            if tag == "high":
                crease(o, ruffle(11 + k, (30, 5, 7), 0.0016))
            kit.add(f"rag_scarf_end_{k}", tag, o, colour, thick=0.007)


def hood(kit, colour):
    """The smock's hood, up: soft cloth with a rolled edge round the face, standing free of the neck."""
    z, h = kit.pz, kit.hz
    R = [(1.498 + z, -.030, .218, .118, .134), (1.530 + z, -.034, .198, .123, .141), (1.575 + z, -.042, .170, .128, .142), (1.625 + z, -.050, .145, .134, .137),
         (1.680 + h, -.055, .128, .141, .129), (1.735 + h, -.057, .118, .146, .122), (1.780 + h, -.057, .106, .143, .108), (1.814 + h, -.056, .087, .123, .087),
         (1.840 + h, -.054, .060, .085, .060), (1.855 + h, -.050, .027, .037, .028), (1.859 + h, -.048, .006, .008, .006)]
    cz, rx, rz = 1.722 + h, 0.076, 0.083
    side = lambda zz: rx + 0.13 * (cz - zz)  # noqa: E731  the opening widens from the cheeks down to the chest
    face = lambda p: p.y < -0.05 and ((p.x / rx) ** 2 + ((p.z - cz) / rz) ** 2 < 1 if p.z > cz else abs(p.x) < side(p.z))  # noqa: E731

    def on_hood(x, zz):                              # y of the hood's front surface
        s = next((j for j in range(len(R) - 1) if zz < R[j + 1][0]), len(R) - 2)
        t = s + max(0.0, zz - R[s][0]) / (R[s + 1][0] - R[s][0])
        _, cy, w, front, _ = _spline(R, t)
        return cy - front * math.sqrt(max(0.05, 1 - (x / w) ** 2))

    def cloth(a, zz, fine):
        hang = st(1.80 + h, 1.58 + z, zz)                # broad folds that fall from the crown to the shoulders
        away = st(-0.75, -0.35, math.sin(a))             # none at the opening
        out = away * hang * (0.0130 * math.sin(a * 6 + 1.2 + 9 * (zz - 1.6)) + 0.0050 * math.sin(a * 11 + 14 * (zz - 1.6)))
        out += 0.006 * away * math.exp(-((zz - 1.640 - z) / 0.022) ** 2) * max(0.0, math.sin(a))
        if fine:
            p = Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, zz * 11))
            out += 0.0040 * (1 - 2.4 * abs(noise.noise(p + Vector((9, 2, 5))))) + 0.0012 * noise.noise(p * 3.1)
        return out

    for tag, n, sub in (("low", 48, 3), ("high", 224, 16)):
        o = loft(kit, R, n, sub, fold=lambda a, zz, tag=tag: cloth(a, zz, tag == "high"), cut=face, cap=True)

        def rim(p):
            if p.z < cz:
                x = math.copysign(side(p.z), p.x)
                return Vector((x, on_hood(x, p.z), p.z))
            a = math.atan2((p.z - cz) / rz, p.x / rx)
            return Vector((rx * math.cos(a), on_hood(rx * math.cos(a), cz + rz * math.sin(a)), cz + rz * math.sin(a)))
        straight_edges(o, lambda p: p.y < -0.06 and p.z > 1.502 + z, rim, 0.04)
        drape(kit, o, 1.498, 0.06, 0.034, 0.016)
        lie_on(o, torso_tree(kit, tag=tag), 1.58 + z, over_strap(kit, 0.009))
        kit.add("rag_hood", tag, o, colour, thick=0.006)
    for tag, m, sides in (("low", 5, 6), ("high", 30, 16)):
        flat = [(side(zz), zz) for zz in (1.501 + z + (cz - 1.501 - z) * k / m for k in range(m))]
        arc = [(rx * math.cos(math.pi * k / (3 * m)), cz + rz * math.sin(math.pi * k / (3 * m))) for k in range(3 * m + 1)]
        pts = [Vector((x, on_hood(x, zz) - 0.001, zz)) for x, zz in flat + arc + [(-x, zz) for x, zz in reversed(flat)]]
        for p in pts:
            p.z -= dip(p, 1.498 + z, 0.06, 0.034, 0.016)
            at, nn, _, _ = torso_tree(kit, tag=tag).find_nearest(p)
            need = over_strap(kit, 0.010)(p)
            if p.z < 1.56 + z and -0.06 < (p - at).dot(nn) < need:
                p += nn * (need - (p - at).dot(nn))
        kit.add("rag_hood_rim", tag, kit.tube("part", pts, 0.0085, sides), colour)


def helmet(kit, colour, goggles):
    """An old steel helmet with a short brim all round, a worn cloth cover and a strap round it."""
    h = kit.hz
    R = [(1.742 + h, -.057, .1215, .1560, .1430), (1.7455 + h, -.057, .1250, .1600, .1465), (1.757 + h, -.057, .1205, .1535, .1420), (1.785 + h, -.057, .1185, .1500, .1390),
         (1.822 + h, -.057, .1090, .1375, .1275), (1.855 + h, -.057, .0880, .1110, .1030), (1.878 + h, -.057, .0560, .0710, .0660), (1.888 + h, -.057, .0180, .0230, .0210)]

    def cover(a, zz):
        p = Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, zz * 13))
        low = max(0.0, 1 - abs(zz - 1.77 - h) / 0.05)
        return 0.0018 * (1 - 2.4 * abs(noise.noise(p + Vector((3, 8, 1))))) + 0.0012 * low * math.sin(a * 23 + 2 * math.sin(a * 5))

    def seat(o):                                     # clear of the eyes, tipped back a little
        for v in o.data.vertices:
            v.co.z += 0.014 - 0.13 * (v.co.y + 0.057)
        return o

    for tag, n, sub in (("low", 40, 2), ("high", 224, 14)):
        o = seat(loft(kit, R, n, sub, fold=cover if tag == "high" else None, cap=True))
        kit.add("helmet_shell", tag, o, colour, thick=0.006)
        b = seat(loft(kit, [(1.766 + h, -.057, .1282, .1602, .1487), (1.778 + h, -.057, .1277, .1595, .1482), (1.791 + h, -.057, .1262, .1575, .1465)], n, 1 if tag == "low" else 6))
        kit.add("helmet_band", tag, b, "accent" if not goggles else "gear", thick=0.011)
    # chin strap: two straps from the rim meet on the cheek and go under the chin, over the scarf
    scarf_ = {t: kit.multi_bvh([bpy.data.objects[f"rag_scarf_{t}"]]) for t in ("low", "high")}
    half = [(-12, 1.756, .112), (-17, 1.726, .103), (-27, 1.692, 0), (-44, 1.664, 0), (-64, 1.641, 0)]
    paths = [("helmet_strap_chin", half + [(-90, 1.632, 0)] + [(-180 - a, zz, m) for a, zz, m in reversed(half)])]
    for side, m in (("l", lambda a: a), ("r", lambda a: -180 - a)):
        paths.append((f"helmet_strap_rear_{side}", [(m(42), 1.748, .110), (m(12), 1.722, 0), (m(-24), 1.694, 0)]))
    for name, path in paths:
        for tag, s in (("low", 2), ("high", 12)):
            kit.add(name, tag, strap_on(kit, scarf_[tag], [(a, zz + h, least) for a, zz, least in path], 0.018, s), "leather", sharp=50)
    if goggles:
        tree = kit.multi_bvh([bpy.data.objects["helmet_shell_low"]])
        for side, sx in (("l", 1), ("r", -1)):
            c = Vector((sx * 0.036, -0.4, 1.826 + h))
            hit, n, *_ = tree.ray_cast(c, Vector((0, 1, 0)), 0.5)
            n = (Vector((sx * 0.22, -1, 0.30))).normalized()
            for tag, seg in (("low", 14), ("high", 48)):
                fr = kit.lathe("part", hit - n * 0.004, n, UP, [(0.031, 0), (0.0315, 0.010), (0.0295, 0.016), (0.0250, 0.0185), (0.0240, 0.0150)], seg, squash=0.82)
                kit.add(f"helmet_goggle_{side}", tag, fr, "gear", sharp=45)
                gl = kit.lathe("part", hit - n * 0.004, n, UP, [(0.0245, 0.012), (0.0150, 0.0160), (0, 0.0175)], seg, squash=0.82)
                kit.add(f"helmet_lens_{side}", tag, gl, "glass")
        P = [Vector((x, y, 1.829 + h)) for x, y in ((-.010, -.210), (0, -.213), (.010, -.210))]
        for tag, k in (("low", 5), ("high", 14)):
            kit.add("helmet_goggle_bridge", tag, kit.tube("part", P, 0.005, k), "gear")


def strap_on(kit, tree, path, width, sub, thick=0.0013, floor=0.09):
    """Flat strap on a surface round the head. path: (angle in degrees, height, least distance from the axis)."""
    c0 = Vector((0, -0.058, 0))
    mids, outs = [], []
    n = (len(path) - 1) * sub
    for j in range(n + 1):
        a, zz, least = _spline(path, j / sub)
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        c = c0 + Vector((0, 0, zz))
        hit, *_ = tree.ray_cast(c + d * 0.3, -d, 0.3)
        mids.append(max((hit - c).dot(d) if hit is not None else 0.0, least, floor))
        outs.append((c, d))
    for _ in range(sub):
        mids = [max(v, (mids[max(0, j - 1)] + mids[min(n, j + 1)]) / 2) for j, v in enumerate(mids)]
    pts = [c + d * (m + 0.0050) for (c, d), m in zip(outs, mids)]
    bm = bmesh.new()
    rows = []
    for j, p in enumerate(pts):
        t = (pts[min(n, j + 1)] - pts[max(0, j - 1)]).normalized()
        d = outs[j][1]
        w = t.cross(d).normalized() * (width / 2)
        rows.append([bm.verts.new(p + w * x + d * y) for x, y in ((-1, -thick), (-1, thick), (1, thick), (1, -thick))])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(4):
            bm.faces.new((r0[i], r0[(i + 1) % 4], r1[(i + 1) % 4], r1[i]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    return _finish(kit, bm)


# ------------------------------------------------------------------ straps, wraps and pouches
def limb_wraps(kit, name, colour, bone0, bone1, src, t0, t1, turns, n=14):
    """A cloth strip wound round a limb: one closed sleeve whose turns lie over each other in tilted steps. What it
    covers of the garment below is removed, so nothing shows through when the limb bends."""
    for side, sx in (("l", 1), ("r", -1)):
        a, b = kit.L.h[f"{bone0}_{side}"], kit.L.h[f"{bone1}_{side}"]
        tree = kit.multi_bvh([bpy.data.objects[s] for s in src], keep=lambda c, sx=sx: c.x * sx > 0.02)
        d = (b - a).normalized()
        e = (Vector((0, -1, 0)) - d * d.dot(Vector((0, -1, 0)))).normalized()
        f = d.cross(e)
        na, nt = 48, 20
        under = kit.multi_bvh([bpy.data.objects["boots_low" if "boots_low" in src else "body_baked"]], keep=lambda c, sx=sx: c.x * sx > 0.02)
        table, floor = [], []                            # floor: the boot or arm, which the wrap may never cut into
        for j in range(nt + 1):
            c = a.lerp(b, t0 + (t1 - t0) * j / nt)
            row, low = [], []
            for i in range(na):
                q = e * math.cos(TAU * i / na) + f * math.sin(TAU * i / na)
                hit, *_ = tree.ray_cast(c + q * 0.13, -q, 0.13)
                row.append((hit - c).dot(q) if hit is not None else None)
                hit = under.ray_cast(c + q * 0.13, -q, 0.13)[0]
                low.append((hit - c).dot(q) + 0.005 if hit is not None else 0.0)
            floor.append(low)
            known = [x for x in row if x is not None] or [0.04]
            table.append([x if x is not None else sum(known) / len(known) for x in row])
        raw = table
        for k in range(5):                               # drawn tight: it bridges the folds below it
            table = [[(table[j][i - 1] + table[j][(i + 1) % na] + table[max(0, j - 1)][i] + table[min(nt, j + 1)][i]) / 4 for i in range(na)] for j in range(nt + 1)]
            if k in (1, 4):
                table = [[max(x, y) for x, y in zip(r0, r1)] for r0, r1 in zip(table, raw)]

        for j in (nt, nt - 1, nt - 2):                   # and it starts to widen a little above the boot
            floor[j - 1] = [max(x, y - 0.002) if y else x for x, y in zip(floor[j - 1], floor[j])]
        floor = [[max(row[i - 1], row[i], row[(i + 1) % na]) for i in range(na)] for row in floor]

        def radius(u, ang, table=table):
            x, y = max(0.0, min(nt - 1e-6, u * nt)), (ang % TAU) / TAU * na
            j, i, p, q = int(x), int(y) % na, x % 1, y % 1
            m = (i + 1) % na
            return (table[j][i] * (1 - q) + table[j][m] * q) * (1 - p) + (table[j + 1][i] * (1 - q) + table[j + 1][m] * q) * p

        ends = [sum(table[j]) / na for j in (0, nt)]
        slim = lambda v, ang: max(min(radius(v, ang), ends[0] + (ends[1] - ends[0]) * v + 0.007), radius(v, ang, floor))  # noqa: E731
        for tag, cols, steps in (("low", n, 1), ("high", 96, 12)):
            rings = [(0.0, -0.010, 0)]
            for k in range(turns):
                for i in range(steps + 1):               # each turn: thick at its upper edge, thin where the next begins
                    g = i / steps
                    rings.append(((k + g) / turns, 0.0035 + 0.0065 * (1 - g) ** (0.8 if steps > 1 else 1), k + (i == steps)))
            rings.append((1.0, -0.004, 0))
            bm = bmesh.new()
            grid = []
            for u, lift, k in rings:
                row = []
                for i in range(cols):
                    ang = TAU * i / cols
                    tilt = 0.0 if u in (0.0, 1.0) else 0.30 / turns * math.sin(ang + 2.4 * k)
                    v = max(0.0, min(1.0, u + tilt))
                    row.append(bm.verts.new(a.lerp(b, t0 + (t1 - t0) * v) + (e * math.cos(ang) + f * math.sin(ang)) * (slim(v, ang) + lift)))
                grid.append(row)
            for r0, r1 in zip(grid, grid[1:]):
                for i in range(cols):
                    bm.faces.new((r0[i], r0[(i + 1) % cols], r1[(i + 1) % cols], r1[i]))
            o = _finish(kit, bm)
            if tag == "high":
                crease(o, ruffle(20 + sx, (30, 30, 30), 0.0011))
            kit.add(f"rag_{name}_{side}", tag, o, colour, sharp=45 if tag == "low" else None)
        length = (b - a).length
        for g in {"shirt_low": ("shirt_low", "shirt_high"), "pants_low": ("pants_low", "pants_high")}.get(next(s for s in src if s != "body_baked"), ()):
            o = bpy.data.objects[g]
            along = lambda p: (p - a).dot(d) / length  # noqa: E731
            mine = lambda p: p.x * sx > 0.02 and (p - a - d * (p - a).dot(d)).length < 0.13  # noqa: E731
            prune(o, lambda p: mine(p) and along(p) > t0 + 0.035)
            for v in o.data.vertices:                    # the end that stays runs in under the wrap
                t = along(v.co)
                if t0 + 0.004 < t < t1 and mine(v.co):
                    axis = a + d * (v.co - a).dot(d)
                    out = v.co - axis
                    most = slim((t - t0) / (t1 - t0), math.atan2(out.dot(f), out.dot(e))) - 0.003
                    if out.length > most:
                        v.co = axis + out * (most / out.length)


def armband(kit, side, colour, at=0.60):
    if side == "both":
        armband(kit, "l", colour, at)
        armband(kit, "r", colour, at)
        return
    sx = 1 if side == "l" else -1
    a, b = kit.L.h[f"upperarm_{side}"], kit.L.h[f"lowerarm_{side}"]
    tree = kit.multi_bvh([bpy.data.objects["shirt_low"]], keep=lambda c: c.x * sx > 0.19)
    d = (b - a).normalized()
    for tag in ("low", "high"):
        o = ribbon(kit, tree, a.lerp(b, at), d, 0.062, tag, 0.002, 0.005, segs=(18, 72), smooth=2, rows=3 if tag == "low" else 15, reach=0.16)
        if tag == "high":
            crease(o, ruffle(31, (26, 26, 60), 0.0022))
        kit.add(f"rag_armband_{side}", tag, o, colour)


def chest_rig(kit):
    """Canvas magazine pouches on a wide belt round the ribs, held by crossed shoulder straps."""
    z = kit.pz
    tree = torso_tree(kit, ("rag_chest_l_low", "rag_chest_r_low"))
    c = Vector((0, -0.035, 1.185 + z))
    for tag in ("low", "high"):
        o = ribbon(kit, tree, c, UP, 0.085, tag, 0.003, 0.007, segs=(32, 96), rows=3)
        kit.add("rig_belt", tag, o, "gear")
    for tag in ("low", "high"):                      # over the shoulders, crossed on the back
        over = kit.multi_bvh([bpy.data.objects[n] for n in (f"shirt_{tag}", "rig_belt_low", f"rag_chest_l_{tag}", f"rag_chest_r_{tag}")],
                             keep=lambda c: abs(c.x) < 0.205 + max(0.0, c.z - z - 1.38) * 0.35)
        for side, sx in (("l", 1), ("r", -1)):
            o = strap(kit, over, (sx * 0.066, -0.03, 1.36 + z), (sx, 0.464, -0.249), 0.030, tag, 0.003 + 0.0032 * (sx > 0), 0.003, above=c.z)
            kit.add(f"rig_strap_{side}", tag, o, "gear")
    front = kit.multi_bvh([bpy.data.objects["rig_belt_low"]])
    for k, (x, w, hh, d, col) in enumerate(((-.121, .070, .125, .036, "canvas"), (-.045, .078, .150, .040, "gear"), (.040, .078, .150, .040, "canvas"), (.117, .070, .118, .036, "gear"))):
        hit, *_ = front.ray_cast(Vector((x * 1.6, -0.6, c.z)), Vector((-x * 0.6, 0.6, 0)).normalized(), 0.8)
        if hit is None:
            continue
        pouch(kit, f"rig_pouch_{k}", hit + Vector((0, -0.001, -0.010)), (x * 4.6, -1, 0), w, hh, d, col, tilt=(-1) ** k * 0.03)


def bandolier(kit):
    """A strap from the right shoulder, under the hood, to the left hip with cartridge pouches on the chest."""
    z = kit.pz
    c, d = BANDOLIER[0] + Vector((0, 0, z)), BANDOLIER[1]
    for tag in ("low", "high"):
        o = strap(kit, torso_tree(kit, tag=tag), c, d, 0.042, tag, 0.004, 0.005)
        bm = bmesh.new()                             # hidden under the hood over the shoulder: cut there, or it comes through
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, 1.512 + z)), plane_no=UP, clear_outer=True)
        bm.to_mesh(o.data)
        bm.free()
        kit.add("rig_bandolier", tag, o, "gear")
    face = kit.multi_bvh([bpy.data.objects["rig_bandolier_low"]])
    along = Vector((0.60, 0, -0.80))
    for k, s in enumerate((-0.050, 0.025, 0.100)):
        p = c + along * (s + 0.01)
        hit, n, *_ = face.ray_cast(Vector((p.x, -0.6, p.z)), Vector((0, 1, 0)), 0.8)
        if hit is not None:
            n = (n if n.y < 0 else -n) + Vector((0, -0.6, 0))
            pouch(kit, f"rig_cartridge_{k}", hit + n.normalized() * -0.002, n, 0.064, 0.086, 0.026, "canvas" if k % 2 else "gear", flap=0.5, tilt=-0.93)


def sash(kit, colour):
    z = kit.pz
    tree = kit.multi_bvh([kit.belt, bpy.data.objects["shirt_low"], bpy.data.objects["pants_low"]], keep=lambda c: abs(c.x) < 0.22)
    for o in [o for o in kit.low + kit.high if o.name.startswith("belt_buckle")]:      # it would stand through the cloth
        (kit.low if o in kit.low else kit.high).remove(o)
        bpy.data.objects.remove(o)
    for k, (zz, tx, w, lift) in enumerate(((1.058, .012, .078, .003), (1.066, -.05, .036, .008))):
        for tag in ("low", "high"):
            o = ribbon(kit, tree, (0, kit.hips_y, zz + z), (tx, 0.0, 1), w, tag, lift, 0.004, segs=(36, 144), rows=5 if tag == "low" else 15)
            if tag == "high":
                crease(o, ruffle(41 + k, (9, 9, 85), 0.0034))
            kit.add(f"rag_sash_{k}", tag, o, colour)


def belt_pouches(kit, items):
    objs = [o for o in kit.low if o.name.startswith(("belt_low", "rag_vest_low", "rag_sash"))] + [kit.belt, bpy.data.objects["pants_low"]]
    tree = kit.multi_bvh(objs, keep=lambda c: abs(c.x) < 0.24)
    for name, ang, zz, w, h, d, col in items:
        a = math.radians(ang)
        n = Vector((math.sin(a), -math.cos(a), 0))
        s = UP.cross(n)
        best = 0.0
        for i in range(5):
            for j in range(5):
                q = Vector((0, kit.hips_y, zz + kit.pz)) + s * ((i / 4 - .5) * w * .8) + UP * ((j / 4 - .5) * h * .8)
                hit, *_ = tree.ray_cast(q + n * 0.5, -n, 0.5)
                if hit is not None:
                    best = max(best, (hit - q).dot(n))
        pouch(kit, name, Vector((0, kit.hips_y, zz + kit.pz)) + n * (best - 0.002), n, w, h, d, col)


# ------------------------------------------------------------------
def build(ctx):
    kit = Kit(ctx)
    O = C.OUTFIT
    z, col = kit.pz, O["body"]
    dress = {o: bpy.data.objects[o] for o in ("shirt_low", "shirt_high")}
    for o in dress.values():
        kit.assign(o, kit.mats["under" if col == "vest" else "jacket"])
    for tag in ("low", "high"):
        for o in bpy.data.objects:
            if o.name.startswith("pocket_") and o.name.endswith(tag):
                kit.assign(o, kit.mats["trousers"])
                outward(o)
            if o.name == f"cuffs_{tag}":
                kit.assign(o, kit.mats["jacket"])
        kit.assign(bpy.data.objects[f"pants_{tag}"], kit.mats["trousers"])
    shirts = {t: bpy.data.objects[f"shirt_{t}"] for t in ("low", "high")}
    if col != "vest":
        for o in dress.values():
            ease(kit, o, 0.017 if col == "jacket" else 0.012)
    if O["head"] == "hood":
        hood(kit, "jacket")
    if col == "jacket":
        placket(kit, "shirt_low", (1.40, 1.45, 1.50) if C.OUTFIT.get("class") == "support" else (1.095, 1.16, 1.24, 1.33, 1.42, 1.50), "jacket")     # his is under the leather
        medic = C.OUTFIT.get("class") == "medic"     # a longer coat and a lower collar
        hem(kit, "rag_hem", 1.062 + z, (0.805 if medic else 0.885) + z, 0.040, "jacket", gap=(0.004, 0.030 if medic else 0.045))
        if C.OUTFIT.get("class") != "support":       # his thick one comes with his own kit
            collar(kit, "jacket", 0.67 if C.OUTFIT.get("class") else 1.0)
        for o in shirts.values():                    # the shirt's own collar came through the scarf at the nape
            prune(o, lambda p: p.z > (1.562 if O.get("class") else 1.592) + z and abs(p.x) < 0.15)
        if not O.get("class"):
            coat_pockets(kit, shirts, (("chest_l", (.108, -.6, 1.335 + z), .095, .105), ("chest_r", (-.108, -.6, 1.335 + z), .095, .105)), "jacket")
        limb_wraps(kit, "wrist", "wrap", "lowerarm", "hand", ("body_baked", "shirt_low"), 0.54, 0.93, 4)
        limb_wraps(kit, "shin", "gear", "calf", "foot", ("pants_low", "boots_low"), 0.60, 0.775, 3)
        if not O.get("class"):
            chest_rig(kit)
            belt_pouches(kit, (("pouch_side", 78, 1.030, .100, .105, .040, "canvas"), ("pouch_back", 120, 1.032, .120, .095, .026, "gear")))
    elif col == "smock":
        hem(kit, "rag_hem", 1.062 + z, 0.715 + z, 0.070, "jacket", ragged=0.030, gap=(0.004, 0.060))
        limb_wraps(kit, "wrist", "wrap", "lowerarm", "hand", ("body_baked", "shirt_low"), 0.56, 0.93, 4)
        limb_wraps(kit, "shin", "wrap", "calf", "foot", ("pants_low", "boots_low"), 0.30, 0.775, 5)
        grenade_cups(kit, "shirt")
        bandolier(kit)
        sash(kit, "accent")
        belt_pouches(kit, (("pouch_side", 62, 1.005, .130, .125, .045, "canvas"),))
    else:
        vest(kit, "jacket")
        stand_collar(kit, "jacket")
        grenade_cups(kit, "rag_vest")
        limb_wraps(kit, "wrist", "gear", "lowerarm", "hand", ("body_baked", "shirt_low"), 0.62, 0.93, 3)
        limb_wraps(kit, "shin", "wrap", "calf", "foot", ("pants_low", "boots_low"), 0.60, 0.775, 3)
        if not O.get("class"):
            belt_pouches(kit, (("pouch_0", -22, 1.040, .080, .125, .038, "canvas"), ("pouch_1", 22, 1.040, .080, .125, .038, "gear"),
                               ("pouch_2", 54, 1.040, .080, .125, .038, "canvas"), ("pouch_side", 88, 1.035, .100, .115, .036, "gear")))
    if O.get("class"):                               # one of the classes: its own head and kit, no scarf
        import rebel_class
        rebel_class.build(kit, O["class"])
        armband(kit, O["armband"], "accent", 0.74)
        return
    scarf(kit, "accent")                             # worn inside the collar or the hood
    if O["head"] != "hood":
        helmet(kit, "helmet", O.get("goggles", False))
    armband(kit, O["armband"], "accent")
