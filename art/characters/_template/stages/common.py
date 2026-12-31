"""Shared helpers for the humanoid template build stages (run inside headless Blender).

The character being built comes from the CHARACTER environment variable: the name of its
folder in art/characters/ (npm run char sets it). Every stage loads the previous stage's
.blend from that folder's source/ (gitignored), does one job, saves its own .blend and
writes review renders and reports to its renders/ (gitignored).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
from pathlib import Path

import contextlib

import addon_utils
import bpy
from mathutils import Vector

TEMPLATE_DIR = Path(__file__).resolve().parent.parent
REPO = TEMPLATE_DIR.parents[2]
NAME = os.environ.get("CHARACTER", "")
ASSET_DIR = REPO / "art" / "characters" / NAME
if not NAME or NAME.startswith("_") or not ASSET_DIR.is_dir():
    raise SystemExit(f"CHARACTER={NAME!r} is not a character folder in art/characters/. "
                     "Run the stages with: npm run char -- <name> [--from <stage>]")
SOURCE = ASSET_DIR / "source"
RENDERS = ASSET_DIR / "renders"
EXPORT = ASSET_DIR / "export"
for d in (SOURCE, RENDERS, EXPORT):
    d.mkdir(parents=True, exist_ok=True)

# Character spec: <character>/character.json (face, look, palette, package) on a body class from
# _template/body_classes/ (body shape, height, mass: shared by every character of the class, so the
# skeleton and clips are too). Fields are documented in _template/README.md.
REQUIRED = (
    "title", "body_class", "references", "package.version", "package.changelog",
    "face.race", "face.sided_targets", "face.targets",
    "look.skin_material", "look.mh_assets", "look.skin_tint_srgb", "look.hair_tint_srgb",
    "look.skin_target_srgb", "look.brow_srgb", "look.hairline.ear_y", "look.hairline.heights",
    "palette",
)
PALETTE_KEYS = ("ground", "sand", "brown", "olive", "dark", "speck", "coyote", "dirt", "dust", "mud_wet",
                "mud_dry", "stubble", "grime", "hair", "stubble_cool")


@contextlib.contextmanager
def rig_only():
    """Meshes out of the dependency graph while only bones are posed and read (their armature
    deformation would be recomputed at every update). Never measure meshes inside this block."""
    off = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_viewport]
    for o in off:
        o.hide_viewport = True
    try:
        yield
    finally:
        for o in off:
            o.hide_viewport = False
        bpy.context.view_layer.update()


def _load_json(path: Path, what: str) -> dict:
    if not path.is_file():
        raise SystemExit(f"{what} not found: {path.relative_to(REPO)}")
    return json.loads(path.read_text())


def _check(data: dict, keys, where: str):
    missing = []
    for key in keys:
        node = data
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                missing.append(key)
                break
            node = node[part]
    if missing:
        raise SystemExit(f"{where} is missing: {', '.join(missing)}")


CHARACTER = _load_json(ASSET_DIR / "character.json", "character spec")
_check(CHARACTER, REQUIRED, f"{NAME}/character.json")
_check(CHARACTER["palette"], PALETTE_KEYS, f"{NAME}/character.json palette")
BODY = _load_json(TEMPLATE_DIR / "body_classes" / f"{CHARACTER['body_class']}.json", "body class")
_check(BODY, ("height_m", "mass_kg", "macros", "sided_targets", "targets", "upper_arm_weight", "girth_targets"),
       f"body class {CHARACTER['body_class']}")
_check(BODY, ("reference_character", "animations.version", "animations.changelog"), f"body class {CHARACTER['body_class']}")
# What the character wears. "operator" (the default) is the plate carrier outfit; "rebel" is built by
# rebel_gear.py from the settings in character.json, "iron" is the operator with another class's kit (iron_gear.py).
# Fields: _template/README.md.
OUTFIT = CHARACTER.get("outfit") or {"style": "operator"}
REBEL = OUTFIT["style"] == "rebel"
IRON = OUTFIT["style"] == "iron"
TWO_SETS = REBEL or IRON
# Head, hands and hair use the finished skin images of this character, byte for byte (None: it makes its own).
SKIN_FROM = BODY["reference_character"] if IRON else "rebel_assault" if REBEL and OUTFIT.get("class") and NAME != "rebel_assault" else None
if OUTFIT["style"] not in ("operator", "rebel", "iron"):
    raise SystemExit(f"{NAME}/character.json: unknown outfit style {OUTFIT['style']!r}")
LONG_SLEEVES = OUTFIT.get("sleeves") == "long"
# Texture sets (one material each). The rebel and iron outfits ship two materials: skin, and one set for all they wear.
# An iron outfit's skin set is the reference character's own, file for file, so the game loads it once.
SETS = ("skin", "gear") if TWO_SETS else ("skin", "cloth", "gear")
SPEC = {"height_m": BODY["height_m"], "mass_kg": BODY["mass_kg"]}
# The body class's reference character builds the class clips (stages 08 to 08e) and its animation
# package; every other character of the class skips those stages and uses the package.
IS_REFERENCE = BODY["reference_character"] == NAME
ANIM_STAGES = ("08x_prone_tools", "08v_window_vault", "08w_swim", "08t_grapple", "08u_leg_take", "08s_downed_pistol", "08r_rappel", "08p_grenade_take", "08o_pack_throw", "08n_parachute", "08m_prone_throw", "08l_tools", "08k_pistol_prone", "08j_launchers", "08i_getup", "08h_prone", "08g_revive", "08f_vehicle", "08e_locomotion", "08d_motion", "08c_motion", "08b_weapon_anim", "08_anim")


def animated_stage() -> str:
    """The .blend to export from: the last clip stage for the reference character, else the skinned one."""
    if not IS_REFERENCE:
        return "07_skin"
    s = next((s for s in ANIM_STAGES if (SOURCE / f"{s}.blend").exists()), None)
    if s is None:
        raise SystemExit(f"{NAME} is the {CHARACTER['body_class']} reference character: run stages 08 to 08x first.")
    return s


# Template identity, recorded in every manifest the stages write.
TEMPLATE = _load_json(TEMPLATE_DIR / "template.json", "template version file")
TEMPLATE_REF = f"{TEMPLATE['id']}@{TEMPLATE['version']}"

# docs/character-realism-reference.md §1 (Drillis & Contini ratios × 1.83 m).
LANDMARK_RATIOS = {
    "eye": 0.936, "chin": 0.870, "shoulder": 0.818, "hip": 0.530, "knee": 0.285, "ankle": 0.039,
}
LENGTH_RATIOS = {
    "upper_arm": 0.186, "forearm": 0.146, "hand": 0.108, "thigh": 0.245, "shank": 0.246,
    "foot_length": 0.152, "shoulder_width": 0.259, "hip_width": 0.191,
}


def log(*a):
    print(f"[{NAME}]", *a, flush=True)


def script_args() -> list[str]:
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


# ------------------------------------------------------------------ MPFB
_MPFB = "bl_ext.user_default.mpfb"


def mpfb():
    """Enable MPFB and return its services module namespace."""
    if not any(m.__name__ == _MPFB for m in addon_utils.modules()):
        raise RuntimeError("MPFB is not installed. See art/characters/_template/README.md (setup).")
    addon_utils.enable(_MPFB, default_set=True)
    import importlib
    services = importlib.import_module(_MPFB + ".services")
    props = importlib.import_module(_MPFB + ".entities.objectproperties")
    return services, props


def mpfb_user_data(*parts: str) -> str:
    services, _ = mpfb()
    return os.path.join(services.LocationService.get_user_data(), *parts)


# ------------------------------------------------------------------ scene / stages
def empty_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 30
    return scene


def save_stage(name: str):
    path = SOURCE / f"{name}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    log("saved", path.relative_to(REPO))
    return path


def load_stage(name: str):
    path = SOURCE / f"{name}.blend"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing - run the earlier stage script first.")
    bpy.ops.wm.open_mainfile(filepath=str(path))
    relink_images()
    return path


def relink_images():
    """Stage files store the MakeHuman textures by the path of the machine that built them. Point
    missing ones at this machine's MPFB data folder, so a stage can run on another computer."""
    data = Path(bpy.utils.user_resource("EXTENSIONS")) / ".user" / "user_default" / "mpfb" / "data"
    for img in bpy.data.images:
        p = img.filepath.replace("\\", "/")
        if img.source != "FILE" or img.packed_file or "/mpfb/data/" not in p or Path(bpy.path.abspath(img.filepath)).is_file():
            continue
        local = data / p.split("/mpfb/data/", 1)[1]
        if not local.is_file():
            raise SystemExit(f"{img.name} is missing: install the MakeHuman system assets (_template/README.md, setup).")
        img.filepath = str(local)
        img.reload()


def write_report(name: str, data: dict):
    path = RENDERS / f"{name}.json"
    path.write_text(json.dumps(data, indent=2))
    log("report", path.relative_to(REPO))


def evaluated_world_verts(obj) -> list[Vector]:
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    mw = obj.matrix_world
    out = [mw @ v.co for v in mesh.vertices]
    ev.to_mesh_clear()
    return out


def evaluated_triangles(obj) -> int:
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    ev.to_mesh_clear()
    return n


# ------------------------------------------------------------------ review renders
def _look_at(cam, target: Vector):
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_review_lighting():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("review") if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.36, 0.37, 0.39, 1)
    bg.inputs[1].default_value = 0.6
    for name, loc, energy, size in (("key", (2.5, -3.5, 3.2), 330, 2.0), ("fill", (-3.5, -2.0, 2.0), 110, 3.0),
                                    ("rim", (0.5, 4.0, 3.0), 260, 1.5)):
        if name in bpy.data.objects:
            bpy.data.objects[name].data.energy = energy      # saved with an earlier stage
            continue
        light = bpy.data.lights.new(name, "AREA")
        light.energy = energy
        light.size = size
        obj = bpy.data.objects.new(name, light)
        obj.location = loc
        bpy.context.scene.collection.objects.link(obj)
        _look_at(obj, Vector((0, 0, 1.0)))


def render_views(tag: str, views=("front", "left", "back", "right"), height_m=2.0, res=(640, 1080), engine="BLENDER_EEVEE",
                 hide: list[str] | None = None, frame: tuple[float, float] | None = None,
                 target_x: float = 0.0, target_y: float = 0.0) -> list[Path]:
    """Orthographic turnaround renders matching the reference sheet's FRONT/LEFT/BACK/RIGHT views.

    Character faces Blender -Y (glTF +Z). 'left' shows the character's left side.
    """
    scene = bpy.context.scene
    setup_review_lighting()
    hidden = []
    for n in hide or []:
        o = bpy.data.objects.get(n)
        if o and not o.hide_render:
            o.hide_render = True
            hidden.append(o)
    try:
        scene.render.engine = engine
    except TypeError:
        scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    cam_data = bpy.data.cameras.new("review_cam")
    cam_data.type = "ORTHO"
    # Frame from 8 cm below the floor to ~1.97 m so soles and the head always have a margin.
    frame_lo, frame_hi = frame or (-0.08, max(height_m, 1.97))
    span = frame_hi - frame_lo
    cam_data.ortho_scale = span if res[1] >= res[0] else span * res[0] / res[1]
    cam = bpy.data.objects.new("review_cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = Vector((target_x, target_y, (frame_lo + frame_hi) / 2))
    dirs = {"front": (0, -1, 0), "back": (0, 1, 0), "left": (1, 0, 0), "right": (-1, 0, 0),
            "three_quarter": (0.7, -0.7, 0), "three_quarter_r": (-0.7, -0.7, 0),
            "three_quarter_high": (0.7, -0.7, 0.6), "left_high": (1, 0, 0.45),
            "back_three_quarter_r": (-0.7, 0.7, 0.25), "back_three_quarter_l": (0.7, 0.7, 0.25)}   # high: floor contact
    out = []
    for v in views:
        d = Vector(dirs[v]).normalized()
        cam.location = target + d * 10
        _look_at(cam, target)
        path = RENDERS / f"{tag}_{v}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        out.append(path)
    bpy.data.objects.remove(cam)
    for o in hidden:
        o.hide_render = False
    log("rendered", ", ".join(p.name for p in out))
    return out


def contact_sheet(paths: list[Path], out_name: str) -> Path:
    """Place renders side by side in one PNG (uses Blender's image API; no PIL needed)."""
    import numpy as np
    imgs = [bpy.data.images.load(str(p)) for p in paths]
    w = sum(i.size[0] for i in imgs)
    h = max(i.size[1] for i in imgs)
    canvas = np.zeros((h, w, 4), dtype=np.float32)
    x = 0
    for img in imgs:
        iw, ih = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(ih, iw, 4)
        canvas[:ih, x:x + iw] = px
        x += iw
    sheet = bpy.data.images.new(out_name, w, h, alpha=True)
    sheet.pixels[:] = canvas.ravel()
    path = RENDERS / f"{out_name}.png"
    sheet.filepath_raw = str(path)
    sheet.file_format = "PNG"
    sheet.save()
    for img in imgs:
        bpy.data.images.remove(img)
    log("contact sheet", path.relative_to(REPO))
    return path


def deg(x: float) -> float:
    return math.radians(x)


def shared_skin():
    """Copy the reference character's finished skin maps here (SKIN_FROM). Returns the baked ones as images."""
    src, dst = REPO / "art" / "characters" / SKIN_FROM / "textures_master", ASSET_DIR / "textures_master"
    dst.mkdir(parents=True, exist_ok=True)
    out = {}
    for k in ("normal", "ao", "basecolor", "orm", "normal_detail"):
        if not (src / f"skin_{k}.png").exists():
            raise SystemExit(f"{src.relative_to(REPO)}/skin_{k}.png is missing: build the reference character's textures first")
        shutil.copyfile(src / f"skin_{k}.png", dst / f"skin_{k}.png")
        if k in ("normal", "ao"):
            out[k] = bpy.data.images.load(str(dst / f"skin_{k}.png"))
            out[k].colorspace_settings.name = "Non-Color"
    return out
