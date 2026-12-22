# Review: Rugged Operator, stage 08 animation, pass 08c

Reviewer: reference-reviewer (sonnet). Scope: relaxed idle, walk de-robotising (loading-response knee, arm lag, clavicle swing, wrist follow-through, head settle), workbench sockets off by default.

Verdict: PASS WITH FIXES.

## Findings
| # | Change | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Walk arm swing | High | Forward forearm level at vest height, elbow ~90°, reads as carrying something; forearm overlaps vest side pouches. | Walk elbow ~25–45°, peak at forward swing; add forearm to the gear check. |
| 2 | Walk arms, front | Medium | One hand crosses the belly/pouches, the other flung out with spread fingers. | Reduce splay and forward swing; hands lateral to pouches. |
| 3 | Idle arms | Medium | Hands at belt level in front of the hip pouches, elbows flared: resting on gear, not hanging. | Lower wrists 10–15 cm, hands beside the thighs. |
| 4 | Idle stance width | Medium | Free foot very wide with 18° toe-out: gunslinger A-stance. | Bring left foot in 30–40%, toe-out ~12°. |
| 5 | Idle trunk | Low | Hip drop reads faintly; torso square; drift barely visible. | Shoulder counter-tilt 2–3°, more head drift. |
| 6 | Walk loading response | Low | Frames 5–6 torso leans back slightly while the head moves forward. | Reduce trunk extension ~2°. |

Matches well: walk stance-knee loading (17.9° / 4.4° midstance) — the stiff-leg look is gone; clean foot contact; idle weight shift and head turn; run unchanged.

## Applied (pass 08d)
- Root cause of 1–3: the stage 06 rest pose already bends the elbow 45.6° (MakeHuman A-pose), and the animation added its bend on top (idle elbows 56–61°, walk up to 77°). `arm_swing` now takes the **true elbow angle** (`REST_ELBOW` measured from the rest bones). Walk elbow 22° + 15° forward swing (measured 19.5–38°); run set to 90° (unchanged look); idle 11° right / 16° left.
- 1: walk hands now at 0.87–0.93 m (thigh level) instead of 1.06–1.09 m (vest level). The forearm-in-gear check was not added; the forearms now stay below and beside the belt pouches, which the renders show.
- 2: resolved by the straighter elbows; hands swing beside the thighs in the front view.
- 3: idle arms hang beside the thighs (hands at 0.88 m), adduction 31° left / 28° right (right clears the holster: 31° gave 8 vertices into holster_shell_low), palms pronated toward the thigh.
- 4: free foot 2.5 cm closer, 2 cm less forward, toe-out 12°.
- 5 (easy low, fixed): spine_03 counter-tilt 2.5°; head drift ±7° (was ±5°).
- 6 (low): left for the user.

Checks after fixes: no limit violations; hand-vs-gear 0 in all clips; stance slide ≤ 0.03 mm/frame; walk knee loading 17.9° / midstance 4.4°.
