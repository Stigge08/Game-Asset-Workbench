# Review: rugged_operator, stage 08e_locomotion (clip batch 1), pass 2

Verdict: PASS WITH FIXES. The pass 1 high is largely resolved and the backward track and ready_light are fixed, but the wide strafe frames still have problems.

Frame numbers count left to right on each contact sheet. No written change list survived for this pass; the changes were reconstructed from the stage script and the pass 1 findings.

## Findings

| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | run_strafe lead leg | Medium | run_strafe_l front f8; run_strafe_r front f6; layer run_strafe_r+ready_medium front f3–4 | Sideways step: wide but compact base, both knees clearly bent | The trailing foot no longer flings out. The **lead** leg now reaches far out diagonally, only slightly bent, with the boot cut off by the tile edge. It still reads as a lunge or scissor-jump. | Limit how far the lead foot reaches in flight and keep more knee flexion until touchdown. Re-render with wider tiles to confirm the width. |
| 2 | Crotch in the wide stance (both strafes) | Medium | walk_strafe_l front f1–2; walk_strafe_r front f4–6; layer walk_strafe_r+ready_light front f3; run_strafe front f4–6 | Trousers stretch smoothly between the thighs | A rounded lump bulges at the crotch as the legs abduct (most obvious in the ready_light layer). In run_strafe it becomes a pointed, webbed fold under the belt. | Check thigh, twist and pelvis weights on the inner thigh at maximum abduction. Smooth the crotch, or reduce the abduction. |
| 3 | walk_strafe foot slide | Medium (from the report, not visible in stills) | `08e_locomotion_report.json` | A planted foot stays fixed to the ground | `planted_slide_mm_per_frame_ground` is 29.23 for both walk_strafe clips. Ground travel is about 31 mm per frame, so at that sample the planted foot hardly moves with the ground. Other clips read 0.01–6 mm. | Check frame 9 (and the loop seam, f18) in the workbench. Fix the stance timing, or the metric if it is sampling a lift-off frame. |
| 4 | Layered waist | Low | layered three-quarter views, especially run_strafe_r+ready_medium; walk_strafe_l+aim_medium front | Shirt compresses lightly above the belt | Dark, crumpled patches between carrier and belt. In the aim front view the torso sits slightly off-centre over the hips. | Spread the counter-rotation over spine_01 to spine_03, or check the waist weights. |
| 5 | Layered head | Low | walk_strafe_l+aim_medium, walk_back+aim_medium, run_strafe_r+ready_medium | Head level over the shoulders | Chin tucked and head canted into the rifle. This appears to come from the weapon clips. | Leave for the weapon or head work, or raise the head about 8°. |
| 6 | walk_strafe stance | Low | walk_strafe front, wide frames | Lowered pelvis, deep knee bend | Much better, but still upright with a mild A-shape. | Optionally drop the pelvis another 2–3 cm. |
| 7 | Framing | Low | sprint_left f1, f4, f8; run_back_left f1; strafe sheets; layered aim | Whole figure visible | Hands, boots and muzzles are still cut off at tile edges. | Widen the tiles (render only). |
| 8 | ready_light arms | Low | ready_light front | Relaxed shoulders, arms clear of the carrier | Upper arms squeeze in against the carrier, so the shoulders look hunched. | Move the elbows out 2–3 cm. |

## Outside this pass

- None.

## Matches well

- walk_back and run_back: the feet keep a clear gap in the front views. Boot overlap in three-quarter view looks like perspective.
- walk_strafe: toes point nearly forward, knees are soft, and the feet do not cross.
- Layered previews: the sunken shoulder and steep muzzle drop from pass 1 are gone, and the weapon direction holds steady across frames.
- run_strafe three-quarter views: a good athletic crouch, with no straight or locked knees.
- ready_light: elbows visibly bent, muzzle down about 40°, head level, full body framed.
- Sprint reads as before, with no knee or boot collision in the front view.

## Later stages

- Head and face.
- Launcher animation and first-person clips.

## Changes since the previous review

| Pass 1 finding | Status |
|---|---|
| 1. run_strafe flight splay (High) | Largely fixed for the trailing leg. The lead-leg reach remains (new finding 1, Medium). |
| 2. walk_strafe A-stance (Medium) | Fixed to Low (finding 6). The crotch bulge and reported slide are listed separately (findings 2 and 3). |
| 3. Layered spine twist (Medium) | Fixed. Minor waist creasing remains (finding 4). |
| 4. walk_back feet crossing (Medium) | Fixed. |
| 5. Aim head pitch (Low) | Still open (finding 5). |
| 6. ready_light elbows and framing (Low) | Fixed. A minor elbow and carrier squeeze is noted (finding 8). |
| 7. Sprint sheet framing (Low) | Still open (finding 7). |
