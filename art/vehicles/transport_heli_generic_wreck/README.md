# vehicle.transport_heli_generic_wreck

The shot-down, burnt-out version of [transport_heli_generic](../transport_heli_generic/README.md). It has the same origin, scale, bone names and bone places, so a game can hide one and show the other in the same frame.

| | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 43,968 | 14,000 | 3,697 | 45,000 / 15,000 / 4,000 |
| Largest texture | 1024 | 1024 | 512 | 1024 / 1024 / 512 |
| File | 1.39 MB | 0.53 MB | 0.17 MB | 3 MB in all |

- **Loose parts:** both side doors, the ramp, two blades of the front rotor, the left wheel, and the whole tail with the rear rotor (on the `rotor_rear_tilt` bone). Each has a mass and a physics box in the manifest.
- **Resting poses:** one with every part attached, one after the loose parts have left. The two front blades that stay on hang down to the ground, shaped for flat ground.
- **Collision:** its own boxes in the manifest, because it lies on its belly.
- **Fire and smoke:** the game adds them at the `effects` points: hold, fuel, cockpit, front rotor and the break at the tail. The textures do not glow.

The [asset contract, section 10](../../../docs/asset-contract.md#10-vehicles-draft) describes the `wreck` record.

## Build

There are no scripts here. `vehicle.json` extends the helicopter's and adds a `wreck` record. The helicopter's `wreck.py` and `paint_wreck.py` and the [vehicle template](../_template/README.md) do the rest. Run from this folder with `BLENDER` set:

```sh
"$BLENDER" -b --factory-startup --python ../transport_heli_generic/scripts/build_vehicle.py -- .   # shape and resting poses
ASSET_DIR="$PWD" bash ../_template/stages/textures.sh bake    # leave out "bake" if only the paint changed
ASSET_DIR="$PWD" bash ../_template/stages/package.sh          # LOD0-2 and manifest -> export/
```

## Known gaps

- One 1024 sheet covers an aircraft of 18 m, so it looks soft from close by, and the lines between the metal sheets are faint.
- The window guns are only in LOD0.
- On sharp dips the body and the hanging blades can enter the ground: the poses assume flat or evenly sloped ground.

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy. Textures are procedural. Reference images were only looked at.
