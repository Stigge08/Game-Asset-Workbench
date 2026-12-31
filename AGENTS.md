# Agent instructions

## Purpose

This standalone asset pipeline produces realistic characters, weapons and
vehicles for a new online browser game. It owns Blender sources, a browser
workbench, export validation and versioned runtime packages. The integrating
game owns gameplay rules, network replication and physics simulation.

## Workflow

1. Read README.md and docs/asset-contract.md before changing the pipeline.
2. Check the branch and working tree. Preserve unrelated work. Use a branch
   from current main and a pull request for review.
3. Define the expected behavior and verification before implementation.
   Deliver small changes through authoring, export and browser preview.
4. Run relevant checks and report what actually ran. Update the asset
   contract when the exported format or conventions change.

## Authoring

- Start new 3D assets in Blender and preserve editable sources and provenance.
- Use realistic proportions, readable silhouettes and natural motion.
- Maintain documented units, axes, origins and stable bone and node names.
- Export the deformation skeleton and bake Blender animation controls.
- Author in-place locomotion by default and record reference speeds.
  Document reference dimensions for traversal clips when introduced.
- Start with near and far meshes on the shared rig. Add reduced-bone variants
  after measuring the need, then remap weights and verify playback.

## Shared templates

- Build every asset family (characters, weapons, vehicles, tools) from one
  shared, versioned template in `art/<family>/_template/`. It holds the
  scripts, skeleton or node layout, animation, export settings and checks
  that all assets of the family share. The humanoid template is described
  in docs/humanoid-template.md.
- An asset folder holds only what makes that asset different: a spec file
  (for example `character.json`), optional per-stage overrides, README,
  reviews, latest renders and the export package. Never copy template
  scripts into an asset folder.
- Make shared improvements in the template, bump its version and record
  the change in its changelog. Rebuild the affected assets from the changed
  stage, validate them and review the family's reference asset. Each
  manifest records the template version it was built with.
- When an asset does not fit, add a setting or a variant class (for example
  a body class or vehicle class) to the template instead of forking it.
- For the first asset of a new family, take paths and per-asset values as
  inputs from the start. Extract the template once that asset ships, and
  prove the extraction by rebuilding it to match the shipped package.
- Keep only the latest render of each view per asset, plus report files.
  Delete superseded images once a pass is approved
  (`npm run renders:prune -- <asset> --apply`).
- Humanoid characters (art/characters/_template/README.md):
  - New character: `npm run char:new -- <name>`, edit its `character.json`,
    then `npm run char -- <name>`. A body class's reference character
    also builds the class clips; the others use its animation package.
  - Template change: edit `_template/`, bump `template.json` and the
    changelog, run `npm run char:rebuild-all -- --from <stage>`, validate,
    and review the reference character. A clip change also bumps the body
    class's `animations.version`.

## First and third person

- Design every character, weapon, grenade, tool and clip for both views:
  third person, as every other player sees it, and first person, for the
  local player.
- Weapons, grenades and tools use one model in both views, with the same
  sockets and markers. Give each a close-up detail level for first person,
  with texture and modelled detail where the player looks: sights, grip,
  top of the receiver and the hands' contact points.
- First person uses arms-only meshes that the template cuts from each
  character's own outfit, on the shared skeleton, and its own clip set
  posed for the camera, built in the same pipeline. Define the camera
  socket and first-person conventions in the asset contract before
  authoring them.
- Once the first-person view exists in the workbench, check new work in
  both views.

## Team marks

- The owner's rule of 31 December: every new asset that belongs to a side has a
  clear mark that shows which team it is, readable at the distance where
  players meet it. For example armbands on soldiers, flags on cars, a line with
  the team's name round a ship.
- Build one model for both sides. The mark is a part or texture of its own that
  the game switches, so it costs no second model.
- Names as in the game: Iron Division and Rebels. Colours so far, from the
  hangar ship: steel blue `#23507f` and burnt orange-red `#a8421c`.
- Keep the mark on every level of detail, and describe it in the asset contract.

## Asset pairings

- Define attachment frames and animation marker conventions in the asset
  contract before authoring paired assets.
- Match the intended interaction dimensions in Blender blockouts before
  animating. Check hands, grips, moving parts and timing in the exported pair.
- Publish tested pairings with asset IDs, versions, compatible clips and
  any required alignment data. Recheck when geometry, transforms or markers
  change.
- Use animation markers as presentation cues. The game decides reload
  completion, ammo changes, seat occupancy and other gameplay outcomes.
- Design and animate every character for the standard loadout in the asset
  contract: a heavy (launcher), medium (carbine) and light (gun) weapon,
  grenades and an optional tool. One item is in hand; the rest stay stowed,
  with both heavier weapons on the back at the same time. Weapons, grenades
  and tools are separate removable assets that are drawn, used and stowed
  by animation.

## Workbench and animation

- Use TypeScript, Vite and Three.js. Load the same runtime assets that ship.
- Keep the viewer and movement room focused on repeatable character and
  equipment tests. Test limb reactions while idle and moving.
- V0.1 uses a downed clip and has no physics-engine dependency. Preserve a
  rig suitable for optional ragdoll mapping. Draft collider and joint
  profiles can be inspected as overlays. Verify actual physics in the game.

## Runtime packages and verification

- Publish GLB assets and a versioned manifest. Document compatibility and
  preserve existing names within a compatible package version.
- Keep packages portable. Include only runtime assets, pairing data and
  documentation needed by integrators.
- Run the type check, relevant tests and build for code changes. Validate
  exported files and references for asset changes.
- Compare browser performance with the same scene, view, device and load.
- Before a release, load the published package in an independent browser
  scene and record the results and any outstanding checks.

## Character realism

- Read docs/character-realism-reference.md before authoring, rigging or
  animating a humanoid. Check proportions, joint limits, gait numbers and
  cloth rules against it, and update it when new research changes a value.

## Review on every pass

- After every authoring pass, render the stage and always run the
  `reference-reviewer` agent (.claude/agents/reference-reviewer.md). It
  compares the renders with the reference sheets and returns a ranked list
  of differences. Give it the list of changes made in the pass. It reviews
  only those changes, plus any plainly visible high-severity problem.
- Save each report in the asset's `reviews/` folder as
  `<stage>_pass<n>.md`.
- Always fix every high and medium finding without asking. Fix, render
  and review again until no high or medium finding remains.
- Fix a low finding directly too when it is an easy, quick fix. Leave the
  other low findings for the user. Once all high and medium findings are
  fixed, show the user the renders, the full review and the remaining low
  findings, with a recommendation for each. The user decides which of them
  are fixed, deferred or dismissed.
- Do not move to the next pass or stage until the user has approved it.
- If you find yourself waiting for an approval, go on with the next item on the
  list until the user comes to give it. The item that waits stays where it is:
  do not start its next stage or merge it before the approval.

## Tools and authorship

We create every asset ourselves, using only free tools.

- **Authoring:** all meshes, rigs, animation, textures and materials are made in this repo by our own scripts and edits.
  - No purchased or marketplace assets, asset-store packs, paid scans or paid motion capture.
  - No ripped or extracted game assets.
- **Tools:** use only free software.
  - Currently in use: Blender, MPFB/MakeHuman, Node.js, Vite, TypeScript, Three.js, glTF Transform, meshoptimizer, ktx2-encoder (Basis Universal) and sharp.
  - Do not introduce paid tools or subscriptions, for example Substance, ZBrush, Marvelous Designer, Maya or Houdini, or any paid add-on.
  - A free tier that limits commercial use counts as paid.
  - One approved exception: Audio Studio MCP with Stable Audio 3, for sounds only.
    It covers no other tool, and not its song feature. Register with Stability AI
    before any commercial use. The licence ends when total yearly revenue from any
    source passes USD 1 million. Show the credit "Powered by Stability AI", never
    present the sounds as made by a person, and label every file with its tool,
    model, prompt, seed, date and licence (art/sounds/_template/README.md).
  - For speech: Kokoro 82M through kokoro-onnx (free, Apache 2.0, run on our own
    computer), approved by the owner for the radio voices in art/sounds/radio.
    Only the model's own voices, never a copy of a real person's.
- **Free base data:** generated output from free tools may be used as a starting point when its licence allows redistribution in a game, for example MakeHuman CC0 bodies and system assets. Record each in the package `provenance` and in the asset README. Anything else needs approval first.
- **Images in `Image Reference Library/`** are references only. Never trace, project or ship them as textures.
- Before adding any dependency, tool, download or asset, check that it is free and that its licence fits. State the licence in the change.
