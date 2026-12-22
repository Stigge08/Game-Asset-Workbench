# Playtest

The playtest lets you drop into the loaded character and play it in the workbench, with the same runtime package that ships. Use it to judge how a character, its loadout and its clips feel under player control. It also serves as a small, readable reference for the game's own character controller ([game-build-recommendations.md](game-build-recommendations.md)).

The scripted [traversal testbed](traversal-testbed.md) remains the repeatable check. The playtest is the hands-on one.

Source: [workbench/src/playtest.ts](../workbench/src/playtest.ts).

## Start

1. Run `npm run dev` and open http://localhost:5173.
2. Pick a character package and press **Drop in ▸** at the top of the panel.
3. Click the view to take the pointer lock. Play needs it, as in Game03; the click that takes it does not fire. **Tab** or **Esc** pauses, and the pause card has **Leave playtest**.

To open straight into the playtest, use http://localhost:5173/?play. Adding `&debug` exposes `window.wb.play` for headless runs: `resume()` (plays without pointer lock, which headless browsers lack), `hold(code)`, `press(code)`, `button('left' | 'right')`, `look(yaw, pitch)` and `state()`.

## Controls

The controls and movement numbers match Game03, the game that uses these packages, so the playtest shows the clips the way the game plays them.

| Input | Action |
|---|---|
| W A S D | Move, relative to the camera. Run by default. |
| Shift (hold) | Sprint at 5.2 m/s: the run clip at ×1.49 until there is a sprint clip. |
| Alt (hold) | Walk. |
| Space | Jump, but not while crouched. With a vaultable standard obstacle 0.2–3 m ahead, Space does not jump: hold it, and the vault starts once the obstacle is within the clip's entry distance + 0.35 m. No vault while crouched or during a draw, stow, rifle or pistol reload, or throw. |
| C | Crouch or stand. The request applies on the ground, and standing up waits for headroom. The transition clip plays only when standing still. |
| 1, 2, 3 | Rifle (medium), pistol (light), launcher (heavy). The same key again holsters. A slot change chains a stow and a draw. |
| G | Throw a grenade: stow, throw, then draw the same item again. |
| R | Reload. |
| Left mouse | Fire. The rifle is automatic; the pistol and launcher fire once per click. |
| Right mouse | Aim: walk speed, closer camera, narrower view. Only with an item in hand, on the ground and when nothing else is going on. |
| K | Go down (ragdoll stand-in → `downed_recover` → `downed_wave`). |
| E | Get up. |
| H | Show or hide the key help. |
| Tab, Esc | Pause. |

Weapon keys (1, 2, 3, G, R) and aiming are ignored in the air and during a draw, stow, reload, throw or locked transition, as in Game03.

Workbench-only extras: **Q** swaps the shoulder, the **wheel** sets the camera distance, **J** plays a random hit reaction on yourself, **B** shows the dummies' hitboxes and **M** turns the sound on or off.

The HUD shows the clip on each layer, the speed, the item in hand with its ammunition, the last markers that fired, and notes, for example a clip that is missing.

## Shared with Game03

These numbers are in `MOVE` and `CAM` at the top of [playtest.ts](../workbench/src/playtest.ts). They come from Game03's `shared/sim.js`, `public/js/main.js` and `fieldkit/input/devices.js`. Gameplay feel is the game's decision: change them there first, then here.

| Setting | Value |
|---|---|
| Body | radius 0.3 m, standing height 1.86 m, crouched 1.3 m, step 0.4 m |
| Speeds | walk and run from the clips' `referenceSpeed` (1.4 and 3.5 m/s), sprint 5.2 m/s, crouch walk 0.84 m/s; gait switches run above 2.5 m/s and back to walk below 2.1 m/s |
| Response | ground ≈ 11.2 /s toward the wanted speed (0.17 per 60 Hz tick); in the air ≈ 1.83 /s, only while a direction is held |
| Jump | `jump_start` from 0.2 s, leaving the ground at its `takeoff` marker (at once when an upper-body one-shot plays); 3.9 m/s up, gravity 11.5 m/s² |
| Landing | the `land` clip only when landing faster than 2.4 m/s with no move input and nothing in progress; a drop deeper than 0.2 m falls |
| Facing | the legs turn to the movement at up to 9.6 rad/s. Aiming and moving more than 1.75 rad off the aim yaw walks backwards. Aiming while standing plays a turn clip past 1.2 rad; crouched, the legs follow the aim at 3.6 rad/s |
| Stairs | 0.95 m/s up and down, from 0.7 m before the ramp |
| Vault | obstacle square on within \|cos\| ≥ 0.8; a low wall takes `vault_low_run` above 2.2 m/s, else `vault_low`; the body blends to the clip's entry point over 0.3 s |
| Look | 0.0022 rad per pixel, pitch ±1.35 rad |
| Camera | distance 3.3 m (1.55 aiming), shoulder offset 0.42 m (0.66 aiming), FOV 62° (46° aiming), aim blend rate 11; it follows the body at a fixed eye height of 1.58 m (1.12 crouched, 0.7 downed), and the pelvis only during a traversal clip |

Decided by the owner:

- **Grenade:** stow, throw, then draw the same item again (about 5.1 s with the rifle).
- **Going down:** prone, then getting up supine. In Game03 the ragdoll bridges the turn-over, so no new clip is needed now. The playtest has no physics and shows its loose stand-in pose instead.
- **Stair speed:** 0.95 m/s up and down, from 0.7 m before the ramp, so a sprinter has slowed by the hand-over. The ramp starts half a tread before the first riser. The stair clips stay position-driven, so they play at about 2×.

## What it uses from the package

| Package data | Used for |
|---|---|
| Locomotion clips and `referenceSpeed` | Speed scaling, and phase-matched switches between walk, run and crouch walk |
| Stair clips with `stairs` | Position-driven playback on the standard flights: the clip phase comes from the distance along the flight, so the feet land on the treads at any speed |
| Traversal clips with `traversal` and `travel` | Hold Space at a matching obstacle: the clip starts, the body blends to `entryDistance` square on, and at the end the entity moves by `travel`; `approachSpeed` picks between the walking and running vault |
| `turnDeg` | Turn in place when you aim more than 1.2 rad (69°) away while standing |
| Jump, fall and land, `takeoff` marker | Jump and drops |
| Loadout clips, pairings, `attach_*`, `mag_*` and `grenade_*` markers | Draw, stow, held poses, reload with the magazine hand-off, grenade throw and release |
| Additive `hit_*` clips | Hit reactions on yourself and on the dummies |
| `hitRegions` and the draft ragdoll profile | Dummy hitboxes (the ragdoll shapes on their bones) and the region each one reports |
| `removable` | A head shot knocks a dummy's helmet off: the worn node is hidden and the hair variant swapped |
| `downed`, `downed_recover`, `downed_wave`, `blendIn` | Dummies go down; you can go down and get up |

When a weapon is in hand, the character is split into two layers. The lower body plays locomotion; the upper body, from `spine_01` up, plays the weapon clip. A procedural aim offset turns the three spine bones toward the camera's yaw and pitch.

## Stand-ins (not the game's rules)

These are simple so that the assets can be seen. The game owns the real ones.

- **Collision:** the body is a 0.3 m radius against axis-aligned boxes. Dummies block you, but you can always move away from one that walks into you. Projectiles use gravity at 9.81 m/s².
- **Damage and ammunition:** rifle 30 rounds, pistol 15, launcher 1 with a 2.5 s reload. Dummies have 100 hp, go down at 0 and come back after 4 s.
- **Ragdoll:** there is no physics; a seeded loose pose stands in for the settled ragdoll, as in the testbed.
- **Projectiles and effects:** hitscan with a tracer, a simple rocket and a bouncing grenade, flash and smoke spheres, and noise-burst sounds on the markers.

## What the playtest shows is missing

As of `character.rugged_operator` 0.6.0:

- **No leg hit reactions.** `hitRegions` has `leg_l` and `leg_r`, but there is no `hit_leg_l` or `hit_leg_r`; the playtest plays `hit_torso` instead.
- **No strafe, backpedal or sprint clips.** The legs face the movement and the spine twists up to 100° toward the aim. Walking backwards while aiming plays `walk` in reverse, and sprint plays `run` at ×1.49.
- **No aim up or down poses.** Pitch comes only from the procedural spine offset.
- **No fast stair clip.** The stair clips are authored for 0.47 m/s (up) and 0.51 m/s (down) and play at about 2× and 1.9× at the 0.95 m/s stair speed.
- **No loose helmet prop.** A shot-off helmet disappears; the contract's loose copy is not in the package yet.
- **No first person.** It needs the arms-only meshes and a camera socket in the asset contract first (AGENTS.md, *First and third person*).
- **No clips** for the ladder, rope, mantle and high vault fixtures (see [traversal-testbed.md](traversal-testbed.md)).

## Open items

As of 2026-12-22:

The wider handover, with branches, owner decisions and the clip wishlist, is in [handover.md](handover.md).

- **Not yet played by hand.** The controls have been checked only in headless runs, which skip the pointer lock. Check the pointer lock, Tab and Esc pausing, mouse look and Alt walking in a real browser with a mouse.
- **Merge with the humanoid template branch.** `feat/humanoid-template` moves clip data out of the character manifest into the body class's animation package (contract 0.9). After both merge, `enterPlaytest` in main.ts must fill `PlayHost.clipInfos` from `current.clipInfos` (or `animationPackageOf(manifest)`) instead of `manifest.clips`. README.md and main.ts also conflict.
- **Game03 gets assets only through GitHub.** Push exports before Game03 can use them (`npm run update-assets` in Game03). Keep the "Shared with Game03" numbers in step with Game03's `shared/sim.js` when either side changes them.
