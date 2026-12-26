# vehicle.transport_heli_generic

Transport helicopter with a rear ramp and a machine gun in each side door, used by both sides. Our own fictional design: no real type, maker or marking. **Stage: plain shape.** Textures, detail levels and the wreck come after the shape is approved.

- **Size:** body about 15.2 m long with the tail, 2.9 m wide; main rotor 15.2 m across, hub at 4.75 m.
- **Origin:** on the ground straight below the main rotor. Front is +Z.
- **Measures:** hold, ramp, doors, wheels, guns and seats follow the game's own (`shared/transport.js`). The hold is clear to 1.1 m on both sides of its middle.
- **People:** a pilot, two door gunners, and seven who stand in the hold (`stand_1`..`7`). The hold's seats are folded against the walls.

```
bash art/vehicles/_template/stages/build.sh art/vehicles/transport_heli_generic 01 right,hero,rear34 ramp,hold_fwd
```

| Moving part | Bones | Range |
|---|---|---|
| Main rotor | `rotor_tilt` > `main_rotor` > `blade_1`..`5`; `main_rotor_blur` | spins about +Y, leans up to 6° |
| Tail rotor | `tail_rotor` > `tail_rotor_blades`; `tail_rotor_blur` | spins about +X |
| Ramp | `ramp` | shut at rest, opens 59° about X; `light_ramp_red`, `light_ramp_green` beside it |
| Door guns | `gun_l_yaw` > `gun_l_pitch`, `gun_r_yaw` > `gun_r_pitch` | rest straight out; 62° to each side, 22° up, 58° down |
| Wheels | `gear_l`, `gear_r`, `gear_nose` > `caster_nose` | 16 cm up, 14 cm down; they do not fold away |

`scripts/hull.py` holds the shell, glass, ramp, doors, engines and tail, `inside.py` the hold, guns and cockpit, `gear_rotor.py` the rotors and wheels.
