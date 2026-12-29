"""Gear detail for stage 03 (template 1.5): turns the gear blockout into finished shapes.

Called by 03_gear.main() after every part exists and before the weights are transferred. It edits
the <part>_low / <part>_high objects in place, so no object, bone or socket name changes:

- low (ships): padded pouches with chamfered corners, magazines with a lip and floor plate, boot
  laces and sole lugs, a night-vision mount, strap adjusters. Only shapes that show in the
  silhouette or stand more than about 4 mm proud; the bake cannot carry those.
- high (bake source for the normal and curvature maps): load-bearing webbing rows, seams, flaps,
  zips, buckle slots, boot panels, ribs, screws.

Everything is generic; no brand or copied product design (realism reference section 11).
"""
import math

import bmesh
import bpy
from mathutils import Vector

V = Vector
UP = V((0, 0, 1))


class Frame:
    """The s/u/n frame of a part made by 03_gear.box(): back face centre, width, height, depth."""

    def __init__(self, obj):
        c = [obj.matrix_world @ v.co for v in obj.data.vertices]
        if len(c) != 8:
            raise SystemExit(f"{obj.name}: expected the 8-corner blockout box, got {len(c)} vertices")
        # box() adds corners in i (s), j (u), k (n) order
        s, u, n = c[4] - c[0], c[2] - c[0], c[1] - c[0]
        self.w, self.h, self.d = s.length, u.length, n.length
        self.s, self.u, self.n = s.normalized(), u.normalized(), n.normalized()
        self.o = (c[0] + c[2] + c[4] + c[6]) / 4

    def at(self, x, y, z=0.0):
        return self.o + self.s * x + self.u * y + self.n * z


# ------------------------------------------------------------------ mesh helpers
def replace(obj, bm, sharp=40):
    mats = list(obj.data.materials)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(obj.name)
    bm.to_mesh(me)
    bm.free()
    me.transform(obj.matrix_world.inverted())
    old, obj.data = obj.data, me
    bpy.data.meshes.remove(old)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(sharp))


def slot(obj, mat):
    if mat is None:
        return 0
    names = [m.name for m in obj.data.materials]
    if mat.name not in names:
        obj.data.materials.append(mat)
        return len(names)
    return names.index(mat.name)


def add(obj, bm, mat=None, sharp=40):
    """Join bm (world space) into obj, with its own material slot."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    k = slot(obj, mat)
    for f in bm.faces:
        f.material_index = k
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(sharp):
            e.smooth = False
    bm.transform(obj.matrix_world.inverted())
    tmp = bpy.data.meshes.new("_add")
    bm.to_mesh(tmp)
    bm.free()
    out = bmesh.new()
    out.from_mesh(obj.data)
    out.from_mesh(tmp)
    out.to_mesh(obj.data)
    out.free()
    bpy.data.meshes.remove(tmp)


def outline(w, h, r, seg):
    """Rounded rectangle, counter-clockwise; seg = steps per corner (1 = a chamfer)."""
    r = min(r, w / 2 * 0.98, h / 2 * 0.98)
    pts = []
    for cx, cy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx * (w / 2 - r) + math.cos(a) * r, cy * (h / 2 - r) + math.sin(a) * r))
    return pts


def loft(bm, F, rings, cap_start=True, cap_z=None):
    """Loft through rings of (points, z) in frame F; closes the last ring to a raised centre."""
    vs = [[bm.verts.new(F.at(x, y, z)) for x, y in pts] for pts, z in rings]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((a[k], a[m], b[m], b[k]))
    if cap_start:
        bm.faces.new(vs[0][::-1])
    if cap_z is None:
        bm.faces.new(vs[-1])
    else:
        pts = rings[-1][0]
        c = bm.verts.new(F.at(sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, cap_z))
        for k in range(n):
            bm.faces.new((vs[-1][k], vs[-1][(k + 1) % n], c))


def shifted(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


def padded(F, tag, r=0.010, edge=0.006, bulge=0.004, belly=0.0, w=None, h=None, d=None):
    """A filled nylon pouch: rounded plan, rolled front edge, front face bulging by `bulge`,
    walls swelling by `belly` at mid-depth."""
    w, h, d = w or F.w, h or F.h, d or F.d
    edge = min(edge, d * 0.45)
    bm = bmesh.new()
    if tag == "low":
        rings = [(outline(w, h, r, 1), 0.0),
                 (outline(w + belly, h + belly, r, 1), d - edge),
                 (outline(w - edge * 1.5, h - edge * 1.5, r * 0.8, 1), d)]
    else:
        rings = [(outline(w, h, r, 8), 0.0)]
        for q in (0.25, 0.5, 0.75):
            rings.append((outline(w + belly * math.sin(math.pi * q * 0.62) , h + belly * math.sin(math.pi * q * 0.62), r, 8), (d - edge) * q))
        for q in range(0, 6):
            a = math.radians(90 * q / 5)
            ins = edge * 1.5 * (1 - math.cos(a))
            rings.append((outline(w + belly - ins, h + belly - ins, r, 8), d - edge + edge * math.sin(a)))
        for q in (0.8, 0.6, 0.4, 0.2):
            rings.append((outline((w - edge * 1.5) * q, (h - edge * 1.5) * q, r * q, 8), d + bulge * (1 - q ** 2.4)))
    loft(bm, F, rings, cap_z=d + bulge)
    return bm


def slab(F, x, y, w, h, z0, z1, r=0.002, seg=2, edge=0.0008, squash=1.0):
    """A small rounded plate on the face of F (strap, tab, label, buckle body)."""
    bm = bmesh.new()
    loft(bm, F, [(shifted(outline(w, h, r, seg), x, y), z0),
                 (shifted(outline(w, h, r, seg), x, y), z1 - edge),
                 (shifted(outline(w - 2 * edge, h - 2 * edge, r, seg), x, y), z1)])
    return bm


def webbing(point, width, rows, pitch=0.038, tape=0.025, lift=0.0028, step=0.002):
    """Rows of webbing tape sewn down every `pitch`: between the bar tacks the tape stands off the
    fabric. point(x, v, lift) gives the surface; rows are the v of each tape's centre."""
    bm = bmesh.new()
    n = max(8, int(width / step))
    for v in rows:
        prev = None
        for i in range(n + 1):
            x = (i / n - 0.5) * width
            q = abs(((x / pitch + 0.5) % 1.0) - 0.5) * 2          # 0 mid-loop, 1 at the bar tack
            up = lift * (1 - max(0.0, (q - 0.72) / 0.28) ** 2 * 0.85)
            col = [bm.verts.new(point(x, v + dy, z)) for dy, z in
                   ((-tape / 2, -0.001), (-tape / 2, up * 0.75), (-tape / 2 + 0.0015, up), (0, up * 1.04),
                    (tape / 2 - 0.0015, up), (tape / 2, up * 0.75), (tape / 2, -0.001))]
            if prev:
                for a, b, c, d in zip(prev, prev[1:], col[1:], col):
                    bm.faces.new((a, b, c, d))
            prev = col
    return bm


def seam(points, normals, width=0.0016, height=0.0009):
    """A raised row of stitching following points."""
    bm = bmesh.new()
    prev = None
    for k, (p, n) in enumerate(zip(points, normals)):
        t = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        s = t.cross(n).normalized()
        q = height * (0.45 + 0.55 * (k % 3 > 0))
        col = [bm.verts.new(p - s * width - n * 0.0004), bm.verts.new(p + n * q), bm.verts.new(p + s * width - n * 0.0004)]
        if prev:
            for a, b, c, d in zip(prev, prev[1:], col[1:], col):
                bm.faces.new((a, b, c, d))
        prev = col
    return bm


def frame_seam(F, w, h, z, inset=0.005, dx=0.0, dy=0.0, step=0.0025):
    """Stitch line around the front face of a pouch."""
    pts = shifted(outline(w - 2 * inset, h - 2 * inset, 0.006, 4), dx, dy)
    path = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        k = max(1, int(math.dist(a, b) / step))
        path += [F.at(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k, z) for i in range(k)]
    path.append(path[0])
    return seam(path, [F.n] * len(path))


def zipper(F, x0, x1, y, z, tooth=0.0032):
    """Zip: tape groove edges, teeth and a pull tab."""
    bm = slab(F, (x0 + x1) / 2, y, x1 - x0, 0.012, z - 0.001, z + 0.0008, r=0.001, seg=1)
    n = int((x1 - x0) / tooth)
    for i in range(n):
        t = slab(F, x0 + (i + 0.5) * tooth, y + (0.0008 if i % 2 else -0.0008), tooth * 0.62, 0.0045, z, z + 0.0022,
                 r=0.0005, seg=1)
        me = bpy.data.meshes.new("_t")
        t.to_mesh(me)
        t.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return bm


def tube_bm(pts, radius, sides, flat=1.0, hint=UP):
    bm = bmesh.new()
    rings = []
    ref = hint
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = ref - t * ref.dot(t)
        if a.length < 1e-4:
            a = V((1, 0, 0)) - t * t.x
        a.normalize()
        ref = a
        b = t.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * i / sides) * flat + b * math.sin(2 * math.pi * i / sides)) * radius)
                      for i in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(sides):
            m = (i + 1) % sides
            bm.faces.new((r0[i], r0[m], r1[m], r1[i]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return bm


# ------------------------------------------------------------------ parts
def detail_pouches(ob, M):
    """Belt pouches: padded body, wrapped flap, side-release buckle on a strap, seams, webbing."""
    for name in ("front_l", "front_r", "rear_l", "rear_r", "ifak"):
        if f"pouch_{name}_low" not in bpy.data.objects:
            continue
        body, flap, buckle = (ob(f"pouch_{name}{p}_low") for p in ("", "_flap", "_buckle"))
        Fb, Ff, Fk = Frame(body), Frame(flap), Frame(buckle)
        for tag in ("low", "high"):
            b, f, k = (ob(f"pouch_{name}{p}_{tag}") for p in ("", "_flap", "_buckle"))
            replace(b, padded(Fb, tag, r=0.012, edge=0.008, bulge=0.002, belly=0.004), 50)
            replace(f, padded(Ff, tag, r=0.010, edge=0.0025, bulge=0.0022, d=0.008), 50)
            replace(k, padded(Fk, tag, r=0.005, edge=0.003, bulge=0.0008, w=0.026, h=0.030, d=0.009), 35)
        hi = ob(f"pouch_{name}_high")
        add(hi, frame_seam(Fb, Fb.w, Fb.h, Fb.d + 0.0002, inset=0.008))
        low_y = -Fb.h / 2 + 0.030
        add(hi, webbing(lambda x, v, z: Fb.at(x, v, Fb.d + 0.0012 + z), Fb.w - 0.018, [low_y], tape=0.022, lift=0.0022))
        fh = ob(f"pouch_{name}_flap_high")
        add(fh, frame_seam(Ff, Ff.w, Ff.h, 0.0088, inset=0.005))
        add(fh, slab(Ff, 0, 0.004, 0.024, Ff.h - 0.012, 0.007, 0.0118, r=0.001), M["web"])
        kh = ob(f"pouch_{name}_buckle_high")
        for x in (-0.0075, 0.0075):
            add(kh, slab(Fk, x, 0.0, 0.0035, 0.018, 0.008, 0.0112, r=0.0015))
        add(kh, slab(Fk, 0, 0.0105, 0.020, 0.003, 0.008, 0.0112, r=0.001))


def detail_chest(ob, M):
    """Magazine pouches, magazines, admin pouch, patch, radio, dangler."""
    for i in range(3):
        F = Frame(ob(f"mag_pouch_{i}_low"))
        for tag in ("low", "high"):
            replace(ob(f"mag_pouch_{i}_{tag}"), padded(F, tag, r=0.010, edge=0.009, bulge=0.003, w=F.w - 0.004), 50)
        hi = ob(f"mag_pouch_{i}_high")
        add(hi, frame_seam(F, F.w, F.h, F.d + 0.0008, inset=0.009))
        add(hi, webbing(lambda x, v, z, F=F: F.at(x, v, F.d + 0.0018 + z), F.w - 0.020, [-0.034, 0.004], tape=0.022, lift=0.0024))
        add(hi, slab(F, 0, F.h / 2 - 0.013, F.w - 0.014, 0.015, F.d, F.d + 0.0034, r=0.002))          # bound top edge
        # Magazine: tapered body with ribs, feed-side lip and a wider floor plate on top (carried
        # floor plate up).
        G = Frame(ob(f"magazine_{i}_low"))
        lean, sink = ((5.5, -0.013), (-3.0, 0.008), (4.5, -0.004))[i]          # seated by hand, not by a jig
        a = math.radians(lean)
        G.s, G.u = G.s * math.cos(a) + G.u * math.sin(a), G.u * math.cos(a) - G.s * math.sin(a)
        G.o = G.o + G.u * sink
        for tag in ("low", "high"):
            o = ob(f"magazine_{i}_{tag}")
            seg = 1 if tag == "low" else 5
            bm = bmesh.new()
            top = G.h / 2
            A = Frame.__new__(Frame)                                # loft along the magazine's height
            A.o, A.s, A.u, A.n = G.at(0, 0, G.d / 2), G.s, G.n, G.u
            loft(bm, A, [(outline(0.056, 0.023, 0.005, seg), -top), (outline(0.056, 0.023, 0.005, seg), top - 0.017),
                         (outline(0.061, 0.027, 0.006, seg), top - 0.014), (outline(0.061, 0.027, 0.006, seg), top - 0.003),
                         (outline(0.055, 0.022, 0.005, seg), top)])
            replace(o, bm, 35)
        o = ob(f"magazine_{i}_high")
        for x in (-0.018, -0.006, 0.006, 0.018):
            add(o, slab(G, x, -0.010, 0.0055, 0.046, G.d - 0.002, G.d + 0.0012, r=0.002))
        loop = [G.at(math.cos(a) * 0.011, G.h / 2 - 0.002 + math.sin(a) * 0.016, G.d / 2)
                for a in (math.radians(180 * k / 6) for k in range(7))]
        for tag, sides in (("low", 4), ("high", 10)):
            add(ob(f"magazine_{i}_{tag}"), tube_bm(loop, 0.0032, sides, hint=G.n), M["web"])           # pull loop

    F = Frame(ob("admin_pouch_low"))
    P = Frame(ob("patch_panel_low"))
    for tag in ("low", "high"):
        replace(ob(f"admin_pouch_{tag}"), padded(F, tag, r=0.010, edge=0.007, bulge=0.002), 50)
        replace(ob(f"patch_panel_{tag}"), padded(P, tag, r=0.004, edge=0.001, bulge=0.0006, d=0.0046), 50)
    hi = ob("admin_pouch_high")
    add(hi, frame_seam(F, F.w, F.h, F.d + 0.0006, inset=0.007))
    add(hi, zipper(F, -F.w / 2 + 0.012, F.w / 2 - 0.012, F.h / 2 - 0.0065, F.d - 0.0005), M["hard"])
    add(ob("patch_panel_high"), frame_seam(P, P.w, P.h, 0.0052, inset=0.003))

    F = Frame(ob("dangler_low"))
    for tag in ("low", "high"):
        replace(ob(f"dangler_{tag}"), padded(F, tag, r=0.020, edge=0.013, bulge=0.004, belly=0.004), 50)
    hi = ob("dangler_high")
    add(hi, frame_seam(F, F.w, F.h, F.d + 0.001, inset=0.014))
    add(hi, zipper(F, -F.w / 2 + 0.018, F.w / 2 - 0.018, F.h / 2 - 0.030, F.d + 0.0022), M["hard"])
    add(hi, slab(F, 0, -0.018, 0.100, 0.044, F.d + 0.002, F.d + 0.0052, r=0.003), M["patch"])

    F = Frame(ob("radio_handset_low"))
    for tag in ("low", "high"):
        o = ob(f"radio_handset_{tag}")
        replace(o, padded(F, tag, r=0.009, edge=0.005, bulge=0.001), 40)
        ant = [F.at(-0.014, F.h / 2 - 0.004, 0.012), F.at(-0.014, F.h / 2 + 0.020, 0.012), F.at(-0.014, F.h / 2 + 0.062, 0.010)]
        add(o, tube_bm(ant, 0.0042, 5 if tag == "low" else 14, hint=F.n))
        # coiled lead from the handset down to the plate edge
        n = 8 if tag == "low" else 60
        cord = [F.at(0.012 + 0.020 * math.sin(math.pi * q) + 0.004 * q, -F.h / 2 + 0.004 - 0.085 * q, 0.008 - 0.002 * q)
                for q in (k / n for k in range(n + 1))]
        add(o, tube_bm(cord, 0.0036, 4 if tag == "low" else 10, hint=F.n))
    hi = ob("radio_handset_high")
    for k in range(6):
        add(hi, slab(F, 0, 0.004 - k * 0.005, 0.028, 0.0022, F.d - 0.001, F.d + 0.0022, r=0.0008, seg=1))
    add(hi, slab(F, 0, 0.022, 0.018, 0.012, F.d - 0.001, F.d + 0.003, r=0.004))


def detail_carrier(ob, M, plates, band, tree_of):
    """Webbing rows on the back plate, front plate top and cummerbund; bound edges; strap adjusters."""
    fp, bp = plates["front", "high"], plates["back", "high"]
    bpt = lambda x, v, z: bp.face(x, v, z)[0]      # noqa: E731
    fpt = lambda x, v, z: fp.face(x, v, z)[0]      # noqa: E731
    top = bp.h / 2
    rows = [top - 0.115 - k * 0.0335 for k in range(6)]
    add(ob("plate_back_high"), webbing(bpt, 0.228, rows, lift=0.0040), M["carrier"])
    # The rows stand proud in the game mesh too (review 05c-1): plain raised tapes, tacked at the ends.
    lb = plates["back", "low"]
    tapes = bmesh.new()
    for v in rows:
        prev = None
        for i in range(7):
            x, z = (i / 6 - 0.5) * 0.228, 0.0 if i in (0, 6) else 0.0034
            col = [tapes.verts.new(lb.face(x, v + dy, q)[0]) for dy, q in ((-0.0125, -0.001), (-0.0115, z), (0.0115, z), (0.0125, -0.001))]
            if prev:
                for a, b, c, d in zip(prev, prev[1:], col[1:], col):
                    tapes.faces.new((a, b, c, d))
            prev = col
    add(ob("plate_back_low"), tapes, M["carrier"])
    if M["patch"]:
        add(ob("plate_back_high"), _panel(bpt, 0.150, 0.050, top - 0.062, 0.0030), M["patch"])
    add(ob("plate_front_high"), webbing(fpt, 0.170, [fp.h / 2 - 0.030], tape=0.022), M["carrier"])
    for pl, pt in ((bp, bpt), (fp, fpt)):
        edge, nrm = [], []
        for x, v in _border(pl):
            p, n = pl.face(x, v)
            edge.append(p)
            nrm.append(n)
        add(ob("plate_back_high" if pl is bp else "plate_front_high"), seam(edge, nrm, 0.0022, 0.0014))
    # drag handle: a loop of webbing at the top of the back plate
    for tag, sides in (("low", 4), ("high", 12)):
        b = plates["back", tag]
        n = 6 if tag == "low" else 24
        pts = [b.face((q - 0.5) * 0.085, top - 0.018, 0.002 + 0.016 * math.sin(math.pi * q) ** 0.6)[0] for q in (k / n for k in range(n + 1))]
        add(ob(f"plate_back_{tag}"), tube_bm(pts, 0.011, sides, flat=0.28, hint=b.n), M["web"])

    # cummerbund: three rows of webbing around the panel
    cb = ob("cummerbund_high")
    ct = tree_of([cb])
    zs = [(cb.matrix_world @ v.co).z for v in cb.data.vertices]
    z0, z1 = min(zs), max(zs)
    cy = -0.035

    def ring(ang_len, v, z):
        a = ang_len / 0.17
        d = V((math.sin(a), -math.cos(a), 0))
        c = V((0, cy, v))
        hit, _, _, _ = ct.ray_cast(c + d * 0.4, -d, 0.4)
        return (hit if hit is not None else c + d * 0.17) + d * z
    add(cb, webbing(ring, 2 * math.pi * 0.17, [z0 + (z1 - z0) * q for q in (0.17, 0.50, 0.83)]), M["carrier"])

    for side in "lr":
        for tag in ("low", "high"):
            st = ob(f"shoulder_strap_{side}_{tag}")
            t = tree_of([st])
            sx = 1 if side == "l" else -1
            for ang, h in ((32, 0.036), (150, 0.034)):       # front adjuster buckle, back quick release
                a = math.radians(ang)
                d = V((0, -math.cos(a), math.sin(a)))
                c = V((sx * 0.122, cy, 1.40))
                hit, n, _, _ = t.ray_cast(c + d * 0.4, -d, 0.4)
                if hit is None:
                    continue
                F = Frame.__new__(Frame)
                F.n = n if n.dot(d) > 0 else -n
                F.s = (V((1, 0, 0)) - F.n * F.n.x).normalized()
                F.u = F.n.cross(F.s).normalized()
                F.o, F.w, F.h, F.d = hit - F.n * 0.002, 0.054, h, 0.009
                add(st, padded(F, tag, r=0.006, edge=0.003, bulge=0.0006), M["hard"], 35)
                if tag == "high":
                    for y in (-h * 0.22, h * 0.22):
                        add(st, slab(F, 0, y, 0.038, 0.004, 0.0085, 0.0118, r=0.001), M["hard"])


def _border(pl, inset=0.007, step=0.003):
    """Points just inside the plate's outline (the top corners follow the shooter's cut)."""
    w, h = pl.w / 2 - inset, pl.h / 2 - inset
    c = [(-w, -h), (w, -h), (w, h), (-w, h), (-w, -h)]
    for (x0, y0), (x1, y1) in zip(c, c[1:]):
        n = int(math.dist((x0, y0), (x1, y1)) / step)
        for k in range(n):
            yield x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n


def _panel(point, w, h, v, lift, n=24):
    """A flat fabric panel (hook-and-loop) following a curved face."""
    bm = bmesh.new()
    grid = [[bm.verts.new(point((i / n - 0.5) * w, v + (j / 6 - 0.5) * h, lift if 0 < i < n and 0 < j < 6 else -0.0005))
             for j in range(7)] for i in range(n + 1)]
    for a, b in zip(grid, grid[1:]):
        for j in range(6):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    return bm


def detail_boots(ob, M, tree_of, sole_bottom, sole_top):
    """Laces over the tongue, hooks, panel seams, toe cap, heel counter, sole lugs and welt."""
    lo, hi = ob("boots_low"), ob("boots_high")
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    bm.normal_update()
    vs = [hi.matrix_world @ v.co for v in bm.verts]
    box = {}
    for sx in (1, -1):
        foot = [p for p in vs if p.x * sx > 0]
        low = [p for p in foot if p.z < 0.05]
        shaft = [p for p in foot if p.z > 0.13]
        box[sx] = (min(p.y for p in low), max(p.y for p in low), sum(p.x for p in low) / len(low),
                   sum(p.x for p in shaft) / len(shaft), sum(p.y for p in shaft) / len(shaft), max(p.z for p in foot))
    g = lambda x, s: math.exp(-(x / s) ** 2)      # noqa: E731
    for v, p in zip(bm.verts, vs):
        sx = 1 if p.x > 0 else -1
        toe, heel, fx, axx, axy, top = box[sx]
        t = (p.y - toe) / (heel - toe)                   # 0 toe, 1 heel
        q = max(0.0, min(1.0, (p.z - 0.05) / 0.10))
        cx = fx + (axx - fx) * q
        off = abs(p.x - cx)
        front = p.y < axy
        dz = 0.0
        dz += 0.0022 * g(t - (0.24 + (p.z - 0.02) * 0.9), 0.012)                    # toe-cap seam
        dz += 0.0014 if t < 0.24 + (p.z - 0.02) * 0.9 else 0.0                      # toe-cap overlay
        if t > 0.80 - (p.z - 0.03) * 0.8 and p.z < 0.10:
            dz += 0.0018                                                            # heel counter
        if front and p.z > 0.07:
            dz -= 0.0032 * (1 if off < 0.017 else 0) - 0.0026 * g(off - 0.0235, 0.004)   # tongue trough, eyelet facing edge
        for zz in (0.108, 0.150):
            dz += 0.0016 * g(p.z - zz - (0.012 if front else 0.0), 0.0022)          # ankle and shaft panel seams
        for zz in (top - 0.010, top - 0.022, top - 0.034):
            dz -= 0.0016 * g(p.z - zz, 0.0018) * (0.0 if front and off < 0.024 else 1.0)  # padded collar quilting
        crease = 0.5 + 0.5 * math.sin(t * 95.0 + p.x * 40)
        dz -= 0.0018 * crease * g(t - 0.40, 0.055) * (1.0 if p.z > 0.045 else 0.0)  # flex creases behind the toes
        v.co += v.normal * dz
    bm.to_mesh(hi.data)
    bm.free()

    # Padded collar: the shaft ends in a soft roll, in the game mesh too.
    for o in (lo, hi):
        o.data.update()
        nrm = [v.normal.copy() for v in o.data.vertices]
        for v, k in zip(o.data.vertices, nrm):
            p = o.matrix_world @ v.co
            top = box[1 if p.x > 0 else -1][5]
            v.co += k * 0.0030 * g(p.z - (top - 0.012), 0.012)
        o.data.update()

    tree = tree_of([lo])
    for sx in (1, -1):
        toe, heel, fx, axx, axy, top = box[sx]

        def front_pt(x, z, lift):
            """Surface point on the front of the boot at height z, x off its centre line."""
            q = max(0.0, min(1.0, (z - 0.05) / 0.10))
            cx = fx + (axx - fx) * q
            o = V((cx + x, axy + 0.02, z - 0.035 if z < 0.105 else z))
            d = V((0, -1, 0.62 if z < 0.105 else 0.05)).normalized()
            hit, n, _, _ = tree.ray_cast(o + d * 0.3, -d, 0.3)
            if hit is None:
                return None
            n = n if n.dot(d) > 0 else -n
            return hit + n * lift
        zs = [0.070, 0.083, 0.097, 0.112, 0.128, 0.144, 0.160, 0.176]
        zs = [z for z in zs if z < top - 0.012]
        for tag, steps, sides in (("low", 3, 3), ("high", 14, 8)):
            o = lo if tag == "low" else hi
            for k, z in enumerate(zs):
                z2 = zs[k + 1] if k + 1 < len(zs) else z
                ends = ((-1, z, 1, z2), (1, z, -1, z2)) if k + 1 < len(zs) else ((-1, z, 1, z),)
                for x0, za, x1, zb in ends:
                    pts = []
                    for i in range(steps + 1):
                        q = i / steps
                        p = front_pt((x0 + (x1 - x0) * q) * 0.026, za + (zb - za) * q, 0.0022 + 0.0014 * math.sin(math.pi * q))
                        if p is not None:
                            pts.append(p)
                    if len(pts) > 1:
                        add(o, tube_bm(pts, 0.0031, sides), M["hard"])
        # bow at the top hook
        c = front_pt(0.0, zs[-1], 0.004)
        if c is not None:
            for s in (-1, 1):
                loop = [c + V((s * 0.024 * math.sin(math.pi * q), -0.006 * math.sin(math.pi * q), -0.030 * q * (1.15 - 0.35 * q)))
                        for q in (0.0, 0.25, 0.5, 0.75, 1.0)]
                add(lo, tube_bm(loop, 0.0028, 3), M["hard"])
                add(hi, tube_bm(loop, 0.0028, 8), M["hard"])

    # Soles: lugs around the edge (low, so the profile is not a flat slab) and across the tread.
    for side, sx in (("l", 1), ("r", -1)):
        s_lo, s_hi = ob(f"boot_sole_{side}"), ob(f"boot_sole_{side}_high")
        pts = [s_lo.matrix_world @ v.co for v in s_lo.data.vertices]
        # The welt ring: the highest vertex of each column (the tread ring has the same outline 2 cm lower).
        tops = {}
        for p in pts:
            k = (round(p.x, 4), round(p.y, 4))
            if k not in tops or p.z > tops[k].z:
                tops[k] = p
        rim = [p for p in tops.values() if p.z > sole_top]
        c = sum(rim, V()) / len(rim)
        rim.sort(key=lambda p: math.atan2(p.y - c.y, p.x - c.x))
        n = len(rim)
        for k in range(0, n, 2):
            a, b = rim[k], rim[(k + 1) % n]
            if (b - a).length > 0.05 or (b - a).length < 0.004:
                continue
            F = Frame.__new__(Frame)
            F.s = V((b.x - a.x, b.y - a.y, 0)).normalized()
            F.u = UP
            F.n = F.s.cross(UP).normalized()
            m = (a + b) / 2
            if F.n.dot(m - c) < 0:
                F.n = -F.n
            lift = m.z - (sole_top + 0.004)
            F.o = V((m.x, m.y, sole_bottom + 0.0095 + lift)) - F.n * 0.005
            F.w, F.h, F.d = (b - a).length * 0.95, 0.018, 0.0065
            bm = bmesh.new()
            loft(bm, F, [(outline(F.w, F.h, 0.002, 1), 0.0), (outline(F.w * 0.86, F.h * 0.92, 0.002, 1), F.d)], cap_start=False)
            me = bpy.data.meshes.new("_lug")
            bm.to_mesh(me)
            add(s_lo, bm)
            h2 = bmesh.new()
            h2.from_mesh(me)
            bpy.data.meshes.remove(me)
            add(s_hi, h2)
        # welt stitching on the high sole
        loop = rim + rim[:1]
        path = [a.lerp(b, i / 6) + V((0, 0, 0.0006)) for a, b in zip(loop, loop[1:]) for i in range(6)]
        add(s_hi, seam(path, [UP] * len(path), 0.0012, 0.0010))


def detail_knees(ob, M, dome_info):
    """Knee caps: a stepped shell with a raised centre plate, side ribs and strap slots."""
    for side in dome_info:
        hi = ob(f"kneepad_{side}_high")
        c, u, s, n, w, h = dome_info[side]
        bm = bmesh.new()
        bm.from_mesh(hi.data)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
        bm.normal_update()
        for v in bm.verts:
            p = hi.matrix_world @ v.co - c
            x, y = p.dot(s) / (w / 2), p.dot(u) / (h / 2)
            r = (abs(x) ** 3.2 + abs(y) ** 3.2) ** (1 / 3.2)
            d = 0.0026 * _st(0.60, 0.56, r) - 0.0016 * math.exp(-((r - 0.64) / 0.03) ** 2)
            d += 0.0020 * _st(0.84, 0.88, r)
            if 0.66 < r < 0.82:
                d += 0.0004 * (1 if math.sin(math.atan2(y, x) * 14) > 0.2 else -0.4)
            if r < 0.5:
                d -= 0.0005 * (1 if abs(((y * 5.0) % 1.0) - 0.5) < 0.12 else 0)
            for rx in (-0.66, 0.66):                         # rivets that hold the straps
                for ry in (-0.62, 0.62):
                    q = math.hypot((x - rx) * w / 2, (y - ry) * h / 2)
                    d += 0.0022 * _st(0.0052, 0.0036, q) - 0.0008 * math.exp(-((q - 0.0062) / 0.0011) ** 2)
            v.co += v.normal * d
        bm.to_mesh(hi.data)
        bm.free()


def _st(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def detail_helmet(ob, M, shell, rim_theta):
    """Shell relief and vents, rail slots and screws, night-vision mount, cup relief."""
    hi = ob("helmet_shell_high")
    c = shell.c
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    bm.normal_update()
    g = lambda x, s: math.exp(-(x / s) ** 2)       # noqa: E731
    for v in bm.verts:
        d = (hi.matrix_world @ v.co) - c
        th = math.degrees(math.asin(max(-1, min(1, d.normalized().z))))
        ph = math.degrees(math.atan2(d.x, -d.y))
        e = th - rim_theta(ph)
        z = 0.0
        z += 0.0016 * g(e - 1.6, 1.0)                                               # rolled rim trim
        a = abs(ph)
        z += 0.0013 * _st(24, 26, a) * _st(150, 146, a) * _st(14, 16, e) * _st(62, 58, th)   # raised side cover panel
        z += 0.0009 * g(a - 31 + (th - 40) * 0.15, 1.3) * _st(12, 18, e)             # cover seams
        z += 0.0009 * g(a - 128, 1.8) * _st(12, 18, e)
        z -= 0.0022 * g(a - 88, 2.4) * g(th - 56, 2.0) + 0.0022 * g(a - 60, 2.2) * g(th - 60, 1.8)   # vents
        v.co += v.normal * z
    bm.to_mesh(hi.data)
    bm.free()

    for sx, side in ((1, "l"), (-1, "r")):
        o = ob(f"helmet_rail_{side}_high")
        for ph in range(58, 146, 11):
            p, d = shell.at(sx * ph, rim_theta(ph) + 7.0, 0.0066)
            F = _tangent(p, d)
            add(o, slab(F, 0, 0, 0.0125, 0.0085, -0.001, 0.0026, r=0.0025), M["hard"])
        for ph in (54, 146):
            p, d = shell.at(sx * ph, rim_theta(ph) + 8.0, 0.0066)
            add(o, slab(_tangent(p, d), 0, 0, 0.008, 0.008, -0.001, 0.0030, r=0.0039, seg=5), M["hard"])
        # bungee retention loops from the rail toward the crown
        for tag, n, sides in (("low", 4, 3), ("high", 20, 8)):
            pts = [shell.at(sx * (72 - 12 * q), rim_theta(72) + 11 + 22 * q, 0.0008)[0] for q in (k / n for k in range(n + 1))]
            add(ob(f"helmet_rail_{side}_{tag}"), tube_bm(pts, 0.0018, sides), M["web"])
        # ear cup: raised rim, centre boss and ribs
        cup = ob(f"headset_cup_{side}_high")
        ps = [cup.matrix_world @ v.co for v in cup.data.vertices]
        ctr = sum(ps, V()) / len(ps)
        X = V((sx, 0, 0))
        tip = max(p.x * sx for p in ps)
        F = Frame.__new__(Frame)
        F.s, F.u, F.n = X.cross(UP).normalized(), UP, X
        F.o = V((sx * (tip - 0.004), ctr.y, ctr.z))
        add(cup, slab(F, 0, 0, 0.034, 0.040, -0.001, 0.0052, r=0.010, seg=5))
        for y in (-0.009, 0.0, 0.009):
            add(cup, slab(F, 0, y, 0.022, 0.0028, 0.004, 0.0068, r=0.001, seg=1))

    F = Frame(ob("helmet_nvg_mount_low"))
    for tag in ("low", "high"):
        o = ob(f"helmet_nvg_mount_{tag}")
        replace(o, padded(F, tag, r=0.005, edge=0.004, bulge=0.0006, w=0.032, h=0.042), 35)
        A = Frame.__new__(Frame)
        A.s, A.u, A.n = F.s, F.u, F.n
        for y, z, w, h, d in ((0.026, 0.014, 0.022, 0.026, 0.016), (0.044, 0.010, 0.030, 0.016, 0.012)):   # folded-up arm and its head
            A.o, A.w, A.h, A.d = F.at(0, y, z - 0.004), w, h, d
            add(o, padded(A, tag, r=0.004, edge=0.003, bulge=0.0004), None, 35)
    hi = ob("helmet_nvg_mount_high")
    for y in (-0.010, 0.006):
        add(hi, slab(F, 0, y, 0.018, 0.004, F.d - 0.001, F.d + 0.0024, r=0.0012))
    for x in (-0.011, 0.011):
        add(hi, slab(F, x, -0.013, 0.0052, 0.0052, F.d - 0.001, F.d + 0.0028, r=0.0025, seg=5))


def _tangent(p, n):
    F = Frame.__new__(Frame)
    F.n = n.normalized()
    F.s = UP.cross(F.n).normalized()
    F.u = F.n.cross(F.s).normalized()
    F.o, F.w, F.h, F.d = p, 0, 0, 0
    return F


def detail_holster(ob, M):
    """One moulded shell that tapers from the trigger guard to the muzzle, with an open mouth, a
    retention hood over it and a backing plate (review 05c-1: it was three stacked blocks)."""
    B = Frame(ob("holster_shell_low"))
    O = B.at(0.007, 0.0785, 0)                     # origin of the holster frame in 03_gear.build_holster
    at = lambda s, u, n: O + B.s * s + B.u * u + B.n * n      # noqa: E731
    A = Frame.__new__(Frame)                       # lofts run down the holster: x forward, y outward
    A.o, A.s, A.u, A.n = O, B.s, B.n, -B.u
    # depth below the slide top, rear edge, front edge, back, face, corner radius
    form = [(0.012, 0.000, 0.038, 0.004, 0.045, 0.009), (0.036, -0.006, 0.039, 0.003, 0.046, 0.010),
            (0.050, -0.040, 0.039, 0.002, 0.047, 0.012), (0.060, -0.047, 0.039, 0.002, 0.048, 0.013),
            (0.086, -0.046, 0.038, 0.002, 0.048, 0.013), (0.104, -0.034, 0.0375, 0.002, 0.047, 0.012),
            (0.122, -0.016, 0.037, 0.003, 0.046, 0.011), (0.145, -0.009, 0.036, 0.003, 0.045, 0.011),
            (0.196, -0.006, 0.034, 0.005, 0.042, 0.010), (0.204, -0.001, 0.029, 0.010, 0.037, 0.007)]

    def ring(k, seg, grow=0.0):
        z, a, b, c, d, r = k
        return shifted(outline(b - a + 2 * grow, d - c + 2 * grow, r, seg), (a + b) / 2, (c + d) / 2)

    def between(n):
        out = []
        for a, b in zip(form, form[1:]):
            for q in range(n):
                f = q / n
                f = f * f * (3 - 2 * f) * 0.5 + f * 0.5
                out.append(tuple(x + (y - x) * f for x, y in zip(a, b)))
        return out + [form[-1]]
    for tag, seg, n in (("low", 2, 1), ("high", 8, 5)):
        bm = bmesh.new()
        body = [(ring(k, seg), k[0]) for k in between(n)]
        lip = form[0]
        mouth = [(ring(lip, seg, -0.0035), 0.045), (ring(lip, seg, -0.0035), 0.0125), (ring(lip, seg, -0.0015), 0.0112)]
        loft(bm, A, mouth + body)                  # floor of the mouth, inner wall, lip, outside
        replace(ob(f"holster_shell_{tag}"), bm, 40)
        P = Frame.__new__(Frame)
        P.o, P.s, P.u, P.n, P.w, P.h, P.d = at(-0.004, -0.098, -0.001), B.s, B.u, B.n, 0.104, 0.142, 0.0055
        replace(ob(f"holster_channel_{tag}"), padded(P, tag, r=0.016, edge=0.002, bulge=0.0), 40)
        k = 7 if tag == "low" else 28
        arch = []
        for q in range(k + 1):
            a = math.pi * q / k
            arch.append(at(0.019, -0.030 + 0.036 * math.sin(a) ** 0.7, 0.0255 + 0.0225 * math.cos(a)))
        replace(ob(f"holster_hood_{tag}"), tube_bm(arch, 0.0165, 6 if tag == "low" else 14, flat=0.20, hint=B.n), 40)
    hi = ob("holster_shell_high")
    Q = Frame.__new__(Frame)
    Q.s, Q.u, Q.n = B.s, B.u, B.n
    Q.o = at(-0.008, -0.073, 0.0475)
    add(hi, slab(Q, 0, 0, 0.050, 0.026, -0.001, 0.0022, r=0.011, seg=6))              # trigger-guard boss
    Q.o = at(0.0145, -0.160, 0.0435)
    for x in (-0.0075, 0.0075):
        add(hi, slab(Q, x, 0, 0.0045, 0.056, -0.001, 0.0030, r=0.002, seg=4))           # stiffening ribs
    for s, u in ((0.031, -0.045), (0.029, -0.112), (-0.038, -0.055)):
        Q.o = at(s, u, 0.0465)
        add(hi, slab(Q, 0, 0, 0.0075, 0.0075, -0.002, 0.0024, r=0.0036, seg=5), M["hard"])
    Q.o = at(0.019, -0.027, 0.0495)
    add(ob("holster_hood_high"), slab(Q, 0, 0, 0.010, 0.010, -0.002, 0.0026, r=0.0049, seg=6), M["hard"])
    hp = ob("holster_channel_high")
    for s in (-0.048, 0.041):
        for u in (-0.038, -0.158):
            Q.o = at(s, u, 0.0045)
            add(hp, slab(Q, 0, 0, 0.007, 0.007, -0.002, 0.0022, r=0.0034, seg=5), M["hard"])
    for n in ("holster_buckle_0", "holster_buckle_1", "holster_hanger_buckle", "belt_buckle"):
        if f"{n}_low" not in bpy.data.objects:         # a sash covers the belt buckle
            continue
        F = Frame(ob(f"{n}_low"))
        for tag in ("low", "high"):
            replace(ob(f"{n}_{tag}"), padded(F, tag, r=0.006, edge=0.0035, bulge=0.0008), 35)
        hi = ob(f"{n}_high")
        for x in (-0.33, 0.33):
            add(hi, slab(F, x * F.w, 0, F.w * 0.13, F.h * 0.62, F.d - 0.001, F.d + 0.0026, r=0.002))
        add(hi, slab(F, 0, 0, F.w * 0.26, F.h * 0.40, F.d - 0.001, F.d + 0.0020, r=0.003))


def detail_belt(ob, M, tree_of, hips_y):
    b = ob("belt_high")
    t = tree_of([b])
    zs = [(b.matrix_world @ v.co).z for v in b.data.vertices]
    z0, z1 = min(zs), max(zs)

    def ring(length, v, z):
        a = length / 0.17
        d = V((math.sin(a), -math.cos(a), 0))
        c = V((0, hips_y, v))
        hit, _, _, _ = t.ray_cast(c + d * 0.4, -d, 0.4)
        return (hit if hit is not None else c + d * 0.17) + d * z
    add(b, webbing(ring, 2 * math.pi * 0.17, [(z0 + z1) / 2], tape=0.040, lift=0.0030))


def detail_gloves(ob, M):
    """Knuckle guard relief (moulded finger segments)."""
    for side in "lr":
        hi = ob(f"knuckle_guard_{side}_high")
        ps = [hi.matrix_world @ v.co for v in hi.data.vertices]
        c = sum(ps, V()) / len(ps)
        ext = sorted(ps, key=lambda p: (p - c).length)[-1] - c
        s = ext.normalized()
        half = max(abs((p - c).dot(s)) for p in ps)
        bm = bmesh.new()
        bm.from_mesh(hi.data)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
        bm.normal_update()
        for v in bm.verts:
            x = ((hi.matrix_world @ v.co) - c).dot(s) / half
            v.co += v.normal * (0.0032 * abs(math.sin((x + 1) * 2 * math.pi)) ** 0.7 - 0.0014)
        bm.to_mesh(hi.data)
        bm.free()


def build(ctx):
    """ctx: ob lookup by name, M materials, plates, shell, rim_theta, tree_of, band, dome_info, …"""
    ob = lambda n: bpy.data.objects[n]             # noqa: E731
    M = ctx["mats"]
    detail_pouches(ob, M)
    if "mag_pouch_0_low" in bpy.data.objects:
        detail_chest(ob, M)
    detail_carrier(ob, M, ctx["plates"], ctx["band"], ctx["tree_of"])
    detail_boots(ob, M, ctx["tree_of"], ctx["sole_bottom"], ctx["sole_top"])
    detail_knees(ob, M, ctx["domes"])
    if "helmet_rail_l_low" in bpy.data.objects:
        detail_helmet(ob, M, ctx["shell"], ctx["rim_theta"])
    detail_holster(ob, M)
    detail_belt(ob, M, ctx["tree_of"], ctx["hips_y"])
    detail_gloves(ob, M)


def build_shared(ctx):
    """The parts every outfit has: boots, knee pads (as many as there are), holster, belt, gloves."""
    ob = lambda n: bpy.data.objects[n]             # noqa: E731
    M = ctx["mats"]
    detail_boots(ob, M, ctx["tree_of"], ctx["sole_bottom"], ctx["sole_top"])
    detail_knees(ob, M, ctx["domes"])
    detail_holster(ob, M)
    detail_belt(ob, M, ctx["tree_of"], ctx["hips_y"])
    detail_gloves(ob, M)
