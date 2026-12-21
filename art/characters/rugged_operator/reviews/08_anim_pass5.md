# Review: Rugged Operator, stage 08 animation, pass 08e

Reviewer: reference-reviewer (sonnet). Scope: walk arms only (forward-swing abduction, hand pronation, finger curl).

Verdict: PASS WITH FIXES.

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Hand pose | Medium | Fingers still fanned apart with a flat, open palm (trailing hand looks flung; forward hand an open "offering" hand). More curl changed little, so the spread is the cause. | Bring the fingers together, curl the middle, ring and little fingers more, thumb in toward the index. |
| 2 | Pronation | Low | Side view: forward palm still opens forward and down. | ~10° ulnar deviation or less wrist extension. |
| 3 | Forward abduction | Low | Holster-side fingertips pass close to the holster top (no overlap). | Optional 2–3° more abduction on that side. |

Previous (pass 08d): 1 fixed (residual = 3 above); 2 partly fixed (= 1 above).

## Applied (pass 08f)
- 1: `relax_hands` now first draws the index, ring and little fingers 60% of the way toward the middle finger, and the thumb 15% toward the index (the MakeHuman rest hand is spread), then curls as before, more toward the little finger. This applies to every clip. Checks: no limit violations, hand-vs-gear 0 in all clips.
- 2, 3: left for the user.
