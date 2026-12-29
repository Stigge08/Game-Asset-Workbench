# equipment.parachute_generic

Square parachute with lines, pack and harness, used by both sides. Our own design. **Stage: plain shape.** Textures, detail levels, clips and the package come after the owner's yes.

- **Canopy:** 9 cells, 8.4 m along the cloth, 3.3 m deep, 5.6 m above the shoulders. Its origin lies between the shoulders where the risers are fixed. Front is +Z.
- **States:** `open`, `packed`, `half`, `turn_l`, `turn_r`, `flare`. All have the same vertices, lines included, so they can become shape keys.
- **Pack and harness:** the same vertices for every character in `fits`, laid on that one's clothes. Straps run under pouches that stand out far. After the canopy has come out, the lower half hangs open and empty.

`equipment.json` holds all measures. `scripts/canopy.py` is the canopy, `scripts/harness.py` the pack and harness, `scripts/build.py` builds both and makes the pictures:

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/build.py -- . 01 whole,wback rugged_operator   # tag, views, who wears it
```

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy.
