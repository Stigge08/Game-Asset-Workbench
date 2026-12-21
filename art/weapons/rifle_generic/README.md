# weapon.rifle_generic

Generic, unbranded carbine blockout: the **medium** slot of the standard loadout (asset contract §3).

- Build: `npm run blender -- art/weapons/rifle_generic/scripts/build.py` (writes `export/rifle_generic.glb` and `manifest.json`; the `.blend` and raw GLB go to the gitignored `source/`).
- Dimensions: 84.5 cm overall, length of pull 33 cm, grip raked 18°, bore 9.2 cm and red-dot sight line 15 cm above the grip centre. No specific product is copied.
- Nodes: `grip` (origin), `support_hand`, `muzzle`, `magazine` (with the magazine mesh), `stock_butt`, `sight`, `charging_handle` (moving part).
- Status: blockout for the pairing; final art may replace meshes, keeping every node name and frame.
