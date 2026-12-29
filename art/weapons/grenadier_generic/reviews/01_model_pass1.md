# weapon.grenadier_generic, plain shape, pass 1

## Grenade launcher: PASS WITH FIXES
The pump layout reads well, but the pump collides with the receiver and a 40 mm round does not fit the ports.

| # | Severity | View | Finding | Fix |
|---|---|---|---|---|
| 1 | high | right, receiver | **Pump travel clips.** The pump's rear is at f 203 and the receiver's front face at f 152, so only 51 mm is free. At 62 mm the grip goes 11 mm into the receiver, and `pump_side` (to l 27.2, receiver half 24) pokes through its sides. | Start `pump_grip` at f 216 (7 ribs) and `pump_side` at f 223. Lengthen the bars to f 229. `support_hand` at f 240 stays on the pump. |
| 2 | high | port | **The round does not fit the loading port.** The port is 80 x 43 mm and the round 82.4 x 41.2 mm. Real shotgun ports are clearly longer than the shell. | Port f 56 to 156, half-width 22.5. Widen the receiver from half 24 to 27 and move the side plates, selector, pins and text with it. |
| 3 | high | right, receiver | **The case cannot leave the ejection port.** It is 34 mm high (u 120-154) for a 41.2 mm case. | Cut and bolt u 115-159 (B ± 22), dark behind. |
| 4 | medium | code, front | The magazine tube is 42.8 mm outside and the round rim 41.2 mm, leaving a 0.8 mm wall. Three 82.4 mm rounds take 247 of its 274 mm, leaving no room for spring and follower. | Tube radius 23, pump inner 23.4 and outer 26.5, B 137 to 139 (adjust shield, sights, muzzle and eject nodes). Set `tubeRounds` to 2, or lengthen the tube to about f 455. |
| 5 | medium | receiver, right | The ejection port reads as a grey vent sticker: flat plate with five black slots. The bolt has no node, so it cannot move with the pump. | Put the bolt on its own node. Replace the slots with a round bolt body, extractor and dark gap. |
| 6 | medium | port | The loading port reads as a closed grey cover. The lifter is static, so a loaded round will pass through it. | Give the lifter its own hinged node, narrow it to about half 16, and leave the dark opening and tube mouth visible. |
| 7 | low | code | Pump travel (62 mm) is shorter than the round (82.4 mm), so a real action could not feed it. This is hidden inside the receiver. | Accept as a game simplification, or redesign the receiver front for about 90 mm. |
| 8 | low | front | `mag_cap` (radius 25, top u 116) cuts 2.5 mm into the barrel (bottom u 113.5). | Radius 22. |
| 9 | low | front, code | The heat shield floats: 1.5 mm off the barrel, touching neither the nut nor the clamp. | Extend it to both, or add two standoff rings. |
| 10 | low | stock, right | The four rubber blocks on the comb read as teeth or a rail where the cheek rests. | Move them to the stock side as round loops, or drop them. |
| 11 | low | right | At distance it could pass for a combat shotgun, because the barrel is only 47 mm across. | Barrel outer radius 25.5 and a larger muzzle ring, adjusted together with #4. |

Matches well: barrel over tube, loading from below, ejection on the right, action bars, clamp and stock. The overall length of about 770 mm is believable for a 1.8 m soldier. The 40.8 mm bore takes the 39.2 mm case body and 38.8 mm head; the 41.2 mm rim would need a chamber recess. The sight line to the post is unobstructed by the dimensions.
