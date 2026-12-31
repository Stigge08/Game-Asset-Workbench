# Vehicles

Conventions and the manifest's `vehicle` record: [asset-contract section 10](../../docs/asset-contract.md#10-vehicles-draft).

| Asset | Stage |
|---|---|
| [patrol_generic](patrol_generic/README.md) | Done, 0.2.0 |
| [patrol_generic_wreck](patrol_generic_wreck/README.md) | Burnt-out version, done, 0.1.0 |
| [attack_heli_generic](attack_heli_generic/README.md) | Done, 0.1.0 |
| [attack_heli_generic_wreck](attack_heli_generic_wreck/README.md) | Burnt-out version, done, 0.1.0 |
| [transport_heli_generic](transport_heli_generic/README.md) | Done, 0.2.0 |
| [transport_heli_generic_wreck](transport_heli_generic_wreck/README.md) | Burnt-out version, done, 0.1.0 |
| [attack_boat_generic](attack_boat_generic/README.md) | In review, 0.1.0 |
| [attack_boat_generic_wreck](attack_boat_generic_wreck/README.md) | Burnt-out version, in review, 0.1.0 |
| [amphib_transport_generic](amphib_transport_generic/README.md) | Done, 0.1.0 |
| [amphib_transport_generic_wreck](amphib_transport_generic_wreck/README.md) | Burnt-out version, in review, 0.1.0 |

Shared scripts are in [_template](_template/README.md). Each vehicle folder keeps only its own shape, paint and settings.

**Try one:** `npm run dev`, then open http://localhost:5173/drive.html. `npm run vehicle-check -- <name>` drives the course without a browser and checks lean, travel and links. The helicopter flies at http://localhost:5173/fly.html, which also previews a build that is not exported yet.
