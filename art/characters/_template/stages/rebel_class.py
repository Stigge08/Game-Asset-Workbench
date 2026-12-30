"""What each rebel class wears over the outfits of rebel_gear.py (rebel_gear.build() calls build()).

outfit.class picks the kit: "assault" (steel helmet with a red stripe, a pack of cigarettes under its band, scrap-metal
shoulders, breach charges on the chest, slim back), "medic" (white helmet, patched coat, bandages, square bag on the left hip). Approved by the owner as a drawing (docs/class-looks, 2026-12-29).
The brand on the cigarettes is invented. Faces are bare: no scarf.

Names decide the skinning in stage 07: helmet_* goes with the head, guard_top_* with the shoulder, guard_arm_* with the
upper arm, kit_* with the chest, pouch_* with the pelvis, hold_pack_* with the left thigh, hold_smoke_* with spine_03. Nothing hangs on the back: weapons are carried there.
"""
import math

import bmesh
import bpy
from mathutils import Vector, noise

import gear_detail as D
import iron_gear as IG
import rebel_gear as RG
from iron_gear import frame, put

UP = Vector((0, 0, 1))
TAU = 2 * math.pi
CENTRE = -0.057                                   # axis of the helmets, y
st = RG.st


# ------------------------------------------------------------------ helmet
def ears(deg):
    """How far the rim is cut up over the ear, 0 to 1. deg: degrees from the front."""
    return st(24, 78, deg) * st(166, 104, deg)


def steel_shell(kit, up=0.026, nape=0.012, colour="helmet", dent=None, wide=1.0):
    """A close steel shell with the profile of a modern helmet (the owner, 2026-12-29: slimmer and more tactical, not a
    round bowl): flat over the crown, a straight brow, cut up over the ears, lower at the nape.
    dent: degrees from the front to the left, height, radius and depth of a knock."""
    h = kit.hz
    R = [(1.748 + h, CENTRE, .1000, .1400, .1270), (1.7515 + h, CENTRE, .1015, .1415, .1290), (1.768 + h, CENTRE, .1025, .1415, .1310), (1.796 + h, CENTRE, .1005, .1370, .1290),
         (1.826 + h, CENTRE, .0925, .1240, .1180), (1.850 + h, CENTRE, .0760, .1010, .0970), (1.866 + h, CENTRE, .0500, .0670, .0640), (1.872 + h, CENTRE, .0170, .0230, .0220)]
    R = [(z, c, x * wide, f * (1 + (wide - 1) * 0.6), b * wide) for z, c, x, f, b in R]
    head = kit.multi_bvh([bpy.data.objects["body_baked"]])
    for tag, n, sub in (("low", 40, 2), ("high", 224, 14)):
        o = RG.loft(kit, R, n, sub, cap=True, power=2.25)
        near = 0
        for v in o.data.vertices:
            p = v.co
            deg = abs(math.degrees(math.atan2(p.x, -(p.y - CENTRE))))          # 0 in front, 180 behind
            t = 1 - st(1.748 + h, 1.815 + h, p.z)
            out = Vector((p.x, p.y - CENTRE, 0)).normalized()
            p.z += t * (up * ears(deg) - nape * st(125, 170, deg))
            p += out * 0.003 * t ** 4                                         # a rolled edge
            if tag == "high":                                                 # dents and an uneven, hammered surface
                q = Vector((p.x, p.y, p.z)) * 26
                p -= out * (0.0016 * max(0.0, noise.noise(q) - 0.15) * 2 + 0.0004 * noise.noise(q * 4))
            if dent:
                a = math.radians(dent[0])
                far = math.hypot(math.atan2(p.x * math.cos(a) + (p.y - CENTRE) * math.sin(a), p.x * math.sin(a) - (p.y - CENTRE) * math.cos(a)) * 0.115, p.z - dent[1] - h) / dent[2]
                p -= out * dent[3] * (1 - st(0.40, 1.0, far))
            p.z += 0.012 - 0.10 * (p.y - CENTRE)                              # clear of the eyes, tipped back a little
            c = Vector((0, CENTRE, 1.75 + h))
            d = (p - c).normalized()
            hit, *_ = head.ray_cast(c + d * 0.3, -d, 0.3)
            if hit is not None and (p - c).length < (hit - c).length + 0.011:  # room for the shell and its lining
                near += 1
                p += d * ((hit - c).length + 0.011 - (p - c).length)
        kit.report[f"helmet_pushed_off_the_head_{tag}"] = near
        kit.add("helmet_shell", tag, o, colour, thick=0.006)


def round_shell(kit, tree, height, width, tag, lift, thick, n, lean=0.006):
    """A band round the helmet: height(degrees from the front) is its middle. It runs taut over what lies under it."""
    rows = []
    for e in (-0.5, 0.5):
        r = []
        for k in range(n):
            a = TAU * k / n
            deg = math.degrees(a if a < math.pi else TAU - a)
            d = Vector((math.sin(a), -math.cos(a), 0))
            c = Vector((0, CENTRE, height(deg) + e * width))
            far = []
            for q in (e, -0.45, -0.25, 0.0, 0.25, 0.45):                      # also over what ends behind its middle, like the pack
                o = c + UP * ((q - e) * width)
                hit, *_ = tree.ray_cast(o + d * 0.4, -d, 0.4)
                far.append((hit - o).dot(d) if hit is not None else 0.0)
            r.append([c, d, (far[0] if lean > 0.01 else max(far[0], max(far[1:]) - 0.0012)) or 0.14])      # a leaning band follows the shell with each edge
        for _ in range(max(1, n // 48)):                                      # as wide as a corner of the pack under it
            r = [[c, d, max(r[k - 1][2], x, r[(k + 1) % n][2])] for k, (c, d, x) in enumerate(r)]
        for _ in range(n // 6):
            for k in range(n):
                x, y = r[k - 1][2], r[(k + 1) % n][2]
                r[k][2] = max(r[k][2], 2 * x * y * math.cos(TAU / n) / (x + y))      # straight between its neighbours
        rows.append(r)
    for lo, hi in zip(*rows):                                                 # stands upright, also where only one edge has the pack under it
        lo[2], hi[2] = max(lo[2], hi[2] - 0.0025), max(hi[2], lo[2] - lean)
    rows = [[c + d * (x + lift) for c, d, x in r] for r in rows]
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rows]
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((vs[0][k], vs[0][m], vs[1][m], vs[1][k]))
    o = RG._finish(kit, bm)
    s = o.modifiers.new("thick", "SOLIDIFY")
    s.thickness, s.offset = thick, 1.0
    kit.G.apply_modifiers(o)
    return o


def on(tree, deg, z):
    """Point and normal of the helmet at an angle from the front (positive to the wearer's left)."""
    a = math.radians(deg)
    d = Vector((math.sin(a), -math.cos(a), 0))
    hit, n, *_ = tree.ray_cast(Vector((0, CENTRE, z)) + d * 0.4, -d, 0.4)
    return hit, n if n.dot(d) > 0 else -n


PACK = 74                                         # where the pack sits: degrees from the front to his left (the owner, 2026-12-29: more on the side)


def cigarettes(kit, tree, band):
    """A soft pack tucked under the band, three cigarettes looking out."""
    p, n = on(tree, PACK, band(PACK) + 0.033)
    F = frame(p + n * 0.001, n + Vector((0, 0, -0.34)), 0.054, 0.080, 0.020)
    lean = math.radians(-12)
    F.s, F.u = F.s * math.cos(lean) + F.u * math.sin(lean), F.u * math.cos(lean) - F.s * math.sin(lean)
    put(kit, "helmet_pack", "pack", lambda tag: D.padded(F, tag, r=0.0025, edge=0.002, bulge=0.0006))
    top = frame(F.at(0, 0.0266, -0.0006), F.n, 0.0552, 0.0280, 0.0212)
    top.s, top.u = F.s, F.u
    put(kit, "helmet_packtop", "packtop", lambda tag: D.padded(top, tag, r=0.0025, edge=0.002, bulge=0.0006))
    mark = lambda tag: _poly(F, [(0, .013), (-.018, -.006), (0, -.025), (.018, -.006)], F.d - 0.001, F.d + 0.0014)      # noqa: E731
    put(kit, "helmet_packmark", "packmark", mark, sharp=30)
    for k, (x, out, y) in enumerate(((-0.014, 0.022, 0.008), (0.001, 0.028, 0.013), (0.015, 0.020, 0.009))):
        a, b = F.at(x, 0.030, y), F.at(x * 1.18, 0.037 + out, y)
        put(kit, f"helmet_cigarette_{k}", "white", lambda tag, a=a, b=b: D.tube_bm([a, b], 0.0050, 5 if tag == "low" else 16, hint=F.n))
    kit.report["cigarette_pack"] = {"o": list(top.o), "s": list(top.s), "u": list(top.u), "n": list(top.n), "w": top.w, "h": top.h, "d": top.d}


def _poly(F, pts, z0, z1):
    bm = bmesh.new()
    D.loft(bm, F, [(pts, z0), (pts, z1)])
    return bm


def band_line(kit):
    """Height of the leather band's middle at an angle from the front: it follows the rim."""
    h = kit.hz
    return lambda deg: 1.783 + h + 0.012 + 0.10 * math.cos(math.radians(deg)) * 0.135 + 0.017 * ears(deg) - 0.010 * st(110, 180, deg)     # noqa: E731


def trees(kit):
    return {t: kit.multi_bvh([bpy.data.objects[f"helmet_shell_{t}"]]) for t in ("low", "high")}


def harness(kit, band, under):
    """The band round the shell, over the parts named in under, and the straps that hold the helmet on."""
    h = kit.hz
    for tag, n in (("low", 48), ("high", 144)):
        over = kit.multi_bvh([bpy.data.objects[f"{x}_low"] for x in under] + [bpy.data.objects[f"helmet_shell_{tag}"]])
        kit.add("helmet_band", tag, round_shell(kit, over, band, 0.019, tag, 0.0010, 0.0030, n), "leather", sharp=50)
    face = kit.multi_bvh([bpy.data.objects["body_baked"]])
    half = [(-6, 1.792, .083), (-9, 1.755, .077), (-13, 1.715, 0), (-22, 1.680, .080), (-42, 1.645, 0), (-66, 1.619, 0)]
    path = half + [(-90, 1.612, 0)] + [(-180 - a, zz, m) for a, zz, m in reversed(half)]
    for tag, s in (("low", 2), ("high", 12)):
        kit.add("helmet_strap_chin", tag, RG.strap_on(kit, face, [(a, zz + h, least) for a, zz, least in path], 0.015, s, floor=0.0), "leather", sharp=50)
        for side, m in (("l", lambda a: a), ("r", lambda a: -180 - a)):      # a second strap from behind the ear meets it below the ear
            kit.add(f"helmet_strap_rear_{side}", tag, RG.strap_on(kit, face, [(m(52), 1.790 + h, 0), (m(26), 1.708 + h, 0), (m(-4), 1.668 + h, 0), (m(-30), 1.664 + h, 0)], 0.013, s, floor=0.0), "leather", sharp=50)


def helmet(kit):
    steel_shell(kit)
    h = kit.hz
    shell, band = trees(kit), band_line(kit)
    for tag, n, w in (("low", 20, 2), ("high", 120, 8)):                       # the red stripe, painted from brow to neck
        bm = bmesh.new()
        rows = []
        for k in range(n + 1):
            t = math.radians(-3 + 184 * k / n) if k < n else math.radians(186)
            row = []
            for i in range(w + 1):
                x = (i / w - 0.5) * 0.046
                d = Vector((0, -math.cos(t), math.sin(t)))
                c = Vector((x, CENTRE, 1.772 + h))
                hit, nn, *_ = shell[tag].ray_cast(c + d * 0.4, -d, 0.4)
                if hit is None:
                    row = None
                    break
                row.append(bm.verts.new(hit + (nn if nn.dot(d) > 0 else -nn) * (0.0024 if tag == "low" else 0.0012)))
            if row:
                rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for i in range(w):
                bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
        o = RG._finish(kit, bm)
        if sum(p.normal.dot(p.center - Vector((0, CENTRE, 1.77 + h))) for p in o.data.polygons) < 0:
            o.data.flip_normals()
        kit.add("helmet_stripe", tag, o, "accent", thick=0.0045)
    cigarettes(kit, shell["low"], band)
    harness(kit, band, ("helmet_shell", "helmet_stripe", "helmet_pack"))
    B = kit.multi_bvh([bpy.data.objects["helmet_band_low"]])
    p, n = on(B, 180, band(180))
    put(kit, "helmet_clip", "metal", lambda tag: D.padded(frame(p - n * 0.001, n, 0.034, 0.027, 0.0055), tag, r=0.004, edge=0.002, bulge=0.0005))
    p, n = on(B, 0, band(0))                                                  # a home-made bracket for a lamp or a night sight
    M = frame(p - n * 0.002, n, 0.040, 0.036, 0.007)
    put(kit, "helmet_mount", "metal", lambda tag: D.padded(M, tag, r=0.004, edge=0.002, bulge=0.0))
    put(kit, "helmet_mount_slot", "gear", lambda tag: D.slab(M, 0, 0.001, 0.017, 0.026, M.d - 0.001, M.d + 0.008, r=0.003, seg=1 if tag == "low" else 4))
    for side, sx in (("l", 1), ("r", -1)):                                    # scrap plates bolted on behind the ears
        p, n = on(shell["low"], sx * 128, band(128) + 0.036)
        P = frame(p - n * 0.0045, n, 0.062, 0.040, 0.0085)
        put(kit, f"helmet_plate_{side}", "rust", lambda tag, P=P: D.padded(P, tag, r=0.007, edge=0.0015, bulge=0.0))
        for k, x in enumerate((-0.022, 0.022)):
            put(kit, f"helmet_plate_{side}_bolt_{k}", "metal", lambda tag, P=P, x=x: _dome(P.at(x, 0, P.d + 0.0006), P.n, 0.0046, 0.0030, 6 if tag == "low" else 20))
    for k, deg in enumerate((-52,)):                                          # a rivet of the liner
        p, n = on(shell["low"], deg, band(abs(deg)) + 0.030)
        put(kit, f"helmet_rivet_{k}", "metal", lambda tag, p=p, n=n: _dome(p, n, 0.0048, 0.0028, 6 if tag == "low" else 20))


def _dome(p, n, r, h, seg):
    F = frame(p - n * 0.0008, n, 1, 1, 1)
    bm = bmesh.new()
    ring = lambda q: [(math.cos(TAU * k / seg) * q, math.sin(TAU * k / seg) * q) for k in range(seg)]      # noqa: E731
    D.loft(bm, F, [(ring(r), 0.0), (ring(r * 0.86), h * 0.62)], cap_z=h)
    return bm


# ------------------------------------------------------------------ shoulders
class Sheet:
    """A steel sheet bent over a limb: straight along the axis a-b, bent at the angles phi (0 up, minus in front)."""

    def __init__(self, kit, a, b, names, phi, gap, side, flare=0.0):
        self.a, self.b, self.phi = a, b, phi
        self.d = (b - a).normalized()
        self.e = (UP - self.d * UP.dot(self.d)).normalized()
        f = Vector((0, 1, 0))
        self.f = (f - self.d * f.dot(self.d) - self.e * f.dot(self.e)).normalized()          # backwards
        tree = kit.multi_bvh([bpy.data.objects[x] for x in names], keep=lambda c: c.x * side > 0.10)
        self.r = []
        for i, p in enumerate(phi):
            step = max(abs(p - q) for q in phi[max(0, i - 1):i + 2])
            best = [0.0, 0.0]
            for j in range(9):
                for w in (-0.5, -0.25, 0, 0.25, 0.5):
                    q = self.dir(p + w * step)
                    c = a.lerp(b, j / 8)
                    hit, *_ = tree.ray_cast(c + q * 0.20, -q, 0.20)
                    if hit is not None:
                        x = (hit - c).dot(q) * math.cos(math.radians(w * step))
                        best = [max(best[0], x if j <= 4 else 0), max(best[1], x if j >= 4 else 0)]
            self.r.append([x / math.cos(math.radians(step / 2)) ** 0.5 + gap + y for x, y in zip(best, (0.0, flare))])

    def dir(self, deg):
        a = math.radians(deg)
        return self.e * math.cos(a) + self.f * math.sin(a)

    def at(self, t, k, lift=0.0):
        """t along the axis (0 to 1), k over the bends (0 to len(phi) - 1)."""
        i = min(int(k), len(self.phi) - 2)
        u = k - i
        P = [self.a.lerp(self.b, t) + self.dir(self.phi[m]) * (self.r[m][0] * (1 - t) + self.r[m][1] * t) for m in (i, i + 1)]
        p = P[0].lerp(P[1], u)
        return p + self.normal(t, i) * lift

    def normal(self, t, i):
        p = [self.a.lerp(self.b, q) + self.dir(self.phi[m]) * (self.r[m][0] * (1 - q) + self.r[m][1] * q) for q, m in ((t, i), (t, i + 1), (t + 0.01, i))]
        n = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
        return n if n.dot(self.dir((self.phi[i] + self.phi[i + 1]) / 2)) > 0 else -n

    def frame(self, t, k, w, h):
        i = min(int(k), len(self.phi) - 2)
        F = frame(self.at(t, k), self.normal(t, i), w, h, 0.01, up=self.d)
        return F


def plate(kit, name, S, ends, colour, thick, seed):
    """ends: for each bend the first and last t of the sheet, which gives its cut outline."""
    m = len(S.phi) - 1
    for tag, nk, nt in (("low", 1, 2), ("high", 14, 28)):
        bm = bmesh.new()
        grid = []
        for i in range(m * nk + 1):
            k = i / nk
            j = min(int(k), m - 1)
            u = k - j
            t0, t1 = (ends[j][q] * (1 - u) + ends[j + 1][q] * u for q in (0, 1))
            row = []
            for x in range(nt + 1):
                t = t0 + (t1 - t0) * x / nt
                p = S.at(t, k)
                if tag == "high":                                             # hammered by hand: shallow dents
                    q = p * 21 + Vector((seed * 3.1, seed, 0))
                    p = p - S.normal(t, j) * (0.0034 * max(0.0, noise.noise(q) - 0.10) + 0.0005 * noise.noise(q * 5))
                row.append(bm.verts.new(p))
            grid.append(row)
        for r0, r1 in zip(grid, grid[1:]):
            for x in range(nt):
                bm.faces.new((r0[x], r0[x + 1], r1[x + 1], r1[x]))
        o = RG._finish(kit, bm)
        mid = S.a.lerp(S.b, 0.5)
        if sum(p.normal.dot(p.center - mid) * p.area for p in o.data.polygons) < 0:
            o.data.flip_normals()
        s = o.modifiers.new("thick", "SOLIDIFY")
        s.thickness, s.offset = thick, -1.0
        kit.G.apply_modifiers(o)
        if tag == "high":
            b = o.modifiers.new("bevel", "BEVEL")
            b.width, b.segments, b.limit_method, b.angle_limit = 0.0009, 2, "ANGLE", math.radians(50)
            kit.G.apply_modifiers(o)
        kit.add(name, tag, o, colour, sharp=24 if tag == "low" else 40)


def bolts(kit, name, S, places):
    for i, (t, k) in enumerate(places):
        n = S.normal(t, min(int(k), len(S.phi) - 2))
        p = S.at(t, k) + n * 0.0014
        put(kit, f"{name}_{i}", "metal", lambda tag, p=p, n=n: _dome(p, n, 0.0062, 0.0042, 6 if tag == "low" else 20))


def shoulders(kit):
    """Scrap metal over each shoulder: a grey plate with a red patch, and a rusty one that rides on the upper arm."""
    for side, sx in (("l", 1), ("r", -1)):
        j, e = kit.L.h[f"upperarm_{side}"], kit.L.h[f"lowerarm_{side}"]
        base = ["shirt_low", "rag_vest_low", f"rag_armhole_{side}_low"]
        a, b = j + Vector((sx * -0.056, 0.0, 0.010)), j + Vector((sx * 0.104, 0.0, -0.040))
        top = Sheet(kit, a, b, base, [-116, -60, 0, 60, 116], 0.020, sx)
        plate(kit, f"guard_top_{side}", top, [(.26, .76), (.02, .98), (.0, 1.0), (.02, .98), (.26, .76)], "steel", 0.0030, 3 + sx)
        bolts(kit, f"guard_top_{side}_bolt", top, [(.90, .92), (.10, .92), (.90, 3.08), (.10, 3.08)])
        for q, k in (("front", 0.58), ("back", 3.42)):
            F = top.frame(.40, k, 1, 1)
            put(kit, f"guard_top_{side}_patch_{q}", "accent", lambda tag, F=F: D.slab(F, 0, 0, 0.054, 0.078, -0.001, 0.0034, r=0.002, seg=1 if tag == "low" else 3), sharp=40)
        d = (e - j).normalized()
        arm = Sheet(kit, j + d * 0.050, j + d * 0.212, base + [f"guard_top_{side}_low"], [-96, -52, 0, 54, 96], 0.020, sx, flare=0.024)
        plate(kit, f"guard_arm_{side}", arm, [(.26, .80), (.04, .97), (.0, 1.0), (.04, .95), (.26, .70)], "rust", 0.0030, 11 + sx)
        bolts(kit, f"guard_arm_{side}_bolt", arm, [(.14, 1.0), (.84, .95), (.50, .20), (.14, 3.0), (.84, 3.05), (.50, 3.80)])


# ------------------------------------------------------------------ chest
def charges(kit):
    """Three home-made breach charges behind a leather strap round the ribs, wired together."""
    z = kit.pz
    c = Vector((0, -0.035, 1.262 + z))
    for tag in ("low", "high"):
        tree = RG.torso_tree(kit, ("rag_vest_low", "rag_placket_low"))
        kit.add("kit_strap", tag, RG.strap(kit, tree, c, UP, 0.034, tag, 0.002, 0.0035, keep=0.6, segs=(36, 144)), "leather", sharp=50)
    tree = kit.multi_bvh([bpy.data.objects[n] for n in ("rag_vest_low", "rag_placket_low", "kit_strap_low")])
    tops = []
    for k, (x, dz, w, h, d, lean, col) in enumerate(((-.063, .003, .064, .128, .032, .05, "charge"), (0.0, -.003, .062, .122, .034, -.03, "charge"), (.063, .006, .064, .130, .032, .03, "charge"))):
        mid = Vector((x, -0.6, 1.306 + dz + z))
        n = Vector((x * 1.0, -1, 0.0)).normalized()
        s = UP.cross(n)
        far = 0.0
        for i in range(5):                                                    # its back rests on the highest rolls of the vest
            for q in range(7):
                o = Vector((x, 0, mid.z)) + s * ((i / 4 - .5) * w * .8) + UP * ((q / 6 - .5) * h * .9)
                hit, *_ = tree.ray_cast(o + n * 0.6, -n, 0.6)
                if hit is not None:
                    far = max(far, (hit - o).dot(n))
        F = frame(Vector((x, 0, mid.z)) + n * (far - 0.003), n, w, h, d)
        F.s, F.u = F.s * math.cos(lean) + F.u * math.sin(lean), F.u * math.cos(lean) - F.s * math.sin(lean)
        put(kit, f"kit_charge_{k}", col, lambda tag, F=F: D.padded(F, tag, r=0.007, edge=0.005, bulge=0.0016))
        T = frame(F.at(0, h * 0.20, -0.001), n, w + 0.004, 0.017, d + 0.0025)
        T.s, T.u = F.s, F.u
        put(kit, f"kit_tape_{k}", "accent", lambda tag, T=T: D.padded(T, tag, r=0.005, edge=0.003, bulge=0.0012))
        put(kit, f"kit_fuse_{k}", "gear", lambda tag, F=F: D.slab(F, -0.004, -h * 0.20, 0.027, 0.024, F.d - 0.001, F.d + 0.0075, r=0.003, seg=1 if tag == "low" else 4))
        put(kit, f"kit_light_{k}", "accent", lambda tag, F=F: _dome(F.at(0.001, -h * 0.20, F.d + 0.0075), F.n, 0.0034, 0.0020, 5 if tag == "low" else 16))
        tops.append((F.at(0, h / 2 - 0.004, d * 0.55), F.u, F.n))
    pts = []
    for (p, u, n), (q, v, m) in zip(tops, tops[1:]):                          # a wire that loops from charge to charge
        mid = (p + q) / 2 + UP * 0.034 + (n + m) * 0.003
        pts += [p, p + u * 0.020, mid, q + v * 0.020] if not pts else [p + u * 0.020, mid, q + v * 0.020]
    pts.append(tops[-1][0])
    for tag, sub, sides in (("low", 2, 4), ("high", 12, 12)):
        line = [Vector(RG._spline([tuple(p) for p in pts], k / sub)) for k in range((len(pts) - 1) * sub + 1)]
        kit.add("kit_wire", tag, kit.tube("part", line, 0.0028, sides), "wire")


# ------------------------------------------------------------------ holders
# Where a pack's back and a can's middle sit in the build pose: at, up, out. From rebel_vest's places (places.json), same body and vest.
PACKS = ((.2393, -.0153, .8832), (.2382, -.0022, .7740)), (-.0035, -.1157, .9933), (.962, -.2716, -.0283)
VEST_CANS = (((.1773, .0525, 1.1894), (.0023, .0978, .9952), (.9297, .3663, -.0381)), ((.1280, .0958, 1.1852), (.0023, .0978, .9952), (.648, .7579, -.0759)))


def _plate(F, tag, x, y, w, h, z0, z1, r=0.004):
    if tag == "high":
        return D.slab(F, x, y, w, h, z0, z1, r=r, seg=4, edge=min(0.0010, (z1 - z0) * 0.3))
    return _poly(F, [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)], z0, z1)


def _corner(x, tag):
    """The front of a corner pocket: a triangle over the corner, its long side a little hollow."""
    a, b, c = Vector((0.065, -0.0515)), Vector((0.065, -0.0135)), Vector((0.030, -0.0515))
    n = 1 if tag == "low" else 8
    cut = [b.lerp(c, k / n) + Vector((1, -1)).normalized() * (0.004 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    pts = [(x * p.x, p.y) for p in [a, *cut]]
    return pts if x > 0 else pts[::-1]


def _gusset(F, x):
    """The side of a corner pocket: high at the panel, sloping down to the front."""
    side = [(0.004, -0.0515), (0.0525, -0.0515), (0.0525, -0.0135), (0.030, 0.004), (0.004, 0.022)]
    bm = bmesh.new()
    a, b = ([bm.verts.new(F.at(x * q, y, z)) for z, y in side] for q in (0.0620, 0.0650))
    for k in range(5):
        m = (k + 1) % 5
        bm.faces.new((a[k], a[m], b[m], b[k]))
    bm.faces.new(a)
    bm.faces.new(b)
    return bm


def _wrap(F, tag, tall):
    """The thigh panel: flat where the packs lie, its two wings bent back round the leg, corners cut."""
    n = 2 if tag == "low" else 12
    cols = [(-0.088 + 0.026 * k / n, 1 - k / n) for k in range(n)] + [(-0.062, 0), (0.062, 0)] + [(0.062 + 0.026 * k / n, k / n) for k in range(1, n + 1)]
    bm = bmesh.new()
    rows = []
    for x, t in cols:
        z, half = 0.0065 - 0.026 * t * t, tall - 0.020 * t * t
        rows.append([bm.verts.new(F.at(x, y - 0.003, q)) for y, q in ((-half, z), (half, z), (half, z - 0.0035), (-half, z - 0.0035))])
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            m = (k + 1) % 4
            bm.faces.new((a[k], a[m], b[m], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    return bm


def _hoop(F, r, wall, y0, y1, z, n, floor=False):
    """An upright ring in F, with its middle z in front of F's origin."""
    bm = bmesh.new()
    P = lambda q, y: [bm.verts.new(F.at(math.sin(TAU * k / n) * q, y, z + math.cos(TAU * k / n) * q)) for k in range(n)]      # noqa: E731
    a, b, c, d = P(r + wall, y0), P(r + wall, y1), P(r, y1), P(r, y0)
    for k in range(n):
        m = (k + 1) % n
        for p, q in ((a, b), (b, c), (c, d)) + (() if floor else ((d, a),)):
            bm.faces.new((p[k], p[m], q[m], q[k]))
    if floor:
        bm.faces.new(a)
        bm.faces.new(d)
    return bm


def corners(kit, name, F):
    """Two leather pockets for the lower corners of a pack whose back lies in F."""
    for side, x in (("a", 1), ("b", -1)):                                 # a leather pocket for each lower corner of the pack
        put(kit, f"{name}_foot_{side}", "leather", lambda tag, F=F, x=x: _plate(F, tag, x * 0.0475, -0.0500, 0.035, 0.003, 0.004, 0.0525, r=0.001))
        put(kit, f"{name}_wall_{side}", "leather", lambda tag, F=F, x=x: _gusset(F, x))
        put(kit, f"{name}_corner_{side}", "gear", lambda tag, F=F, x=x: _poly(F, _corner(x, tag), 0.0505, 0.0530))


def holders(kit, cans=VEST_CANS, packs=PACKS[0], drop=0.0):
    """What stays on the clothes when a pack or a smoke can is taken (the owner, 2026-12-29). The middle of each place
    stays free, so that the item still rests on the back plate: npm run places measures there."""
    at, (up, out) = packs, PACKS[1:]
    at = [Vector(p) - Vector((0, 0, drop)) for p in at]
    lift = Vector((0, 0, kit.pz))
    legs = kit.multi_bvh([bpy.data.objects["pants_low"]], keep=lambda c: c.x > 0.02)
    n, u = Vector(out).normalized(), Vector(up).normalized()
    s = u.cross(n)
    gaps = []                                                                 # no pocket behind them here: laid on the trousers
    for p in at:
        far = []
        for x in (-0.060, -0.036, -0.012, 0.012, 0.036, 0.060):
            for y in (-0.050, -0.025, 0.0, 0.025, 0.050):
                o = Vector(p) + lift + s * x + u * y
                hit, *_ = legs.ray_cast(o + n * 0.3, -n, 0.4)
                if hit is not None:
                    far.append((hit - o).dot(n))
        gaps.append(max(far) + 0.0015)                                        # clear of the trousers when he crouches
    kit.report["pack_places_moved_in_m"] = [round(x, 4) for x in gaps]
    at = [Vector(p) + n * max(gaps) for p in at]
    both = frame((at[0] + at[-1]) / 2 + lift, Vector(out), 1, 1, 1, up=Vector(up))
    leg = kit.multi_bvh([o for o in (bpy.data.objects.get(n) for n in ("pants_low", "pocket_thigh_l_low")) if o], keep=lambda c: c.x > 0.02)
    axis = (kit.L.h["calf_l"] - kit.L.h["thigh_l"]).normalized()
    for k, p in enumerate(at):
        c = kit.L.h["thigh_l"] + axis * ((kit.L.h["thigh_l"].z - p[2] - lift.z) / -axis.z)
        for tag in ("low", "high"):
            kit.add(f"hold_pack_strap_{k}", tag, RG.strap(kit, leg, c, -axis, 0.026, tag, 0.0045, 0.003, keep=0.7, segs=(18, 96)), "leather", sharp=50)
    put(kit, "hold_pack_back", "leather", lambda tag: _wrap(both, tag, 0.053 + 0.055 * (len(at) - 1)), sharp=40)
    for k, p in enumerate(at):
        corners(kit, f"hold_pack_{k}", frame(Vector(p) + lift, Vector(out), 1, 1, 1, up=Vector(up)))
    can_holders(kit, cans)


def can_holders(kit, cans):
    lift = Vector((0, 0, kit.pz))
    for k, (p, up, out) in enumerate(cans):
        F = frame(Vector(p) + lift, Vector(out), 1, 1, 1, up=Vector(up))
        put(kit, f"hold_smoke_back_{k}", "leather", lambda tag, F=F: _plate(F, tag, 0, -0.006, 0.044, 0.128, -0.036, -0.0185, r=0.006))
        for name, y0, y1, colour, floor in (("loop", 0.019, 0.035, "gear", False), ("foot", -0.0715, -0.0565, "leather", True)):
            put(kit, f"hold_smoke_{name}_{k}", colour, lambda tag, F=F, a=y0, b=y1, f=floor: _hoop(F, 0.0285, 0.0028, a, b, 0.0045, 10 if tag == "low" else 48, f), sharp=50)


# ------------------------------------------------------------------
def assault(kit):
    charges(kit)
    shoulders(kit)
    RG.belt_pouches(kit, (("pouch_0", -40, 1.034, .088, .090, .034, "charge"), ("pouch_1", 44, 1.034, .088, .090, .034, "hide"),
                          ("pouch_2", 146, 1.024, .094, .098, .028, "charge"), ("pouch_3", -146, 1.024, .094, .098, .028, "hide")))
    holders(kit)
    helmet(kit)


# ------------------------------------------------------------------ medic
COAT_CANS = (((.1773, .0525, 1.2174), (.0023, .0978, .9952), (.9297, .3663, -.0381)), ((.1280, .0958, 1.2152), (.0023, .0978, .9952), (.648, .7579, -.0759)))   # clear of the strap


def cloth_patch(kit, name, on_, at, w, h, colour, up=UP, depth=0.0022):
    """A piece of cloth sewn on: it lies on the garment. at is a point outside of it."""
    for tag, g in (("low", 5), ("high", 10)):                                 # the plain one a little prouder: its corners must clear the coarse cloth
        o = kit.G.surface_pocket(f"{name}_{tag}", bpy.data.objects[f"{on_}_{tag}"], Vector(at), Vector(up), w, h, depth + (0.0016 if tag == "low" else 0), g, flatness=0.0)
        if tag == "high":
            kit.G.subdivide(o, 1)
            RG.crease(o, RG.ruffle(w * 500 + h * 90, (40, 40, 40), 0.0009))
        kit.add(name, tag, o, colour)


def facing(kit, name, x, z, back=False):
    """A point just outside a garment, straight in front of or behind it."""
    y = 1 if back else -1
    hit, *_ = kit.multi_bvh([bpy.data.objects[f"{name}_low"]]).ray_cast(Vector((x, y * 0.6, z)), Vector((0, -y, 0)), 0.7)
    return hit + Vector((0, y * 0.01, 0))


def laid_cross(kit, name, on_, p, n, size):
    """The white cross on green, bent to the surface it is painted on."""
    cloth_patch(kit, f"{name}_field", on_, p + n * 0.02, size, size, "field", depth=0.0016)
    F = frame(p, n, 1, 1, 1)

    def white(tag):
        bm = bmesh.new()
        D.loft(bm, F, [(IG.plus(size * 0.70, size * 0.23), z) for z in (0.0005, 0.0058)])
        if tag == "high":
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
        for v in bm.verts:
            z = (v.co - F.o).dot(F.n)
            hit, *_ = tree.ray_cast(v.co + F.n * 0.05, -F.n, 0.1)
            if hit is not None:
                v.co = hit + F.n * z
        return bm
    tree = kit.multi_bvh([bpy.data.objects[f"{on_}_low"]])
    put(kit, f"{name}_cross", "cross", white, sharp=30)


def medic_helmet(kit):
    """Dirty white, a little deeper than the Assault's, with a green cross left and behind, a patch and a dent."""
    steel_shell(kit, up=0.015, nape=0.020, dent=(-9, 1.812, 0.028, 0.0115))
    h = kit.hz
    band = lambda deg: 1.783 + h + 0.011 + 0.10 * math.cos(math.radians(deg)) * 0.135 + 0.009 * ears(deg) - 0.012 * st(110, 180, deg)     # noqa: E731
    shell = trees(kit)
    harness(kit, band, ("helmet_shell",))
    for name, deg, up_, size in (("left", 32, 0.036, 0.040), ("back", 180, 0.040, 0.048)):
        p, n = on(shell["low"], deg, band(abs(deg)) + up_)
        laid_cross(kit, f"helmet_{name}", "helmet_shell", p, n, size)
    p, n = on(shell["low"], -50, band(50) + 0.040)
    cloth_patch(kit, "helmet_patch", "helmet_shell", p + n * 0.02, 0.052, 0.040, "bag", up=(0.10, 0.10, 1))


def bandages(kit):
    """A canvas panel on the right of the chest with two rolled bandages and a green pouch."""
    z = kit.pz
    shirt = {t: bpy.data.objects[f"shirt_{t}"] for t in ("low", "high")}
    RG.coat_pockets(kit, shirt, (("chest_panel", facing(kit, "shirt", -.108, 1.304 + z), .066, .240),), "canvas", depth=0.009, flap=0.0)
    tree = kit.multi_bvh([bpy.data.objects["rag_chest_panel_low"], bpy.data.objects["shirt_low"]])

    def at(x, zz):
        hit, n, *_ = tree.ray_cast(Vector((x, -0.6, zz + z)), Vector((0, 1, 0)), 0.8)
        n = n if n.y < 0 else -n
        return hit, Vector((n.x * 0.6, n.y, 0)).normalized()
    for k, zz in enumerate((1.378, 1.322)):
        p, n = at(-.108, zz)
        for tag, seg in (("low", 10), ("high", 40)):
            prof = [(0.0240, -0.004), (0.0245, 0.032), (0.0220, 0.035), (0.0070, 0.035), (0.0050, 0.020), (0, 0.020)]
            if tag == "high":                                                 # the turns of the roll
                prof = [(0.0240, -0.004), (0.0245, 0.032)] + [q for r in (0.0225, 0.0175, 0.0125) for q in ((r, 0.0352), (r - 0.0014, 0.0352), (r - 0.0020, 0.0336), (r - 0.0044, 0.0336))] + [(0.0070, 0.0350), (0.0050, 0.020), (0, 0.020)]
            kit.add(f"kit_roll_{k}", tag, kit.lathe("part", p, n, UP, prof, seg), "white", sharp=40)
    p, n = at(-.108, 1.226)
    RG.pouch(kit, "kit_pouch", p - n * 0.002, n, 0.070, 0.092, 0.032, "green")


def strap_ends(kit, F, run, over, colour="strap", heights=(1.080, 0.995)):
    """The two ends of a bag's strap, from the body to the bag's upper corners: the strap itself dives in behind the bag."""
    z = kit.pz
    o, d = Vector(run[0]), Vector(run[1]).normalized()
    tree = kit.multi_bvh([bpy.data.objects[n] for n in over], keep=lambda c: abs(c.x) < 0.26)
    for name, sy, height in (("fore", -1, heights[0]), ("rear", 1, heights[1])):
        pts = []
        for zz in (height + 0.030, height, height - 0.028):
            y = sy * 0.13
            for _ in range(4):                                               # where the strap's plane meets the clothes
                x = o.x - ((y - o.y) * d.y + (zz - o.z) * d.z) / d.x
                hit, *_ = tree.ray_cast(Vector((x, sy * 0.6, zz + z)), Vector((0, -sy, 0)), 0.7)
                if hit is None:                                              # past the side of the body: the points above will do
                    break
                y = hit.y
            if hit is not None:
                pts.append(hit + Vector((0, sy * 0.0062, 0)))
        sx = -1 if (F.at(-1, 0) - F.at(1, 0)).y * sy > 0 else 1                 # the corner on this side
        end = [F.at(sx * (F.w / 2 + 0.0065), F.h / 2 - 0.018, F.d * 0.18), F.at(sx * (F.w / 2 + 0.0065), F.h / 2 - 0.058, F.d * 0.18)]      # outside of the lid
        put(kit, f"bag_ring_{name}", "metal" if "metal" in kit.mats else "black", lambda tag, F=F, sx=sx: D.slab(frame(F.at(sx * F.w / 2, F.h / 2 - 0.044, F.d * 0.18), F.s * sx, 1, 1, 1), 0, 0, 0.046, 0.012, 0.004, 0.0115, r=0.003, seg=1 if tag == "low" else 4))
        pts += [F.at(sx * (F.w / 2 + 0.002), F.h / 2 + 0.012, F.d * 0.16), *end]
        for tag, sub in (("low", 2), ("high", 12)):
            line = [Vector(RG._spline([tuple(p) for p in pts], k / sub)) for k in range((len(pts) - 1) * sub + 1)]
            bm, prev = bmesh.new(), None
            for k, p in enumerate(line):
                t = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
                n = Vector((0, sy, 0)).lerp(F.s * sx, k / (len(line) - 1))
                n = (n - t * n.dot(t)).normalized()
                w = t.cross(n) * 0.018
                row = [bm.verts.new(q) for q in (p - w, p + w, p + w + n * 0.0026, p - w + n * 0.0026)]
                if prev:
                    for i in range(4):
                        bm.faces.new((prev[i], prev[(i + 1) % 4], row[(i + 1) % 4], row[i]))
                else:
                    bm.faces.new(row)
                prev = row
            bm.faces.new(prev[::-1])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            kit.add(f"bag_end_{name}", tag, kit.from_bmesh("part", bm), colour, sharp=50)
    for tag in ("low", "high"):                                               # the rest of the loop would show behind the ends
        o = bpy.data.objects[f"bag_strap_{tag}"]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda c: c.z < heights[c.y > -0.02] + z)(f.calc_center_median())], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(o.data)
        bm.free()


def over_strap(kit):
    """The collar gives way where the strap runs under it."""
    for tag in ("low", "high"):
        tree = kit.multi_bvh([bpy.data.objects["bag_strap_low"]])
        o = bpy.data.objects[f"rag_collar_{tag}"]
        for v in o.data.vertices:
            loc, n, _, d = tree.find_nearest(v.co)
            if loc is None or d > 0.026 or v.co.z < loc.z - 0.030:
                continue
            out = Vector((v.co.x, v.co.y + 0.04, 0)).normalized() + UP * 0.6
            v.co += out.normalized() * 0.013 * st(0.026, 0.008, d)


def undershirt(kit):
    """The collar of the grey shirt, close round the neck: it covers the edge where the skin ends."""
    z = kit.pz
    neck = kit.multi_bvh([bpy.data.objects["body_baked"]], keep=lambda c: abs(c.x) < 0.17)
    for tag, n, m in (("low", 26, 3), ("high", 104, 12)):
        bm, rows = bmesh.new(), []
        for j in range(m + 1):
            t, row = j / m, []
            for i in range(n):
                a = TAU * i / n
                d = Vector((math.sin(a), -math.cos(a), 0))
                c = Vector((0, -0.045, 1.622 + z - 0.072 * t - 0.050 * max(0.0, math.cos(a)) ** 2))
                hit, *_ = neck.ray_cast(c + d * 0.3, -d, 0.3)
                r = min((hit - c).length, 0.112) if hit is not None else 0.075
                row.append([c, d, r])
            for _ in range(n // 8):
                row = [[c, d, max(r, (row[i - 1][2] + row[(i + 1) % n][2]) / 2)] for i, (c, d, r) in enumerate(row)]
            rows.append([bm.verts.new(c + d * (r + 0.0065 + 0.004 * t)) for c, d, r in row])
        for u, v in zip(rows, rows[1:]):
            for i in range(n):
                bm.faces.new((u[i], u[(i + 1) % n], v[(i + 1) % n], v[i]))
        o = RG._finish(kit, bm)
        if tag == "high":
            RG.crease(o, RG.ruffle(17.0, (40, 40, 12), 0.0008))
        kit.add("rag_collar_shirt", tag, o, "under", thick=0.004)


def medic(kit):
    z = kit.pz
    bandages(kit)
    RG.grenade_cups(kit, "shirt")
    for t, y, x, zz, w, h, colour in (("0", False, .112, 1.285, .094, .088, "green"), ("1", True, -.078, 1.255, .112, .100, "green")):
        cloth_patch(kit, f"rag_chest_patch_{t}", "shirt", facing(kit, "shirt", x, zz + z, y), w, h, colour)
    a, b = kit.L.h["upperarm_l"], kit.L.h["lowerarm_l"]
    arm = (b - a).normalized()
    out = (Vector((1, -0.35, 0.3)) - arm * arm.dot(Vector((1, -0.35, 0.3)))).normalized()
    cloth_patch(kit, "rag_sleeve_l", "shirt", a.lerp(b, 0.62) + out * 0.2, .080, .082, "hide", up=-arm)
    cloth_patch(kit, "rag_hem_patch", "rag_hem", facing(kit, "rag_hem", -.090, 0.915 + z), .080, .072, "accent")
    run = (0, -0.03, 1.3155), (1.0, 0.254, 0.596)                             # to the bag in front, steeper behind, so that it passes the smoke cans; under the collar
    F = IG.medic_bag(kit, names=("shirt_{}", "pants_low", "rag_hem_low", "rag_chest_panel_low", "rag_placket_low", "belt_low"), under=("belt_low", "pants_low", "rag_hem_low"),
                 run=run, reach=0.27)
    strap_ends(kit, F, run, ("shirt_low", "belt_low", "rag_hem_low"))
    over_strap(kit)
    undershirt(kit)
    holders(kit, cans=COAT_CANS, drop=0.150)                                  # both packs on the thigh below the coat
    RG.belt_pouches(kit, (("pouch_0", -38, 1.034, .084, .088, .034, "hide"), ("pouch_1", -146, 1.030, .080, .092, .030, "green")))
    medic_helmet(kit)


# ------------------------------------------------------------------ shared by both sides' Engineers
def goggles(kit, height, colours=("black", "glass", "strap"), over=("helmet_shell",), size=(0.066, 0.042)):
    """Work goggles pushed up on the helmet: two framed lenses, a bridge and a band round the shell at height(degrees)."""
    rim, lens, band = colours
    for tag, n in (("low", 40), ("high", 144)):
        tree = kit.multi_bvh([bpy.data.objects[f"{x}_low"] for x in over] + [bpy.data.objects[f"helmet_shell_{tag}"]])
        kit.add("helmet_goggle_band", tag, round_shell(kit, tree, height, 0.022, tag, 0.0006, 0.0020, n, lean=0.045), band, sharp=50)
    tree = kit.multi_bvh([bpy.data.objects["helmet_goggle_band_low"]])
    for s, deg in (("l", 19), ("r", -19)):
        p, n = on(tree, deg, height(0))
        F = frame(p - n * 0.002, Vector((n.x, n.y, n.z + 0.05)), size[0], size[1], 0.020)
        put(kit, f"helmet_goggle_{s}", rim, lambda tag, F=F: D.padded(F, tag, r=0.015, edge=0.005, bulge=0.0))
        put(kit, f"helmet_goggle_lens_{s}", lens, lambda tag, F=F: D.slab(F, 0, 0, size[0] - 0.014, size[1] - 0.013, F.d - 0.003, F.d + 0.0022, r=0.011, seg=1 if tag == "low" else 7))
    p, n = on(tree, 0, height(0))
    B = frame(p - n * 0.001, n, 0.022, 0.014, 0.013)
    put(kit, "helmet_goggle_bridge", rim, lambda tag: D.padded(B, tag, r=0.004, edge=0.003, bulge=0.0))


def muffs(kit, y, z, x, colours, hang):
    """Ear muffs outside of the helmet: pad, cup, a mark, and an arm up to hang(side)."""
    pad_, cup_, mark, arm = colours
    for s, sx in (("l", 1), ("r", -1)):
        p = Vector((sx * x, y, z))
        n = Vector((sx, -0.10, -0.06)).normalized()
        for tag, seg in (("low", 12), ("high", 48)):
            pad = [(0.020, -0.018), (0.036, -0.018), (0.041, -0.009), (0.041, 0.004), (0.037, 0.006)]
            cup = [(0.037, 0.006), (0.039, 0.012), (0.037, 0.026), (0.026, 0.032), (0, 0.033)]
            if tag == "high":
                cup = [(0.0370, 0.006), (0.0388, 0.009), (0.0392, 0.018), (0.0376, 0.0255), (0.0325, 0.0300), (0.0305, 0.0296), (0.0295, 0.0310), (0.0200, 0.0328), (0, 0.0334)]
            kit.add(f"helmet_pad_{s}", tag, kit.lathe("part", p, n, UP, pad, seg, 1.12), pad_, sharp=50)
            kit.add(f"helmet_cup_{s}", tag, kit.lathe("part", p, n, UP, cup, seg, 1.12), cup_, sharp=50)
        F = frame(p + n * 0.0325, n, 1, 1, 1)
        put(kit, f"helmet_cup_mark_{s}", mark, lambda tag, F=F: D.slab(F, 0, 0, 0.008, 0.030, -0.002, 0.0030, r=0.002, seg=1 if tag == "low" else 3))
        a, b = hang(sx) + Vector((sx * 0.004, 0, 0)), p + n * 0.022 + UP * 0.034
        put(kit, f"helmet_arm_{s}", arm, lambda tag, a=a, b=b, sx=sx: D.tube_bm([a + UP * 0.012, a - UP * 0.004, (a + b) / 2 + Vector((sx * 0.007, 0, 0)), b], 0.0046, 5 if tag == "low" else 12, hint=Vector((0, 1, 0))))


TOOL_ANGLE, TOOL_BACK = 105.0, 0.055                # degrees from the front to the left, and how far back along the hip: behind the arm that hangs down (measured in all clips)


def tool_bag(kit, colour, strap, dark, metal, under, z0=0.905):
    """A low, wide tool bag with two handles on the left hip: open on top, a hammer and pliers looking out. No wrench."""
    z = kit.pz
    a = math.radians(TOOL_ANGLE)
    n = Vector((math.sin(a), -math.cos(a), 0))
    s = UP.cross(n)
    w, h, d = 0.250, 0.122, 0.140
    tree = kit.multi_bvh([bpy.data.objects[x] for x in under], keep=lambda c: abs(c.x) < 0.27)
    mid, back = Vector((0, kit.hips_y, z0 + z)) + s * TOOL_BACK, 0.0
    for i in range(7):
        for j in range(5):
            q = mid + s * ((i / 6 - .5) * w * .8) + UP * ((j / 4 - .5) * h * .9)
            hit, *_ = tree.ray_cast(q + n * 0.5, -n, 0.5)
            if hit is not None:
                back = max(back, (hit - q).dot(n))
    F = frame(mid + n * (back + 0.015), n, w, h, d)                         # flat along the hip like the medics' bags, a little out: seen beside him from in front
    put(kit, "bag_body", colour, lambda tag: D.padded(F, tag, r=0.034, edge=0.026, bulge=0.004, belly=0.004), 50)
    put(kit, "bag_mouth", dark, lambda tag: D.slab(frame(F.at(0, h / 2 - 0.001, d * 0.5), UP, 1, 1, 1, up=n), 0, 0, w - 0.070, d - 0.052, -0.004, 0.0035, r=0.018, seg=1 if tag == "low" else 6))
    for k, x in enumerate((-0.086, 0.086)):                                   # straps right round it, with buckles in front
        put(kit, f"bag_tape_{k}", strap, lambda tag, x=x: D.slab(F, x, 0, 0.026, h + 0.007, 0.010, d + 0.0065, r=0.012, seg=2 if tag == "low" else 6))
        put(kit, f"bag_buckle_{k}", metal, lambda tag, x=x: D.slab(F, x, 0.006, 0.032, 0.024, d + 0.004, d + 0.0105, r=0.004, seg=1 if tag == "low" else 5))
    for k, zz in enumerate((d * 0.24, d * 0.80)):                             # two handles that stand up
        pts = [F.at(-0.086, h / 2 - 0.010, zz), F.at(-0.080, h / 2 + 0.030, zz), F.at(-0.050, h / 2 + 0.058, d * 0.5 + (zz - d * 0.5) * 0.45), F.at(0.050, h / 2 + 0.058, d * 0.5 + (zz - d * 0.5) * 0.45),
               F.at(0.080, h / 2 + 0.030, zz), F.at(0.086, h / 2 - 0.010, zz)]
        for tag, sub, sides in (("low", 2, 5), ("high", 10, 14)):
            line = [Vector(RG._spline([tuple(p) for p in pts], j / sub)) for j in range((len(pts) - 1) * sub + 1)]
            kit.add(f"bag_handle_{k}", tag, kit.from_bmesh("part", D.tube_bm(line, 0.0088, sides, hint=n)), strap, sharp=60)
    H = [F.at(0.036, h / 2 - 0.030, d * 0.50), F.at(0.072, h / 2 + 0.078, d * 0.58)]          # hammer: shaft and head
    put(kit, "bag_hammer", strap, lambda tag: D.tube_bm(H, 0.0075, 5 if tag == "low" else 14, hint=n))
    t = (H[1] - H[0]).normalized()
    G = frame(H[1] - n * 0.013, n, 0.092, 0.029, 0.027, up=t)
    put(kit, "bag_hammer_head", metal, lambda tag: D.padded(G, tag, r=0.006, edge=0.004, bulge=0.0))
    for k, (x, dx) in enumerate(((-0.046, -0.012), (-0.030, 0.012))):         # the grips of a pair of pliers
        put(kit, f"bag_pliers_{k}", "accent" if "accent" in kit.mats else "marker", lambda tag, x=x, dx=dx: D.tube_bm([F.at(x, h / 2 - 0.02, d * 0.46), F.at(x - 0.008 + dx * 1.1, h / 2 + 0.034, d * 0.42), F.at(x - 0.020 + dx * 1.5, h / 2 + 0.090, d * 0.36)], 0.0075, 5 if tag == "low" else 12, hint=n))
    belt = kit.multi_bvh([kit.belt])
    for k, x in enumerate((-0.066, 0.066)):                                   # hung from the belt, wide: they close the gap between belt and bag from the side
        c = F.at(x, h / 2 - 0.030, 0.0)
        hit, face, *_ = belt.find_nearest(Vector((c.x * 0.96, c.y, 1.030 + z)))
        side = Vector((face.x, face.y, 0)).normalized()
        top = hit + (side if side.dot(n) > 0 else -side) * 0.004
        top.z = 1.046 + z
        put(kit, f"bag_loop_{k}", strap, lambda tag, a=top, b=c + n * 0.004: D.tube_bm([a, a - UP * 0.034, b.lerp(a, 0.25), b], 0.031, 6 if tag == "low" else 12, flat=0.11, hint=n))
    return F


def cap_peak(kit, colour):
    """A short peak on the brow of a steel_shell."""
    h = kit.hz
    shell = trees(kit)
    for tag, k in (("low", 12), ("high", 64)):
        bm, rows, rim = bmesh.new(), [], []
        for i in range(k + 1):
            deg = -56 + 112 * i / k
            d = Vector((math.sin(math.radians(deg)), -math.cos(math.radians(deg)), 0))
            zz = 1.84 + h                                                     # down to the rim, wherever it is on this side
            while zz > 1.72 + h and shell["low"].ray_cast(Vector((0, CENTRE, zz - 0.002)) + d * 0.3, -d, 0.25)[0] is not None:
                zz -= 0.002
            rim.append(zz)
        for _ in range(k // 4):                                               # an even line
            rim = [rim[0]] + [(a + 2 * b + c) / 4 for a, b, c in zip(rim, rim[1:], rim[2:])] + [rim[-1]]
        for i in range(k + 1):
            deg = -56 + 112 * i / k
            d = Vector((math.sin(math.radians(deg)), -math.cos(math.radians(deg)), 0))
            p, n = on(shell["low"], deg, rim[i] + 0.008)
            p.z = rim[i] + 0.006
            w = math.cos(math.radians(deg) * 90 / 56) ** 0.7 if abs(deg) < 56 else 0.0
            rows.append([bm.verts.new(p + d * (x * w + y) + UP * u * (0.15 + 0.85 * w)) for x, y, u in ((0, -0.004, 0.010), (0.016, 0.001, 0.005), (0.032, 0.001, -0.006), (0.033, 0.001, -0.0115), (0.016, 0.0, -0.003), (0, -0.004, -0.004))])
        for u, v in zip(rows, rows[1:]):
            for j in range(6):
                bm.faces.new((u[j], u[(j + 1) % 6], v[(j + 1) % 6], v[j]))
        kit.add("helmet_peak", tag, RG._finish(kit, bm), colour, sharp=50)


def waistcoat(kit, colour, top=1.560, low=1.100):
    """Open leather waistcoat: the shirt's own shell cut at the arms and in front, so that it lies on the coat and runs in under the collar."""
    G, z = kit.G, kit.pz
    collar = kit.multi_bvh([bpy.data.objects["rag_collar_low"]])
    coat = kit.multi_bvh([bpy.data.objects["shirt_low"], bpy.data.objects["shirt_high"]], keep=lambda c: abs(c.x) < 0.24)
    cuts = [(Vector((sx * 0.176, 0, 1.50 + z)), Vector((sx, 0, 0.20))) for sx in (1, -1)] + [(Vector((0, 0, top + z)), UP), (Vector((0, 0, low + z)), -UP)]
    for tag, lv in (("low", 1), ("high", 3)):
        o = G.duplicate(bpy.data.objects["shirt_shell"], "part")
        G.subdivide(o, lv)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for co, no in cuts:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
        for sx in (1, -1):                                                    # the open front: straight over the belly, wider towards the collar
            for no in (Vector((-sx, 0, 0)), Vector((-sx, 0, 0.34)).normalized()):
                half = [f for f in bm.faces if f.calc_center_median().y < -0.03 and f.calc_center_median().x * sx > -0.02]
                edge = Vector((sx * 0.036, 0, 1.330 + z))
                bmesh.ops.bisect_plane(bm, geom=list({x for f in half for x in (*f.verts, *f.edges)}) + half, plane_co=edge, plane_no=no)
        gone = []
        for f in bm.faces:
            c = f.calc_center_median()
            if c.y < -0.03 and abs(c.x) < 0.036 + 0.34 * max(0.0, c.z - 1.330 - z):
                gone.append(f)
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.normal_update()
        nn = {v: v.normal.copy() for v in bm.verts}
        lifts = {}
        for v in bm.verts:                                                    # over every fold of the coat
            p, n = v.co, nn[v]
            hit, *_ = coat.ray_cast(p + n * 0.07, -n, 0.07)
            far = 0.013 if abs(p.x) > 0.135 and p.z > 1.24 + z else 0.034       # under the arm the ray meets the sleeve
            lifts[v] = min(far, max(0.0, (hit - p).dot(n))) if hit is not None else 0.0
        for _ in range(3 * lv):                                                # a fold lifts what lies round it, stiff leather bridges
            lifts = {v: max([x] + [lifts[e.other_vert(v)] - 0.10 * e.calc_length() for e in v.link_edges]) for v, x in lifts.items()}
        for _ in range(2 * lv):
            lifts = {v: max(x, sum(lifts[e.other_vert(v)] for e in v.link_edges) / len(v.link_edges)) for v, x in lifts.items()}
        for v in bm.verts:
            p, n = v.co.copy(), nn[v]
            lift = max(0.0105, lifts[v] + 0.0075) + 0.0012 * noise.noise(p * 8)
            hit, *_ = collar.ray_cast(p + n * 0.0005, n, 0.05)
            if hit is not None:                                               # never out through the collar over it
                lift = min(lift, max(0.0035, (hit - p).length - 0.003))
            v.co = p + n * lift
            v.co.y = min(v.co.y, RG.BACK_Y)
            if p.z < low + z + 0.004:                                          # an even hem
                v.co.z = low + z
        bm.to_mesh(o.data)
        bm.free()
        if tag == "low":
            kit.decimate(o, 1900)
        else:
            RG.crease(o, RG.ruffle(23.0, (14, 14, 9), 0.0014))
            for v in o.data.vertices:
                if v.co.z < low + z + 0.006:
                    v.co.z = low + z
        kit.add("rag_chest_waist", tag, o, colour, thick=0.007)
    RG.prune(bpy.data.objects["shirt_low"], lambda p: p.y > 0.04 and abs(p.x) < 0.158 and 1.24 + z < p.z < 1.468 + z or abs(p.x) < (0.140 if p.z > 1.24 + z else 0.185) and 1.118 + z < p.z < 1.440 + z and (p.y > 0.0 or abs(p.x) > 0.075 + 0.34 * max(0.0, p.z - 1.330 - z)))


def engineer(kit):
    """Black helmet with a short peak and goggles, leather waistcoat, tool belt with a red cloth, low tool bag. No wrench."""
    z, h = kit.pz, kit.hz
    shirt = {t: bpy.data.objects[f"shirt_{t}"] for t in ("low", "high")}
    RG.grenade_cups(kit, "shirt")
    waistcoat(kit, "hide")
    undershirt(kit)
    cloth_patch(kit, "rag_chest_patch", "rag_chest_waist", facing(kit, "rag_chest_waist", .078, 1.385 + z, True), .070, .060, "jacket", up=Vector((0.14, 0, 1)).normalized())
    fronts = kit.multi_bvh([bpy.data.objects[n] for n in ("rag_chest_waist_low",)])

    def at(x, zz):
        hit, n, *_ = fronts.ray_cast(Vector((x, -0.6, zz + z)), Vector((0, 1, 0)), 0.8)
        n = n if n.y < 0 else -n
        return hit, Vector((n.x * 0.7, n.y, 0)).normalized()
    p, n = at(-.092, 1.200)
    RG.pouch(kit, "kit_pouch_0", p - n * 0.002, n, 0.096, 0.112, 0.032, "leather")
    p, n = at(.092, 1.203)
    RG.pouch(kit, "kit_pouch_1", p - n * 0.002, n, 0.090, 0.100, 0.029, "canvas")
    p, n = at(.092, 1.356)
    S = frame(p, n, 0.060, 0.034, 0.010)                                      # loops with pencils and a small screwdriver
    put(kit, "kit_loops", "leather", lambda tag: D.slab(S, 0, 0, 0.064, 0.030, -0.001, 0.0110, r=0.003, seg=1 if tag == "low" else 4))
    for k, (x, l, colour) in enumerate(((-0.020, 0.040, "accent"), (0.0, 0.034, "white"), (0.020, 0.046, "metal"))):
        put(kit, f"kit_pencil_{k}", colour, lambda tag, x=x, l=l: D.tube_bm([S.at(x, -0.030, 0.0070), S.at(x, l, 0.0070)], 0.0050, 5 if tag == "low" else 12, hint=S.n))
    RG.belt_pouches(kit, (("pouch_0", -36, 1.034, .086, .088, .034, "canvas"), ("pouch_1", -146, 1.030, .084, .092, .030, "hide")))
    under = ("belt_low", "pants_low", "rag_hem_low")
    tool_bag(kit, "hide", "strap", "black", "metal", under)
    tree = kit.multi_bvh([bpy.data.objects[x] for x in under], keep=lambda c: abs(c.x) < 0.22)
    for tag, nx, ny in (("low", 4, 10), ("high", 16, 34)):                     # a red cloth tucked behind the belt in front
        bm, rows = bmesh.new(), []
        for j in range(ny + 1):
            t, row = j / ny, []
            for i in range(nx + 1):
                u = i / nx - 0.5
                x = 0.078 + u * (0.044 + 0.040 * t)
                zz = 1.050 - 0.165 * t - 0.022 * t * math.sin(u * 7.0 + 0.6)
                hit, *_ = tree.ray_cast(Vector((x, -0.6, zz + z)), Vector((0, 1, 0)), 0.8)
                y = hit.y if hit is not None else -0.15
                row.append(bm.verts.new(Vector((x, y - 0.027 - 0.0095 * math.sin(u * 11 + 1.2) * (0.35 + 0.65 * t) - 0.006 * t, zz + z))))
            rows.append(row)
        for u, v in zip(rows, rows[1:]):
            for i in range(nx):
                bm.faces.new((u[i], u[i + 1], v[i + 1], v[i]))
        kit.add("pouch_cloth", tag, RG._finish(kit, bm), "accent", thick=0.0035)
    steel_shell(kit, up=0.014, nape=0.006, wide=0.985)
    band = lambda deg: 1.783 + h + 0.012 + 0.10 * math.cos(math.radians(deg)) * 0.135 + 0.020 * ears(deg) - 0.006 * st(110, 180, deg)     # noqa: E731
    cap_peak(kit, "helmet")
    harness(kit, band, ("helmet_shell",))
    goggles(kit, lambda deg: band(deg) + 0.031 - 0.008 * abs(math.sin(math.radians(deg))), colours=("strap", "lens", "canvas"), over=("helmet_shell",), size=(0.082, 0.053))
    holders(kit, cans=tuple((tuple(a + 0.0125 * b for a, b in zip(p, out)), up, out) for p, up, out in COAT_CANS), drop=0.120)      # outside of the leather


# ------------------------------------------------------------------ Support
def support_helmet(kit):
    """Heavy and wide, deep over the ears, with muffs outside of it, a riveted brow plate and a quilted guard over the nape."""
    h = kit.hz
    steel_shell(kit, up=0.004, nape=0.016, wide=1.09)
    band = lambda deg: 1.783 + h + 0.014 + 0.10 * math.cos(math.radians(deg)) * 0.135 - 0.010 * st(110, 180, deg)     # noqa: E731
    shell = trees(kit)
    harness(kit, band, ("helmet_shell",))
    B = kit.multi_bvh([bpy.data.objects["helmet_band_low"]])
    p, n = on(B, 0, band(0))
    M = frame(p - n * 0.002, n, 0.060, 0.036, 0.0075)
    put(kit, "helmet_plate", "metal", lambda tag: D.padded(M, tag, r=0.004, edge=0.002, bulge=0.0))
    for k, x in enumerate((-0.022, 0.022)):
        put(kit, f"helmet_plate_bolt_{k}", "steel", lambda tag, x=x: _dome(M.at(x, 0, M.d + 0.0003), M.n, 0.0045, 0.0028, 6 if tag == "low" else 20))
    for k, deg in enumerate((-46, 46, -128, 128)):
        p, n = on(shell["low"], deg, band(abs(deg)) + 0.034)
        put(kit, f"helmet_rivet_{k}", "metal", lambda tag, p=p, n=n: _dome(p, n, 0.0055, 0.0032, 6 if tag == "low" else 20))
    muffs(kit, -0.060, 1.716 + h, 0.112, ("leather", "black", "accent", "metal"), lambda sx: on(B, sx * 88, band(88))[0])
    for j in range(3):                                                        # three rolls of padded cloth, the lower under the upper
        z0, z1 = 1.764 + h - 0.031 * j, 1.764 + h - 0.031 * j - 0.044
        for tag, k, sub in (("low", 12, 2), ("high", 60, 10)):
            bm, grid = bmesh.new(), []
            for q in range(sub + 1):
                t = q / sub
                row = []
                for i in range(k + 1):
                    a = math.radians(97 + 166 * i / k)
                    end = min(1.0, min(i, k - i) / k * 9)
                    r = 1.0 + 0.115 * j + 0.05 * t + 0.045 * math.sin(math.pi * t) * end
                    row.append(bm.verts.new(Vector((math.sin(a) * 0.112 * r, CENTRE - math.cos(a) * 0.128 * r, z0 + (z1 - z0) * t - 0.012 * (1 - math.cos(a)) / 2))))
                grid.append(row)
            for u, v in zip(grid, grid[1:]):
                for i in range(k):
                    bm.faces.new((u[i], u[i + 1], v[i + 1], v[i]))
            o = RG._finish(kit, bm)
            if tag == "high":
                RG.crease(o, RG.ruffle(31.0 + j, (34, 34, 60), 0.0012))
            kit.add(f"helmet_guard_{j}", tag, o, "jacket", thick=0.009)


def chest_line(kit, over, a, b, steps, lift):
    """Points on the front of the clothes from a to b (x, z), for a belt that lies on them."""
    tree = kit.multi_bvh([bpy.data.objects[n] for n in over], keep=lambda c: abs(c.x) < 0.22)
    out = []
    for i in range(steps + 1):
        x, z = a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps + kit.pz
        hit, *_ = tree.ray_cast(Vector((x, -0.6, z)), Vector((0, 1, 0)), 0.9)
        if hit is not None:
            out.append(hit + Vector((0, -lift, 0)))
    for _ in range(3):                                                        # taut between the high points
        for i in range(1, len(out) - 1):
            out[i].y = min(out[i].y, (out[i - 1].y + out[i + 1].y) / 2)
    return out


def support(kit):
    """The widest: thick collar, leather over chest and back, a belt of rounds across it, a heavy green bag on the left hip."""
    import iron_class as IC
    z = kit.pz
    shirt = {t: bpy.data.objects[f"shirt_{t}"] for t in ("low", "high")}
    RG.grenade_cups(kit, "shirt")
    RG.coat_pockets(kit, shirt, (("chest_apron", facing(kit, "shirt", 0.0, 1.303 + z), .290, .270),), "hide", depth=0.018, flap=0.0, grid=(10, 16))
    RG.coat_pockets(kit, shirt, (("chest_back", facing(kit, "shirt", 0.0, 1.318 + z, True), .290, .290),), "hide", depth=0.014, flap=0.0, grid=(9, 16))
    IC.collar(kit, "jacket", [(1.478, -.036, .188, .166, .144), (1.535, -.040, .213, .190, .170), (1.594, -.045, .204, .186, .172), (1.632, -.047, .170, .163, .150), (1.620, -.047, .139, .140, .124), (1.552, -.043, .138, .129, .113)], 0.055, low_front=0.046, name="rag_collar", soft=True)
    undershirt(kit)
    over = ("shirt_low", "rag_chest_apron_low", "rag_placket_low")
    base = kit.multi_bvh([bpy.data.objects[n] for n in over])
    for k, x in enumerate((-.096, -.033, .030)):                              # three pouches that do not quite match
        hit, n, *_ = base.ray_cast(Vector((x, -0.6, 1.205 + z)), Vector((0, 1, 0)), 0.8)
        n = n if n.y < 0 else -n
        RG.pouch(kit, f"kit_pouch_{k}", hit - n * 0.002, Vector((n.x, n.y, 0)).normalized(), 0.060, 0.096 + 0.006 * (k % 2), 0.036, ("green", "canvas", "green")[k])
    for tag, on_, at, w, hh, colour in (("sleeve_l", "shirt", None, .080, .082, "accent"),):
        if at is None:
            a, b = kit.L.h["upperarm_l"], kit.L.h["lowerarm_l"]
            arm = (b - a).normalized()
            out = (Vector((1, -0.35, 0.3)) - arm * arm.dot(Vector((1, -0.35, 0.3)))).normalized()
            cloth_patch(kit, f"rag_{tag}", on_, a.lerp(b, 0.45) + out * 0.2, w, hh, colour, up=-arm, depth=0.0055)
        else:
            cloth_patch(kit, f"rag_{tag}", on_, at, w, hh, colour)
    run = (0, -0.03, 1.3155), (1.0, 0.254, 0.596)
    F = IC.side_bag(kit, "green", "strap", "black", "brass", "metal", ("shirt_{}", "pants_low", "rag_hem_low", "rag_chest_apron_low", "rag_chest_back_low", "rag_placket_low", "belt_low"),
                    ("belt_low", "pants_low", "rag_hem_low"), run, 0.27, tail=0.075, turn=0.42)
    strap_ends(kit, F, run, ("shirt_low", "belt_low", "rag_hem_low"))
    line = chest_line(kit, over + ("bag_strap_low",), (-.140, 1.500), (.150, 1.052), 11, 0.0085)       # over the strap, from the right shoulder to the left side
    IC.ammo_belt(kit, "kit_belt", (line, lambda p: Vector((p.x * 1.5, -1, 0.1)).normalized()), "brass", "metal", pitch=0.0160)
    holders(kit, cans=COAT_CANS, drop=0.150)
    RG.belt_pouches(kit, (("pouch_0", -40, 1.034, .084, .088, .034, "canvas"), ("pouch_1", -146, 1.030, .080, .092, .030, "hide")))
    support_helmet(kit)


def build(kit, name):
    {"assault": lambda: assault(kit), "medic": lambda: medic(kit), "support": lambda: support(kit), "engineer": lambda: engineer(kit)}[name]()
