# weapon.grenadier_generic

Pump-action 40 mm grenade launcher, **medium** slot (asset contract §3). It is loaded like a shotgun: rounds go one at a time through the port under the receiver into the tube. Built with the [weapon template](../_template/README.md) from `weapon.json` and `model.py`.

- **Status:** finished, with textures and its own clips (`fire_pump`, `reload_shell_start`, `_load`, `_end` and their prone versions, animations 1.6.0).
- **Dimensions:** 77 cm overall, bore 14.1 cm and sight line 18 cm above the grip centre. The tube holds three rounds of 7.4 cm.
- **Hold:** grip, support hand, butt and sight line are where the carbine has them, so the `medium` clips serve it: ready, aim, draw, stow and prone. Not `reload_medium`: it has no magazine.
- **Nodes:** `grip`, `support_hand`, `muzzle`, `stock_butt`, `sight`, and:
  - `pump`: slides back by `referenceDimensions.pumpTravelM` and forward again. `bolt` moves with it.
  - `round`: one grenade round, behind the tube. `load_port`: where it goes in. `lifter`: the hinged plate it pushes up.
  - `eject`: where the empty case leaves, on the right.
- **Simplification:** the pump travels 62 mm, a little less than the length of a round.
- **Provenance:** authored in this repo by script; our own design.

## Versions

- 0.1.0: first version.
