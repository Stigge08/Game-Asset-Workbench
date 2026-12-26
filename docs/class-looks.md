# Looks of the ten classes

**State: second round, drawn after the owner's decisions of 2026-12-26. Approved: Iron Assault (today's soldier), Iron Medic, rebel Recon. The other seven wait for the owner's yes; no 3D models or textures of them until then.**

- [Iron Division](class-looks/iron.jpg), [Rebels](class-looks/rebels.jpg), [all ten as outlines](class-looks/outlines.jpg)
- Same scale and pose everywhere. The gear is drawn over plain renders of our own soldiers, so sizes fit the real body (1 px = 1 mm in `classes.mjs`).

## Idea

The side is known by colour, the class by shape. Each class has one big sign, its own headgear and its tools in sight, with the same big sign on both sides.

| Class | Big sign |
|---|---|
| Assault | Slim, nothing at the sides; the rebel has broad scrap-metal shoulders |
| Medic | Large square bag, white cross on green |
| Support | The widest; thick collar, heavy side bag with a belt hanging far down |
| Recon | Slim, soft outline, no helmet |
| Engineer | One big wrench above the left shoulder, low tool bag with handles |

**Nothing on the back** but the Engineer's wrench: it spoils the weapon animations. All bags hang on the left; the pistol is on the right.

## Rebels: homemade, worn, mixed gear. Slate blue, orange-red markers

Only Recon has a scarf; the others show their faces.

- **Assault:** steel helmet with a red stripe, no face guard; a pack of cigarettes (invented brand "Vostrel") under the helmet strap. Padded vest, shoulder plates of scrap metal, red armband.
- **Medic:** dirty white helmet with a cloth patch and a dent, no visor; long jacket with patches and dirt, pouches that do not match, bandage bag, rolled bandages, red armband.
- **Support:** heavy wide helmet with neck guard and ear protection; thick padded collar and shoulders, ammo belt across the chest, green side bag with a belt hanging out.
- **Recon:** as today (`rebel_recon`).
- **Engineer:** black helmet with goggles, as on today's `rebel_jacket`; leather vest, tool belt and tool bag, red cloth on the belt, rusty wrench.

## Iron Division: issued, professional, straight lines. Brown camouflage, small blue markers

Our side's name, chosen by the owner. The tactical helmet we have is the quality to match.

- **Assault:** today's soldier. Only the hair changes: it shines too much in the sun.
- **Medic:** smooth light helmet with headlamp and cross; slim vest, medical bag, scissors and tourniquets on the chest.
- **Support:** heavy helmet with face shield and side plates; thick armour with a collar and shoulder guards, side bag with a belt hanging out.
- **Recon:** bare head; light vest, netting over the shoulders, binoculars. The scope case is gone, since it hung on the back.
- **Engineer:** open work helmet, goggles, ear protection; tool vest, kneepads, tool belt and bag, tablet on the arm, steel wrench.

## Rules

- No red cross (protected sign), no real groups or flags. No two helmets of the same shape.
- A helmet comes off as one piece with all that sits on it, onto a bare head.
- Gear must not get in the way of aiming, lying down, sitting in vehicles, or guns on the back: rocket launcher on Support and Engineer, grenade launcher on Assault and Medic.
- Shared bodies and textures on each side, two materials each, no more triangles than today.
- Do not repeat the fault on `rebel_vest`: a dark jagged patch on the front of the right shoulder where the layer under it came through. It is not fixed on its own.

## What may be hard or dear

| Class | Iron Division | Rebels |
|---|---|---|
| Assault | Only the hair | Scrap plates must follow the arm when aiming |
| Medic | The bag must swing clear of the left leg when running, sitting and crawling | The same bag. The jacket builds on the rebel Recon's tunic |
| Support | The dearest: collar against a turning head. The hanging belt needs a little sway beside the leg | The belts become strips with a drawn picture instead of real rounds |
| Recon | Netting is cheap as cut-out strips, but needs cloth motion | Nothing to build |
| Engineer | The wrench must sink or lean when lying down, sitting in a vehicle or carrying the rocket launcher | The same wrench |

## What the outline test shows

At 50 m a soldier is about 35 pixels high on a 1920 x 1080 screen (60 degree view). Judged by the one who drew them, not by a test with players:

- Clear in black alone: Medic (square bag), Support (width, hanging belt), rebel Recon (hood), Engineer (wrench).
- Clear from near, weak at 50 m: rebel Assault (shoulders), Iron Recon (without a hat only the netting tells him from the Assault).
- Medic's and Support's bags differ close up. At 50 m the hanging belt and the wide shoulders tell them apart.
- The two sides differ clearly by colour, not by outline.

## Drawing them again

`base_render.py` makes the plain bodies from the character sources, which are not in git. Then run `node docs/class-looks/draw.mjs <bodies> <repo with node_modules> iron`, the same with `rebels`, and last `outlines`.
Plain bodies used: `iron` and, with all its gear, `ironfull` (rugged_operator), `rvest` (rebel_vest), `rjacket` (rebel_jacket), `rcoat` and `rrecon` (rebel_recon).
