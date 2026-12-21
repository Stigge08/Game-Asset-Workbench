# Review: rugged_operator — stage 09 export — pass 09a

Reviewer: reference-reviewer agent (Sonnet). Render: `renders/09a_lods.png`, which shows the exported GLBs re-imported into an empty scene. Data: `renders/09_lod_export_report.json`, `export/manifest.json`.

Verdict: PASS WITH FIXES. At the review scale LOD1 shows no holes, collapsed parts or skin tearing. The baked colours match stage 08.

| id | severity | area | finding | suggested fix |
|---|---|---|---|---|
| 09a-1 | medium | Verification gap | The 10-figure strip is too small to rule out LOD1 problems in the fingers, the strap and pouch edges, the helmet rim and the headset boom mic. The boom mic is barely visible. | Render LOD1 alone at a larger size, with head and hand close-ups. Confirm the boom is present in both LODs. |
| 09a-2 | medium | Manifest | `screenHeightMin` is set on LOD0 only. The contract does not say how the last LOD switches. | Align the contract and the manifest, or state "last LOD has no minimum" in the contract. |
| 09a-3 | low | Baked colour, carrier back | The back plate looks greyer and more mottled than in 08, probably from AO or the 512 texture. | Accept it for the placeholder textures. Check again after stage 05. |
| 09a-4 | low | Baked colour, skin | The face and hands look slightly cooler and flatter than in 08b. | Compare numerically and fix only if the shift is visible. |
| 09a-5 | low | LOD1 shading | No normal-map seams or faceting at this scale. | None. |
| 09a-6 | low | Manifest | The reference speeds and markers are consistent. `hitRegions` leave out `root`. | Confirm that this is intended. |

## Matches well
- LOD0 and LOD1 have the same silhouette in rest and walk. The helmet, carrier, pouches, holster, straps, knee pads and boots are all intact, and nothing is missing compared with 08b.
- The colours match stage 08. No black or missing islands, and no alpha errors on the eyebrows, eyelashes or hair.
- The walk deformation matches 08b, with no tearing.
- The helmet hair shows and the bare-head `hair` node is hidden.
- The manifest is consistent with the report: 76 bones, 7 mesh nodes, `defaultHidden` and `removable` correct, budgets met, validator clean, CC0 provenance recorded.

## Applied (pass 09a, after this review)
- **09a-1 (medium):** fixed.
  - New detail sheet `renders/09a_detail.png`:
    - LOD1 alone in the walk pose (front, three-quarter, left);
    - head close-ups of LOD0 and LOD1 (front, three-quarter);
    - hand and belt close-ups of both.
  - The boom mic, helmet rim, headset cups, fingers, holster and straps are intact in LOD1.
  - New per-node triangle counts in the report: every node keeps geometry in LOD1.

    | Node | LOD0 | LOD1 |
    |---|---|---|
    | body | 9,844 | 2,676 |
    | clothing | 8,408 | 2,285 |
    | gear | 8,088 | 2,199 |
    | helmet | 2,048 | 668 |
    | headset | 624 | 368 |
    | hair | 3,344 | 909 |
    | hair_helmet | 3,344 | 908 |

- **09a-2 (medium):** fixed. The contract (section 6) now states the LOD switch rule: a LOD is used while the character covers at least its `screenHeightMin` of the viewport height, and the last LOD has no minimum.
- **09a-5:** no change.
- **09a-6 (low, easy):** no change needed. `root` carries no geometry and no motion in in-place clips, so it has no hit region.
- **09a-3 and 09a-4 (low):** left for the user. Recommendation: defer both to stage 05, which replaces the placeholder colour, AO use and skin maps.
