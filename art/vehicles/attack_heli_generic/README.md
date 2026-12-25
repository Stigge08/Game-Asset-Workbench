# vehicle.attack_heli_generic

Two-seat attack helicopter with an enclosed tail rotor. Our own fictional design: no real type, maker or marking. **Done: version 0.1.0**, with textures and four detail levels.

- **Size:** body 12.9 m long, main rotor 12.1 m across, top of the hub 4.25 m.
- **Origin:** on the ground straight below the main rotor mast. Front is +Z.
- **Crew:** the gunner in front, the pilot behind and higher. Both enter from the left.
- **Budget (approved):** 80,000 / 25,000 / 6,000 / 1,200 triangles, at most 4 materials and 8 MB. No separate first-person cockpit for now; seats and windows have real sizes so that one can be added.

```
bash art/vehicles/_template/stages/build.sh art/vehicles/attack_heli_generic 01_blockout right,hero rear34,open
"$BLENDER" -b art/vehicles/attack_heli_generic/source/attack_heli_generic.blend --python art/vehicles/_template/stages/motion_check.py -- art/vehicles/attack_heli_generic
```

Seat check: `ASSET_DIR=art/vehicles/attack_heli_generic bash art/vehicles/_template/stages/seat_check.sh [render]`. Textures and package: `ASSET_DIR=art/vehicles/attack_heli_generic bash art/vehicles/_template/stages/textures.sh bake`, then `package.sh` in the same way.

Fly it: `npm run dev`, then `/fly.html` (the package) or `/fly.html?build` (the latest build).

**Seats:** both fit the operator with helmet and vest. The pilot sees 8° below level straight ahead, over the gunner's roof; the gunner sees 12°. Headroom is 21 and 28 cm.

| Moving part | Bones | Range |
|---|---|---|
| Main rotor | `rotor_tilt` > `main_rotor` > `blade_1`..`4`; `main_rotor_blur` | spins about +Y; the disc leans up to 6°, the blades droop 2° at rest |
| Tail rotor | `tail_rotor` > `tail_rotor_blades`; `tail_rotor_blur` | spins about +X |
| Gun | `gun_yaw` > `gun_pitch` > `gun_barrel` | 100° to each side, 12° up, 50° down. On the ground the muzzle reaches the ground at about 21° down |
| Sensor | `sensor_yaw` > `sensor_pitch` | 100° to each side like the gun, 25° up, 60° down |
| Canopies | `canopy_gunner`, `canopy_pilot` | open upwards 78° |
| Wheels | `gear_l`, `gear_r`, `gear_tail` > `caster_tail` | about 14 cm down, 16 cm up; they do not fold away |

**Rotors, still and blurred:** both are in the one mesh. Show the blades by giving the blur bone a scale of 0.0001, or the blur by giving the blade bones that scale. The blurred discs carry their transparency in their own texture.

| Level | Triangles | Texture | Down to screen height | Draw calls |
|---|---|---|---|---|
| LOD0 | 79,420 | 2048 | 30 % | 4 |
| LOD1 | 24,995 | 1024 | 9 % | 4 |
| LOD2 | 5,908 | 512 | 3 % | 3 |
| LOD3 | 1,166 | 256 | below | 2 |

**Textures:** one sheet for the whole aircraft, about 5 mm per pixel. Both sides share it, so the texture holds no lettering; add side markings as decals. Dark matte green with panel lines, rivets, worn edges, dust, soot and yellow blade tips. All patterns are our own.

**Sockets:** `seat_*`, `entry_*`, `handle_*`, `step_*`, `socket_muzzle`, `socket_rocket_l1/l2/r1/r2`, `socket_smoke_engine_l/r`, `socket_smoke_tail`, `socket_flare_l/r`, `socket_sight` (turns with the sensor), `eye_*`, `hand_*`, `foot_*`, `light_*`. Each rocket pod has its own bone, so it can come loose in the [wreck](../attack_heli_generic_wreck/README.md).

**Scripts:** `build_vehicle.py` makes the rig and the shapes, `exterior.py` the surface detail, `cockpit.py` both cockpits, `paint.py` the textures, `lods.py` what each level keeps.

**Known limits:** the canopy handles sit on the glass; clips for getting in and for sitting do not exist yet, so the entry points are untested with a climbing soldier.
