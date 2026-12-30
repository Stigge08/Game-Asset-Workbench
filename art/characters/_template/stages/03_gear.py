"""Stage 03 - gear for a humanoid character (template outfit), built in review passes.

    npm run char -- <character> --stage 03

Pass 03a (this script so far): boots, gloves, knee pads and the battle belt with pouches.
Later passes add the plate carrier (03b), helmet and headset (03c), holster, pistol and the
slung rifle placeholder (03d).

Method:
  - Soft gear that follows the body (gloves, boot uppers) is cut from the body topology like
    the garments, offset and relaxed, then decimated for the game mesh.
  - Gear that wraps around a limb or the waist (belt, straps) is a band built by casting rays
    inward onto the outermost garment, so it sits on the fabric whatever is underneath.
  - Pads and pouches conform to the garment under them (the stage 02 pocket builder).
  - HIGH copies (subdivided) go to bake_high; LOW copies to game_low. The skin hidden inside
    gloves and boots is removed from the game body.
  - The boot sole puts the floor 2 cm below the barefoot sole. Stage 06 moves the root to the
    boot sole, so the character stands about 185 cm tall in boots.

Output: source/03_gear.blend, renders/03_gear_*.png, renders/03_gear_report.json
"""
import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector, geometry  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as C  # noqa: E402
import cloth_detail as CD  # noqa: E402
import hair_detail as HD  # noqa: E402
import gear_detail as D  # noqa: E402
import iron_gear as IG  # noqa: E402
import rebel_gear as RG  # noqa: E402

_spec = importlib.util.spec_from_file_location("clothing02", HERE / "02_clothing.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

SOLE_BOTTOM = -0.020     # m: floor in boots (barefoot sole is at ~0)
SOLE_TOP = 0.012         # m: top of the midsole, where the upper starts
PASS = "03g"              # current review pass (03a locked); renders are tagged with it
GLOVE_CUFF = 0.035       # m: glove cuff ends just above the wrist (user 2026-12-21: was 6.5 cm, too high)
FINGERS = ("thumb_", "index_", "middle_", "ring_", "pinky_")


# ------------------------------------------------------------------ helpers
def srgb(c, a=1.0):
    return (*(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c), a)


def material(name, colour, rough):
    """Flat preview material. Stage 04 packs gear into the hard-gear and clothing texture sets."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = srgb(colour)
    bsdf.inputs["Roughness"].default_value = rough
    return m


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def from_bmesh(name, bm):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link(bpy.data.objects.new(name, mesh))


def multi_bvh(objs, keep=None):
    """One BVH over several evaluated meshes in world space; keep(center) filters polygons."""
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        mw = o.matrix_world
        off = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        for p in me.polygons:
            if keep is None or keep(mw @ p.center):
                polys.append([off + i for i in p.vertices])
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def perp_basis(d: Vector, hint=Vector((0, -1, 0))):
    """Two unit vectors perpendicular to d; e1 is as close to hint (front) as possible."""
    e1 = (hint - d * hint.dot(d))
    if e1.length < 1e-6:
        e1 = Vector((1, 0, 0)) - d * d.x
    e1.normalize()
    return e1, d.cross(e1).normalized()


FLARE_MAX = 0.030   # largest top-to-bottom radius change of a stiff panel (cummerbund)


def band(name, tree, a: Vector, d: Vector, ts, segs: int, offset: float, thickness: float,
         reach: float = 0.35, smooth: int = 3, follow: bool = False, squeeze: float | None = None) -> bpy.types.Object:
    """Closed strap/belt around the axis a + d*t, resting on the outermost surface of tree.

    follow=False: a taut strap (the widest radius over its height). follow=True: an elastic
    panel such as a cummerbund that follows the body at every height.
    """
    d = d.normalized()
    e1, e2 = perp_basis(d)
    radii = []
    for t in ts:
        c = a + d * t
        row = []
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            r = e1 * math.cos(ang) + e2 * math.sin(ang)
            hit, _, _, _ = tree.ray_cast(c + r * reach, -r, reach)
            row.append((hit - c).dot(r) if hit is not None else None)
        known = [x for x in row if x is not None] or [0.05]
        row = [x if x is not None else sum(known) / len(known) for x in row]
        radii.append(row)
    if squeeze is not None:                    # the panel is pulled in: it widens upwards by at most this much
        for j in range(1, len(ts)):
            radii[j] = [min(x, lo + squeeze * j / (len(ts) - 1)) for x, lo in zip(radii[j], radii[0])]
    # A strap lies taut: take the largest radius across the band height, then smooth around.
    chord = 1 / math.cos(math.pi / segs)       # a segs-gon must circumscribe the surface, not cut it

    def ring(vals):
        for _ in range(smooth):
            vals = [max(v, (vals[k - 1] + 2 * vals[k] + vals[(k + 1) % segs]) / 4) if follow else
                    (vals[k - 1] + 2 * vals[k] + vals[(k + 1) % segs]) / 4 for k, v in enumerate(vals)]
        return [x * chord for x in vals]

    if follow:
        # A cummerbund is a stiff laminate panel: straight from its bottom to its top edge at each
        # angle (raised until every row clears), but free to follow the torso around and in
        # height overall (review 03b-4: a curved profile left flat pouches 1 cm off it).
        n_ = len(ts)
        lined = [[0.0] * segs for _ in range(n_)]
        for k in range(segs):
            r0, r1 = radii[0][k], radii[-1][k]
            # Review 03b-5: limit the flare; a raised bottom edge is lifted back by the clearance.
            r0 = max(r0, r1 - FLARE_MAX)
            line = [r0 + (r1 - r0) * j / (n_ - 1) for j in range(n_)]
            lift = max(0.0, max(radii[j][k] - line[j] for j in range(n_)))
            for j in range(n_):
                lined[j][k] = line[j] + lift
        per_row = [ring(lined[j]) for j in range(n_)]
    else:
        taut = ring([max(radii[j][k] for j in range(len(ts))) for k in range(segs)])
        per_row = [taut] * len(ts)
    bm = bmesh.new()
    outer, inner = [], []
    for j, t in enumerate(ts):
        taut = per_row[j]
        c = a + d * t
        ro, ri = [], []
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            r = e1 * math.cos(ang) + e2 * math.sin(ang)
            ri.append(bm.verts.new(c + r * (taut[k] + offset)))
            ro.append(bm.verts.new(c + r * (taut[k] + offset + thickness)))
        outer.append(ro)
        inner.append(ri)
    n = len(ts)
    for j in range(n - 1):
        for k in range(segs):
            m = (k + 1) % segs
            bm.faces.new((outer[j][k], outer[j][m], outer[j + 1][m], outer[j + 1][k]))
            bm.faces.new((inner[j][k], inner[j + 1][k], inner[j + 1][m], inner[j][m]))
    for k in range(segs):
        m = (k + 1) % segs
        bm.faces.new((inner[0][k], inner[0][m], outer[0][m], outer[0][k]))
        bm.faces.new((outer[n - 1][k], outer[n - 1][m], inner[n - 1][m], inner[n - 1][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = from_bmesh(name, bm)
    obj.data.set_sharp_from_angle(angle=math.radians(50))
    return obj


def dome(name, tree, centre: Vector, up: Vector, w: float, h: float, depth: float, rings: int,
         segs: int, base: float = 0.003, square: float = 2.0) -> bpy.types.Object:
    """Hard cap (knee pad, knuckle guard) conforming to the surface under it.

    square is the superellipse exponent of the outline: 2 = ellipse, higher = squarer.
    """
    loc, n, _, _ = tree.find_nearest(centre)
    u = (up - n * up.dot(n)).normalized()
    s = u.cross(n).normalized()
    bm = bmesh.new()

    def surf(p):
        q, qn, _, _ = tree.find_nearest(p)
        return q, qn

    tip = bm.verts.new(loc + n * (base + depth))
    rows = []
    for i in range(1, rings + 1):
        r = i / rings
        row = []
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            cx, cy = math.cos(ang), math.sin(ang)
            cx = math.copysign(abs(cx) ** (2 / square), cx)
            cy = math.copysign(abs(cy) ** (2 / square), cy)
            p = loc + s * (cx * w / 2 * r) + u * (cy * h / 2 * r)
            q, qn = surf(p)
            lift = depth * math.sqrt(max(0.0, 1 - r ** 2.4))
            conform = q + qn * (base + lift)
            planar = p + n * (base + lift)
            row.append(bm.verts.new(conform.lerp(planar, 0.35)))
        rows.append(row)
    skirt = []
    for k in range(segs):
        q, qn = surf(rows[-1][k].co)
        skirt.append(bm.verts.new(q + qn * (base * 0.4)))
    for k in range(segs):
        m = (k + 1) % segs
        bm.faces.new((tip, rows[0][k], rows[0][m]))
        for i in range(rings - 1):
            bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][m], rows[i][m]))
        bm.faces.new((rows[-1][k], skirt[k], skirt[m], rows[-1][m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - loc + n * 0.05) < 0:
            f.normal_flip()
    return from_bmesh(name, bm)


def decimate(obj, target_tris: int):
    tris = C.evaluated_triangles(obj)
    if tris > target_tris:
        m = obj.modifiers.new("lod", "DECIMATE")
        m.ratio = target_tris / tris
        m.use_collapse_triangulate = False
        G.apply_modifiers(obj)


def clear_out_of(obj, solid_tree, zmax: float, gap: float):
    """Push obj vertices below zmax out of a solid by at least gap (trouser hem over the boot)."""
    moved = 0
    mw = obj.matrix_world
    inv = mw.inverted()
    for v in obj.data.vertices:
        p = mw @ v.co
        if p.z > zmax:
            continue
        q, n, _, _ = solid_tree.find_nearest(p)
        if q is None:
            continue
        dd = (p - q).dot(n)
        if dd < gap:
            v.co = inv @ (p + n * (gap - dd))
            moved += 1
    return moved


def box(name, centre: Vector, s: Vector, u: Vector, n: Vector, w: float, h: float, d: float):
    """Oriented box: back face at centre, extending d along n."""
    bm = bmesh.new()
    corners = {}
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                corners[i, j, k] = bm.verts.new(centre + s * ((i - 0.5) * w) + u * ((j - 0.5) * h) + n * (k * d))
    for quad in (((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
                 ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
                 ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))):
        bm.faces.new([corners[c] for c in quad])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(name, bm)


def joined_copy(name, objs):
    """Temporary single object made of evaluated copies (a surface for the pocket builder)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    return from_bmesh(name, bm)


# ------------------------------------------------------------------ boots
def ray_hull(c: Vector, d: Vector, poly: list) -> Vector:
    """Point where the ray c + t*d leaves the convex polygon poly (2D)."""
    best = None
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-12:
            continue
        w = a - c
        t = (w.x * e.y - w.y * e.x) / den
        s_ = (w.x * d.y - w.y * d.x) / den
        if t > 0 and -1e-6 <= s_ <= 1 + 1e-6 and (best is None or t > best):
            best = t
    return c + d * (best or 0.0)


def build_boots(L, baked, bones, co):  # noqa: C901
    """Boot uppers lofted through convex cross-sections of the foot and lower leg.

    A boot is a last, not a sock: each horizontal slice is the convex outline of the foot (toes,
    arch and ankle bones are bridged), offset by the leather and padding thickness.
    """
    N = 32
    top = L.boot_top_z
    zs = [SOLE_TOP, 0.022, 0.034, 0.048, 0.064, 0.082, 0.100, 0.125, 0.150, 0.175, top]
    shells, soles = [], []
    for side, sx in (("l", 1), ("r", -1)):
        idx = {i for i, b in enumerate(bones)
               if (b in G.FOOT_BONES or b in G.LEG_BONES) and co[i].x * sx > 0 and co[i].z < top + 0.12}
        pts = [co[i] for i in idx]
        edges = [(co[e.vertices[0]], co[e.vertices[1]]) for e in baked.data.edges
                 if e.vertices[0] in idx and e.vertices[1] in idx]
        rings = []
        for k, z in enumerate(zs):
            lo = -1.0 if k == 0 else z - 0.008
            # slab vertices (dense foot) plus exact edge crossings of the plane (sparse shin)
            sl = [p for p in pts if lo <= p.z <= z + 0.006]
            for a_, b_ in edges:
                if (a_.z - z) * (b_.z - z) < 0:
                    sl.append(a_.lerp(b_, (z - a_.z) / (b_.z - a_.z)))
            hull = geometry.convex_hull_2d([(p.x, p.y) for p in sl])
            poly = [Vector((sl[i].x, sl[i].y)) for i in hull]
            cen = sum(poly, Vector((0, 0))) / len(poly)
            # Template 1.5: leather, lining and padding are about 1 cm a side; 5 mm read as a sock.
            ease = 0.009 if z < 0.06 else 0.009 + 0.005 * min(1.0, (z - 0.06) / 0.05)
            ease += 0.006 * math.exp(-((z - 0.095) / 0.025) ** 2)     # ankle padding flare
            ease += 0.009 * math.exp(-((z - (top - 0.012)) / 0.014) ** 2)   # padded collar
            ys = [p.y for p in poly]
            y_toe, y_heel = min(ys), max(ys)
            # start at the toe (-Y) so rings line up, then even spacing along the outline
            start = ray_hull(cen, Vector((0, -1)), poly)
            j = min(range(len(poly)), key=lambda i: (poly[i] - start).length)
            loop = resample_loop(poly[j:] + poly[:j], N)
            ring = []
            for q in loop:
                out = (q - cen)
                out = out.normalized() if out.length > 1e-6 else Vector((1, 0))
                extra = 0.0
                shaft_t = max(0.0, min(1.0, (z - 0.09) / (top - 0.09)))
                if z < 0.085 and out.y > 0.4:
                    extra += 0.012 * out.y                          # heel counter sticks out behind
                if 0.06 < z < 0.13 and abs(out.x) > 0.7:
                    extra += 0.006 * math.exp(-((z - 0.095) / 0.02) ** 2)   # ankle step (padding)
                if z < 0.05 and q.y < cen.y:
                    extra += 0.006 * abs(out.x)                     # broad forefoot / toe box
                if 0.07 < z < 0.16 and out.y > 0.6:
                    extra -= 0.010 * math.exp(-((z - 0.115) / 0.03) ** 2)  # Achilles notch above the heel
                if z > 0.055 and out.y < -0.75:
                    extra += 0.004                                  # tongue and lace panel ridge
                if out.y < -0.3:
                    extra += 0.014 * shaft_t * (-out.y)             # padded tongue: shaft reads leaning forward
                q2 = q + out * (ease + extra)
                ring.append(Vector((q2.x, q2.y, z + toe_spring(q2.y, y_toe, y_heel))))
            rings.append(ring)
        bm = bmesh.new()
        vr = [[bm.verts.new(p) for p in ring] for ring in rings]
        for j in range(len(vr) - 1):
            for k in range(N):
                m = (k + 1) % N
                bm.faces.new((vr[j][k], vr[j][m], vr[j + 1][m], vr[j + 1][k]))
        bm.faces.new(vr[0])
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        shells.append(from_bmesh(f"boot_shell_{side}", bm))

        # Outsole: the bottom ring plus a 6 mm welt, with a tread line.
        outline = [Vector((p.x, p.y)) for p in rings[0]]
        cen = sum(outline, Vector((0, 0))) / len(outline)
        bm = bmesh.new()
        bottom, tread, topr = [], [], []
        for q in outline:
            out = (q - cen).normalized()
            q2, q3 = q + out * 0.006, q + out * 0.003
            lift = rings[0][len(bottom)].z - SOLE_TOP
            bottom.append(bm.verts.new((q3.x, q3.y, SOLE_BOTTOM + lift)))
            tread.append(bm.verts.new((q2.x, q2.y, SOLE_BOTTOM + 0.010 + lift)))
            topr.append(bm.verts.new((q2.x, q2.y, SOLE_TOP + 0.004 + lift)))
        for k in range(N):
            m = (k + 1) % N
            bm.faces.new((bottom[k], bottom[m], tread[m], tread[k]))
            bm.faces.new((tread[k], tread[m], topr[m], topr[k]))
        bm.faces.new(bottom)
        bm.faces.new(topr)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        sole = from_bmesh(f"boot_sole_{side}", bm)
        sole.data.set_sharp_from_angle(angle=math.radians(40))
        soles.append(sole)
    # one object for both uppers
    shell = joined_copy("boot_shell", shells)
    for o in shells:
        bpy.data.objects.remove(o)
    return shell, soles


def toe_spring(y, y_toe, y_heel, rise=0.012, frac=0.28):
    """Lift of the sole toward the toe: 0 behind the ball of the foot, rise at the tip."""
    start = y_toe + (y_heel - y_toe) * frac
    if y >= start:
        return 0.0
    return rise * ((start - y) / max(1e-6, start - y_toe)) ** 2


def resample_loop(pts, n):
    seg = [(pts[i] - pts[i - 1]).length for i in range(len(pts))]
    total = sum(seg)
    out, acc, i = [], 0.0, 0
    for k in range(n):
        target = total * k / n
        while acc + seg[(i + 1) % len(pts)] < target:
            acc += seg[(i + 1) % len(pts)]
            i += 1
        a, b = pts[i % len(pts)], pts[(i + 1) % len(pts)]
        t = (target - acc) / max(1e-9, seg[(i + 1) % len(pts)])
        out.append(a.lerp(b, t))
    return out


# ------------------------------------------------------------------ gloves
def build_gloves(L, baked, bones, co):
    def keep(i):
        b = bones[i]
        if b.startswith("hand_") or b.startswith(FINGERS):
            return True
        if b.startswith("lowerarm_"):
            side = G.side_of(b)
            flen = (L.h[f"hand_{side}"] - L.h[f"lowerarm_{side}"]).length
            return L.forearm_t(co[i], side) > 1 - GLOVE_CUFF / flen
        return False

    shell = G.make_shell(baked, "glove_shell", keep, drop_islands=False)
    fill_pits(shell, [f"{f}_03_{s}" for f in ("thumb", "index", "middle", "ring", "pinky") for s in "lr"])
    G.offset_along_normals(shell, lambda p: 0.0022, smooth_iters=2)
    return shell


def fill_pits(obj, groups, iters=20, rate=0.8):
    """User 2026-12-21: the body's nails are recessed, so the glove showed hollow nails at every
    fingertip. Lift only concave vertices of the fingertip segments toward their neighbours, along
    the normal; convex shape is kept."""
    gi = {obj.vertex_groups[g].index for g in groups if g in obj.vertex_groups}
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    dl = bm.verts.layers.deform.active
    tips = [v for v in bm.verts if dl is not None and sum(w for k, w in v[dl].items() if k in gi) > 0.3]
    # The nail faces are not part of the cut (they are not weighted to the finger bones), so each
    # fingertip was an open loop: close it, with a centre vertex so the cap can be rounded.
    ts = set(tips)
    rim = [e for e in bm.edges if e.is_boundary and all(v in ts for v in e.verts)]
    filled = bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]
    poked = bmesh.ops.poke(bm, faces=filled)
    tips += [v for v in poked["verts"]]
    for _ in range(iters):
        bm.normal_update()
        moves = []
        for v in tips:
            nb = [e.other_vert(v).co for e in v.link_edges]
            if not nb:
                continue
            d = (sum(nb, Vector()) / len(nb) - v.co).dot(v.normal)
            if d > 0:
                moves.append((v, v.normal * d * rate))
        for v, m in moves:
            v.co += m
    # The nail outline (a ring of folded faces) still shaded as a dark oval after the decimation:
    # relax the fingertip surface itself.
    for _ in range(6):
        bmesh.ops.smooth_vert(bm, verts=tips, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(obj.data)
    bm.free()
    return len(tips)


def hand_frame(L, side, bones, co):
    """Back-of-hand normal from the hand's thinnest axis (PCA); fingers curl toward the palm."""
    import numpy as np
    pts = np.array([tuple(co[i]) for i, b in enumerate(bones) if b == f"hand_{side}"])
    c = Vector(pts.mean(axis=0))
    _, vecs = np.linalg.eigh(np.cov((pts - pts.mean(axis=0)).T))
    nrm = Vector(vecs[:, 0]).normalized()
    curl = (L.t[f"middle_03_{side}"] - L.h[f"middle_01_{side}"]).dot(nrm) * 2 + (L.h[f"thumb_02_{side}"] - c).dot(nrm)
    back = -nrm if curl > 0 else nrm
    knuckles = [L.h[f"{f}_01_{side}"] for f in ("index", "middle", "ring", "pinky")]
    along = (L.t[f"middle_01_{side}"] - L.h[f"hand_{side}"]).normalized()
    return sum(knuckles, Vector()) / 4, back, along



# ------------------------------------------------------------------ plate carrier (pass 03b)
UP = Vector((0, 0, 1))


class Plate:
    """Curved plate bag (single curvature around a vertical axis) with a shooter's cut.

    It is placed in front of (or behind) the torso and pushed out until the whole back face
    clears the surface by `gap`. face(x, v) gives a point and normal on the outer face, for
    mounting pouches.
    """

    def __init__(self, name, tree, centre, n, w, h, depth, cut=(0.055, 0.085), radius=0.34,
                 cols=6, rows=7, gap=0.010, tilt=0.0):
        self.w, self.h, self.depth, self.cut, self.radius = w, h, depth, cut, radius
        self.s = UP.cross(n).normalized()
        t = math.radians(tilt)                      # top leans toward the body by `tilt` degrees
        self.u = UP * math.cos(t) - n * math.sin(t)
        self.n = n * math.cos(t) + UP * math.sin(t)
        self.centre = centre
        # Clearance per height: the bag is rigid across but follows the back or chest from top
        # to bottom (review 03b-2: a single offset left the bottom 4-5 cm off the lower back).
        # Review 03b-5: sampled densely (17 x 13) so the bag edges also clear (9 x 9 left 2 mm).
        S = 17
        need = []
        for j in range(S):
            row = -1.0
            for i in range(13):
                p, nn = self._frame((i / 12 - 0.5) * w, (j / (S - 1) - 0.5) * h, raw=True)
                hit, _, _, _ = tree.ray_cast(p + nn * 0.5, -nn, 1.0)
                if hit is not None:
                    row = max(row, (hit - p).dot(nn))
            need.append(row + gap)
        offs = need[:]
        self.need = need
        for _ in range(2):                          # light smoothing, never below the clearance
            offs = [max(need[k], (offs[max(0, k - 1)] + 2 * offs[k] + offs[min(S - 1, k + 1)]) / 4) for k in range(S)]
        self.offs = offs
        self.off = sum(offs) / S
        bm = bmesh.new()
        back, front = [], []
        for j in range(rows + 1):
            rb, rf = [], []
            for i in range(cols + 1):
                p, nn = self._frame((i / cols - 0.5) * w, (j / rows - 0.5) * h)
                rb.append(bm.verts.new(p))
                rf.append(bm.verts.new(p + nn * depth))
            back.append(rb)
            front.append(rf)
        for j in range(rows):
            for i in range(cols):
                bm.faces.new((front[j][i], front[j][i + 1], front[j + 1][i + 1], front[j + 1][i]))
                bm.faces.new((back[j][i], back[j + 1][i], back[j + 1][i + 1], back[j][i + 1]))
        ring = [(0, i) for i in range(cols)] + [(j, cols) for j in range(rows)] + \
               [(rows, i) for i in range(cols, 0, -1)] + [(j, 0) for j in range(rows, 0, -1)]
        for k in range(len(ring)):
            (j0, i0), (j1, i1) = ring[k], ring[(k + 1) % len(ring)]
            bm.faces.new((back[j0][i0], back[j1][i1], front[j1][i1], front[j0][i0]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.obj = from_bmesh(name, bm)
        self.obj.data.set_sharp_from_angle(angle=math.radians(50))

    def offset_at(self, v):
        t = (v / self.h + 0.5) * (len(self.offs) - 1)
        k = max(0, min(len(self.offs) - 2, int(t)))
        f = t - k
        return self.offs[k] * (1 - f) + self.offs[k + 1] * f

    def _frame(self, x, v, raw=False):
        half = self.w / 2
        v0 = self.h / 2 - self.cut[1]
        xm = half - self.cut[0] * min(1.0, (v - v0) / self.cut[1]) if v > v0 else half
        a = (x * xm / half) / self.radius
        p = self.centre + self.s * (self.radius * math.sin(a)) + self.u * v - self.n * (self.radius * (1 - math.cos(a)))
        nn = (self.n * math.cos(a) + self.s * math.sin(a)).normalized()
        if not raw:
            p = p + self.n * self.offset_at(v)
        return p, nn

    def face(self, x, v, lift=0.0):
        p, nn = self._frame(x, v)
        return p + nn * (self.depth + lift), nn


def mount_box(name, at: Vector, nn: Vector, w, h, d, tag, bevel=0.004):
    """Box whose back face is centred on `at`, facing nn, upright."""
    s_ = UP.cross(nn).normalized()
    u_ = nn.cross(s_).normalized()
    if u_.z < 0:
        u_ = -u_
    o = box(name, at, s_, u_, nn, w, h, d)
    if tag == "high" and bevel:
        m = o.modifiers.new("bevel", "BEVEL")
        m.width, m.segments = bevel, 3
        G.apply_modifiers(o)
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def rest_offset(tree, axis_pt: Vector, n: Vector, w, h, grid=5):
    """How far along n from axis_pt a w x h panel must sit to clear the surface in tree."""
    s_ = UP.cross(n).normalized()
    back = 0.0
    for i in range(grid):
        for j in range(grid):
            c = axis_pt + s_ * ((i / (grid - 1) - 0.5) * w) + UP * ((j / (grid - 1) - 0.5) * h)
            hit, _, _, _ = tree.ray_cast(c + n * 0.6, -n, 0.6)
            if hit is not None:
                back = max(back, (hit - axis_pt).dot(n))
    return back


def shoulder_strap(name, tree, x, axis_y, axis_z, width, thickness, samples, a0=-15.0, a1=195.0):
    """Padded strap swept over the shoulder in the plane x = const, resting on tree."""
    bm = bmesh.new()
    rows = []
    X = Vector((1, 0, 0))
    a = Vector((x, axis_y, axis_z))
    # Review 03b-5: sample the surface densely, then space the rows evenly along it, so the strap
    # follows the clavicle down to the plate instead of bridging between sparse samples.
    dense = []
    for k in range(240 + 1):
        th = math.radians(a0 + (a1 - a0) * k / 240)
        d = Vector((0, -math.cos(th), math.sin(th)))
        hit, nrm, _, _ = tree.ray_cast(a + d * 0.45, -d, 0.45)
        dense.append(((hit if hit is not None else a + d * 0.15), d))
    seg = [(dense[i + 1][0] - dense[i][0]).length for i in range(len(dense) - 1)]
    total = sum(seg)
    picks, acc, i = [], 0.0, 0
    for k in range(samples + 1):
        want = total * k / samples
        while i < len(seg) - 1 and acc + seg[i] < want:
            acc += seg[i]
            i += 1
        f = 0.0 if seg[i] == 0 else min(1.0, (want - acc) / seg[i])
        p = dense[i][0].lerp(dense[i + 1][0], f)
        dd = dense[i][1].lerp(dense[i + 1][1], f).normalized()
        picks.append((p, dd))
    for p, d in picks:
        # User 2026-12-21: the strap rests on the shoulder. Its cross-section tilts with the
        # trapezius slope (a flat strap stood on its neck-side edge and peaked over the shoulder),
        # and is lifted only as far as the surface under its middle needs.
        hits = []
        for fx in (-0.5, -0.25, 0.0, 0.25, 0.5):
            q = p + X * (width * fx)
            hit, _, _, _ = tree.ray_cast(q + d * 0.1, -d, 0.2)
            hits.append(hit if hit is not None else q)
        w = (hits[-1] - hits[0])
        w = (w - w.project(d.cross(X))).normalized() if w.length > 1e-6 else X
        nrm = (d - d.project(w)).normalized()
        base = (hits[0] + hits[-1]) / 2
        lift = max(0.0, max((h - base).dot(nrm) for h in hits))
        c = base + nrm * (lift + 0.003)
        # Padded: the edges roll down to a thin border and the middle is crowned (review 05c-1).
        half, m = width / 2, 1 if samples < 30 else 5
        prof = [(-half, 0.0), (half, 0.0)]
        for k in range(m + 1):
            a_ = math.pi / 2 * k / m
            prof.append((half - 0.008 * (1 - math.cos(a_)), thickness * (0.35 + 0.65 * math.sin(a_))))
        prof += [(-x, y) for x, y in reversed(prof[2:])]
        rows.append([bm.verts.new(c + w * x + nrm * y) for x, y in prof])
    for k in range(samples):
        a, b = rows[k], rows[k + 1]
        for q in range(len(a)):
            r = (q + 1) % len(a)
            bm.faces.new((a[q], a[r], b[r], b[q]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = from_bmesh(name, bm)
    obj.data.set_sharp_from_angle(angle=math.radians(50))
    return obj


def carrier_camo(base):
    m = bpy.data.materials.get("M_carrier")
    if m:
        return m
    m = base.copy()
    m.name = "M_carrier"
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = bsdf.inputs["Base Color"].links[0]
    # Review 03b-2: flatter (35 % toward a uniform coyote), about 28 % darker, desaturated, and the
    # pattern 1.5x larger, so the carrier reads as one block against the shirt.
    flat = nt.nodes.new("ShaderNodeMix")
    flat.data_type = "RGBA"
    flat.inputs["Factor"].default_value = 0.35
    nt.links.new(link.from_socket, flat.inputs[6])
    flat.inputs[7].default_value = srgb((0.30, 0.25, 0.18))
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.72
    hsv.inputs["Value"].default_value = 0.72
    nt.links.new(flat.outputs[2], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    coords = next(n for n in nt.nodes if n.type == "TEX_COORD")
    scale = nt.nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1 / 1.5
    for lk in list(coords.outputs["Object"].links):
        nt.links.new(scale.outputs["Vector"], lk.to_socket)
    nt.links.new(coords.outputs["Object"], scale.inputs[0])
    return m


def press_under(panel, cy, z0, z1, garments):
    """The cummerbund is pulled tight: cloth outside it is pressed in under it, easing out above."""
    tree = multi_bvh([panel])
    n = 0
    for o in garments:
        mw, mi = o.matrix_world, o.matrix_world.inverted()
        for v in o.data.vertices:
            p = mw @ v.co
            if not (z0 - 0.01 < p.z < z1 + 0.05) or abs(p.x) > 0.215:
                continue
            d = Vector((p.x, p.y - cy, 0.0))
            rad = d.length
            d.normalize()
            hit, _, _, _ = tree.ray_cast(Vector((0, cy, min(max(p.z, z0 + 0.002), z1 - 0.002))), d, 0.4)
            if hit is None:
                continue
            lim = (hit - Vector((0, cy, hit.z))).length - 0.003 + max(0.0, p.z - z1) * 0.9
            if lim < rad < lim + 0.05:
                v.co = mi @ (p - d * (rad - lim))
                n += 1
        o.data.update()
    return n


def build_carrier(L, shirt_low, pants_low, belt_low, mats, low, high, report, slim=False):
    """Plate carrier: front and back plate bags, cummerbund, shoulder straps, front placard
    (triple magazine pouch with magazines, admin pouch with patch), radio and a dangler. Generic design, no branding (realism reference section 11).
    slim: only the plates, the cummerbund and the straps, in plain cloth; the class kit follows in iron_gear.py."""
    M_CAMO, M_POUCH, M_HARD, M_MAG, M_PATCH = mats
    # Review 03b-1: the carrier must separate from the shirt. Same generic camo, about 15 % darker
    # and slightly greyer (the nylon has faded differently from the cotton blend).
    M_CAMO = M_CAMO if slim else carrier_camo(M_CAMO)
    torso = lambda c: abs(c.x) < 0.22  # noqa: E731
    stree = multi_bvh([shirt_low], keep=torso)
    cy = -0.035                                     # torso centre (front of chest -0.166, back +0.098)
    plate_bottom = 1.17
    rep = report.setdefault("carrier", {})

    # Cummerbund first: the plates sit over its ends.
    # Review 03b-5: 13 cm tall (top 3 cm lower), so it ends below the ribcage flare.
    cb_ts = [plate_bottom + 0.012 + i * 0.044 for i in range(4)]
    cbs = {}
    for tag, segs in (("low", 32), ("high", 72)):
        cbs[tag] = band(f"cummerbund_{tag}", stree, Vector((0, cy, 0)), UP, cb_ts, segs, 0.002, 0.0075, reach=0.32,
                         follow=True, squeeze=0.009)
        assign(cbs[tag], M_CAMO)
        (low if tag == "low" else high).append(cbs[tag])
    rep["shirt_vertices_pressed"] = press_under(cbs["low"], cy, cb_ts[0], cb_ts[-1],
                                                [shirt_low, bpy.data.objects["shirt_high"]])
    stree = multi_bvh([shirt_low], keep=torso)
    ptree = multi_bvh([shirt_low, cbs["low"]], keep=torso)

    # Plates: front 25.5 x 30 cm, back 25.5 x 32 cm, 3 cm bags.
    plates = {}
    # Review 03b-1: the back plate top leans in to follow the upper back.
    for side, n, top, h, tilt in (("front", Vector((0, -1, 0)), 1.47, 0.30, 0.0),
                                  ("back", Vector((0, 1, 0)), 1.49, 0.32, 0.0)):
        for tag, cols, rows in (("low", 6, 7), ("high", 16, 18)):
            pl = Plate(f"plate_{side}_{tag}", ptree, Vector((0, cy, top - h / 2)), n, 0.255, h, 0.030,
                       cols=cols, rows=rows, tilt=tilt)
            if tag == "high":
                m = pl.obj.modifiers.new("bevel", "BEVEL")
                m.width, m.segments, m.limit_method = 0.006, 3, "ANGLE"
                G.apply_modifiers(pl.obj)
            assign(pl.obj, M_CAMO)
            (low if tag == "low" else high).append(pl.obj)
            plates[side, tag] = pl
        rep[f"plate_{side}_standoff_m"] = [round(x, 3) for x in plates[side, "low"].offs]
        rep[f"plate_{side}_need_m"] = [round(x, 3) for x in plates[side, "low"].need]

    # Shoulder straps over the trapezius, lying on the shirt and onto the plate tops.
    stree2 = multi_bvh([shirt_low, plates["front", "low"].obj, plates["back", "low"].obj], keep=torso)
    for sx in (1, -1):
        for tag, smp in (("low", 16), ("high", 40)):
            st = shoulder_strap(f"shoulder_strap_{'l' if sx > 0 else 'r'}_{tag}", stree2, sx * 0.122, cy,
                                1.40, 0.050, 0.013, smp)   # padded 5 x 1.3 cm, off the collar, resting on the shoulder (user 2026-12-21)
            assign(st, M_CAMO)
            (low if tag == "low" else high).append(st)

    if slim:
        rep["cummerbund_mid_z"] = round((cb_ts[0] + cb_ts[-1]) / 2, 3)
        return plates
    for tag in ("low", "high"):
        fp = plates["front", tag]
        hh = fp.h
        # Triple magazine pouch on the lower front: one placard (shared backing panel, pouches
        # touching), magazines standing 4.5 cm proud of the tops (review 03b-1).
        v = -hh / 2 + 0.012 + 0.0575
        at, nn = fp.face(0.0, v - 0.004)
        plac = mount_box(f"mag_placard_{tag}", at, nn, 0.248, 0.13, 0.010, tag, bevel=0.003)
        assign(plac, M_POUCH)
        (low if tag == "low" else high).append(plac)
        for i, x in enumerate((-0.081, 0.0, 0.081)):
            at, nn = fp.face(x, v, lift=0.010)
            pch = mount_box(f"mag_pouch_{i}_{tag}", at, nn, 0.081, 0.115, 0.036, tag)
            assign(pch, M_POUCH)
            mat, nn2 = fp.face(x, v + 0.0575 + 0.0125, lift=0.017)
            mag = mount_box(f"magazine_{i}_{tag}", mat, nn2, 0.062, 0.070, 0.024, tag, bevel=0.003)
            assign(mag, M_MAG)
            (low if tag == "low" else high).extend([pch, mag])
        # Admin pouch with a patch panel above the magazines.
        at, nn = fp.face(0.0, hh / 2 - 0.095)
        adm = mount_box(f"admin_pouch_{tag}", at, nn, 0.165, 0.075, 0.022, tag)
        assign(adm, M_POUCH)
        pat, nn2 = fp.face(0.0, hh / 2 - 0.095, lift=0.022)
        patch = mount_box(f"patch_panel_{tag}", pat, nn2, 0.100, 0.050, 0.002, tag, bevel=0)
        assign(patch, M_PATCH)
        # Radio handset on the upper left of the plate (character's left = +X).
        rat, nn3 = fp.face(0.085, hh / 2 - 0.045, lift=0.004)
        radio = mount_box(f"radio_handset_{tag}", rat, nn3, 0.045, 0.075, 0.026, tag, bevel=0.005)
        assign(radio, M_HARD)
        (low if tag == "low" else high).extend([adm, patch, radio])

    # Dangler pouch below the front plate, over the belt.
    # Review 03b-1: the dangler hangs over the top of the belt and buckle.
    dtree = multi_bvh([shirt_low, pants_low, belt_low, bpy.data.objects["belt_buckle_low"]], keep=torso)
    n = Vector((0, -1, 0))
    dh = 0.125
    axis = Vector((0, cy, plate_bottom + 0.008 - dh / 2))
    off = max(rest_offset(dtree, axis, n, 0.19, dh), plates["front", "low"].offs[0] - 0.005)
    rep["dangler_bottom_z"] = round(axis.z - dh / 2, 3)
    for tag in ("low", "high"):
        d = mount_box(f"dangler_{tag}", axis + n * (off + 0.003), n, 0.19, dh, 0.040, tag)
        assign(d, M_POUCH)
        (low if tag == "low" else high).append(d)
    # User 2026-12-21: no side pouches under the arms; the grenades clip straight onto the
    # cummerbund webbing (sockets in stage 06).
    rep["cummerbund_mid_z"] = round((cb_ts[0] + cb_ts[-1]) / 2, 3)
    return plates

# ------------------------------------------------------------------ helmet and headset (pass 03c)
# Rim height of the high-cut shell, as elevation (degrees) over the head centre, by azimuth
# from the front (0) to the back (180): straight brim, cut up over the ear, low at the nape.
RIM_KEYS = [(0, 24.0), (40, 23.0), (62, 22.0), (76, 33.0), (100, 35.0), (118, 20.0), (140, 6.0), (180, -2.0)]   # review 03c-1: nape rim raised 4 deg
HELMET_STANDOFF = 0.024     # pads (about 1.9 cm) plus compressed hair, skin to shell inside
HELMET_SHELL = 0.009


def rim_theta(phi):
    p = abs(((phi + 180) % 360) - 180)
    for (p0, t0), (p1, t1) in zip(RIM_KEYS, RIM_KEYS[1:]):
        if p <= p1:
            f = (p - p0) / (p1 - p0)
            f = f * f * (3 - 2 * f)
            return t0 + (t1 - t0) * f
    return RIM_KEYS[-1][1]


def sph(phi, theta):
    p, t = math.radians(phi), math.radians(theta)
    return Vector((math.sin(p) * math.cos(t), -math.cos(p) * math.cos(t), math.sin(t)))


class Shell:
    """Radius field of the helmet's inner surface around the head centre: skin plus standoff,
    relaxed into a smooth convex-looking dome that never dips below the clearance."""

    def __init__(self, tree, centre, nphi=96, t0=-20.0, dt=1.5):
        self.c, self.nphi, self.t0, self.dt = centre, nphi, t0, dt
        self.nth = int((90 - t0) / dt) + 1
        need, field = [], []
        for j in range(self.nth):
            th = t0 + j * dt
            row_n, row_f = [], []
            for i in range(nphi):
                ph = 360 * i / nphi
                d = sph(ph, th)
                hit, _, _, _ = tree.ray_cast(centre + d * 0.4, -d, 0.4)
                r = (hit - centre).length + HELMET_STANDOFF if hit is not None else None
                active = th >= rim_theta(ph) - 4
                row_n.append(r if (r is not None and active) else 0.0)
                row_f.append(r)
            need.append(row_n)
            field.append(row_f)
        known = [x for row in field for x in row if x is not None]
        avg = sum(known) / len(known)
        r = [[x if x is not None else avg for x in row] for row in field]
        for _ in range(60):
            nr = []
            for j in range(self.nth):
                row = []
                for i in range(nphi):
                    up_ = r[min(j + 1, self.nth - 1)][i]
                    dn_ = r[max(j - 1, 0)][i]
                    lt, rt = r[j][i - 1], r[j][(i + 1) % nphi]
                    row.append(max(need[j][i], (lt + rt + up_ + dn_ + 4 * r[j][i]) / 8))
                nr.append(row)
            pole = sum(nr[-1]) / nphi
            nr[-1] = [max(pole, x) for x in need[-1]]
            r = nr
        # Review 03c-1: the relaxed dome flared out at the nape ("duck-tail"). Turn the last 12
        # degrees above the rim in toward the skull, never closer than the pad clearance.
        for j in range(self.nth):
            th = t0 + j * dt
            for i in range(nphi):
                rim = rim_theta(360 * i / nphi)
                if th > rim + 12 or field[j][i] is None:
                    continue
                w = 1.0 if th <= rim else (1 - (th - rim) / 12) ** 2
                r[j][i] = max(field[j][i], r[j][i] - 0.014 * w)
        # The tuck follows the brow and the eye sockets: over the face its dents are filled and the ridge
        # faired, or the coarse game shell misses it and the bake paints a black band above the rim.
        for step in range(46):
            nr = [row[:] for row in r]
            for j in range(1, self.nth - 1):
                th = t0 + j * dt
                for i in range(nphi):
                    ph = 360 * i / nphi
                    p, rim = min(ph, 360 - ph), rim_theta(ph)
                    if p > 84 or th > rim + 22:
                        continue
                    w = min(1.0, (84 - p) / 24) * min(1.0, (rim + 22 - th) / 6)
                    a = (r[j - 1][i] + r[j + 1][i] + r[j][i - 1] + r[j][(i + 1) % nphi]) / 4
                    a = max(r[j][i], a) if step < 34 else (a + r[j][i]) / 2
                    nr[j][i] = r[j][i] + (a - r[j][i]) * w
            r = nr
        self.r = r

    def r_in(self, phi, theta):
        fi = (phi % 360) / 360 * self.nphi
        fj = max(0.0, min(self.nth - 1.0001, (theta - self.t0) / self.dt))
        i0, j0 = int(fi), int(fj)
        a, b = fi - i0, fj - j0
        i1 = (i0 + 1) % self.nphi
        r0 = self.r[j0][i0 % self.nphi] * (1 - a) + self.r[j0][i1] * a
        r1 = self.r[j0 + 1][i0 % self.nphi] * (1 - a) + self.r[j0 + 1][i1] * a
        return r0 * (1 - b) + r1 * b

    def r_out(self, phi, theta):
        return self.r_in(phi, theta) + HELMET_SHELL

    def at(self, phi, theta, lift=0.0, outer=True):
        d = sph(phi, theta)
        return self.c + d * ((self.r_out(phi, theta) if outer else self.r_in(phi, theta)) + lift), d


def sheet(name, P, N, thick):
    """Closed slab from a grid of base points P[i][j] pushed out by thick along N[i][j]."""
    bm = bmesh.new()
    nI, nJ = len(P), len(P[0])
    lo = [[bm.verts.new(P[i][j]) for j in range(nJ)] for i in range(nI)]
    hi = [[bm.verts.new(P[i][j] + N[i][j] * thick) for j in range(nJ)] for i in range(nI)]
    for i in range(nI - 1):
        for j in range(nJ - 1):
            bm.faces.new((hi[i][j], hi[i + 1][j], hi[i + 1][j + 1], hi[i][j + 1]))
            bm.faces.new((lo[i][j], lo[i][j + 1], lo[i + 1][j + 1], lo[i + 1][j]))
    for i in range(nI - 1):
        for j in (0, nJ - 1):
            bm.faces.new((lo[i][j], lo[i + 1][j], hi[i + 1][j], hi[i][j]))
    for j in range(nJ - 1):
        for i in (0, nI - 1):
            bm.faces.new((lo[i][j], hi[i][j], hi[i][j + 1], lo[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = from_bmesh(name, bm)
    obj.data.set_sharp_from_angle(angle=math.radians(50))
    return obj


def shell_patch(name, shell, phis, rows_fn, lift, thick, taper=False):
    """Panel on the shell's outer face: phis is a list of azimuths, rows_fn(phi) the elevations.
    taper sinks the end columns into the shell so the panel ends in a ramp, not a step."""
    P, N = [], []
    for k, ph in enumerate(phis):
        pr, nr = [], []
        # Review 03c-2: ramp over the last two columns (one column left a visible step).
        e = min(k, len(phis) - 1 - k)
        sink = (0.95 if e == 0 else 0.5 if e == 1 else 0.0) if taper else 0.0
        for th in rows_fn(ph):
            p, d = shell.at(ph, th, lift - thick * sink)
            pr.append(p)
            nr.append(d)
        P.append(pr)
        N.append(nr)
    return sheet(name, P, N, thick)


def build_shell(name, shell, nphi, rows):
    bm = bmesh.new()
    inner, outer = [], []
    for j in range(rows):
        ri, ro = [], []
        for i in range(nphi):
            ph = 360 * i / nphi
            t0 = rim_theta(ph)
            f = j / rows
            th = t0 + (90 - t0) * (1 - (1 - f) ** 1.3)
            ri.append(bm.verts.new(shell.at(ph, th, outer=False)[0]))
            ro.append(bm.verts.new(shell.at(ph, th)[0]))
        inner.append(ri)
        outer.append(ro)
    top_i = bm.verts.new(shell.at(0, 90, outer=False)[0])
    top_o = bm.verts.new(shell.at(0, 90)[0])
    for j in range(rows - 1):
        for i in range(nphi):
            k = (i + 1) % nphi
            bm.faces.new((outer[j][i], outer[j][k], outer[j + 1][k], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][k], inner[j][k]))
    for i in range(nphi):
        k = (i + 1) % nphi
        bm.faces.new((outer[-1][i], outer[-1][k], top_o))
        bm.faces.new((inner[-1][k], inner[-1][i], top_i))
        bm.faces.new((inner[0][i], inner[0][k], outer[0][k], outer[0][i]))     # rim
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(name, bm)


def lathe(name, centre, axis, up, profile, segs, squash=1.0):
    """Body of revolution around axis; profile is (radius, height) from the base outward.
    Vertical radii are scaled by squash (an oval ear cup). A zero last radius closes to a pole."""
    side = axis.cross(up).normalized()
    up = side.cross(axis).normalized()
    bm = bmesh.new()
    rings = []
    for r, h in profile:
        if r == 0:
            rings.append([bm.verts.new(centre + axis * h)])
            continue
        rings.append([bm.verts.new(centre + axis * h + up * (math.cos(2 * math.pi * k / segs) * r * squash)
                                   + side * (math.sin(2 * math.pi * k / segs) * r)) for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            m = (k + 1) % segs
            if len(b) == 1:
                bm.faces.new((a[k], a[m], b[0]))
            else:
                bm.faces.new((a[k], a[m], b[m], b[k]))
    if len(rings[0]) > 1:
        bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = from_bmesh(name, bm)
    obj.data.set_sharp_from_angle(angle=math.radians(40))
    return obj


def tube(name, pts, radius, sides):
    bm = bmesh.new()
    rings = []
    ref = Vector((0, 0, 1))
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = (ref - t * ref.dot(t))
        if a.length < 1e-4:
            a = Vector((1, 0, 0)) - t * t.x
        a.normalize()
        ref = a
        b = t.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * s / sides) + b * math.sin(2 * math.pi * s / sides))
                                   * radius) for s in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sides):
            m = (s + 1) % sides
            bm.faces.new((r0[s], r0[m], r1[m], r1[s]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(name, bm)


def build_helmet(baked, bones, co, hair, mats, low, high, report, plain=False):
    """Generic high-cut ballistic helmet (no branding) with side rails, NVG shroud, hook-and-loop
    panels and an electronic headset (ear cups on rail adapters, mic boom on the right).
    plain: only the shell and the chin strap."""
    M_SHELL, M_RAIL, M_HARD, M_PATCH, M_CUP = mats
    rep = report.setdefault("helmet", {})
    head = [co[i] for i, b in enumerate(bones) if b == "head"]
    hz = [p for p in head if p.z > 1.70]
    cy_ = (min(p.y for p in hz) + max(p.y for p in hz)) / 2
    # Ears: the outermost head vertices between jaw and brow on each side.
    ears = {}
    for sx in (1, -1):
        band_ = [p for p in head if 1.66 < p.z < 1.76 and p.x * sx > 0]
        xo = max(p.x * sx for p in band_)
        ear = [p for p in band_ if p.x * sx > xo - 0.012]
        c = sum(ear, Vector()) / len(ear)
        ears[sx] = (c, xo)
    ez = (ears[1][0].z + ears[-1][0].z) / 2
    centre = Vector((0, cy_, ez))
    rep["head_centre"] = [round(x, 3) for x in centre]
    rep["ear_centre_l"] = [round(x, 3) for x in ears[1][0]]
    tree = multi_bvh([baked], keep=lambda c: c.z > 1.58 and abs(c.x) < 0.14)
    shell = Shell(tree, centre)
    rep["shell_radius_top_m"] = round(shell.r_out(0, 90), 3)
    rep["rim_front_z"] = round(shell.at(0, rim_theta(0))[0].z, 3)
    rep["rim_ear_z"] = round(shell.at(90, rim_theta(90))[0].z, 3)
    rep["rim_back_z"] = round(shell.at(180, rim_theta(180))[0].z, 3)

    def put(objs, tag):
        (low if tag == "low" else high).extend(objs)

    for tag, nphi, rows in (("low", 40, 9), ("high", 120, 28)):
        sh = build_shell(f"helmet_shell_{tag}", shell, nphi, rows)
        if tag == "high":
            m = sh.modifiers.new("bevel", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = 0.003, 2, "ANGLE", math.radians(60)
            G.apply_modifiers(sh)
        sh.data.set_sharp_from_angle(angle=math.radians(60))
        assign(sh, M_SHELL)
        parts = [sh]
        if plain:
            put(parts, tag)
            continue
        # Side rails following the rim from the temple to behind the ear, 2.2 cm tall.
        for sx in (1, -1):
            n_ = 14 if tag == "low" else 48
            phis = [sx * (48 + (148 - 48) * k / n_) for k in range(n_ + 1)]
            rail = shell_patch(f"helmet_rail_{'l' if sx > 0 else 'r'}_{tag}", shell, phis,
                               lambda ph: [rim_theta(ph) + 2.5, rim_theta(ph) + 11.5], -0.001, 0.008,
                               taper=True)   # review 03c-1: ramped ends, tight to the shell
            assign(rail, M_RAIL)
            parts.append(rail)
        # NVG shroud on the front centre, just above the brim, and the mount block on it.
        n_ = 4 if tag == "low" else 12
        shroud = shell_patch(f"helmet_shroud_{tag}", shell, [-13 + 26 * k / n_ for k in range(n_ + 1)],
                             lambda ph: [rim_theta(ph) + 1.5 + 6 * q for q in range(3)], 0.0, 0.006)
        assign(shroud, M_HARD)
        # Review 03c-1: the mount faces straight ahead and is seated 1.2 cm into the shroud, so
        # only about 1.6 cm stands proud and no gap opens above it on the sloping shell.
        at, d = shell.at(0, rim_theta(0) + 7.5, 0.006)
        fwd = Vector((0, -1, 0))
        mount = mount_box(f"helmet_nvg_mount_{tag}", at - fwd * 0.012, fwd, 0.028, 0.036, 0.024, tag, bevel=0.003)   # review 03c-2: block, 1.2 cm proud
        assign(mount, M_HARD)
        parts += [shroud, mount]
        # Hook-and-loop panels: crown and back.
        n_ = 6 if tag == "low" else 16
        crown = shell_patch(f"helmet_loop_crown_{tag}", shell, [-28 + 56 * k / n_ for k in range(n_ + 1)],
                            lambda ph: [52 + 6 * q for q in range(4)], 0.0, 0.0025)
        back = shell_patch(f"helmet_loop_back_{tag}", shell, [152 + 56 * k / n_ for k in range(n_ + 1)],
                           lambda ph: [rim_theta(ph) + 15 + 6 * q for q in range(4)], 0.0, 0.002)
        for o in (crown, back):
            assign(o, M_PATCH)
        parts += [crown, back]
        put(parts, tag)

    if not plain:
        # Headset: oval ear cups over the ears, cushion against the head, hung from the rails.
        cups = {}
        for sx in (1, -1):
            c, xo = ears[sx]
            X = Vector((sx, 0, 0))
            base = Vector((sx * (xo - 0.012), c.y + 0.004, c.z + 0.004))   # review 03c-1: up and back
            for tag, segs in (("low", 14), ("high", 40)):
                cush = lathe(f"headset_cushion_{'l' if sx > 0 else 'r'}_{tag}", base, X, UP,
                             [(0.028, 0.0), (0.039, 0.0), (0.041, 0.007), (0.038, 0.014)], segs, squash=1.15)
                cup = lathe(f"headset_cup_{'l' if sx > 0 else 'r'}_{tag}", base + X * 0.013, X, UP,
                            [(0.038, 0.0), (0.039, 0.012), (0.035, 0.026), (0.025, 0.034), (0.0, 0.036)], segs,
                            squash=1.12)
                if tag == "high":
                    for o in (cush, cup):
                        G.subdivide(o)
                assign(cush, M_HARD)
                assign(cup, M_CUP)
                # Rail adapter arm: from the top of the cup up to the rail above the ear.
                top = base + X * 0.024 + UP * (0.039 * 1.12 - 0.006)
                rail_pt, d = shell.at(sx * 95, rim_theta(95) + 7, 0.009)
                arm_u = (rail_pt - top)
                length = arm_u.length
                arm_u.normalize()
                arm_n = (X - arm_u * X.dot(arm_u)).normalized()
                arm = box(f"headset_arm_{'l' if sx > 0 else 'r'}_{tag}", top - arm_n * 0.003 + arm_u * (length / 2) - arm_u * 0.0,
                          arm_u.cross(arm_n).normalized(), arm_u, arm_n, 0.014, length + 0.01, 0.005)
                arm.data.set_sharp_from_angle(angle=math.radians(40))
                assign(arm, M_HARD)
                put([cush, cup, arm], tag)
            cups[sx] = base
            rep[f"cup_{'l' if sx > 0 else 'r'}_base"] = [round(x, 3) for x in base]

        # Mic boom from the front of the right cup to just ahead of the right mouth corner.
        face = [p for p in head if abs(p.x) < 0.01 and 1.62 < p.z < 1.68]
        lip = min(face, key=lambda p: p.y)
        mouth = Vector((-0.026, lip.y + 0.018, lip.z - 0.004))
        tip = mouth + Vector((-0.004, -0.016, 0))
        start = cups[-1] + Vector((-0.030, -0.030, -0.012))
        ctrl = Vector((start.x - 0.012, (start.y + tip.y) / 2 - 0.01, (start.z + tip.z) / 2))
        path = []
        for k in range(13):
            t = k / 12
            p = start * (1 - t) ** 2 + ctrl * 2 * t * (1 - t) + tip * t * t
            hit, _, _, dist = tree.find_nearest(p)
            if hit is not None and dist < 0.010:           # keep the boom off the cheek
                p = hit + (p - hit).normalized() * 0.010
            path.append(p)
        rep["mic_min_clearance_m"] = round(min(tree.find_nearest(p)[3] for p in path), 4)
        for tag, sides in (("low", 5), ("high", 10)):
            boom = tube(f"headset_boom_{tag}", path, 0.0022, sides)
            dirn = (path[-1] - path[-2]).normalized()
            mic = lathe(f"headset_mic_{tag}", path[-1] - dirn * 0.004, dirn, UP,
                        [(0.0065, 0.0), (0.0075, 0.006), (0.0075, 0.014), (0.0055, 0.020), (0.0, 0.021)],
                        8 if tag == "low" else 16)
            for o in (boom, mic):
                assign(o, M_HARD)
            put([boom, mic], tag)

    # Chin strap (user 2026-12-21, review 03c-1 later-stages note): from inside the rim in front of
    # each ear cup, down the cheek and under the chin, 1.8 cm webbing lying 3 mm off the skin.
    chin_pts = [p for p in head if abs(p.x) < 0.015 and p.y < centre.y - 0.04]
    chin = min(chin_pts, key=lambda p: p.z)
    rep["chin_bottom"] = [round(x, 3) for x in chin]

    def on_skin(p, gap=0.003):
        hit, nrm, _, _ = tree.find_nearest(p)
        if hit is None:
            return p, Vector((0, 0, -1))
        if (p - hit).dot(nrm) < gap:
            p = hit + nrm * gap
        return p, nrm

    half = []
    for sx in (-1, 1):                                  # right side, then left
        top, _ = shell.at(sx * 68, rim_theta(sx * 68) + 3, outer=False)
        jaw = Vector((sx * 0.058, chin.y + 0.030, chin.z + 0.022))      # review 03d-6: angled forward
        bot = Vector((sx * 0.012, chin.y + 0.012, chin.z - 0.004))
        seg = []
        for k in range(11):
            t = k / 10
            seg.append(top * (1 - t) ** 2 + jaw * 2 * t * (1 - t) + bot * t * t)
        half.append(seg if sx < 0 else seg[::-1])
    path = half[0] + [Vector((0, chin.y + 0.012, chin.z - 0.004))] + half[1]
    snapped = [on_skin(p) for p in path]
    for tag in ("low", "high"):
        pts = snapped if tag == "high" else snapped[::2] + ([snapped[-1]] if len(snapped) % 2 == 0 else [])
        P, N = [], []
        for k, (p, nrm) in enumerate(pts):
            t = (pts[min(k + 1, len(pts) - 1)][0] - pts[max(k - 1, 0)][0]).normalized()
            w = t.cross(nrm).normalized() * 0.009
            P.append([p - w, p + w])
            N.append([nrm, nrm])
        strap = sheet(f"helmet_chinstrap_{tag}", P, N, 0.002)
        assign(strap, bpy.data.materials["M_iron_strap" if C.IRON else "M_pouch"])   # matte coyote webbing
        put([strap], tag)

    # Hair under the helmet: a separate variant pressed inside the shell (the bare-head hair stays).
    hh = G.duplicate(hair, "hair_helmet")
    moved = 0
    for v in hh.data.vertices:
        p = hh.matrix_world @ v.co
        rel = p - centre
        r = rel.length
        th = math.degrees(math.asin(max(-1, min(1, rel.z / r))))
        ph = math.degrees(math.atan2(rel.x, -rel.y))
        if th > rim_theta(ph) - 6:
            lim = shell.r_in(ph, th) - 0.006
            if r > lim:
                v.co = hh.matrix_world.inverted() @ (centre + rel.normalized() * lim)
                moved += 1
    rep["hair_helmet_verts_pressed"] = moved
    low.append(hh)
    return shell


# ------------------------------------------------------------------ hair (user 2026-12-21)
# Our own short military cut replaces the MakeHuman short02 cards (a bulky cap with a straight
# hairline). Hairline height (z, m) by azimuth around the head axis through the ears, from the
# front (0) to the back (180): forehead, slight temple recession, sideburn in front of the ear,
# around the top of the ear, tapering down to the nape.
# Review 03e-1/2: gentler slopes (steep drops cut square notches), a slight M at the temples, a
# softer sideburn and a nape raised 1.5 cm.
HAIRLINE = [tuple(h) for h in C.CHARACTER["look"]["hairline"]["heights"]]   # character.json


def hairline_z(ph):
    ph = abs(ph)
    for (a, za), (b, zb) in zip(HAIRLINE, HAIRLINE[1:]):
        if ph <= b:
            t = (ph - a) / (b - a)
            t = t * t * (3 - 2 * t)
            return za + (zb - za) * t
    return HAIRLINE[-1][1]


def build_hair(baked, bones, co, report):
    """Close-cropped hair shell on the scalp: 5-6 mm on top fading to 2.5 mm on the sides and back,
    feathered to under a millimetre at the hairline. Cut from the body topology (subdivided once
    for a finer hairline), weighted like the scalp under it."""
    ear_y = report["helmet"]["ear_centre_l"][1] if "helmet" in report else -0.072
    axis = Vector((0, ear_y, 0))

    def az(p):
        return math.degrees(math.atan2(p.x, -(p.y - axis.y)))

    keep = lambda i: bones[i] in ("head", "scalp", "neck_01") and co[i].z > hairline_z(az(co[i])) - 0.02  # noqa: E731
    sh = G.make_shell(baked, "hair_new", keep, drop_islands=True)
    bm = bmesh.new()
    bm.from_mesh(sh.data)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    mw = sh.matrix_world
    over = lambda v: (mw @ v.co).z - hairline_z(az(mw @ v.co))  # noqa: E731  (> 0: above the hairline)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(over(v) < 0 for v in f.verts)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # A clean hairline: each vertex below the line slides along its edges to where they cross it.
    d = {v: over(v) for v in bm.verts}
    moves = {}
    for v in bm.verts:
        if d[v] >= 0:
            continue
        pts = []
        for e in v.link_edges:
            o = e.other_vert(v)
            if d[o] > 0:
                t = d[v] / (d[v] - d[o])
                pts.append(v.co.lerp(o.co, t))
        if pts:
            moves[v] = sum(pts, Vector()) / len(pts)
    for v, c in moves.items():
        v.co = c
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(d[v] < 0 and v not in moves for v in f.verts)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_degenerate(bm, dist=0.0004, edges=bm.edges[:])
    # Review 03e-1: relax the hairline loop along itself, then put it back on the scalp, so the
    # edge reads as a soft curve rather than mesh steps.
    btree = BVHTree.FromObject(baked, bpy.context.evaluated_depsgraph_get())
    inv = mw.inverted()
    edge_vs = [v for v in bm.verts if v.is_boundary]
    for _ in range(12):
        new = {}
        for v in edge_vs:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2:
                new[v] = v.co * 0.4 + (nb[0].co + nb[1].co) * 0.3
        for v, c in new.items():
            q, _, _, _ = btree.find_nearest(mw @ c)
            v.co = inv @ q if q is not None else c
    bm.to_mesh(sh.data)
    bm.free()

    def thick(p):
        q = mw @ p
        above = q.z - hairline_z(az(q))
        feather = min(1.0, max(0.0, above / 0.014))
        feather = feather * feather * (3 - 2 * feather)
        top = min(1.0, max(0.0, (q.z - 1.79) / 0.04))          # longer on top, faded sides
        return 0.0008 + feather * (0.0025 + 0.0030 * top)
    G.offset_along_normals(sh, thick, smooth_iters=3)
    old = bpy.data.objects.get("hair")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    sh.name = sh.data.name = "hair"
    mat = bpy.data.materials.get("M_hair") or material("M_hair", (0.075, 0.052, 0.034), 0.88)   # dark brown, matte (reference head studies)
    sh.data.materials.clear()
    sh.data.materials.append(mat)
    for poly in sh.data.polygons:
        poly.use_smooth = True
    bpy.context.view_layer.objects.active = sh
    for o in bpy.context.selected_objects:
        o.select_set(False)
    sh.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    tris = sum(len(p.vertices) - 2 for p in sh.data.polygons)
    report["hair"] = {"triangles": tris, "hairline": HAIRLINE, "source": "own shell (replaces MakeHuman short02)"}
    return sh


# ------------------------------------------------------------------ drop-leg holster (pass 03d)
HOLSTER_TOP_Z = 0.900      # top of the pistol's slide (where the grip meets it)
HOLSTER_STRAPS_Z = (0.835, 0.735)


def wrap_patch(name, tree, a, d, n, half_ang, t0, t1, cols, rows, lift, thick, flat=0.5, samples=10):
    """Stiff panel curved around the axis a + d*t (a limb), centred on direction n.
    Taut along its length: each column is a straight line in t, fitted to the limb surface and
    pushed out until it clears every sample, so the panel follows the limb's taper instead of
    standing off the narrow end (review 08h: the holster floated 2-3 cm off the thigh).
    flat blends the curve toward the tangent plane (0 = hugging). Returns (sheet, slope), the
    slope being dr/dt of the middle column."""
    e1 = (n - d * n.dot(d)).normalized()
    e2 = d.cross(e1).normalized()
    lines = []
    for i in range(cols + 1):
        ang = -half_ang + 2 * half_ang * i / cols
        r_dir = e1 * math.cos(ang) + e2 * math.sin(ang)
        pts = []
        for j in range(samples + 1):
            t = t0 + (t1 - t0) * j / samples
            c = a + d * t
            hit, _, _, _ = tree.ray_cast(c + r_dir * 0.3, -r_dir, 0.3)
            if hit is not None:
                pts.append((t, (hit - c).dot(r_dir)))
        if len(pts) < 2:
            lines.append((max([p[1] for p in pts] + [0.0]), 0.0))
            continue
        mt = sum(p[0] for p in pts) / len(pts)
        mr = sum(p[1] for p in pts) / len(pts)
        var = sum((p[0] - mt) ** 2 for p in pts) or 1e-9
        k = sum((p[0] - mt) * (p[1] - mr) for p in pts) / var
        b = mr - k * mt
        b += max(0.0, max(p[1] - (b + k * p[0]) for p in pts))   # clear every sample
        lines.append((b, k))
    P, N = [], []
    for i in range(cols + 1):
        ang = -half_ang + 2 * half_ang * i / cols
        r_dir = e1 * math.cos(ang) + e2 * math.sin(ang)
        pr, nr = [], []
        for j in range(rows + 1):
            t = t0 + (t1 - t0) * j / rows
            ri = lines[i][0] + lines[i][1] * t
            # Tangent plane at the centre column (the limb bone is off-centre in the limb, so the
            # outermost column would push the middle of the panel off the surface).
            r0 = lines[cols // 2][0] + lines[cols // 2][1] * t
            r_flat = r0 / max(0.2, math.cos(ang))
            r = max(ri, ri * (1 - flat) + r_flat * flat) + lift
            pr.append(a + d * t + r_dir * r)
            nr.append(r_dir)
        P.append(pr)
        N.append(nr)
    return sheet(name, P, N, thick), lines[cols // 2][1]


def build_holster(L, pants_low, belt_low, mats, low, high, report):
    """Generic drop-leg holster on the right thigh (no branding): leg hanger from the belt,
    platform, two thigh straps with front buckles, polymer holster shell with a retention hood.
    Empty: the pistol is a separate weapon asset on socket_holster_r."""
    M_HOL, M_STRAP, M_WEBBING = mats
    rep = report.setdefault("holster", {})
    right = lambda c: c.x < -0.012  # noqa: E731
    pockets = [o for o in [bpy.data.objects.get("pocket_thigh_r_low")] if o]
    a = L.h["thigh_r"]
    d = (L.t["thigh_r"] - a).normalized()
    # Review 08h: the right cargo pocket is a flat panel that stood up to 4 cm off the round thigh,
    # and the holster stacked on it, floating off the leg. The thigh straps press the pocket flat
    # against the leg: pull every vertex to at most 4 mm over the trouser surface.
    ptree = multi_bvh([pants_low], keep=right)
    squashed = 0
    for po in [o for o in bpy.data.objects if o.name.startswith("pocket_thigh_r_") and o.type == "MESH"]:
        mw, mi = po.matrix_world, po.matrix_world.inverted()
        for v in po.data.vertices:
            w = mw @ v.co
            c = a + d * (w - a).dot(d)
            r_dir = w - c
            if r_dir.length < 1e-6:
                continue
            r_dir.normalize()
            hit, _, _, _ = ptree.ray_cast(c + r_dir * 0.3, -r_dir, 0.3)
            if hit is None:
                continue
            excess = (w - hit).dot(r_dir)
            if excess > 0.004:
                v.co = mi @ (w - r_dir * (excess - 0.004))
                squashed += 1
        po.data.update()
    bpy.context.view_layer.update()
    rep["pocket_vertices_pressed"] = squashed
    leg = multi_bvh([pants_low] + pockets, keep=right)
    t_at = lambda z: (a.z - z) / -d.z  # noqa: E731
    # Facing: outer thigh, turned 12 degrees forward (sheet-1 FRONT shows the holster face).
    n = Vector((-math.cos(math.radians(12)), -math.sin(math.radians(12)), 0))
    u = (-d - n * (-d).dot(n)).normalized()        # up along the thigh
    s = u.cross(n).normalized()
    if s.y > 0:
        s = -s                                     # s points forward
    put = lambda objs, tag: (low if tag == "low" else high).extend(objs)  # noqa: E731

    # Thigh straps: 3.8 cm webbing around the trouser leg, buckles on the front of the thigh.
    straps = {}
    for k, z in enumerate(HOLSTER_STRAPS_Z):
        ts = [t_at(z) - 0.019 + i * 0.019 for i in range(3)]
        for tag, segs in (("low", 32), ("high", 40)):
            st = band(f"holster_thigh_strap_{k}_{tag}", leg, a, d, ts, segs, 0.0065 if C.REBEL else 0.0038, 0.0020, reach=0.2)
            assign(st, M_WEBBING)                             # matte woven strap (review 05c-2: read as metal hoops)
            put([st], tag)
            straps[k, tag] = st
        stree = multi_bvh([straps[k, "low"]])
        f = Vector((0.15, -1, 0)).normalized()
        c = a + d * t_at(z)
        hit, _, _, _ = stree.ray_cast(c + f * 0.3, -f, 0.3)
        for tag in ("low", "high"):
            bk = mount_box(f"holster_buckle_{k}_{tag}", hit, f, 0.050, 0.036, 0.010, tag, bevel=0.002)
            assign(bk, M_STRAP)
            put([bk], tag)

    # Platform: 12 x 20 cm, over the straps, between them and the holster.
    strap_tree = multi_bvh([pants_low] + pockets + [straps[0, "low"], straps[1, "low"]], keep=right)
    plat_t0, plat_t1 = t_at(HOLSTER_TOP_Z - 0.015), t_at(HOLSTER_TOP_Z - 0.215)
    for tag, cols, rows in (("low", 4, 2), ("high", 12, 6)):
        pl, slope = wrap_patch(f"holster_platform_{tag}", strap_tree, a, d, n, 0.40, plat_t0, plat_t1, cols,
                               rows, 0.002, 0.006)   # review 03d-1: narrower, thinner plate behind the shell
        if tag == "high":
            m = pl.modifiers.new("bevel", "BEVEL")
            m.width, m.segments, m.limit_method = 0.002, 2, "ANGLE"
            G.apply_modifiers(pl)
        assign(pl, M_HOL)
        put([pl], tag)
        if tag == "low":
            ptree = multi_bvh([pl])
    # The platform follows the thigh's taper (review 08h); tilt the holster frame onto its face
    # (u along the face, n its outward normal) so the shell and the pistol socket sit flush.
    e1 = (n - d * n.dot(d)).normalized()
    u = (-(d + e1 * slope)).normalized()
    n = (n - u * n.dot(u)).normalized()
    s = u.cross(n).normalized()
    if s.y > 0:
        s = -s
    rep["platform_taper_deg"] = round(math.degrees(math.atan(slope)), 1)
    # Holster frame: origin at the top of the slide, on the platform's outer face.
    mid_z = HOLSTER_TOP_Z - 0.11
    cm = a + d * t_at(mid_z)
    hit, _, _, _ = ptree.ray_cast(cm + n * 0.4, -n, 0.4)
    back = hit + n * 0.001
    O = back + u * (HOLSTER_TOP_Z - mid_z) / max(0.5, u.z) * 1.0
    rep["platform_offset_m"] = round((hit - cm).dot(n), 3)

    def part(name, s0, s1, u0, u1, n0, n1, mat, tag, bevel):
        c = O + s * ((s0 + s1) / 2) + u * ((u0 + u1) / 2) + n * n0
        o = box(f"{name}_{tag}", c, s, u, n, s1 - s0, u1 - u0, n1 - n0)
        if tag == "high" and bevel:
            m = o.modifiers.new("bevel", "BEVEL")
            m.width, m.segments = bevel, 3
            G.apply_modifiers(o)
        o.data.set_sharp_from_angle(angle=math.radians(40))
        assign(o, mat)
        return o

    for tag in ("low", "high"):
        objs = [
            # polymer shell over slide and trigger guard, retention hood over the slide rear
            # Review 03d-1: pistol-shaped. A wide upper body over the trigger guard, then a narrow
            # slide channel to the muzzle, so the silhouette steps in below the guard.
            part("holster_shell", -0.050, 0.036, -0.112, -0.045, 0.0, 0.050, M_HOL, tag, 0.008),
            part("holster_channel", -0.008, 0.036, -0.202, -0.108, 0.003, 0.047, M_HOL, tag, 0.010),
            part("holster_hood", 0.002, 0.038, -0.050, 0.004, 0.006, 0.048, M_HOL, tag, 0.006),
        ]
        put(objs, tag)
    # User 2026-12-21: the holster ships empty. The pistol is a separate weapon asset that the game
    # attaches to socket_holster_r and moves to socket_hand_r when drawn. Record the holstered
    # pistol frame here for stage 06 (socket) and for the pistol asset (fit), in Blender world axes.
    # Weapon frame (asset contract section 4): origin at the grip, forward = bore (muzzle down
    # here), up = top of the slide (forward on the body).
    grip_origin = O + s * (-0.018) + u * (-0.032) + n * 0.025
    fwd, upw = -u, s
    rep["socket_holster_r"] = {
        "parent": "thigh_r",
        "origin_m": [round(x, 4) for x in grip_origin],
        "forward": [round(x, 4) for x in fwd],
        "up": [round(x, 4) for x in upw],
        "pistol_fit_m": {"slide_length": 0.19, "slide_height": 0.032, "slide_width": 0.025,
                         "grip_angle_deg": 18, "slide_top_above_origin": 0.032},
    }
    rep["holster_bottom_z"] = round((O + u * -0.205).z, 3)

    # Leg hanger: 4.5 cm strap from over the belt down the hip to the platform top, with a buckle.
    htree = multi_bvh([pants_low, belt_low] + pockets, keep=right)
    belt_top = max((belt_low.matrix_world @ v.co).z for v in belt_low.data.vertices)
    plat_top = (a + d * plat_t0).z
    top_pt = back + u * ((plat_top - back.z) / u.z)
    P, N = [], []
    zs = [belt_top - 0.004 - (belt_top - 0.004 - plat_top + 0.012) * k / 8 for k in range(9)]
    plat_off = (top_pt - (a + d * t_at(plat_top))).dot(n)
    for z in zs:
        q = top_pt + Vector((0, 0, z - top_pt.z))
        h_, _, _, _ = htree.ray_cast(q + n * 0.4, -n, 0.5)
        c_ = a + d * t_at(z) if z < a.z else Vector((a.x, a.y, z))
        off = (h_ - q).dot(n) if h_ is not None else 0.0
        ramp = max(0.0, min(1.0, 1 - (z - plat_top) / 0.04))
        off = max(off + 0.003, off * (1 - ramp) + ramp * 0.004)
        p = q + n * off
        P.append([p - s * 0.0225, p + s * 0.0225])
        N.append([n, n])
    for tag in ("low", "high"):
        hg = sheet(f"holster_hanger_{tag}", P, N, 0.003)
        assign(hg, M_WEBBING)
        pz = plat_top + 0.035
        q = top_pt + Vector((0, 0, pz - top_pt.z))
        h_, _, _, _ = multi_bvh([hg]).ray_cast(q + n * 0.4, -n, 0.5)
        bk = mount_box(f"holster_hanger_buckle_{tag}", h_ if h_ is not None else q, n, 0.052, 0.034, 0.009, tag,
                       bevel=0.002)
        assign(bk, M_STRAP)
        put([hg, bk], tag)
    rep["hanger_top_z"] = round(zs[0], 3)


# ------------------------------------------------------------------ main
def main():
    C.load_stage("02_clothing")
    rig, baked, body_game = bpy.data.objects["rig"], bpy.data.objects["body_baked"], bpy.data.objects["body_game"]
    L = G.Landmarks(rig)
    bones = G.dominant_bones(baked)
    co = [baked.matrix_world @ v.co for v in baked.data.vertices]
    shirt_low, pants_low = bpy.data.objects["shirt_low"], bpy.data.objects["pants_low"]
    pants_high = bpy.data.objects["pants_high"]
    report = {"stage": "03_gear", "pass": PASS, "sole_m": [SOLE_BOTTOM, SOLE_TOP]}
    CD.build(L, report, coarse=C.REBEL)

    M_BOOT = material("M_boot", (0.25, 0.19, 0.13), 0.85)   # mid coyote (review 03a: was the lightest value)
    M_POUCH = material("M_pouch", (0.29, 0.23, 0.16), 0.85)  # darker coyote so pouches separate from the camo
    M_SOLE = material("M_sole", (0.08, 0.07, 0.06), 0.75)
    M_GLOVE = material("M_glove", (0.21, 0.16, 0.11), 0.75)   # darker than the skin, as on the sheet
    M_HARD = material("M_hardware", (0.07, 0.07, 0.06), 0.8)
    # Review 08h: the dark-grey guard read as a spike edge-on; a darker shade of the glove leather
    # reads as part of the glove.
    M_GUARD = material("M_glove_guard", (0.13, 0.10, 0.07), 0.65)
    M_PADCAP = material("M_padcap", (0.20, 0.19, 0.15), 0.6)
    M_CAMO = bpy.data.materials["M_clothing"]
    M_WEB = material("M_webbing", (0.20, 0.19, 0.14), 0.85)   # ranger-green padded belt (sheet palette), separates from pouches

    low, high = [], []

    # --- boots
    boot_shell, soles = build_boots(L, baked, bones, co)
    boot_high = G.duplicate(boot_shell, "boots_high")
    G.subdivide(boot_high, levels=2)
    boot_low = G.duplicate(boot_shell, "boots_low")
    for o in (boot_low, boot_high):
        assign(o, M_BOOT)
    for s_ in soles:
        assign(s_, M_SOLE)
    sole_high = [G.duplicate(s_, s_.name + "_high") for s_ in soles]
    for s_ in sole_high:
        m = s_.modifiers.new("bevel", "BEVEL")
        m.width, m.segments = 0.003, 2
        G.apply_modifiers(s_)
    low += [boot_low, *soles]
    high += [boot_high, *sole_high]
    # Trouser hem blouses over the boot top: keep the fabric outside the boot.
    boot_tree = multi_bvh([boot_low])
    over, gap = (0.10, 0.007) if C.REBEL else (0.03, 0.003)      # trousers and boots differ in colour there
    report["pants_verts_cleared_over_boot"] = clear_out_of(pants_low, boot_tree, L.boot_top_z + over, gap)
    clear_out_of(pants_high, multi_bvh([boot_high]), L.boot_top_z + over, gap)

    # --- gloves
    glove_shell = build_gloves(L, baked, bones, co)
    glove_high = G.duplicate(glove_shell, "gloves_high")
    G.subdivide(glove_high)
    glove_low = G.duplicate(glove_shell, "gloves_low")
    decimate(glove_low, 2200)
    for o in (glove_low, glove_high):
        assign(o, M_GLOVE)
    low.append(glove_low)
    high.append(glove_high)
    for side in "lr":
        flen = (L.h[f"hand_{side}"] - L.h[f"lowerarm_{side}"]).length
        a = L.h[f"lowerarm_{side}"]
        d = L.h[f"hand_{side}"] - a
        sx = 1 if side == "l" else -1
        gtree = multi_bvh([glove_shell], keep=lambda c, sx=sx: c.x * sx > 0)
        ts = [d.length - GLOVE_CUFF + 0.004 + i * 0.012 for i in range(3)]   # 2.4 cm wrist strap
        for tag, segs in (("low", 14), ("high", 32)):
            strap = band(f"glove_strap_{side}_{tag}", gtree, a, d, ts, segs, 0.0008, 0.003, reach=0.08)
            assign(strap, M_GLOVE)
            (low if tag == "low" else high).append(strap)
        cen, back, along = hand_frame(L, side, bones, co)
        report[f"hand_back_{side}"] = [round(x, 2) for x in back]
        for tag, rings, segs in (("low", 3, 14), ("high", 6, 32)):
            guard = dome(f"knuckle_guard_{side}_{tag}", gtree, cen + back * 0.05, along,
                         0.092, 0.036, 0.008, rings, segs, base=0.0045, square=3.0)   # clears the decimated glove (03e)
            assign(guard, M_GUARD)
            (low if tag == "low" else high).append(guard)
        report[f"glove_{side}_forearm_len"] = round(flen, 3)

    # --- knee pads (cap + upper and lower strap)
    domes = {}
    for side in C.OUTFIT.get("knee_pads", "lr"):
        sx = 1 if side == "l" else -1
        ptree = multi_bvh([pants_low], keep=lambda c, sx=sx: c.x * sx > 0)
        knee = L.h[f"calf_{side}"]
        thigh_d = (L.h[f"thigh_{side}"] - knee).normalized()
        centre = knee - thigh_d * 0.015 + Vector((0, -0.3, 0))
        for tag, rings, segs in (("low", 4, 16), ("high", 14, 48)):
            cap = dome(f"kneepad_{side}_{tag}", ptree, centre, thigh_d, 0.145, 0.170, 0.022, rings, segs, square=4.0)   # user 2026-12-21: wider (was 11.5 cm)
            assign(cap, M_PADCAP)
            (low if tag == "low" else high).append(cap)
        loc, kn, _, _ = ptree.find_nearest(centre)
        ku = (thigh_d - kn * thigh_d.dot(kn)).normalized()
        domes[side] = (loc, ku, ku.cross(kn).normalized(), kn, 0.145, 0.170)
        calf_d = (L.t[f"calf_{side}"] - knee).normalized()
        for name, a, d in (("upper", knee, thigh_d), ("lower", knee, calf_d)):
            ts = [0.07 + i * 0.0125 for i in range(3)]
            for tag, segs in (("low", 16), ("high", 32)):
                strap = band(f"kneepad_strap_{name}_{side}_{tag}", ptree, a, d, ts, segs, 0.0038, 0.0018, reach=0.16, follow=True)
                assign(strap, M_WEB)
                (low if tag == "low" else high).append(strap)

    # --- battle belt: padded belt over the trouser waistband, buckle, pouches
    hips_y = (L.h["thigh_l"].y + L.h["thigh_r"].y) / 2
    torso_only = lambda c: abs(c.x) < 0.22  # noqa: E731  (keeps the sleeves out of the waist rays)
    wtree = multi_bvh([pants_low, shirt_low], keep=torso_only)
    a = Vector((0, hips_y, L.waist_z - 0.045))
    ts = [i * 0.0138 for i in range(5)]                   # 5.5 cm padded belt
    belts = {}
    for tag, segs in (("low", 28), ("high", 64)):
        belts[tag] = band(f"belt_{tag}", wtree, a, Vector((0, 0, 1)), ts, segs, 0.002, 0.016, reach=0.3)
        assign(belts[tag], M_WEB)
        (low if tag == "low" else high).append(belts[tag])
    # buckle on the front
    btree = multi_bvh([belts["low"]])
    front = Vector((0, hips_y - 0.4, L.waist_z - 0.018))
    q, n, _, _ = btree.find_nearest(front)
    s_, u_ = Vector((1, 0, 0)), Vector((0, 0, 1))
    n = Vector((0, -1, 0))
    for tag in ("low", "high"):
        bk = box(f"belt_buckle_{tag}", q + n * 0.004, s_, u_, n, 0.065, 0.048, 0.012)
        if tag == "high":
            m = bk.modifiers.new("bevel", "BEVEL")
            m.width, m.segments = 0.003, 2
            G.apply_modifiers(bk)
        bk.data.set_sharp_from_angle(angle=math.radians(40))
        assign(bk, M_HARD)
        (low if tag == "low" else high).append(bk)
    # Pouches hang from the belt face: top at the belt's top edge, back plane resting on the
    # outermost surface (belt, then hips below it), standing 5-7 cm proud. Right hip stays
    # clear for the drop-leg holster (pass 03d).
    otree = multi_bvh([belts["low"], pants_low, shirt_low], keep=torso_only)
    belt_top = a.z + ts[-1]
    # Review 03a-2: rear pouches spaced 3-4 cm from the IFAK; IFAK wide and flat (about 4 cm).
    # User 2026-12-21: thinner pouches, with buckles on the flaps.
    pouches = [("pouch_front_l", 52, 0.095, 0.120, 0.036), ("pouch_front_r", -52, 0.095, 0.120, 0.036),
               ("pouch_rear_l", 110, 0.100, 0.115, 0.036), ("pouch_rear_r", -110, 0.100, 0.115, 0.036),
               ("pouch_ifak", 180, 0.170, 0.100, 0.030)]
    if C.REBEL:                               # the outfit brings its own pouches
        pouches = []
    if C.IRON:
        pouches = [p for p in pouches if p[0][6:] in C.OUTFIT["pouches"]]
    up = Vector((0, 0, 1))
    for name, ang, w, h, depth in pouches:
        n = Vector((math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0))
        s_ = up.cross(n).normalized()
        axis = Vector((0, hips_y, belt_top - 0.008 - h / 2))   # top just below the belt edge
        rows = {}
        for i in range(5):
            for j in range(5):
                c = axis + s_ * ((i / 4 - 0.5) * w) + up * ((j / 4 - 0.5) * h)
                hit, _, _, _ = otree.ray_cast(c + n * 0.5, -n, 0.5)
                if hit is not None:
                    rows[j] = max(rows.get(j, 0.0), (hit - axis).dot(n))
        back_top = max(rows.get(j, 0.0) for j in (3, 4))
        back_bot = max([rows.get(j, 0.0) for j in (0, 1)] + [back_top])
        # A pouch hangs from the belt and leans on the hip or seat below it, instead of being
        # pushed straight out (review 03a-2: rear pouches stood 10-12 cm off the back).
        tilt = min(math.radians(30), math.atan2(back_bot - back_top, h * 0.75))
        u_t = up * math.cos(tilt) - n * math.sin(tilt)
        n_t = n * math.cos(tilt) + up * math.sin(tilt)
        top = axis + up * (h / 2) + n * (back_top + 0.003)
        origin = top - u_t * (h / 2)
        back = back_top
        for tag in ("low", "high"):
            body_ = box(f"{name}_{tag}", origin, s_, u_t, n_t, w, h, depth)
            # Flap: a thin lid over the front face (one clean outline in profile, review 03a-3),
            # closed by a side-release buckle at its lower edge.
            flap_h = 0.052
            flap = box(f"{name}_flap_{tag}", top - u_t * (flap_h / 2) + n_t * (depth - 0.002), s_, u_t, n_t,
                       w + 0.006, flap_h, 0.006)
            buckle = box(f"{name}_buckle_{tag}", top - u_t * flap_h + n_t * (depth + 0.003), s_, u_t, n_t,
                         0.022, 0.030, 0.006)
            buckle.data.set_sharp_from_angle(angle=math.radians(40))
            if tag == "high":
                m = buckle.modifiers.new("bevel", "BEVEL")
                m.width, m.segments = 0.0015, 2
                G.apply_modifiers(buckle)
            assign(buckle, M_HARD)
            (low if tag == "low" else high).append(buckle)
            for o, bw in ((body_, 0.006), (flap, 0.002)):
                if tag == "high":
                    m = o.modifiers.new("bevel", "BEVEL")
                    m.width, m.segments = bw, 3
                    G.apply_modifiers(o)
                o.data.set_sharp_from_angle(angle=math.radians(40))
                assign(o, M_POUCH)
                (low if tag == "low" else high).append(o)
        report.setdefault("pouch_tilt_deg", {})[name] = round(math.degrees(tilt), 1)
        report.setdefault("pouch_back_offset_m", {})[name] = round(back, 3)

    # --- the upper body and the head: the operator outfit, or the rebel outfit after the holster
    if not C.REBEL:
        # --- plate carrier (pass 03b)
        M_MAG = material("M_magazine", (0.09, 0.085, 0.075), 0.6)
        M_PATCH = material("M_patch", (0.33, 0.27, 0.19), 0.95)
        if C.IRON:
            rough = {"helmet": 0.7, "black": 0.6, "lamp": 0.15}
            iron = {k: material(f"M_iron_{k}", v, rough.get(k, 0.88)) for k, v in C.OUTFIT["colors"].items()}
            for o in low + high:
                if o.data.materials[0] == M_POUCH:
                    o.data.materials[0] = iron["bag"]
            RIM_KEYS[:] = IG.rim_keys()
        plates = build_carrier(L, shirt_low, pants_low, belts["low"], (iron["carrier"] if C.IRON else M_CAMO, M_POUCH, M_HARD, M_MAG, M_PATCH),
                               low, high, report, slim=C.IRON)

        # --- helmet and headset (pass 03c): a separate, removable asset; hair_helmet replaces the hair
        M_CUP = material("M_headset", (0.22, 0.21, 0.16), 0.6)
        # Review 03c-1: the helmet cover reads a little darker than the carrier.
        if C.IRON:
            M_HELMET = iron["helmet"]
        else:
            M_HELMET = bpy.data.materials["M_carrier"].copy()
            M_HELMET.name = "M_helmet"
            next(n for n in M_HELMET.node_tree.nodes if n.type == "HUE_SAT").inputs["Value"].default_value = 0.62
            next(n for n in M_HELMET.node_tree.nodes if n.type == "HUE_SAT").inputs["Saturation"].default_value = 0.9   # review 03c-2: warmer
        hair = build_hair(baked, bones, co, report)
        # (messy locks are added after build_helmet has taken its pressed copy of the plain shell)
        shell = build_helmet(baked, bones, co, hair, (M_HELMET, M_POUCH, M_HARD, M_PATCH, M_CUP),
                     low, high, report, plain=C.IRON)
        ear_y = report["helmet"]["ear_centre_l"][1] if "helmet" in report else -0.072
        HD.add_locks(hair, lambda p: p.z - hairline_z(math.degrees(math.atan2(p.x, -(p.y - ear_y)))), report,
                     C.CHARACTER["look"])
        HD.build_brows(bpy.data.objects["eyebrows"], baked, C.CHARACTER["face"], report)

    # --- drop-leg holster with pistol (pass 03d)
    M_HOL = material("M_holster", (0.040, 0.040, 0.038), 0.7)   # near-black worn polymer (sheet-2)
    build_holster(L, pants_low, belts["low"], (M_HOL, M_HARD, M_WEB), low, high, report)

    # --- finished shapes on the blockout (template 1.5): same objects and names, more form
    detail = {"mats": {"web": M_WEB, "hard": M_HARD}, "band": band, "tree_of": multi_bvh, "domes": domes,
              "hips_y": hips_y, "sole_bottom": SOLE_BOTTOM, "sole_top": SOLE_TOP}
    if C.REBEL:
        col = C.OUTFIT["colors"]
        rough = {"accent": 0.9, "leather": 0.7, "helmet": 0.85, "steel": 0.55, "rust": 0.8, "pack": 0.6, "packtop": 0.6, "packmark": 0.6}
        mats = {k: material(f"M_rebel_{k}", v, rough.get(k, 0.88)) for k, v in col.items()}
        mats["canvas"] = material("M_rebel_canvas", [x * 1.28 for x in col["gear"]], 0.9)
        mats["wrap"] = material("M_rebel_wrap", [x * 0.80 for x in col["under"]], 0.95)
        mats["metal"] = material("M_rebel_metal", (0.30, 0.28, 0.24), 0.5)
        mats["glass"] = material("M_rebel_glass", (0.06, 0.07, 0.08), 0.15)
        for m, f in ((M_BOOT, 1.0), (M_GLOVE, 1.1), (M_GUARD, 0.8)):
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = srgb([x * f for x in col["leather"]])
        for o in low + high:                      # the shared gear in the rebels' own colours
            m = o.data.materials[0]
            if m == M_WEB:
                o.data.materials[0] = mats["gear"]
        RG.build({"L": L, "G": G, "low": low, "high": high, "report": report, "mats": mats, "hips_y": hips_y, "belt": belts["low"],
                  "assign": assign, "from_bmesh": from_bmesh, "multi_bvh": multi_bvh, "band": band, "box": box, "lathe": lathe,
                  "tube": tube, "decimate": decimate})
        HD.build_brows(bpy.data.objects["eyebrows"], baked, C.CHARACTER["face"], report)
        D.build_shared(detail)
    else:
        detail["mats"].update(patch=None if C.IRON else M_PATCH, carrier=iron["carrier"] if C.IRON else bpy.data.materials["M_carrier"])
        D.build({**detail, "plates": plates, "shell": shell, "rim_theta": rim_theta})
        if C.IRON:
            IG.build({"L": L, "G": G, "low": low, "high": high, "report": report, "mats": iron, "hips_y": hips_y, "belt": belts["low"],
                      "assign": assign, "from_bmesh": from_bmesh, "multi_bvh": multi_bvh, "band": band, "box": box, "lathe": lathe,
                      "tube": tube, "shell_patch": shell_patch}, plates, shell, rim_theta)
        if C.OUTFIT.get("head") == "bare":             # built like the others, then without a helmet: his own hair shows
            away = ("helmet_", "hair_helmet") + (("shoulder_strap_",) if "net_mantle_low" in bpy.data.objects else ())      # under the net the straps only push through it
            for group in (low, high):
                for o in [o for o in group if o.name.startswith(away)]:
                    group.remove(o)
                    bpy.data.objects.remove(o)
            for n in [o.name for o in bpy.data.objects if o.name.startswith(away)]:
                bpy.data.objects.remove(bpy.data.objects[n])
            bpy.data.objects["hair"].hide_render = False

    # --- game body: remove skin inside gloves and boots
    gbones = G.dominant_bones(body_game)
    gco = [body_game.matrix_world @ v.co for v in body_game.data.vertices]

    def hidden(i):
        b = gbones[i]
        if C.REBEL and b in ("head", "neck_01"):       # scarf and hood cover all but the eyes; a helmet comes off
            p = gco[i] - L.h["head"]
            if C.OUTFIT.get("class"):              # bare face and throat
                return False
            if C.OUTFIT["head"] != "hood" and p.z > -0.005:
                return False
            return not (p.y < -0.02 and -0.02 < p.z < 0.105)
        if b.startswith("hand_") or b.startswith(FINGERS) or b in G.FOOT_BONES:
            return True
        if b.startswith("lowerarm_"):
            side = G.side_of(b)
            flen = (L.h[f"hand_{side}"] - L.h[f"lowerarm_{side}"]).length
            return L.forearm_t(gco[i], side) > 1 - (GLOVE_CUFF - 0.02) / flen
        return b in G.LEG_BONES and gco[i].z < L.boot_top_z + 0.03   # covered by boot, then bloused hem

    bm = bmesh.new()
    bm.from_mesh(body_game.data)
    before = len(bm.faces)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(hidden(v.index) for v in f.verts)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    report["body_faces_removed"] = before - len(bm.faces)
    bm.to_mesh(body_game.data)
    bm.free()

    # --- weights, collections
    for o in low:
        G.transfer_weights(o, baked, rig)
    for o in high:
        o.hide_render = True

    def collection(name, objs):
        col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if col.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(col)
        for o in objs:
            for c in o.users_collection:
                c.objects.unlink(o)
            col.objects.link(o)

    collection("gear_low", low)
    collection("gear_high", high)
    for o in (boot_shell, glove_shell):
        collection("work", [o])
        o.hide_render = True

    # --- report
    game = [o for o in bpy.data.collections["game_low"].objects] + low
    gear_tris = {o.name: C.evaluated_triangles(o) for o in low}
    report["gear_low_triangles"] = gear_tris
    report["gear_low_total"] = sum(gear_tris.values())
    report["body_game_triangles"] = C.evaluated_triangles(body_game)
    report["lod0_total_so_far"] = sum(C.evaluated_triangles(o) for o in game) + sum(
        C.evaluated_triangles(bpy.data.objects[n]) for n in ("eyes", "eyebrows", "eyelashes"))   # hair_helmet is in low
    C.write_report("03_gear_report", report)
    C.log("gear tris", report["gear_low_total"], "LOD0 so far", report["lod0_total_so_far"])
    C.save_stage("03_gear")

    # --- review renders: game mesh, then the high set
    for o in bpy.data.collections["bake_high"].objects:
        o.hide_render = True
    for o in bpy.data.collections["game_low"].objects:
        o.hide_render = False
    hair = bpy.data.objects["hair"]
    hair.hide_render = "hair_helmet" in bpy.data.objects or C.REBEL                   # helmet on: the pressed hair variant is shown
    paths = C.render_views(f"{PASS}_gear", res=(960, 1080))
    C.contact_sheet(paths, f"{PASS}_gear_turnaround")
    paths = C.render_views(f"{PASS}_head", views=("front", "three_quarter", "left", "back", "right"),
                           res=(700, 700), frame=(1.48, 1.94))
    C.contact_sheet(paths, f"{PASS}_head_turnaround")
    paths = C.render_views(f"{PASS}_holster", views=("front", "three_quarter_r", "right", "back"),
                           res=(800, 800), frame=(0.55, 1.20), target_x=-0.12)
    C.contact_sheet(paths, f"{PASS}_holster_turnaround")
    for o in list(bpy.data.collections["game_low"].objects) + low:
        o.hide_render = True
    for o in list(bpy.data.collections["bake_high"].objects) + high + [body_game] + [o for o in [bpy.data.objects.get("hair_helmet")] if o]:
        o.hide_render = False
    hair.hide_render = "hair_helmet" in bpy.data.objects or C.REBEL
    paths = C.render_views(f"{PASS}_gear_high", views=("front", "three_quarter", "back"), res=(960, 1080))
    C.contact_sheet(paths, f"{PASS}_gear_high_turnaround")


if __name__ == "__main__":
    main()
