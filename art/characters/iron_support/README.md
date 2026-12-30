# character.iron_support

The Iron Division's support soldier. The owner approved the drawing and the building of all classes on 2026-12-29.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it uses the
operator's skeleton, sockets and clips.

- **Look:** the operator's uniform with heavy gear: a deep helmet with a face shield pushed up and side plates over the ears, a thick
  collar, a second plate on the chest, a groin flap, knee pads, and a bag on the left hip with a belt of rounds hanging out.
- **No shoulder guards**, by wish of the owner (2026-12-29). The drawing still has them.
- **Shared with `character.rugged_operator`:** head, hands, hair and their three images, the same bytes in both packages.
- **Holders:** a leather panel on the left thigh for two packs and two loops on the left flank for smoke cans. They stay when the item is taken.
- **Nothing on the back:** the weapons are carried there.
- **Spec:** [character.json](character.json), `outfit.class` `support`. The shapes are in `_template/stages/iron_class.py`.
- **Build:** `npm run char -- iron_support`. It uses the class clips, so the 08 stages are skipped. It needs the operator's `textures_master/skin_*.png`,
  so build that one first on a new machine. Afterwards run `npm run stow:fit -- --write iron_support`.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows, lashes and hair from MakeHuman (CC0). Everything worn is made by our scripts.
