# weapon.lmg_generic

The **support's** gun: a belt-fed machine gun with 100 rounds in a box, a folded bipod, a carrying handle and a short scope. **Medium** slot (asset contract §3). Built with the [weapon template](../_template/README.md) from `weapon.json` and `model.py`.

- **Dimensions:** 100 cm overall, length of pull 33 cm, grip raked 18°, bore 9.2 cm and sight line 18 cm above the grip centre. Our own design; no product is copied.
- **Nodes:** as the carbine, with the scope on `optic` and the legs on `bipod`. Turn `bipod` about its left axis by `referenceDimensions.bipodStandDeg` to stand the gun. The box and the visible belt are on `magazine`.
- **Clips:** same grip, support hand, stock and sight positions as the carbine, so the `medium` clips fit, except the reload: the box is wider than the carbine's magazine, so the left hand sinks into it. A reload of its own (open the cover, change the box, lay in the belt) is not made yet.
- **Provenance:** authored in this repo by script.

## Versions

- 0.1.0: first version.
