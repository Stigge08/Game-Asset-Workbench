"""Render review views of a stage .blend. Views are independent: pass a few per process and run several.

blender -b <file.blend> --python render.py -- <asset dir> <tag> <view,view,...>
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import vehicle_lib as VL  # noqa: E402
from mathutils import Quaternion, Vector  # noqa: E402

asset, tag, names = sys.argv[sys.argv.index("--") + 1:][:3]
VIEWS = VL.load_spec(Path(asset).resolve())["views"]                                      # name: [kind, target, direction, distance or ortho width]
if len(sys.argv) - sys.argv.index("--") > 4:                                             # paint scheme: swap the base colour sheets
    for m in bpy.data.materials:
        n = m.node_tree and m.node_tree.nodes.get("base")
        if n and n.image:
            n.image = bpy.data.images.load(str(Path(asset).resolve() / "textures_master" / f"{m.name.split('_')[-1]}_{sys.argv[-1]}.png"))
v = VL.Vehicle.__new__(VL.Vehicle)
v.renders = Path(asset).resolve() / "renders"
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")


def pose(turns):
    """turns: bone -> degrees about its own x, y, z; "lift" raises the vehicle (m). "spin" shows the blurred rotor discs instead of the blades."""
    for b in rig.pose.bones:
        if b.name in turns or b.name.endswith("_blur") or b.name + "_blur" in rig.pose.bones or "blade_" in b.name or b.name in ("tail_rotor_blades",):
            hidden = b.name.endswith("_blur") if not turns.get("spin") else "blade_" in b.name or b.name == "tail_rotor_blades"
            b.scale = (0.0001,) * 3 if hidden else (1, 1, 1)
        b.rotation_mode = "XYZ"
        b.rotation_euler = [math.radians(a) for a in turns.get(b.name, REST.get(b.name, (0, 0, 0)))]
    for b in rig.pose.bones:                                                               # blades at rest hang by the rotor's droop
        if "blade_" in b.name and DROOP:
            y = b.bone.matrix_local.to_3x3().col[1]
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = Quaternion(b.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1)).cross(y), 0 if turns.get("spin") else math.radians(DROOP))
    for n, p in {**{s: (0, 0, 0) for s in SLIDES}, **turns.get("slide", {})}.items():                 # sliding parts, metres along the bone's own axes
        rig.pose.bones[n].location = p
        SLIDES.add(n)
    for b in rig.pose.bones:                                                               # tyres: "tyres": {"fl": "flat", "rr": "off"}
        w, _, what = b.name.rpartition("_")
        if what in ("tyre", "flat") and w.startswith("wheel_"):
            is_ = turns.get("tyres", {}).get(w[6:], "tyre")
            b.scale = (1, 1, 1) if is_ == what else (0.0001,) * 3
    rig.pose.bones["root"].location = (0, turns.get("lift", 0), 0)
    bpy.context.view_layer.update()
    for k in LINKS:                                                                        # rams and rods point at each other, as in the game
        b, to = rig.pose.bones[k["bone"]], rig.pose.bones[k["target"]]
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        b.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(b.matrix.to_3x3().inverted() @ (to.head - b.head))
    travel = turns.get("track_travel", ())                                                # tracked vehicles: wheel travel in metres, front to rear
    if travel or TRACKED:
        R = TRACKED
        up = R["pinUp"] + R["inner"] + R["wheelRadius"]
        rise = R["arm"]["pivotUp"] - up
        reach = math.hypot(R["arm"]["ahead"], rise)
        for k in "lr":
            for i in range(len(R["wheels"])):
                z = travel[i] if travel else 0
                rig.pose.bones[f"arm_{k}{i + 1}"].rotation_euler[0] = math.asin(rise / reach) - math.asin((rise - z) / reach)
                rig.pose.bones[f"track_{k}{i + 1}"].location = (0, z, 0)
    bpy.context.view_layer.update()


SLIDES = set()
base = Path(asset).resolve() / "source" / "manifest_base.json"
LINKS = [k for k in json.loads(base.read_text())["vehicle"].get("links", []) if not k.get("stretch")] if base.exists() else []
DROOP = VL.load_spec(Path(asset).resolve()).get("rotor", {}).get("droopDeg", 0)
TRACKED = VL.load_spec(Path(asset).resolve()).get("running")
REST = VL.load_spec(Path(asset).resolve()).get("restPose", {})
has_poses = bool(TRACKED) or any(b.name.endswith(("_blur", "_flat")) for b in rig.pose.bones) or any(len(VIEWS[n]) > 4 for n in names.split(","))
v.render_views(tag, {n: VIEWS[n] for n in names.split(",")}, pose=pose if has_poses else None)
