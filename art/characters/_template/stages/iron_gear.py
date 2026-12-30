"""The "iron" outfits: the operator's own uniform, boots, gloves, belt, holster and plate carrier, with one class's kit
instead of the rifleman's (stage 03 calls build()). The head, hands and hair use the operator's skin textures unchanged.

outfit.class picks the kit: "medic" (smooth helmet with a lamp, slim vest, square bag on the left hip).
Names decide the skinning in stage 07: helmet_* goes with the head, kit_* with the chest, pouch_* with the pelvis,
bag_* swings a little with the left thigh. Nothing hangs on the back: weapons are carried there.
"""
import math

import bmesh
import bpy
from mathutils import Vector

import common as C
import gear_detail as D
import rebel_gear as RG

UP = Vector((0, 0, 1))
# Rim of the smooth helmet: elevation over the head centre by angle from the front (see RIM_KEYS in stage 03).
RIM_KEYS = [(0, 25.0), (38, 23.0), (62, 17.0), (90, 15.0), (118, 9.0), (145, 1.0), (180, -4.0)]
BAG_ANGLE, BAG_Z = 101.0, 0.926               # where the medic's bag hangs: degrees from the front to the left, height of its middle
BAG = (0.236, 0.206, 0.150)                   # width, height, depth


def rim_keys():
    """The rim of this class's helmet."""
    if C.OUTFIT["class"] == "medic":
        return RIM_KEYS
    import iron_class
    return iron_class.RIMS[C.OUTFIT["class"]]


def frame(o, n, w, h, d, up=UP):
    F = D.Frame.__new__(D.Frame)
    F.n = Vector(n).normalized()
    F.s = up.cross(F.n).normalized()
    F.u = F.n.cross(F.s).normalized()
    F.o, F.w, F.h, F.d = Vector(o), w, h, d
    return F


def put(kit, name, colour, make, sharp=45):
    """make(tag) returns the part's mesh in world space."""
    for tag in ("low", "high"):
        bm = make(tag)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        kit.add(name, tag, kit.from_bmesh("part", bm), colour, sharp=sharp)


def plus(size, bar):
    a, b = size / 2, bar / 2
    return [(b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b)]


def cross(kit, name, F, x, y, size, z):
    """A white cross on a green field, never red."""
    put(kit, f"{name}_field", "field", lambda tag: D.slab(F, x, y, size, size, z - 0.001, z + 0.0020, r=0.004, seg=1 if tag == "low" else 4))

    def white(tag):
        bm = bmesh.new()
        pts = D.shifted(plus(size * 0.70, size * 0.23), x, y)
        D.loft(bm, F, [(pts, z + 0.0010), (pts, z + 0.0032)])
        return bm
    put(kit, f"{name}_cross", "cross", white, sharp=30)


def on_shell(kit, shell, ph, th, w, h, lift=0.0):
    p, d = shell.at(ph, th, lift)
    q = shell.at(ph, th + 3, lift)[0] - shell.at(ph, th - 3, lift)[0]
    r = shell.at(ph + 3, th, lift)[0] - shell.at(ph - 3, th, lift)[0]
    n = r.cross(q).normalized()
    return frame(p, n if n.dot(d) > 0 else -n, w, h, 0.01)


def helmet(kit, shell, rim):
    """What sits on the smooth shell: a lamp on a band round it, cross patches left and behind, the blue mark on the right."""
    line = lambda ph: rim(ph) + 11.0 + 6.0 * (1 - math.cos(math.radians(ph))) / 2      # noqa: E731
    for tag, n in (("low", 28), ("high", 112)):
        band = kit.shell_patch("part", shell, [-180 + 360 * k / n for k in range(n + 1)], lambda ph: [line(ph) - 3, line(ph) + 3], 0.0, 0.0026)
        kit.add("helmet_band", tag, band, "strap", sharp=40)
    F = on_shell(kit, shell, 0, line(0), 0.074, 0.034)
    put(kit, "helmet_lamp", "black", lambda tag: D.padded(F, tag, r=0.010, edge=0.004, bulge=0.0008, d=0.022))
    for k, x in enumerate((-0.017, 0.017)):
        put(kit, f"helmet_lens_{k}", "lamp", lambda tag, x=x: D.slab(F, x, 0, 0.019, 0.019, 0.020, 0.0234, r=0.0094, seg=2 if tag == "low" else 6))
    B = on_shell(kit, shell, 180, line(180), 0.030, 0.024)
    put(kit, "helmet_clip", "black", lambda tag: D.padded(B, tag, r=0.004, edge=0.003, bulge=0.0006, d=0.008))
    R = on_shell(kit, shell, 180, line(180) + 17.5, 0.05, 0.05)
    cross(kit, "helmet_rear", R, 0, 0, 0.038, -0.0010)
    S = on_shell(kit, shell, 88, line(88) + 14.5, 0.04, 0.04)
    cross(kit, "helmet_side", S, 0, 0, 0.040, 0.0010)
    M = on_shell(kit, shell, -64, line(64) + 14.0, 0.04, 0.04)
    put(kit, "helmet_mark", "marker", lambda tag: D.slab(M, 0, 0, 0.032, 0.040, -0.002, 0.0028, r=0.003, seg=1 if tag == "low" else 4))


def medic_vest(kit, plates):
    """On the front plate: two dressing pouches, shears and two tourniquets ready to grab, a cross patch."""
    fp = plates["front", "low"]
    hh = fp.h / 2

    def at(x, v, lift, w, h, d):
        p, n = fp.face(x, v, lift)
        return frame(p, n, w, h, d)
    for k, x in enumerate((-0.054, 0.054)):
        F = at(x, -hh + 0.066, 0.0, 0.098, 0.108, 0.036)
        L = at(x, -hh + 0.104, 0.0, 0.104, 0.048, 0.0405)
        put(kit, f"kit_pouch_{k}", "bag", lambda tag, F=F: D.padded(F, tag, r=0.012, edge=0.010, bulge=0.004, belly=0.004))
        put(kit, f"kit_pouch_{k}_flap", "bag", lambda tag, L=L: D.padded(L, tag, r=0.010, edge=0.006, bulge=0.002))
        put(kit, f"kit_pouch_{k}_tab", "strap", lambda tag, L=L: D.slab(L, 0, -0.020, 0.022, 0.042, 0.038, 0.0440, r=0.002, seg=1))
    for k, (x, lean) in enumerate(((-0.084, 0.02), (-0.052, -0.03))):      # tourniquets: folded black bands with a stick
        F = at(x, 0.062, 0.0, 0.024, 0.098, 0.020)
        F.s, F.u = F.s * math.cos(lean) + F.u * math.sin(lean), F.u * math.cos(lean) - F.s * math.sin(lean)
        put(kit, f"kit_band_{k}", "black", lambda tag, F=F: D.padded(F, tag, r=0.006, edge=0.006, bulge=0.002))
        put(kit, f"kit_stick_{k}", "marker" if k else "cross", lambda tag, F=F: D.slab(F, 0, 0.012, 0.0075, 0.066, 0.018, 0.0262, r=0.0035, seg=1 if tag == "low" else 3))
    G = at(-0.068, -0.012, 0.0, 0.074, 0.018, 0.0275)                         # the elastic that holds them
    put(kit, "kit_elastic", "strap", lambda tag: D.slab(G, 0, 0.032, 0.078, 0.018, 0.0, 0.0285, r=0.003, seg=1 if tag == "low" else 3))
    S = at(-0.014, 0.060, 0.004, 0.02, 0.10, 0.01)                           # shears: blades in a sleeve, two rings on top
    put(kit, "kit_shears_sleeve", "strap", lambda tag: D.slab(S, 0, -0.020, 0.024, 0.070, -0.004, 0.008, r=0.004, seg=1 if tag == "low" else 3))
    for k, sx in enumerate((-1, 1)):
        def ring(tag, sx=sx):
            n = 8 if tag == "low" else 28
            pts = [S.at(sx * 0.0125 + math.cos(6.2832 * i / n) * 0.0110, 0.031 + math.sin(6.2832 * i / n) * 0.0150, 0.003) for i in range(n + 1)]
            return D.tube_bm(pts, 0.0032, 4 if tag == "low" else 8, hint=S.n)
        put(kit, f"kit_shears_{k}", "black", ring)
    P = at(0.062, 0.075, 0.0, 0.06, 0.06, 0.01)
    cross(kit, "kit_patch", P, 0, 0, 0.058, 0.0022)


def medic_bag(kit, names=("shirt_{}", "pants_low", "cummerbund_low", "plate_back_low", "shoulder_strap_r_low", "shoulder_strap_l_low", "belt_low"), under=("belt_low", "pants_low"), run=((0, -0.03, 1.335), (0.832, 0, 0.555)), reach=0.24, signs=True, colours=("bag", "strap", "black")):
    """A square bag on the left hip. Its strap runs over the right shoulder, under the front plate. names: what the strap
    lies on; under: what the bag lies on, reach: how far out that may be; run: a point and the normal of the strap's plane.
    signs: the green crosses. colours: cloth, straps, buckles. Returns the frame of the bag."""
    cloth, band_, dark = colours
    z = kit.pz
    for tag in ("low", "high"):                                               # both follow the low clothes, so the fine strap lies right on the plain one
        tree = kit.multi_bvh([bpy.data.objects[n.format("low")] for n in names], keep=lambda c: abs(c.x) < (0.30 if reach > 0.25 and c.z - z < 1.05 else 0.205 + max(0.0, c.z - z - 1.38) * 0.35))      # also on the hem of a coat
        kit.add("bag_strap", tag, RG.strap(kit, tree, Vector(run[0]) + Vector((0, 0, z)), run[1], 0.036, tag, 0.0030, 0.0025, keep=0.10, segs=(56, 112)), band_, sharp=50)
    a = math.radians(BAG_ANGLE)
    n = Vector((math.sin(a), -math.cos(a), 0))
    s = UP.cross(n)
    w, h, d = BAG
    tree = kit.multi_bvh([bpy.data.objects[x] for x in (*under, "bag_strap_low")], keep=lambda c: abs(c.x) < reach)
    mid, back = Vector((0, kit.hips_y, BAG_Z + z)), 0.0
    for i in range(7):
        for j in range(7):
            q = mid + s * ((i / 6 - .5) * w * .8) + UP * ((j / 6 - .5) * h * .9)
            hit, *_ = tree.ray_cast(q + n * 0.5, -n, 0.5)
            if hit is not None:
                back = max(back, (hit - q).dot(n))
    F = frame(mid + n * (back + 0.002), n, w, h, d)
    lid = frame(F.at(0, h / 2 - 0.052, 0), n, w + 0.008, 0.114, d + 0.008)
    put(kit, "bag_body", cloth, lambda tag: D.padded(F, tag, r=0.020, edge=0.014, bulge=0.006, belly=0.004), 50)
    put(kit, "bag_lid", cloth, lambda tag: D.padded(lid, tag, r=0.018, edge=0.012, bulge=0.004), 50)
    low_y = -lid.h / 2
    for k, x in enumerate((-0.084, 0.084)):
        put(kit, f"bag_tape_{k}", band_, lambda tag, x=x: D.slab(lid, x, low_y - 0.008, 0.024, 0.104, lid.d - 0.014, lid.d + 0.0045, r=0.002, seg=1))
        B = frame(lid.at(x, low_y - 0.004, lid.d + 0.002), n, 0.032, 0.036, 0.010)
        put(kit, f"bag_buckle_{k}", dark, lambda tag, B=B: D.padded(B, tag, r=0.006, edge=0.003, bulge=0.0008))
    if signs:
        cross(kit, "bag_front", lid, 0, 0.008, 0.088, lid.d + 0.0030)
    for tag_, sx in (("fore", -1), ("aft", 1)) if signs else ():                              # seen from in front and from behind
        E = frame(F.at(sx * w / 2, 0, d / 2), F.s * sx, d, h, 0.01)
        cross(kit, f"bag_{tag_}", E, 0, -0.004, 0.112, 0.0085)
    hi = bpy.data.objects["bag_body_high"]
    D.add(hi, D.frame_seam(F, F.w, F.h, F.d + 0.003, inset=0.014))
    D.add(bpy.data.objects["bag_lid_high"], D.frame_seam(lid, lid.w, lid.h, lid.d + 0.002, inset=0.012))
    return F


def build(ctx, plates, shell, rim):
    kit = RG.Kit(ctx)
    if C.OUTFIT["class"] != "medic":
        import iron_class
        return iron_class.build(kit, C.OUTFIT["class"], plates, shell, rim)
    helmet(kit, shell, rim)
    medic_vest(kit, plates)
    medic_bag(kit)
