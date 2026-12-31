# vehicle.amphib_transport_generic_wreck

The burnt-out version of [amphib_transport_generic](../amphib_transport_generic/README.md): hit in the right side between the wheels, burnt from the engines to the bow, with its ramp fallen open. It has the same origin, scale, bone names and bone places, so a game can hide one and show the other in the same frame.

| | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 42,745 | 14,498 | 3,898 | 45,000 / 15,000 / 4,000 |
| Largest texture | 1024 | 512 | 256 | 1024 / 1024 / 512 |

- **Loose parts:** the roof gun with its shields (`turret`), the right engine cover (`cover_r`), two side plates (`plate_r0`, `plate_r1`) and the rear right wheel (`wheel_rr`). Each has a mass and a physics box in the manifest. The cover and the plates have bones of their own that the intact transport lacks.
- **Resting poses:** one with every part attached, one after the loose parts have left. Both are for flat or evenly sloped ground, where the end of the ramp touches down.
- **On the water:** nothing floats any more. Let it sink and use the same resting pose on the bottom. How fast it sinks is the game's choice.
- **Collision boxes:** its own set, with the ramp open and without the gun.
- **Fire and smoke:** the game adds them at the `effects` points. The textures do not glow.

The [asset contract, section 10](../../../docs/asset-contract.md#10-vehicles-draft) describes the `wreck` record.

**Try it:** `npm run dev`, open /boat.html and press B, on land or on the water.

## Build

There are no scripts here. `vehicle.json` extends the transport's and adds a `wreck` record. Run from this folder with `BLENDER` set:

```sh
"$BLENDER" -b --factory-startup --python ../amphib_transport_generic/scripts/build_vehicle.py -- .   # shape and resting poses
ASSET_DIR="$PWD" bash ../_template/stages/textures.sh bake    # leave out "bake" if only the paint changed
ASSET_DIR="$PWD" bash ../_template/stages/package.sh          # LOD0-2 and manifest -> export/
cd .. && bash _template/stages/wreck_views.sh amphib_transport_generic_wreck 02 _final       # review renders
```

`texture` in `vehicle.json` repeats the transport's settings with `mirror` empty: a mirrored hull would show the clean left side's paint round the hole on the right.

## Known gaps

- Texture density is about 45 texels per metre, so the surface looks soft from close by.
- The well floor has ash but no debris, and the open engine bay is simple.

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy. Textures are procedural. No reference photos were used.
