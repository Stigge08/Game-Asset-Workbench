# Building a game with these assets

Recommendations for the online browser game that uses the packages from this repo. The conventions are in [asset-contract.md](asset-contract.md), and the loading and marker details are in [integration-guide.md](integration-guide.md). This document covers how to structure the game around them.

Two working references live in this repo:

- [integration/src/main.ts](../integration/src/main.ts) loads a published release with no workbench code. Start the game's asset loader from it.
- [workbench/src/playtest.ts](../workbench/src/playtest.ts) is a playable character controller on the shipped clips ([playtest.md](playtest.md)). Start the game's animation and loadout code from it. Its movement, collision and damage are stand-ins.

## 1. Who owns what

| The packages provide | The game owns |
|---|---|
| Meshes, LODs, skeleton, sockets | Spawning, visibility, LOD thresholds |
| Clips with reference speeds, travel, stair and traversal dimensions | Movement, collision, traversal eligibility, foot IK |
| Markers (presentation cues) | Reload completion, ammunition, throw timing, damage, death |
| Pairings: which item fits which socket and clips | The equipped item, inventory, network state |
| Hit regions and a draft ragdoll profile | Hit detection, physics, ragdolls |
| Removable gear nodes | When gear comes off, and the loose prop's physics |

Keep that line in code: animation and markers never decide an outcome. A client that misses a marker, for example in a background tab, must still end up in the right game state.

## 2. Stack

All free, and in line with this repo's tools rule. Check each licence when you add it.

| Part | Recommendation | Licence |
|---|---|---|
| Language and build | TypeScript and Vite, as here | Apache-2.0, MIT |
| Rendering | three.js with WebGL 2, the same loaders as the workbench (GLTFLoader, KTX2Loader, MeshoptDecoder) | MIT |
| Physics | Rapier (`@dimforge/rapier3d-compat`): kinematic character controller, ray casts and ragdolls, on the client and the server | Apache-2.0 |
| Server | Node.js with `ws` (WebSocket) to start. Move to uWebSockets.js if you need more connections per process. | MIT; Apache-2.0 |
| Rooms and matchmaking (optional) | Colyseus, if you would rather not write rooms yourself | MIT |
| Unreliable transport (later) | WebTransport or WebRTC data channels (for example geckos.io) for position snapshots. Not every target browser supports WebTransport yet, so keep WebSocket as the fallback. | — ; BSD-3-Clause |

Start with one reliable WebSocket per client. Unreliable transport only pays off when packet loss shows up in testing.

## 3. Code structure

One module per concern, with the asset contract as the boundary:

```text
game/
  assets/      manifest loader, pinned versions, cache, clone per character
  character/   animation layers, gait selection, aim offset, marker dispatch
  loadout/     item state machine (draw, stow, held, reload, throw) driven by markers
  movement/    kinematic capsule, ground, steps, stairs, traversal approach
  combat/      fire, hit detection, damage (server-authoritative)
  net/         snapshots, prediction, interpolation, lag compensation
  fx/          tracers, impacts, sound, all triggered by markers or game events
  levels/      geometry built to the traversal standards (contract section 8)
```

### Assets

- Pin exact package versions, as `integration/packages.json` does, and check each pairing's `versions` range at load. Treat a new package version as a change to test, not as an automatic update.
- Serve `release/packages/<id>/<version>/` with long-lived immutable caching. A version never changes, so its URL can be cached for good.
- Parse each GLB once, then clone it per character with `SkeletonUtils.clone`. Clones share geometry, materials and textures.
- Host the Basis transcoder and the meshopt decoder on the game's own origin, as the workbench does under `/basis/`.
- Preload the packages a match needs while players are in the lobby. The character package with its clips is about 7 MB (contract §7 allows 8 MB).

### Character animation

Copy the layering from the playtest:

1. **Base layer**: locomotion, plus jump, fall and land, crouch, stairs, turns and traversal. When an item is in hand, use a lower-body copy of each clip (bones from `pelvis` down).
2. **Upper layer**: the loadout clips (draw, stow, held pose, reload, throw), using an upper-body copy (`spine_01` up). With nothing in hand, the base layer plays the full body.
3. **Additive layer**: `hit_*` reactions on top (contract §6).
4. **Procedural aim offset** after the mixer: turn `spine_01` to `spine_03` toward the aim yaw and pitch, shared about 30/35/35%. Put back the mixer's spine pose before the next `mixer.update`. three.js writes a bone only when its blended value changes, so on a held pose the offset would otherwise add up every frame.

Rules that keep motion clean:

- Scale gait playback by `speed / referenceSpeed`, clamped to about 0.55–1.5. Outside that range, switch gait.
- Gaits start on `foot_l_down`, so keep the phase when switching between walk, run and crouch walk (`newTime = oldTime / oldDuration × newDuration`).
- Drive the stair clips from position, not time: phase = (distance along the flight + `entryDistance`) / (`stepsPerCycle` × `going`). The feet stay on the treads at any speed, and the entity rides the pitch line.
- Entering a flight, start at whichever of the two half-cycle phases puts the nearer foot first. Each step repeats with the feet swapped, so the walk before it needs at most a quarter-cycle correction. Game03 does this and keeps the feet within about 7 cm of the treads at walk, run and sprint.
- For traversal, detect a matching obstacle ahead. Start the clip once it is within `entryDistance` plus a small margin (Game03 uses 0.35 m while Space is held), and blend the body to the entry point, square on, over about 0.3 s. Play the clip with the entity still, and move the entity by `travel` at the end.
- Fire markers when an action's time crosses them, on each client, for presentation only.

### Loadout

Model the in-hand item as a small state machine, as `updateWeapons` in the playtest does:

- `want` is what the player asked for and `equipped` is what is in hand. When they differ, stow, then draw.
- Move item meshes between sockets on `attach_hand`, `attach_stow`, `attach_hand_r` and `attach_hand_l`, and the magazine on `mag_out` and `mag_in`.
- The server decides when a reload completes and what ammunition is left. The client plays the clip and shows the server's numbers.

## 4. Networking

Make the server authoritative from the first prototype. Adding authority later means rewriting movement and combat.

- **Tick:** simulate movement and combat on the server at a fixed rate, 30 Hz or more (Game03's shared simulation runs at 60 Hz). Send snapshots at 20–30 Hz.
- **Your own character:** predict movement on the client with the same movement code as the server, and reconcile when a snapshot disagrees.
- **Other characters:** interpolate about 100 ms behind the newest snapshot.
- **Replicate state, not bones:** position, velocity, body yaw, aim yaw and pitch, stance, the equipped and wanted slot, and the current action (id and start tick). Each client derives the clips from that, so animation costs no bandwidth.
- **Hits:** the server rewinds hitboxes to the shooter's view time (lag compensation) and decides the hit. Start with simple server capsules (head sphere, torso and limb capsules from the ragdoll profile in the rest pose). Use posed bone hitboxes only if play shows the difference matters. The animations file has no meshes or textures, so evaluating clips on the server in Node is feasible, but prove it with a spike first.
- **Checks:** validate fire rate, reload timing and movement speed on the server against the clip durations and reference speeds in the animation package's manifest.

## 5. Movement and levels

Build levels to the traversal standards, so that the clips line up without correction:

| Feature | Standard (contract section 8) |
|---|---|
| Stairs | rise 0.175 m, going 0.28 m, at least 1.0 m wide, flat landings |
| Low obstacle | 0.50 m high, 0.25 m deep: `vault_low` (walk), `vault_low_run` |
| Medium obstacle | 1.00 m high, 0.30 m deep: `vault_medium` |
| Crouch gap | 1.35 m clearance (the crouched helmet stays below 1.30 m) |

- **Capsule:** radius 0.3 m. Standing height 1.86 m with the helmet; crouched 1.3 m, which fits the 1.35 m crouch gap.
- **Step height:** 0.4 m without a clip, so stairs, kerbs and the uneven-ground fixtures play as locomotion. The 0.5 m low obstacle stays a vault.
- **Shared numbers:** the playtest uses Game03's movement, input and camera values. [playtest.md](playtest.md), *Shared with Game03*, lists them.
- **Off the standard:** other stairs and steps need foot IK, a game-side job. Use the testbed's `stair_steep` and `shallow_step` fixtures to tune it.
- **Greybox first:** block out every map with the testbed fixture dimensions before any art. The workbench testbed shows how each one plays.

## 6. Performance

Measured on an Apple M1 in headless Chrome ([release-checks.md](release-checks.md)): 24 walking character–rifle pairs cost 3.2 ms CPU and 7.8 ms GPU per frame at LOD0; 96 pairs cost 15.3 ms CPU. Each pair takes about 33 draw calls, and draw calls plus animation dominate the CPU cost.

- **Visible characters:** plan for about 24 at full quality on a mid-range device, and measure on your real targets before fixing match sizes.
- **Draw calls:** merge each final weapon's static parts into one mesh, keeping the moving parts (magazine, charging handle, slide) separate. The rifle blockout alone has 21 meshes.
- **Animation LOD:** update distant characters' mixers at a lower rate (every second or fourth frame), and skip their aim offset and additive layers.
- **Mesh LOD:** use `screenHeightMin` from the manifest. LOD1 cuts triangles by 63% and GPU time by 22–32%.
- **Culling:** instead of `frustumCulled = false`, give each skinned mesh a fixed, generous `boundingSphere` (about 1.2 m radius around the pelvis), so that off-screen characters are still culled.
- **Shadows:** one shadow-casting sun with a shadow box that follows the camera, as in the playtest.

## 7. First person

AGENTS.md requires every character and item to work in both views. Until the first-person assets exist, ship third person only. To add first person:

1. Define the camera socket and first-person conventions in the asset contract.
2. Have the humanoid template cut arms-only meshes from each character's outfit, on the shared skeleton.
3. Author the first-person clip set in the same pipeline.

Weapons use one model in both views, with a close-up detail level for first person. The game shows the arms-only mesh and the held item to the local player, and the full character to everyone else.

## 8. Asset requests from the playtest

The playtest found these gaps. They are asset work for this repo, roughly in the order a shooter needs them:

1. Leg hit reactions `hit_leg_l` and `hit_leg_r`: `hitRegions` lists the legs, but no clips exist.
2. Strafe and backpedal clips for aiming while moving: walk left, right and back; later a run set.
3. Aim up and down poses per weapon slot, to replace or refine the procedural spine pitch.
4. The loose helmet prop that the contract describes for removable gear.
5. First-person arms and clips (section 7).
6. Stair clips authored for about 0.95 m/s or faster. Game03 caps stairs at 0.95 m/s (owner's decision), so the 0.47 and 0.51 m/s clips play at about 2× and 1.9× (Game03's suggestion).
7. The deferred traversal clips: mantle, high vault, ladder.

## 9. Suggested build order

1. **Greybox and movement:** the server-authoritative capsule on testbed-standard geometry, one character, client prediction.
2. **Animation:** the layers from section 3, driven by replicated state; two clients see each other move.
3. **Loadout and combat:** rifle and pistol, hitscan with lag compensation, hit reactions, downed state.
4. **Traversal, grenades and the launcher.**
5. **Performance pass** on target devices with a full match load, then LODs and animation LOD tuned.
6. **First person**, once the assets exist.

At each step, load only published packages, as the integration scene does, so that the game never depends on workbench code.
