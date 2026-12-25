# Handover: characters, 2026-12-25

Branch `feat/rebels`, with `main` merged in. The three rebels are finished and wait for the owner's yes before they go into
`main`. Orders come in `docs/orders.md`.

## Finished

- **rebel_recon** (hooded smock, no helmet): 37,490 triangles near, 10,840 far.
- **rebel_vest** (padded vest, helmet): 39,504 near, 11,575 far.
- **rebel_jacket** (field jacket, helmet with goggles): 37,798 near, 11,623 far.
- No high or medium finding is left on any of them. Hiding the `helmet` node shows a whole head, near and far.
- **Template 1.9.1**: a character spec can name an `outfit`. `AO_ONLY=1` with `--stage 04` bakes only the shading again.
  See `art/characters/_template/README.md`.

## Next step

1. The owner looks at all three. Tell them that the recon's hood, split coat and sash may recall a well-known game
   character. A shorter hem or a darker sash would reduce that.
2. Merge into `main` only on their yes.

## Waiting, in this order

1. **Import of the rebels into the game**, after the owner's approval.
2. **rugged_operator: the bare-head hair shines too much in the sun.** Material `M_skin`, roughness of the hair, painted
   in stage 05. Our own recon wears no helmet either, so this hair is seen all the time.
3. **Class guns**: outlines first, for the owner to choose from. No models before that. A sight or scope for each, as a
   separate part; the game decides zoom and reticle. All fictional, on the `rifle_generic` contract, sockets and grip,
   and told apart at 50 m. Say which clips do not fit (box reload, bolt).
   - Medic: short light automatic, 30 rounds, 900 rounds a minute.
   - Support: machine gun, 100 rounds in a box or drum, bipod.
   - Recon: long rifle with a telescopic sight, single shots, 10 rounds.
4. **`feat/character-polish`**: pushed, but not built or reviewed. The pistol's slide sits outside the holster. The planned
   move of `socket_back` belongs here; it also solves the weapons that stand off the rebels' backs.

## Decided by the owner

- An invented rebel force: no real group, flag, nation, religion or symbol. Slate blue with burnt orange.
- No soft caps. Every rebel but the recon wears a helmet. Recons on both sides wear none.
- The first hit to the head knocks the helmet off. The game hides the `helmet` node and throws that same helmet, so no
  loose model is needed.

## Files outside git

On the owner's PC, in `C:\GitClones\Game Asset Workbench-rebels`, about 1.1 GB, git-ignored:

- `art/characters/rebel_*/source/`: Blender files of every stage. The scripts can rebuild them.
- `art/characters/rebel_*/textures_master/`: baked and painted textures. Also rebuilt by the scripts.
- `art/characters/rebel_recon/source/clip_pictures.mjs`: a helper that photographs clips in the workbench. Copy it to
  `scripts/` to use it. `PKG` picks the character, `HIDE=1` hides the helmet, `TY` sets the camera height.

`node_modules` in that folder is a junction to the weapons worktree. Remove the junction itself before deleting the folder.

## Build and check

- Blender 5.3.1, set in the environment variable `BLENDER`. MPFB and the MakeHuman CC0 assets are needed for stage 01.
- `npm run char -- <name>` builds a character. `ONLY=gear` with `--stage 05` repaints the outfit only.
- `npm run typecheck`, `npm run validate`, `npm test`, `npm run build`.
- At most two or three Blender builds at once: with more, the graphics card runs out of memory and Blender crashes.
