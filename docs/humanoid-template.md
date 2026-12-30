# Humanoid template

Status: agreed 2026-12-22. Steps 1 to 4 done (template 1.3.0); step 5 to follow.

All human characters are built from one shared, versioned template,
`humanoid_base`, in `art/characters/_template/`. A character folder holds
only what makes that character different. An improvement made in the
template reaches every character on its next rebuild.

The template is extracted from the Rugged Operator v1 (package 0.6.0), which
is the first character and the template's reference character.

## Decisions

| Question | Decision |
|---|---|
| Skeleton and clips | One shared deform skeleton (67 bones, names and sockets as in the asset contract) and one shared clip package, `humanoid_anims`, for every character. |
| Height range | A character differs in height by uniform scale only, within ±5 % of the template's 1.83 m (about 1.74 to 1.92 m). Clips, traversal reference dimensions and reference speeds scale with it. A larger range needs a new body class. |
| Reference character | The Rugged Operator reviews every template change until more characters exist. After that, the reference plus a spot check of the others. |
| Character range | Military operators only for now: one body class (`male_operator`). Civilians, female or heavy builds are added later as body classes, each with its own skeleton proportions and clip set. |

## Layout

```
art/characters/
  _template/                    humanoid_base, versioned (semver)
    README.md                   version, what it provides, changelog
    stages/                     build stages 01_body.py … 10_pairing.py and common.py
    body_classes/               shared body shape per class (male_operator.json)
    gear/                       parametric gear builders (boots, gloves, belt,
                                carrier, helmet, holster, pads)
    template.json               template id and version
  (art/animations/<class>/export/   the class animation package: <class>_anims.glb, <class>_anims_later.glb + manifest)
  <character>/
    character.json              spec: height, mass, body targets, skin, hair,
                                face, outfit, gear list and options, palette,
                                reference sheets
    overrides/                  optional per-stage additions for this character
    README.md  reviews/  export/
    renders/ source/ textures_master/    gitignored
```

Paths come from the character being built, never from the script location.

## What is shared and what is per character

| Template | Character |
|---|---|
| Skeleton, bone and socket names, joint limits, control rig | Body shape targets, height (within the scale range), mass |
| Skinning method, cloth and gear binding rules | Face, skin tone, hair, eyes |
| All clips: locomotion, weapons, traversal, crouch, downed, hits | Outfit choice and colours |
| Loadout and pairing logic, LOD and export settings, budgets | Gear selection and options |
| Texture and camo generator (palette is an input) | Camo palette and wear level |
| Gear builders | Signature extras, if any |
| Validation, testbed scenarios, review checklists | Reviews, latest renders, export package |

## Commands (step 4, done)

- `npm run char -- <name> [--from <stage>]` builds one character (done in step 1).
- `npm run char:rebuild-all -- --from <stage>` rebuilds every character from
  a stage onwards.
- `npm run char:new -- <name>` creates a character folder with a starter spec.
- `npm run renders:prune` keeps the latest image of each view and every
  report file.

## How a template change reaches every character

1. Change the template, bump its version and add a changelog line. A change
   to a skeleton name, a socket or a clip name is a major version and needs
   a contract update.
2. Rebuild from the earliest stage the change touches: a rig change re-runs
   06 to 10, a clip change only the clip package and 09.
3. Validate every character. Run the reference reviewer on the reference
   character, then spot-check the others.
4. Each character manifest records `template: humanoid_base@<version>`, so
   an out-of-date character is visible.

## Steps

| Step | Work | Done when |
|---|---|---|
| 1. Extract | Move the stage scripts unchanged into `_template/stages`, with paths taken from the character (`CHARACTER`, set by `npm run char`). No behaviour change. | A full rebuild of the Rugged Operator matches 0.6.0: same triangle counts, bone count, clips and report numbers. |
| 2. Separate data | Move his values into `rugged_operator/character.json` and the shared body shape into `body_classes/male_operator.json`. The stages check that every field is present. | The rebuild still matches 0.6.0. |
| 3. Shared clips | One animation package per body class (`animations.male_operator`), written by the class's reference character; manifests record the template version. Update the contract, workbench and integration scene. | The Rugged Operator plays the shared clips in the testbed with the same scenario results. |
| 4. Tools | The commands above (`char:new` writes a starter `character.json`); AGENTS.md workflow update. | A new character folder builds end to end. |
| 5. Prove it | A second operator that differs in body, face and outfit. | It ships using only its own folder plus the template. |

## Notes from steps 1 and 2

- The stages stay whole scripts that import each other; a separate `lib/` split was dropped
  because it would add risk without changing what a character can do.
- No neutral defaults: a character must give every field, so nothing is built from a value nobody
  chose. `char:new` (step 4) starts a new character from a copy of the reference spec.
- Height scale is not built yet. A scaled character would scale its speeds and traversal
  distances, and its held weapons would need counter-scaling, so the support hand can miss the
  weapon by up to about 2 cm at ±5 %. It is added when a character first needs a different height.
- Face and race targets can move the head and neck joints by a few millimetres. Step 5 checks that
  a second character's skeleton matches its class; if not, the rig stage takes the joint positions
  from the class body.
- Gear choice per class (different armour, helmet or clothing) is added when the first class that
  needs it is built, as options of the gear builders.

## Other asset families

Weapons and vehicles follow the same rule (AGENTS.md, Shared templates).
Weapons already share `art/weapons/_shared/weapon_lib.py`; that becomes
`art/weapons/_template/` when the weapon scripts are next reworked. Vehicles
start with per-asset inputs from their first asset.
