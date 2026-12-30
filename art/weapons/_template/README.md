# Weapon template

Shared scripts for every weapon (`template.json` holds the version). An asset folder holds only what makes that weapon different.

| File | Holds |
|---|---|
| `<weapon>/weapon.json` | id, version, slot, materials and their surface, sizes for small weapons (`wear_mm`, `mottle_mm`, `cage_mm`), node frames (mm from the grip), texel factors, close-up views, manifest fields |
| `<weapon>/model.py` | `build(k)`: the weapon's parts, made with the kit |
| `_template/stages/kit.py` | modelling kit: turned, extruded and swept parts, printed text, cuts, chamfers, nodes |
| `_template/stages/parts.py` | parts shared by the long guns, on the medium slot's bore and sight line |
| `_template/outlines/` | side-view drawings of new weapons (`node art/weapons/_template/outlines/class_guns.mjs <out.png>`) |
| `_template/stages/common.py` | paths, model build and the review renders |

`model.py` is built twice: `hi` with every small part and round edges, for the bake, and `lo` for the runtime mesh. Give a part that only the bake needs an `if k.hi:`, and set round counts with `k.seg(hi, lo)`.

## Stages

| Stage | Does |
|---|---|
| `01_model.py` | builds the detailed model and renders it (`DETAIL=lo` builds the runtime one). Reports open edges; a finished part has none |
| `02_runtime.py` | runtime mesh: removes faces nobody can see, lays out one atlas, joins the parts to one mesh per moving node |
| `03_bake.py` | bakes normals, occlusion, edges and cavities, material index, position. `MAPS=ao,wear` limits it, `SIZE=512` is a quick draft |
| `04_texture.py` | paints colour, roughness, metal and fine relief from the baked maps, and renders the result |
| `05_export.py` | writes both detail levels and the manifest, and renders the simplified level as it ships |

```
WEAPON=rifle_generic blender -b --factory-startup --python-exit-code 1 --python art/weapons/_template/stages/01_model.py
```

Run them in order. `VIEWS=ref,right` limits the renders and `NO_RENDER=1` skips them. A change to `weapon.json` materials only needs stages 04 and 05; a change to the shape needs all of them. Bake occlusion at `SIZE=1024`, the material index at 4096 when a material has `print`, and the rest at 2048: stage 04 takes the largest bake it finds for each map. Delete `source/maps/` after a shape change, so an old bake is not used.

A gun with a `places.json` (where the flashlight hangs) needs `npm run places -- <weapon>` after stage 05.

## Rules

- **Nodes.** Names and frames in `weapon.json` are the interface to the character clips. Changing one means new clips (asset contract, *Weapon nodes*).
- **Moving parts.** Give a part its node (`node="magazine"`). Parts on one node neither hide nor darken parts on another, so nothing is missing when the part moves.
- **Lenses.** Nodes listed in `glass` get their own small meshes with the glass material.
- **Detail levels.** `<name>_close.glb` is for first person, `<name>.glb` for everyone else. Both share the atlas layout; the second is simplified to the budget.

Status: the carbine, the pistol, the three class guns (medic, support, recon), the rocket launcher and the grenade launcher are built with this template. The hand grenade still comes from its blockout script (`<weapon>/scripts/build.py` and `_shared/weapon_lib.py`).
