"""Looser trousers, compression folds and a clean collar edge (template 1.5), applied at the start
of stage 03 so that every strap, pad and pouch is fitted to the result.

The displacement is a function of rest position only, so the game mesh, the bake source and the
pockets on top of them move together. The low mesh gets the broad part; the high mesh also gets
the folds that are too fine for it, which reach the game through the normal map.
"""
import math

import bpy
from mathutils import Vector, noise

V = Vector


def st(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bump(x, s):
    return math.exp(-(x / s) ** 2)


def ridge(p, seed):
    """Fold noise, -1..1: rounded crests with narrower valleys."""
    n = noise.noise(p + V((seed * 7.3, seed * 3.1, seed * 5.7)))
    return 1.0 - 2.0 * min(1.0, abs(n) * 2.6)


class Limb:
    """Axis through joints; gives the radial direction, height along the limb and the angle."""

    def __init__(self, pts):
        self.pts = pts

    def nearest(self, p):
        best = None
        for a, b in zip(self.pts, self.pts[1:]):
            d = b - a
            t = max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
            c = a + d * t
            if best is None or (p - c).length < best[1]:
                best = (c, (p - c).length, d.normalized())
        return best


def folds(p, axis, centre, freq_along, freq_around, seed, slant=0.5):
    """Folds running around a limb with a slant, so they read as pulled cloth, not rings."""
    r = p - centre
    up = axis
    e = V((0, -1, 0)) - up * up.dot(V((0, -1, 0)))
    e.normalize()
    f = up.cross(e)
    ang = math.atan2(r.dot(f), r.dot(e))
    s = (p.dot(up)) * freq_along + math.sin(ang) * slant
    q = V((math.cos(ang) * freq_around, math.sin(ang) * freq_around, s))
    q += noise.noise_vector(q * 0.7) * 0.35
    return ridge(q, seed)


def trousers(L, fine):
    legs = {s: Limb([L.h[f"thigh_{s}"], L.h[f"calf_{s}"], L.t[f"calf_{s}"]]) for s in "lr"}
    knee_z = L.h["calf_l"].z
    boot = L.boot_top_z

    def move(p):
        s = "l" if p.x > 0 else "r"
        c, _, axis = legs[s].nearest(p)
        r = p - c
        r -= axis * r.dot(axis)
        if r.length < 1e-5:
            return V()
        d = r.normalized()
        sx = 1 if s == "l" else -1
        inner = max(0.0, -d.x * sx)                                 # keep the legs from meeting
        hip = st(L.waist_z - 0.06, L.waist_z - 0.20, p.z)           # nothing under the belt
        crotch = 1 - 0.75 * inner * st(0.62, 0.78, p.z)
        # Loose straight leg: 1 cm at the thigh, 0.4 cm at the knee (pads), 1.4 cm at the calf.
        a = 0.010 - 0.006 * bump(p.z - knee_z, 0.09) + 0.005 * st(knee_z - 0.08, knee_z - 0.18, p.z)
        # The hem sits a little higher and lower around the boot, never as one level ring.
        top = boot + 0.009 * noise.noise(V((d.x * 1.3 + sx * 4.1, d.y * 1.3, 2.7)))
        # Blousing: the hem is tucked at the boot top and the cloth above it hangs over.
        a += 0.0040 * bump(p.z - (top + 0.034), 0.024) + 0.0030 * bump(p.z - (top + 0.085), 0.020)
        # Review 05c-2: the simulated leg stood off the boot by two thirds of its width. It is taken in
        # toward the shaft, the slack stacking in close folds round the ankle.
        hem = st(top + 0.19, top + 0.045, p.z)
        a -= 0.27 * r.length * hem
        stack = math.sin(2 * math.pi * (p.z - top) / 0.027 + 2.6 * noise.noise(V((d.x * 1.6, d.y * 1.6, 5.3 + sx))) + d.x * 1.1)
        a += 0.0034 * (stack if fine else 0.6 * stack) * bump(p.z - (top + 0.050), 0.042)
        a *= 1 - 0.95 * st(top + 0.012, top - 0.004, p.z)
        # Folds: strongest over the boot, below and behind the knee, and at the hip crease.
        w = 0.0078 * st(top + 0.16, top + 0.03, p.z) + 0.0045 * bump(p.z - (knee_z - 0.09), 0.05)
        w += 0.0050 * bump(p.z - (knee_z + 0.02), 0.07) * max(0.0, d.y) + 0.0030 * bump(p.z - (L.waist_z - 0.20), 0.07)
        w += 0.0018
        k = folds(p, axis, c, 26.0, 0.9, 3, 0.9)
        a += w * k * 0.9
        if fine:
            a += w * 0.42 * folds(p, axis, c, 58.0, 1.8, 9, 1.6)
        return d * (a * hip * crotch)
    return move


def shirt(L, fine, coarse=False):
    """coarse: a heavier outer garment (rebel outfits): fewer, broader folds and hardly any fine ones."""
    fa, ft, gain, small = (11.0, 9.0, 1.7, 0.10) if coarse else (24.0, 22.0, 1.0, 0.42)
    arms = {s: Limb([L.h[f"upperarm_{s}"], L.h[f"lowerarm_{s}"], L.t[f"lowerarm_{s}"]]) for s in "lr"}

    def move(p):
        s = "l" if p.x > 0 else "r"
        sh, el = L.h[f"upperarm_{s}"], L.h[f"lowerarm_{s}"]
        arm = st(abs(sh.x) - 0.01, abs(sh.x) + 0.05, abs(p.x))
        out = V()
        if arm > 0:
            c, _, axis = arms[s].nearest(p)
            r = p - c
            r -= axis * r.dot(axis)
            if r.length > 1e-5:
                de = (p - el).length
                w = 0.0022 + 0.0048 * bump(de, 0.085) + 0.0030 * bump((p - sh).length - 0.10, 0.05)
                cuff = st(1.0, 0.75, (p - el).dot(axis) / (L.t[f"lowerarm_{s}"] - el).length * 1.6) if (p - el).dot(axis) > 0 else 1.0
                a = 0.003 + gain * w * 0.9 * folds(p, axis, c, fa, 0.9, 13, 1.1)
                if fine:
                    a += w * small * folds(p, axis, c, 55.0, 1.9, 17, 1.7)
                out += r.normalized() * (a * arm * cuff)
        body = 1 - arm
        if body > 0 and p.z < L.collar_top_z - 0.09:
            r = V((p.x, p.y + 0.035, 0))
            if r.length > 1e-5:
                w = 0.0052 * st(1.20, 1.10, p.z) + 0.0016               # bunching between carrier and belt
                keep = st(L.waist_z - 0.01, L.waist_z + 0.03, p.z)
                a = gain * w * folds(p, V((0, 0, 1)), V((0, -0.035, p.z)), ft, 1.5, 23, 0.8)
                a += 0.010 * bump(p.z - (L.waist_z + 1.17) / 2, 0.036)      # the shirt fills out between belt and cummerbund
                if fine:
                    a += w * (small if coarse else 0.4) * folds(p, V((0, 0, 1)), V((0, -0.035, p.z)), 50.0, 3.0, 29, 1.2)
                out += r.normalized() * (a * body * keep)
        return out
    return move


def displace(obj, move):
    mw = obj.matrix_world
    inv = mw.inverted().to_3x3()
    for v in obj.data.vertices:
        v.co += inv @ move(mw @ v.co)
    obj.data.update()


COLLAR_Y = -0.02          # vertical axis the collar edge is measured around


def _polar(p):
    return math.degrees(math.atan2(p.x, -(p.y - COLLAR_Y))), math.hypot(p.x, p.y - COLLAR_Y)


def _collar_rim(bm, mw, zmin):
    """The folded edge of the opening: (outer loop, inner loop). The fold's sharp turn is the outer
    loop and its free border the inner one."""
    bm.normal_update()
    inner = {v for v in bm.verts if (mw @ v.co).z > zmin and any(e.is_boundary for e in v.link_edges)}
    outer = {v for v in bm.verts if v not in inner and (mw @ v.co).z > zmin
             and any(e.other_vert(v) in inner for e in v.link_edges)}
    return outer, inner


def collar_curve(obj, zmin, step=4):
    """Height and radius of a clean, symmetric edge against the angle from the front, 0..180."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    outer, _ = _collar_rim(bm, obj.matrix_world, zmin)
    bins = {}
    for v in outer:
        p = obj.matrix_world @ v.co
        a, r = _polar(p)
        bins.setdefault(round(abs(a) / step), []).append((p.z, r))
    bm.free()
    n = 180 // step
    known = {b: tuple(sum(q[c] for q in sorted(x)[len(x) // 2:]) / len(sorted(x)[len(x) // 2:]) for c in (0, 1)) for b, x in bins.items()}
    known = {b: q for b, q in known.items() if b * step <= 168} or known        # the body grid leaves a notch at the nape
    raw = []
    for b in range(n + 1):
        k = min(known, key=lambda q: abs(q - b))
        raw.append(known[k])
    out = []
    for b in range(n + 1):
        acc, w = [0.0, 0.0], 0.0
        reach = min(b, 5)                         # the bottom of the V keeps its point
        for d in range(-reach, reach + 1):
            q = b + d if b + d <= n else 2 * n - b - d
            g = math.exp(-(d / 2.4) ** 2)
            acc = [acc[0] + raw[q][0] * g, acc[1] + raw[q][1] * g]
            w += g
        out.append((acc[0] / w, acc[1] / w))
    return out, step


def smooth_collar(obj, zmin, curve):
    """Snap the open collar's edge onto the curve: the body grid left it saw-toothed, with a notch at
    the back."""
    import bmesh
    pts, step = curve
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    mw, inv = obj.matrix_world, obj.matrix_world.inverted()
    outer, inner = _collar_rim(bm, mw, zmin)
    n = 0
    for loop, inset in ((outer, 0.0), (inner, 0.004)):
        for v in loop:
            p = mw @ v.co
            a, r = _polar(p)
            f = min(abs(a) / step, len(pts) - 1.001)
            z, rad = (pts[int(f)][c] + (pts[int(f) + 1][c] - pts[int(f)][c]) * (f - int(f)) for c in (0, 1))
            if abs(p.z - z) > (0.040 if abs(a) > 150 else 0.022) or abs(r - rad) > 0.022:
                continue
            q = math.radians(a)
            rad -= inset
            v.co = inv @ V((math.sin(q) * rad, COLLAR_Y - math.cos(q) * rad, z))
            n += 1
    bm.to_mesh(obj.data)
    bm.free()
    return n


def build(L, report, coarse=False):
    n = 0
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        fine = o.name.endswith("_high")
        if o.name in ("pants_low", "pants_high") or o.name.startswith(("pocket_thigh", "pocket_calf")):
            displace(o, trousers(L, fine))
            n += 1
        elif o.name in ("shirt_low", "shirt_high") or o.name.startswith(("pocket_sleeve",)):
            if coarse and fine:                       # without the small ripples of the simulation
                m = o.modifiers.new("calm", "SMOOTH")
                m.factor, m.iterations = 0.5, 14
                with bpy.context.temp_override(object=o, active_object=o):
                    bpy.ops.object.modifier_apply(modifier=m.name)
            displace(o, shirt(L, fine, coarse))
            n += 1
    zmin = L.collar_top_z - L.v_depth - 0.03
    curve = collar_curve(bpy.data.objects["shirt_high"], zmin)
    rims = {o: smooth_collar(bpy.data.objects[o], zmin, curve) for o in ("shirt_low", "shirt_high")}
    report["cloth_detail"] = {"objects": n, "collar_rim_vertices": rims}
