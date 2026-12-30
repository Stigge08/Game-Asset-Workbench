# equipment.parachute_generic

Square parachute with lines, pack and harness, used by both sides. Our own design. **Stage: finished, in `main`.** The owner approved the plain shape and the textures on 29 December 2026. The clips (`animations.male_operator` 1.11.0, stage `08n_parachute`) were approved on 30 December. So was the canopy on the ground.

- **Canopy:** 9 cells, 8.4 m along the cloth, 3.3 m deep, 5.6 m above the shoulders. Its origin lies between the shoulders where the risers are fixed. Front is +Z.
- **States:** `open`, `packed`, `half`, `turn_l`, `turn_r`, `flare`, and `bow_l`, `bow_r` (the handles only: halfway down the hands go out round the shoulders). All have the same vertices, lines included, so they can become shape keys.
- **Pack and harness:** the same vertices for every character in `fits`, laid on that one's clothes. Straps run under pouches that stand out far. After the canopy has come out, the lower half hangs open and empty.
- **On the ground:** the cloth falls in a Blender cloth simulation (`scripts/ground.py`, about 15 s, writes `source/ground_fall.npz`). `scripts/heap.py` makes three light meshes of it, with lines and straps, and keeps four moments of the fall as shape keys.

`equipment.json` holds all measures. `scripts/canopy.py` is the canopy, `scripts/harness.py` the pack and harness, `scripts/paint.py` paints the textures, `scripts/build.py` builds everything and makes the pictures:

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/build.py -- . 01 whole,wback rugged_operator   # tag, views, who wears it
```

Set `TEX=1` for the painted version and `SCHEME=olive` or `SCHEME=sand` for the side's colours.

- **Textures:** one 1024 sheet for canopy, lines, pack and harness, in `textures_master/`: colour (olive and sand), normal, and one for occlusion, roughness and metal. Darkness in corners and folds is in the vertex colours.
- **Gun:** during the jump the rifle hangs across the chest (`chest` in `equipment.json`).

## Package

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/ground.py -- .                    # the fall, once, or after a change to the canopy or `ground`
GROUND=1 TEX=1 "$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/build.py -- .    # pictures of the canopy on the ground
PACK=1 TEX=1 "$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/build.py -- .      # raw files, about 30 s
npm run equipment:export -- art/equipment/parachute_generic                                           # export/, no Blender needed
```

How to use it is in docs/asset-contract.md, section 13. See it on the characters at `/parachute.html` (`npm run dev`).

| Triangles | Level 0 | 1 | 2 |
|---|---|---|---|
| Canopy with lines | 3,988 | 1,700 | 324 |
| The same on the ground | 1,793 | 592 | 108 |
| Pack with harness, packed | 2,694 | 506 | 200 |
| The same, emptied | 2,360 | 458 | 204 |

**A new or changed outfit:** put the character in `fits` in `equipment.json` and make the package again. `ONLY=<character>` with `PACK=1` fits just that one and keeps the rest. Then `npm run equipment:check`: how far straps and pack get into what he carries. Straps follow the cloth, never stiff armour on the shoulder (`cloth_of` in `build.py`). The validator stops when a character's bones or version no longer match.

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy.
