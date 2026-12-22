# Review: Rugged Operator, stage 05 textures, pass 05b fixes (review pass 6)

Scope: fixes for the pass 5 findings (hair, stubble, lashes and brows, hairline, shadow bias).

Verdict: PASS WITH FIXES. The lashes are fixed and the hair is better. The stubble is still barely readable, and the brows still read near-black.

## Findings
| # | Change | Severity | Render shows | Suggested fix |
|---|---|---|---|---|
| 1 | Stubble | Medium | Chin, jaw and lip almost clean; a hard vertical brown streak on the cheek and neck | Lower face 15-20% darker than the cheek, cool dark brown-grey, soft 3 cm fade into the cheek |
| 2 | Hair | Medium | Darker and a more irregular hairline, but a broad specular hotspot on top (glossy cap) and no visible grain | Roughness about 0.9; coarser clump-scale grain; a little more hairline noise |
| 3 | Brows | Medium | Thick near-black, glossy stroke, the darkest item on the face | sRGB about (0.20, 0.13, 0.09), alpha about 0.7, taper the outer end |
| 4 | Lashes | Low | Fixed: thin natural lid line | None |
| 5 | Hairline blend | Low | Softer and acceptable; right temple band a little distinct | Optional: widen the blend at the temple |
| 6 | Shadow bias | Low | No acne on the face; faint banding on the neck | Acceptable, leave |

## Outside this pass
- Left cheek and neck: hard vertical brown streaks with stair-stepped edges (in the old render too). Likely UV stretch or a seam; check the UV density and seams there.

## Matches well
- Sun-tanned white man with the helmet on and off; the mottling adds life without reading as dirt.

## Later stages
- Scars, dirt and pores; strand hair mesh. Pass 5 #4 (ear and neck tone) can be dismissed.
