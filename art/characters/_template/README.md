# humanoid_base (character template)

Version **1.0.0**. The shared mold for every human character: the Blender build stages, skeleton,
skinning rules, clips, export and checks. A character folder in `art/characters/<name>/` holds only
what makes that character different. Design and roadmap: [docs/humanoid-template.md](../../../docs/humanoid-template.md).

Reference character: [rugged_operator](../rugged_operator/README.md). Every template change is
rebuilt and reviewed on it.

## Setup

These steps are done once per machine.

1. **Install the MPFB 2.0.18 add-on** (MakeHuman for Blender, GPL-3 code). The game uses its *output*, which is CC0.

   ```sh
   curl -L -o /tmp/mpfb.zip "https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip"
   shasum -a 256 /tmp/mpfb.zip   # c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad
   /Applications/Blender.app/Contents/MacOS/Blender -c extension install-file -r user_default -e /tmp/mpfb.zip
   ```

2. **Install the MakeHuman system assets (CC0, 267 MB)** into MPFB's user data folder:

   ```sh
   curl -L -o /tmp/mh_assets.zip https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
   cd "$HOME/Library/Application Support/Blender/5.3/extensions/.user/user_default/mpfb/data" && unzip -o /tmp/mh_assets.zip
   ```

## Building a character

```sh
npm run char -- <character>                  # every stage, in build order
npm run char -- <character> --from 06        # a stage and everything after it
npm run char -- <character> --stage 08d,09   # only these stages
npm run char -- <character> --list           # print the stages a command would run
```

`<character>` is a folder in `art/characters/`. The runner sets `CHARACTER` for each stage; the
stages read and write only that folder (`source/`, `renders/`, `textures_master/`, `export/`).

Build order: 01 → 02 → 03 → 04 → 06 → 07 → 08 → 08b → 08c → 08d → 05 → 09 → 10. Stage 05 makes
the textures and renders them on the animated character, so it runs after the 08 stages.

| Stage | Job |
|---|---|
| `01_body` | MPFB body, eyes, brows, lashes, hair, skin, landmark report |
| `02_clothing` | shirt and trousers: cloth sim, HIGH bake source and LOW game mesh |
| `03_gear` | boots, gloves, knee pads, belt, plate carrier, helmet, holster |
| `04_uv_bake` | UVs for three texture sets; normal, AO and curvature bakes |
| `06_rig` | game deform skeleton, sockets, control rig, joint limits |
| `07_skin` | weights, ≤ 4 influences, rigid gear, stress poses |
| `08_anim` | idle, walk, run |
| `08b_weapon_anim` | weapon clips for the standard loadout |
| `08c_motion` | turns, jump, vault_low (legacy), downed, hits |
| `08d_motion` | traversal, crouch, downed recovery |
| `05_texture` | procedural base colour and ORM maps |
| `09_lod_export` | LODs, GLB export, optimisation, manifest, ragdoll profile |
| `10_pairing` | weapon fit on the hand and stow sockets |

Stage flags (environment variables, passed through by the runner): `NO_RENDER=1` skips review
renders (08–08d); `ONLY=a,b` builds only some clips and merges the report without saving (08b–08d);
`DIAG`, `DIAG08D=<clip>` print per-frame diagnostics. Stage 10 takes `-- norender`.

## Changing the template

1. Change the stage scripts here, bump the version above and add a changelog line. A change to a
   bone, socket or clip name is a major version and needs an asset-contract update.
2. Rebuild every character from the earliest stage the change touches.
3. Validate (`npm run validate`) and review the reference character.

## Changelog

- **1.0.0** (2026-12-22): extracted from the Rugged Operator v1 stage scripts (package 0.6.0) with
  no behaviour change; stages take the character from `CHARACTER` (`npm run char`).
