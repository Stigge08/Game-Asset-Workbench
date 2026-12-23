# Weapon template

Shared scripts for every weapon. An asset folder holds only what makes that weapon different.

| File | Holds |
|---|---|
| `<weapon>/weapon.json` | id, slot, materials, node frames (mm from the grip) and close-up views |
| `<weapon>/model.py` | `build(k)`: the weapon's parts, made with the kit |
| `_template/stages/kit.py` | modelling kit: turned, extruded and swept parts, cuts, chamfers, nodes |
| `_template/stages/01_model.py` | builds the model and renders the review views |

`model.py` is built twice: `hi` with every small part and round edges, for the bake, and `lo` for the runtime mesh. Give a part that only the bake needs an `if k.hi:`, and set round counts with `k.seg(hi, lo)`.

```
WEAPON=rifle_generic blender -b --factory-startup --python-exit-code 1 --python art/weapons/_template/stages/01_model.py
```

`DETAIL=lo` builds the runtime mesh, `VIEWS=ref,right` limits the renders, `NO_RENDER=1` skips them, and `ENGINE=CYCLES` renders slower with rounded edges in the shading. The stage reports open edges; a finished part has none.

Node names and frames in `weapon.json` are the interface to the character clips. Changing one means new clips (asset contract, *Weapon nodes*).

Status: only stage 01 exists. UV and bake, textures, and LODs with export follow. Until then the shipped packages come from the blockout scripts (`<weapon>/scripts/build.py` and `_shared/weapon_lib.py`).
