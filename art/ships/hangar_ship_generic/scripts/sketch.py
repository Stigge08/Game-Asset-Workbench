"""Quick sketch of the hangar ship's layout, true to size, for the owner's yes. Blender axes: bow -Y, his left +X, water z = 0.
blender -b --factory-startup --python scripts/sketch.py -- <out folder>"""
import bpy, math, sys
from mathutils import Vector as V, Matrix
OUT = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
COL = dict(hull=(.42, .45, .48), deck=(.30, .32, .34), strip=(.38, .40, .42), line=(.92, .92, .88), tower=(.52, .55, .58), gun=(.36, .42, .40), glass=(.12, .28, .38), lift=(.62, .52, .22), pad=(.24, .27, .29),
           room=(.60, .55, .42), hangar=(.50, .56, .62), dock=(.30, .55, .62), stair=(.80, .45, .15), craft=(.55, .60, .42), aa=(.62, .22, .18), water=(.16, .30, .40), man=(.9, .3, .1), post=(.95, .75, .2))
M = {}
for n, c in COL.items():
    M[n] = bpy.data.materials.new(n); M[n].diffuse_color = (*(min(1, x * 1.45) for x in c), 1)
G = {}
def mesh(name, v, f, m, g="out"):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(M[m]); o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o); G.setdefault(g, []).append(o); return o
def box(n, x0, x1, y0, y1, z0, z1, m, g="out"):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    return mesh(n, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, g)
def cyl(n, x, y, z0, z1, r, m, g="out", r1=None, k=20):
    r1 = r1 or r; a = [2 * math.pi * i / k for i in range(k)]
    return mesh(n, [(x + r * math.cos(t), y + r * math.sin(t), z0) for t in a] + [(x + r1 * math.cos(t), y + r1 * math.sin(t), z1) for t in a],
                [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k, 2 * k)), tuple(range(k))[::-1]], m, g)
# hull: rows of y, half width at the water, at the knuckle (z 7.5), at the deck
R = [(-82, .3, .8, 9), (-76, 4, 8, 17), (-62, 10.5, 14, 20), (-44, 15, 16, 20), (0, 16, 16, 20), (70, 16, 16, 20), (90, 15, 15.5, 19)]
v, f = [], []
for i, (y, a, b, c) in enumerate(R):
    k = (-90, y)[i > 0]
    for s in (-1, 1): v += [(s * a, y, -1.5), (s * b, y if i else -85.5, 7.5), (s * c, k, 11.4), (s * c, k, 12)]
for i in range(len(R) - 1):
    for s in (0, 4):
        for j in range(3): f.append((i * 8 + s + j, i * 8 + s + j + 1, i * 8 + s + j + 9, i * 8 + s + j + 8))
for i in range(len(R) - 1): f.append((i * 8 + 3, i * 8 + 7, i * 8 + 15, i * 8 + 11))
f += [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)]
hull = mesh("hull", v, f, "hull"); hull.data.materials.append(M["deck"])
for p in hull.data.polygons:
    if all(hull.data.vertices[i].co.z > 11.9 for i in p.vertices): p.material_index = 1
# stern: open gate
box("above gate", -15.5, 15.5, 89.4, 90, 8.6, 11.4, "hull"); box("gate l", 10, 15.5, 89.4, 90, -1.5, 8.6, "hull"); box("gate r", -15.5, -10, 89.4, 90, -1.5, 8.6, "hull")
box("dark", -10, 10, 89.35, 89.5, 0, 8.6, "glass", "dark")
# deck
top = lambda n, x0, x1, y0, y1, m, h=.06, g="out": box(n, x0, x1, y0, y1, 12, 12 + h, m, g)
top("strip", 1, 19, -75, 75, "strip"); top("mid", 9.8, 10.2, -70, 70, "line", .1)
for x in (1, 18.7): top("edge", x, x + .3, -75, 75, "line", .1)
top("catapult", 9.5, 10.5, -75, -20, "lift", .14)
for y in (48, 54, 60, 66): top("wire", 2, 18, y, y + .25, "post", .16)
top("lift", -14.5, -.5, -54, -36, "lift", .1)
for y, r in ((35.5, 7), (51.5, 7), (74, 8)):
    cyl("pad", -8.5, y, 12, 12.08, r, "pad"); cyl("padin", -8.5, y, 12, 12.12, r * .8, "line"); cyl("padin2", -8.5, y, 12, 12.14, r * .74, "pad")
    top("H", -9.8, -9.2, y - 1.8, y + 1.8, "line", .18); top("H", -7.8, -7.2, y - 1.8, y + 1.8, "line", .18); top("H", -9.8, -7.2, y - .3, y + .3, "line", .18)
def plane(x, y, L, W, a, g="craft"):
    o = mesh("plane", [(0, -L / 2, 1.2), (-.9, -L / 5, 1), (-W / 2, L * .22, 1.4), (-W / 2, L * .34, 1.4), (-1, L * .28, 1.2), (-2.4, L / 2, 1.6), (2.4, L / 2, 1.6), (1, L * .28, 1.2), (W / 2, L * .34, 1.4), (W / 2, L * .22, 1.4), (.9, -L / 5, 1), (0, 0, 2.9), (0, L * .4, 2.6)],
             [(0, 1, 11), (0, 11, 10), (1, 2, 3, 4, 11), (10, 11, 7, 8, 9), (4, 5, 12, 11), (7, 11, 12, 6), (5, 6, 12)], "craft", g)
    o.matrix_world = Matrix.Translation((x, y, 12)) @ Matrix.Rotation(math.radians(a), 4, "Z")
plane(-6, -76, 15, 10, -40); plane(-7, -63, 15, 10, -40); plane(-8.6, 14, 20, 18, -20)
def heli(x, y, two):
    L = 16 if two else 11
    box("heli", x - 1.4, x + 1.4, y - L / 2, y + L / 2 - 2, 12.7, 15.4, "craft", "craft"); box("tail", x - .5, x + .5, y + L / 2 - 2, y + L / 2 + 1, 14, 15.6, "craft", "craft")
    for yy, r, z in (((y - 5.5, 7, 16.5), (y + 6.5, 7, 17.8)) if two else ((y - .5, 6, 16.2),)):
        for t in (.6, .6 + math.pi / 2):
            o = box("blade", -r, r, -.2, .2, 0, .1, "craft", "craft"); o.matrix_world = Matrix.Translation((x, yy, z)) @ Matrix.Rotation(t, 4, "Z")
heli(-8.5, 35.5, 0); heli(-8.5, 51.5, 0); heli(-8.5, 73, 1)
# tower
box("tower1", -21, -12, -34, -10, 12, 18, "tower"); box("tower2", -20.5, -12.5, -32, -13, 18, 22, "tower"); box("bridge", -22, -11, -33.5, -20, 22, 22.3, "tower"); box("bw", -22, -11, -33.5, -33.3, 22.3, 23.1, "tower"); box("bw", -22, -21.8, -33.5, -20, 22.3, 23.1, "tower"); box("bw", -11.2, -11, -33.5, -20, 22.3, 23.1, "tower")
box("bridge glass", -21.8, -11.2, -33.3, -20.2, 23.1, 24.6, "glass", "roof"); box("bridge roof", -22, -11, -33.5, -20, 24.6, 25.3, "tower", "roof"); box("control glass", -21.2, -11.9, -31, -16, 15.2, 16.4, "glass")
cyl("mast", -16.5, -17, 22, 31, .8, "tower", r1=.4); o = box("radar", -4.5, 4.5, -.25, .25, 0, 2.2, "glass"); o.matrix_world = Matrix.Translation((-16.5, -17, 31)) @ Matrix.Rotation(.5, 4, "Z")
box("funnel", -20, -14, -12.5, -10.5, 18, 24, "tower")
def turret(y, a, z=16.8):
    x = -20.5
    mesh("sponson", [(-16, y - 9, 2.5), (-16, y + 9, 2.5), (-16, y - 11, 12), (-16, y + 11, 12), (x - 4.6, y - 3.4, 12), (x - 4.6, y + 3.4, 12)], [(0, 2, 4), (1, 5, 3), (0, 4, 5, 1), (2, 3, 5, 4)], "hull"); cyl("barbette", x, y, 11.4, z, 4.3, "tower")
    T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, "Z")
    o = mesh("house", [(-3.6, -4.2, 0), (3.6, -4.2, 0), (4.2, 4.4, 0), (-4.2, 4.4, 0), (-2.6, -2.4, 3.4), (2.6, -2.4, 3.4), (3.4, 4, 3.8), (-3.4, 4, 3.8)], [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 7, 6, 5)], "gun"); o.matrix_world = T
    for s in (-1.3, 1.3):
        o = cyl("barrel", 0, 0, 0, 14, .48, "gun", r1=.34, k=10); o.matrix_world = T @ Matrix.Translation((s, -3, 1.9)) @ Matrix.Rotation(math.radians(82), 4, "X")
turret(-72, 60); turret(-46, 75); turret(-3, 100)
for x, y in ((-15.5, -80), (15.5, -80), (-20.5, 86.5), (20.5, 86.5)):
    cyl("aa stand", x, y, 8, 10.6, 1.4, "hull", r1=2.6); cyl("aa", x, y, 10.6, 12.4, 1.8, "aa", r1=1.5)
    for s in (-.4, .4): o = cyl("aab", 0, 0, 0, 3, .12, "aa", k=6); o.matrix_world = Matrix.Translation((x + s, y, 11.8)) @ Matrix.Rotation(math.radians(55 if y < 0 else -55), 4, "X")
box("port gallery", 20, 22, 26, 44, 8.4, 9, "hull"); o = mesh("port stair", [(20, 28, 9), (22, 28, 9), (22, 33, 12), (20, 33, 12)], [(0, 1, 2, 3)], "stair")
# ---- inside
F1, F2 = 1.0, 5.2
box("L1 floor", -15, 15, -30, 30, F1 - .2, F1, "hull", "in"); box("hangar floor", -14, 14, -58, 30, F2 - .3, F2, "hangar", "h")
box("spawn", -8, 8, -14, 8, F1, F1 + .15, "room", "in")
def walls(x0, x1, y0, y1, z0, z1, m, t=.25, g="in"):
    box("w", x0, x1, y0 - t, y0, z0, z1, m, g); box("w", x0, x0 + t, y0, y1, z0, z1, m, g); box("w", x1 - t, x1, y0, y1, z0, z1, m, g)
walls(-8, 8, -14, 8, F1, 4.2, "room"); box("w", -8, 8, 8, 8.25, F1, 4.2, "room", "in")
for s in (-1, 1):
    a, b = sorted((s * 8.6, s * 11.4)); box("way", a, b, -14, 32, F1, F1 + .12, "post", "in")
    o = mesh("stair", [(s * 11.8, 28, F1), (s * 13.8, 28, F1), (s * 13.8, 21, F2), (s * 11.8, 21, F2)], [(0, 1, 2, 3)], "stair", "in")
walls(-14, 14, -58, 30, F2, 6.4, "hangar", g="h"); box("lift down", -14.5, -.5, -54, -36, F2, F2 + .3, "lift", "h")
box("dock dry", -10, 10, 30, 46, .4, 1.0, "dock", "in"); mesh("ramp", [(-10, 46, 1), (10, 46, 1), (10, 56, -1.3), (-10, 56, -1.3)], [(0, 1, 2, 3)], "dock", "in"); mesh("ramp out", [(-9, 90, -.2), (9, 90, -.2), (9, 97, -2), (-9, 97, -2)], [(0, 1, 2, 3)], "dock", "in")
for s in (-1, 1):
    a, b = sorted((s * 10, s * 7.6)); box("quay", a, b, 46, 88, -1.5, 1.0, "dock", "in")
box("dock wall", -10, 10, 29.8, 30, 1, 8.6, "dock", "in"); box("fuel", -10, -7.8, 32, 40, 1, 3.6, "aa", "in")
def boat(x, y, L, W, h, z):
    mesh("boat", [(-W / 2 + x, y - L / 2 + 0, z + 1.1), (W / 2 + x, y - L / 2, z + 1.1), (W / 2 + x, y + L * .3, z + 1.1), (x, y + L / 2, z + 1.5), (-W / 2 + x, y + L * .3, z + 1.1), (-W * .4 + x, y - L / 2, z), (W * .4 + x, y - L / 2, z), (W * .4 + x, y + L * .3, z), (-W * .4 + x, y + L * .3, z)],
         [(0, 1, 2, 3, 4), (0, 5, 6, 1), (1, 6, 7, 2), (0, 4, 8, 5), (2, 7, 3), (3, 8, 4), (3, 7, 8)], "craft", "in"); box("cab", x - W * .35, x + W * .35, y - L * .15, y + L * .12, z + 1.1, z + h, "craft", "in")
boat(-5.2, 72, 14, 4, 2.9, -.2); boat(5.2, 72, 14, 4, 2.9, -.2); boat(-3.2, 38.5, 9.3, 3.2, 2.9, 1.2); boat(3.2, 38.5, 9.3, 3.2, 2.9, 1.2)
for x, y in ((-7, -50), (4, -50), (4, -30), (-6, -20)): plane(x, y, 15, 10, 180, "in2")
for o in G["in2"]: o.matrix_world = Matrix.Translation((0, 0, F2 - 12)) @ o.matrix_world
box("tstair", -17.5, -15, -14, -11, F1, 22, "stair", "in"); box("lift shaft", -14.5, -.5, -54, -36, 11.3, 11.5, "lift", "in3")
for k in range(3): box("post", -20 + k * 3.1, -18.2 + k * 3.1, -32.4, -31.4, 22.6, 23.7, "post", "posts")
for k in range(3): cyl("man", -19.1 + k * 3.1, -30.7, 22.3, 24.1, .28, "man", "posts", k=8)
for x, y in ((3, -30), (4, -29), (-3, 26), (-11, 5)): cyl("man", x, y, 12, 13.8, .3, "man", k=8)
wa = box("water", -400, 400, -400, 400, -.05, 0, "water", "water")
S = bpy.context.scene; S.render.engine = "BLENDER_WORKBENCH"; sh = S.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_object_outline = True; sh.object_outline_color = (.08, .1, .12); sh.show_shadows = True; sh.shadow_intensity = .35
S.view_settings.view_transform = "Standard"; S.world = bpy.data.worlds.new("w"); S.world.color = (.75, .83, .88); sh.background_type = "WORLD"
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); bpy.context.collection.objects.link(cam); S.camera = cam; cam.data.clip_end = 2000
def shot(name, eye, at, w, h, ortho=None, lens=50, hide=(), near=.1, up=None):
    for g, os_ in G.items():
        for o in os_: o.hide_render = g in hide
    d = (V(at) - V(eye)).normalized(); q = d.to_track_quat("-Z", "Y")
    if up: x = d.cross(V(up)).normalized(); q = Matrix((x, x.cross(d), -d)).transposed().to_quaternion()
    cam.matrix_world = Matrix.Translation(eye) @ q.to_matrix().to_4x4()
    cam.data.type = "ORTHO" if ortho else "PERSP"; cam.data.clip_start = near
    if ortho: cam.data.ortho_scale = ortho
    else: cam.data.lens = lens
    S.render.resolution_x, S.render.resolution_y = w, h; S.render.filepath = f"{OUT}/{name}.png"; bpy.ops.render.render(write_still=True)
inside = ("in", "in2", "in3", "posts", "h")
shot("a", (-150, -165, 75), (-2, -6, 6), 1800, 850, lens=52, hide=inside)
shot("b", (105, 170, 32), (0, 48, 6), 900, 560, lens=50, hide=("in2", "in3", "posts", "dark", "h"))
shot("top", (0, 0, 300), (0, 0, 0), 1800, 470, ortho=196, hide=("water", *inside), up=(-1, 0, 0))
shot("mid", (0, 0, 300), (0, 0, 0), 1800, 330, ortho=196, hide=("water", "out", "craft", "dark", "in3", "posts", "roof"), up=(-1, 0, 0))
shot("low", (0, 0, 300), (0, 0, 0), 1800, 330, ortho=196, hide=("water", "out", "craft", "dark", "in2", "h", "in3", "posts", "roof"), up=(-1, 0, 0))
shot("cut", (300, 0, 14), (0, 0, 14), 1800, 420, ortho=196, near=299.0, hide=("in3", "water"))
shot("bridge", (-3, -11, 36), (-16.5, -28, 21), 900, 560, lens=44, hide=("in", "in2", "in3", "roof", "h"))
