"""Stage 01 - anatomical body base: body class shape plus the character's face and look.

    npm run char -- <character> --stage 01

Creates the MPFB2 (MakeHuman, CC0 output) male base, solves the height macro to
1.83 m, adds eyes/brows/lashes/hair, skin and the game-engine rig, then measures
landmarks against docs/character-realism-reference.md §1 and renders a turnaround.

Output: source/01_body.blend, renders/01_body_*.png, renders/01_body_report.json
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import face_sculpt as FS  # noqa: E402
import common as C  # noqa: E402

# MakeHuman macro values and body targets come from the body class (shared shape, so a shared skeleton);
# race and face targets from the character. Age maps 0.5 -> 25 y and 1.0 -> 90 y.
_BODY, _FACE, _LOOK = C.BODY, C.CHARACTER["face"], C.CHARACTER["look"]
MACROS = {**_BODY["macros"], "race": _FACE["race"]}

# Detail targets (MakeHuman modifier targets, name -> weight): body class first, then the face.
# Sided targets are applied to both sides.
_SIDED = {**_BODY["sided_targets"], **_FACE["sided_targets"]}
DETAIL_TARGETS: dict[str, float] = {
    **{f"{side}-{k}": v for k, v in _SIDED.items() for side in ("l", "r")},
    **_BODY["targets"], **_FACE["targets"],
}
# Humerus length: the MPFB default is ~27 cm on the rig bone, well short of the 33-34 cm expected at
# 1.83 m (ANSUR II shoulder-elbow length minus acromion/olecranon offsets ~32.7 cm; Drillis & Contini
# 34.0 cm). Full weight of this target brings the upperarm bone to ~33.9 cm (checked in the report).
UPPER_ARM_WEIGHT = _BODY["upper_arm_weight"]

ASSETS = _LOOK["mh_assets"]          # name -> (MakeHuman asset path, kind)
SKIN = _LOOK["skin_material"]
RIG = "game_engine"

# Base look: skin and hair tints (sRGB picks, converted to linear). Stubble, dirt, scars and wear
# are texture work in stage 05.
SKIN_TINT_SRGB = _LOOK["skin_tint_srgb"]
HAIR_TINT_SRGB = _LOOK["hair_tint_srgb"]


def srgb_to_linear(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def multiply_tint(material, target_node_name: str, socket: str, rgb_srgb):
    """Insert colour * tint before a BSDF input (skin) or set an existing multiply's colour (hair)."""
    nt = material.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = next((l for l in nt.links if l.to_node == bsdf and l.to_socket.name == socket), None)
    if link is None:
        return False
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs[7].default_value = (*srgb_to_linear(rgb_srgb), 1.0)   # B colour
    nt.links.new(link.from_socket, mix.inputs[6])                    # A colour
    nt.links.new(mix.outputs[2], bsdf.inputs[socket])                 # Result
    mix.label = f"tint {target_node_name}"
    return True


def apply_look(basemesh):
    for m in basemesh.data.materials:
        multiply_tint(m, "skin", "Base Color", SKIN_TINT_SRGB)
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.62   # weathered, matte skin
    for name in ("hair", "eyebrows"):
        obj = bpy.data.objects.get(name)
        for m in (obj.data.materials if obj else []):
            multiply_tint(m, name, "Base Color", HAIR_TINT_SRGB)


def body_height(basemesh) -> float:
    zs = [v.z for v in C.evaluated_world_verts(basemesh)]
    return max(zs) - min(zs)


def set_macro(props, services, basemesh, name, value):
    props.HumanObjectProperties.set_value(name, value, entity_reference=basemesh)
    services.TargetService.reapply_macro_details(basemesh)


def solve_height(props, services, basemesh, target: float) -> float:
    lo, hi = 0.0, 1.0
    value = MACROS["height"]
    for _ in range(14):
        value = (lo + hi) / 2
        set_macro(props, services, basemesh, "height", value)
        h = body_height(basemesh)
        if abs(h - target) < 0.0005:
            break
        if h < target:
            lo = value
        else:
            hi = value
    C.log(f"height macro {value:.4f} -> {body_height(basemesh):.4f} m")
    return value


# Forearm and wrist are solved to ANSUR II-based girths (reference §1, "Arm girths"), per body class:
# (sided target suffix, measured girth key, target metres).
GIRTH_TARGETS = [tuple(g) for g in _BODY["girth_targets"]]


def _girths(basemesh, armature_or_none=None) -> dict:
    """Girths without a rig: use MakeHuman joint helpers for elbow and wrist positions."""
    masks = [m for m in basemesh.modifiers if m.type == "MASK"]
    for m in masks:
        m.show_viewport = False
    try:
        dg = bpy.context.evaluated_depsgraph_get()
        ev = basemesh.evaluated_get(dg)
        me = ev.to_mesh()
        groups = {g.name: g.index for g in basemesh.vertex_groups}
        mw = basemesh.matrix_world

        def centroid(name):
            idx = groups[name]
            pts = [mw @ v.co for v in me.vertices if any(g.group == idx and g.weight > 0.5 for g in v.groups)]
            return sum(pts, Vector()) / len(pts)
        elbow, wrist = centroid("joint-l-elbow"), centroid("joint-l-hand")
        body_idx = groups["body"]
        verts = [mw @ v.co for v in me.vertices if any(g.group == body_idx for g in v.groups)]
        ev.to_mesh_clear()
    finally:
        for m in masks:
            m.show_viewport = True
    return {"forearm_girth_max": limb_girth(verts, elbow, wrist, 0.3), "wrist_girth": limb_girth(verts, elbow, wrist, 0.93)}


def solve_girth(services, basemesh, suffix: str, key: str, target: float) -> float:
    """Raise a sided target (both sides) until the measured girth reaches target; 0 if already there."""
    names = [suffix if suffix.startswith("measure-") else f"{side}-{suffix}" for side in ("l", "r")]
    names = list(dict.fromkeys(names))
    for n in names:
        if not services.TargetService.has_target(basemesh, n):
            services.TargetService.load_target(basemesh, services.TargetService.target_full_path(n), weight=0.0, name=n)
    start = {n: services.TargetService.get_target_value(basemesh, n) for n in names}

    def setw(w):
        for n in names:
            services.TargetService.set_target_value(basemesh, n, w)
    before = _girths(basemesh)[key]
    if before >= target:
        return start[names[0]]
    lo, hi = start[names[0]], 1.0
    setw(hi)
    at_max = _girths(basemesh)[key]
    if at_max <= before + 0.001:  # target does not help this girth: leave it where it was
        setw(lo)
        C.log(f"{suffix}: no gain ({before*100:.1f} -> {at_max*100:.1f} cm), left at {lo}")
        return lo
    if at_max < target:
        C.log(f"{suffix}: max weight {before*100:.1f} -> {at_max*100:.1f} cm (< {target*100:.1f})")
        return hi
    for _ in range(10):
        mid = (lo + hi) / 2
        setw(mid)
        if _girths(basemesh)[key] < target:
            lo = mid
        else:
            hi = mid
    setw(hi)
    C.log(f"{suffix} -> {hi:.3f}: {key} {_girths(basemesh)[key]*100:.1f} cm")
    return hi


def ground(basemesh):
    zmin = min(v.z for v in C.evaluated_world_verts(basemesh))
    basemesh.location.z -= zmin
    bpy.context.view_layer.update()


def sculpt_face(basemesh) -> dict:
    """Mould the face to the character's landmarks (face_sculpt.py) as one more shape key, before the
    eyes, brows, lashes and the rig are fitted. Joint helpers do not move, so the skeleton stays."""
    import numpy as np
    key = basemesh.shape_key_add(name="face_sculpt", from_mix=True)
    n = len(key.data)
    local = np.empty(n * 3, np.float64)
    key.data.foreach_get("co", local)
    local = local.reshape(n, 3)
    off = np.array(basemesh.matrix_world.translation)
    names = {g.index: g.name for g in basemesh.vertex_groups}
    groups: dict[str, list[int]] = {}
    for v in basemesh.data.vertices:
        for g in v.groups:
            if g.weight > 0.5:
                groups.setdefault(names[g.group], []).append(v.index)
    faces = [tuple(p.vertices) for p in basemesh.data.polygons]
    new, rep = FS.sculpt(local + off, groups, faces, _FACE["sculpt"])
    # The key holds base shape + sculpt offset only: the other keys keep adding their own part.
    basis = np.empty(n * 3, np.float64)
    basemesh.data.shape_keys.key_blocks[0].data.foreach_get("co", basis)
    key.data.foreach_set("co", (basis.reshape(n, 3) + (new - off - local)).ravel())
    key.value = 1.0
    basemesh.data.update()
    bpy.context.scene["face_frame"] = rep["origin_m"]      # stages 03 to 05 place hair, brows and paint in it
    return rep


def _hull_perimeter(pts2d) -> float:
    pts = sorted(set(pts2d))
    if len(pts) < 3:
        return 0.0

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    return sum(((hull[i][0] - hull[i - 1][0]) ** 2 + (hull[i][1] - hull[i - 1][1]) ** 2) ** 0.5 for i in range(len(hull)))


def limb_girth(verts, a: Vector, b: Vector, at: float, slab: float = 0.015) -> float:
    """Circumference (convex hull, i.e. a tape measure) of a limb slice perpendicular to a->b."""
    axis = (b - a).normalized()
    centre = a + (b - a) * at
    u = axis.orthogonal().normalized()
    w = axis.cross(u)
    radius = (b - a).length * 0.45
    pts = [((v - centre).dot(u), (v - centre).dot(w)) for v in verts
           if abs((v - centre).dot(axis)) < slab and ((v - centre) - axis * (v - centre).dot(axis)).length < radius]
    return _hull_perimeter([(round(x, 5), round(y, 5)) for x, y in pts])


def measure(basemesh, armature) -> dict:
    verts = C.evaluated_world_verts(basemesh)
    H = C.SPEC["height_m"]
    mw = armature.matrix_world

    def head(b):
        return mw @ armature.data.bones[b].head_local

    top = max(v.z for v in verts)
    eye_obj = bpy.data.objects.get("eyes")
    eye_z = None
    if eye_obj:
        ev = C.evaluated_world_verts(eye_obj)
        eye_z = sum(v.z for v in ev) / len(ev)
    shoulder_z = head("upperarm_l").z
    hip_z = head("thigh_l").z

    def band_half_width(z, dz_lo, dz_hi, arms_excluded_x=None):
        xs = [abs(v.x) for v in verts if z - dz_lo <= v.z <= z + dz_hi and (arms_excluded_x is None or abs(v.x) < arms_excluded_x)]
        return max(xs) if xs else 0.0

    foot_verts = [v for v in verts if v.z < 0.10 and v.x > 0]
    landmarks = {
        "top_of_head": top,
        "eye": eye_z,
        "shoulder_joint": shoulder_z,
        "hip_joint": hip_z,
        "knee": head("calf_l").z,
        "ankle": head("foot_l").z,
    }
    lengths = {
        "upper_arm": (head("lowerarm_l") - head("upperarm_l")).length,
        "forearm": (head("hand_l") - head("lowerarm_l")).length,
        "thigh": (head("calf_l") - head("thigh_l")).length,
        "shank": (head("foot_l") - head("calf_l")).length,
        "foot_length": (max(v.y for v in foot_verts) - min(v.y for v in foot_verts)) if foot_verts else 0,
        "biacromial_joint_centres": (head("upperarm_l") - head("upperarm_r")).length,
        "hip_width": 2 * band_half_width(hip_z - 0.03, 0.05, 0.05, arms_excluded_x=0.25),
        **_girths(basemesh),
        "upper_arm_girth": limb_girth(verts, head("upperarm_l"), head("lowerarm_l"), 0.55),
    }
    targets = {
        "top_of_head": H, "eye": C.LANDMARK_RATIOS["eye"] * H,
        # Shoulder *joint* sits ~3-4 cm below the acromion landmark; hip joint ~ trochanter height.
        "shoulder_joint": C.LANDMARK_RATIOS["shoulder"] * H - 0.035, "hip_joint": C.LANDMARK_RATIOS["hip"] * H,
        "knee": C.LANDMARK_RATIOS["knee"] * H, "ankle": C.LANDMARK_RATIOS["ankle"] * H,
        "upper_arm": C.LENGTH_RATIOS["upper_arm"] * H, "forearm": C.LENGTH_RATIOS["forearm"] * H,
        "thigh": C.LENGTH_RATIOS["thigh"] * H, "shank": C.LENGTH_RATIOS["shank"] * H,
        "foot_length": C.LENGTH_RATIOS["foot_length"] * H,
        "biacromial_joint_centres": 0.433 - 0.04,  # scaled ANSUR biacromial minus ~2 cm each side to joint centre
        "hip_width": C.LENGTH_RATIOS["hip_width"] * H,
    }
    targets.update({"forearm_girth_max": 0.305, "wrist_girth": 0.175})
    rows = {}
    for k, v in {**landmarks, **lengths}.items():
        if v is None:
            continue
        t = targets.get(k)
        rows[k] = {"measured_cm": round(v * 100, 1), "target_cm": round(t * 100, 1) if t else None,
                   "delta_cm": round((v - t) * 100, 1) if t else None}
    return rows


def main():
    services, props = C.mpfb()
    C.empty_scene()

    basemesh = services.HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                                  feet_on_ground=True, scale=0.1,
                                                  macro_detail_dict={k: v for k, v in MACROS.items()})
    basemesh.name = "body"
    for name, weight in DETAIL_TARGETS.items():
        path = services.TargetService.target_full_path(name)
        if not path:
            raise ValueError(f"MakeHuman target '{name}' not found")
        services.TargetService.load_target(basemesh, path, weight=weight, name=name)
    arm = "measure-upperarm-length-incr"
    services.TargetService.load_target(basemesh, services.TargetService.target_full_path(arm), weight=UPPER_ARM_WEIGHT, name=arm)
    arm_weight = UPPER_ARM_WEIGHT
    macro = solve_height(props, services, basemesh, C.SPEC["height_m"])
    # Girths after height: the height macro rescales the whole body. Arm girth does not change height.
    solved = {}
    for suffix, key, target in GIRTH_TARGETS:
        solved[suffix] = round(solve_girth(services, basemesh, suffix, key, target), 4)
    ground(basemesh)
    sculpt = sculpt_face(basemesh) if _FACE.get("sculpt") else None

    for key, (rel, kind) in ASSETS.items():
        path = C.mpfb_user_data(rel)
        obj = services.HumanService.add_mhclo_asset(path, basemesh, asset_type=kind, subdiv_levels=0, material_type="MAKESKIN")
        if obj:
            obj.name = key
        C.log("added", key)

    services.HumanService.set_character_skin(C.mpfb_user_data(SKIN), basemesh, skin_type="GAMEENGINE")
    apply_look(basemesh)
    armature = services.HumanService.add_builtin_rig(basemesh, RIG, import_weights=True)
    armature.name = "rig"
    bpy.context.view_layer.update()

    report = {
        "stage": "01_body",
        "mpfb_version": "2.0.18",
        "macros": {**MACROS, "height": round(macro, 4)},
        "detail_targets": {**DETAIL_TARGETS, "measure-upperarm-length-incr": round(arm_weight, 4)},
        "solved_girth_targets": solved,
        "face_sculpt": sculpt,
        "objects": {o.name: C.evaluated_triangles(o) for o in bpy.data.objects if o.type == "MESH"},
        "bones": len(armature.data.bones),
        "measurements": measure(basemesh, armature),
    }
    report["triangles_total"] = sum(report["objects"].values())
    C.write_report("01_body_report", report)
    for k, r in report["measurements"].items():
        C.log(f"{k:26s} {r['measured_cm']:6.1f} cm  target {r['target_cm']}  delta {r['delta_cm']}")

    C.save_stage("01_body")
    paths = C.render_views("01_body", res=(960, 1080))
    C.contact_sheet(paths, "01_body_turnaround")


main()
