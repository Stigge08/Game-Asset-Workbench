# humanoid_base (character template)

Version **1.5.0** (in [template.json](template.json), which the stages write into every manifest). The shared mold for every human character: the Blender build stages, skeleton,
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

On Windows, set `BLENDER` to the full path of `blender.exe` before you run the stages, use the same
`extension install-file` command with that executable, and unzip the assets into
`%APPDATA%\Blender Foundation\Blender\5.3\extensions\.user\user_default\mpfb\data`.

## Building a character

```sh
npm run char:new -- <name> [--from <character>] [--title "<Title>"]   # new folder with a starter spec
npm run char -- <character>                  # every stage, in build order
npm run char -- <character> --from 06        # a stage and everything after it
npm run char -- <character> --stage 08d,09   # only these stages
npm run char -- <character> --list           # print the stages a command would run
npm run char:rebuild-all -- --from 06        # every character, each class's reference first
npm run renders:prune -- [<asset>] [--apply] # delete superseded review images (dry run by default)
```

`char:new` copies the spec of `--from` (default `rugged_operator`) with version 0.1.0 and an empty
`references`; edit the face, look and palette before the first build. A character that is not its
body class's reference skips the clip stages 08 to 08g (about 35 minutes for a full build instead of
about 55): its manifest names the class animation package, and its weapon pairings come from the
reference character's manifest.

`<character>` is a folder in `art/characters/`. The runner sets `CHARACTER` for each stage; the
stages read and write only that folder (`source/`, `renders/`, `textures_master/`, `export/`).

`places.json` in the character folder says where packs, grenades, smoke and the flashlight sit on it. Stage 09 ends by writing them into the export
(`npm run places -- <character>`); run `npm run places -- --check <character>` after a change to the outfit.

After stage 09 run `npm run stow:fit -- --write <character>`: it lays the stowed guns against this character's
back and writes `stowFit` into the manifest (asset contract, section 3). Stage 09 writes the manifest anew without it.
The search does not see the shoulders. Where a gun goes into them, give it its own place under `stow_fit` in `character.json` (example: `rebel_assault`).

Build order: 01 → 02 → 03 → 04 → 06 → 07 → 08 → 08b → 08c → 08d → 08e → 08f → 08g → 05 → 09 → 10. Stage 05 makes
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
| `08e_locomotion` | sprint, backward and sideways locomotion, pistol ready; layered previews (legs plus weapon upper body) |
| `08f_vehicle` | getting into, sitting in and getting out of a vehicle, on the contact points in the body class's `vehicles`; `TUNE=1` solves the key poses again (`08f_fit.json`) |
| `08g_revive` | kneeling by a fallen soldier, working on them, standing up |
| `08h_prone` | lying on the front with the carbine: ready, aim, crawl, reload, and down to it and up from the crouch; `PROBE=1` shows the key poses, `AIMSCAN=1` prints the aim's trade-offs |
| `08i_getup` | the fallen soldier gets up from `downed_wave` into `idle`; `PROBE=1` shows the key poses, `FR=0,5,...` any frames |
| `08j_launchers` | the two launchers: shooting and reloading on the feet (shown in the crouch too), and everything lying down; `ONLY=<clips>`, `FAST=1` reuses the last solved poses |
| `08k_pistol_prone` | lying down with the pistol: hold, aim, one shot, crawl, down and up, reload, drawing and stowing; `ONLY=<clips>`, `FAST=1` reuses the last solved poses |
| `08l_tools` | the engineers' tools: repair tool, charges and detonator in the hands, for the upper body (shown over the crouch too); `ONLY=<clips>`, `VIEWS=front,...` |
| `08m_prone_throw` | throwing a grenade lying down, with the long gun or the pistol kept in the left hand; `ONLY=<clips>`, `LOOK=<views>`, `FAST=1` reuses the last solved poses |
| `08n_parachute` | the parachute jump: falling, opening, hanging, steering, braking, landing; hands on the handles of `equipment.parachute_generic` (its pictures need that package's `source/raw`); `PROBE=1` shows the keys only |
| `08o_pack_throw` | throwing a pack with the left hand while the right one keeps the gun: standing, crouched, lying down; `ONLY=<clips>`, `LOOK=<views>`, `FAST=1` reuses the last solved poses |
| `08p_grenade_take` | `grenade_throw` again (defined in 08b), with the right hand taking the grenade off the vest; `COMPARE=1` only says how far it is from the saved clip, `LOOK=<views>`, `FR=<frames>` |
| `08r_rappel` | down a rope from the transport helicopter: hooking on and jumping off, sliding, landing with the gun drawn, stopping, hanging, aiming, letting go, being shot; its pictures need `source/rope.blend` and `source/raw/places.json` of `equipment.rappel_rope_generic`; `PROBE=1` shows the keys only, `CLOSE=<bone>:<from>:<width>` a close picture of a hand |
| `08s_downed_pistol` | the pistol when downed, on the left elbow: five aims, draw, put away, one shot (additive), reload. The poses are searched for and kept in `renders/08s_solved.json`; `FAST=1` uses them again, `ONLY=<clips>`, `LOOK=<views>` |
| `08u_leg_take` | the breach pack, the proximity bomb and the repair tool taken from the left thigh and put back, standing and crouched; places read from the published packages of both sides; `ONLY=<clips>` (does not save), `LOOK=<views>`, `FR=<frames>` |
| `08t_grapple` | up a wall on the rope of the grappling hook: hooking up, climbing, hanging, running along the wall, six aims, draw, put away, reload, in through a window boots first, over the roof, the launcher from the thigh and back; its pictures need `source/grapple.blend` of `equipment.grapple_generic`; `PROBE=1` shows the keys only, `ONLY=<clips>`, `VIEWS=<views>`, `CLEAR=only` measures how deep body and guns go into the wall or the window |
| `08w_swim` | swimming and diving: treading water, breaststroke, front crawl, under water, the ways between them, climbing out over an edge, hit in the water; `PROBE=1` draws the keys only, `VIEWS`, `FR`, `ONLY=<clips>` (does not save), `ANGLES=<bone>` prints that joint against its limits |
| `08v_window_vault` | in through the village's window, from walking and from running, and breaking it with the butt first; runs after `08w_swim`; measures body and stowed guns against wall, sill and frame on every frame; `ONLY=<clips>` (does not save), `LOOK=<views>`, `DIAG=1`, `NO_RENDER=1` |
| `08x_prone_tools` | everything else lying down: long gun onto the back and from it, tools from the thigh and back, sticking charges, mending, detonator, binoculars; the key poses are searched and kept in `renders/08x_solved.json`, `FAST=1` uses them again; `ONLY=<clips>` (does not save), `LOOK=<views>`, `FR=<frames>`, `NO_RENDER=1` |
| `05_texture` | procedural base colour and ORM maps |
| `09_lod_export` | LODs, GLB export, optimisation, manifest, ragdoll profile; for the class's reference character also the class animation package |
| `10_pairing` | weapon fit on the hand and stow sockets |

Stage flags (environment variables, passed through by the runner): `NO_RENDER=1` skips review
renders (08–08e); `ONLY=a,b` builds only some clips and merges the report without saving (08b–08e);
`DIAG`, `DIAG08D=<clip>`, `DIAG08E=<clip>` print per-frame diagnostics. Stage 10 takes `-- norender`.

Shared modules the stages import: `common` (paths, scene, lights, `rig_only`), `cloth_detail`,
`gear_detail` and `hair_detail` (03), `motion_curves` and `heft` (the 08 stages). While a clip stage only
poses bones it runs inside `rig_only()`, which hides the meshes and is much faster; measure meshes
outside it.

## Character spec and body classes

Each character folder has a `character.json`; the stages stop with a list of missing fields if one
is absent. Everything else in the stages is the template and applies to every character.

| Field | Used by | Meaning |
|---|---|---|
| `title` | docs | display name |
| `body_class` | all | a file in `body_classes/` |
| `references` | review | reference sheet folder in `Image Reference Library/` |
| `package.version`, `package.changelog` | 09 | package version; changelog entries (`version`, `notes`) become the manifest `notes` |
| `face.race` | 01 | MakeHuman race mix |
| `face.sided_targets`, `face.targets` | 01 | face detail targets (name → weight); sided ones apply to both sides |
| `face.sculpt` | 01, 05 | landmark sculpt on top of the targets (mm in the face frame): `landmarks`, `eye`, `ears`, `ear_scale`, `brushes`, `neck_cords`; see `face_sculpt.py`. The skeleton and cranium do not move |
| `face.skin` | 03, 05 | `brow` curve, `beard_line`, `beard`, `forehead_lines`, `frown`, `marks` (bruise, scrape, cut), `smudges`, `dirt`, `redness`, `age`; defaults in `skin_detail.py` |
| `look.hair` | 03, 05 | cut of the bare head: `strips`, `length`, `lift`, `volume`, `mess`, `whorl`, `part`; defaults in `hair_detail.py` |
| `look.iris_srgb` | 05 | iris colour |
| `look.skin_material`, `look.mh_assets` | 01 | MakeHuman skin material; eyes, brows, lashes and hair assets |
| `look.skin_tint_srgb`, `look.hair_tint_srgb` | 01 | base tints |
| `look.skin_target_srgb`, `look.brow_srgb` | 05 | mean skin colour and brow colour of the final maps |
| `look.hairline` | 03, 05 | hair shell edge: `heights` (azimuth°, z m) from front to nape around the ear at `ear_y` |
| `outfit` | 02 to 09 | optional. Without it the character wears the operator's gear. `style: "rebel"` builds the outfits of `rebel_gear.py`: `body` (`jacket`, `smock`, `vest`), `head` (`helmet`, `hood`), `goggles`, `sleeves`, `pockets`, `knee_pads`, `armband` (`l`, `r`, `both`), `colors` (sRGB) and `class` (`assault`, `medic`, `support`, `engineer`): one of the rebel classes, with its helmet and kit from `rebel_class.py` in place of the scarf and the old helmet. `pockets` takes a kind (`thigh`) or one side (`thigh_r`). `style: "iron"` is the operator's own uniform with one class's kit from `iron_gear.py` and `iron_class.py`: `class` (`medic`, `support`, `engineer`, `recon`), `head` (`bare`: no helmet, the hair shows), `pouches` (which of the belt's pouches to keep), `knee_pads` and `colors` |
| `palette` | 05 | camouflage, wear, mud, stubble and hair colours (sRGB) |

A body class (`body_classes/<id>.json`) holds what sets the skeleton: height, mass, MakeHuman macros
(without race), body targets, upper-arm length and arm girths. Every character of a class shares
its skeleton and clips, so these values are not per character. Classes: `male_operator`
(1.83 m, 86 kg; the Rugged Operator).

The class file also names its `reference_character` and the version and changelog of its
**animation package** (`animations.<class>`, in `art/animations/<class>/export/`, asset contract
0.9). Stage 09 of the reference character writes that package: the clip file and every clip's
fields. Every character of the class names it in its manifest and ships no clips. A clip change
bumps `animations.version` in the class file; rebuild the reference character from the changed
08 stage and re-validate the others.

## Changing the template

1. Change the stage scripts here, bump the version above and add a changelog line. A change to a
   bone, socket or clip name is a major version and needs an asset-contract update.
2. Rebuild every character from the earliest stage the change touches.
3. Validate (`npm run validate`) and review the reference character.

## Changelog

- **1.27.0** (2026-12-31): new stage `08x_prone_tools`, 19 clips lying down with tools, charges, detonator, binoculars and the long gun. `animations.male_operator` 1.22.0.
- **1.26.1** (2026-12-31): rebel Assault: the pouch at the back left of the belt moved to the left side (`rebel_class.py`), clear of the long guns on the back. No other outfit changes. New setting `stow_fit`: a fixed place for one stowed gun.
- **1.26.0** (2026-12-31): stage `08t_grapple`: `grapple_aim_l` again, now with the trunk turned and the arm stretched out under the raised left arm, and two new ones, `grapple_aim_ahead` and `grapple_aim_half_l`. `animations.male_operator` 1.21.0.
- **1.25.0** (2026-12-30): new stage `08v_window_vault`: `vault_window`, `vault_window_run` and `break_window`. It sets `WA.LIMITS`, so the arm solver keeps the arms within their joint limits.
  `animations.male_operator` 1.20.0; every character has a new patch version for its carbine pairing.
- **1.24.0** (2026-12-30): new stage `08w_swim`: eleven clips `swim_*` and `dive_*`. A hand is placed in the water's axes, counted from between the shoulders, so the strokes stay put while the trunk rolls.
  `09_lod_export` writes the clip fields `pivot` and `edge`, and stops when the report of a clip stage is missing instead of leaving its clips out. New check `npm run stow:check -- <clips>`: how far the guns on the back get into head, arms and legs. `animations.male_operator` 1.19.0.
- **1.23.0** (2026-12-30): new stage `08t_grapple`: sixteen clips for the grappling hook (asset contract section 15), entered in `laterClips`. `08r_rappel` takes the thumb of
  its rope grip from `THUMB`; the rappelling clips are unchanged. `animations.male_operator` 1.18.0.
- **1.22.0** (2026-12-30): new stage `08u_leg_take`: twelve clips `draw_*` and `stow_*` for the breach pack, the proximity bomb and the repair tool on the left thigh.
  The stage tries many ways to hold each item and keeps the one the arm reaches best at the thigh, on the way and at the change of hands. `09_lod_export` writes the clip field `held`.
  `ready_repair` (08l) holds the tool 7.5 cm further out, clear of the pouches on a vest; 08u makes it again. `animations.male_operator` 1.17.0.
- **1.21.0** (2026-12-30): stage 09 writes the class clips to two files, `<class>_anims.glb` and `<class>_anims_later.glb`. `animations.laterClips` in the body class lists
  the starts of the clip names that go in the second one; a new kind of clip that is not needed before play is added there. `animations.male_operator` 1.16.0. No clip changed.
- **1.20.0** (2026-12-30): new stage `08s_downed_pistol`: nine clips for shooting with one hand while downed. Its search for the reload keeps hands,
  forearm and pistol out of the clothed body (`Surface`), which other stages can use. `animations.male_operator` 1.15.0; every character has a new patch version for its pistol pairing.
- **1.19.0** (2026-12-30): new stage `08r_rappel`: eight clips `rappel_*`, posed after the US Army's rappelling manual (TC 21-24).
  The hands are solved on the rope: the guide hand on the line from the hook to where the rope comes from. It reports how far each fist is from the rope.
  `animations.male_operator` 1.14.0.
- **1.18.0** (2026-12-30): new stage `08p_grenade_take`: `grenade_throw` made again, the right hand visibly takes the grenade off the vest. It replaces
  the clip of 08b in the package. It reports the hand on the grenade, the longest step of each hand in a frame and the change from the pin on.
  `animations.male_operator` 1.13.0. Characters need no new version: their pairings are the same and they accept 1.13.0.
- **1.17.0** (2026-12-30): rebel classes (`outfit.style` `rebel` with `outfit.class`, new module `rebel_class`), first `assault`: a slim steel
  helmet, scrap plates that follow the arm through `helper_deltoid`, breach charges, and holders that stay on the clothes when a pack or a
  smoke can is taken. Bare face, no scarf. Then `medic`, `support` and `engineer`, and for the iron style `support`, `engineer` and `recon` (new module `iron_class`;
  `outfit.head` `bare` ships a soldier without helmet nodes). New module `class_wear`: worn cloth, stitched leather and repairs on the rebel
  classes. New skin keys `face.skin.flecks` and `face.skin.soft_hairline`. The rebel classes share `rebel_assault`'s skin images. `05` paints scrap steel, rust and the lettering on the cigarettes. Baked shadow
  has a floor on the class outfits, so that an armpit is not black with the arm raised. `07` lets strips on a net hang (`net_leaves*`). `09` drops the hair a
  helmet covers completely. Characters without `outfit.class` build as before.
  Hair is matt in the skin images (roughness 0.97), so that it no longer mirrors the sky. All five Iron soldiers have the new image.
  `places.json` can name the `item` a class carries (`npm run places` writes `carries` into the manifest), with places for charges and the repair tool.
  `07` lets the inner layer of a hood follow the outer one; `09` tucks in the smock and drops the scarf where the hood covers them, so that they do not come through when an arm is lifted.
- **1.16.0** (2026-12-30): new stage `08o_pack_throw`: six clips `throw_pack_*`. It reports how far the hand is from the pack when it takes it
  and how close the swing comes to the leg. The packs get pairings, held by `socket_hand_l`. `animations.male_operator` 1.12.0.
- **1.15.0** (2026-12-29): new stage `08n_parachute`: eight clips for the parachute jump, with the canopy's shapes over the clip in the manifest
  (`canopy`, contract 0.31). `animations.male_operator` 1.11.0.
- **1.14.0** (2026-12-30): new stage `08m_prone_throw`: `grenade_throw_prone` and `grenade_throw_prone_light`. It reports where the free hand crosses
  the weapon and how close the rifle on the back comes to the ground and the thighs. `09` can list a clip under several weapons
  (`alsoWith`). `animations.male_operator` 1.10.0.
- **1.13.0** (2026-12-29): new stage `08l_tools`: the repair tool, the charges and the detonator in the hands, nine clips for the upper body.
  A charge is held by its `hand` node (contract 0.27). `animations.male_operator` 1.9.0.
- **1.12.0** (2026-12-29): new stage `08k_pistol_prone`: nine clips for lying down with the pistol. 08h can keep an elbow from sinking into the
  ground (`floor`). `clip-sheets` works on Windows. `animations.male_operator` 1.8.0.
- **1.11.1** (2026-12-29): `08b`: the standing aim with the rocket launcher (`AIM_HEAVY`) keeps the tube out of the right shoulder and the
  wrist inside its limits. `npm run hold:check` measures how deep a held weapon goes into the body. `animations.male_operator` 1.7.0.
- **1.11.0** (2026-12-28): new stage `08j_launchers`: 17 clips for the rocket launcher and the pump-action grenade launcher, whose moving parts
  are written into the clips as `nodeTracks` and `handItem` (asset contract 0.25). 08h's crawl and its ways down and up take another weapon's hold.
  `CLIPS_ONLY=1` on a character that is not the reference takes over the reference's pairings.
- **1.10.0** (2026-12-26): outfit style `iron` (new module `iron_gear`): the operator's uniform, boots, gloves, belt and holster with one
  class's kit, first `medic`. Two texture sets. The `skin` set is not baked or painted: stage 04 copies the reference character's
  masters, so head, hands and hair use the very same images in every class (asset contract 0.23). Characters without an
  `outfit`, and the rebels, build as before.
- **1.9.1** (2026-12-25): a rebel's helmet no longer leaves a baked shadow of its straps on the scarf and head, and cropped
  hair is matt and tufted. `AO_ONLY=1` with `--stage 04` bakes only the shading again. Other characters build as before.
- **1.9.0** (2026-12-24): outfits. A character spec can name an `outfit`; the first style is `rebel` (new module
  `rebel_gear`). Such a character has two texture sets, `skin` and `gear`, so two materials, and the nodes `body`, `clothing`
  and, with a helmet, `helmet` (asset contract 0.20). The class sockets are now in the body class file (`sockets`),
  and `06` gives them to every character that is not the reference, so the class clips fit all of them. Characters without
  an `outfit` build as before. A rebel with a helmet has a whole head with painted, cropped hair under it.
- **1.8.0** (2026-12-24): new stage `08i_getup`: `downed_get_up`. 08h's `pose` takes a free right hand.
- **1.7.0** (2026-12-24): new stage `08h_prone`: `prone_idle`, `aim_prone_medium`, `prone_crawl`, `crouch_to_prone`,
  `prone_to_crouch` and `reload_prone_medium`. `09` with `CLIPS_ONLY=1` also brings the pairings' clip lists in the
  character's manifest up to date (it needs a new character version for that). `animations.male_operator` 1.4.0.
- **1.6.0** (2026-12-23): new stage `08g_revive`: `revive_other_enter`, `revive_other_loop` and `revive_other_exit`.
  `08d`: `downed_recover` and `downed_wave` rest on the body, not on the stowed weapons, which hang into
  the ground instead. `09` with `CLIPS_ONLY=1` exports only the class animation package, so new clips do not
  touch the character's meshes and textures. `PROBE=1` on `08g` shows the key poses only. `animations.male_operator` 1.3.0.
- **1.5.0** (2026-12-22): detail and weight. New modules: `gear_detail` (finished pouches, magazines,
  webbing, boots, helmet fittings, holster), `cloth_detail` (looser trousers, folds, clean collar edge),
  `hair_detail` (alpha-cut strips on the bare head and brows), `face_sculpt` (landmark face sculpt in 01), `skin_layout` (skin atlas, face first), `skin_detail` (face, eye, beard and strand painting in 05), `motion_curves` (values flow through the keys instead of
  stopping at each one) and `heft` (inertia, weapon mass and footfall give). `04` bakes parts that
  are far apart in one go (gear about 4 minutes instead of 35) and adds a detail map; `05` adds fine relief and new
  wear, skin and glove work. One-shot clips start and end in the pose of the clip they join; check
  with `npm run blend-check`. The launcher hangs muzzle end down (`socket_back_heavy` turned end for end):
  the right hand takes the tube behind the hip, swings it under the arm, the left hand joins, then it goes up.
  Marker `attach_hand_r` is new (contract 0.12). `09` runs the exporter through `node` directly, so it works on Windows.
  `animations.male_operator` 1.2.0. No bone, socket, node or clip is renamed and no clip changes length.
  The helmet shell is faired over the brow, so the sculpted face no longer dents its front rim.
  New stage `08f_vehicle`: `vehicle_enter_driver`, `vehicle_drive` and `vehicle_exit_driver` for the vehicle class `light_4x4`.
- **1.4.0** (2026-12-22): clip batch 1. New stage `08e_locomotion` (after `08d`, which it loads, so
  the 37 earlier clips are unchanged): `sprint`, `walk_back`, `run_back`, `walk_strafe_l`/`_r`,
  `run_strafe_l`/`_r` and `ready_light`, with `moveDirection`, and the rule for layering weapon
  clips over locomotion legs (asset contract 0.10). `animations.male_operator` 1.1.0. The pistol aim body in `08b` moves to
  module constants (`AIM_LIGHT`, `POLES_LIGHT`) with no change to its clips.
- **1.3.0** (2026-12-22): tools. `char:new`, `char:rebuild-all`, `renders:prune`; a character that is
  not its class's reference skips stages 08 to 08d (08e from 1.4.0) and exports from `07_skin`.
- **1.2.0** (2026-12-22): shared clips. Stage 09 writes the body class animation package
  (`animations.male_operator` 1.0.0) from the reference character; character manifests name it and
  record `bodyClass` and `template` (asset contract 0.9). Version moves to `template.json`.
- **1.1.0** (2026-12-22): per-character values move to `<character>/character.json` and the shared
  body shape to `body_classes/male_operator.json`; the stages read them. Same output as 1.0.0.
- **1.0.0** (2026-12-22): extracted from the Rugged Operator v1 stage scripts (package 0.6.0) with
  no behaviour change; stages take the character from `CHARACTER` (`npm run char`).
