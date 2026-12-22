# Review: Rugged Operator, stage 05 textures, pass 05b (review pass 5)

Scope: bare-head hair, skin tone, alpha only on brows and lashes, brow and lash colour, workbench shadow bias.
User complaint: with the helmet removed, "it looks like a bald black man on a white man's body".

Verdict: PASS WITH FIXES. The "bald black man" complaint is fixed. Skin now reads as a light sun-tanned white man, and the hair reads as dark brown and matte. The hair is too light and too flat to match the reference, and the skin lacks the weathering and stubble the reference shows.

## Findings
| # | Change | Severity | Render shows | Suggested fix |
|---|---|---|---|---|
| 1 | Hair shell | Medium | Mid-brown on screen, smooth plastic-looking cap, sharp clean even hairline, grain invisible | Darken to about sRGB (0.15, 0.10, 0.07); stronger grain and strand-scale noise (±25%); lighter scalp show-through at the hairline; noisy hairline fade |
| 2 | Stubble and weathering | Medium | Smooth clean skin, no stubble on jaw, chin or upper lip | Stubble layer on jaw, chin and upper lip, denser toward the chin; low-frequency mottling |
| 3 | Eyes, brows, lashes | Medium | Brows brown, but lashes and lower lids draw a thick black "eyeliner" | Thinner, lighter lash line tinted toward skin-brown; brow alpha about 0.8 |
| 4 | Skin tone | Low | Workbench face good; ears and neck a touch lighter or pinker than the face | Optional: about 0.03 more red on ears and neck. Do not tune against Blender renders |
| 5 | Temples | Low | Hard brown band between temple skin and hair; clean diagonal sideburn | Soften the temple blend from 2.5 cm to about 4 cm |
| 6 | Shadow bias | Low | Acne gone on the face; faint banding on the neck and under the chin | Raise the normal bias slightly |

## Matches well
- Skin reads as light sun-tanned Caucasian with the helmet on and off.
- The black seam lines along the jaw and neck are gone.
- Hair is matte and opaque, with no gloss or near-black look.
- Shadow acne is removed from the face and weapons.

## Later stages
- Facial detail (scars, dirt, pores) and a strand hair mesh, if wanted.
