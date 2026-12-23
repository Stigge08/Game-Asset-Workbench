# Review: weapon.rifle_generic, stage 04 texture, pass 2

Verdict: PASS. No high or medium finding remains. Pass 1 findings 1, 2, 3, 4, 6, 7, 8, 9 and 13 are solved.

| # | Severity | View | Finding | Status |
|---|---|---|---|---|
| 5 | low | receiver_left, right | Pale rims on the buffer tube holes outweigh the dark centre | Fixed after the pass: less wear there, black hole centres. Checked in new renders, not reviewed again |
| 12 | low | ref, left, right | Magazine cleaner than the reference | Fixed after the pass: darker grime and more tone variation. Checked in new renders, not reviewed again |
| 4 | low | receiver, receiver_left | Two scratches cross in an X beside AUTO; isolated dashes mid-panel | Fixed after the pass: new scratch layout, fainter. Checked in new renders, not reviewed again |
| 3 | low | receiver, receiver_left, left, top | Brown patches are soft and slightly cloudy on flat panels | Open. Recommendation: leave, it matches the reference's own soft mottling |
| 2 | low | muzzle, ref | Nearly every handguard edge has a light outline | Open. Recommendation: leave, it keeps the ribs readable in third person |
| 10 | low | muzzle, front | Muzzle slots look flat very close up | Open. Recommendation: leave, nobody sees them at that distance in play |
| 11 | not counted | muzzle | Darker rectangle on the magazine well | The handguard's shadow in the render |

## Fit on the character (0.8.0, measured in Blender and viewed in the workbench)

- In hand (`ready_medium`, `aim_medium`): grip, supporting hand, stock on the shoulder and eye behind the scope line up; the light is clear of the hand. Viewed at one frame of each clip.
- Stowed: 24 mm clear of the launcher. The scope and slip ring press up to 13 mm into the soft first-aid pouch on the back (the blockout: 5 mm), on the side facing the body. Moving `socket_back` outward would fix it, with the draw and stow clips, in the next character update.
