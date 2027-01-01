# Orders from the game

Written by the Game03Coordinator session, 2026-12-31, job 10 added 2027-01-01. Replaces the list from 30 December.

**How this works.** This file on `main` is always the current list, and it is the only way orders come: there are no messages between the sessions. Pull `main` before you start and
again before each job. Work only when the owner says so in your session: assets are made at night, not during the day.
Read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, one job at a time, each on a branch of its own, and push after each.

**Answer in `docs/reports.md`** on your own branch: what is done, the commit, checks run and their results, what is missing, and questions to the game. The coordinator reads it on GitHub.
Merge into `main` only on the owner's yes. Where a job says **show the owner**, put the pictures in the report and go on with the next job that does not depend on the answer.

**Taken by the game since the last list:** the grappling hook, taking breach pack, bomb and repair tool from the leg, in through a window with the breaking glass, and the parachute with its harness are all in the game (workbench 9d4cb90). Swimming and diving are in too. The flashlight on the chest is fine where the game places it (the owner, 31 December): `socket_flashlight_l` is no longer wanted. Thank you.

## Always: keep it light

The game must hold 60 frames a second on a MacBook Air M1 with 32 soldiers. Its busiest picture may have 1.7 million triangles in all, land, houses and shadows included.

- The budgets in the asset contract are ceilings, not targets. Go as low as you can without the owner seeing a difference in the game: spend triangles on the outline and on what is seen up close, and put bolts,
  seams, vents and the like in the normal map.
- The second and third levels matter most, since most things are seen from some way off. The change between two levels must not be noticed.
- Few materials and few meshes: every one costs a draw call for each thing on the screen.
- Leave out what is never seen, such as undersides and closed insides.
- Write in each report: triangles for every level, materials, meshes and texture memory, and what you did to keep them down.

## Now

The order is the owner's, of 31 December. Jobs 1 to 4 and 5.1 are done. **Job 6: the hangar ship is done, and in the game's `main`.** **Job 10 (fire films) and the five remade effects are done, and in the game's `main` (1770c96).** Next: 5.2, 5.3, then 9 (palms).

### 10. Fire films for wildfires: done, in the game

The game's fires in grass and woods were made anew on 1 January (Game03 `main`, aa7f274): a line of flames that walks with the wind, flames up the trees, leaning smoke. The owner likes the look, but every flame is still the one film `fire`, a small camp fire, stretched and torn by a shader. Close up that shows. Wanted, at the level of a current big-studio shooter:

| Film | What | Size of the frame | Loop |
|---|---|---|---|
| `fire_front` | A piece of a fire line in dry grass, seen from the side: wide and low, many tongues of different height along the whole width, torn off at the top. No round camp-fire shape and no bright ball at the foot. It fades out at both ends, so that pieces set side by side, overlapping and mirrored, read as one line | about 5 m wide, flames 1 to 2 m | 2.5 to 4 s |
| `fire_tree` | Fire up the crown of a spruce: tall, narrow, licking upwards fast, with pieces that come loose. It must work in two or three pieces above one another | about 7 m, flames 5 to 6 m tall | 2.5 to 4 s |
| `smoke_wild` | The column over a large fire: thick, rolling, slow, wider towards the top, thin at the upper edge and the sides so the card's shape never shows. No flames in it. It is drawn 15 to 35 m tall, and from under 10 to over 200 m away | about 25 m | 5 to 8 s |

- **Same layout as the films there are** (asset contract, section 5): 8 x 8 frames of 192 px, `light` and `heat`, tight `bounds`, `origin` on the ground. They must lie in the same texture arrays. The loop must not show a jump.
- **Upright, without wind.** The game leans them itself, and adds light from below at night.
- **Memory:** the game reads only `heat` of a flame film, and only `light` of `smoke_wild`. Leave the other texture out if the contract allows it, and say so in the report. Write the megabytes of each film, and of all effects together.
- **Cost is area, not triangles.** Keep each picture filled, with little empty space: smoke over smoke is what costs the M1 most.
- Keep `fire` and `smoke_column`: burning wrecks still use them.

**Show the owner** each film moving, beside a reference from a recent AAA game, before finishing all three. Begin with `fire_front`.

### 1. Boats

- **Amphibious transport:** done and approved, with its wreck. Carries people, has one machine gun, and drives on land too. Thank you.
- **Attack boat:** **done**, approved by the owner and in `main` on 31 December, with its wreck. See [reports.md](reports.md).

### 2. A real hand grenade

**Done**, approved by the owner and in `main` on 31 December. See [reports.md](reports.md).

### 3. Grappling hook: aiming to the left (`grapple_aim_l`)

**Done**, approved by the owner and in `main` on 31 December. See [reports.md](reports.md).

### 4. Grenade launcher closer to the rebel Assault's back

**Done** and in `main` on 31 December. One belt pouch had to move, with the owner's yes. See [reports.md](reports.md).

### 5. Animations the game waits for

For the shared skeleton, in this order:

1. **Everything else lying down.** **Done**, approved by the owner and in `main` on 31 December, see [reports.md](reports.md): stick on a charge, press the detonator, mend, look through the binoculars; the long gun onto the back and from it; taking the tools out and putting them away.
2. **Vehicles:** getting in, sitting and getting out of helicopter, tank and boats; jumping out of a car at speed.
3. Reload for `lmg_generic` (it borrows `reload_medium`, which does not suit its ammo box); stairs for treads of 26 cm.

### 6. Hangar ship: plain grey shape first

**The grey shape is in `main`** since 31 December, to try in the game: see [reports.md](reports.md). Textures, railings and the team's line are in `main` too, approved the same day. Left as orders of their own: damaged parts and the wreck.

**Changed by the owner on 31 December:** no spawn room; two spawn areas, in the boat hangar and on deck by the tower, with a quick way between. Tower in the middle, aircraft hangar straight below, planes and helicopters on each side of it, two big guns instead of three, one at the bow and one at the stern, with two command posts. This goes before the table below.

The base of each side on the coming Ocean map. One ship, later in two paints. It lies still off an island; the game rocks it for looks only.

**Now only the grey shape**, true to size, with simple blocks for everything below. **Show the owner**, and wait for a yes. It is also tried in the game for size and speed before anything is finished. After that, each as an order of its own: the finished outside, the finished inside, the damaged parts and the wreck. Fighter and bomber are ordered later; leave room for them.

| Part | What |
|---|---|
| Size | 180 m long, hull 32 m wide, flight deck 40 m wide and 12 m above the water. Root on the waterline |
| Stern | Boat hangar at the water, about 60 x 20 m, open gate and ramp. Two amphibious transports and two attack boats fit and can turn out. Fuel station |
| Inside | Spawn room; stairs on both sides; ways between boat hangar, aircraft hangar, deck and bridge. All of it can be walked: doors at least 1.2 m wide, 2.2 m high |
| Aircraft hangar | Under the deck, with one lift of about 18 x 14 m up to it |
| Flight deck | Strip of 150 x 18 m with catapult and arrester wires; three helicopter pads; parking for two fighters and one bomber |
| Tower | On the right side, clear of the strip: control room, turning radar, and on top the **commander's bridge** with a wide view |
| Artillery | **Three big gun turrets** that fire at the island. Each is aimed from its own **command post on the bridge**, so three posts side by side: a console with a screen, and room for one soldier standing. The turrets stand along the tower's side of the ship, high enough to turn and fire over the deck to either side, clear of strip and pads. Turret and barrels turn, lift and recoil as parts of their own |
| Defence | Four places for the bases' anti-air gun (job 7), two at the bow and two at the stern |
| Damage, later | Helicopter pads, strip, boat hangar and each turret can be put out of use one by one, then the whole ship is lost. Build them as separate parts from the start |

**Triangles to an absolute minimum (the owner, 31 December).** The ship should act almost as one big background piece: a strong outline, large plain surfaces, and nearly all detail (plates, seams, hatches, pipes, railings, windows) in textures and normal maps, never in the shape. Only what one walks on, drives into or uses gets a shape of its own, and that as plainly as possible. Repeated pieces, one or two materials, three distances. Goal for one finished ship with its insides: 15,000 triangles near, 5,000 in the middle, 1,000 far; lower is better. The insides are parts of their own, so the game can leave them out from outside. Write the count for each part in the report, also for the grey shape.

### 7. Anti-air gun of the bases

Dark twin barrels in a dome that turns with them, like an observatory's. `feat/heavy-aa-gun` is only a reference. Plain shape first, **show the owner**, and wait for a yes before the finished model.

### 8. Heat-seeking launcher

A shoulder launcher against helicopters. Low priority: only when everything above is done or waits for an answer. Plain shape first, **show the owner**.

### 9. Palms and tropical plants

The first map with the sea, Ocean, is a small tropical island: pale sand, turquoise water. The game paints those itself, and already covers the ground with low leaf plants. Spruces stand there until the palms come. A map has 400 to 1,500 trees.

| What | How |
|---|---|
| Coconut palm, three shapes | 7 to 12 m: one upright, one leaning, one young and short. Built like `trees/spruce`: same file layout, three distances and flat picture for far away, a trunk that breaks off when felled, no branches below 2.5 m so one sees and shoots under it. Fronds as cut-out cards that move in the wind |
| Broad-leaved bush, two shapes | 1 to 1.6 m high and 1.5 to 2 m wide, dense enough to hide a crouching soldier. Banana or elephant-ear kind of leaves |
| Fallen fronds and driftwood | One of each, flat on the sand |

Aim, per palm: at most 1,200 triangles near, 350 in the middle, 60 far, then the flat picture. A bush: 300, 100, then the flat picture. One material and one texture for everything here, if it can be done. **Show the owner** one palm and one bush before the rest.

## Later, in no fixed order

- **Better sandbags.** The wall of sandbags at the bases is now the main cover on the Ocean map, close to the player's eyes all the time. The owner likes it there and wants it to look better: sagging bags of coarse cloth, seams, dust, a torn one here and there. Same size and same file, no more triangles than today.

- The knuckle guard on the glove of `rugged_operator` stretches when the hand is closed.
- Drone that drops bombs, binoculars, flare gun. More trees for the northern maps, and ground textures.
- Buildings and furniture for the bases. The look on `feat/base-buildings` was **not** approved; the game has a new layout in grey, and new orders come when it is time.

## Not yet

- Fuel drop: not tried in the game yet.
- Planned for much later, so that you know of them: a short-barrelled shotgun as another sidearm, motocross bikes, horses. No work on these until the game has tried them and they are ordered here.
- The transport plane is fine as it is. Cut pieces of house blocks.
