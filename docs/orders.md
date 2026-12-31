# Orders from the game

Written by the Game03Coordinator session, 2026-12-31. Replaces the list from 30 December.

**How this works.** This file on `main` is always the current list, and it is the only way orders come: there are no messages between the sessions. Pull `main` before you start and
again before each job. Work only when the owner says so in your session: assets are made at night, not during the day.
Read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, one job at a time, each on a branch of its own, and push after each.

**Answer in `docs/reports.md`** on your own branch: what is done, the commit, checks run and their results, what is missing, and questions to the game. The coordinator reads it on GitHub.
Merge into `main` only on the owner's yes. Where a job says **show the owner**, put the pictures in the report and go on with the next job that does not depend on the answer.

**Taken by the game since the last list:** the grappling hook, taking breach pack, bomb and repair tool from the leg, in through a window with the breaking glass, and the parachute with its harness are all in the game (workbench 9d4cb90). The game takes swimming and diving next. Thank you.

## Always: keep it light

The game must hold 60 frames a second on a MacBook Air M1 with 32 soldiers. Its busiest picture may have 1.7 million triangles in all, land, houses and shadows included.

- The budgets in the asset contract are ceilings, not targets. Go as low as you can without the owner seeing a difference in the game: spend triangles on the outline and on what is seen up close, and put bolts,
  seams, vents and the like in the normal map.
- The second and third levels matter most, since most things are seen from some way off. The change between two levels must not be noticed.
- Few materials and few meshes: every one costs a draw call for each thing on the screen.
- Leave out what is never seen, such as undersides and closed insides.
- Write in each report: triangles for every level, materials, meshes and texture memory, and what you did to keep them down.

## Now

The order is the owner's, of 31 December.

### 1. Boats

- **Amphibious transport:** done and approved, with its wreck. Carries people, has one machine gun, and drives on land too. Thank you.
- **Attack boat** (on `feat/attack-boat`): works like the tank, but on water. A turret with two barrels, and a machine gun. With its wreck, as for the amphibious transport.

### 2. A place for the flashlight on the chest

`socket_flashlight_l` on all ten characters: on the left of the chest, by the strap and clear of the collar, facing ahead. The game places it by itself until then.

### 3. A real hand grenade

In place of the first stand-in, which is one flat, light colour without a texture. It hangs on the vest and is seen up close in the hand. Same size, origin and sockets as now.

### 4. Grappling hook: aiming to the left (`grapple_aim_l`)

The owner tried the hook in the game. Aiming left, "the arm is barely moving".

- **Now:** the pistol points the right way (87 degrees left), but the right arm stays bent across the chest and the torso hardly turns.
- **Wanted:** torso and head turn left, and the right arm reaches out across the body with the pistol well clear of the chest. Seen from behind it should read as clearly as `grapple_aim_r` does.
- **Keep:** the same length and `aimDirection`, and the left hand on the rope at the same `ropeGrip` and `ropeAhead`.
- **Check the middle:** straight at the wall the game mixes `_r` and `_l`. If that looks odd with the new pose, add a `grapple_aim_ahead` as well.

### 5. Grenade launcher closer to the rebel Assault's back

Stowed, it stands off his back. Bring it in with that outfit's `stowFit`, without it going into the body or the pack when he runs and crouches.

### 6. Animations the game waits for

For the shared skeleton, in this order:

1. **Everything else lying down.** The game cannot finish lying down without these: stick on a charge, press the detonator, mend, look through the binoculars; the long gun onto the back and from it; taking the tools out and putting them away.
2. **Vehicles:** getting in, sitting and getting out of helicopter, tank and boats; jumping out of a car at speed.
3. Reload for `lmg_generic` (it borrows `reload_medium`, which does not suit its ammo box); stairs for treads of 26 cm.

### 7. Anti-air gun of the bases

Dark twin barrels in a dome that turns with them, like an observatory's. `feat/heavy-aa-gun` is only a reference. Plain shape first, **show the owner**, and wait for a yes before the finished model.

### 8. Heat-seeking launcher

A shoulder launcher against helicopters. Low priority: only when everything above is done or waits for an answer. Plain shape first, **show the owner**.

## Later, in no fixed order

- The knuckle guard on the glove of `rugged_operator` stretches when the hand is closed.
- Drone that drops bombs, binoculars, flare gun. More trees and ground textures.
- Buildings and furniture for the bases. The look on `feat/base-buildings` was **not** approved; the game has a new layout in grey, and new orders come when it is time.

## Not yet

- Fuel drop: not tried in the game yet.
- Planned for much later, so that you know of them: a short-barrelled shotgun as another sidearm, motocross bikes, horses. No work on these until the game has tried them and they are ordered here.
- The transport plane is fine as it is. Cut pieces of house blocks.
