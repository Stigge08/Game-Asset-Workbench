# Review: Rugged Operator — stage 07 skinning — pass 07a

Verdict: PASS WITH FIXES. The skin weights look sound: shoulders, forearm twist, elbows, waist and neck deform cleanly, and influence_problems is empty. The knee pads are a silhouette defect, and the holster and groin need a check.

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Knee pads 100 % on calf | High | The pad hinges with the shin and swings off the knee, reading as a detached shard in the side silhouette. 4–5 of 21 pants vertices poke through the left pad edge. | Use `helper_knee`, split the pad with the thigh, or pivot it at the knee centre. Re-run the clipping check. |
| 2 | Holster 100 % on thigh_r | Medium | In the crouch it swings back against the belt pouch and hip. In the sit it lies flat at hip height. Gear is not checked against gear. | Add a gear-to-gear clipping check and tune the hanger. |
| 3 | Gluteal helper and pants anchors | Medium | A dark wedge at the groin between the thighs (hole or the pants' inside?) and a flat facet at the seat. | Check for open faces and blend more. |
| 4 | Deltoid helper and sleeve pocket | Medium | In the aim pose the shoulders look squared and inflated. | Reduce the deltoid share and smooth near the shoulder. |
| 5 | Shoulder straps | Low | The strap lifts off behind the arm when overhead. | Raise the clavicle share slightly. |
| 6 | Pockets | Low | `pocket_calf_l` uses calf + foot; `pocket_calf_r` uses calf only. | Make the sides match. |
| 7 | Skin under clothing edges | Low | The report says 378 vertices, the change list said 316. 2 skin vertices still poke out in the aim pose. | Reconcile the number. |

Matches well: forearm twist with no candy-wrapper pinch; overhead underarm, deltoid and sleeve volume; torso twist; neck and collar; rigid gear solid in every pose; influence rule met; elbow and knee creases clean in the sit.

## Applied (pass 07a fixes)
1. **Knee pads (high):** `helper_knee` is redefined in stage 06. It now sits at the knee joint centre as a child of the thigh and turns half as far as the shin. The pads (100 %) and the pants under them use it, so the pad stays on the front of the knee through the bend. The kneecap skin zone is still centred 5 cm in front of the joint. The contract skeleton tree is updated. Pants/pad clipping is 0 in the crouch and sit; the pad anchor now applies after the strap anchors.
2. **Holster (medium):** lying along the thigh when sitting is correct for a thigh-strapped holster. A gear-against-gear check was added (holster parts and hanger against the right pouches, belt and IFAK; pads against straps; side pouches against shoulder straps; headset and helmet against the plates). It reports only increases over rest, because the hanger loops over the belt by design. The check found the hanger swinging into the rear pouch (7–9 vertices), because the weight copy gave it thigh weight above the hip axis. The hanger now ramps from pelvis above the hip to thigh_r at the holster, and the gear check is 0 in every pose.
3. **Groin (medium):** a close-up with inside-out faces drawn red showed no hole and no inside-out faces. The cloth between the thighs is continuous; the dark wedge is shadow under the belt.
4. **Aim shoulders (medium):** turning the deltoid helper off left the render identical, so the helper was not the cause. The squared look came from the pose: the arms reached forward while the collarbones stayed back. The aim pose now protracts both collarbones 12° (limit 15). The deltoid share was also reduced (45 → 25 %, radius 7.5 → 6 cm).
7. **Low, reconciled:** 316 → 378 skin vertices, because the skin-follow radius was widened from 1.5 to 3 cm.
