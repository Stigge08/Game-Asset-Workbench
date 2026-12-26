# vehicle.tank_generic_wreck

The blown-up, burnt-out version of [tank_generic](../tank_generic/README.md). It has the same origin, scale, bone names and bone places, so a game can hide one and show the other in the same frame.

| | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 43,691 | 14,642 | 3,799 | 45,000 / 15,000 / 4,000 |
| Draw calls | 1 | 1 | 1 | 1 |
| Largest texture | 1024 | 1024 | 512 | 1024 / 1024 / 512 |
| File | 1.70 MB | 0.61 MB | 0.19 MB | 3 MB in all |

- **What happened to it:** a round hole in the right side, the ammunition blew the turret off its ring. The turret lies across the hull with the gun resting on the edge. The right track has snapped and lies on the ground.
- **Loose parts:** the turret (its gun and the loader's hatch go with it), two hatches, three side plates and two road wheels. Each has a mass and a physics box in the manifest.
- **Throwing the turret** is the game's choice. Left alone, it lies on the hull. Thrown, it shows the open ring and the inside.
- **Collision:** its own boxes for the hull, the turret and the gun, because the turret has moved.
- **Fire and smoke:** the game adds them at the `effects` points: engine, turret ring, ammunition, driver's hatch and the hit. The textures do not glow.

The [asset contract, section 10](../../../docs/asset-contract.md#10-vehicles-draft) describes the `wreck` record.

**Try it:** `npm run dev`, open /tank.html and press B.

## Build

There are no scripts here. `vehicle.json` extends the tank's and adds a `wreck` record. The tank's `wreck.py` and `paint_wreck.py` and the [vehicle template](../_template/README.md) do the rest. Run from this folder with `BLENDER` set:

```sh
"$BLENDER" -b --factory-startup --python ../tank_generic/scripts/build_vehicle.py -- .   # shape and resting poses
ASSET_DIR="$PWD" bash ../_template/stages/textures.sh bake    # leave out "bake" if only the paint changed
ASSET_DIR="$PWD" bash ../_template/stages/package.sh          # LOD0-2 and manifest -> export/
cd .. && bash _template/stages/wreck_views.sh tank_generic_wreck 02 _final            # review renders
```

## Known gaps

- One 1024 sheet covers the whole tank, about 65 texels per metre, so it looks soft from close by.
- The snapped track is shaped for flat ground.

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy. Textures are procedural. Reference images were only looked at.
