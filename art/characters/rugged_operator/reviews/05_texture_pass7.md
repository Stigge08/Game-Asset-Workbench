# Review: Rugged Operator, stage 05 textures, pass 05b (review pass 7)

Scope: helmet-free skin AO (cheek and neck streak), new skin target, skin roughness 0.58, stubble that wraps back to the ears, hair roughness and clumps, brow colour.

Verdict: PASS WITH FIXES. The AO streak is gone and the skin and brow values are fixed. The stubble still doesn't read, and the skin looks glossy and too clean.

## Findings
| # | Change | Severity | Render shows | Suggested fix |
|---|---|---|---|---|
| 1 | Stubble | Medium | Lower face smooth and clean-shaven; no beard shading on cheek, jaw or chin | Check the mask reaches the shipped map; about col*0.5 + stubble*0.5 at full weight on the jaw, chin and upper lip; +0.1 roughness under it |
| 2 | Skin roughness 0.58 | Medium | Wide soft specular blobs on the forehead, nose bridge and cheeks; waxy | Face roughness about 0.70 with low-frequency variation |
| 3 | Skin target | Low | Even, clean, pinkish face; matches the forearms | Later weathering pass: mild grime, redness at nose and cheeks |
| 4 | Hair | Low | Good colour, matte; clump grain too faint, reads as a smooth cap | Raise the clump contrast about 30% if the budget allows, else leave |
| 5 | Brows | Low | Brown, sit well; slightly thin and clean-edged | Optional: soften the lower edge |

## Matches well
- The cheek and neck AO streak is fully gone; the neck, jaw and ear shading is clean.
- Head tone matches the forearms. No leftover helmet shadow with the helmet on.

## Later stages
- Face dirt, scars and grime; hair volume and strands; posterised camo edges at close range.
