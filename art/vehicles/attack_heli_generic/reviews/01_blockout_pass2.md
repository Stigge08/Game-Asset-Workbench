# Review: vehicle.attack_heli_generic — 01 moving blockout — pass 2

Verdict: PASS WITH FIXES (the pass 1 changes read correctly; the open cockpit looked see-through and the exhaust openings showed intruding geometry).

| # | Change | Severity | Finding | Outcome |
|---|---|---|---|---|
| 1 | Cockpit interior | medium | Background and the far rocket pod show through the open pilot's side | No fault: that is the far window, clear from the inside by design. 3,456 rays from inside both cockpits below the sill all hit a wall |
| 2 | Exhausts | medium | The engine cover pokes into the opening | Fixed: the cover ends before it |
| 3 | Tail body | low | Small notch where the fin meets the boom; uneven light in the duct | Notch fixed with a longer blend. The light patches are sun between the blades |
| 4 | Hub links | low | The front link ends beside the blade root | Fixed: every link ends on a pitch arm |
| 5 | Tail rotor blurred | low | The disc is too faint | Left for the texture stage, where both discs get their pattern |

All pass 1 findings confirmed fixed, except the exhausts (finding 2 above).
