# Review: vehicle.attack_heli_generic — 01 moving blockout — pass 1

Verdict: PASS WITH FIXES (the side outline follows the approved drawing closely; the wings, the tail and several struts needed work).

| # | Change | Severity | Finding | Outcome |
|---|---|---|---|---|
| 1 | Stub wings | medium | Twice as deep as drawn; pods barely stick out, reads as an aeroplane wing | Fixed: about a third narrower, pods project front and back |
| 2 | Tail rotor and fin | medium | Ring, fin and lower fin read as stacked parts | Fixed: one lofted body blended into the boom, with a lip round the opening |
| 3 | Stabilisers | medium | Paper-thin, vanish edge-on | Fixed: 10 to 14 cm thick |
| 4 | Landing gear | medium | Leg stops short of its pivot; no visible axle joint | Fixed: leg runs into the pivot, knuckle at the axle |
| 5 | Gun | medium | Thin cheeks, no turret ring | Fixed: turret drum, yoke arms close to the gun, visible pivots |
| 6 | Sensor ball | low | Lenses stick out and overlap | Fixed: set in a flat face |
| 7 | Exhausts | low | Plain dark boxes | Fixed: tapered, turned outwards, open at the back |
| 8 | Footholds | low | Look like stray wire | Fixed: thicker, rooted in the hull |
| 9 | Main rotor hub | low | Thin mast and links; stubs left over when the disc is blurred | Fixed: thicker; the arms and links hide with the blades |
| 10 | Canopy doors | low | Could an open door meet a blade? | No: open, the door stays below its hinge at 3.4 m and the blades are above 4 m there |

Found by our own check in the same pass (`motion_check.py`): the gun's rear end hit the belly when aimed down, the pilot's door rubbed its frame, the sensor hit the nose. All fixed; every joint now moves clear through its range.

Later stages: panel lines, vents, handles, cockpit detail, textures, detail levels, a soft pattern for the blurred rotors.
