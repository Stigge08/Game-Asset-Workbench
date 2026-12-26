# Orders from the game

Written by the Game03Coordinator session, 2026-12-26 in the evening. Replaces the list from this morning.
Reports go in `docs/reports.md`, on your own branch: what is done, the commit, checks run and their results, what is missing.
Merge into `main` only on the owner's yes.

**How to work through the night.** Read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, one job at a time,
each on a branch of its own, and push after each. Where a job says **show the owner**, put the pictures in the report, then
go on with the next job that does not depend on the answer. Do not stop and wait.

**New in the game today** (Game03 `main`, d910378): the five classes with their tools, the tank, a transport helicopter in grey blocks, breach pack,
proximity bomb, sentry gun, and two military bases in grey with guns and fuel depots. Our side is **Iron Division**, the other side **Rebels**.

**Do not delete or rewrite `feat/vehicle-tank`:** the game is pinned to its commit 8214da6 until the tank is in `main`.

## Tonight

### 1. Tank: notes for the game

In `docs/reports.md` on `feat/vehicle-tank`: nodes, seats, muzzles, sizes, detail levels, texture memory, known faults. The game already uses the tank.

### 2. Radio voices for the bases

The game's next step needs them. Same voices, treatment and naming as the other lines in `art/sounds/radio/lines.json`. Short and calm, as from a command post.

| When | Words |
|---|---|
| The base is attacked | "Warning! Our home base is under attack!" |
| Half of the eight guns are left | "Home base defences are at fifty percent." |
| Few guns left | "Warning! Home base defences are critically low!" |
| All guns gone | "Home base defences are offline! Enemy armoured vehicles can now approach." |
| Helicopters' depot destroyed | "Helicopter fuel depot destroyed! Helicopter refuelling is offline." |
| Vehicles' depot destroyed | "Vehicle fuel depot destroyed! Vehicle refuelling is offline." |
| Helicopters' depot repaired | "Helicopter fuel depot is operational again." |
| Vehicles' depot repaired | "Vehicle fuel depot is operational again." |

The last four are worded here from the owner's plan; the others are the owner's words. How many guns of each kind are left is only written on the screen.
`sounds.radio` is already over its length budget (323 s of 300): report the new length, do not cut old lines.

### 3. Class drawings, second round

Redraw the sheets on `feat/class-looks` with the owner's decisions, and make the outline test again. **Show the owner.** No 3D from these before a yes,
except the Iron Medic (job 5).

- **For all:** nothing on the back, since it spoils the weapon animations. No red cross. Only the rebel Recon has a scarf.
- **Iron Division:** Assault as today. Medic approved as drawn. Support: bag at the side with ammunition hanging out, helmet, thick collar.
  Recon: nothing on the head. Engineer: tool belt or bag at the side, one big wrench sticking up, helmet as drawn.
- **Rebels:** Assault: no face guard, a pack of cigarettes (invented brand) under the helmet strap. Medic: no visor, dirty white helmet, patches, mixed gear.
  Support: the same idea as Iron Division's. Recon unchanged. Engineer: leather vest instead of apron, tool belt or bag, big wrench,
  the black helmet with goggles from today's `rebel_jacket`.

### 4. Tank wreck

Finish it: turret torn off, track snapped, textured, with detail levels as the other wrecks. Then **show the owner** the whole tank and its wreck; merge on a yes.

### 5. Iron Medic

Approved as drawn, so build it, but with nothing on the back: the medical bag hangs at the side. Same skeleton, sockets, clips, `helmet` node and `stowFit` as now, two materials, no more
triangles than `rugged_operator`, body and textures shared with it as far as possible. Write the texture memory in the report: up to ten looks may be in
one picture on a MacBook Air M1. **Show the owner.**

### 6. The bases' guns

Grey shapes in the game today. Two models, used by both sides, eight of each on the map, so keep them light and with detail levels. Each has a fixed foot, a part that turns, a barrel that
tilts, a muzzle node, a place for the gunner, and a destroyed version. Measures the game reckons with (`shared/emplacement.js`):

| | Turns about, over the floor | From there to the muzzle | Turns | Tilts | Stands in |
|---|---|---|---|---|---|
| Anti-air gun | 4.25 m | 2.7 m | all round | -6 to 82 degrees | open corner bunker |
| Anti-tank gun | 1.62 m | 3.3 m | 50 degrees to either side | -12 to 12 degrees | closed bunker, behind a wide slot |

Each foot is about 0.42 m in radius for those who walk round it. No real makes or marks.

### 7. The engineer's and charges' tools

Made in code in the game today. One small model each, held in the hand and put down: repair tool; sentry gun (turns and tilts, and a broken version); breach pack, about 9 cm
thick, sticks to walls and vehicles; its detonator; proximity bomb with a small lamp.

### 8. Transport helicopter

The owner approved how the grey one plays, so it gets its model, used by both sides. Begin with the plain shape from a few sides and **show the owner**, then texture it, and last its wreck.
Measures from `shared/transport.js`, in metres from its root on the ground between the wheels; ahead is +z, left is +x:

- **Crew:** pilot at (0.48, 1.5, 3.55); a gunner at an open door on either side, at (0.62, 1.3, 1.35) and (-0.62, 1.3, 1.35), each with a machine gun that turns and tilts.
- **Hold:** people walk about in it while it flies. Floor 0.72 over the ground, ceiling 2.05 over the floor, free to 1.1 on either side, front wall at z 2.35. Keep it clear of anything
  that sticks out; seats folded against the walls. Seven people stand in it. It is seen from inside, so it needs a finished inside.
- **Ramp:** a part of its own that turns about its front edge at z -2.9 and ends at z -5.3 when down. A lamp beside it, red and green.
- **Rotor:** radius 7.6, hub 4.75 up. **Wheels** meet the ground at (1.5, -1.5), (-1.5, -1.5) and (0, 3.9), as x and z.
- Nodes, detail levels and rotor parts as on `attack_heli_generic`. No real make or marks.

## After that

9. **The other outfits,** one class at a time, each shown before the next, once the drawings have their yes: Rebel Assault, Rebel Medic, both Supports, both Engineers,
   Iron Recon. With them: the hair on `rugged_operator` shines too much in the sun, and the dark patch on `rebel_vest`'s right shoulder must not come back.
10. **Concrete and base buildings:** wall and gate, corner and wall bunkers, barracks, hangar, helipad marking, and a fuel tank with pump. Walls break in pieces like the
   village houses. Begin with a drawing of a whole base and **show the owner**; ask the game for the block measures (`M`, `KIT` in `shared/houses.js`) before building.
11. **Car and tank crews:** car with plexiglass in front, open side windows, and tyres that can go flat or be shot off. People must be seen in their seats.
12. **Clips:** reload for `lmg_generic` (it borrows `reload_medium`, which does not suit its ammo box); getting in, sitting and getting out of helicopter and tank; jumping out of a car at speed;
    putting down a pack, sentry gun or charge; mending; reload for the rocket launcher; stairs for treads of 26 cm.
13. **Grenade launcher** (Assault and Medic; the game uses a shortened rocket launcher), **medpack and ammo pack** (no red cross).
14. **Parachute with its pack, binoculars, flare gun, drone that drops bombs.**
15. **Nature:** more kinds of trees, more ground textures.

## Not yet

- Fuel drop and rappel clips: not tried in the game yet.
- The transport plane is fine as it is. Cut pieces of house blocks.
