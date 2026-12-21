# Review: rugged_operator — stage 03 gear (03c helmet and headset) — pass 1

Verdict: PASS WITH FIXES
(The helmet, headset and hair variant read correctly at game distance and match the reference layout. Two medium shape problems show in the side views and need fixing before this pass locks.)

## Findings
| # | Change | Severity | View | Reference shows | Render shows | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | 3 NVG shroud | medium | left, right, 3/4 | Sheet-2 HELMET side and sheet-1 LEFT/RIGHT: the shroud sits flush on the front of the shell above the brim. Only the small mount block stands off the shell. | In profile the shroud is a flat black plate tilted forward. It sticks 2–3 cm out ahead of the brim like a detached tab, with grey background visible behind its top edge. | Bend the shroud plate to the front curve of the shell and seat it on the surface. Keep only the mount block proud of the shell, at about 1.5–2 cm. |
| 2 | 1 shell rim / 4 rear patch | medium | left, right, back | Sheet-1 LEFT/RIGHT/BACK: the back of the shell is a smooth continuous dome down to a low nape rim. The rear patch lies flat on the shell. | At the back of the head the rear patch and rim stand out as a thick slab. The lower edge flares outward with a dark underside, which gives a "duck-tail" lip in profile. | Conform the rear patch to the shell (no more than 2–3 mm proud). Turn the nape rim inward along the skull curve so it does not flare. |
| 3 | 2 side rails | low | front, 3/4 | The rails run smoothly along the rim and end cleanly at the temple. | At the temples the front rail ends show as stepped blocky tabs that angle away from the shell, so the front silhouette looks notched. | Taper or cap the front rail ends and keep them tight to the shell. |
| 4 | 5 headset cups | low | back | The cups cover the ears completely. | Small slivers of skin tone show between the cups and the rim in the back view (probably the ear tops). | Move the cups slightly up and back, or enlarge the cushion ring by a few mm. |
| 5 | 1 shell colour | low | all | The helmet camo is a little darker and more contrasted than the uniform. | The helmet reads slightly lighter and flatter than the carrier and shirt. | Lower the helmet camo value slightly, or leave it to the stage 05 cover material. |

## Outside this pass
- None.

## Matches well
- The shell proportion and high-cut profile match: brim just above the brows, cut up over the ears, sensible size against the head in the full-body view.
- The crown and rear hook-and-loop panels are placed as in the reference, and the coyote patch colour reads correctly.
- The headset matches: olive cups with dark cushions centred on the ears, the rail-arm hanging reads clearly, and the mic boom runs from the right cup to just ahead of the right mouth corner.
- The hair_helmet variant works: no hair pokes through the shell, and hair shows naturally below the rim at the sides and nape.
- The front NVG mount block reads clearly in the front view.
- The game-distance silhouette agrees with the reference turnaround.

## Later stages
- Chinstrap/retention: in sheet-1 FRONT and LEFT, a thin dark strap runs down the cheek and jaw beside the ear cup. It is visible up close and in first-person or close cameras. A simple low-poly strap from the rail to under the chin (about 100–200 tris) is worth adding. It is not needed for game-distance readability.
- Camo detail, wear, velcro texture, screws and the cover fabric look are left for stage 05.

## Fixes
High/medium fixed automatically (1, 2); lows 3, 4, 5 assessed as easy quick fixes and fixed directly. See pass 2.
