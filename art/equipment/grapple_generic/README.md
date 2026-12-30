# equipment.grapple_generic

Grappling hook for every soldier: a small air launcher used with one hand, a folding hook with three prongs, and 12 m of thin rope on a reel under the barrel. Our own design, used by both sides. The clips are in `animations.male_operator` (stage `08t_grapple`). **Stage: first pass, not yet approved.**

- **On the body:** outside of the right thigh, under the pistol, muzzle down. `npm run grapple:export` measures the thigh of every character. In 14 poses with both long guns stowed it stays clear on all of them, except lying down, where it goes up to 2 cm into a stowed rocket launcher.
- **Climbing:** a rope clamp at his belt follows him up and holds when he stops, so both hands may let go. It is the clip, sling and hook of `equipment.rappel_rope_generic`.
- **Size:** 35 cm long. Real launchers of this kind are about twice as long and weigh over 4 kg; every soldier carries this one next to two guns and a pistol, so it is smaller.

`equipment.json` holds all measures. `scripts/build.py` builds the parts in Blender, `scripts/paint.mjs` paints the textures (Node; masters in `textures_master/`).

```sh
node scripts/paint.mjs                                                                                     # textures_master/
RAW=1 "$BLENDER" -b --factory-startup --python scripts/build.py -- . 02                                    # source/, pictures, raw files
npm run grapple:export -- art/equipment/grapple_generic                                                    # export/, no Blender needed
```

How to use it is in docs/asset-contract.md, section 15. See it, and steer it yourself, at `/grapple.html` (`npm run dev`).

| Triangles | Level 0 | 1 | 2 |
|---|---|---|---|
| Launcher | 2,244 | 324 | 134 |
| Hook | 520 | 88 | 62 |
| Piece of rope (0.5 m, or 3 cm in the bends) | 16 | 10 | 6 |

One material, textures 512.

## Provenance

Meshes, textures and clips are made in this repo by our own scripts (Blender, Node, sharp). How it is used follows two manuals of the US Army (public works of the US government), as a reference only; nothing from them is traced or shipped:

- FM 90-10-1, *An Infantryman's Guide to Combat in Built-up Areas* (1993), 5-12 and 5-13: <https://archive.org/download/MManuals/UsArmyInfantrymansCombatGuideBuiltUpAeas1993_text.pdf>
- FM 3-06.11, *Combined Arms Operations in Urban Terrain* (2002), 3-10 and 3-11: <https://archive.org/download/milmanual-fm-3-06.11-combined-arms-operations-in-urban-terrain/fm_3-06.11_combined_arms_operations_in_urban_terrain.pdf>
- For the launcher, the maker's sheet of the REBS Compact Launcher: <https://hhenriksen.com/rebs-launcher-compact-launcher/>
