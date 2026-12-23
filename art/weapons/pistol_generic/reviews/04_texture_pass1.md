# Review: weapon.pistol_generic, stage 04 texture, pass 1

Verdict: PASS WITH FIXES. Reads clearly as the reference and matches the carbine's finish.

| # | Severity | View | Finding | Action after the pass |
|---|---|---|---|---|
| 1 | high | eye | Sawtooth hatching where the rear sight meets the slide | Cause: the lower edge of the sight base ended exactly at the slide top. The base sits 1.5 mm deeper; the bake also starts closer (1.2 mm) |
| 2 | high | muzzle_view | Dark half-disc on the slide's front face | Cause: the unwrap folded the slide over itself, so the bottom of the barrel hole shared texels with the front. Stage 02 now lays such a part out along the main axes and stops if any texels are used twice |
| 3 | medium | slide, slide_left, left34 | Stair-stepped lettering | Print is baked at 4096 and laid over the finish with soft edges; thinner strokes; serial number 2.4 mm (was 2.1) |
| 4 | medium | right, left, ref | Near-white outlines round serrations and long grooves | Half the wear there |
| 5 | medium | top, slide_left, left34 | Long edges and trigger guard almost unworn | Wear reaches 1.3 mm (was 0.9) |
| 6 | medium | top, slide, slide_left | Soft tan and grey clouds | Mottling 17 and 5 mm (was 36 and 9), darker patina, less of it |
| 7 | medium | top, slide, right | Barrel hood too light and cloudy | Own material, darker and even |
| 8 | low | grip, ref | Grip pattern looks quilted | More wear on the crests, darker valleys |
| 9 | low | eye | Brownish front sight | Own material without patina |
| 10 | low | side views | Print too white | Darker, rubbed thin |
| 11 | low | grip | Facets on guard and trigger | More segments |
