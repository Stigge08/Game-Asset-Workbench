# Review: rugged_operator, stage 08o pack throw, pass 1

Verdict: PASS WITH FIXES. The reach, take and return read well, but the standing and crouched toss does not read as an underarm toss.

"Standing and crouched" means medium, light, crouch_medium and crouch_light.

| # | Severity | Clip | Key time | What is wrong | What was done (pass 2) |
|---|---|---|---|---|---|
| 1 | high | standing and crouched | 1.06 | At release the elbow is bent about 90 deg and the pack is close to the vest: he lifts it to look at it | Fixed: the arm is set by its angles, 42-46 deg forward, elbow 22-24, palm up |
| 2 | high | standing and crouched | 1.18 | The follow-through folds back, the hand by the shoulder like a wave | Fixed: the arm goes on along the throw, elbow 16, and bends on the way back |
| 3 | medium | standing and crouched | 0.80 | The wind-up is a hand on the hip, elbow flared; crouch_medium 6.1 deg over the upperarm_l limit | Fixed: a nearly straight arm swung back, chest turned 14 deg; new key at 0.94 past the hip |
| 4 | medium | prone, prone_light | 1.24-1.36 | The hand ends at helmet height, elbow cocked: a swat | Fixed: a low flick, the hand below the shoulder, palm turned up |
| 5 | medium | all, clearest crouched | 0.44-0.68 | The hand covers mainly the yellow pack while the green one is taken | Fixed: the grip moved about 2 cm towards the green place (70/30 between the two) |
| 6 | low | standing and crouched | 0.30-1.18 | Head and chest barely take part | Fixed: he looks down at the pack, then up at the target; the chest dips and rises |
| 7 | low | light clips | 0.30-0.80 | The one-handed pistol sags | Fixed: muzzle held 11 deg higher |

Checks asked for:
- Return pose: the largest hand turn error is during the clip; at the last frame it is 0 deg standing and crouched. Lying down the clip is blended onto the first pose of prone_idle.
- In-betweens: the report now measures the hand's distance to the thigh and shin during the swing (`swing_to_leg_axis_mm`).
- Framing: the prone pictures are wider.
