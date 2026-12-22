# Traversal testbed

The workbench has a fixed traversal course and scripted scenarios that run a character package through it. Use it to check foot contact, body clearance, timing, facing and the hand-off back to locomotion with the clips that ship. The game owns collision, movement, foot IK and traversal eligibility; the testbed only presents.

Source: [workbench/src/testbed.ts](../workbench/src/testbed.ts). Open the workbench (`npm run dev`), tick **Show fixtures**, pick a scenario and press **Run**. **Fixture labels** switches the name and dimension labels. The camera starts in a raised view from behind and follows the character's pelvis; untick **Follow the character** in the Camera section to roam freely. When the scenario ends, the character stays among the fixtures and the panel shows a short report (the full JSON is under **Raw report**, and in the browser console). Picking a clip or pressing **Stop** returns the character to the origin.

## Frame

Metres, +Y up. The character faces +Z at the start, and the course runs along +Z in four lanes. A fixture's `z` is its near face.

## Fixtures

| Lane (x) | Fixture | Dimensions (m) | Clip |
|---|---|---|---|
| Slopes (−4.5) | `slope_up_10deg` | 10°, 3.0 long, rise 0.529 | locomotion |
| | `slope_top` | 2.0 long at 0.529 | locomotion |
| | `slope_down_15deg` | 15°, drop 0.529 | locomotion |
| | `uneven_1…12` | 0.5 × 0.6 cells, 0.02–0.06 high, z 10–13 | locomotion |
| Steps (−1.5) | `shallow_step_1…3` | rise 0.10, run 0.40 | locomotion |
| | `stair_1…5` | rise 0.18, run 0.28, from 0.30 to 1.20 | locomotion |
| | `drop_0.25`, `drop_0.45`, then 0.50 to the ground | platforms 1.0 long | fall → land |
| Vaults (1.5) | `vault_low` (z 2.0) | height 0.50, depth 0.25, width 2.0 | `vault_low` |
| | `vault_medium` (z 5.0) | height 1.00, depth 0.30 | none yet |
| | `vault_high` (z 8.0) | height 1.30, depth 0.30 | none yet |
| | `mantle_ledge` (z 11.0) | ledge height 1.50, ledge depth 0.60 | none yet |
| Climb (4.5) | `ladder` (z 3.0) | rungs every 0.30 from 0.30, width 0.45, height 4.0 | none yet |
| | `rope` (z 6.0) | diameter 0.035, length 5.0 (0.5 to 5.5), hand spacing 0.30 | none yet |
| | `narrow_ledge` (z 8.0) | width 0.20, height 0.30, length 4.0 | locomotion |
| | `clearance_1.60`, `clearance_1.20` | bar underside heights | none: standing height with the helmet is about 1.85, so both need a crouch clip (not authored) |

`vault_low` matches `VAULT_LOW` in [08c_motion.py](../art/characters/rugged_operator/scripts/08c_motion.py), where the clip is authored and checked against the same box. Ladder, rope, mantle and the higher vaults have fixtures and documented dimensions, but no clips yet. ASSET_PIPELINE_IMPLEMENTATION.md adds ladder climbing and mantling after a demonstrated need ("After v0.1", item 3).

## Scenarios

| Id | What runs | Checks |
|---|---|---|
| `hits_moving` | walk 4 m, run 10 m, idle, with an additive hit every 0.8 s (head, torso, left arm, right arm) | limb reactions while moving and standing blend back into the current clip |
| `slopes` | walk up 10°, across, down 15°, over uneven ground | foot clearance without foot IK |
| `stairs_drops` | walk up the shallow steps and stairs, then off three drops (fall → land) | foot clearance, drop timing, return to walking |
| `vault_low` | walk to the entry point, `vault_low`, move the entity by `travel`, walk on | entry and exit distances against the clip metadata |
| `turns` | `turn_l_90` / `turn_r_90` between walks | facing after `turnDeg`, no pop on the hand-off |
| `jump` | run, `jump_start` to the `takeoff` marker, ballistic hop with `fall`, `land` | takeoff timing, landing hand-off |
| `downed` | run, `downed` held | the held last frame |

Locomotion moves at the clip's `referenceSpeed`. The root height follows the surface under it, smoothed: there is no foot IK, so feet float or sink on slopes and stairs. The report measures by how much.

## Report

```jsonc
{
  "scenario": "vault_low",
  "package": "character.rugged_operator@0.4.0",   // package id and version used
  "clips": ["idle", "walk", "vault_low"],
  "distance_m": 6.05, "duration_s": 6.4,
  "footClearance_cm": { "min": -1.2, "max": 3.4, "frames": 210 },  // lowest ball joint above the surface, minus its rest height, while walking or running
  "notes": ["vault_low: entry 0.55 m (clip 0.55), exit 0.80 m (clip 0.8), obstacle 0.5 × 0.25 m (clip 0.5 × 0.25)"]
}
```

Record the reports with the release checks. Wall clearance inside traversal clips is measured in Blender against the same fixture (`fixture_penetration_mm` in `renders/08c_motion_report.json`).

For a headless check, open the workbench with `?scenario=<id>` (for example `http://localhost:4173/?scenario=vault_low`). The scenario runs once the character has loaded, and the report is written to the console as `testbed report {…}`.

## Results: character.rugged_operator@0.4.0 (2026-12-22)

These come from a production build (`vite preview`) in headless Chrome on an M1 with 8 GB. There were no console errors in any scenario.

| Scenario | Clips | Distance | Foot clearance min / max (cm) | Notes |
|---|---|---|---|---|
| hits_moving | idle, walk, run, 4 hits | 14.0 m | −6.1 / 10.2 | Hits layer over walk and run |
| slopes | idle, walk | 13.6 m | −9.2 / 7.1 | No foot IK: on the 15° down-slope the downhill foot sinks |
| stairs_drops | idle, walk, fall, land | 11.4 m | −32.3 / 25.0 | No stair clip: the walk sinks into the treads (expected until a stair clip or foot IK exists); the three drops trigger fall → land |
| vault_low | idle, walk, vault_low | 6.05 m | −2.8 / 0 | Entry and exit match the clip (0.55 / 0.80 m); wall clearance in Blender is 7.2 mm (cloth graze) |
| turns | idle, turn_l_90, walk, turn_r_90 | 4.0 m | −0.8 / 0 | Heading changes by ±90° at the clip end |
| jump | idle, run, jump_start, fall, land, walk | 7.95 m | −5.8 / 10.4 | Takeoff at the marker, 3 m/s forward, 3.2 m/s up |
| downed | idle, run, downed | 6.0 m | −5.8 / 9.8 | Holds its last frame |

Clearance on flat ground of up to about −6 cm in run comes from the ball joint dropping below its rest height as the ankle flexes in stance. The boot sole still meets the floor (checked in Blender: floor penetration ≤ 7.6 mm). Ground-adaptive foot IK is left to the game.
