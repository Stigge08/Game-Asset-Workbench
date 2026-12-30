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

Pin exact references such as `character.rugged_operator@0.7.0` and the animation package it names, `animations.male_operator@1.0.0` (see `integration/packages.json`). A published version never changes. A new version means re-testing what you use from it (asset contract §2 says what may change within a compatible version).

## 2. Load

Use a glTF loader with meshopt and KTX2 (Basis) support. In three.js:

```ts
const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
const loader = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
const m = await (await fetch(`${base}manifest.json`)).json();
const lods = await Promise.all(m.files.lods.map((l) => loader.loadAsync(base + l.file)));
// Clips live in the body class's animation package (contract 0.9), shared by every character of the
// class: pin a version inside m.animations.versions and load it once.
const animBase = `./packages/${m.animations.id}/1.0.0/`;
const a = await (await fetch(`${animBase}manifest.json`)).json();          // a.clips: loop, speeds, markers, …
const clips = new Map((await loader.loadAsync(animBase + a.files.animations)).animations.map((c) => [c.name, c]));   // before play
// The second clip file (contract 0.38): vehicles, parachute, rope. Do not wait for it.
const later = a.files.animationsLater ? loader.loadAsync(animBase + a.files.animationsLater)
  .then((g) => g.animations.forEach((c) => clips.set(c.name, c))) : Promise.resolve();
```

- One animation package drives every character of a body class: load it once and play its clips on each character's mixer (they bind by bone name). Each entry of `a.clips` says in `file` which of the two files its clip is in. Before a clip from the second one, check that it is in the map, and wait with boarding, jumping or the rope if it is not.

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
| `attach_hand_r` / `attach_hand_l` (`draw_heavy`, `stow_heavy`) | `socket_hand_r.attach(item)` / `socket_hand_l.attach(item)`, keeping its world transform; the next marker moves it on (the other hand the same way, `attach_hand` or `attach_stow` as usual) |
| `grenade_spawn` / `grenade_release` | show the grenade in the hand / hand it to your projectile code |
| `grenade_pin` | pin-pull sound and effect (presentation only) |
| `foot_l_down` / `foot_r_down` | footstep sounds and effects |
| `takeoff` (jump_start) | start the ballistic part of the jump |
| `hand_l_down` (vault_medium) | hand-on-obstacle sound and dust |
| `downed_elbow` (downed_recover) | effort sound as the elbow takes the weight |
| `hand_l_down`, `prone_down` (crouch_to_prone), `hand_l_down`, `foot_l_down` (prone_to_crouch), `elbow_r_down`, `elbow_l_down` (prone_crawl) | hand, body, step and cloth sounds, dust |
| `hand_l_down`, `knee_down`, `foot_l_down`, `foot_r_down` (downed_get_up) | hand, knee, step and cloth sounds, effort |
| `knee_down`, `hands_on`, `hands_off` (revive_other_*) | knee and cloth sounds; start and end of the work on the casualty |

## 5. Hit reactions

`hitRegions` maps bones to regions. A region `r` has the additive clip `hit_<r>` (`additive: true`, `referenceFrame: 0`) when the package ships one. `animations.male_operator` 1.0.0 (used by `character.rugged_operator` 0.7.0) has none for `leg_l` and `leg_r` yet, so play `hit_torso` for them. Layer the clip over whatever is playing:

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
- Prone (carbine in hand): from `crouch_idle` with `ready_medium` on the upper body, play `crouch_to_prone`, then loop `prone_idle`; cross-fade 0.15-0.2 s to `aim_prone_medium`, `prone_crawl` or `reload_prone_medium` and back; `prone_to_crouch` gets up. These are full-body clips: do not layer them over other legs. Move `prone_crawl` at its `referenceSpeed` (0.5 m/s), or play it backwards to crawl back. On a slope, tilt the whole body to the ground about the origin.
- Downed after a ragdoll: when the character is killed, switch to your ragdoll. About 3 s later, cross-fade from the settled ragdoll pose to the first frame of `downed_recover` over its `blendIn` (0.4 s), play it once, then loop `downed_wave` until the game revives or finishes the character. Revived: play `downed_get_up` once, starting 0.3 s after the helper's `revive_other_exit` with the helper moved back to 0.90 m, then `idle`. `startPose: "supine"` means the clip expects the pelvis facing up.
- `referenceSpeed` (locomotion): the speed the clip was authored for, in m/s. Scale playback by `actualSpeed / referenceSpeed` within reason, or blend between walk and run.

## 7. LODs

`files.lods[n].screenHeightMin` is the smallest screen-height fraction at which that LOD should still be used. LOD0 is used down to 0.25 of the viewport height, which is about 9 m at a 45° vertical FOV, and LOD1 below that. Both LODs share the skeleton and every clip. Keep one mixer per LOD root, and copy the action times across on a switch. LOD1 has no normal maps.

Measured on an M1 in headless Chrome with 24 character–rifle pairs walking (see [release-checks.md](release-checks.md)): LOD1 cuts triangles by 63% and GPU time by 22%. It does not change CPU time or draw calls, because animation and draw calls dominate the CPU cost. You choose the thresholds and the animation update rate.

## Vehicles

[integration/src/vehicle.ts](../integration/src/vehicle.ts) is a complete example that uses only the published package. The rules are in the asset contract, section 10.

1. Load `files.lods`. All LODs share the bone names; pose the visible one.
2. Move `root` with your chassis body. For each corner, turn your physics' suspension compression and steer angle into the pose in *Posing a corner*, then resolve `links` so that coils, rods and shafts follow.
3. Open doors and hood, turn the turret and run the wipers through `joints`: rotate the bone about its `axis`, inside the limits.
4. Run `secondary` for the parts that sway (antennas, mirrors, tow shackles, cans, spare wheel, cargo). It is presentation only; skip it for far vehicles.
5. Repaint with `files.paintSchemes`.

`vehicle.tuning` holds starting values. Your physics owns the driving.

## 8. Ragdoll (draft)

`files.ragdoll` is a draft collider and joint profile (shapes in bone-local frames, masses, limits). It is for inspection and a first mapping only. Verify all physics in the game.

## 9. Upgrading from character 0.6.0 (contract 0.8) to 0.7.0 (contract 0.9)

From 0.7.0 the clips no longer ship inside the character package. They live in the animation package of its body class, `animations.male_operator`, which every character of that class shares. This means one clip download serves every character of the class, and a new clip batch updates only the animation package.

**Unchanged.** Clip names and the clip count (37), durations, markers, `referenceSpeed`, `travel`, `traversal` (with `entryDistance`), `stairs`, `startPose` and `blendIn`. Bone and socket names, the skeleton (so the legs and upper-body split at `spine_01` works as before), LOD files, `meshNodes`, `removable`, `hitRegions`, the ragdoll profile, and `pairings` (still in the character; their `clips` name clips of the animation package). The clip file itself is byte-identical to 0.6.0's `rugged_operator_anims.glb`; only its name changed, to `male_operator_anims.glb`.

**Changed.**

| In 0.6.0 | From 0.7.0 |
|---|---|
| `character.files.animations` | `animations.files.animations` in the animation package |
| `character.clips` | `animations.clips` |
| One pin: `character.rugged_operator@0.6.0` | Two pins: `character.rugged_operator@0.7.0` and `animations.male_operator@1.0.0`. The animation version must satisfy `character.animations.versions` (`^1.0.0`) |
| — | New character fields: `animations` (`id`, `versions`), `bodyClass`, `template` |

**Loader change** (three.js; the full version is in [integration/src/main.ts](../integration/src/main.ts)):

```ts
const pkg = (id: string, v: string) => `./packages/${id}/${v}/`;
const m = await (await fetch(pkg('character.rugged_operator', '0.7.0') + 'manifest.json')).json();
// was: const clips = (await loader.loadAsync(base + m.files.animations)).animations; info from m.clips
const aBase = pkg(m.animations.id, '1.0.0');            // your pin; check it against m.animations.versions
const a = await (await fetch(aBase + 'manifest.json')).json();
const clips = (await loader.loadAsync(aBase + a.files.animations)).animations;
const clipInfo = (name: string) => a.clips.find((c) => c.name === name);
```

Load the animation package once and play its clips on every character of the class (`AnimationMixer` binds by bone name).

**Test change.** Compare names, durations, markers, travel and speeds against `a.clips` instead of `m.clips`. The values are the same as in 0.6.0, so tests that passed on 0.6.0 pass unchanged after this one switch.

**Later clip batches** (sprint, strafes and more) arrive as new versions of `animations.male_operator` (1.1.0, 1.2.0, …), all inside the character's `^1.0.0`. Existing clips keep their names and timing. Update the animation pin; the character pin stays.

## 10. Clip batch 1: animations 1.1.0 (contract 0.10)

`animations.male_operator` 1.1.0 adds eight clips. The 37 clips of 1.0.0 keep their names, timing and markers. Character 0.7.1 only adds `ready_light` to the pistol pairing (and so names `^1.1.0`); 0.7.0 also works with 1.1.0, since `^1.0.0` accepts it.

| Clip | `moveDirection` | `referenceSpeed` | Up to 1.5× |
|---|---|---|---|
| `sprint` | forward | 5.2 m/s | 7.8 m/s |
| `walk_back` | backward | 0.97 m/s | 1.46 m/s |
| `run_back` | backward | 2.5 m/s | 3.75 m/s |
| `walk_strafe_l`, `walk_strafe_r` | left, right | 0.93 m/s | 1.40 m/s |
| `run_strafe_l`, `run_strafe_r` | left, right | 2.4 m/s | 3.6 m/s |
| `ready_light` | — | held pistol low ready (loop) | — |

The backward and sideways clips are slower than forward because people move that way; the last column shows that each still reaches the game's 1.4 and 3.5 m/s within the 1.5× playback limit. Every loop starts on `foot_l_down`, so carry the normalized time over when changing direction.

**Move the entity** by `moveDirection` at the clip's speed; the character keeps facing forward. For diagonals, blend the two neighbouring clips (for example `walk` and `walk_strafe_l`) by the movement angle and keep their normalized times equal.

**Under a weapon.** Play the legs (everything outside `spine_01`'s subtree) from the locomotion clip and the upper body (`spine_01` and below) from the weapon clip. Then set `spine_01` so the upper body keeps the rotation the weapon clip gave it, whatever the legs' pelvis does:

```ts
// Local rotation of a bone in a clip at time t; the bone's rest rotation if the clip has no track for it.
const sample = (clip: THREE.AnimationClip, bone: string, t: number, rest: THREE.Quaternion) => {
  const tr = clip.tracks.find((k) => k.name === `${bone}.quaternion`);
  return tr ? new THREE.Quaternion().fromArray(new THREE.QuaternionLinearInterpolant(tr.times, tr.values, 4, new Float32Array(4)).evaluate(t)) : rest.clone();
};
mixer.update(dt);                                   // legs action and upper-body action
// spine_01 = legs pelvis^-1 x weapon-clip pelvis x weapon-clip spine_01 (write it every frame)
spine.quaternion.copy(pelvis.quaternion.clone().invert()
  .multiply(sample(aimClip, 'pelvis', upper.time, restPelvis))
  .multiply(sample(aimClip, 'spine_01', upper.time, restSpine)));
```

`restPelvis` and `restSpine` are the bones' rotations in the unanimated character (read them once after loading). Write `spine_01` every frame: three.js writes a bone only when its clip value changes, so a held (constant) weapon pose is not rewritten by the mixer.

Without this step the weapon swings with the legs: the weapon clips are authored over their own, partly bladed, stance (the carbine aim turns the hips about 20° to the right), so over square legs the carbine points about 20° left, and the pelvis turn and tilt of the gait move it further. That includes `walk` and `run`. With it, the muzzle aims exactly as in the weapon clip, and the upper body still moves with the pelvis height and sway. [integration/src/main.ts](../integration/src/main.ts) checks this for every locomotion clip.
