# Launcher clips, pass 1

## Clips

Verdict: **PASS WITH FIXES**. Standing and crouch handling and the reload order work; the prone rocket launcher needs work. Judged from the contact sheets only, which are small, so confirm C1-C3 in close renders.

| # | Sev | Clip, view | Finding | Fix |
|---|---|---|---|---|
| C1 | high | `aim_prone_heavy`, `prone_idle_heavy`, `fire_prone_heavy`, end of `crouch_to_prone_heavy` | The nozzle never appears behind the shoulder, unlike in the standing clips. The rear of the tube appears to be sunk into the right shoulder and vest. | Raise or shift the launcher so the tube lies on top of the shoulder, or roll the shoulder down. Check from behind and above. |
| C2 | medium | same prone clips, `right` | The front hand looks open, fingers straight and spread beside the fore grip, not wrapped round it. | Close the fingers on `support_hand` and check the palm contact. |
| C3 | medium | `reload_prone_heavy`, both, frame 4 | **The 28 degree over-rotation shows:** the right arm goes up and back over the back with a twisted shoulder, as if scratching. | Fetch the rocket low, from beside the hip along the ground, and roll the torso a little toward the left elbow. |
| C4 | medium | `reload_prone_shell_start` 6-8, `_load` 1-2 | The loading hand reaches to pouches under the chest, which he is lying on. It appears to go into the vest or ground. | Take rounds from a side pouch, or lift that side of the chest while reaching. |
| C5 | low | `fire_heavy`, `fire_prone_heavy`, `fire_prone_pump` | The frames are nearly identical; the shot has little weight. | A short shoulder and head jolt and settle. |
| C6 | low | `fire_pump` | The gun barely reacts to the pump stroke. | Small muzzle dip and torso give on the back and forward strokes. |
| C7 | low | `reload_shell_load` 3-4 | The loading hand seems a little forward, near the pump rather than under the port. | Check the thumb against `load_port`. |
| C8 | low | `aim_prone_heavy` | The body lies in line with the tube, so the backblast would run down his back and legs. | Angle the hips away, if the approved base pose allows. |

**Left upper arm, 15 degrees over in `reload_heavy`:** it does not show; the elbow looks natural standing and crouched.

Good:
- The rocket reload order reads clearly (lower, open, fetch, push, close, shoulder), and the head follows the work.
- `fire_pump` has a readable muzzle rise.
- The shell reload start, load and end run in the right order.
- The crouch versions match the standing ones with no clear clipping, though one view cannot rule it out at the knee.
- The prone crawl and both crouch-prone transitions have believable hand plants and order.

The prone reload's `three_quarter_high` sheet crops the launcher at the bottom edge, so the nozzle and rocket insertion could not be checked there. Widen that framing for the next pass.
