# weapon.launcher_generic

Generic, unbranded shoulder-fired tube launcher blockout: the **heavy** slot (asset contract §3), stowed on `socket_back_heavy`. Proportions follow the stowed-launcher reference sheet; no specific product is copied.

- Build: `npm run blender -- art/weapons/launcher_generic/scripts/build.py`
- Dimensions: 1.00 m tube, 8.4 cm diameter, 11 cm end caps, rear grip raked 18°, front grip 22 cm ahead, tube axis 15 cm above the grip centre, shoulder rest 42 cm behind the grip. Single shot: no magazine.
- Version 0.1.3: tube axis raised from 9.8 cm and shoulder rest moved back from 30 cm so the firing wrist stays inside its range in the character's aim pose (wrist about 6° off the grip frame).
- Nodes: `grip`, `support_hand` (front grip), `muzzle`, `stock_butt` (shoulder rest under the tube), `sight`.
