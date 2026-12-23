# Review: vehicle.patrol_generic — 04 exterior, 05 wheels/underbody, 06 interior — pass 1

Verdict: PASS WITH FIXES (the exterior silhouette and parts match the sheets closely; no high findings, but several medium defects show up close or in first person).

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | 2 Bed cover | medium | rear34, right, top | Flat padded cover with shallow stitched channels | Deep half-round ribs with open-looking scalloped ends; reads as a stack of pipes | Cut rib depth to about a third and taper or cap the ends into a flat hem. No new geometry |
| 2 | 4 Wheels (spare) | medium | rear, rear34 | Spare shows the same face as the road wheels: eight holes, hub and cap | Plain solid dish with a small ring hub, no holes | Instance the road wheel with its outer face pointing rearward |
| 3 | 5 Drivetrain | medium | under | No sheet; shafts should join their housings | Gaps between both propshaft ends and the transfer case. No visible gearbox linking it to the engine, so it reads as a lone floating box | Extend the shaft ends into the case stubs. Stretch a simple tapered gearbox forward to the engine |
| 4 | 6 Belts | medium | cab | No sheet | Two straight, rigid dark rods run diagonally from the roof down behind the seats; they read as poles or braces, not belts | Flatten them into straps lying over the seat shoulder to a buckle |
| 5 | 6/5 Cab floor | medium | cab | No sheet | A light grey bent tube lies on the floor left of centre, unattached. It looks like a pipe or lever poking through (cause not verifiable from the render) | Identify the part; move it under the floor or give it a base |
| 6 | 2 Wing flares (front) | medium | corner, wheel | Clean flat flare legs with even shading | The sloped front leg has diagonal light and dark bands, as from twisted faces or bad normals | Planarise or triangulate consistently and set sharp edges or weighted normals |
| 7 | 3 Cowl | low | front, hero | Raised trapezoid intake at the windscreen base | Two thin flat tabs | Merge them into one raised trapezoid |
| 8 | 6 Bulkhead | low | cab | No sheet | A blank khaki rectangle sits mid-bulkhead with no visible mount or purpose | Add straps or a frame so it reads as a pouch or pad, or remove it |
| 9 | 6 Seats | low | cab, door | No sheet | Seam lines are raised rods that stick out past the seatback edges | Shorten them and sink them almost flush |
| 10 | 6 Steering column | low | dash | No sheet | The lower shaft ends right against a pedal pad and reads as a third, joined pedal | End the column at the firewall, above and beside the pedals |
| 11 | 2 Cargo straps, shackle tabs | low | rear, side | Straps hug the cargo | Crate and bag straps are thin wires overhanging the load; thin slivers hover above the rear shackle brackets | Shrink the straps to the surface and seat or delete the slivers |
| 12 | 4 Valve stem | low | wheel, rear34 | No obvious mark on the rim | A thin black dash on each rim reads as a scratch | Make it shorter and thicker, at the rim edge |
| 13 | 5 Engine bay | low | engine | No sheet | Air filter canister has no visible mount; a row of dark dashes runs along the rear cowl edge (possibly z-fighting) | Add one bracket; check the dashed edge in the viewport |

## Outside this pass
- none

## Matches well
- Overall proportions, stance, cab, bed and bonnet outlines match the four-view sheet.
- Doors, bolted window frames, handles, hinges and pressed panels are very close to the side view.
- Grille, brush guard, winch, headlamp guards, indicators and tail lights match front and rear.
- Snorkel, mirrors, antenna, spot lights, roof and bed rails and ribbed side steps are present and well placed.
- Turret ring and shield, jerry cans and bonnet louvres match the top and rear views.
- Road wheels and tyres (bolted ring, eight holes, hub, blocky two-row lugs) match the wheel detail.
- Wishbones, coilovers, diffs, exhaust and tank give a convincing underbody.
- Dash and door cards read clearly and are believable for first person.

## Later stages
- Stage 07: windows look see-through from outside (seats and gauges visible), while the sheets show near-opaque dark glass. Check this once the final materials are on.
- Stage 07: the pale background showing through the rim holes will need a darker hub or brake surface behind them.

## Changes since the previous review
- The front flare overlap deferred from 01 blockout pass 4 looks resolved in the side view; the flare leg now stops at the bumper.
