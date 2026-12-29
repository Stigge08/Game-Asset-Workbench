"""What each rebel class wears over the outfits of rebel_gear.py (rebel_gear.build() calls build()).

outfit.class picks the kit: "assault" (steel helmet with a red stripe, a pack of cigarettes under its band, scrap-metal
shoulders, breach charges on the chest, slim back). Approved by the owner as a drawing (docs/class-looks, 2026-12-29).
The brand on the cigarettes is invented. Faces are bare: no scarf.

Names decide the skinning in stage 07: helmet_* goes with the head, guard_top_* with the shoulder, guard_arm_* with the
upper arm, kit_* with the chest, pouch_* with the pelvis, hold_pack_* with the left thigh, hold_smoke_* with spine_03. Nothing hangs on the back: weapons are carried there.
"""
import math

import bmesh
import bpy
from mathutils import Vector, noise

import gear_detail as D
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


def steel_shell(kit, up=0.026, nape=0.012):
    """A close steel shell with the profile of a modern helmet (the owner, 2026-12-29: slimmer and more tactical, not a
    round bowl): flat over the crown, a straight brow, cut up over the ears, lower at the nape."""
    h = kit.hz
    R = [(1.748 + h, CENTRE, .1000, .1400, .1270), (1.7515 + h, CENTRE, .1015, .1415, .1290), (1.768 + h, CENTRE, .1025, .1415, .1310), (1.796 + h, CENTRE, .1005, .1370, .1290),
         (1.826 + h, CENTRE, .0925, .1240, .1180), (1.850 + h, CENTRE, .0760, .1010, .0970), (1.866 + h, CENTRE, .0500, .0670, .0640), (1.872 + h, CENTRE, .0170, .0230, .0220)]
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
            p.z += 0.012 - 0.10 * (p.y - CENTRE)                              # clear of the eyes, tipped back a little
            c = Vector((0, CENTRE, 1.75 + h))
            d = (p - c).normalized()
            hit, *_ = head.ray_cast(c + d * 0.3, -d, 0.3)
            if hit is not None and (p - c).length < (hit - c).length + 0.011:  # room for the shell and its lining
                near += 1
                p += d * ((hit - c).length + 0.011 - (p - c).length)
        kit.report[f"helmet_pushed_off_the_head_{tag}"] = near
        kit.add("helmet_shell", tag, o, "helmet", thick=0.006)


def round_shell(kit, tree, height, width, tag, lift, thick, n):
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
            r.append([c, d, max(far[0], max(far[1:]) - 0.0012) or 0.14])
        for _ in range(max(1, n // 48)):                                      # as wide as a corner of the pack under it
            r = [[c, d, max(r[k - 1][2], x, r[(k + 1) % n][2])] for k, (c, d, x) in enumerate(r)]
        for _ in range(n // 6):
            for k in range(n):
                x, y = r[k - 1][2], r[(k + 1) % n][2]
                r[k][2] = max(r[k][2], 2 * x * y * math.cos(TAU / n) / (x + y))      # straight between its neighbours
        rows.append(r)
    for lo, hi in zip(*rows):                                                 # stands upright, also where only one edge has the pack under it
        lo[2], hi[2] = max(lo[2], hi[2] - 0.0025), max(hi[2], lo[2] - 0.006)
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


def helmet(kit):
    steel_shell(kit)
    h = kit.hz
    shell = {t: kit.multi_bvh([bpy.data.objects[f"helmet_shell_{t}"]]) for t in ("low", "high")}
    band = lambda deg: 1.783 + h + 0.012 + 0.10 * math.cos(math.radians(deg)) * 0.135 + 0.017 * ears(deg) - 0.010 * st(110, 180, deg)     # noqa: E731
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
    for tag, n in (("low", 48), ("high", 144)):
        over = kit.multi_bvh([bpy.data.objects[f"{x}_low"] for x in ("helmet_shell", "helmet_stripe", "helmet_pack")] + [bpy.data.objects[f"helmet_shell_{tag}"]])
        kit.add("helmet_band", tag, round_shell(kit, over, band, 0.019, tag, 0.0010, 0.0030, n), "leather", sharp=50)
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
    face = kit.multi_bvh([bpy.data.objects["body_baked"]])
    half = [(-6, 1.792, .083), (-9, 1.755, .077), (-13, 1.715, 0), (-22, 1.680, .080), (-42, 1.645, 0), (-66, 1.619, 0)]
    path = half + [(-90, 1.612, 0)] + [(-180 - a, zz, m) for a, zz, m in reversed(half)]
    for tag, s in (("low", 2), ("high", 12)):
        kit.add("helmet_strap_chin", tag, RG.strap_on(kit, face, [(a, zz + h, least) for a, zz, least in path], 0.015, s, floor=0.0), "leather", sharp=50)
        for side, m in (("l", lambda a: a), ("r", lambda a: -180 - a)):      # a second strap from behind the ear meets it below the ear
            kit.add(f"helmet_strap_rear_{side}", tag, RG.strap_on(kit, face, [(m(52), 1.790 + h, 0), (m(26), 1.708 + h, 0), (m(-4), 1.668 + h, 0), (m(-30), 1.664 + h, 0)], 0.013, s, floor=0.0), "leather", sharp=50)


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
CANS = (((.1773, .0525, 1.1894), (.0023, .0978, .9952), (.9297, .3663, -.0381)), ((.1280, .0958, 1.1852), (.0023, .0978, .9952), (.648, .7579, -.0759)))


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


def _wrap(F, tag):
    """The thigh panel: flat where the packs lie, its two wings bent back round the leg, corners cut."""
    n = 2 if tag == "low" else 12
    cols = [(-0.088 + 0.026 * k / n, 1 - k / n) for k in range(n)] + [(-0.062, 0), (0.062, 0)] + [(0.062 + 0.026 * k / n, k / n) for k in range(1, n + 1)]
    bm = bmesh.new()
    rows = []
    for x, t in cols:
        z, half = 0.0065 - 0.026 * t * t, 0.108 - 0.020 * t * t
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


def holders(kit):
    """What stays on the clothes when a pack or a smoke can is taken (the owner, 2026-12-29). The middle of each place
    stays free, so that the item still rests on the back plate: npm run places measures there."""
    at, up, out = PACKS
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
    both = frame((at[0] + at[1]) / 2 + lift, Vector(out), 1, 1, 1, up=Vector(up))
    leg = kit.multi_bvh([o for o in (bpy.data.objects.get(n) for n in ("pants_low", "pocket_thigh_l_low")) if o], keep=lambda c: c.x > 0.02)
    axis = (kit.L.h["calf_l"] - kit.L.h["thigh_l"]).normalized()
    for k, p in enumerate(at):
        c = kit.L.h["thigh_l"] + axis * ((kit.L.h["thigh_l"].z - p[2] - lift.z) / -axis.z)
        for tag in ("low", "high"):
            kit.add(f"hold_pack_strap_{k}", tag, RG.strap(kit, leg, c, -axis, 0.026, tag, 0.0045, 0.003, keep=0.7, segs=(18, 96)), "leather", sharp=50)
    put(kit, "hold_pack_back", "leather", lambda tag: _wrap(both, tag), sharp=40)
    for k, p in enumerate(at):
        F = frame(Vector(p) + lift, Vector(out), 1, 1, 1, up=Vector(up))
        for side, x in (("a", 1), ("b", -1)):                                 # a leather pocket for each lower corner of the pack
            put(kit, f"hold_pack_foot_{k}{side}", "leather", lambda tag, F=F, x=x: _plate(F, tag, x * 0.0475, -0.0500, 0.035, 0.003, 0.004, 0.0525, r=0.001))
            put(kit, f"hold_pack_wall_{k}{side}", "leather", lambda tag, F=F, x=x: _gusset(F, x))
            put(kit, f"hold_pack_corner_{k}{side}", "gear", lambda tag, F=F, x=x: _poly(F, _corner(x, tag), 0.0505, 0.0530))
    for k, (p, up, out) in enumerate(CANS):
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


def build(kit, name):
    {"assault": lambda: assault(kit)}[name]()
