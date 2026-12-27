# Reports to the game

## 27 December: the bases' guns (orders 6 and the sentry from 7) · `feat/base-guns`

**Ready to try.** Waiting for the owner's yes to merge. Picture: `docs/pictures/base-guns.jpg` (whole on the left, destroyed on the right).

**Done**

1. `emplacement.aa_gun_generic` (twin barrels), `emplacement.at_gun_generic` (long barrel behind a shield) and `emplacement.sentry_generic` (tripod), all 0.1.0, each whole and destroyed.
2. A new package type, `emplacement`: contract 0.24, section 12. Three still meshes under `foot`, `turn` > `tilt`, one material, so all guns of a kind can be drawn with instances.
3. Marks for the muzzles, the side's lamp, the player's camera, his place on the floor and his hands.

**Know before you start**

- Set `turn.rotation.y = yaw` and `tilt.rotation.x = -pitch`. The ranges are in `joints`.
- A destroyed gun has the same nodes. Swap the meshes and keep the aim. **The sentry is different:** it is tipped over a folded leg, so turn its root and leave `turn` and `tilt` at 0.
- `lamp` is a place, not a light: the game puts the side's colour there.

**Checks**

- Type check, tests, build and integration build pass. `npm run validate`: 37 packages, 0 errors, 1 warning (the known one from `sounds.radio`).
- All three whole guns were turned through their full range in Blender: nothing touches. So was the destroyed anti-tank gun.
- Reference reviewer: all three pass, whole and destroyed, no high or medium finding.
- All three load in the workbench.

**Missing or not tested**

- Not loaded in the game or in a separate scene, and nothing measured on an M1.
- No clip yet for a person at the gun; the hands' marks are there for it.
- The far level is about 1,000 to 2,100 triangles, because the texture seams stop it going lower.
- The destroyed anti-air gun's torn metal brushes its cradle above 67° of tilt.
- Low findings are in each gun's `reviews/` folder.

## 2026-12-26 · Three class guns, and weapons that lie against the back · `feat/class-guns`

The commit is the newest one on the branch with this report in it. Waiting for the owner's approval to merge.

**Done**

1. `weapon.smg_generic` (medic), `weapon.lmg_generic` (support) and `weapon.marksman_generic` (recon), all 0.1.0, medium slot.
   Under 8,000 triangles for other players, under 16,000 in first person, about 5 MB each with both levels.
2. Grip, support hand, magazine, stock and sight line are where the carbine has them, so the carbine's pairing and clips serve
   all of them. No new clips to load.
3. Every gun has its sight on the node `optic`; the machine gun has folded legs on `bipod`.
4. `stowFit` in every character's manifest: a small transform per gun that lays it against that character's back, and the
   pistol inside its holster. `character.rugged_operator` 0.8.2 and the rebels 0.1.1 differ from before only in the manifest.

**Know before you start**

- To use `stowFit`, set it as the local transform of the stowed gun. Fade it out in a draw clip before the first `attach_hand*`
  marker, and in for 0.3 s after `attach_stow` (contract 0.21, section 3). Without it everything works as before.
- The machine gun has no reload of its own yet: in `reload_medium` the left hand sinks into the box.
- The recon's rifle fires single shots and loads itself: no bolt clip.
- The game decides zoom, reticle, damage and rate of fire.

**Checks**

- Type check, tests, build and integration build pass.
- `npm run validate`: 34 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- In the workbench: all three guns aimed, reloaded and stowed on the operator and the jacket rebel; draws of the carbine and the launcher
  on the jacket rebel; the pistol in the holster on all four characters.
- Reference reviewer: all three guns pass in shape and textures, no high or medium finding.

**Missing or not tested**

- Not loaded in the game or in a separate scene. Nothing measured on an M1.
- Prone, vehicles and the first-person view were not checked with the new guns. The long ones reach low on the leg when stowed.
- Low findings are in each gun's `reviews/` folder.

## 2026-12-25 · The three rebels · `feat/rebels`

The commit is the newest one on the branch with this report in it. `main` is merged in. The owner approved it and it is in
`main`.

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
