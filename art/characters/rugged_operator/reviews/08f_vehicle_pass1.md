# 08f vehicle clips, pass 1 (reference-reviewer, 2026-12-23)

`vehicle_enter_driver`, `vehicle_drive` and `vehicle_exit_driver` with `vehicle.patrol_generic`.

Verdict: PASS WITH FIXES. No high finding; two medium ones, both in the exit, fixed after the review as noted.

| # | Severity | Clip | Seen | Fix | Decision |
|---|---|---|---|---|---|
| 1 | Medium | exit, about 0.63 s | Gloved fingers show through the outer face of the door during the shove | Push contact 3-4 cm off the card | Fixed after the review |
| 2 | Medium | exit, 1.26-1.9 s | He drops with both arms hanging, holding nothing | One hand on something until the foot lands; chest up | Fixed after the review: the right hand braces on the open door's pull from 1.48 to 1.84 s |
| 3 | Low | enter, 2.1-3.3 s | Left arm almost locked straight back to the door | Let the door sit further closed | Door 4-5° further closed in the climb |
| 4 | Low | enter, 0.6-0.8 s | The door opens with little visible effort | Hips further back, door slower | Hips 4 cm further back, door 4° behind at 0.80 s |
| 5 | Low | exit, 2.56-2.86 s | The thrown door may settle softly into the latch | Hit the latch at speed | Fixed |
| 6 | Low (verify) | exit, from gear_unstow | Launcher and carbine reappear close to the door; not in the overlap check | Check from the door and over views | Open |
| 7 | Low | enter, about 2.5 s | Goes in as a tight ball | Ease the trunk flex at 2.46 s | Open |

Works well: the order of actions, the hands on handle, pull, wheel and door face, the step and the landing, the seated pose, and the joins between the three clips.

Not judged: the drive loop in motion, single-frame pops and slides between the stills.
