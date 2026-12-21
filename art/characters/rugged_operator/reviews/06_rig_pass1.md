# Review: Rugged Operator — stage 06 rig — pass 06a

Verdict: PASS WITH FIXES
The skeleton tree, twist and helper placement, and socket names and parents match the contract. One joint-centre decision contradicts the realism reference, and several socket frames need a check before blockouts. The hand and head frames could not be confirmed from the renders.

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Hip joint | Medium | The note says the hip is "level with the greater trochanter" (z 0.975, x ±0.092). Realism §7 says the femoral head, not the trochanter landmark. | Raise the hip to the femoral-head height, or record why not. |
| 2 | `socket_hand_r/l` | Medium | The forward axis is lost among the finger bones. The origin reads near the wrist. Item-left is not obviously the thumb side. | Make the axes larger, put the origin mid-palm, and confirm item-left. |
| 3 | `socket_back` | Medium | The carbine is about 25° from vertical; the sheet shows it near-vertical with the butt reading up. | Decide muzzle-up (contract) against butt-up (sheet). Confirm the angle with a blockout. |
| 4 | `socket_back_heavy` | Low | The launcher frame is 14 cm off the plate, 10.5 cm outside the carbine frame. | Pull it in if the launcher is under about 12 cm in diameter. |
| 5 | `socket_head` | Low | The origin is at y −0.101, 10 cm forward of the body axis. | Move y to about 0 to −0.02. |
| 6 | `socket_tool` | Low | 'up' points outward and 'forward' points down, unlike the other sockets. | Confirm with the tool blockout. |
| 7 | Helpers | Low | The helpers are present and placed correctly, but small, with no weights yet. | Check their sizes in stage 07. |

Matches well: floor lift, `root` at the origin, twist placement, bone count 67/76, grenade and holster frames, knee 60 % and elbow 64 %, back sockets crossed.

## Applied (pass 06a2)
1. **Hip:** set to z 0.995 (x ±0.092). The femoral-head centre sits about level with the trochanter tip. The doc's trochanter landmark is 0.530 × 1.83 m = 0.970 barefoot, which is 0.990 in boots. The head lies 8–9 cm medial to the trochanter (Bell et al. 1990). The reviewer's "3–5 cm above the trochanter" does not match this anatomy, so I did not use it. Realism doc §7 now records the rule.
2. **Hand sockets:** the socket axes are drawn larger (10 cm). Checked numerically: +X (item left) points into the palm on the right hand and away from the palm on the left. That is the correct grip side for both hands, since the right palm presses the grip's right side and the left palm its left side. The origin is already 55 % of the way from the wrist to the knuckles and 2 cm off the palm.
3. **Carbine on the back:** tilt reduced from 25° to 15°. Muzzle-up stays, as the contract the user approved says. The sheet's butt-up read is noted for the blockout check.
4. **Launcher:** pulled 3 cm closer to the plate (carbine half-thickness 3 cm + tube radius 4.5 cm). Origin y 0.258.
