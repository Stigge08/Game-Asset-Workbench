# Vehicle template changelog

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
