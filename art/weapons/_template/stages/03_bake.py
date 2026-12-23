"""Stage 03: bake the detailed model onto the runtime atlas (Cycles, processor).

  env: WEAPON  MAPS=comma list (default all)  SIZE=2048
Needs 01_model_hi.blend and 02_runtime.blend. Writes source/maps/<map>_<size>.npy, linear floats:
  normal  tangent-space normal        ao     occlusion, each moving part on its own
  wear    R convex edges, G cavities  id     material index in weapon.json order (bake it at 4096 when a material has "print")
  pos     weapon-space position (m)   nrm    weapon-space normal
"""
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

SIZE = int(os.environ.get("SIZE", 2048))
WANT = (os.environ.get("MAPS") or "normal,ao,wear,id,pos,nrm").split(",")
GLASS = C.spec.get("glass", [])
KEYS = list(C.spec["materials"])
# map: bake type, samples, margin
JOBS = {"normal": ("NORMAL", 8), "ao": ("AO", 32), "wear": ("EMIT", 4), "id": ("EMIT", 1), "pos": ("POSITION", 1), "nrm": ("NORMAL", 1)}

bpy.ops.wm.open_mainfile(filepath=str(C.SOURCE / "02_runtime.blend"))
sc = bpy.context.scene
lo = {o.name[:-5]: o for o in bpy.data.objects if o.type == "MESH" and o.name[:-5] not in GLASS}
with bpy.data.libraries.load(str(C.SOURCE / "01_model_hi.blend")) as (src, dst):
    dst.objects = [n for n in src.objects]
hi = {}
for o in dst.objects:
    sc.collection.objects.link(o)
    if o.type == "MESH":
        hi.setdefault(o["node"] or "body", []).append(o)
bpy.context.view_layer.update()
sc.render.engine, sc.cycles.device = "CYCLES", "CPU"
sc.cycles.use_denoising = False
sc.world = sc.world or bpy.data.worlds.new("w")
sc.world.light_settings.distance = 0.06
B = sc.render.bake
B.use_selected_to_active, B.cage_extrusion, B.max_ray_distance = True, C.spec.get("cage_mm", 2.0) / 1000, 0.0
B.margin, B.margin_type, B.use_clear = max(1, SIZE // 512), "ADJACENT_FACES", False

im = bpy.data.images.new("bake", SIZE, SIZE, float_buffer=True, alpha=True)
im.colorspace_settings.name = "Non-Color"
tm = bpy.data.materials.new("target")
tm.use_nodes = True
tn = tm.node_tree.nodes.new("ShaderNodeTexImage")
tn.image = im
tm.node_tree.nodes.active = tn
for o in lo.values():
    o.data.materials.clear()
    o.data.materials.append(tm)
if set(WANT) <= {"ao", "id"}:                       # one object per part group is much faster; the other maps need separate parts
    for g, L in hi.items():
        bpy.ops.object.select_all(action="DESELECT")
        for h in L:
            h.select_set(True)
        bpy.context.view_layer.objects.active = L[0]
        bpy.ops.object.join()
        hi[g] = [L[0]]
hi_mats = {m for L in hi.values() for o in L for m in o.data.materials if m}


def emit(kind):
    for m in hi_mats:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        e = nt.nodes.new("ShaderNodeEmission")
        if kind == "id":
            v = KEYS.index(m.name.split(".")[0])
            e.inputs[0].default_value = (v, v, v, 1)
        else:
            cc = nt.nodes.new("ShaderNodeCombineColor")
            for i, (inside, dist) in enumerate(zip((True, False), [x / 1000 for x in C.spec.get("wear_mm", [2.2, 5.0])])):      # reach of edges, cavities
                a = nt.nodes.new("ShaderNodeAmbientOcclusion")
                a.inside, a.only_local, a.samples = inside, inside, 8
                a.inputs["Distance"].default_value = dist
                s = nt.nodes.new("ShaderNodeMath")
                s.operation = "SUBTRACT"
                s.inputs[0].default_value = 1
                nt.links.new(a.outputs["AO"], s.inputs[1])
                nt.links.new(s.outputs[0], cc.inputs[i])
            nt.links.new(cc.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], out.inputs[0])


for name in WANT:
    kind, spp = JOBS[name]
    t0 = time.time()
    if kind == "EMIT":
        emit(name)
    sc.cycles.samples = spp
    im.pixels.foreach_set(np.zeros(SIZE * SIZE * 4, np.float32))
    B.normal_space = "OBJECT" if name == "nrm" else "TANGENT"
    own = name in ("pos", "nrm")                     # read straight from the runtime mesh
    B.use_selected_to_active = not own
    for g, o in lo.items():
        for g2, L in hi.items():                     # a moving part neither darkens nor covers the rest
            for h in L:
                h.hide_render = own or g2 != g
        for g2, o2 in lo.items():
            o2.hide_render = g2 != g
        bpy.ops.object.select_all(action="DESELECT")
        for h in ([] if own else hi[g]):
            h.select_set(True)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type=kind)
    a = np.empty(SIZE * SIZE * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(SIZE, SIZE, 4)
    np.save(C.MAPS / f"{name}_{SIZE}.npy", a[..., :3].astype(np.float32))
    if name == "pos":
        np.save(C.MAPS / f"mask_{SIZE}.npy", a[..., 3] > 0.5)
    print(f"[03] {name} {SIZE}px {time.time() - t0:.0f} s, covered {(a[..., 3] > 0).mean():.0%}, mean {a[..., :3].mean((0, 1)).round(3)}", flush=True)
