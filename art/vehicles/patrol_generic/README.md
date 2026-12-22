# vehicle.patrol_generic

A generic, unbranded 4x4 patrol truck: four doors, open cargo bed, roof turret ring. 5.35 m long, 2.27 m wide, 1.95 m to the roof, 3.30 m wheelbase.

References: `Image Reference Library/Vehicles/Patrol 4x4/` (look only, never traced or shipped).

## Build

```sh
export BLENDER=/path/to/blender
bash art/vehicles/patrol_generic/scripts/build.sh     # stage 01, then all review renders
npm run vehicle-check                                 # drives the course, no browser
"$BLENDER" -b art/vehicles/patrol_generic/source/patrol_generic_blockout.blend --python art/vehicles/patrol_generic/scripts/clearance.py -- art/vehicles/patrol_generic   # tyres against body and arms at full lock
bash art/vehicles/patrol_generic/scripts/seat_check.sh [render]   # the operator in every seat: overlaps, clearance, reach, view
npm run dev                                           # then open /drive.html
```

| File | Purpose |
|---|---|
| `vehicle.json` | Sizes, suspension geometry, colours and tuning |
| `scripts/01_blockout.py` | Rig, blockout meshes, export and manifest |
| `scripts/suspension.py` | Double-wishbone kinematics table |
| `scripts/seat_check.py`, `seat_check.sh`, `unpack.mjs` | Seats a shipped character and measures the fit; poses are `seating` in `vehicle.json` |
| `scripts/vehicle_lib.py`, `render.py` | Mesh, rig and export helpers; review renders |

## Design decisions

- **Suspension:** independent double wishbones with coilovers on all four corners, 10 cm up and 14 cm down. The references show none, so this is our own design. The wheel arches are about 4 cm higher than the references to make room.
- **Chassis rails** kick up over both axles so the driveshafts pass underneath.
- **Steering:** 34° mean lock (inner wheel 40°, outer 30°), 12.8 m turning circle. `clearance.py` checks the tyre meshes against the body and arms at full lock through the whole travel.
- **Landings:** bump stops and tyres absorb the impact instead of returning it, so the truck dips once and settles (`vehicle-check` measures it).
- **Coils** sit 9 cm to the cabin side of each axle, clear of the driveshafts and inside a wide upper arm.
- **Glass** has a dark outer face and a clear inner face (one-sided materials), so windows read dark from outside and people inside can see out. The turret shield uses the same glass.
- **Turret:** rotating ring and shield with an empty weapon mount (`socket_turret_weapon`). The gun will be a separate asset.
- **Seats** are placed for a 183 cm man in a plate carrier and helmet: 8 cm from helmet to roof, and backrests set back for the rear plate. The rear seats are tight, with 2 to 3 cm from the knees to the front backrest.
- **Gunner** stands on a 5 cm step on the cab floor, half sitting in a sling that hangs from the turret ring. `seat_gunner` turns with the turret.
- **Masses and tuning** are estimates for a truck this size, tuned by eye and by `vehicle-check`.

## Stages

| Stage | State |
|---|---|
| 1 Setup: contract, validator, references | Done |
| 2 Moving blockout | Approved |
| 3 Seat check: operator in driver, passenger, rear and gunner seats | Approved |
| 4 Exterior | In progress |
| 5 Wheels and underbody · 6 Interior · 7 Textures (desert, woodland) · 8 LODs, export and release | Later |
| Operator enter, seated and exit animation | Later, as real clips in `animations.male_operator`. The door swing, handles, steps, grab points and seats are placed for it |

## Known gaps in the blockout

Flat colours, LOD0 only, simple interior. Seats, wheel, pedals and gunner stance are confirmed with `seat_check.py`; the door-side `entry_`, `handle_`, `step_` and `grab_` points are confirmed when the enter and exit clips are made. The gunner is checked facing forward only.
