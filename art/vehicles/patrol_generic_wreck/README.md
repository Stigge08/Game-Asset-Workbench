# vehicle.patrol_generic_wreck

The burnt-out version of [patrol_generic](../patrol_generic/README.md). It has the same origin, scale, bone names and bone places, so a game can hide one and show the other in the same frame.

| | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 44,915 | 14,426 | 3,600 | 45,000 / 15,000 / 4,000 |
| Draw calls | 1 | 1 | 1 | 1 |
| Largest texture | 1024 | 512 | 256 | 1024 / 1024 / 512 |

- **Loose parts:** hood, four doors, front right and rear left wheel. Each has a mass and a physics box in the manifest.
- **Resting poses:** one with every part attached, one after the loose parts have left.
- **Fire and smoke:** the game adds them at the `effects` points. The textures do not glow.

The [asset contract, section 10](../../../docs/asset-contract.md#10-vehicles-draft) describes the `wreck` record.

**Try it:** `npm run dev`, open /drive.html and press B.

## Build

There are no scripts here. `vehicle.json` extends the truck's and adds a `wreck` record, and the truck's scripts and the [vehicle template](../_template/README.md) do the rest. Run from this folder with `BLENDER` set:

```sh
"$BLENDER" -b --factory-startup --python ../patrol_generic/scripts/build_vehicle.py -- .   # shape and resting poses
ASSET_DIR="$PWD" bash ../_template/stages/textures.sh bake    # leave out "bake" if only the paint changed
ASSET_DIR="$PWD" bash ../_template/stages/package.sh          # LOD0-2 and manifest -> export/
cd .. && bash _template/stages/wreck_views.sh patrol_generic_wreck 02 _final                 # review renders
```

## Known gaps

- Texture density is about 73 texels per metre, so the surface looks soft from close by. Judge it in the game's lighting before spending more on it.
- In LOD2 a thrown rim can appear to float up to 8 cm when it lies on one side, because the flange is simplified away.
- On sharp dips the body can touch or enter the ground: the resting poses assume flat or evenly sloped ground.

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy. Textures are procedural. Reference images were only looked at.
