# Game Asset Workbench

Blender → browser asset pipeline for realistic characters, weapons and vehicles. It produces versioned GLB packages for a browser game and includes a Three.js workbench to inspect them.

- **Plan:** [ASSET_PIPELINE_IMPLEMENTATION.md](ASSET_PIPELINE_IMPLEMENTATION.md)
- **Rules for agents and contributors:** [AGENTS.md](AGENTS.md)
- **Export conventions and budgets:** [docs/asset-contract.md](docs/asset-contract.md)
- **Anatomy, motion and cloth research:** [docs/character-realism-reference.md](docs/character-realism-reference.md)

## Requirements

- Node 20+
- Blender 5.3+. The default path is `/Applications/Blender.app`; override it with `BLENDER=/path/to/blender`.
- Character authoring also needs the MPFB add-on and the MakeHuman system assets. See [art/characters/rugged_operator/README.md](art/characters/rugged_operator/README.md#setup).

## Commands

| Command | What it does |
|---|---|
| `npm install` | Install dependencies. |
| `npm run dev` | Start the workbench at http://localhost:5173. It loads every `art/*/*/export/manifest.json`. |
| `npm run build` | Type-check, then build the static workbench into `workbench/dist/`. |
| `npm run typecheck` | Run TypeScript checks only. |
| `npm run validate` | Check every package against the asset contract: files, IDs, nodes, clips, markers, pairings, budgets. |
| `npm run validate -- --strict` | Also fail the run on budget warnings. Use this before a release. |
| `npm test` | Validator self-test. It runs on fixture packages, including deliberately broken ones. |
| `npm run blender -- <script.py>` | Run a Blender build stage headless. |
| `npm run optimize -- <in.glb> <out.glb> [--tex 2048]` | Turn a raw Blender export into a runtime GLB: meshopt, KTX2, quantize. |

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
  characters/<name>/scripts/   numbered Blender stages (01_body.py …), common.py
  characters/<name>/export/    runtime package: GLBs + manifest.json (committed)
  characters/<name>/source/    stage .blend files (gitignored)
  characters/<name>/renders/   review renders + measurement reports (gitignored)
  weapons/  vehicles/
docs/        asset contract, realism reference
scripts/     validate.ts, optimize.ts, blender.ts, validate.test.ts
workbench/   Vite + TypeScript + Three.js viewer
```

## Releasing a package

1. Re-run the export stage.
2. Bump the version in `manifest.json` (asset-contract §2).
3. Run `npm run validate -- --strict` and `npm test`.
4. Check the package in the workbench.
5. Load the package in a clean scene outside the workbench and record the checks run in the release notes.
