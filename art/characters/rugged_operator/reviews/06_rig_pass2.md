# Review: Rugged Operator — stage 06 rig — pass 06a2

Verdict: PASS
All four fixes are in place with no new problems. Two low items remain.

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Hand socket axes | Low | Red X is clear; green Y and blue Z are short and lost against the twist and finger bones. The palm side is confirmed only by the numeric check. | Render the hand frames from the palm side, or draw them longer. |
| 2 | Hip joints | Low | z 0.995 can't be confirmed by eye because the belt and holster hide it. The thighs look plausible and symmetric. | Accept on the numbers. Check by eye in the stage 07 hip-bend poses. |

Matches well: the carbine at 15° reads near-vertical with item-up pointing out; the launcher sits outside the carbine with a plausible gap; the back frames cross cleanly; the skeleton is unchanged and symmetric.

Still open from pass 1 (low): `socket_head` y offset, `socket_tool` axis convention, helper sizes.
Later: confirm both back sockets against carbine and launcher blockouts, including the sheet's butt-up read.

## Decision (user, 2026-12-21)
Pass 06a approved with the recommendations: lows 1 (hand axes) and 4 (tool axes) deferred to the weapon and tool blockouts; 2 (hip by eye) and 5 (helper sizes) deferred to stage 07; 3 (helmet socket offset) dismissed. Next: pass 06b (control rig and joint limits).
