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

`seat_check.sh`, `textures.sh` and `package.sh` take the vehicle folder in `ASSET_DIR`. `vehicle_lib.py`, `paint_lib.py`, `suspension.py`, `tracks.py`, `wheels.py`, `steering.py`, `roof_gun.py`, `boat_parts.py`, `wreck_lib.py` and `wreck_settle.py` are libraries. A vehicle with a `wreck` record brings its own `wreck.py` (a subclass of `Wreck` in `wreck_lib.py`) and `paint_wreck.py`; `wreck_views.sh` renders its review pictures.

## Texture and detail settings

Both blocks in `vehicle.json` are optional. Without them a vehicle has two sheets (`ext`, `int`) and three detail levels.

| `texture` | Meaning |
|---|---|
| `sheets` | sheet names, for example `["body"]` |
| `mirror`, `apart` | parts whose right half reuses the left half's space; parts that keep a picture of their own, with a fixed scale |
| `weights` | more or less space, by the start of the part name |
| `bend`, `reach` | how far one flat piece may turn (degrees) and stretch (m) |
| `cull` | hide the back of every face (default: on when `mirror` is set). Turn it off for a vehicle with open pipes and rims of single thickness |
| `own` | look-alike parts that still get a place of their own, so their dirt does not repeat |
| `lift` | bones (turret, hatches) that are taken off for the shading, so no shadow stays behind when they turn |
| `tiny`, `sight` | pieces below this size (m) get one even colour; how far a face must see to count as visible (m) |

| `lods` | One entry per level |
|---|---|
| `triangles`, `simplify` | target; and `[ratio, largest error, texture size]` |
| `collapse` | merge edges down to this many triangles before simplifying, for far levels |
| `boxes` | thin or small parts that become plain boxes from the third level on, and are not simplified |
| `lock` | parts whose corners the optimizer leaves alone in every level but the first: large flat shapes that would get holes or smeared paint |
| `strips`, `discs` | words in part names: from the fourth level on these parts become flat strips (blades) or eight-sided discs (wheels) |
| `reshade` | degrees, or a list with one per level: work out the shading of the collapsed levels anew, smooth below this angle, and put faces with a wrong or drawn-out texture back in place |
| `screenHeightMin` | switch heights, one fewer than the levels |

## Views

`views` in `vehicle.json`: `[kind, target, direction, distance or width, pose]`, points as (fwd, up, left). `pose` is optional: bone name to degrees about its own axes, `"lift"` in metres, and `"spin": 1` for blurred rotors.
