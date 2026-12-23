# 08e locomotion and layered weapon poses, pass 4 (reference-reviewer, 2026-12-23)

Verdict: PASS WITH FIXES. Strafes, backward gaits and the tucked-elbow aim read well. One medium finding, fixed after the review as noted.

| # | Severity | Clip | Seen | Fix | Decision |
|---|---|---|---|---|---|
| 1 | Medium | sprint, tiles 3 and 8 | The thigh never trails the body at toe-off; the stance knee stays bent | Hip extension 10-15°, knee 20-30° at push-off | Fixed after the review: the foot lands closer to the body and leaves further behind it |
| 2 | Low | sprint, tiles 3 and 8 | The near hand passes onto the raised thigh | Hand further out | Arms carried 5° wider |
| 3 | Low | run_strafe_r + ready_medium | Muzzle down toward his right, left forearm across the chest | Yaw the muzzle ahead | Open: the ready pose is a low ready |
| 4 | Low | ready_light | Straight support fingers, the two-hand grip does not read | Curl the support fingers | Open |
| 5 | Low | aim_medium layers | Head pitched far down | Raise the head 5-8° | Open |
| 6 | Low | sprint, walk_back | Launcher and carbine stay near vertical while the trunk leans | Follow the chest more closely | Open: the sockets sit on `spine_03` and follow it exactly; the trunk leans mostly below it |
| 7 | Low | run_strafe | Trunk nearly upright over bent knees | 5° forward lean | Open |

Pass 3 status: 3 partly (finding 1), 6 improved, 7 is the accepted low; walk, run and idle were not in this set.

Planted-foot slide cannot be judged from stills; it is in `08e_locomotion_report.json`.
