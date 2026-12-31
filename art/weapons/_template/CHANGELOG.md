# Weapon template changelog

## 1.6.0

- `textures: [close-up, everyone else]` in `weapon.json` sets smaller textures for small items. Without it they stay 2048 and 1024; no rebuild needed.
- `weapon.grenade_generic` is built with this template; its blockout script and `_shared/weapon_lib.py`, which nothing else used, are gone.

## 1.5.0

- Material setting `weave: [height mm, thread mm]`: woven cloth such as canvas and webbing. Without it nothing changes; no rebuild needed.

## 1.4.0

- `top_text` in `kit.py` prints text on a part that faces up. No rebuild needed.

## 1.3.0

- `VARIANT` builds another state of an asset, such as `wreck`, in its own source and render folders, with the settings of `variants` laid over the rest. The fixed guns (`art/emplacements`) use these stages with an `emplacement.json`. New paint settings `streaks`, `soil`, `soot` and `patina_step`; without them nothing changes. Stage 02 accepts up to 6 of a million texels used twice, for bent parts that touch themselves. Weapons are unchanged; no rebuild needed.

## 1.2.0
- `parts.py`: parts that several long guns share (grip, trigger and guard, catches, selector, sight rail, ejection port, muzzle brake, telescope, window sight, box magazine, sling ring), called from `model.py` with the gun's own sizes.
- Sights made with `parts.py` sit on their own node `optic`, so a gun can be shown without them.
- Materials: `wood` (growth rings and pores along the weapon). `lens_alpha` in `weapon.json` makes the lens of an open sight see-through.
- Kit: a chamfer of 6 mm or more keeps two segments in the runtime mesh, so the baked rounding fits it.
- Stage 02: every packing attempt starts from the unpacked layout. Before, the second attempt could shrink the layout to a few percent of the atlas. A part that is hidden completely is left out, and a part that still folds over itself is named.
- `outlines/`: side-view drawings of new weapons, made before modelling.
- `weapon.rifle_generic` 0.1.5 and `weapon.pistol_generic` 0.1.2 do not need a rebuild.

## 1.1.0
- Kit: `loft` (a grip or handle through rounded sections) and `curve` (a smooth path through points); the carbine's grip uses `loft`. `text` takes a `node`, so markings on a moving part are baked with it.
- `weapon.json`, for weapons smaller than a rifle: `wear_mm` (reach of edge wear and cavities), `mottle_mm` (size of the patina and mottling), `cage_mm` (how far out the bake starts).
- Materials with `print` (lettering) are laid over the finish with soft edges, from an index map baked at 4096.
- Stage 02 lays out a part along the main axes when the automatic unwrap folds it over itself, and stops if any texels are used twice. It packs with a margin mode that cannot hang.
- Stage 04: `speckle` and `gloss_mottle` per material, `wear_break` (wear in stretches), and factors above 1 in `less_wear`.
- Stage 04 drops stray bright texels from the wear map, which showed as a dashed line along a seam.
- Review renders frame short, tall weapons.
- `weapon.rifle_generic` 0.1.5 was built with 1.0.0. It does not need a rebuild: its layout has no overlap, and only the stray-texel filter would change it.

## 1.0.0
- First version: model, runtime mesh, bake, texture and export stages, extracted with `weapon.rifle_generic`.
