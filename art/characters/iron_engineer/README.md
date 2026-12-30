# character.iron_engineer

The Iron Division's engineer. The owner approved the drawing and the building of all classes on 2026-12-29.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it uses the
operator's skeleton, sockets and clips.

- **Look:** an open work helmet with three ribs, amber goggles and large ear protection, a vest with four tool pouches, knee pads, a
  small computer on the left forearm, and a low, wide tool bag with two handles on the left hip.
- **No wrench**, by wish of the owner (2026-12-26).
- **Shared with `character.rugged_operator`:** head, hands, hair and their three images, the same bytes in both packages.
- **Holders:** a leather panel on the left thigh for two packs and two loops on the left flank for smoke cans. They stay when the item is taken.
- **Nothing on the back:** the weapons are carried there.
- **Spec:** [character.json](character.json), `outfit.class` `engineer`. The shapes are in `_template/stages/iron_class.py`.
- **Build:** `npm run char -- iron_engineer`. It uses the class clips, so the 08 stages are skipped. It needs the operator's `textures_master/skin_*.png`,
  so build that one first on a new machine. Afterwards run `npm run stow:fit -- --write iron_engineer`.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows, lashes and hair from MakeHuman (CC0). Everything worn is made by our scripts.
