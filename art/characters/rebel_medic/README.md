# character.rebel_medic

The rebels' medic. The owner approved the drawing and the building of all classes on 2026-12-29.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it uses the
operator's skeleton, sockets and clips.

- **Look:** a long patched jacket, a dented off-white helmet with cloth patches, a large square bandage bag on the left hip, rolled
  bandages on the chest and pouches that do not match. Red armband.
- **Signs:** a white cross on green on helmet and bag, never red.
- **Shared with `character.rebel_assault`:** head and hands and their three images, the same bytes in both packages.
- **Holders:** a leather panel on the left thigh for two packs and two loops on the left flank for smoke cans. They stay when the item is taken.
- **Nothing on the back:** the weapons are carried there.
- **Spec:** [character.json](character.json), `outfit.class` `medic`. The shapes are in `_template/stages/rebel_class.py`, the wear on the cloth and leather in `class_wear.py`.
- **Build:** `npm run char -- rebel_medic`. It uses the class clips, so the 08 stages are skipped. It needs `rebel_assault`'s `textures_master/skin_*.png`,
  so build that one first on a new machine. Afterwards run `npm run stow:fit -- --write rebel_medic`.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows, lashes and hair from MakeHuman (CC0). Everything worn is made by our scripts.
