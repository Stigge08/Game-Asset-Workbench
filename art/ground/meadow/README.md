# Meadow ground

Short meadow grass, thatch and soil. One seamless 3 m tile at 2048 pixels. The format is described in the [environment contract](../../../docs/environment-contract.md).

## Build

Run from the repository root. Blender is version 5.3.1. The shared bake code is the [ground template](../_template/README.md).

1. `blender -b --factory-startup --python art/ground/meadow/scripts/build.py -- art/ground/meadow/ground.json`: models the turf and bakes the maps. Add `--preview` for a quick draft.
2. `npm run ground:encode -- art/ground/meadow`: writes the package. The normal map takes a few minutes.

Preview: `npx vite --config workbench/vite.config.ts`, then open `/env.html?view=ground`.

## Provenance

Modelled and baked in this repository with Blender (GPL, free). No scans, photos or third-party assets.
