# Hangar ship

The base of each side on the Ocean map. 180 m long, deck 40 m wide and 12 m over the water. Now a **first textures** (0.3.0).

- `ship.json`: name, version, changes.
- `scripts/build.py`: builds everything: three levels, walking surface and manifest. Sizes are at its top.
- `scripts/check_walk.py`: walks the walking surface like a soldier and fails if a place cannot be reached. Also prints how far it is.
- `scripts/sketch.py`: the first sketch. The layout has changed since, see `docs/hangar_ship_plan.jpg`.
- `scripts/ship-textures.ts` of the repo (`npm run ship:textures -- art/ships/hangar_ship_generic`): paints and packs the textures.
- `export/`: the package. How the game uses it: `docs/asset-contract.md`, section 17.

    blender -b --factory-startup --python scripts/build.py
    blender -b --factory-startup --python scripts/check_walk.py

Look at it and walk through it: `ship.html` in the workbench.

Made only by our own script. No outside data.
