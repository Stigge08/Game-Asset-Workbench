# Review: rugged_operator — 08r_rappel (stop, hang, aim, let go, shot) — pass 2

Verdict: PASS WITH FIXES. The poses read well as rappelling and the aim is usable, but the lock-off does not read, the hang is nearly frozen, and let_go and shot need more physical weight. I found nothing high.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | stop / hang / aim lock-off | medium | p1 frames 21–51, p3 row 1, v3 | TC 21-24 1-17 describes a lock-in that holds the man in place. The wrap figure is not among the pages I opened. | Both hands come off the gun-side job in aim, but no wraps show at the hook. The rope runs past a carabiner or thin strap and hangs straight below, so nothing visibly holds him. | Add two or three rope turns at the hook, shown from the "locked" marker, and have the brake hand visibly throw them in stop. |
| 2 | rappel_hang | medium | p3 row 1 (left view) | Heavy, living weight on a rope | All 11 samples look the same. There is no readable sway, twist, leg drift or breathing. | Add a slow pendulum and yaw twist of a few degrees, with legs and head lagging. |
| 3 | rappel_let_go | medium | p2 rows 1–2, frames 26–48 | A clean release, clear of the rope | He pitches forward, toward the rope, and the rope line crosses his chest and arms in the prone frames. Falling may carry him past the rope end, but the first part of the tip will likely still cut it. | Push off backwards with the hands or move the hips back about 0.4 m before the pitch. Check in the browser with the root falling. |
| 4 | rappel_shot | medium | p2 rows 3–4 | A hit body goes slack and uneven | He tips to flat on his back and then holds one stiff pose (about frames 15–26): both hands raised and open, legs bent and level. The hand-off to the ragdoll may hide it. | Let the arms and head drop, make the sides unequal and keep some motion to the last frame. Or hand over to the ragdoll at about 0.4 s. |
| 5 | rappel_aim | low | v3 panels 1, 2, 4 | Head up behind the optic | The helmet is pitched well down, so he seems to look under or past the sight at the ground. | If the standing aim holds the head higher, lift the neck in this blend. |
| 6 | rappel_aim / reload | low | v3 panels 1–3 | Rope clear of gun and arms | The rope runs close across the handguard, and across the left arm in panel 3. One view cannot show whether it intersects. | Check from the front and above at full aim yaw and pitch. |
| 7 | stop / slide rope at hip | low | p1 frames 0–16, v2 left | Rope bends softly through the snaplink to the brake hand | A thick, tight U beside the hip reads as a bent pipe. It changes abruptly to the locked routing around frames 16–26. | Widen and soften the bend, and blend the routing change. |
| 8 | rappel_let_go unlocking | low | p2 frames 0–22 | A visible unlock before release | About 0.7 s looks like the hang, with only a small hand movement at the hip. | Make the brake hand pull wider and let the hips drop a little as the lock comes free. |
| 9 | stop / hang guide arm | low | p1 and stop three-quarter render | TC 1-14j: guide arm extended, elbow locked | The raised arm lies across the face from the three-quarter view. | Move the guide hand slightly forward or outward. |
| 10 | slide look over right shoulder | low | v2 left | 1-14i: looks over the brake shoulder | The head turn is modest and the launcher muzzle stands level with the face, close beside it. | Check the close view for contact. Add a little downward tilt so he looks past under the launcher. |

## Outside this pass
- none

## Matches well
- The stop has real weight: the legs swing up to hip height, then settle.
- The seated shape with legs below the buttocks suits a loaded rappeller (TC 1-14h).
- The aim reads clearly at a distance. Both hands are on the carbine and the legs straddle the rope.
- Launcher and carbine stay behind the arms. I saw no clear case of either cutting the rope or an arm in the new clips.
- let_go ends in a recognisable free fall pose.
- The landing stance in v2 reads as solid and braced.

## Later stages
- none

## Pictures opened
- `C:\Users\fredr\AppData\Local\Temp\para\`: `p1.jpg`, `p2.jpg`, `p3.jpg` (aim rows not judged), `v3_shoot.jpg`, `v2.jpg`
- `C:\Users\fredr\AppData\Local\Temp\claude\s\071096600833\scratchpad\rappel\`: `p24.jpg`, `p25.jpg`
- `C:\GitClones\Game Asset Workbench-transport\art\characters\rugged_operator\renders\`: `08r-1_rappel_stop_three_quarter.png`, `08r-1_rappel_aim_left.png`

No 08r review was found in the asset's `reviews` folder, so there is no comparison with pass 1. I did not read `docs/character-realism-reference.md` or the asset README. These are stills, so timing and blending still need a check in motion.
