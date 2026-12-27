"""Write a fixed gun's package from both painted states (build.sh): detail levels, wreck and manifest.

  blender -b --factory-startup --python-exit-code 1 --python art/emplacements/_template/stages/package.py -- <gun>
The model is built at a tenth of its size; here it gets its real size, and its nodes their parents.
"""
import json
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
NAME = sys.argv[sys.argv.index("--") + 1]
ASSET = HERE.parents[1] / NAME
SPEC = json.loads((ASSET / "emplacement.json").read_text())
EXPORT = ASSET / "export"
SCALE = SPEC.get("scale", 10)                                       # the big guns are built at a tenth of their size
EXPORT.mkdir(exist_ok=True)
for f in EXPORT.glob("*.glb"):
    f.unlink()
jobs, info = [], {}


def grown(state):
    """Open a painted state at its real size, its nodes in their tree. The mesh of the foot hangs on the root."""
    bpy.ops.wm.open_mainfile(filepath=str(ASSET / "source" / state / "04_texture.blend"))
    root = bpy.data.objects["weapon"]
    root.name = NAME
    bpy.data.objects.remove(bpy.data.objects["grip"])
    at = {o.name: o.matrix_world.copy() for o in bpy.data.objects}
    for o in bpy.data.objects:
        if o.type == "MESH":
            for n in ("part", "isl"):
                if o.data.attributes.get(n):
                    o.data.attributes.remove(o.data.attributes[n])
            o.data.transform(Matrix.Scale(SCALE, 4))
    for n, m in at.items():
        m.translation *= SCALE
    tree = {n: SPEC["parents"].get(n, NAME) for n in SPEC["nodes"]}
    for o in bpy.data.objects:
        if o is not root:
            o.parent = bpy.data.objects[tree[o.name]] if o.name in tree else o.parent
    done = set()

    def place(o):                                                   # from the root outwards
        o.matrix_world = at[o.name]
        bpy.context.view_layer.update()
        done.add(o.name)
        for c in o.children:
            place(c)
    place(root)
    bpy.data.objects["body_mesh"].name = "foot"
    for o in bpy.data.objects:
        o.select_set(True)
    raw = ASSET / "source" / state / f"{NAME}_raw.glb"
    bpy.ops.export_scene.gltf(filepath=str(raw), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_animations=False, export_extras=False, export_cameras=False, export_lights=False)
    return raw


def tris():
    return sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)


def frame(e):
    m = e.matrix_world
    v = lambda c, s: [round(s * x, 3) + 0.0 for x in (-c.y, c.z, c.x)]                                             # noqa: E731
    return {"origin_fwd_up_left_m": [round(x, 4) + 0.0 for x in (-m.translation.y, m.translation.z, m.translation.x)], "forward": v(m.col[1], -1), "up": v(m.col[2], 1)}


def box():
    v = [o.matrix_world @ x.co for o in bpy.data.objects if o.type == "MESH" for x in o.data.vertices]
    return {k: [round(min(a), 3), round(max(a), 3)] for k, a in {"fwd_m": [-p.y for p in v], "up_m": [p.z for p in v], "left_m": [p.x for p in v]}.items()}


for state in ("", "wreck"):
    raw = grown(state)
    n = tris()
    info[state] = {"tris": n, "box": box()}
    if not state:
        frames = {x: frame(bpy.data.objects[x]) for x in SPEC["nodes"]}
    for i, lod in enumerate(SPEC["lods"]):
        out = EXPORT / f"{NAME}{'_' + state if state else ''}_lod{i}.glb"
        cmd = [str(raw), str(out), "--tex", str(lod["texture"]), "--ao-tex", str(lod["small"])]
        if lod["triangles"]:
            cmd += ["--simplify", f"{min(1, lod['triangles'] / n):.4f}", "--simplify-error", str(lod["error"])]
        if i == len(SPEC["lods"]) - 1:
            cmd.append("--drop-normals")
        jobs.append(cmd)
for i in range(0, len(jobs), 3):
    run = [subprocess.Popen(["node", "node_modules/tsx/dist/cli.mjs", "scripts/optimize.ts", *j], cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8") for j in jobs[i:i + 3]]
    for p in run:
        out = p.communicate()[0]
        print("[package]", out.strip()[-260:].encode("ascii", "replace").decode(), flush=True)
        if p.returncode:
            sys.exit("[package] optimize failed")

T = json.loads((HERE.parent / "template.json").read_text())
levels = lambda s: [{"level": i, "file": f"{NAME}{s}_lod{i}.glb", **({"screenHeightMin": SPEC["screenHeightMin"][i]} if i < len(SPEC["screenHeightMin"]) else {})} for i in range(len(SPEC["lods"]))]     # noqa: E731
M = {"manifestVersion": 1, "id": SPEC["id"], "type": "emplacement", "version": SPEC["version"], "kind": SPEC["kind"], "template": f"{T['id']}@{T['version']}",
     "files": {"lods": levels(""), "wreck": levels("_wreck")}, "nodes": sorted(SPEC["nodes"]), "joints": SPEC["joints"], "envelope": info[""]["box"], "footRadiusM": SPEC.get("footRadiusM", 0.42), "nodeFrames": frames,
     "provenance": {"sources": [f"Authored in this repo by script (art/emplacements/{NAME}, art/emplacements/_template, art/weapons/_template)"], "license": "Project-owned", "authoredWith": f"Blender {bpy.app.version_string}",
                    "notes": ["Our own fictional design."]}}
(EXPORT / "manifest.json").write_text(json.dumps(M, indent=2) + "\n")
print(f"[package] {SPEC['id']} {SPEC['version']}: {info}", flush=True)
