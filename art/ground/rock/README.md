# Rock ground

Weathered grey rock, broken along joints, for cliffs, steep slopes and outcrops. One seamless 5 m tile at 2048 pixels. The format and the slope shader are described in the [environment contract](../../../docs/environment-contract.md).

## Build

Run from the repository root. Blender is version 5.3.1. The shared bake code is the [ground template](../_template/README.md).

1. `blender -b --factory-startup --python art/ground/rock/scripts/build.py -- art/ground/rock/ground.json`: models the rock and bakes the maps. Add `--preview` for a quick draft.
2. `npm run ground:encode -- art/ground/rock`: writes the package.

Preview: `npx vite --config workbench/vite.config.ts`, then open `/env.html?view=cliff`, `cliffnear` or `rockflat`.

## Provenance

Modelled and baked in this repository with Blender (GPL, free). No scans, photos or third-party assets.
