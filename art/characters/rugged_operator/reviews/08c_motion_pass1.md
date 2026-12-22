# Review: Rugged Operator, stage 08c_motion, pass 1

Verdict: PASS WITH FIXES. The motion reads well at game distance. The turns, falls and hit reactions work. The jump and downed clips have visible problems, and the hit reactions are too subtle.

The reviewer judged from the stills only, without playing the clips or reading the script.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | downed final pose | high | three-quarter | Prone body lying on the floor, rig-plausible limbs. | Last frame (three-quarter camera) shows the body horizontal and flying, with no floor to judge against. The legs trail up and the left foot is raised high. The left arm points back off-frame and the right arm is out. The pose reads like Superman flight. The strip shows the body flat, but the render needs a floor reference. | Add a floor plane or grid to the render and check chest, thigh and forearm contact. Lay the legs flat with the heels down or relaxed, bring the knees to the floor, and drop the hips and ribs onto it. Lower the left arm to the floor. |
| 2 | jump_start crouch and takeoff | medium | left | Landing and jump notes: deep hip and knee flexion with an arm swing. | Frame 3 has the torso pitched about 60 deg forward, the arms reaching back and the head cropped. The launcher swings to about 45 deg, which looks extreme for the load. The last frame (takeoff) has the heels up and the arms forward but not driving up. | Cut the forward pitch to about 35–40 deg. Swing the arms back then up and forward in time with the push. Check that the launcher tilt does not clip the head. |
| 3 | land | medium | left | The doc wants contact with the knees flexed and a deep absorb. Recovery takes 0.3–0.5 s. | Frame 2 is a deep absorb with the arms hanging and the torso pitched forward, which is correct. Recovery reads fine. The first frame (touch) shows the arms still forward and low. | Check the clip length. Do not shorten the 0.3–0.5 s recovery. Optionally add an arm counter-swing on contact. |
| 4 | fall loop | medium | left | A mild tuck with the arms forward. | All five frames look nearly identical, so the loop is static. The arms are straight forward and the legs are bent, which reads as crouching in the air. | Add slight arm and leg variation. Give the loop a slow sway, or at least small tuck changes between frames. |
| 5 | hit_arm_l / hit_arm_r | low | three-quarter right | A visible arm jerk. | The reaction reads, but the arm moves outward and back only slightly. | Increase the amplitude about 30% and add a small torso counter-twist. |
| 6 | hit_head / hit_torso | low | three-quarter right | A visible snap. | Head and chest movement is subtle. hit_torso moves the torso, but the pistol shifts and the backpack stays aligned. | Increase the head snap, and let the launcher lag by 1–3 frames as the doc suggests for gear inertia. |
| 7 | turn_l_90 / turn_r_90 | low | front | The doc wants gear lag on turns. | The turns look natural, with the head leading and a pivot. The pelvis and the stowed launcher turn together with no gear lag. | Add 1–3 frames of launcher lag. Leave the heel-lift slide at 9.7 mm. |

## Outside this pass
- none

## Matches well
- Turn clips: the head leads, the feet open and pivot, and the arms hang naturally.
- Jump_start frames 1–2 and the land recovery show a natural weight shift and hip hinge.
- Downed strip frames 1–7 (hit, knee buckle, kneel, hands catch) read as a believable fall.
- Hit reactions are upper body only and recover cleanly to the reference frame.

## Later stages
- Floor plane in renders. It is not a stage item, but it is needed to verify the downed pose.
