# Review: rugged_operator — stage 03 gear — pass 03b (plate carrier), review 5

Verdict: PASS
(The side pouches now read as seated on the cummerbund in every view, and the
standoff changes are too small to see. Nothing in this pass is high or medium.)

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Plate standoffs (side effect) | low | side, report | Plates close to the body | All standoffs at or above what is needed, so nothing clips; front bottom +10 mm, back bottom +6 mm; not visible | No action, or pull the front bottom in about 5 mm |
| 2 | Pouch tilt about 20° (info) | low | front, back | Pouches near vertical | Soft V under the chest, following the cummerbund flare | Tied to the pending flare decision |

## Matches well
- The side pouches meet the cummerbund along their full height (0–2 mm measured); no shadow gap in 3/4.
- The cummerbund is a straight band in the side views; nothing pokes through.
- The pouches are symmetrical; no new clipping, holes or floating parts.

## Changes since the previous review
- Fixed: the side pouch gap (medium).
- Open, low: tilt and flare V; small bottom standoff.

## Open low items for the user (all of pass 03b)
1. Cummerbund flare toward the armpit, and the pouch tilt it causes (reviews 3 and 5)
2. Upper front plate value / clipping check (review 3)
3. Strap path: bridges air above the upper chest (review 2)
4. Plate standoff at the top edge (review 1)
5. Radio rounding (review 1)
6. Small extra standoff at the plate bottoms (review 5)

## User decision
Decided 2026-12-21: fix 1 (cummerbund flare), 2 (clipping check) and 3 (strap path) without another review; dismiss 4, 5 and 6. Then move on to pass 03c.

## Applied (no re-review, per the user)

1. Cummerbund 16 → 13 cm (top 3 cm lower); top-to-bottom flare limited to 1.2 cm. Side pouch tilt −20° → −5°.
2. Clipping measured against `shirt_low` (ray parity + nearest-surface depth). Front plate edges were 2 mm in at z 1.40 and the strap's neck-side edge 7 mm in at the trapezius. Fixed: denser plate clearance sampling (17 × 13), gap 8 → 10 mm, and the strap clears across its full width. Result: plate 0, cummerbund 0, strap one vertex at 0.4 mm.
3. Shoulder strap: dense surface sampling, rows spaced evenly along it, so it follows the clavicle to the plate top.

Stage 03b locked.
