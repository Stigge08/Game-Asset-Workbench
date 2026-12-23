# Review: vehicle.patrol_generic — 03 seat check — pass 1

Verdict: PASS WITH FIXES (all four positions fit inside the cab and the exterior still reads as the reference truck, but the gunner pose and sling need correcting).

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | 1, 5 gunner pose | Medium | gunner back, eyes, cut34 | No interior reference; judged on natural posture | He sits low in the hatch, with shoulders barely above the ring. Elbows are raised to about shoulder height and flared wide, and the hands are at face level, across the forward view. A gun fitted to these grips would force this posture on every gunner. | Raise him (straighter knees, higher sling) and/or lower the grip targets about 10-15 cm, so elbows hang below the shoulders and hands sit at chest to chin level. Settle this before the gun is built. |
| 2 | 5 sling | Medium | gunner side, cut34, back | README: gunner half sits in a sling | No sling seat is visible in any gunner view. The strap ends at hip and belt height, so the pan appears to be buried in the pelvis (it is visible when the seat is empty). The overlap check may be counting this as soft-seat contact. | Lower the pan, or lengthen the straps, until it sits under the buttocks. Recheck after finding 1. |
| 3 | 1 driver feet | Low | driver side | Realistic driving posture | A pedal bar crosses the toe of a boot, and neither sole clearly rests on a pedal. It may only be overlap in projection. | Check the pedal against the boot mesh and put the right sole on the accelerator face. |
| 4 | 3 column | Low | driver side, passenger side | — | The column's lower end stops in mid-air short of the firewall, and the rim looks fairly flat (about 45° from vertical). | Extend the column into the dash or firewall with the interior. Consider a slightly more upright rim if the knees allow. |
| 5 | 1, 2 seated pose | Low | driver, passenger, rear side | — | Thighs rise about 30° to the knees with a gap above the front of the cushion, so the crew look like they are sitting on low stools. This is most noticeable in the rear. | Tilt the cushions up at the front to support the thighs. Raise the seats only if headroom allows. |
| 6 | 4 wipers | Low | front, hero | Wipers crossed diagonally over mid-glass | Wipers lie along the lower edge. This is more realistic and clears the driver's view, but the front face loses the reference's crossed-wiper accent. | Keep as is (recommended). The user decides. |

## Outside this pass
- none

## Matches well
- Driver: both hands sit on the rim, the elbows are relaxed, the head has clear headroom, and the windscreen opening is wide and unobstructed.
- Passenger and rear left: heads and backs fit the seats, with no visible hard clipping. The rear is tight at the knees but reads as seated.
- Backrests: they take the plate carrier without the torso visibly sinking in.
- Turret: the gunner's head sits at shield-window height and reads well from outside. The forward notch gives a good view, and the windows are clear from inside.
- Ring and shield: about 10% wider relative to the body than on the sheet, which does not hurt the silhouette. No clash with the roof rails or lamps is visible from the top.
- Wheel rim: square to its column.
- Rear wheel-house trim: no exterior holes visible. The gunner cut34 shows a small dark wedge and ledge near the right rear floor; worth a quick check that these are not leftover slivers from the trim.

## Later stages
- Gun, grips and final hand poses; dashboard and seat supports (rear backrests currently stand unsupported).
- Enter, seated and exit clips, and first-person arms.
- Gunner facing sideways or rearward, which has not been checked (known gap in the README). Check his legs against the seats when the turret turns.

## Changes since the previous review
- Fixed: the gunner can see out through the shield glass.
- Still open (deferred): front flare overlap (stage 4), glass tint (stage 7).
- New: findings 1-6.
