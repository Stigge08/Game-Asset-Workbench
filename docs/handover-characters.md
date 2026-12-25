# Handover: characters, 2026-12-25

Branch `feat/rebels`. Work is paused by the owner. Nothing here is merged. The branch is behind `main`; merge main first.
Orders come in `docs/orders.md`.

## Finished

- **rebel_recon** (hooded smock, no helmet): built, exported, reviewed in two passes with no high or medium finding left.
  37,490 triangles near, 10,840 far.
- **Template 1.9.0**: a character spec can name an `outfit`. See `art/characters/_template/README.md`.
- Outfits and model shapes approved by the owner. The finished, textured characters have not been shown to them yet.

## Half-done

- **rebel_vest** and **rebel_jacket**: the model stage (03) is finished, with a whole head under the helmet. The rebuild
  was stopped in stage 04. **Their files in `export/` are older and have a hole in the head when the `helmet` node is
  hidden. Do not import these two yet.**
- The jacket has not passed its texture review: its one medium finding (pale knee pad) is fixed, but the fix is not
  reviewed. The new painted hair has not been seen on either head.

## Next step

1. Rebuild the two, about 45 minutes when run side by side:
   `npm run char -- rebel_vest --stage 04,06,07,05,09,10` and the same for `rebel_jacket`.
   If the git-ignored sources are gone, leave out `--stage` and its list to build everything.
2. Look at both in the workbench with the helmet hidden, from the front, side, back and above.
3. Run the `reference-reviewer` agent on the jacket and the two heads. Save it as `reviews/05_texture_pass3.md`.
4. Fill in the `09 export` rows of the two READMEs.
5. Show the owner all three, with the reviews and the open low findings. Tell them that the recon's hood, split coat
   and sash may recall a well-known game character. A shorter hem or a darker sash would reduce that.
6. Ask the owner before a pull request.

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
