# character.rebel_support

The rebels' support soldier. The owner approved the drawing and the building of all classes on 2026-12-29.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it uses the
operator's skeleton, sockets and clips.

- **Look:** the widest of the rebels: a wide blue helmet with ear protection and a quilted guard over the nape, a thick padded collar,
  leather over chest and back, a belt of rounds across it, and a green bag on the left hip with a belt hanging out.
- **No shoulder pads**, by wish of the owner (2026-12-29). The drawing still has them.
- **Shared with `character.rebel_assault`:** head and hands and their three images, the same bytes in both packages.
- **Holders:** a leather panel on the left thigh for two packs and two loops on the left flank for smoke cans. They stay when the item is taken.
- **Nothing on the back:** the weapons are carried there.
- **Spec:** [character.json](character.json), `outfit.class` `support`. The shapes are in `_template/stages/rebel_class.py`, the wear on the cloth and leather in `class_wear.py`.
- **Build:** `npm run char -- rebel_support`. It uses the class clips, so the 08 stages are skipped. It needs `rebel_assault`'s `textures_master/skin_*.png`,
  so build that one first on a new machine. Afterwards run `npm run stow:fit -- --write rebel_support`.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows, lashes and hair from MakeHuman (CC0). Everything worn is made by our scripts.
