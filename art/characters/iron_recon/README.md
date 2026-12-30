# character.iron_recon

The Iron Division's recon soldier. The owner approved the drawing and the building of all classes on 2026-12-29.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it uses the
operator's skeleton, sockets and clips.

- **Look:** slim and soft: bare head, a light vest, netting with strips of cloth over the shoulders, binoculars on the chest.
- **No helmet:** `outfit.head` is `bare`. The package has no `helmet` and no `hair_helmet` node, and its `hair` is shown from the start.
- **Shared with `character.rugged_operator`:** head, hands, hair and their three images, the same bytes in both packages.
- **Holders:** a leather panel on the left thigh for two packs and two loops on the left flank for smoke cans. They stay when the item is taken.
- **Nothing on the back:** the weapons are carried there.
- **Spec:** [character.json](character.json), `outfit.class` `recon`. The shapes are in `_template/stages/iron_class.py`.
- **Build:** `npm run char -- iron_recon`. It uses the class clips, so the 08 stages are skipped. It needs the operator's `textures_master/skin_*.png`,
  so build that one first on a new machine. Afterwards run `npm run stow:fit -- --write iron_recon`.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows, lashes and hair from MakeHuman (CC0). Everything worn is made by our scripts.
