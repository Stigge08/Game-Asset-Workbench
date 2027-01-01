# Environment asset contract

**Status: draft · Manifest version: 1**

Ground textures, trees, rocks and plants. The [asset contract](asset-contract.md) still applies for units (metres), axes (+Y up, +Z front), versions and compression. This document adds what is specific to environment packages.

## 1. Package types

| Type | ID example | Folder | Holds |
|---|---|---|---|
| `ground` | `ground.meadow` | `art/ground/<name>/export/` | One seamless texture set |
| `tree` | `tree.spruce` | `art/trees/<name>/export/` | Every variant and LOD of one species |
| `rock` | `rock.valley` | `art/rocks/<name>/export/` | Every size and LOD of one rock family |
| `plant` | `plant.valley` | `art/plants/<name>/export/` | All bushes and ground plants of one landscape, with every LOD |

## 2. Ground textures

| File | Channels | Colour space |
|---|---|---|
| `<name>_albedo.ktx2` | RGB base colour | sRGB |
| `<name>_normal.ktx2` | tangent-space normal, +Y up (OpenGL, the glTF and three.js convention) | linear |
| `<name>_arh.ktx2` | R ambient occlusion, G roughness, B height | linear |

- **Packing:** R and G are where three.js reads `aoMap` and `roughnessMap`, so one texture serves both. B is height, for blending between grounds. Keep `metalness` at 0, because three.js would read `metalnessMap` from B.
- **Texture arrays:** Game03 stacks grounds in one array per map, so every ground uses the same packing, encoding and size: `albedo` ETC1S and `normal` UASTC at 2048 px, `arh` UASTC at 1024 px. Rock and meadow need that size. Other grounds may be authored at half size; they then form a second array, or the game joins them with mip 1 of the large ones.
- **Shine:** multiply direct specular on grass by about 0.3, as on needles. Otherwise a meadow turns pale grey when looking toward the sun. Rock, mud and wet ground keep theirs.
- **Weather:** no snow or wetness is baked in. The game adds both in its shader.
- **Tile size:** `tileMetres` in the manifest is the ground distance one repeat covers. UV = world position / `tileMetres`.
- **Height:** 0 to 1 spans `heightRangeMetres`. Slow undulation is removed; it belongs to the terrain mesh.
- **Orientation:** the textures are stored top row first, as in glTF: V runs down the image, while the normal map's green points up the image. In three.js, set `normalScale` to (1, −1) on a plain mesh, as `GLTFLoader` does. Without it, light and shadow on the bumps are swapped along V. (Corrected 2026-12-23; the texture files did not change.)
- **Repetition:** large-scale brightness is evened out in the texture. Without large-scale variation in the terrain shader, a ground looks flat beyond a few metres. `dressGround()` in [env.ts](../workbench/src/env.ts) is the reference: world-space noise at about 20, 4 and 2 m that shifts the colour between lush and dry by roughly ±10% and roughness by ±0.05.

### Rock on slopes and cliffs

`ground.rock` covers steep terrain, outcrops and cliffs. `dressRock()` in [env.ts](../workbench/src/env.ts) is the reference shader:

- **Projection:** world-space, on the two world planes each point faces most. The second plane is only sampled near a change of plane. Image up points up on walls.
- **Change of plane:** the surface with the higher `arh` height wins, so joints meet instead of fading through each other. The same rule suits the border between rock and meadow.
- **Large layer:** the same normal and `arh` maps are sampled again at 4.3 times the size. They add beds and ledges of 1 to 4 m, and shading that does not follow the 5 m repeat. Most points need five samples in all, and ten near a change of plane.
- **Repeats:** the texture position drifts by up to 1.3 m sideways and 1.9 m in height, over about 8 to 20 m. Without it the 5 m tile shows as rows on a flat wall. It costs no extra texture samples.
- **Occlusion on sunlight:** direct light is multiplied by `0.5 + 0.5 × AO`, because joints are too narrow for the shadow map.
- **Distance:** world noise at about 17, 5 and 2 m shifts brightness by roughly ±18%, and dark water marks run down the walls.
- **Measured in Game03 (0.3.0, M1 Air, 2020 x 1312, 2026-12-23):** 11.6 to 12.4 ms of GPU time a frame close to a cliff, about the same as its earlier noise rock. Flicker when the camera turns half a pixel is 8 to 20% higher in two distant views; not yet judged by eye in motion.
- **Changes Game03 made:** it uses the texture as a difference from `meanAlbedoLinear`, so the land keeps its own colours. The small layer fades out at 110 to 150 m, and the large layer drops to a quarter between 90 and 260 m, because its repeat showed as rows on distant cliffs. The up direction is weighted 0.72, so leaning walls keep level beds.

## 3. Trees, rocks and plants

### File and node layout

One GLB holds all variants and LODs of a package, so textures are downloaded and uploaded once. Nodes are named `<name>_<variant>_lod<n>` (`spruce_a_lod0`) and `<name>_<variant>_impostor`. Each node has an identity transform, so its geometry can go straight into an instanced mesh.

- **Origin:** at ground level on the trunk or rock centre. Geometry continues below the origin by `baseDepth` metres so it sits on slopes.
- **Materials:** rocks 1; trees 2 (`<name>_bark`, `<name>_leaves`), plus one impostor material that is only drawn far away.
- **Leaves:** alpha test (`MASK`), never blending. Cards are cut close to the leaf outline. Normals are bent outward from the crown.
- **Leaf coverage:** each mip's alpha is scaled so that the share above 0.5 stays the same. Trees do not thin out with distance, and the game should not add its own correction.
- **Units and size:** the manifest states `units`, and `variants[].bounds` gives the full-detail box in metres.

### Loose rocks

`rock.valley` holds three boulders, three stones and one cliff piece in one GLB of about 0.4 MB.

- **No textures and no UVs.** `surface.ground` names the ground package that colours them, with the same world-space projection as cliffs (`dressRock()` in [env.ts](../workbench/src/env.ts)). They match the cliff behind them and cost no texture memory. Include the instance matrix in the world position when instancing.
- **`COLOR_0`:** occlusion as one grey value, multiplied into the base colour.
- **`variants[].kind`:** `boulder`, `cliff` or `stone`; it decides the triangle limits.
- **`variants[].baseDepth`:** set per rock, because a stone of 0.4 m cannot reach as deep as a cliff piece. The underside is open: sink rocks into the ground, never tip them over.
- **Normals** of every level come from the full-detail rock, so light does not jump at a switch.
- **Cliff piece:** its front faces +Z. Put its back against or into a slope. Two pieces turned a little differently hide that they are the same.
- **Placing:** turn freely about Y, scale 0.7 to 1.3. The pattern comes from the world position, so copies do not look alike.

### Bushes and ground plants

`plant.valley` holds every bush and ground plant in one GLB, so a game can draw them all together.

- **One material, one vertex layout.** Every mesh has `POSITION`, `NORMAL`, `TEXCOORD_0`, `COLOR_0` and `_WIND`, and uses `<name>_leaves`, stems included. All plants fit one batch or one instanced draw per mesh. Use the leaf shader of the trees (`dress()` in [env.ts](../workbench/src/env.ts)); `_WIND` is already scaled down for small plants.
- **`variants[].kind`:** `bush` has three levels and `ground` two. A bush's last level is two upright crossed cards that need no turning toward the camera. `COLOR_0` holds the shade inside the plant.
- **`variants[].shadow`:** a closed shape of under 100 triangles that casts a bush's shadow. Draw it in the shadow pass only, and let no leaf mesh cast. Ground plants cast no shadow.
- **`screenHeightMin`:** as for trees, at 62°. Juniper: near to about 15 m, middle to 45 m, far to 145 m. Fern: near to about 8 m, middle to 32 m. Fade out below the last value.
- **Placing:** turn freely about Y, scale 0.8 to 1.2. Origins are at ground level, and stems reach `baseDepth` below it. No collision: players walk through.

### Wind data

The vertex attribute `_WIND` holds four normalised 8-bit channels. three.js exposes it as `geometry.attributes._wind`. It is not `COLOR_0`, because three.js multiplies that into the base colour.

| Channel | Meaning |
|---|---|
| R | trunk bend: 0 at the ground, 1 at the top |
| G | branch bend: 0 at the trunk, 1 at the branch tip |
| B | leaf flutter: 0 on wood, up to 1 at leaf tips |
| A | phase, one random value per branch, so branches do not move together |

### Leaf material in the game

A plain glTF material draws the leaves with the right coverage. `dress()` in [env.ts](../workbench/src/env.ts) is the reference shader. It adds:

- **Alpha to coverage:** needs multisampling (MSAA). It cuts at alpha 0.5, smoothed over at most one pixel. Keep the edge steep (`fwidth` capped at 0.15), or sky leaks through distant crowns.
- **Little shine:** direct specular light is multiplied by 0.3. A flat card reflects like a sheet and turns grey; needles scatter the light.
- **No normal flip on back faces:** crown normals point outward on both sides of a card.
- **Light through the needles** when looking toward the sun.
- **`COLOR_0`:** shade inside the crown, multiplied into the base colour. glTF loaders do this by default.

Small-scale contact shade is already multiplied into the base colour, so trees have no occlusion texture.

### Impostor

`variants[].impostor` lists `node`, `triangles` and `views`. The node is one upright card at the tree's origin. Its material `<name>_impostor` uses an atlas with one column per view and one row per variant.

- View `k` is the tree seen from the direction `(sin a, cos a)` in x and z, where `a = k × 360° / views`. UVs cover view 0; add `k / views` to U.
- The card must turn about Y to face the camera, and pick the view nearest to the camera direction in the tree's own frame, so each tree's rotation still counts. `dressImpostor()` in [env.ts](../workbench/src/env.ts) does both, also for instanced meshes.
- The normal map is in the card's own frame.
- **No light in the colour:** the base colour holds only the material (and the needles' own contact shade), so sun, moon and lightning can light it.
- **Shade and depth:** `occlusionTexture` holds crown shade in R; multiply it into the base colour, as `COLOR_0` on the detailed trees. B is depth: 0.5 is the card, 0 and 1 are `depthRange` metres behind and in front of it. three.js uses R only for ambient light by default.
- Its atlas row, card `width` and `height`, `viewStepDegrees`, `firstView` and `viewOrder` are in the manifest.
- Alpha is tested at 0.5, like the leaves; its mips keep coverage too.
- **Self-shadow:** a detailed crown shades part of itself, a flat card does not. `dressImpostor()` multiplies direct light by 0.25 to 0.85 along the crown shade, and sky light by 1.85. Without it the far trees are lighter and yellower than the near ones. If the game draws no shadows on LOD2, give LOD2 the same factor.
- The impostor has no wind and casts no shadow in the workbench.

### Advice for the game

- Scale `screenHeightMin` by the current field of view, so a scope brings back the detailed model.
- `screenHeightMin` for trees is set for Game03's 62° view: LOD0 to about 25 m, LOD1 to 60 m, LOD2 to 140 m, for a 17 m tree.
- Fade between levels with dither over 15–20 m. The workbench shows each level on its own and does not fade.
- Fade tree shadows out before about 180 m. Beyond that they break into dashes.

### LODs and collision

- `variants[].lods[]` lists `node`, `triangles` and `screenHeightMin` (the fraction of the viewport height, as for characters). LODs keep outline, colour and brightness.
- For trees, a LOD is used while the tree is at least `screenHeightMin` tall on screen. Below the last LOD's value the impostor takes over. `scripts/match-lods.mjs` measures the match on both sides of a switch.
- `variants[].collision` is a list of simple shapes in metres in the asset's frame: `capsule` (`from`, `to`, `radius`), `sphere` (`center`, `radius`), `box` (`center`, `halfExtents`) or `hull` (`points`, a convex hull). Rocks use a hull or a few boxes, never a triangle mesh.

### Triangle limits

Tree limits are Game03's request of 2026-12-23. All of them are estimates until Game03 has measured real packages on the MacBook Air M1. All rocks and plants in view together, without trees, may use 1 ms of GPU time and 100,000 triangles including shadows. A limit of 15 draw calls for them is provisional. All environment textures share about 100 MB of GPU memory. Overdraw costs more than triangles: keep cards tight.

| Asset | LOD0 | LOD1 | LOD2 | Impostor |
|---|---|---|---|---|
| Tree | 7,000 | 2,000 | 600 | 2 |
| Boulder, cliff piece | 3,000 | 800 | 100 | — |
| Stone | 600 | 100 | — | — |
| Bush | 600 | 150 | 8 | — |
| Ground plant | 200 | 60 | — | — |

## 4. Props a player can use (planned)

No prop exists yet and Game03 cannot open or pick anything up yet. These conventions, asked for by Game03 on 2026-12-23, make later props ready for it.

- **`use` node:** an empty where the hand should go on anything a player opens or picks up: doors, hatches, crates, ammunition boxes, ladders. Its +Z points at the player.
- **Moving parts:** each is its own named node with its pivot on the hinge or slide.
- **Travel:** the manifest says how far each part turns (degrees) or slides (metres), and about which axis.
- **Vaultable walls and fences:** straight tops that match the traversal standards in the [asset contract](asset-contract.md): 0.50 m high and 0.25 m deep, or 1.00 m high and 0.30 m deep.
- **Phones:** the game may also run on phones, so every asset needs a light last level and must still look right with the first texture mip dropped.

## 5. Effects (draft)

Asked for by Game03 on 2026-12-23. The whole set should stay within about 25 MB of GPU memory. Nothing has shipped yet, so channels can still change.

| Type | ID example | Folder | Holds |
|---|---|---|---|
| `effect` | `effect.explosion` | `art/effects/<name>/export/` | One flipbook: one or two textures and a manifest |

### Flipbooks

| File | Channels | Colour space |
|---|---|---|
| `<name>_light.ktx2` | R lit from the right, G from the left, B from above, A coverage (alpha) | linear |
| `<name>_heat.ktx2` | R heat | linear |

- **Frames:** in rows from the top left. The manifest gives `columns`, `rows`, `frames`, `fps` and `loop`. Every frame has an empty border, so neighbours do not bleed in the smaller mips.
- **Playback:** `duration` is the length in seconds. If `frameStarts` is present, frame i starts at `frameStarts[i]` seconds and the rate falls over time, so blast smoke lingers. Otherwise the rate is `fps`. Blend each frame into the next.
- **No light baked in:** the light channels say how much of a light from that side reaches the viewer. Weight them with the sun's direction in the sprite's own frame, add sky light from their average, and multiply by the smoke colour. For light from below, use the smaller of right and left.
- **Alpha:** the light channels are already multiplied by coverage (premultiplied). Blend with `ONE, ONE_MINUS_SRC_ALPHA`.
- **Colour conversion:** if the card is blended after tone mapping and sRGB conversion (the normal three.js path without post-processing), divide the lit smoke by coverage, convert it, then multiply by coverage again. Converting the premultiplied value gives thin smoke bright rims. In a linear HDR buffer, write the value as it is. Clamp the tone-mapped colour at 0 before the sRGB conversion, because three.js's neutral tone mapping can return tiny negative values.
- **Heat:** 0 to 1. The game turns it into colour (dark red, orange, yellow-white) and adds it on top, so bloom and night use the same texture. Raise the card's alpha where the flame is bright, so it hides the sky behind it; flame that is only added turns pink by day. `workbench/src/effects.ts` holds the reference shader.
- **One layout:** every flipbook has 8 x 8 frames of 192 px (1536 x 1536), so all of them can be layers of one texture array. Five take about 24 MB.
- **Only one texture:** a film may leave out the texture that nobody reads. Flames of a wildfire (`fire_front`, `fire_tree`) have only `heat`; `smoke_wild` has only `light` and its `heatEndFrame` is 0. `files.textures` lists what there is. So the place of a film among the light textures is not always its place among the heat textures.
- **Frames that are not square:** if `heightMetres` is there, the frame is `sizeMetres` wide and `heightMetres` high, squeezed into the same 192 x 192 pixels. Stretch the card back. That gives low and tall flames twice the detail for the same memory. Without it the frame is square.
- **Direction:** right in the image is +U. Up is toward the top row, and V runs down, because files store the top row first. If the game spins a card, it turns the light direction the other way.
- **Size and origin:** `sizeMetres` is the side of the whole frame and stays the same from first to last frame. `origin` is the point in the frame that sits on the ground or at the muzzle.
- **Tight cards:** `bounds` lists the used part of each frame (left, top, right, bottom, from 0 to 1). Shrink the card to it: empty space costs as much as smoke. Game03 measured on 2026-12-23 that all smoke and fire together may cover about two full screens on the M1, so an explosion is one or two cards.
- **Heat:** after `heatEndFrame` there is no fire left, and the game can skip that part of the shader.
