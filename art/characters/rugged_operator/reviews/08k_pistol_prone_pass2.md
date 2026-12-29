# Review: rugged_operator — prone pistol clips (08k-1) — pass 2

## Clips

Verdict: PASS (both medium findings are resolved; only small points remain).

| Pass 1 finding | Status | What the reviewer sees |
|---|---|---|
| 1. Free left arm in draw and stow (medium) | **Solved** | The elbow is bent and the forearm lies on the ground in front of the chest, in the high view and the browser front view. It now reads as a brace. |
| 2. Draw shoulder, elbow and hip (medium) | **Agreed, no fault seen** | In the close-up the arm lies along the outside of the body, the wrist follows through and the hand is on the pistol in the thigh holster. |
| 3. Faint kick (low) | **Solved** | In fire_prone_light_right the muzzle and upper body visibly jump at 0.07 s and settle by 0.17 s. |
| 4. Pistol static in the reload (low) | **Solved** | The pistol is canted to the left hand and tipped up, and reads as a reload in the close-up and both sheets. The left hand reaches the chest; the magazine itself is too small to judge in these pictures. |
| 5. Helmet brim over the eyes (low) | Left as is | Accepted. |

### Remaining, low only

| # | View | Finding | Suggested fix |
|---|---|---|---|
| 1 | draw_prone_light_right (browser), 0.27 to 1.05 s | The bracing hand touches the ground on its fingertips, a bit claw-like. | Flatten the palm or close it into a fist. |
| 2 | draw_prone_light_right at 0.80 s, and the matching moment in stow | As the pistol comes out, the hand passes very close to the stowed launcher and carbine. The close-ups stop at 0.73 s, so it cannot be told whether it touches. | Include the two stowed weapons in the per-frame contact measure; change nothing if it is clean. |

Recommendation: leave finding 1 to the owner. Run the check for finding 2, as it is cheap.

## Check of finding 2 (measured on every frame of draw and stow)

- The right arm and hand never touch the stowed launcher or carbine; the nearest is 8 mm (carbine).
- The pistol in the hand crosses the magazine of the stowed carbine on one frame (draw 0.73 s, stow 0.77 s).
- The right sleeve crosses the grenade on the hip while the arm lies along the body (draw 0.20 to 0.70 s and 0.93 to 1.10 s; stow the same way back).
- The holstered pistol's grip crosses the stowed launcher tube while he lies in `prone_idle_light`'s pose. That comes from where the two are stowed, not from the arm.

Not changed; the depths were not measured. Left to the owner with finding 1.
