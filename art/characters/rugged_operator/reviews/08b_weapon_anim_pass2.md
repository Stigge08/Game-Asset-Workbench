# 08b weapon animations, pass 2 (reference-reviewer, 2026-12-23)

Verdict: REDO for the launcher draw and stow; PASS WITH FIXES for the rest. "Tile" is the position on the contact sheet, not a frame.

| # | Severity | Clip, tile | Seen | Fix |
|---|---|---|---|---|
| 1 | High | draw_heavy 6/15, stow_heavy 5/7 | Launcher held in one hand at almost full reach above the head; reads weightless | Elbow bent 90° or more, tube over the shoulder line near the trunk, no higher than the helmet, both hands early, knee dip and counter-lean |
| 2 | High | ready_medium, and the same pose in reload_medium, draw_medium, stow_medium | Left hand open below and beside the handguard, fingers splayed | Palm on the handguard with fingers wrapped, as in aim_medium |
| 3 | Medium | draw_heavy 3–5/15, stow_heavy 6/7 | Left arm wraps over and behind the helmet, legs straight | Grab at shoulder height outside the left shoulder, head tilts away, knees bend |
| 4 | Medium | aim_medium | Butt at collar height inboard of the shoulder; head still rolled about 25° | Rifle about 5 cm down and 5 cm outboard, right clavicle forward, halve the head roll |
| 5 | Medium | aim_heavy | Right upper arm out sideways, elbow near shoulder height | Elbow 30–45° below the shoulder; check the exported pose |
| 6 | Medium (verify) | grenade_throw 4–8/10 | No grenade seen in the hand; the draw goes to the front of the ribs | Check a close-up at the pull and release |
| 7 | Low | reload_medium 2–6/7 | Rifle and chest barely move on the tug and seat | 2–3° more roll and pitch, small chest dip |
| 8 | Low | reload_light 2–6/7 | Pistol at upper chest | Raise 6–8 cm, left hand lower at the pouch |
| 9 | Low | grenade_throw 7, 9/10 | Goalpost wind-up, short follow-through | 10–15° more chest yaw, hand past the left hip |
| 10 | Low | aim_light | Hips well back, half-squat | Pelvis 2 cm forward |

Pass 1 status: 2, 3, 7, 9, 10 and the grenade and draw_light lows fixed; 1, 5, 6, 8 partly fixed (findings 4, 2, 7, 5); 4 still open (finding 3).

Not judged: movement between the tiles, and `ready_light` (not rendered in this stage).
