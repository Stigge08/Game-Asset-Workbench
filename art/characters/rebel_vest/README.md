# character.rebel_vest

Rebel, padded vest. One of three outfits of the enemy force. Quilted vest over a pale shirt, old steel helmet with an orange band, belt pouches, face scarf.
Built from the humanoid template ([_template/README.md](../_template/README.md)) on the `male_operator` body class, so it
uses the operator's skeleton, sockets and clips.

- **Look:** an invented force. No real group, flag, nation, religion or symbol. Slate blue cloth with burnt orange marks,
  so it differs from the operator in outline and in colour.
- **References:** none. The owner chose the outfit from outline sketches made for this project.
- **Spec:** [character.json](character.json): `outfit` sets the clothes and colours.
- **Build:** `npm run char -- rebel_vest`. It uses the class clips, so the 08 stages are skipped.
- **Reviews:** `reviews/<stage>_pass<n>.md`.
- **Provenance:** body, eyes, brows and lashes from MakeHuman (CC0). Everything worn is made by our scripts.

## Build log

| Stage | Status | Notes |
|---|---|---|
| 03 gear | reviewed, pass 3 | No high or medium finding. Open low findings are listed in the report. |
| 04 UV and bake | done | Two texture sets: `skin` and `gear`. |
| 06 rig, 07 skin | done | The class skeleton and sockets. |
| 05 texture | reviewed, pass 3 | No high or medium finding. |
| 09 export | done | 39,504 triangles near, 11,575 far. Whole head under the helmet, near and far. |
| 10 pairing | done | Rifle clear of the back. Grenades sit in canvas cups. |

## Helmet

The node `helmet` holds the shell, band and chin straps. Hide it when a hit knocks it off: under it is a whole
head with cropped hair, painted on the skin. There is no hair node to switch.

## Known gaps

- With the helmet off: a hard hairline at the temple, a stiff ring of scarf round the head, and a short dark slit at the back
  of the far model's head.
- Rifle and launcher stand off the back: the rebels share the operator's sockets, which leave room for a plate
  carrier. To be solved with the planned move of `socket_back`.
- The lower collar edge is slightly notched.
- The armhole binding ends in a point under the arm.
- Nothing ties the grenade cups to the outfit.
