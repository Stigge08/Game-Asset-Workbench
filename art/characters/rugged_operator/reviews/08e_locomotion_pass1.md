# Review: rugged_operator, stage 08e_locomotion (clip batch 1), pass 1

Verdict: PASS WITH FIXES. Sprint, the backward gaits, the shuffle and ready_light mostly read well. The run_strafe flight frames splay the legs unnaturally, and the walk_strafe stance is stiff and A-shaped.

## Findings

| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | run_strafe_l/r flight phase | High | run_strafe_r front (frames 4-6); layer run_strafe_r+ready_medium front (frame 3) | The sideways-step reference has a moderate wide stance with bent knees. Feet stay about 1.3 hip widths apart. | The trailing leg flings out diagonally in a near-split, with the boot at or past the frame edge. The pelvis is pinched and the crotch cloth bunches. It looks like a scissor-jump, not a shuffle. The long thigh also stretches the mesh in the layered preview. | Cap ankle width in flight (about 0.6 m or less). Pull the trail foot in under the hips during the flight frames. Add knee flexion and a little hip adduction. Re-check the crotch in a front render. |
| 2 | walk_strafe_l/r stance | Medium | walk_strafe_l front (frames 1-2, 8) | Sideways stepping has a wide base but clearly bent knees and a lowered pelvis. | At the 0.84 m extreme, both legs are straight and splayed in an A-pose. Boots point outward and the trunk stays upright. Mid-frames (4-6) are fine, with feet together. | Lower the pelvis about 3-5 cm at the wide frames. Add knee flexion and cap the width near 0.7 m. Turn the toes out less. |
| 3 | Layer: run_strafe + ready_medium | Medium | layer run_strafe_r+ready_medium front (frame 1) | A relaxed shoulder line with a neutral neck. | The twist on spine_01 sinks one shoulder into the chest and bunches the sleeve. The head drops forward and down. The rifle muzzle points steeply down. | Share the layerYaw twist between spine_02 and the chest. Keep the head level. Check that the shoulder is not pinched at the maximum twist. |
| 4 | walk_back, layered | Medium | layer walk_back+aim_medium (frames 1-2) | The backward-walking reference keeps a clear gap between the feet. | The feet cross the centreline and the boots overlap or interpenetrate. The knee pads touch. | Widen the backward track by about 3 cm per side, or add a small foot-separation clamp. |
| 5 | walk_strafe + aim_medium head | Low | layer walk_strafe_l+aim_medium, three-quarter right | The head sits level above the shoulders, as in the movement sheet. | The chin is tucked to the chest while aiming, and the face looks down into the stock. | Raise the head pitch about 8-10° in the layer. This is the head and the aim clip, so it may belong to the weapon project. |
| 6 | ready_light | Low | ready_light right and three-quarter right | A pistol low-ready with the muzzle down at about 40° and the arms close. | This reads correctly. The arms are straight and slightly stiff, with the elbows nearly locked. The legs are cropped below the knee in the renders. | Add a few degrees of elbow bend. Frame the full body for the next render. |
| 7 | sprint, side view | Low | sprint_left | The sprint pose has a strong lean and a big arm swing. | This matches in intent. The contact-sheet frames are cut off at the left and right edges, so some limbs are cropped. A few frames hide the forearm behind the torso. | Widen the render framing. The clip itself needs no change. |

## Outside this pass

- None.

## Matches well

- Sprint: the 14° lean, the knee drive, the forefoot contact and the flight frames match the reference sprint and read clearly at game distance. The knees do not collide in the front view.
- walk_back and run_back: a slight forward lean, toe-first contact and relaxed pumping arms. These read as backward gaits and match the reference.
- run_strafe three-quarter views: the athletic crouch, the 4° lean into the travel side, and the landing-then-trail timing.
- walk_strafe mid-frames: hips square to the front and feet never crossing.
- ready_light: a two-handed grip, the pistol lowered and drawn in, and the head level.
- The load (launcher, rifle, grenade) stays settled on the back across all gaits.

## Later stages

- Head and face (the head pitch in finding 5 is partly this).
- Launcher animation and first-person clips.
- The measured foot slide of about 8 mm/frame at the run-strafe push-off, and the 21 mm boot-sole dip at run_back frame 0, are not visible in the renders and are not counted.
