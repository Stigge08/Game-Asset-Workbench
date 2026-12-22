# Review: rugged_operator, 05_texture, pass 2

Verdict: PASS WITH FIXES. All three pass 1 high findings are fixed or mostly fixed. The shipped value, pattern scale and gear separation now sit close to the reference. Two medium items remain: the boot mud lacks a readable edge and caking, and the camo's cream specks are too high-contrast.

Judged mainly from the workbench screenshots (shipped package 0.5.0); the Blender renders were used for pattern and placement.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Boot mud | Medium | Workbench front, side, back; Blender detail | Dark brown boots, heavily caked, a ragged top edge, chunky splatter up the shin. | An even brown that reads as smooth suede. The mud is soft darkening with no ragged edge and no caked look. The shin splatter is faint. | More contrast between near-black wet mud and a lighter dry crust; a hard upper edge; 2 to 3 big splotches; roughness variation for relief. |
| 2 | Camo pattern | Medium | Workbench | Soft interlocking shapes with small light accents. | Scale and palette match, but the cream specks are the brightest values on the character and read as polka dots at game distance. | Lower the speck value by 25 to 30%, cut coverage by a third, make them larger and softer. |
| 3 | Fabric dirt | Low | Workbench | Obvious grime at the knees, thighs, seat and cuffs. | Better than pass 1; the seat and thigh grime barely separates from the dark patches. | Add a lower-frequency brown grime gradient on the seat, thighs and elbows. |
| 4 | Skin and gloves | Low | Workbench front, Blender head | Dark stubble, a dirty face, grimy gloves. | A believable weathered tan; stubble visible; gloves read as gloves; face smudges nearly invisible. | Optional: stronger smudges and jaw shadow, lighter knuckle wear. |
| 5 | Cuffs and roughness | Low | Workbench | Clean hems, matte cloth, scuffed plastic. | Cuffs clean, cloth matte, only faint scuffs on the black gear. | Optional: stronger edge scuffs on buckles and holster. |

## Matches well
- Value and saturation are close to the reference. Brown and olive dominate; sand is a minority.
- The pattern scale is right, with sharp patch edges and no tiling.
- The coyote carrier and pouches separate from the uniform; the black straps, holster and buckles contrast as in the reference.
- The skin reads clearly with stubble. The cuffs are clean, with no stretching.

## Changes since the previous review
- Pass 1 #1, #4, #5, #6 and #7: fixed. #2: mostly fixed (low #3). #3: partly fixed (medium #1).
- New: cream specks (medium #2).

## Follow-up (pass 3)
- #1 and #2 fixed and sent back for review. Quick lows #3 and #5 fixed in the same pass.
