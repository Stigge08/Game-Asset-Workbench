# Review: rugged_operator, 08s downed pistol, pass 1

Changes reviewed: `aim_downed_light` and its four directions, `draw_downed_light`, `stow_downed_light` (all new).
Verdict: pass with fixes. No high findings.

| # | Clip | Severity | Finding | Outcome |
|---|---|---|---|---|
| 1 | draw, stow | medium | Hand at the holster from frame 13 to 25 with the body still: reads as a freeze | fixed in pass 2 |
| 2 | draw, stow | medium | The pistol comes up beside the head with the elbow at shoulder height, then swings down to the aim (frames 28-35) | fixed in pass 2 |
| 3 | draw, stow | low | The elbow leads far out at frame 8, hand like a claw | fixed in pass 2 |
| 4 | all aims | low | The hand may look locked in space (report rounds its step to 0) | no change: the muzzle already wanders 3 mm and 0.35 degrees over the 3 s loop |
| 5 | draw, stow | low | The arm stops dead at the end | fixed in pass 2: small settle |
| 6 | draw, stow | low | Right heel slides 3.6 mm per frame at frame 6, not seen in the pictures | open |
| 7 | aim down | low | The dark pistol lies against the right thigh in the high view; the bore line has 178 mm of room | open |

Matches well: eye line in all five aims, straight wrist, pistol clear of the knee, left elbow planted (4.6 mm at most), holster on the right thigh.
