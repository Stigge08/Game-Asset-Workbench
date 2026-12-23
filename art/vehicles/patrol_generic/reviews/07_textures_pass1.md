# Review: vehicle.patrol_generic — stage 07 textures and geometry fixes — pass 1

Verdict: PASS WITH FIXES (both schemes read correctly, but the weathering is blotchy and misplaced in places, and there are a few texture and connection defects in woodland and the cab).

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | 1 weathering / camo | medium | woodland rear34, right | Flat, clean paint patches with mud only low down (02) | Soft vertical streaks and dark smears on the lower rear door, cab rear wall and front-door black blob. They read as scorching or a bake error | Find the source (streak mask, occlusion bake or projection stretch). Remove it or make it much fainter, and keep it off mid-panels |
| 2 | 1 tyre dust | medium | desert wheel, hero; woodland all | Dark rubber with smooth dust, darker than the rims (04, 05) | Tyres are mottled with round blotches, mid-brown and, in desert, close to the body value. The wheels lose contrast at distance | Darken the rubber, replace the spotted noise with a smooth radial or height gradient, and keep dust mostly in the tread and lower sidewall |
| 3 | 1 dust placement | medium | woodland right, rear34 | Spare tyre is near black (02); it sits high | Spare is as muddy and brown as the road wheels | Give the spare its own clean or lightly dusted treatment |
| 4 | 1 underbody value | medium | desert front | Chassis and suspension read near black (03, 05) | Arms, links and skid plate are pale tan-grey and merge with the body | Keep the running gear dark, with only light dust |
| 5 | 1 camo pattern | medium | woodland hero, right, top | Crisp-edged, large interlocking patches with plenty of black on every face (02) | Edges are soft and smudged. Black is sparse (one isolated blob on the right doors), so the sides read mostly green | Harden the edges and add more, larger, irregular black shapes on the sides |
| 6 | 3 belts / cab texture | medium | desert cab | n/a (no cab reference) | The front-left seat has a solid belt on its left and a ragged ghost strap with a faded buckle on its right. A similar mark is on the seat behind | Check for a belt sunk into the backrest (z-fighting) or its occlusion baked without the mesh |
| 7 | 3 sling straps | medium | desert cab | n/a | The wide straps run down and outward behind the front seats. The khaki sling seat hangs between them with no visible connection, so it floats | End both straps on the pad's top corners |
| 8 | 1 camo on small parts | low | woodland hero, right | Small fittings follow the surrounding paint | All door hinges are solid brown and look like rust tabs | Paint the hinges with the local camo colour, or green |
| 9 | 1 dust low down | low | desert hero, wheel; woodland right | Visible darkening on the sills, bumper corners and in the arches (02, 04) | Desert sills and arches are almost clean and flat; occlusion in the arches is weak | Strengthen the low gradient and the arch occlusion |
| 10 | 1 edge wear | low | desert hero, dash | Clean edges with subtle wear | Wear shows as isolated dark specks on frames and hood that look like nicks or holes | Use thinner, lighter, continuous edge wear |
| 11 | 3 bed cover | low | woodland rear34, top | Clear shallow ribs on the cover (02) | Almost smooth, with a lumpy, wavy surface | Restore faint, even ribs, or add them in the normal map |
| 12 | 3 exhaust | low | woodland right | Only a small pipe tip near the rear bumper (05) | A bright bent pipe sticks out below the spare and reads in side silhouette | Tuck or shorten the tip and darken it |
| 13 | 3 seat seams | low | desert cab | n/a | Seams read as ruled black lines rather than sunk stitching | Lighten them and soften the edges |
| 14 | 3 steering shaft | low | desert dash | n/a | The shaft reaches the bulkhead through a sharp elbow and a thin horizontal rod that looks improvised | Run it straight into the grommet, or add a joint boot |

## Outside this pass
- none

## Matches well
- Desert tan and the woodland green/brown/black palette both read as the reference schemes, and the generated pattern is clearly its own.
- Dark trim, red tow rings, amber and red lamps, khaki stowage and olive wheels keep the right relative colours.
- The darker glass matches the references well.
- The spare wheel holes now show a dark back.
- The gearbox, transfer case and propshafts read as one connected driveline, and the exhaust runs cleanly under the floor.
- The dash gauges, switches and radio remain readable with the plain interior colours.

## Later stages
- Nothing blocking.

## Notes
- The valve stem change is too small to judge in these renders.
- The 04 renders predate textures and were used only for geometry. In 04_exterior_well there is also a tiny dark fragment floating by the arch wall, left of the tyre top; check it is gone along with the grey patch.
- No previous review file was supplied, so there is no change comparison.
