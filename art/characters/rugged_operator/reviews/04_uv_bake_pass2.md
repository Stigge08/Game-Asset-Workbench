# Review: Rugged Operator — stage 04 UV layout and bakes — pass 04b (review 2)

Verdict: PASS. The re-unwrap evens out the texel density and the bakes now show on the model. Only low-severity items remain.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Cloth high-copy smoothing (old 2) | Low | Cloth atlas, normal | Soft, broad folds | Ripples softer but visible; saturated pinch marks remain at the shoulder and armpit poles. None of this shows on the baked model. | Smooth more at the poles, or mask normal strength there. Optional. |
| 2 | Cloth repack (old 4) | Low | Cloth atlas | Dense use | Top filled; the right third and bottom right still empty (60 % coverage). | Fill the right side, or accept. |
| 3 | Gear normal bars (old 1) | Low | Gear atlas | Gentle bevels | Bars and rainbow knee-pad islands remain in the atlas; on the model they read as plain bevels. | Accept. |
| 4 | Carrier straps in the close-up group | Low | UV check head | Strap checker like the shirt | About as coarse as neck and shirt, slightly coarser than the face; fine for flat webbing. Strap tops are bare slabs (stage 03 shape). | None. |

No high or medium findings remain.

## Matches well
- Bake effect: the torso close-up shows AO under strap edges and between pouches, and pouch and strap bevels catch light.
- Texel density even across torso, sleeves, collar and back; collar stretch gone; no visible centre-line seam.
- Cloth AO black only under vest, belt and straps (hidden).
- Baked head and turnaround: no seams, blotches or stretching; face clean.

## Later stages
- Camo scale and wear, skin, eye and hair textures (stage 05). Knee-pad mesh coarseness (stage 03, locked).

## Changes since the previous review
- 1 gear normal bars: explained, no visible effect; closed as accepted (low).
- 2 cloth ripples and pinches: partly fixed; remaining marks invisible on the model (low).
- 3 bake benefit: fixed. 4 cloth packing: mostly fixed (low). 5 texel density and straps: fixed.
- 6–8 (hidden-face AO, helmet and glove seams, empty skin cells): with the user.

## Decision (user, 2026-12-21)
Stage 04 locked with the recommendations: dismiss 1 (pole pinches), 3 (gear normal bars), 4 (hidden-face AO) and 5 (helmet, glove and boot seams); accept 2 (cloth right third empty) for now, to be judged with the stage 05 camo; defer 6 (empty body cell) to stage 09 if texture memory is tight. Order changed to follow ASSET_PIPELINE_IMPLEMENTATION.md: stage 05 (textures) is parked until aim and reload are proven (doc step 3); the rig (stage 06) is next.
