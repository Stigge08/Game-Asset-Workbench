# Vehicle template changelog

## 1.10.3
- `vehicle_lib.py`, `sheet`: faces always point away from `inward`, also when `to3d` mirrors the outline. Before, such a sheet came out inside out: invisible as a fault in Blender's pictures, black in the browser once the shading was baked. No rebuild needed; an older vehicle changes only where it had the fault.
- New level setting `lock` (`export.py`, `scripts/optimize.ts`): parts whose corners the optimizer leaves alone. With `reshade`, parts in both `lock` and `hold` also keep their paint as it is. Nothing changes for vehicles without it.
- `wreck_lib.py`: `petals` (torn skin bent out of a hole), `split` (gives parts a bone of their own), `shift`, `named` and `pick` for a vehicle's `wreck.py`. New wreck setting `settleSteps` (400 when left out): more steps for a hull that rolls far before it lies still. The other wrecks are unchanged.

## 1.10.2
- New texture setting `cull`: `false` keeps the backs of faces visible although `mirror` is set, for open pipes and rims of single thickness. Nothing changes for the other vehicles. No rebuild needed.

## 1.10.1
- `render.py`: a view with a pose works on every vehicle, also one without tracks, rotors or tyres.
- `motion_check.py`: lists how far the gun may point down at each turret angle for every vehicle whose gun joint has `overHull`, not only the tank. A turret that does not turn all the way round is measured every 5 degrees.
- No rebuild needed.

## 1.10.0
- New `boat_parts.py`, shared by the boats: water jets with reversing scoops, cleats, whip aerials, smoke tubes, lifebuoy, rope coil, searchlight.
- Moved here from the patrol truck, so that others can use them: `roof_gun.py` (gun, ring and shield), `wheels.py` (wheel and flat tyre) and `steering.py` (steering wheel). The truck's mesh is unchanged to 0.0 mm. No rebuild needed.
- `render.py`: parts in the manifest's `links` without `stretch` point at each other in the pictures.
- `seat_check.py`: a seat may have nothing above it (`"roof": { "<seat>": [] }`).

## 1.9.1
- `seat_check.py`: a seat may set `"faces": "left"` or `"right"` for a gunner who looks out to a side. His points are then (out, up, left of where he looks).
- Nothing changes for the other seats. No rebuild needed.

## 1.9.0
- New vehicle setting `glassAlpha`: clear outer panes at every detail level, so the people inside are seen.
- Bones that end in `_flat` (rubber without air) are baked apart from the round tyre and start at size 0.0001 in the package (`--hide` in `scripts/optimize.ts`). `render.py`: `tyres` in a view's pose shows a wheel `flat` or `off`.
- `seat_check.py` lets hands press into parts that start with `mg_grip_`, as into a steering wheel.
- Without them nothing changes. Only the truck needs a rebuild. (1.7.0 and 1.8.0 belong to the transport helicopter.)

## 1.8.0

- Sliding parts: `vehicle.slides[]` in the manifest (`bone`, bone-local `axis`, `min` and `max` in metres, `kind`). `motion_check.py` pushes them through their range, and a view's turns may hold `"slide": { "<bone>": [left, up, fwd] }`.
- Several large rotors: blades may be named `<rotor>_blade_<n>`, and `motion_check.py` measures each rotor against the hull and leaves the other rotors out, since their timing keeps them apart.
- New `lods` setting `reshade` (degrees): the far levels get their shading worked out anew from the simplified faces, and every face whose colours differ from the original surface, or that draws out a scrap of texture made for a hidden spot, gets its texture place again within one connected piece. Without the setting nothing changes.
- New `lods` settings `strips` and `discs`: from the fourth level on, blades become flat strips and wheels eight-sided discs that are not simplified away.
- `Vehicle.slice` cuts long solids into lengths for the texture sheet. `paint_lib.py` has `Seams` (panel lines, rivets, hatches) and the picture of spinning rotors.
- Nothing changes for the vehicles we have. No rebuild needed.

## 1.7.0

- `views` in `vehicle.json` may be of kind `eye`: a camera at a point that looks at a point, for insides. The review pictures show rotor blades hanging by `rotor.droopDeg` at rest.

## 1.6.0
- `motion_check.py`: a tank's swaying parts (`secondary`) are turned to their limits as well.
- `secondary` entries may set `maxRollDeg`, a smaller limit sideways. The workbench player (`rig.ts`) follows it.
- New `texture` settings `lift` (turrets and hatches leave no shadow behind) and `own` (look-alike parts with dirt of their own). Shape keys are baked at rest.
- `export.py` ships tracked vehicles: on the near levels the chains are a mesh of their own (`<name>_tracks`) with the shape keys, on the far ones a plain belt. New `lods` setting `boxes`: thin parts become boxes instead of being simplified away. Parts in `hold` keep their straight edges. Far levels of tracked vehicles get stretched texture repaired, and the belt takes its two tones from places on the sheet that stay even when it is shrunk.
- Wrecks: `carries` (parts that go along with a loose part), `rest: "stable"` (thrown parts lie on a side that can carry them, worked out from their hull) and `crushed` (thin parts that do not hold one up). `collapse` may be a list, one number per level.
- Nothing changes for the truck and the helicopter. No rebuild needed.

## 1.5.0
- New `tracks.py` for tracked vehicles: a chain of separate links around idler, road wheels and sprocket, rolled by one shape key per side and following the road wheels. The sprocket's size is worked out so that its teeth always meet a link.
- `vehicle_lib.py`: `solid` makes a part from plain points and faces.
- `motion_check.py`: joints with `continuous` are turned all the way round, and for a tank it lists how far down the gun may point at each turret angle.
- `render.py`: `track_travel` in a view's pose sets the travel of each road wheel.
- Nothing changes for the truck and the helicopter. No rebuild needed.

## 1.4.0
- Wrecks work for any vehicle. `wreck_lib.py` holds the shared tools (strip, cut, tear, bend, thin, manifest record), taken out of the truck's `wreck.py`. `wreck_render.py` and `wreck_views.sh` moved here from the truck.
- New `wreck` settings: `com` (centre of mass), `hang` (parts that rest on the ground but carry nothing), `heading` (direction of long loose parts), `panels`, `stands`, and the review pictures as `views`, `shots` and `lie`. The bake keeps every loose part out of the shading.
- Proof: the truck's wreck comes out with the same vertices, parts and colours, the same rig record, and byte-identical LOD1 and LOD2 files. No rebuild needed.

## 1.3.0
- New `texture` settings: one sheet instead of two, a right half that reuses the left, more or less space per part. Slivers take an even colour from the swatches, and rotor discs get their own round picture.
- New `lods` settings: any number of detail levels with their own triangle targets and switch heights. With one sheet, LOD3 and beyond draw their windows with the body material.
- `halve` in `vehicle_lib.py` cuts a part along the middle, so both sides can share the sheet.
- Without these settings nothing changes: the truck and its wreck get the same sheet layout as before. No rebuild needed.

## 1.2.0
- Builds are 6 times faster: finished parts stay out of the scene until assembly. The helicopter comes out byte-identical. The truck has the same vertices and parts; only the face order of its cargo pad differs, as it already did from run to run. Nothing needs a rebuild.

## 1.1.0
- The seat check works for any vehicle: `seatCheck` in `vehicle.json` names the parts to touch, the roof and what to cut away. The truck's results are unchanged.
- `preview.mjs` exports an early package.

## 1.0.0
- First version, taken out of `vehicle.patrol_generic`: modelling and rig helpers, renders, UV layout and bake, export, shell scripts and the seat check. The truck keeps its own shape, painter and part lists.
- New for the helicopter: `loft`, see-through rotor discs, poses per review view, and `motion_check.py`.
- Review renders use 24 samples, which is much faster.
- Proof: rebuilding the truck gives the same rig record, and exporting it from the shipped texture sheets gives the same textures and nodes. About 0.1 % of the vertex numbers differ, because the UV layout is not fully repeatable; it was not before the move either (the wreck also varies by a few triangles from run to run). The shipped packages were kept and do not need a rebuild.
