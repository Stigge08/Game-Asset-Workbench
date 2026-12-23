# Review: tree.spruce 0.2.0, passes 6 and 7

**Verdict: PASS.** No high or medium finding remains.

Pass 6 did not fix the impostor colour: measured on solid pixels it had about half the blue it needed. Pass 7 changed the balance of sun and sky light, the needle tone and the steepness of leaf edges.

| # | Severity | Image | What is left | Recommendation |
|---|---|---|---|---|
| 1 | low | `web_close` | Needles merge into flat serrated leaves up close | Fix before release |
| 2 | low | `web_trunk` | Black patch, flat sticks and straight dead twigs on the trunk | Fix before release |
| 3 | low | `web_trunk` | Soft bark relief, faceted base flare | Fix together with 2 |
| 4 | low | `web_close`, `web_under` | A few bare boughs; some cards smear edge-on | Defer |
| 5 | low | `web_variants`, `web_grove` | Trunk line in the upper crown | Defer |
| 6 | low | `web_switch2` | LOD2 slightly dense in the upper crown | Defer: the fade hides it |
| 7 | low | `web_switch3` | Impostor of c slightly paler and more even than LOD2 | Defer: the fade hides it |

Not judged from stills: shimmer, wind, fade and impostor view steps. Check them with a moving camera.
