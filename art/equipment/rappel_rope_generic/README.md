# equipment.rappel_rope_generic

Rope for sliding down from a helicopter, with its fastening, weighted end, a coil to kick out of the door, and a hook with a short sling for the man. Our own design, used by both sides. **Stage: in work.** The rope and the first three clips wait for the owner's approval; the clips for stopping, hanging, shooting, letting go and being hit come after that.

- **Rope:** dark, 4 cm thick, 20 m. It is drawn as repeating pieces, not with bones: all four ropes at once are one draw call for each kind of piece, they can hang in any curve, and shortening from the top is only drawing fewer pieces.
- **Helicopter:** nothing changed. The bar over the side door is a 68 mm steel tube on two solid arms and its eyes have a 56 mm opening: strong enough for four men, and the 12 mm snap link fits.
- **Hook:** goes on the rope at the man's belt. No new harness: a small clip sits on the front of his own belt. `npm run rope:export` measures where the belt is on each character.

`equipment.json` holds all measures. `scripts/build.py` builds the parts in Blender, `scripts/paint.mjs` paints the textures (Node, 1024 masters in `textures_master/`).

```sh
node scripts/paint.mjs                                                                                     # textures_master/
TEX=1 RAW=1 "$BLENDER" -b --factory-startup --python scripts/build.py -- . 02                              # source/, pictures, raw files
npm run rope:export -- art/equipment/rappel_rope_generic                                                   # export/, no Blender needed
```

How to use it is in docs/asset-contract.md, section 14. See it with four soldiers at `/rappel.html` (`npm run dev`).

| Triangles | Level 0 | 1 | 2 |
|---|---|---|---|
| Piece of rope (0.5 m, or 3 cm in the bends) | 24 | 12 | 6 |
| Snap link and eye | 1,184 | 208 | |
| Weighted end | 740 | 68 | |
| Coil | 6,002 | 1,212 | 192 |
| Hook, sling and belt clip | 1,488 | 284 | not drawn |

One material, textures 512 (colour, normal) and 256 (occlusion, roughness, metal).

## Provenance

Meshes, textures and clips are made in this repo by our own scripts (Blender, Node, sharp). The poses follow the drawings and text of the US Army's manual TC 21-24, *Rappelling* (1997, a public work of the US government), used as a reference only: <https://archive.org/download/MManuals/Tc21-24UsArmyRappelling1997.pdf>. Nothing from it is traced or shipped.
