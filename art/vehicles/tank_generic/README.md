# vehicle.tank_generic

Main battle tank for a crew of three: driver, gunner and commander. Our own fictional design: no real type, maker or marking. One texture sheet of 2048 px shared by both sides, four detail levels (99,196 / 34,986 / 7,898 / 1,479 triangles).

- **Size:** hull 7.2 m long, 9.7 m with the gun, 3.7 m wide over the side plates, turret roof 2.42 m.
- **Origin:** on the ground halfway between the first and last road wheel. Front is +Z.
- **Crew:** the driver and the gunner sit unseen inside. The commander stands in the right roof hatch behind the machine gun. No cockpit interior; the open hatches show a closed painted well.

```
bash art/vehicles/_template/stages/build.sh art/vehicles/tank_generic 01 hero,front rear34,fight
"$BLENDER" -b art/vehicles/tank_generic/source/tank_generic.blend --python art/vehicles/_template/stages/motion_check.py -- art/vehicles/tank_generic
```

| Moving part | Bones | Range |
|---|---|---|
| Turret | `turret` | all the way round |
| Gun | `gun` > `gun_barrel` | 18° up, 8° down; only 4° down over the engine deck (turret at 145° to 215°). The barrel slides back 0.38 m when firing |
| Commander's machine gun | `mg_yaw` > `mg_pitch` | all the way round, 35° up, 10° down |
| Commander's sight | `sight_commander` | all the way round |
| Radar | `radar` > `radar_dish` | the dish turns once in 5 s. The mast can be shot off (`breakable` in the manifest); its foot stays |
| Aerials | `antenna_1`, `antenna_2`, each with `_2` to `_5` | whips that bend while driving |
| Loose gear | `gear_roll`, `gear_box`, `gear_bag`, `bin_rear_*`, `flap_front_*`, `flap_rear_*`, `shackle_*` | sway a few degrees (`secondary` in the manifest) |
| Hatches | `hatch_commander`, `hatch_loader`, `hatch_driver` | roof hatches fold back 92° and 100°; the driver's swings sideways 105° because the turret hangs over it |
| Road wheels | `arm_<side><n>` > `wheel_<side><n>` | 22 cm up, 10 cm down |
| Tracks | shape keys `track_l`, `track_r`; `track_<side><n>` bones | see below |

**Tracks:** 87 separate links per side. A shape key moves every link to the place of the next one, so running it from 0 to 1 again and again rolls the chain. One round moves the tank 16.2 cm and turns the sprocket 30°. Each `track_<side><n>` bone goes straight up and down with its road wheel, and the links between two wheels follow both. The shared code is `_template/stages/tracks.py`.
