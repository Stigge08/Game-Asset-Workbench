# Review: rugged_operator — stage 08 animation — pass 08b

Reviewer: reference-reviewer agent (Sonnet). Renders: `renders/08b_*.png`. Checks: `renders/08_anim_report.json`.

Verdict: PASS. The hand and vest clipping is gone in every view, and the walk, run and idle changes show. Two low polish items remain.

| id | severity | area | finding | suggested fix |
|---|---|---|---|---|
| A | low | Idle, front | At game scale the weight shift and hip drop are still subtle. Frames 30 and 90 differ from 0 and 60 mainly in head turn and tilt and a slight arm drift. The pelvis tilt is hard to see under the belt and vest. | Optional. Raise the hip drop to about 4.5 deg, or accept it. Idle is meant to be subtle. |
| B | low | Run, front | The arms hang wide with open, splayed hands. The elbows flare slightly in frames 5 and 16, a mild "chicken wing". Nothing clips. | Optional. Pull the hanging arm in 3-4 deg and close the finger curl a little, without reducing the clearance from the vest. |
| C | low | Idle, hands | The hands hang clear of the pouches and thighs, a bit wide and open, close to an A-pose. Better than the 08a claw. | None required. |

New problems: none found. The reviewer checked these places:
- The walk and run side views show no hand inside a pouch or the vest.
- In the run front view no knee crosses the midline.
- The head stays level under the 7 deg walk lean.
- Foot contact and the stance legs look unchanged and clean.

## Previous findings (pass 1)
1. High, hands in the vest: fixed. The 0-vertex check agrees with the renders.
2. Medium, idle too still: fixed. It is readable but subtle (see A).
3. Medium, idle hands clipping the pouches: fixed.
4. Medium, run foot track: fixed.
5. Medium, walk load lean: fixed.
6. Low, walk arm swing: fixed.

## Applied after this review (easy lows, no re-review)
- **A:** idle hip drop raised from 3.5 to 4.5 deg.
- **B:** run arms brought in 3 deg (14 -> 17 deg down from the A-pose), run fist curl raised from 1.6 to 2.0.
- **C:** left for the user. Recommendation: accept it, since a wider hang keeps the hands off the pouches.
- Checks rerun after these changes: no limit violations; 0 glove vertices inside gear in all clips; stance slide 0.25 / 0.03 mm per frame; idle knee peak 21.8 deg.

## Decision (user)
Approved with the recommendations: pass 1 low 7 (toe bend at push-off) dismissed; low C (idle hands hang a bit wide) accepted, to retune with the weapon-carry idles. **Stage 08 locked.**
