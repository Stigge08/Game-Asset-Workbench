# Traversal testbed

The workbench has a fixed traversal course and scripted scenarios that run a character package through it. Use it to check foot contact, body clearance, timing, facing and the hand-off back to locomotion with the clips that ship. The game owns collision, movement, foot IK and traversal eligibility; the testbed only presents.

To walk the same course yourself, with the loadout and a target range, use the [playtest](playtest.md) (**Drop in ▸**); it uses the same fixtures and stair flights (`FLIGHTS` in testbed.ts).

Source: [workbench/src/testbed.ts](../workbench/src/testbed.ts). Open the workbench (`npm run dev`), tick **Show fixtures**, pick a scenario and press **Run**. **Fixture labels** switches the name and dimension labels. The camera starts in a raised view from behind and follows the character's pelvis; untick **Follow the character** in the Camera section to roam freely. When the scenario ends, the character stays among the fixtures and the panel shows a short report (the full JSON is under **Raw report**, and in the browser console). Picking a clip or pressing **Stop** returns the character to the origin.

## Frame

Metres, +Y up. The character faces +Z at the start, and the course runs along +Z in four lanes. A fixture's `z` is its near face.

## Fixtures

The vault, stair and clearance fixtures follow the traversal standards in [asset-contract.md](asset-contract.md) section 8; the clips are authored against the same dimensions in [08d_motion.py](../art/characters/rugged_operator/scripts/08d_motion.py).

| Lane (x) | Fixture | Dimensions (m) | Clip |
|---|---|---|---|
| Drops (−7.5) | `shallow_step_1…3` | rise 0.10, run 0.40 | locomotion |
| | `stair_steep_1…5` | rise 0.18, run 0.28, from 0.30 to 1.20 (non-standard, for foot IK in the game) | locomotion |
| | `drop_0.25`, `drop_0.45`, then 0.50 to the ground | platforms 1.0 long | fall → land |
| Slopes (−4.5) | `slope_up_10deg` | 10°, 3.0 long, rise 0.529 | locomotion |
| | `slope_top` | 2.0 long at 0.529 | locomotion |
| | `slope_down_15deg` | 15°, drop 0.529 | locomotion |
| | `uneven_1…12` | 0.5 × 0.6 cells, 0.02–0.06 high, z 10–13 | locomotion |
| Steps (−1.5) | `stair_up_1…6` (z 2.0) | standard stair: rise 0.175, going 0.28, 6 risers to 1.05 | `stairs_up` |
| | `stair_landing` | 1.5 long at 1.05 | walk |
| | `stair_down_1…5` | standard stair down to the ground | `stairs_down` |
| Vaults (1.5) | `vault_low` (z 2.0) | height 0.50, depth 0.25, width 2.0 | `vault_low` (walk), `vault_low_run` |
| | `vault_medium` (z 5.0) | height 1.00, depth 0.30 | `vault_medium` |
| | `vault_high` (z 8.0) | height 1.30, depth 0.30 | none yet |
| | `mantle_ledge` (z 11.0) | ledge height 1.50, ledge depth 0.60 | none yet |
| Climb (4.5) | `ladder` (z 3.0) | rungs every 0.30 from 0.30, width 0.45, height 4.0 | none yet |
| | `rope` (z 6.0) | diameter 0.035, length 5.0 (0.5 to 5.5), hand spacing 0.30 | none yet |
| | `narrow_ledge` (z 8.0) | width 0.20, height 0.30, length 4.0 | locomotion |
| | `clearance_1.60` (z 13.0), `clearance_1.35` (z 14.5) | bar underside heights | standing height with the helmet is about 1.85; `crouch_walk` keeps the helmet at 1.29 |
| Open (7.5) | none | flat ground | locomotion, turns, jump, hits, downed |

How each traversal clip crosses its fixture:

- `vault_low` (walking, 1.4 m/s) is a **step-on** over two walk strides: the right foot steps onto the wall top, the left foot steps over to the far side, the right foot steps down. Entry 1.10 m, travel 2.80 m, 2.0 s, so the entity keeps walking speed. A walking step-over without a step on the top does not fit the hip and knee range at walking speed (thigh flexion about 110° with the belt, knee fold 129°), so the clip steps on the top, as people do at a walk.
- `vault_low_run` (3.5 m/s) is a hurdle step: right leg leads over, the trailing left leg clears the top turned out. Entry 1.50 m, travel 3.50 m.
- `vault_medium` (3.5 m/s) is a **speed vault** with the carbine in the right hand: the left hand plants on the top (`hand_l_down`), the body turns about 70° to the left and the legs pass over together. Entry 1.42 m, travel 3.38 m.

Ladder, rope, mantle and the high vault have fixtures and documented dimensions, but no clips yet. ASSET_PIPELINE_IMPLEMENTATION.md adds ladder climbing and mantling after a demonstrated need ("After v0.1", item 3).

## Scenarios

| Id | What runs | Checks |
|---|---|---|
| `hits_moving` | walk 4 m, run 10 m, idle, with an additive hit every 0.8 s (head, torso, left arm, right arm) | limb reactions while moving and standing blend back into the current clip |
| `slopes` | walk up 10°, across, down 15°, over uneven ground | foot clearance without foot IK |
| `stairs` | walk to the standard flight, `stairs_up` 6 steps, landing, `stairs_down` 6 steps, walk on | the stair clips on the treads they were authored for; the root follows the stair pitch line |
| `stairs_drops` | walk up the shallow steps and the steep stair, then off three drops (fall → land) | foot clearance on non-standard steps, drop timing, return to walking |
| `vault_low` | walk to the entry point, `vault_low`, move the entity by `travel`, walk on | entry and exit distances against the clip metadata, no slow-down |
| `vault_low_run` | run to the entry point, `vault_low_run`, run on | as above, at running speed |
| `vault_medium` | run to the entry point, `vault_medium` (carbine in hand), run on | as above; the left hand on the top |
| `crouch` | walk, `stand_to_crouch`, `crouch_idle`, `crouch_walk` under the 1.35 m bar, `crouch_to_stand` | crouch height against the clearance bar, transitions |
| `turns` | `turn_l_90` / `turn_r_90` between walks | facing after `turnDeg`, no pop on the hand-off |
| `jump` | run, `jump_start` to the `takeoff` marker, ballistic hop with `fall`, `land` | takeoff timing, landing hand-off |
| `downed` | run, ragdoll stand-in for 3 s, `downed_recover` (blended in from the lying pose), `downed_wave` loop | the hand-off from the game's ragdoll to the recover clip |
| `downed_fall` | run, `downed` held | the held last frame (no ragdoll) |

Hand-offs: an approach phase-syncs the gait so it reaches the clip's starting phase at the entry point (`foot_l_down` for traversal clips). Stair loops are entered and left at phase 0.8 (right foot planted, left foot high in its swing), with the walk at the same phase; the root rides the contract's pitch line on the flight and blends to and from the floor over the 0.2 s crossfade (asset-contract section 6, Stairs). Locomotion moves at the clip's `referenceSpeed`. The root height follows the surface under it, smoothed: there is no foot IK, so feet float or sink on slopes and stairs. The report measures by how much.

## Report

```jsonc
{
  "scenario": "vault_low",
  "package": "character.rugged_operator@0.6.0",   // package id and version used
  "clips": ["idle", "walk", "vault_low"],
  "distance_m": 6.0, "duration_s": 5.33,
  "footClearance_cm": { "min": -4.7, "max": 0, "frames": 136 },  // lowest ball joint above the surface, minus its rest height, while a locomotion or stair clip moves the entity
  "notes": ["vault_low: entry 1.10 m (clip 1.1), exit 1.45 m (clip 1.45), obstacle 0.5 × 0.25 m (clip 0.5 × 0.25)"]
}
```

Record the reports with the release checks. Wall clearance inside traversal clips is measured in Blender against the same fixture (`fixture_penetration_mm` in `renders/08c_motion_report.json` and `renders/08d_motion_report.json`).

For a headless check, open the workbench with `?scenario=<id>` (for example `http://localhost:4173/?scenario=vault_low`). The scenario runs once the character has loaded, and the report is written to the console as `testbed report {…}`.

## Results: character.rugged_operator@0.6.0 (2026-12-22)

These come from a production build (`vite preview`) in headless Chrome on an M1 with 8 GB. There were no console errors in any scenario.

| Scenario | Clips | Distance | Foot clearance min / max (cm) | Notes |
|---|---|---|---|---|
| hits_moving | idle, walk, run, 4 hits | 14.0 m | −6.2 / 10.2 | Hits layer over walk and run |
| slopes | idle, walk | 13.6 m | −9.2 / 7.1 | No foot IK: on the 15° down-slope the downhill foot sinks |
| stairs | idle, walk, stairs_up, stairs_down | 9.0 m | −3.5 / 1.5 | Standard flight up and down; feet on the treads through both hand-offs |
| stairs_drops | idle, walk, fall, land | 11.4 m | −34.3 / 25.0 | Walk only on the non-standard steep stair (no foot IK, expected); the three drops trigger fall → land |
| vault_low | idle, walk, vault_low | 6.0 m | −4.7 / 0 | Entry 1.10 / exit 1.45 m match the clip; walking speed kept |
| vault_low_run | idle, run, vault_low_run | 8.5 m | −6.3 / 10.0 | Entry 1.50 / exit 1.75 m match the clip |
| vault_medium | idle, run, vault_medium | 5.3 m | −4.8 / 10.0 | Entry 1.42 / exit 1.66 m match the clip |
| crouch | idle, walk, stand_to_crouch, crouch_idle, crouch_walk, crouch_to_stand | 3.1 m | −3.4 / 0.7 | Passes under the 1.35 m bar |
| turns | idle, turn_l_90, walk, turn_r_90 | 4.0 m | −0.8 / 0 | Heading changes by ±90° at the clip end |
| jump | idle, run, jump_start, fall, land, walk | 7.95 m | −5.7 / 10.1 | Takeoff at the marker, 3 m/s forward, 3.2 m/s up |
| downed | idle, run, ragdoll stand-in, downed_recover, downed_wave | 5.0 m | −5.8 / 9.9 | Stand-in held 3 s, recover blends in over 0.4 s, wave loops |
| downed_fall | idle, run, downed | 6.0 m | −5.8 / 9.8 | Holds its last frame |

Foot clearance is measured only while a locomotion or stair clip moves the entity. Clearance on flat ground of up to about −6 cm in run comes from the ball joint dropping below its rest height as the ankle flexes in stance. The boot sole still meets the floor (checked in Blender: floor penetration ≤ 7.6 mm). Ground-adaptive foot IK is left to the game.
