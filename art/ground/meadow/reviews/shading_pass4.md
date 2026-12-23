# Review: ground.meadow, viewer shading, passes 4 and 5

**Verdict: PASS WITH FIXES.** The world-space variation shows lush and dry patches without repeats, waves or seams. The tile is unchanged.

| # | Severity | Image | Finding | Outcome |
|---|---|---|---|---|
| 1 | medium | `web_switch3_backlit` | Toward the sun the meadow turns pale grey-tan with a broad sheen | Fixed in pass 6: direct specular times 0.3, also in the contract |
| 2 | low | `web_ground` | Turf very even from 3 to 15 m | 2 m and 4 m variation raised 1.3 times |
