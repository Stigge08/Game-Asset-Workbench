# character.rugged_operator

Realistic special-operations soldier. This is the first character in the pipeline.

- **References:** `Image Reference Library/Charachters/Rugged operator/` (8 sheets).
- **Spec:** 183 cm, 86 kg, athletic male, 34.
- **Research to check against:** [docs/character-realism-reference.md](../../../docs/character-realism-reference.md)

## Build stages

Built from the shared humanoid template ([_template/README.md](../_template/README.md)); the stage scripts live in `art/characters/_template/stages/`. Rebuild with `npm run char -- rugged_operator` (all stages) or `npm run char -- rugged_operator --from <stage>`. This is the template's reference character. His face, look, camo palette and package version are in [character.json](character.json); his body shape is the template's `male_operator` body class. He is that class's reference character, so his stage 09 also writes the shared clip package `animations.male_operator` (`art/animations/male_operator/export/`). Each stage:

- loads the previous stage's `source/*.blend`
- saves its own `.blend`
- writes review renders and a JSON report to `renders/`

| Stage | Status | Output |
|---|---|---|
| `01_body.py` | **locked** | MPFB body at 1.83 m with detail targets for an athletic operator; eyes, brows, lashes, hair; skin; `game_engine` rig; landmark report |
| `02_clothing.py` | **locked** (review passes 2–4 in `reviews/`) | combat shirt (quarter-zip collar worn open in a V, sleeves pushed to mid-forearm with a thin flat roll, sleeve pockets, tucked) and cargo trousers (thigh and calf pockets, boot blousing); NYCO cloth sim; HIGH bake source and LOW game mesh; hidden body removed with overlap at every opening |
| `03_gear.py` | **locked** (03a–03d, reviews in `reviews/`): 03a (boots, gloves, knee pads, belt and pouches) **locked**; 03b (plate carrier) **locked** after the final low fixes (cummerbund 13 cm with limited flare, strap follows the chest, no shirt clipping, measured); 03c (helmet, headset, chin strap, hair_helmet variant) **locked**; 03d (empty drop-leg holster on the right thigh; the pistol is a separate weapon asset on `socket_holster_r`, frame recorded in the gear report) **locked** | carrier, belt, holster, helmet, pads, gloves, boots |
| `04_uv_bake.py` | **locked** (04b, reviews in `reviews/`) | UVs for 3 texture sets; normal, AO and curvature bakes |
| `05_texture.py` | pass 05c, review pass 3 ([05c_character_pass3](reviews/05c_character_pass3.md)), open findings there | procedural maps at 2K per texture set from our own 3D noise on the rest position plus the 04 AO and curvature: generic multi-tone camo (shirt, pants, helmet; faint on the coyote carrier and pouches), cavity dirt, edge fade and scuffs, dust, grime zones (knees, seat, elbows, hems), mud from the boots up, forearm and glove grime, stubble, rebuilt eyes, skin set to a sun-tanned mean (sRGB 0.66, 0.48, 0.38) with AO rebaked without the removable helmet and headset, stubble wrapping to the ears, dark-brown matte bare-head hair with a ragged soft hairline, brown brows and lashes, alpha only on brows and lashes (pass 05b); roughness per material, metalness 0, packed ORM (R AO, G roughness, B metal). Output `textures_master/<set>_basecolor.png`, `<set>_orm.png`; review renders `renders/05a_*`, `renders/05b_*` incl. workbench screenshots |
| `06_rig.py` | **locked** (06b) | 06a: floor at z 0, `root`, twist and helper bones, joint centres, 9 sockets (67 deform bones). 06b: control rig and joint limits. Thigh roll aligned to the flexion axis (fix found in 08) |
| `07_skin.py` | **locked** (07a) | binds every weighted mesh, incl. bare-head `hair` (fix found in 09); twist and helper weights, cloth from body with anchors, rigid gear on one bone, ≤ 4 influences; stress poses with layer clipping counts |
| `08_anim.py` | in review (08h, after user feedback) | relaxed weight-on-one-leg idle (6.7 s, slowed to about 0.6×), walk (1.41 m/s, loading-response knee, trailing forearm and wrist), run (3.48 m/s), in place, baked to the deform bones; elbow values are true angles (the rest pose already bends 45.6°); checks: stance slide, floor contact, joint limits, hand-vs-gear clearance, markers `foot_l_down` / `foot_r_down` |
| `08b_weapon_anim.py` | review pass 4 | 13 weapon clips on the shared rig, IK-solved with the hands locked to weapon nodes: carbine `ready_medium`, `aim_medium`, `draw_medium`, `stow_medium`, `reload_medium`; pistol `aim_light`, `draw_light`, `stow_light`, `reload_light`; launcher `aim_heavy`, `draw_heavy`, `stow_heavy`; `grenade_throw`. Markers `attach_hand`, `attach_stow`, `mag_out`, `mag_in`, `grenade_spawn`, `grenade_release`. Aim posture solved per weapon (stock slide, hip hinge, head to the sight line); report and pairing data in `renders/08b_weapon_anim_report.json` |
| `08c_motion.py` | review pass 5 | `turn_l_90` / `turn_r_90` (in place, `turnDeg`), `jump_start`, `fall` (loop), `land`, `vault_low` (step-over of a 0.50 × 0.25 m wall, `travel` 1.6 m forward, `traversal` reference dimensions; wall clearance 7.2 mm), `downed` (held last frame, per-frame floor solve) and additive upper-body hits `hit_head`, `hit_torso`, `hit_arm_l`, `hit_arm_r` (reference frame 0). No joint-limit overshoot; floor penetration at most 7.6 mm. Report `renders/08c_motion_report.json` |
| `08d_motion.py` | pass 08d-4 ([08cd_motion_pass2](reviews/08cd_motion_pass2.md)) | final animation pass: `vault_low` re-authored as a walking step-on over two strides (1.4 m/s kept, entry 1.10 m, `travel` 2.80 m), `vault_low_run` (hurdle step at 3.5 m/s), `vault_medium` (speed vault over 1.00 × 0.30 m, left hand planted, carbine in hand, entry 1.42 m), `stairs_up` / `stairs_down` (contract stair rise 0.175, going 0.28; toes clear the nosings), crouch set `stand_to_crouch`, `crouch_idle`, `crouch_walk` (helmet 1.29 m under the 1.35 m bar; wide turned-out stance, bend at the hips and lower back with a flat upper back, head level), `crouch_to_stand` (real steps), `downed_recover` (supine to the left elbow, right hand to the carrier) and `downed_wave` (loop, right arm raised above the head) for the ragdoll hand-off. Ankle guard (dorsiflexion limit with heel lift, toe bend), knee poles from the leg direction, per-foot ground. Report `renders/08d_motion_report.json` |
| `08e_locomotion.py` | pass 08e-5, review pass 4 ([08e_locomotion_pass4](reviews/08e_locomotion_pass4.md)) | clip batch 1 (animations 1.1.0): `sprint` (5.2 m/s), `walk_back` (0.97 m/s) and `run_back` (2.5 m/s) as reversed forward gaits, `walk_strafe_l`/`_r` (0.93 m/s, sidestep, hips square, feet never cross) and `run_strafe_l`/`_r` (2.4 m/s shuffle), `moveDirection`; `ready_light` (pistol low ready); layered previews (legs plus weapon upper body, contract layering rule) with muzzle checks. No joint-limit overshoot. Report `renders/08e_locomotion_report.json` |
| `08f_vehicle.py` | review pass 2 ([08f_vehicle_pass2](reviews/08f_vehicle_pass2.md)) | `vehicle_enter_driver`, `vehicle_drive`, `vehicle_exit_driver` for the vehicle class `light_4x4`. A solver fits every key to the vehicle and keeps its corrections in `08f_fit.json`; needs the vehicle's Blender source (`VEHICLES`) only for the overlap check and renders |
| `08g_revive.py` | review pass 2 ([08g_revive_pass2](reviews/08g_revive_pass2.md)) | `revive_other_enter`, `revive_other_loop`, `revive_other_exit`: a helper kneels by a fallen soldier, works on them and stands up (animations 1.3.0). With it 08d-5: `downed_recover` and `downed_wave` lie on the ground |
| `08h_prone.py` | review pass 3 ([08h_prone_pass3](reviews/08h_prone_pass3.md)) | `prone_idle`, `aim_prone_medium`, `prone_crawl` (0.5 m/s), `crouch_to_prone`, `prone_to_crouch`, `reload_prone_medium`, all with the carbine (animations 1.4.0) |
| `08i_getup.py` | [pass 3](reviews/08i_getup_pass3.md) | `downed_get_up`: from `downed_wave` up onto the feet and into `idle` (animations 1.5.0) |
| `09_lod_export.py` | exported 0.8.0 ([release checks](../../../docs/release-checks.md)) | 0.8.0: LOD0 39.4k tris, LOD1 10.9k, 48 clips in `animations.male_operator` 1.2.0; 0.6.0: stage 08d clips (37 clips; clip file 581 KB with baked keys kept and compact JSON); 0.5.2: bare-head hair and skin tone (pass 05b); 0.5.1: stronger `hit_torso` (release gate); 0.5.0: stage 05 maps (base colour, ORM); LOD0 34.0k tris, LOD1 11.9k tris without normal maps, 27 clips (rest-value channels dropped per clip, int16 rotations, 506 KB), draft ragdoll profile `rugged_operator_ragdoll.json` (16 bodies, 15 joints), pairings with the four weapons; LOD0 normals at UASTC RDO 5, base colour ETC1S 176; 0.5.2 was 6,137 KB, 0.6.0 is 6,232 KB of 6,656 KB (budget raised to 6.5 MB in contract 0.8) |
| `10_pairing.py` | check | full loadout on the stow sockets: body and gear clearance per weapon, carbine-launcher back pair (13 mm), review renders `10a_stow_*` |

**Original build order** (follows `ASSET_PIPELINE_IMPLEMENTATION.md`): 06 rig → 07 skin → 08 idle/walk/run → 09 first export to the workbench → rifle blockout held from `socket_hand_r` without offsets (doc step 2) → aim and reload (doc step 3) → 05 textures → **final polish pass**: a full review of the exported character in the browser workbench, then all deferred low findings fixed together.

## Body measurements (stage 01)

Measured on the rig and mesh against reference §1. All values are in cm.

| Measure | Measured | Target | Δ |
|---|---|---|---|
| Height | 183.0 | 183.0 | 0.0 |
| Eye height | 172.1 | 171.3 | +0.8 |
| Shoulder joint height | 147.6 | 146.2 | +1.4 |
| Hip joint height | 99.0 | 97.0 | +2.0 |
| Knee height | 53.3 | 52.2 | +1.1 |
| Ankle height | 7.5 | 7.1 | +0.4 |
| Upper arm (bone) | 33.9 | 34.0 | −0.2 |
| Forearm | 27.0 | 26.7 | +0.3 |
| Thigh | 46.1 | 44.8 | +1.3 |
| Shank | 46.0 | 45.0 | +1.0 |
| Foot | 27.5 | 27.8 | −0.3 |
| Hip width | 35.8 | 35.0 | +0.8 |
| Biacromial (joint centres) | 42.2 | 39.3 | +2.9 |
| Forearm girth (relaxed) | 30.5 | 30.5 | 0.0 |
| Wrist girth | 17.5 | 17.5 | 0.0 |
| Upper-arm girth (relaxed) | 31.8 | ~32 | — |

Biacromial width is accepted above tolerance on purpose. The target is the population mean scaled to 183 cm, while the reference sheets show a broad-shouldered operator.

Forearm and wrist girths are solved by measurement to ANSUR II-based targets (reference §1, "Arm girths"). This follows the user's request for bigger forearms.

MPFB's default upper arm is about 27 cm, roughly 6 cm short for this height. `measure-upperarm-length-incr` at 1.0 corrects it.

## Clothing (stage 02)

The garments are cut from the body's own topology, so they inherit its joint edge loops and weights. Every boundary derives from rig landmarks, so the clothes follow the body if it ever changes.

**Build steps:**

1. **Ease** is added per region (reference §6):

   | Region | Ease |
   |---|---|
   | Shirt torso | 1.8 cm |
   | Sleeves | 2.5–3 cm |
   | Trouser legs | 4 cm |
   | Trouser hem | cinched to 0.6 cm |

2. **Relax:** the shells are smoothed so they bridge the chest, crotch and seat like fabric.
3. **Simulate:** a NYCO cloth simulation forms the folds. The pinned hem, cuff and tail are pulled during the sim, which gathers fabric into boot blousing, bunching above the rolled cuffs and blousing over the tuck.

| Output | Triangles | Purpose |
|---|---|---|
| LOW (game) | shirt 4.4k · trousers 2.4k · cuffs 0.4k · pockets 0.5k | ships; weights transferred from the body |
| HIGH (bake) | ~200k | normal and AO bake source (stage 04) |
| body_game | 19.4k: head 8.4k, hands 5.9k, feet 4.5k, forearms 0.6k | hands and feet are replaced by gloves and boots in stage 03 |

**Projected LOD0** after gear is about **34–35k triangles**, inside the 40k budget:

| Part | Projected triangles |
|---|---|
| Head (scalp under the helmet removed) | ~6k |
| Gloves | ~2.5k |
| Boots | ~2.5k |
| Hair (trimmed under the helmet) | ~1.5k |
| Gear | ~13k |

**Review fixes (user feedback, checked against the sheets):**

| Fix | Detail |
|---|---|
| Thinner roll | ~1 cm proud of the sleeve, 3.4 cm wide |
| Sleeves pushed lower | to mid-forearm |
| Collar | quarter-zip worn open in a straight-edged V |
| Skin overlap | skin continues about 3 cm under the cuff and 6 cm inside the hem, after the sim pulls, so there are no gaps |
| Camo preview | darker, muted, two-layer generic multi-terrain: soft khaki–olive background, hard brown shapes with dark cores, light-tan flecks. Final textures come in stage 05 |
| Skin and hair | weathered tan base skin, matte (roughness 0.62); dark-brown hair and brows. Stubble, dirt and scars come in stage 05 |
| Render framing | the frame has a margin below the feet |

**Known gap (closed in stage 03):** a thin sliver shows at the waistband seam in side view. The battle belt covers it.

## Provenance

| Item | Source | Licence |
|---|---|---|
| Body mesh, targets, eyes, eyebrows, eyelashes, hair, skin | MakeHuman / MPFB 2.0.18 system assets | CC0 |
| Clothing, gear, textures | Authored in this repo's scripts | Project-owned |

Gear is generic and unbranded (realism reference §11).
