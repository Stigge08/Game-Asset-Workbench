# Combat sounds

Rifle, explosions, bullet passes and hits, footsteps and gear: `sounds.combat`.
Format and rules: `docs/sound-contract.md`. How sounds are made and the licence:
`../_template/README.md`. AI-generated with Stable Audio 3. Powered by Stability AI.

- `sounds.json` holds the wording, seeds and lengths. `audio/` holds the 24-bit
  masters, `export/` the game files.
- Direction: raw, dry and close, little bass. `rifle_shot_loud`,
  `rifle_shot_heavy` and `blast_medium_heavy` are other takes for the owner to
  compare in the game. Chosen on 2026-12-24: raw is today's rifle; the other takes
  are kept for other weapons.
- Build with `pack.py`: `gen`, then `pack`, then `check`.
