# Vehicle template

Shared scripts for every vehicle (`template.json` holds the version). A vehicle folder holds only what makes that vehicle different.

| File | Holds |
|---|---|
| `<vehicle>/vehicle.json` | id, version, sizes, colours, paint schemes, review views, tuning. A variant names another file in `extends` and states only what differs |
| `<vehicle>/scripts/build_vehicle.py` | the vehicle's shape, bones and manifest record, made with `vehicle_lib.py` |
| `<vehicle>/scripts/lods.py`, `paint.py` | which parts each detail level keeps; the painter |

## Stages

Set `BLENDER` to the Blender binary. All files are in `_template/stages/`.

| Script | Does |
|---|---|
| `build.sh <vehicle dir> <tag> [view,view ...]` | builds the shape and renders views, one process per argument |
| `motion_check.py` | turns every joint through its range and leans the rotors: does anything hit? |
| `seat_check.sh` | puts a shipped character in each seat and measures the fit; poses are `seating` in `vehicle.json`, part names `seatCheck` |
| `textures.sh [bake]` | UV layout and bakes, then the vehicle's painter |
| `package.sh` | detail levels, paint schemes and manifest |
| `preview.mjs <vehicle dir>` | early package without textures or detail levels, for a `-preview` version |

`seat_check.sh`, `textures.sh` and `package.sh` take the vehicle folder in `ASSET_DIR`. `vehicle_lib.py`, `paint_lib.py`, `suspension.py` and `wreck_settle.py` are libraries.

## Views

`views` in `vehicle.json`: `[kind, target, direction, distance or width, pose]`, points as (fwd, up, left). `pose` is optional: bone name to degrees about its own axes, `"lift"` in metres, and `"spin": 1` for blurred rotors.
