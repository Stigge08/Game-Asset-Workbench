# Review: Rugged Operator, stage 04 (UV layout and bakes), pass 1 (04a)

Verdict: PASS WITH FIXES. The baked character reads cleanly at game distance with no visible blotches or seams. The atlas images show saturated normal-map faults, uneven checker scale on a few prominent parts, and a large unused area in the cloth atlas.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Gear normal bake | Medium | Gear atlas, normal | Flat or gently bevelled normals on pouches, straps and pads | Flat olive/yellow bars and small blocks on several thin parts; rainbow-saturated teardrop islands (knee pads). | Identify those meshes; increase cage/ray or match the high copy; re-bake. |
| 2 | Cloth normal bake | Medium | Cloth atlas, normal | Folds soft and broad | High-frequency ripples on the sleeves; pinch artifacts at the chest centre and shoulder/armpit poles; a saturated strip on the right edge (cuff or hem). | Smooth the high-copy noise; fix pinched faces; check the strip. |
| 3 | Bake benefit | Medium | Baked turnaround vs 03d | Folds, bevels and contact shadows at vest, pouches and belt | Almost identical to 03d. | Confirm the maps are applied; show them more clearly. |
| 4 | Cloth packing | Medium | Cloth atlas | Dense use of the 4K | Top 30 % empty; 55 % coverage. | Repack to fill the height. |
| 5 | Texel density | Medium | UV check | Even checker size across the shirt | Sleeves and collar V coarser than torso and thighs; collar triangle stretched; vest shoulder straps about 2× coarser than the shirt. | Rebalance sleeve and collar islands; raise the straps into the close-up group. |
| 6 | Gear AO | Low | Gear atlas, AO | Contact shadow only where parts touch | Many islands fully black (probably hidden inner faces). | Exclude or lighten hidden faces; check dilation. |
| 7 | Helmet and glove UVs | Low | UV check, head | A clean helmet shell with seams hidden | Sawtooth island boundaries on the helmet top and front; jagged cells on gloves and boots. No seam visible in the baked render. | Straighten the helmet seam; re-unwrap boots and gloves. |
| 8 | Skin cells | Low | Skin atlas | Use of the body cell | Body cell nearly empty (by design). | Accept, or crop the cells. |

## Outside this pass
- None.

## Matches well
- Face checker even and undistorted; baked head shows no seams.
- No black spots, blotches or seams at game distance.
- Gear islands well packed, no overlap; close-up parts finer than the rest of the gear.
- Shirt and trouser seams on body-derived lines, hidden by vest and belt.

## Later stages
- Camo scale and wear tuned after the density fixes (stage 05). Hair, eye and skin textures.

## Fixes (pass 2)
- 1: checked with close-up renders. Thin flaps and buckles (6 mm) lie entirely inside their 2–6 mm high-poly bevel, so the bake correctly encodes steep slopes; judged on the model, not the atlas.
- 2: cloth high copies get a light smoothing before the bake (keeps broad folds, removes sim noise and pole pinches).
- 3: close-up torso renders with and without the bakes added.
- 4 and 5: shirt and trousers re-unwrapped (seams kept, plus a centre-line split) at one density; carrier shoulder straps join the close-up group.
- Lows 6–8 left for the user.
