# Looks of the ten classes

**State: drawings for the owner to approve. No 3D models or textures until then.** Direction from the owner through the Game03 session, 2026-12-26.

- [Iron Division](class-looks/iron.jpg), [Rebels](class-looks/rebels.jpg), [all ten as outlines](class-looks/outlines.jpg)
- Same scale and pose everywhere. The gear is drawn over plain renders of our own soldiers, so sizes fit the real body (1 px = 1 mm in `classes.mjs`).

## Idea

The side is known by colour, the class by shape. Each class has one big sign, its own headgear and its tools in sight, with the same big sign on both sides.

| Class | Big sign |
|---|---|
| Assault | Broad shoulders, slim back, breach charges on the chest |
| Medic | Large square bag, white cross on green |
| Support | The widest; big ammo pack and hanging belt |
| Recon | Slim, soft outline, no helmet |
| Engineer | Tool belt, tall tool pack with handles sticking up |

## Rebels: homemade, worn, mixed gear. Slate blue, orange-red markers

Only Recon has a scarf; the others show their faces.

- **Assault:** steel helmet with a welded face guard and red stripe; padded vest, shoulder plates of scrap metal, red armband.
- **Medic:** round light helmet, raised clear visor, cross on the side; long jacket, bandage bag on the hip, rolled bandages, red armband.
- **Support:** heavy wide helmet with neck guard and ear protection; ammo belt across the chest, magazines, ammo box on the back, red shoulder patch.
- **Recon:** as today (`rebel_recon`).
- **Engineer:** welding mask pushed up on the forehead over a cap; leather apron, tool belt, wrench, cable rolls, red cloth on the belt.

## Iron Division: issued, professional, straight lines. Brown camouflage, small blue markers

Our side's name, chosen by the owner. The tactical helmet we have is the quality to match.

- **Assault:** today's tactical helmet, night vision raised, jaw guard; plate vest, shoulder and knee guards, breach charges.
- **Medic:** smooth light helmet with headlamp and cross; slim vest, medical bag, scissors and tourniquets on the chest.
- **Support:** heavy helmet with face shield and side plates; thick armour with a collar, large ammo pack, belt to the gun.
- **Recon:** camouflage hat with netting, headset; light vest, netting over the shoulders, binoculars, scope case.
- **Engineer:** open work helmet, goggles, ear protection; tool vest, kneepads, tool pack with an aerial, tablet on the arm.

## Rules

- No red cross (protected sign), no real groups or flags. No two helmets of the same shape.
- A helmet comes off as one piece with all that sits on it, onto a bare head. The rebel Engineer's mask sits on a cap that comes off the same way.
- Gear must not get in the way of aiming, lying down, sitting in vehicles, or guns on the back: rocket launcher on Support and Engineer, grenade launcher on Assault and Medic.
- Shared bodies and textures on each side, two materials each, no more triangles than today.
- Do not repeat the fault on `rebel_vest`: a dark jagged patch on the front of the right shoulder where the layer under it came through. It is not fixed on its own.

## What may be hard or dear

| Class | Iron Division | Rebels |
|---|---|---|
| Assault | Shoulder guards must follow the arm when aiming. Helmet and vest exist already | The same for the scrap plates. The face guard is flat strips, cheap |
| Medic | The bag must swing clear of the left leg when running, sitting and crawling | The same bag. The coat builds on the rebel Recon's tunic |
| Support | The dearest: collar against a turning head, and a pack that leaves room for the rocket launcher | The belt becomes one strip with a drawn picture instead of real rounds. The box shares the back with the launcher |
| Recon | Netting is cheap as cut-out strips, but needs cloth motion | Nothing to build |
| Engineer | Handles beside the head must fold or shorten when lying down or in a vehicle, and share the back with the rocket launcher | The same handles. The apron must bend with the thighs |

## What the outline test shows

At 50 m a soldier is about 35 pixels high on a 1920 x 1080 screen (60 degree view). Judged by the one who drew them, not by a test with players:

- Clear in black alone: Medic (bag), Support (width), Iron Recon (hat brim), rebel Recon (hood), Engineer (handles).
- Weakest: Iron Assault. The shoulders show, but less than on the rebel; the raised night vision helps from the front.
- The two sides differ clearly by colour, not by outline.

## Drawing them again

`base_render.py` makes the plain bodies from the character sources, which are not in git. Then run `node docs/class-looks/draw.mjs <bodies> <repo with node_modules> iron`, the same with `rebels`, and last `outlines`.
Plain bodies used: `iron` (rugged_operator), `rvest` (rebel_vest), `rjacket` (rebel_jacket), `rcoat` and `rrecon` (rebel_recon).
