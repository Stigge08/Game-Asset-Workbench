# Orders from the game

Written by the Game03Coordinator session, 2026-12-30. Replaces the list from 29 December.

**How this works.** This file on `main` is always the current list, and it is the only way orders come: there are no messages between the sessions. Pull `main` before you start and
again before each job. Work only when the owner says so in your session: assets are made at night, not during the day.
Read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, one job at a time, each on a branch of its own, and push after each.

**Answer in `docs/reports.md`** on your own branch: what is done, the commit, checks run and their results, what is missing, and questions to the game. The coordinator reads it on GitHub.
Merge into `main` only on the owner's yes. Where a job says **show the owner**, put the pictures in the report and go on with the next job that does not depend on the answer.

**Taken by the game since the last list:** the rocket launcher's hold, the pistol lying down, the far levels of the sentry and anti-tank guns, the tools and charges, and the car with its roof gun and flat tyres.
The transport helicopter (0.2.0), all seven class outfits, what is carried on the body with the flashlight, and the throws for grenades and packs are in the game too. Next the game takes the rappelling. Thank you.

## Always: keep it light

The game must hold 60 frames a second on a MacBook Air M1 with 32 soldiers. Its busiest picture may have 1.7 million triangles in all, land, houses and shadows included.

- The budgets in the asset contract are ceilings, not targets. Go as low as you can without the owner seeing a difference in the game: spend triangles on the outline and on what is seen up close, and put bolts,
  seams, vents and the like in the normal map.
- The second and third levels matter most, since most things are seen from some way off. The change between two levels must not be noticed.
- Few materials and few meshes: every one costs a draw call for each thing on the screen.
- Leave out what is never seen, such as undersides and closed insides.
- Write in each report: triangles for every level, materials, meshes and texture memory, and what you did to keep them down.

## Now

### Done since the morning, thank you

The parachute, rappelling (`animations.male_operator` 1.14.0), taking the grenade off the vest, and all seven class outfits are in `main`. The outfits and the grenade are in the game; rappelling is next, then the parachute.

### 1. Shooting when downed

`feat/downed-pistol` (46a6f35): finish it and ask the owner for the merge.

### 2. Splitting the clips into two files

Your own suggestion, and the owner said yes (30 December). The heaviest soldier with all clips is at 7.8 MB of the 8 MB allowed, so this comes before any new clips. The limit stays as it is for what loads first.

- **First file, needed before one can play:** walking, running, crouching, lying down, jumping and the vaults (the coming window vault too), weapons, reloading, grenades, packs, tools and charges, being hit, going down, shooting when downed, helping up.
- **Second file, fetched in the background right after:** rappelling, parachute, vehicle seats and getting in and out, and the coming grapple hook, swimming and diving.
- If a clip seems to belong in the other file, move it and say why in the report.
- Same skeleton, clip names, markers and lengths as now: no clip may change by being moved. The manifest says which file each clip is in.
- The game takes both files in one update, together with its own change. Until then it stays on the version it has, so nothing there breaks.
- Write in the report: the size of each file, the new total for the heaviest soldier before play and after, how much room is left in each, and what the game must change to read them.

### 3. Grapple hook

The owner orders this directly in your session (30 December): a hook every soldier has, to get up on roofs and in at windows. It comes on the rappel branch. In the report, please write for the game: what the clips are called and their markers, how he hangs from
and climbs the rope, how the hook flies and what it holds on to, the highest wall and the smallest window they are made for, and how he gets over the edge of a roof and over a window sill.

How it plays (owner, 30 December): the player climbs up and down the rope as he likes and can stop anywhere on it. Stopped, he can use his gun. So besides the throw and the top, it needs:

- climbing up and climbing down as loops, with the feet against the wall; write the speed in m/s each is made for.
- stopping from either, hanging still with the feet on the wall, and going on again.
- hanging still with the gun: taking it in hand, aiming, firing, reloading and putting it back. Use the `rappel_*` clips again wherever they fit against a wall.
- letting go, and being shot off the rope.

### 4. Vaulting in through a window

The owner wants this (30 December), for windows low enough that the hook makes no sense. The game starts it with the jump key. Animations only, for the shared skeleton.

- The village's window: sill 1.0 m over the floor, opening 1.2 m wide and 1.25 m high (1.0 to 2.25 m), in the outer wall of the kit (`art/buildings/village`). `vault_medium` clears a wall of 1.0 m, but was made for one with nothing above it:
  here head, back, helmet and the gun on the back must stay under the top of the opening, and elbows and gun inside its sides.
- `vault_window`: from standing or walking. `vault_window_run`: from running, quick and in one movement. Both work in and out, end on the feet, and flow into walking or running.
- As for the other vaults, write in the report: length, travel, the speed it is made for, how far from the wall it starts, and what is in the hands. Rifle in hand all the way, as in `vault_medium`, is best if it looks right.
- Check with the largest of the seven outfits. **Show the owner** a film against the real window block.

### 5. Swimming and diving

The owner wants this early (30 December). The game cannot swim yet, so nothing there waits for it: speeds are ours to propose. Animations only, for the shared skeleton. No new models.

**How it plays:** in deep water the gun and tools are put away by themselves, and come back when he gets out. He swims slowly as a rule and does the crawl stroke when he sprints. Crouch dives.

Loops stay in place; write in the report the speed in m/s that each stroke is made for, so that hands and water match, and where the surface lies on the body.

1. `swim_enter`: from wading, he leans forward into the first stroke. The game puts the gun on the back or in the holster before it.
2. `swim_idle`: treading water, head and shoulders up, looking round.
3. `swim_slow`: loop, breaststroke, head above the water. Also backwards and to the sides if turning the body does not look right.
4. `swim_fast`: loop, front crawl, breathing to one side.
5. `dive_down`: from the surface head first, legs last. `dive_up`: breaks the surface and takes a breath, into `swim_idle`.
6. `dive_idle` and `dive_swim`: loops under water, hovering and swimming, with a body that can point up and down.
7. `swim_exit`: feet find the bottom, he rises and wades on, into walking. `swim_climb`: hauls himself up over an edge about 0.5 m above the water, for boats and quays.
8. `swim_shot`: hit in the water, goes limp and floats. Face down is fine, no gore.

- The guns on the back, helmet, vest and packs stay on: they must not go through the head, arms or legs in any stroke. Check the crawl and the dive most.
- All must flow into each other without a jump, also when he changes from slow to fast in the middle of a stroke.
- **Show the owner** 2, 3 and 4 first, as a film or in the viewer with a flat plane as the surface, then go on with the rest.

### 6. Clips

In this order, for the shared skeleton (the grenade throw lying down, 1.10.0, the pack throw, 1.12.0, and taking the grenade off the vest, 1.13.0, are done, thank you):

1. **Everything else lying down:** the pistol is done (1.8.0); stick on a charge, press the detonator, mend, look through the binoculars.
   Also putting the long gun on the back and taking it from there, lying down, and taking the four tools out and putting them away, standing and crouched: the game has no clips for these.
2. **Vehicles:** getting in, sitting and getting out of helicopter and tank; jumping out of a car at speed.
3. Reload for `lmg_generic` (it borrows `reload_medium`, which does not suit its ammo box); stairs for treads of 26 cm.

### 7. Small faults found on the way

- The parachute's harness is not fitted to the seven new outfits yet. The game needs it before they can jump with it.
- The knuckle guard on the glove of `rugged_operator` stretches when the hand is closed.
- A place for a flashlight on the left of the chest, by the strap and clear of the collar, on all ten characters: `socket_flashlight_l`, facing ahead. The game places it by itself until then.
- A real hand grenade in place of the first stand-in, which is one flat, light colour without a texture. It hangs on the vest and is seen up close in the hand. Same size, origin and sockets as now.
- Clips for taking a breach pack, a proximity bomb and the repair tool from the leg: the game eases them to the hand until then.

## Later, in no fixed order

- Anti-air gun of the bases: dark twin barrels in a dome that turns with them, like an observatory's. `feat/heavy-aa-gun` is only a reference. Plain shape first, **show the owner**.
- Buildings and furniture for the bases. The look on `feat/base-buildings` was **not** approved; the game has a new layout in grey, and new orders come when it is time.
- Drone that drops bombs, binoculars, flare gun. More trees and ground textures.

## Not yet

- Fuel drop: not tried in the game yet.
- Planned for much later, so that you know of them: a short-barrelled shotgun as another sidearm, motocross bikes, a transport boat with a machine gun,
  an attack boat, horses. No work on these until the game has tried them and they are ordered here.
- The transport plane is fine as it is. Cut pieces of house blocks.
