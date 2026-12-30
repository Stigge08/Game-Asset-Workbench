# vehicle.patrol_generic

A generic, unbranded 4x4 patrol truck: four doors, open cargo bed, roof turret ring. 5.35 m long, 2.27 m wide, 1.95 m to the roof, 3.30 m wheelbase.

References: `Image Reference Library/Vehicles/Patrol 4x4/` (look only, never traced or shipped).

## Build

Run from `art/vehicles/patrol_generic` with `BLENDER` set to the Blender program. The shared scripts are in the [vehicle template](../_template/README.md); this folder keeps the truck's own shape, paint and part lists.

```sh
"$BLENDER" -b --factory-startup --python scripts/build_vehicle.py -- .   # stages 04-06: rig and all geometry
ASSET_DIR="$PWD" bash ../_template/stages/textures.sh bake   # stage 07: UVs, data bakes, both paint schemes (leave out "bake" if only colours changed)
ASSET_DIR="$PWD" bash ../_template/stages/package.sh         # stage 08: LOD0-2, paint scheme files, manifest -> export/
"$BLENDER" -b source/patrol_generic_final.blend --python ../_template/stages/render.py -- . 07_desert hero,wheel desert   # review renders
```

Checks, from the repo root:

```sh
npm run vehicle-check             # drives the course, no browser
npm run validate                  # package against the asset contract
npm run dev                       # then open /drive.html
"$BLENDER" -b art/vehicles/patrol_generic/source/patrol_generic.blend --python art/vehicles/patrol_generic/scripts/clearance.py -- art/vehicles/patrol_generic   # tyres against body and arms at full lock
ASSET_DIR=art/vehicles/patrol_generic bash art/vehicles/_template/stages/seat_check.sh [render]   # the operator in every seat: overlaps, clearance, reach, view
```

| File | Purpose |
|---|---|
| `vehicle.json` | Sizes, suspension geometry, colours, paint schemes, seating and tuning |
| `scripts/build_vehicle.py` | Rig and assembly; calls `exterior.py`, `running_gear.py` (wheels, chassis, engine bay) and `interior.py` |
| `scripts/paint.py` | Paints base colour, ORM and normal maps from the bakes: paint, camouflage, dust, wear |
| `scripts/lods.py` | Which parts each detail level keeps |
| `scripts/wreck.py`, `paint_wreck.py` | Burnt-out version: shape and paint. The shared tools and review renders are in the template. Used when `vehicle.json` has a `wreck` record |
| `scripts/gun_clearance.py` | Where the roof machine gun can point without touching anything. The gun itself is in the template (`roof_gun.py`) |
| `scripts/clearance.py` | Tyre clearance |
| `../_template/stages/` | Shared: mesh and rig helpers, suspension table, UVs and bakes, export, renders, seat check (poses are `seating` in `vehicle.json`) |

## Design decisions

- **Suspension:** independent double wishbones with coilovers on all four corners, 10 cm up and 14 cm down. The references show none, so this is our own design. The wheel arches are about 4 cm higher than the references to make room.
- **Chassis rails** kick up over both axles so the driveshafts pass underneath.
- **Steering:** 34° mean lock (inner wheel 40°, outer 30°), 12.8 m turning circle. `clearance.py` checks the tyre meshes against the body and arms at full lock through the whole travel.
- **Landings:** bump stops and tyres absorb the impact instead of returning it, so the truck dips once and settles (`vehicle-check` measures it).
- **Coils** sit 9 cm to the cabin side of each axle, clear of the driveshafts and inside a wide upper arm.
- **Panes** are clear plexiglass in front and in the turret shield, so everybody sees who sits inside. The side windows are wound down: only the upper edge of the pane stands over the sill.
- **Tyres** can lose their air or come off, each wheel by itself: the round and the sunken rubber have bones of their own (`wheel_<k>_tyre`, `wheel_<k>_flat`). The sunken one turns with the wheel, lies in folds round the rim and is torn on its outer side. The corner then stands on 38 cm in place of 49, on the bare rim on 30.
- **Turret:** rotating ring and shield with a heavy belt-fed machine gun of our own design in front (`scripts/roof_gun.py`). `turret` turns all round, `mg_yaw` 10° to each side, `mg_pitch` 25° up and 10° down. `gun_clearance.py` turns the gun through every heading: within these limits it touches neither shield nor truck (the antenna, which bends, is left out). The sights stand at the gunner's eyes. For this the air intake is 15 cm lower and the roof lamps are smaller and further out. `socket_turret_weapon` stays where it was, for a game that hides the gun and puts another there.
- **Seats** are placed for a 183 cm man in a plate carrier and helmet: 8 cm from helmet to roof, and backrests set back for the rear plate. The rear seats are tight, with 2 to 3 cm from the knees to the front backrest.
- **Gunner** stands on a 5 cm step on the cab floor, half sitting in a sling that hangs from the turret ring. `seat_gunner` turns with the turret.
- **Masses and tuning** are estimates for a truck this size, tuned by eye and by `vehicle-check`.

## Stages

| Stage | State |
|---|---|
| 1 Setup: contract, validator, references | Done |
| 2 Moving blockout | Approved |
| 3 Seat check: operator in driver, passenger, rear and gunner seats | Approved |
| 4 Exterior · 5 Wheels and underbody · 6 Interior | Done, reviewed |
| 7 Textures: desert and woodland | Done, reviewed |
| 8 LODs, export and release | Done, see docs/release-checks.md |
| 9 Roof machine gun, clear windows, tyres that go flat or come off | Done, reviewed |
| Operator enter, seated and exit animation | Later, as real clips in `animations.male_operator`. The door swing, handles, steps, grab points and seats are placed for it |

## Provenance

Every mesh, rig and texture is made by the scripts in this folder, with Blender 5.3.1 and numpy. Textures are procedural: no photos, scans or outside assets. The reference images were only looked at.

## Known gaps

- The `entry_`, `handle_`, `step_` and `grab_` points are confirmed when the enter and exit clips are made.
- The gunner is checked facing forward only.
- Lamps do not light up yet: there is no emissive map. The game can place lights at `light_head_l/r`.
- The gun has no recoil or feed animation: the belt does not move. The only damage state is the burnt-out [wreck](../patrol_generic_wreck/README.md).
