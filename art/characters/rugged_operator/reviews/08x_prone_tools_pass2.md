# 08x_prone_tools, pass 2

Verdict: pass with fixes. The two high findings of pass 1 are settled.

| # | Severity | Finding | What was done |
|---|---|---|---|
| 1 | medium, to be confirmed | Breach pack: the free hand passes in front of the face at the hand-over | It lets go outwards and lower now; seen from the side it is clear of the face on every key |
| 2 | low | Binoculars: seen from the side the fingers reach the brim of the helmet | left until there is a model of the binoculars |
| 3 | low | Raising the binoculars: the free hand is still rather open | left |
| 4 | low | Mending is a small movement | left: a slow weld along a seam |
| 5 | low | The gun swings high on one wrist | left |

After the review, only the timing of `draw_prone_*` and `stow_prone_*` changed: a short shift of weight before the left arm leaves the ground, and 0.33 s more for the way back and forth. The poses are the same.
