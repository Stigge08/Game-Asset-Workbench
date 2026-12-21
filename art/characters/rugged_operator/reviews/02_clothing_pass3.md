# Review: rugged_operator — stage 02 clothing — pass 3

Verdict: PASS WITH FIXES
(The collar, chest, sleeve pockets and doc changes match the references. The
thigh pockets on the game mesh look lumpy, and the camo and skin are better
but still lighter and greener or peachier than the sheets.)

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Thigh pockets to side seam | high | left, right (game mesh) | Flat rectangular bellows pocket with a crisp flap, close to the leg | Placement is right, but the pocket reads as a soft, sagging bag with a dark concave dent in its lower half | Flatten the lower face so it matches the high mesh; check normals and decimation |
| 2 | Darker, browner camo | medium | all | Mid-dark coyote and olive, low contrast, green a minor accent | Clearly better; still a step lighter, and sage-green patches dominate the chest and thighs | Cut the green coverage by about a third; lower the light-tan blobs by about 10–15% |
| 3 | Skin tint | medium | front, 3/4 | Weathered tan, slightly ruddy or olive | Darker, but the hands, forearms and feet still read orange-peach next to the cloth | One more step toward a desaturated olive-brown; the hands should be no brighter than the lightest camo blob |
| 4 | Calf pockets to the side | low | left, right | Flat pocket on the outer lower leg | Correct side placement, but boxy; it pushes the ankle silhouette out slightly | Reduce its thickness; recheck when the boots are on |
| 5 | Collar V and stand | low | 3/4 (high) | Clean standing collar | V and stand match; a dark jagged edge shows inside the left collar | Check the inner edge for clipping against the neck, or a back-face |

## Outside this pass
- none

## Matches well
- Collar V and stand; chest puckers gone; sleeve pockets below the deltoid with a flap; thigh pocket position and size; doc §6.

## Later stages
- Waistband sliver (belt); hem height and bare feet (boots).

## Changes since the previous review
- Fixed: collar (2.3), doc (2.5), chest puckers, sleeve pockets.
- Improved, still open: camo (2.1), skin (2.2).
- New: thigh pocket dent (1), collar inner edge (5).

## User decision
Approved 2026-12-21: fix 1 (thigh pocket dent), 2 (camo), 3 (skin), 5 (collar edge). Defer 4 (calf pockets) until the boots are on. The user expects this to be the last pass for stage 02.
