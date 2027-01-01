# Effect template

Shared code for every flipbook in `art/effects/`. Version in `template.json`. Format: docs/environment-contract.md §5.

- `gas.mjs` with `gas.js`: our own gas solver for fire, smoke, dust and blasts. It runs on the graphics card in a headless Chrome (WebGPU), works out the light from right, left and above plus coverage and heat for every frame, adds drops and clods, and writes the sheets and `report.json` to the effect's `source/` folder (not in git). About two minutes for a film at full detail, half a minute as a preview. Set `CHROME` if Chrome is somewhere else.
- `look.mjs`: pictures of the result in the game's colours, and with `--film` a moving one.

## New effect

1. Create `effect.json` and `scripts/sources.mjs`. The default export gives the burning or smoking balls at any time. `shape()` trims the edges; its last argument says if it is the heat. `particles()`, if it is there, lists drops and clods that fly and fall. Copy the nearest existing effect.
2. `node art/effects/_template/gas.mjs art/effects/<name> --preview`, then `node art/effects/_template/look.mjs art/effects/<name>`, and look at `source/review.png` and `source/scene.png`. `--reuse-sim` keeps the simulation when only `look`, `shape()` or `particles()` changed.
3. Run it without `--preview`, then `npm run effect:encode -- art/effects/<name>` and `npm run validate`.
4. Look at it in `/effects.html?effect=<name>`, by day and night.

In the report, `loopStep` near 1 means that a loop has no jump, and `cutAtEdge` near 0 that nothing is cut off.

## Settings in effect.json

| Setting | Meaning |
|---|---|
| `kind` | `flame` (heat only), `smoke` (light only) or `both` |
| `columns`, `rows`, `framePixels` | Keep 8, 8 and 192, so every effect fits one texture array |
| `fps`, `loop`, `sizeMetres`, `heightMetres`, `groundOffset` | Playback speed, looping, width and (if not square) height of the frame, height of the ground above its lower edge |
| `fastFrames`, `fpsEnd` | After `fastFrames` the rate eases down to `fpsEnd`, so smoke lingers |
| `warmup`, `overlap` | For loops: frames to skip at the start, and frames blended from the end into the start |
| `simBox`, `sim.cell`, `sim.steps`, `sim.pressure` | Simulated space (m), size of a cell (m), steps per frame, rounds of pressure per step |
| `sim.buoyancy`, `sim.weight`, `sim.drag`, `sim.vorticity` | Lift of hot gas, fall of heavy spray, air resistance, curl |
| `sim.turbulence`, `turbulenceSize`, `stirHot` | Uneven air, its size (m), and 1 to stir only what is hot |
| `sim.burn`, `edge`, `heat`, `tMax`, `cool`, `expand` | How fast fuel burns, how much of that away from the edge, heat it gives, highest heat, cooling, swelling |
| `sim.smoke`, `smokeFade`, `smokeThin` | Smoke from burning, its fading, and how the thin parts vanish with height |
| `look.white`, `gamma`, `cut`, `tLow`, `tHigh`, `soot` | Which share of the picture is hottest, contrast of the fire, where flame stops, heat that glows, how flames hide those behind |
| `look.smokeThick`, `haze`, `contrast`, `smokeColour` | Thickness of the smoke, haze to remove, above 1 darkens the hollows, linear colour |
| `sim.ageing` | `{ from, to, vorticity, turbulence, turbulenceSize, stirHot, blend }`: what these values change to between two moments (s), so small curls melt (`blend`) and large ones take over |
| `look.bleed` | Glow that spreads inside a fireball, in pixels |
| `look.shade`, `gravity` | How drops shade one another, how fast they fall (9.81; more for a large burst shown in a short film) |
| `scene`, `sceneSize` | Cards that `look.mjs` sets together for the review |

## Changelog

- **2.0.0** (2027-01-01): every effect is made with our own gas solver. Films that play once, gas thrown sideways, and drops that shade one another. The Blender script `fx.py` is gone; version 1.1.0 in git still has it.
- **1.1.0** (2027-01-01): own gas solver (`gas.mjs`, `gas.js`, `look.mjs`), films with one texture, frames that are not square. Used by fire front, fire tree and wild smoke. The older effects are unchanged.
- **1.0.0** (2026-12-23): first version, used by explosion, dust ring, water burst, fire and smoke column.
