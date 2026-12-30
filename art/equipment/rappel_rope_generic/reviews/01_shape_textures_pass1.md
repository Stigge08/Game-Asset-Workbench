# Review: rappel_rope_generic — stage 02 — pass 1

Verdict: PASS WITH FIXES. **It does not pass yet**: the rope, hook and weighted end read well, but there are medium defects in the coil, its level 1 and the top eye.

There are no rope or rappel reference sheets (name search of `Image Reference Library` found none), so realism is judged against general knowledge of real gear. The renders were being redone, so this covers the versions I opened.

## Findings
| # | Change | Severity | View | Expected | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Coil | medium | coil, coiltop, coils | Same weighted end as the hanging rope | Plain camo sleeve with no web bands or straps | Reuse the `end` mesh, bands included, in coil levels 0 and 1 |
| 2 | Coil | medium | coil, coiltop | Rope visibly running into the sleeve; top eye somewhere on the bundle | Sleeve looks like a separate object laid on top; no eye visible | Add a short curved lead from the top turn into the sleeve neck; tuck the eye and serving under one binding |
| 3 | Coil level 1 | medium | coils, middle | Clean turns, bindings tight | Turns break into shards and slits with loose points on the right; the right binding loops clear of the coil with a gap | Use a single fat torus or 2-3 non-intersecting tubes; snap the bindings to this level's outline (check the left binding on level 0 too) |
| 4 | Top eye | medium | top | Thimble lines the inside of the eye crown, between rope and link | Thimble sits low in the opening, its two legs hanging free with gaps to the rope | Move and reshape the teardrop so the groove follows the rope's inner curve and the link bears on it |
| 5 | Serving | medium | top, side | Rope legs enter the serving cleanly | Eye strands poke through the serving's top and face, leaving a jagged notch | Pull the legs inside the serving radius before its top edge, or widen and raise the top by about 1 cm |
| 6 | Sling at hook | low | hook, hookclose | Webbing clear of the rope | Sewn end runs along or into the rope edge | Check the clearance; offset the sling end 5 mm outward |
| 7 | Sling slack | low | loose | Soft flat webbing | Even, faceted bow that reads like bent wire | Add a slight twist, an uneven belly and a few more segments |
| 8 | Coil outline | low | coil, coiltop | Round coil, seen close when kicked out | Clear polygon corners | Raise level 0 from 24 to 32 steps |
| 9 | Coil level 2 | low | coils, right | Similar pattern to nearer levels | Large streaked chevrons, stretched marker yarn | Correct the UV repeat around and along the torus |
| 10 | Hook far level | low | far | Still a closed link | Thin angular ribbon | Acceptable at distance; make it 5-6 steps if it shows when switching |
| 11 | Belt tab | low | clip | Clean sewn tab | Small stray sliver at the lower right corner | Weld or square that corner |

## Outside this pass
- None. The helicopter bar and eye are stand-ins and were not judged.

## Matches well
- Rope is dark and reads at about 4 cm; the plait and tan marker helix are even, with no visible stretch or piece seams.
- Snap link through the eye, with a readable screw sleeve.
- The hook goes round the rope convincingly, and the sling's sewn ends and weave direction are right.
- Weighted end has a clear, heavy silhouette with sensible web bands.
- The hanging rope with sway is smooth and reads well at distance.

## Later stages
- Check the hook, sling length and belt tab on the characters once the clips exist, including in first person. The tab looks loose until it is seated on a belt.

## After the review

Findings 2, 5, 7, 8 and 11 were fixed, 1, 3, 4, 6 and 9 partly: pass 2 lists what is left, all low. Finding 10 is left as it is: the reviewer accepts it at that distance.
