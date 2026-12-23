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

asset, tag, names = sys.argv[sys.argv.index("--") + 1:][:3]
VIEWS = {
    "right": ("ortho", (-0.05, 1.5, 0), (0, 0, -1), 5.9), "front": ("ortho", (0, 1.5, 0), (1, 0, 0), 5.0),
    "rear": ("ortho", (0, 1.5, 0), (-1, 0, 0), 5.0), "top": ("ortho", (-0.05, 0, 0), (0, 1, 0), 5.9),
    "hero": ("persp", (0.1, 1.05, 0), (1.0, 0.22, -0.95), 8.2), "rear34": ("persp", (-0.1, 1.15, 0), (-1.0, 0.32, 0.95), 8.6),
    "corner": ("persp", (1.65, 0.62, 0.55), (0.75, -0.12, 0.45), 2.6), "dash": ("wide", (0.60, 1.10, 0.10), (-1.0, 0.34, -0.12), 1.05), "cab": ("wide", (-0.9, 1.15, -0.05), (1.0, 0.30, 0.02), 1.45), "door": ("wide", (0.15, 1.10, 0.95), (-0.2, 0.25, -1.0), 0.95),
    "engine": ("hood", (1.55, 1.15, 0), (0.75, 0.85, -0.55), 2.3), "wheel": ("persp", (1.65, 0.62, 1.0), (0.45, 0.08, 1.0), 2.8),
    "well": ("persp", (-1.45, 0.95, 0.95), (-0.65, 0.05, 0.9), 2.2), "under": ("persp", (0.2, 0.5, 0), (0.5, -0.9, 0.5), 7.0),
}
if len(sys.argv) - sys.argv.index("--") > 4:                                             # paint scheme: swap the base colour sheets
    for m in bpy.data.materials:
        n = m.node_tree and m.node_tree.nodes.get("base")
        if n and n.image:
            n.image = bpy.data.images.load(str(Path(asset).resolve() / "textures_master" / f"{m.name.split('_')[-1]}_{sys.argv[-1]}.png"))
v = VL.Vehicle.__new__(VL.Vehicle)
v.renders = Path(asset).resolve() / "renders"
v.render_views(tag, {n: VIEWS[n] for n in names.split(",")})
