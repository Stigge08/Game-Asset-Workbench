# Plant template

Shared code for all bushes and ground plants in `art/plants/`. Version in `template.json`. Format: docs/environment-contract.md §3.

`plant.py` puts all plants of a landscape on one leaf sheet and one material:

- `Item`: a place on the sheet for one leaf, branch end or far view, in eighths of the sheet.
- `sheet()`: bakes leaves that were modelled in metres, then traces a close outline of each. Cards are cut to it, so little empty area is drawn.
- `Build.card()` and `Build.stem()`: add a bent leaf card or a stem, with shade, wind and soft normals.
- `finish()`: makes the levels, the far cards, the shadow shapes and `source/`.

## New plant or family

1. Add the plant to `plant.json`: `kind` (`bush` or `ground`), `species`, `seed` and size.
2. In `scripts/build.py`, give it free places on the sheet, draw its leaf in `draw()`, and write a function that returns `build(level)`.
3. `blender -b --factory-startup --python art/plants/<name>/scripts/build.py -- art/plants/<name>/plant.json`. Add `--keep-sheet` when only shapes changed.
4. `npm run plant:export -- art/plants/<name>` (`DRAFT=1` encodes fast for tests), then `npm run validate`.
5. Look at them in `/env.html?view=plants`, `bush`, `fern`, `plantlods`, `plantswitch` and `plantfar`.

## Changelog

- **1.0.0** (2026-12-23): first version, used by `plant.valley`.
