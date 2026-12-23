# Vehicles

Conventions and the manifest's `vehicle` record: [asset-contract section 10](../../docs/asset-contract.md#10-vehicles-draft).

| Asset | Stage |
|---|---|
| [patrol_generic](patrol_generic/README.md) | Moving blockout, waiting for approval |

The build scripts live with the first vehicle and take the asset folder as input. They move to `art/vehicles/_template/` once it ships (AGENTS.md, *Shared templates*).

**Try one:** `npm run dev`, then open http://localhost:5173/drive.html. `npm run vehicle-check -- <name>` drives the course without a browser and checks lean, travel and links.
