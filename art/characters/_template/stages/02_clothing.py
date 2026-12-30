"""Stage 02 - combat shirt and trousers (NYCO ripstop) for a humanoid character (template outfit).

    npm run char -- <character> --stage 02

Method (reference §6, §8):
  1. Garment shells are cut from the body's own topology, so they inherit its deformation loops
     and weights. Every boundary is derived from rig landmarks, never hard-coded positions.
  2. Ease is added per region (fitted torso, loose cargo legs) and a NYCO cloth simulation forms
     the folds: blousing at the boot tops, compression above the rolled cuffs and at the tucked
     waist, gravity drape on the legs.
  3. HIGH = simulated + subdivided (normal-map bake source). LOW = the shell projected onto the
     simulation (game mesh). Pockets and rolled cuffs are built for both.
  4. Body faces hidden under clothing are removed from the game body mesh.

Output: source/02_clothing.blend, renders/02_clothing_*.png, renders/02_clothing_report.json
"""
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as C  # noqa: E402

SIM_FRAMES = 70
FLATNESS = 0.5      # pocket front: 0 = follows the leg, 1 = flat plane
CUFF_PULL = 0.035   # rolled cuff pushed toward the elbow during the sim (m)
HEM_PULL = 0.045    # trouser hem pulled up into the boot during the sim (m)

# NYCO ripstop, 220-265 gsm, mid-stiff (reference §6). Values relative to Blender's denim preset.
NYCO = {"mass": 0.45, "tension": 45, "compression": 45, "shear": 40, "bending": 14,
        "tension_damping": 20, "compression_damping": 20, "shear_damping": 20, "air_damping": 1.5}

ARM_BONES = {f"{p}_{s}" for p in ("upperarm", "lowerarm", "hand") for s in "lr"}
FINGER_PREFIX = ("thumb_", "index_", "middle_", "ring_", "pinky_")
LEG_BONES = {f"{p}_{s}" for p in ("thigh", "calf") for s in "lr"}
FOOT_BONES = {f"{p}_{s}" for p in ("foot", "ball") for s in "lr"}


# ------------------------------------------------------------------ landmarks
class Landmarks:
    """All garment boundaries derive from the rig (body changes propagate automatically)."""

    def __init__(self, rig):
        mw = rig.matrix_world
        self.h = {b.name: mw @ b.head_local for b in rig.data.bones}
        self.t = {b.name: mw @ b.tail_local for b in rig.data.bones}
        pelvis = self.h["pelvis"].z
        self.waist_z = pelvis + 0.055          # trouser waistband (iliac crest level)
        self.shirt_bottom_z = pelvis - 0.035   # shirt tail tucked ~9 cm inside the trousers
        self.collar_top_z = self.h["neck_01"].z + 0.045   # mock-neck collar
        self.hem_z = self.h["foot_l"].z + 0.085           # trousers end inside the boot (~16 cm)
        self.boot_top_z = self.h["foot_l"].z + 0.14       # 8" boot shaft top (~21 cm)
        # Reference: sleeves pushed up to about mid-forearm (the final cuff sits ~0.43 down the
        # forearm after CUFF_PULL), with a thin, flat roll barely thicker than the sleeve.
        forearm_len = (self.h["hand_l"] - self.h["lowerarm_l"]).length
        self.sleeve_end_t = 0.43 + CUFF_PULL / forearm_len
        if C.LONG_SLEEVES:                     # unrolled: the cuff ends inside the glove
            self.sleeve_end_t = 0.95 + CUFF_PULL / forearm_len
        self.roll_width = 0.034
        # Quarter-zip collar worn unzipped into a V (reference head studies).
        # Review pass 2: deeper V, and the collar stands ~1 cm off the neck.
        self.v_depth = 0.13
        self.v_half_width = 0.06

    def forearm_t(self, p: Vector, side: str) -> float:
        a, b = self.h[f"lowerarm_{side}"], self.h[f"hand_{side}"]
        ab = b - a
        return (p - a).dot(ab) / ab.length_squared

    def bone_param(self, p: Vector, bone: str) -> float:
        a, b = self.h[bone], self.t[bone]
        ab = b - a
        return (p - a).dot(ab) / ab.length_squared


# ------------------------------------------------------------------ helpers
def bake_body(body) -> bpy.types.Object:
    """Static copy of the body with shape keys applied and helper geometry removed (mask)."""
    arm_mods = [m for m in body.modifiers if m.type == "ARMATURE"]
    for m in arm_mods:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for m in arm_mods:
        m.show_viewport = True
    obj = bpy.data.objects.new("body_baked", mesh)
    obj.matrix_world = body.matrix_world
    for g in body.vertex_groups:
        obj.vertex_groups.new(name=g.name)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def dominant_bones(obj) -> list[str]:
    names = {g.index: g.name for g in obj.vertex_groups}
    out = []
    for v in obj.data.vertices:
        best, bw = "", 0.0
        for g in v.groups:
            n = names[g.group]
            if g.weight > bw and not n.startswith(("joint-", "helper-")) and n not in ("body", "Left", "Right", "Mid", "HelperGeometry", "JointCubes"):
                best, bw = n, g.weight
        out.append(best)
    return out


def side_of(bone: str) -> str:
    return bone[-1] if bone[-2:] in ("_l", "_r") else ""


def is_arm(bone: str) -> bool:
    return bone in ARM_BONES or bone.startswith(FINGER_PREFIX)


def shirt_vert(L: Landmarks, co: Vector, bone: str, margin: float = 0.0) -> bool:
    if bone.startswith(FINGER_PREFIX) or bone.startswith("hand_") or bone in LEG_BONES or bone in FOOT_BONES or bone == "head":
        return False
    if bone.startswith("lowerarm_"):
        return L.forearm_t(co, side_of(bone)) < L.sleeve_end_t - margin
    if bone.startswith("upperarm_") or bone.startswith("clavicle_"):
        return True
    if in_v_opening(L, co, -margin):
        return False
    if bone == "neck_01":
        return co.z < L.collar_top_z - margin
    return co.z > L.shirt_bottom_z + margin and co.z < L.collar_top_z - margin


def in_v_opening(L: Landmarks, co: Vector, grow: float = 0.0) -> bool:
    """Front V of the unzipped quarter-zip collar (grow > 0 widens it)."""
    apex = L.collar_top_z - L.v_depth
    if co.y > 0 or co.z < apex - grow:
        return False
    half = L.v_half_width * (co.z - apex) / L.v_depth + grow
    return abs(co.x) < half


def straighten_v(obj, L: Landmarks):
    """Snap the collar V's boundary onto clean V lines (the body grid makes it saw-toothed)."""
    apex = L.collar_top_z - L.v_depth
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    moved = 0
    for v in bm.verts:
        p = v.co
        if not v.is_boundary or p.y > 0 or p.z < apex - 0.015 or abs(p.x) > L.v_half_width + 0.035:
            continue
        half = max(0.004, L.v_half_width * (p.z - apex) / L.v_depth)
        p.x = math.copysign(half, p.x if abs(p.x) > 1e-6 else 1.0)
        moved += 1
    bm.to_mesh(obj.data)
    bm.free()
    return moved


def skin_hidden(L: Landmarks, co: Vector, bone: str) -> bool:
    """Body faces safe to delete: well inside the *final* garments (after the sim pulls).

    Skin continues ~3 cm under the rolled cuff and ~6 cm up inside the trouser hem, and stays
    visible in the collar V, so no gaps open at openings.
    """
    if bone.startswith("lowerarm_"):
        side = side_of(bone)
        forearm_len = (L.h[f"hand_{side}"] - L.h[f"lowerarm_{side}"]).length
        cuff_t = L.sleeve_end_t - CUFF_PULL / forearm_len
        return L.forearm_t(co, side) < cuff_t - (L.roll_width + 0.03) / forearm_len
    if in_v_opening(L, co, 0.045):          # wide enough that the cut edge of the skin stays under the collar
        return False
    if shirt_vert(L, co, bone, margin=0.035) and not bone.startswith("lowerarm_"):
        return True
    if is_arm(bone) or bone in FOOT_BONES or bone in ("head", "neck_01") or bone.startswith("clavicle_"):
        return False
    return L.hem_z + HEM_PULL + 0.06 < co.z < L.waist_z - 0.03


def pants_vert(L: Landmarks, co: Vector, bone: str, margin: float = 0.0) -> bool:
    if is_arm(bone) or bone in FOOT_BONES or bone in ("head", "neck_01") or bone.startswith("clavicle_"):
        return False
    return L.hem_z + margin < co.z < L.waist_z - margin


def make_shell(src, name: str, keep_vert, drop_islands: bool = True) -> bpy.types.Object:
    """Copy src keeping only faces whose vertices all satisfy keep_vert(index)."""
    mesh = src.data.copy()
    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = src.matrix_world
    bpy.context.scene.collection.objects.link(obj)
    for g in src.vertex_groups:
        obj.vertex_groups.new(name=g.name)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    keep = {v.index for v in bm.verts if keep_vert(v.index)}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(v.index in keep for v in f.verts)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # drop small islands (stray fingers/nipples etc.) - keep the largest connected parts
    if drop_islands:
        islands = _islands(bm)
        islands.sort(key=len, reverse=True)
        big = islands[0]
        drop = [f for isl in islands[1:] if len(isl) < 0.05 * len(big) for f in isl]
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.clear()
    return obj


def _islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isl = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            isl.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        out.append(isl)
    return out


def offset_along_normals(obj, ease_fn, smooth_iters=4):
    """Push vertices out by a per-vertex ease (metres), smoothed so region steps blend."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    amt = [ease_fn(v.co) for v in bm.verts]
    for _ in range(smooth_iters):
        amt = [(amt[v.index] + sum(amt[e.other_vert(v).index] for e in v.link_edges)) / (1 + len(v.link_edges)) for v in bm.verts]
    normals = [v.normal.copy() for v in bm.verts]
    for v in bm.verts:
        v.co += normals[v.index] * amt[v.index]
    bm.to_mesh(obj.data)
    bm.free()


def relax_and_clear(obj, body, clearance_fn, iterations=25, factor=0.5):
    """Smooth a shell so it bridges hollows (chest valley, crotch, seat) like real fabric,
    then push every vertex back outside the body by at least clearance_fn(p) metres.
    Opening boundaries stay fixed so hems and cuffs keep their landmarks."""
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    fixed = {v.index for v in bm.verts if v.is_boundary}
    for it in range(iterations):
        new = {}
        for v in bm.verts:
            if v.index in fixed or not v.link_edges:
                continue
            avg = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
            new[v.index] = v.co.lerp(avg, factor)
        for i, c in new.items():
            bm.verts[i].co = c
        if it % 5 == 4 or it == iterations - 1:
            for v in bm.verts:
                q, n, _, _ = tree.find_nearest(v.co)
                if q is None:
                    continue
                d = (v.co - q).dot(n)
                need = clearance_fn(v.co)
                if d < need:
                    v.co += n * (need - d)
    bm.to_mesh(obj.data)
    bm.free()


def local_relax(obj, body, mask_fn, clearance_fn, iterations=40, factor=0.6):
    """Extra smoothing where fabric must bridge anatomy (crotch gusset, chest)."""
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    active = [v for v in bm.verts if not v.is_boundary and mask_fn(v.co)]
    for _ in range(iterations):
        new = {v.index: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), factor) for v in active}
        for i, c in new.items():
            bm.verts[i].co = c
    for v in active:
        q, n, _, _ = tree.find_nearest(v.co)
        d = (v.co - q).dot(n)
        if d < clearance_fn(v.co):
            v.co += n * (clearance_fn(v.co) - d)
    bm.to_mesh(obj.data)
    bm.free()


def group_centres(obj, groups) -> list[Vector]:
    """World-space centre of each connected island of the named vertex groups (left/right)."""
    idx = {obj.vertex_groups[g].index for g in groups if g in obj.vertex_groups}
    mw = obj.matrix_world
    pts = [mw @ v.co for v in obj.data.vertices if any(g.group in idx and g.weight > 0.2 for g in v.groups)]
    out = []
    for side in (1, -1):
        ps = [p for p in pts if p.x * side > 0]
        if ps:
            out.append(sum(ps, Vector()) / len(ps))
    return out


def flatten_groups(obj, groups=("nipple", "nippleTip"), iterations=12):
    """Smooth small anatomical peaks on the collider so fabric does not snag on them."""
    idx = {obj.vertex_groups[g].index for g in groups if g in obj.vertex_groups}
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    deform = bm.verts.layers.deform.active
    sel = [v for v in bm.verts if deform and any(k in idx for k in v[deform].keys())]
    ring = {e.other_vert(v) for v in sel for e in v.link_edges} | set(sel)
    for _ in range(iterations):
        new = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), 0.6) for v in ring}
        for v, c in new.items():
            v.co = c
    bm.to_mesh(obj.data)
    bm.free()


def dissolve_dense_poles(obj, groups=("nipple", "nippleTip")):
    """Replace the body's dense nipple fan on a garment shell with an even patch.

    Cloth inherits rest lengths from the shell; a cluster of tiny triangles around a high-valence
    pole creases into a star-shaped pinch. Fabric has no such detail, so rebuild it flat.
    """
    idx = {obj.vertex_groups[g].index for g in groups if g in obj.vertex_groups}
    if not idx:
        return 0
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    deform = bm.verts.layers.deform.active
    verts = [v for v in bm.verts if deform and not v.is_boundary and any(k in idx for k in v[deform].keys())]
    if not verts:
        bm.free()
        return 0
    bmesh.ops.dissolve_verts(bm, verts=verts)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=math.radians(40), angle_shape_threshold=math.radians(40))
    bm.to_mesh(obj.data)
    bm.free()
    return len(verts)


def animate_pins(obj, move_fn, frame_end=30):
    """Pinned vertices follow a shape key that moves them by move_fn(p) over the first frames.

    Pulling the hem, tail and cuff while the cloth settles gathers the excess fabric into
    real stacked folds (boot blousing, blousing over the tuck, bunching above the roll).
    """
    obj.shape_key_add(name="Basis", from_mix=False)
    key = obj.shape_key_add(name="pin_goal", from_mix=False)
    mw = obj.matrix_world
    for i, v in enumerate(obj.data.vertices):
        key.data[i].co = v.co + move_fn(mw @ v.co)
    key.value = 0.0
    key.keyframe_insert("value", frame=1)
    key.value = 1.0
    key.keyframe_insert("value", frame=frame_end)


def move_static(obj, move_fn):
    mw = obj.matrix_world
    for v in obj.data.vertices:
        v.co += move_fn(mw @ v.co)


def apply_modifiers(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = obj.data
    obj.modifiers.clear()
    obj.data = mesh
    bpy.data.meshes.remove(old)


def duplicate(obj, name):
    new = obj.copy()
    new.data = obj.data.copy()
    new.name = name
    new.modifiers.clear()
    bpy.context.scene.collection.objects.link(new)
    return new


def subdivide(obj, levels=1):
    m = obj.modifiers.new("subd", "SUBSURF")
    m.levels = m.render_levels = levels
    m.uv_smooth = "PRESERVE_BOUNDARIES"
    apply_modifiers(obj)


def set_group(obj, name, weight_fn):
    g = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
    for v in obj.data.vertices:
        w = weight_fn(obj.matrix_world @ v.co)
        if w > 0:
            g.add([v.index], min(1.0, w), "REPLACE")
    return g


def simulate(obj, collider, pin_fn, expand_fn, expand=-0.12):
    """NYCO cloth settle against the body. Returns seconds taken."""
    set_group(obj, "pin", pin_fn)
    set_group(obj, "expand", expand_fn)
    col = collider.modifiers.get("Collision") or collider.modifiers.new("Collision", "COLLISION")
    cs = collider.collision
    cs.thickness_outer = 0.004
    cs.cloth_friction = 12
    mod = obj.modifiers.new("Cloth", "CLOTH")
    s = mod.settings
    s.quality = 8
    s.mass = NYCO["mass"]
    s.tension_stiffness = NYCO["tension"]
    s.compression_stiffness = NYCO["compression"]
    s.shear_stiffness = NYCO["shear"]
    s.bending_stiffness = NYCO["bending"]
    s.tension_damping = NYCO["tension_damping"]
    s.compression_damping = NYCO["compression_damping"]
    s.shear_damping = NYCO["shear_damping"]
    s.air_damping = NYCO["air_damping"]
    s.vertex_group_mass = "pin"
    s.pin_stiffness = 1.0
    s.shrink_min = 0.0
    s.vertex_group_shrink = "expand"
    s.shrink_max = expand
    c = mod.collision_settings
    c.collision_quality = 4
    c.distance_min = 0.003
    c.use_self_collision = True
    c.self_distance_min = 0.0025
    c.self_friction = 5
    mod.point_cache.frame_start = 1
    mod.point_cache.frame_end = SIM_FRAMES
    scene = bpy.context.scene
    t0 = time.time()
    for f in range(1, SIM_FRAMES + 1):
        scene.frame_set(f)
    took = time.time() - t0
    apply_modifiers(obj)
    scene.frame_set(1)
    collider.modifiers.remove(col)
    return took


def project_onto(low, target):
    m = low.modifiers.new("wrap", "SHRINKWRAP")
    m.target = target
    m.wrap_method = "NEAREST_SURFACEPOINT"
    m.wrap_mode = "ON_SURFACE"
    apply_modifiers(low)


# ------------------------------------------------------------------ rolled cuffs
def rolled_cuffs(garment, L: Landmarks, name: str) -> bpy.types.Object | None:
    """Thick roll (3-4 fabric layers, reference §6 anchors) around each sleeve opening."""
    bm = bmesh.new()
    bm.from_mesh(garment.data)
    bm.verts.ensure_lookup_table()
    mw = garment.matrix_world
    boundary = [e for e in bm.edges if e.is_boundary]
    out_bm = bmesh.new()
    made = 0
    for side in "lr":
        elbow, wrist = L.h[f"lowerarm_{side}"], L.h[f"hand_{side}"]
        axis = (wrist - elbow).normalized()
        edges = [e for e in boundary if all(0.15 < L.forearm_t(mw @ v.co, side) < 0.5 for v in e.verts)
                 and all(((mw @ v.co) - elbow).dot(Vector((1 if side == "l" else -1, 0, 0))) > -0.05 for v in e.verts)]
        loop = _order_loop(edges)
        if len(loop) < 6:
            continue
        pts = [mw @ v.co for v in loop]
        centre = sum(pts, Vector()) / len(pts)
        # (outward offset, distance back toward the elbow): a rounded roll profile
        # Thin flat roll: ~1 cm proud of the sleeve, 3.4 cm wide (reference: barely thicker than the sleeve).
        w = L.roll_width
        profile = [(0.001, -0.003), (0.006, 0.0), (0.009, 0.25 * w), (0.010, 0.55 * w), (0.008, 0.85 * w), (0.004, w), (0.0, w + 0.003)]
        rings = []
        for out, back in profile:
            ring = []
            for p in pts:
                radial = (p - centre) - axis * (p - centre).dot(axis)
                radial = radial.normalized() if radial.length > 1e-6 else Vector((0, 0, 1))
                ring.append(out_bm.verts.new(p + radial * out - axis * back))
            rings.append(ring)
        n = len(pts)
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                try:
                    out_bm.faces.new((a[i], a[j], b[j], b[i]))
                except ValueError:
                    pass
        made += 1
    bm.free()
    if not made:
        out_bm.free()
        return None
    bmesh.ops.recalc_face_normals(out_bm, faces=out_bm.faces)
    mesh = bpy.data.meshes.new(name)
    out_bm.to_mesh(mesh)
    out_bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _order_loop(edges):
    """Order boundary edges into the longest closed vertex loop (by index)."""
    if not edges:
        return []
    verts, adj = {}, {}
    for e in edges:
        a, b = e.verts
        verts[a.index], verts[b.index] = a, b
        adj.setdefault(a.index, []).append(b.index)
        adj.setdefault(b.index, []).append(a.index)
    best, unvisited = [], set(adj)
    while unvisited:
        start = unvisited.pop()
        loop, prev, cur = [start], None, start
        while True:
            nxt = [v for v in adj[cur] if v != prev]
            if not nxt or nxt[0] == start:
                break
            prev, cur = cur, nxt[0]
            if cur in loop:
                break
            loop.append(cur)
            unvisited.discard(cur)
        if len(loop) > len(best):
            best = loop
    return [verts[i] for i in best]


# ------------------------------------------------------------------ pockets
def surface_pocket(name, surface, centre: Vector, up: Vector, w: float, h: float, depth: float, grid: int,
                   flap_h: float = 0.0, flatness: float = FLATNESS) -> bpy.types.Object:
    """Bellows pocket conforming to a curved garment surface (+ optional flap)."""
    tree = BVHTree.FromObject(surface, bpy.context.evaluated_depsgraph_get())
    loc, n, _, _ = tree.find_nearest(centre)
    u = (up - n * up.dot(n)).normalized()
    s = u.cross(n).normalized()
    bm = bmesh.new()

    def patch(width, height, off_u, base_off, bulge, thickness):
        top, bot = [], []
        for j in range(grid + 1):
            rt, rb = [], []
            for i in range(grid + 1):
                a, b = i / grid - 0.5, j / grid - 0.5
                p = loc + s * a * width + u * (b * height + off_u)
                q, qn, _, _ = tree.find_nearest(p)
                edge = min(i, grid - i, j, grid - j) / (grid / 2)
                prof = min(1.0, edge * 2.2) ** 0.6
                off = base_off + bulge * prof + thickness
                # Review pass 3: a bellows pocket has a flat front. Blend the surface-conforming
                # point halfway toward the tangent plane, never below the garment.
                conform = q + qn * off
                planar = p + n * off
                top_co = conform.lerp(planar, flatness)
                if (top_co - q).dot(qn) < off:
                    top_co = conform
                rt.append(bm.verts.new(top_co))
                rb.append(bm.verts.new(q + qn * (base_off * 0.5)))
            top.append(rt)
            bot.append(rb)
        for j in range(grid):
            for i in range(grid):
                bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
        ring_t = [top[0][i] for i in range(grid + 1)] + [top[j][grid] for j in range(1, grid + 1)] + \
                 [top[grid][i] for i in range(grid - 1, -1, -1)] + [top[j][0] for j in range(grid - 1, 0, -1)]
        ring_b = [bot[0][i] for i in range(grid + 1)] + [bot[j][grid] for j in range(1, grid + 1)] + \
                 [bot[grid][i] for i in range(grid - 1, -1, -1)] + [bot[j][0] for j in range(grid - 1, 0, -1)]
        for k in range(len(ring_t)):
            m = (k + 1) % len(ring_t)
            bm.faces.new((ring_b[k], ring_b[m], ring_t[m], ring_t[k]))
        for j in range(grid + 1):
            for i in range(grid + 1):
                if not bot[j][i].link_faces:
                    bm.verts.remove(bot[j][i])

    patch(w, h, 0.0, 0.002, depth, 0.0)
    if flap_h:
        # The flap lies on the pocket face (it floated ~7 mm above it and cast a slit-like shadow).
        patch(w * 1.04, flap_h, h / 2 - flap_h / 2 + 0.006, 0.002 + depth, 0.0015, 0.0025)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Open mesh, so recalc can guess wrong: every face must point away from the garment.
    for f in bm.faces:
        c = f.calc_center_median()
        q, qn, _, _ = tree.find_nearest(c)
        away = (c - q) if (c - q).length > 1e-5 else qn
        if f.normal.dot(away.normalized() + qn) < 0:
            f.normal_flip()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    # Review pass 3: smooth shading across the box corners shaded the pocket as a sagging bag.
    mesh.set_sharp_from_angle(angle=math.radians(45))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def place_pockets(L: Landmarks, shirt_surface, pants_surface, grid: int, tag: str) -> list:
    pockets = []
    for side, sx in (("l", 1), ("r", -1)):
        lateral = Vector((sx, 0, 0))
        # Thigh cargo pocket: outer thigh, ~40 % down the femur, slightly forward.
        # Review pass 2: on the outer side seam (not forward), larger and flush.
        p = L.h[f"thigh_{side}"].lerp(L.t[f"thigh_{side}"], 0.52) + (lateral + Vector((0, -0.12, 0))).normalized() * 0.3
        up = (L.h[f"thigh_{side}"] - L.t[f"thigh_{side}"]).normalized()
        pockets.append(surface_pocket(f"pocket_thigh_{side}_{tag}", pants_surface, p, up, 0.19, 0.23, 0.011, grid, flap_h=0.075))
        # Calf pocket: outer shin, upper third.
        p = L.h[f"calf_{side}"].lerp(L.t[f"calf_{side}"], 0.42) + (lateral + Vector((0, -0.08, 0))).normalized() * 0.3
        up = (L.h[f"calf_{side}"] - L.t[f"calf_{side}"]).normalized()
        pockets.append(surface_pocket(f"pocket_calf_{side}_{tag}", pants_surface, p, up, 0.12, 0.15, 0.007, grid, flap_h=0.05))
        # No seat pockets: the reference shows belt pouches covering the seat (stage 03).
        # Sleeve pocket (with patch area): outer upper arm.
        a, b = L.h[f"upperarm_{side}"], L.t[f"upperarm_{side}"]
        arm = (b - a).normalized()
        out = (lateral - arm * lateral.dot(arm) + Vector((0, -0.15, 0))).normalized()
        # Review pass 2: below the deltoid, ~12 x 15 cm with a flap (reads as a pocket, not an epaulette).
        p = a.lerp(b, 0.52) + out * 0.3
        pockets.append(surface_pocket(f"pocket_sleeve_{side}_{tag}", shirt_surface, p, -arm, 0.115, 0.145, 0.008, grid, flap_h=0.045,
                                      flatness=0.15))   # thin arm: a flat front would lift the edges
    wanted = C.OUTFIT.get("pockets")
    if wanted is not None:                 # an outfit can leave some out: "thigh" keeps both, "thigh_r" one side
        for p in [p for p in pockets if p.name.split("_")[1] not in wanted and "_".join(p.name.split("_")[1:3]) not in wanted]:
            pockets.remove(p)
            bpy.data.objects.remove(p)
    return pockets


# ------------------------------------------------------------------ preview material
def camo_preview_material() -> bpy.types.Material:
    """Generic multi-terrain camo for review renders (stage 05 replaces it with baked textures).

    Two layers, as worn multi-terrain patterns read at distance: a soft-edged background that
    drifts between khaki and olive, and small hard-edged brown and light-tan shapes on top.
    Colours are muted sRGB picks from the reference sheet, converted to linear. Not a copy of
    any trademarked pattern (reference §11).
    """
    def lin(c):
        return (*(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c), 1.0)

    # Review pass 2: about 25 % darker, shifted toward coyote brown, green muted.
    # Review pass 3: less green (olive moved toward brown and given less of the ramp), light
    # flecks about 13 % darker.
    KHAKI, OLIVE, BROWN, DARK, LIGHT = (0.36, 0.30, 0.22), (0.31, 0.28, 0.20), (0.27, 0.21, 0.15), (0.18, 0.14, 0.10), (0.40, 0.36, 0.28)
    mat = bpy.data.materials.get("M_clothing") or bpy.data.materials.new("M_clothing")
    nt = mat.node_tree
    nt.nodes.clear()
    N, Lk = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial")
    bsdf = N("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.9
    coords = N("ShaderNodeTexCoord")

    def noise(scale, detail, distortion, w):
        n = N("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Distortion"].default_value = distortion
        n.inputs["W"].default_value = w
        Lk(coords.outputs["Object"], n.inputs["Vector"])
        return n

    def ramp(src, stops, interp):
        r = N("ShaderNodeValToRGB")
        r.color_ramp.interpolation = interp
        els = r.color_ramp.elements
        for i, (pos, col) in enumerate(stops):
            e = els[i] if i < len(els) else els.new(pos)
            e.position, e.color = pos, col
        Lk(src.outputs["Fac"], r.inputs["Fac"])
        return r

    # Soft background: khaki <-> olive, large and blurry.
    bg = ramp(noise(9.0, 2.0, 0.2, 0.1), [(0.45, lin(KHAKI)), (0.72, lin(OLIVE))], "LINEAR")
    # Hard foreground shapes: brown blobs (with darker cores), then small light-tan flecks.
    # Medium hard-edged brown shapes (4-10 cm, reference §6) covering ~30 %, darker cores, light-tan flecks.
    fg1 = ramp(noise(22.0, 2.0, 0.25, 3.7), [(0.0, (0, 0, 0, 0)), (0.49, (0, 0, 0, 0)), (0.50, (1, 1, 1, 1))], "CONSTANT")
    fg2 = ramp(noise(28.0, 2.0, 0.25, 7.3), [(0.0, (0, 0, 0, 0)), (0.63, (0, 0, 0, 0)), (0.64, (1, 1, 1, 1))], "CONSTANT")
    core = ramp(noise(22.0, 2.0, 0.25, 3.7), [(0.0, (0, 0, 0, 0)), (0.63, (0, 0, 0, 0)), (0.64, (1, 1, 1, 1))], "CONSTANT")

    def mix(a, b, fac):
        m = N("ShaderNodeMix")
        m.data_type = "RGBA"
        if isinstance(fac, tuple):
            Lk(fac[0].outputs[fac[1]], m.inputs["Factor"])
        if isinstance(a, tuple):
            m.inputs[6].default_value = a
        else:
            Lk(a.outputs[0] if a.type != "MIX" else a.outputs[2], m.inputs[6])
        if isinstance(b, tuple):
            m.inputs[7].default_value = b
        else:
            Lk(b.outputs[0] if b.type != "MIX" else b.outputs[2], m.inputs[7])
        return m

    c1 = mix(bg, lin(BROWN), (fg1, "Color"))
    c2 = mix(c1, lin(DARK), (core, "Color"))
    c3 = mix(c2, lin(LIGHT), (fg2, "Color"))
    Lk(c3.outputs[2], bsdf.inputs["Base Color"])
    Lk(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ------------------------------------------------------------------ weights
def transfer_weights(target, source, rig):
    m = target.modifiers.new("weights", "DATA_TRANSFER")
    m.object = source
    m.use_vert_data = True
    m.data_types_verts = {"VGROUP_WEIGHTS"}
    m.vert_mapping = "POLYINTERP_NEAREST"
    m.layers_vgroup_select_src = "ALL"
    m.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = target
    with bpy.context.temp_override(object=target, active_object=target):
        bpy.ops.object.datalayout_transfer(modifier="weights")
    apply_modifiers(target)
    for g in list(target.vertex_groups):
        if g.name not in rig.data.bones:
            target.vertex_groups.remove(g)
    arm = target.modifiers.new("Armature", "ARMATURE")
    arm.object = rig
    target.parent = rig


# ------------------------------------------------------------------ main
def main():
    C.load_stage("01_body")
    rig, body = bpy.data.objects["rig"], bpy.data.objects["body"]
    L = Landmarks(rig)
    baked = bake_body(body)
    flatten_groups(baked)
    bones = dominant_bones(baked)
    mw = baked.matrix_world
    co = [mw @ v.co for v in baked.data.vertices]
    report = {"stage": "02_clothing", "landmarks_m": {k: round(getattr(L, k), 3) for k in
              ("waist_z", "shirt_bottom_z", "collar_top_z", "hem_z", "boot_top_z")}, "sim_seconds": {}}

    # --- shells
    shirt = make_shell(baked, "shirt_shell", lambda i: shirt_vert(L, co[i], bones[i]))
    pants = make_shell(baked, "pants_shell", lambda i: pants_vert(L, co[i], bones[i]))

    pelvis = L.h["pelvis"].z

    def shirt_ease(p):
        if p.z > L.collar_top_z - 0.06 and abs(p.x) < 0.09:
            return 0.012                                         # standing collar, ~1 cm off the neck
        for side in "lr":
            t = L.forearm_t(p, side)
            if C.LONG_SLEEVES and t > 0.8 and abs(p.x) > 0.3:
                return 0.005                                     # buttoned cuff
            if -0.05 < t < (0.8 if C.LONG_SLEEVES else 0.6) and abs(p.x) > 0.3:
                return 0.022                                     # pushed-up forearm sleeve
        if abs(p.x) > 0.24 and p.z > pelvis + 0.25:
            return 0.025                                         # upper sleeves
        if p.z < L.waist_z + 0.01:
            return 0.004                                         # tucked tail sits inside the waistband
        return 0.018                                             # combat shirt torso

    def pants_ease(p):
        inner = 0.4 if abs(p.x) < 0.09 and p.z > L.h["calf_l"].z + 0.15 else 1.0   # crotch / inner thigh
        if p.z > L.waist_z - 0.04:
            return 0.009                                         # waistband sits on the tucked shirt
        if p.z > pelvis - 0.08:
            return 0.020 * inner                                 # hips and seat
        if p.z > L.hem_z + 0.08:
            return (0.040 + C.OUTFIT.get("loose", 0.0)) * inner                                 # loose cargo cut: thigh, knee, shin
        return 0.006 + 0.034 * max(0.0, (p.z - L.hem_z) / 0.08)  # cinched into the boot top

    report["nipple_verts_dissolved"] = dissolve_dense_poles(shirt)
    report["v_edge_verts_straightened"] = straighten_v(shirt, L)
    offset_along_normals(shirt, shirt_ease)
    offset_along_normals(pants, pants_ease)
    relax_and_clear(shirt, baked, lambda p: 0.5 * shirt_ease(p) + 0.003)
    relax_and_clear(pants, baked, lambda p: 0.5 * pants_ease(p) + 0.003)
    crotch = lambda p: abs(p.x) < 0.11 and L.h["thigh_l"].z - 0.22 < p.z < L.h["pelvis"].z + 0.02  # noqa: E731
    nipples = group_centres(baked, ("nipple", "nippleTip"))
    chest = lambda p: p.y < 0 and (any((p - c).length < 0.08 for c in nipples) or  # noqa: E731
                                   (L.h["spine_03"].z < p.z < L.h["neck_01"].z - 0.05 and abs(p.x) < 0.17))
    report["nipple_centres"] = [[round(x, 3) for x in c] for c in nipples]
    local_relax(pants, baked, crotch, lambda p: 0.012)
    local_relax(shirt, baked, chest, lambda p: 0.010, iterations=25)

    # Pin moves (applied to the low shells too, so LOW and HIGH agree).
    def pants_move(p):
        if p.z >= L.hem_z + 0.035:
            return Vector()
        side = "l" if p.x > 0 else "r"
        a, b = L.h[f"calf_{side}"], L.t[f"calf_{side}"]
        t = (p.z - a.z) / (b.z - a.z)
        axis_pt = a.lerp(b, t)
        radial = Vector((p.x - axis_pt.x, p.y - axis_pt.y, 0))
        inward = -radial.normalized() * min(0.012, radial.length * 0.25) if radial.length > 1e-6 else Vector()
        return Vector((0, 0, HEM_PULL)) + inward                 # hem pulled up into the boot and cinched

    def shirt_move(p):
        if p.z < L.shirt_bottom_z + 0.05:
            return Vector((0, 0, 0.035))                         # tail pulled into the trousers
        for side in "lr":
            if abs(p.x) > 0.3 and L.forearm_t(p, side) > L.sleeve_end_t - 0.07:
                ax = (L.h[f"hand_{side}"] - L.h[f"lowerarm_{side}"]).normalized()
                return -ax * CUFF_PULL                           # cuff pushed up toward the elbow
        return Vector()

    # --- simulation meshes (one subdivision for fold resolution)
    shirt_sim = duplicate(shirt, "shirt_sim")
    pants_sim = duplicate(pants, "pants_sim")
    subdivide(shirt_sim)
    subdivide(pants_sim)

    def shirt_pin(p):
        if p.z > L.collar_top_z - 0.025:
            return 1.0                                           # collar
        if p.y < 0 and in_v_opening(L, p, 0.012):
            return 1.0                                           # V edges: zip tape keeps them straight
        if p.z < L.shirt_bottom_z + 0.05:
            return 1.0                                           # tucked tail held by trousers + belt
        for side in "lr":
            if abs(p.x) > 0.3 and L.forearm_t(p, side) > L.sleeve_end_t - 0.07:
                return 1.0                                       # rolled cuff grips the forearm
        return 0.0

    def shirt_expand(p):
        w = 0.0
        if L.shirt_bottom_z + 0.05 < p.z < L.shirt_bottom_z + 0.17:
            w = 0.7                                              # blousing over the tuck
        for side in "lr":
            t = L.forearm_t(p, side)
            if abs(p.x) > 0.3 and -0.12 < t < L.sleeve_end_t - 0.07:
                w = max(w, 0.8)                                  # bunching above the roll
        return w

    def pants_pin(p):
        return 1.0 if p.z > L.waist_z - 0.03 or p.z < L.hem_z + 0.035 else 0.0

    def pants_expand(p):
        lo, hi = L.hem_z + 0.035, L.boot_top_z + 0.12
        if lo < p.z < hi:
            return 1.0 - abs((p.z - (lo + hi) / 2) / ((hi - lo) / 2)) * 0.5   # boot blousing stack
        if L.h["calf_l"].z - 0.05 < p.z < L.h["calf_l"].z + 0.08:
            return 0.25                                          # knee slack
        return 0.0

    animate_pins(shirt_sim, shirt_move)
    animate_pins(pants_sim, pants_move)
    C.log("simulating shirt", len(shirt_sim.data.vertices), "verts")
    report["sim_seconds"]["shirt"] = round(simulate(shirt_sim, baked, shirt_pin, shirt_expand, expand=-0.05), 1)
    # Review pass 2: the sim pinched small puckers at the nipples. Fabric bridges them flat.
    local_relax(shirt_sim, baked, chest, lambda p: 0.010, iterations=12, factor=0.5)
    C.log("simulating trousers", len(pants_sim.data.vertices), "verts")
    report["sim_seconds"]["pants"] = round(simulate(pants_sim, baked, pants_pin, pants_expand, expand=-0.08), 1)

    # --- HIGH (bake source) and LOW (game mesh)
    shirt_high, pants_high = duplicate(shirt_sim, "shirt_high"), duplicate(pants_sim, "pants_high")
    subdivide(shirt_high)
    subdivide(pants_high)
    shirt_low, pants_low = duplicate(shirt, "shirt_low"), duplicate(pants, "pants_low")
    move_static(shirt_low, shirt_move)
    move_static(pants_low, pants_move)
    project_onto(shirt_low, shirt_sim)
    project_onto(pants_low, pants_sim)

    # Review pass 3: give every shirt opening a 3 mm folded edge, so the open collar shows a
    # clean fabric edge instead of a single-sided, jagged back face.
    for o in (shirt_low, shirt_high):
        rim = o.modifiers.new("edge", "SOLIDIFY")
        rim.thickness, rim.offset, rim.use_rim_only = 0.003, -1.0, True
        apply_modifiers(o)
    cuffs_low = None if C.LONG_SLEEVES else rolled_cuffs(shirt_low, L, "cuffs_low")
    cuffs_high = None if C.LONG_SLEEVES else rolled_cuffs(shirt_high, L, "cuffs_high")
    if cuffs_high:
        subdivide(cuffs_high)
    pockets_low = place_pockets(L, shirt_low, pants_low, 4, "low")
    pockets_high = place_pockets(L, shirt_high, pants_high, 12, "high")
    for p in pockets_high:
        m = p.modifiers.new("smooth", "SUBSURF")
        m.levels = 1

    # --- game body: remove faces hidden under clothing (keep a margin at every opening)
    body_game = make_shell(baked, "body_game", lambda i: not skin_hidden(L, co[i], bones[i]), drop_islands=False)
    body_game.data.materials.clear()
    for m in body.data.materials:
        body_game.data.materials.append(m)

    # --- materials, weights, collections
    mat = camo_preview_material()
    low_objs = [shirt_low, pants_low, *(o for o in [cuffs_low] if o), *pockets_low]
    high_objs = [shirt_high, pants_high, *(o for o in [cuffs_high] if o), *pockets_high]
    for o in low_objs + high_objs:
        o.data.materials.clear()
        o.data.materials.append(mat)
        for poly in o.data.polygons:
            poly.use_smooth = True
    for o in low_objs:
        transfer_weights(o, baked, rig)
    body_game.parent = rig
    body_game.modifiers.new("Armature", "ARMATURE").object = rig
    for g in list(body_game.vertex_groups):
        if g.name not in rig.data.bones:
            body_game.vertex_groups.remove(g)

    def collection(name, objs):
        col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if col.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(col)
        for o in objs:
            for c in o.users_collection:
                c.objects.unlink(o)
            col.objects.link(o)
        return col

    collection("game_low", low_objs + [body_game])
    collection("bake_high", high_objs)
    collection("work", [shirt, pants, shirt_sim, pants_sim, baked])
    body.hide_render = True
    for o in (shirt, pants, shirt_sim, pants_sim, baked):
        o.hide_render = True

    # --- report
    tris = {o.name: C.evaluated_triangles(o) for o in low_objs + [body_game]}
    report["low_triangles"] = tris
    report["low_triangles_total"] = sum(tris.values())
    report["high_triangles_total"] = sum(C.evaluated_triangles(o) for o in high_objs)
    report["ease_m"] = {"torso": 0.018, "upper_sleeve": 0.025, "forearm_sleeve": 0.030, "collar": 0.012,
                        "waistband": 0.008, "hips_seat": 0.020, "thigh_knee_shin": 0.040, "hem": "0.006 (cinched into boot)"}
    report["nyco_cloth"] = NYCO
    C.write_report("02_clothing_report", report)
    C.log("low tris", report["low_triangles_total"], tris)
    C.save_stage("02_clothing")

    # --- review renders: game mesh, then high-poly
    for o in high_objs:
        o.hide_render = True
    paths = C.render_views("02_clothing", res=(960, 1080))
    C.contact_sheet(paths, "02_clothing_turnaround")
    for o in high_objs:
        o.hide_render = False
    for o in low_objs:
        o.hide_render = True
    paths = C.render_views("02_clothing_high", views=("front", "three_quarter", "back"), res=(960, 1080))
    C.contact_sheet(paths, "02_clothing_high_turnaround")


if __name__ == "__main__":   # stage 03 imports the helpers above
    main()
