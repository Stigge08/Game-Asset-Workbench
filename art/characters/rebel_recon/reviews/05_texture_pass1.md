# Textures, skin, far model and fit: pass 1

By the `reference-reviewer` agent, 2026-12-24, from the stage 05, 09 and 10 renders and workbench pictures of the
exported files. Covers rebel_recon and rebel_vest. rebel_jacket joins in pass 2.

Verdict: **neither passes** (recon 1 high and 5 medium, vest 3 medium).

## rebel_recon

| # | Severity | Finding | What was done |
|---|---|---|---|
| 1 | High | Far model: a dark patch comes through the right skirt panel | Far model only: thigh pockets under the skirt removed, covered trousers drawn in 8 mm |
| 2 | Medium | Gap where the bandolier meets the hood at the shoulder | The hood now lies on the shoulder and the strap is fitted over it |
| 3 | Medium | Dark slivers between hood and shoulder when posed | Same change: the hem lies on the smock instead of cutting into it. Its lower edge follows the shoulder |
| 4 | Medium | Rifle and launcher float 2-6 cm off the back | Not changed, see below |
| 5 | Medium | Grenades hang on the ribs with nothing holding them | A canvas cup on each flank under the sockets |
| 6 | Medium | At 100 m the colours do not separate it from the operator | Jacket colour lightened about 20 %. To be shot again |
| 7 | Low | Skin looks wet | Open. The face is shared with the operator |
| 8 | Low | The smock looks new next to muddy boots | Open |
| 9 | Low | Skirt panels part widely in a run, dark inside | Open |

## rebel_vest

| # | Severity | Finding | What was done |
|---|---|---|---|
| 1 | Medium | Mud above the ankle wraps shows a checkerboard | New dust for the rebels: soft edges, noise turned off the axes |
| 2 | Medium | Weapons float off the back | Not changed, see below |
| 3 | Medium | Unsupported grenades | Canvas cups, as on the recon |
| 4 | Low | Skin looks wet | Open, as on the recon |
| 5 | Low | Sleeve grime reads like stone or camouflage | Open |
| 6 | Low | Helmet paint too glossy | Roughness 0.62 to 0.74 |
| 7 | Low | Bright knuckle piece on the gloves | Open. Shared with the operator |

Found by the author in the same pictures and fixed in the same pass: saw-toothed armhole binding and collar edge on
the vest, a gap in its front strip, the uneven hem of the hood.

**Weapons off the back (recon 4, vest 2).** The rebels must use the operator's sockets, so that every clip that draws
or stows a weapon fits them. Those sockets leave room for the operator's plate carrier. A socket of their own would
move the weapon away from the hand in those clips. This belongs with the planned move of `socket_back`.
