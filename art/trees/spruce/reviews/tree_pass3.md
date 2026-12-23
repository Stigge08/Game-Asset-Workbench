# Review: tree.spruce — tree + browser view — pass 3

**Verdict: PASS WITH FIXES.** The dead stubs, shade and bark are much better, and the LOD1 to LOD2 switch holds. Two high items remain: the needle cards at close range and the LOD2 to impostor switch. There is no spruce reference sheet, so this is judged against real Picea abies and current big-studio foliage. Motion, shimmer and M1 frame rate cannot be judged from stills.

## Pass 2 findings

| Pass 2 item | Status |
|---|---|
| 1. Dead stubs (high) | Mostly resolved. Browner and connected, lacy pale cards gone. Low leftovers. |
| 2. Needle cards (medium) | Partly resolved. Hanging curtains help, but it still reads as flat fronds. |
| 3. Shade and tone (medium) | Resolved. No navy crush, hue is consistent. |
| 4. Bark (medium) | Largely resolved. Scales are larger and clustered. |
| 5. LOD2 (medium) | Resolved at 180 m (`web_switch2`). |
| 6. Top (low) | Mostly resolved. A thin dark trunk line remains high on a and c (`web_variants`). |
| 7. Droop, 8. Variants | Not in this pass. c now differs (clear trunk, gaps); a and b still look alike. |

## Findings

| # | Severity | Image | Finding | Concrete fix |
|---|---|---|---|---|
| 1 | high | `web_close`, `web_under` | The sprays read as fern or cypress leaves. Needles fuse into flat scalloped blades with a regular fishbone, and long edge-on cards stick out as straight spikes, mostly upper right. From below they are pale flat sheets. Spruce shoots are dense, round bottlebrushes. | In `01_atlas.py`, make the side shoots shorter, thicker and irregular, overlapping at different angles, with fine needle tips breaking the outline and less open gap between ribs. On the outer third of each bough, replace the single long card with 2–3 shorter cards rolled about 40–60 degrees to each other. Droop or shorten the tips so no straight blade projects. |
| 2 | high | `web_switch3`, `web_switches` bottom row | At 270 m the tree changes from lacy, ragged and see-through (LOD2) to a solid, smooth, darker spire (impostor). All three variants would visibly pop: side branches vanish, gaps close and c's upper crown fills in. | `env.ts` impostor alpha `smoothstep(.12, .62)` widens coverage. Start at about `smoothstep(.3, .7)` and tune until covered pixel count matches LOD2 within about 5% at 270 m. Extend `match-lods.mjs` to compare coverage as well as colour, per variant. Then recheck tone, and add a dithered crossfade over 15–20 m. |
| 3 | medium | `web_grove`, `web_lods`, `web_lodfar` | At mid distance the clumps turn into smooth, solid, paddle-like leaves. This is clearest on the large left grove tree and on LOD2. The mip-dependent alpha gain (up to 2.0) probably closes the needle gaps. | Cap the gain nearer 1.3–1.5 and preserve coverage per mip (scale alpha so the covered fraction matches mip 0). Give the LOD2 cells pointed, ragged outlines instead of rounded ends. |
| 4 | low | `web_trunk` | Dead branches are smooth rods with one sharp elbow and a pale blunt cut end (right of trunk). Twigs are flat fishbones. Two thick dark sticks at the base read as black bars. | Add 2–3 small bends, taper to a point, vary the roll of the twig cards, and lift the wood value and shorten the lowest two. |
| 5 | low | `web_trunk` | A foliage card lies flat against the upper trunk, and a black vertical slash runs below it. | Keep hanging and comb cards outside the trunk radius plus a margin. Check whether the slash is a card or its shadow. |
| 6 | low | `web_trunk` | Bark relief is still soft, and the base flare ends in sharp faceted points. | Slightly stronger normal and darker crevices. Round the flare with a few more sides at the bottom ring. |
| 7 | low | `web_impostor` | At 90 m the impostor is flatter and darker, without the lit left side. It is never used this near, but it shows the bake is soft. | Try `SHADE` 0.6 in `04_impostor.py` (currently 0.8), then rerun the tone match. |
| 8 | low | `web_switch2`, `web_switch3` | Far shadows break into detached dashes on the ground. | Fade tree shadows out before this range, or use a soft blob. |

## Matches well

- The silhouette, taper, height spread and grove massing read convincingly as spruce forest.
- LOD1 and LOD2 match in width, height and colour at the 180 m switch.
- The impostor's outline and height match the mesh, and its normals do not look wrong or hue-shifted at its real distance.
- Dead stubs now read as dry branches at normal play distance.

## Later

- Scale the switch distances by field of view. A 4x scope at 270 m sees the impostor as if it were about 70 m away.
- The grove shows 338 draw calls. Instance it before measuring on the M1.
- Check alpha-to-coverage shimmer and the eight-view impostor steps with a moving camera.
