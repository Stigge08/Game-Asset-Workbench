# Asset contract

**Contract version: 0.48 (draft) · Manifest version: 1**

0.2: standard loadout (heavy, medium and light weapon, grenades, optional tool) with its sockets, stow rules, clips and markers.
0.3: character mesh nodes by role, `meshNodes` / `defaultHidden` / `removable` in the manifest; LOD1 textures 512 and AO at half size (package budget).
0.4: weapon `slot` and the required nodes per slot; `sight` node; hand sockets turned by the 18° grip angle; grenade sockets on the cummerbund sides; weapon manifest `envelope`, `referenceDimensions`, `nodeFrames`.
0.5: held clips `ready_medium` and `aim_<slot>`, reloads `reload_<slot>`; the magazine hand-off at `mag_out` / `mag_in`; pairing fields `slot`, `stowSockets`, `handSocket`, `supportNode`, `magazine`; `nodeFrames` carry `up`; the validator checks pairing version ranges.
0.6: motion clips (turns, jump/fall/land, downed), additive hit reactions and the first traversal clip (`vault_low`); clip fields `additive`, `referenceFrame`, `turnDeg`, `holdLastFrame`, `travel`, `traversal`; optional draft `ragdoll` profile.
0.7: packed ORM texture per material (occlusion, roughness, metalness) in place of a separate AO map; LOD1 ships without normal maps.
0.8: traversal standards (stair step, low and medium obstacles, crouch clearance) that clips and game levels share; clips `vault_low_run`, `vault_medium`, `stairs_up`, `stairs_down`, crouch set, `downed_recover` and `downed_wave` with the ragdoll hand-off; clip fields `stairs`, `startPose`, `blendIn`; markers `attach_hand_l` (left-hand carry during the launcher draw and stow) and `grenade_pin`; traversal field `technique`; character package budget 6.5 MB.
0.9: shared clips. A body class (characters that share one body shape and so one skeleton) has one animation package, type `animations` (`animations.<body class>`), with the clip file and every clip's fields. A character package no longer ships clips: it names its animation package in `animations` (`id`, `versions`) and records `bodyClass` and `template`. Pairing `clips` name clips of that package. The 6.5 MB budget covers a character plus its animation package.
0.10: clips `sprint`, `walk_back`, `run_back`, `walk_strafe_l`/`_r`, `run_strafe_l`/`_r` and the held clip `ready_light`; clip field `moveDirection`; the upper-body layer rule for weapon clips over locomotion legs.
0.11: vehicles (section 10): the `vehicle` record with wheels, suspension kinematics, links, joints, secondary motion, seats and interaction nodes; `files.paintSchemes`, vehicle materials, LODs and budgets.
0.12: `socket_back_heavy` turned end for end (muzzle end down by the right hip); marker `attach_hand_r` in `draw_heavy` and `stow_heavy`, and new times for their other markers; clip joins; vehicle clips `vehicle_enter_driver`, `vehicle_drive`, `vehicle_exit_driver` with the clip field `vehicle`.
0.13: weapon close-up level for first person (`files.closeUp`) with its own budget; optional weapon nodes `eject`, `lens_front` and `lens_rear`; a weapon manifest records its `template`.
0.14: wrecks: a burnt-out variant of a vehicle is its own `vehicle` package with a `wreck` record (section 10) and its own budget.
0.15: clips `revive_other_enter`, `revive_other_loop`, `revive_other_exit` with the clip field `workPoint` and the markers `knee_down`, `hands_on`, `hands_off`; `downed_recover` and `downed_wave` lie on the ground.
0.16: prone clips `prone_idle`, `aim_prone_medium`, `prone_crawl`, `crouch_to_prone`, `prone_to_crouch`, `reload_prone_medium` with the markers `prone_down`, `elbow_l_down` and `elbow_r_down`; first download of a character raised to 7 MB.
0.17: clip `downed_get_up` (a fallen soldier who was helped gets up), with the marker `foot_r_down`.
0.18: building kits (section 11): type `building`, one GLB with near and far blocks, shared surfaces, and a table from the game's block names to nodes.
0.19: helicopters (section 10): `vehicleClass` `attack_helicopter`, `vehicle.rotors[]` in place of `suspension`, gun, sensor and landing gear as joints, `collision` boxes (with `glass`), eye points, sitting poses and preview packages. A helicopter's wreck package has no `wheelbase` and `track`, and it carries its own `collision` boxes.
0.20: a character may leave out mesh nodes it has no use for; `meshNodes` lists the ones it has.
0.21: guns per soldier class in the medium slot: weapon field `class`, character field `stowFit`, optional nodes `optic` and `bipod`.
0.22: tanks (section 10): `vehicleClass` `tank`, `vehicle.tracks[]` with rolling shape keys, `continuous` joints, `gun` with recoil, `overHull`, a turning `radar`, `breakable[]` parts and `secondary[].maxRollDeg`. A tank's wreck carries its own `collision` boxes, like a helicopter's.
0.23: class outfits on one body: the skin images of such characters are the same bytes, so a game can load them once.
0.24: fixed guns (section 12): type `emplacement`, whole and destroyed, with the nodes `foot`, `turn` and `tilt`.
0.25: the launchers in every stance: shooting, reload and prone clips for the heavy slot, and shooting and round-by-round loading clips for a pump-action grenade launcher in the medium slot; clip fields `nodeTracks` and `handItem` (section 6) move a weapon's own parts; marker `attach_grip`; optional weapon nodes `breech`, `rocket`, `backblast`, `pump`, `lifter`, `load_port` and `round`. All of it is an addition: nothing that existed changed.
0.26: prone clips for the pistol, with drawing, stowing and one shot. An addition: nothing that existed changed.
0.27: engineers' tools and charges in the hands (section 3, "Tools"): pairing field `handNode`, clip field `placed`, markers `charge_stick` and `detonate`, weapon node `hand`. An addition: nothing that existed changed.
0.28: transport helicopters (section 10): `vehicleClass` `transport_helicopter`, two large rotors, `vehicle.slides[]` for sliding doors, `levelDeg` on a ramp's joint and standing places.
0.29: trucks (section 10): wheels with rubber that can sink or come off: `tyre`, `flat`, `flatRadius` and `rimRadius`; clear panes for vehicles whose people are to be seen; a machine gun on the patrol truck's turret with the tank gun's names (`mg_yaw`, `mg_pitch`, `socket_mg_muzzle`, `hand_mg_l`, `hand_mg_r`).
0.30: places for packs, grenades, smoke and a flashlight (section 3, "What is carried on the body"), slots `pack` and `mount`, gun node `flashlight`. An addition: nothing that existed changed.
0.31: parachute (section 13): type `equipment`, a canopy with its opening and steering as shape keys, and a pack with harness for each character. An addition: nothing that existed changed.
0.32: throwing a grenade lying down (section 6, "Prone"): `grenade_throw_prone` and `grenade_throw_prone_light`, two items in the hands at once. An addition: nothing that existed changed. (0.31 is kept for the parachute.)
0.33: throwing a pack with the left hand (section 3, "What is carried on the body"): six clips `throw_pack_*`, markers `pack_take` and `pack_release`, and pairings for the packs with `handSocket` `socket_hand_l`. An addition: nothing that existed changed.
0.34: seven class outfits (section 3, "Removable gear"): which soldiers share their skin images, and a soldier without a helmet has no `helmet`, `headset` or `hair_helmet` node; each class carries its own things on the left thigh: `carries` in the manifest, and the places `socket_charge_l`, `socket_charge_r` and `socket_repair` (section 3, "What is carried on the body"). An addition: nothing that existed changed.
0.35: `grenade_throw` shows the grenade being taken off the vest: `grenade_spawn` comes earlier (0.333 s) and marks the moment it leaves its place (section 3, Markers). Names and the times of the pin and the release are unchanged. (0.34 is kept for the rebel outfits.)
0.36: sliding down a rope from the transport helicopter (section 14): type `equipment` with `kind` `rope`, eight clips `rappel_*`, clip fields `rootPath`, `ropeAhead`, `ropeLeft`, `ropePull` and `ropeGrip`. An addition: nothing that existed changed.
0.37: shooting with the pistol when downed (section 6, "Pistol when downed"): nine clips `*_downed_light`; the shot is an additive clip that is not a hit reaction. An addition: nothing that existed changed.
0.38: the clips of an animation package ship in two files (section 5, "Two clip files"): `files.animations`, needed before play, and `files.animationsLater`, loaded in the background. Each clip names its file in `file`. The budget for the first download counts the first file only. **A reader that loads only `files.animations` no longer finds the vehicle, parachute and rappel clips.** No clip changed.
0.39: taking the breach pack, the proximity bomb and the repair tool from the left thigh and putting them back (section 3, "What is carried on the body"): twelve clips `draw_*` and `stow_*` for the tools, and the clip field `held`. `carries` names the item that is taken first at the front. `ready_repair` holds the tool 7.5 cm further out, clear of the pouches on a vest. The rest is an addition.
0.40: the grappling hook (section 15): type `equipment` with `kind` `grapple`, sixteen clips `grapple_*`, `draw_grapple` and `stow_grapple`, clip fields `wallAhead`, `climbSpeed`, `sideSpeed`, `aimDirection`, `sillAbove`, `windowLeft`, `edgeAbove` and `edgeAhead`. An addition: nothing that existed changed.
0.41: swimming and diving (section 16): eleven clips `swim_*` and `dive_*` in the second clip file, clip fields `surface`, `pivot` and `edge`, and `rootPath` as in section 14. An addition: nothing that existed changed.
0.42: a window that breaks (section 11): the blocks `window_open`, `glass_bit` and `wood_bit` and the list `files.windowBreak` in a building kit. An addition: nothing that existed changed.
0.43: in through a window (section 6, "Windows"): clips `vault_window`, `vault_window_run` and `break_window`, markers `window_break` and `window_clear`. An addition: nothing that existed changed.
0.44: boats ("Boats" in the section on vehicles): the `boat` record, joint kinds `jet`, `bucket`, `steer` and `ramp`, slides of kind `wheel`, suspension type `strut`, `steerSign` and `faces`; and `pitchDeg` on a vehicle's collision box, which a reader must apply where it is present. Existing packages do not change.
0.45: the attack boat ("Boats" in the section on vehicles): `guns[]` with two barrels, `lowest` on a gun joint, the roof gun's ring under the name `mg_ring`, and the nodes `light_search_<l|r>`. An addition: nothing that existed changed.
0.46: aiming on the grappling hook (section 15): new clips `grapple_aim_ahead` and `grapple_aim_half_l`; each direction is mixed with its neighbour, no longer right with left. An addition: the older clip names, lengths and directions are unchanged.
0.47: tools lying down (section 6, "Prone"): 19 new clips for the long gun, the items of the left thigh, charges, mending, detonator and binoculars, all in the later clip file. `held` is also used for binoculars, in `socket_hand_r`. An addition: nothing that existed changed.
0.48: new type `ship` (section 17): a ship in three levels with its insides as own parts, a walking surface, guns with command posts, lift, radar and named places. Nothing else changed.

This contract defines what a runtime package in this repo contains and how the game is to read it. The game must be able to integrate assets from this document and the published files alone.

Read [character-realism-reference.md](character-realism-reference.md) before authoring humanoids.

## 1. Units and axes

| Convention | Rule |
|---|---|
| Units | 1 unit = **1 meter**. |
| Up | glTF **+Y** (Blender +Z; the exporter converts). |
| Front | glTF **+Z**, which is the glTF spec's "front" (Blender **−Y**). |
| Left | glTF **+X** is the asset's **left**. |
| Character origin | On the floor, between the feet, under the pelvis. A standing character has `min.y = 0`. |
| Weapon origin | At the `grip` node. The weapon's front (muzzle) points **+Z**. |
| Vehicle origin | On the ground plane, at the centre of the wheelbase. Front is **+Z**. See section 10. |
| Scale | All exported scales are 1. Transforms are applied in Blender before export. |
| Time | Seconds. Clips are authored at **30 fps**. |

## 2. Identity and versions

- **Asset ID:** `<type>.<name>`, in lower snake case. Examples: `character.rugged_operator`, `weapon.rifle_generic`, `animations.male_operator`. Types: `character`, `weapon`, `vehicle`, `animations`, `equipment` and those in the later sections and the environment and sound contracts.
- **Version:** semver.

  | Change | Bump |
  |---|---|
  | A bone, node, socket, clip or marker is renamed or removed | MAJOR |
  | A new clip, socket or LOD is added | MINOR |
  | Mesh, texture or animation changes keep every name | PATCH |

- Each package directory holds one `manifest.json`: `art/<category>/<name>/export/manifest.json`. Animation packages live in `art/animations/<body class>/export/`.
- An animation package follows the table for its clips. A character names a compatible range of it (`^x.y.z`); a new clip in the package is a MINOR bump of the package, not of the characters. Animation packages start at 1.0.0, so a character's `^1.0.0` accepts every later clip batch (1.1.0, 1.2.0, …) without a new character version; below 1.0.0 a caret range would stop at the next minor version.
- IDs are unique across the repo. Validation enforces this.

## 3. Stable names

### Character deform skeleton

The skeleton is shared by every LOD and every clip file.

```
root
└─ pelvis
   ├─ spine_01 ─ spine_02 ─ spine_03
   │                         ├─ neck_01 ─ head
   │                         ├─ clavicle_l ─ upperarm_l ─ lowerarm_l ─ hand_l ─ (fingers)
   │                         │               ├─ upperarm_twist_01_l   ├─ lowerarm_twist_01_l
   │                         │               └─ helper_deltoid_l      └─ helper_elbow_l
   │                         └─ clavicle_r … (mirror)
   ├─ thigh_l ─ calf_l ─ foot_l ─ ball_l
   │  ├─ thigh_twist_01_l
   │  ├─ helper_glute_l
   │  └─ helper_knee_l   (at the knee joint centre; turns half as far as calf_l)
   └─ thigh_r … (mirror)
```

- **Fingers:** `thumb_01..03_<s>` (`thumb_01` is the CMC/metacarpal), then `index_`, `middle_`, `ring_`, `pinky_01..03_<s>`.
- Side suffix is `_l` / `_r`. Left means the character's left (+X).
- `root` stays at the origin and carries no motion in in-place clips.

### Sockets

Sockets are non-deforming bones. They are exported as nodes and found by exact name.

| Socket | Parent | Purpose |
|---|---|---|
| `socket_hand_r` | `hand_r` | primary weapon grip (see *Hand socket frame*) |
| `socket_hand_l` | `hand_l` | support hand / off-hand item |
| `socket_back` | `spine_03` | medium weapon (carbine) on the back, muzzle down toward the left hip, stock over the right shoulder blade, grip toward the right hip |
| `socket_back_heavy` | `spine_03` | heavy weapon (launcher) on the back, rear end over the left shoulder, muzzle end down behind the right hip where the right hand takes it (turned end for end in 0.12), lying flat (sight toward the back), outer layer |
| `socket_holster_r` | `thigh_r` | light weapon (pistol) in the drop-leg holster |
| `socket_grenade_l`, `socket_grenade_r` | `spine_03` | grenade centre, clipped to the cummerbund sides (the carrier is rigid on `spine_03`); fuze up, oriented for the same-side hand to take it |
| `socket_tool` | `pelvis` | optional tool, stowed on the belt at the left rear |
| `socket_head` | `head` | helmet / headgear |
| `socket_pack_*`, `socket_charge_*`, `socket_repair`, `socket_grenade_c`, `socket_smoke_*`, `socket_flashlight` | per character | see "What is carried on the body" |

**Hand socket frame.** The origin is the centre of the grip handle, 2 cm off the palm, between the heel of the hand and the knuckles. A pistol grip rakes forward at the top by **18°** (`GRIP_ANGLE_DEG` in `06_rig.py`), so the socket's +Y (weapon up) and +Z (bore) are the hand's pinky→index and finger axes turned by that angle about the palm normal. A weapon whose `grip` node is its origin with identity rotation, and whose handle is raked 18°, attaches with no offset. A weapon with a different grip angle records the difference as its pairing offset.

### Removable gear

Some gear can be removed in play, for example a helmet that is shot off.

- **Worn copy:** each removable item ships as its own named mesh node in the character GLB, skinned 100 % to one bone. The helmet and headset use `head`. The game hides the item by toggling the node's visibility.
- **Baked shading:** removable items never occlude in the baked maps of the parts that stay (skin, hair, clothing). Their AO would stay behind as dark shapes once they are removed. The worn item's own contact shadow comes from real-time lighting.
- **Mesh nodes:** a character GLB has one node per role, the same in every LOD: `body` (skin, eyes, brows, lashes), `hair`, `hair_helmet`, `clothing`, `gear`, `helmet`, `headset`. The manifest lists them in `meshNodes`; `defaultHidden` names the ones the game hides at spawn, and `removable` says which hair variant goes with each state.
- **Shared skin images:** the class outfits of one side have the same head and hands (`rugged_operator`, `iron_medic`, `iron_support`, `iron_engineer`, `iron_recon`; and `rebel_assault`, `rebel_medic`, `rebel_support`, `rebel_engineer`), with the same UVs. The images of their material `M_<name>_skin` are the same bytes in every GLB of the same level. Compare the embedded images (length and content, or a hash) when loading and keep one texture for all.
- **Fewer nodes:** a character ships only the nodes it needs. One whose hair is always covered has no `hair` or `hair_helmet`, a bare-headed one (`iron_recon`) has `hair` but no `helmet`, `headset` or `hair_helmet`, and a uniform with one material for all that is worn has `clothing` and no `gear`. Read `meshNodes`; do not expect the full list.
- **Hair variant:** a hair variant fitted under the item is shipped with it. The character GLB has `hair` for a bare head and `hair_helmet` for a helmet; show exactly one.
- **Loose copy:** the same item is also published as a standalone GLB prop. Its origin is the matching socket frame, so `prop.world = socket.world` places it exactly where the worn copy was.
- **Shared textures:** the prop uses the same texture file as the character's gear set; it references the file rather than embedding a copy. A loose item adds no texture download.
- **Ownership:** the game hides the worn copy, spawns the prop, and owns the hit, the physics and the outcome. This package supplies only the meshes, the socket and a draft collider.

### Standard loadout

Every character is designed and animated for the same loadout, so weapons and characters can be swapped freely.

| Slot | Example | Stowed at | In use at |
|---|---|---|---|
| Heavy | launcher | `socket_back_heavy` | `socket_hand_r` + `support_hand` |
| Medium | carbine | `socket_back` | `socket_hand_r` + `support_hand` |
| Light | pistol | `socket_holster_r` | `socket_hand_r` |
| Grenades | hand grenade | `socket_grenade_l`, `socket_grenade_r` (on the cummerbund) | `socket_hand_r` |
| Tool (optional) | breaching or entrenching tool | `socket_tool` | `socket_hand_r` |

- **One item in hand.** Everything else stays stowed. For example, a pistol is in hand while the carbine and launcher are both on the back.
- **Both back sockets at once.** The carbine and the launcher cross diagonally on the back without clipping each other, the carrier or the helmet. The launcher is the outer layer. Check this with blockouts in every compatible pose.
- **Size envelopes.** Each slot has a maximum size so any weapon of that class fits its stow socket and the clips. Record the envelope in the pairing data when the first blockout of each class is made.
- **More than one medium weapon.** `weapon.rifle_generic` (assault), `weapon.smg_generic` (medic), `weapon.lmg_generic` (support) and `weapon.marksman_generic` (recon) all fill the medium slot; a soldier carries one of them. Grip, support hand, magazine, stock and sight line are in the same places, so a pairing with the carbine and its `medium` clips serve them all. The manifest's `class` names the soldier class a gun was made for; the game may ignore it. Exception: `reload_medium` does not suit the machine gun's box, which is wider than a magazine.
- **The grenade launcher** (`weapon.grenadier_generic`) is a medium weapon too: it is held, aimed, drawn, stowed and carried prone with the `medium` clips. Only shooting and loading are its own (`fire_pump`, `reload_shell_*` and their prone versions). It is loaded round by round, so it has `load_port` and `round` in place of `magazine`. The game may give it a key of its own.
- **Stow fit.** Backs and guns differ, so a character's manifest carries `stowFit`: per gun a `position` (metres) and `quaternion` (x, y, z, w) in glTF axes, the local transform of the stowed gun under its stow socket. The launcher's entry has `over`, with a transform for each medium gun it can lie over; its own `position` and `quaternion` are for the carbine. A gun without an entry gets no offset. In the hand nothing changes. The draw and stow clips meet the gun at the bare socket: in a draw clip fade the fit out (position to zero, rotation to identity) from the start of the clip to its first `attach_hand*` marker, and in a stow clip fade it in over 0.3 s after `attach_stow`. `npm run stow:fit -- --write` computes the fits from the published meshes; run it after exporting a character or a long gun.
- **No slings for now.** Weapons are stowed without slings (user decision, 2026-12-21). If slings are added later, they belong to the weapon model, never to the character.
- **Clips per slot:** `draw_<slot>` and `stow_<slot>` (slots: `heavy`, `medium`, `light`, `tool`), plus `grenade_throw`. Slot changes chain a stow and a draw.
  - Held loops: `ready_medium` (low ready) and `aim_<slot>` (`aim_medium`, `aim_light`, `aim_heavy`). A draw ends in its held pose: `draw_medium` at `ready_medium`, `draw_light` at `aim_light`, `draw_heavy` at `aim_heavy`; a stow starts there.
  - Reloads: `reload_medium` starts and ends at `ready_medium`; `reload_light` at `aim_light`; `reload_heavy` at `aim_heavy`.
  - Loading round by round: `reload_shell_start` once from `ready_medium`, `reload_shell_load` once per round, `reload_shell_end` once (it works the pump) back to `ready_medium`. The three meet exactly, so play them without a fade. To break off after a round, go to `reload_shell_end`.
  - Shooting: `fire_heavy` and `fire_pump` start and end in the aim's first pose, with `fire` at time 0. The other weapons have no shooting clip; the game makes their kick.
  - Loadout clips are in place, like locomotion. The lower body may be blended with locomotion by the game; that is its choice.
- **Markers:**
  - `attach_hand` and `attach_stow` mark the frame the item moves between sockets.
  - `attach_hand_r` and `attach_hand_l` (`draw_heavy`, `stow_heavy`): that hand carries the item by the body of the weapon, not by the grip, between its stow socket and the grip. At the marker, parent the item to `socket_hand_r` or `socket_hand_l` keeping its world transform. The next marker moves it on: the other hand in the same way, `attach_hand` to `socket_hand_r` with the usual grip alignment, `attach_stow` to its stow socket with the usual alignment. `draw_heavy` runs `attach_hand_r`, `attach_hand_l`, `attach_hand`; `stow_heavy` runs `attach_hand_l`, `attach_hand_r`, `attach_stow`. The clip brings the item to within a few millimetres of each of those places, so the switch does not jump.
  - `attach_grip` (`reload_heavy`, `reload_prone_heavy`): the launcher is in the right hand at the start. At `attach_hand_l` it goes to the left hand as above, and at `attach_grip` back to `socket_hand_r` with the usual grip alignment.
  - `breech_open`, `rocket_take`, `rocket_in`, `rocket_home`, `breech_shut` (rocket launcher), `round_take`, `round_in`, `pump_back`, `pump_forward` (grenade launcher) are cues for sound and the ammunition count. The parts themselves move by `nodeTracks` (section 6).
  - `grenade_spawn` marks when the grenade goes from its place to the hand: at that moment show it in `socket_hand_r` and hide the one at `socket_grenade_r` (for a smoke grenade, the one it is taken from). In `grenade_throw` the hand is then on `socket_grenade_r`, so nothing jumps. Read the time from the manifest; `grenade_pin` marks the left hand pulling the pin (presentation only); `grenade_release` marks when it leaves the hand.
  - `mag_out` and `mag_in` (reloads): at `mag_out` the magazine node moves to `socket_hand_l`, keeping its world transform; at `mag_in` it returns to the weapon at its own local transform. The clip brings the hand back to the same place relative to the weapon, so the magazine seats exactly. What happens to ammunition is the game's decision.
  - As with all markers, the game owns which item is equipped and every outcome.

### Tools

Four items fill the slot `tool`. The manifest's `use` says what each is for: `repair` (`weapon.repair_tool`), `detonator` (`weapon.detonator`) and `charge` (`weapon.breach_pack` on walls and vehicles, `weapon.proximity_bomb` on the ground).

- **In the hand.** The repair tool and the detonator hang on `socket_hand_r` by their origin, like a pistol. A charge's origin is the middle of the side that sticks, so the hand holds it by the node `hand` instead: the pairing says `"handNode": "hand"`, and `charge.root.world = socket_hand_r.world × inverse(hand.local)`.
- **Clips.** All are for the upper body: play the legs from any standing, walking or crouched clip (section 6, "Weapon clips over locomotion legs").

  | Clip | Use |
  |---|---|
  | `ready_repair`, `aim_repair` | the repair tool carried low, and held up to the work with both hands |
  | `use_repair` | mending, a 3 s loop from and to the first pose of `aim_repair`. The flame and sparks are the game's, at `muzzle` |
  | `ready_charge`, `aim_charge` | a charge carried in front of the belly in both hands, and held out in front |
  | `stick_charge_wall` | the breach pack onto a wall in front, from `ready_charge` to empty hands |
  | `stick_charge_ground` | the proximity bomb onto the ground, from `ready_charge` to empty hands. Made for the legs of `crouch_idle` |
  | `ready_detonator`, `press_detonator` | the detonator in the right hand; thumb up, one press, and back to `ready_detonator` |

- **`charge_stick`** marks when the charge is in its place. At the marker take it out of the hand and ease it from there to its place in 0.14 s. The bomb lands on its front edge, so it still has 24° to go; the pack is there already. The clip field `placed` says where that is from the character's origin: `position` (metres) and `quaternion` (x, y, z, w) of the charge's root in glTF axes. The pack sticks on with its handle to the character's right and a little up. For the wall, stand the character so that its face is `placed.position[2]` in front; for a place nearer, farther or higher the game moves the hands (IK) or eases the charge there at the marker. `placed` of the ground clip counts for the legs of `crouch_idle`.
- **`detonate`** marks the press. The game decides what blows up, and when.

### What is carried on the body

Each thing has a place of its own, so everyone sees how much a soldier has left. Put the item's root on the place with no offset, and take it away when it is used.

| Place | Item | Where |
|---|---|---|
| `socket_pack_l`, `socket_pack_r` | `weapon.medpack` or `weapon.ammo_pack`; both fit both | Outside of the left thigh, `_l` above `_r`, for the left hand. On `iron_medic`: `_l` on the rear of the medical bag at his left hip, `_r` on the thigh below the bag |
| `socket_charge_l`, `socket_charge_r` | Assault: `weapon.breach_pack`. Recon: `weapon.proximity_bomb` | Outside of the left thigh. Breach packs side by side, `_l` in front. Bombs one above the other, `_l` above |
| `socket_repair` | Engineer: `weapon.repair_tool` | Outside of the left thigh, nozzle down, grip to the rear |
| `socket_grenade_l`, `socket_grenade_r`, `socket_grenade_c` | `weapon.grenade_generic` | Sides of the vest; `_c` is behind `_r`, for the right hand |
| `socket_smoke_l`, `socket_smoke_r` | `weapon.smoke_grenade` | Left flank behind the grenade, `_l` in front of `_r` |
| `socket_flashlight` | `weapon.flashlight` | On top of the right shoulder, at its front |

- **Who carries what:** the manifest's `carries` names the things of the class and their places, for example `{"weapon.breach_pack": ["socket_charge_l", "socket_charge_r"]}`. Medics carry two medpacks, Supports two ammo packs, Assaults two breach packs, Recons two proximity bombs and Engineers one repair tool. Do not hang them on another class. The pack places are on every character, but only the classes that carry packs use them. A character without `carries` belongs to no class.
- **Smaller on the leg:** the nodes `socket_charge_*` and `socket_repair` have a scale (breach pack 0.50, proximity bomb 0.48, repair tool 0.70). The item still hangs on them with no offset. In the hand it has its full size.
- **Taking them and putting them back:** clips for the upper body, 1.7 s each. The left hand takes the item from the thigh and the right hand gets it in front of the belly.

  | Item | Standing, walking | Over the legs of `crouch_idle` | From, to |
  |---|---|---|---|
  | Breach pack | `draw_breach`, `stow_breach` | `draw_crouch_breach`, `stow_crouch_breach` | empty hands, first pose of `ready_charge` |
  | Proximity bomb | `draw_bomb`, `stow_bomb` | `draw_crouch_bomb`, `stow_crouch_bomb` | the same |
  | Repair tool | `draw_repair`, `stow_repair` | `draw_crouch_repair`, `stow_crouch_repair` | empty hands, first pose of `ready_repair` |

  - `draw_*` has the markers `attach_hand_l` (0.50 s) and `attach_hand` (1.20 s), `stow_*` has `attach_hand_l` (0.50 s) and `attach_stow` (1.20 s). At `attach_hand` the item is on `socket_hand_r` as in the ready clip, at `attach_stow` it is back on its place.
  - Between the two markers the item is in the left hand. The clip field `held` says how: `position` (metres) and `quaternion` (x, y, z, w) of its root in `socket_hand_l` at full size. With the size `k` of that moment: `item.world = socket_hand_l.world × translate(k × position) × rotate(quaternion) × scale(k)`.
  - `k` goes from the scale of the place to 1 between the markers (`stow_*`: from 1 to that scale), smoothly (`3u² − 2u³`). In the first 0.1 s ease position and turn from the place into the hand (`stow_*`: in the last 0.1 s, from the hand to the place).
  - Take the first item in `carries` that is left, and fill the places from the back of the list. The hand reaches for the first place; an item on the second one is eased into the hand in the same 0.1 s.
  - Where a charge is stuck in place, the `stick_charge_*` clips follow `ready_charge` as before.
- These are plain nodes under a bone, not joints of the skin: `skeleton.boneCount` does not count them and no clip moves them. Each character has its own, so read them from its GLB.
- **Packs and smoke** point their +Z out from the body and +Y up. The packs' origin is the middle of the back; the smoke grenade's is the middle of the can, as the hand holds it.
- **In the hand:** a pack goes in the left hand by its node `hand`: `pack.root.world = socket_hand_l.world × inverse(hand.local)`. The smoke grenade is held and thrown as the hand grenade, by its origin, with `grenade_throw`.
- **Throwing a pack:** the left hand takes it and tosses it underarm while the right hand keeps the gun.
  | Clip | In the right hand | Plays on | Length, `pack_take`, `pack_release` |
  |---|---|---|---|
  | `throw_pack_medium`, `throw_pack_light` | carbine or grenade launcher; pistol | upper body over standing or walking legs, from and to `ready_medium` / `ready_light` | 1.8 s, 0.50, 1.067 |
  | `throw_pack_crouch_medium`, `throw_pack_crouch_light` | the same | upper body over the crouch | 1.8 s, 0.50, 1.067 |
  | `throw_pack_prone`, `throw_pack_prone_light` | the same | whole body, from and to the first pose of `prone_idle` / `prone_idle_light` | 2.0 s, 0.667, 1.233 |

  From `pack_take` the pack goes from its place to the left hand; ease it over 0.1 s, since one clip serves both places and the hand goes between them, nearer `_l`. On `iron_medic` the upper place is on the bag, farther from the hand. At `pack_release` the pack is let go, forward and a little up. If the clip is broken off before that, no pack is thrown. There is none for the rocket launcher, which needs both hands.
- **On the ground** a pack lies on its back: turn its +Z up. The origin is then on the ground.
- **The flashlight** hangs under a gun by the gun's node `flashlight`, with no offset. All seven guns have it. On the shoulder it stands upside down on its clamp. The light leaves at its node `beam`, along +Z. Show it on the gun in the hand or on the shoulder, not on both. A holstered pistol does not carry it: the holster has no room.
- **Which way the light points:** on the shoulder `beam` turns with the chest: at most 6° up when he stands, and up to 26° to his right when he aims a long gun. Take the place from the node and, if the light shall go where he looks, the direction from the aim.
- An asset's `places.json` says where they are; `npm run places` writes them into the exported files and `npm run places -- --check` measures how far each item gets into guns, limbs, ground and the others.

### Weapon nodes

| Node | Meaning |
|---|---|
| `grip` | Origin. Aligns to `socket_hand_r`. |
| `support_hand` | Target frame for `hand_l` (IK or check). |
| `muzzle` | Front of the bore. +Z is the fire direction. |
| `magazine` | Magazine attach frame. The magazine mesh is a child. |
| `stock_butt` | Shoulder contact reference (the butt pad, or the shoulder rest under a launcher tube). |
| `sight` | Sight line: the eye looks along its +Z. Aim clips place the eye behind it. |
| `bolt`, `charging_handle`, `slide`, … | Moving parts, if animated. The moving mesh is a child. |
| `rocket`, `breech`, `backblast` | Rocket launcher: the rocket (hide it when fired; the same node can fly), the nozzle that swings up to load, and where the blast leaves (+Z points backwards). |
| `pump`, `lifter`, `round`, `load_port` | Pump-action grenade launcher: the sliding grip (`bolt` moves with it), the plate under the port, one round, and the port it goes in by. `round` rests inside the receiver behind `lifter`. |
| `optic` | Sight or scope, a part of its own with its mounts. Hide it together with the lens nodes to show the gun without it. |
| `bipod` | Folded legs. Turn the node about its left axis (+X) by `referenceDimensions.bipodStandDeg` to stand them. |
| `hand` | Charges: the middle of the handle, where the right hand holds it (see "Tools"). Packs: where the left hand holds it. |
| `lamp`, `button` | Charges and detonator: the light in the side's colour, and the button under the thumb. |
| `flashlight` | Where `weapon.flashlight` hangs under the barrel, with no offset. |
| `beam` | Flashlight: where the light leaves, along +Z. |
| `eject` | Ejection port. +Z is the direction a spent case leaves in. |
| `lens_front`, `lens_rear` | Scope lenses; each lens is a mesh of its own under the node, with the glass material. Both share one texture: the front coating in its left half, the eyepiece picture with a reticle in its right half (u 0.5–1). An open sight has only `lens_front`, a see-through pane (alpha blended). To show a live scope picture, give the `lens_rear` mesh a material of its own and map u from 0.5–1 to 0–1. |

**Required nodes by slot** (the manifest's `slot`; the validator enforces them):

| Slot | Required nodes |
|---|---|
| `heavy` | `grip`, `support_hand`, `muzzle`, `stock_butt` |
| `medium` (default) | `grip`, `support_hand`, `muzzle`, `magazine` (or `load_port`), `stock_butt` |
| `light` | `grip`, `muzzle`, `magazine` |
| `grenade`, `tool` | `grip` |
| `pack` | `grip` (middle of its back), `hand` |
| `mount` | `grip` (face of the clamp), `beam` |

A weapon manifest also lists its extra `nodes`, and may carry `envelope` (bounds in weapon space, the slot's size record), `referenceDimensions` (grip angle, bore height, length of pull, travel of moving parts) and `nodeFrames` (each node's origin, `forward` and `up` in weapon space as (forward, up, left), for integrators without a glTF loader).

## 4. Attachment rule

Every attachment frame (socket or weapon node) uses the **asset-root axes**: +Z forward, +Y up, +X left.

**Attach:** `weapon.root.world = socket.world × inverse(grip.local)`.

Because the origin *is* the grip, this reduces to `weapon.root.world = socket.world`. In three.js, `socket.add(weaponRoot)` with an identity local transform does the same.

A pairing that needs an offset records it in the pairing data. The target is **no offset**.

## 5. Package files

| File | Contents |
|---|---|
| `<name>_lod0.glb`, `<name>_lod1.glb` | Skinned meshes and the skeleton, **no animations**. Both LODs use the same skeleton names. |
| `<body class>_anims.glb`, `<body class>_anims_later.glb` | In the body class's **animation package**: the class skeleton plus the clips, in two files (section 5, "Two clip files"); no meshes. It binds by bone name, so one package drives every character of the class, and clips update without touching meshes. |
| `<name>.glb` | Weapons and props: single file, mesh plus moving parts and any clips. The manifest names it in `files.model`. |
| `<name>_close.glb` | Weapon close-up level for the local player's first-person view (`files.closeUp`, optional). Same nodes, frames and UV layout as `files.model`, with more triangles and larger textures. Load it only for the weapon the local player carries. |
| `manifest.json` | Described below. |
| `textures/*.ktx2` | Only if textures are external. The default is embedded. |

## 6. Manifest v1

The validator in `scripts/validate.ts` enforces this schema. A character:

```jsonc
{
  "manifestVersion": 1,
  "id": "character.rugged_operator",
  "type": "character",               // character | weapon | vehicle | animations
  "version": "0.7.0",
  "bodyClass": "male_operator",
  "template": "humanoid_base@1.2.0", // the template version that built it
  "animations": { "id": "animations.male_operator", "versions": "^1.0.0" },
  "files": {
    "lods": [ { "level": 0, "file": "rugged_operator_lod0.glb", "screenHeightMin": 0.25 },
              { "level": 1, "file": "rugged_operator_lod1.glb" } ],
    "ragdoll": "rugged_operator_ragdoll.json"
  },
  "skeleton": { "root": "root", "boneCount": 76 },   // 67 deform + 9 sockets
  "sockets": ["socket_hand_r", "socket_hand_l", "socket_back", "socket_back_heavy", "socket_holster_r",
              "socket_grenade_l", "socket_grenade_r", "socket_tool", "socket_head"],
  "meshNodes": ["body", "hair", "hair_helmet", "clothing", "gear", "helmet", "headset"],
  "defaultHidden": ["hair"],                     // nodes the game hides at spawn
  "removable": [ { "node": "helmet", "bone": "head", "socket": "socket_head",
                   "hairWhenWorn": "hair_helmet", "hairWhenRemoved": "hair" },
                 { "node": "headset", "bone": "head", "socket": "socket_head" } ],
  "hitRegions": { "head": ["head", "neck_01"], "torso": ["pelvis", "spine_01", "spine_02", "spine_03"],
                  "arm_l": ["clavicle_l", "…"], "arm_r": ["…"], "leg_l": ["…"], "leg_r": ["…"] },
  "pairings": [ { "with": "weapon.rifle_generic", "versions": "^0.1.1", "slot": "medium",
                  "stowSockets": ["socket_back"], "handSocket": "socket_hand_r", "supportNode": "support_hand",
                  "clips": ["ready_medium", "aim_medium", "draw_medium", "stow_medium", "reload_medium"],
                  "offset": null, "magazine": "mag_out: … mag_in: …" } ],
  "provenance": { "sources": ["MPFB2 (CC0)"], "license": "…", "authoredWith": "Blender 5.3.1" }
}
```

Its animation package, shared by every character of the body class:

```jsonc
{
  "manifestVersion": 1,
  "id": "animations.male_operator",
  "type": "animations",
  "version": "1.0.0",
  "bodyClass": "male_operator",
  "template": "humanoid_base@1.2.0",
  "builtFrom": "character.rugged_operator@0.7.0",   // the class's reference character
  "files": { "animations": "male_operator_anims.glb", "animationsLater": "male_operator_anims_later.glb" },
  "skeleton": { "root": "root", "boneCount": 76 },
  "clips": [
    { "name": "idle", "file": "animations", "loop": true },
    { "name": "vehicle_drive", "file": "animationsLater", "loop": true },
    { "name": "walk", "file": "animations", "loop": true, "referenceSpeed": 1.4, "markers": [ { "name": "foot_l_down", "time": 0.0 } ] }
  ],
  "provenance": { "sources": ["…"], "license": "…", "authoredWith": "Blender 5.3.1" }
}
```

- **Animation package:** load the character, then the animation package it names, at a version inside `animations.versions`. Every bone the clips animate exists in the character (the validator checks this), and both have the same `bodyClass`. The clip fields below live in the animation package's `clips`.
- **Two clip files.** `files.animations` holds what a player needs from the start: moving, vaults, weapons, grenades, packs, tools, hits, going down and helping up. `files.animationsLater` holds what comes later in a game: vehicle seats (`vehicle_*`), the parachute (`skydive_*`, `parachute_*`) and the rope (`rappel_*`). Load the first before play and the second right after, in the background.
  - A clip's `file` is the key in `files` of the file it is in. A clip without `file` is in `files.animations`, and a package may have no second file. Find a clip by this field, not by its name: a later version may move one.
  - Both files have the same skeleton with the same rest pose and no meshes. Bind their clips to the same mixer; they mix with each other like clips of one file.
  - Until the second file is there, do not start what needs it (board, jump, go down the rope), or let the character keep its last pose.
- A weapon keeps its own clips (moving parts) in `files.model` and `clips`.

- **LOD switch:** `screenHeightMin` is the fraction of the viewport height the character must cover to use that LOD. The game picks the first LOD (lowest level) whose minimum is met; the last LOD has no minimum and is used below every other threshold. Example: LOD0 at ≥ 0.25, LOD1 otherwise.
- Clip **names** are the glTF animation names in the animation package's files.
- `referenceSpeed` is in m/s. It is required for in-place locomotion clips.
- `moveDirection` (`forward`, `backward`, `left` or `right`, in the character's frame) is the direction the game moves the entity at `referenceSpeed` while the clip plays. Missing means `forward`. The character keeps facing forward, so a sideways or backward clip plays with the body facing the aim. Every locomotion loop starts on `foot_l_down`, so loops of different directions blend in phase: carry the normalized time over when switching, or line up the `foot_l_down` markers.
- **Weapon clips over locomotion legs.** The game may play the legs (`root`, `pelvis` and the legs) from a locomotion clip and the upper body (`spine_01` and everything under it) from a weapon clip (`ready_*`, `aim_*`, `reload_*`, …). Keep the upper body's rotation as the weapon clip authored it: set `spine_01`'s rotation to legs pelvis⁻¹ × weapon-clip pelvis × weapon-clip `spine_01` (local rotations, sampled from the two clips at their own times; a clip without a `pelvis` or `spine_01` track has that bone at its rest rotation). Without this, the weapon clip's own stance (the carbine and launcher aims turn the hips about 20° to the right) and the legs' pelvis turn and tilt swing the weapon: over square legs the carbine points about 20° left. With it, the weapon points where the clip aims it, and the upper body still moves with the pelvis position. The locomotion clips keep the pelvis facing forward, so the upper body stays over the hips.
- **Moving parts of a weapon** (`nodeTracks`, `handItem`). A weapon clip may say how the weapon's own nodes move while it plays. Weapons ship no clips of their own for this; the game applies the numbers each frame, at the clip's own time, to the weapon in hand.

  ```jsonc
  "nodeTracks": {
    "breech": { "turnDeg": [[1.02, 0], [1.28, 105]] },
    "rocket": { "visible": [[0, 0], [1.66, 1]], "along": [[2.62, -0.56], [2.84, -0.39], [2.98, 0]] }
  },
  "handItem": { "node": "rocket", "socket": "socket_hand_r", "from": 1.66, "to": 2.42,
                "position": [0.01, -0.02, 0.03], "quaternion": [0, 0, 0, 1] }
  ```

  - Each track is `[seconds, value]` in rising order. Before the first key it has the first value, after the last key the last. Between keys ease with `s²(3 − 2s)`.
  - `along` and `up` are metres from the node's own place, along the weapon's +Z (forward) and +Y. `turnDeg` turns the node about its own +X (left): a positive angle swings the part behind the hinge up.
  - `visible` is 0 or 1 and switches at its key without easing.
  - `handItem`: from `from` until `to` the node is a child of `socket` at `position` and `quaternion` (x, y, z, w). Then it goes back to the weapon and its tracks. The two places meet, so nothing jumps.
  - When the clip ends or is broken off, put every node back at its own place. The rocket's visibility is the game's: show it while a rocket is loaded.
  - Three.js: see `updateParts` in `workbench/src/main.ts`.
- **Markers** are presentation cues in seconds from clip start. Examples: `foot_l_down`, `foot_r_down`, `mag_out`, `mag_in`, `bolt_release`. Traversal and downed clips add `hand_l_down` (`vault_medium`: the left hand meets the obstacle top) and `downed_elbow` (`downed_recover`: the left elbow takes the weight). The game owns gameplay outcomes such as reload completion and ammo.
- **Pairings** (in the character) list the item packages a character was tested with: `with` (asset id), `versions` (an exact version or `^x.y.z`; the validator fails a package outside the range), `slot`, `stowSockets`, `handSocket`, `supportNode`, the `clips` that play with it (names in its animation package), and `offset` (null: attaches with no offset). Retest and update a pairing when either package's geometry, transforms or markers change.
- **Additive clips** (`"additive": true`) are stored as full poses. The pose at `referenceFrame` (seconds = frame / 30; `0` = the first frame) is the reference: play the clip as the difference from it, on top of whatever is playing (three.js: `AnimationUtils.makeClipAdditive(clip, referenceFrame)` and `AdditiveAnimationBlendMode`). The hit reactions `hit_head`, `hit_torso`, `hit_arm_l` and `hit_arm_r` move only the upper body, peak at 0.07 s and settle by 0.55 s, so they layer over idle, walk, run and the weapon clips.
- **Clip joins.** Clips that follow each other are authored to meet, so a game can cut or crossfade between them without a pop or a foot slide. `npm run blend-check` measures every join on the exported package (add `--strict` to fail on one over its limit).
  - Every one-shot from a stand (`turn_*`, `jump_start`, `land`, `stand_to_crouch`, `crouch_to_stand`, `downed`, `revive_other_enter`, `revive_other_exit`) starts, and where it returns to a stand ends, in `idle`'s first pose with the same planted feet. `crouch_idle` starts in the pose the crouch transitions meet; `fall` in `jump_start`'s last; `downed_wave` in `downed_recover`'s last. Start these loops at time 0.
  - Vaults start and end in the first frame (`foot_l_down`) of the gait they replace: `vault_low` in `walk`, `vault_low_run` and `vault_medium` in `run`. Only the arms may differ.
  - A draw, stow or reload starts or ends in its held pose with the same elbow position.
  - Suggested fades: 0 where the poses meet exactly (after a turn or a traversal, with the entity move), otherwise 0.1 to 0.2 s; 0.25 s between gaits.
  - Between gaits, start the new clip at the old one's phase (time / duration) and, while they crossfade, run both at the new clip's tempo: time scale of the outgoing clip = its duration / the new duration.
- **Turns in place** (`turn_l_90`, `turn_r_90`) carry `turnDeg` (+ is to the character's left, about +Y). `root` stays still and the body ends turned: when the clip ends, rotate the entity by `turnDeg` and go on with an untransformed clip. Markers `foot_*_down` mark the steps.
- **Jump, fall and land** are in place, like locomotion. `jump_start` ends in the air (`takeoff` marker at the moment the feet leave the floor), `fall` loops, `land` starts on touchdown and ends in the relaxed stand (`idle`'s first pose). The game moves the entity and decides when each starts.
- **Traversal clips** (`vault_low`, `vault_low_run`, `vault_medium`) carry `referenceSpeed`, `travel` and `traversal`. `travel` is how far the body ends from where it started, in metres in the character's frame (`forward`, `left`, `up`). The root stays still, so when the clip ends the game moves the entity by `travel` and continues with an untransformed clip, as with `turnDeg`. `traversal` names the reference fixture in [traversal-testbed.md](traversal-testbed.md) with the dimensions the clip was authored against: `obstacleHeight`, `obstacleDepth`, `entryDistance` (from the start origin to the obstacle face), `exitDistance` (from the far face to the end origin), `approachSpeed`, `hand` (planted hand or null), `leadLeg` and, when it is not a plain step-over, `technique` (`step_on`: a foot steps onto the top; `speed_vault`: one hand plants and the body turns over the top). Start the clip at `entryDistance` from a matching obstacle; the game decides whether the traversal is allowed. The traversal clips start and end on the `foot_l_down` pose of the gait they belong to (`walk` for `vault_low`, `run` for the others), so the game can enter at that walk or run marker and return to the gait without a blend gap. `vault_medium` is played with the carbine in the right hand; it is listed in that pairing's `clips`.
- **Windows** (`vault_window`, `vault_window_run`, `break_window`). Traversal clips for the village's window (`window` in section 11: sill 1.00 m, opening 1.20 m wide and 1.25 m high, wall 0.30 m), carbine in the right hand. They work in and out, square on and in the middle of the window.
  - `vault_window` (2.4 s) from standing or walking: sits on the sill, left hand on it, and swings the legs through. Starts 0.90 m from the wall and ends 2.24 m further on, in `walk`'s first pose. Unlike the other vaults it is slower than the approach: 0.93 m/s on average.
  - `vault_window_run` (0.97 s) from running, 3.5 m/s all the way: feet first. Starts 1.42 m from the wall and ends 3.38 m further on, in `run`'s first pose. A whole window breaks at its marker `window_break` (0.267 s), when the boot meets the glass.
  - `break_window` (1.67 s): stands 0.90 m from a whole window and hits it twice with the butt. Starts and ends in `ready_medium`'s first pose, and the origin does not move, so `vault_window` can follow from the same place with a 0.2 s fade. `window_break` (0.467 s): change the window to `window_open` and start the burst (section 11). `window_clear` (0.933 s) is the second blow; it takes what is left and needs nothing but a sound.
  - **Which one:** running, `vault_window_run`, for a whole window too. Otherwise `vault_window`, after `break_window` if the window is whole. If it is open already, a `window_break` marker means nothing.
  - With another gun in the hands, put it away or change to the carbine first.
- **`holdLastFrame`**: the clip ends in a pose to hold (`downed`: lying on the front, `downed_ground` marker when the body reaches the floor). It is presentation only; the game owns the downed state and any ragdoll.
- **Downed after a ragdoll** (`downed_recover`, `downed_wave`). The game kills the character into its ragdoll. About 3 s later it blends from the final ragdoll pose to the first frame of `downed_recover` over `blendIn` seconds (0.4) and plays it. `startPose: "supine"` means the clip starts lying on the back, arms and legs loosely out, as a ragdoll settles; use it when the pelvis faces up (a prone variant can follow). `downed_recover` ends propped on the left elbow, head up; `downed_wave` loops from that pose, with the right hand waving, until the game revives or finishes the character. Both are presentation; the game owns the state. The body rests on the ground, so weapons stowed on the back sink into it.
- **Getting up again** (`downed_get_up`), once, 2.4 s, hands free with everything stowed: starts in `downed_wave`'s first pose and ends in `idle`'s, facing where the feet pointed. The origin does not move: under the hips lying down, between the feet standing. `downed_wave` may be left at any time with a 0.2 s fade. Markers: `hand_l_down`, `knee_down` (left), `foot_l_down`, `foot_r_down`.
  - With a helper on the casualty's left: start it 0.3 s after `revive_other_exit` starts, and move the helper 0.2 m back, to 0.90 m from the casualty, by about 0.9 s after that start. Measured clear at 0.90 m; closer, the left hand and boot meet the helper's boots at any timing.
- **Pistol when downed**, one hand; the left elbow carries him and stays on the ground. Full body, everything else stowed. The origin does not move.
  - `draw_downed_light` (1.5 s) starts in `downed_wave`'s first pose with empty hands and ends in `aim_downed_light`'s first pose; `attach_hand` moves the pistol from the holster to the hand. `stow_downed_light` is the way back, with `attach_stow`. Fade 0.2 s from `downed_wave` to the draw and from the end of putting away back to `downed_wave`: the poses are the same, but the wave is already moving.
  - **Aim:** `aim_downed_light` points straight ahead over the feet; `_up` 40 degrees up, `_down` 12 degrees down, `_l` and `_r` 45 degrees to his left and right. All five are loops of the same length: start them together and mix them by weight, for example 20 degrees up and 22 to the left = `_up` 0.5, `_l` 0.5 and `aim_downed_light` 0. The weights of the side and the height add up to at most 1; `aim_downed_light` gets the rest. A mix points within about 3 degrees of the direction asked for. Further to the side, turn the soldier.
  - `fire_downed_light` (0.5 s) is **additive**: play it on top of any mix of the aims, once per shot, marker `fire` at 0. It is not a hit reaction: a game that picks one of the additive clips at random must pick by name (`hit_*`).
  - `reload_downed_light` (2.37 s) starts and ends in `aim_downed_light`'s first pose; from another direction fade to that aim first (0.15 s). `mag_out` 0.40 and `mag_in` 1.65, as in `reload_light`; the new magazine comes from the left front pouch on the belt.
- **Revive, the helper** (`revive_other_enter`, `revive_other_loop`, `revive_other_exit`), in place, both hands free: stow the weapon first. Enter starts in `idle`'s first pose and ends on the right knee with the hands on the casualty; loop starts there and repeats until the game ends it; exit starts in the loop's first pose and ends in `idle`'s. Cancel at any time with a 0.2 s fade to exit or to locomotion.
  - `workPoint` (`forward`, `up` in metres from the helper's origin) belongs on the middle of the casualty's trunk; the hands work on its near half. Stand the helper `forward` (0.70 m) from the casualty's centre line, level with the casualty's origin (the hips), facing it. Best from the casualty's left: with `downed_wave` the right arm waves and would touch a helper on the right. Tested square to the casualty at 0.70 m; at 0.55 m the two heads meet. The hands do not hit exact points.
  - Markers: `knee_down` (the knee lands), `hands_on`, `hands_off`.
- **Prone** (`prone_idle`, `aim_prone_medium`, `prone_crawl`, `crouch_to_prone`, `prone_to_crouch`, `reload_prone_medium`), full body, with the carbine in hand and for flat ground. The origin is on the ground under the hips; on a slope the game tilts the entity to the ground about it. Do not play their upper bodies over other legs.
  - The body lies turned about 17° to the right of the way it aims, the feet to the left; the bore points straight ahead, about 0.3 m right of the origin and 0.27 m up. Read the `muzzle` node and the head for shots and camera.
  - `crouch_to_prone` starts, and `prone_to_crouch` ends, in `crouch_idle`'s hips and legs under `ready_medium`'s upper body joined joint by joint (local rotations kept). Both meet `prone_idle`'s first frame. From a stand, play `stand_to_crouch` first.
  - `prone_crawl` moves right elbow with left leg, then the other pair; elbows and feet stay put on the ground at `referenceSpeed`. It may be played backwards to crawl back at the same speed.
  - `reload_prone_medium` starts and ends in `prone_idle`'s first pose; its length, `mag_out` and `mag_in` equal `reload_medium`'s.
  - **Rocket launcher:** `prone_idle_heavy`, `aim_prone_heavy`, `prone_crawl_heavy`, `crouch_to_prone_heavy`, `prone_to_crouch_heavy`, `fire_prone_heavy` and `reload_prone_heavy` work as the carbine's do, with `aim_heavy`'s upper body in the crouch. For the reload the launcher is laid on its side on the ground before the chest. The blast leaves close over the legs; the game decides whether it matters.
  - **Grenade launcher:** the carbine's prone clips, with `fire_prone_pump` (from `aim_prone_medium`) and `reload_prone_shell_start`, `_load` and `_end` (from `prone_idle`) for its own.
  - **Pistol:** `prone_idle_light`, `aim_prone_light`, `prone_crawl_light`, `crouch_to_prone_light`, `prone_to_crouch_light` and `reload_prone_light` work as the carbine's do, with `ready_light`'s upper body in the crouch and `reload_light`'s times. `fire_prone_light` is one shot from and to `aim_prone_light`'s first pose. `draw_prone_light` starts in `prone_idle_light`'s first pose with empty hands and ends in it with the pistol (`attach_hand` at the holster); `stow_prone_light` is the way back (`attach_stow`). Drawing covers the pistol only: a longer weapon in the hands goes to its stow socket before, by the game.
  - **Throwing a grenade:** `grenade_throw_prone` (carbine or grenade launcher in hand) and `grenade_throw_prone_light` (pistol), 2.8 s, start and end in the first pose of `prone_idle` and `prone_idle_light`. The weapon goes to `socket_hand_l` at `attach_hand_l` and back to `socket_hand_r` with the usual grip alignment at `attach_grip`. Between them the grenade is in `socket_hand_r`, from `grenade_spawn` to `grenade_release`, as in `grenade_throw`; hide the one at `socket_grenade_r` from `grenade_spawn`. The smoke grenade uses the same clips; the hand goes to the same place on the right. If the clip is broken off before `grenade_release`, no grenade is thrown.
  - **Tools lying down.** All start and end in the first pose of `prone_idle_light` with empty hands (called *empty* here), or in the first pose of the clip named. Whole body, origin fixed, and all in `files.animationsLater`.

    | Clip | From, to | Length | Markers |
    |---|---|---|---|
    | `stow_prone_medium` | `prone_idle`, empty | 2.1 s | `attach_stow` 1.233 |
    | `draw_prone_medium` | empty, `prone_idle` | 2.1 s | `attach_hand` 0.867 |
    | `draw_prone_breach`, `draw_prone_bomb` | empty, `ready_prone_charge` | 2.33 s | `attach_hand_l` 0.80, `attach_hand` 1.733 |
    | `stow_prone_breach`, `stow_prone_bomb` | `ready_prone_charge`, empty | 2.33 s | `attach_hand_l` 0.607, `attach_stow` 1.54 |
    | `draw_prone_repair` / `stow_prone_repair` | empty, `ready_prone_repair` / the way back | 2.33 s | as above |
    | `ready_prone_charge`, `ready_prone_repair`, `ready_prone_detonator`, `aim_prone_repair` | loops | 4 s | |
    | `stick_prone_charge_wall` | `ready_prone_charge`, empty | 2.2 s | `charge_stick` 0.733 |
    | `stick_prone_charge_ground` | `ready_prone_charge`, empty | 1.93 s | `charge_stick` 0.933 |
    | `use_prone_repair` | `aim_prone_repair`, a loop | 3 s | |
    | `press_prone_detonator` | `ready_prone_detonator`, the same | 1.8 s | `detonate` 0.733 |
    | `raise_prone_binoculars` / `lower_prone_binoculars` | empty, `look_prone_binoculars` / the way back | 1.17 s | `attach_hand` 0.40 / `attach_stow` 0.76 |
    | `look_prone_binoculars` | a loop, the head sweeping slowly | 6 s | |

    - The items are held, handed over, scaled and eased as in the standing clips of section 3 (`held`, `placed`, `handNode`).
    - `stick_prone_charge_wall` is for a wall 1.06 m ahead of the origin, and turns the pack 60 degrees in the plane of the wall. `placed` gives the pack's place; move the character so that it meets the wall.
    - Binoculars: `held` is the middle of the glasses in `socket_hand_r`, +Z along the view and +Y up. Made for glasses 12 cm long and 7 cm between the barrels.
    - Between `ready_prone_repair` and `aim_prone_repair`, and from *empty* to `ready_prone_detonator`, fade in 0.2 s. A rocket launcher in the hands has no clip for going on the back lying down.
  - Markers: `hand_l_down` (the left hand meets the ground), `prone_down` (the chest is down), `foot_l_down`, `elbow_r_down`, `elbow_l_down`.
- **Stairs** (`stairs_up`, `stairs_down`) are in place, one tread per step, and carry `stairs` (`rise`, `going` in metres, `stepsPerCycle`, `entryDistance`) and `referenceSpeed` (horizontal m/s). They match the stair standard in section 8. The game moves the entity along the pitch line through the middles of the treads (height = rise × (distance / going + 0.5) from the foot of the flight, going up) at `referenceSpeed`. To line the feet up with the treads, start the loop with the entity `entryDistance` before the first riser (up) or the first nosing (down); the left foot lands on the first tread at time 0. From a walk, hand over at phase 0.8 of both cycles (right foot planted, left foot high in its swing): start the stair loop at 0.8 × its duration, with the entity `entryDistance` + 0.2 × `stepsPerCycle` × `going` before the first riser or nosing, and the walk at 0.8 of its own cycle. Leave the flight the same way, at phase 0.8 after the right foot lands on the top landing or the floor, and resume the walk at the same phase. Blend the root height between the floor and the pitch line over the crossfade, so the planted foot stays put. Off the standard, the game may add foot IK.
- **Vehicle clips** (`vehicle_enter_driver`, `vehicle_drive`, `vehicle_exit_driver`) carry `vehicle`: `class` (the vehicle class they fit, for example `light_4x4`), `seat`, `start` and `end` (where the character's root stands: a vehicle `node` or a point `fwdUpLeft` in metres from the vehicle's origin, with `headingDeg`, + to the vehicle's left), `door` (the vehicle's door bone) and `doorTrack`. They play in the vehicle's frame, so keep the character parented to the vehicle from the first frame of the enter clip to the last frame of the exit clip.
  - **Enter:** put the character at `start` in `idle`, facing the vehicle, and play the clip. At the end move it by `travel` and `turnDeg` (that is the seat's hip node, heading 0) and loop `vehicle_drive`, whose first frame is the enter clip's last.
  - **Drive:** the root is at the seat's hip node and the hands are at ten and two with the steering wheel straight. The game turns the wheel and adds the arms' IK to `hand_wheel_l` and `hand_wheel_r`.
  - **Exit:** starts in `vehicle_drive`'s first frame with the root at the seat, and ends in `idle`'s first pose beside the vehicle, facing away from it: move the character by `travel` and `turnDeg`, then release it from the vehicle.
  - **`doorTrack`:** `[seconds, degrees open]` pairs, linear between them. Turn the door joint by it (toward its open limit) at the clip's own time, so the hand stays on the handle. Do not simulate the door while a clip drives it.
  - **`holds`:** `hand`, `point` (a contact point name, below), `from` and `to` in seconds: while a hand holds something. `npm run blend-check` measures them on the exported clip; the game can add IK in these windows for a vehicle that differs a little.
  - **Markers:** `hand_l_door`, `hand_r_door` (hand meets the door), `door_open`, `door_latch` (sounds), `foot_l_step`, `seat_down`, `hands_wheel`. At `gear_stow` take the weapons on the back off the character (into the vehicle's rack, or hide them): there is no room for them against the seat. Give them back at `gear_unstow`.
  - A vehicle of the class keeps the contact points the clips were built on (door hinge, outer handle, inner pull, step, seat, wheel, pedals) within about 2 cm. They are in the body class file, `vehicles`.
- **Crouch** (`crouch_idle`, `crouch_walk`, `stand_to_crouch`, `crouch_to_stand`): in place; `crouch_walk` has `referenceSpeed`. The crouched character fits under the crouch clearance in section 8.
- **`files.ragdoll`** (optional, draft) names a JSON side file: `bodies` (bone, merged `bones`, `mass` in kg, `shape` box with `center`/`halfExtents` or capsule along the bone's +Y with `center`/`radius`/`halfHeight`, all in the bone's local frame) and `joints` (`child`, `parent`, `type` ball | hinge, `limitsDeg` x/y/z as the child bone's local Euler ranges with `eulerOrder`). It is generated from the rest pose: shapes fitted to the skinned meshes, masses from Dempster/Winter on the body mass without gear, limits from the rig. Use it as a starting point for the game's physics engine and verify there; the workbench only draws it.
- **Hit regions** are presentation labels. The game maps its own hit detection onto them.
- `meshNodes`, `defaultHidden` and `removable` are optional. When present, every node they name must exist in every LOD (the validator checks this).

## 7. Performance budgets (browser)

The validator reports a budget miss as a **warning**. It fails only with `--strict`.

| Item | LOD0 | LOD1 |
|---|---|---|
| Triangles (character + worn gear) | ≤ 40,000 | ≤ 12,000 |
| Materials | ≤ 3 | ≤ 3 (target 2) |
| Joints in skin | ≤ 80 | same skeleton |
| Influences per vertex | 4 (no `JOINTS_1`) | 4 |
| Morph targets | 0 | 0 |
| Texture size | ≤ 2048 (ORM at half size) | ≤ 1024 (shipped: 512, ORM 256, no normal map) |
| First download: character package plus `files.animations` of its animation package | ≤ 8 MB total, without the later clip file (all clips counted before contract 0.38; 6 MB before contract 0.8, 6.5 MB before 0.16, 7 MB until 29 December 2026; raised for the traversal, crouch, downed, prone, launcher, pistol and class tool clips). A further character of the same body class adds only its own package. | — |
| Clip files | ≤ 200 KB per clip, on average | — |
| Later clip file, `files.animationsLater` | ≤ 2 MB (a proposal of 30 December 2026: about four times its size then) | — |

| Item | Weapon (`files.model`) | Close-up level (`files.closeUp`) |
|---|---|---|
| Triangles | ≤ 8,000 | ≤ 16,000 |
| Materials | ≤ 2 | ≤ 2 |
| Texture size | ≤ 1024 | ≤ 2048 |
| Package, both levels | ≤ 6 MB | |

Texture maps per material: base colour (sRGB; alpha for the skin set's cards), tangent-space normal, and one packed **ORM** texture (R occlusion, G roughness, B metalness) used by both `occlusionTexture` and `metallicRoughnessTexture`. Occlusion and roughness are low-frequency, so ORM ships at half the base colour size. LOD1 has no normal map: it shows below about a quarter of the screen height, where the baked AO in ORM carries the shape.

Runtime compression:

- Geometry: `EXT_meshopt_compression`.
- Textures: `KTX2` / Basis when `toktx` is installed, otherwise WebP (`EXT_texture_webp`).
- Animation: resampled keyframes; a clip has no channel for a property that stays at the node's rest value throughout that clip, so a player must use the rest value for a property the clip does not animate (three.js does, alone and in crossfades), and rotation keys are normalized int16 (`KHR_mesh_quantization`, required; three.js `GLTFLoader` reads them). `scripts/optimize.ts --anim-quantize`.

## 8. Traversal standards

Clips are authored against these dimensions, and the game's levels should use them so the motion lines up without correction. The workbench testbed ([traversal-testbed.md](traversal-testbed.md)) builds them.

| Feature | Standard | Clips |
|---|---|---|
| Stair step | rise 0.175 m, going (tread depth) 0.28 m; 2 × rise + going = 0.63 m, a common building-code comfort rule. Stairs at least 1.0 m wide, with flat landings. Steps from rise 0.15–0.19 m and going 0.26–0.32 m play acceptably with foot IK in the game | `stairs_up`, `stairs_down` |
| Low obstacle | 0.50 m high, 0.25 m deep | `vault_low` (walking, 1.4 m/s, step-on over two strides), `vault_low_run` (running, 3.5 m/s, hurdle step) |
| Medium obstacle | 1.00 m high, 0.30 m deep | `vault_medium` (speed vault, left hand planted on the top) |
| Window | sill 1.00 m, opening 1.20 m wide and 1.25 m high, 1.07 m between the sides of its frame; wall 0.30 m deep | `vault_window` (from standing or walking), `vault_window_run` (running, 3.5 m/s), `break_window` first if it is whole |
| Crouch clearance | 1.35 m: the crouched character's highest point (helmet) stays below 1.30 m | crouch set |

Traversal clips keep the approach speed: the body's average forward speed over the clip equals the `approachSpeed` in its `traversal` record, so the entity moves at a constant speed through it.

| Item | Vehicle LOD0 | LOD1 | LOD2 |
|---|---|---|---|
| Triangles | ≤ 100,000 | ≤ 35,000 | ≤ 8,000 |
| Materials (draw calls) | ≤ 4 | ≤ 4 | ≤ 4 |
| Joints in skin | ≤ 128 | same rig | same rig |
| Texture size | ≤ 2048 | ≤ 1024 | ≤ 512 |
| Package, one paint scheme | ≤ 8 MB | | |

| Item | Wreck LOD0 | LOD1 | LOD2 |
|---|---|---|---|
| Triangles, loose parts included | ≤ 45,000 | ≤ 15,000 | ≤ 4,000 |
| Materials (draw calls) | 1 | 1 | 1 |
| Texture size | ≤ 1024 | ≤ 1024 | ≤ 512 |
| Package | ≤ 3 MB | | |

## 9. Changing this contract

- Bump the contract version.
- Note the change in the package versions it affects.
- Re-run `npm run validate` and the workbench checks.

## 10. Vehicles (draft)

A vehicle is **one skinned mesh** in which every part is weighted 100 % to one bone, so it draws in one call per material however many parts move. `files.lods` lists the LODs; all share the rig. The package ships geometry, rig data and starting values. **The game owns the physics**, seat occupancy, damage and every outcome.

**Frames.** Bones rest with the asset-root axes (+X left, +Y up, +Z forward), so a rotation about +X rolls a wheel forward, +Y steers left and +Z leans to the right. Exceptions: shafts, rods, springs and other bones with a long axis carry it on their local **+Y**.

**Hierarchy.** `root` (ground, wheelbase centre; the game moves this with its chassis body) → `body` (free for extra presentation lean; stays at rest when physics tilts the root) → everything else. Wheels are `wheel_<c>` under `upright_<c>`, with corners `fl`, `fr`, `rl`, `rr`.

The manifest's `vehicle` record:

| Field | Meaning |
|---|---|
| `wheels[]` | `wheel`, `upright`, `armLower`, `armUpper` bones; `side` (+1 left, −1 right), `steer`, `drive`, `handbrake`; `centre` [x, y, z] at rest, `radius`, `width`. Optional, all four together: `tyre` and `flat`, the bones of the round and of the airless rubber, and `flatRadius` and `rimRadius` |
| `suspension` | `bump` and `droop` (m of wheel travel up and down from rest), `steerMaxDeg`, `kinematics`, `steering` (rack bone, steer arm length, steering wheel bone and ratio) |
| `suspension.kinematics` | Columns sampled over `travel` for the left wheel: `lateral` (hub shift, outboard +), `camberDeg` (top inboard +), `lowerDeg`, `upperDeg` (arm angles, outboard end up +) |
| `links[]` | `bone` always points at `target`; with `stretch`, it also scales along +Y to reach it (coils, plunging shafts) |
| `propshafts[]` | Turn about +Y at `ratio` × the axle's mean wheel spin |
| `joints[]` | Parts the game opens or turns: `axis` (bone-local), limits in degrees around the closed pose 0, `kind` (door, hood, turret, wiper, steering) |
| `secondary[]` | Parts that sway: a damped oscillator per entry (see below) |
| `seats[]` | `node` (hip point), `door` and `entry` (standing point on the ground beside the door) |
| `tuning` | Starting values: mass, centre of mass height, ride frequency, damping ratios, tyre stiffness, drive and brake |

**Materials.** Four, so one vehicle is four draw calls: `M_<name>_ext` (body, wheels, underbody), `M_<name>_int` (cab), `M_<name>_glass` (dark outer face) and `M_<name>_glass_in` (clear inner face). Both glass materials are one-sided and alpha blended: windows look dark from outside and clear from the seats. The two opaque ones have base colour and ORM at every LOD, and a normal map at LOD0 only.

**Clear panes.** A vehicle with `glassAlpha` in its spec has a clear outer face at every LOD, so the people in it are seen; its far level keeps a plain cab behind the panes. The patrol truck's side windows are wound down: nothing stops a shot there but the edge of the pane.

**Roof machine gun.** The patrol truck carries one on its turret, with the names of the tank's: `turret` (all round) > `mg_yaw` (10° each way) > `mg_pitch` (+ is down, 25° up, 10° down). The limits are in `joints[]`. A game that aims with the turret alone can leave `mg_yaw` at 0. Shots leave at `socket_mg_muzzle`, +Z forward; `hand_mg_l` and `hand_mg_r` are the grips and move with the gun; `seat_gunner` turns with the turret. His eyes are about 2.32 m up and 0.36 m behind the origin, on the line of the sights. The gun is part of the truck's mesh; to hide it, set the scale of `mg_yaw` to 0.0001 (the fixed arm stays). The wreck carries it burnt, without its belt.

**Tyres.** Both rubbers of a wheel are in every LOD, under its wheel bone, so they turn with it. The one at zero size draws nothing, so a car with flat tyres may have 5,000, 1,200 and 1,000 triangles more per LOD. The package starts with `tyre` at scale 1 and `flat` at 0.0001. Without air, swap the two scales and let that corner stand on `flatRadius`; with the rubber shot off, set both to 0.0001 and use `rimRadius`. Which hit does what, and how it drives, is the game's decision; the workbench uses 70 % and 45 % of the grip. The spare wheel has no flat.

**LODs.** Pick by `screenHeightMin` as for characters (section 6). The vehicle thresholds are 0.30 and 0.09. All LODs keep every bone, so pose them with the same code. LOD2 drops small fittings and most of the cab.

**Paint schemes.** `files.paintSchemes` lists the looks one model ships with:

```jsonc
"paintSchemes": [
  { "name": "desert", "default": true },           // the textures inside the GLBs
  { "name": "woodland", "baseColor": { "M_patrol_generic_ext": "patrol_generic_woodland_ext.ktx2",
                                       "M_patrol_generic_int": "patrol_generic_woodland_int.ktx2" } }
]
```

To repaint, load the named KTX2 files and replace `map` on the materials with those names, on every LOD (same UVs). Set the new texture to sRGB and `flipY = false`, and copy wrap modes from the texture it replaces. ORM and normal maps are shared by all schemes. Only download a scheme you show. The validator checks that the files exist and the material names are in the GLBs.

**Posing a corner.** From the game's wheel travel *t* (suspension compression relative to rest, clamped to −droop … bump) and steer angle: move the upright by (side × lateral(t), t, 0) and turn it by side × camber(t) about +Z, then by the steer angle about its own +Y; turn both arms about +Z by side × their angle; roll the wheel about +X. Then resolve `links`. `workbench/src/vehicle/rig.ts` is a complete reference player with no physics in it.

**Landings.** A plain spring and damper throws a heavy vehicle back into the air after a jump, because the bump stops and tyres return the energy they took. In the game's physics, let both push back with only a small part of their force on the way out (the workbench uses 12 to 15 %), and let the damper resist a fast rebound more than a slow one. `workbench/src/vehicle/sim.ts` shows it; the workbench truck is still about 1 s after a 0.8 m drop.

**Secondary motion.** Each entry follows θ″ = −(2π·hz)²·θ − 2·damping·(2π·hz)·θ′ ± a / leverM in pitch and roll, where *a* is the part's acceleration minus gravity in vehicle axes: − for `mount` and `whip` (they lag behind the body), + for `hang` (they swing below the pivot). `weights` spreads the angle over a chain of bones; entries that share bones add up. Clamp at `maxDeg`; sideways at `maxRollDeg` when an entry has it. For a part on a turret, take *a* in the turret's axes, with the turret's own turning included. It is presentation only and can be skipped for far vehicles.

**Interaction nodes.** `seat_<name>`, `entry_<door>`, `handle_<door>` (moves with the door), `grab_<door>`, `step_<door>`, `hand_wheel_l/r` (turn with the steering wheel), `foot_throttle`, `foot_brake`, `light_head_l/r`, `socket_turret_weapon`. They are the contact targets for the enter, seated and exit clips. `seat_gunner` is a child of the turret and turns with it. Seat, wheel and pedal positions are confirmed with a seated character (`seat_check.py`). **Draft:** the entry, handle, step and grab points until the enter and exit clips exist.

**Helicopters.** `vehicleClass` is `attack_helicopter`. The origin is on the ground below the main rotor mast. There is no `suspension`; instead:

| Field | Meaning |
|---|---|
| `rotors[]` | `bone` spins about `axis` (bone-local) at up to `rpm`; `radius` in metres. `blades` are the bones of the still blades and `blur` the bone of the blurred disc. The main rotor also has `tilt` (bone to lean the disc, at most `tiltDeg`), `droopDeg` (blade tips down at rest) and `coneDeg` (tips up under load) |
| `joints[]` | Extra kinds: `turret` and `gun` (nose gun: turn, then pitch, + is down), `sensor`, `gear` (landing leg, + lets the body sink) and `caster` (free tail wheel) |
| `wheels[]` | `wheel`, its leg `arm` and, on the tail, `caster` |
| `collision[]` | Boxes: `bone` to attach to, `centre` in root space and `size`, [x, y, z] in metres. `pitchDeg`, if present, turns the box about +X through its centre (− raises the front), as on a ramp that is shut. The rotor disc has none. `glass: true` marks a window area: bullets may pass, larger things meet the closed body |
| `gear` | `bump` and `droop`: metres of wheel travel up and down from rest, the same range as the `gear` joints |
| `seats[]` | Also `eye` (the crew member's eye point), `controls` (true on the one seat that flies; list order means nothing) and `pose`: the checked sitting pose in degrees, + leaning forward, with a node for each hand and foot. `fingers` and `thumb` are directions in root axes; a foot node is the heel |

**Helicopter materials.** `M_<name>_body` (everything opaque, one-sided, all parts closed), `M_<name>_glass`, `M_<name>_glass_in` and `M_<name>_blur` (the only two-sided one). A helicopter has no `_ext` and `_int`: these four names count.

**Helicopter LODs.** Four levels with switch heights 0.30, 0.09 and 0.03. LOD0 and LOD1 have all four materials. LOD2 drops `_glass_in`; LOD3 also drops `_glass` and draws its windows with `_body`. Their windows are opaque, so do not show these levels with a camera inside. LOD3 has no tail fan blades or disc. Every level keeps every bone.

**Still or spinning rotor.** Both looks are in the mesh and the game shows one: scale the `blur` bone to 0.0001 when slow, or the `blades` bones when fast (about half speed). Hub, grips and links are on the rotor bone and always show. If neither is scaled, blades and disc both show. The disc is the material `M_<name>_blur`; its texture holds the transparency, so fade the material's `opacity` from 0 to 1 and turn depth writing off.

**Helicopter nodes.** `seat_<name>`, `entry_*`, `handle_*`, `step_*`, `socket_muzzle`, `socket_rocket_<l|r><1|2>` (move with their pod), `socket_smoke_*`, `socket_flare_<l|r>` (fires outwards), `socket_sight` (in front of the sensor's lenses, turns with it), `eye_<name>`, `hand_stick_<name>`, `hand_left_<name>`, `foot_<name>_<l|r>` and `light_*`. `workbench/src/vehicle/fly.ts` is a reference player.

**Transport helicopters.** `vehicleClass` is `transport_helicopter`. As above, with these differences:

- **Rotors:** two large ones, front and rear, in `rotors[]`, both with `tilt`. They turn opposite ways (`axis` +Y and −Y). Turn both by the same angle at the same time and lean them alike, since their circles overlap.
- **`slides[]`:** parts that slide. `axis` is bone-local, `min` and `max` are metres from rest. The side doors are shut at 0.
- **Ramp:** the joint of kind `ramp` is shut at 0 and on the ground at `minDeg`. `levelDeg` holds it level with the floor.
- **Materials:** `M_<name>_ext` and `M_<name>_int` in place of `_body`, since players stand inside, with the two glasses and `_blur`: five in all.
- **Far levels:** LOD2 and LOD3 keep walls, floor and ceiling of the hold, so nobody looks through the open doors into nothing.
- **Nodes:** `stand_<n>` (feet of someone standing in the hold), `stand_rope_<l|r><1|2>` (at a side door's sill), `socket_rope_<l|r><1|2>` (where the rope hangs from), `light_side_red_<l|r>`, `light_side_green_<l|r>`, `light_ramp_red`, `light_ramp_green`, `socket_ramp_edge`, `socket_muzzle_<l|r>`.

**Tanks.** `vehicleClass` is `tank`. The origin is on the ground halfway between the first and last road wheel. There is no `wheels` list; instead:

| Field | Meaning |
|---|---|
| `tracks[]` | One per side (`side` +1 left, −1 right). `roll` names the shape key, `pitch` is the length of one link in metres, `links` their number. `sprocket` with its `teeth`, `idler` with `idlerRadius`, and `wheels[]` from front to rear: `wheel`, its swing `arm`, the `track` bone below it, `centre` and `radius` |
| `suspension` | `bump` and `droop` (m of wheel travel up and down from rest), `armLength` (how far the arm's pivot is ahead of the wheel) and `armRise` (how far above it) |
| `gun` | `bone` to slide back along −Z when firing, at most `recoil` metres; `muzzle` |
| `joints[]` | `continuous: true` marks a joint without limits. On the `gun` joint, `overHull` gives a smaller `maxDeg` (down) while the turret points between `fromDeg` and `toDeg`, counted from the front |
| `joints[]` of kind `radar` | Turns all the time at `rpm` about `axis`, until it is shot off |
| `breakable[]` | Parts that can be shot off: `bone`, `massKg` and `box`, in the same form as a wreck's `loose[]`. Everything below the bone goes with it; the torn foot stays on the vehicle. Hit points and effects are the game's decision |
| `seats[]` | `hidden: true`: the crew member is inside and is not drawn |

**Rolling the tracks.** Let *d* be the distance one track has run. Set the shape key to the fraction of *d* / `pitch` (0 to 1, then over again), turn the sprocket about +X by *d* / `pitch` × 360° / `teeth`, each road wheel by *d* / `radius` and the idler by *d* / `idlerRadius`. In a turn at yaw rate *w*, a track at sideways distance *x* (+ left) runs at *v* − *w·x*.

**Tank materials and levels.** One material, `M_<name>_body`, one-sided. Four levels, up to 100,000, 35,000, 8,000 and 1,500 triangles, switch heights 0.30, 0.09 and 0.03. LOD0 and LOD1 have two skinned meshes on the same skeleton: the body, and `<name>_tracks`, the only one with the shape keys. LOD2 and LOD3 are one mesh with a plain belt that follows the road wheels but has no shape keys, so skip the rolling there. Every level keeps every bone.

**Road wheels.** For wheel travel *t*, turn the arm about +X by asin(`armRise` / *r*) − asin((`armRise` − *t*) / *r*), with *r* = √(`armLength`² + `armRise`²), take the same angle off the wheel's roll, and move the `track` bone up by *t*. The links between two wheels follow both. `workbench/src/vehicle/tank.ts` is a reference player.

**Boats (draft).** `vehicleClass` is `amphibious_transport` (drives and floats) or `attack_boat` (floats only). Bones, materials, wheels, seats, guns and secondary motion follow the rules above. The `boat` record adds:

| Field | Meaning |
|---|---|
| `boat.waterline` | Height of the still water above the root, in metres, with crew and load. A vehicle that also drives has its root on the ground between the axles, so this is above 0 (1.12 for the transport). A boat that only floats has its root on the waterline: 0 |
| `boat.jets[]` | One water jet each. `nozzle` turns about +Y to steer, up to `yawDeg` each way: + sends the water to the right, which swings the stern left and the bow right. `bucket` is the scoop for going astern: 0 is up and clear, −`bucketDeg` about +X covers the outlet. `outlet` is where the water leaves, for spray and wake |
| `boat.dry[]` | Open rooms with their floor below the waterline: a side outline `profile` of [z, y] points, `half` wide to each side. The water's surface would show in there, so draw this shape after the vehicle and before the water, writing depth only |
| `joints[]` | Extra kinds: `jet`, `bucket`, `steer` (a wheel's upright) and `ramp` (0 shut, `levelDeg` level with the floor, `maxDeg` on the ground) |
| `slides[]` of kind `wheel` | A wheel's carriage (`carrier` in `wheels[]`, above the upright) that moves straight up and down: `min` is full droop, `max` is pulled up for the water |
| `suspension.type` `strut` | No arms and no kinematics table: move the `carrier` bone by the wheel's travel. `bump` and `droop` on land, `retract` in the water. Steer only while the wheels are down |
| `wheels[].steerSign` | +1 front, −1 rear: the rear wheels steer the other way |
| `seats[]` | `faces`: `left` or `right` for a passenger who sits sideways |

The game owns floating, waves and speed. The numbers in `tuning` (`waterTopSpeed`, `waterTurnDegPerS`) are starting values.

**Attack boat.** `turret` carries `gun`, which carries one bone for each barrel. `guns[]` lists them: `bone`, `muzzle` (socket) and `recoil` in metres along −Z of the barrel's bone; the two may fire together or in turn. How far the guns may point down depends on where the turret points. The `gun` joint's `lowest` lists it as [turret degrees from straight ahead, degrees down], the same for both sides; go in a straight line between the points, and keep the last value beyond them. `overHull` is a coarser form of the same limit; where `lowest` is present, use that. The roof gun's ring is `mg_ring`, because `turret` is the main one; its `mg_yaw` and `mg_pitch` are as on the patrol truck.

Nodes: `socket_jet_<l|r>`, `light_nav_<l|r>` (red left, green right), `light_search` (attack boat: `light_search_<l|r>`), `stand_*` (feet of someone standing in the open well), `entry_ramp`, `entry_side_<l|r>`.

**Preview packages.** A version such as `0.1.0-preview.1` is an unfinished model for early game work: one level, flat colours from `COLOR_0` in place of textures, and no wreck. Bone, node and seat names are meant to stay; shape, materials and places can still change.

**Wrecks.** A burnt-out vehicle is a separate package (`vehicle.<name>_wreck`, type `vehicle`) with the intact vehicle's origin, scale, bone names and bone places, so the game can hide one and show the other in the same frame. Its `vehicle` record holds only `body`, `wheelbase`, `track` and `bounds`, or for a helicopter or tank `body`, `bounds` and its own `collision` boxes in rest places; there are no seats, joints or suspension. It is static apart from its loose parts. The game adds fire, smoke and embers. The `wreck` record:

| Field | Meaning |
|---|---|
| `of` | ID of the intact vehicle |
| `settle.whole` | Resting pose with every part attached: `position` and `quaternion` to ease the root's picture to, relative to where the intact vehicle's root stands on flat ground. `noseDownDeg` and `leanRightDeg` say the same in words |
| `settle.partsGone` | Resting pose after all loose parts have left. Throw the loose wheels before or while easing into it, or they sink into the ground |
| `loose[]` | `bone` to move, `massKg`, and a `box` for physics: `centre` in metres from the bone's origin along the root axes, and `size` along the part's own axes, which are the root axes turned by `yawDeg` about +Y |
| `effects[]` | Places for fire and smoke: `name` and `at` [x, y, z] in root space, before settling |

A broken-off tail sits whole on the `tail_rotor` bone. A tank's `turret` takes its gun and hatches along when it is thrown; left alone, it lies across the hull. The snapped track is part of the hull's mesh and lies on flat ground. Rotor blades that sag to the ground were shaped for flat ground in the settled pose. Bones keep the intact pivots (a door turns about its hinge), so use `box.centre` as the centre of mass. Grow the culling sphere while parts fly.

## 11. Buildings

A building kit (type `building`, first package `building.village`) is one GLB with every block, near and far, the surfaces all its houses share, and a table from the game's block names to nodes. How to use it: [village-houses.md](village-houses.md).

- **Axes:** metres, +Y up, +Z out of the house. No node has a transform, so its geometry can be instanced directly. Positions are not quantized.
- **Nodes:** `<block>_whole` and `<block>_far`. Materials `solid` and `glass`, without textures.
- **Attributes, the same on every mesh:** `POSITION`, `NORMAL`, `TEXCOORD_0` (one unit is 3 m), `COLOR_0` (data, not a colour) and `_SURFACE` (a whole number stored in a byte). The manifest's `attributes` and `surfaceNumbers` explain them. Add 16 on parts that move and 32 on gables.
- **`blocks`:** per block `near`, `far`, `triangles` [near, far] and `bounds` of the near node. `farFromMetres` is the distance from the house's outer wall at which the far nodes take over.
- **`surfaces`:** in the order of the texture array's layers. `files.textures` holds `<surface>_albedo`, `_normal` and `_arh` for each.
- **`files.table`:** `blocks.<game name>[]` with `node`, `at`, `turn`, and optionally `when`, `looks` and `scaleY`. The file explains them itself.
- **`files.leaves`:** hinge and largest angles of the door leaves.
- **Budget:** 500 triangles per near block, 90 per far block, 2 materials, textures 1024 px, model 1 MB, package 12 MB. The textures are shared by every house on a map.
- **A window that breaks** (`files.windowBreak`, `window_break.json`): used for everything that goes through a window, such as `grapple_window`, a shot or a grenade.
  - **The window:** draw the block `broken` (`window_open`) in place of `whole` (`window`), same place and turn, near and far. Glass, bars, middle post and the frame's lower rail are gone. The sides and top of the frame stay, 1.07 m apart, because hands grip them. What is stuck in it reaches at most 7 cm down from the top, and 3 cm in along the upper sides. Draw its glass with the burst's clear glass, not with the dark glass of whole windows. The sill is clear.
  - **The burst:** `pieces[]`, each with the block to draw as `node`, `at`, `turn` (radians about z), `size` (scale), `speed` (m/s), `axis` and `spin` (radians a second), in the window block's space. A piece's place follows from the time alone: `at + speed · t` under `gravity`, until it lies flat on the floor. Send only which window broke, when and from which side.
  - **From which side:** the list is for a blow from outside. From the room, turn the z of `speed` round and let the pieces land on the ground outside.
  - **When:** at the clip's marker `window_break`, or when it is hit. The pieces are only seen: nothing collides with them. Take them away after about 6 s.
  - **Drawing:** two instanced meshes for all windows, `glass_bit` with a clear, two-sided glass and `wood_bit` with the houses' solid material. Budget: 300 triangles for one burst. Beyond `farFromMetres` leave it out.
  - Reference: [window-break.ts](../workbench/src/window-break.ts); look at it in `/houses.html?view=window` (slider "Windows break") and `/grapple.html?what=glass`.
- **Not in the package:** solid parts and the broken shapes of walls. The game makes both itself.

## 12. Fixed guns (type `emplacement`)

A gun bolted to a floor that a player can take over, or a sentry gun (`kind` `sentry`) that a player puts down and that fires by itself. Nothing is skinned: three still meshes under a tree of nodes, one material, so a game can draw all guns of a kind with one `InstancedMesh` per mesh.

- **Origin:** middle of the foot, on the floor. +Z is straight out, +X left, metres.
- **Nodes:** `foot` (a mesh; does not move) and `turn` > `tilt`, each with its own mesh. Set `turn.rotation.y = yaw` and `tilt.rotation.x = -pitch`. The tilt axis crosses the turn axis, so a gun's muzzle is always `long` metres from that point.
- **Marks:** `muzzle` (and `muzzle_l`, `muzzle_r` on a twin gun), `lamp` (the side's colour), `eye` (camera of the player at the gun), `gunner` (where he stands, on the floor, facing +Z), `grip_l`, `grip_r` (his hands). Positions at rest are in `nodeFrames`. A sentry gun has no `gunner` or grips; it has `hand` (where it is carried) and the leg hinges `leg_a`, `leg_b`, `leg_c`.
- **`joints`:** the range of `turn` and `tilt` in degrees, up positive. Nothing touches inside that range.
- **Destroyed:** `files.wreck` lists the same levels of the destroyed gun, with the same nodes and origin. Swap the meshes and keep yaw and pitch, or let the barrel sink. A destroyed sentry is tipped over: turn its root instead and leave `turn` and `tilt` at 0. Smoke and fire are the game's.
- **Budget:** 9,000 / 3,000 / 2,200 triangles for each state, one material, textures 2048 / 1024 / 512, package 10 MB with both states. The far level is limited by the texture seams; a map holds few of these guns.

## 13. Parachute (type `equipment`)

A canopy with its lines, a pack with harness fitted to each character, and the place for the gun during the jump. One material and one set of textures for all of it. Working example: `/parachute.html` in the workbench (`workbench/src/parachute.ts`).

- **Canopy:** `files.canopy` holds one mesh for each level, named in `canopy.lods`. Origin between the shoulders, where the risers are fixed. +Z is forward, +X left, metres. Lines, risers and handles are in the same mesh.
- **Shapes:** the mesh as it is is `open`. The other shapes are shape keys: `packed` (just out of the pack), `half`, `turn_l`, `turn_r` (one handle pulled), `flare` (both pulled, to brake before landing). `bow_l` and `bow_r` move only the handles, out round the shoulders: halfway down the hands do not go straight. Set `bow_l` to 4p(1 - p) with p the sum of `turn_l` and `flare`, `bow_r` the same for the right. Opening: `packed` from 1 to 0 while `half` goes up to 1, then `half` down to 0. The key values of `packed` and `half` together stay at or below 1. Every level has the same shapes.
- **Pack and harness:** `wearers.<character>.file` has two states, `harness_lod*` (packed) and `harness_empty_lod*` (from the moment the canopy comes out), in three levels. Each is skinned to a copy of the bones it needs, with the character's own names and places. Bind it to the character's bones of the same name, with the bone inverses from this file, and drop the copy.
- **Hanging the canopy:** put it at `wearers.<character>.canopy` in the bone named there. Take only the place from the bone and the direction from the player's heading, so the canopy does not sway with the man's breathing. Lean and swing are the game's.
- **Clips** (`animations.male_operator`, whole body, in place; the tilt of the body is in the clip, the game gives heading and place):
  - `skydive_idle` (flat on the air) and `skydive_dive` (head first), loops of 4 s in step: blend them by how steeply he dives. The body's middle is about 1 m over the origin.
  - `parachute_open`, once, 3 s, from `skydive_idle`. Markers: `pilot_out` (the canopy appears as `packed`, the pack becomes `harness_empty`), `lines_taut` (the jolt), `canopy_full`, `grab_handles`. It ends in `parachute_idle`'s first pose. From `canopy_full` the game may fade to steering.
  - `parachute_idle`, `parachute_turn_l`, `parachute_turn_r`, loops of 4 s in step. Steering at strength p: weight 1 - p on idle and p on the turn, with `turn_l` = p and `bow_l` = 4p(1 - p) on the canopy. The hands then stay on the handles. In all three the point the canopy hangs from is 1.62 m over the origin and does not move; swing the whole man with his canopy about it.
  - `parachute_flare`, 0.9 s, holds its last frame: start it about 1 s before touch-down.
  - `parachute_land`, once, 2 s, from the flare's last pose to `idle`'s first. Markers: `foot_l_down` (time 0), `foot_r_down`, `canopy_release` (let the canopy go: see "On the ground"), `harness_off` (take the pack away, show the stowed gear again; the gun may go to the hands).
  - Clip field `canopy`: `{ <shape>: [[seconds, value], ...] }`, the canopy's shapes over the clip, straight lines between the pairs. While `parachute_land` runs, `flare` stays 1.
- **On the ground:** `files.ground` is the canopy after he let it go, one mesh for each level in `ground.lods` (nodes `ground_lod*`), same material and colours. At `canopy_release` hide the canopy in the air and show this one: origin on the ground under the risers, +Z his heading, tilted with the slope. It carries its own fall: `ground.fall` lists `{ time, shape }` in seconds from the release; go in straight lines from one shape key to the next, and at the last entry (`shape: null`) all are 0 and it lies still, about 6 × 5 m behind him and 0.7 m high. Then it needs no more updates. How long it stays is the game's; it has no collision.
- **Gun across the chest:** `wearers.<character>.chest.places.<weapon>` is the place of the weapon's origin in the bone `chest.bone`. While the pack is worn, hide what is stowed in `harness.hidesSockets`: the pack and its straps take those places (both guns on the back, the smoke cans, the middle grenade and the lamp on the shoulder; a character may lack some of them). A launcher is hidden until he has landed.
- **Material:** `files.colours` has one picture for each side, `files.textures` the shared normal map (OpenGL, +Y up) and `orm` (G roughness, B metal; R is not used). Repeat the textures, draw both sides of the faces, and multiply the colour with the vertex colours: they hold the darkness in corners and folds. The GLB files carry no textures.
- **Levels:** `screenHeightMin` of the canopy counts the canopy with the man under it (8 m), that of the harness counts the man (1.85 m). The player's own canopy always stays at level 0: he looks straight up into it.
- **New outfit:** the harness lies on one character's clothes. When these change, add or refit that character (`fits` in `equipment.json`), export again and run `npm run equipment:check`: it says how far straps and pack get into what he carries.
- **Budget:** canopy 4,000 / 1,700 / 400 triangles, on the ground 1,800 / 600 / 150, pack with harness 3,000 / 700 / 250 in each state, one material, textures 1024. Everything one outfit needs, 2 MB: all shared files and its own harness (each about 0.2 MB). Load a harness only when its outfit is in the match.

## 14. Rope from the helicopter (type `equipment`, `kind` `rope`)

A rope, its fastening in the helicopter, the weighted end, a coil to kick out of the door, and a hook with a short sling for the man. One GLB, one material, one set of textures. Working example: `/rappel.html` in the workbench (`workbench/src/rappel.ts`).

- **Parts:** `parts.<part>` lists the levels, near to far, with the node of each. Below the last `screenHeightMin` of `hook`, `sling` and `clip`, leave them out. `screenHeightMin` counts a man of 1.85 m.
  - `rope` and `short`: a straight piece `rope.piece` or `rope.short` long, from its origin down -Y. Draw every piece of every rope as instances of these, so all ropes together take one draw call for each. Stretch the pieces a little along Y so that a whole number fills the length. Use `rope` where it hangs straight and `short` round the bends.
  - `top`: the snap link and the rope's eye. Origin in the helicopter's eye (`socket_rope_*`), turned the way the rope pulls. The rope itself begins at `rope.start` on Y.
  - `end`: the weighted end, origin where the rope stops.
  - `coil`: the whole rope rolled up, for the kick out of the door. The game moves it, and lays the rope out behind it.
  - `clip`: sits on the man's belt all the time, at `wearers.<character>.clip` in the bone named there. `sling.clipBow` is the place in it where the sling is fixed.
  - `hook`: origin in the middle of the hole, +Y up the rope. The sling is fixed at `sling.hookFoot` on Y.
  - `sling`: from the hook's foot, `sling.length` long. Shape key `loose` bends it when the hook is nearer than that.
- **Way of the rope, while he hangs on it:** eye, guide hand (left), hook, round the right hip, brake hand (right), then straight down. The middle of the rope in each hand is `ropeGrip.l` / `ropeGrip.r` of the clip, in the frame of `socket_hand_*`. The hook lies `sling.length - sling.hookFoot` from the belt clip, in the direction of (his front + 0.32 × towards the eye + `ropePull` × his left), front and left taken from the belt clip.
- **Clips** (`animations.male_operator`, whole body):
  - `rappel_hook`, once, 1.8 s, from standing at `stand_rope_*` with his face to the open door, the same for both sides. Markers: `hand_on_bar` (left hand on the bar), `hook_on` (the hook closes on the rope; until then it is in his right hand), `feet_off` (he leaves the floor). `rootPath.keys` is the way of his root: `[seconds, forward, left, up, turn]` in metres and degrees (+ to his left) from where he stood, straight lines between the rows. The game moves him along it. It ends in the first pose of `rappel_slide`.
  - `rappel_slide`, loop of 2 s. The game lowers him. The rope comes down `ropeAhead` metres ahead of his root.
  - `rappel_land`, once, 2.17 s. Start it so that the root reaches the ground at `foot_l_down`, slowing to about 1.6 m/s. Markers: `foot_l_down`, `foot_r_down`, `hands_off` (the hook comes off, the rope hangs free), `gun_in_hand` (the medium weapon goes from the back to the hand). It ends in `ready_medium`; the game may fade to a run or to crouching from `gun_in_hand`.
  - `rappel_stop`, once, 1.7 s, when the rope does not reach the ground: start it from `rappel_slide` with a 0.1 s fade so that he stands still at `stopped`. At `locked` the rope is fast in the hook: from then on it runs from the hook straight down, not round the hip, after two turns round itself just over the hook (radius 0.041 m, from 0.05 to 0.14 m over it), drawn with `short` pieces. It ends in the first pose of `rappel_hang`, a loop of 4 s.
  - `rappel_aim`, loop of 4 s in step with `rappel_hang`: hips and legs to shoot from. Play it as the legs under any upper-body weapon clip (section 6, "Weapon clips over locomotion legs"): draw, ready, aim, fire, reload and stow, for the long guns and the pistol. Fade from `rappel_hang` in 0.3 s while the draw starts. The rope then comes down `ropeAhead` ahead and `ropeLeft` to the left of his root, clear of arms and gun. To aim to the side turn his root about the rope, not about himself; up and down goes over the spine as on the ground. Not for the rocket launcher: its tube would hit the rope.
  - `rappel_let_go`, once, 1.7 s, from `rappel_hang`, into the first pose of `skydive_idle` (section 13). Markers: `hook_off`, `hands_off` (he falls from here). `rootPath` pushes him back 1 m from the rope; the fall comes on top.
  - `rappel_shot`, once, 0.9 s, holds its last frame: hit while he slides or hangs (fade 0.1 s). At `hands_off` he is off the rope and falls; from there the game may hand over to its ragdoll at any time.
- **Sway:** the rope below the brake hand, and a free rope, are the game's to swing. The pieces follow any curve.
- **New outfit:** `npm run rope:export` measures the front of the belt on every character. Run it again when an outfit changes.
- **Budget:** rope pieces 24 / 12 / 6 triangles, top 1,300 / 250, end 900 / 100, coil 6,500 / 1,500 / 250, hook 500 / 100, sling 600 / 120, clip 600 / 150, one material, textures 512, package 1 MB.

## 15. Grappling hook (type `equipment`, `kind` `grapple`)

A small launcher every soldier carries, the folding hook it shoots, and its thin rope of 12 m. One GLB, one material, one set of textures. He climbs up a wall on it, runs along the wall, shoots his pistol from it, and goes in by a window or over the roof. Working example: `/grapple.html` in the workbench (`workbench/src/grapple.ts`); `?what=try` is steered by hand.

- **Parts:** `parts.<part>` lists the levels as in section 14.
  - `launcher`: origin and axes as a pistol's, so it takes the same place in the hand (`socket_hand_r`) and the same aim clip, `aim_light`. When it is not in his hand it sits on his right thigh under the pistol: `wearers.<character>.launcher` is its place in the bone named there. Every soldier has it, whatever else he carries.
  - `hook`: origin in the ring at its tail, +Z the way it flies. Shape key `open`: 0 folded, 1 sprung open. Before the shot its origin is at `hookLoaded` in the launcher; the rope comes out at `ropeOut`.
  - `rope` and `short`: straight pieces, drawn as instances as in section 14.
  - The clamp that holds him is the rappelling rope's belt clip, sling and hook (section 14), on this rope at the height the sling allows, between his lower hand and his belt: lay the rope to his lower hand, from there to the clamp, and let it hang straight down below. It follows him up and holds when he stops, so both hands may let go.
- **Where it can hold:** the game decides. A window: the hook goes in over the sill, about 0.35 m from the middle, and catches on the inside of the wall. A roof: it catches in the tiles about 1.5 m up from the edge. The rope then bends over the edge and hangs `ropeAhead` from his root, the wall's face `wallAhead` from it.
- **Clips** (`animations.male_operator`). `ropeGrip` and `rootPath` as in section 14.
  - `draw_grapple`, `stow_grapple`, once, 1 s, upper body over any legs: launcher from the thigh to `aim_light`, and back. Markers `attach_hand`, `attach_stow`. Aim with `aim_light`, bent up at the spine; carry it in `ready_light`.
  - `grapple_start`, once, 1.4 s, from `ready_light` in front of the wall: launcher away, clamp on, first foot on the wall. Markers `launcher_stow`, `clamp_on`, `feet_off`. Into the first pose of `grapple_climb`.
  - `grapple_climb`, loop of 0.8 s: hand over hand, feet on the wall. The game lifts his root `climbSpeed` m/s. Play it backwards to go down.
  - `grapple_hang`, loop of 4 s: hangs still. Fade 0.2 s from any moment of the climb.
  - `grapple_side_l`, `grapple_side_r`, loops of 0.87 s: runs along the wall, `sideSpeed` m/s to his left (- to his right). Set the playing speed from his real speed.
  - `grapple_aim_r`, `_ahead`, `_half_l`, `_l`, `_up`, `_down`, loops of 4 s in step: hangs by the clamp and one hand and points the pistol `aimDirection` degrees (to his left, up). Mix the two neighbours in `aimDirection` for the directions between: right, ahead, half left, left. Right mixed with left puts the pistol on the rope. Between ahead and half left his arm changes to the other side of the rope and touches it at about 10 to 35 degrees: when the aim rests there, fade in 0.2 s to the nearer of the two. The barrel is then up to 23 degrees off the aim, which only shows on the body. From far away the touch does not show and the plain mix will do. `grapple_pistol_draw` and `grapple_pistol_stow`, once, 1 s, between `grapple_hang` and `grapple_aim_r`; `grapple_pistol_reload`, once, 2.2 s, from and to `grapple_aim_r`. Markers as for the other pistol clips.
  - `grapple_window`, once, 2.1 s: up on both hands, a grip on the sides of the frame, both boots into the middle of the window, in behind them, down into `crouch_idle` inside. Made for the village's window with its pane out: 1.05 m wide and 1.13 m high inside the frame. Start it when his root is `sillAbove` under the top of the sill and the window's middle is `windowLeft` to his left. Markers `hand_on_sill`, `window_break`, `feet_down`. If the window is whole, change it to `window_open` at `window_break`, when his boot meets the pane, and start the burst (section 11). If it is open already, that marker means nothing.
  - `grapple_roof`, once: over the roof's edge into `crouch_idle` on the slope (34° is what it is made for). Start it when his root is `edgeAbove` under the edge; the edge is `edgeAhead` from his root. Markers `hand_on_edge`, `foot_on_roof`, `feet_down`.
  - Hit while he hangs: fade 0.1 s to `rappel_shot`.
- **Swing:** he hangs under the edge the rope bends over, and swings about that point like a weight on a string. Tilt his root with the rope, about the line through the wall, so that his hands stay on it. Gravity pulls him back under the edge; running pushes him along the wall, which stops by itself at about 20°. The working example does it in five lines. Any window he can reach this way he can go in by, also when the hook holds on the roof or in another window: bring him in 0.35 s to the start of the window clip, upright, and play it.
- **New outfit:** `npm run grapple:export` measures the thigh of every character. Run it again when an outfit changes.
- **Budget:** launcher 2,400 / 350 / 150 triangles, hook 560 / 100 / 70, rope pieces 16 / 10 / 6, one material, textures 512, package 0.5 MB.

## 16. In the water

Swimming and diving for every character on the shared skeleton. Animations only, all in the second clip file. In every clip both hands are empty: put the gun and tools away before `swim_enter`.

- **Depth:** `surface` is the height of the water's surface over the root in metres, `1.35` in all clips at the surface. He starts to swim where the water is 1.35 m deep, so the root needs no jump: until then it follows the bottom, from then on it stays 1.35 m under the surface. Waves may lift and lower it.
- **Loops:** `referenceSpeed` is the speed the stroke is made for; play faster or slower with the real speed, from 0.7 to 1.3 times.
  - `swim_idle`, 4.8 s: treads water, head and shoulders up, looks round.
  - `swim_slow`, 2.0 s, 0.6 m/s: breaststroke, head above the water.
  - `swim_fast`, 1.6 s, 1.2 m/s: front crawl. He breathes to his right once in every turn of the arms.
  - `dive_idle`, 4.8 s: hangs level under water. `dive_swim`, 2.4 s, 0.8 m/s: one long pull, one kick, a glide.
  - There are no clips for backwards and sideways. Turn the man the way he swims and leave the camera where it is; within 0.4 s for a full turn round.
- **From one loop to another:** fade 0.35 s, at any time in the stroke. From `swim_slow` or `swim_idle` start `swim_fast` at 0. From `swim_fast` start `swim_slow` at 1.1 s, where the arms go forward.
- **Up and down under water:** turn the whole man about `pivot` (`[0, 1, 0]` from the root, his middle), nose down or up, up to 80 degrees. The root itself is 1 m under his middle, also when he is near the bottom: test the ground against his body, not against the root.
- **Clips that move him:** `rootPath.keys` is the way of his root as in section 14: `[seconds, forward, left, up, turn]`. The game moves him along it.
  - `swim_enter`, 1.3 s, 0.55 m ahead: from wading into the first pose of `swim_slow`. Marker `feet_off`.
  - `swim_exit`, 1.9 s, 0.6 m ahead: from the first pose of `swim_slow` on to his feet. Markers `foot_l_down`, `foot_r_down`. The bottom must be 1.35 m under the surface there. It ends in a step; fade to walking or standing in 0.25 s.
  - `dive_down`, 1.9 s, 1.5 m ahead and 1.3 m down: from `swim_slow` head first into `dive_swim`. Markers `head_under`, `feet_under`. Needs 2.3 m of water. From `swim_idle` or `swim_fast` fade 0.25 s.
  - `dive_up`, 2.0 s, 0.8 m ahead and 1.2 m up: from `dive_swim` through the surface, a breath, into `swim_idle`. Its `surface` is 2.55, counted from where the root starts: start it when his root is 2.55 m under the surface. Marker `head_out`.
  - `swim_climb`, 3.5 s: from `swim_idle` up over an edge on to his feet. `edge.height` is how high the edge is over the surface (0.5 m), `edge.ahead` how far ahead of his root its wall is (0.45 m). Put him there, with his face to the wall, then start. For another height (0.3 to 0.7 m) add the difference to the way up between 0 and `hands_down`. Markers `hands_down`, `knee_r_down`, `foot_r_down`, `foot_l_down`. Needs a level place 0.9 m deep behind the edge.
- **`swim_shot`**, 3.2 s, holds its last frame: hit at the surface; he goes limp and floats face down. Fade 0.1 s from any clip at the surface. No blood. Under water use the ragdoll with the water's lift, or let `dive_idle` stop.
- **Guns on the back:** they stay clear of arms, legs and head as well as in running or better (`npm run stow:check -- <clips>`).
- **Not ours:** splashes, rings, bubbles and wet cloth are effects. Good moments for a splash: the hand goes in at 0.0 s (right) and 0.8 s (left) of `swim_fast`, the kick at 1.5 s of `swim_slow`.

## 17. Ship (type `ship`)

A ship that lies still. Units and axes as everywhere: `+Z` is the bow, `+X` the ship's left. The origin is in the middle of the ship on still water. For looks the game may rock it; then the walking surface and everyone on board must rock with it.

- **Files:** `files.lods`, near to far, each with `fromMetres` (0, 180 and 600 m from the origin). `files.walk` is the surface for movement: ramps in place of steps, closed windows, no lift. Use the near level for bullets.
- **Materials:** two for the whole ship and one for the team's line, shared by all levels; the textures are files of their own in `files.textures`, so they load once. `ship`: `plates_colour` times the vertex colour, `plates_normal`, roughness from the green channel of `plates_orm`, metalness 0, all repeating. `ship_detail` (near level only, nodes `detail` and `inside_detail`): `detail_colour` with alpha test at 0.4, both sides drawn, roughness 0.7. `workbench/src/ship.ts` shows both. For another paint change the vertex colours.
- **Team:** the node `team_line`, in all levels, is a line round the hull with the side's name, material `ship_team`, roughness 0.7. Give it the texture that `team.textures` names for the side (`iron` or `rebels`). Load only the one you need.
- **Railings** on the right side of the deck, round the hole of the quick stairs and on the bridge are walls in `files.walk` too. The strip's side, the bow and the ends are open.
- **Insides:** `inside` names the nodes of the near level that only show from inside or through openings. Hide them when the camera is outside and more than about 60 m away. The boat hangar can be seen into from the stern: keep `inside_boat_hangar` there. The middle and far levels have no rooms.
- **Lift:** `lift.node` stands at deck height; move it by `lift.travel` metres (down is negative). It is not in `files.walk`: add it as a moving floor, or people fall through the hole.
- **Guns:** for each, `turn` turns about its own Y, `tilt` about its own X (negative is up, within `tiltDeg`), and each of `barrels` slides back along its own Z by `recoilMetres`. `muzzles` are where the shot leaves, `+Z` out. All yaws are counted from the bow, positive to the ship's left; `restYawDeg` is where it rests. In `blockedYawDeg` (may be empty) the barrels would hit the tower or another gun: do not turn into it. `post` is its command post.
- **Radar:** turn `radar.node` about its own Y.
- **Damage:** `damage` names the parts that can be put out of use one by one. They are nodes of their own in the near level.
- **Places:** `places` has position and quaternion, `+Z` forward, on the floor there: `place_pad_1` to `3`, `place_fighter_1` and `2`, `place_bomber`, `place_aa_1` to `4`, `post_1` and `2`, `place_commander`, `place_boat_1` and `2` (on the water), `place_transport_1` and `2`, `place_fuel`, `spawn_boats_1` to `8`, `spawn_deck_1` to `8`, `hangar_floor`, `catapult_start` and `catapult_end`, `landing_start`, `wire_1` to `4`. The near file has them as empty nodes too.
- **Budget:** 15,000 / 5,000 / 1,000 triangles, walking surface 3,000, three materials, textures 2048, package 10 MB. Lower is better.
