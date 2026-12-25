# Handover: village houses

Written 2026-12-25 on `feat/buildings`, for a session that starts without earlier context. Read `AGENTS.md`,
then `art/buildings/village/README.md` and `pieces.md`. New orders are expected in `docs/orders.md`.

## State in short

- **Finished, approved by the owner and on main (`09d7637`):** all whole blocks: wall, window, door, wide door, leaves,
  corner, quoin, trim, floor, floor with stairwell, stairs, rail, band, joint, base, base corner, doorstep, roof, eaves,
  verges, ridges, chimney and gables; six surfaces (stone, plaster, boards, core, slate, shingle); the page `houses.html`.
- **The last order was not started.** Only the game's code and the package patterns were read. Nothing is half-done in the
  files, and this note is the only change since main.
- **Approval:** the owner approved the four parts below, the push to `feat/buildings`, and that looks are decided without
  asking again. The Game03 session merges to main. Still run the `reference-reviewer` and fix high and medium findings.
- **Not now:** cut pieces and the trial wall (`pieces.md`).

## Missing from the last order

1. **Blocks:** `inner_wall` and `inner_door` (0.14 thick), `gate` lining and `rail_end` have no finished version (the first
   three exist in the grey kit, `scripts/blocks.py`). `gatestep` is new. `floor_open` and `floor_landing` must be split out of
   `floor_stairs`. `floor` and `rail` need the game's sizes, see below.
2. **Table** from the game's names to one or more nodes, with position, turn and conditions.
3. **Far versions** of every block: about 40 triangles for a wall, the rest in proportion, same places and materials.
   Budget: 19 houses on the map; the picture may have 1.7 M triangles and 1.41 M were used.
4. **Release package** `building.village` by `docs/asset-contract.md`: blocks, `leaves.json`, table, six surfaces.
5. **Notes for the game:** what to copy from `workbench/src/houses.ts`, what costs most on an M1, and how to lay the
   surfaces on the game's own broken shapes.

## What the game's code expects

Read in Game03's `shared/houses.js`, `public/js/render/houses.js` and `breaks.js`. Check against its main before relying on it.

- Each block is modelled round the **middle of its cell's floor**: x along the wall, y up, z out. An outer wall stands at
  z = +1.5. `s` turns it about Y by s x 90 degrees (0 is +z, 1 +x, 2 -z, 3 -x). The kit's walls stand at their own origin.
- `floor` is 3.00 x 3.00, ours 2.70, because our `band` fills the rest. The game has bands on outer walls only and no
  `joint`. Plan: a 3.00 floor whose outer 0.15 m lies about 4 mm lower, so it does not flicker against band and base.
- Stairs climb to +z at x -1.35 to -0.05. `floor_open` (first cell) is solid for x > -0.05, and for the rest from z -1.5 to
  -0.27. `floor_landing` (second cell) is solid for x > -0.05, and for the rest from z 0.71 to 1.5.
- `rail`: x -0.05 to 0.03, z -0.27 to 3.61 (3.88 m), 0.95 high, in the first cell. `rail_end`: x -1.35 to -0.05,
  z -0.35 to -0.27, top floor only. Our rail is 1.33 m long and 1.0 high.
- `corner` stands at (1.5, 1.5) of its cell. It is used at real house corners, along walls and at inner walls. Only real
  corners get `quoin` (stone, plaster) or `trim` (boards). An inner one shows plaster on all sides and may need its own block.
- `band` lies at y -0.25 to 0 of the cell above. `roof` goes at z = +1.5, turn 0, each row 1.05 higher. Our eaves reach 0.60,
  the game's 0.40.
- The game has no `verge_l/r`, `eaves_l/r`, `ridge_l/r`, `joint`, `chimney` or `door_wide`. The table should add the end
  pieces where a roof row meets the house's end, and offer the others as extras.
- `base`, `base_corner`, `doorstep` and `gatestep` are scaled in y by the drop to the ground. Ours must keep scale 1: put a second
  base 1.5 m lower when needed. `gatestep` is a ramp 2.70 wide and 2.70 long that may be scaled.
- The game draws each kind as one instanced mesh for all houses. Our look per house (outer layer, roof cover, paint) must become
  data per instance, or one mesh per look.

## Findings for the package and the notes

- The blocks file is 467 KB and the 18 texture files 10.3 MB; on the graphics card the textures take 18 MB.
- The validator has no `building` type. Add it in `scripts/validate.ts`, list its files in `listedFiles` for
  `scripts/publish.ts`, and describe it in the contract. The surfaces' own manifests lie deeper than the validator looks.
- The rock package is the model for many nodes with levels, and `scripts/rock-export.ts` for compression.
- Suggestion, not tested: on broken shapes, map straight on at 3 m per tile and continue the wall's projection
  (outside u = x / 3 + 0.5, v = height / 3). Use surface 4 (core) on the break and choose the projection by the largest axis of
  the normal. Vertex colour about 1, 0 outside or 1 inside, 0.3, 1.
- Likely cost on an M1, not measured: three texture reads per pixel, six where plaster lies over stone, and the noise sums.

## Build and check

Blender 5.3.1, from the repo root. If `node_modules` is a link to another worktree, never delete through it.

    blender -b --factory-startup --python art/buildings/village/scripts/export.py     (blocks and leaves.json)
    npx vite --config workbench/vite.config.ts --port 5190 --strictPort               (then /houses.html?view=village)
    npx tsc --noEmit -p .    npm test    npm run validate    npm run build

`finished.py` prints `TOO MANY` or `BAD` when a block breaks its limits. Review pictures come from the page through
`scripts/shot.mjs`; the views are listed at the end of `houses.ts`.

Last run on `09d7637`: type check, tests and build passed. `validate --strict` fails on one warning from the
sound package: `sounds.radio` is 323 s long and the budget is 300 s. The houses are not covered by the validator yet.
Nothing was run again for this note.

## Next step

Add the missing blocks to `finished.py`, export, and build one test house on the page through the game's own names.
That proves the table before the far versions and the package are made.
