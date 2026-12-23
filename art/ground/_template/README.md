# Ground template

Shared code for every seamless ground texture in `art/ground/`. Version in `template.json`.

`ground.py` provides:

- `field()`, `sample()`, `smooth()`: noise that wraps at the tile edge.
- `make()`: turns vertices, colour and roughness into a mesh and repeats it 3 × 3, so shapes that cross an edge come back in on the other side.
- `finish()`: bakes the middle tile straight down in Cycles, evens out large bright and dark areas, and writes the images, three review pictures and `report.json` to the ground's `source/` folder.

## New ground

1. Create `art/ground/<name>/ground.json` (name, version, `tileMetres`, `seed`, `resolution`, `samples`) and `scripts/build.py`. The build script starts with `from ground import *`, places its meshes with `make()` and ends with `finish()`.
2. Preview at 1024 px: `blender -b --factory-startup --python art/ground/<name>/scripts/build.py -- art/ground/<name>/ground.json --preview`
3. Run it without `--preview`, then `npm run ground:encode -- art/ground/<name>` and `npm run validate`.

`--reuse-render` repeats only the image steps after the bake. The optional `post` block in `ground.json` overrides the `POST` settings at the top of `ground.py`, such as the reach and strength of contact shade.

## Changelog

- **1.0.0** (2026-12-23): extracted from `ground.meadow` 0.1.0.
  Proof: a full re-bake of the meadow differs from the shipped one by at most 1 of 255 in any pixel (mean 0.0).
