# weapon.pistol_generic

Generic, unbranded service pistol: the **light** slot of the standard loadout (asset contract §3), stowed in the drop-leg holster on `socket_holster_r`. Built with the [weapon template](../_template/README.md) from `weapon.json` and `model.py`.

- **Dimensions:** 18.4 cm overall, 14.3 cm tall with the magazine, grip raked 18°, bore 5 cm and sight line 7.9 cm above the grip centre. No specific product is copied.
- **Nodes:** `grip` (origin), `support_hand` (two-handed grip), `muzzle`, `magazine` (along the grip axis) and `slide` (moving parts with their meshes), `sight`, `eject`.
- **Files:** `pistol_generic.glb` for third person, `pistol_generic_close.glb` for the local player's first-person view.
- **Provenance:** authored in this repo by script. The reference picture is only a visual reference.

## Versions

- 0.1.2: final shape and textures in place of the blockout, a close-up level, and the `eject` node. Existing node frames are unchanged, so clips and pairings still fit.
- 0.1.1: node frames point along the bore and carry `up`.
