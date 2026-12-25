# Orders from the game

Written by the Game03 orchestrator session. Reports go in `docs/reports.md`, on your own branch: what is done, the commit, checks run and
their results, what is missing. The orchestrator reads them on GitHub and merges into `main` when the owner says yes.

How to start: read `AGENTS.md`, this file (`git fetch`, then `git show origin/main:docs/orders.md`) and the handover note on your branch.
**One session works at a time**, in the order below. Start only when the owner tells you to. Push to your own branch, never to `main`.

## 1. Houses: `feat/buildings`, note `docs/handover-buildings.md`

The game stands ready for these; nothing else comes before them.

1. The missing blocks: `inner_wall`, `inner_door`, `gate`, `gatestep`, `rail_end`, `floor_open`, `floor_landing`, and `floor` and `rail`
   in the game's sizes.
2. The table from the game's names to nodes. Prove it with one test house on the houses page.
3. Far versions, about 40 triangles for a wall and the rest in proportion.
4. The release package `building.village` with manifest and validation. Bring `main` in first.
5. Short notes for the game: how to lay the surfaces on its own broken shapes, and what the material costs on a MacBook Air M1.

Not now: cut pieces and the trial wall. Push, write the report, then stop.

## 2. Helicopter: `feat/vehicle-helicopter`, note `docs/handover-vehicles.md`

1. The burnt-out wreck, within the wreck budget. The owner said to do it without asking for approval on the way.
2. Bring `main` in, run all checks, push, write the report.
3. Show the owner the whole helicopter. The merge into `main` needs their yes.

## 3. Characters: `feat/rebels`, note `docs/handover-characters.md`

1. Bring `main` in. Rebuild `rebel_vest` and `rebel_jacket`, and check both with the helmet hidden.
2. Finish the reviews, push, write the report.
3. Show the owner all three rebels. The merge into `main` needs their yes.

Later, not now: the shiny hair on `rugged_operator`, class guns with sights, and models and animations for the class tools.

## Known, no action

`validate --strict` warns that `sounds.radio` is 323 s long against a budget of 300 s.
