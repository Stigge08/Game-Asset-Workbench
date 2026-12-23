# Review: weapon.rifle_generic, stage 04 texture, pass 1

Verdict: PASS WITH FIXES. The palette and part assignments are right, but polymer and metal merge into one near-black mass, the wear reads weakly at a distance, and there are a few visible bake and decal artefacts.

| # | Severity | View | Finding | Action after the pass |
|---|---|---|---|---|
| 1 | high | ref, right, left, left34, stock | Stock, handguard and grip are as dark as the receiver; the reference shows lighter, matte grey-brown | Polymer colour raised by about 55 %, rougher |
| 2 | medium | ref, left, right, left34 | Edge wear on scope, stock, handguard and front sight is almost invisible at full-weapon distance | Wider, brighter wear with uneven strength |
| 3 | medium | ref, right, left, top | Brown patina barely visible beyond close-up | Larger patches, browner and lighter |
| 4 | medium | receiver, receiver_left, left, front, muzzle | Straight white dashes and evenly spread dots look like dust | Fewer dots, mostly near edges; scratches thinner, tapered, slightly bent, and clustered at controls and rub points |
| 5 | medium | receiver, receiver_left, stock, right | Pale scalloped blobs along the buffer tube's underside | They were half-cut holes; now full drilled holes in the rail |
| 6 | medium | receiver, receiver_left, stock | SAFE / SEMI / AUTO too thin and small, "SEMI" crowds the selector | About 1.25 times larger, heavier stroke, more texels, smaller selector boss |
| 7 | medium | ref, right, front | Amber front lens nearly black | Brighter amber gradient |
| 8 | medium | eye | Scope picture almost black, crosshair vanishes | Lighter picture with a soft vignette |
| 9 | low | front, muzzle | Blue light lens reads black | Brighter blue |
| 10 | low | muzzle, front | Muzzle slots look like decals | Slot floor lightened a little; otherwise left |
| 11 | low | muzzle | Darker rectangle on the magazine well | No change: it is the handguard's shadow in the render, not in the texture |
| 12 | low | ref, left, right | Magazine too clean | More grime, scuffs and tone variation |
| 13 | low | muzzle, front | Facets on the sling loop, bore and light rim | More segments |

Matches well: magazine hue and value, steel parts, grip panels, dark metal base and panel edges, no atlas seams or stretched texture.
