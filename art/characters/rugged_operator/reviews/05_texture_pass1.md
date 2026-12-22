# Review: rugged_operator, 05_texture, pass 1

Verdict: PASS WITH FIXES. The camo has a believable multi-tone palette and no obvious tiling, but the pattern is too large, soft and light. The wear and dirt layers are almost invisible at game distance, so the character looks clean and flat next to the reference.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Camo scale and contrast | High | All four views | Fine, busy, hard-edged pattern with many small shapes. Mid-to-dark brown and olive dominate, with tan as an accent. | The patches are large, soft-edged blobs, about 3× the reference scale. The overall value is light yellow-tan and washed out. The brush lines and specks barely read. | Halve the noise scale. Sharpen the thresholds. Darken the base towards mid-brown and olive, with tan and sand as minority tones. Boost the brush-line contrast. |
| 2 | Dirt and edge wear on fabric | High | Front, back, detail | Strong dirt in the seams, at the knees, thighs and cuffs, and across the chest. | The cloth is nearly clean. Cavity dirt is faint and edge fade is unnoticeable. | Raise the AO dirt 2 to 3×. Add grime at the knees, seat, elbows and hems. |
| 3 | Mud rising from the boots | High | Front, side, detail | Dark brown boots, heavily caked, with splashes up the lower leg. | The boot mud is a muted grey-brown and flat. There is essentially none above the ankle. The boots are lighter than the trousers. | Darken the boot base. Make the mud darker and wetter, with a clear upper edge. Add splatter up the shin. |
| 4 | Gear separation | Medium | Front, back | The carrier and pouches are coyote/tan, darker than the uniform. Hardware is black. | The carrier, pouches and belt are camo at the same value as the shirt, so the gear merges into the torso. The hard plastic and straps are a flat mid-grey. | Use a darker coyote/olive solid with a subtle camo overlay on the gear. Darken the straps and buckles towards black, with scuffs. |
| 5 | Skin: grime, stubble, eyes | Medium | Detail head, forearms | Heavy stubble, grime, and dirty gloves. | The stubble is a fine speckle on the cheeks, weak on the chin and jaw. The face is clean. The eyes work. The forearm grime and the gloves are not visible. | Make the stubble darker and denser on the chin and upper lip. Add face and forearm smudges. Dirty the glove palms and knuckles. |
| 6 | Pattern seams and cuffs | Medium | Detail legs, torso | Clean cuff hems. | Dark jagged shapes at the trouser cuffs; the sleeve-cuff pattern is stretched. | Fade the mud with a noise falloff; check the cuff seam. |
| 7 | Roughness/ORM variation | Low | All | Matte cloth; worn, scratched plastic. | Slight satin sheen on the cloth. The hard items are flat grey. | Cloth roughness ≥ 0.85; scuffs and polish on the hard items' edges. |

## Matches well
- The palette family is right and the pattern is generic (not MultiCam).
- The camo is consistent across the shirt, pants, carrier and helmet, with no tiling.
- The eyes are rebuilt and readable. The boots read as boots, with some mud at the soles. The knee pads read as separate parts. There is no stretching in the back view.
