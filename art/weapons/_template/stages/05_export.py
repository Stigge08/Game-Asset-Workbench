"""Stage 05: write the runtime package from 04_texture.blend.

  env: WEAPON  VIEWS  NO_RENDER=1   (node on the PATH)
export/<name>_close.glb  close-up level for first person: the full runtime mesh, 2048 textures
export/<name>.glb        everyone else: the same mesh and UVs simplified to the triangle budget, 1024 textures
export/manifest.json     from weapon.json: version, envelope, node frames, extra fields in "manifest"
The renders show the simplified level as it ships.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

REPO = C.HERE.parents[3]
TARGET = C.spec.get("triangles", 7800)
TEX = C.spec.get("textures", [2048, 1024])                                  # close-up, everyone else; occlusion at half
bpy.ops.wm.open_mainfile(filepath=str(C.SOURCE / "04_texture.blend"))
for o in bpy.data.objects:
    if o.type == "MESH":
        for n in ("part", "isl"):
            a = o.data.attributes.get(n)
            if a:
                o.data.attributes.remove(a)
root = bpy.data.objects["weapon"]
root.name = C.NAME
tri = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)
bnd = C.bounds()


def frame(e):
    m = e.matrix_world
    v = lambda c, s: [round(s * x, 3) + 0.0 for x in (-c.y, c.z, c.x)]
    return {"origin_fwd_up_left_m": [round(x, 4) + 0.0 for x in (-m.translation.y, m.translation.z, m.translation.x)],
            "forward": v(m.col[1], -1), "up": v(m.col[2], 1)}


frames = {n: frame(bpy.data.objects[n]) for n in ("grip", *C.spec["nodes"])}
bpy.ops.wm.save_as_mainfile(filepath=str(C.SOURCE / f"{C.NAME}.blend"))      # the character template's pairing stages read this file
for o in bpy.data.objects:
    o.select_set(True)
raw = C.SOURCE / f"{C.NAME}_raw.glb"
bpy.ops.export_scene.gltf(filepath=str(raw), export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
                          export_animations=False, export_extras=False, export_cameras=False, export_lights=False)
close, game, view = C.EXPORT / f"{C.NAME}_close.glb", C.EXPORT / f"{C.NAME}.glb", C.SOURCE / f"{C.NAME}_game_view.glb"
ratio = f"{min(1, TARGET / tri):.4f}"
SIMP = ["--simplify", ratio, "--simplify-error", str(C.spec.get("simplify_error", 0.003))]
jobs = [[str(raw), str(close), "--tex", str(TEX[0]), "--ao-tex", str(TEX[0] // 2)], [str(raw), str(game), "--tex", str(TEX[1]), "--ao-tex", str(TEX[1] // 2), *SIMP],
        [str(raw), str(view), "--tex", str(TEX[1]), *SIMP, "--raw"]]
run = [subprocess.Popen(["node", "node_modules/tsx/dist/cli.mjs", "scripts/optimize.ts", *j], cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8") for j in jobs]
for p in run:
    out = p.communicate()[0]
    print("[05]", out.strip()[-400:].encode("ascii", "replace").decode(), flush=True)
    if p.returncode:
        sys.exit("[05] optimize failed")

span = {f"{n}_m": round(bnd[k][1] - bnd[k][0], 3) for n, k in (("length", "fwd_m"), ("height", "up_m"), ("width", "left_m"))}
T = json.loads((C.HERE.parent / "template.json").read_text())
M = {"manifestVersion": 1, "id": C.spec["id"], "type": "weapon", "version": C.spec["version"], "slot": C.spec["slot"],
     "template": f"{T['id']}@{T['version']}", "files": {"model": game.name, "closeUp": close.name},
     "nodes": sorted(C.spec["nodes"]), "envelope": {**bnd, **span}, **C.spec.get("manifest", {}), "nodeFrames": frames,
     "provenance": {"sources": [f"Authored in this repo by script (art/weapons/{C.NAME}, art/weapons/_template)"], "license": "Project-owned",
                    "authoredWith": f"Blender {bpy.app.version_string}"}}
(C.EXPORT / "manifest.json").write_text(json.dumps(M, indent=2) + "\n")
print(f"[05] {C.spec['id']} {C.spec['version']}: close-up {tri} tris, bounds {bnd}", flush=True)

if not os.environ.get("NO_RENDER"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(view))
    C.render("05_export")
