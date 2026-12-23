# weapon.rifle_generic

Generic, unbranded carbine: the **medium** slot of the standard loadout (asset contract §3). Built with the [weapon template](../_template/README.md) from `weapon.json` and `model.py`.

- **Dimensions:** 84.5 cm overall, length of pull 33 cm, grip raked 18°, bore 9.2 cm and scope sight line 18 cm above the grip centre. No specific product is copied.
- **Nodes:** `grip` (origin), `support_hand`, `muzzle`, `magazine` and `charging_handle` (moving parts with their meshes), `stock_butt`, `sight`, `eject`, `lens_front`, `lens_rear`.
- **Files:** `rifle_generic.glb` for third person, `rifle_generic_close.glb` for the local player's first-person view.
- **Provenance:** authored in this repo by script. The reference picture is only a visual reference.

## Versions

- 0.1.5: final shape and textures in place of the blockout, a close-up level, and the `eject` and lens nodes. Existing node frames are unchanged, so clips and pairings still fit.
- 0.1.4: sight line 18 cm over the grip (was 15), so the character's cheek weld keeps the head up.
- 0.1.3: straight-line stock flush with the buffer tube (butt-pad centre 7.6 cm under the sight line).
- 0.1.2: `support_hand` is 24 cm ahead of the grip, within the support arm's reach.
