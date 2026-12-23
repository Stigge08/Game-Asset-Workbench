# Weapon template changelog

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
