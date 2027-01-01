# Reports to the game

## 2027-01-01 · The five older effects made again · on `feat/effects-remake`, waits for the owner

`effect.fire`, `effect.smoke_column`, `effect.explosion`, `effect.dust_ring` and `effect.water_burst`, all 0.2.0. The owner wanted them to match the new wildfire films. Same solver, same way of working.

**What the game has to do**

1. Copy the new packages over the old ones. Names, size in metres, length, number of pictures and ground line are as in 0.1.0, so nothing has to change in `films.js`.
2. `dust_ring` and `water_burst` no longer have a `heat` texture. It was empty, and `films.js` does not read it.
3. Look at places with their own `tint` once. The own colours of dust and water have changed (`smokeColourLinear`).
4. `dust_ring` and `explosion` bring their own clods. If the game adds some too, fewer may do.

| Film | Files | On the graphics card |
|---|---|---|
| `fire` | 2.0 MB | about 4.7 MB |
| `smoke_column` | 1.4 MB | about 4.7 MB |
| `explosion` | 1.4 MB | about 4.7 MB |
| `dust_ring` | 0.5 MB | about 3.1 MB |
| `water_burst` | 0.9 MB | about 3.1 MB |

**Weight:** no new triangles or materials, and the same memory as before. Downloads are larger because there is more detail in the pictures.

**Known:** not tried in the game, and speed not measured. The water falls faster than in reality, so that it lands before the film ends.

**Checked:** `npm run validate`, type check, tests and build pass. The two loops have no visible step from last to first picture. Reviewed three times; the one medium finding left after the third is fixed but not reviewed again. Compared with the old films in the viewer. Pictures: `docs/effects_remade.jpg`.

## 2027-01-01 · Order 10: fire films for wildfires · on `feat/fire-films`, waits for the owner

`effect.fire_front`, `effect.fire_tree` and `effect.smoke_wild`, all 0.1.0. Made with our own gas solver. `fire` and `smoke_column` were made again after this, see above.

| Film | Card, width x height | Loop | Texture | File | On the graphics card |
|---|---|---|---|---|---|
| `fire_front` | 5 x 2.5 m | 2.9 s | `heat` only | 0.23 MB | about 1.6 MB |
| `fire_tree` | 3.5 x 7 m | 2.9 s | `heat` only | 0.23 MB | about 1.6 MB |
| `smoke_wild` | 25 x 25 m | 6.4 s | `light` only | 1.5 MB | about 3.1 MB |

**What the game has to do** (environment contract, section 5)

1. **One texture each.** The one nobody reads is left out, so these films do not have the same number among the `light` and the `heat` textures. `films.js` uses one number for both today; it needs two.
2. **Two flame films are not square.** `heightMetres` is new. In `card()`, `size` is the width, and `tall` is height divided by width: 0.5 for `fire_front`, 2 for `fire_tree`. This gives twice the detail for the same memory. `smoke_wild` is square.
3. The ground lies at 0.96 of the frame in all three, as `films.js` expects.
4. `fire_front`: pieces about 4 m apart, every other one mirrored, each at its own time in the loop. `fire_tree`: the next piece about half a card higher.

**Weight:** no new triangles or materials. About 6.3 MB more on the graphics card. With all eight films, and the three `heat` textures the game loads today, about 27 MB, worked out from the formats and not measured. That is a little over the 25 MB we agreed on. Part of each card used: fire_front 60 %, fire_tree 48 %, smoke_wild 80 %.

**Known:** not tried in the game, and speed not measured. Sparks are left to the game.

**Checked:** `npm run validate`, type check, tests and build pass. The step from last to first picture is as small as the others in all three. Reviewed three times, all high and medium findings fixed. Pictures: `docs/fire_front.jpg`, `docs/fire_tree.jpg`, `docs/smoke_wild.jpg`.

## 2026-12-31 · Hangar ship with textures and team line · in `main`, approved by the owner

`ship.hangar_ship_generic` 0.3.0. Same shape, sizes and places as 0.2.0.

**What the game has to do** (asset contract 0.48, section 17, "Materials")

1. Load the four textures in `files.textures` once and make the materials `ship` and `ship_detail`. `workbench/src/ship.ts` shows how.
2. Take the new `files.walk`: the railings are walls in it. The strip's side and the bow are still open.
3. Give `team_line` the texture of the side that owns the ship: `team_iron` (steel blue, "IRON DIVISION") or `team_rebels` (orange-red, "REBELS"). Material `ship_team`, in all levels; load only the one you need. The game's own blue and red for ours and theirs are not touched by it.
4. Hide `inside_detail` together with the other parts in `inside`.

**Weight:** 2,819 triangles near (204 of them flat pieces), 764 middle, 484 far; walking surface 1,100. The team's line takes 98, 98 and 84 of them. Three materials, 23 meshes near. For one side four textures of 1024 and one of 512; the whole package with both sides 1.5 MB.

**Known:** no glass in the windows; speed not measured; not tried in the game.

**Checked:** `npm run validate`, type check, tests and build pass; the script walked to every place. Reviewed once, all findings fixed. Pictures: `docs/hangar_ship_textures.jpg`, `docs/hangar_ship_textures_inside.jpg`, `docs/hangar_ship_team_line.jpg`.

## 2026-12-31 · Hangar ship, new layout, still plain grey · in `main`, approved by the owner

`ship.hangar_ship_generic` 0.2.0, as the owner asked after seeing 0.1.0: everything close together.

**What changed for the game**

1. No spawn room. Two spawn areas: `spawn_boats_1` to `8` in the boat hangar and `spawn_deck_1` to `8` on deck by the tower. The old `spawn_` and `spawn_hangar_` places are gone.
2. One wide straight staircase joins them, with a door to the aircraft hangar half way.
3. The tower stands in the middle, the aircraft hangar straight below it. Helicopter pads next to it towards the stern, planes and lift towards the bow.
4. Two big guns instead of three: `turret_1` at the bow, `turret_2` at the stern. Both turn all the way round; `blockedYawDeg` is empty. So there are two command posts, `post_1` and `post_2`.
5. The part `inside_lower` is gone; there is a new place `hangar_floor`. Load all files and the manifest together.

**Ways, in metres of walking**

| To | From the deck | From the boats |
|---|---|---|
| The other spawn area | 49 | 49 |
| Command post | 51 | 75 |
| Aircraft hangar | 49 | 34 |
| Nearest helicopter pad | 25 | 44 |
| Middle and far pad | 37 and 57 | 57 and 77 |
| The two planes | 21 and 32 | 67 and 78 |

**Room for the planes, measured with plain mockups**

The planes do not exist yet. Assumed: fighter 10 m wide, 15 m long, 4.5 m high; bomber 18 m wide, 17 m long, 4.8 m high. Room between the wing tip and the nearest point, with the plane on the middle of the strip and all blades and the turning gun houses counted in.

| Past | Bomber | Fighter |
|---|---|---|
| Small helicopters | 4.3 m | 8.3 m |
| Big helicopter with its blades | 3.3 m | 7.3 m |
| Guns, turned any way | 3.8 m | 7.8 m |
| Parked fighters | 3.5 m | 7.5 m |
| Parked bomber | 2.6 m | 6.6 m |
| Tower | 5.8 m | 9.8 m |

- Keep the bomber at 18 m wide or less; every metre more takes half a metre from each figure.
- Level gun barrels turned over the strip leave about 6 m under them. Better not to turn them over it while a plane uses it.
- The lift is 14 m wide: the fighter fits, the bomber only with folded wings.

**Triangles**

| Part | Near | Middle | Far |
|---|---|---|---|
| Hull with deck | 337 | 310 | 156 |
| Tower and gun feet, outside | 202 | 184 | 140 |
| Boat hangar with its stairs | 620 | 22 | – |
| Aircraft hangar | 267 | – | – |
| Tower, inside | 599 | – | – |
| Strip | 98 | 20 | 2 |
| Three helicopter pads, together | 222 | 6 | – |
| Two gun turrets, together | 136 | 100 | 88 |
| Lift, radar, fuel station | 36 | 24 | 14 |
| **Whole ship** | **2,517** | **666** | **400** |

Walking surface: 992. One material, no textures, 20 meshes near, 17 middle, 13 far.

**Known:** no railings and no glass yet; the holes of the stairs and the lift are open; speed is not measured; not tried in the game.

**Checked:** `npm run validate`, type check, tests and build pass. The script walked to every place. Pictures: `docs/hangar_ship_plan.jpg`, `docs/hangar_ship_grey.jpg`, `docs/hangar_ship_grey_inside.jpg`.

## 2026-12-31 · Hangar ship, plain grey shape · replaced by the new layout above

Job 6, first part. `ship.hangar_ship_generic` 0.1.0: true to size, no textures. For trying size, ways and speed. The owner wants the textures afterwards.

**What the game has to do** (asset contract 0.48, new section 17)

1. Show `files.lods` by distance: near, from 180 m the middle one, from 600 m the far one.
2. Use `files.walk` for movement: ramps in place of steps, closed windows. Use the near level for bullets.
3. Add the aircraft lift as a moving floor. It is not in `files.walk`; without it people fall through the hole.
4. Hide the parts in `inside` when the camera is outside and far off. Keep `inside_boat_hangar` when looking from the stern.
5. Turn, lift and recoil the guns from `guns`, each from its command post. In `blockedYawDeg` the barrels would point into the tower or another gun: do not fire there.
6. Put people and vehicles at `places`: spawns, pads, boats, transports, parking, anti-air guns, fuel.

**Triangles**

| Part | Near | Middle | Far |
|---|---|---|---|
| Hull with deck | 447 | 424 | 262 |
| Tower, outside | 233 | 207 | 161 |
| Boat hangar | 356 | 22 | – |
| Lower deck with spawn room | 404 | – | – |
| Aircraft hangar | 256 | – | – |
| Tower, inside | 619 | – | – |
| Strip | 98 | 20 | 2 |
| Three helicopter pads, together | 222 | 6 | – |
| Three gun turrets, together | 204 | 150 | 132 |
| Lift, radar, fuel station | 36 | 24 | 14 |
| **Whole ship** | **2,875** | **853** | **571** |
| Goal for the finished ship | 15,000 | 5,000 | 1,000 |

Walking surface: 1,283. One material, no textures, 25 meshes near, 21 middle and 17 far; the whole package is 0.4 MB. Without the insides the near level is 1,228.

**Ways on board:** spawn room, a way on each side to the boat hangar, stairs on both sides up to the aircraft hangar, stairs from there into the tower and up to the bridge, two doors to the deck, and stairs from the boat hangar straight to the deck behind the strip. The three command posts stand side by side and look out over the strip.

**Known**

- No railings and no glass in the windows yet. One can walk off the deck.
- The hole of the stairs behind the strip and the one of the lift are open.
- Fighters, bomber and anti-air guns do not exist yet; only their places are there.

**Checked:** `npm run validate` 66 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. A script walked the whole walking surface as a soldier 0.7 m wide and 1.9 m tall: every place can be reached. Looked at in the workbench in Chrome with two attack helicopters, a transport helicopter, two boats, two transports and soldiers in place. Speed is not measured. Not tried in the game. Try it: `ship.html` in the workbench.

## 2026-12-31 · Everything else lying down · in `main`, approved by the owner

Job 5.1 of the list. 19 new clips in `animations.male_operator` 1.22.0, for all soldiers of both sides. No model, texture or bone changed.

| What | Clips |
|---|---|
| Long gun onto the back and from it | `stow_prone_medium`, `draw_prone_medium` |
| Breach pack, proximity bomb and repair tool from the left thigh and back | `draw_prone_` and `stow_prone_` with `breach`, `bomb`, `repair` |
| Charge on a wall or on the ground | `ready_prone_charge`, `stick_prone_charge_wall`, `stick_prone_charge_ground` |
| Mending | `ready_prone_repair`, `aim_prone_repair`, `use_prone_repair` |
| Detonator | `ready_prone_detonator`, `press_prone_detonator` |
| Binoculars | `raise_prone_binoculars`, `look_prone_binoculars`, `lower_prone_binoculars` |

**What the game has to do** (asset contract 0.47, section 6, "Prone"; times and markers are there)

1. Load the second clip file (`files.animationsLater`): all of these are in it. The first file is unchanged.
2. Change item lying down by way of `prone_idle_light` with empty hands. Every clip starts or ends there, so any item can follow any other: for example `stow_prone_medium`, `draw_prone_breach`, `stick_prone_charge_wall`, `draw_prone_medium`.
3. Handle the items exactly as in the standing clips: same markers, and the fields `held` and `placed`.
4. For the wall, put the soldier so that the wall is 1.06 m ahead of his origin. The pack goes on turned 60 degrees.
5. Binoculars have no model yet. `held` says where their middle is in the right hand; the clips are made for a pair about 12 cm long.

**Not in it**

- The rocket launcher onto the back lying down: put it on its socket directly.
- The detonator is not on the body, so it has no clip for taking it out, just as standing: fade in 0.2 s.
- A model of the binoculars. It is on the list under "Later".

**Weight:** 0 triangles, 0 materials, 0 meshes, 0 texture memory. The first clip file is unchanged; the second grows from 1.19 to 1.59 MB.

**Known**

- With the binoculars his head leans about 30 degrees down behind them: his neck is limited to 30 degrees by helmet and collar.
- When he reaches for the thigh, the free left elbow leaves the ground quickly; the other one carries him.

**Checked:** `npm run validate` 65 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. All 170 older clips compared with the last package, number for number: unchanged. Every new join and loop is inside the limits of `npm run blend-check`. Reviewed twice, no high or medium finding left. Looked at in the workbench in Chrome on five soldiers of both sides, as still pictures. Not tried in the game. Picture: `docs/prone_tools.jpg`.

## 2026-12-31 · Grenade launcher closer to the rebel Assault's back · in `main`

`character.rebel_assault` 0.1.3. A new `stowFit` was not enough: the canvas pouch at the back left of his belt held the launcher off. With the owner's yes it now sits on the left side of the belt, under the smoke cans, and all long guns were fitted again.

- **Gap behind the launcher's body:** 22 mm, was 48. Behind the barrel about 35 mm, was 88 to 99.
- **Walking, running, sprinting and crouching:** it goes at most 14 mm into clothes, was 32 mm into the pouch. It hangs a little steeper than on the others, clear of the shoulder guard.
- **For the game:** load the new meshes and manifest together. Skeleton, sockets, clips and pairings are unchanged.
- **Weight:** no new meshes, materials or textures; the near file is 9 KB smaller.

**Checked:** `npm run validate` 65 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. Reviewed twice, no high or medium finding left. Drawing and stowing looked at before the last small move of the launcher. Not tried in the game. Left: the launcher rests against the inner smoke can. Picture: `docs/assault_launcher.jpg`.

## 2026-12-31 · A real hand grenade · in `main`, approved by the owner

Job 2 of the list. `weapon.grenade_generic` 0.1.3 replaces the plain stand-in: a round olive steel body, a grey fuze, a lever and a pull ring, with worn paint and yellow lettering.

**What the game has to do**

1. Take the new package. Same id, size, origin, `grip` and `fuze`, so nothing else changes.
2. New file: `files.closeUp` (`grenade_generic_close.glb`), for the player's own hand in first person.

**Weight**

| | Others see | Own hand |
|---|---|---|
| Triangles | 632 (stand-in: 400) | 1,680 |
| Meshes, materials | 1, 1 (stand-in: 4, 2) | 1, 1 |
| Textures | 512 px, occlusion 256 | 1024 px, occlusion 512 |
| File | 216 KB | 666 KB |

Kept down: half the texture size of the other weapons; the bead, holes and lettering are only in the textures.

**Known:** the ring and lever are part of the one mesh, so they stay on when the pin is pulled and when it flies.
In the hand the ring sits close to the thumb and may touch it; look at it in first person.

**Checked:** `npm run validate` 65 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. Seen in Chrome on Windows on the vest and in the hand in `grenade_throw`, as still pictures. Not tried in the game or in a separate scene; frame rate not measured. Picture: `docs/hand_grenade.jpg`.

## 2026-12-31 · Attack boat and its wreck · approved, in main

The owner ordered it in chat on 30 December 2026 and approved the boat and the wreck on 31 December.

**What it is:** a fast 14 m boat for three that works like the tank on water. The gunner aims a turret with two cannons from inside, the driver sits beside, and a third soldier has a machine gun on the roof. It only floats.

Packages: `vehicle.attack_boat_generic` 0.1.0, 4.0 MB to download, and `vehicle.attack_boat_generic_wreck` 0.1.0, 2.1 MB.

| | Near | Middle | Far |
|---|---|---|---|
| Boat: triangles | 61,486 | 33,995 | 7,997 |
| meshes / materials | 4 / 4 | 4 / 4 | 3 / 3 |
| texture memory | 16.0 MB | 3.3 MB | 0.8 MB |
| Wreck: triangles | 44,318 | 14,662 | 3,913 |
| meshes / materials | 1 / 1 | 1 / 1 | 1 / 1 |
| texture memory | 3.0 MB | 0.4 MB | 0.1 MB |

Texture memory is reckoned at one byte for each pixel, with the smaller copies. To keep it down, left and right share their paint, the far levels have no normal maps, and small parts leave from the middle level on. The wreck uses one material and textures of half the size.

**What the game has to do** (asset contract 0.45, section on vehicles, "Boats")

1. Floating, waves and speed are the game's. The root is on the waterline (`boat.waterline` 0). `tuning` has starting values: 15 m/s ahead, 4 m/s astern.
2. The turret turns 140° to each side. Over the bow the guns point down only 4°; limit them with `lowest` on the `gun` joint.
3. Slide `barrel_l` and `barrel_r` back when they fire; `guns[]` has the distance and the muzzles.
4. The roof gun's ring is `mg_ring`, not `turret`.
5. Turn `radar_dish` 24 times a minute. `radar` can break off.
6. When it is destroyed, hide the boat and show the wreck in the same frame. Six parts can come loose, among them the turret of 1,500 kg; masses and boxes are in `wreck.loose[]`. It rests 20° over on its left side, on land and on the bottom. Fire and smoke go at `wreck.effects[]`.

Try it on `/boat.html` in the workbench.

**Known**

- The turret hides part of the view ahead from the driver's and gunner's seats. Check this in first person.
- The pictures on the screens do not move.

**Checked:** `npm run validate` 65 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. All three seats tried with a person. Both looked at in Chrome on Windows, all three levels; the wreck on land and sunk. Not tried in the game or in a separate scene: the one we have needs wheels. Frame rate not measured on the MacBook or with 32 soldiers.

## 2026-12-31 · Grappling hook: aiming to the left · in `main`, approved by the owner

Job 4 of the list. Animations only: no model, texture or bone changed.

- `grapple_aim_l` is made again. Torso and head turn left, and the right arm reaches out across the body, under the raised left arm. From behind, the pistol is well clear of him. Same name, length, `aimDirection` (87 degrees left), `ropeGrip` and `ropeAhead`; the left hand holds the rope at the same height.
- `grapple_aim_ahead` and `grapple_aim_half_l` are new, 4 s loops in step with the others. With the new pose, right mixed with left put the pistol on the rope, and between ahead and left the forearm went through it.

Package: `animations.male_operator` 1.21.0, 170 clips. The character packages are unchanged.

**What the game has to do** (asset contract 0.46, section 15)

1. Mix the two neighbours in `aimDirection`: right (-88), ahead (-1), half left (45), left (87). No longer right with left.
2. Between about 10 and 35 degrees left his arm changes to the other side of the rope and touches it. When the aim rests there, fade the body in 0.2 s to the nearer pose; from far away the plain mix will do.
3. Up and down are used as before.

`workbench/src/grapple.ts` shows it; try it on `/grapple.html?what=try` in the workbench: F for the pistol, then the arrows.

**Weight:** 0 triangles, 0 materials, 0 meshes, 0 texture memory. The first clip file is unchanged; the second grows by about 40 KB.

**Known**

- To the left the pistol is lower than his eyes, about at chest height.
- Down to the left, the mix of left and down puts the pistol between his knees.

**Checked:** `npm run validate` 63 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. Every other clip compared with the last package, number for number: unchanged. All six aims loop without a jump. In `grapple_aim_half_l` the right shoulder is up to 3.8 degrees over its joint limit. Looked at in Chrome on Windows with three characters, as still pictures. Not tried in the game. Pictures: `docs/hook_aim_left.jpg`.

## 2026-12-31 · Amphibious transport and its wreck · in `main`

The owner ordered two boats in chat on 30 December 2026 and approved this one, with its wreck, on 31 December. The attack boat is being built on `feat/attack-boat`.

**What it is:** an open transport on four wheels that drives on land and floats. Driver, gunner on the roof gun and eight passengers on side benches who leave over the bow ramp (joint `ramp`). On the water the wheels are pulled up and two water jets drive and steer it.

Packages: `vehicle.amphib_transport_generic` 0.1.0 and `vehicle.amphib_transport_generic_wreck` 0.1.0.

| | Near | Middle | Far |
|---|---|---|---|
| Transport: triangles | 83,190 | 33,998 | 8,000 |
| meshes / materials | 4 / 4 | 4 / 4 | 3 / 3 |
| texture memory | 16.0 MB | 3.3 MB | 0.8 MB |
| Wreck: triangles | 42,745 | 14,498 | 3,898 |
| meshes / materials | 1 / 1 | 1 / 1 | 1 / 1 |
| texture memory | 3.0 MB | 0.4 MB | 0.1 MB |

Texture memory is reckoned at one byte for each pixel, with the smaller copies. Download: 4.6 MB for the transport, 2.1 MB for the wreck. To keep it down, open rails leave the far level, and the wreck uses one material and textures of half the size.

**What the game has to do** (asset contract 0.44, section on vehicles, "Boats")

1. Floating, waves and speed are the game's. `boat.waterline` is 1.12 m above the root; `tuning` has starting values (16 m/s on land, 6 m/s on water).
2. The passenger floor is below the waterline. Draw the shape in `boat.dry` after the vehicle and before the water, writing depth only, or water shows inside.
3. Move each wheel by its `carrier` bone: travel on land, `retract` in the water. The rear wheels steer the other way.
4. When it is destroyed, change to the wreck in the same frame. Five parts can fly off: roof gun, engine cover, two side plates and a rear wheel. The wreck has its own collision boxes, with the ramp down. On water, let it sink.
5. Collision boxes can now have `pitchDeg`, a turn about +X.

`workbench/src/vehicle/boat.ts` shows all of it; try it on `/boat.html` in the workbench (B blows it up).

**Known**

- Inside the wreck, the engine bay is simple and the passenger floor has no debris. From straight ahead, the torn metal looks like thin spikes.
- Six of the eight passenger seats (`l2` to `l4`, `r1` to `r3`) were not tried with a person.

**Checked:** `npm run validate` 63 packages, 0 errors (one known warning, radio voices); type check, tests, build and `vehicle-check` pass. Looked at in Chrome on Windows, on land and water, all three levels. Not tried in the game or in a separate scene. Frame rate not measured on the MacBook.

## 2026-12-30 · In through a window · in `main`

Three clips for every character on the shared skeleton. The owner approved the movements on 30 December 2026 and asked for the breaking of the window. Animations only: no model, texture or bone changed, and no older clip.

| Clip | Length | Starts from the wall | Moves ahead | From, into |
|---|---|---|---|---|
| `vault_window` | 2.4 s | 0.90 m | 2.24 m | standing or walking, into `walk` |
| `vault_window_run` | 0.97 s | 1.42 m | 3.38 m, 3.5 m/s all the way | running, into `run` |
| `break_window` | 1.67 s | 0.90 m | stands still | `ready_medium`, into `ready_medium` or `vault_window` |

The carbine stays in the right hand. The clips work in and out of the house, square on and in the middle of the village's window.

Package: `animations.male_operator` 1.20.0, 168 clips. The character packages are unchanged.

**What the game has to do** (asset contract 0.43, section 6, "Windows")

1. Running: play `vault_window_run`, also through a whole window. Otherwise play `vault_window`, after `break_window` if the window is whole.
2. At the marker `window_break`, change the window and start the burst, as in the report on windows that break. If the window is already open, ignore the marker.
3. When a clip ends, move the soldier on by its `travel`.

`workbench/src/window.ts` shows all of it; try it on `/window.html` in the workbench.

**Weight:** 0 triangles, 0 materials, 0 meshes, 0 texture memory. The first clip file grows by 60 KB, from 2.12 to 2.18 MB. The frame rate was not measured on the MacBook or with 32 soldiers.

**Known**

- Bags on the hip sink into the sill while the soldier sits on it: about 15 cm on Support, 12 cm on Engineer, 10 cm on Medic. In the run it is 8 to 15 cm for a moment.
- On Support, a marksman rifle on the back goes up to 5 cm into the left arm in `vault_window`, and the machine gun 2 cm.
- The left hand does not close exactly round the sill's edge.
- No first-person version yet.

**Checked:** `npm run validate` 61 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. `blend-check`: the joins into and out of walk and run are over its limit, by about as much as the older vaults. Guns on the back: clear on the reference character in all three. Looked at in Chrome on Windows, in and out, with three characters. Three review passes, only low findings left. Not tried in the game.

## 2026-12-30 · Windows that break · in `main`

The owner ordered it in chat on 30 December 2026, for the window vault and the grappling hook, and approved it the same day.

**What it is:** a broken version of the village's window, and a burst of glass and wood when it breaks. The same two parts serve every way a window can break: a soldier on the hook, the window vault, shots and grenades.

**Package:** `building.village` 1.1.0. Three new blocks (`window_open`, `glass_bit`, `wood_bit`) and `window_break.json`. The 47 older blocks, the table and the surfaces are the same as in 1.0.0.

**What the game has to do** (asset contract 0.42, section 11)

1. At the clip's marker `window_break`, or when the window is hit, draw `window_open` in place of `window`.
2. At the same moment start the burst: copy `piecePlace()` from `workbench/src/window-break.ts`. It gives every piece's place from the time alone.
3. Send only which window, when, and from which side.
4. Open the window's solid part.

**Weight**

| | Near | Far |
|---|---|---|
| `window_open` | 354 triangles (`window`: 368) | 58 (66) |
| The burst, for about 6 s | 176 triangles, 64 pieces | leave it out |

No new textures, and no new materials in the package. For the burst the game needs a clear glass material of its own. The two kinds of piece are two draw calls for all windows together. Kept low by one triangle for each piece of glass and by reusing the houses' wood. About 36 KB more to download. The frame rate was not measured on the MacBook or with 32 soldiers.

**Known:** pieces do not collide: they pass through the soldier and through furniture. Outside, they land at one height, also on a slope.

**Checked:** `npm run validate` 61 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. The older 47 blocks were compared with 1.0.0: identical. Looked at in Chrome on Windows, in the three house styles and with `grapple_window`. Not tried in the game.

## 2026-12-30 · Swimming and diving · in `main`

Eleven clips for every character on the shared skeleton, order 5. Animations only: no model, texture or bone changed, and no older clip.

| Clip | Length | Speed or way | From, into |
|---|---|---|---|
| `swim_idle` | loop 4.8 s | still | |
| `swim_slow` | loop 2.0 s | 0.6 m/s | |
| `swim_fast` | loop 1.6 s | 1.2 m/s | |
| `dive_idle` | loop 4.8 s | still | |
| `dive_swim` | loop 2.4 s | 0.8 m/s | |
| `swim_enter` | 1.3 s | 0.55 m ahead | wading, into `swim_slow` |
| `swim_exit` | 1.9 s | 0.6 m ahead | `swim_slow`, into walking |
| `dive_down` | 1.9 s | 1.5 m ahead, 1.3 m down | `swim_slow`, into `dive_swim` |
| `dive_up` | 2.0 s | 0.8 m ahead, 1.2 m up | `dive_swim`, into `swim_idle` |
| `swim_climb` | 3.5 s | up on an edge 0.5 m over the water | `swim_idle`, into standing |
| `swim_shot` | 3.2 s, holds its last frame | still | any clip at the surface |

Package: `animations.male_operator` 1.19.0. All eleven are in the second clip file, which grows from 0.85 to 1.15 MB (limit 2 MB). The first download does not grow.

**What the game has to do** (asset contract 0.41, section 16)

1. Start swimming where the water is 1.35 m deep. From then on keep his root 1.35 m under the surface (`surface` in the manifest).
2. Put gun and tools away before `swim_enter`: both hands are empty in all clips.
3. Move him along `rootPath` in the clips that have it, as with the rope.
4. Backwards and to the sides: turn the man the way he swims and leave the camera where it is. There are no clips of their own for it.
5. Under water, turn the whole man up and down about `pivot`, 1 m over his root.
6. For `swim_climb`, place him 0.45 m from the wall (`edge`) and facing it.

**Not in it:** splashes, rings, bubbles and wet cloth. The contract says when each hand and the kick go into the water.

**Pictures:** docs/swimming/01_idle.jpg to 06_shot.jpg.

**Checked:** no joint beyond its limit in any of the eleven clips; the clips that play into each other without a fade meet at 0.0 mm. With all four guns and the launcher on the back, nothing gets into head or arms; the longest rifle goes 4 cm into the left leg in the crawl (8 cm in `run`). The 154 older clips are the same as in `main`. Validation 61 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. Measured and seen on `rugged_operator` only. Not tried in the game.

## 2026-12-30 · Grappling hook · in `main`

Not in the orders: the owner ordered it in chat on 30 December 2026 and approved it the same day. In `main` since then.

**What it is:** every soldier carries a small launcher on the right thigh, under the pistol. He shoots a folding hook through a window or on to a roof, clips on to the rope and climbs with his feet on the wall. He can stop and use the pistol, run left and right and swing, and go in by any window he reaches, boots first and breaking a whole one with them, or over the edge of the roof.

**Packages:** `equipment.grapple_generic` 0.1.0 (new), `animations.male_operator` 1.18.0 (16 new clips, all in the second file; the older clips are unchanged), and the belt clip from `equipment.rappel_rope_generic` 0.1.1 (not changed). The characters need no new version.

| Clips | Length |
|---|---|
| `draw_grapple`, `stow_grapple` (upper body) | 1 s |
| `grapple_start`: launcher away, clips on, first foot on the wall | 1.4 s |
| `grapple_climb`, loop, 0.95 m/s | 0.8 s |
| `grapple_hang`, loop | 4 s |
| `grapple_side_l`, `grapple_side_r`, loops, 1.5 m/s | 0.87 s |
| `grapple_aim_r`, `_up`, `_l`, `_down`, loops | 4 s |
| `grapple_pistol_draw`, `_stow`, `_reload` | 1 s, 1 s, 2.2 s |
| `grapple_window`, for an open and a whole window | 2.1 s |
| `grapple_roof` | 2.83 s |

**What the game has to do** (asset contract 0.40, section 15; working example `/grapple.html?what=try`)

1. Load the second clip file before a soldier may use the hook.
2. Decide where the hook holds. The rope is 12 m. The hook may go through a whole pane.
3. Draw the rope from its two straight pieces: from the edge to his lower hand, to the clamp at his belt, then hanging down.
4. Move his root: `climbSpeed` up, `sideSpeed` to the sides, and swing him under the edge like a weight on a string.
5. Going in: bring him in 0.35 s to where the clip starts (`sillAbove` and `windowLeft`, or `edgeAbove` and `edgeAhead`), then follow `rootPath`. At `window_break` change the window to its broken shape.
6. Aim by mixing the four aim loops. The left hand and the clamp hold him.

**Weight**

| Triangles | Near | Middle | Far |
|---|---|---|---|
| Launcher | 2,244 | 324 | 134 |
| Hook | 520 | 88 | 62 |
| Each piece of rope | 16 | 10 | 6 |

One material and one set of 512 textures (three pictures, at most about 1 MB of texture memory), five meshes in use at most: launcher, hook, two kinds of rope piece drawn as instances, and the rappelling clamp. Kept low by sharing one texture set, drawing the rope as instances and reusing the clamp. About 270 KB to download. The frame rate was not measured on the MacBook or with 32 soldiers.

**Known:** lying down, the launcher goes up to 2 cm into a stowed rocket launcher. There is no holder on the thigh. In the middle of the step through a window some joints go past the limits of the rig for a few frames, and in the kick his hands are up to 13 cm from the frame. On `rebel_support` the ammunition bag goes up to 5 cm into the window sill for three frames.

**Checked:** `npm run validate` 61 packages, 0 errors (one known warning, radio voices); type check, tests and build pass; the 138 older clips are identical to before. The step through the window was measured in every frame against the real window: at most 1 cm into it, body or stowed guns, on `rugged_operator`. `npm run blend-check` marks 13 of the new joins, all for speed or for feet changing place, as with walking and running. Reviewed eight times from pictures. Not tried in the game.

## 2026-12-30 · Parachute harness and rope clip on all class outfits · in `main`

First of the small faults in the orders. The pack and harness now fit the seven new outfits (`iron_support`, `iron_engineer`, `iron_recon`, `rebel_assault`, `rebel_medic`, `rebel_support`, `rebel_engineer`), and were fitted again on the five older ones. The rope had the same gap, so its belt clip is measured on all twelve too.

Packages: `equipment.parachute_generic` 0.4.0, `equipment.rappel_rope_generic` 0.1.1. No node, clip, marker or texture changed, and nothing in how the game uses them: look the soldier up in `wearers`, as before.

**What the game has to do:** take both packages. Load only the harness files of the outfits in the match. Keep hiding what is in `harness.hidesSockets`; the list is unchanged and still right.

**Weight:** triangles, materials and textures as before (pack with harness 2,694 / 506 / 200). Each harness is about 208 KB. Everything one outfit needs is 1.4 MB; the budget now counts that, limit 2 MB, instead of the whole package (3.7 MB with twelve harnesses).

**Pictures:** docs/parachute/06_stand_iron.jpg, 06_stand_rebel.jpg, 06_jump_iron.jpg, 06_jump_rebel.jpg.

**Checked:** new command `npm run equipment:check` measures how far straps and pack get into what he carries, in free fall, hanging, braking and landing: at most 8 mm in what stays visible (the lower breach pack on `rugged_operator`). Validation 60 packages, 0 errors (one known warning, radio voices); type check and tests pass. Seen in the workbench on all ten classes standing and on the seven new ones in the jump. Not tried in the game.

## 2026-12-30 · Taking the items from the left thigh · in `main`

The breach pack, the proximity bomb and the repair tool are now taken from the left thigh into the hands and put back, standing and crouched. All ten classes and the two older rebels list the clips; no model or texture changed. In `main` since 30 December 2026, on the owner's yes.

| Item | Standing, walking | Crouched (legs of `crouch_idle`) | Ends in, starts from |
|---|---|---|---|
| Breach pack (Assault) | `draw_breach`, `stow_breach` | `draw_crouch_breach`, `stow_crouch_breach` | `ready_charge` |
| Proximity bomb (Recon) | `draw_bomb`, `stow_bomb` | `draw_crouch_bomb`, `stow_crouch_bomb` | `ready_charge` |
| Repair tool (Engineer) | `draw_repair`, `stow_repair` | `draw_crouch_repair`, `stow_crouch_repair` | `ready_repair` |

Packages: `animations.male_operator` 1.17.0 (138 clips; of the 126 older ones only `ready_repair` changed; the new ones are in the first file, needed before play), and a new last version number on all twelve characters.

**What the game has to do** (asset contract 0.39, section 3, "What is carried on the body")

1. Put the gun away first, then play `draw_*` on the upper body. It is 1.7 s long.
2. At `attach_hand_l` (0.50 s) move the item from its place to `socket_hand_l` by the clip field `held`, and let it grow to full size until `attach_hand` (1.20 s). There it goes to `socket_hand_r` as in `ready_charge` and `ready_repair`.
3. `stow_*` is the same way back: `attach_hand_l` (0.50 s), `attach_stow` (1.20 s), shrinking.
4. Take the first item in `carries` that is left. For both Recons the lower bomb now comes first in that list.

**Known**

- The hand reaches for the first place. The second item of a pair is eased into the hand in 0.1 s.
- `ready_repair` holds the repair tool 7.5 cm further out than before: the left forearm went through a vest pouch on `rebel_engineer`.
- There are no clips for taking these lying down, and none for the detonator.
- The bomb: at the change of hands both hands are at chest height, a little high.

**Weight:** no meshes, materials or textures. The first clip file grows from 1.76 to 2.02 MB.

**Checked:** validation 60 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. Join check: into and out of the ready poses no jump; from and to idle they need the usual fade. Seen in the workbench on both Assaults, Recons and Engineers. Not tried in the game.

## 2026-12-30 · The clips in two files · in `main`

Job 2 in the orders ("Splitting the clips into two files"). `animations.male_operator` 1.16.0, asset contract 0.38. In `main` since 30 December 2026, on the owner's yes.

| | File | Clips | Size | Limit | Room left |
|---|---|---|---|---|---|
| Needed before play | `male_operator_anims.glb` | 107 | 1.76 MB | see below | |
| Fetched in the background | `male_operator_anims_later.glb` | 19 | 0.48 MB | 2 MB (our proposal) | 1.5 MB |

| Heaviest soldier (`rebel_assault`) | Before | Now |
|---|---|---|
| Before play | 7.8 MB | **7.2 MB** of 8, 0.8 MB left |
| With everything | 7.8 MB | 7.7 MB |

A clip is about 20 KB, so there is room for some 35 to 40 more in the first file and about 60 in the second.

**In the second file:** `vehicle_enter_driver`, `vehicle_drive`, `vehicle_exit_driver`, `skydive_idle`, `skydive_dive`, `parachute_open`, `parachute_idle`, `parachute_turn_l`, `parachute_turn_r`, `parachute_flare`, `parachute_land`, `rappel_hook`, `rappel_slide`, `rappel_land`, `rappel_stop`, `rappel_hang`, `rappel_aim`, `rappel_let_go`, `rappel_shot`. This is the division in the orders; no clip was moved to the other side. New clips for the hook, swimming and diving go there too.

**No clip has changed.** Every clip was compared with the old file: same bones, times and values, and the same rest pose. Names, markers and lengths are the same.

**What the game has to do** (asset contract, section 5, "Two clip files"; code in the integration guide, section 2)

1. Load `files.animations` before play, as now. Right after, load `files.animationsLater` in the background and add its clips to the same list.
2. Each clip in the manifest has `file`: `animations` or `animationsLater`. Go by that, not by the name.
3. Until the second file is there, hold back what needs it: getting into a vehicle, jumping with the parachute, going down the rope.
4. Take the package and the game's own change in one update. **A game that reads only the first file does not find the 19 clips.** That is why the contract has a new version, although the package's own number only goes up one step.
5. The characters need no new version; they accept 1.16.0 as they are.

**Weight:** no meshes, materials or textures (0 triangles, 0 MB of texture memory).

**Question to the game:** is 2 MB a good limit for the second file?

**Checked:** validation 60 packages, 0 errors (one known warning, radio voices). It now also checks that every clip is in the file it names and that both files have the same skeleton. Type check, tests and build pass; the join check gives the same 59 older joins over its limits as before. Seen in the workbench: clips from both files on `iron_engineer`, the parachute page and the rappel page. The vehicle page loads, but the driver was not looked at. Loading the second file in the background was not tried: the workbench waits for both. The integration page is only type-checked, since it uses older published packages. Not tried in the game.

## 2026-12-30 · Shooting with the pistol when downed · in `main`

Job 1 in the orders ("Shooting when downed"). In `main` since 30 December 2026, on the owner's yes. The owner approved the clips the same day.

**What it is:** nine new clips in `animations.male_operator` 1.15.0. A downed soldier who waves for help can draw the pistol, aim, shoot, reload and put it away again, with one hand, leaning on the left elbow. All other clips are unchanged.

| Clip | Length | Markers |
|---|---|---|
| `draw_downed_light` | 1.5 s | `attach_hand` 0.66 |
| `aim_downed_light` | 3 s, loop | |
| `aim_downed_light_up`, `_down`, `_l`, `_r` | 3 s, loops | 40° up, 12° down, 45° to his left and right |
| `fire_downed_light` | 0.5 s, additive | `fire` 0.0 |
| `reload_downed_light` | 2.37 s | `mag_out` 0.40, `mag_in` 1.65 |
| `stow_downed_light` | 1.5 s | `attach_stow` 0.84 |

**What the game has to do** (asset contract 0.37, section 6, "Pistol when downed")

1. From `downed_wave`: fade 0.2 s to `draw_downed_light`, then straight on to the aim. Back: `stow_downed_light`, then fade 0.2 s to `downed_wave`.
2. Aim: start the five aim loops together and mix them by weight. 20° up and 22° to the left is `_up` 0.5 and `_l` 0.5. The pistol then points within about 3° of what was asked for. Beyond 45° to a side, turn the soldier.
3. Shoot: play `fire_downed_light` on top of any mix, once for each shot.
4. **It is additive but not a hit reaction.** If the game picks a random additive clip when a soldier is hit, let it pick only names that start with `hit_`.
5. Reload: fade to the straight-ahead aim first (0.15 s).
6. Whether a downed soldier may shoot, and for how long, is the game's to decide.

**Characters:** all twelve have a new patch version. Only the list of clips that go with the pistol changed, not meshes, textures or nodes. `rugged_operator` 0.9.7, `iron_medic` and `rebel_recon` 0.2.7, `rebel_vest` and `rebel_jacket` 0.2.6, the other seven 0.1.1. They ask for the clips from 1.15.0 on, so take both together.

**Weight:** no new meshes, materials or textures (0 triangles, 0 MB of texture memory). The clip file grew by 0.12 MB, from 2.11 to 2.23 MB. The largest first download, `rebel_assault` with the clips, is now 7.8 MB of the 8 MB allowed. The clips still to come (hook, window, swimming, vehicles) will not fit in what is left.

**Known**

- The guns on the back go into the ground when he lies there, as in `downed_wave`.
- The new magazine is mostly hidden by the hand in the reload.
- In the reload the muzzle points up and to his left; the wrist cannot turn it further with one arm on the ground.
- The right heel slides a little while he draws, at most 3.6 mm a frame.

**Checked:** validation 60 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. All new joins and loops pass the join check; the 59 joins over its limits are older clips. In the workbench, from the exported files: draw and reload on `rugged_operator`, putting away on `iron_support` (before its new version, so with an empty hand), reload on `rebel_medic`, and the shot on top of four of the five aims on `iron_engineer`. The other eight characters were not looked at one by one. Mixes were measured in Blender, not seen in the workbench. The workbench's playtest cannot play the downed state. Not tried in the game.

## 2026-12-30 · Seven class outfits · in `main`

Job 3 in the orders of 30 December. With these, both sides have all five classes. The owner approved the drawings on 29 December and gave leave to build all seven without a stop at each stage. In `main` since 30 December 2026, on the owner's yes.

| Package | Class | Triangles near / far | File near / far | Texture memory of its own, near |
|---|---|---|---|---|
| `character.rebel_assault` 0.1.0 | Rebel Assault | 39,534 / 9,950 | 5.1 / 0.4 MB | 12 MB |
| `character.rebel_medic` 0.1.0 | Rebel Medic | 34,904 / 11,255 | 5.0 / 0.4 MB | 12 MB |
| `character.rebel_support` 0.1.0 | Rebel Support | 37,722 / 10,102 | 5.0 / 0.4 MB | 12 MB |
| `character.rebel_engineer` 0.1.0 | Rebel Engineer | 38,164 / 11,771 | 5.1 / 0.4 MB | 12 MB |
| `character.iron_support` 0.1.0 | Iron Support | 39,017 / 10,330 | 4.1 / 0.4 MB | 8 MB |
| `character.iron_engineer` 0.1.0 | Iron Engineer | 38,163 / 11,935 | 4.1 / 0.5 MB | 8 MB |
| `character.iron_recon` 0.1.0 | Iron Recon | 36,949 / 11,290 | 4.1 / 0.4 MB | 8 MB |

Each side adds one shared set of skin images, 12 MB near and 0.4 MB far, once for all its soldiers (see below).

The other three classes were there already: `rugged_operator` (Iron Assault), `iron_medic` and `rebel_recon` (hooded).

**Changed in older packages**

- `rebel_recon` 0.2.6: the jacket is dark navy, like the other rebels', by choice of the owner. The dark specks on the hood at the right shoulder are gone when he reloads, aims or throws a pack; in `grenade_throw` a small mark is left beside the face for a moment. `rebel_vest` and `rebel_jacket` are not used as classes and keep their colours.
- `rugged_operator` 0.9.6 and `iron_medic` 0.2.6: hair no longer shines white in the sun. Only one skin image changed.

**What the game has to do** (asset contract 0.34)

1. Use them like the older soldiers: same skeleton, sockets and clips (`animations.male_operator` 1.12.0). No new clips.
2. Keep one copy of the skin images per side. They are the same bytes in `rugged_operator`, `iron_medic`, `iron_support`, `iron_engineer` and `iron_recon`, and in `rebel_assault`, `rebel_medic`, `rebel_support` and `rebel_engineer`. `rebel_recon` is older and has its own. Update all five Iron soldiers together, or the old and new images are both loaded.
3. Read `meshNodes`. `iron_recon` is bare-headed and has no `helmet` node; the class rebels have no `hair`.
4. Each package has its own places for packs, grenades, smoke and flashlight, and its own corrections for weapons on the back (`stowFit`).
5. Hang on the left thigh only what the class carries, by `carries` in the manifest (contract, section 3, "What is carried on the body"), and take a piece away when it is used. This is the owner's choice of 30 December:

   | Class | On the left thigh | Places | Size on the leg |
   |---|---|---|---|
   | Medic | 2 medpacks | `socket_pack_l`, `socket_pack_r` | full |
   | Support | 2 ammo packs | `socket_pack_l`, `socket_pack_r` | full |
   | Assault | 2 breach packs, side by side | `socket_charge_l`, `socket_charge_r` | 50 % |
   | Recon | 2 proximity bombs, one above the other | `socket_charge_l`, `socket_charge_r` | 48 % |
   | Engineer | 1 repair tool | `socket_repair` | 70 % |

   The size is in the place's node, so hang the item there with no offset. In the hand it is full size.

**Known**

- Clips for taking the breach pack, the proximity bomb and the repair tool from the leg: see the report above.
- The hanging left hand comes within the front breach pack's outline by up to 14 mm in `idle`.
- `rebel_recon`: that mark in `grenade_throw`.
- `rugged_operator` and `rebel_recon` have no leather holder on the thigh; the things hang on the clothes.
- The parachute harness: fitted, see the report above.
- With the carbine held ready, the stock sinks up to 32 mm into the thick jackets of Rebel Medic, Support and Engineer (21 mm on the approved `rugged_operator`).
- Smoke cans touch the swinging arm by up to 22 mm while walking. The flashlight touches the head by 15 mm on `rebel_assault` in some poses.
- The cloth strips on `iron_recon` look a little spiky on the upper arm when driving. The Engineers' tool bag hangs below the hip when sitting.
- On the Iron outfits the boot tongue shows slightly through the trouser leg.
- The owner may want other shoulders on `rebel_assault` later.

**Checked:** validation 59 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. Places measured in 25 poses on each. Every outfit reviewed against its drawing until no high or medium remark was left. Seen in the workbench from the exported files. Not tried in the game.

## 2026-12-30 · Rappelling from the transport helicopter · in `main`

Job 2 in the orders. In `main` since 30 December 2026, on the owner's yes. The owner approved the rope and all eight clips the same day: [down](rappel/down.jpg), [hanging and shooting](rappel/shoot.jpg), [letting go and being shot](rappel/letgo_shot.jpg).

**What is in it**

- **`equipment.rappel_rope_generic` 0.1.0:** rope (dark, 4 cm, 20 m) with fastening and weighted end, a coil to kick out, a hook with a short sling, and a small clip on the belt. All five characters are measured; no new harness.
- **The rope is repeating pieces**, not bones: that is the lightest. All ropes together take one draw call for each kind of piece and level, they can hang in any curve, and shortening from the top is drawing fewer pieces.
- **The bar is strong enough** (68 mm tube on two solid arms) and the hook fits its eyes. Nothing on the helicopter changed.
- **Eight clips** in `animations.male_operator` 1.14.0. Every other clip is unchanged.

| Clip | Length | Markers |
|---|---|---|
| `rappel_hook` | 1.8 s | `hand_on_bar` 0.40, `hook_on` 0.50, `feet_off` 1.37 |
| `rappel_slide` | loop, 2 s | |
| `rappel_land` | 2.17 s | `foot_l_down` 0.47, `foot_r_down` 0.53, `hands_off` 0.80, `gun_in_hand` 1.20 |
| `rappel_stop` | 1.7 s | `stopped` 0.27, `locked` 1.03 |
| `rappel_hang` | loop, 4 s | |
| `rappel_aim` | loop, 4 s | hips and legs only, under any weapon clip |
| `rappel_let_go` | 1.7 s, into `skydive_idle` | `hook_off` 0.53, `hands_off` 0.63 |
| `rappel_shot` | 0.9 s, into the ragdoll | `hands_off` 0.17 |

**What the game has to do** (asset contract 0.36, section 14; working example `/rappel.html`, `workbench/src/rappel.ts`)

1. Move the man along `rootPath` in `rappel_hook` and `rappel_let_go`. The same `rappel_hook` serves both doors.
2. Draw the rope from the eye through the left hand and the hook, round his right hip to the right hand, and down. The place in each hand is `ropeGrip`.
3. While he hangs, play `rappel_aim` as the legs under the draw, aim, fire, reload and stow clips you have, for the long guns and the pistol. Turn him about the rope, not about himself. Recoil is yours, as on the ground.
4. Not the rocket launcher on the rope: its tube would hit it.

**Different from the orders:** the hook goes on the rope at his belt while his left hand holds the bar, one hand is up and one down behind him, and the legs are forward and apart. The owner asked for a real rappel; the poses follow the US Army's manual TC 21-24.

**Weight**

| Triangles | Level 0 | 1 | 2 |
|---|---|---|---|
| Piece of rope (0.5 m, or 3 cm in the bends) | 24 | 12 | 6 |
| Fastening / weighted end | 1,184 / 740 | 208 / 68 | |
| Coil | 6,002 | 1,212 | 192 |
| Hook, sling and belt clip | 1,488 | 284 | not drawn |

One material. Textures 512 (colour, normal) and 256 (occlusion, roughness, metal), about 0.8 MB of texture memory; package 0.45 MB. The clip file grew by about 0.2 MB. What kept it down: the plait is in the normal map, the rope is instanced, and shooting from the rope reuses the approved clips.

**Known**

- In the last moment of `rappel_shot` the right upper arm is about 26° past its usual limit. The ragdoll may take over from `hands_off` on.
- When aiming on the rope the lowest spine joint turns about 32° past its usual limit.
- On the test page four men with the helicopter ran at about 56 to 60 frames a second on the desktop computer. Not measured on a MacBook Air, and not tried in the game.
- Aiming with the pistol was measured to be clear of the rope but not seen in the browser.
- The knuckle guard on the glove of `rugged_operator` stretches when the hand is closed. It needs a fix in the character.

**Checked:** validation 53 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. All joins between the clips are within the limits, except that the hard stop and the hit start faster than the check likes (1.9 m/s against 1.5), on purpose. Seen in the browser from the exported files, with the carbine and the launcher on the back.

## 2026-12-30 · Taking a grenade off the vest · in `main`

Job 4.1 in the orders ("Taking a grenade off the vest"). In `main` since 30 December 2026, on the owner's yes. The owner approved the clip the same day.

**What changed:** `grenade_throw` in `animations.male_operator` 1.13.0, for all five characters. The right hand reaches to the grenade on the right side of the vest, closes on it, tugs it loose and brings it out in front, before the pin. It is one clip for the upper body, standing, walking and crouched. Every other clip is unchanged.

| | Before | Now |
|---|---|---|
| Length | 2.1 s | 2.1 s |
| `grenade_spawn` | 0.45 s | **0.333 s** |
| `grenade_pin` | 0.76 s | 0.76 s |
| `grenade_release` | 1.22 s | 1.22 s |

From the pin on the throw is the one approved earlier (within 8 mm).

**What the game has to do** (asset contract 0.35, section 3, Markers)

1. Read `grenade_spawn` from the manifest. If 0.45 s is written in the game's code, change it, or the grenade stays on the vest after the hand has left.
2. At that moment show the grenade in `socket_hand_r` and hide the one at `socket_grenade_r`. The hand is on it then (within 1 mm on `rugged_operator`), so it needs no easing.
3. The characters need no new version: they accept 1.13.0 as they are.

**Weight:** no new meshes, materials or textures (0 triangles, 0 MB of texture memory). The clip package is 1.98 MB, 1 KB more than before.

**Known**

- The grenade (6.4 cm) is smaller than the gloved hand. It is hidden during the grab, and from his right side also while he holds it. From the front it is seen in the hand from about 0.45 s.
- The smoke grenade uses the same clip, so the hand goes to the hand grenade's place and not to the smoke grenade's.
- Seen in the workbench on all five characters, standing. Crouched was seen in Blender only, on `rugged_operator`. Not tried in the game.
- Not from this clip: on `rebel_recon` the dark inside of the hood shows through on the right shoulder in many clips (also `reload_light` and `throw_pack_light`). It needs a fix in the character.

## 2026-12-30 · Throwing a pack with the left hand · in `main`

Job 4.1 in the orders of 30 December. In `main` since 30 December 2026, on the owner's yes. The owner approved the clips the same day, with the medic as described below.

**Clips**, new in `animations.male_operator` 1.12.0, for all five characters. Every other clip is unchanged.

| Clip | In the right hand | Plays on | Length | `pack_take` | `pack_release` |
|---|---|---|---|---|---|
| `throw_pack_medium` | Carbine or grenade launcher | Upper body, standing or walking | 1.8 s | 0.50 s | 1.07 s |
| `throw_pack_light` | Pistol | Upper body, standing or walking | 1.8 s | 0.50 s | 1.07 s |
| `throw_pack_crouch_medium` | Carbine or grenade launcher | Upper body, crouched | 1.8 s | 0.50 s | 1.07 s |
| `throw_pack_crouch_light` | Pistol | Upper body, crouched | 1.8 s | 0.50 s | 1.07 s |
| `throw_pack_prone` | Carbine or grenade launcher | Whole body, lying down | 2.0 s | 0.67 s | 1.23 s |
| `throw_pack_prone_light` | Pistol | Whole body, lying down | 2.0 s | 0.67 s | 1.23 s |

They start and end in `ready_medium`, `ready_light`, `prone_idle` and `prone_idle_light`. Characters are 0.9.5 (`rugged_operator`) and 0.2.5 (the others): only their pairing lists changed.

**What the game has to do** (asset contract 0.33, section 3, "What is carried on the body")

1. At `pack_take`, move the pack from its place to the left hand by its node `hand`, eased over 0.1 s. The same clips serve the medpack and the ammo pack.
2. At `pack_release`, let the pack go forward and a little up. If the clip is broken off before that, nothing is thrown.
3. There is none for the rocket launcher: change to another weapon first.

**Known**

- On `iron_medic` the medical bag hangs where the others have their packs, so the hand passes through the bag when it takes the pack (about 0.4 to 0.6 s). The upper pack is on the rear of the bag and slides farther into the hand.
- Lying down, the thumb points up for a moment after the throw. Crouched, the fingers lie partly over the lower pack while the upper one is taken.
- The playtest in the workbench does not throw packs yet, so the clips are seen in the viewer only.

**Weight.** No new models, materials, meshes or textures. The clip file grew by 115 KB, to 1978 KB, for each player once.

**Checked:** validation 52 packages, 0 errors (one known warning, radio voices); type check, tests and build pass. All six return to their ready pose within 4 mm. With the long gun the left hand sets off at 1.8 m/s, over the check's limit of 1.5; it is the same as `prone_to_crouch_light`, which is approved. Seen in the workbench from the exported files: `throw_pack_medium` on `rugged_operator` and `iron_medic`, `throw_pack_light` with the ammo pack on `rebel_vest`, `throw_pack_prone` on `rugged_operator`, `throw_pack_prone_light` on `iron_medic`. The crouched ones were seen in Blender only. Not tried in the game.

**Also:** the time slider in the workbench now works after a clip has ended.

## 2026-12-29 · Parachute, package 0.3.0 with clips · in `main`

Job 5 in the orders. In `main` since 30 December 2026, on the owner's yes, together with the clips: `equipment.parachute_generic` 0.3.0, contract 0.31 (section 13). The owner approved the [plain shape](parachute/shape.jpg) and the [textures](parachute/textured.jpg) on 29 December, and the package with its levels. The owner approved the clips on 30 December: [the whole jump in the browser](parachute/clips/jump.jpg), [opening](parachute/clips/open.jpg), [hanging and steering](parachute/clips/hang.jpg), [landing](parachute/clips/land.jpg).

![On the characters, in the browser](parachute/ingame.jpg)

**What is in it**

- **Canopy** with lines, risers and handles in one mesh. Same measures as in the game today. Shapes: open, just out of the pack, half open, turning left and right, braking.
- **Pack with harness**, fitted to each of the five characters: packed, and hanging open once the canopy is out.
- **Place for the gun** across the chest, for all five long guns on all five characters. The owner chose this; the launcher is hidden until he has landed.
- **Canopy on the ground:** when he lets go it falls behind him in 2.4 s and stays there, crumpled, about 6 × 5 m and 0.7 m high ([pictures](parachute/clips/ground.jpg)). Not in the orders; the owner wanted it and approved it on 30 December.
- **Colours:** olive and sand, one for each side.
- **Eight clips** on the shared skeleton (`animations.male_operator` 1.11.0, built on 1.10.0; the 95 clips before it keep their names, lengths and markers): falling flat, falling head first, opening (3 s), hanging, turning left, turning right, braking (0.9 s) and landing (2 s, with the canopy let go and the harness thrown off).

**What the game has to do** (working example: `/parachute.html`, `workbench/src/parachute.ts`)

1. Load the canopy once, and the pack only for the characters in the match. Make one material for each side.
2. Bind the pack to the character's bones by name. Swap `harness` for `harness_empty` when the canopy comes out.
3. Hang the canopy at the place in `wearers`, but take its direction from the player's heading. Lean and swing stay the game's.
4. While the pack is worn, hide what is in `harness.hidesSockets`: both guns on the back, and the smoke cans, the middle grenade and the shoulder lamp (contract 0.30). Measured: these get into the pack or its straps. The packs on the thigh stay clear by at least 11 mm.
5. Play the clips as in section 13 of the contract: blend hanging with a turn by how much he steers, start braking about 0.9 s before the ground, and start the landing at the first foot contact. Each clip says which canopy shapes go with it (`canopy` in the animation manifest), so the hands stay on the handles.
6. Follow the markers: `pilot_out` (canopy appears), `canopy_full`, `canopy_release` (canopy goes), `harness_off` (pack goes).
7. At `canopy_release` swap the canopy for `files.ground`, on the ground under him, and run its fall from `ground.fall`. After 2.4 s it lies still. How long it stays is yours; it stops nobody.

**Weight**

| | Near | Middle | Far |
|---|---|---|---|
| Canopy with lines | 3,988 | 1,700 | 324 |
| The same on the ground | 1,793 | 592 | 108 |
| Pack with harness, packed / emptied | 2,694 / 2,360 | 506 / 458 | 200 / 204 |

- One material, two meshes and two draw calls for each man. Textures: 1024, about 3 MB of graphics memory for one side and 1 MB more for both. Package 2.3 MB for all five characters. A canopy on the ground is one draw call and needs no new textures.
- 32 men in the air, 25 to 220 m away: 600,000 triangles with shadows, soldiers and guns included.
- To keep it light: faces against the body are left out, stitches and seams are painted, small buckles and flaps go in the middle level, and far away the lines are flat strips. [Levels at the size where they change](parachute/levels.jpg).

**Checks:** type check, validator tests (with new ones for the parachute, its clips and the canopy on the ground), build. `npm run validate`: 52 packages, 0 errors, 1 known warning (length of the radio voices). Reference reviewer: shape, textures and levels passed. The clips passed in the third round; the review files list the small points left. The rifle's barrel stays out of the thighs in every frame of the opening, hanging, braking and landing, measured with the carbine on `rugged_operator`.

**Missing or not tested**

- In a half turn the pulling hand is up to about 6.5 cm from the handle. At full turn and straight ahead it is on it.
- The canopy on the ground is flat underneath: on rough ground tilt it with the slope.
- Not tried in the game. The frame rate was not measured on a MacBook Air M1.
- The seven new class outfits need a harness fitted when they are ready.

## 2026-12-30 · Throwing a grenade lying down · `feat/prone-throw`

Job 4.1 in the orders. In `main` since 30 December 2026.

**Clips**, new in `animations.male_operator` 1.10.0, for all five characters. Every other clip is unchanged in name, length and markers.

| Clip | Weapon in the left hand | Length |
|---|---|---|
| `grenade_throw_prone` | Carbine or grenade launcher | 2.8 s |
| `grenade_throw_prone_light` | Pistol | 2.8 s |

Both start and end in the first pose of `prone_idle` and `prone_idle_light`. Characters are 0.9.4 (`rugged_operator`) and 0.2.4 (the others): only their pairing lists changed.

| Marker | Time | What the game does |
|---|---|---|
| `attach_hand_l` | 0.30 s | Move the weapon to `socket_hand_l`, keeping its place in the world |
| `grenade_spawn` | 0.70 s | Hide the grenade at `socket_grenade_r`, show one in `socket_hand_r` |
| `grenade_pin` | 1.10 s | Sound only |
| `grenade_release` | 1.70 s | Let the grenade go |
| `attach_grip` | 2.40 s | Move the weapon back to `socket_hand_r`, usual grip |

**What the game has to do** (asset contract 0.32, section 6, "Prone")

1. Two items are in the hands at once: the weapon in the left and the grenade in the right.
2. Play the same clips for the smoke grenade, with the smoke grenade in the hand.
3. There is none for the rocket launcher: change to another weapon first.

**Known**

- The smoke cans hang on the left, but the hand goes to the hand grenade's place on the right.
- With the pistol, the barrel of the rifle on the back may brush the trousers for about two frames on the way down.
- Seen from the front the right hand dangles for a moment after the pin pull. The owner saw this and approved the clip.
- The playtest in the workbench cannot lie down yet, so the clips are seen in the viewer only.

**Weight.** No new models, materials, meshes or textures. The clip file grew by 59 KB, to 1672 KB, for each player once.

**Checked:** validation 51 packages, 0 errors (one known warning, radio voices); type check, tests and build pass; the new clips join `prone_idle` and `prone_idle_light` exactly. Both seen in the workbench from the exported files, on `rugged_operator` and `iron_medic`. Not tried in the game.

## 2026-12-29 · What is carried on the body, and a flashlight · `feat/body-places`

Job 2 in the orders. In `main` since 30 December 2026.

**Models**, all 0.1.0, each with a close-up file for first person:

| Package | What | Size |
|---|---|---|
| `weapon.medpack` | Green pouch with a white cross | 12 × 10 × 4 cm |
| `weapon.ammo_pack` | Three magazines in a sand-coloured carrier with a yellow band | 12 × 9 × 4 cm |
| `weapon.smoke_grenade` | Tall grey can with a yellow band | 5 × 13 cm |
| `weapon.flashlight` | Short lamp with a clamp; the light leaves at `beam` | 7.6 cm |

**Places**, on all five characters and seven guns. Only nodes were added: every mesh, texture, bone and older node in the 24 files is the same as before, and `stowFit` and the clips too.

| Place | Where |
|---|---|
| `socket_pack_l`, `socket_pack_r` | Outside of the left thigh, one above the other. On `iron_medic`: flat on the rear end of his bag, and the thigh below it |
| `socket_grenade_c` | Right side of the vest, behind `socket_grenade_r` |
| `socket_smoke_l`, `socket_smoke_r` | Left flank, behind the grenade |
| `socket_flashlight` | On top of the right shoulder |
| `flashlight` on every gun | Under the barrel |

**Two places are not where the order had them**

- The packs are both on the left thigh: belts and vests are full, and in front they hit the thighs when he crouches or the ground when he lies down.
- The light is on top of the shoulder, not on its front: there the stock goes through it when he aims.

**What the game has to do** (asset contract 0.30, section 3, "What is carried on the body")

1. Put an item's root on its place with no offset, and take it away when it is used.
2. Hold a pack in the left hand by its node `hand`: `pack.root.world = socket_hand_l.world × inverse(hand.local)`. On the ground, turn its +Z up.
3. Hold and throw the smoke grenade as the hand grenade, with `grenade_throw`.
4. Show the flashlight on the gun in the hand or on the shoulder, not on both. A holstered pistol has no room for it.
5. The node `beam` on the shoulder turns with the chest, up to 26° to his right when he aims a long gun. For a light that goes where he looks, take the place from the node and the direction from the aim.

**Known**

- On `iron_medic` the lower pack goes about 2 cm into his own bag while he crawls. Elsewhere what is left is 6 mm at most, against an arm, the head or a gun on the back.
- On the pistol the lamp stands about 3 cm past the muzzle, since the fingers are behind it.
- The items have no holder that stays on the clothes when they are taken. The owner decided on 29 December: the new class outfits get one, these five stay as they are.
- There are no clips yet for taking a pack, a smoke grenade or the centre grenade from its place (jobs 4.1 to 4.3).

**Weight.** Each item is one mesh with one material. Triangles are spent on the outline; stitches, weave, ribs and seams are in the normal map.

| Package | Triangles | Close-up file | Texture memory | Close-up |
|---|---|---|---|---|
| `weapon.medpack` | 1012 | 1012 | 3 MB | 12 MB |
| `weapon.ammo_pack` | 1592 | 1592 | 3 MB | 12 MB |
| `weapon.smoke_grenade` | 855 | 855 | 3 MB | 12 MB |
| `weapon.flashlight` | 792 | 792 | 3 MB | 12 MB |

Texture memory is worked out from the picture sizes at one byte per pixel, not measured in the game. The items have no far level. One of each on 32 soldiers is 136 000 triangles, and 4 draw calls each, so draw them as instances and leave them out beyond about 30 m, where they are a few pixels.

**Checks run:** type check, validator tests and build pass; `npm run validate`: 51 packages, 0 errors and the known warning about the length of the radio voices. `npm run places -- --check`: 25 poses standing, walking, running, crouched, lying and aiming on all five, nothing in the gun in the hand or in the ground. The 24 changed character and gun files compared with `main`: only the new nodes differ. Two reviews, no high or medium finding left (`art/weapons/medpack/reviews`). The workbench was tried in Chrome on `iron_medic`, before the last small changes to places and models. Not tried in the game.

## 2026-12-29 · Transport helicopter, longer and with two rotors, package 0.1.3 · in `main`

In `main` since 29 December, on the owner's yes. **For the owner to look at:** [textures](transport-heli/textured.jpg), [plain shape](transport-heli/shape.jpg). The owner approved the shape. The owner approved the textures on 29 December. The package is there: `vehicle.transport_heli_generic` 0.1.3, four levels ([picture](transport-heli/levels.jpg): levels 0, 2 and 3 from above; the last row is levels 0 and 3 at the size where the game changes over). The burnt-out version is there too: `vehicle.transport_heli_generic_wreck` 0.1.0, three levels ([picture](transport-heli/wreck_textured.jpg), [levels](transport-heli/wreck_levels.jpg)), approved by the owner on 29 December.

**The measures have changed.** The order said to keep them, but the owner asked on 29 December for a longer helicopter with two main rotors and wide side doors for rappelling. This replaces the shape of 26 December.

| | Before | Now |
|---|---|---|
| Body | 15 m | 17.9 m: nose at +7.9, tail at -10.0 |
| Rotors | one of 15.2 m and a tail rotor | two of 14 m, at fwd +5.1 / up 4.55 and fwd -7.9 / up 5.9. 27 m long with the blades |
| Hold | +2.35 to -2.9 | +5.0 to -5.0. Same width, floor and ceiling |
| Ramp | hinge -2.9, edge -5.3 | hinge -5.0, edge -7.4. Same width and slope |
| Guns | fwd 1.35 | fwd 4.0, in windows of their own. Same height and range |
| Side doors | none that move | opening fwd 0.05 to 2.45, from the floor to 2.60 |
| Wheels | main -1.5, nose 3.9 | main -3.6, nose 6.55 |
| Seats | pilot 3.55, gunners 1.35 | pilot 6.20, gunners 4.0. Same height and side |
| Standing places | rows 0.95 m apart from 0.6 | rows 1.3 m apart from 1.9 |

**What the game has to do**

1. **Side doors:** `door_l` and `door_r` are shut at rest and slide 2.42 m along -Z. Open them on the pilot's command, and light `light_side_red_*` or `light_side_green_*`: they are places, not lights.
2. **Ropes:** hang them from `socket_rope_l1`, `l2`, `r1`, `r2`. The men stand at `stand_rope_*`. Rope and clips are not made.
3. **Ramp:** the owner suggests it is always open. Keep `ramp` at -43.5° in the air (level with the floor) and -59.4° on the ground.
4. **Rotors:** `rotor_front` about +Y and `rotor_rear` about -Y, always by the same angle. `main_rotor` and `tail_rotor` are gone.
5. Landing places need about 27 by 14 m.

6. **Door height:** the opening is 1.88 m high. Our soldiers are 1.88 to 1.91 m with a helmet, so a man who stands fully upright brushes the top edge by up to 2.5 cm. Let them duck a little in the side doors. The hold has 2.05 m.

7. **Gunners:** the guns sit low, so a gunner half-kneels at his window: hips on `seat_gunner_*` (0.58 m above the floor), hands on the two grips. [Picture](transport-heli/gunner.jpg). A pose that fits is `seating.gunner_l` in `vehicle.json`. Clips for it are not made.
8. **Wreck:** show it in place of the helicopter, same origin. The side doors, the ramp, two front blades, the left wheel and the whole tail (bone `rotor_rear_tilt`) can fly off: `wreck.loose[]`. Fire and smoke go at `wreck.effects`.

All nodes are in the asset's README.

**Checks**

- Every joint and both doors were moved through their full range: nothing touches. The rotors clear the hull by at least 0.7 m when leaning 6°.
- Pilot and both gunners fit in a test with our soldiers: hands on the controls and grips, nothing inside the walls, eyes behind the sights.
- Way out: side doors 2.40 m wide and 1.88 m high. Over the ramp 2.66 m wide and at least 2.05 m high with the ramp on the ground; 1.73 m with the ramp level in the air. The aisle in the hold is at least 2.03 m high.
- Both packages load in the workbench's viewer at every level. `npm run validate`: 47 packages, 0 errors, 1 known warning (length of the radio voices).
- About 47,000 triangles up close, the wreck 44,000. Vehicle template 1.8.0 (sliding parts, several large rotors); no other vehicle is changed by it.
- Reference reviewer: pass in the second round. One low point is open, the shape of the tail over the ramp; the gun bracket was changed after it.

**Missing or not tested**

- Not loaded in the game, and not flown: the workbench's fly page only knows the attack helicopter.
- The way out is measured, not tried with moving soldiers.
- The gunners were checked with the gun straight out, not turned.

## 2026-12-29 · Car with a machine gun on the roof · in `main`

Job 4 in the orders. In `main` since 29 December, on the owner's yes. `vehicle.patrol_generic` 0.4.0 and `vehicle.patrol_generic_wreck` 0.1.3, contract 0.29.

![The car, the gun and the tyres](pictures/car-gun.jpg)
![The wreck](pictures/car-gun-wreck.jpg)

**New**

- A heavy machine gun of our own design on the turret, worked by the gunner in the ring. Same names as the tank's: `turret` (all round), `mg_yaw` (10° each way), `mg_pitch` (25° up, 10° down), `socket_mg_muzzle`, `hand_mg_l`, `hand_mg_r`.
- Side windows wound down and a clear windscreen, so the people inside are seen and can be hit.
- Tyres that go flat or come off, each wheel on its own.
- The wreck carries the gun, burnt.

| Triangles | LOD0 | LOD1 | LOD2 |
|---|---|---|---|
| Car (with the rubber of all four flat tyres) | 104,987 | 34,548 | 8,618 |
| Wreck | 44,921 | 13,499 | 3,599 |

**What the game has to do**

1. Aim with `turret` and `mg_pitch`; `mg_yaw` can stay at 0. Beyond the limits the gun would go into its shield.
2. Put the gunner on `seat_gunner`, which turns with the turret, and his hands on the two hand nodes. His eyes are 2.32 m up, 0.36 m behind the origin, in line with the sights.
3. Set the scales of `tyre` and `flat` per wheel as in section 10 of the contract. The package starts with whole tyres.
4. Read the seats, hand nodes and the air intake anew: the intake is 15 cm lower and the roof lamps sit further out.

**Not in it:** recoil and a moving belt; a clip for the gunner (he is posed by the hand nodes); sounds.

## 2026-12-29 · Tools and charges, and how he holds them · in `main`

Job 1 in the orders. In `main` since 29 December, on the owner's yes.

**Models**, all version 0.1.0, each with a close-up file for first person:

| Package | What | Size |
|---|---|---|
| `weapon.repair_tool` | Cordless arc torch with a gas bottle | Held like a pistol |
| `weapon.detonator` | Grip with a squeeze lever, guarded button and aerial | Held like a pistol |
| `weapon.breach_pack` | Three canvas blocks on a sticky sheet, for walls and vehicles | 23 × 28 × 9 cm |
| `weapon.proximity_bomb` | Round case on three feet, for the ground | 20 cm across |

**Clips**, in `animations.male_operator` 1.9.0. The 84 older clips are the same as in 1.8.0.

| Clip | What | Seconds |
|---|---|---|
| `ready_repair`, `aim_repair` | Carried low, held up to the work (loops) | 4.0 |
| `use_repair` | Mending (loop), from and to the first pose of `aim_repair` | 3.0 |
| `ready_charge`, `aim_charge` | Pack or bomb in both hands, held out in front (loops) | 4.0 |
| `stick_charge_wall` | The pack onto a wall 0.68 m in front; `charge_stick` 0.73 | 2.33 |
| `stick_charge_ground` | The bomb onto the ground, over the legs of `crouch_idle`; `charge_stick` 0.93 | 2.6 |
| `ready_detonator` | In the right hand (loop) | 4.0 |
| `press_detonator` | One press; `detonate` 0.73 | 1.8 |

**What the game has to do** (asset contract 0.27, section 3, "Tools")

1. Play these on the upper body and take the legs from the clips you have, as with the weapons.
2. **Hold a charge by its node `hand`, not by its origin:** `charge.root.world = socket_hand_r.world × inverse(hand.local)`. The pairing says so with `"handNode": "hand"`. The repair tool and the detonator hang by their origin.
3. At `charge_stick`, take the charge out of the hand and ease it to the clip field `placed` in 0.14 s. The bomb has 24° left to fall then; the pack is in its place.
4. Stand him 0.68 m from the wall for `stick_charge_wall`, or move the hands with IK. The pack sticks with its handle to his right.
5. The placing clips end with empty hands. Start the next item, or `ready_charge` with a new charge, from there.

**Known**

- On a real wall the fingertips and the side of the right fist are a little inside it.
- There are no clips for taking these items out or putting them away, and none for lying down.
- If the repair tool's tip shows past its shield in first person is not known until that view exists.

- Crouched, some items touch him in the carry pose: the detonator goes up to 31 mm into the thigh and the trunk on `rugged_operator` only; the repair tool goes 21 mm into the thigh on `rugged_operator` and 8–10 mm on the others. The pack and the bomb touch nobody.
- The left upper arm goes 3.6° past its limit in `ready_repair` and 2.9° in `stick_charge_wall`.

**Checks run:** type check, validator tests, build, `npm run validate` (45 packages, no errors, one known warning: the length of the radio voices), `npm run blend-check` (every new join and loop is inside the limits, except the fades from a carry pose to its aim pose, which are left out as for the carbine), `npm run hold:check` on all five characters standing and crouched (standing: all clear; crouched: see above), and a comparison with 1.8.0: the 84 older clips are the same. Looked at in the workbench in Chrome on `iron_medic`, before the last small change to his head in `press_detonator` and to the look of the detonator and the repair tool. Not tried in the game.

## Far level of the sentry gun and the anti-tank gun mended

Branch `fix/gun-far-levels`. `emplacement.sentry_generic` and `emplacement.at_gun_generic` 0.1.1, whole and destroyed: the far level (lod2) has its whole barrel again. The game can go back to showing it at the `screenHeightMin` of the manifest, instead of the middle level.

| Far level | Triangles before | Now |
|---|---|---|
| Sentry gun, whole / destroyed | 1,350 / 1,227 | 1,135 / 1,130 |
| Anti-tank gun, whole / destroyed | 1,188 / 1,358 | 1,181 / 1,130 |

The two closer levels are the same files as before. Nodes, joints and sizes did not change. Picture: `docs/guns/far_level.jpg` (full, old far level, new far level). Not tried in the game.

## 2026-12-29 · Pistol lying down · in `main`

In `main` since 29 December. Part of job 6.4 in the orders.

**Done:** `animations.male_operator` 1.8.0 with nine new clips, on top of 1.7.0. No older clip changed.

| Clip | What | Seconds |
|---|---|---|
| `prone_idle_light` | On both elbows, pistol low in both hands (loop) | 4.0 |
| `aim_prone_light` | Chest up, eye behind the sights (loop) | 3.0 |
| `prone_crawl_light` | Crawl at 0.5 m/s, also backwards (loop) | 1.0 |
| `crouch_to_prone_light`, `prone_to_crouch_light` | Down from and up to the crouch, `ready_light` in the arms | 1.4 / 1.33 |
| `reload_prone_light` | Times of `reload_light`; `mag_out` 0.40, `mag_in` 1.65 | 2.1 |
| `fire_prone_light` | One shot, from and to the first pose of `aim_prone_light` | 0.43 |
| `draw_prone_light` | From empty hands to `prone_idle_light`; `attach_hand` 0.60 | 1.5 |
| `stow_prone_light` | The way back; `attach_stow` 0.90 | 1.5 |

**What the game has to do**

1. Use these as the carbine's prone clips when the pistol is in hand. All are full body.
2. For a change of weapon lying down, put the long weapon on its stow socket, then play `draw_prone_light`. There is no clip for putting a long weapon away lying down.
3. If the game makes the pistol's kick in code, leave out `fire_prone_light`, or it kicks twice.

**Known:** the brim of the helmet covers part of his view when he aims, as with the carbine. The neck does not bend further back. It is not seen from outside.

**Small touches in draw and stow:** the pistol crosses the stowed carbine's magazine on one frame, the right sleeve crosses the grenade on the hip, and the holstered pistol crosses the stowed launcher while he lies flat. The hand itself stays clear of both long weapons.

**Size:** the first download of `rugged_operator` with the clips is now 7,173 KB. The owner raised the budget from 7 to 8 MB on 29 December, so that the clips for the class tools fit too.

**Not in it:** the other parts of job 6.4 (placing a charge, detonator, mending, binoculars). They need the tools of job 1.

**Checks run:** type check, validator tests, build, `npm run validate`, `npm run blend-check` (the new clips meet each other exactly; a few joins are over the limit on finger and elbow speed only), and a comparison with 1.7.0: the 75 older clips are the same. Looked at in the workbench in Chrome on `iron_medic`. Not tried in the game.

## 2026-12-29 · Rocket launcher off the shoulder · `feat/rocket-shoulder`

The commit is the newest one on the branch with this report in it. In `main` since 29 December.

**The order named the wrong weapon.** The owner says the fault was the rocket launcher going through the right shoulder. The grenade launcher is fine as it is, so there is no `ready_pump` and the game keeps `ready_medium` for it.

![Aiming, standing and kneeling](pictures/rocket-shoulder.jpg)

**Done:** `animations.male_operator` 1.7.0. In `aim_heavy` the tube lies on top of the shoulder and points level. Before, it was 4 to 7 cm inside the shoulder and pointed 14° up, because the wrist could not reach the angle.

| Deepest contact in `aim_heavy` | Before | Now |
|---|---|---|
| `rugged_operator` | 66 mm | 3 mm |
| `iron_medic` | 66 mm | 3 mm |
| `rebel_vest` | 63 mm | 1 mm |
| `rebel_recon` | 42 mm | 10 mm |
| `rebel_jacket` | 67 mm | 12 mm |

**What the game has to do:** take the new package, nothing else. Names, lengths and markers are the same. If the game turned the launcher down to make up for the 14°, take that away.

Six more clips changed, because they start or end in the aim: `draw_heavy`, `stow_heavy`, `fire_heavy`, `reload_heavy`, `crouch_to_prone_heavy`, `prone_to_crouch_heavy`. The other 68 are the same as in 1.6.0.

**Checks:** type check, validator tests and `npm run validate` pass (41 packages, 0 errors, the known warning about the radio voices). Contact measured on the exported files with the new `npm run hold:check`: standing on all five characters, kneeling on three (the same values as standing).

**Known:** while it is drawn, the tube dips up to 17 mm into the shoulder for a moment as it lands.

**Not done:** no round with the reference reviewer, since the owner asked for a quick fix. Not looked at in the browser workbench or in the game. Walking was not measured on its own.

## 2026-12-28 · Rocket launcher and grenade launcher, in every stance · `feat/launchers`

The commit is the newest one on the branch with this report in it. In `main` since 28 December.

**Done**

- `weapon.launcher_generic` 0.1.3: the finished rocket launcher in place of the blockout. Same hands, shoulder and muzzle; the older clips fit. The nozzle (`breech`) swings up and the rocket (`rocket`) is a part of its own.
- `weapon.grenadier_generic` 0.1.0, new: a pump-action 40 mm grenade launcher, loaded like a shotgun, three rounds. It replaces the shortened rocket launcher.
- `animations.male_operator` 1.6.0, 17 new clips; no older clip changed:

| | Standing and crouching | Lying down |
|---|---|---|
| Rocket launcher | `fire_heavy`, `reload_heavy` | `prone_idle_heavy`, `aim_prone_heavy`, `prone_crawl_heavy`, `crouch_to_prone_heavy`, `prone_to_crouch_heavy`, `fire_prone_heavy`, `reload_prone_heavy` |
| Grenade launcher | `fire_pump`, `reload_shell_start`, `reload_shell_load`, `reload_shell_end` | `fire_prone_pump`, `reload_prone_shell_start`, `_load`, `_end` |

**What the game has to do**

1. **Moving parts.** The clips carry `nodeTracks` and `handItem`: plain numbers for how the pump, the nozzle, the rocket and the rounds move. Apply them each frame to the weapon in hand (asset contract section 6; `updateParts` in `workbench/src/main.ts` is about 25 lines to copy).
2. **Grenade launcher:** its slot is `medium`. Hold, aim, draw, stow and lie down with the clips of the main guns. It may keep its own key.
3. **Loading it:** `reload_shell_start`, then `reload_shell_load` once per round (count it at `round_in`), then `reload_shell_end`. No fade between them. To fire during loading, go to `reload_shell_end` after the round.
4. **Rocket reload:** `reload_heavy` takes 4.7 s, lying down 4.8 s. The launcher goes to the left hand at `attach_hand_l` and back at `attach_grip`, a new marker. Count the rocket at `rocket_home`. Show the `rocket` node only while one is loaded.
5. **Crouching:** play the clips over the crouch legs as you do for the other weapons. There are no separate crouch clips.

**Known:** in the standing aim (`aim_heavy`, unchanged since earlier versions) the tube sits partly inside the right shoulder, up to 4–5 cm; it is hidden in most views.

**Not in it:** the pistol has no lying-down clips, and the other guns have no shooting clip (the game makes their kick).

**Checks run:** type check, validator tests, build, and `npm run validate` (41 packages, 0 errors, the known warning about the radio voices). The parts and the clips were looked at in the workbench in Chrome on Windows. Not measured: performance in the game.

## 2026-12-26 · Radio voices for the bases · `feat/base-voices`

The commit is the newest one on the branch with this report in it. In `main` since 27 December.

**Done:** `sounds.radio` 1.1.0 has eight new lines, all in the voice of the command, with the words from the order.

| Sound | When | Seconds |
|---|---|---|
| `command_base_attack` | The base is attacked | 2.7 |
| `command_base_half` | Half of the guns are left | 2.9 |
| `command_base_low` | Few guns left | 3.2 |
| `command_base_lost` | All guns gone | 5.2 |
| `command_heli_fuel_lost` | Helicopters' depot destroyed | 4.9 |
| `command_vehicle_fuel_lost` | Vehicles' depot destroyed | 4.4 |
| `command_heli_fuel_back` | Helicopters' depot repaired | 3.5 |
| `command_vehicle_fuel_back` | Vehicles' depot repaired | 3.2 |

**Know before you start**

- One wording each. The files of the older lines are untouched.
- The game needs a line for each in `LINES` and `SPOKEN` in `public/js/radio.js`.
- The radio voices are now 353 s by the validator's count, over the budget of 300 s (323 s before). They take 2.9 MB of ogg, just under the 3 MB budget.

**Checks**

- `make.py - check`: 121 files, all pass (loudness, clipping, start, end, length).
- An approved older line, spoken again with this installation, came out the same length and nearly identical, so the voice is the same.
- Type check and tests pass. `npm run validate`: 34 packages, 0 errors, 1 warning (the length above).

**Not tested:** nobody has listened to the new lines yet, and they have not been played in the game.

## 27 December: the bases' guns (orders 6 and the sentry from 7) · `feat/base-guns`

In `main` since 27 December. **`aa_gun_generic` is not approved for the bases:** it comes along unused, and a new one is on its way. The other two are approved. Picture: `docs/pictures/base-guns.jpg` (whole on the left, destroyed on the right).

**Done**

1. `emplacement.aa_gun_generic` (twin barrels), `emplacement.at_gun_generic` (long barrel behind a shield) and `emplacement.sentry_generic` (tripod), all 0.1.0, each whole and destroyed.
2. A new package type, `emplacement`: contract 0.24, section 12. Three still meshes under `foot`, `turn` > `tilt`, one material, so all guns of a kind can be drawn with instances.
3. Marks for the muzzles, the side's lamp, the player's camera, his place on the floor and his hands.

**Know before you start**

- Set `turn.rotation.y = yaw` and `tilt.rotation.x = -pitch`. The ranges are in `joints`.
- A destroyed gun has the same nodes. Swap the meshes and keep the aim. **The sentry is different:** it is tipped over a folded leg, so turn its root and leave `turn` and `tilt` at 0.
- `lamp` is a place, not a light: the game puts the side's colour there.

**Checks**

- Type check, tests, build and integration build pass. `npm run validate`: 37 packages, 0 errors, 1 warning (the known one from `sounds.radio`).
- All three whole guns were turned through their full range in Blender: nothing touches. So was the destroyed anti-tank gun.
- Reference reviewer: all three pass, whole and destroyed, no high or medium finding.
- All three load in the workbench.

**Missing or not tested**

- Not loaded in the game or in a separate scene, and nothing measured on an M1.
- No clip yet for a person at the gun; the hands' marks are there for it.
- The far level is about 1,000 to 2,100 triangles, because the texture seams stop it going lower.
- The destroyed anti-air gun's torn metal brushes its cradle above 67° of tilt.
- Low findings are in each gun's `reviews/` folder.

## 2026-12-27 · Iron Medic · `feat/iron-medic`

In `main` since 29 December, on the owner's yes. **For the owner to look at:** [picture](class-looks/iron-medic-3d.jpg). In `main` since 27 December.

**Done**

1. `character.iron_medic` 0.1.0: the soldier with the medic's outfit from the approved drawing. Bag at the left hip, two dressing pouches,
   tourniquets and shears on the vest, helmet with lamp. White crosses on green, no red cross. Nothing on the back.
2. Same skeleton, sockets, clips, `helmet` node and `stowFit` as the others. Two materials. 38,267 triangles near, 11,854 far.
3. Character template 1.10.0 with the outfit style `iron`, for the other classes of this side. Contract 0.23.

**Texture memory** (calculated for 8 bits per pixel with mipmaps, not measured on a Mac)

| | Near | Far |
|---|---|---|
| Skin, shared with `character.rugged_operator` | 12.6 MB | 0.4 MB |
| The medic's own sheet | 8.4 MB | 0.4 MB |

The skin images are the operator's own, byte for byte, so load them once: use the hash or the image name to find them. Each further look on
this skin then costs 8.4 MB near. Ten looks that all shared this skin would be about 97 MB; without sharing about 210 MB. The rebels have their own skins.

**Checks**

- Type check, tests and build pass. `npm run validate`: 35 packages, 0 errors, 1 warning, the known one from `sounds.radio`.
- In the workbench: idle, walk, run, sprint, crouch and crawl, with carbine, launcher, pistol and grenades stowed.
- Reference reviewer: pass in the third round. Five low findings are in the asset's `reviews/`.

**Missing or not tested**

- Not loaded in the game. The bag was not checked in vehicle seats: it hangs about 10 cm below the seat line.
- Nothing measured on an M1.

## 2026-12-26 · Tank wreck · `feat/vehicle-tank`

`vehicle.tank_generic_wreck` 0.1.0 is finished. Tank and wreck are in `main` since 27 December. The commit the game is pinned to is untouched.

![The tank, its wreck, and the wreck with its parts thrown off](images/tank_and_wreck.jpg)

| Level | Triangles | File | Use while its share of the screen height is over |
|---|---|---|---|
| 0 | 43,691 | 1.7 MB | 0.30 |
| 1 | 14,642 | 0.6 MB | 0.09 |
| 2 | 3,799 | 0.2 MB | below that |

- One material and one mesh. Textures 1024, on the last level 512.
- Same origin, scale and bones as the tank: hide one, show the other in the same frame.
- The turret is off its ring and lies across the hull. The right track is snapped and lies on the ground.
- Eight loose parts with mass and box in the manifest: `turret` (11 t; the gun and the loader's hatch go with it), `hatch_loader`, `hatch_driver`, `plate_r1`, `plate_r4`, `plate_l0`, `wheel_r1`, `wheel_r2`. You choose whether the turret flies off.
- The wreck has its own `collision` boxes for hull, turret and gun, since the turret has moved. Leave out `turret` and `gun` once the turret is thrown.
- `effects` gives five places for fire and smoke.
- The snapped track is shaped for flat ground. It sinks in or hangs a little on uneven ground.
- To try it: `/tank.html`, key B.

**Checks:** 36 packages with 0 errors and 1 warning (the radio voices' length, known before), type check, tests and build pass. Blown up in Chrome at levels 0 and 2, with and without thrown parts. Frame rate not measured.

## 2026-12-26 · Tank: notes for the game · `feat/vehicle-tank`

The game is pinned to 8214da6. `vehicle.tank_generic` 0.1.0 is the same package now. It is in `main` since 27 December.

**Package** (`art/vehicles/tank_generic/export/`; the manifest has every number below)

| Level | Triangles | File | Texture memory, compressed | Use while its share of the screen height is over |
|---|---|---|---|---|
| 0 | 99,196 | 2.6 MB | 8.4 MB | 0.30 |
| 1 | 34,986 | 0.8 MB | 1.7 MB | 0.09 |
| 2 | 7,898 | 0.3 MB | 0.4 MB | 0.03 |
| 3 | 1,479 | 0.1 MB | 0.1 MB | below that |

- One material. Levels 0 and 1 have two meshes, since the tracks have shape keys; levels 2 and 3 have one. Colour is 2048, normal and the shared
  roughness/metal map 1024. The memory figures assume BC7 or ASTC 4x4 with mipmaps, and are calculated, not measured.
- Size: 9.69 m long with the gun, 3.68 m wide, 4.19 m high with the aerials. The hull box is 7.0 x 3.5 m.
- Origin on the ground, halfway between the first and last road wheel. Ahead is +z, left is +x. 104 bones.

**Moving parts**

| Part | Bone | Limits |
|---|---|---|
| Turret | `turret` | all round, 40 degrees a second suggested |
| Gun | `gun` | -18 (muzzle up) to 8 (down); down only to 4 while the turret points between 145 and 215 |
| Recoil | `gun_barrel` | 0.38 m back |
| Machine gun | `mg_yaw`, `mg_pitch` | all round; -35 (up) to 10 |
| Commander's sight | `sight_commander` | all round |
| Radar | `radar_dish` | all round, 12 turns a minute |
| Hatches | `hatch_driver`, `hatch_loader`, `hatch_commander` | driver's swings sideways to -105; the others lift to -100 and -92 |

- **Muzzles:** `socket_muzzle` (main gun), `socket_coax` (gun beside it), `socket_mg_muzzle`. Smoke launchers: `socket_smoke_l`, `socket_smoke_r`.
- **Seats:** `seat_driver` drives and is hidden inside; `seat_gunner` is hidden; `seat_commander` is seen in the hatch. Each has an `entry_*` node on the ground
  and a hatch. The gunner uses the loader's hatch.
- **Tracks:** `vehicle.tracks[]`, 87 links a side, pitch 0.162 m, six road wheels a side with 0.22 m up and 0.10 m down. The links roll with shape keys on levels
  0 and 1. `workbench/src/vehicle/tank.ts` shows how to play them.
- **Radar mast:** `radar` is the part that can be shot off: 26 kg, with its own box in `breakable[]`.
- **Collision:** three boxes, on `body`, `turret` and `gun`. The last two follow their bones.
- **Swaying parts:** aerials, flaps, boxes and the radar mast are in `secondary[]`.
- **Fire and dust:** `socket_fire_engine`, `socket_exhaust`, `socket_dust_l`, `socket_dust_r`.

**Known faults**

- The aerials are gone at about 100 m, where they are thinner than a pixel. The running gear looks a little harsher there.
- A faint pale line on the turret roof.
- No clips for getting in, sitting or getting out, and the commander's sitting pose is not tried with a character.

**What may still change:** textures, small details, triangle counts and the suggested driving numbers. Bone names, origin and collision are meant to stay.

**Checks:** on 8214da6: 35 packages, 0 errors, 1 warning (the known one from `sounds.radio`); type check, tests and build pass.

**Not tested:** in the game, on an M1, or with crew in the seats. The last changes to the detail levels were compared by the author, not by the reviewer.

## 2026-12-26 · Three class guns, and weapons that lie against the back · `feat/class-guns`

The commit is the newest one on the branch with this report in it. Waiting for the owner's approval to merge.

**Done**

1. `weapon.smg_generic` (medic), `weapon.lmg_generic` (support) and `weapon.marksman_generic` (recon), all 0.1.0, medium slot.
   Under 8,000 triangles for other players, under 16,000 in first person, about 5 MB each with both levels.
2. Grip, support hand, magazine, stock and sight line are where the carbine has them, so the carbine's pairing and clips serve
   all of them. No new clips to load.
3. Every gun has its sight on the node `optic`; the machine gun has folded legs on `bipod`.
4. `stowFit` in every character's manifest: a small transform per gun that lays it against that character's back, and the
   pistol inside its holster. `character.rugged_operator` 0.8.2 and the rebels 0.1.1 differ from before only in the manifest.

**Know before you start**

- To use `stowFit`, set it as the local transform of the stowed gun. Fade it out in a draw clip before the first `attach_hand*`
  marker, and in for 0.3 s after `attach_stow` (contract 0.21, section 3). Without it everything works as before.
- The machine gun has no reload of its own yet: in `reload_medium` the left hand sinks into the box.
- The recon's rifle fires single shots and loads itself: no bolt clip.
- The game decides zoom, reticle, damage and rate of fire.

**Checks**

- Type check, tests, build and integration build pass.
- `npm run validate`: 34 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- In the workbench: all three guns aimed, reloaded and stowed on the operator and the jacket rebel; draws of the carbine and the launcher
  on the jacket rebel; the pistol in the holster on all four characters.
- Reference reviewer: all three guns pass in shape and textures, no high or medium finding.

**Missing or not tested**

- Not loaded in the game or in a separate scene. Nothing measured on an M1.
- Prone, vehicles and the first-person view were not checked with the new guns. The long ones reach low on the leg when stowed.
- Low findings are in each gun's `reviews/` folder.

## 2026-12-25 · The three rebels · `feat/rebels`

The commit is the newest one on the branch with this report in it. `main` is merged in. The owner approved it and it is in
`main`.

**Done**

1. `character.rebel_vest`, `character.rebel_jacket` and `character.rebel_recon`, all 0.1.0, about 38,000 to 39,500 triangles near and
   11,000 to 11,600 far. Two materials each.
2. The vest and jacket are rebuilt. Hide the node `helmet` when a hit knocks it off: under it is a whole head with cropped
   hair, near and far. The recon wears no helmet.
3. Character template 1.9.1.

**Know before you start**

- They use the operator's skeleton, sockets and clips (`animations.male_operator` 1.5.0).
- A rebel has the nodes `body`, `clothing` and, with a helmet, `helmet`. There is no hair node to switch. Contract 0.20.
- Rifle and launcher stand a little off the back.

**Checks**

- Type check, tests, build and integration build pass.
- `npm run validate`: 31 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- The bare heads were checked in the workbench from the front, side, back and above, near and far.
- Reference reviewer: all three pass, no high or medium finding.

**Missing or not tested**

- Not loaded in the game or in a separate scene. Nothing measured on an M1.
- The recon was not rebuilt with template 1.9.1. It has no helmet, so the main change does not touch it.
- `npm run publish:packages` was not run: it stops at the strict warning.
- Small open findings are in `art/characters/rebel_recon/reviews/`.

## 2026-12-25 · Attack helicopter and its wreck · `feat/vehicle-helicopter`

The commit is the newest one on the branch with this report in it. `main` is merged in. The owner approved it and it is in `main`.

**Done**

1. `vehicle.attack_heli_generic` 0.1.0, unchanged since the last push: four detail levels, about 3 MB.
2. `vehicle.attack_heli_generic_wreck` 0.1.0: 42,153 / 13,998 / 3,695 triangles, one draw call, 2.3 MB. Same origin and bones as the intact one, so swap them in the same frame.
3. Nine loose parts with mass and physics box: both canopies, two rotor blades, three rocket pods, the right wheel and the whole tail.
4. Two resting poses, five points for fire and smoke, and its own collision boxes.
5. `/fly.html` in the workbench: B shoots it down, on the ground or in the air.
6. Vehicle template 1.4.0 with shared wreck tools. The truck's package did not change.

**Know before you start**

- The contract's vehicle section is now version 0.19. A helicopter wreck has no `wheelbase` and `track`; use its `collision` boxes.
- The tail leaves on the `tail_rotor` bone.
- The two blades that stay on were shaped for flat ground.
- The game adds the fire and smoke, and the fall from the air. The workbench only shows a simple drop.

**Checks**

- Type check, tests, build, integration build and `vehicle-check` pass.
- `npm run validate`: 28 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- The swap was tested in Chrome on the ground and from 25 m, with all three levels of the wreck on the ground.
- Reference reviewer: shape PASS in pass 3, textures PASS in pass 4. One small paint change and a missing wheel in LOD2 were fixed after that and checked by the author only.

**Missing or not tested**

- Not loaded in the game or in a separate scene. Nothing measured on an M1.
- `npm run publish:packages` was not run: it stops at the strict warning.
- One 1024 texture covers 13 m, so the wreck looks soft from close by.
- No clips for getting in, sitting or getting out.

## 2026-12-25 · Houses · `feat/buildings`

The commit is the newest one on the branch with this report in it. `main` is merged in.

**Done**

1. The missing blocks, and `floor` and `rail` in the game's sizes. The outside steps come in five flights and the gate has a ramp.
2. The table, `table.json` in the package. Proved with all 19 houses of the village as `shared/build.js` (3f2b77a) makes them: `/houses.html?set=game`.
3. Far versions of all 47 blocks. A wall has 30 triangles, a window 66, a roof block 12.
4. The package `building.village` 1.0.0 in `art/buildings/village/export/`, 10.3 MB, with contract section 11, validator and publishing.
5. The notes: [village-houses.md](village-houses.md).

**Know before you start**

- The village with shadows is 289,000 to 426,000 triangles from the ground, with every house drawn. The room left in the picture was about 290,000. The game's
  own culling should bring it down; measure it.
- The near material is dear, mostly for its computed noise. Start with `HOUSE_LEAN` on the M1. Nothing was measured on an M1.
- 120 to 160 draw calls, because near, far and shadow are separate meshes per block.
- Subtract the house's ground level from the height the weathering uses.

**Checks**

- Type check, tests and build pass.
- `npm run validate`: 26 packages, 0 errors, 1 warning. `--strict` fails on that warning, the known one from `sounds.radio`.
- Review by the reference reviewer: pass 1 one medium finding, fixed; pass 2 PASS.

**Missing or not tested**

- The package has not been loaded in the game or in a separate scene, and `npm run publish:packages` was not run: it stops at the strict warning.
- The advice for the game's broken shapes is untested.
- The switch at 30 m was compared in still pictures, not in motion.
- The drop of the land under the test houses is made up.
- Cut pieces and the trial wall: not started, as ordered.
