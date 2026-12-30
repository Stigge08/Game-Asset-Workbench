"""The iron classes after the medic (iron_gear.build() calls build()): "support".

Straight, issued gear on the operator's own uniform. Names decide the skinning in stage 07: helmet_* goes with the head,
kit_* with the chest, bag_* and pouch_* with the pelvis, hold_pack_* with the left thigh, hold_smoke_* with spine_03.
The owner, 2026-12-29: no shoulder pads on the Support. Nothing hangs on the back.
"""
import math

import bmesh
import bpy
from mathutils import Vector, noise

import gear_detail as D
import iron_gear as IG
import rebel_class as RC
import rebel_gear as RG
from iron_gear import frame, put

UP = Vector((0, 0, 1))
TAU = 2 * math.pi
RIMS = {"recon": [(0, 27.0), (180, 0.0)],        # taken away again: bare head
        "engineer": [(0, 32.0), (40, 30.0), (62, 27.0), (90, 25.0), (118, 18.0), (145, 9.0), (180, 3.0)],                                # open work helmet, ear muffs below it
        "support": [(0, 27.0), (36, 25.0), (58, 11.0), (80, -2.0), (110, -9.0), (145, -14.0), (180, -16.0)]}      # deep: over the ears and the nape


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


def side_bag(kit, colour, strap, dark, brass, link, names, under, run, reach, tail=0.0, turn=0.0):
    """The gunner's bag on the left hip: a rounded box with a wide lid; the belt comes out of its top and hangs down in front.
    tail: how much longer it hangs (m); turn: how far it turns its flat side outwards on the way down, 0 to 1."""
    F = IG.medic_bag(kit, names=names, under=under, run=run, reach=reach, signs=False, colours=(colour, strap, dark))
    top = F.h / 2
    put(kit, "bag_throat", dark, lambda tag: D.slab(frame(F.at(-F.w / 2 + 0.066, top + 0.002, F.d * 0.62), F.n, 1, 1, 1), 0, 0, 0.034, 0.018, -0.040, 0.040, r=0.006, seg=1 if tag == "low" else 4))
    P = lambda x, y, z: F.at(x, y, z)      # noqa: E731
    e, y = -F.w / 2, F.d * 0.62                                              # over the front end of the bag, so that the rounds show from in front
    pts = [P(e + 0.075, top - 0.022, y), P(e + 0.052, top + 0.022, y), P(e + 0.010, top + 0.034, y), P(e - 0.030, top + 0.006, y), P(e - 0.042, top - 0.070, y + 0.004),
           P(e - 0.044, -0.060, y + 0.008), P(e - 0.043, -0.150, y + 0.012), P(e - 0.038, -0.240, y + 0.016), P(e - 0.028, -0.330 - tail, y + 0.018)]
    c = P(e + 0.040, top - 0.05, y)
    ammo_belt(kit, "bag_belt", (pts, lambda p: (p - c).normalized() if p.z > c.z else (-F.s).lerp(F.n, turn * min(1.0, (c.z - p.z) / 0.16))), brass, link)
    return F


def collar(kit, colour, prof, open_, low_front=0.040, n=(26, 96), name="kit_collar", soft=False):
    """A thick padded guard round the neck, open in front. prof: its cross-section as a closed line of (height, middle y,
    half width, front, back), from the outside at the bottom over the top to the inside."""
    z = kit.pz
    for tag, k, sub in (("low", n[0], 1), ("high", n[1], 5)):
        line = [RG._spline(prof, j / sub) for j in range((len(prof) - 1) * sub + 1)]
        bm, rings = bmesh.new(), []
        for i in range(k + 1):
            a = -math.pi / 2 + open_ + (TAU - 2 * open_) * i / k
            c, d = math.cos(a), math.sin(a)
            end = math.sin(min(1.0, min(i, k - i) / k * 14) * math.pi / 2)           # its two ends are rounded off
            mid = sum(r[2] for r in line) / len(line)
            row = []
            for zz, cy, rx, rf, rb in line:
                q = (rx - mid) * (0.55 + 0.45 * end)
                r = Vector(((mid + q) * c, cy + ((rf if d < 0 else rb) - rx + mid + q) * d, 0))
                row.append(bm.verts.new(r + UP * (zz + z - low_front * max(0.0, -d) ** 3 - 0.010 * (1 - end) * (zz > prof[0][0] + 0.04))))
            rings.append(row)
        m = len(line)
        for u, v in zip(rings, rings[1:]):
            for j in range(m):
                bm.faces.new((u[j], u[(j + 1) % m], v[(j + 1) % m], v[j]))
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1][::-1])
        o = RG._finish(kit, bm)
        if soft and tag == "high":
            RG.crease(o, RG.ruffle(23.0, (14, 14, 26), 0.0024))
        kit.add(name, tag, o, colour, sharp=180 if soft else 50)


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
        arc(kit, shell, f"helmet_side_{s}", "carrier", sx * 62, sx * 118, lambda ph: [-19 + 41 * q / 3 + (-7 + 13 * (abs(ph) - 62) / 56 if q == 0 else 0) for q in range(4)], 0.0005, 0.0095, n=(6, 40))      # lower in front, towards the jaw
        for k, (ph, th) in enumerate(((70, -8), (70, 15), (110, -12), (110, 15))):
            B = IG.on_shell(kit, shell, sx * ph, th, 0.01, 0.01, 0.0090)
            put(kit, f"helmet_bolt_{s}_{k}", "black", lambda tag, B=B: D.slab(B, 0, 0, 0.0095, 0.0095, -0.001, 0.0032, r=0.0047, seg=1 if tag == "low" else 5))
        M = IG.on_shell(kit, shell, sx * 90, 4, 0.03, 0.03, 0.0090)
        put(kit, f"helmet_mark_{s}", "marker", lambda tag, M=M: D.slab(M, 0, 0, 0.014, 0.038, -0.002, 0.0026, r=0.003, seg=1 if tag == "low" else 4))
    arc(kit, shell, "helmet_nape", "carrier", 113, 247, lambda ph: [rim(ph) - 9.0, rim(ph) - 1.0, rim(ph) + 7.0, rim(ph) + 14.0], 0.0, 0.0125, n=(12, 48), taper=True)
    R = IG.on_shell(kit, shell, 180, 34, 0.06, 0.03)
    put(kit, "helmet_label", "strap", lambda tag: D.slab(R, 0, 0, 0.066, 0.030, -0.002, 0.0026, r=0.003, seg=1 if tag == "low" else 4))


def support(kit, plates, shell, rim):
    fp = plates["front", "low"]
    hh = fp.h / 2

    def at(x, v, lift, w, h, d):
        p, n = fp.face(x, v, lift)
        return frame(p, n, w, h, d)
    support_helmet(kit, shell, rim)
    for k, x in enumerate((-0.086, 0.0, 0.086)):                               # three upright pouches for short belts
        F, Lid = at(x, -hh + 0.082, 0.0, 0.080, 0.126, 0.052), at(x, -hh + 0.124, 0.0, 0.085, 0.050, 0.0565)
        put(kit, f"kit_pouch_{k}", "bag", lambda tag, F=F: D.padded(F, tag, r=0.010, edge=0.009, bulge=0.004, belly=0.003))
        put(kit, f"kit_pouch_{k}_flap", "bag", lambda tag, L=Lid: D.padded(L, tag, r=0.009, edge=0.006, bulge=0.002))
        put(kit, f"kit_pouch_{k}_tab", "strap", lambda tag, L=Lid: D.slab(L, 0, -0.022, 0.020, 0.042, 0.054, 0.0600, r=0.002, seg=1))
    Y = at(0.0, hh - 0.062, 0.0, 0.226, 0.076, 0.026)                            # a second plate layer on the upper chest
    put(kit, "kit_chest", "carrier", lambda tag: D.padded(Y, tag, r=0.014, edge=0.008, bulge=0.003))
    put(kit, "kit_chest_mark", "marker", lambda tag: D.slab(Y, 0.062, 0, 0.040, 0.026, 0.0275, 0.0310, r=0.003, seg=1 if tag == "low" else 4))
    collar(kit, "carrier", [(1.462, -.036, .166, .150, .128), (1.520, -.040, .170, .160, .140), (1.575, -.044, .162, .158, .142), (1.606, -.046, .148, .148, .132), (1.602, -.046, .130, .130, .116), (1.550, -.042, .132, .124, .110), (1.480, -.036, .146, .130, .112)], 0.25)
    tree = kit.multi_bvh([bpy.data.objects[n] for n in ("shirt_low", "pants_low", "belt_low", "belt_buckle_low") if n in bpy.data.objects], keep=lambda c: abs(c.x) < 0.2)
    top, far = Vector((0, 0, 1.165 + kit.pz)), 0.0                               # the groin flap hangs from the plate over the belt
    for zz in range(12):
        for x in (-0.05, 0, 0.05):
            hit, *_ = tree.ray_cast(Vector((x, -0.6, top.z - 0.02 * zz)), Vector((0, 1, 0)), 0.8)
            far = min(far, hit.y) if hit is not None else far
    for name, y, w, h in (("upper", -0.050, 0.180, 0.160), ("lower", -0.158, 0.150, 0.124)):
        G = frame(Vector((0, far - (0.0125 if name == "upper" else 0.002), top.z + y)), Vector((0, -1, 0.05)), w, h, 0.013)
        put(kit, f"flap_{name}", "carrier", lambda tag, G=G: D.padded(G, tag, r=0.030 if G.h < 0.125 else 0.012, edge=0.006, bulge=0.003))
    run = (0, -0.03, 1.3155), (1.0, 0.254, 0.596)                             # clear of the smoke cans
    F = side_bag(kit, "bag", "strap", "black", "brass", "black", ("shirt_{}", "pants_low", "cummerbund_low", "plate_back_low", "shoulder_strap_r_low", "shoulder_strap_l_low", "belt_low", "kit_collar_low"),
                 ("belt_low", "pants_low"), run, 0.24)
    RC.strap_ends(kit, F, run, ("shirt_low", "belt_low", "pants_low", "cummerbund_low"))
    kit.report["side_bag"] = [round(x, 3) for x in F.o]
    RC.holders(kit, cans=RC.COAT_CANS, drop=0.150)


# ------------------------------------------------------------------ Engineer
def engineer_helmet(kit, shell, rim):
    """Open work helmet: three ribs over the crown, amber goggles, big ear muffs on arms."""
    dome = {t: kit.multi_bvh([bpy.data.objects[f"helmet_shell_{t}"]]) for t in ("low", "high")}
    top = shell.at(0, 90)[0]
    for r, x0 in enumerate((-0.040, 0.0, 0.040)):
        for tag, n, w in (("low", 14, 1), ("high", 90, 4)):
            bm, rows = bmesh.new(), []
            for k in range(n + 1):
                t = math.radians(38 + 118 * k / n)
                d = Vector((0, -math.cos(t), math.sin(t)))
                sink = 0.0130 * (1 - min(1.0, min(k, n - k) / n * 4.5)) ** 1.5
                row = []
                for i in range(w + 1):
                    c = Vector((x0 + (i / w - 0.5) * 0.017, shell.c.y, top.z - 0.090))
                    hit, nn, *_ = dome["low"].ray_cast(c + d * 0.4, -d, 0.4)
                    nn = nn if nn.dot(d) > 0 else -nn
                    row.append(bm.verts.new(hit + nn * (0.0055 - sink)))
                rows.append(row)
            for u, v in zip(rows, rows[1:]):
                for i in range(w):
                    bm.faces.new((u[i], u[i + 1], v[i + 1], v[i]))
            o = RG._finish(kit, bm)
            if sum(q.normal.z for q in o.data.polygons) < 0:
                o.data.flip_normals()
            kit.add(f"helmet_rib_{r}", tag, o, "helmet", thick=0.0075, sharp=40)
    fore, aft = shell.at(0, rim(0) + 13.0)[0].z, shell.at(180, rim(180) + 19.0)[0].z
    zed = lambda deg: aft + (fore - aft) * (1 + math.cos(math.radians(deg))) / 2      # noqa: E731  one even slope round the shell
    RC.goggles(kit, zed, colours=("black", "glass", "strap"), size=(0.068, 0.044))
    ear = Vector(kit.report["helmet"]["ear_centre_l"])
    arc(kit, shell, "helmet_lip", "helmet", -62, 62, lambda ph: [rim(ph) - 1.0, rim(ph) + 4.5], 0.0, 0.0130, taper=True)      # a short brow
    RC.muffs(kit, ear.y + 0.030, ear.z + 0.001, 0.084, ("strap", "black", "marker", "black"), lambda sx: shell.at(sx * 112, rim(112) + 3)[0])       # closed over the ear, as close as the operator's


def tablet(kit):
    """A small computer strapped to the outside of the left forearm."""
    a, b = kit.L.h["lowerarm_l"], kit.L.h["hand_l"]
    arm = (b - a).normalized()
    out = Vector((0.45, -0.50, 0.75))
    out = (out - arm * out.dot(arm)).normalized()
    tree = kit.multi_bvh([bpy.data.objects[n] for n in ("shirt_low", "body_baked", "gloves_low") if n in bpy.data.objects], keep=lambda c: c.x > 0.25)
    mid = a.lerp(b, 0.60)
    far = 0.0
    for t in (-0.045, -0.02, 0.01, 0.04):
        for e in (-0.02, 0, 0.02):
            q = mid + arm * t + arm.cross(out) * e
            hit, *_ = tree.ray_cast(q + out * 0.2, -out, 0.2)
            far = max(far, (hit - q).dot(out)) if hit is not None else far
    F = frame(mid + out * (far - 0.002), out, 0.086, 0.130, 0.015, up=arm)
    put(kit, "arm_tablet", "black", lambda tag: D.padded(F, tag, r=0.010, edge=0.004, bulge=0.0))
    put(kit, "arm_tablet_screen", "screen", lambda tag: D.slab(F, 0, 0.003, 0.068, 0.100, F.d - 0.001, F.d + 0.0014, r=0.004, seg=1 if tag == "low" else 5))
    put(kit, "arm_tablet_mark", "marker", lambda tag: D.slab(F, 0, -0.056, 0.026, 0.006, F.d - 0.001, F.d + 0.0016, r=0.002, seg=1 if tag == "low" else 3))
    for k, t in enumerate((-0.042, 0.042)):
        for tag in ("low", "high"):
            kit.add(f"arm_strap_{k}", tag, RG.strap(kit, tree, mid + arm * t, arm, 0.022, tag, 0.0022, 0.0026, keep=0.2, segs=(16, 64)), "strap", sharp=50)


def engineer(kit, plates, shell, rim):
    fp = plates["front", "low"]
    hh = fp.h / 2

    def at(x, v, lift, w, h, d):
        p, n = fp.face(x, v, lift)
        return frame(p, n, w, h, d)
    engineer_helmet(kit, shell, rim)
    for k, (x, v) in enumerate(((-0.056, -0.078), (0.056, -0.078), (-0.056, 0.026), (0.056, 0.026))):     # four square tool pouches
        F, Lid = at(x, v, 0.0, 0.098, 0.088, 0.034), at(x, v + 0.026, 0.0, 0.104, 0.042, 0.0385)
        put(kit, f"kit_pouch_{k}", "bag", lambda tag, F=F: D.padded(F, tag, r=0.010, edge=0.008, bulge=0.003, belly=0.003))
        put(kit, f"kit_pouch_{k}_flap", "bag", lambda tag, L=Lid: D.padded(L, tag, r=0.009, edge=0.006, bulge=0.002))
        put(kit, f"kit_pouch_{k}_tab", "strap", lambda tag, L=Lid: D.slab(L, 0, -0.019, 0.020, 0.036, 0.036, 0.0420, r=0.002, seg=1))
    S = at(-0.056, hh - 0.048, 0.0, 0.09, 0.05, 0.012)                         # loops with a torch, a marker pen and a screwdriver
    put(kit, "kit_loops", "strap", lambda tag: D.slab(S, 0, -0.006, 0.088, 0.024, 0.0, 0.0155, r=0.003, seg=1 if tag == "low" else 4))
    for k, (x, r, l, colour) in enumerate(((-0.028, 0.0090, 0.030, "black"), (0.0, 0.0060, 0.026, "marker"), (0.026, 0.0065, 0.036, "brass"))):
        put(kit, f"kit_tool_{k}", colour, lambda tag, x=x, r=r, l=l: D.tube_bm([S.at(x, -0.034, 0.0085), S.at(x, l, 0.0085)], r, 6 if tag == "low" else 14, hint=S.n))
    put(kit, "kit_torch_head", "black", lambda tag: D.tube_bm([S.at(-0.028, 0.022, 0.0100), S.at(-0.028, 0.044, 0.0100)], 0.0135, 7 if tag == "low" else 18, hint=S.n))
    M = at(0.062, hh - 0.052, 0.0, 0.06, 0.04, 0.01)
    put(kit, "kit_mark", "marker", lambda tag: D.slab(M, 0, 0, 0.046, 0.026, 0.0, 0.0034, r=0.003, seg=1 if tag == "low" else 4))
    RC.tool_bag(kit, "toolhide", "strap", "black", "black", ("belt_low", "pants_low"))
    tablet(kit)
    RC.holders(kit, cans=RC.COAT_CANS, drop=0.150)


# ------------------------------------------------------------------ Recon
def mantle(kit, over, colour, leaves):
    """Netting over the shoulders: a taut sheet round the neck that bridges the hollows between chest, vest and arms,
    with strips of cloth tied along its edge."""
    import numpy as np
    z = kit.pz
    c = Vector((0, -0.025, 1.395 + z))
    tree = kit.multi_bvh([bpy.data.objects[n] for n in over], keep=lambda p: p.z > 1.10 + z and abs(p.x) < 0.52)
    na, ne, e0, e1 = 144, 72, math.radians(76), math.radians(-32)
    raw = np.zeros((na, ne))
    ray = lambda i, j: Vector((math.sin(TAU * i / na) * math.cos(e0 + (e1 - e0) * j / (ne - 1)), -math.cos(TAU * i / na) * math.cos(e0 + (e1 - e0) * j / (ne - 1)), math.sin(e0 + (e1 - e0) * j / (ne - 1))))     # noqa: E731
    for i in range(na):
        for j in range(ne):
            d = ray(i, j)
            hit, *_ = tree.ray_cast(c + d * 0.62, -d, 0.60)
            raw[i, j] = (hit - c).length if hit is not None else 0.0
    wide = np.pad(np.concatenate([raw[-2:], raw, raw[:2]]), ((0, 0), (2, 2)), mode="edge")       # corners of the vest and pockets count for their surroundings too
    raw = np.max([wide[2 + i:2 + i + na, 2 + j:2 + j + ne] - 0.0015 * (abs(i) + abs(j)) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)], axis=0)
    r = np.maximum(raw, 0.10)
    for _ in range(500):                                                      # a skin drawn tight over all of it
        p = np.pad(r, ((0, 0), (1, 1)), mode="edge")
        r = np.maximum(raw, (np.roll(r, 1, 0) + np.roll(r, -1, 0) + p[:, :-2] + p[:, 2:]) / 4 * 0.9955)      # drawn in a little: it sinks into the hollows

    def at(a, j):
        i, j = (a % TAU) / TAU * na, max(0.0, min(ne - 1.001, j))
        i0, j0 = int(i) % na, int(j)
        u, v = i - int(i), j - j0
        q = (r[i0, j0] * (1 - v) + r[i0, j0 + 1] * v) * (1 - u) + (r[(i0 + 1) % na, j0] * (1 - v) + r[(i0 + 1) % na, j0 + 1] * v) * u
        return c + ray(i, j) * float(q)

    def column(a, m, lift):
        """From the neck outwards, evenly spaced along the sheet."""
        reach = 0.245 + 0.060 * abs(math.sin(a)) ** 1.5 + 0.035 * max(0.0, -math.cos(a)) + 0.014 * noise.noise(Vector((math.sin(a) * 4, math.cos(a) * 4, 3))) + 0.026 * noise.noise(Vector((math.sin(a) * 11, math.cos(a) * 11, 7)))
        line = [at(a, j / 2) for j in range(2 * ne)]
        edge = 0.108 + 0.022 * abs(math.sin(a)) - 0.012 * max(0.0, -math.cos(a))
        k = next(i for i, p in enumerate(line) if math.hypot(p.x, p.y - c.y) > edge)
        line, out, gone, step = line[k:], [line[k]], 0.0, reach / m
        for p, q in zip(line, line[1:]):
            d = (q - p).length
            while len(out) <= m and gone + d >= step * len(out) and d > 0:
                out.append(p.lerp(q, (step * len(out) - gone) / d))
            gone += d
        while len(out) <= m:
            out.append(out[-1] + Vector((0, 0, -step)))
        wave = noise.noise(Vector((math.sin(a) * 5, math.cos(a) * 5, 11)))         # it hangs in folds that open towards the edge
        fold = 0.5 + 0.5 * math.sin(a * 13 + 5 * wave)
        return [p + (p - c).normalized() * (lift + (0.013 + 0.008 * wave) * fold * min(1.0, k / m * 1.15) ** 1.6) for k, p in enumerate(out)]
    edge = None
    for tag, n, m, lift in (("low", 60, 10, 0.0120), ("high", 208, 40, 0.0095)):
        cols = [column(TAU * i / n, m, lift) for i in range(n)]
        bm = bmesh.new()
        V = [[bm.verts.new(p) for p in col] for col in cols]
        for i in range(n):
            for j in range(m):
                bm.faces.new((V[i][j], V[i][j + 1], V[(i + 1) % n][j + 1], V[(i + 1) % n][j]))
        o = RG._finish(kit, bm)
        up = sum(p.normal.z * p.area for p in o.data.polygons)
        if up < 0:
            o.data.flip_normals()
        if tag == "high":
            RG.crease(o, RG.ruffle(41.0, (13, 13, 16), 0.0045))
        else:
            edge = kit.multi_bvh([o])
        kit.add("net_mantle", tag, o, colour, thick=0.0035, sharp=180)
    spots, i = [], 0                                                          # a few tied on over the shoulders, close rows of long strips round the edge
    for f, many in ((0.24, 16), (0.40, 24), (0.55, 32), (0.70, 44), (0.84, 58), (0.985, 72)):
        for k in range(many):
            i += 1
            a = TAU * (k + 0.5 * (many % 4 == 0) + 1.3 * noise.noise(Vector((i * 1.7, 0.3, 5)))) / many
            a += 0.20 * math.sin(2 * a)                                        # closer at the sides, where the net is widest
            spots.append((a, min(1.0, f + 0.10 * noise.noise(Vector((i * 2.3, 4.1, 1)))), i))
    groups = {(tag, k): bmesh.new() for tag in ("low", "high") for k in range(len(leaves))}
    mark = Vector((0.135, -0.13, 1.425 + z))
    for a, f, i in spots:
        col = column(a, 20, 0.0185)
        p = col[min(20, round(20 * f)) - 1]
        if p.y < 0 and abs(p.x - mark.x) < 0.048 and -0.045 < p.z - mark.z < 0.125 or p.y < -0.05 and abs(p.x) < 0.078 and p.z < 1.47 + z:      # the blue mark and the binoculars stay free
            continue
        rnd = lambda k: noise.noise(Vector((i * 3.1, k * 7.7, 2.2)))      # noqa: E731
        out = (p - c)
        out = (Vector((out.x, out.y, 0)) if f > 0.9 else out).normalized()
        slope = (col[min(20, round(20 * f))] - col[max(0, round(20 * f) - 4)]).normalized()
        hang = max(0.0, min(1.0, (f - 0.60) / 0.35))                          # flat on the net on top, straight down at the edge
        down = (slope * (2.0 - 1.6 * hang) + Vector((0, 0, -0.10 - 1.1 * hang)) + UP.cross(out) * (0.9 - 0.3 * hang) * rnd(1) + out * (0.10 + 0.22 * rnd(5))).normalized()
        nn = (out - down * out.dot(down)).normalized()
        s, turn = down.cross(nn), 0.6 * rnd(4)                                 # no two lie the same way
        s, nn = s * math.cos(turn) + nn * math.sin(turn), nn * math.cos(turn) - s * math.sin(turn)
        ln, w = 0.066 + 0.046 * hang + 0.060 * rnd(2), 0.0155 + 0.0080 * rnd(3)
        path = [p]                                                             # it lies on the net, and hangs free below the edge
        side, at_, cell = UP.cross(out) * (0.30 * rnd(1)), 20.0 * f, sum((v - u).length for u, v in zip(col, col[1:])) / 20
        for q in range(1, 11):
            at_ += ln / 10 / cell
            if at_ <= 19.99:
                k = int(at_)
                path.append(col[k].lerp(col[k + 1], at_ - k) + side * ln * q / 10 + out * (0.0020 + 0.0030 * abs(rnd(5))) * q / 10)
            else:
                path.append(path[-1] + (down + UP * -0.6 * q / 10).normalized() * ln / 10)
        mid, tip = path[5], path[10]
        for tag, seg in (("low", 1), ("high", 10)):
            bm = groups[tag, (0, 1, 0, 2, 0, 1, 2)[i % 7] % len(leaves)]
            if tag == "low":
                ring = [p + s * w * 0.45, mid + s * w, tip + s * w * 0.42, tip - s * w * 0.42, mid - s * w, p - s * w * 0.45]
                ring = [bm.verts.new(q) for q in ring]
                f0 = bm.verts.new(mid + nn * 0.005)
                for k in range(6):
                    bm.faces.new((ring[k], ring[(k + 1) % 6], f0))
                bm.faces.new((ring[0], ring[5], ring[4], ring[1]))
                bm.faces.new((ring[1], ring[4], ring[3], ring[2]))
            else:
                rows = []
                for k in range(seg + 1):
                    t = k / seg
                    ww = w * (0.42 + 0.56 * math.sin(math.pi * t) ** 0.8) * (1 + 0.10 * math.sin(9 * t + 2.3 * i))      # a torn strip with a blunt end
                    q = path[k] + nn * 0.004 * math.sin(math.pi * t) + s * 0.004 * math.sin(5 * t + i)
                    rows.append([bm.verts.new(q + s * x * ww + nn * y) for x, y in ((-1, 0.0008), (-0.4, 0.0022), (0, 0.0006), (0.4, 0.0022), (1, 0.0008), (0, -0.0022))])
                for u, v in zip(rows, rows[1:]):
                    for k in range(6):
                        bm.faces.new((u[k], u[(k + 1) % 6], v[(k + 1) % 6], v[k]))
    for (tag, k), bm in groups.items():
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit.add(f"net_leaves_{int(k)}", tag, kit.from_bmesh("part", bm), leaves[k], sharp=50 if tag == "high" else 180)
    return edge


def binoculars(kit, sheet):
    """Hanging on the chest from a strap round the neck, the big lenses down."""
    z = kit.pz

    def on(x, zz):
        hit, n, *_ = front.ray_cast(Vector((x, -0.6, zz + z)), Vector((0, 1, 0)), 0.8)
        return (hit, (n if n.y < 0 else -n)) if hit is not None else (Vector((x, -0.16, zz + z)), Vector((0, -1, 0)))
    front = kit.multi_bvh([bpy.data.objects[n] for n in ("net_mantle_low", "plate_front_low", "shirt_low", "kit_pouch_0_flap_low", "kit_pouch_1_flap_low") if n in bpy.data.objects], keep=lambda p: p.y < 0.02)
    high, low = (min(on(x, zz + dz)[0].y for x in (-0.05, -0.025, 0, 0.025, 0.05) for dz in (-0.012, 0, 0.012)) for zz in (1.335, 1.240))
    lean = max(-0.35, min(0.35, (low - high) / 0.095))                          # flat against the chest
    o = Vector((0, (low + high) / 2 - 0.027, 1.292 + z))
    axis, fwd = Vector((0, lean, -1)).normalized(), Vector((0, -1, -lean)).normalized()
    for s, sx in (("l", 1), ("r", -1)):
        a = (axis + Vector((sx * 0.05, 0, 0))).normalized()
        prof = [(0.0004, -0.058), (0.0165, -0.058), (0.0175, -0.044), (0.0150, -0.040), (0.0150, -0.030), (0.0225, -0.020), (0.0225, 0.014), (0.0205, 0.020), (0.0265, 0.052), (0.0265, 0.064), (0.0225, 0.064), (0.0215, 0.058)]
        for tag, seg in (("low", 12), ("high", 56)):
            kit.add(f"kit_bino_{s}", tag, kit.lathe("part", o + Vector((sx * 0.032, 0, 0)), a, fwd, prof if tag == "high" else [prof[k] for k in (0, 1, 3, 5, 6, 8, 9, 10, 11)], seg), "black", sharp=40)
            kit.add(f"kit_bino_lens_{s}", tag, kit.lathe("part", o + Vector((sx * 0.032, 0, 0)), a, fwd, [(0.0222, 0.0585), (0.012, 0.0600), (0, 0.0605)], seg), "glass")
    B = frame(o + fwd * -0.008 + UP * 0.004, fwd, 0.040, 0.038, 0.020)
    put(kit, "kit_bino_bridge", "black", lambda tag: D.padded(B, tag, r=0.006, edge=0.004, bulge=0.0))
    put(kit, "kit_bino_mark", "marker", lambda tag: D.slab(B, 0, 0, 0.014, 0.006, 0.0185, 0.0212, r=0.002, seg=1))
    for s, sx in (("l", 1), ("r", -1)):                                       # the strap: over the netting to the neck
        pts = [o + Vector((sx * 0.053, 0, 0.034))]
        for x, zz in ((0.058, 1.340), (0.066, 1.400), (0.076, 1.455), (0.086, 1.500)):
            hit, n = on(sx * x, zz)
            pts.append(hit + n * 0.0085)
        for _ in range(3):
            for i in range(1, len(pts) - 1):
                pts[i].y = min(pts[i].y, (pts[i - 1].y + pts[i + 1].y) / 2)
        t = 1.0
        hit, n, *_ = sheet.ray_cast(Vector((sx * 0.100, -0.040, 1.80 + z)), Vector((0, 0, -1)), 0.6)
        if hit is not None:
            pts += [hit + UP * 0.006 + Vector((0, -0.035, -0.004)), hit + UP * 0.006, Vector((sx * 0.072, -0.020, hit.z + 0.004))]      # on in under the collar
        put(kit, f"kit_bino_strap_{s}", "strap", lambda tag, pts=pts: D.tube_bm([Vector(RG._spline([tuple(p) for p in pts], k / (2 if tag == "low" else 10))) for k in range((len(pts) - 1) * (2 if tag == "low" else 10) + 1)],
                                                                                 0.0085, 4 if tag == "low" else 10, flat=0.22, hint=Vector((0, -1, 0.3))))


def recon(kit, plates, shell, rim):
    """Bare head: stage 03 takes the helmet away again. Light vest, netting over the shoulders, binoculars."""
    fp = plates["front", "low"]
    hh = fp.h / 2
    for k, x in enumerate((-0.054, 0.054)):                                   # two flat pouches low on the vest
        p, n = fp.face(x, -hh + 0.060, 0.0)
        q, m = fp.face(x, -hh + 0.090, 0.0)
        F, Lid = frame(p, n, 0.096, 0.098, 0.026), frame(q, m, 0.101, 0.044, 0.0300)
        put(kit, f"kit_pouch_{k}", "bag", lambda tag, F=F: D.padded(F, tag, r=0.012, edge=0.009, bulge=0.003, belly=0.003))
        put(kit, f"kit_pouch_{k}_flap", "bag", lambda tag, L=Lid: D.padded(L, tag, r=0.010, edge=0.006, bulge=0.002))
        put(kit, f"kit_pouch_{k}_tab", "strap", lambda tag, L=Lid: D.slab(L, 0, -0.019, 0.020, 0.038, 0.028, 0.0335, r=0.002, seg=1))
    sheet = mantle(kit, [n for n in ("shirt_low", "plate_front_low", "plate_back_low", "shoulder_strap_l_low", "shoulder_strap_r_low", "pocket_sleeve_l_low", "pocket_sleeve_r_low") if n in bpy.data.objects], "net", ("leaf", "twig", "leafdark"))
    binoculars(kit, sheet)
    hit, n, *_ = sheet.ray_cast(Vector((0.135, -0.6, 1.425 + kit.pz)), Vector((0, 1, 0)), 0.8)
    M = frame(hit, n if n.y < 0 else -n, 0.036, 0.028, 0.004)
    put(kit, "net_mark", "marker", lambda tag: D.slab(M, 0, 0, 0.036, 0.026, -0.006, 0.0026, r=0.003, seg=1 if tag == "low" else 4))
    RC.holders(kit, cans=RC.COAT_CANS)


def build(kit, name, plates, shell, rim):
    kit.mats.setdefault("leather", kit.mats["strap"])                          # the holders' colours on this side
    kit.mats.setdefault("gear", kit.mats["strap"])
    {"support": support, "engineer": engineer, "recon": recon}[name](kit, plates, shell, rim)
