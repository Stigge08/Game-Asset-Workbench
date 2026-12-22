# Review: rugged_operator, 08d animation, pass 2 (08d-1 + 08b-2)

Verdict: PASS WITH FIXES
(The traversal, stair and launcher work now meets the pass-1 requests. Two poses need re-keying: the crouch posture and the downed wave. Both are wrong at game distance.)

## Findings
| # | Change | Sev | Clip / time / view | Reference or doc shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | 5 Crouch | high | crouch_idle, crouch_walk (all frames), end of stand_to_crouch; left + 3/4 | Sheet 3 (crouching and crouch walking) and sheet 6 A3: flat back, knees wide, head up, forearms near the thighs or arms out for balance. Realism §5: "Do not curl the upper back." | The upper back is rounded, the trunk is pitched about 50°, the head juts forward, and the arms hang straight to the knees with the palms up. It reads as an exhausted stoop. **Trade-off judged: not acceptable.** This is the most-seen pose. | Keep spine_02/03 flex ≤5° and put the bend into spine_01 and the hips. Lower the pelvis with a wide-knee crouch: hip abduction 20–30°, external rotation 25–30°, lead knee 110–120°, rear knee 120–125° with the heel up 8 cm. This drops the pelvis without going past about 110° sagittal hip flexion. Then trunk 25–30° from the hips. Use neck protraction (not thoracic flex) for the last few cm of helmet height. Idle: forearms near the thighs, hands loose in front of the knees. Walk: arms abducted 20–30°, elbows 30–45°. |
| 2 | 6 Downed | high | downed_wave, whole loop; 3/4 high + left high | Pass-1 note 3: shoulder flexion 120–140°, elbow about 30°, hand above head height. | The hand stays at the brow and in front of the face, and the elbow is bent about 110°. It reads as a salute, as shading the eyes, or as holding the head. It does not read as a call for help. | Use the pass-1 values. Hand 20–30 cm above the helmet and 15–20 cm out to the side, palm open and facing forward. Wave in the frontal plane with the forearm ±25° and the wrist ±15°. |
| 3 | 2 vault_low_run | medium | left cols 6–8 (about 0.55–0.80 s); 3/4 cols 4–6 | Pass-1 note 1: trunk 20–25° forward. Trail leg abducted 30–40° and externally rotated 30°. | The trunk is upright or leaning back over a horizontal thigh, so he looks seated in mid-air. Both fists are held together in front of the chest. The trail-leg turn-out barely shows in 3/4. | Keep the trunk 15–25° forward through clearance and landing. Left arm forward-down past the lead knee, right arm back. Push the trail-knee abduction until it reads in 3/4. |
| 4 | 3 vault_medium | medium | left cols 6–7, 3/4 col 4 (about 0.6 s) | Note 5: landing with knees at 40–60°, running posture. | After the hand leaves the wall he sits upright with the left hand resting on the knee. | Trunk 10–15° forward from the hand release on. Left hand off the knee, swinging back to counterbalance. |
| 5 | 6 Downed | medium | downed_recover 0.5–1.1 s; left high cols 3–4, 3/4 high cols 2–3 | Note 3: right hand on the belly. | The right hand floats in front of the chest as a fist, and in one frame as a thumbs-up. | Rest the hand open on the lower carrier, then lift it into the wave at about 1.2 s. |
| 6 | 1–3 Vaults | medium | report: vault_low L ball 9.9 mm/frame at 0.13 s; vault_low_run R ball 9.2 mm/frame at 0.70 s; vault_medium L ball 8.8 mm/frame at 0.17 s | Planted feet do not move. | The takeoff and landing feet skate about 0.27–0.30 m/s. | Lock each planted foot in world space (root plus travel) for its contact frames. |
| 7 | 4 stairs_down | medium | whole loop (pelvis_z −259 to −155 mm) | Note 2: pelvis bob ±1.5 cm. stairs_up meets this (86–116 mm). | 104 mm peak to peak. In world space the body holds level for about 11 frames, then drops a full rise in about 6 frames: a plop on every step. | Key the pelvis to the tread line ±2 cm and spread the lowering over trailing-leg single support (about 60% of the step). |
| 8 | 7 draw_heavy | medium | 1.50–1.80 s; front 3/4 cols 14–16 | Note 4: both hands lift the tube onto the right shoulder. | In the report the left hand misses the front grip (25 mm, 106°, reach fails frames 45–53). 47 launcher vertices are inside the body at 1.80 s (was 197). | Move the shoulder-lift tube 3–4 cm out and forward, or pole the left elbow 10 cm lower. Re-check the vertex count. (I ignored the upperarm_l readings as gimbal; the visible overhead pose is fine.) |
| 9 | 7 grenade_throw | medium | 1.17–1.27 s; 0.50–0.83 s; 1.63 s | Pass-1 #7. | Right upper arm 8.1° over the limit (was 7.6°). Right hand 56 mm off the grenade during the pin pull. The follow-through stops with the forearm across the eyes. | Ease the cocked pose until it is in limits. IK-lock the right hand to the grenade 0.45–0.85 s. Follow-through down and across to the left hip. |
| 10 | 1, 3 | low, **quick** | vault_low 1.13 s R sole 10.6 mm into the wall top; vault_medium 0.40 s glove 9.1 mm into the top | — | Sole and glove sink into the top surface. | Raise the contact targets by 12 mm. |
| 11 | 1, 3 | low, **quick** | thigh_l over the limit by 1.9° (vault_low) and 2.1° (vault_medium) | Geared hip 110° | — | Ease by 3°. |
| 12 | 7 stow_heavy | low, **quick** | 0.20 s | Helmet clearance ≥50 mm | 34.5 mm | Head turn +5°. |
| 13 | 1 vault_low | low | left col 5 (about 0.9 s) | A step-up onto 0.5 m loads over the stance foot. | Trunk vertical, both arms trailing. | Lean 10–15° forward, left arm forward. |
| 14 | 6 Downed | low, **quick** | recover end, wave loop; 3/4 | — | The support hand lies palm up with the fingers splayed. | Pronate it to palm down or a relaxed half-fist. |
| 15 | 5 Crouch | low | crouch_walk 0.84 m/s (stride 0.95 m); stand_to_crouch 0.50 s | Note 5: 0.97 m/s, 0.40 s | Slightly slow. | Accept, or lengthen the stride once #1 lowers the hips. |
| 16 | Renders | low, **quick** | vault_low L col 5, vault_medium L cols 4–5, all stairs_up cols, crouch_walk L, grenade front cols 6–7 | — | Heads and arms are cut off by the frame or column edge. | Re-render with a taller frame and wider columns. |

## Outside this pass
- none

## Matches well
- vault_low: the step-on is accepted given the hip and knee limits. It keeps 1.4 m/s for 2.0 s, starts and ends on the walk's foot_l_down, and the launcher clears the wall.
- vault_low_run: lead knee drive and clearance are good, and the markers match note 1.
- vault_medium: the left hand plants on the near edge, the carbine muzzle is held high over the top, and the props clear the wall.
- stairs_up: one tread per step, loaded upright lean, pelvis within ±1.5 cm, toes clear the nosings. stairs_down lands forefoot first.
- crouch_to_stand: real steps with the hands pushing off the knees. Crouch helmet height (1.275–1.289 m) meets the contract.
- draw_heavy and stow_heavy follow the note 4 path. Right upper-arm overshoot is down from 28.3° to 4.8°.
- The two-hand pin pull at the sternum reads clearly.

## Later stages
- none

## Changes since the previous review
- Fixed: #1 draw_heavy and stow_heavy rebuild (leftovers in #8 and #12), #3 vault_low speed, #4 stairs clipping, #10 stair fixture (0.175).
- Partly done: #7 grenade_throw (pin pull added; overshoot still open, see #9). Note 5 crouch (height met, posture not, see #1). Note 3 downed (recover works, wave fails, see #2 and #5).
- New: #3–#7, #10–#16.
