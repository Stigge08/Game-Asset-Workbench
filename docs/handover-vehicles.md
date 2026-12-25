# Handover: vehicles

State on 2026-12-25, branch `feat/vehicle-helicopter` (worktree `C:\GitClones\Game Asset Workbench-vehicle`). The work is finished and pushed. It waits for the owner's yes before it goes into `main`.

## Finished

| Asset | State |
|---|---|
| Patrol truck 0.2.0 and its wreck 0.1.0 | in `main` |
| Attack helicopter 0.1.0 | on this branch: shape, seats, exterior, cockpits, textures, four detail levels, about 3 MB |
| Its burnt-out wreck 0.1.0 | on this branch: nine loose parts, three detail levels, 2.3 MB |
| Vehicle template 1.4.0 | on this branch; optional `texture` and `lods` settings, shared wreck tools |
| Test flight page, `/fly.html` | on this branch, with a detail level picker and a button that shoots the helicopter down |

The owner has approved the helicopter's shape and exterior. The textures, distance versions and wreck are waiting for their look.

## Left

1. The owner looks at the whole helicopter and decides on the merge into `main`.
2. Tell the game session when it is in `main`.
3. Later, only if asked: clips for getting in, sitting and getting out. The entry points are untested with a climbing soldier.

The owner said yes to doing textures, distance versions and the wreck without stopping, and to committing and pushing each stage to this branch. They decide on the pull request and the merge into `main`. Every pass still gets a `reference-reviewer` review, saved in the asset's `reviews/` folder; fix all high and medium findings and the easy low ones.

## Decided by the owner

Two seats one behind the other, a self-turning nose gun, rocket pods on short wings, an enclosed tail rotor, dark military tones, no side markings on the texture, fictional design. Keep bone and socket names, the origin and the collision boxes as they are: the game already uses them.

## How the wreck is made

- `_template/stages/wreck_lib.py` holds the tools every wreck shares: refine, cut, jag, thin, shade, manifest. Each vehicle's `scripts/wreck.py` holds its own damage. The truck's wreck still comes out the same with it.
- Views, resting spots, loose parts and centre of mass are settings in the wreck's `vehicle.json`.
- Black soot hardly shows on dark green. To make a place look burnt, raise `fire` there in `paint_wreck.py` so the paint burns off.
- Commands: the wreck's README.

## Files outside git

Git ignores these. They are on this computer in each vehicle's folder under `art/vehicles/<name>/`, and the scripts can make them all again.

| Folder | Holds |
|---|---|
| `source/` | `.blend` files, raw exports |
| `bake/` | baked data for the painter, 180 to 360 MB per vehicle |
| `textures_master/` | full-size textures |
| `renders/` | review pictures |

A rebuild of the sheet layout can differ slightly from the shipped one, so rebuild and export in one go.

The owner's reference images are untracked in the main folder: `art/vehicles/hummer/` and `art/vehicles/Attack helicopter/`. They are for looking only and never ship. The helicopter image is an AVIF that the reviewer cannot open.

## Build and check

In Git Bash, from the repository root. Blender 5.3.1 is the version in use.

```bash
export BLENDER=C:/Users/fredr/AppData/Local/Programs/BlenderPortable/blender-5.3.1-windows-x64/blender.exe
A=art/vehicles/attack_heli_generic; S=art/vehicles/_template/stages
bash $S/build.sh $A 01_blockout hero,left rear34,open   # shape and pictures
ASSET_DIR=$A bash $S/textures.sh bake                   # sheet, bake, paint: 2 to 3 minutes
ASSET_DIR=$A bash $S/package.sh                         # four levels and manifest: 1 to 2 minutes
"$BLENDER" -b $A/source/attack_heli_generic.blend --python $S/motion_check.py -- $A
ASSET_DIR=$A bash $S/seat_check.sh measure
npm run typecheck && npm run validate && npm test
npm run dev                                             # then /fly.html, or /fly.html?lod=2
```

Run long steps in the background: a time limit that cuts off `textures.sh` or `package.sh` leaves old files behind without an error. Check that `package.sh` ends with a `[manifest]` line.

Last results: type check, tests and validation (28 packages, no errors, one known warning from `sounds.radio`) passed, and all four levels loaded in Chrome without errors. The motion check is clear and both seats fit, on the final shape.

## Known limits of the helicopter

- Textures are about 5 mm per pixel, because one sheet covers the whole aircraft.
- The canopy handles sit on the glass.
- Parked, the gun's muzzle meets the ground at about 21° down.
- The last small fixes (walkway, far windows, far blades) were checked by the author only.

## Next step

Read `docs/orders.md` for new orders.
