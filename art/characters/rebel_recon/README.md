# character.rebel_recon

Rebel, hooded smock, the Recon class. One of three outfits of the enemy force. Hooded smock with a bandolier and a cloth sash, face scarf. The hood is bare: no cap and no helmet.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it
uses the operator's skeleton, sockets and clips.

- **Look:** an invented force. No real group, flag, nation, religion or symbol. Slate blue cloth with burnt orange marks,
  so it differs from the operator in outline and in colour.
- **References:** none. The owner chose the outfit from outline sketches made for this project.
- **Spec:** [character.json](character.json): `outfit` sets the clothes and colours.
- **Build:** `npm run char -- rebel_recon`. It uses the class clips, so the 08 stages are skipped.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows and lashes from MakeHuman (CC0). Everything worn is made by our scripts.

## Build log

| Stage | Status | Notes |
|---|---|---|
| 03 gear | reviewed, pass 3 | No high or medium finding. Open low findings are listed in the report. |
| 04 UV and bake | done | Two texture sets: `skin` and `gear`. |
| 06 rig, 07 skin | done | The class skeleton and sockets. |
| 05 texture | reviewed, pass 2 | No high or medium finding. |
| 09 export | done | 37,490 triangles near, 10,840 far. The far model has no cloth linings. |
| 10 pairing | done | Rifle 15.6 mm clear of the back. Grenades sit in canvas cups. |

## Known gaps

- Rifle and launcher stand off the back: the rebels share the operator's sockets, which leave room for a plate
  carrier. To be solved with the planned move of `socket_back`.
- No helmet and no cap, by the owner's choice: nothing comes off.
- The skirt panels part widely in a run and are dark inside.
- A thin dark line under the hood's hem on the shoulder.
- Nothing ties the grenade cups to the outfit.
