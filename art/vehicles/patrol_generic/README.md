# vehicle.patrol_generic

A generic, unbranded 4x4 patrol truck: four doors, open cargo bed, roof turret ring. 5.35 m long, 2.27 m wide, 1.95 m to the roof, 3.30 m wheelbase.

References: `Image Reference Library/Vehicles/Patrol 4x4/` (look only, never traced or shipped).

## Build

```sh
export BLENDER=/path/to/blender
bash art/vehicles/patrol_generic/scripts/build.sh     # stage 01, then all review renders
npm run vehicle-check                                 # drives the course, no browser
"$BLENDER" -b art/vehicles/patrol_generic/source/patrol_generic_blockout.blend --python art/vehicles/patrol_generic/scripts/clearance.py -- art/vehicles/patrol_generic   # tyres against body and arms at full lock
npm run dev                                           # then open /drive.html
```

| File | Purpose |
|---|---|
| `vehicle.json` | Sizes, suspension geometry, colours and tuning |
| `scripts/01_blockout.py` | Rig, blockout meshes, export and manifest |
| `scripts/suspension.py` | Double-wishbone kinematics table |
| `scripts/vehicle_lib.py`, `render.py` | Mesh, rig and export helpers; review renders |

## Design decisions

- **Suspension:** independent double wishbones with coilovers on all four corners, 10 cm up and 14 cm down. The references show none, so this is our own design. The wheel arches are about 4 cm higher than the references to make room.
- **Chassis rails** kick up over both axles so the driveshafts pass underneath.
- **Steering:** 34° mean lock (inner wheel 40°, outer 30°), 12.8 m turning circle. `clearance.py` checks the tyre meshes against the body and arms at full lock through the whole travel.
- **Landings:** bump stops and tyres absorb the impact instead of returning it, so the truck dips once and settles (`vehicle-check` measures it).
- **Coils** sit 9 cm to the cabin side of each axle, clear of the driveshafts and inside a wide upper arm.
- **Glass** has a dark outer face and a clear inner face (one-sided materials), so windows read dark from outside and people inside can see out. The turret shield is the exception: dark on both faces, to be checked from the gunner's view in stage 3.
- **Turret:** rotating ring and shield with an empty weapon mount (`socket_turret_weapon`). The gun will be a separate asset.
- **Masses and tuning** are estimates for a truck this size, tuned by eye and by `vehicle-check`.

## Stages

| Stage | State |
|---|---|
| 1 Setup: contract, validator, references | Done |
| 2 Moving blockout | Approved |
| 3 Seat check: operator in driver, passenger and gunner seats | In progress |
| 4 Exterior · 5 Wheels and underbody · 6 Interior · 7 Textures (desert, woodland) · 8 LODs, export and release | Later |
| Operator enter, seated and exit animation | Later, as real clips in `animations.male_operator`. The door swing, handles, steps, grab points and seats are placed for it |

## Known gaps in the blockout

Flat colours, LOD0 only, simple interior. Seat and hand positions are unconfirmed until a character sits in them.
