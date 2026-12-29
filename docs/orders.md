# Orders from the game

Written by the Game03Coordinator session, 2026-12-29. Replaces the list from 26 December.

**How this works.** This file on `main` is always the current list, and it is the only way orders come: there are no messages between the sessions. Pull `main` before you start and
again before each job. Work only when the owner says so in your session: assets are made at night, not during the day.
Read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, one job at a time, each on a branch of its own, and push after each.

**Answer in `docs/reports.md`** on your own branch: what is done, the commit, checks run and their results, what is missing, and questions to the game. The coordinator reads it on GitHub.
Merge into `main` only on the owner's yes. Where a job says **show the owner**, put the pictures in the report and go on with the next job that does not depend on the answer.

**Taken by the game since the last list:** tank wreck, Iron Medic, anti-tank gun, sentry gun, base radio voices. The launchers with their 17 clips are in the game too. The rocket launcher's new hold
(`animations.male_operator` 1.7.0) is being put in now; there is no need of a `ready_pump`.
Next the game takes the pistol lying down (1.8.0), the far levels of the sentry and anti-tank guns (0.1.1), the tools and charges with their clips (1.9.0), and
after that the car with its roof gun (0.4.0). Thank you.

## Always: keep it light

The game must hold 60 frames a second on a MacBook Air M1 with 32 soldiers. Its busiest picture may have 1.7 million triangles in all, land, houses and shadows included.

- The budgets in the asset contract are ceilings, not targets. Go as low as you can without the owner seeing a difference in the game: spend triangles on the outline and on what is seen up close, and put bolts,
  seams, vents and the like in the normal map.
- The second and third levels matter most, since most things are seen from some way off. The change between two levels must not be noticed.
- Few materials and few meshes: every one costs a draw call for each thing on the screen.
- Leave out what is never seen, such as undersides and closed insides.
- Write in each report: triangles for every level, materials, meshes and texture memory, and what you did to keep them down.

## Now

### 1. Transport helicopter

`feat/transport-heli` (98d7003): shape and textures approved, the wreck is painted and has passed its review. Left: export the wreck and write the report, then ask the owner for the merge into `main`.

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

### 3. The other class outfits

The second round of drawings (`feat/class-looks`, 075e009) is approved: build them, with the places from job 2 built in. In this order: Rebel Assault, Rebel Medic, Iron Support, Rebel Support, Iron Engineer,
Rebel Engineer, Iron Recon. Iron Assault stays `rugged_operator`, and the rebel Recon `rebel_recon`.

- One at a time. **Show the owner** each before beginning the next; while you wait, go on with jobs 4 and 5.
- No wrench on the Engineers. Nothing on the back, no red cross, a scarf only on the rebel Recon. The drawings are the last word on the rest.
- As `iron_medic`: same skeleton, sockets, clips, `helmet` node and `stowFit`, two materials, no more triangles than today, skin images shared byte for byte. Write the texture memory in the report.
- With them: the hair on `rugged_operator` shines too much in the sun, and the dark patch on `rebel_vest`'s right shoulder must not come back.

### 4. Clips

In this order, for the shared skeleton:

1. **Throwing a grenade lying down** (the owner wants this first): the right hand takes it from its place on the vest, he rises on the left elbow, throws, and is back in `prone_idle`. The same for the smoke
   grenade. The left hand keeps the long gun, and there is one for the pistol too. Today he has to get up to a crouch for it. Markers as in `grenade_throw`.
2. **Throwing a pack with the left hand:** it takes one from the body and throws it a short way, while the right hand keeps the gun. Upper body only, standing, crouched and lying down.
3. **Taking a grenade off the vest:** `grenade_throw` as now, but the right hand visibly takes it from its place. Standing and crouched (lying down is number 1).
4. **Shooting when downed:** only the pistol, with one hand, from the lying pose of `downed_ground` or `downed_elbow`: draw, aim (up, down and to the sides), fire, reload, and back to lying.
5. **Everything else lying down:** the pistol is done (1.8.0); stick on a charge, press the detonator, mend, look through the binoculars.
   Also putting the long gun on the back and taking it from there, lying down, and taking the four tools out and putting them away, standing and crouched: the game has no clips for these.
6. **Vehicles:** getting in, sitting and getting out of helicopter and tank; jumping out of a car at speed.
7. Reload for `lmg_generic` (it borrows `reload_medium`, which does not suit its ammo box); stairs for treads of 26 cm.

### 5. Parachute

Made in code today. Canopy with lines, folded pack with harness worn on the body, and clips: falling, opening, steering left and right, landing. The canopy is seen from below by the one who hangs in it, and from far
off by everyone, up to 32 at once in the first wave, so it needs light far levels.

## Later, in no fixed order

- Anti-air gun of the bases: dark twin barrels in a dome that turns with them, like an observatory's. `feat/heavy-aa-gun` is only a reference. Plain shape first, **show the owner**.
- Buildings and furniture for the bases. The look on `feat/base-buildings` was **not** approved; the game has a new layout in grey, and new orders come when it is time.
- Drone that drops bombs, binoculars, flare gun. More trees and ground textures.

## Not yet

- Fuel drop and rappel clips: not tried in the game yet.
- Planned for much later, so that you know of them: a short-barrelled shotgun as another sidearm, swimming and diving, motocross bikes, a transport boat with a machine gun,
  an attack boat, horses. No work on these until the game has tried them and they are ordered here.
- The transport plane is fine as it is. Cut pieces of house blocks.
