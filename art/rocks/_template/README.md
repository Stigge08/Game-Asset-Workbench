# Rock template

Shared code for all loose rocks in `art/rocks/`. Version in `template.json`. Format: docs/environment-contract.md §3.

`rock.py` models rocks as distance fields, so cracks and beds can be cut in without breaking the mesh:

- `cuts()`: the solid left after breaking along planes.
- `beds()`: layers that stand out or lie back.
- `blocks()`: upright joints that set blocks back by different amounts.
- `build()`: meshes each variant, makes its levels, and takes normals and occlusion from the full-detail rock. It also makes the collision hulls.

## New family

1. Create `art/rocks/<name>/rock.json` (variants with `kind`, `seed`, `size`, `baseDepth`, `triangles`) and `scripts/build.py` with one distance function per kind.
2. `blender -b --factory-startup --python art/rocks/<name>/scripts/build.py -- art/rocks/<name>/rock.json` (add `--only a,b` to try single variants; a full build is needed before export).
3. `npm run rock:export -- art/rocks/<name>`, then `npm run validate`.
4. Look at them in `/env.html?view=foot`, `rocks`, `boulder`, `outcrop` and `rocklods`.

## Changelog

- **1.0.0** (2026-12-23): first version, used by `rock.valley`.
