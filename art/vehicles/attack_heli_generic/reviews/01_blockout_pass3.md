# Review: vehicle.attack_heli_generic — 01 moving blockout — pass 3

Verdict: PASS WITH FIXES (all four changes read correctly; with the rotor blurred the hub was left bare).

| # | Change | Severity | Finding | Outcome |
|---|---|---|---|---|
| 1 | Rotor links | medium | With the rotor blurred, blade roots, pitch arms and links all disappear | Fixed: arms, new blade grips, pitch arms and links now belong to `main_rotor` and stay; only the blades are swapped for the disc |
| 2 | Exhausts | low | Wavy edge where the engine cover meets the exhaust box | Fixed: the cover ends on straight edges |

Confirmed fixed: exhaust openings, fin root, links ending beside the blade. Still open: faint tail disc (low, texture stage).
