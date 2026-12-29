# weapon.launcher_generic, plain shape, pass 1

## Rocket launcher: PASS WITH FIXES
It reads clearly as the reference design; three areas differ visibly.

| # | Severity | View | Finding | Fix |
|---|---|---|---|---|
| 1 | medium | ref, right, housing | The reference has a slim trigger rail with an open, roomy guard. The render has a deep black slab (126 x 64 mm) that reads as a box, and the trigger is crowded against the grip. | Make a thin rail (u 84-108, f about -80 to 100) with a narrower trigger block under it (f -34 to 25, down to u 46) and a small post carrying the guard's front at f 61. Grip and trigger stay put. |
| 2 | medium | ref, right | The leather sleeve is about 12% of overall length, against roughly 20-23% on the reference (estimated from its angled view). It starts much nearer the muzzle, and its tight straps read as corrugation. | Extend it rearward from f 74 to about f 0, with 4 straps about 28 mm apart. Raise `bracket_foot` about 4 mm so it sits on the leather. |
| 3 | medium | right, rear, ref | The shoulder rest is a thin plank tucked under the breech and barely visible from the reference angle. The reference has a thick, contoured pad with a clear profile. `rest_rail` (to f -494, u 104-113) also runs into `breech_seat` and the swinging `breech_ring` (bottom u 101). | End the rail and pad at about f -458. Keep the contact at (-420, 92), deepen the front hook to about u 70 and add a smaller rear lip, so it reads as a saddle. |
| 4 | low | ref, rear | The nozzle is a bit smaller than the reference's: 121 mm across on an 82 mm tube, 116 mm long. | Exit radius 60.5 to 66, end at f -615 (move `backblast` too). Check the latch clearance. |
| 5 | low | front | "Rocket in the tube" shows only as a small steel fuze; the dark warhead vanishes into the black bore. | Lighten the warhead nose or move the yellow band from f 270 to about f 320, following the nose taper. |
| 6 | low | code (`wrap`) | The runtime mesh (`hi=False`) builds buckles on the right side only, so the left side, which the player sees, has none in geometry. | Build both sides. |
| 7 | low | right | The scope barely shows above the tube from the right. The sight line is fixed, so this is acceptable. | Leave. |

Matches well: olive tube, band rhythm, yellow rings, carrying handle, both iron sights, front grip and clamp, firing line, hinge and latch.

Fit: the rocket head (72 mm) clears the 74.4 mm bore and the fins stay inside it. The 1.0 m length is believable for a 1.8 m soldier. By calculation, the breech at 105 degrees clears the tube top.
