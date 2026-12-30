"""Finished blocks as source/blocks_raw.glb, which scripts/building-export.ts packs: nodes <block>_whole and <block>_far, materials `solid` and `glass`, no textures inside.

    blender -b --factory-startup --python art/buildings/village/scripts/export.py

Attributes: _SURFACE (which surface a face shows; + 16 on parts that move, whose weathering must stay with them; + 32 on gables, whose pattern shifts with the block's place), COLOR_0 (shade, room, wear) and TEXCOORD_0 (3 m per unit).
The game's one material mixes the surfaces from them; workbench/src/houses.ts is the reference.
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import finished as F

bpy.ops.wm.read_factory_settings(use_empty=True)
out = F.HERE / "source"; out.mkdir(exist_ok=True)
solid, glass = bpy.data.materials.new("solid"), bpy.data.materials.new("glass")
grey = json.loads((F.HERE / "greybox/blocks.json").read_text()); report = {}
for name, me in F.build().items():
    if name.endswith("_damaged"):                          # on hold: the game breaks whole walls itself
        continue
    s = [round(v.value) for v in me.attributes["_SURFACE"].data]; me.attributes.remove(me.attributes["_SURFACE"])
    a = me.attributes.new("_SURFACE", "FLOAT", "CORNER"); a.data.foreach_set("value", [float(s[p.index] + (16 if "_leaf" in name else 32 if "gable" in name and s[p.index] < 2 else 0)) for p in me.polygons for _ in p.vertices])
    me.materials.append(solid); me.materials.append(glass); me.polygons.foreach_set("material_index", [int(v == F.GLASS) for v in s])
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))
    c = [v.co for v in me.vertices]; report[name] = {"triangles": sum(len(p.vertices) - 2 for p in me.polygons), "min": [round(min(v[i] for v in c), 3) for i in range(3)], "max": [round(max(v[i] for v in c), 3) for i in range(3)]}
bpy.ops.export_scene.gltf(filepath=str(out / "blocks_raw.glb"), export_format="GLB", export_yup=True, export_animations=False, export_attributes=True, export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False)
for n, r in report.items():
    print("EXPORT", n, r)
turn = {k: {"block": b, "hinge": [round(x, 3), 0, round(-y, 3)], "opensDegrees": d, "besideSideWallDegrees": e} for k, (b, (x, y), d, e) in F.LEAVES.items()}
(out / "leaves.json").write_text(json.dumps({"note": "glTF axes, metres; hinge in the block's space, turned about +Y, counterclockwise from above", "leaves": turn}, indent=1) + "\n", encoding="utf-8", newline="\n")
burst = F.window_break()
(out / "window_break.json").write_text(json.dumps({k: v for k, v in burst.items() if k != "pieces"}, indent=1)[:-2] + ',\n "pieces": [\n  ' + ",\n  ".join(json.dumps(p) for p in burst["pieces"]) + "\n ]\n}\n", encoding="utf-8", newline="\n")
