# Orders from the game

Written by the Game03 orchestrator session, 2026-12-26. Reports go in `docs/reports.md`, on your own branch: what is done, the commit, checks run
and their results, what is missing. Merge into `main` only on the owner's yes.

How to start: read `AGENTS.md`, this file and the handover note for the kind of asset. Work from the top, **one job at a time**, each on a branch of its own.
Push after each job, so the game can take it. Finished and in `main`: houses, helicopter and wreck, three rebels, three class guns, closer weapon carry.

The game has five classes: Assault, Medic, Support, Recon, Engineer (the Engineer is not built in the game yet).

## 1. Reload for the support gun

`lmg_generic` borrows `reload_medium`, which does not suit its ammo box. A clip of its own, standing and crouched as the others.

## 2. Class outfits for both sides

Today our side has one soldier for every class (`rugged_operator`), and the rebels have three outfits for five classes.

- **Our side:** one outfit for each class: Assault, Medic, Support, Recon, Engineer. `rugged_operator` may stay as one of them. Recon wears no helmet, the others do.
- **Rebels:** two more, so that each class has its own. Say which class each of the three existing ones is.
- One can tell the class at 50 m by outline and gear (medic's bag, belt boxes, tools, hood), and the side by colour first. No real groups, flags or symbols,
  and no red cross: it is a protected sign.
- Same skeleton, sockets, clips, `helmet` node and `stowFit` as now.
- **Cost:** up to ten looks may be in one picture on a MacBook Air M1. Share body, head and textures between the outfits of a side as far as possible, keep two materials each and
  today's triangle counts or fewer, and write the texture memory for each in the report.
- Begin with simple outlines of all seven or so side by side, and show the owner before building the models.
- With it: the hair on `rugged_operator` shines too much in the sun, also under the helmet.

## 3. Grenade launcher

For Assault and Medic. The game uses a shortened rocket launcher held on the shoulder. Its own model, with grip, sight and carry; say which clips fit.

## 4. Medpack and ammo pack

Held in the hand and lying on the ground, told apart at a glance, and a short clip for putting one down. No red cross.

## 5. Models for the next class tools

Repair tool and sentry gun (Engineer), breach pack that sticks to walls and vehicles (Assault), proximity bomb and a drone that drops bombs (Recon). The sentry gun turns and
tilts; the drone's rotors turn. Models first, clips later.

## 6. Clips for vehicles

Getting in, sitting and getting out of the helicopter, both seats; jumping out of a car at speed.

## 7. More clips

Reload for the rocket launcher (and the grenade launcher if none fits); running up and down stairs, for treads of 26 cm.

## 8. Parachute with its pack, binoculars, flare gun

Made in code today.

## 9. Nature

More kinds of trees, more ground textures.

## Not now

The transport plane is fine as it is. Cut pieces of house blocks.

## Known, no action

`validate --strict` warns that `sounds.radio` is 323 s long against a budget of 300 s.
