# character.iron_medic

The Iron Division's medic, the first class outfit on the operator's body. The owner approved the drawing on 2026-12-26.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it uses the
operator's skeleton, sockets and clips.

- **Look:** the operator's uniform, boots, gloves, belt and holster. New: a smooth sand helmet with a head lamp, a slim vest with
  dressing pouches, shears and tourniquets, and a square medical bag on the left hip with its strap over the right shoulder.
- **Signs:** a white cross on green, never red. Blue marks on the helmet and both sleeves tell the side.
- **Nothing on the back:** the weapons are carried there.
- **Shared with `character.rugged_operator`:** head, hands, hair and their three images, which are the same bytes in both packages.
- **Spec:** [character.json](character.json), `outfit.style` `iron`, `outfit.class` `medic`. The shapes are in
  `_template/stages/iron_gear.py`.
- **Build:** `npm run char -- iron_medic`. It uses the class clips, so the 08 stages are skipped. It needs the operator's
  `textures_master/skin_*.png`, so build the operator first on a new machine. Afterwards run `npm run stow:fit -- --write iron_medic`.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows, lashes and hair from MakeHuman (CC0). Everything worn is made by our scripts.
