# weapon.launcher_generic

Shoulder-fired rocket launcher for the **heavy** slot (asset contract §3), stowed on `socket_back_heavy`. Built with the [weapon template](../_template/README.md) from `weapon.json` and `model.py`.

- **Status:** finished, with textures and its own clips (`fire_heavy`, `reload_heavy` and seven prone clips, animations 1.6.0).
- **Dimensions:** 101.5 cm overall, tube 8.2 cm across with its axis 15 cm above the grip centre, muzzle 40 cm ahead, shoulder rest 42 cm behind. Hands, shoulder, muzzle and scope height are where the blockout had them, so the older heavy clips fit unchanged.
- **Nodes:** `grip`, `support_hand`, `muzzle`, `stock_butt`, `sight`, `optic` with its two lenses, and:
  - `rocket`: the whole rocket. Hide it when fired; the same node can fly or be loaded.
  - `breech`: the nozzle. Turn it up by `referenceDimensions.breechOpenDeg` about its left axis and the rocket goes in from behind.
  - `backblast`: where the blast leaves, pointing backwards.
- **Provenance:** authored in this repo by script. The owner's reference picture was looked at only; the markings are our own.

## Versions

- 0.2.0: new model on the weapon template with textures, a close-up level, and the moving `rocket` and `breech`.
- 0.1.3: blockout.
