# Review: rugged_operator — stage 08 animation — pass 08a

Reviewer: reference-reviewer agent (Sonnet). Renders: `renders/08a_*.png`. Checks: `renders/08_anim_report.json`.

Verdict: PASS WITH FIXES. Gait timing, stride, foot contact and leg angles read as believable at game distance. The hands clip into the vest and belt gear, and the idle loop is almost invisible.

## Findings
| id | severity | area | finding | suggested fix |
|---|---|---|---|---|
| 1 | high | Hands vs vest, front views | Walk front frames 0 and 16 and run front frames 0 and 11 show a hand on or inside the chest rig. The arm swings across the body line, and in the run the 90-degree elbows bring the fists into the vest face. | Add shoulder abduction, push the elbows out in the run, and limit the forward and inward swing. Check the hands against the vest bounds. |
| 2 | medium | Idle | The four idle frames look the same. The breath, weight shift and lean do not show at game scale, and the stance looks stiff. | Raise the chest and shoulder breathing to about 1.5-2 deg. Make the weight shift visible: pelvis sway of 2-3 cm with one hip dropped. Add small head and arm drift. |
| 3 | medium | Idle hands | The hands rest on the belt pouches in a claw shape and clip into the pouch boxes. | Move the hands outward and back so they hang at the thigh side. Open the finger curl slightly. |
| 4 | medium | Run, front view | The knees travel toward the midline in swing, and the foot lands near the centreline. | Widen the foot track by 2-4 cm and keep the knee off the midline. |
| 5 | medium | Walk, load posture | The torso is nearly vertical. The 4 deg load lean is not visible under the heavy vest and helmet. | Increase the trunk lean to about 6-8 deg and keep the head level with neck flexion. |
| 6 | low | Walk arms | The arm swing looks small for a 1.4 m/s walk. | Increase the swing to about 20-25 deg forward and 10-15 deg back. |
| 7 | low | Walk, push-off | The toe bend at push-off looks stiff. | Add toe flex of about 20-30 deg at push-off, or accept it if the rig has no toe bone. |
| 8 | low | Run, flight frames | The flight frames read well. The far hand briefly disappears behind the vest. | No change needed. |

## Matches well
- The walk has clear heel strike and push-off. The swing knee peaks at about 70 deg, the stance legs are nearly straight at midstance, and the feet neither slide nor float.
- The run has a real flight phase, a forward lean, a high knee in swing and a heel kick.
- There is no stretching or pinching at the hips, knees or ankles, and the knee pads and straps follow the legs. The thigh-roll fix shows no side-bend artifacts.
- The helmet, vest and belt stay stable on the trunk.

## Applied (pass 08b)
- **1 (high):** fixed.
  - Walk arms hang 4 deg further out.
  - Run arms hang 10 deg further out with no inward cross. The forward upper arm turns out 15 deg, so the fist passes beside the vest instead of in front of the magazine pouches.
  - New check `hand_gear_vertices_inside_worst`: glove and knuckle-guard vertices inside 23 vest, belt and holster pieces, tested every frame. Result: 0 in walk, run and idle.
- **2 (medium):** fixed.
  - The idle weight shift goes from 1.2 to 2.5 cm, the hip drop from 2 to 3.5 deg and the trunk side bend from 2 to 3 deg.
  - Chest breathing goes from 0.8 to 1.8 deg and the shoulder lift from 1.2 to 2.0 deg.
  - Head turn goes from 3 to 6 deg, plus a 2 deg head tilt. The arms drift slightly.
- **3 (medium):** fixed. The idle hands hang 7 deg back beside the thighs, behind the belt pouches. The finger curl drops from 1.3 to 0.8.
- **4 (medium):** fixed. The run foot track is 2.5 cm wider per foot, and the knees no longer reach the midline.
- **5 (medium):** fixed. Walk load lean goes from 4 to 7 deg; the head is kept level by the neck and head compensation.
- **6 (low, easy):** fixed. Walk arm swing goes from 13 to 18 deg.
- **7 (low):** left for the user. The rig has a `ball` bone, the boot and sole are weighted to it, and it already bends at push-off (up to 55 deg). The bend matches the foot's heel-up pitch, so the sole stays flat on the floor. The 4-frame filmstrip spacing catches few push-off frames.
- **8 (low):** no change.
- After these changes: no limit violations, stance slide of 0.25 mm/frame (walk) and 0.03 mm/frame (run), no floor penetration.
