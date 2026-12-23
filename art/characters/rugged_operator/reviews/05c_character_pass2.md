# Review: rugged_operator — 05c textured character — pass 2

Verdict: REDO (another targeted pass is needed: camouflage and overall value are much better, but boots, hems, leg straps, face and bare hair still fail at AAA level). All fixes are textures, normal detail or vertex moves. Colour and size values are estimates by eye.

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Darker boots, graded mud | High | front, legs, 3/4 | Dark leather/nylon panels, toe and heel reinforcement, heavy caked mud; darker than or equal to trousers | Plain tan suede socks, lighter than the trousers; mud gradation not visible | Base about sRGB 75,60,45; toe cap and heel counter 15% darker; panel seams in the normal map. Mud about 125,105,80, solid to 4 cm above the sole, breaking up by 10 cm; roughness 0.9 mud, 0.6 leather |
| 2 | Less blousing, uneven hem | High | front, legs, side | Stacked folds closing on the boot; hem about 1.15–1.3x the shaft width | Still a faceted balloon about 1.7x the shaft, with a ledge and smooth surface | Pull the bulge ring in 1.5–2 cm radially and the bottom ring to within 0.5–1 cm of the boot; widen the boot collar 0.8 cm; offset hem verts ±1.5 cm in height; 3 compression folds 2–3 cm apart in normal and AO |
| 3 | Rough leg straps | High | side, back, legs | Matte woven straps lying on cloth; tan at the knee, black at the holster | Glossy grey hoops with bright rims, standing off the calf and thigh like metal bands | Roughness 0.85; coyote 100,82,58 at the knees, matte black 35,33,30 at the holster; 2 mm weave normal. Move strap verts to within 3–4 mm of the trousers |
| 4 | Stubble, eyes, face dirt | High | head, bare head | Dense dark heavy stubble, tanned skin, shadowed eyes, gritty broken dirt, irregular scrapes | Faint stubble, staring white eyes, airbrushed grey blotches like bruising, drawn forehead lines, solid-bar brows | Stubble 35% darker than skin with 1–2 px dots over jaw, lip and neck; sclera about 150,135,125 with 40% darkening under the upper lid; upper lids down 1.5 mm; dirt as brown speckle and streaks (100,75,55, 30–50%); forehead lines at half strength, normal only |
| 5 | Bare-head hair strips | High (when helmet is off) | bare head, all | Messy dark hair, layered 3–6 cm on top, soft hairline and sideburns | Spiky triangle shards over a flat swim cap with a hard polygon outline at sides and nape | Lay strip tips flat along the skull (10–20° lift, swept forward and to one side), strips 1.5x longer; strand texture and normal on the cap; fade its bottom 1.5–2 cm into skin colour; vary value ±20% |
| 6 | Two-material gloves | Medium | front, side, 3/4 | Much darker than the forearm; dark palm and knuckle shell, wrist strap | One mid-tan material; pale grey smear on the knuckles | Shell 85,68,48; palm, fingertips and knuckles 40,35,30; knuckle roughness 0.5; 1 cm wrist strap in normal and colour; remove the pale patch |
| 7 | Patches and hardware roughness | Medium | torso, front | Plain velcro fields on both shoulders; black hardware | Shoulder patches do not read; strap buckles look like scratched chrome | Plain coyote 130,108,75, roughness 0.95, 8 x 9 cm on each sleeve pocket; buckles 40,38,35, roughness 0.55 |
| 8 | Camouflage palette and blobs | Medium | legs, 3/4 | Muted, tan-led, crisp small shapes; dirt reads brown | Large soft grey-black smudges on the lower shins, like a texture fault | Remove the grey layer there or recolour to dust 120,100,75 at 35% or less with broken edges; lower the dark-blob contrast about 10% |
| 9 | Dusty knee caps | Medium | legs | Dark, scuffed rounded caps with rivets | Smooth olive mouldings with identical radiator ribs | Flatten rib normals about 70%; add 4 rivets, edge scratches and uneven dust; base 80,72,55 |
| 10 | Magazines lean and height | Medium | torso front | Dark magazines, visibly irregular | Still three identical boxes; variation barely visible; pale grey comb tops | Offsets of -1.5, +1, -0.5 cm; lean +6, -3, +5°; magazines 40,38,35; darken pouch gaps and undersides 25% |
| 11 | Holster shell | Medium | front, back | Black tapered shell with open mouth, hooded top, hanger to the belt, snug to thigh | Single shell (good), but a flat grey rounded slab with a wire loop, no readable mouth, gap to the thigh | Colour 32,31,29; dark mouth interior and bevel in normal and AO; widen top ring 1.5 cm; move 1–1.5 cm toward the thigh; turn the wire loop into a 3 cm strap reaching the belt if its verts allow |
| 12 | Shirt under cummerbund, straps | Medium | back, 3/4, side | Cummerbund wraps the ribs; shirt fills naturally to the belt | Cummerbund ends project as flat thin wings; waist looks corseted | Curve the end verts 2 cm inward; restore 1–1.5 cm of shirt width below the cummerbund; AO line under its edge |
| 13 | Boot lugs | Medium | legs | Tread tucked under a welt | Separate blocks stick out like teeth | Inset lugs 5 mm; one dark value, roughness 0.85 |
| 14 | Webbing tapes | Low | back | Flush bar-tacks, dark gaps | Raised rows read well; tacks look like studs | Halve tack normal height; darken gaps 20% |
| 15 | Collar edge | Low | bare back | Even stand collar with zip | Cleaner, but pointed notches at both back corners | Relax those verts about 1 cm; paint zip and fold line |
| 16 | Arm hair, skin | Low | front, side | Tanned, grimy forearms | No rash, but forearms pink and clean | Darken 10%, add brown grime toward the wrist |

## Pass 1 findings
- Resolved: 3 (black lines), 7 (webbing), 14 (bungees no longer read as wires, strap matte), 15 (arm hair).
- Mostly resolved: 1 (darker with more contrast; gear still merges with the uniform), 9 (collar).
- Partly resolved: 2 (face), 4 (boots no longer camo, but no mud), 5 (holster single shell), 8 (straps padded, cummerbund still flat), 10 (knees).
- Still open: 6 (hems), 11 (magazines and pouches), 12 (gloves), 13 (patches), 16 (lugs), 17 (folds still soft).
- New: bare-head hair shards (replaces the smooth cap), shin smudges, pale glove patch.

## Outside this pass
- none

## Matches well
- Camouflage lines are gone; blob size and warm drab value are close to the sheets.
- Helmet, headset and chin strap read convincingly.
- Raised back webbing and padded shoulder straps improve the silhouette.

## Later stages
- Watch, sling strap, flare tubes.
