# Review: Rugged Operator — stage 07 skinning — pass 07a (re-review)

Verdict: PASS. All four pass-1 fixes hold up in the renders. Only low items remain; nothing blocks locking the stage.

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Aim shoulders | Low | Better than pass 1, but the left shoulder still looks slightly boxy with the arms across the chest. Not visible at game distance. | Smooth near the left deltoid, or accept. |
| 2 | Hanger at rest | Low | `holster_hanger_low>belt_low` overlaps by 6 vertices, by design. | Dismiss. |
| 3 | Pass-1 low 5, shoulder strap | Low | The strap lifts slightly behind the arm when overhead. | Raise the clavicle share, or leave it. |
| 4 | Pass-1 low 6, calf pockets | Low | Left and right use different bone sets. | Make them match. |

Matches well: knee pads stay on the knee (0 clipping); holster correct and the gear check empty in every pose; groin continuous; clean overhead, T-twist, crouch and sit; influence rule met.

## Applied without re-review (easy low)
4. Both calf pockets are now 100 % on their own `calf` (on the shin, above the boot).

## Decision (user, 2026-12-21)
Pass 07a approved with the recommendations. Lows 1 (left shoulder in the aim pose) and 3 (shoulder strap overhead) deferred to the final polish pass; 2 (hanger overlaps belt) dismissed. **Stage 07 locked.** Next: stage 08 animation.
