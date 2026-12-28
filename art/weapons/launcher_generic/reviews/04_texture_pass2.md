# Both launchers, textures, pass 2

Covers weapon.launcher_generic ("rocket") and weapon.grenadier_generic ("grenade").

## Textures

Verdict: PASS WITH FIXES (nearly all of pass 1 is solved; one patch on the grenade launcher stock needs fixing).

| # | Severity | View | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | medium | grenadier 04_texture_stock, right, ref, 05_export_ref | A hard-edged dark parallelogram sits on the stock neck, with a faint long diagonal line running through it. It looks like a bake fault, not wear (in 04_stock at about x 950-1130, y 445-525). | Check for overlapping UVs, leftover geometry or ray misses there, then rebake. |
| 2 | low | launcher housing, scope, ref, export | The small SAFE/FIRE lettering is still broken on the weapon renders. | Make it larger or give it more texel density. |
| 3 | low | launcher rear, housing | The stepped highlight on the latch lever and the sawtooth at the grip top remain (T7). | Bevel or smooth, or add bake padding. |
| 4 | low | launcher housing, ref | Straps have no dark edge or stitch line; the band edge wear is still weaker than on the sheet (T5, T8). | Paint an edge line and brighten the band edges. |
| 5 | low | grenadier stock | There are small dark gaps on the top edge of the triangular panel. | Close them in the normal bake. |

- **Solved:** T1 (large lettering complete and readable), T2 (heat shield slots dark), T3 (clean yellow rings), T4 (nozzle acceptably clean and taupe), T6 (stock neutral, scratch gone, panel moved; see finding 1 for the new patch).
- **Mostly solved:** T5 (leather now has grain).
- **Not solved:** T7, T8 (both low).
