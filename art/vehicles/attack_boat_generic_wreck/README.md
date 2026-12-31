# vehicle.attack_boat_generic_wreck

The burnt-out version of [attack_boat_generic](../attack_boat_generic/README.md): hit in the right side and through the wheelhouse, burnt from the engines to the turret, lying on its left side. It has the same origin, scale, bone names and bone places, so a game can hide one and show the other in the same frame. **Stage: done, approved 31 December 2026.**

| | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 44,318 | 14,662 | 3,913 | 45,000 / 15,000 / 4,000 |
| Largest texture | 1024 | 512 | 256 | 1024 / 1024 / 512 |

- **Loose parts:** the turret with both cannons (`turret`, 1,500 kg), the roof gun with its ring and shields (`mg_ring`), the radar (`radar`), the engine cover (`cover`), the rear door (`door_rear`) and a side plate (`plate_r2`). Each has a mass and a physics box in the manifest. The cover and the plate have bones of their own that the intact boat lacks.
- **Resting pose:** 20° over on its left side, the same with and without the loose parts. It is for flat or evenly sloped ground.
- **On the water:** it no longer floats. Let it sink and use the same pose on the bottom. How fast it sinks is the game's choice.
- **Collision boxes:** its own set, without the turret.
- **Fire and smoke:** the game adds them at the `effects` points: both engines, the cabin, the turret well and the hit. The textures do not glow.

The [asset contract, section 10](../../../docs/asset-contract.md#10-vehicles-draft) describes the `wreck` record.

**Try it:** `npm run dev`, open /boat.html, choose the attack boat and press B.

## Build

There are no scripts here. `vehicle.json` extends the intact boat's and adds a `wreck` record; the shape is in the boat's `scripts/wreck.py`, the paint in `scripts/paint_wreck.py`. Run from this folder with `BLENDER` set:

```sh
"$BLENDER" -b --factory-startup --python ../attack_boat_generic/scripts/build_vehicle.py -- .   # shape
ASSET_DIR="$PWD" bash ../_template/stages/textures.sh bake    # leave out "bake" if only the paint changed
ASSET_DIR="$PWD" bash ../_template/stages/package.sh          # LOD0-2 and manifest -> export/
cd .. && bash _template/stages/wreck_views.sh attack_boat_generic_wreck 02 _final       # review renders
```

`mirror` is empty here: a mirrored hull would show the left side's paint round the hole on the right.

## Known gaps

- Texture density is about 35 texels per metre, so the surface looks soft from close by.

## Provenance

Made by our own scripts with Blender 5.3.1 and numpy. Textures are procedural. No reference photos were used.
