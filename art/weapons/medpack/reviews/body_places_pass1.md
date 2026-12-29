# Body places and the four carried items, pass 1 (2026-12-29)

Verdict: pass with fixes. Reviewed: medpack, ammo pack, smoke grenade, flashlight, and their places on five characters and seven guns.

| # | Severity | Finding | What was done |
|---|---|---|---|
| 1 | high (check) | The pack on `iron_medic`'s belly could touch the ground lying down | Measured: clear of the ground, but the thighs hit it in `crouch_walk`. Moved to the left thigh, below his bag |
| 2 | medium (check) | Fingers against the lamp on several guns | Measured: 5 to 10 mm on rifle, SMG, LMG and pistol. Moved forward |
| 3 | medium (check) | Thigh packs against the stowed launcher, crouched | Measured: clear. Nothing changed |
| 4 | medium (check) | The swinging left arm against the packs | Walking was missing from the check. Added, with walking back and crouched. The packs were clear; the front smoke can and the medic's bag pack were not, and moved back |
| 5 | medium | The lamp looks loose on `rebel_recon` | Seated 8 mm deeper |
| 6 | medium | Packs and cans have nothing that holds them to the clothes | Packs got belt loops. A holder that stays when the item is gone changes the outfits. The owner: build it into the new outfits (job 5), leave these five |
| 7 | medium | Ammo pack: rounds too big, straps hold nothing | Rounds a quarter smaller and set down between the lips; the straps end in a tab on the front of each magazine |
| 8 | medium | Smoke grenade without a pull ring | It has one, on the left side, away from the pictures |
| 9 | low | Smoke cans merge; the word is cut off | Moved apart; smaller word, three times round the can |
| 10 | low | The medic's pack covers the cross on his bag | Moved to the end of the bag, flat over the cross there |
| 11 | low | Flat board as the packs' back | Smaller, with loops |
| 12 | low | Flat lens, bright knobs | Darker lens with reflector and bulb; dark knobs with a slot |
