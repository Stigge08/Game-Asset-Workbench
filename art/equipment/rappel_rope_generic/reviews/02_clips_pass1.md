# Review: rappelling clips (stage 08r, pass 1) and rappel_rope_generic (pass 2)

**Pictures opened:** `v1.jpg`, `h.jpg`, `s1.jpg`; `08r-1_rappel_land_right.png`, `08r-1_rappel_land_three_quarter.png`; TC 21-24 pages `p24.jpg`, `p25.jpg`; rope renders `02_hook`, `02_hookclose`, `02_clip`, `02_coil`, `02_coiltop`, `02_coils`, `02_loose`, `02_side`, `02_sway`, `02_top`, `02_end`, `02_far`. These are all stills, so I could not judge timing smoothness or the slide loop seam. The realism doc has nothing specific on rappelling.

## A) Rappelling clips

**Verdict: PASS WITH FIXES.** The basic position reads well (guide hand up, brake hand behind the hip, legs forward, leaning back), but the landing has a weapon pop and a long stop.

| # | Clip | Severity | View | Reference / wish | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | land | high | both strips, frames 11 to 12 | Weapon drawn by animation | Arms are down in frame 11 and the rifle is in both hands at ready in frame 12, about 0.2 s later, with no draw | Animate the draw from the back, or end the clip empty-handed and let the draw clip follow. If the strip script causes this, confirm it in the browser |
| 2 | land | medium | both strips, frames 4 to 9 | "Quick, no stopping"; recovery 0.3-0.5 s (realism doc 5) | Nearly the same crouch is held for about 1 s | Absorb, then rise at once; shorten the clip to about 1.3-1.5 s |
| 3 | slide, land | medium | v1, h rows 2 and 4, strips | TC 1-14i: looks over the brake hand shoulder at the ground | Head faces forward, or down toward the front; no check over the right shoulder | Turn the head and neck toward the brake shoulder and tilt down in the slide |
| 4 | all | medium | s1, all six | Knuckle guard seated on the glove | A light grey flap across the knuckles is stretched and stands off the hand, very bright in the top-left view | Check the guard's finger weights in the grip pose; keep it rigid on one bone and match the glove's value |
| 5 | hook, slide | medium | s1 top row | Continuous rope | Rope breaks into segments with open slits and notches below the brake hand, and bends in hard corners | Weld the segment joints and add bones or segments at the bend; visible in first person |
| 6 | hook | medium (verify) | h rows 1-2 | Top eye stays fixed on the anchor | The eye hangs apart from the bar stub and moves; in row 2, frames 4-6, the rope runs up past the bar | Pin the top end to the anchor for every frame. This may come from how the strip is drawn; browser stills do not settle it |
| 7 | land | low | three-quarter, frames 5-7 | Clear face, guide arm up | The guide hand follows the body down and the forearm crosses the face | Let the rope slide through the guide hand so it stays above the head |
| 8 | land | low | right, frames 7 to 8 | Readable off-rappel | The front bight and lower rope vanish between two frames with no clear unhooking gesture | Add a short brake-hand strip-off before the draw |
| 9 | slide | low | h rows 2 and 4, last frames | Guide arm high, nearly straight | In the strip the elbow is bent and the hand is about helmet height (higher and straighter in v1) | Raise the guide hand about 15 cm |
| 10 | hook | low | h row 1, frames 1-6 | Visible hooking on | The left arm is already up at frame 0 and the clip-in movement at the waist is very small | Check the blend from idle; make the right-hand snap-in bigger |

**Launcher and rifle on the back:** I saw no clear cut through the rope or arms. The rifle barrel and launcher muzzle sit very close to the brake hand (s1 top row, land frames 4-7), so check this from behind in motion.

**Matches well:** L-shape with feet a little below the hips (right for a loaded man, TC 1-14h), back lean, brake hand low behind the hip, finger wrap on the rope, and a silhouette from the ground that reads clearly as rappelling.
