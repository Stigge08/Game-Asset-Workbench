# character.rebel_assault

The rebels' assault soldier, the first rebel class outfit. The owner approved the drawing and the plain shape on 2026-12-29.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it uses the
operator's skeleton, sockets and clips.

- **Look:** the quilted vest, shirt, trousers and boots of `rebel_vest`. New: a steel helmet with a red stripe, broad shoulders of scrap
  metal, three home-made breach charges on the chest, and leather and canvas pouches on the belt. Red armband on the left. Dark navy jacket, as on all class rebels (owner, 2026-12-30).
- **Helmet:** slim and cut up over the ears instead of the round bowl of the drawing, by wish of the owner. Under its band, on his left,
  a pack of cigarettes of the invented brand "Vostrel". All of it comes off with the node `helmet`.
- **Face:** bare, no scarf. He is the reference for the skin images of the rebel classes.
- **May change:** the owner keeps the scrap shoulders for now, but may want a different version later (2026-12-29). They are the parts
  `guard_top_*` and `guard_arm_*`, made by `shoulders()` alone, so they can be swapped without touching the rest.
- **Holders:** a leather panel on the left thigh for two packs and two loops on the left flank for smoke cans. They stay when the item is taken.
- **Nothing on the back:** the weapons are carried there.
- **Spec:** [character.json](character.json), `outfit.class` `assault`. The shapes are in `_template/stages/rebel_class.py`.
- **Build:** `npm run char -- rebel_assault`. It uses the class clips, so the 08 stages are skipped. Afterwards run
  `npm run stow:fit -- --write rebel_assault`.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows, lashes and hair from MakeHuman (CC0). Everything worn is made by our scripts.
