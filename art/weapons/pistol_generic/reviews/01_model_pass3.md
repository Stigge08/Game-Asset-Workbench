# Review: weapon.pistol_generic, stage 01 shape, pass 3

Reviewer's verdict: PASS WITH FIXES. Hammer grooves (14), frame side panel (12) and checker rim (B) solved. No new problems, no high.

| Ref | Severity | View | Finding | Result |
|---|---|---|---|---|
| A | medium (faint) | slide, slide_left, left | Fine speckle inside the long grooves. The reviewer noted it could be render noise | No change to the shape. The same view rendered in Cycles (`ENGINE=CYCLES VIEWS=slide`) is clean, so it is shadow noise of the Eevee preview |

The same Cycles render also clears finding 11 (speckle on the extractor's top edge, shading at the port).

Checked by the author, not by a further reviewer pass.

Open: finding 6, low, trigger about 1.5 mm back in the guard. Decide when the pistol is checked in the hand.
