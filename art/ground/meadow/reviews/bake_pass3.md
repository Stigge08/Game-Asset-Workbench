# Review: ground.meadow — ground bake — pass 3

Verdict: PASS WITH FIXES. There are no high findings and no visible seams or waves, but the mid-scale structure does not survive to distance. That is best fixed in the ground material rather than in the 3 m tile.

## Pass 2 findings

| Pass 2 finding | Status |
|---|---|
| 1. Mid-scale structure (medium) | Still open in the game view |
| 2. Washed-out clover (medium) | Resolved to low: colour is deeper, leaflets still soft |
| 3. Clover bright in occlusion (low) | Still open |
| 4. Bright straws repeating (low) | Resolved |
| 5. Missing clump normal (low) | Resolved: added, very subtle |

## Findings

| # | Change | Severity | Image | Finding | Concrete fix |
|---|---|---|---|---|---|
| 1 | Mid-scale patches | medium | `web_ground.png`, `web_grove.png`, `review_tiled4x4.png` | Beyond about 5 m the turf is one flat, even olive with fine noise. The softened 20–50 cm patches do not read (`macroContrast` is 0.0075), so it looks like carpet beside a big-studio terrain. Close up the variation is also weak (`review_close.png`). | Do not strengthen the patches in the tile again, since that brought the waves back. In the ground shader, add world-space variation that does not repeat every 3 m: two noise scales of about 4 m and 20 m, blending lush to dry (roughly ±10% value, with a slight hue shift towards yellow-brown) and a small roughness change. If it must work in the tile alone, this finding will stay. |
| 2 | Clover colour | low | `review_close.png`, `review_seam.png` | Clusters now sit in the turf, but read as soft grey-green or blue-green blobs. Chevrons and leaflet edges are not visible. | Shift the hue slightly warmer, add a 1–2 px darker rim or gap between leaflets, and widen the chevrons to at least 3 px. |
| 3 | Low fixes: occlusion | low | `ao.png` | Clover leaflets are still the lightest, flattest shapes, so the clusters stand out clearly in this map. | Multiply clover AO by about 0.9, or add darkening between overlapping leaflets, to bring it to the grass blade values. |
| 4 | Repeat | low | `albedo.png`, `review_close.png` | The straws are fixed, but a few odd shapes could be found again: tan clover leaflets, one bright clover (right of centre in the close view) and one pale broad leaf (upper centre). I could not pick them out in the eye-height screenshot. | Pull these few towards the mean clover and grass values. |

## Tiling, waves and seams

- **Seams:** none visible in `review_seam.png`.
- **Waves:** none in `review_tiled4x4.png` or `web_grove.png`. Softening the patches solved this.
- **Repeat grid:** not readable at distance. `web_ground.png` has a very faint row-like grain in the middle distance, but I cannot attribute it to the tile with confidence from a still, so it is not counted as a finding.

## Outside this pass

- None.

## Matches well

- Muted, natural green with a good balance of live blades, straw and soil.
- Fine detail near the camera reads as real turf at eye height.
- No landmark is obvious at distance.

## Later stages

- The 3D grass will break up some of the flatness near the camera, but probably not past its draw distance. Check finding 1 again with the grass in, including the transition where the blades fade out.

## Recommendation

The bake can be accepted as the base tile. Handle finding 1 in the terrain material, and treat findings 2–4 as optional polish (3 and 4 look like quick fixes).
