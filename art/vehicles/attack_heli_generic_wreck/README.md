# vehicle.attack_heli_generic_wreck

The shot-down, burnt-out version of [attack_heli_generic](../attack_heli_generic/README.md). It has the same origin, scale, bone names and bone places, so a game can hide one and show the other in the same frame.

| | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 42,153 | 13,998 | 3,695 | 45,000 / 15,000 / 4,000 |
| Draw calls | 1 | 1 | 1 | 1 |
| Largest texture | 1024 | 1024 | 512 | 1024 / 1024 / 512 |
| File | 1.52 MB | 0.56 MB | 0.18 MB | 3 MB in all |

- **Loose parts:** both canopies, two rotor blades, three rocket pods, the right wheel, and the whole tail with its rotor (on the `tail_rotor` bone). Each has a mass and a physics box in the manifest.
- **Resting poses:** one with every part attached, one after the loose parts have left. The two blades that stay on hang down to the ground, shaped for flat ground.
- **Collision:** its own boxes in the manifest, because it lies on its belly.
- **Fire and smoke:** the game adds them at the `effects` points: both engines, fuel, cockpit and the break at the tail. The textures do not glow.

The [asset contract, section 10](../../../docs/asset-contract.md#10-vehicles-draft) describes the `wreck` record.

**Try it:** `npm run dev`, open /fly.html and press B, on the ground or in the air.

## Build

There are no scripts here. `vehicle.json` extends the helicopter's and adds a `wreck` record. The helicopter's `wreck.py` and `paint_wreck.py` and the [vehicle template](../_template/README.md) do the rest. Run from this folder with `BLENDER` set:

```sh
"$BLENDER" -b --factory-startup --python ../attack_heli_generic/scripts/build_vehicle.py -- .   # shape and resting poses
ASSET_DIR="$PWD" bash ../_template/stages/textures.sh bake    # leave out "bake" if only the paint changed
ASSET_DIR="$PWD" bash ../_template/stages/package.sh          # LOD0-2 and manifest -> export/
cd .. && bash _template/stages/wreck_views.sh attack_heli_generic_wreck 08 _final            # review renders
```

## Known gaps

- One 1024 sheet covers a 13 m aircraft, about 55 texels per metre, so it looks soft from close by.
- The body slumps only a little; from the side the outline is still close to the intact one.
- The kinked gun barrel and the split fuel tank are hard to see.
- On sharp dips the body and the hanging blades can enter the ground: the poses assume flat or evenly sloped ground.

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy. Textures are procedural. Reference images were only looked at.
