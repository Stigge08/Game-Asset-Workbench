# Release checks

What was actually run before each release, the results, and what is still manual. The newest release is first.

## character.rugged_operator 0.8.0 and animations.male_operator 1.2.0 (2026-12-23)

Realism pass on the character and every clip, a new way to draw the launcher, and the first vehicle clips. Asset contract 0.12, humanoid template 1.5.0.

| Item | LOD0 | LOD1 | Budget |
|---|---|---|---|
| Triangles | 39,443 | 10,930 | 40,000 / 12,000 |
| Download | 5,185 KB | 528 KB | first download with clips 6,556 KB of 6,656 KB |

| Check | Result |
|---|---|
| `npm run validate -- --strict` | 9 packages, 0 errors, 0 warnings |
| `npm test`, type checks, `npm run build`, `npm run integration:build` | passed |
| Clips against 1.0.0 | the 37 clips keep their names, lengths, markers and speeds, except `draw_heavy` and `stow_heavy`: new markers `attach_hand_r` / `attach_hand_l` and new times. All motion is re-keyed |
| `npm run blend-check` | 34 of 65 checks over its strict limits (41 of 53 before). Feet at the joins: 0 to 9 mm, 44 mm into run from the vaults (were 83 to 405 mm). What is left is mostly hand speed at loop seams, a knee 14 mm off at `idle`, and free arms |
| Vehicle clips on `vehicle.patrol_generic` | head clear of roof and windscreen; cloth and boots overlap door, sill and steering shroud by 1 to 4 cm for a few frames. Hands leave their hold point by up to 43 mm at the end of three holds (limit 15) |
| Independent scene, pinned to these versions | all 8 character checks and all 7 vehicle checks passed (headless Edge, GTX 1070). 24 characters with rifles: 60 fps, 9.6 ms CPU, 8.2 ms GPU, 793 draw calls |
| `npm run vehicle-check` | passed |
| Reference reviews | weapon clips pass; vehicle clips pass 2, both medium findings fixed; character pass 3 with open findings, see below |

The export stores the cloth and gear normal maps at 1K (`--normal-tex`); colour maps and the face stay at 2K.

### Outstanding

- Character review pass 3 has one high finding (the hair, only with the helmet off) and six medium ones (boots, soles, dirt on the skin, hair at the nape, knee pads, overall value). The owner released this build without another round; the changes are prepared on `feat/character-polish`.
- Passenger, rear seat and gunner clips are not made.
- Clips were judged from rendered frames, not in motion in the browser.

## vehicle.patrol_generic_wreck 0.1.0 (2026-12-23)

Burnt-out version of the patrol truck, contract 0.14. Sizes and budgets are in [its README](../art/vehicles/patrol_generic_wreck/README.md).

| Check | Result |
|---|---|
| `npm run validate -- --strict` | 17 packages, 0 errors, 0 warnings; the package is 2,167 KB |
| `npm test`, type check, `npm run build`, `npm run integration:build`, `npm run vehicle-check` | passed; new validator cases for wrecks |
| Intact truck rebuilt with the changed shared scripts | exported package byte-identical |
| Independent scene, `/vehicle.html?vehicle=vehicle.patrol_generic_wreck@0.1.0` | all 5 checks passed: every LOD loads, bones match the intact truck, one draw call, loose parts fill their boxes, both resting poses touch the ground |
| Independent scene, intact truck | all 6 checks still passed (timing skipped) |
| Drive page, press B | parts come to rest within 1.2 cm of flat ground in LOD0 and LOD1; repair restores every part |
| Reference review | shape passes 1 to 3, textures passes 1 to 3; no high or medium finding left |

Outstanding: look in the game's lighting, frame time not measured, no fire or smoke in the workbench, and in LOD2 a thrown rim can float up to 8 cm.

## vehicle.patrol_generic 0.2.0 (2026-12-23)

First vehicle, contract 0.11. One skinned mesh with 103 bones, two paint schemes, three LODs.

| Item | LOD0 | LOD1 | LOD2 | Budget |
|---|---|---|---|---|
| Triangles | 99,187 | 34,882 | 7,884 | 100,000 / 35,000 / 8,000 |
| Draw calls | 4 | 4 | 2 | 4 |
| Largest texture | 2048 | 1024 | 512 | 2048 / 1024 / 512 |

| Check | Result |
|---|---|
| `npm run validate -- --strict` | 7 packages, 0 errors, 0 warnings; the package is 5,688 KB with both schemes |
| `npm test`, `npm run build`, `npm run integration:build` | passed; new validator cases for paint schemes |
| `npm run vehicle-check` | all 25 driving checks passed |
| `clearance.py` | clear at 39.9° inner and 29.5° outer lock, through the whole suspension travel |
| `seat_check.py` with `character.rugged_operator` | driver, passenger, rear left and gunner fit |
| Reference review | textures passes 1 to 4; no high or medium finding left |

### Independent browser scene (`integration/vehicle.html`, loads `release/` only)

Headless Edge, NVIDIA GTX 1070, Windows 10. Run it with `npm run integration`, then open `/vehicle.html`.

| Check | Result |
|---|---|
| Load all LODs, one rig, every listed node present | passed |
| Metres, +Y up, front towards +Z | size 2.65 × 3.07 (with antenna) × 5.44 m; lowest point 0; wheel centres match the manifest |
| Suspension posed from the contract text | wheel height error 6 mm at most; coils stretch 0.89 to 1.16 |
| Doors | all four open outwards and carry their handle |
| Paint scheme | `woodland` fits by material name |
| LOD choice by screen height | LOD0 at 6 m, LOD1 at 25 m, LOD2 at 120 m |

Eight vehicles with one shadow-casting sun, same view. Median time from draw to finished GPU work:

| LOD | ms/frame, earlier run | ms/frame, card busy | Draw calls | Triangles (with shadow pass) |
|---|---|---|---|---|
| LOD0 | 23.2 | 65.1 | 65 | 1,586,994 |
| LOD1 | 12.5 | 33.9 | 65 | 558,114 |
| LOD2 | 6.1 | 14.0 | 33 | 126,146 |

Another program was using the same graphics card. The first column was measured on a build of the same version with 0.7 % fewer triangles, before the last paint and wheel fixes; the second is the published package with the card about 57 % busy (middle of three runs). Repeat it on an idle machine before using it as a budget.

### Still manual or outstanding

- Driving in a headed browser with the final look, and performance on the game's target devices.
- The operator's enter, seated and exit clips do not exist yet, so the entry, handle, step and grab points are drafts.
- The gunner was checked facing forward only.
- Lamps have no emissive map.
- Physics: the tuning values are starting points; verify them in the game.

## animations.male_operator 1.1.0 and character.rugged_operator 0.7.1 (2026-12-22)

Contract 0.10, clip batch 1. Built from the humanoid template 1.4.0 (new stage `08e_locomotion`).

| Package | Version | Notes |
|---|---|---|
| `animations.male_operator` | 1.1.0 | 45 clips: the 37 of 1.0.0 with identical samples, plus `sprint`, `walk_back`, `run_back`, `walk_strafe_l`/`_r`, `run_strafe_l`/`_r`, `ready_light`; `moveDirection` on the new locomotion, `layerYawDeg` on the held clips; 677 KB |
| `character.rugged_operator` | 0.7.1 | the pistol pairing adds `ready_light`; names `^1.1.0`; LOD and ragdoll files byte-identical to 0.7.0 |
| weapons | unchanged | as for 0.6.0 |

| Check | Result |
|---|---|
| `npm run validate -- --strict` | 6 packages, 0 errors, 0 warnings |
| `npm test` | passed, with new checks: invalid `moveDirection`, `moveDirection` without `referenceSpeed`, invalid `layerYawDeg` |
| `npm run build`, `npm run integration:build` | passed |
| Earlier clips against 1.0.0 | all 37 clips sample-identical in the GLB; manifest fields unchanged apart from the added `layerYawDeg` |
| Stage 08e checks (renders/08e_locomotion_report.json) | no joint-limit overshoot in any new clip; planted-foot slide in the ground frame 0.01–0.09 mm/frame (sprint, backward), 2.8 mm/frame at toe-off (walk strafes), about 8 mm/frame at the push-off frame (run strafes, where the ground moves 80 mm per frame) |
| Independent scene, pinned `character.rugged_operator@0.7.1` + `animations.male_operator@1.1.0` | all eight checks passed (new: layers). The muzzle over locomotion legs with `layerYawDeg` stays within ±3.5° of ahead for the new clips and within ±6.4° for `walk` and `run`; without it, it is 14–26° off. Other values as for 0.7.0 (45 clips loaded, support gap 0 mm, `mag_out` 0.517 s, `mag_in` 2.067 s, hit peaks 32.6° / 7.8° / 18.7°, LOD1 from 9.0 m). 24 pairs: LOD0 CPU 3.37 ms, GPU 7.96 ms; LOD1 CPU 3.29 ms, GPU 5.99 ms; first download 6,335 KB |

Still outstanding: as for 0.6.0; first-person clips come with the first-person project.

## character.rugged_operator 0.7.0 and animations.male_operator 1.0.0 (2026-12-22)

Contract 0.9: the clips move out of the character into the shared animation package of its body
class. Built from the humanoid template 1.3.0. The animation package starts at 1.0.0 so the character's
`^1.0.0` accepts later clip batches (1.1.0, …) without a new character version.

| Package | Version | Notes |
|---|---|---|
| `character.rugged_operator` | 0.7.0 | meshes, sockets, pairings, ragdoll; names `animations.male_operator` `^1.0.0`; 5,643 KB |
| `animations.male_operator` | 1.0.0 | the 37 clips of 0.6.0, clip file byte-identical; 590 KB |
| weapons | unchanged | as for 0.6.0 |

| Check | Result |
|---|---|
| `npm run validate -- --strict` (run by the publisher) | 6 packages, 0 errors, 0 warnings; first download (meshes and clips) 6,210 KB of 6,656 KB |
| `npm test` | passed, with new checks: animation package unknown, out of range, other body class, bone missing in the character, character still shipping clips, pairing clip missing from the animation package |
| `npm run build`, `npm run integration:build` | passed |
| New character end to end (`char:new` copy of this spec, built as a non-reference character, then deleted) | built in 36 min without the 08 stages; reports 01 to 07 and 10, LOD triangles per node, bones, sockets, ragdoll and pairings identical to this character (only timings differ); its manifest names `animations.male_operator` `^1.0.0` |
| Clip data against 0.6.0 | clip file identical (SHA-256); the 37 clip entries identical; pairings identical |
| Traversal testbed, all 12 scenarios, headless Chrome | ran with no errors; stairs −3.5 / +0.9 cm, crouch −3.4 / +1.3 cm, vault entries as in the clips |
| Independent scene, pinned `character.rugged_operator@0.7.0` + `animations.male_operator@1.0.0` | all seven checks passed, same values as 0.6.0 (37 clips, support gap 0 mm, `mag_out` 0.517 s, `mag_in` 2.067 s, hit peaks 32.6° / 7.8° / 18.7°, LOD1 from 9.0 m); 24 pairs: LOD0 CPU 3.15 ms, GPU 8.04 ms; LOD1 CPU 3.14 ms, GPU 7.15 ms |

Still outstanding: as for 0.6.0.

## character.rugged_operator 0.6.0 (2026-12-22)

| Package | Version | Notes |
|---|---|---|
| `character.rugged_operator` | 0.6.0 | contract 0.8; 37 clips (08d traversal, crouch, downed recovery); LOD0 34.0k tris, LOD1 11.9k tris; 6,232 KB of 6,656 KB |
| `weapon.rifle_generic` | 0.1.4 | blockout; paired `^0.1.4` |
| `weapon.pistol_generic` | 0.1.1 | blockout |
| `weapon.launcher_generic` | 0.1.3 | blockout |
| `weapon.grenade_generic` | 0.1.2 | blockout |

Published with `npm run publish:packages`. The weapons are unchanged from 0.5.1.

### Automated checks run

| Check | Result |
|---|---|
| `npm run validate -- --strict` (run by the publisher) | 5 packages, 0 errors, 0 warnings |
| `npm test`, `npm run build`, `npm run integration:build` | passed |
| Traversal testbed, headless Chrome (results in [traversal-testbed.md](traversal-testbed.md)) | all scenarios ran; vaults, stairs, crouch and downed as recorded there |
| Full rebuild from the humanoid template 1.0.0 (`npm run char -- rugged_operator`) | reports, manifest and clip file identical to 0.6.0; renders pixel-identical; AO bake noise ≤ 4/255 in a few cloth and gear pixels, so the released LOD0 was kept |

### Independent browser scene (`integration/`, loads `release/` only)

`integration/packages.json` changed from `@0.5.1` to `@0.6.0`; nothing else. Headless Chrome 159 (ANGLE Metal, Apple M1, 8 GB), 1600 × 1000, pixel ratio 1. All seven checks passed.

| Check | Result |
|---|---|
| Load every file and clip listed in the manifest | 37 clips, none missing; download 6,240 KB; parse 194 ms (local) |
| Pairing range: rifle 0.1.4 against `^0.1.4` | in range |
| Height and facing | 1.857 m (with helmet), floor at 0, toes 0.131 m ahead of the ankle on +Z |
| Rifle on `socket_hand_r` with no offset; `aim_medium` | support-hand gap 0.000 m; muzzle 0.546 m forward, 1.490 m high |
| Reload marker lookup | `mag_out` fired at 0.517 s, `mag_in` at 2.067 s (markers 0.50 and 2.05); magazine seat error 4 mm |
| Hit region → additive clip | `hit_arm_l` over walk 32.6° peak; `hit_torso` over run 7.8°; `hit_head` over walk 18.7°; all 0.0° after 0.6 s |
| LOD switch by `screenHeightMin` 0.25 | LOD1 from 9.0 m at a 45° FOV; animation carries over |
| Performance, 24 pairs | LOD0 CPU 3.31 ms, GPU 7.89 ms; LOD1 CPU 3.24 ms, GPU 6.40 ms; 793 draw calls (same as 0.5.1) |

### Still manual or outstanding

As for 0.5.1, plus the accepted 08d items in [08d_motion_pass2.md](../art/characters/rugged_operator/reviews/08d_motion_pass2.md): `draw_heavy` left grip, grenade shoulder, `stow_heavy` helmet contact, `vault_medium` hip 2.1°, `crouch_walk` floor −10 mm. The launcher pose and back position are to be reworked with the final launcher model.

## character.rugged_operator 0.5.1 (2026-12-22)

| Package | Version | Notes |
|---|---|---|
| `character.rugged_operator` | 0.5.1 | contract 0.7; 27 clips; LOD0 34,048 tris, LOD1 11,897 tris; 6,130 KB of 6,144 KB |
| `weapon.rifle_generic` | 0.1.4 | blockout; paired `^0.1.4` |
| `weapon.pistol_generic` | 0.1.1 | blockout |
| `weapon.launcher_generic` | 0.1.3 | blockout |
| `weapon.grenade_generic` | 0.1.2 | blockout |

Published with `npm run publish:packages` to `release/packages/<id>/<version>/`.

### Automated checks run

| Check | Result |
|---|---|
| `npm run validate -- --strict` (run by the publisher) | 5 packages, 0 errors, 0 warnings |
| `npm test` (validator self-test with broken fixtures) | passed |
| `npm run build` (workbench: type check and build) | passed |
| `npm run integration:build` (independent scene: type check and build) | passed |
| Publisher immutability: republish 0.1.4 with a changed manifest | refused with "bump the version" (exit 1); identical bytes republish as a no-op |
| Traversal testbed, 7 scenarios, headless Chrome (0.4.0 meshes and clips; results in [traversal-testbed.md](traversal-testbed.md)) | all ran, no console errors; vault and hits rerun on 0.5.0 |

### Independent browser scene (`integration/`, loads `release/` only)

The scene shares no code with the workbench. It ran in headless Chrome 159 (ANGLE Metal, Apple M1, 8 GB) at a 1600 × 1000 viewport, pixel ratio 1.

| Check | Result |
|---|---|
| Load every file and clip listed in the manifest | 27 clips, none missing; download 6,161 KB; parse 170 ms (local) |
| Pairing range: rifle 0.1.4 against `^0.1.4` | in range |
| Height and facing | 1.857 m (with helmet), floor at 0, toes 0.131 m ahead of the ankle on +Z |
| Rifle on `socket_hand_r` with no offset; `aim_medium` | support-hand gap 0.000 m; muzzle 0.546 m forward, 1.409 m high |
| Reload marker lookup | `mag_out` fired at 0.517 s, `mag_in` at 2.067 s (markers 0.50 and 2.05; 60 Hz steps); magazine seat error 4 mm |
| Hit region → additive clip | `lowerarm_l` → `hit_arm_l` over walk: 36.5° peak; `spine_02` → `hit_torso` over run: 7.8°; `head` → `hit_head` over walk: 18.7°; all 0.0° after 0.6 s |
| LOD switch by `screenHeightMin` 0.25 | LOD1 from 9.0 m at a 45° FOV; animation time carried over. At that distance the two LODs look the same (`renders/G_integration_lod_switch.png`) |

### Performance: same scene, camera, device and load

The load is N character–rifle pairs walking (rifle stowed on `socket_back`) with one shadow-casting sun, measured over 3 s after a 30-frame warm-up. GPU time comes from `EXT_disjoint_timer_query_webgl2`. The frame rate is capped at 60 by vsync in both cases.

| Pairs | LOD | CPU ms/frame | GPU ms/frame | Draw calls | Triangles |
|---|---|---|---|---|---|
| 24 | LOD0 | 3.17 | 7.84 | 793 | 1,565,378 |
| 24 | LOD1 | 3.16 | 6.08 | 793 | 576,338 |
| 96 | LOD0 | 15.28 | 11.72 | 3,169 | 6,261,506 |
| 96 | LOD1 | 15.01 | 8.00 | 3,169 | 2,305,346 |

What changes with LOD1: triangles −63%, GPU time −22% (24 pairs) to −32% (96 pairs), download 426 KB instead of 5,198 KB for that mesh. CPU time and draw calls do not change: per-pair CPU cost is animation plus 33 draw calls.

Of those 33 draw calls, the rifle blockout's 21 separate meshes are the largest share. Merge the static rifle parts into one mesh (keep `magazine` and `charging_handle` separate) when the final weapon is authored. The reduced-bone variant is not needed on this evidence: the CPU cost is dominated by draw calls, not skinning.

### Release gate

1. Changed one animation in Blender: `hit_torso` peak raised (flex −10° → −14°, twist 8° → 11°) in `08c_motion.py`. Ran 08c in full: no joint-limit overshoot.
2. Exported 0.5.1 (`09_lod_export.py`), published it, and changed only `integration/packages.json` from `@0.5.0` to `@0.5.1`.
3. The external scene loaded 0.5.1: the `hit_torso` peak over run went from **6.04° to 7.80°**, and every other check was unchanged and passing.

### Still manual or outstanding

- **Other devices.** Everything ran on one M1 in headless Chrome. Repeat the performance table on the game's target devices (a mid-range Windows laptop, a phone) in a headed browser; vsync and power states differ.
- **Visual check in a headed browser** of the workbench and the integration scene. The screenshots were reviewed; interactive orbiting was not tested.
- **Physics.** The ragdoll profile is a draft; verify it in the game.
- **Weapons are blockouts** (placeholder look); see the draw-call note above.
- **Deferred traversal clips:** ladder, rope, mantle, medium and high vaults, and a crouch for the clearance bars ([traversal-testbed.md](traversal-testbed.md)).
- **Deferred low review findings** for the user to decide (listed in the per-stage reviews under `art/characters/rugged_operator/reviews/`).
