# Reports to the game

## 2026-12-25 · Houses · `feat/buildings`

The commit is the newest one on the branch with this report in it. `main` is merged in.

**Done**

1. The missing blocks, and `floor` and `rail` in the game's sizes. The outside steps come in five flights and the gate has a ramp.
2. The table, `table.json` in the package. Proved with all 19 houses of the village as `shared/build.js` (3f2b77a) makes them: `/houses.html?set=game`.
3. Far versions of all 47 blocks. A wall has 30 triangles, a window 66, a roof block 12.
4. The package `building.village` 1.0.0 in `art/buildings/village/export/`, 10.3 MB, with contract section 11, validator and publishing.
5. The notes: [village-houses.md](village-houses.md).

**Know before you start**

- The village with shadows is 287,000 to 421,000 triangles from the ground, with every house drawn. The room left in the picture was about 290,000. The game's
  own culling should bring it down; measure it.
- The near material is dear, mostly for its computed noise. Start with `HOUSE_LEAN` on the M1. Nothing was measured on an M1.
- 120 to 160 draw calls, because near, far and shadow are separate meshes per block.
- Subtract the house's ground level from the height the weathering uses.

**Checks**

- Type check, tests and build pass.
- `npm run validate`: 26 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- Review by the reference reviewer: pass 1 one medium finding, fixed; pass 2 PASS.

**Missing or not tested**

- The package has not been loaded in the game or in a separate scene, and `npm run publish:packages` was not run: it stops at the strict warning.
- The advice for the game's broken shapes is untested.
- The switch at 30 m was compared in still pictures, not in motion.
- The drop of the land under the test houses is made up.
- Cut pieces and the trial wall: not started, as ordered.
