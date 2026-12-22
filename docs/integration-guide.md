# Integration guide

How a game loads and uses a published package. The conventions themselves (units, axes, sockets, clip fields, markers, budgets) are in [asset-contract.md](asset-contract.md); every published package version carries a copy of both files. [integration/src/main.ts](../integration/src/main.ts) is a complete, working example in three.js, and every snippet below comes from it.

## 1. Where packages live

```text
release/
  index.json                                  versions and latest per package id
  packages/<id>/<version>/
    manifest.json                             the only entry point; read it first
    *.glb, *_ragdoll.json                     files the manifest lists
    asset-contract.md, integration-guide.md   the conventions this version follows
    SHA256SUMS                                checksums of the runtime files
```

Pin exact references such as `character.rugged_operator@0.7.0` and the animation package it names, `animations.male_operator@0.1.0` (see `integration/packages.json`). A published version never changes. A new version means re-testing what you use from it (asset contract §2 says what may change within a compatible version).

## 2. Load

Use a glTF loader with meshopt and KTX2 (Basis) support. In three.js:

```ts
const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
const loader = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
const m = await (await fetch(`${base}manifest.json`)).json();
const lods = await Promise.all(m.files.lods.map((l) => loader.loadAsync(base + l.file)));
// Clips live in the body class's animation package (contract 0.9), shared by every character of the
// class: pin a version inside m.animations.versions and load it once.
const animBase = `./packages/${m.animations.id}/0.1.0/`;
const a = await (await fetch(`${animBase}manifest.json`)).json();          // a.clips: loop, speeds, markers, …
const clips = (await loader.loadAsync(animBase + a.files.animations)).animations;   // one file, every clip
```

- One animation package drives every character of a body class: load it once and play its clips on each character's mixer (they bind by bone name).

- Units are metres, +Y is up and the character faces +Z. The origin is between the feet, on the floor.
- Hide the `defaultHidden` nodes (the bare-head `hair`). Each `removable` entry names the node to toggle and the hair variant to show.
- Rotation keys are normalized int16 (`KHR_mesh_quantization`). A clip has no channel for a property that stays at its rest value, so your player must fall back to the rest pose for those. three.js does this.
- To clone a skinned character, use `SkeletonUtils.clone`, because `Object3D.clone` does not rebind skeletons.
- Set `frustumCulled = false` on the character's skinned meshes, or refresh their bounds each frame (`computeBoundingSphere()`). three.js keeps the bounds of the first pose drawn. The helmet's bounds stay at head height when the character lies down, so a close camera culls the helmet and headset.

## 3. Attach a weapon

The weapon's origin is its grip. Attach it to the socket the pairing names, with an identity transform:

```ts
const pairing = m.pairings.find((p) => p.with === rifle.id);      // check rifle.version against pairing.versions
character.getObjectByName(pairing.handSocket).add(rifleScene);    // offset: null means no offset
```

A stowed item goes on `pairing.stowSockets[0]` in the same way. In a held clip, the support hand (`socket_hand_l`) lands on the weapon's `supportNode`: the integration check measures the gap at 0 mm in `aim_medium`.

## 4. Markers

Markers are presentation cues in clip seconds (`clips[].markers` in the animation package). Fire them when the action time crosses them. The game decides the outcome (ammunition, reload completion), not the marker.

| Marker | Do this |
|---|---|
| `mag_out` | `socket_hand_l.attach(magazine)`, keeping its world transform |
| `mag_in` | put the magazine back under its original parent, with its original local transform |
| `attach_hand` / `attach_stow` | move the item between the hand socket and its stow socket |
| `attach_hand_l` (`draw_heavy`, `stow_heavy`) | `socket_hand_l.attach(item)`, keeping its world transform; the next `attach_hand` or `attach_stow` moves it on as usual |
| `grenade_spawn` / `grenade_release` | show the grenade in the hand / hand it to your projectile code |
| `grenade_pin` | pin-pull sound and effect (presentation only) |
| `foot_l_down` / `foot_r_down` | footstep sounds and effects |
| `takeoff` (jump_start) | start the ballistic part of the jump |
| `hand_l_down` (vault_medium) | hand-on-obstacle sound and dust |
| `downed_elbow` (downed_recover) | effort sound as the elbow takes the weight |

## 5. Hit reactions

`hitRegions` maps bones to regions. A region `r` has the additive clip `hit_<r>` (`additive: true`, `referenceFrame: 0`). Layer it over whatever is playing:

```ts
const region = Object.entries(m.hitRegions).find(([, bones]) => bones.includes(hitBone))[0];
const add = THREE.AnimationUtils.makeClipAdditive(clip(`hit_${region}`).clone(), 0, undefined, 30);
const a = mixer.clipAction(add, undefined, THREE.AdditiveAnimationBlendMode);
a.setLoop(THREE.LoopOnce, 1); a.reset().play();
```

The reaction peaks at about 0.07 s and is back to zero by 0.55 s. It reads over walk and run alike, so no cross-fade is needed.

## 6. Turns, traversal and held poses

- `turnDeg` (turn clips): the root stays still. When the clip ends, rotate the entity by `turnDeg` (+ is to the left, about +Y), then continue with an untransformed clip.
- `travel` (traversal clips such as `vault_low`): when the clip ends, move the entity by `travel.forward` / `left` / `up` in its own frame. Start the clip `traversal.entryDistance` from an obstacle of `traversal.obstacleHeight` × `obstacleDepth`. See [traversal-testbed.md](traversal-testbed.md).
- `holdLastFrame` (`downed`): clamp the action at its last frame.
- `stairs` (`stairs_up`, `stairs_down`): move the entity along the stair pitch line at `referenceSpeed` and start the loop `stairs.entryDistance` before the first riser (up) or nosing (down). From a walk, switch at phase 0.8 of both cycles (start the stair loop at 0.8 of its duration, 0.2 × `stepsPerCycle` × `going` further back), leave it at the same phase after the last step, and blend the root height over the crossfade. The workbench testbed's `stairs` scenario does exactly this. The clips fit the contract's stair standard (rise 0.175, going 0.28); other stairs need foot IK in the game. See asset-contract section 6.
- Crouch: play `stand_to_crouch`, then loop `crouch_idle` or `crouch_walk` (move at its `referenceSpeed`), and `crouch_to_stand` to get up. The helmet stays under 1.30 m, so a 1.35 m clearance fits.
- Downed after a ragdoll: when the character is killed, switch to your ragdoll. About 3 s later, cross-fade from the settled ragdoll pose to the first frame of `downed_recover` over its `blendIn` (0.4 s), play it once, then loop `downed_wave` until the game revives or finishes the character. `startPose: "supine"` means the clip expects the pelvis facing up.
- `referenceSpeed` (locomotion): the speed the clip was authored for, in m/s. Scale playback by `actualSpeed / referenceSpeed` within reason, or blend between walk and run.

## 7. LODs

`files.lods[n].screenHeightMin` is the smallest screen-height fraction at which that LOD should still be used. LOD0 is used down to 0.25 of the viewport height, which is about 9 m at a 45° vertical FOV, and LOD1 below that. Both LODs share the skeleton and every clip. Keep one mixer per LOD root, and copy the action times across on a switch. LOD1 has no normal maps.

Measured on an M1 in headless Chrome with 24 character–rifle pairs walking (see [release-checks.md](release-checks.md)): LOD1 cuts triangles by 63% and GPU time by 22%. It does not change CPU time or draw calls, because animation and draw calls dominate the CPU cost. You choose the thresholds and the animation update rate.

## 8. Ragdoll (draft)

`files.ragdoll` is a draft collider and joint profile (shapes in bone-local frames, masses, limits). It is for inspection and a first mapping only. Verify all physics in the game.
