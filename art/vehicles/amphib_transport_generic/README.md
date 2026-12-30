# vehicle.amphib_transport_generic

Amphibious transport for ten: a driver, a machine gunner on the roof and eight passengers in an open well. Drives on land and floats with its wheels pulled up. Our own fictional design: no real type, maker or marking. Shape and textures are approved. Pictures: [sketch](../../../docs/boats/amphibious_transport_sketch.jpg), [textures](../../../docs/boats/amphibious_transport_textures.jpg).

| | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 83,190 | 33,998 | 8,000 | 100,000 / 35,000 / 8,000, plus the flat tyres |
| Largest texture | 2048 | 1024 | 512 | 2048 / 1024 / 512 |

The package is 4.6 MB. The burnt-out version is [amphib_transport_generic_wreck](../amphib_transport_generic_wreck/README.md).

**Try it:** `npm run dev`, open /boat.html. It drives on land, swims, and blows up with B.

- **Size:** 9.3 m long with its jets, 3.2 m wide (3.4 over the rubber strakes), roof 2.86 m.
- **Origin:** on the ground halfway between the axles. Front is +Z. Still water stands 1.12 m above it.
- **People:** the passengers face each other, four a side (`seat_l1`..`l4`, `seat_r1`..`r4`, front seat last). They leave over the bow ramp.

| Moving part | Bones | Range |
|---|---|---|
| Ramp | `ramp`, with the rams `ram_*` and `ram_rod_*` that point at each other | 0 shut, 47.5° level with the floor, 75.4° on the ground |
| Wheels | `carrier_<c>` (up and down) > `upright_<c>` (steers) > `wheel_<c>` | 12 cm down, 15 cm up; 45 cm up for the water. All four steer 16°, the rear pair the other way |
| Water jets | `jet_l`, `jet_r` > `jet_*_bucket` | 25° to each side; the scoop swings down 70° for going astern |
| Roof gun | `turret` > `mg_yaw` > `mg_pitch` | as on the patrol truck |
| Aerials | `antenna_1`, `antenna_2`, each with `_2` to `_5` | bend while driving |

```
bash art/vehicles/_template/stages/build.sh art/vehicles/amphib_transport_generic 01 hero,open rear34,well
"$BLENDER" -b art/vehicles/amphib_transport_generic/source/amphib_transport_generic.blend --python art/vehicles/_template/stages/motion_check.py -- art/vehicles/amphib_transport_generic
ASSET_DIR=art/vehicles/amphib_transport_generic bash art/vehicles/_template/stages/seat_check.sh
ASSET_DIR=art/vehicles/amphib_transport_generic bash art/vehicles/_template/stages/textures.sh bake    # leave out "bake" if only the paint changed
ASSET_DIR=art/vehicles/amphib_transport_generic bash art/vehicles/_template/stages/package.sh          # LOD0-2 and manifest -> export/
```

`scripts/hull.py` holds the hull, ramp, deck and stern, `well.py` the passengers' space, `cab.py` the cab, `running.py` the wheels, `paint.py` the textures, `lods.py` what each level keeps, `wreck.py` and `paint_wreck.py` the burnt-out version. The roof gun, wheels, jets and boat fittings come from the template.

**Known contact:** the cradle and tray of the shared roof gun touch its own fork at some angles, as on the truck.

**Not tested yet:** seats `l2`-`l4` and `r1`-`r3` with a character (driver, gunner, `l1` and `r4` fit), and the package in the game or another scene.

## Provenance

Made by our own scripts with Blender 5.3.1. No reference photos were used.
