# vehicle.transport_heli_generic

Transport helicopter with a rotor at each end, wide sliding side doors for ropes, a rear ramp and a machine gun in a window on each side, used by both sides. Our own fictional design: no real type, maker or marking. **Stage: package 0.2.0 with four detail levels, textures approved.** Its burnt-out version is [transport_heli_generic_wreck](../transport_heli_generic_wreck/README.md).

- **Size:** body 17.9 m long (nose at +7.9, tail at -10.0), 2.9 m wide, 6.1 m high. Two rotors of 14 m, hubs at (fwd 5.1, up 4.55) and (fwd -7.9, up 5.9). With the blades it is 27 m long.
- **Origin:** on the ground, 5.1 m behind the front hub. Front is +Z.
- **Hold:** 10 m long from +5.0 to the ramp's hinge at -5.0. Floor 0.72, ceiling 2.77, clear to 1.1 m on both sides of its middle.
- **People:** a pilot, two gunners, seven who stand in the hold (`stand_1`..`7`) and two places at the sill of each side door (`stand_rope_l1`, `l2`, `r1`, `r2`).

```
bash art/vehicles/_template/stages/build.sh art/vehicles/transport_heli_generic 02 hero,right,rear34 door,hold_fwd
```

| Moving part | Bones | Range |
|---|---|---|
| Front rotor | `rotor_front_tilt` > `rotor_front` > `rotor_front_blade_1`..`4`; `rotor_front_blur` | spins about +Y, leans up to 6° |
| Rear rotor | the same names with `rotor_rear` | spins about -Y |
| Side doors | `door_l`, `door_r`; lamps `light_side_red_l`, `light_side_green_l` and `_r` | shut at rest, slide 2.42 m along -Z |
| Ropes | `socket_rope_l1`, `l2`, `r1`, `r2` | where a rope hangs from, 1.80 m out and 2.75 m up |
| Ramp | `ramp`; `light_ramp_red`, `light_ramp_green` | 0 is shut, -43.5° level with the floor, -59.4° on the ground, about X |
| Window guns | `gun_l_yaw` > `gun_l_pitch`, `gun_r_yaw` > `gun_r_pitch` | rest straight out; 62° to each side, 22° up, 58° down |
| Wheels | `gear_l`, `gear_r`, `gear_nose` > `caster_nose` | 16 cm up, 14 cm down; they do not fold away |

Turn both rotors by the same angle at the same time: they share one timing (front blades start at 45°, rear ones at 0°).

`scripts/hull.py` holds the shell, glass, ramp, side doors, pylons and engines, `inside.py` the hold, guns and cockpit, `gear_rotor.py` the rotors and wheels.
