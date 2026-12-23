# Spruce

Norway spruce for a temperate mountain valley: three variants (17.5, 13 and 20.5 m) in one GLB. The format is described in the [environment contract](../../../docs/environment-contract.md).

## Build

Run from the repository root, in this order. Blender is version 5.3.1.

1. `blender -b --factory-startup --python art/trees/spruce/scripts/01_atlas.py -- art/trees/spruce/tree.json`: models needle sprays and bakes the leaf atlas.
2. The same with `02_bark.py`: bakes the bark.
3. The same with `03_tree.py`, adding `--views none` to skip the Blender renders: grows the variants and LODs.
4. `npm run tree:export -- art/trees/spruce --prepare`: writes the colours the next step reads.
5. `blender -b art/trees/spruce/source/tree.blend --python art/trees/spruce/scripts/04_impostor.py -- art/trees/spruce/tree.json`: bakes the far stand-in.
6. `npm run tree:export -- art/trees/spruce`: encodes the textures and writes the package. The needle texture takes the longest; `DRAFT=1` encodes fast for tests.

Preview: `npx vite --config workbench/vite.config.ts`, then open `/env.html?view=variants`.

## Settings

`tree.json` holds the shape of each variant, the spray layout and `impostorTone`, a small colour correction for the needles of the far stand-in: it lacks the bluish sky light between the boughs. `scripts/match-lods.mjs` measures the match.

## Provenance

Modelled and baked in this repository with Blender (GPL, free). No scans, photos or third-party assets.
