# Orders from the game

Written by the Game03Coordinator session, 2026-12-29. Replaces the list from 26 December.

**How this works.** This file on `main` is always the current list, and it is the only way orders come: there are no messages between the sessions. Pull `main` before you start and
again before each job. Work only when the owner says so in your session: assets are made at night, not during the day.
Read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, one job at a time, each on a branch of its own, and push after each.

**Answer in `docs/reports.md`** on your own branch: what is done, the commit, checks run and their results, what is missing, and questions to the game. The coordinator reads it on GitHub.
Merge into `main` only on the owner's yes. Where a job says **show the owner**, put the pictures in the report and go on with the next job that does not depend on the answer.

**Taken by the game since the last list:** tank wreck, Iron Medic, anti-tank gun, sentry gun, base radio voices. The launchers with their 17 clips are in the game too. Thank you.

## Now

### First: the grenade launcher in the hands (a fault the owner saw in the game)

Standing idle with `grenadier_generic`, its stock goes through the right shoulder and it points too high. The game plays the rifle's clips for it (`ready_medium` idle, `aim_medium` aiming), since it has
none of its own. Make an idle clip for it, `ready_pump`: upper body only, looped, as long as `ready_medium` (3 s), stock clear of the shoulder and vest, muzzle low and ahead, left hand on the pump.
Check it on every character we have, standing, crouched and walking, and check `aim_medium` with the launcher too: if that also cuts in, make `aim_pump`. If the cause is instead the weapon's grip or
the length of its stock, correct that and say so in the report, since then the game needs no new clip.

### 1. The tools in the hands, with their clips

Finish `feat/class-tools` (f7536e0, review findings open): repair tool, breach pack, detonator, proximity bomb. Real-world size, small enough for one hand, the breach pack about 9 cm thick.
Then their clips, since the game holds them today as he carries things: hold and aim standing and crouched (moving, the legs come from the clips we have), sticking a charge on a wall or on the
ground, pressing the detonator, and mending with the repair tool (loop). The owner asked for a better hold for the breach pack and the proximity bomb in particular.

### 2. What is carried on the body, and a flashlight

Everyone shall see how much a soldier has left, so each thing has a place of its own on the body and is taken away when it is used.

| Thing | Models | Places on the body |
|---|---|---|
| Medpack and ammo pack | In the hand and lying on the ground, told apart at a glance by shape and colour. White cross on green, no red cross | Two, reached with the **left** hand while the right one keeps the weapon: `socket_pack_l`, `socket_pack_r` |
| Hand grenade | We have it | Three on the vest, reached with the **right** hand: `socket_grenade_l`, `socket_grenade_r` as now, and `socket_grenade_c` |
| Smoke grenade | New, told from the hand grenade at a glance | Two: `socket_smoke_l`, `socket_smoke_r` |
| Flashlight | New: one body that fits under a gun's barrel and on the front of the right shoulder. A node `beam` where the light leaves. Today there is only a light | `socket_flashlight` on the shoulder, and a place on every gun |

Put the places on all characters we have (`rugged_operator`, `iron_medic`, the three rebels) and keep their other nodes, clips and `stowFit` as they are. Nothing on the back.
They must not cut into the gun when aiming, or into the ground lying down. If a place does not work, choose a better one, keep the name and say so.

### 3. Transport helicopter

Finish `feat/transport-heli` (a1ee2e6): the owner approved the shape. Left: textures, detail levels and the wreck. The game flies it today as grey blocks, so keep the measures, the ramp, the door guns and
the places in the hold as they are on the branch, and name in the report every node the game needs. **Show the owner** the textured one.

### 4. Car with a machine gun on the roof

Finish `feat/car-crew` (89d6661), then add a machine gun with its mount on the roof, fired by one of the riders: gun and mount as parts of their own that turn and tilt, a node where the bullets leave, and room for
the one who stands or sits at it. Plain shape of gun and mount first, **show the owner**, then textures, detail levels and wreck.

### 5. The other class outfits

The second round of drawings (`feat/class-looks`, 075e009) is approved: build them, with the places from job 2 built in. In this order: Rebel Assault, Rebel Medic, Iron Support, Rebel Support, Iron Engineer,
Rebel Engineer, Iron Recon. Iron Assault stays `rugged_operator`, and the rebel Recon `rebel_recon`.

- One at a time. **Show the owner** each before beginning the next; while you wait, go on with jobs 6 and 7.
- No wrench on the Engineers. Nothing on the back, no red cross, a scarf only on the rebel Recon. The drawings are the last word on the rest.
- As `iron_medic`: same skeleton, sockets, clips, `helmet` node and `stowFit`, two materials, no more triangles than today, skin images shared byte for byte. Write the texture memory in the report.
- With them: the hair on `rugged_operator` shines too much in the sun, and the dark patch on `rebel_vest`'s right shoulder must not come back.

### 6. Clips

In this order, for the shared skeleton:

1. **Throwing a pack with the left hand:** it takes one from the body and throws it a short way, while the right hand keeps the gun. Upper body only, standing, crouched and lying down.
2. **Taking a grenade off the vest:** `grenade_throw` as now, but the right hand visibly takes it from its place. Also lying down.
3. **Shooting when downed:** only the pistol, with one hand, from the lying pose of `downed_ground` or `downed_elbow`: draw, aim (up, down and to the sides), fire, reload, and back to lying.
4. **Everything else lying down:** draw, aim, fire and reload the pistol; stick on a charge, press the detonator, mend, look through the binoculars.
5. **Vehicles:** getting in, sitting and getting out of helicopter and tank; jumping out of a car at speed.
6. Reload for `lmg_generic` (it borrows `reload_medium`, which does not suit its ammo box); stairs for treads of 26 cm.

### 7. Parachute

Made in code today. Canopy with lines, folded pack with harness worn on the body, and clips: falling, opening, steering left and right, landing. The canopy is seen from below by the one who hangs in it, and from far
off by everyone, up to 32 at once in the first wave, so it needs light far levels.

### Small fix, any time

The far level (lod2) of `sentry_generic` and `at_gun_generic`, whole and destroyed, has lost half its barrels. The game shows the middle level instead, which costs triangles.

## Later, in no fixed order

- Anti-air gun of the bases: dark twin barrels in a dome that turns with them, like an observatory's. `feat/heavy-aa-gun` is only a reference. Plain shape first, **show the owner**.
- Buildings and furniture for the bases. The look on `feat/base-buildings` was **not** approved; the game has a new layout in grey, and new orders come when it is time.
- Drone that drops bombs, binoculars, flare gun. More trees and ground textures.

## Not yet

- Fuel drop and rappel clips: not tried in the game yet.
- Planned for much later, so that you know of them: a short-barrelled shotgun as another sidearm, swimming and diving, motocross bikes, a transport boat with a machine gun,
  an attack boat, horses. No work on these until the game has tried them and they are ordered here.
- The transport plane is fine as it is. Cut pieces of house blocks.
