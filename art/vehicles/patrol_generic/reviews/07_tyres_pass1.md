# Review: vehicle.patrol_generic 0.3.0, pass 1 of this change

**Verdict: PASS WITH FIXES.** The clear windows and bare rim work, but the airless tyre does not yet read as torn rubber. I judged only these changes and had no matching reference.

## Findings
There are no high findings.

| Severity | Change | Picture | Problem | Fix |
|---|---|---|---|---|
|Medium|Airless tyre|07_textures_tyres, flat|It reads as a smooth, lumpy black ring, like putty. It has no tread, tear or sidewall, and its bumps are fairly even.|Keep patches of tread and a sidewall edge. Cut two or three uneven gaps that show the rim flange, and add a few ragged flaps. Give it the other tyres' dusty colour variation. Keep flaps short, since it turns with the wheel.|
|Low|Clear panes|07_textures_hero, flat|The windscreen reads almost as an empty frame in the still renders.|Add a faint reflection, or dust at the edges, without hiding the occupants.|
|Low|Bare rim|cd_s4.png, 07_textures_flat|The rim is as clean as a wheel that never touched the ground.|Scuff the outer lip to bare metal and add a few scraps of rubber at the bead, if the rim variant can carry its own texture.|

## Matches well
- The driver is clearly visible through the side window and windscreen (cz.jpg). I saw no clipping at this zoom.
- The wound-down front windows read as open, and the thin strip over the sill looks natural.
- The bare rim reads at once. In cd_s4.png the lowered car rests on it convincingly, with no visible gap or sinking.

## Not judged
- I could not see the flat rear tyre clearly in cd_s4.png or cd_s5.png.
- Stills cannot show how the airless tyre looks while turning.
- The car not dropping onto the flat in the still renders is as you described, so I did not count it.

I would fix the airless tyre now and leave the two low findings for the user to decide.
