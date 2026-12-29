# equipment.parachute_generic

Square parachute with lines, pack and harness, used by both sides. Our own design. **Stage: textures.** The owner approved the plain shape on 29 December 2026. Detail levels, the package and clips come after the owner's yes to the textures.

- **Canopy:** 9 cells, 8.4 m along the cloth, 3.3 m deep, 5.6 m above the shoulders. Its origin lies between the shoulders where the risers are fixed. Front is +Z.
- **States:** `open`, `packed`, `half`, `turn_l`, `turn_r`, `flare`. All have the same vertices, lines included, so they can become shape keys.
- **Pack and harness:** the same vertices for every character in `fits`, laid on that one's clothes. Straps run under pouches that stand out far. After the canopy has come out, the lower half hangs open and empty.

`equipment.json` holds all measures. `scripts/canopy.py` is the canopy, `scripts/harness.py` the pack and harness, `scripts/paint.py` paints the textures, `scripts/build.py` builds everything and makes the pictures:

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/build.py -- . 01 whole,wback rugged_operator   # tag, views, who wears it
```

Set `TEX=1` for the painted version and `SCHEME=olive` or `SCHEME=sand` for the side's colours.

- **Textures:** one 1024 sheet for canopy, lines, pack and harness, in `textures_master/`: colour (olive and sand), normal, and one for occlusion, roughness and metal. Darkness in corners and folds is in the vertex colours.
- **Gun:** during the jump the rifle hangs across the chest (`chest` in `equipment.json`).

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy.
