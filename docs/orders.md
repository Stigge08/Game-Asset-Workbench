# Orders from the game

Written by the Game03Coordinator session, 2026-12-30. Replaces the list from 29 December.

**How this works.** This file on `main` is always the current list, and it is the only way orders come: there are no messages between the sessions. Pull `main` before you start and
again before each job. Work only when the owner says so in your session: assets are made at night, not during the day.
Read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, one job at a time, each on a branch of its own, and push after each.

**Answer in `docs/reports.md`** on your own branch: what is done, the commit, checks run and their results, what is missing, and questions to the game. The coordinator reads it on GitHub.
Merge into `main` only on the owner's yes. Where a job says **show the owner**, put the pictures in the report and go on with the next job that does not depend on the answer.

**Taken by the game since the last list:** the rocket launcher's hold, the pistol lying down, the far levels of the sentry and anti-tank guns, the tools and charges, and the car with its roof gun and flat tyres.
The transport helicopter (0.2.0) is in the game too. Next the game takes what is carried on the body with the flashlight, and the grenade throw lying down (1.10.0). Thank you.

## Always: keep it light

The game must hold 60 frames a second on a MacBook Air M1 with 32 soldiers. Its busiest picture may have 1.7 million triangles in all, land, houses and shadows included.

- The budgets in the asset contract are ceilings, not targets. Go as low as you can without the owner seeing a difference in the game: spend triangles on the outline and on what is seen up close, and put bolts,
  seams, vents and the like in the normal map.
- The second and third levels matter most, since most things are seen from some way off. The change between two levels must not be noticed.
- Few materials and few meshes: every one costs a draw call for each thing on the screen.
- Leave out what is never seen, such as undersides and closed insides.
- Write in each report: triangles for every level, materials, meshes and texture memory, and what you did to keep them down.

## Now

### 1. Parachute: done

In `main` (6085b30). The game takes it after what is carried on the body. Thank you. Go on with job 2.

### 2. Rappelling from the transport helicopter

The owner wants this next (30 December). If you are in the middle of another job, finish it first. The game has it since 30 December with a plain rope and poses made in code; yours replace them.

**How it shall look (the owner's words):** he hooks on to the bar over the side door and makes a quick, tactical, professional rappel all the way down without stopping. He stops only if the rope does not touch the ground, and then he can use his gun while he hangs there.

**Models**

- **Bar:** the game finds that the model already has a bar with rope eyes over each side door. Check that it looks strong enough and that the hook fits it; build a new one only if not. Nothing else about the helicopter changes: nodes, doors and measures stay.
- **Rope:** dark, about 4 cm thick, 20 m long, with a weighted end. It must sway, and shorten from the top, so make it a repeating piece or give it bones, whichever is lightest, and say which. Four hang at once. Also one coiled or folded piece that is kicked out of the door.
- **Hook with a short sling:** in the hand while he hooks on, then between his harness and the rope. No new harness on the body: it must work on all five characters and the class outfits to come.

**Clips** for the shared skeleton. The place of the body along the rope is the game's; the clips stay in place there. Heights and speed are not settled, so loops must join at any length.

1. `rappel_hook`: from standing at `stand_rope_*`, he reaches up, hooks on to the bar and rope, turns and swings out. Quick, about 1.5 s. For left and right door, mirrored if that works. Marker where the hook is on, and where the feet leave the floor.
2. `rappel_slide`: loop, fast down. Both hands on the rope, legs together and slightly bent, body steady, eyes on the ground.
3. `rappel_land`: brakes over the last metres, lands on bent knees, lets go of the rope and takes up his gun, straight into a run or a crouch. Marker where the hands let go, and where the gun is back in the hand.
4. `rappel_stop`: brakes hard at the end of the rope and locks it. `rappel_hang`: loop, hanging still with a slight turn and sway.
5. `rappel_aim`: hanging, the rope locked at the harness, the gun up and in use. For the long guns and for the pistol, aiming up, down and to the sides, with recoil and reload. Use the upper bodies we have where they fit, so that only the hanging legs and hips are new.
6. `rappel_let_go`: unhooks from the hang and drops, into the falling clip of the parachute.
7. `rappel_shot`: hit while on the rope, he loses his grip and falls, into the ragdoll.

The launcher and the gun on the back must not cut into the rope or the arms. Begin with 1 to 3, **show the owner** them as a film or in the viewer from the side and from the door, then go on with the rest.

### 3. Swimming and diving

The owner wants this next after rappelling (30 December). The game cannot swim yet, so nothing there waits for it: speeds are ours to propose. Animations only, for the shared skeleton. No new models.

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

### 4. The other class outfits

The second round of drawings (`feat/class-looks`, 075e009) is approved: build them, with the places for what is carried built in, and a holder that stays on the clothes when a thing is taken (the owner's choice of 29 December). In this order: Rebel Assault, Rebel Medic, Iron Support, Rebel Support, Iron Engineer,
Rebel Engineer, Iron Recon. Iron Assault stays `rugged_operator`, and the rebel Recon `rebel_recon`.

- One at a time. **Show the owner** each before beginning the next; while you wait, go on with job 5.
- No wrench on the Engineers. Nothing on the back, no red cross, a scarf only on the rebel Recon. The drawings are the last word on the rest.
- As `iron_medic`: same skeleton, sockets, clips, `helmet` node and `stowFit`, two materials, no more triangles than today, skin images shared byte for byte. Write the texture memory in the report.
- With them: the hair on `rugged_operator` shines too much in the sun, and the dark patch on `rebel_vest`'s right shoulder must not come back.

### 5. Clips

In this order, for the shared skeleton:

1. **Throwing a pack with the left hand:** it takes one from the body and throws it a short way, while the right hand keeps the gun. Upper body only, standing, crouched and lying down.
2. **Taking a grenade off the vest:** `grenade_throw` as now, but the right hand visibly takes it from its place. Standing and crouched (lying down is done, 1.10.0).
3. **Shooting when downed:** only the pistol, with one hand, from the lying pose of `downed_ground` or `downed_elbow`: draw, aim (up, down and to the sides), fire, reload, and back to lying.
4. **Everything else lying down:** the pistol is done (1.8.0); stick on a charge, press the detonator, mend, look through the binoculars.
   Also putting the long gun on the back and taking it from there, lying down, and taking the four tools out and putting them away, standing and crouched: the game has no clips for these.
5. **Vehicles:** getting in, sitting and getting out of helicopter and tank; jumping out of a car at speed.
6. Reload for `lmg_generic` (it borrows `reload_medium`, which does not suit its ammo box); stairs for treads of 26 cm.

## Later, in no fixed order

- Anti-air gun of the bases: dark twin barrels in a dome that turns with them, like an observatory's. `feat/heavy-aa-gun` is only a reference. Plain shape first, **show the owner**.
- Buildings and furniture for the bases. The look on `feat/base-buildings` was **not** approved; the game has a new layout in grey, and new orders come when it is time.
- Drone that drops bombs, binoculars, flare gun. More trees and ground textures.

## Not yet

- Fuel drop: not tried in the game yet.
- Planned for much later, so that you know of them: a short-barrelled shotgun as another sidearm, motocross bikes, a transport boat with a machine gun,
  an attack boat, horses. No work on these until the game has tried them and they are ordered here.
- The transport plane is fine as it is. Cut pieces of house blocks.
