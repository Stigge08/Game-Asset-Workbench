# Review: Rugged Operator, stage 08 animation, pass 08f

Reviewer: reference-reviewer (sonnet). Scope: hand shape (fingers drawn together, thumb in), all clips.

Verdict: PASS WITH FIXES. Pass5 finding 1 mostly resolved (fully in idle and run).

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Walk hands | Medium | Some walk hands still cupped/open: thumb gap, forward hand palm-up with fingers extended. | 10–15° more curl in walk, thumb ~15% further in, less wrist extension. |
| 2 | Run fists | Low–Medium | Thumbs stick up and out in run front. | Thumb across the fingers, ~15° more thumb flexion. |
| 3 | Idle hands | Low | Slight thumb–index gap in some frames. | Optional. |
| 4 | Holster-side fingertips | Low | Near the holster top, no overlap. | Optional 2–3° more abduction. |

## Applied (pass 08g)
- 1: walk curl 1.7 (was 1.3), walk thumb drawn 35% toward the index (was 15%), wrist follow-through 4° (was 7°) so the forward palm no longer opens forward.
- 2 (low–medium, fixed): run thumb drawn 50% toward the index, and thumb_03 now curls too (8° × curl) in every clip.
- 3: improved by the thumb_03 curl; otherwise left for the user.
- 4: left for the user.

Checks: no limit violations, hand-vs-gear 0 in all clips, slide ≤ 0.03 mm/frame.
