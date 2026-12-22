# Playtest

The playtest lets you drop into the loaded character and play it in the workbench, with the same runtime package that ships. Use it to judge how a character, its loadout and its clips feel under player control. It also serves as a small, readable reference for the game's own character controller ([game-build-recommendations.md](game-build-recommendations.md)).

The scripted [traversal testbed](traversal-testbed.md) remains the repeatable check. The playtest is the hands-on one.

Source: [workbench/src/playtest.ts](../workbench/src/playtest.ts).

## Start

1. Run `npm run dev` and open http://localhost:5173.
2. Pick a character package and press **Drop in ▸** at the top of the panel.
3. Click the view to capture the mouse. **Esc** pauses; the pause card has **Leave playtest**.

To open straight into the playtest, use http://localhost:5173/?play. Adding `&debug` exposes `window.wb.play` for headless runs: `resume()`, `hold(code)`, `press(code)`, `button('left' | 'right')`, `look(yaw, pitch)` and `state()`.

## Controls

| Input | Action |
|---|---|
| W A S D | Move, relative to the camera. Run by default. |
| Shift | Walk. |
| Space | Jump. Near a standard obstacle, vault instead. When crouched, stand up. |
| C | Crouch or stand. |
| 1, 2, 3 | Carbine (medium), pistol (light), launcher (heavy). A slot change chains a stow and a draw. |
| X | Holster. |
| G | Throw a grenade: stow, throw, draw the previous item again. |
| R | Reload. |
| Left mouse | Fire. The carbine is automatic; the pistol and launcher fire once per click. |
| Right mouse | Aim: closer camera, and the character faces the camera. |
| Wheel, Q | Camera distance; swap shoulder. |
| H | Play a random hit reaction on yourself. |
| K | Killed (ragdoll stand-in → `downed_recover` → `downed_wave`); press K or Space to revive. |
| B | Show the dummies' hitboxes. |
| M | Sound on or off. |

The HUD shows the clip on each layer, the speed, the item in hand with its ammunition, the last markers that fired, and notes, for example a clip that is missing.

## What it uses from the package

| Package data | Used for |
|---|---|
| Locomotion clips and `referenceSpeed` | Speed scaling, and phase-matched switches between walk, run and crouch walk |
| Stair clips with `stairs` | Position-driven playback on the standard flights: the clip phase comes from the distance along the flight, so the feet land on the treads at any speed |
| Traversal clips with `traversal` and `travel` | Space near a matching obstacle: square up, approach to `entryDistance` at `approachSpeed`, play the clip, move the entity by `travel` |
| `turnDeg` | Turn in place when you aim more than 65° away while standing |
| Jump, fall and land, `takeoff` marker | Jump and drops |
| Loadout clips, pairings, `attach_*`, `mag_*` and `grenade_*` markers | Draw, stow, held poses, reload with the magazine hand-off, grenade throw and release |
| Additive `hit_*` clips | Hit reactions on yourself and on the dummies |
| `hitRegions` and the draft ragdoll profile | Dummy hitboxes (the ragdoll shapes on their bones) and the region each one reports |
| `removable` | A head shot knocks a dummy's helmet off: the worn node is hidden and the hair variant swapped |
| `downed`, `downed_recover`, `downed_wave`, `blendIn` | Dummies go down; you can be killed and revived |

When a weapon is in hand, the character is split into two layers. The lower body plays locomotion; the upper body, from `spine_01` up, plays the weapon clip. A procedural aim offset turns the three spine bones toward the camera's yaw and pitch.

## Stand-ins (not the game's rules)

These are simple so that the assets can be seen. The game owns the real ones.

- **Movement and collision:** a 0.3 m body radius against axis-aligned boxes, a 0.36 m step, gravity at 9.81 m/s² and a 3.4 m/s jump.
- **Damage and ammunition:** carbine 30 rounds, pistol 15, launcher 1 with a 2.5 s reload. Dummies have 100 hp, go down at 0 and come back after 4 s.
- **Ragdoll:** there is no physics; a seeded loose pose stands in for the settled ragdoll, as in the testbed.
- **Projectiles and effects:** hitscan with a tracer, a simple rocket and a bouncing grenade, flash and smoke spheres, and noise-burst sounds on the markers.

## What the playtest shows is missing

As of `character.rugged_operator` 0.6.0:

- **No leg hit reactions.** `hitRegions` has `leg_l` and `leg_r`, but there is no `hit_leg_l` or `hit_leg_r`; the playtest plays `hit_torso` instead.
- **No strafe or backpedal clips.** While aiming, the legs turn up to 70° off the aim direction and the spine twists the rest. Walking backwards plays `walk` in reverse, and pure sideways movement slides a little.
- **No aim up or down poses.** Pitch comes only from the procedural spine offset.
- **No running stair clip.** On stairs the playtest caps the speed at 1.6 × the stair clip's `referenceSpeed` (0.75 m/s).
- **No loose helmet prop.** A shot-off helmet disappears; the contract's loose copy is not in the package yet.
- **No first person.** It needs the arms-only meshes and a camera socket in the asset contract first (AGENTS.md, *First and third person*).
- **No clips** for the ladder, rope, mantle and high vault fixtures (see [traversal-testbed.md](traversal-testbed.md)).
