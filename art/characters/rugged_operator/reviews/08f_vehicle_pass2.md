# 08f vehicle clips, review pass 2 (2026-12-23)

Clips: `vehicle_enter_driver`, `vehicle_drive`, `vehicle_exit_driver` on `vehicle.patrol_generic`, textured strips from three sides and a flat-shaded strip from the open door.

Verdict: PASS WITH FIXES. No high finding; two medium ones, both in the exit, fixed after the review as noted.

| # | Severity | Clip, time | Finding | Decision |
|---|---|---|---|---|
| 1 | Medium | exit, about 0.63 and 1.89 s | Glove tips show through the outer face of the door | Fixed: the push hand lies flat 2.5 cm off the card; a new key at 1.97 s takes the right hand off the card, and it now goes round the rear edge instead of through the door |
| 2 | Medium | exit, 1.48-1.84 s | The right hand at the inner pull reads as reaching, not bearing weight | Fixed: the hand was palm up under the pull; it now grips it palm down |
| 3 | Low | enter, 2.1-3.3 s | The left arm is still almost straight | Open |
| 4 | Low | enter, 0.6-0.8 s | He stays upright, so the door looks light | Open |

Also corrected: the overlap check reported the helmet through the windscreen when it was 14 cm inside it. The pane is an open sheet without an inside; the check now asks whether a point lies beyond it as seen from the driver's eye.
