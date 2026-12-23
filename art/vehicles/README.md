# Vehicles

Conventions and the manifest's `vehicle` record: [asset-contract section 10](../../docs/asset-contract.md#10-vehicles-draft).

| Asset | Stage |
|---|---|
| [patrol_generic](patrol_generic/README.md) | Done, 0.2.0 |
| [patrol_generic_wreck](patrol_generic_wreck/README.md) | Burnt-out version, done, 0.1.0 |

The build scripts live with the first vehicle and take the asset folder as input. They move to `art/vehicles/_template/` before the next full vehicle starts (AGENTS.md, *Shared templates*).

**Try one:** `npm run dev`, then open http://localhost:5173/drive.html. `npm run vehicle-check -- <name>` drives the course without a browser and checks lean, travel and links.
