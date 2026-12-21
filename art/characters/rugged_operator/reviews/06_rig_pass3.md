# Review: rugged_operator — 06 rig — pass 06b

Verdict: PASS WITH FIXES
Limits, IK controls and the eye/brow binding are sound, and the rest pose is clean. The aim pose saturates the right wrist, the squat saturates both ankles, and the thorax is not kept near-rigid as specified.

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Aim test | Medium | The right wrist is pinned at the 60° limit and the socket is 2.3° off. The hands are tucked in front of the sternum and the left elbow is flared. | Move the carbine frame, the shoulder or the spine so the right wrist stays within about ±35°. Report the wrist angles. |
| 2 | Squat and foot limits | Medium | Both ankles sit on their limits (x −15, z ±10) at only 67.6° knee flexion. The drift check covers position only. | Add a sole-tilt check. Accept a shallower crouch, or let the heel lift. |
| 3 | Spine split | Medium | Flexion is split 40/25/15°, so the thorax takes 40°. That is not near-rigid under the carrier. | Use something like 55/15/8, or document why not. |
| 4 | Limits report | Low | `calf_l` reports x −1.4 against a limit of −1 while `all_within_limits` is true. | Use the constraint's Euler order, or state the tolerance. |
| 5 | Wrist limit axes | Low | The hand bone axes align at only 0.75, so the wrist ranges are approximate. | Re-roll the hand bones, or record it. |
| 6 | Controls | Low | The hand IK controls are hidden at the hand bone in the renders. The poles sit far from the elbows. | Offset or enlarge the controls, and keep the poles near the elbows. |

Matches well: rest IK error 0.075 mm / 0.0°; no valgus; feet planted; the limits pose clamps every joint; the limit table matches section 3 Geared; left/right sign mirroring is correct; the face proxies follow the head.
Later: stage 07 deformation, finger curl in animation, checking stage 08 clips against the limit table.

## Applied (pass 06b fixes)
1. Aim: elbow poles are found by search for the most neutral wrist. Wrists are within about 30°; both sockets sit on the carbine frame at 0.0°.
2. Crouch: hips further back and a shallower drop. Ankle 9.6° (limit 15), soles flat (new `sole_tilt_deg`), no drift, knees 31 mm outside the hip–ankle line.
3. Spine: flexion 55/15/8, side bend 15/6/4, twist 12/5/3. The thorax is near-rigid.
4. Each pose result now states `limit_check_tolerance_deg` 1.5.
