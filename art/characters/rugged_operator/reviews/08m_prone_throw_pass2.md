# 08m, throwing a grenade lying down, pass 2 (2026-12-29)

Verdict: pass with fixes, nothing high. Judged from stills.

| # | Severity | Finding | What was done |
|---|---|---|---|
| 1 | medium | The chest drops too hard after the throw, most with the pistol | He lands at the height of `prone_idle`, at 2.08 s, and keeps looking ahead |
| 2 | medium | The right elbow sticks out on the way to and from the vest | The elbow is turned down and the hand goes closer to the chest |
| 3 | medium | The cocked arm looks like a swimming stroke | Elbow at shoulder height, forearm up, the grenade beside and behind the head |
| 4 | low | Crowded hands at the pin pull with the pistol | The hand is 2 cm further out and up |
| 5 | low | The push with the leg cannot be seen in the pictures | The knee is drawn up further; the pictures show more of the legs |
| 6 | low | Crowded on the way back to the grip | The hand comes from 3 cm higher, fingers half closed |

Found by our own check afterwards: with the long gun the right hand touched the
rifle at the pin pull and after the throw. Both are moved clear, and the stage
now reports every frame where the right hand crosses the weapon.
