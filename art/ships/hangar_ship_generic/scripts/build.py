"""Hangar ship: the plain grey shape, its three levels, the shape one walks on, and the manifest.

  blender -b --factory-startup --python scripts/build.py

Blender axes: bow -Y, the ship's left +X, still water z = 0 (glTF: bow +Z, up +Y). The outside is one solid; rooms, ways,
doors and stairs are cut out of it, so every wall has two sides and nothing hidden is left. A material is named
"part|colour": it says which part a face goes to and its grey. At the end each part has one material and vertex colours.
"""
import bmesh, bpy, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector as V

HERE = Path(__file__).resolve().parents[1]
SPEC = json.loads((HERE / "ship.json").read_text())
GREY = dict(hull=.36, boot=.16, deck=.17, strip=.215, line=.80, pad=.12, tower=.46, glass=.035, gun=.30, lift=.33, floor=.19, wall=.52, stair=.62, dock=.25, fuel=.24, console=.22, screen=.70)
TINT = dict(floor=(.72, 1, .98), boot=(1.75, .62, .5), line=(1, .99, .95), fuel=(.8, 1, .85), console=(.95, 1, 1))      # everything else: a cool grey
TILE = 12.0                                         # metres that one square of plates covers
# ------------------------------------------------------------------ sizes, metres
DECK, DOCK, HANGAR, TOWER = 12.0, 1.0, 5.2, (12.0, 15.5, 19.0, 22.5)
STRIP = (1.0, 19.0, -75.0, 75.0)
LIFT = (-13.8, 0.2, -54.0, -36.0)
PADS = ((-9.3, 22.4, 5.8), (-9.3, 35.0, 5.8), (-9.3, 55.0, 8.0))      # the third has room for the big one's 27 m of blades
GUNS = ((-9.0, -81.0, 0), (-9.0, 79.5, 180))      # x, y, rest: one at the bow, one at the stern
RING = (16.8, 16.8)                                 # top of each turret's foot
AA = ((-21.6, -60.0), (21.6, -60.0), (-21.6, 82.0), (21.6, 82.0))
POSTS = (-7.0, -2.0)                                # along the bridge, y
HULL = [(-90, -82, .3, .8, 9.5), (-76, -76, 4, 8, 19.6), (-62, -62, 10.5, 14, 20), (-44, -44, 15, 16, 20), (70, 70, 16, 16, 20), (90, 90, 15, 15.6, 19)]      # y of deck and of water, half widths at the water, at 7.5, at the deck
KEEL = -4.0


# ------------------------------------------------------------------ solids and cuts
def mat(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def solid(name, v, f, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], f)
    me.materials.append(mat(m))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def box(x0, x1, y0, y1, z0, z1, m):
    x0, x1 = sorted((x0, x1))
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    return solid("box", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)


def prism(pts, a0, a1, m, axis="x"):
    """pts: an outline in the plane across axis, pushed from a0 to a1."""
    a0, a1 = sorted((a0, a1))
    put = {"x": lambda a, p: (a, p[0], p[1]), "z": lambda a, p: (p[0], p[1], a), "y": lambda a, p: (p[0], a, p[1])}[axis]
    n = len(pts)
    return solid("prism", [put(a, p) for a in (a0, a1) for p in pts], [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m)


def boolean(a, b, op):
    k = a.modifiers.new("b", "BOOLEAN")
    k.object, k.operation, k.solver = b, op, "EXACT"
    k.material_mode = "TRANSFER"
    bpy.context.view_layer.objects.active = a
    with bpy.context.temp_override(object=a, active_object=a, selected_objects=[a]):
        bpy.ops.object.modifier_apply(modifier=k.name)
    bpy.data.objects.remove(b)
    return a


class Stairs:
    """A flight in a tunnel: cut as a ramp; the steps are laid on top of it. dir: the way up along y."""

    def __init__(self, x0, x1, y0, z0, z1, dir_, part, head=2.4, going=0.28, roof=False):
        self.x, self.y0, self.z0, self.z1, self.d, self.part, self.head = sorted((x0, x1)), y0, z0, z1, dir_, part, head
        self.n = round((z1 - z0) / 0.175)
        self.run, self.rise = self.n * going, (z1 - z0) / self.n
        self.y1 = y0 + dir_ * self.run
        self.going, self.roof = going, roof          # roof: another flight lies above this one

    def cut(self, walk):
        k = (self.z1 - self.z0) / self.run
        up = 0.0 if walk else -self.rise * 1.02          # the drawn one lies under the steps
        meet = (self.z1 - self.z0 - self.head) / k       # from here the way up is open
        p = [(0, self.z0 + min(0, up)), (self.run, self.z1 + up), (self.run, self.z1 + 0.05), (meet, self.z1 + 0.05), (0, self.z0 + self.head)]
        if self.roof: p[2:4] = [(self.run, self.z1 + self.head)]
        return prism([(self.y0 + self.d * a, z) for a, z in p], *self.x, self.part + "|wall" if not walk else self.part + "|floor")

    def steps(self):
        v, f = [], []
        for i in range(self.n):
            a, b = self.y0 + self.d * i * self.going, self.y0 + self.d * (i + 1) * self.going
            z0, z1 = self.z0 + i * self.rise, self.z0 + (i + 1) * self.rise
            for y, z in ((a, z0), (a, z1), (b, z1)):
                v += [(self.x[0], y, z), (self.x[1], y, z)]
            q = 6 * i
            f += [(q, q + 1, q + 3, q + 2), (q + 2, q + 3, q + 5, q + 4)]
        o = solid("steps", v, f, self.part + "|stair")
        for p in o.data.polygons:                        # up, or towards the one who comes up
            if p.normal.z < -.5 or p.normal.y * self.d > .5:
                p.flip()
        return o


def outside(level):
    rows = HULL if level < 2 else [HULL[i] for i in (0, 1, 3, 4, 5)]
    v, f = [], []
    for yd, yw, a, b, c in rows:
        m = yd + (yw - yd) * .35
        half = [(a * (.8 if yw < 90 else .9), yw + (2 if yw < -80 else 0), KEEL), (a, yw, 0.4), (b, m if yd != yw else yd, 7.5), (c, yd, 11.3), (c, yd, DECK)]
        v += [(s * x, y, z) for s in (-1, 1) for x, y, z in half]
    n = len(half)
    for i in range(len(rows) - 1):
        p, q = i * 2 * n, (i + 1) * 2 * n
        for s in (0, n):
            f += [(p + s + j, p + s + j + 1, q + s + j + 1, q + s + j) for j in range(n - 1)]
        f += [(p, p + n, q + n, q), (p + n - 1, q + n - 1, q + 2 * n - 1, p + 2 * n - 1)]
    e = (len(rows) - 1) * 2 * n
    f += [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)] + [(e + j, e + j + 1, e + n + j + 1, e + n + j) for j in range(n - 1)]
    s = solid("ship", v, f, "hull|hull")
    bm = bmesh.new(); bm.from_mesh(s.data)
    bmesh.ops.triangulate(bm, faces=[x for x in bm.faces if len(x.verts) == 4 and abs((x.verts[0].co - x.verts[1].co).cross(x.verts[2].co - x.verts[1].co).normalized().dot(x.verts[3].co - x.verts[1].co)) > 1e-4])
    bm.to_mesh(s.data); bm.free()
    if level < 2:
        for x, y in AA:
            sx = 1 if x > 0 else -1
            a, b = (sx * abs(abs(x) - 5), x + sx * 2.8)
            o = solid("stand", [(a, y - 4.5, DECK), (a, y + 4.5, DECK), (b, y - 2, DECK), (b, y + 2, DECK), (b, y - 2, 11.5), (b, y + 2, 11.5), (a, y - 4, 8), (a, y + 4, 8)],
                      [(0, 1, 3, 2), (2, 3, 5, 4), (0, 2, 4, 6), (1, 7, 5, 3), (6, 4, 5, 7), (0, 6, 7, 1)], "hull|hull")
            boolean(s, o, "UNION")
    T = "tower|tower"
    e = .0
    boolean(s, box(-21, -12, -14, 10, 11.9, 22.0, T), "UNION")
    boolean(s, box(-22, -10.8, -14, 9.6, 22.0, 25.6, T), "UNION")
    boolean(s, box(-19.4, -13.4, 0, 8.6, 25.5, 28.2, T), "UNION")            # the radar's house
    for (x, y, _), top in zip(GUNS, RING):
        k = 12 if level == 0 else 8 if level == 1 else 6
        boolean(s, prism([(x + 4.3 * math.cos(2 * math.pi * (i + .5) / k), y + 4.3 * math.sin(2 * math.pi * (i + .5) / k)) for i in range(k)], 11.9, top, T, "z"), "UNION")
    return s


def inside(s, level, walk=False):
    """Cuts everything out of the solid. Returns the flights of stairs."""
    B, H, T = "inside_boat_hangar|", "inside_hangar|", "inside_tower|"
    cut = lambda o: boolean(s, o, "DIFFERENCE")          # noqa: E731
    flights = []
    void = "void|void"
    if not walk:
        cut(box(*STRIP, DECK - .3, DECK + 1, void))
        if level < 2:
            for x, y, r in PADS:
                cut(box(x - r, x + r, y - r, y + r, DECK - .3, DECK + 1, void))
    if level == 2:
        cut(box(-10, 10, 89.6, 95, .0, 8.6, "hull|glass"))
        cut(box(*LIFT, DECK - .3, DECK + 1, void))
        for a in ((-22.5, -10.3, -14.5, -13.85), (-22.5, -10.3, 9.45, 10), (-10.95, -10.3, -14.5, 10), (-22.5, -21.85, -14.5, 10)):
            cut(box(*a, 23.2, 25, "tower|glass"))
        return flights
    # boat hangar: dry floor, ramp into the water, two quays
    cut(box(-10, 10, 30, 95, DOCK, 8.6, B + "dock"))
    cut(prism([(46, DOCK), (62, -3), (95, -3), (95, 1.5), (46, 1.5)], -7.6, 7.6, B + "dock"))
    if level == 1:
        cut(box(*LIFT, DECK - .3, DECK + 1, void))
        for a in ((-22.5, -10.3, -14.5, -13.75), (-22.5, -10.3, 9.35, 10), (-11.05, -10.3, -14.5, 10), (-22.5, -21.75, -14.5, 10)):
            cut(box(*a, 23.0, 25.1, "tower|glass"))
        cut(box(-20, -11, -14.5, -13.8, 16.6, 18.1, "tower|glass")); cut(box(-12.2, -11, -13, 0, 16.6, 18.1, "tower|glass"))
        return flights
    # aircraft hangar and the lift's hole and pit
    cut(box(-14, 14, -55, 29.4, HANGAR, 11.4, H + "wall"))
    cut(box(*LIFT, HANGAR - .4, HANGAR + .1, H + "floor"))
    cut(box(*LIFT, 11.3, DECK + .5, H + "wall"))
    # the quick way: from the boats straight up to the deck beside the tower, with a door to the aircraft hangar half way
    boolean(s, box(-14.2, -11.2, 11.8, 29.5, HANGAR - .1, 11.6, H + "wall"), "UNION")
    cut(box(-13.9, -9.9, 31.15, 33.8, DOCK, DOCK + 2.6, B + "wall"))
    q = Stairs(-13.9, -11.5, 31.2, DOCK, HANGAR, -1, "inside_boat_hangar", head=2.6, roof=True)
    cut(box(-13.9, -11.5, q.y1 + .05, q.y1 - 1.55, HANGAR, HANGAR + 2.6, H + "wall"))
    cut(box(-11.6, -11.0, q.y1 - .05, q.y1 - 1.45, HANGAR, HANGAR + 2.3, H + "wall"))
    flights += [q, Stairs(-13.9, -11.5, q.y1 - 1.5, HANGAR, DECK, -1, "inside_hangar")]
    # on the left side up to the aircraft hangar
    cut(box(9.9, 13.9, 29.95, 32.6, DOCK, DOCK + 2.6, B + "wall"))
    flights.append(Stairs(12, 13.9, 30, DOCK, HANGAR, -1, "inside_boat_hangar"))
    # stairs from the left quay to the deck, behind the strip
    p = "inside_boat_hangar"
    cut(box(9.9, 13.2, 62, 64.05, DOCK, DOCK + 2.4, B + "wall"))
    a = Stairs(11.2, 13.2, 64, DOCK, 6.6, 1, p)
    b = Stairs(11.2, 13.2, a.y1 + 2.4, 6.6, DECK, 1, p)
    cut(box(11.2, 13.2, a.y1 - .05, a.y1 + 2.45, 6.6, 9.0, B + "wall"))
    flights += [a, b]
    # tower: lobby, a room, the control room's floor, the bridge
    for i, (z, name) in enumerate(zip(TOWER, ("lobby", "control", "store", "bridge"))):
        if i < 3:
            cut(box(-20.7, -12.3, -13.7, 2, z, z + 2.9, T + "wall"))
            cut(box(-17.4, -12.3, 1.95, 9.7, z, z + 2.9, T + "wall"))
            # two flights side by side: up towards the bow on the first and third, back on the second
            a, b = (-20.7, -19.2) if i != 1 else (-19.0, -17.5), i == 1
            q = Stairs(*a, 2.75 if b else 8.35, z, TOWER[i + 1], 1 if b else -1, "inside_tower", roof=i < 2)
            flights.append(q)
            for w in ((z, 0), (TOWER[i + 1], 1)) if i < 2 else ((z, 0),):
                if (w[1] == 0) != b: cut(box(-20.7, -17.35, 8.3, 9.7, w[0], w[0] + 2.4, T + "wall"))
                else: cut(box(*a, 1.95, 2.8, w[0], w[0] + 2.4, T + "wall"))
        else:
            cut(box(-21.8, -11.0, -13.8, 9.4, z, 25.2, T + "wall"))
    flights.append(None)
    for x0, x1, y0, y1 in ((-12.4, -11.5, 4.6, 7.0), (-16.6, -14.6, 9.6, 10.5), (-16.6, -14.6, -14.5, -13.6)):       # to the deck
        cut(box(x0, x1, y0, y1, DECK, DECK + 2.3, T + "wall"))
    if walk: return [x for x in flights if x]            # nobody falls out of a window
    # windows: the bridge has glass down to the floor on the side of the strip
    for a in ((-21.7, -11.1, -14.5, -13.7, 23.4), (-21.7, -11.1, 9.3, 10, 23.4), (-11.05, -10.3, -13.7, 9.3, 22.62), (-22.5, -21.75, -13.7, 9.3, 23.4)):
        cut(box(*a[:4], a[4], 25.05, T + "wall"))
    cut(box(-20.4, -12.6, -14.5, -13.6, 16.5, 18.2, T + "wall")); cut(box(-12.35, -11.5, -13, -.5, 16.5, 18.2, T + "wall"))
    return [x for x in flights if x]


# ------------------------------------------------------------------ parts
def tidy(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.6), verts=bm.verts, edges=bm.edges, delimit={"MATERIAL"})
    bmesh.ops.triangulate(bm, faces=bm.faces, ngon_method="EAR_CLIP")
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=.001)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def colours(o, name):
    """Material names to vertex colours; one material for the whole ship."""
    me = o.data
    at = me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    uv = me.uv_layers.new(name="UVMap")
    zone = [m.name.split("|")[1] for m in me.materials]
    for p in me.polygons:
        z, n, c = zone[p.material_index], p.normal, p.center
        if z == "hull" and n.z > .9 and c.z > 11.9: z = "deck"
        elif z == "hull" and max(me.vertices[i].co.z for i in p.vertices) < .5: z = "boot"
        elif z in ("wall", "dock") and n.z > .7: z = "floor" if z == "wall" else "dock"
        elif z == "dock": z = "wall"
        for i in p.loop_indices:
            at.data[i].color = (*(min(1, GREY[z] ** 1.7 * t) for t in TINT.get(z, (.84, 1, 1.12))), 1)
            v = me.vertices[me.loops[i].vertex_index].co         # laid on from the side it faces most
            uv.data[i].uv = (v.x / TILE, v.y / TILE) if abs(n.z) > .7 else (v.y / TILE, v.z / TILE) if abs(n.x) > abs(n.y) else (v.x / TILE, v.z / TILE)
    me.materials.clear()
    me.materials.append(mat("ship"))
    for p in me.polygons: p.material_index = 0
    me.attributes.active_color = at
    o.name = me.name = name


def split(s):
    """The one solid into its parts, by the material's first word."""
    parts, names = {}, [m.name.split("|")[0] for m in s.data.materials]
    for part in sorted(set(names)):
        if part == "void": continue
        o = s.copy(); o.data = s.data.copy()
        bpy.context.collection.objects.link(o)
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if names[f.material_index] != part], context="FACES")
        n = len(bm.faces)
        bm.to_mesh(o.data); bm.free()
        if n: parts[part] = o
        else: bpy.data.objects.remove(o)
    bpy.data.objects.remove(s)
    return parts


LINE = (4.4, 7.0)                                   # the team's line round the hull, height over the water
NAMES = ((-36.0, 22.0), (38.0, 22.0))               # where its name stands on each side: from y, length


def team_line(hull):
    """Cuts the line out of the hull as a part of its own and lays its name on the flat of each side."""
    keep = {i for i, m in enumerate(hull.data.materials) if m.name == "hull|hull"}
    bm = bmesh.new(); bm.from_mesh(hull.data)
    for z in LINE:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-4)
    inline = [f for f in bm.faces if f.material_index in keep and LINE[0] < f.calc_center_median().z < LINE[1]]
    v, f = [], []
    for q in inline:
        f.append(tuple(range(len(v), len(v) + len(q.verts)))); v += [tuple(p.co) for p in q.verts]
    bmesh.ops.delete(bm, geom=inline, context="FACES"); bm.to_mesh(hull.data); bm.free()
    me = bpy.data.meshes.new("team_line"); me.from_pydata(v, [], f); me.materials.append(mat("ship_team"))
    o = bpy.data.objects.new("team_line", me); bpy.context.collection.objects.link(o)
    tidy(o)
    return o


def team_look(o):
    """The line's place in its texture, and the names."""
    me, k = o.data, (LINE[1] - LINE[0])
    v, f = [tuple(p.co) for p in me.vertices], [tuple(p.vertices) for p in me.polygons]
    n, t = [p.normal.copy() for p in me.polygons], []
    for p, d in zip(f, n):
        t += [((v[i][1] if abs(d.x) > abs(d.y) else v[i][0]) / 22, .01 + .48 * (v[i][2] - LINE[0]) / k) for i in p]
    for y, w in NAMES:
        for s in (-1, 1):
            a = len(v); q = [(s * 16.04, y if (s > 0) == (e == 0) else y + w, z) for e, z in ((0, LINE[0]), (1, LINE[0]), (1, LINE[1]), (0, LINE[1]))]
            v += q; f += [(a, a + 1, a + 2), (a, a + 2, a + 3)]; r = [(0.002, .502), (.998, .502), (.998, .998), (.002, .998)]; t += [r[0], r[1], r[2], r[0], r[2], r[3]]
    new = bpy.data.meshes.new("team_line"); new.from_pydata(v, [], f); new.materials.append(mat("ship_team"))
    uv, col = new.uv_layers.new(name="UVMap"), new.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    for i, q in enumerate(t): uv.data[i].uv = q; col.data[i].color = (1, 1, 1, 1)
    new.attributes.active_color = col; o.data = new


def join(a, *others):
    with bpy.context.temp_override(active_object=a, object=a, selected_objects=[a, *others], selected_editable_objects=[a, *others]):
        bpy.ops.object.join()
    return a


def plate(name, x0, x1, y0, y1, marks, z=DECK, m="strip", ring=None):
    """A flat piece of deck with its marks as faces of the same surface: nothing lies on top of anything."""
    xs = sorted({x0, x1, *(v for k in marks for v in k[:2])}); ys = sorted({y0, y1, *(v for k in marks for v in k[2:4])})
    v = [(x, y, z) for x in xs for y in ys]; f, zone, n = [], [], len(ys)
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            c = ((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)
            f.append((i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1))
            zone.append(next((k[4] for k in marks if k[0] < c[0] < k[1] and k[2] < c[1] < k[3]), m))
    o = solid(name, v, f, f"{name}|{m}")
    kinds = [m]
    for q in dict.fromkeys(zone):
        if q != m: o.data.materials.append(mat(f"{name}|{q}")); kinds.append(q)
    for p, q in zip(o.data.polygons, zone):
        p.material_index = kinds.index(q)
        if p.normal.z < 0: p.flip()
    return o


def pad(i, x, y, r, level):
    """A square with a ring of 12 sides and an H."""
    o = plate(f"pad_{i + 1}", x - r, x + r, y - r, y + r, [] if level else [], m="pad")
    if level: return o
    bpy.data.objects.remove(o)
    k, a, b = 12, r * .86, r * .78
    ring = lambda q: [(x + q * math.cos(2 * math.pi * (j + .5) / k), y + q * math.sin(2 * math.pi * (j + .5) / k)) for j in range(k)]            # noqa: E731
    bm = bmesh.new()
    sq = [bm.verts.new((x + p * r, y + q * r, DECK)) for p, q in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    A, B = ([bm.verts.new((*p, DECK)) for p in ring(q)] for q in (a, b))
    name = f"pad_{i + 1}"
    me = bpy.data.meshes.new(name)
    for z in ("pad", "line"): me.materials.append(mat(f"{name}|{z}"))
    fs = []
    for q in range(4):                                   # corner, then its three ring corners
        c = sq[q]
        js = [q * 3 + d for d in range(3)]
        for d in range(2): fs.append(((c, A[js[d]], A[js[d] + 1]), 0))
        e = A[(js[2] + 1) % k]
        fs.append(((c, A[js[2]], e, sq[(q + 1) % 4]), 0))
    for j in range(k): fs.append(((A[j], B[j], B[(j + 1) % k], A[(j + 1) % k]), 1))
    h = [(x + p * r * .3, y + q * r * .36) for p, q in ((-1, -1), (-.7, -1), (-.7, -.13), (.7, -.13), (.7, -1), (1, -1), (1, 1), (.7, 1), (.7, .13), (-.7, .13), (-.7, 1), (-1, 1))]
    Hh = [bm.verts.new((*p, DECK)) for p in h]
    fs.append((tuple(Hh), 1))
    for vs, z in fs: bm.faces.new(vs).material_index = z
    es = [bm.edges.get((B[j], B[(j + 1) % k])) for j in range(k)] + [bm.edges.get((Hh[j], Hh[(j + 1) % 12])) for j in range(12)]
    got = bmesh.ops.triangle_fill(bm, edges=es, use_beauty=True, use_dissolve=False)
    for g in got["geom"]:
        if isinstance(g, bmesh.types.BMFace):
            c = g.calc_center_median()
            if g not in [fc for fc in bm.faces if fc.material_index == 1] and len(g.verts) == 3: g.material_index = 0
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for g in bm.faces:
        g.normal_update()
        if g.normal.z < 0: g.normal_flip()
    # triangle_fill may also cover the H: drop doubles of its faces
    seen = {}
    for g in list(bm.faces):
        key = tuple(round(c, 2) for c in g.calc_center_median())
        if key in seen: bm.faces.remove(g)
        else: seen[key] = 1
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o


def strip(level):
    x0, x1, y0, y1 = STRIP
    if level == 2: return plate("strip", x0, x1, y0, y1, [])
    m = [(x0, x0 + .3, y0, y1, "line"), (x1 - .3, x1, y0, y1, "line"), (9.7, 10.3, -20, 70, "line"), (9.4, 10.6, y0, -20, "pad")]
    if level == 0: m = [(x0 + .3, x1 - .3, y, y + .3, "line") for y in (46, 52, 58, 64)] + m
    return plate("strip", x0, x1, y0, y1, m)


def turret(i, level):
    """turret_n (foot, does not move) > turn > tilt > two barrels that slide back. Built round its own axes, barrels to the bow."""
    G = lambda p: f"{p}|gun"                       # noqa: E731
    n = i + 1
    house = solid("h", [(-3.6, -4.2, 0), (3.6, -4.2, 0), (4.3, 4.4, 0), (-4.3, 4.4, 0), (-2.7, -2.6, 3.4), (2.7, -2.6, 3.4), (3.5, 4.0, 3.8), (-3.5, 4.0, 3.8)],
                  [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 7, 6, 5), (0, 1, 2, 3)], G(f"turret_{n}_turn"))
    tilt = box(-2.2, 2.2, -1.9, 1.2, -1.15, 1.15, G(f"turret_{n}_tilt"))          # the block the barrels sit in
    k = {0: 8, 1: 5, 2: 4}[level]
    out = {f"turret_{n}_turn": house, f"turret_{n}_tilt": tilt}
    for s, q in ((1, "l"), (-1, "r")):
        ring = lambda r, y: [(s * 1.3 + r * math.cos(2 * math.pi * (j + .5) / k), y, r * math.sin(2 * math.pi * (j + .5) / k)) for j in range(k)]            # noqa: E731
        v = ring(.5, 0) + ring(.34, -14)
        name = f"turret_{n}_barrel_{q}"
        out[name] = solid("b", v, [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)] + [tuple(range(k, 2 * k))], G(name))
    return out


TILT = V((0, -2.0, 1.9))            # the tilt axis in the turning house


def console(y):
    o = box(-11.62, -11.12, y - .8, y + .8, 22.5, 23.45, "inside_tower|console")
    q = solid("scr", [(-11.60, y - .55, 23.46), (-11.60, y + .55, 23.46), (-11.2, y + .55, 23.62), (-11.2, y - .55, 23.62)], [(0, 1, 2, 3)], "inside_tower|screen")
    if q.data.polygons[0].normal.z < 0: q.data.polygons[0].flip()
    return [o, q]


# ------------------------------------------------------------------ flat pieces from the detail sheet (scripts/ship-textures.ts)
SHEET = dict(rail=(0, 256), frames=(256, 512), pipes=(512, 768), hazard=(768, 896))      # strips that repeat, pixels from the top, 8 m across
CELLS = dict(door=(0, 0), vent=(1, 0), lockers=(2, 0), ring=(3, 0), screen=(0, 1), ladder=(1, 1), board=(2, 1), hose=(3, 1))
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def rails():
    """The ways of the railings: the right side of the deck, the hole of the quick stairs, the hole in the bridge."""
    r = [[(-9.6, -89.7), (-19.45, -76), (-19.85, -62), (-19.85, -63.3), (-24.2, -61.9), (-24.2, -58.1), (-19.85, -56.7), (-19.85, -14)], [(-19.85, 10), (-19.85, 70), (-19.4, 78.7), (-24.2, 80.1), (-24.2, 83.9), (-19.1, 85.5), (-18.9, 89.8), (-10, 89.8)],
         [(-14, 12.1), (-14, 16.1), (-11.4, 16.1), (-11.4, 12.1)]]
    r[0].pop(2)
    return [(DECK, k) for k in r] + [(TOWER[3], [(-19.1, 2.8), (-19.1, 6.7), (-20.7, 6.7)])]


def details():
    """{part: [(corner, along, up, wide, high, what)]}; the corner is the lower left one."""
    o, n = [], []
    for z, k in rails():
        for a, b in zip(k, k[1:]):
            a, b = V((*a, z)), V((*b, z)); o.append((a, (b - a).normalized(), Z, (b - a).length, 1.1, "rail"))
    # window frames
    o += [(V((-10.92, -13.7, 22.62)), Y, Z, 23, 2.43, "frames"), (V((-21.88, -13.7, 23.4)), Y, Z, 23, 1.65, "frames"), (V((-21.7, -13.9, 23.4)), X, Z, 10.6, 1.65, "frames"), (V((-21.7, 9.5, 23.4)), X, Z, 10.6, 1.65, "frames"),
          (V((-20.4, -13.85, 16.5)), X, Z, 7.8, 1.7, "frames"), (V((-12.15, -13, 16.5)), Y, Z, 12.5, 1.7, "frames")]
    # the tower from outside
    for y, z in ((-9, 13.2), (-4, 13.2), (1, 19.2)): o.append((V((-21.04, y, z)), Y, Z, 1.8, 1.8, "vent"))
    o.append((V((-19.44, 5.5, 25.6)), Y, Z, 2.6, 2.6, "ladder"))
    o += [(V((-19.6, -14.04, DECK)), X, Z, 2.3, 2.3, "door"), (V((-19.9, 10.04, DECK)), X, Z, 2.3, 2.3, "door"), (V((-14.4, 10.04, DECK + 1)), X, Z, 1, 1, "hose"), (V((-11.96, 7.5, DECK + 1)), Y, Z, 1, 1, "hose"), (V((-11.96, -6.5, DECK)), Y, Z, 2.3, 2.3, "door"),
          (V((-11.96, -11, 19.6)), Y, Z, 1.8, 1.8, "vent"), (V((-11.96, 5, 19.6)), Y, Z, 1.8, 1.8, "vent"), (V((-18, 8.65, 26)), X, Z, 1.8, 1.8, "vent"), (V((-13.36, 2, 25.7)), Y, Z, 2.3, 2.3, "door")]
    for x, y, _ in GUNS: o += [(V((x + 4.2, y - 1.1, DECK)), Y, Z, 2.2, 2.3, "door"), (V((x - 4.2, y - 1.1, DECK)), Y, Z, 2.2, 2.4, "ladder"), (V((x - 4.2, y - 1.1, DECK + 2.4)), Y, Z, 2.2, 2.4, "ladder")]
    # marks on deck
    for x, y in AA: o.append((V((x - 2.3, y - 2.3, DECK + .04)), X, Y, 4.6, 4.6, "ring"))
    x0, x1, y0, y1 = LIFT
    o += [(V((x0 - .6, y0 - .6, DECK + .04)), X, Y, x1 - x0 + 1.2, .6, "hazard"), (V((x0 - .6, y1, DECK + .04)), X, Y, x1 - x0 + 1.2, .6, "hazard"), (V((x0, y0, DECK + .04)), Y, -X, y1 - y0, .6, "hazard"), (V((x1 + .6, y0, DECK + .04)), Y, -X, y1 - y0, .6, "hazard")]
    # inside: boat hangar
    for x in (-9.95, 9.95): n += [(V((x, 34.5, 6)), Y, Z, 55, 2, "pipes"), (V((x, 47, DOCK + .9)), Y, Z, 1, 1, "hose"), (V((x, 52, DOCK + .7)), Y, Z, 1.6, 1.6, "board")]
    n += [(V((-5 + 2.3 * i, 30.05, DOCK)), X, Z, 2.2, 2.2, "lockers") for i in range(4)] + [(V((-7.6, 46, DOCK + .04)), X, -Y, 15.2, .5, "hazard"), (V((-3, 30.05, 5.2)), X, Z, 2.6, 2.6, "vent"), (V((1, 30.05, 5.2)), X, Z, 2.6, 2.6, "vent")]
    # aircraft hangar
    n += [(V((13.95, -54, 9)), Y, Z, 83, 2, "pipes"), (V((-13.95, -36, 9)), Y, Z, 47.6, 2, "pipes"), (V((-11.15, 12, 9)), Y, Z, 17.3, 2, "pipes")]
    n += [(V((13.95, y, HANGAR)), Y, Z, 2.4, 2.4, "lockers") for y in (-20, -17.5, -15)] + [(V((13.95, y, HANGAR + .7)), Y, Z, 1.8, 1.8, "board") for y in (-30, 0)] + [(V((-13.95, y, HANGAR + .7)), Y, Z, 1.8, 1.8, "board") for y in (-30, 2)] + [(V((-11.15, 19, HANGAR + .9)), Y, Z, 1, 1, "hose"), (V((-13.95, -34, HANGAR + .9)), Y, Z, 1, 1, "hose")]
    n += [(V((-8 + 6 * i, y, 7.4)), X, Z, 2.4, 2.4, "vent") for i in range(3) for y in (-54.95, 29.35)]
    # tower
    n += [(V((-20.65, y, DECK)), Y, Z, 2.2, 2.2, "lockers") for y in (-12, -9.7, -7.4)] + [(V((-20.65, y, 15.5 + .5)), Y, Z, 2, 2, "board") for y in (-12.5, -10.4, -8.3, -6.2)] + [(V((-20.6, y, 15.5 + 1)), Y, Z, 1.5, 1.2, "screen") for y in (-4, -2.3)] + [(V((-20.65, y, 19)), Y, Z, 2.2, 2.2, "lockers") for y in (-12, -9.7)]
    n += [(V((-12.35, -8, 19.5)), Y, Z, 1.8, 1.8, "board"), (V((-17.35, 3, 12.9)), Y, Z, 1, 1, "hose"), (V((-12.35, -10, 12.5)), Y, Z, 1.8, 1.8, "board")]
    for y in POSTS: n += [(V((-11.61, y - .55, 23.47)), Y, V((.4, 0, .16)).normalized(), 1.1, .43, "screen"), (V((-11.63, y - .76, 22.6)), Y, Z, .74, .74, "board"), (V((-11.63, y + .02, 22.6)), Y, Z, .74, .74, "board")]
    return {"detail": o, "inside_detail": n}


def flat(name, pieces):
    v, f, t = [], [], []
    for p, a, u, w, h, what in pieces:
        k = len(v); v += [p, p + a * w, p + a * w + u * h, p + u * h]; f.append((k, k + 1, k + 2)); f.append((k, k + 2, k + 3))
        if what in SHEET: r = (0, w / 8, *(1 - q / 2048 for q in SHEET[what]))
        else: c, d = CELLS[what]; e = .002; r = (c / 4 + e, (c + 1) / 4 - e, .5 - d / 4 - e, .25 - d / 4 + e)
        q = [(r[0], r[3]), (r[1], r[3]), (r[1], r[2]), (r[0], r[2])]; t += [q[0], q[1], q[2], q[0], q[2], q[3]]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat("ship_detail"))
    uv, col = me.uv_layers.new(name="UVMap"), me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    for i, q in enumerate(t): uv.data[i].uv = q; col.data[i].color = (1, 1, 1, 1)
    me.attributes.active_color = col
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o


def fences():
    """The railings as something to walk against."""
    out = []
    for z, k in rails():
        for a, b in zip(k, k[1:]):
            a, b = V(a), V(b); s = (b - a).normalized().orthogonal() * .04; p = [a + s, b + s, b - s, a - s]
            out.append(solid("fence", [(*q, h) for h in (z - .02, z + 1.1) for q in p], [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], "rails|wall"))
    return join(*out)


FRAMES = {}


def frame(name, x, y, z, yaw=0.0):
    """A place: yaw 0 looks to the bow, + to the ship's left."""
    FRAMES[name] = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")


def frames():
    for i, (x, y, r) in enumerate(PADS): frame(f"place_pad_{i + 1}", x, y, DECK, 90 if i < 2 else 0)       # the two small ones across, nose to the strip
    frame("place_fighter_1", -10, -19.9, DECK, 90); frame("place_fighter_2", -10, -31.0, DECK, 90); frame("place_bomber", -10.6, -64.5, DECK, 0)
    for i, (x, y) in enumerate(AA): frame(f"place_aa_{i + 1}", x, y, DECK, 0 if y < 0 else 180)
    for i, y in enumerate(POSTS): frame(f"post_{i + 1}", -12.0, y, 22.5, 90)
    frame("place_commander", -15.5, -11, 22.5, 0)
    for i, x in enumerate((-4.4, 4.4)): frame(f"place_boat_{i + 1}", x, 74, 0, 180); frame(f"place_transport_{i + 1}", x * .75, 38.5, DOCK, 180)
    frame("place_fuel", -7.2, 41.5, DOCK, 0)
    for i in range(8): frame(f"spawn_boats_{i + 1}", -5.6 + 1.6 * i, 31.6, DOCK, -90)
    for i in range(8): frame(f"spawn_deck_{i + 1}", -8.5 + 2.5 * (i % 2), -3.5 + 2.5 * (i // 2), DECK, 90)
    frame("hangar_floor", 4, 14, HANGAR, 0)
    frame("catapult_start", 10, -21, DECK); frame("catapult_end", 10, -75, DECK); frame("landing_start", 10, 75, DECK)
    for i, y in enumerate((46, 52, 58, 64)): frame(f"wire_{i + 1}", 10, y + .15, DECK)


def blocked():
    """Turns at which a turret's barrels or house would come into the tower or another turret, looked at from above."""
    out = []
    rects = [(-22, -10.8, -14, 10)]
    for i, (x, y, rest) in enumerate(GUNS):
        bad = []
        for a in range(-180, 180):
            t = math.radians(a)
            fwd, side = V((math.sin(t), -math.cos(t))), V((math.cos(t), math.sin(t)))
            pts = [V((x, y)) + fwd * d + side * s for d in [k * .5 for k in range(-9, 33)] for s in ((-4.3, 0, 4.3) if d < 5 else (-1.9, 1.9))]
            hit = any(r[0] - .3 < p.x < r[1] + .3 and r[2] - .3 < p.y < r[3] + .3 for r in rects for p in pts) or any((p - V(g[:2])).length < (5.4 if RING[j] == RING[i] else 4.7) for j, g in enumerate(GUNS) if j != i and RING[j] >= RING[i] for p in pts)
            if hit: bad.append(a)
        runs = []
        for a in bad:
            if runs and a == runs[-1][1] + 1: runs[-1][1] = a
            else: runs.append([a, a])
        out.append(runs)
    return out


def level(n, walk=False):
    """All parts of one level: {name: object}."""
    s = outside(n)
    st = inside(s, n, walk)
    for f in st:
        boolean(s, f.cut(walk), "DIFFERENCE")
    parts = split(s)
    if not walk:
        for f in st:
            join(parts[f.part], f.steps())
        parts["strip"] = strip(n)
        if n < 2:
            for i, p in enumerate(PADS): parts[f"pad_{i + 1}"] = pad(i, *p, n)
        x0, x1, y0, y1 = LIFT
        parts["lift"] = box(x0 + .05, x1 - .05, y0 + .05, y1 - .05, DECK - .4, DECK, "lift|lift") if n < 2 else plate("lift", x0, x1, y0, y1, [], m="lift")
    if n == 0:
        for y in POSTS: join(parts["inside_tower"], *console(y))
        fuel = box(-9.8, -8.2, 39, 44, DOCK - .01, DOCK + 2.2, "fuel_station|fuel")
        parts["fuel_station"] = fuel
    if walk: return parts
    parts["team_line"] = team_line(parts["hull"])
    k = {0: 8, 1: 5, 2: 3}[n]
    mast = prism([(-16.4 + .7 * math.cos(2 * math.pi * j / k), 5 + .7 * math.sin(2 * math.pi * j / k)) for j in range(k)], 25.6, 31.5, "tower|tower", "z")
    join(parts["tower"], mast)
    parts["radar"] = box(-4.5, 4.5, -.25, .25, 0, 2.2, "radar|glass")
    for i in range(len(GUNS)): parts.update(turret(i, n))
    return parts


def place(parts):
    """Pivots and the tree of nodes: turret_n > turn > tilt > barrel."""
    root = bpy.data.objects.new("hangar_ship", None)
    bpy.context.collection.objects.link(root)
    for name, o in parts.items():
        o.parent = root
    parts["radar"].matrix_local = Matrix.Translation((-16.4, 5, 31.5))
    x0, x1, y0, y1 = LIFT
    c = V(((x0 + x1) / 2, (y0 + y1) / 2, DECK))
    parts["lift"].data.transform(Matrix.Translation(-c)); parts["lift"].matrix_local = Matrix.Translation(c)
    for i, (x, y, rest) in enumerate(GUNS):
        a, b = parts[f"turret_{i + 1}_turn"], parts[f"turret_{i + 1}_tilt"]
        a.matrix_local = Matrix.Translation((x, y, RING[i])) @ Matrix.Rotation(math.radians(rest), 4, "Z")
        b.parent = a; b.matrix_local = Matrix.Translation(TILT)
        for q in "lr":
            g = parts[f"turret_{i + 1}_barrel_{q}"]
            g.parent = b; g.matrix_local = Matrix.Identity(4)
            m = bpy.data.objects.new(f"turret_{i + 1}_muzzle_{q}", None); bpy.context.collection.objects.link(m)
            m.parent = g; m.matrix_local = Matrix.Translation((1.3 if q == "l" else -1.3, -14.1, 0)); parts[m.name] = m
    return root


def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for x in (bpy.data.meshes, bpy.data.materials):
        for d in list(x): x.remove(d)


def write(path):
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_yup=True, export_apply=False, export_animations=False, export_texcoords=True, export_normals=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_extras=False, export_cameras=False, export_lights=False)


def gl(m):
    p, q = m.translation, m.to_quaternion()
    r = lambda v: round(v, 4) + 0.0                       # noqa: E731
    return {"position": [r(p.x), r(p.z), r(-p.y)], "quaternion": [r(q.x), r(q.z), r(-q.y), r(q.w)]}


def main():
    out = HERE / "export"
    out.mkdir(exist_ok=True)
    N = SPEC["name"]
    files, tris = [], []
    frames()
    for n in range(3):
        clear()
        parts = level(n)
        t = {}
        for name, o in parts.items():
            if o.type != "MESH": continue
            if name == "team_line": team_look(o); t[name] = len(o.data.polygons); continue
            tidy(o); colours(o, name); t[name] = len(o.data.polygons)
        if n == 0:
            for name, k in details().items(): parts[name] = flat(name, k); t[name] = 2 * len(k)
        parts = dict(parts); place(parts)
        m = bpy.data.materials["ship"]; m.use_nodes = True
        nt = m.node_tree; bs = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = .8
        ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = "Color"; nt.links.new(ca.outputs[0], bs.inputs["Base Color"])
        if n == 0: k = mat("ship_detail"); k.use_backface_culling = False
        m.use_backface_culling = True
        if n == 0:
            for k, mtx in FRAMES.items():
                e = bpy.data.objects.new(k, None); bpy.context.collection.objects.link(e); e.parent = bpy.data.objects["hangar_ship"]; e.matrix_local = mtx
            bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "source" / "ship.blend")) if (HERE / "source").is_dir() else None
        f = f"{N}_lod{n}.glb"; write(out / f)
        files.append({"level": n, "file": f, "triangles": sum(t.values())}); tris.append(t)
        print("LEVEL", n, sum(t.values()), json.dumps(t))
    clear()
    walk = level(0, True)
    for y in POSTS: join(walk["inside_tower"], *console(y))
    join(walk["inside_boat_hangar"], box(-9.8, -8.2, 39, 44, DOCK - .01, DOCK + 2.2, "fuel_station|fuel"))
    for name, o in walk.items(): tidy(o); colours(o, name)
    walk["rails"] = fences()
    colours(walk["rails"], "rails")
    o = join(*walk.values()); o.name = "walk"
    write(out / f"{N}_walk.glb"); print("WALK", len(o.data.polygons))
    guns = [{"node": f"turret_{i + 1}", "turn": f"turret_{i + 1}_turn", "tilt": f"turret_{i + 1}_tilt", "barrels": [f"turret_{i + 1}_barrel_l", f"turret_{i + 1}_barrel_r"], "muzzles": [f"turret_{i + 1}_muzzle_l", f"turret_{i + 1}_muzzle_r"],
             "post": f"post_{i + 1}", "restYawDeg": r, "tiltDeg": [0, 45], "recoilMetres": 1.2, "blockedYawDeg": b} for i, ((x, y, r), b) in enumerate(zip(GUNS, blocked()))]
    inside_ = sorted(k for k in tris[0] if k.startswith("inside_")) + ["fuel_station"]
    tex = {k: f"textures/ship_{k}.ktx2" for k in ("plates_colour", "plates_normal", "plates_orm", "detail_colour", "team_iron", "team_rebels")}
    m = {"manifestVersion": 1, "id": f"ship.{N}", "type": "ship", "version": SPEC["version"], "stage": SPEC["stage"], "units": {"length": "metre", "up": "+Y", "bow": "+Z", "left": "+X", "origin": "still water, middle of the ship"},
         "files": {"lods": [{"level": f["level"], "file": f["file"], "triangles": f["triangles"], "fromMetres": (0, 180, 600)[f["level"]]} for f in files], "walk": f"{N}_walk.glb", "textures": tex},
         "size": {"length": 180, "deckWidth": 40, "hullWidth": 32, "deckHeight": DECK, "draught": -KEEL, "top": 33.7}, "floors": {"boatHangar": DOCK, "aircraftHangar": HANGAR, "deck": DECK, "tower": list(TOWER)},
         "team": {"node": "team_line", "textures": {"iron": "team_iron", "rebels": "team_rebels"}}, "materials": ["ship", "ship_detail", "ship_team"], "triangles": tris, "inside": inside_, "damage": ["strip", "pad_1", "pad_2", "pad_3", "inside_boat_hangar", "turret_1_turn", "turret_2_turn"],
         "guns": guns, "lift": {"node": "lift", "travel": round(HANGAR - DECK, 3)}, "radar": {"node": "radar", "axis": "+Y"}, "places": {k: gl(v) for k, v in FRAMES.items()},
         "provenance": {"sources": ["Built by script in this repo"], "license": "Original work of this project", "authoredWith": f"Blender {bpy.app.version_string}"}, "notes": " ".join(f"{c['version']}: {c['notes']}" for c in SPEC["changelog"])}
    (out / "manifest.json").write_text(json.dumps(m, indent=1) + "\n")


main()
