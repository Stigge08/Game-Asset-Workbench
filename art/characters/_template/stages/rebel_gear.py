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


def hug_back(obj, tree, keep=0.3):
    """Bring a strap closer to the back: the stowed weapons lie there. keep is the part of the gap left."""
    for v in obj.data.vertices:
        p = v.co
        if p.y > 0.02:
            hit, *_ = tree.ray_cast(Vector((p.x, 0.5, p.z)), Vector((0, -1, 0)), 0.6)
            if hit is not None and p.y > hit.y + 0.007:
                p.y = hit.y + 0.007 + (p.y - hit.y - 0.007) * keep


def drape(kit, obj, z, reach, front, back):
    """Let the straight lower edge of a collar or hood follow the slope of the chest and the back."""
    for v in obj.data.vertices:
        v.co.z -= dip(v.co, z + kit.pz, reach, front, back)


def dip(p, z, reach, front, back):
    u = max(0.0, min(1.0, 1 - (p.z - z) / reach))
    y = p.y + 0.035
    return u * u * (front * min(1.0, max(0.0, -y / 0.10)) + back * min(1.0, max(0.0, y / 0.10)))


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
    for key, v in zip(keys, cloth.data.vertices):
        p = v.co.copy()
        a = math.atan2(p.y - cy, p.x)
        d = Vector((math.cos(a), math.sin(a), 0))
        out = (p - Vector((0, cy, p.z))).dot(d)
        need = body_r(a, p.z) + 0.009               # stays outside the straps and the trousers
        if out < need < out + 0.05:
            p += d * (need - out)
        p.y = min(p.y, BACK_Y)
        pos[key] = p
    bpy.data.objects.remove(cloth)
    low, _ = grid(2)
    high, _ = grid(1)
    G.subdivide(high, 2)
    crease(high, ruffle(2.0, (16, 16, 5), 0.0022))
    kit.add(name, "low", low, colour, thick=0.004)
    kit.add(name, "high", high, colour, thick=0.004)


# ------------------------------------------------------------------ garments
def torso_tree(kit, extra=()):
    names = ["shirt_low", "pants_low", *extra]
    objs = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    return kit.multi_bvh(objs, keep=lambda c: abs(c.x) < 0.205 + max(0.0, c.z - kit.pz - 1.38) * 0.35)


def collar(kit, colour):
    z = kit.pz
    R = [(1.545 + z, -.034, .140, .110, .104), (1.575 + z, -.040, .134, .122, .112), (1.612 + z, -.045, .130, .128, .120),
         (1.640 + z, -.046, .138, .136, .126)]
    opening = lambda p: p.y < -0.06 and abs(p.x) < 0.045 + (1.64 + z - p.z) * 0.10  # noqa: E731
    for tag, n, sub in (("low", 32, 2), ("high", 128, 8)):
        o = loft(kit, R, n, sub, cut=opening)
        drape(kit, o, 1.545, 0.05, 0.030, 0.012)
        if tag == "high":
            crease(o, ruffle(5.0, (14, 14, 10), 0.0022))
        kit.add("rag_collar", tag, o, colour, thick=0.007)


def coat_pockets(kit, tree, items, colour):
    """Patch pockets with a flap on the outer garment."""
    for name, at, w, h in items:
        for tag, g in (("low", 4), ("high", 14)):
            o = kit.G.surface_pocket(f"rag_{name}_{tag}", tree[tag], Vector(at), UP, w, h, 0.012, g, flap_h=h * 0.32, flatness=0.3)
            if tag == "high":
                kit.G.subdivide(o, 1)
                crease(o, ruffle(at[0] * 20, (30, 30, 30), 0.0012))
            kit.add(f"rag_{name}", tag, o, colour)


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
        bm.normal_update()
        nn = {v: v.normal.copy() for v in bm.verts}
        for v in bm.verts:
            p = v.co
            t = (p.z - zb) / pitch
            f = t - math.floor(t)
            roll = math.sin(math.pi * f) ** 0.6
            shoulder = max(0.0, min(1.0, (p.z - 1.46 - z) / 0.08))
            wear = noise.noise(p * 9) * 0.003
            v.co = p + nn[v] * (0.016 + 0.015 * roll * (1 - 0.65 * shoulder) + wear)
            v.co.y = min(v.co.y, BACK_Y)
            if tag == "high":                        # stitching puckers run across the seams
                v.co += nn[v] * 0.0022 * math.sin(math.atan2(p.x, -p.y) * 95 + 3 * noise.noise(p * 12)) * (1 - roll)
        bm.to_mesh(o.data)
        bm.free()
        if tag == "low":
            kit.decimate(o, 3400)
        kit.add("rag_vest", tag, o, colour, thick=0.010)
    # zip and its flap down the front
    tree = kit.multi_bvh([bpy.data.objects["rag_vest_low"]])
    R = [(1.085 + z, 1.13 + z, 1.20 + z, 1.30 + z, 1.40 + z, 1.49 + z)]
    pts = []
    for zz in R[0]:
        hit, *_ = tree.ray_cast(Vector((0, -0.5, zz)), Vector((0, 1, 0)), 0.6)
        if hit is not None:
            pts.append(hit)
    if len(pts) > 2:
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


def stand_collar(kit, colour):
    z = kit.pz
    R = [(1.555 + z, -.036, .132, .112, .106), (1.59 + z, -.041, .130, .126, .116), (1.63 + z, -.046, .130, .132, .122), (1.648 + z, -.046, .127, .129, .119)]
    for tag, n, sub in (("low", 32, 2), ("high", 128, 8)):
        o = loft(kit, R, n, sub, cut=lambda p: p.y < -0.06 and abs(p.x) < 0.040)
        drape(kit, o, 1.555, 0.05, 0.034, 0.014)
        if tag == "high":
            crease(o, ruffle(8.0, (12, 12, 22), 0.0025))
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
    k = 0.020 if C.OUTFIT["head"] == "hood" else 0.0     # thinner at the back under a hood
    R = [(1.512 + z, -.048, .088, .098, .060), (1.532 + z, -.046, .110, .124, .090 - k), (1.565 + z, -.049, .112, .135, .102 - k), (1.598 + z, -.051, .105, .131, .100 - k),
         (1.630 + z, -.055, .099, .134, .096 - k), (1.662 + h, -.060, .094, .1345, .088 - k / 2), (1.690 + h, -.061, .093, .1315, .084 - k / 2), (1.713 + h, -.062, .0915, .1245, .081 - k / 2)]

    def winds(a, zz, fine):
        # three turns that climb round the neck, each lying over the one below
        t = (zz - 1.51 - z) / 0.068 + 0.35 * math.sin(a + 0.6)
        f = t - math.floor(t)
        layer = 0.011 * (1 - f) ** 0.7 * min(1.0, f / 0.10)
        keep = max(0.0, min(1.0, (1.712 + h - zz) / 0.035))
        out = layer * keep
        if fine:
            p = Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, zz * 26 + 1.6 * math.sin(a * 2 + 1)))
            out += keep * 0.0042 * (1 - 2.4 * abs(noise.noise(p + Vector((4, 1, 2))))) + 0.0012 * noise.noise(p * 3)
        return out

    limit = inside(kit, ("rag_collar_low", "rag_hood_low"), -0.05, 1.515 + z, 1.735 + h)
    for tag, n, sub in (("low", 40, 3), ("high", 192, 18)):
        o = loft(kit, R, n, sub, fold=lambda a, zz, tag=tag: winds(a, zz, tag == "high"))
        for v in o.data.vertices:                    # higher at the nape, under the rim of the helmet
            v.co.z += max(0.0, v.co.y + 0.075) * 0.42 * max(0.0, min(1.0, (v.co.z - 1.62 - z) / 0.08))
            d = Vector((v.co.x, v.co.y + 0.05, 0))
            most = limit(v.co)
            if d.length > most:
                v.co += d * (most / d.length - 1)
        kit.add("rag_scarf", tag, o, colour, thick=0.004)
    tree = {t: kit.multi_bvh([o for o in (kit.low if t == "low" else kit.high) if o.name.startswith(("rag_vest", "rag_collar", "rag_placket", "rag_chest"))]
                             + [bpy.data.objects[f"shirt_{t}"]], keep=lambda c: abs(c.x) < 0.2 and c.y < 0) for t in ("low", "high")}
    for k, (x0, x1, w, l) in enumerate(((-0.030, -0.052, 0.082, 0.190), (0.028, 0.040, 0.074, 0.145))):
        top = 1.548 + z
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
                    hit, *_ = tree["low"].ray_cast(Vector((x, -0.6, zz)), Vector((0, 1, 0)), 0.8)
                    y = (hit.y if hit is not None else -0.17) - 0.010 - 0.013 * k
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
            kit.add(f"rag_scarf_end_{k}", tag, o, colour, thick=0.005)


def hood(kit, colour):
    """The smock's hood, up: soft cloth with a rolled edge round the face, standing free of the neck."""
    z, h = kit.pz, kit.hz
    R = [(1.520 + z, -.034, .176, .112, .112), (1.552 + z, -.037, .150, .122, .114), (1.595 + z, -.044, .130, .129, .112), (1.645 + z, -.052, .121, .134, .116),
         (1.700 + h, -.056, .120, .141, .128), (1.760 + h, -.057, .119, .147, .138), (1.812 + h, -.055, .108, .141, .137), (1.848 + h, -.048, .084, .117, .124),
         (1.870 + h, -.036, .050, .075, .092), (1.880 + h, -.024, .014, .022, .032)]
    cz, rx, rz = 1.722 + h, 0.076, 0.083
    side = lambda zz: rx + 0.13 * (cz - zz)  # noqa: E731  the opening widens from the cheeks down to the chest
    face = lambda p: p.y < -0.05 and ((p.x / rx) ** 2 + ((p.z - cz) / rz) ** 2 < 1 if p.z > cz else abs(p.x) < side(p.z))  # noqa: E731

    def on_hood(x, zz):                              # y of the hood's front surface
        s = next((j for j in range(len(R) - 1) if zz < R[j + 1][0]), len(R) - 2)
        t = s + max(0.0, zz - R[s][0]) / (R[s + 1][0] - R[s][0])
        _, cy, w, front, _ = _spline(R, t)
        return cy - front * math.sqrt(max(0.05, 1 - (x / w) ** 2))

    def cloth(a, zz, fine):
        back = max(0.0, math.sin(a))
        low = max(0.0, 1 - abs(zz - 1.60 - z) / 0.07)
        out = 0.007 * low * math.sin(a * 7 + 1.0) + 0.006 * back * low
        out += 0.005 * max(0.0, 1 - abs(zz - 1.69 - h) / 0.06) * math.sin(a * 5 + zz * 30)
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
        straight_edges(o, lambda p: p.y < -0.06 and p.z > 1.524 + z, rim, 0.04)
        drape(kit, o, 1.520, 0.06, 0.034, 0.016)
        kit.add("rag_hood", tag, o, colour, thick=0.006)
    for tag, m, sides in (("low", 5, 6), ("high", 30, 16)):
        flat = [(side(zz), zz) for zz in (1.523 + z + (cz - 1.523 - z) * k / m for k in range(m))]
        arc = [(rx * math.cos(math.pi * k / (3 * m)), cz + rz * math.sin(math.pi * k / (3 * m))) for k in range(3 * m + 1)]
        pts = [Vector((x, on_hood(x, zz) - 0.001, zz)) for x, zz in flat + arc + [(-x, zz) for x, zz in reversed(flat)]]
        for p in pts:
            p.z -= dip(p, 1.520 + z, 0.06, 0.034, 0.016)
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
        b = seat(loft(kit, [(1.766 + h, -.057, .1255, .1575, .1460), (1.778 + h, -.057, .1250, .1568, .1455), (1.791 + h, -.057, .1235, .1548, .1438)], n, 1 if tag == "low" else 6))
        kit.add("helmet_band", tag, b, "accent" if not goggles else "gear", thick=0.004)
    for side, sx in (("l", 1), ("r", -1)):
        P = [Vector((sx * x, y, zz + h)) for x, y, zz in ((.112, -.060, 1.764), (.107, -.068, 1.715), (.101, -.085, 1.675), (.082, -.110, 1.640), (.045, -.142, 1.615), (0, -.152, 1.608))]
        for tag, s, k in (("low", 1, 4), ("high", 6, 10)):
            pts = [Vector(_spline([tuple(p) for p in P], j / s)) for j in range((len(P) - 1) * s + 1)]
            kit.add(f"helmet_strap_{side}", tag, kit.tube("part", pts, 0.0055, k), "leather")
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


def under_cap(kit, colour):
    """Knitted cap under the helmet: seen at the rim, and when the game takes the helmet off."""
    h = kit.hz
    src = bpy.data.objects["body_baked"]
    tree = kit.multi_bvh([src])

    def line(p):                                     # over the brow, down over the ears, up again at the nape
        return 1.786 + h - 0.100 * max(0.0, min(1.0, (p.y + 0.118) / 0.060)) + 0.058 * max(0.0, min(1.0, (p.y + 0.005) / 0.045))

    def edge(p):
        slope = (line(p + Vector((0, 0.001, 0))) - line(p - Vector((0, 0.001, 0)))) / 0.002
        return p + Vector((0, slope, -1)) * ((p.z - line(p)) / (1 + slope * slope))

    c = Vector((0, -0.050, 1.765 + h))
    for tag, n, m in (("low", 28, 9), ("high", 160, 54)):
        bm = bmesh.new()
        rows = []
        for j in range(m + 1):
            up = math.radians(-65 + 150 * j / m)
            row = []
            for i in range(n):
                d = Vector((math.cos(TAU * i / n) * math.cos(up), math.sin(TAU * i / n) * math.cos(up), math.sin(up)))
                hit, *_ = tree.ray_cast(c + d * 0.25, -d, 0.25)
                row.append((d, (hit - c).length if hit is not None else 0.09))
            rows.append(row)
        size = [[r for _, r in row] for row in rows]
        for _ in range(1 if tag == "low" else 10):         # knitted cloth bridges the folds of the ears
            size = [[max(size[j][i], (size[j][i - 1] + size[j][(i + 1) % n] + size[max(0, j - 1)][i] + size[min(m, j + 1)][i]) / 4)
                     for i in range(n)] for j in range(m + 1)]
        vs = [[bm.verts.new(c + d * (s + 0.005)) for (d, _), s in zip(row, sz)] for row, sz in zip(rows, size)]
        for r0, r1 in zip(vs, vs[1:]):
            for i in range(n):
                q = (r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i])
                mid = sum((v.co for v in q), Vector()) / 4
                if mid.z > line(mid):
                    bm.faces.new(q)
        bm.faces.new(vs[-1])
        o = _finish(kit, bm)
        straight_edges(o, lambda p: True, edge, 0.03)
        if tag == "high":
            crease(o, ruffle(17, (22, 22, 14), 0.0010))
        kit.add("rag_cap", tag, o, colour, thick=0.003)


# ------------------------------------------------------------------ straps, wraps and pouches
def limb_wraps(kit, name, colour, bone0, bone1, src, t0, t1, count, width, segs=(12, 40)):
    """Cloth strips wound round a limb, each turn tilted a little the other way."""
    for side, sx in (("l", 1), ("r", -1)):
        a, b = kit.L.h[f"{bone0}_{side}"], kit.L.h[f"{bone1}_{side}"]
        tree = kit.multi_bvh([bpy.data.objects[s] for s in src], keep=lambda c, sx=sx: c.x * sx > 0.02)
        d = (b - a).normalized()
        e = d.cross(Vector((0, 1, 0))).normalized()
        for k in range(count):
            c = a.lerp(b, t0 + (t1 - t0) * (k + 0.5) / count)
            tilt = (d + e * (0.16 * (-1) ** k) + Vector((0, 0.10 * (-1) ** (k // 2), 0))).normalized()
            for tag in ("low", "high"):
                o = ribbon(kit, tree, c, tilt, width, tag, 0.004 + 0.0014 * (k % 2), 0.0035, segs=segs, smooth=1, rows=2 if tag == "low" else 9, reach=0.13, follow=True)
                if tag == "high":
                    crease(o, ruffle(20 + k + sx, (40, 40, 40), 0.0011))
                kit.add(f"rag_{name}_{side}_{k}", tag, o, colour)


def armband(kit, side, colour):
    sx = 1 if side == "l" else -1
    a, b = kit.L.h[f"upperarm_{side}"], kit.L.h[f"lowerarm_{side}"]
    tree = kit.multi_bvh([bpy.data.objects["shirt_low"]], keep=lambda c: c.x * sx > 0.19)
    d = (b - a).normalized()
    for tag in ("low", "high"):
        o = ribbon(kit, tree, a.lerp(b, 0.60), d, 0.062, tag, 0.002, 0.005, segs=(18, 72), smooth=2, rows=3 if tag == "low" else 15, reach=0.16)
        if tag == "high":
            crease(o, ruffle(31, (26, 26, 60), 0.0022))
        kit.add("rag_armband", tag, o, colour)


def chest_rig(kit):
    """Canvas magazine pouches on a wide belt round the ribs, held by crossed shoulder straps."""
    z = kit.pz
    tree = torso_tree(kit, ("rag_chest_l_low", "rag_chest_r_low"))
    c = Vector((0, -0.035, 1.185 + z))
    for tag in ("low", "high"):
        o = ribbon(kit, tree, c, UP, 0.085, tag, 0.003, 0.007, segs=(32, 96), rows=3)
        kit.add("rig_belt", tag, o, "gear")
    over_belt = kit.multi_bvh([bpy.data.objects[n] for n in ("shirt_low", "rig_belt_low")], keep=lambda c: abs(c.x) < 0.22)
    for side, sx in (("l", 1), ("r", -1)):          # over the shoulder, crossing on the back
        for tag in ("low", "high"):
            o = ribbon(kit, tree, (sx * 0.066, -0.03, 1.36 + z), (sx, 0.464, -0.249), 0.030, tag, 0.003 + 0.0035 * (sx > 0), 0.003, segs=(36, 108), rows=2, follow=True, above=c.z)
            hug_back(o, over_belt)
            kit.add(f"rig_strap_{side}", tag, o, "gear")
    front = kit.multi_bvh([bpy.data.objects["rig_belt_low"]])
    for k, (x, w, hh, d, col) in enumerate(((-.121, .070, .125, .036, "canvas"), (-.045, .078, .150, .040, "gear"), (.040, .078, .150, .040, "canvas"), (.117, .070, .118, .036, "gear"))):
        hit, *_ = front.ray_cast(Vector((x * 1.6, -0.6, c.z)), Vector((-x * 0.6, 0.6, 0)).normalized(), 0.8)
        if hit is None:
            continue
        pouch(kit, f"rig_pouch_{k}", hit + Vector((0, -0.001, -0.010)), (x * 4.6, -1, 0), w, hh, d, col, tilt=(-1) ** k * 0.03)


def bandolier(kit):
    """A strap from the right shoulder to the left hip with cartridge pouches on the chest."""
    z = kit.pz
    tree = torso_tree(kit)
    c, d = Vector((0.0, -0.030, 1.335 + z)), Vector((0.80, 0.02, 0.60)).normalized()
    for tag in ("low", "high"):
        o = ribbon(kit, tree, c, d, 0.042, tag, 0.003, 0.005, segs=(44, 132), rows=2, follow=True)
        hug_back(o, tree)
        kit.add("rig_bandolier", tag, o, "gear")
    face = kit.multi_bvh([bpy.data.objects["rig_bandolier_low"]])
    along = Vector((0.60, 0, -0.80))
    for k, s in enumerate((-0.105, -0.045, 0.015, 0.075)):
        p = c + along * (s + 0.01)
        hit, *_ = face.ray_cast(Vector((p.x, -0.6, p.z)), Vector((0, 1, 0)), 0.8)
        if hit is not None:
            pouch(kit, f"rig_cartridge_{k}", hit, (p.x * 3, -1, 0.05), 0.050, 0.070, 0.024, "gear", flap=0.5, tilt=-0.93)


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
            if o.name == f"cuffs_{tag}":
                kit.assign(o, kit.mats["jacket"])
        kit.assign(bpy.data.objects[f"pants_{tag}"], kit.mats["trousers"])
    shirts = {t: bpy.data.objects[f"shirt_{t}"] for t in ("low", "high")}
    if col == "jacket":
        hem(kit, "rag_hem", 1.062 + z, 0.885 + z, 0.040, "jacket", gap=(0.004, 0.045))
        collar(kit, "jacket")
        coat_pockets(kit, shirts, (("chest_l", (.108, -.6, 1.335 + z), .095, .105), ("chest_r", (-.108, -.6, 1.335 + z), .095, .105)), "jacket")
        limb_wraps(kit, "wrist", "under", "lowerarm", "hand", ("body_baked", "shirt_low"), 0.40, 0.93, 5, 0.036)
        limb_wraps(kit, "shin", "gear", "calf", "foot", ("pants_low", "boots_low"), 0.60, 0.775, 3, 0.042, segs=(16, 56))
        chest_rig(kit)
        belt_pouches(kit, (("pouch_side", 78, 1.030, .100, .105, .040, "canvas"), ("pouch_back", 158, 1.032, .120, .095, .026, "gear")))
    elif col == "smock":
        hem(kit, "rag_hem", 1.062 + z, 0.715 + z, 0.070, "jacket", ragged=0.030, gap=(0.004, 0.060))
        limb_wraps(kit, "wrist", "under", "lowerarm", "hand", ("body_baked", "shirt_low"), 0.56, 0.93, 4, 0.036)
        limb_wraps(kit, "shin", "under", "calf", "foot", ("pants_low", "boots_low"), 0.30, 0.775, 6, 0.042, segs=(16, 56))
        bandolier(kit)
        sash(kit, "accent")
        belt_pouches(kit, (("pouch_side", 62, 1.005, .130, .125, .045, "canvas"),))
    else:
        vest(kit, "jacket")
        stand_collar(kit, "jacket")
        limb_wraps(kit, "wrist", "gear", "lowerarm", "hand", ("body_baked", "shirt_low"), 0.62, 0.93, 3, 0.040)
        limb_wraps(kit, "shin", "under", "calf", "foot", ("pants_low", "boots_low"), 0.60, 0.775, 3, 0.042, segs=(16, 56))
        belt_pouches(kit, (("pouch_0", -30, 1.040, .080, .125, .038, "canvas"), ("pouch_1", 0, 1.040, .080, .125, .038, "gear"),
                           ("pouch_2", 30, 1.040, .080, .125, .038, "canvas"), ("pouch_side", 78, 1.035, .100, .115, .036, "gear")))
    if O["head"] == "hood":
        hood(kit, "jacket")
    scarf(kit, "accent")                             # worn inside the collar or the hood
    if O["head"] != "hood":
        under_cap(kit, "under")
        helmet(kit, "helmet", O.get("goggles", False))
    armband(kit, O["armband"], "accent")
