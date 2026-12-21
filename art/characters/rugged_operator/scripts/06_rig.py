"""Stage 06 - the contract deform skeleton for the Rugged Operator.

    npm run blender -- art/characters/rugged_operator/scripts/06_rig.py

Pass 06a (this script so far):
  - Floor: the character moves up 2 cm so the boot soles stand on z = 0 (stage 03 put the floor
    2 cm below the barefoot sole). `root` (renamed from MakeHuman's `Root`) sits at the origin,
    pointing up, facing the character's front.
  - Twist bones (asset contract section 3): upperarm_twist_01, lowerarm_twist_01 and
    thigh_twist_01 per side. Driven, never animated by hand: the upper-arm and thigh twist bones
    take back half of their parent's twist; the forearm twist bone takes half of the hand's.
  - Helper bones: helper_deltoid, helper_elbow, helper_knee and helper_glute per side. Each
    takes back half of its joint's rotation, so it sits halfway and holds volume.
  - Sockets (non-deform bones, exported as nodes): the standard loadout plus hands and head.
    Each socket's local +Y is the attached item's up and local +Z its forward, as the weapon
    frame in the contract (+Z forward, +Y up, +X left). The back, grenade and tool frames are
    first placements; they are confirmed with the weapon blockouts.
  - Joint centres measured against anatomy (realism reference section 7) and reported.

Pass 06b adds the animation control rig and joint limits.

Output: source/06_rig.blend, renders/06a_*.png, renders/06_rig_report.json
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as C  # noqa: E402

PASS = "06a"
FLOOR_LIFT = 0.020           # boot sole bottom was at z = -0.020 (stage 03)
SIDES = ("l", "r")
UP = Vector((0, 0, 1))
FRONT = Vector((0, -1, 0))   # Blender -Y is the character's front (glTF +Z)

# Contract skeleton (asset contract section 3), deform bones.
FINGERS = [f"{f}_{i:02d}" for f in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2, 3)]
CONTRACT_DEFORM = (
    ["root", "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"]
    + [f"{b}_{s}" for s in SIDES for b in (
        "clavicle", "upperarm", "lowerarm", "hand", "upperarm_twist_01", "lowerarm_twist_01",
        "helper_deltoid", "helper_elbow", "thigh", "calf", "foot", "ball", "thigh_twist_01",
        "helper_knee", "helper_glute", *FINGERS)]
)
# Joint centres (realism reference section 7). The MakeHuman joints sit at mid-depth of the knee and
# 4 cm above / 1.7 cm wide of the femoral head; anatomy puts them here instead.
HIP_X = 0.092          # femoral heads about 18 cm apart (male inter-HJC distance 17-18 cm)
HIP_Z = 0.975          # level with the greater trochanter tip (0.530 x 1.83 m + 2 cm boot lift)
KNEE_DEPTH = 0.60      # flexion axis through the femoral condyles: 60 % of knee depth from the front

SOCKETS = ["socket_hand_r", "socket_hand_l", "socket_back", "socket_back_heavy", "socket_holster_r",
           "socket_grenade_l", "socket_grenade_r", "socket_tool", "socket_head"]


# ------------------------------------------------------------------ floor
def lift_to_floor(rig):
    """Move every mesh and the skeleton up FLOOR_LIFT; the rig object ends at the origin."""
    d = Vector((0, 0, FLOOR_LIFT))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    before = {o.name: o.matrix_world.copy() for o in meshes}
    offset = rig.location.copy()
    rig.location = (0, 0, 0)
    bpy.context.view_layer.update()
    for o in meshes:
        old, new = before[o.name], o.matrix_world
        o.data.transform(new.inverted() @ Matrix.Translation(d) @ old, shape_keys=True)
    set_mode(rig, "EDIT")
    for eb in rig.data.edit_bones:
        if eb.name != "Root":
            eb.head += offset + d
            eb.tail += offset + d
    set_mode(rig, "OBJECT")


def set_mode(obj, mode):
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if mode != "OBJECT":
        bpy.ops.object.mode_set(mode=mode)


# ------------------------------------------------------------------ bones
def add_bone(eb_coll, name, head, tail, parent, roll_to=None, roll_like=None, deform=True):
    eb = eb_coll.get(name) or eb_coll.new(name)
    eb.head, eb.tail = head, tail
    eb.parent = eb_coll[parent]
    eb.use_connect = False
    eb.use_deform = deform
    if roll_like is not None:
        eb.roll = eb_coll[roll_like].roll
    elif roll_to is not None:
        eb.align_roll(roll_to)
    return eb


def socket(eb_coll, name, origin, up, forward, parent):
    """Socket bone: local +Y = item up, local +Z = item forward (asset contract section 4)."""
    up = up.normalized()
    fwd = (forward - up * forward.dot(up)).normalized()
    eb = add_bone(eb_coll, name, origin, origin + up * 0.06, parent, roll_to=fwd, deform=False)
    return eb


def build_skeleton(rig, report):
    gear = json.loads((C.RENDERS / "03_gear_report.json").read_text())
    lift = Vector((0, 0, FLOOR_LIFT))
    knee_section = {s: section_depth(rig.data.bones[f"calf_{s}"].head_local, rig.data.bones[f"thigh_{s}"])
                    for s in SIDES}
    knee_y0 = rig.data.bones["calf_l"].head_local.y
    set_mode(rig, "EDIT")
    E = rig.data.edit_bones
    root = E["Root"]
    root.name = "root"
    root.head, root.tail = Vector((0, 0, 0)), Vector((0, 0, 0.10))
    root.align_roll(FRONT)

    # Joint centres first: the twist and helper bones are placed from the corrected bones.
    for s in SIDES:
        sx = 1 if s == "l" else -1
        th, cal = E[f"thigh_{s}"], E[f"calf_{s}"]
        th.head = Vector((sx * HIP_X, th.head.y, HIP_Z))
        f, b = knee_section[s]
        knee = Vector((cal.head.x, f + KNEE_DEPTH * (b - f), cal.head.z))
        th.tail = knee
        cal.head = knee
    report["joint_moves"] = {"hip": [HIP_X, HIP_Z], "knee_depth": KNEE_DEPTH,
                             "knee_y_shift_m": round(knee_section["l"][0] + KNEE_DEPTH * (knee_section["l"][1] - knee_section["l"][0]) - knee_y0, 4)}

    for s in SIDES:
        sx = 1 if s == "l" else -1
        ua, la, th = E[f"upperarm_{s}"], E[f"lowerarm_{s}"], E[f"thigh_{s}"]
        cal = E[f"calf_{s}"]
        # Twist bones: second half of the upper arm and thigh, last 40 % of the forearm.
        add_bone(E, f"upperarm_twist_01_{s}", ua.head.lerp(ua.tail, 0.5), ua.tail.copy(), f"upperarm_{s}",
                 roll_like=f"upperarm_{s}")
        add_bone(E, f"lowerarm_twist_01_{s}", la.head.lerp(la.tail, 0.6), la.tail.copy(), f"lowerarm_{s}",
                 roll_like=f"lowerarm_{s}")
        add_bone(E, f"thigh_twist_01_{s}", th.head.lerp(th.tail, 0.5), th.tail.copy(), f"thigh_{s}",
                 roll_like=f"thigh_{s}")
        # Helpers, placed on the surface they support (first placement; weights come in 07).
        ud, ld, cd, td = (ua.tail - ua.head).normalized(), (la.tail - la.head).normalized(), \
            (cal.tail - cal.head).normalized(), (th.tail - th.head).normalized()
        h = ua.head + Vector((sx * 0.035, 0, 0.030))
        add_bone(E, f"helper_deltoid_{s}", h, h + ud * 0.05, f"upperarm_{s}", roll_like=f"upperarm_{s}")
        h = la.head + Vector((0, 0.030, 0))                     # olecranon, behind the elbow
        add_bone(E, f"helper_elbow_{s}", h, h + ld * 0.04, f"lowerarm_{s}", roll_like=f"lowerarm_{s}")
        h = cal.head + Vector((0, -0.050, 0))                   # patella, in front of the knee
        add_bone(E, f"helper_knee_{s}", h, h + cd * 0.04, f"calf_{s}", roll_like=f"calf_{s}")
        h = th.head + Vector((sx * 0.010, 0.080, -0.060))       # gluteal fold
        add_bone(E, f"helper_glute_{s}", h, h + td * 0.05, f"thigh_{s}", roll_like=f"thigh_{s}")

    # --- sockets
    frames = {}
    for s in SIDES:
        hand = E[f"hand_{s}"]
        knuck = [E[f"{f}_01_{s}"].head for f in ("index", "middle", "ring", "pinky")]
        kc = sum(knuck, Vector()) / 4
        f = (E[f"middle_01_{s}"].head - hand.head).normalized()            # along the fingers
        a = (E[f"index_01_{s}"].head - E[f"pinky_01_{s}"].head).normalized()  # pinky -> index
        back = Vector(gear[f"hand_back_{s}"]).normalized()
        palm = -back
        # Grip: the handle runs across the palm from the index knuckle (top) to the heel; the
        # extended index finger lies along the bore. Origin 2 cm off the palm, between the heel
        # and the knuckles.
        origin = hand.head.lerp(kc, 0.55) + palm * 0.020
        frames[f"socket_hand_{s}"] = (origin, a, f, f"hand_{s}")
    hs = gear["holster"]["socket_holster_r"]
    frames["socket_holster_r"] = (Vector(hs["origin_m"]) + lift, Vector(hs["up"]), Vector(hs["forward"]), "thigh_r")
    hc = Vector(gear["helmet"]["head_centre"]) + lift
    frames["socket_head"] = (hc, UP.copy(), FRONT.copy(), "head")

    # Back, grenade and tool frames from the gear surfaces (first placements).
    def obj_tree(names):
        bm = bmesh.new()
        for n in names:
            o = bpy.data.objects[n]
            me = o.data.copy()
            me.transform(o.matrix_world)
            bm.from_mesh(me)
            bpy.data.meshes.remove(me)
        t = BVHTree.FromBMesh(bm)
        bm.free()
        return t

    back_tree = obj_tree(["plate_back_low", "cummerbund_low"])
    hit, _, _, _ = back_tree.ray_cast(Vector((0, 0.6, 1.25 + FLOOR_LIFT)), Vector((0, -1, 0)), 1.0)
    plate_y = hit.y
    report["back_plate_outer_y"] = round(plate_y, 3)
    fc = Vector((-0.42, 0, 0.91)).normalized()       # carbine: muzzle up over the right shoulder
    centre = Vector((0, plate_y + 0.035, 1.25 + FLOOR_LIFT))
    frames["socket_back"] = (centre - fc * 0.12, Vector((0, 1, 0)), fc, "spine_03")  # top rail faces out
    fl = Vector((0.42, 0, 0.91)).normalized()        # launcher: top over the left shoulder, outer
    centre = Vector((0, plate_y + 0.035 + 0.060 + 0.045, 1.28 + FLOOR_LIFT))
    frames["socket_back_heavy"] = (centre - fl * 0.05, Vector((0, 1, 0)), fl, "spine_03")
    for s, sx in (("l", 1), ("r", -1)):
        o = bpy.data.objects[f"side_pouch_{s}_low"]
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        top = Vector((sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, max(v.z for v in bb)))
        frames[f"socket_grenade_{s}"] = (top, UP.copy(), Vector((sx, 0, 0)), "spine_02")
    n = Vector((math.sin(math.radians(140)), -math.cos(math.radians(140)), 0))
    belt_tree = obj_tree(["belt_low"])
    bz = sum((bpy.data.objects["belt_low"].matrix_world @ Vector(c)).z for c in bpy.data.objects["belt_low"].bound_box) / 8
    hit, _, _, _ = belt_tree.ray_cast(Vector((0, 0, bz)) + n * 0.6, -n, 1.0)
    frames["socket_tool"] = (hit + n * 0.010, n, Vector((0, 0, -1)), "pelvis")

    for name in SOCKETS:
        origin, up, fwd, parent = frames[name]
        socket(E, name, origin, up, fwd, parent)
    set_mode(rig, "OBJECT")

    # Report socket frames in Blender world axes.
    pb = rig.pose.bones
    report["sockets"] = {}
    for name in SOCKETS:
        m = rig.matrix_world @ rig.data.bones[name].matrix_local
        report["sockets"][name] = {"parent": rig.data.bones[name].parent.name,
                                   "origin_m": [round(x, 4) for x in m.translation],
                                   "up": [round(x, 3) for x in m.col[1].xyz],
                                   "forward": [round(x, 3) for x in m.col[2].xyz]}
    return pb


# ------------------------------------------------------------------ drivers (constraints)
def twist_constraint(pb, src, factor):
    """Rotate about the bone's own axis by factor x the twist of src (swing-twist, local)."""
    c = pb.constraints.new("TRANSFORM")
    c.name = "twist"
    c.target = pb.id_data
    c.subtarget = src
    c.owner_space = c.target_space = "LOCAL"
    c.map_from = "ROTATION"
    c.from_rotation_mode = "SWING_TWIST_Y"
    c.from_min_y_rot, c.from_max_y_rot = -math.pi, math.pi
    c.map_to = "ROTATION"
    c.map_to_x_from, c.map_to_y_from, c.map_to_z_from = "X", "Y", "Z"
    c.to_min_x_rot = c.to_max_x_rot = c.to_min_z_rot = c.to_max_z_rot = 0.0
    c.to_min_y_rot, c.to_max_y_rot = -math.pi * factor, math.pi * factor
    c.mix_mode_rot = "AFTER"


def half_back(pb, src):
    """Take back half of src's local rotation: the helper sits halfway across the joint."""
    c = pb.constraints.new("COPY_ROTATION")
    c.name = "half_back"
    c.target = pb.id_data
    c.subtarget = src
    c.owner_space = c.target_space = "LOCAL"
    c.invert_x = c.invert_y = c.invert_z = True
    c.mix_mode = "ADD"
    c.influence = 0.5


def add_drivers(rig):
    P = rig.pose.bones
    for s in SIDES:
        twist_constraint(P[f"upperarm_twist_01_{s}"], f"upperarm_{s}", -0.5)
        twist_constraint(P[f"lowerarm_twist_01_{s}"], f"hand_{s}", 0.5)
        twist_constraint(P[f"thigh_twist_01_{s}"], f"thigh_{s}", -0.5)
        half_back(P[f"helper_deltoid_{s}"], f"upperarm_{s}")
        half_back(P[f"helper_elbow_{s}"], f"lowerarm_{s}")
        half_back(P[f"helper_knee_{s}"], f"calf_{s}")
        half_back(P[f"helper_glute_{s}"], f"thigh_{s}")


# ------------------------------------------------------------------ checks
_BODY_CO = None


def body_co():
    global _BODY_CO
    if _BODY_CO is None:
        body = bpy.data.objects["body"]
        _BODY_CO = [body.matrix_world @ v.co for v in body.data.vertices]
    return _BODY_CO


def section_pts(p, bone, r=0.08, dz=0.010):
    """Body vertices in a thin slab through p, perpendicular to the bone (rest pose)."""
    ax = (bone.tail_local - bone.head_local).normalized()
    return [q for q in body_co() if abs((q - p).dot(ax)) < dz and ((q - p) - ax * (q - p).dot(ax)).length < r]


def section_depth(p, bone):
    """Front (-Y) and back (+Y) of the limb section at p."""
    ys = [q.y for q in section_pts(p, bone)]
    return min(ys), max(ys)


def joint_centres(rig, report):
    """Where each joint sits inside the limb section (realism reference section 7)."""
    B = rig.data.bones
    out = {}
    for s in SIDES:
        knee = B[f"calf_{s}"].head_local
        f, b = section_depth(knee, B[f"thigh_{s}"])
        out[f"knee_{s}_depth_from_front"] = round((knee.y - f) / (b - f), 2)   # 0.5 = centre
        out[f"hip_{s}_m"] = [round(x, 3) for x in B[f"thigh_{s}"].head_local]
        elbow = B[f"lowerarm_{s}"].head_local
        pts = section_pts(elbow, B[f"upperarm_{s}"], r=0.07)
        if pts:
            # Elbow axis: through the epicondyles, a little in front of the olecranon (back of the
            # arm) and below the epicondyle line. Reported as depth from the front of the arm.
            ys = [q.y for q in pts]
            out[f"elbow_{s}_depth_from_front"] = round((elbow.y - min(ys)) / (max(ys) - min(ys)), 2)
            out[f"elbow_{s}_section_pts"] = len(pts)
        out[f"elbow_{s}_m"] = [round(x, 3) for x in elbow]
    report["joint_centres"] = out


def contract_check(rig, report):
    names = {b.name for b in rig.data.bones}
    deform = [b.name for b in rig.data.bones if b.use_deform]
    report["bones_total"] = len(names)
    report["bones_deform"] = len(deform)
    report["missing_contract_bones"] = sorted(set(CONTRACT_DEFORM) - names)
    report["extra_deform_bones"] = sorted(set(deform) - set(CONTRACT_DEFORM))
    report["missing_sockets"] = sorted(set(SOCKETS) - names)
    report["root_head"] = [round(x, 4) for x in rig.data.bones["root"].head_local]
    soles = [bpy.data.objects[n] for n in ("boot_sole_l", "boot_sole_r")]
    report["sole_bottom_z"] = round(min((o.matrix_world @ v.co).z for o in soles for v in o.data.vertices), 4)
    tops = [bpy.data.objects[n] for n in ("helmet_shell_low", "body_game")]
    report["top_z_with_helmet"] = round(max((o.matrix_world @ v.co).z for o in tops for v in o.data.vertices), 3)
    report["top_z_head"] = round(max((bpy.data.objects["body_game"].matrix_world @ v.co).z
                                     for v in bpy.data.objects["body_game"].data.vertices), 3)


# ------------------------------------------------------------------ review renders
KIND_COLOURS = {"deform": (0.10, 0.35, 0.95), "twist": (0.10, 0.75, 0.25), "helper": (0.95, 0.55, 0.05),
                "socket": (0.90, 0.10, 0.10)}


def flat_material(name, rgb, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = 0.6
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    return m


def bone_proxies(rig):
    """Octahedral bone shapes (and RGB axes on sockets) for the review renders."""
    col = bpy.data.collections.new("rig_preview")
    bpy.context.scene.collection.children.link(col)
    mats = {k: flat_material(f"_rig_{k}", c) for k, c in KIND_COLOURS.items()}
    axis_mats = [flat_material("_ax_x", (0.9, 0.1, 0.1)), flat_material("_ax_y", (0.1, 0.8, 0.1)),
                 flat_material("_ax_z", (0.1, 0.3, 1.0))]
    objs = []
    for b in rig.data.bones:
        m = rig.matrix_world @ b.matrix_local
        head = m.translation
        x, y, z = m.col[0].xyz, m.col[1].xyz, m.col[2].xyz
        kind = ("socket" if b.name.startswith("socket_") else "twist" if "twist" in b.name
                else "helper" if b.name.startswith("helper_") else "deform")
        bm = bmesh.new()
        if kind == "socket":
            for i, (ax, p1, p2) in enumerate(((x, y, z), (y, z, x), (z, x, y))):
                ln, w = 0.07, 0.004
                base = [head + p1 * w, head + p2 * w, head - p1 * w, head - p2 * w]
                vs = [bm.verts.new(q) for q in base] + [bm.verts.new(head + ax * ln)]
                for k in range(4):
                    f = bm.faces.new((vs[k], vs[(k + 1) % 4], vs[4]))
                    f.material_index = i
        else:
            ln = b.length
            w = max(0.006, min(0.02, ln * 0.12))
            mid = head + y * ln * 0.2
            ring = [bm.verts.new(mid + (x * math.cos(a) + z * math.sin(a)) * w)
                    for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
            h = bm.verts.new(head)
            t = bm.verts.new(head + y * ln)
            for k in range(4):
                bm.faces.new((h, ring[(k + 1) % 4], ring[k]))
                bm.faces.new((t, ring[k], ring[(k + 1) % 4]))
        me = bpy.data.meshes.new(f"_bp_{b.name}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"_bp_{b.name}", me)
        col.objects.link(o)
        if kind == "socket":
            for am in axis_mats:
                o.data.materials.append(am)
        else:
            o.data.materials.append(mats[kind])
        o.show_in_front = True
        objs.append(o)
    return objs


def review_renders(rig, shown):
    ghost = flat_material("_ghost", (0.75, 0.75, 0.75), alpha=0.22)
    saved = {o.name: [s.material for s in o.material_slots] for o in shown}
    for o in shown:
        for s in o.material_slots:
            s.material = ghost
    bone_proxies(rig)
    bpy.context.scene.render.engine = "BLENDER_EEVEE"
    paths = C.render_views(f"{PASS}_skeleton", views=("front", "left", "back"), res=(900, 1080))
    C.contact_sheet(paths, f"{PASS}_skeleton_turnaround")
    paths = C.render_views(f"{PASS}_hand_r", views=("front", "right"), res=(700, 700), frame=(0.92, 1.25),
                           target_x=-0.56)
    C.contact_sheet(paths, f"{PASS}_hand_r")
    paths = C.render_views(f"{PASS}_back", views=("back", "left"), res=(800, 900), frame=(0.95, 1.65))
    C.contact_sheet(paths, f"{PASS}_back_sockets")
    for o in shown:
        for s, mat in zip(o.material_slots, saved[o.name]):
            s.material = mat


# ------------------------------------------------------------------ main
def main():
    C.load_stage("04_uv_bake")
    rig = bpy.data.objects["rig"]
    report = {"stage": "06_rig", "pass": PASS, "floor_lift_m": FLOOR_LIFT}
    lift_to_floor(rig)
    build_skeleton(rig, report)
    add_drivers(rig)
    joint_centres(rig, report)
    contract_check(rig, report)
    C.write_report("06_rig_report", report)
    C.log("bones", report["bones_total"], "deform", report["bones_deform"], "missing",
          report["missing_contract_bones"], report["missing_sockets"], "sole", report["sole_bottom_z"])
    C.save_stage("06_rig")
    shown = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
    review_renders(rig, shown)


if __name__ == "__main__":
    main()
