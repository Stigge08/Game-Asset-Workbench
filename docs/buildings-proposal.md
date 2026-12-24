# Proposal: destructible village houses

For the owner to decide on before any finished block is modelled. The grey blocks (measures, names, states, collision) are in [art/buildings/village](../art/buildings/village/README.md).

## 1. Style

A European mountain village: stone, lime plaster and weathered wood, under slate or wooden shingles. Three houses show the range, all from the same blocks:

| House | Size | Look |
|---|---|---|
| Cottage | 2 x 2 squares, one storey | grey stone, slate, board gable, green shutters |
| Village house | 3 x 2 squares, two storeys | warm stone below, worn cream plaster above, slate, red shutters |
| Barn | 3 x 3 squares, two storeys | stone below, boards above, shingles, double door |

Variation comes from size, the finish of each storey, slate or shingle, the colour of plaster and shutters, and where windows and doors sit.

## 2. Blocks and what happens when they break

| Block | Damaged | Gone |
|---|---|---|
| `wall`, `window`, `inner_wall` | a hole one can shoot and climb through, 1.2 m wide, 0.5 to 2.3 m up | a low stub of at most 0.33 m |
| `door`, `door_wide`, `inner_door` | frame torn out, opening wider | a low stub |
| `corner` | chipped, still carries | a short stump |
| `band` (beam between storeys), `joint` | splintered, still carries | broken ends at the corners |
| `floor`, `floor_stairs` | a hole of 1.2 m to fall or shoot through; the stairwell gets longer | a broken rim along the walls |
| `stairs` | three steps missing in the middle | the lowest three steps |
| `rail`, `eaves`, `verge`, `ridge` | broken pieces | nothing |
| `roof` | a hole with the edge of the roof cover showing | bare broken rafters |
| `gable_l`, `gable_r`, `gable_fill` | broken through | a low stub |
| `chimney` | the top half falls off | a stump |
| `base`, `base_corner`, `doorstep` | do not break, so the ground stays closed under a ruin | |

A corner post stands between every two wall panels, so a broken panel always ends against a post and fits whatever is left beside it. The inside of a broken edge shows stone rubble and mortar, or splintered wood on wooden walls.

## 3. Measures

Set by the soldier with all his weapons, and tested. The results are in the kit's [README](../art/buildings/village/README.md). A window can be shot through but not climbed through until there is a clip for it.

## 4. Rubble and loose pieces

- `rubble_low` (0.5 m): the soldier steps over it with `vault_low`.
- `rubble_high` (1.15 m): cover for a crouched soldier. Where a corner or two storeys fall.
- A third heap for show only, at most 0.35 m high, without collision.
- Five loose pieces that fly off: two stones, a plaster flake, a beam end and a roof slate. Reused for every block.

## 5. Surfaces

Two materials for all houses: one solid and one for glass.

- **Recommended: stacked surfaces.** Six square surfaces of 3 x 3 m, 1024 px each: stone, outer plaster, inner plaster, boards, roof cover, broken core. Each can repeat in both directions, so a pattern runs on from block to block. The grounds already work this way in the game.
- **Alternative: one shared 4096 sheet.** Simpler to load, but a surface can only repeat in one direction, so large walls show their seams.
- At 1024 px over 3 m a wall has 3.4 pixels per centimetre: enough at a few metres, soft at arm's length. Window frames, shutters and stones at the corners are modelled, and carry the close view.
- Colour comes from a tint per house, not from more textures. Slate and shingles need two surfaces if both are wanted; that makes seven.

## 6. Limits

Set by the game's performance session, to be confirmed with the grey blocks. Near level: wall and corner 300 triangles, floor 150, window or door 600, stairs and roof 500; a damaged block may have half as many again. The single slates and stones in the style pictures are far above this, so in the finished blocks they become textures with a modelled edge.

## Decisions for the owner

1. Is this the right look, or should it be rougher, richer or poorer?
2. Both slate and shingles, or only slate?
3. A new clip for climbing through windows?
