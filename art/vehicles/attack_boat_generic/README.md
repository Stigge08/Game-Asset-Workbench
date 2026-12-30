# vehicle.attack_boat_generic

Attack boat for three: the tank on water. A turret with two fast-firing cannons on the foredeck, a machine gun on the roof, a spinning radar and two water jets. Our own fictional design: no real type, maker or marking. **Stage: shape, in review.** The approved sketch is [docs/boats/attack_boat_sketch_2.jpg](../../../docs/boats/attack_boat_sketch_2.jpg).

- **Size:** 14.0 m long with its jets, 4.0 m wide (4.1 over the rubber strakes), roof 2.86 m over the water, draught 0.78 m.
- **Origin:** on the still water (`boat.waterline` 0), a little aft of the wheelhouse's front. Front is +Z.
- **People:** `seat_driver` (left) and `seat_gunner` (right, works the turret from inside), `seat_machine_gunner` in the roof hatch. All go in through the door aft.

| Moving part | Bones | Range |
|---|---|---|
| Turret | `turret` > `gun` > `barrel_l`, `barrel_r` (recoil 12 cm, listed in `guns[]`) | 140° to each side; 20° up, 15° down |
| Turret's sight | `sight_gunner` | all round |
| Roof gun | `mg_ring` > `mg_yaw` > `mg_pitch` | as on the patrol truck, whose ring is called `turret` |
| Water jets | `jet_l`, `jet_r` > `jet_*_bucket` | 25° to each side; the scoop swings down 70° for going astern |
| Radar | `radar` (breaks off) > `radar_dish` | turns 24 times a minute |
| Door | `door_rear` | opens 105° |
| Aerials | `antenna_1`, `antenna_2`, each with `_2` to `_5` | bend while driving |

**The guns over the bow:** they reach 15° down over the sides but only 4° straight ahead. The `gun` joint's `lowest` lists [turret angle, degrees down], the same on both sides; go in a straight line between the points. `overHull` is the simple form: 4° within 45° of straight ahead.

```
bash art/vehicles/_template/stages/build.sh art/vehicles/attack_boat_generic 01 hero,rear34 gun,house
"$BLENDER" -b art/vehicles/attack_boat_generic/source/attack_boat_generic.blend --python art/vehicles/_template/stages/motion_check.py -- art/vehicles/attack_boat_generic
ASSET_DIR=art/vehicles/attack_boat_generic bash art/vehicles/_template/stages/seat_check.sh
```

`scripts/hull.py` holds the hull, deck and stern, `turret.py` the turret, `house.py` the wheelhouse with its interior and mast. The roof gun, jets and boat fittings come from the template.

**Known contact:** the motion check reports the guns against the bow below the angles above, and the cradle and tray of the shared roof gun against its own fork, as on the truck.

## Provenance

Made by our own scripts with Blender 5.3.1. No reference photos were used.
