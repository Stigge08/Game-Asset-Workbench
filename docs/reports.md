# Reports to the game

## 2026-12-25 · The three rebels · `feat/rebels`

The commit is the newest one on the branch with this report in it. `main` is merged in. It goes into `main` when the owner
says yes.

**Done**

1. `character.rebel_vest`, `character.rebel_jacket` and `character.rebel_recon`, all 0.1.0, about 38,000 to 39,500 triangles near and
   11,000 to 11,600 far. Two materials each.
2. The vest and jacket are rebuilt. Hide the node `helmet` when a hit knocks it off: under it is a whole head with cropped
   hair, near and far. The recon wears no helmet.
3. Character template 1.9.1.

**Know before you start**

- They use the operator's skeleton, sockets and clips (`animations.male_operator` 1.5.0).
- A rebel has the nodes `body`, `clothing` and, with a helmet, `helmet`. There is no hair node to switch. Contract 0.20.
- Rifle and launcher stand a little off the back.

**Checks**

- Type check, tests, build and integration build pass.
- `npm run validate`: 31 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- The bare heads were checked in the workbench from the front, side, back and above, near and far.
- Reference reviewer: all three pass, no high or medium finding.

**Missing or not tested**

- Not loaded in the game or in a separate scene. Nothing measured on an M1.
- The recon was not rebuilt with template 1.9.1. It has no helmet, so the main change does not touch it.
- `npm run publish:packages` was not run: it stops at the strict warning.
- Small open findings are in `art/characters/rebel_recon/reviews/`.

## 2026-12-25 · Attack helicopter and its wreck · `feat/vehicle-helicopter`

The commit is the newest one on the branch with this report in it. `main` is merged in. The owner approved it and it is in `main`.

**Done**

1. `vehicle.attack_heli_generic` 0.1.0, unchanged since the last push: four detail levels, about 3 MB.
2. `vehicle.attack_heli_generic_wreck` 0.1.0: 42,153 / 13,998 / 3,695 triangles, one draw call, 2.3 MB. Same origin and bones as the intact one, so swap them in the same frame.
3. Nine loose parts with mass and physics box: both canopies, two rotor blades, three rocket pods, the right wheel and the whole tail.
4. Two resting poses, five points for fire and smoke, and its own collision boxes.
5. `/fly.html` in the workbench: B shoots it down, on the ground or in the air.
6. Vehicle template 1.4.0 with shared wreck tools. The truck's package did not change.

**Know before you start**

- The contract's vehicle section is now version 0.19. A helicopter wreck has no `wheelbase` and `track`; use its `collision` boxes.
- The tail leaves on the `tail_rotor` bone.
- The two blades that stay on were shaped for flat ground.
- The game adds the fire and smoke, and the fall from the air. The workbench only shows a simple drop.

**Checks**

- Type check, tests, build, integration build and `vehicle-check` pass.
- `npm run validate`: 28 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- The swap was tested in Chrome on the ground and from 25 m, with all three levels of the wreck on the ground.
- Reference reviewer: shape PASS in pass 3, textures PASS in pass 4. One small paint change and a missing wheel in LOD2 were fixed after that and checked by the author only.

**Missing or not tested**

- Not loaded in the game or in a separate scene. Nothing measured on an M1.
- `npm run publish:packages` was not run: it stops at the strict warning.
- One 1024 texture covers 13 m, so the wreck looks soft from close by.
- No clips for getting in, sitting or getting out.

## 2026-12-25 · Houses · `feat/buildings`

The commit is the newest one on the branch with this report in it. `main` is merged in.

**Done**

1. The missing blocks, and `floor` and `rail` in the game's sizes. The outside steps come in five flights and the gate has a ramp.
2. The table, `table.json` in the package. Proved with all 19 houses of the village as `shared/build.js` (3f2b77a) makes them: `/houses.html?set=game`.
3. Far versions of all 47 blocks. A wall has 30 triangles, a window 66, a roof block 12.
4. The package `building.village` 1.0.0 in `art/buildings/village/export/`, 10.3 MB, with contract section 11, validator and publishing.
5. The notes: [village-houses.md](village-houses.md).

**Know before you start**

- The village with shadows is 289,000 to 426,000 triangles from the ground, with every house drawn. The room left in the picture was about 290,000. The game's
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
