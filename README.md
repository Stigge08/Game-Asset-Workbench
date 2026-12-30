# Game Asset Workbench

Blender → browser asset pipeline for realistic characters, weapons and vehicles. It produces versioned GLB packages for a browser game and includes a Three.js workbench to inspect them.

- **Plan:** [ASSET_PIPELINE_IMPLEMENTATION.md](ASSET_PIPELINE_IMPLEMENTATION.md)
- **Rules for agents and contributors:** [AGENTS.md](AGENTS.md)
- **Export conventions and budgets:** [docs/asset-contract.md](docs/asset-contract.md)
- **Anatomy, motion and cloth research:** [docs/character-realism-reference.md](docs/character-realism-reference.md)
- **Using a package in a game:** [docs/integration-guide.md](docs/integration-guide.md)
- **How to build the game around these assets:** [docs/game-build-recommendations.md](docs/game-build-recommendations.md)
- **Playing a character in the workbench:** [docs/playtest.md](docs/playtest.md)
- **What was checked before each release:** [docs/release-checks.md](docs/release-checks.md)

## Requirements

- Node 20+
- Blender 5.3+. The default path is `/Applications/Blender.app`; override it with `BLENDER=/path/to/blender`.
- Character authoring also needs the MPFB add-on and the MakeHuman system assets. See [art/characters/_template/README.md](art/characters/_template/README.md#setup).

## Commands

| Command | What it does |
|---|---|
| `npm install` | Install dependencies. |
| `npm run dev` | Start the workbench at http://localhost:5173. It loads every `art/*/*/export/manifest.json`. Press **Drop in ▸** (or open `/?play`) to play the loaded character: see [docs/playtest.md](docs/playtest.md). |
| `npm run vehicle-check` | Drive the vehicle test course without a browser and check suspension, landings and steering. To drive it yourself, open `/drive.html` in the workbench. `/fly.html` flies the helicopter and `/tank.html` drives the tank and `/boat.html` takes the boats from the beach into the water. |
| `npm run build` | Type-check, then build the static workbench into `workbench/dist/`. |
| `npm run typecheck` | Run TypeScript checks only. |
| `npm run validate` | Check every package against the asset contract: files, IDs, nodes, clips, markers, pairings, budgets. |
| `npm run validate -- --strict` | Also fail the run on budget warnings. Use this before a release. |
| `npm test` | Validator self-test. It runs on fixture packages, including deliberately broken ones. |
| `npm run blender -- <script.py>` | Run a Blender build stage headless. |
| `npm run optimize -- <in.glb> <out.glb> [--tex 2048]` | Turn a raw Blender export into a runtime GLB: meshopt, KTX2, quantize. |
| `npm run publish:packages [-- <id>]` | Validate strictly, then copy each package to `release/packages/<id>/<version>/` with the contract, the integration guide and checksums. A published version is never overwritten. |
| `npm run integration` | Start the independent integration scene at http://localhost:5180. It loads only `release/`, at the versions in `integration/packages.json`, and runs the handoff checks. |
| `npm run integration:build` | Type-check and build the integration scene into `integration/dist/` (with the release inside). |

## Storage policy

Large authoring files stay **out of git** (see `.gitignore`). They are rebuilt from the stage scripts:

- `.blend` files
- 4K master textures
- bake meshes
- caches
- review renders

Git holds the scripts, the docs and the small runtime exports under `art/**/export/`. Back up `art/**/source/` yourself, for example with Time Machine or a cloud drive.

## Layout

```text
art/
  characters/_template/        humanoid template: stages/ (01_body.py …, common.py), README
  characters/<name>/export/    runtime package: GLBs + manifest.json (committed)
  characters/<name>/source/    stage .blend files (gitignored)
  characters/<name>/renders/   review renders + measurement reports (gitignored)
  animations/<class>/export/   shared clip package per body class (written by its reference character)
  weapons/
  vehicles/_template/          shared vehicle scripts
  vehicles/attack_heli_generic/  attack helicopter: scripts, spec, export
  vehicles/attack_heli_generic_wreck/  its burnt-out version: spec, export (built with the helicopter's scripts)
  vehicles/transport_heli_generic/  transport helicopter with two rotors: scripts, spec, export
  vehicles/transport_heli_generic_wreck/  its burnt-out version: spec, export
  vehicles/patrol_generic/     4x4 patrol truck: scripts, spec, export
  vehicles/patrol_generic_wreck/  its burnt-out version: spec, export (built with the truck's scripts)
docs/        asset contract, realism reference, integration guide, release checks, traversal testbed, playtest, game-build recommendations, handover
scripts/     validate.ts, optimize.ts, publish.ts, blender.ts, char.ts, validate.test.ts, shot.mjs (headless screenshots)
workbench/   Vite + TypeScript + Three.js viewer, traversal testbed and playtest (drop in and play the character)
integration/ independent scene that loads the published release like a game (no workbench code)
release/     published packages (gitignored; upload this folder)
```

## Releasing a package

1. Bump `VERSION` in the export stage (asset-contract §2) and re-run it.
2. Run `npm test` and check the package in the workbench.
3. Run `npm run publish:packages`. It validates in strict mode and refuses to overwrite a published version.
4. Point `integration/packages.json` at the new version and run `npm run integration` (or headless: `node --experimental-websocket scripts/shot.mjs "http://localhost:4180/" out --wait "document.body.dataset.done === '1'" --print "document.getElementById('report').textContent"` against `npx vite preview --config integration/vite.config.ts`).
5. Record the checks that ran, the performance table and what is still manual in [docs/release-checks.md](docs/release-checks.md).
