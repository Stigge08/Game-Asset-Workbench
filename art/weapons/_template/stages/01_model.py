"""Stage 01: build a weapon's model from its model.py and render it for review.

  blender -b --factory-startup --python-exit-code 1 --python art/weapons/_template/stages/01_model.py
  env: WEAPON=<asset folder name>  DETAIL=hi|lo  VIEWS=comma list (default all)  NO_RENDER=1
"""
import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

D = os.environ.get("DETAIL", "hi")
k = C.build(D == "hi")
print(f"[01] {C.NAME} {D}: {len(k.parts)} parts, {k.triangles()} tris, bounds {k.bounds()}")
print(f"[01] open edges: {k.report() or 'none'}")
bpy.ops.wm.save_as_mainfile(filepath=str(C.SOURCE / f"01_model_{D}.blend"))
C.render("01_model")
