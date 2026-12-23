# Review: vehicle.patrol_generic — stage 07 textures — pass 3

Verdict: PASS WITH FIXES (no high defects and the two earlier mediums are fixed, but the new woodland pattern turns the turret into a near-solid black box from the right).

I read all 14 listed renders, the five hummer references and the pass 2 report.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | 2 | medium | woodland right; also hero, rear34 | Turret faces broken up with green or brown (02) | The right-hand turret panels are almost entirely black, with only a sliver of brown. It reads as a separate black part on top of the silhouette. In hero and rear34, whole panels are also solid black | Move or shrink the black shape on the turret so each visible face carries at least two colours |
| 2 | 5 | low | desert wheel, hero | Darker, warmer arch interior behind the tyre (04) | The inner arch is nearly the same tan as the door. The stronger occlusion barely shows in desert, though woodland reads well | Add more desert-only darkening inside the arches |
| 3 | 2 | low | woodland well, rear34 | Smooth, crisp camouflage edges (02) | The irregular edges look stair-stepped and torn up close | Keep the large irregular shapes, but reduce the fine edge noise or smooth the mask |
| 4 | 8 | low | woodland right | Level cover edge (05 side) | The rib ends still make a row of round scallops under the bed rail | Make the hem geometry straight in side profile; a wider colour or normal fade will not change the outline |
| 5 | 3 | low | desert wheel | Clean rim face (04) | A small dark triangular nick sits on the left of the inner rim step. I cannot tell whether it comes from the new drum wall | Check for geometry poking through there |
| 6 | 6 | low | desert door | No cab reference | Two or three small brown dots on the door pillar, left of the trim panel | Remove the spots from the interior wear mask |

## Outside this pass
- none

## Matches well
- The running gear is now dark and dull from below, in front and from the side, including the exhaust, differentials, gearbox and skid plate.
- Black now appears on every side, and the right side no longer reads mostly green. The oval blob is gone.
- No background shows through the wheel holes in any view.
- Tyres and spare read as dark rubber with dust, close to 04.
- The damp low-level dust on woodland gives a good gradient.
- Dash, vents, belts and door trim are clean, without the ragged light edges.

## Later stages
- Nothing blocking.

## Changes since the previous review (pass 2 findings)
1. Light running gear: **fixed**. The springs stay yellow and the brake backing mid grey, which I do not count.
2. Right side mostly green, oval blob: **fixed** (new turret issue, finding 1).
3. See-through rim holes: **fixed**.
4. Warm brown tyres: **fixed**. A slight warmth remains on the tread and reads as dust.
5. Flat desert arches and sills: **partly fixed, still open** for the arches (finding 2).
6. Ragged interior edge wear: **fixed**.
7. Seat seams as dark ruled lines: **fixed**. The lines are still visible but soft enough to read as seams.
8. Scalloped bed rib ends: **still open** (finding 4).
