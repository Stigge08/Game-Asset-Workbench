# Drawing of a whole base

Shown to the owner before any block is modelled. `base.jpg` is the whole base, `details.jpg` its parts.
The drawing stands on the game's own layout: `layout.json` lists the 761 blocks that `shared/fort.js` puts in a base
(read on 27 December 2026), and the measures are those of `M` and `KIT` in `shared/houses.js`.

`npx vite --config docs/base-buildings/vite.config.ts --port 5196 --strictPort`, then `http://localhost:5196/?view=base`
(also `gate`, `bunkers`, `hangar`, `barracks`, `fuel`, `breaks`).

## The look

- Grey concrete cast in place: joints, tie holes, rain streaks under the edges, dirt at the foot. Steel parts are olive green.
- **Wall** (`rampart`, 3 x 3.7 x 0.5 m): heavy foot, sunk panel between two ribs, a coping on top.
- **It breaks** along the game's own lines, in 20 pieces for each 3 m of wall, and shows bent steel bars and rubble.
- **Bunkers:** steel flaps propped open over the windows, a steel lintel over the wide slot, a steel door.
- **Fuel** (one block, 2.4 x 2.4 x 2.3 m): a tank on two supports in a concrete tray, with its own pump and hose.
- **Barracks and hangar:** the same walls, with painted names.

## New to the game, only if it wants them

These are in the drawing but not in the game's kit, so they need a word from the game before they are built:

- posts with yellow and black bands and a lamp at each gate, and a steel gate slid open behind the wall;
- a yellow ring, 8.1 m across, round each H (it reaches past the block's 3 m);
- two air units on the roof of the barracks.
