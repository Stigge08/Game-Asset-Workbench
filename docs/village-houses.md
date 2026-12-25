# Village houses in the game

For whoever puts `building.village` into Game03. The format is in the [asset contract](asset-contract.md), section 11; how the
blocks are made is in `art/buildings/village/README.md`. Working example: `/houses.html?set=game`, which builds the game's own 19
village houses from the package.

## 1. What to load

| File | Size | When |
|---|---|---|
| `village_blocks.glb` | about 0.46 MB, meshopt | first |
| `table.json`, `leaves.json` | 6 KB | first |
| `textures/*_albedo.ktx2` | 1.2 MB | with the blocks: the houses can be shown now |
| `textures/*_arh.ktx2`, `*_normal.ktx2` | 1.7 MB and 6.9 MB | after that; until then use the far material on every block |

Stack the six files of each map into one texture array, in the order of `surfaces` in the manifest (`stack()` in `houses.ts`). The
three arrays take 18 MB on the graphics card.

## 2. From the game's names to nodes

`table.json` lists the nodes for every kind in `KIT`. [house-table.ts](../workbench/src/house-table.ts) reads it in 30 lines: copy
`nodesOf()`. Its input is the house, the block and the place from `spot()`; its output is nodes with matrices in the house's frame.
What to know:

- **Some kinds give more than one node.** The game has no name for the roof's ends, the dressed corner stones or the beam joints, so
  they come with `roof`, `eaves`, `ridge` and `corner` where the table's `when` applies.
- **`corner` has three cases:** a corner of the house, a post in the run of a wall, and a post between inner walls.
- **`doorstep`** picks the flight whose number of treads fits the drop, then scales its height by at most about a quarter. The treads'
  middles lie on the game's slope, so feet and steps agree. Drops under 0.3 m scale more; the game places no step there.
- **`gatestep`** is scaled by `h` as the game does. **`base` is not:** when `h` is over 1.5, a second one goes 1.5 m lower.
- **Doors** have no leaf, as in the game. `extras.door_leaf` places one if you want it; it needs its own solid part.
- **`extras.chimney`** is only drawn. Put one on plaster and stone houses.

## 3. The material

Copy from [houses.ts](../workbench/src/houses.ts): `LOOKS`, `table()`, `stack()`, `HEAD`, `COLOUR`, `NORMAL` and `material()`.
Everything is one material plus one for glass. The look (plaster 0, stone 1, boards 2, the same numbers as the house's `m`) is an
instanced attribute called `look`, so each node stays one draw call for all houses.

- `COLOR_0` is data. Turn `vertexColors` off and read it as the attribute `color`.
- The game's own light and shadow code can stay. The material sets the colour, the roughness, the normal and one factor for
  indirect light (`houseAo`).
- Keep the shadow bias under about 1 cm: the roof's boards and the bed above them are only 2.5 cm apart. Let front faces cast
  the shadow (`shadowSide: FrontSide`).
- Weathering is measured from world height 0 in `houses.ts` (`vWorld.y`). In the game subtract the house's ground level, or all
  damp and moss ends up at the wrong height.

## 4. Near and far

Switch a whole house at once, 30 m from its outer wall (`farFromMetres`). Far blocks use the same surfaces and places, and the cheap
material (`HOUSE_FAR`): one texture read instead of three. Measured on sunlit wall and roof patches at that distance, the brightness
differs by at most 9%.

Let the **far blocks throw the shadows of all houses**, near ones too. `houses.html` does this, and in the still pictures compared no difference was visible.

| The 19 houses, everything drawn, shadows included | Triangles |
|---|---|
| All near, near blocks as shadows | 1,008,000 |
| Near under 30 m, far beyond, far blocks as shadows | 287,000 to 421,000 on the ground, depending on where one stands |
| All far | 192,000 |

The page leaves out nothing. The game skips houses out of sight and out of the shadow's reach, so its numbers will be lower. Inner walls,
stairs and railings of a far house can be left out too.

Draw calls: 120 to 160 here, because near, far and shadow are separate meshes for each node. If that is too many, join each far house into
one mesh. This has not been tried.

## 5. What it costs

GPU time for a whole frame at 2560 x 1600 on a GeForce GTX 1070. **Nothing has been measured on a MacBook Air M1.** Use the relations, not the
numbers.

| Material on every block | House front | Inside a room |
|---|---|---|
| Plain colour, no textures | 4.7 ms | 4.5 ms |
| Far (`HOUSE_FAR`) | 7.4 ms | 8.4 ms |
| Near with two octaves of noise (`HOUSE_LEAN`) | 7.0 ms | 8.9 ms |
| Near, as shown | 11.1 ms | 13.4 ms |

- **The noise costs more than the textures.** `hSum` is four octaves of computed noise and is called up to about ten times a pixel. Halving the
  octaves takes away 4 ms of the 6 to 9 ms the material adds. The weathering gets slightly smoother.
- **On the M1 start with `HOUSE_LEAN` near and `HOUSE_FAR` beyond 30 m.** Turn the full version on only after measuring.
- **Texture reads per pixel:** 3 near, 6 where plaster can fall off (plaster houses outside, every inner wall), 1 or 2 far.
  Anisotropy is 16 in `houses.ts`; try 4 on the M1.
- A next step, if it is still too dear: read the noise from a small tiling 3D texture, one read for each `hSum`.

## 6. The surfaces on the game's own broken shapes

This is advice from reading `breaks.js`. It has not been tried in the game. The broken shapes can use the same material if each vertex has
`TEXCOORD_0`, `COLOR_0`, `_SURFACE` and the instance's `look`.

| Face | `_SURFACE` | `TEXCOORD_0`, in the block's own frame | `COLOR_0` (R, G, B, A) |
|---|---|---|---|
| Wall, outside | 0 | `u = x / 3 + 0.5`, `v = y / 3` | 1, 0, 0.3, 1 |
| Wall, inside | 1 | `u = -x / 3 + 0.5`, `v = y / 3` | 1, 1, 0.3, 1 |
| The break itself | 4 | see below | 0.8, 0 outside or 1 inside, 0.3, 1 |
| Floor, top | 10 | `u = x / 3`, `v = -z / 3 + 0.21` | 1, 1, 0.5, 1 |
| Floor and roof, underside | 2 | one board's width across the grain | 0.8, 1, 0.3, 1 |
| Roof, top | 11 | `u = (x + 1.5) / 3`, `v = r / 3`, where `r` is the plan distance up from the block's lower edge | 1, 0, 0.5, 1 |

- **Same scale, same start:** with these numbers a wall that breaks keeps every stone and board where it was. They follow from how the
  whole blocks are laid out (3 m to a tile, half a tile on for walls).
- **The break:** take the largest part of the face's normal and use the other two axes, divided by 3 m. A break is rough and small, so
  the change of direction does not show. No need for three blended projections.
- **Boards houses:** a break through boards is wood, not rubble: surface 2 with `u` across one board and `v` along the length.
- **Plaster drawn back from the break:** the material already lets plaster fall where wear (B) is high. Raise B to 0.9 on the vertices
  at the break and leave 0.3 on the others; the stone under it then shows in an uneven rim, without a second layer of geometry.
- **Loose pieces:** hold the weathering still by passing the place where the piece came from, not where it is now; otherwise stains
  swim over it as it falls. Door leaves do the same (`_SURFACE` + 16).
