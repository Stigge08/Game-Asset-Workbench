# Effect template

Shared code for every flipbook in `art/effects/`. Version in `template.json`. Format: docs/environment-contract.md §5.

`fx.py` provides:

- `blob()`: a ball that gives off burning gas, smoke, dust or spray between two frames.
- `spray()`: clouds of water or dirt on ballistic paths that rise, stall and fall back.
- `turbulence()`: uneven air, so a plume does not stand still.
- `drops()`: droplets or clods that fly out and fall, drawn as short streaks.
- `finish()`: simulates in Blender (Mantaflow), works out the light from right, left and above plus coverage and heat for every frame, and writes the sheets, two review pictures and `report.json` to the effect's `source/` folder (not in git).

`gas.mjs` with `gas.js` is the newer way, for fire and smoke with fine detail: our own gas solver on the graphics card, run in a headless Chrome (WebGPU). About two minutes for a film at full detail, half a minute as a preview. `look.mjs` makes pictures and a moving picture of the result in the game's colours.

## New film with the gas solver

1. Create `effect.json` with `kind` (`flame` or `smoke`) and `scripts/sources.mjs`. Its default export gives the burning or smoking balls at any time; `shape()` trims the edges. Copy the pattern of `fire_front` or `smoke_wild`.
2. `node art/effects/_template/gas.mjs art/effects/<name> --preview`, then `node art/effects/_template/look.mjs art/effects/<name>` and look at `source/review.png` and `source/scene.png`. `--reuse-sim` keeps the simulation when only `look` or `shape()` changed.
3. Run it without `--preview`, then `npm run effect:encode -- art/effects/<name>` and `npm run validate`.

A `flame` film has only heat, a `smoke` film only light. In the report, `loopStep` near 1 means the loop has no jump, and `cutAtEdge` near 0 that nothing is cut off.

## New effect with Blender

1. Create `art/effects/<name>/effect.json` and `scripts/build.py`. The script starts with `from fx import *`, places its sources and ends with `finish()`.
2. Preview: `blender -b --factory-startup --python art/effects/<name>/scripts/build.py -- art/effects/<name>/effect.json --preview`
3. Run it without `--preview`, then `npm run effect:encode -- art/effects/<name>` and `npm run validate`.
4. Look at it in `/effects.html?effect=<name>`, by day and night.

`--reuse-sim` renders again from the saved simulation, for changes that do not touch the sources or `sim`.

## Settings in effect.json

| Setting | Meaning |
|---|---|
| `columns`, `rows`, `framePixels` | Keep 8, 8 and 192, so every effect fits one texture array |
| `fps`, `loop`, `sizeMetres`, `groundOffset` | Playback speed, looping, side of the frame, height of the ground above its lower edge |
| `simResolution`, `simRoom`, `sim` | Simulation cells, simulated space against the frame, Blender domain settings |
| `fastFrames`, `fpsEnd` | After `fastFrames` the rate eases down to `fpsEnd`, so smoke lingers |
| `heatCut`, `sootHides`, `flash` | Where flame stops, how much smoke hides it, radii of the white first frames |
| `density`, `smokeColour`, `heatGamma` | Thickness, linear colour, contrast of the fire (higher is darker between the hot spots) |
| `warmup`, `overlap` | For loops: frames to skip at the start, and frames blended from the end into the start |
| `column`, `columnShift` | With `climb`: half width of a plume at foot and top, and its offset, as parts of the frame; trims wisps that hang still |
| `climb`, `smokeFrom` | How far bulges that climb the sides push the smoke (m), and the height where smoke starts (m) |
| `hazeFloor`, `topFade`, `foot`, `fadeLast` | Remove haze, ragged top, soft foot in metres, frames that thin out at the end |

## Changelog

- **1.1.0** (2027-01-01): own gas solver (`gas.mjs`, `gas.js`, `look.mjs`), films with one texture, frames that are not square. Used by fire front, fire tree and wild smoke. The older effects are unchanged.
- **1.0.0** (2026-12-23): first version, used by explosion, dust ring, water burst, fire and smoke column.
