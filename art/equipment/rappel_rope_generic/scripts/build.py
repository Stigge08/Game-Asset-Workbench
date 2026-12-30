"""Rope, coil, hook, sling and belt clip (asset contract section 14), with review pictures.

blender -b --factory-startup --python scripts/build.py -- <asset dir> [tag] [views,...]
TEX=1: painted, with the pictures from textures_master (paint.py);  RAW=1: also source/raw/rope.glb for the export."""
import json
import math
import os
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:] + ["", ""]
ASSET, TAG, WANT = Path(args[0]).resolve(), args[1] or "01", [v for v in args[2].split(",") if v]
S = json.loads((ASSET / "equipment.json").read_text())
TEX = os.environ.get("TEX")
V, TAU = Vector, 2 * math.pi
RAD = S["rope"]["radius"]
# The one picture is cut in strips that all repeat upwards: (from, to) across, metres for one repeat upwards.
STRIP = {"rope": (0.01, 0.41, 0.25), "web": (0.43, 0.61, 0.125), "cloth": (0.63, 0.80, 0.25), "steel": (0.82, 0.99, 0.25)}
CLAY = {"rope": (.055, .060, .045), "web": (.33, .29, .20), "cloth": (.10, .11, .075), "steel": (.36, .37, .38)}


class Mesh:
    """Points and faces with a strip of the picture for each face."""

    def __init__(self):
        self.v, self.f, self.uv, self.kind, self.dark = [], [], [], [], []

    def grid(self, rows, uvs, kind, shut=False, dark=None):
        """rows of points, one after the other; shut: the last point of a row joins the first (uvs then has one more)."""
        n, at = len(rows[0]), len(self.v)
        for i, r in enumerate(rows):
            self.v += r
            self.dark += [1.0 if dark is None else dark[i]] * n
        for i in range(len(rows) - 1):
            for j in range(n if shut else n - 1):
                k = (j + 1) % n
                self.f.append((at + i * n + j, at + i * n + k, at + (i + 1) * n + k, at + (i + 1) * n + j))
                self.uv.append((uvs[i][j], uvs[i][j + 1], uvs[i + 1][j + 1], uvs[i + 1][j]))
                self.kind.append(kind)

    def tube(self, path, r, sides, kind, closed=False, caps=False, up=None, dark=None, flat=None, turn=0.0):
        """A round bar along `path`; r a number or one for each point; flat=(a, b): a flat strap of these half measures, a across."""
        n, path = len(path), [V(p) for p in path]
        rs = r if isinstance(r, (list, tuple)) else [r] * n
        lo, hi, rep = STRIP[kind]
        t = [((path[(i + 1) % n] - path[i - 1]) if closed else (path[min(n - 1, i + 1)] - path[max(0, i - 1)])).normalized() for i in range(n)]
        a = V(up) if up else (V((0, 0, 1)) if abs(t[0].z) < 0.9 else V((1, 0, 0)))
        rows, uvs, run = [], [], 0.0
        band = sum((path[i + 1] - path[i]).length for i in range(n - 1)) if kind == "web" and not flat else 0      # a strap laid round: its length runs round the bar
        for i in range(n + (1 if closed else 0)):
            k = i % n
            a = (V(up) if up else a)
            a = (a - t[k] * a.dot(t[k])).normalized()
            b = t[k].cross(a)
            if flat:
                w, h = flat
                ring = [(w, h * .6), (w * .85, h), (-w * .85, h), (-w, h * .6), (-w, -h * .6), (-w * .85, -h), (w * .85, -h), (w, -h * .6)] if sides > 4 else [(w, h), (-w, h), (-w, -h), (w, -h)]
                rows.append([path[k] + a * x + b * y for x, y in ring])
                us = [(x / w * .5 + .5) for x, _ in ring]
                us = us + us[:1]
            else:
                rows.append([path[k] + (a * math.cos(TAU * (j + turn) / sides) + b * math.sin(TAU * (j + turn) / sides)) * rs[k] for j in range(sides)])
                us = [j / sides for j in range(sides + 1)]
            if i:
                run += (path[k] - path[i - 1]).length
            uvs.append([(lo + (hi - lo) * (.02 + .96 * min(1, run / band)), u * TAU * max(rs) / rep) for u in us] if band else [(lo + (hi - lo) * u, run / rep) for u in us])
        dk = dark if not dark or not closed else dark + dark[:1]
        self.grid(rows, uvs, kind, shut=True, dark=dk)
        if caps:
            for row, uvr, flip in ((rows[0], uvs[0], True), (rows[-1], uvs[-1], False)):
                at = len(self.v)
                self.v += row
                self.dark += [0.7] * len(row)
                ix, m = list(range(len(row))), sum(row, V()) / len(row)
                big = max((p - m).length for p in row)
                uv = [(lo + (hi - lo) * (.5 + .4 * (p - m).dot(a) / big), .5 * (p - m).dot(b) / rep) for p in row]
                self.f.append(tuple(at + q for q in (ix[::-1] if flip else ix)))
                self.uv.append(tuple(uv[::-1] if flip else uv))
                self.kind.append(kind)

    def moved(self, m):
        self.v = [m @ p for p in self.v]
        return self

    def add(self, o):
        at = len(self.v)
        self.v += o.v
        self.dark += o.dark
        self.f += [tuple(at + i for i in f) for f in o.f]
        self.uv += o.uv
        self.kind += o.kind
        return self

    def build(self, name, shape=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        uv = me.uv_layers.new(name="UVMap")
        kinds = sorted(set(self.kind))
        for k in kinds:
            me.materials.append(material(k))
        i = 0
        col = me.color_attributes.new("dark", "FLOAT_COLOR", "POINT")
        for j, d in enumerate(self.dark):
            col.data[j].color = (d, d, d, 1)
        for p, us, k in zip(me.polygons, self.uv, self.kind):
            p.use_smooth, p.material_index = True, 0 if TEX else kinds.index(k)
            for q in us:
                uv.data[i].uv = q
                i += 1
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        # one closed skin for each part; hard only where it is really sharp
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        me.set_sharp_from_angle(angle=math.radians(50))
        if shape:
            o.shape_key_add(name="Basis")
            k = o.shape_key_add(name=shape[0])
            for j, p in enumerate(self.v):
                k.data[j].co = shape[1](p)
        o.select_set(False)
        return o


def material(kind):
    name = "M_rappel_rope" if TEX else f"clay_{kind}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if not TEX:
        b.inputs["Base Color"].default_value = (*CLAY[kind], 1)
        b.inputs["Roughness"].default_value = .42 if kind == "steel" else .85
        b.inputs["Metallic"].default_value = .8 if kind == "steel" else 0
        return m

    def image(file, data):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(ASSET / "textures_master" / file))
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n.outputs["Color"]
    vc, mul, sep, nm = nt.nodes.new("ShaderNodeVertexColor"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    vc.layer_name, mul.data_type, mul.blend_type = "dark", "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1
    nt.links.new(image("colour.png", False), mul.inputs[6])
    nt.links.new(vc.outputs["Color"], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    nt.links.new(image("orm.png", True), sep.inputs[0])
    nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    nt.links.new(image("normal.png", True), nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


# ------------------------------------------------------------------ the parts (Blender: up +Z, front -Y, left +X)
def bow(length, width, r, steps, low=1.0):
    """The middle line of a link: inside measures and wire radius; in the plane x (across), z (along), middle at 0. low: width at the foot."""
    w, h = width / 2 + r, length / 2 + r
    pts = []
    for i in range(steps + 1):
        a = math.pi * i / steps
        pts.append(V((w * math.cos(a), 0, h - w + w * math.sin(a))))
    k = w * low
    c = min(k, .012)
    for x, z, a0 in ((-k + c, -h + c, math.pi), (k - c, -h + c, 1.5 * math.pi)):
        m = max(1, steps // 2)
        for i in range(m + 1):
            a = a0 + math.pi / 2 * i / m
            pts.append(V((x + c * math.cos(a), 0, z + c * math.sin(a))))
    return pts


def link(L, inside, r, low=1.0, sleeve=True):
    """A snap link with its screwed sleeve over the gate."""
    m = Mesh()
    path = bow(*inside, r, L["bow"], low)
    m.tube(path, r, L["wire"], "steel", closed=True, up=(0, 1, 0))
    top, foot = path[0], path[-1]
    if sleeve and L["bow"] > 3:
        a, b = foot.lerp(top, .22), foot.lerp(top, .80)
        d = (b - a) / 10
        m.tube([a, a + d * .3, a + d * 5.6, a + d * 5.9, b - d * .2, b], [r * 1.1, r * 1.55, r * 1.55, r * 1.25, r * 1.25, r * 1.05], L["wire"] + 2, "steel", dark=[.6, 1, 1, .7, 1, .6])
        q = path[len(path) // 2 - 1]
        m.tube([foot.lerp(top, .9) - V((r * 1.3, 0, 0)), foot.lerp(top, .9) + V((r * 1.3, 0, 0))], r * .55, 6, "steel", caps=True)      # the gate's pin
    return m


def piece(sides, n, o):
    """A straight piece of rope from its origin down; it reaches a little into its neighbours."""
    m = Mesh()
    m.tube([(0, 0, o), (0, 0, -n - o)], RAD, sides, "rope", up=(1, 0, 0))
    # the picture must meet at the joints, so it starts at the joint and not at the overlap
    rep = STRIP["rope"][2]
    m.uv = [tuple((u, w - o / rep) for u, w in q) for q in m.uv]
    return m


def top_part(L):
    """The snap link hangs on the eye's wire, in the plane fwd-up; the rope's own eye lies across it."""
    T, m = S["top"], Mesh()
    r = T["wire"]
    ln = link(L, T["link"], r).moved(Matrix.Rotation(math.pi / 2, 4, "Z"))
    zc = T["eyeWire"] + r - (T["link"][0] / 2 + r)
    m.add(ln.moved(Matrix.Translation((0, 0, zc))))
    z = zc - T["link"][0] / 2 - r + r                            # on the link's foot wire, inside
    seat = zc - T["link"][0] / 2                                 # upper side of the foot wire
    ll, lw = T["loop"]
    rr, w = RAD * .62, lw / 2 + RAD * .62
    pts, k = [], L["bow"] + 2                                    # the loop: a rope of its own half thickness, laid double
    end = seat + rr - w - ll
    for i in range(k + 1):
        a = math.pi * i / k
        pts.append(V((w * math.cos(a), 0, seat + rr + .004 - w + w * math.sin(a))))
    pts = [V((RAD * .45, 0, end - .02)), V((w * .8, 0, end + .022))] + pts + [V((-w * .8, 0, end + .022)), V((-RAD * .45, 0, end - .02))]
    m.tube(pts, rr, max(4, L["rope"] - 2), "rope", up=(0, 1, 0))
    if L["bow"] > 3:                                             # steel thimble in the loop
        rt = w - rr - .0005
        th = [V((rt * math.cos(math.pi * i / k), 0, seat + rr + .004 - w + rt * math.sin(math.pi * i / k))) for i in range(k + 1)]
        th = [th[0] - V((0, 0, .008))] + th + [th[-1] - V((0, 0, .008))]
        m.tube(th, 0, 8, "steel", up=(0, 1, 0), flat=(.0135, .0015))
    s = T["serving"]
    m.tube([V((0, 0, end - z_)) for z_ in (-.012, -.008, .006, .022, s - .012, s - .002, s + .004)], [RAD * 1.30, RAD * 1.66, RAD * 1.62, RAD * 1.36, RAD * 1.36, RAD * 1.25, RAD * .95], L["rope"], "cloth", up=(1, 0, 0), dark=[.3, .7, 1, 1, 1, .8, .5])
    if L["bow"] > 3:
        for q in (.032, s - .024):
            m.tube([V((0, 0, end - q + d)) for d in (-.007, -.005, .005, .007)], [RAD * 1.36, RAD * 1.48, RAD * 1.48, RAD * 1.36], L["rope"], "web", up=(1, 0, 0))
    return m, end - s                                            # the rope goes on from here


def end_part(L):
    """Weighted sleeve over the rope's end. Origin: where the rope goes in."""
    E, m = S["end"], Mesh()
    n, r = E["length"], E["radius"]
    prof = [(.020, RAD * .98), (.010, RAD * 1.30), (-.030, RAD * 1.38), (-.050, RAD * 1.55), (-.085, r * .93), (-.120, r), (-n + .055, r * 1.03), (-n + .025, r * .95), (-n + .006, r * .70), (-n, r * .25)]
    if L["bow"] <= 3:
        prof = [prof[i] for i in (1, 2, 4, 6, 8, 9)]
    m.tube([(0, 0, z) for z, _ in prof], [q for _, q in prof], L["rope"], "cloth", up=(1, 0, 0), dark=[.5] + [1] * (len(prof) - 3) + [.8, .6], caps=True)
    if L["bow"] > 3:
        for z, q in ((-.012, RAD * 1.36), (-.125, r), (-n + .070, r * 1.03)):
            m.tube([(0, 0, z + d) for d in (-.013, -.011, .011, .013)], [q, q + .003, q + .003, q], L["rope"], "web", up=(1, 0, 0))
        for a in (0, math.pi / 2):                               # two straps crossed under it carry the weight
            x = V((math.cos(a), math.sin(a), 0))
            line = [(-.135, r + .001), (-n + .050, r * 1.03 + .001), (-n + .022, r * .97), (-n + .002, r * .68), (-n - .003, r * .2)]
            path = [x * q + V((0, 0, z)) for z, q in line] + [-x * q + V((0, 0, z)) for z, q in line[::-1]]
            m.tube(path, 0, 8, "web", up=(-x.y, x.x, 0), flat=(.012, .0022))
    return m


def coil_part(level):
    """The whole rope laid up in rings with its weighted end on top, bound three times. It lies flat; origin in its middle."""
    C, K, m = S["coil"], S["levels"]["coil"][level], Mesh()
    rnd, R, D = random.Random(4), C["radius"], RAD * 1.92
    slots, rows = [], C["layers"]
    for i, n in enumerate(rows):
        row = [((j - (n - 1) / 2) * D + (0 if (rows[0] - n) % 2 else .25 * RAD * (1 if i else 0)), (i - (len(rows) - 1) / 2) * D * .87) for j in range(n)]
        slots += row if i % 2 == 0 else row[::-1]
    w, h = rows[0] * D / 2 + .001, len(rows) * D * .44 + .006
    straps(m, w, h, 8 if level == 0 else 4) if level < 2 else None
    if level:                                                    # one skin over all the turns, with their bulges
        k, steps, prof = K["sides"], K["steps"], []
        for j in range(k):
            d, far = (math.cos(TAU * j / k), math.sin(TAU * j / k)), 0
            for x, z in slots:
                q = x * d[0] + z * d[1]
                e = RAD ** 2 - (x * x + z * z - q * q)
                far = max(far, q + math.sqrt(e)) if e > 0 else far
            prof.append((d[0] * far, d[1] * far))
        lo, hi, rep = STRIP["rope"]
        run = [0]
        for j in range(k):
            run.append(run[-1] + math.dist(prof[j], prof[(j + 1) % k]) / (TAU * RAD))
        us = [lo + (hi - lo) * (.05 + .9 * abs(((q + 1) % 2) - 1)) for q in run]
        turn = round(TAU * R / rep) / steps
        pts = [[V((math.cos(TAU * i / steps) * (R + x), math.sin(TAU * i / steps) * (R + x), z)) for x, z in prof] for i in range(steps + 1)]
        m.grid([q[::-1] for q in pts], [[(u, i * turn) for u in us[::-1]] for i in range(steps + 1)], "rope", shut=True, dark=[.85] * (steps + 1))
        if level == 1:
            m.add(coil_ends(S["levels"]["parts"][1], R, h))
        return m
    steps, path = K["steps"], []
    wob = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0, TAU), rnd.uniform(0, TAU)) for _ in slots]
    full = S["levels"]["coil"][0]["steps"]
    for i, (x, z) in enumerate(slots):
        for k in range(steps):
            u = k / steps
            e = max(0.0, (u - .80) / .20)
            e = e * e * (3 - 2 * e)
            nx, nz = slots[i + 1] if i + 1 < len(slots) else (x, z)
            a, b, p, q = wob[i]
            free = math.sin(math.pi * ((u * C["straps"]) % 1)) ** 2          # held at the straps, looser between them
            rr = R + x + (nx - x) * e + free * (.010 * a * math.sin(TAU * u + p) + .004 * math.sin(2 * TAU * u + q))
            path.append(V((rr * math.cos(TAU * u), rr * math.sin(TAU * u), z + (nz - z) * e + free * .005 * b * math.sin(TAU * u + q))))
    a0, zt = math.radians(LEAD), h + S["end"]["radius"] - .006     # the last turn climbs over the strap and runs into the weighted end
    first = path[-1]
    r1, a1 = math.hypot(first.x, first.y), -TAU / steps
    for i in range(1, 6):
        e = i / 5
        s_ = e * e * (3 - 2 * e)
        a = a1 + (a0 - a1) * e
        path.append(V((math.cos(a) * (r1 + (R - r1) * s_), math.sin(a) * (r1 + (R - r1) * s_), first.z + (zt - first.z) * s_)))
    m.tube(path, RAD, K["sides"], "rope", caps=True)
    return m.add(coil_ends(S["levels"]["parts"][0], R, h, path[0]))


LEAD = 38.0                                                      # deg: where the weighted end begins, on top of the coil


def straps(m, w, h, sides):
    C, R = S["coil"], S["coil"]["radius"]
    for i in range(C["straps"]):
        a = TAU * i / C["straps"]
        x, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        ring = [(w, -h * .55), (w, -h * .10), (w * .70, h * .93), (0, h * 1.03), (-w * .70, h * .93), (-w, -h * .10), (-w, -h * .55), (-w * .75, -h), (w * .75, -h)]
        m.tube([x * (R + p) + V((0, 0, q)) for p, q in ring], 0, sides, "web", closed=True, up=t, flat=(.020, .002))


def coil_ends(L, R, h, start=None):
    """The weighted end lies on top; the eye with its link sticks out on the inside."""
    a0, n = math.radians(LEAD), S["end"]["length"]
    mid = a0 + math.asin(n / 2 / R)
    p, d = V((math.cos(a0) * R, math.sin(a0) * R, h + S["end"]["radius"] - .006)), V((-math.sin(mid), math.cos(mid), 0))
    q = (-d).to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = end_part(L).moved(Matrix.Translation(p) @ q)
    s = start or V((R - 1.5 * RAD * 1.92, 0, -1.0 * RAD * 1.92 * .87))
    way = V((-.62, -.78, 0)).normalized()                        # back from the first turn, in towards the middle
    top, z = top_part(L)
    return m.add(top.moved(Matrix.Translation(s) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Translation((0, 0, -z))))


def hook_part(L):
    H = S["hook"]
    return link(L, H["inside"], H["wire"], low=.72)


def sling_part(L):
    """The strap from the hook (origin, on the hook's foot wire) straight down to the belt clip's bow."""
    G, m = S["sling"], Mesh()
    n, w, h = G["length"], G["width"] / 2, G["thick"]
    near = L["bow"] > 3
    r = S["hook"]["wire"] + .003
    steps = 10 if near else 3
    z0, z1 = -.030, -n + .024
    mid = [V((0, 0, z0 + (z1 - z0) * i / steps)) for i in range(steps + 1)]
    m.tube(mid, 0, 8 if near else 4, "web", up=(1, 0, 0), flat=(w, h), caps=not near)
    for z, d, q in ((0, 1, r), (-n, -1, S["clip"]["wire"] + .003)):     # a loop round the steel at each end
        k = 6 if near else 2
        lp = [V((0, -h * .5, z - d * .032))] + [V((0, -q * math.cos(math.pi * i / k), z + d * q * math.sin(math.pi * i / k))) for i in range(k + 1)] + [V((0, h * .5, z - d * .032))]
        m.tube(lp, 0, 8 if near else 4, "web", up=(1, 0, 0), flat=(w, .0022))
        if near:                                                 # the sewn part
            m.tube([V((0, 0, z - d * a)) for a in (.022, .024, .054, .056)], 0, 8, "web", up=(1, 0, 0), flat=(w * 1.04, h * 1.45), dark=[.5, .75, .75, .5])

    def sag(p):                                                  # a slack strap: the belly hangs low, and it turns a little on the way
        s = min(1, max(0, -p.z / n))
        y = -G["loose"] * math.sin(math.pi * s) ** 1.3 * (1 + .22 * math.sin(math.pi * s) * math.sin(TAU * (s - .5)))
        a = .5 * math.sin(math.pi * s) ** 2
        return V((p.x * math.cos(a) - p.y * math.sin(a) + .02 * math.sin(TAU * s) * math.sin(math.pi * s), p.x * math.sin(a) + p.y * math.cos(a) + y, p.z))
    return m, ("loose", sag)


def clip_part(L):
    """Small snap link on a web tab that is laid round his belt. Origin: the middle of the tab, on the belt's front."""
    K, m = S["clip"], Mesh()
    w, h = K["tab"]
    near = L["bow"] > 3
    m.tube([V((0, y, z)) for y, z in ((-.004, -h / 2), (-.005, -h / 2 + .008), (-.006, 0), (-.006, h / 2 - .012), (-.010, h / 2 - .002), (-.015, h / 2 + .002), (-.0185, h / 2 - .004), (-.016, h / 2 - .012), (-.010, h / 2 - .020))], 0, 8 if near else 4, "web", up=(1, 0, 0), flat=(w / 2, .0024))
    r = K["wire"]
    ln = link(L, K["inside"], r).moved(Matrix.Translation(V((0, -.0135, h / 2 - .006 + K["inside"][0] / 2 + r * .2))))
    return m.add(ln)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


clear()
made, LV = {}, S["levels"]
for i, n in enumerate(LV["piece"]):
    made[f"rope_lod{i}"] = piece(n, S["rope"]["piece"], S["rope"]["overlap"]).build(f"rope_lod{i}")
    made[f"short_lod{i}"] = piece(n, S["rope"]["short"], S["rope"]["overlap"] / 2).build(f"short_lod{i}")      # for the bends at the man
for i, L in enumerate(LV["parts"]):
    t, START = top_part(L)
    made[f"top_lod{i}"] = t.build(f"top_lod{i}")
    made[f"end_lod{i}"] = end_part(L).build(f"end_lod{i}")
    made[f"hook_lod{i}"] = hook_part(L).build(f"hook_lod{i}")
    s, shape = sling_part(L)
    made[f"sling_lod{i}"] = s.build(f"sling_lod{i}", shape)
    made[f"clip_lod{i}"] = clip_part(L).build(f"clip_lod{i}")
for i in range(3):
    made[f"coil_lod{i}"] = coil_part(i).build(f"coil_lod{i}")
FOOT = -(S["hook"]["inside"][0] / 2 + S["hook"]["wire"])         # the hook's foot wire, from its origin
places = {"ropeStart": round(START, 4), "hookFoot": round(FOOT, 4), "clipBow": [round(-.0135, 4), round(S["clip"]["tab"][1] / 2 - .006 + S["clip"]["inside"][0] + S["clip"]["wire"] * 1.2, 4)]}
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)      # noqa: E731
for n, o in made.items():
    d = o.dimensions
    print(f"PART {n:12s} {tri(o):5d} triangles  {d.x * 1000:.0f} x {d.y * 1000:.0f} x {d.z * 1000:.0f} mm")
print("PLACES", json.dumps(places))
if os.environ.get("RAW"):
    (ASSET / "source" / "raw").mkdir(parents=True, exist_ok=True)
    (ASSET / "source" / "raw" / "places.json").write_text(json.dumps(places))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(ASSET / "source" / "raw" / "rope.glb"), export_format="GLB", export_yup=True, export_morph=True, export_morph_normal=True, export_vertex_color="NAME", export_vertex_color_name="dark",
                              export_materials="EXPORT", export_image_format="NONE", export_animations=False)
bpy.ops.wm.save_as_mainfile(filepath=str(ASSET / "source" / "rope.blend"), compress=True)

# ------------------------------------------------------------------ pictures
sc = bpy.context.scene
for o in made.values():
    o.hide_render = True


def show(name, m=None, loose=None):
    o = made[name].copy()
    sc.collection.objects.link(o)
    o.hide_render = False
    o.matrix_world = m or Matrix()
    if loose is not None:
        o.data = o.data.copy()
        o.data.shape_keys.key_blocks["loose"].value = loose
    shown.append(o)
    return o


def eye(at):
    """The helicopter's bar with one eye, for the pictures only."""
    m = Mesh()
    m.tube([V((0, -.40, .12)), V((0, .40, .12))], .034, 14, "steel", caps=True)
    m.tube([V((0, -.05, .12)), V((0, .05, .12))], .050, 16, "cloth", caps=True)
    m.tube([V((.038 * math.cos(TAU * i / 16), 0, .038 + .038 * math.sin(TAU * i / 16))) for i in range(16)], .010, 8, "steel", closed=True, up=(0, 1, 0))
    o = m.moved(Matrix.Translation(at)).build("eye")
    shown.append(o)


T, RX, RZ = Matrix.Translation, (lambda d: Matrix.Rotation(math.radians(d), 4, "X")), (lambda d: Matrix.Rotation(math.radians(d), 4, "Z"))


def hanging(lod=0, count=3, sway=0.0):
    p = 0 if lod == 0 else 1
    show(f"top_lod{p}")
    at, a = V((0, 0, START)), 0.0
    for i in range(count):
        a = sway * math.sin(i * .5)
        m = T(at) @ Matrix.Rotation(a, 4, "Y")
        show(f"rope_lod{lod}", m)
        at = m @ V((0, 0, -S["rope"]["piece"]))
    show(f"end_lod{p}", T(at) @ Matrix.Rotation(a, 4, "Y"))


def hooked(at, lod=0, tilt=52.0):
    """Hook round the rope at `at`, drawn down and back (+Y) by the sling."""
    h = T(at) @ RX(90 - tilt)
    show(f"hook_lod{lod}", h)
    foot = h @ V((0, 0, FOOT))
    m = T(foot) @ RX(16)
    show(f"sling_lod{lod}", m, 0.0)
    b = m @ V((0, 0, -S["sling"]["length"]))
    show(f"clip_lod{lod}", T(b - V((0, places["clipBow"][0], places["clipBow"][1]))))


def view_top():
    eye(V()); hanging()


def view_hook():
    hanging(count=4); hooked(V((0, 0, START - .30)))


def view_levels():
    for i in range(3):
        show(f"coil_lod{i}", T((i * .85 - .85, 0, 0)))


def view_far():
    eye(V()); hanging(1, 4); hooked(V((0, 0, START - .30)), 1)


SHOTS = {  # name: (set up, camera, target, lens, size)
    "top": (view_top, (.55, -.62, .10), (0, 0, -.12), 70, (900, 1100)), "side": (view_top, (.95, 0, -.08), (0, 0, -.12), 80, (900, 1100)),
    "hook": (view_hook, (.75, -.75, -.40), (0, .06, -.62), 48, (900, 1200)), "hookclose": (view_hook, (.30, -.30, -.44), (0, .015, -.56), 60, (1100, 1000)),
    "clip": (view_hook, (.38, -.34, -1.05), (0, .23, -1.20), 60, (1000, 1000)), "far": (view_far, (.75, -.75, -.40), (0, .06, -.62), 48, (900, 1200)),
    "end": (lambda: hanging(count=2), (.55, -.62, START - 1.02), (0, 0, START - 1.12), 60, (800, 1100)), "sway": (lambda: hanging(count=14, sway=.10), (0, -9.5, -3.7), (.2, 0, -3.7), 40, (500, 1300)),
    "coil": (lambda: show("coil_lod0"), (.95, -.95, .75), (0, 0, 0), 50, (1400, 1000)), "coiltop": (lambda: show("coil_lod0"), (0, -.05, 2.1), (0, 0, 0), 60, (1100, 1000)), "coils": (view_levels, (0, -2.6, 1.5), (0, 0, 0), 45, (1600, 700)),
    "loose": (lambda: (show("hook_lod0"), show("sling_lod0", T((0, 0, FOOT)), 1.0)), (1.4, -.3, -.3), (0, -.08, -.33), 50, (800, 1100)),
}
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 32
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .65, .70, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .75
sc.world = w
for e, rx, rz in ((3.2, 48, 35), (1.2, 70, -120)):
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.angle, s.rotation_euler = e, .1, (math.radians(rx), 0, math.radians(rz))
    sc.collection.objects.link(s)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.clip_start = .01
sc.collection.objects.link(cam)
sc.camera = cam
shown = []
for name, (setup, at, to, lens, size) in SHOTS.items():
    if os.environ.get("NO_RENDER") or (WANT and name not in WANT):
        continue
    setup()
    cam.location, cam.data.lens = at, lens
    cam.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(ASSET / "renders" / f"{TAG}_{name}.png")
    bpy.ops.render.render(write_still=True)
    for o in shown:
        bpy.data.objects.remove(o)
    shown.clear()
print("ROPE DONE")
