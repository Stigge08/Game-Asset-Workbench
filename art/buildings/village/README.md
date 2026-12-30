# Village building kit

Blocks for destructible houses in a European mountain village. **Status: package `building.village` 1.0.0** in `export/`: every whole block, near and far, with surfaces and the table from the game's names. How the game uses it: [docs/village-houses.md](../../../docs/village-houses.md). The grey blocks below set the measures.

| File | Content |
|---|---|
| `greybox/village_greybox.glb` | one node per block and state, `<block>_<state>`, one grey material |
| `greybox/blocks.json` | per block: what it takes up, joins, carries and is carried by, sockets; per state: node, bounds, openings, collision |
| `scripts/blocks.py` | makes both files; `house()` in it is a small generator that shows how the blocks go together |
| `scripts/fit_check.py` | moves the soldier through door, window, hole and stairs |

## Conventions

- glTF axes: +Y up, **+Z out of the house**, +X to the right seen from outside. Metres. No node is moved, turned or scaled.
- Grid 3.0 m, storey 3.0 m from floor to floor. Height 0 is the top of the storey's floor.
- Walls are 0.30 m thick and centred on the grid lines. A `corner` stands on every grid point of the outer wall; a panel is 2.70 m long and lies between two of them. A broken panel therefore never cuts into its neighbour.
- A panel is 2.75 m high. The `band` fills the last 0.25 m, at the same height as the next floor. `joint` does that at grid points inside the house where no corner stands.
- States: `whole`, `damaged` (can be shot and climbed through) and `gone` (a stub of at most 0.33 m; use it or draw nothing). All share origin and outer size. `base`, `base_corner`, `doorstep` and the rubble do not break.
- `gate` is the whole panel left open for vehicles, 2.70 x 2.70 m: the corners are its posts and the band its lintel. The patrol car has 23 cm free on each side.
- Collision is boxes, at most 6 (8 when damaged). Stairs have a ramp instead: the middle of its top edge runs `from` to `to`.
- Roof: 35 degrees. A `roof` block covers 3.0 m along the ridge and 1.5 m in plan, so a house 2 cells deep has 2 rows on each side and one 3 cells deep has 3.

## Measured with the soldier, all weapons on

| Measure | Result |
|---|---|
| Door 1.30 x 2.20 m | clear; 13 cm free on each side when running, 35 cm above when sprinting |
| Hole 1.20 m wide, 0.50 to 2.30 m up | `vault_low` fits (9 mm sole contact); in `vault_low_run` the right arm brushes the side |
| Window 1.20 m wide, 1.00 to 2.25 m up | the height suits `vault_medium` (top 2.16 m), the width does not: the legs swing out to 1.07 m on the right. Needs a climbing clip of its own |
| Stairs, 17 risers of 17.6 cm, 16 treads of 26 cm, 1.30 m wide | the sole sinks at most 2.6 cm going up (24 cm treads: 6.7 cm; 28 cm: 0.3 cm). Head and launcher stay clear. 0.77 m free at each end |

## Finished blocks

`export/village_blocks.glb` holds the finished blocks: `wall`, `window`, `door`, `door_wide`, `floor`, `floor_stairs`, `stairs`, `rail`, `band`, `joint`, `base`, `base_corner`, `doorstep`, `corner`, `roof`, `eaves`, `eaves_l/r`, `verge_l/r`, `ridge`, `ridge_l/r`, `gable_l/r`, `gable_fill`, `chimney`, and two blocks for the outside corners of a house: `quoin` (dressed stones) and `trim` (boards). Origins, sizes and openings are those of the grey blocks. `quoin` and `trim` point to the left front corner and are turned in steps of 90 degrees.

- **Materials:** `solid` and `glass`. No textures inside the file.
- **`_SURFACE`:** 0 outer, 1 inner, 2 wood, 3 paint, 4 core of a wall, 5 cut stone, 6 glass, 7 iron, 8 sill, 9 bare planks, 10 floor boards, 11 roof cover. A house swaps 0 for stone, plaster or boards on the same mesh.
- **`COLOR_0`:** R shade in nooks, G faces a room, B wear (plaster comes off), A clean (1) to streaked (0). Do not multiply it into the colour.
- **Surfaces:** `surfaces/<name>/export/`, 3 x 3 m each, the same three maps as the grounds. Load them as three texture arrays.
- **Reference material:** `workbench/src/houses.ts`; look at it in `/houses.html`.

**Doors:** `door` and `door_wide` are the wall with its frame; the leaves are blocks of their own (`door_leaf`, `door_wide_leaf_l`, `door_wide_leaf_r`), origin at the hinge on the floor. `export/leaves.json` says where each hangs, how far it opens into the room, and how far when a side wall stands next to it. Open at either angle, it leaves the whole opening free (`finished.py` checks this). The collision of the door block does not include the leaf. On leaves `_SURFACE` is 16 higher: subtract it, and measure the weathering from the hinge, so the stains turn with the leaf.

**Broken window:** `window_open` is `window` without glass, bars, middle post and the frame's lower rail (`window_whole(M, True)` in `finished.py`). All that stays is the same to the last vertex, so nothing jumps when the game changes one for the other. `glass_bit` and `wood_bit` are the pieces that fly; `window_break()` makes the list of where they start and how fast. It has nothing to do with the damaged versions below, which stay on hold.

**Floors and stairs:** the floor is flat at the storey's zero; its joists fill the collision box below. The steps keep the grey block's heights at both ends and are up to 7 mm lower in the middle. The handrail and its post stand outside the 1.30 m walking width and have no collision.

**Beam and foot:** `band` stands about 12 mm out of the wall on both sides. `joint` is flush with it and goes at every grid point where beams meet or run on along a wall, except at the outer corners of a house, where the quoins or trim run to the top. The tops of both are floor boards, level with the floor. `base` and `base_corner` are 5 cm wider than the wall; only that ledge slopes, so it stays under the floor boards indoors, and the rubble pattern runs on from block to block. On stone, `COLOR_0.b` above about 0.5 marks where soil and moss gather. `doorstep` has the heights of the grey block, trodden up to 9 mm in the middle.

**Roof:** `roof`, `eaves`, `verge_l/r`, `eaves_l/r` and `ridge` fit the places of the grey kit. Every slab is modelled, and `scripts/roofing.py` lays them out for both baked coverings, so the same blocks show slate or shingles: the look only changes the layer of surface 11. Eight courses fill a block, so they run on from block to block.

- `ridge_l` and `ridge_r` are new: 0.45 m of ridge over the verge, with their origin on the ridge line over the gable's grid line. Without them the ridge stops at the wall.
- `gable_l`, `gable_r` and `gable_fill` have 32 added to `_SURFACE` on both faces. The material then shifts the pattern by the block's place along the wall and up it, so stones and boards run on between halves and rows.
- `chimney` hangs on two bearers under the rafters, which show in the attic, and has a mortar collar shaped to the roof. So it has one place: its back (-Z) towards the ridge, 0.55 m from it, 0.56 m below the ridge's origin, in the middle of a roof block.
- On surface 11, `COLOR_0.b` numbers the slabs: below 0.5 a whole slab, 0.5 one cut by the block's edge, 1 the ridge. The material mixes in the block's place, so the pale, dark and mossy slabs differ from block to block. On the sill surface (8), 1 means soot.
- The boards seen from the attic and the bed under the slabs are only 2.5 cm apart. A shadow bias of more than about 1 cm lets the sun through there.

**Blocks for the game's grid** (`scripts/game.py`): `inner_wall`, `inner_door`, `inner_post`, `gate`, `floor_cell` (3.00 m, for a house without beams inside), `floor_open`, `floor_landing`, `rail_long`, `rail_end`, `steps_2` to `steps_8` and `ramp`. `table.json` says where they go. The edge of the 3.00 m floors lies 4 mm lower, so it does not flicker against beams and sills.

**Far versions** (`scripts/far.py`): the same outline and pattern at about a tenth of the triangles, for 30 m and beyond. The chimney's lacks its bearers in the attic.

**Test houses:** `test_houses.json` holds the 19 houses of the game's village as its own generator makes them; `/houses.html?set=game` builds them through the table. The drop of the land under them is made up.

Rebuild:

```
blender -b --factory-startup --python scripts/surfaces.py -- surfaces/<name>/surface.json
npx tsx ../../../scripts/ground-encode.ts surfaces/<name>
blender -b --factory-startup --python scripts/export.py          (source/blocks_raw.glb, leaves.json)
npm run building:export -- art/buildings/village                 (from the repo root: export/)
VIEWS=front,close OUT=<folder> ENGINE=cycles blender -b --factory-startup --python scripts/review.py
```

Bake the stone and boards before exporting: the blocks read `pieces.json` from them.

A `corner` is turned like the wall it stands in (outer side -y in Blender, +z in glTF, away from the house), because its other side is plastered for the room. At an outside corner of the house it is turned like the `quoin`.

The damaged versions in `scripts/finished.py` are on hold and not exported: the game breaks whole walls itself (owner, 2026-12-24).
