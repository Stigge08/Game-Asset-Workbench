# Review: Rugged Operator, stage 08 animation (with the 03e, 04, 06 and 07 rebuild), pass 08h

Reviewer: reference-reviewer (sonnet). Scope: idle slowed to 200 frames (6.7 s); walk and run rebuilt on the 03e gear; 18° grip angle in the hand sockets; grenade sockets on the cummerbund.

Verdict: **PASS WITH FIXES.** Idle, walk and run show no regressions. Hair and shoulder straps look good. Two medium findings remain: the holster separates from the thigh in motion, and there is a dark artefact at the glove tips.

| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Rebuild, 03e gear | Medium | There is a gap between the holster and the thigh at idle. In walk and run the holster swings out and tilts away from the leg. | Weight the holster and its strap 100% to the thigh and move it 1–2 cm inward. Check the raised-thigh run frames. |
| 2 | Closed glove fingertips | Medium | A dark spike or knob shows at the finger or thumb side, clearest in the run front frames. | Identify the mesh, then reweight it or blend it into the glove. |
| 3 | 18° grip angle | Low | The aim render has no weapon, so the grip angle can't be judged. | Add the weapons to the aim render (Phase B/C pairing). |
| 4 | Shoulder straps | Low | In walk frame 1 the straps stand slightly proud of the shoulder. | Optional: add clavicle weight. |
| 5 | Side filmstrips | Low | The outer frames are cut off at the image edge. | Widen the render framing. |

Matches well: the slower idle is calm and natural; the hair shell shows no clipping; the knee pads follow the stride; the hips are cleaner with the side pouches gone; walk and run are unchanged.
