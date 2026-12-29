# Handover: workbench and Game03

As of 2026-12-23. The workbench stays on the PC; Game03 work moves to the MacBook Air. Game03's own handover is `docs/HANDOVER.md` on its `docs/handover` branch.

## How exports reach Game03

Game03 gets assets only through GitHub:

1. Build, validate and commit the export packages in this repo, then merge them to `main` through a pull request and push.
2. In Game03 on the Mac, run `npm run update-assets`.

An export that is not on GitHub's `main` does not reach Game03. When this was written, Game03 was pinned to workbench commit `ff1630c` (`character.rugged_operator` 0.6.0 and the four generic weapons). `main` now has 0.7.0, whose clips live in `animations.male_operator` 1.0.0, so Game03's loader needs that change before it updates.

Game03's tests compare clip names, durations, markers, `travel` and speeds with the manifest. Keep bone, socket and clip names, the 37 existing clips' timing, the upper/lower split at `spine_01`, and the manifest fields `referenceSpeed`, `markers`, `travel` and `entryDistance`.

## Changes on `feat/clips-batch1` that Game03 must handle

Asset contract 0.12, `character.rugged_operator` 0.8.0, `animations.male_operator` 1.2.0. No bone, socket, node or clip is renamed, and every earlier clip keeps its length.

- **Launcher carry:** `socket_back_heavy` is turned. The tube now hangs muzzle down over the right hip.
- **Launcher draw and stow:** `draw_heavy` and `stow_heavy` use two new kinds of marker. At `attach_hand_r` or `attach_hand_l`, parent the launcher to `socket_hand_r` or `socket_hand_l` and keep its world transform. At `attach_hand`, snap it to the grip as before. Order in the draw: `attach_hand_r` 0.36 s, `attach_hand_l` 1.00 s, `attach_hand` 1.20 s. The workbench does this in `updateCarry()` in `workbench/src/main.ts`.
- **Vehicle clips (new):** `vehicle_enter_driver`, `vehicle_drive` and `vehicle_exit_driver`, made for `vehicle.patrol_generic`. The manifest gives each clip's start and end place in vehicle space, the door angle over time and the times each hand holds the door or the wheel. See the asset contract, *Vehicle clips*.
- **Sprint** exists since 1.1.0 (`sprint`, item 1 of the wishlist below). Play the held upper body over it for each weapon slot.

## Branches

| Branch | State |
|---|---|
| `feat/humanoid-template` | Merged to `main` (pull request #2). Shared humanoid template; contract 0.9 moves the clips out of the character manifest into `animations.male_operator` 1.0.0, and `character.rugged_operator` 0.7.0 references it with `animations: { id, versions: "^1.0.0" }`. Clip names, timing, markers, speeds and the clip file are unchanged. |
| `feat/playtest` | Merged to `main` (pull request #3). The workbench playtest (Drop in ▸) with Game03's controls, this handover and [game-build-recommendations.md](game-build-recommendations.md). The playtest reads its clip data from the animation package (`PlayHost.clipInfos`). Typecheck, build, tests and validation pass; two review passes are fixed. |
| `feat/vehicle-patrol` | Merged to `main` (pull request #6). `vehicle.patrol_generic` 0.2.0: the first vehicle, contract 0.11 section 10, `/drive.html` in the workbench and `integration/vehicle.html`. Its driver clips are in `animations.male_operator` 1.2.0 (`feat/clips-batch1`); passenger, rear seat and gunner clips are not made yet. |

Agreed release order with Game03: merge the template work with a migration note for Game03's loader, then clip batch 1, then the weapons project, revive, traversal and swim. New clips go into `animations.male_operator` as minor versions (1.1.0, 1.2.0), so the character's `^1.0.0` range picks them up.

## Owner's decisions

- **Controls and movement feel belong to Game03.** The playtest copies them: [playtest.md](playtest.md), *Shared with Game03*. Change Game03 first, then the `MOVE` and `CAM` values in `workbench/src/playtest.ts`.
- **Grenade:** stow the item in hand, throw, then draw the same item again (about 5.1 s with the rifle).
- **Going down:** the character falls prone. Game03's ragdoll turns the body to supine before `downed_recover`, so no prone recover clip is needed now.
- **Stairs:** 0.95 m/s up and down, capped from 0.7 m before the ramp. The ramp starts half a tread before the first riser. Stair clips stay position-driven and enter at phase 0.8 or 0.3, whichever foot is nearer.

## Clip wishlist

Game03's list, most important first:

1. Sprint, about 5.2 m/s. The playtest plays `run` at ×1.49 until it exists.
2. Strafe left and right and walk backwards at 1.4 m/s, then at run speed, under the `aim_*` and `ready_*` upper bodies.
3. Ready loops for the pistol and the launcher.
4. Revive: the helper is done (`revive_other_enter`, `_loop`, `_exit`, animations 1.3.0). The downed soldier standing up is done too (`downed_get_up`, animations 1.5.0).
   Prone with the carbine is done (animations 1.4.0); crawling sideways and rolling are not. Prone with both launchers is done (animations 1.6.0), and with the pistol (`feat/pistol-prone`).
5. Launcher reload with markers and a rocket node: done (`reload_heavy`, animations 1.6.0).
6. Swim idle and forward.
7. A 1.30 m wall vault, a 1.50 m ledge mantle, then ladder and slide.

Added by Game03 on 2026-12-23, for the owner to decide:

- Additive `fire_light`, `fire_medium` and `fire_heavy`.
- Draws and stows of 0.35-0.5 s (Game03 plays the current ones at 2×).
- A tool model with `draw_tool`, `stow_tool`, `ready_tool` and `use_tool`.
- `reload_heavy`, `interact`, `pickup`, `revive_other`, and getting up from the front.
- A quick left-hand grenade of about 0.9 s.
- An `eject` node on `rifle_generic` and `pistol_generic` at the ejection port, its forward axis along the way casings fly.

Game03 shoots along the `muzzle` node and measures hit areas from `head`, `spine_03`, `pelvis`, the calves and the feet: tell it when a new character is taller or stands differently.

Also from the playtest:

- `hit_leg_l` and `hit_leg_r` additive hits. `hitRegions` lists the legs, but `hit_torso` plays for now.
- Stair clips authored for about 0.95 m/s. The current 0.47 and 0.51 m/s clips play at about 2× (Game03's suggestion, not an owner request).
- Aim up and down poses per slot, the loose helmet prop, and first-person arms and clips: see [game-build-recommendations.md](game-build-recommendations.md), section 8.

## Open questions

- **Draw calls:** Game03 measured about 3000 draw calls for 32 soldiers. The generic weapons add about 54 meshes per soldier (rifle 21, launcher 15, pistol 10, grenades 8). Merging each weapon's static parts into fewer meshes is weapons-project work. Its measurement method and the target are open.
- **Playtest by hand:** the controls were checked only in headless runs without pointer lock. Play them once in a browser with a mouse.
- **First person:** the camera socket and the first-person conventions must go into the asset contract before any arms-only meshes are authored (AGENTS.md, *First and third person*).
