# Handover: vehicles

State on 2026-12-25, branch `feat/vehicle-helicopter` (worktree `C:\GitClones\Game Asset Workbench-vehicle`). No pull request is open. The owner paused the work after the distance versions.

## Finished

| Asset | State |
|---|---|
| Patrol truck 0.2.0 and its wreck 0.1.0 | in `main` |
| Attack helicopter 0.1.0 | on this branch: shape, seats, exterior, cockpits, textures, four detail levels, about 3 MB |
| Vehicle template 1.3.0 | on this branch; new optional `texture` and `lods` settings |
| Test flight page, `/fly.html` | on this branch, with a detail level picker |

The owner has approved the helicopter's shape and exterior. The textures and distance versions are waiting for their look.

## Left

1. **Burnt-out wreck** of the helicopter. Nothing is written yet, only planned (below).
2. Show the owner the whole helicopter: pictures, reviews, decisions and known limits.
3. Tell the game session that the model is finished, and again when it is in `main`.
4. Ask the owner about the pull request.
5. Later, only if asked: clips for getting in, sitting and getting out. The entry points are untested with a climbing soldier.

The owner said yes to doing textures, distance versions and the wreck without stopping, and to committing and pushing each stage to this branch. They decide on the pull request and the merge into `main`. Every pass still gets a `reference-reviewer` review, saved in the asset's `reviews/` folder; fix all high and medium findings and the easy low ones.

## Decided by the owner

Two seats one behind the other, a self-turning nose gun, rocket pods on short wings, an enclosed tail rotor, dark military tones, no side markings on the texture, fictional design. Keep bone and socket names, the origin and the collision boxes as they are: the game already uses them.

## Plan for the wreck (a proposal, change it freely)

- New folder `art/vehicles/attack_heli_generic_wreck` with a `vehicle.json` that `extends` the intact one and holds a `wreck` record, like `patrol_generic_wreck`. `build_vehicle.py` calls the wreck step just before `v.assemble()`.
- Move the shared parts of `patrol_generic/scripts/wreck.py` (refine, cut, jag, thin, shade, manifest) into the template instead of copying them, then prove that the truck's wreck still comes out the same.
- Shape: glass, rubber and cloth gone; legs folded so it lies on its belly; mast leaning, blades bent or broken; engine and side skin burnt open with ribs showing; tail section broken off.
- Loose parts by bone: blades, rocket pods, canopies, wheels, and the tail section moved onto the `tail_rotor` bone.
- `wreck_settle.py` has the truck's centre of mass written in; it needs to become a setting.
- `export.py` has truck door names in its wreck part, and `uv_bake.py` inherits `mirror` from the intact helicopter: switch that off, because a wreck is not the same on both sides.
- Wreck budget in `scripts/validate.ts`: 45,000 / 15,000 / 4,000 triangles, one material, textures up to 1024, 3 MB. 1024 is coarse for a 13 m aircraft; raising it needs a budget change.
- Workbench: `fly.ts` needs a swap button like the one on the drive page (`wreck.ts`).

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

Last results: type check, tests and validation (25 packages, no errors or warnings) passed, and all four levels loaded in Chrome without errors. The motion check is clear and both seats fit, on the final shape.

## Known limits of the helicopter

- Textures are about 5 mm per pixel, because one sheet covers the whole aircraft.
- The canopy handles sit on the glass.
- Parked, the gun's muzzle meets the ground at about 21° down.
- The last small fixes (walkway, far windows, far blades) were checked by the author only.

## Next step

Read `docs/orders.md` in this repository for new orders. If there are none, start with the wreck's shape.
