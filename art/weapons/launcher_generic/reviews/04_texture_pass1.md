# Both launchers, textures, pass 1

Covers weapon.launcher_generic ("rocket") and weapon.grenadier_generic ("grenade").

## Textures

Verdict: **PASS WITH FIXES**. Materials and colour split read well, but a few bake and finish problems show up close. No high findings.

| # | Sev | Where | Finding | Fix |
|---|---|---|---|---|
| T1 | medium | rocket `05_export_ref`, `04_front` | Markings break up in the export: "DANGER" reads "DANGEK" and "RL-82 / LOT 0417" is a smudge. The grenade launcher's text holds. | Give the tube's lettered area more texels, or enlarge the text about 1.3x with a heavier stroke. |
| T2 | medium | grenade `front`, `right`, `top` | Every heat shield slot has a bright white rim, so they read as metal buttons, not holes. | Cut edge wear on the slot borders sharply and darken the inside. |
| T3 | medium | rocket `rear`, `right` | The yellow rings are patchy, with grey and pale blotches, like a bake fault. The reference has a solid ring with light chips. | Lower mottle and wear on `yellow`; check the overlap with `olive`. |
| T4 | medium | rocket `rear`, `ref` | The nozzle's large dark blotches read as mud or rust. The reference is smoother, lighter warm taupe. | Lower `burnt` mottle and patina, lighten the base a little, keep soot at the exit. |
| T5 | medium | rocket `ref`, `scope` | The leather sleeve is flat and smooth, like felt. The reference has clear pebbled grain and stitched strap edges. | Stronger, larger grain in normal and roughness; a darker edge line on the straps. |
| T6 | medium | grenade `stock`, `ref` | The stock is brown-blotched like old wood, the cheek panel outline is a broken dashed line, and one long straight scratch crosses the neck. | Less brown patina on the stock polymer, fix the recess bake, remove that scratch. |
| T7 | low | rocket `rear`, `housing` | Stair-stepped highlight on the latch lever; sawtooth edge where the grip meets the housing. | Soften edge wear on the lever; check overlap and bake at the grip top. |
| T8 | low | rocket `ref` | Bands have less bright edge wear than the reference, and the housing is near-black and flat. | Slightly more wear, lift `metal` value. |

Good: olive paint with fine mottling, leather against metal, the reticle, crisp grenade launcher text and receiver wear, and a bolt that now reads as a bolt.
