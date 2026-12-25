"""Stage 06 - the contract deform skeleton of the humanoid template.

    npm run char -- <character> --stage 06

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

Pass 06b: joint limits and a light control rig.
  - Joint limits from the realism reference section 3 ("Geared" column), as Limit Rotation
    constraints (local space) and as IK limits on the arm and leg chains. Each anatomical motion is
    given as a world-space axis in the rest pose and mapped onto the bone's local axes, so the
    limits do not depend on MakeHuman's bone rolls. Limits are relative to the rest pose (the
    A-pose elbow is already 46 degrees bent, so its flexion limit is 135 - 46).
  - Thigh roll aligned so local X is the hip flexion axis (added in stage 08: MakeHuman's 25 deg
    roll leaked hip flexion into the side-bend limit and check).
  - Controls (non-deform, not exported): IK foot controls on the floor with knee poles, IK hand
    controls with elbow poles. Rig properties ik_leg_<s> (default 1) and ik_arm_<s> (default 0)
    blend IK and FK. The spine, neck, head, clavicles and fingers are posed FK on the deform bones.
    Animation is baked onto the deform bones in stage 08; stage 09 drops ctrl_* and mch_* bones.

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
from mathutils import Matrix, Quaternion, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import common as C  # noqa: E402

PASS = "06b"
FLOOR_LIFT = 0.020           # boot sole bottom was at z = -0.020 (stage 03)
GRIP_ANGLE_DEG = 18.0        # pistol-grip rake of the standard loadout weapons (asset contract §3)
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
HIP_Z = 0.995          # femoral-head centre: about level with the greater trochanter tip
                       # (0.530 x 1.83 m = 0.970 barefoot, + 2 cm boot lift) and 8-9 cm medial to it
KNEE_DEPTH = 0.60      # flexion axis through the femoral condyles: 60 % of knee depth from the front

SOCKETS = ["socket_hand_r", "socket_hand_l", "socket_back", "socket_back_heavy", "socket_holster_r",
           "socket_grenade_l", "socket_grenade_r", "socket_tool", "socket_head"]


# ------------------------------------------------------------------ floor
def lift_to_floor(rig):
    """Move every mesh and the skeleton up FLOOR_LIFT; the rig object ends at the origin."""
    d = Vector((0, 0, FLOOR_LIFT))
    bpy.context.scene["floor_lift"] = FLOOR_LIFT      # the face paint of stage 05 follows (skin_layout.face_frame)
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
        # Roll the thigh so its local X is the flexion axis (MakeHuman's roll is 25 deg off, which
        # mixed hip flexion into the side-bend limit once the hip bends; found in stage 08).
        th.align_roll(Vector((0, 1, 0)))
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
        # Knee helper at the joint centre, child of the thigh, turning half as far as the shin: what
        # sits on it (kneecap skin, the knee pad) stays on the front of the knee through the bend.
        h = cal.head.copy()
        add_bone(E, f"helper_knee_{s}", h, h + cd * 0.06, f"thigh_{s}", roll_like=f"calf_{s}")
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
        # The handle (pinky -> index) rakes forward at the top by the grip angle, so the weapon's
        # up and bore axes are the hand axes turned by it about the palm normal. A weapon whose
        # grip node is at its origin with identity rotation then attaches with no offset
        # (asset contract section 4). Phase B, 2026-12-21.
        fp = (f - f.project(a)).normalized()
        g = math.radians(GRIP_ANGLE_DEG)
        up_w = a * math.cos(g) - fp * math.sin(g)
        fwd_w = fp * math.cos(g) + a * math.sin(g)
        frames[f"socket_hand_{s}"] = (origin, up_w, fwd_w, f"hand_{s}")
    if not C.IS_REFERENCE:
        # The class clips were made for the reference character's sockets: use exactly those.
        for name in SOCKETS:
            f = C.BODY["sockets"][name]
            socket(E, name, Vector(f["origin_m"]), Vector(f["up"]), Vector(f["forward"]), f["parent"])
        return socket_report(rig, report)
    hs = gear["holster"]["socket_holster_r"]
    # 12 mm out from the leg: the pistol's grip cleared the hip and pocket by too little once the
    # holster platform was pressed onto the thigh (10_pairing, 2026-12-22).
    hn = Vector(hs["forward"]).cross(Vector(hs["up"])).normalized()
    hn = -hn if hn.x > 0 else hn
    frames["socket_holster_r"] = (Vector(hs["origin_m"]) + lift + hn * 0.012, Vector(hs["up"]), Vector(hs["forward"]),
                                  "thigh_r")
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
    # Back stow, chosen by a reach search (08b probe, 2026-12-22): the right hand must close on
    # each grip behind the back inside the joint limits, elbow out to the side.
    # Carbine: muzzle down toward the left hip, stock up over the right shoulder blade, lying on
    # its left side (grip and magazine toward the right hip), grip 14 cm right of the spine.
    fc = Vector((0.26, 0, -0.966)).normalized()
    up_c = Matrix.Rotation(math.radians(90), 3, fc) @ Vector((0, 1, 0))
    frames["socket_back"] = (Vector((-0.14, plate_y + 0.035, 1.10 + FLOOR_LIFT)), up_c, fc, "spine_03")
    # Launcher: tube top over the left shoulder, outer layer, lying flat (its sight faces the back).
    # 08b review pass 2-3, chosen by a placement search (08b PROBE2): placed by the tube centre T,
    # 4.5 cm right of the spine, 30 deg from vertical, tail beside the head over the left shoulder,
    # muzzle down over the right hip (about 0.90 m). The right hand takes the tube itself just
    # above the muzzle, behind the hip at the height of the hanging wrist (template 1.5.0; probe: no
    # reach error, wrist inside its limits), and swings it forward under the arm. The handle lies nearly
    # flat toward the right shoulder blade. Weapon space: the tube centre is 0.15 up
    # and 0.10 back from the grip.
    fl = Vector((-0.50, 0, -0.866)).normalized()
    beta = math.radians(20)                           # handle direction: 90 = straight back, 0 = flat, toward the right shoulder
    up_l = -(Vector((-0.866, 0, 0.50)).normalized() * math.cos(beta) + Vector((0, 1, 0)) * math.sin(beta))
    T = Vector((-0.045, plate_y + 0.035 + 0.030 + 0.058, 1.335 + FLOOR_LIFT))   # the sight, on the inner side, clears the carbine
    frames["socket_back_heavy"] = (T - up_l * 0.15 + fl * 0.10, up_l, fl, "spine_03")
    # Grenades clip onto the cummerbund side (user 2026-12-21: no side pouches). The socket is the
    # grenade centre, 3.2 cm out from the webbing; it rides with the carrier (rigid on spine_03).
    cb = bpy.data.objects["cummerbund_low"]
    cb_tree = obj_tree(["cummerbund_low"])
    cz = sum((cb.matrix_world @ Vector(c)).z for c in cb.bound_box) / 8
    for s, sx in (("l", 1), ("r", -1)):
        hit, _, _, _ = cb_tree.ray_cast(Vector((sx * 0.6, -0.025, cz)), Vector((-sx, 0, 0)), 1.0)
        # Oriented for the hand that takes it: fingers forward and in, wrapping it against the body
        # (08b orientation search: reach 0.7 mm, inside the joint limits).
        gf = Vector((-sx * 0.71, -0.71, 0.0)).normalized()
        gu = Vector((sx * 0.5, -0.5, 0.71)).normalized()
        frames[f"socket_grenade_{s}"] = (hit + Vector((sx * 0.032, 0, 0)), gu, gf, "spine_03")
    n = Vector((math.sin(math.radians(140)), -math.cos(math.radians(140)), 0))
    belt_tree = obj_tree(["belt_low"])
    bz = sum((bpy.data.objects["belt_low"].matrix_world @ Vector(c)).z for c in bpy.data.objects["belt_low"].bound_box) / 8
    hit, _, _, _ = belt_tree.ray_cast(Vector((0, 0, bz)) + n * 0.6, -n, 1.0)
    frames["socket_tool"] = (hit + n * 0.010, n, Vector((0, 0, -1)), "pelvis")

    for name in SOCKETS:
        origin, up, fwd, parent = frames[name]
        socket(E, name, origin, up, fwd, parent)
    return socket_report(rig, report)


def socket_report(rig, report):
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


def half_follow(pb, src):
    """Turn half as far as src (same parent and rest orientation, so local rotations match)."""
    c = pb.constraints.new("COPY_ROTATION")
    c.name = "half_follow"
    c.target = pb.id_data
    c.subtarget = src
    c.owner_space = c.target_space = "LOCAL"
    c.mix_mode = "REPLACE"
    c.influence = 0.5


def add_drivers(rig):
    P = rig.pose.bones
    for s in SIDES:
        twist_constraint(P[f"upperarm_twist_01_{s}"], f"upperarm_{s}", -0.5)
        twist_constraint(P[f"lowerarm_twist_01_{s}"], f"hand_{s}", 0.5)
        twist_constraint(P[f"thigh_twist_01_{s}"], f"thigh_{s}", -0.5)
        half_back(P[f"helper_deltoid_{s}"], f"upperarm_{s}")
        half_back(P[f"helper_elbow_{s}"], f"lowerarm_{s}")
        half_follow(P[f"helper_knee_{s}"], f"calf_{s}")
        half_back(P[f"helper_glute_{s}"], f"thigh_{s}")


# ------------------------------------------------------------------ checks
_BODY_CO = None


def body_co():
    global _BODY_CO
    if _BODY_CO is None:
        # Evaluated: the raw vertices miss the MakeHuman shape keys (muscle, hip, arm length).
        body = bpy.data.objects["body"].evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = body.to_mesh()
        _BODY_CO = [body.matrix_world @ v.co for v in me.vertices]
        body.to_mesh_clear()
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
    tops = [bpy.data.objects[n] for n in ("helmet_shell_low", "rag_hood_low", "body_game") if n in bpy.data.objects]
    report["top_z_with_helmet"] = round(max((o.matrix_world @ v.co).z for o in tops for v in o.data.vertices), 3)
    report["top_z_head"] = round(max((bpy.data.objects["body_game"].matrix_world @ v.co).z
                                     for v in bpy.data.objects["body_game"].data.vertices), 3)



# ------------------------------------------------------------------ joint limits (pass 06b)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def bdir(rig, name):
    b = rig.data.bones[name]
    return (b.tail_local - b.head_local).normalized()


def orth(a, d):
    return (a - d * a.dot(d)).normalized()


def limit_specs(rig, gear, report):
    """Anatomical motions per bone: (world axis whose positive rotation is the named motion in the
    rest pose, positive range, negative range) in degrees; or ("local", k, pos, neg). Axes left out
    are locked. Values: realism reference section 3, "Geared" column; spine and neck split over
    their bones (thorax near-rigid under the carrier, so most bend is lumbar)."""
    B = rig.data.bones
    S = {
        # Lumbar takes most of it; the thorax under the plate carrier stays near-rigid.
        "spine_01": [(X, 55, 30), (Y, 15, 15), ("twist", 12, 12)],
        "spine_02": [(X, 15, 10), (Y, 6, 6), ("twist", 5, 5)],
        "spine_03": [(X, 8, 5), (Y, 4, 4), ("twist", 3, 3)],
        "neck_01": [(X, 20, 15), (Y, 15, 15), ("twist", 30, 30)],
        "head": [(X, 20, 15), (Y, 15, 15), ("twist", 30, 30)],
    }
    rest = {}
    for s, sx in (("l", 1), ("r", -1)):
        d = lambda n: bdir(rig, f"{n}_{s}")  # noqa: E731
        palm = -Vector(gear[f"hand_back_{s}"]).normalized()
        radial = (B[f"index_01_{s}"].head_local - B[f"pinky_01_{s}"].head_local).normalized()
        du, dl, dt, dc = d("upperarm"), d("lowerarm"), d("thigh"), d("calf")
        elbow_rest = math.degrees(du.angle(dl))
        elbow_axis = du.cross(dl).normalized()
        knee_rest = math.degrees(math.atan2(dt.cross(dc).dot(X), dt.dot(dc)))
        abd_rest = math.degrees(math.atan2(abs(du.x), -du.z))
        rest[s] = {"elbow_flex": round(elbow_rest, 1), "knee_flex": round(knee_rest, 1),
                   "shoulder_abd": round(abd_rest, 1)}
        S[f"clavicle_{s}"] = [(-sx * Y, 30, 10), (-sx * Z, 15, 15), ("twist", 5, 5)]
        S[f"upperarm_{s}"] = [(orth(du.cross(-Y), du), 170, 50), (-sx * Y, 160 - abd_rest, abd_rest + 20),
                              ("twist", 90, 90)]
        S[f"lowerarm_{s}"] = [(elbow_axis, 135 - elbow_rest, elbow_rest), ("twist", 0, 0)]
        dh = d("hand")
        S[f"hand_{s}"] = [(orth(dh.cross(palm), dh), 60, 60), (orth(dh.cross(radial), dh), 20, 30), ("twist", 80, 80)]
        S[f"thigh_{s}"] = [(-X, 110, 17), (-sx * Y, 33, 14), (sx * dt, 42, 44)]
        S[f"calf_{s}"] = [(X, 130 - knee_rest, max(knee_rest, 0)), ("twist", 5, 5)]
        S[f"foot_{s}"] = [(-X, 15, 35), (sx * Y, 20, 10), (Z, 10, 10)]
        S[f"ball_{s}"] = [(-X, 60, 30)]
        for f in ("index", "middle", "ring", "pinky"):
            df = d(f"{f}_01")
            fl = orth(df.cross(palm), df)
            S[f"{f}_01_{s}"] = [(fl, 90, 20), (orth(df.cross(radial), df), 15, 15)]
            S[f"{f}_02_{s}"] = [(orth(d(f"{f}_02").cross(palm), d(f"{f}_02")), 100, 0)]
            S[f"{f}_03_{s}"] = [(orth(d(f"{f}_03").cross(palm), d(f"{f}_03")), 80, 5)]
        S[f"thumb_01_{s}"] = [("local", 0, 40, 40), ("local", 1, 20, 20), ("local", 2, 40, 40)]
        for i, (fp, fn) in ((2, (60, 10)), (3, (80, 10))):
            dtb = d(f"thumb_0{i}")
            S[f"thumb_0{i}_{s}"] = [(orth(dtb.cross(palm), dtb), fp, fn), ("twist", 0, 0),
                                    (orth(dtb.cross(dtb.cross(palm)), dtb), 20, 20)]
    report["rest_pose_angles_deg"] = rest
    return S


def map_motions(rig, name, motions):
    """Map world-axis motions onto local axes. Returns [(min, max)] per local axis (radians),
    the motion axis per local axis (local vector, sign) and the weakest alignment."""
    R = rig.data.bones[name].matrix_local.to_3x3()
    lims = [None, None, None]
    axes = [None, None, None]
    vecs = []
    for m in motions:
        if m[0] == "local":
            _, k, pos, neg = m
            lims[k] = (-math.radians(neg), math.radians(pos))
            axes[k] = 1.0
        elif m[0] == "twist":
            vecs.append((Vector((0, 1, 0)), m[1], m[2]))
        else:
            vecs.append(((R.transposed() @ m[0]).normalized(), m[1], m[2]))
    free = [k for k in range(3) if lims[k] is None]
    best, best_score = None, -1
    import itertools
    for perm in itertools.permutations(free, len(vecs)):
        score = sum(abs(v[0][k]) for v, k in zip(vecs, perm))
        if score > best_score:
            best, best_score = perm, score
    weakest = 1.0
    for (v, pos, neg), k in zip(vecs, best or ()):
        sign = 1 if v[k] >= 0 else -1
        weakest = min(weakest, abs(v[k]))
        lo, hi = -math.radians(neg), math.radians(pos)
        lims[k] = (lo, hi) if sign > 0 else (-hi, -lo)
        axes[k] = round(abs(v[k]), 2)
    lims = [lm or (0.0, 0.0) for lm in lims]
    return lims, weakest


# Blender's IK honours limits reliably only on hinges, so the knee and elbow carry IK limits; the
# hip and shoulder are limited for FK by Limit Rotation, and stage 08 checks baked clips against
# the same table (limits_local_xyz_deg + limit_euler_order in the report).
IK_HINGES = {f"{b}_{s}" for b in ("lowerarm", "calf") for s in SIDES}


def euler_order(lims):
    """Joint-coordinate order as in clinical (ISB) joint angles: main bend about the parent's axis,
    then the side bend about a floating axis, then twist about the bone (local Y). In Blender's
    euler notation that is twist first, the smaller-range axis in the middle (it never nears 90
    degrees, so no gimbal lock) and the larger-range bend last."""
    a, b = sorted((0, 2), key=lambda k: lims[k][1] - lims[k][0])
    return "Y" + "XYZ"[a] + "XYZ"[b]


def add_limits(rig, gear, report):
    specs = limit_specs(rig, gear, report)
    out, weak, orders = {}, [], {}
    for name, motions in specs.items():
        lims, weakest = map_motions(rig, name, motions)
        pb = rig.pose.bones[name]
        c = pb.constraints.new("LIMIT_ROTATION")
        c.name = "rom"
        c.owner_space = "LOCAL"
        c.use_limit_x = c.use_limit_y = c.use_limit_z = True
        c.euler_order = orders[name] = euler_order(lims)
        (c.min_x, c.max_x), (c.min_y, c.max_y), (c.min_z, c.max_z) = lims
        if name in IK_HINGES:
            for k, ax in enumerate("xyz"):
                lo, hi = lims[k]
                if lo == hi == 0:
                    setattr(pb, f"lock_ik_{ax}", True)
                else:
                    setattr(pb, f"use_ik_limit_{ax}", True)
                    setattr(pb, f"ik_min_{ax}", lo)
                    setattr(pb, f"ik_max_{ax}", hi)
        out[name] = [[round(math.degrees(lo)), round(math.degrees(hi))] for lo, hi in lims]
        if weakest < 0.8:
            weak.append([name, round(weakest, 2)])
    report["limits_local_xyz_deg"] = out
    report["limit_euler_order"] = orders
    report["limit_axis_alignment_below_0.8"] = weak
    return specs


# ------------------------------------------------------------------ control rig (pass 06b)
def widget(name, kind, size):
    o = bpy.data.objects.get(name)
    if o:
        return o
    bm = bmesh.new()
    if kind == "circle":
        vs = [bm.verts.new((math.cos(a) * size, 0, math.sin(a) * size)) for a in
              [i * math.tau / 24 for i in range(24)]]
    else:  # square foot plate in the bone's XY plane
        vs = [bm.verts.new(p) for p in ((-size * 0.5, -0.05, 0), (size * 0.5, -0.05, 0),
                                        (size * 0.5, 1.0 * size * 2.2, 0), (-size * 0.5, size * 2.2, 0))]
    for i in range(len(vs)):
        bm.edges.new((vs[i], vs[(i + 1) % len(vs)]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col = bpy.data.collections.get("widgets") or bpy.data.collections.new("widgets")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    col.objects.link(o)
    col.hide_render = col.hide_viewport = True
    return o


def signed_angle(v1, v2, n):
    a = v1.angle(v2)
    return -a if v1.cross(v2).dot(n) < 0 else a


def add_controls(rig, report):
    set_mode(rig, "EDIT")
    E = rig.data.edit_bones
    for s in SIDES:
        foot, hand = E[f"foot_{s}"], E[f"hand_{s}"]
        ankle = foot.head.copy()
        g = Vector((ankle.x, ankle.y, 0.0))
        c = add_bone(E, f"ctrl_foot_ik_{s}", g, g + Vector((0, -0.18, 0)), "root", roll_to=Z, deform=False)
        add_bone(E, f"mch_foot_{s}", foot.head.copy(), foot.tail.copy(), c.name, roll_like=f"foot_{s}", deform=False)
        k = E[f"calf_{s}"].head + Vector((0, -0.50, 0))
        add_bone(E, f"ctrl_knee_pole_{s}", k, k + Vector((0, -0.06, 0)), c.name, roll_to=Z, deform=False)
        add_bone(E, f"ctrl_hand_ik_{s}", hand.head.copy(), hand.tail.copy(), "root", roll_like=f"hand_{s}",
                 deform=False)
        e = E[f"lowerarm_{s}"].head + Vector((0, 0.40, 0))
        add_bone(E, f"ctrl_elbow_pole_{s}", e, e + Vector((0, 0.06, 0)), "root", roll_to=Z, deform=False)
    set_mode(rig, "OBJECT")

    arm = rig.data
    cols = {n: (arm.collections.get(n) or arm.collections.new(n)) for n in ("Deform", "Sockets", "Controls", "Mechanism")}
    for b in arm.bones:
        n = ("Controls" if b.name.startswith("ctrl_") else "Mechanism" if b.name.startswith("mch_")
             else "Sockets" if b.name.startswith("socket_") else "Deform")
        cols[n].assign(b)
    cols["Mechanism"].is_visible = False

    P = rig.pose.bones
    for s in SIDES:
        P[f"ctrl_foot_ik_{s}"].custom_shape = widget("WGT_foot", "plate", 0.10)
        P[f"ctrl_hand_ik_{s}"].custom_shape = widget("WGT_circle", "circle", 0.6)
        for n in (f"ctrl_knee_pole_{s}", f"ctrl_elbow_pole_{s}"):
            P[n].custom_shape = widget("WGT_ball", "circle", 0.4)
        rig[f"ik_leg_{s}"] = 1.0
        rig[f"ik_arm_{s}"] = 0.0
        for chain, end, target, pole, prop, rot_src in (
                ("leg", f"calf_{s}", f"mch_foot_{s}", f"ctrl_knee_pole_{s}", f"ik_leg_{s}", f"mch_foot_{s}"),
                ("arm", f"lowerarm_{s}", f"ctrl_hand_ik_{s}", f"ctrl_elbow_pole_{s}", f"ik_arm_{s}",
                 f"ctrl_hand_ik_{s}")):
            ik = P[end].constraints.new("IK")
            ik.name = "ik"
            ik.target, ik.subtarget = rig, target
            ik.pole_target, ik.pole_subtarget = rig, pole
            ik.chain_count = 2
            ik.use_tail = True
            base = rig.data.bones[end].parent
            endb = rig.data.bones[end]
            pole_pos = rig.data.bones[pole].head_local
            n = (endb.tail_local - base.head_local).cross(pole_pos - base.head_local)
            proj = n.cross(base.tail_local - base.head_local)
            ik.pole_angle = signed_angle(base.matrix_local.col[0].xyz, proj, base.tail_local - base.head_local)
            tip = P[f"foot_{s}"] if chain == "leg" else P[f"hand_{s}"]
            cr = tip.constraints.new("COPY_ROTATION")
            cr.name = "ik_rot"
            cr.target, cr.subtarget = rig, rot_src
            for con in (ik, cr):
                fc = con.driver_add("influence")
                fc.driver.type = "AVERAGE"
                v = fc.driver.variables.new()
                v.targets[0].id = rig
                v.targets[0].data_path = f'["{prop}"]'
            # Limits stay last on the tip so IK-driven feet and hands keep their range.
            stack = tip.constraints
            stack.move(stack.find("ik_rot"), 0)
    report["controls"] = sorted(b.name for b in arm.bones if b.name.startswith(("ctrl_", "mch_")))


def deform_snapshot(rig):
    return {b.name: rig.pose.bones[b.name].matrix.copy() for b in rig.data.bones if b.use_deform}


def compare(a, b):
    dt = max((a[n].translation - b[n].translation).length for n in a)
    dr = max(min(x, 360 - x) for x in
             (math.degrees(a[n].to_quaternion().rotation_difference(b[n].to_quaternion()).angle) for n in a))
    return round(dt * 1000, 3), round(dr, 3)


def ik_rest_test(rig, report):
    """With every IK switched on and the controls untouched, no deform bone may move."""
    bpy.context.view_layer.update()
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones if b.use_deform}
    out = {}
    for s in SIDES:
        rig[f"ik_arm_{s}"] = 1.0
        rig[f"ik_leg_{s}"] = 1.0
    rig.update_tag()
    bpy.context.view_layer.update()
    # Pole angle: the analytic value is only a start. Search for the angle that keeps the chain
    # exactly at rest (whole degrees, then tenths): the near-straight rest knee makes the bend plane
    # ill-defined, so the formula can be tens of degrees off.
    for s in SIDES:
        for end in (f"calf_{s}", f"lowerarm_{s}"):
            ik = rig.pose.bones[end].constraints["ik"]
            base = rig.pose.bones[end].parent.name
            sub = {base: rest[base], end: rest[end]}

            def err(a):
                ik.pole_angle = a
                rig.update_tag()
                bpy.context.view_layer.update()
                e = compare(sub, {base: rig.pose.bones[base].matrix, end: rig.pose.bones[end].matrix})
                return e[1], e
            best = min((err(math.radians(d))[0], math.radians(d)) for d in range(-180, 180))[1]
            best = min((err(best + math.radians(d / 10))[0], best + math.radians(d / 10)) for d in range(-10, 11))[1]
            _, e = err(best)
            out[end] = {"pole_angle_deg": round(math.degrees(best), 1), "rest_err_mm_deg": e}
    rig.update_tag()
    bpy.context.view_layer.update()
    out["all_ik_on_max_mm_deg"] = compare(rest, deform_snapshot(rig))
    for s in SIDES:
        rig[f"ik_arm_{s}"] = 0.0
    rig.update_tag()
    bpy.context.view_layer.update()
    out["default_max_mm_deg"] = compare(rest, deform_snapshot(rig))
    report["ik_rest_test"] = out


def bind_face_proxies(rig, report):
    """MakeHuman's eyes, eyebrows and eyelashes came parented to the body object with no weights,
    so they did not follow the skeleton. Bind them rigidly to `head` (no eye bones in v0.1)."""
    for n in ("eyes", "eyebrows", "eyelashes"):
        o = bpy.data.objects[n]
        mw = o.matrix_world.copy()
        o.parent = rig
        o.parent_type = "OBJECT"
        o.matrix_world = mw
        g = o.vertex_groups.get("head") or o.vertex_groups.new(name="head")
        g.add(range(len(o.data.vertices)), 1.0, "REPLACE")
        m = o.modifiers.get("Armature") or o.modifiers.new("Armature", "ARMATURE")
        m.object = rig
    report["face_proxies_bound_to_head"] = ["eyes", "eyebrows", "eyelashes"]


def follow_test(rig, report):
    """Every rendered mesh must move with the skeleton: lift root 0.3 m and compare."""
    shown = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and not o.name.startswith("WGT_")
             and o.visible_get()]

    def centres():
        dg = bpy.context.evaluated_depsgraph_get()
        out = {}
        for o in shown:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            out[o.name] = sum((e.matrix_world @ v.co for v in me.vertices), Vector()) / max(len(me.vertices), 1)
            e.to_mesh_clear()
        return out
    a = centres()
    move_to(rig, "root", pos=Vector((0, 0, 0.3)))
    b = centres()
    report["meshes_not_following_rig"] = sorted(n for n in a if abs((b[n] - a[n]).z - 0.3) > 0.005)
    reset_pose(rig)


# ------------------------------------------------------------------ test poses (pass 06b)
def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    for s in SIDES:
        rig[f"ik_leg_{s}"] = 1.0
        rig[f"ik_arm_{s}"] = 0.0
    rig.update_tag()
    bpy.context.view_layer.update()


def rotate(rig, name, world_axis, deg):
    """Rotate a bone about a rest-pose world axis (in its own rest frame)."""
    R = rig.data.bones[name].matrix_local.to_3x3()
    q = Quaternion((R.transposed() @ world_axis).normalized(), math.radians(deg))
    pb = rig.pose.bones[name]
    pb.rotation_quaternion = q @ pb.rotation_quaternion


def move_to(rig, name, pos=None, rot=None):
    """Set a control's armature-space position and/or extra world rotation."""
    pb = rig.pose.bones[name]
    bpy.context.view_layer.update()
    m = pb.matrix.copy()
    loc = pos if pos is not None else m.translation
    r = m.to_quaternion()
    if rot is not None:
        r = rot @ r
    pb.matrix = Matrix.Translation(loc) @ r.to_matrix().to_4x4()
    bpy.context.view_layer.update()


def local_angles(rig, name, order="XYZ", lims=None):
    """The bone's rotation relative to its parent, compared with rest, as local XYZ euler (deg).
    Every rotation has two euler triples (first and last angle +180, middle 180 - middle); with
    lims ((lo, hi) x3) the one nearer the limits is returned, so an arm raised overhead is not
    reported as a wrap-around overshoot."""
    b, pb = rig.data.bones[name], rig.pose.bones[name]
    rest_rel = b.parent.matrix_local.inverted() @ b.matrix_local
    pose_rel = pb.parent.matrix.inverted() @ pb.matrix
    d = (rest_rel.inverted() @ pose_rel).to_quaternion().to_euler(order)
    a = [math.degrees(v) for v in (d.x, d.y, d.z)]
    if lims is not None:
        mid = "XYZ".index(order[1])
        wrap = lambda v: (v + 180.0) % 360.0 - 180.0                                          # noqa: E731
        alt = [wrap(180.0 - v) if k == mid else wrap(v + 180.0) for k, v in enumerate(a)]
        over = lambda t: max(max(lims[k][0] - t[k], t[k] - lims[k][1]) for k in range(3))     # noqa: E731
        if over(alt) < over(a):
            a = alt
    return [round(v, 1) for v in a]


def pose_squat(rig):
    """Geared crouch, feet flat: the boot (15 deg dorsiflexion) limits depth, as in life."""
    P = rig.pose.bones
    move_to(rig, "pelvis", pos=P["pelvis"].matrix.translation + Vector((0, 0.17, -0.11)),
            rot=Quaternion(X, math.radians(22)))
    rotate(rig, "spine_01", X, 12)
    rotate(rig, "spine_02", X, 4)
    rotate(rig, "neck_01", X, -15)
    rotate(rig, "head", X, -10)
    for s, sx in (("l", 1), ("r", -1)):
        move_to(rig, f"ctrl_knee_pole_{s}", pos=P[f"ctrl_knee_pole_{s}"].matrix.translation + Vector((sx * 0.07, 0, 0)))
        rotate(rig, f"upperarm_{s}", orth(bdir(rig, f"upperarm_{s}").cross(-Y), bdir(rig, f"upperarm_{s}")), 45)
        rotate(rig, f"lowerarm_{s}", bdir(rig, f"upperarm_{s}").cross(bdir(rig, f"lowerarm_{s}")).normalized(), 40)


def pose_aim(rig):
    """Carbine at the ready, driven through the hand sockets: each socket is put on a carbine frame
    (forward -Y, up +Z) at the grip and the handguard, and the hand IK control follows from the
    socket's fixed offset to the hand. This also checks the hand socket frames."""
    rotate(rig, "spine_01", Z, -8)
    rotate(rig, "spine_02", Z, -6)
    rotate(rig, "spine_03", X, 4)
    rotate(rig, "head", X, 8)
    for s, sx in (("l", 1), ("r", -1)):           # shoulder blades slide forward as the arms reach
        rotate(rig, f"clavicle_{s}", -sx * Z, 12)
    rig["ik_arm_l"] = rig["ik_arm_r"] = 1.0
    B = rig.data.bones
    frame = Matrix((X, Z, -Y)).transposed().to_4x4()          # columns: item left, up, forward
    for s, pos in (("r", Vector((-0.13, -0.32, 1.34))), ("l", Vector((-0.10, -0.52, 1.38)))):
        sock = Matrix.Translation(pos) @ frame
        hand = sock @ B[f"socket_hand_{s}"].matrix_local.inverted() @ B[f"hand_{s}"].matrix_local
        rig.pose.bones[f"ctrl_hand_ik_{s}"].matrix = hand
        bpy.context.view_layer.update()
    # Elbow poles: search the plane each elbow bends in for the most neutral wrist (a carbine
    # hold sits near neutral; the 60 degree glove limit is not a working range).
    P = rig.pose.bones
    for s, sx in (("r", -1), ("l", 1)):
        best = None
        for px in (-0.2, 0.0, 0.2, 0.4, 0.6):
            for py in (-0.3, -0.1, 0.1, 0.3):
                for pz in (0.5, 0.8, 1.1, 1.4):
                    pos = Vector((sx * px, py, pz))
                    move_to(rig, f"ctrl_elbow_pole_{s}", pos=pos)
                    w = max(abs(a) for a in local_angles(rig, f"hand_{s}", "YXZ"))
                    err = math.degrees(P[f"socket_hand_{s}"].matrix.to_quaternion().rotation_difference(
                        frame.to_quaternion()).angle)
                    score = w + 10 * err
                    if best is None or score < best[0]:
                        best = (score, pos)
        move_to(rig, f"ctrl_elbow_pole_{s}", pos=best[1])


def pose_limits(rig):
    """Command every limit past its end: the constraints must clamp each to its range."""
    rig["ik_leg_l"] = rig["ik_leg_r"] = 0.0
    rotate(rig, "neck_01", Z, 90)
    rotate(rig, "head", Z, 90)
    rotate(rig, "calf_l", X, -30)                        # knee hyperextension
    rotate(rig, "calf_r", X, 170)                        # knee past full flexion
    du, dl = bdir(rig, "upperarm_r"), bdir(rig, "lowerarm_r")
    rotate(rig, "lowerarm_r", du.cross(dl).normalized(), -70)   # elbow hyperextension
    rotate(rig, "spine_03", X, 60)
    rotate(rig, "thigh_l", -X, 150)                      # hip flexion past 110
    rotate(rig, "foot_r", -X, 60)                        # dorsiflexion past 15


POSE_CHECKS = {
    "squat": ["thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r", "spine_01"],
    "aim": ["upperarm_r", "lowerarm_r", "hand_r", "upperarm_l", "lowerarm_l", "hand_l"],
    "limits": ["neck_01", "head", "calf_l", "calf_r", "lowerarm_r", "spine_03", "thigh_l", "foot_r"],
}


def measure_pose(rig, name, report, limits):
    bpy.context.view_layer.update()
    P = rig.pose.bones
    orders = report["limit_euler_order"]
    out = {"local_xyz_deg": {b: local_angles(rig, b, orders[b]) for b in POSE_CHECKS[name]}}
    inside = True
    for b in POSE_CHECKS[name]:
        for k, a in enumerate(out["local_xyz_deg"][b]):
            lo, hi = limits[b][k]
            if a < lo - 1.5 or a > hi + 1.5:
                inside = False
                out.setdefault("outside", []).append([b, "xyz"[k], a, [lo, hi]])
    out["all_within_limits"] = inside
    out["limit_check_tolerance_deg"] = 1.5
    if name == "squat":
        out["foot_drift_mm"] = {s: round((P[f"foot_{s}"].matrix.translation -
                                          rig.data.bones[f"foot_{s}"].head_local).length * 1000, 1) for s in SIDES}
        dt = P["thigh_l"].matrix.col[1].xyz
        dc = P["calf_l"].matrix.col[1].xyz
        out["knee_flex_l_deg"] = round(math.degrees(dt.angle(dc)), 1)
        # Sole flat? Angle between the foot and its IK mechanism bone (the floor-aligned target).
        out["sole_tilt_deg"] = {s: round(math.degrees(P[f"foot_{s}"].matrix.to_quaternion().rotation_difference(
            P[f"mch_foot_{s}"].matrix.to_quaternion()).angle), 1) for s in SIDES}
        # Independent check: the foot against its rest (flat on the floor) in world space.
        out["sole_tilt_world_deg"] = {s: round(math.degrees(P[f"foot_{s}"].matrix.to_quaternion().rotation_difference(
            rig.data.bones[f"foot_{s}"].matrix_local.to_quaternion()).angle), 1) for s in SIDES}
        # Knee tracking (front view): knee x against the hip-ankle line; > 0 = outside (no valgus).
        out["knee_outside_hip_ankle_line_mm"] = {}
        for s, sx in (("l", 1), ("r", -1)):
            h, k, a_ = P[f"thigh_{s}"].head, P[f"calf_{s}"].head, P[f"calf_{s}"].tail
            t = (k.z - h.z) / (a_.z - h.z)
            out["knee_outside_hip_ankle_line_mm"][s] = round(sx * (k.x - (h.x + t * (a_.x - h.x))) * 1000, 1)
    if name == "aim":
        out["hand_reach_err_mm"] = {s: round((P[f"hand_{s}"].matrix.translation -
                                              P[f"ctrl_hand_ik_{s}"].matrix.translation).length * 1000, 1)
                                    for s in SIDES}
        # How far the wrist limits kept each socket from the carbine frame.
        out["socket_frame_err_deg"] = {s: round(math.degrees(P[f"socket_hand_{s}"].matrix.to_quaternion()
                                                             .rotation_difference(Matrix((X, Z, -Y)).transposed()
                                                                                  .to_quaternion()).angle), 1)
                                       for s in SIDES}
    report.setdefault("poses", {})[name] = out


# ------------------------------------------------------------------ review renders
KIND_COLOURS = {"deform": (0.10, 0.35, 0.95), "twist": (0.10, 0.75, 0.25), "helper": (0.95, 0.55, 0.05),
                "socket": (0.90, 0.10, 0.10), "control": (0.65, 0.15, 0.85)}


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
        if b.name.startswith("mch_"):
            continue
        m = rig.matrix_world @ rig.pose.bones[b.name].matrix
        head = m.translation
        x, y, z = m.col[0].xyz, m.col[1].xyz, m.col[2].xyz
        kind = ("socket" if b.name.startswith("socket_") else "twist" if "twist" in b.name
                else "helper" if b.name.startswith("helper_") else "control" if b.name.startswith("ctrl_")
                else "deform")
        bm = bmesh.new()
        if kind == "socket":
            for i, (ax, p1, p2) in enumerate(((x, y, z), (y, z, x), (z, x, y))):
                ln, w = 0.10, 0.006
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


def review_pose(rig, shown, name):
    """Ghosted mesh (deformed by the current weights; final weights are stage 07) with the posed
    skeleton and controls."""
    ghost = bpy.data.materials.get("_ghost") or flat_material("_ghost", (0.75, 0.75, 0.75), alpha=0.22)
    saved = {o.name: [s.material for s in o.material_slots] for o in shown}
    for o in shown:
        for s in o.material_slots:
            s.material = ghost
    bpy.context.view_layer.update()
    proxies = bone_proxies(rig)
    views = ("front", "left", "back") if name == "rest" else ("front", "left", "three_quarter_r")
    paths = C.render_views(f"{PASS}_{name}", views=views, res=(900, 1080))
    C.contact_sheet(paths, f"{PASS}_{name}")
    for p in paths:
        p.unlink()
    col = bpy.data.collections["rig_preview"]
    for o in proxies:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    bpy.data.collections.remove(col)
    for o in shown:
        for s, mat in zip(o.material_slots, saved[o.name]):
            s.material = mat


# ------------------------------------------------------------------ main
def main():
    C.load_stage("04_uv_bake")
    rig = bpy.data.objects["rig"]
    gear = json.loads((C.RENDERS / "03_gear_report.json").read_text())
    report = {"stage": "06_rig", "pass": PASS, "floor_lift_m": FLOOR_LIFT}
    lift_to_floor(rig)
    build_skeleton(rig, report)
    add_drivers(rig)
    bind_face_proxies(rig, report)
    joint_centres(rig, report)
    add_limits(rig, gear, report)
    add_controls(rig, report)
    ik_rest_test(rig, report)
    contract_check(rig, report)
    C.log("bones", report["bones_total"], "deform", report["bones_deform"], "missing",
          report["missing_contract_bones"], report["missing_sockets"], "sole", report["sole_bottom_z"])
    C.log("ik rest", report["ik_rest_test"])
    reset_pose(rig)
    follow_test(rig, report)
    C.log("not following rig", report["meshes_not_following_rig"])
    C.save_stage("06_rig")

    shown = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
    limits = report["limits_local_xyz_deg"]
    for name, fn in (("rest", None), ("squat", pose_squat), ("aim", pose_aim), ("limits", pose_limits)):
        reset_pose(rig)
        if fn:
            fn(rig)
            measure_pose(rig, name, report, limits)
        review_pose(rig, shown, name)
    reset_pose(rig)
    C.write_report("06_rig_report", report)
    for k in ("squat", "aim", "limits"):
        C.log(k, json.dumps(report["poses"][k]))


if __name__ == "__main__":
    main()
