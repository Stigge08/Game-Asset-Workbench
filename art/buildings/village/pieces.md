# Pieces of broken blocks

Sizes sent by the Game03 session on 2026-12-25. Nothing is cut yet; the roofs come first.

Metres. Widths from left to right, heights from the bottom up. Plaster and stone are alike unless said.

| Block | Grid | Widths | Heights | Opening |
|---|---|---|---|---|
| wall, plaster/stone | 6 x 5 = 30 | 6 x 0.45 | 0.35 0.65 0.60 0.65 0.50 | |
| wall, wood | 8 x 4 = 32 | 0.375 0.375 0.30 0.30 0.30 0.30 0.375 0.375 | 0.35 0.65 1.25 0.50 | |
| window, plaster/stone | 26 | 0.375 0.375 0.60 0.60 0.375 0.375 | as the wall | two middle columns, 1.00 to 2.25 |
| window, wood | 28 | as the wooden wall | as the wooden wall | four middle columns, 1.00 to 2.25 |
| door, plaster/stone | 22 | 0.35 0.35 0.65 0.65 0.35 0.35 | 0.35 0.65 0.60 0.60 0.55 | two middle columns, 0 to 2.20 |
| door, wood | 20 | 0.35 0.35 4 x 0.325 0.35 0.35 | 0.35 0.65 1.20 0.55 | four middle columns, 0 to 2.20 |
| corner | 5 | 0.30 x 0.30 | 0.35 0.65 0.70 0.70 0.60 | |
| band | 6 | 0.45 | 0.25 | |
| gable fill, plaster/stone | 3 x 3 = 9 | 0.50 | 0.35 | |
| gable fill, wood | 5 x 3 = 15 | 0.30 | 0.35 | |
| floor | 6 x 5 = 30 | 0.45 x 0.54 seen from above (corrected: the block is 2.70 square) | 0.25 thick | |
| roof | 6 x 3 = 18 | 0.50 x 0.50 seen from above | 0.20 thick | |

- Walls, corner, band and gable are 0.30 thick. Inner wall and inner door: as the plaster ones in every material, 0.14 thick.
- At most 32 pieces to a block, openings counted.
- In plaster and stone, inner grid corners are shifted by up to 0.10 m; outer edges and openings are exact.
- Gates, stairs and eaves are whole or gone for now.

## Agreed with the Game03 session (2026-12-25)

- **Order:** after the roofs, one trial wall in stone and wood. Measure near and far, send the figures, then the owner decides the limits.
- **Mesh:** one per broken block, same origin and outer texture position as the whole one, `_PIECE` 0 to 31 per vertex: along the block's own x, then up. Triangles sorted by piece.
- **JSON:** per piece first index, count, centre and size; the shifted corners; which neighbours hold each frame, sill, lintel and shutter.
- **Far version** of each broken block: at most 150 triangles, flat edges, same piece numbers.
- **Shifted corners:** ours to choose, one pattern per block type. At most 0.10 m sideways and about a sixth of the row's height up or down; edges and openings exact. Collision uses the straight grid.
- **Frame, sill, lintel, shutters** take the unused numbers of the opening and go with the first neighbour that held them. The door leaf is its own mesh and goes with the frame.
- **Quoin and trim** use the corner's five numbers. **Joint** is one piece.
- **Whole or gone:** gable_l, gable_r, floor_stairs, stairs, gates, eaves, and the chimney with the roof block it stands on. Foot and outside steps do not break.
- **Proposed near limits, not approved by the owner yet:** wall 700, window 900, door 700, floor 500, roof 500 triangles.
- The game's side: `shared/houses.js` (gridFor, gridOf), `public/js/render/breaks.js` and `houses.js` in Game03's main (5fb5b9e).
