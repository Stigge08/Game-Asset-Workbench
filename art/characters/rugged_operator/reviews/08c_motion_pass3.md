# Review: Rugged Operator, 08c_motion (vault_low), pass 3

Verdict: PASS WITH FIXES. The vault reads as a loaded step-over and clears the wall. The trail-leg shape and the deep trunk pitch need a look before it ships. The reviewer judged mainly from the two renders.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Left leg trail-over (1.0 to 1.27 s) | Medium | Left side | The brief asks for the left knee tucked up behind and brought over. | The thigh hangs near vertical and the shin kicks back horizontal, like a run-kick or hamstring curl. The foot trails about 1 m behind the pelvis, which looks slung rather than carried. At 1.0 and 1.13 s the boot is long and flat and looks stretched or foreshortened. | Raise the left knee to about 60 to 80° hip flexion, shin hanging about 90° from the thigh, with the foot kept under the knee as it crosses. Reduce the backward whip. Check that the foot is not scaled or twisted. |
| 2 | Trunk pitch at 0.50 and 0.67 s | Medium | Left side | A loaded soldier stepping over a 0.5 m wall keeps his head up and his eyes on the landing. | The trunk is pitched about 60 to 70°, with the head tucked and looking at the ground. The launcher tube swings up and forward over the head. It reads as a dive, not a controlled step. | Cap the pitch at about 40 to 45°. Raise the head so the gaze goes to the far side. Get the extra reach from hip and knee flexion. |
| 3 | Hands (0.5 to 1.0 s) | Low | Three-quarter | The brief says the left arm reaches for balance with no plant. | The left arm reaches down and forward with an open, palm-up hand, like a beg gesture. The right hand sits on or against the right knee and may clip the thigh. | Rotate the left palm down or neutral and relax the fingers. Move the right arm back or out so it clears the thigh. |
| 4 | Planted-foot slide, 9.6 mm per frame | Low | Not visible in stills | Planted feet should be locked during contact. | The measured slide is about 0.29 m/s if the clip runs at 30 fps. That is small but visible on a long plant. | Pin the plant with an IK foot lock, or key it flat through the contact window. |
| 5 | Floor penetration, 11.6 mm on the heel-up push | Low | Not visible in stills | Soles should sit on the ground when planted. | The sole goes under the floor on the push frame. | Raise the foot 12 mm on that frame, or roll the heel pivot. |
| 6 | Left knee at the wall at 0.53 s | Low | Three-quarter | Clothes can touch the wall but should not sink in. | The knee pad sits on the wall top edge. The measured penetration is 4.7 mm on one frame, so it is within tolerance. | Optional: move the knee about 5 mm out. |

## Matches well
- The wall clearance is clean. The right foot at 0.83 s and the left foot at 1.13 s both clear the top by a visible margin.
- Weight transfer: the left foot plants near the wall, the right leg goes over, and the right foot lands beyond it.
- The pack, launcher and carbine stay seated on the body through the whole clip.
- The end pose at 1.47 s squares up to a neutral stance.
- No joint goes past its limit, and the measured wall penetration is minimal.

## Later stages
- Wall height variants (a mid-height vault with a hand plant) and the exit blend into locomotion.
- The `travel` handoff to the game: check that the final root offset matches the 1.6 m of body travel in the testbed.
