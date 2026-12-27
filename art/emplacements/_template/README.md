# Fixed gun template

Shared scripts for guns bolted to a floor (asset contract, section 12). Version in `template.json`: 1.0.0 (2026-12-26), the guns of the bases and the sentry gun.

| File | Holds |
|---|---|
| `<gun>/emplacement.json` | id, version, materials, nodes and their parents, joint ranges, detail levels, review views. `variants.wreck` lists what differs in the destroyed gun |
| `<gun>/model.py` | `build(k)`: the parts, made with the weapon kit. `k.variant == "wreck"` tears and bends them |
| `stages/fixed.py` | foot plate, gussets, bolts, tubes; `warp`, `split`, `hole` and `drop` for damage |
| `stages/build.sh <gun> [wreck] [from stage]` | shape, runtime mesh, bakes and paint, with the stages of the weapon template |
| `stages/package.py -- <gun>` | three detail levels of both states and the manifest |

Guns are built at a tenth of their size, so one millimetre of the weapon kit is one centimetre here and the weapon painter's wear has the right size. `package.py` gives them their real size. A small gun is built at its real size instead: `"scale": 1` in its `emplacement.json` (default 10). `footRadiusM` is the room its foot takes.

```
BLENDER=... bash art/emplacements/_template/stages/build.sh aa_gun_generic ""
BLENDER=... bash art/emplacements/_template/stages/build.sh aa_gun_generic wreck
blender -b --factory-startup --python-exit-code 1 --python art/emplacements/_template/stages/package.py -- aa_gun_generic
```

`motion.py -- <gun> [wreck]` turns the runtime mesh through its joint ranges and names the parts that start to touch.
