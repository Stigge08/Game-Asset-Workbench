"""The iron classes after the medic (iron_gear.build() calls build()): "support".

Straight, issued gear on the operator's own uniform. Names decide the skinning in stage 07: helmet_* goes with the head,
kit_* with the chest, bag_* and pouch_* with the pelvis, hold_pack_* with the left thigh, hold_smoke_* with spine_03.
The owner, 2026-12-29: no shoulder pads on the Support. Nothing hangs on the back.
"""
import math

import bmesh
import bpy
from mathutils import Vector

import gear_detail as D
import iron_gear as IG
import rebel_class as RC
import rebel_gear as RG
from iron_gear import frame, put

UP = Vector((0, 0, 1))
TAU = 2 * math.pi
RIMS = {"support": [(0, 27.0), (36, 25.0), (58, 12.0), (80, 2.0), (110, -4.0), (145, -9.0), (180, -11.0)]}      # deep: over the ears and the nape


def arc(kit, shell, name, colour, a, b, rows, lift, thick, n=(10, 48), taper=False):
    """A sheet on the shell from azimuth a to b (0 in front, positive to his left); rows(ph) gives the elevations."""
    for tag, k in (("low", n[0]), ("high", n[1])):
        o = kit.shell_patch("part", shell, [a + (b - a) * i / k for i in range(k + 1)], rows, lift, thick, taper)
        kit.add(name, tag, o, colour, sharp=40)


# ------------------------------------------------------------------ ammunition belt, for both sides' Supports
def ammo_belt(kit, name, path, brass, link, pitch=0.0150):
    """Linked rounds along a line of points; side(p) of each round is across the line, in the plane of hint."""
    pts, hint = path
    line = [Vector(RG._spline([tuple(p) for p in pts], k / 24)) for k in range((len(pts) - 1) * 24 + 1)]
    out, gone = [], pitch * 0.5
    for a, b in zip(line, line[1:]):
        d = (b - a).length
        while gone <= d and d > 0:
            out.append((a.lerp(b, gone / d), (b - a).normalized()))
            gone += pitch
        gone -= d
    for tag in ("low", "high"):
        cases, links = bmesh.new(), bmesh.new()
        for p, t in out:
            n = (Vector(hint(p)) - t * t.dot(Vector(hint(p)))).normalized()         # away from the body
            s = t.cross(n)
            sides = 5 if tag == "low" else 18
            prof = [(-0.034, 0.0056), (0.010, 0.0056), (0.034, 0.0012)] if tag == "low" else \
                   [(-0.034, 0.0050), (-0.0335, 0.0058), (-0.0315, 0.0058), (-0.031, 0.0048), (-0.030, 0.0058), (0.006, 0.0055), (0.011, 0.0040), (0.016, 0.0039), (0.024, 0.0032), (0.031, 0.0016), (0.034, 0.0005)]
            rings = [[cases.verts.new(p + s * y + (n * math.cos(TAU * i / sides) + t * math.sin(TAU * i / sides)) * r) for i in range(sides)] for y, r in prof]
            for u, v in zip(rings, rings[1:]):
                for i in range(sides):
                    m = (i + 1) % sides
                    cases.faces.new((u[i], u[m], v[m], v[i]))
            cases.faces.new(rings[0][::-1])
            cases.faces.new(rings[-1])
        L = [(p, t, (Vector(hint(p)) - t * t.dot(Vector(hint(p)))).normalized()) for p, t in out]
        step = 2 if tag == "low" else 1
        for y in (-0.018, 0.000):                                                    # two runs of links that hold them together
            prev = None
            for p, t, n in L[::step] + ([L[-1]] if (len(L) - 1) % step else []):
                s = t.cross(n)
                row = [links.verts.new(p + s * (y + e) + n * z) for e, z in ((-0.004, -0.0066), (0.004, -0.0066), (0.004, 0.0066), (-0.004, 0.0066))]
                if prev:
                    for i in range(4):
                        links.faces.new((prev[i], prev[(i + 1) % 4], row[(i + 1) % 4], row[i]))
                else:
                    links.faces.new(row)
                prev = row
            links.faces.new(prev[::-1])
        for bm, part, colour in ((cases, "rounds", brass), (links, "links", link)):
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            kit.add(f"{name}_{part}", tag, kit.from_bmesh("part", bm), colour, sharp=50)
    kit.report[f"{name}_rounds"] = len(out)


def side_bag(kit, colour, strap, dark, brass, link, names, under, run, reach):
    """The gunner's bag on the left hip: a rounded box with a wide lid; the belt comes out of its top and hangs down in front."""
    F = IG.medic_bag(kit, names=names, under=under, run=run, reach=reach, signs=False, colours=(colour, strap, dark))
    top = F.h / 2
    put(kit, "bag_throat", dark, lambda tag: D.slab(frame(F.at(-0.052, top + 0.002, F.d * 0.62), F.n, 1, 1, 1), 0, 0, 0.082, 0.022, -0.030, 0.030, r=0.006, seg=1 if tag == "low" else 4))
    P = lambda x, y, z: F.at(x, y, z)      # noqa: E731
    x = -0.052
    pts = [P(x, top - 0.02, F.d * 0.55), P(x, top + 0.028, F.d * 0.62), P(x, top + 0.040, F.d + 0.004), P(x, top + 0.006, F.d + 0.030), P(x, top - 0.070, F.d + 0.026),
           P(x, -0.060, F.d + 0.024), P(x, -0.140, F.d + 0.018), P(x - 0.004, -0.225, F.d + 0.012)]
    c = P(x, top - 0.03, F.d * 0.3)
    ammo_belt(kit, "bag_belt", (pts, lambda p: (p - c).normalized() if p.z > (c.z + 0.02) else F.n), brass, link)
    return F


def collar(kit, colour, edge, rows, open_, thick, n=(26, 96)):
    """A stiff padded guard round the neck, open in front. rows: height, middle y, half width, front, back."""
    z = kit.pz
    for tag, k, sub in (("low", n[0], 1), ("high", n[1], 6)):
        bm, grid = bmesh.new(), []
        for j in range((len(rows) - 1) * sub + 1):
            zz, cy, rx, rf, rb = RG._spline(rows, j / sub)
            row = []
            for i in range(k + 1):
                a = -math.pi / 2 + open_ + (TAU - 2 * open_) * i / k
                c, d = math.cos(a), math.sin(a)
                row.append(bm.verts.new(Vector((rx * c, cy + (rf if d < 0 else rb) * d, zz + z - 0.030 * max(0.0, -d) ** 2))))
            grid.append(row)
        for r0, r1 in zip(grid, grid[1:]):
            for i in range(k):
                bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
        rim = [v.co.copy() for v in grid[-1]]
        kit.add("kit_collar", tag, RG._finish(kit, bm), colour, thick=thick)
        kit.add("kit_collar_edge", tag, kit.from_bmesh("part", D.tube_bm(rim, thick * 0.62, 5 if tag == "low" else 14)), edge, sharp=60)


# ------------------------------------------------------------------ Support
def support_helmet(kit, shell, rim):
    """Heavy helmet: brow bar with the face shield pushed up over it, side plates over the ears, a padded roll at the nape."""
    low, high = 34.0, 62.0
    arc(kit, shell, "helmet_brow", "black", -60, 60, lambda ph: [rim(ph) + 1.5, rim(ph) + 6.5], 0.0, 0.0075, taper=True)
    arc(kit, shell, "helmet_shield", "glass", -50, 50, lambda ph: [low + 10 * (1 - math.cos(math.radians(ph))) + (high - low) * q / 4 for q in range(5)], 0.017, 0.0042, n=(12, 56))
    for name, a, b in (("low", low, low + 2.6), ("top", high - 2.6, high)):
        arc(kit, shell, f"helmet_shield_{name}", "black", -52, 52, lambda ph, a=a, b=b: [a + 10 * (1 - math.cos(math.radians(ph))), b + 10 * (1 - math.cos(math.radians(ph)))], 0.0155, 0.0072, n=(12, 56))
    for s, sx in (("l", 1), ("r", -1)):
        arc(kit, shell, f"helmet_shield_{s}", "black", sx * 48.5, sx * 53, lambda ph: [low + 3.4 + (high - low) * q / 4 for q in range(5)], 0.0155, 0.0072, n=(1, 6))
        arc(kit, shell, f"helmet_arm_{s}", "black", sx * 51, sx * 80, lambda ph: [24 + (abs(ph) - 80) * -0.62, 30 + (abs(ph) - 80) * -0.62], 0.006, 0.0070, n=(4, 24))
        H = IG.on_shell(kit, shell, sx * 80, 27, 0.04, 0.04, 0.004)
        put(kit, f"helmet_hinge_{s}", "black", lambda tag, H=H: D.slab(H, 0, 0, 0.034, 0.034, -0.002, 0.014, r=0.0168, seg=2 if tag == "low" else 10))
        arc(kit, shell, f"helmet_side_{s}", "carrier", sx * 64, sx * 116, lambda ph: [rim(ph) - 7.0 + (24 + 7.0 - rim(ph)) * q / 2 * 0.80 for q in range(3)], 0.0005, 0.0100, n=(6, 40))
        for k, (ph, th) in enumerate(((70, 5), (70, 15), (110, 0), (110, 13))):
            B = IG.on_shell(kit, shell, sx * ph, th, 0.01, 0.01, 0.0095)
            put(kit, f"helmet_bolt_{s}_{k}", "black", lambda tag, B=B: D.slab(B, 0, 0, 0.0095, 0.0095, -0.001, 0.0032, r=0.0047, seg=1 if tag == "low" else 5))
        M = IG.on_shell(kit, shell, sx * 90, 8, 0.03, 0.03, 0.0095)
        put(kit, f"helmet_mark_{s}", "marker", lambda tag, M=M: D.slab(M, 0, 0, 0.014, 0.038, -0.002, 0.0026, r=0.003, seg=1 if tag == "low" else 4))
    arc(kit, shell, "helmet_nape", "carrier", 124, 236, lambda ph: [rim(ph) + 1.0, rim(ph) + 6.5, rim(ph) + 12.0], 0.0, 0.0130, n=(10, 48), taper=True)
    R = IG.on_shell(kit, shell, 180, 34, 0.06, 0.03)
    put(kit, "helmet_label", "strap", lambda tag: D.slab(R, 0, 0, 0.066, 0.030, -0.002, 0.0026, r=0.003, seg=1 if tag == "low" else 4))


def support(kit, plates, shell, rim):
    fp = plates["front", "low"]
    hh = fp.h / 2

    def at(x, v, lift, w, h, d):
        p, n = fp.face(x, v, lift)
        return frame(p, n, w, h, d)
    support_helmet(kit, shell, rim)
    for k, x in enumerate((-0.079, 0.0, 0.079)):                               # three upright pouches for short belts
        F, Lid = at(x, -hh + 0.082, 0.0, 0.074, 0.122, 0.040), at(x, -hh + 0.122, 0.0, 0.079, 0.050, 0.0445)
        put(kit, f"kit_pouch_{k}", "bag", lambda tag, F=F: D.padded(F, tag, r=0.010, edge=0.009, bulge=0.004, belly=0.003))
        put(kit, f"kit_pouch_{k}_flap", "bag", lambda tag, L=Lid: D.padded(L, tag, r=0.009, edge=0.006, bulge=0.002))
        put(kit, f"kit_pouch_{k}_tab", "strap", lambda tag, L=Lid: D.slab(L, 0, -0.022, 0.020, 0.042, 0.042, 0.0480, r=0.002, seg=1))
    Y = at(0.0, hh - 0.060, 0.0, 0.20, 0.062, 0.016)                            # a second plate layer on the upper chest
    put(kit, "kit_chest", "carrier", lambda tag: D.padded(Y, tag, r=0.014, edge=0.008, bulge=0.003))
    put(kit, "kit_chest_mark", "marker", lambda tag: D.slab(Y, 0.062, 0, 0.040, 0.026, 0.0165, 0.0205, r=0.003, seg=1 if tag == "low" else 4))
    collar(kit, "carrier", "strap", [(1.490, -.036, .156, .142, .120), (1.538, -.041, .138, .134, .117), (1.582, -.045, .124, .125, .111), (1.616, -.047, .119, .120, .108)], 0.50, 0.018)
    tree = kit.multi_bvh([bpy.data.objects[n] for n in ("shirt_low", "pants_low", "belt_low", "belt_buckle_low") if n in bpy.data.objects], keep=lambda c: abs(c.x) < 0.2)
    top, far = Vector((0, 0, 1.165 + kit.pz)), 0.0                               # the groin flap hangs from the plate over the belt
    for zz in range(12):
        for x in (-0.05, 0, 0.05):
            hit, *_ = tree.ray_cast(Vector((x, -0.6, top.z - 0.02 * zz)), Vector((0, 1, 0)), 0.8)
            far = min(far, hit.y) if hit is not None else far
    for name, y, w, h in (("upper", -0.066, 0.168, 0.132), ("lower", -0.160, 0.140, 0.120)):
        G = frame(Vector((0, far - (0.002 if name == "upper" else 0.004), top.z + y)), Vector((0, -1, 0.05)), w, h, 0.013)
        put(kit, f"flap_{name}", "carrier", lambda tag, G=G: D.padded(G, tag, r=0.030 if G.h < 0.125 else 0.012, edge=0.006, bulge=0.003))
    F = side_bag(kit, "bag", "strap", "black", "brass", "black", ("shirt_{}", "pants_low", "cummerbund_low", "plate_back_low", "shoulder_strap_r_low", "shoulder_strap_l_low", "belt_low"),
                 ("belt_low", "pants_low"), ((0, -0.03, 1.335), (0.832, 0, 0.555)), 0.24)
    kit.report["side_bag"] = [round(x, 3) for x in F.o]
    RC.holders(kit, drop=0.150)


def build(kit, name, plates, shell, rim):
    kit.mats.setdefault("leather", kit.mats["strap"])                          # the holders' colours on this side
    kit.mats.setdefault("gear", kit.mats["strap"])
    {"support": support}[name](kit, plates, shell, rim)
