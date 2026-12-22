# Game Asset Workbench

## Purpose

Create a fresh, standalone production repository for realistic characters, weapons and vehicles. The downstream target is a new online browser game. The repository owns editable Blender sources, a browser workbench, export validation and versioned runtime packages. The game owns movement, hit detection, ammunition, vehicle handling, physics simulation and network replication.

Use TypeScript, Vite and Three.js for the workbench. Use Blender for asset authoring and GLB plus JSON for the handoff. The game can use a different stack. Its integration depends on the published files and documented conventions.

## First release

Ship one realistic humanoid, one representative rifle and a tested pairing. Include locomotion, aim and reload, a downed clip, additive limb hit reactions and two character mesh LODs. Prepare the animation rig for future ragdoll mapping. V0.1 runs without a physics engine.

Create the vehicle source folder and define shared package conventions now. Add vehicle-specific metadata once a real seat and control setup can validate it. Ladder climbing, mantling, foot IK and reduced-bone variants follow a demonstrated need.

## Repository layout

```text
game-asset-workbench/
├── Image Reference Library
├── AGENTS.md
├── README.md
├── package.json
├── art/
│   ├── characters/
│   ├── weapons/
│   └── vehicles/
├── docs/
│   └── asset-contract.md
├── workbench/
└── scripts/
```

Use one npm project. Document install, development, build, validation and release commands in the README. Choose storage for large Blender sources and textures before committing them. Git LFS is an option if the host and storage budget support it. Publish runtime exports separately as versioned release packages. Include asset provenance and redistribution terms where applicable.

## Implementation order

### 1. Bootstrap and document the asset contract

Initialize Git, the workbench and the build check. Copy the agent instructions at the end of this file into root-level `AGENTS.md`. Define the first draft of `docs/asset-contract.md` before paired asset authoring.

Document asset IDs and versions, manifest version, meters, axes, roots, stable names, attachment transforms and clip marker times. Agree on the transform convention by attaching two exported blockouts in the browser. Have validation report missing files, duplicate IDs and references to missing nodes or clips.

**Acceptance:** A fresh checkout builds and loads sample exports. Invalid references produce an actionable error.

### 2. Block out the character and rifle together

Create a realistic humanoid with an editable Blender rig, stable deformation bones and a foot-level origin. Bake animation from the Blender controls onto the exported skeleton. Start with idle, walk and run, using in-place locomotion and recording walk and run reference speeds.

Block out the rifle with the intended grip angle, stock length, support-hand placement, magazine location and moving parts. Keep the rifle and character separately exportable. Add a character hand socket and weapon grip reference. Align those frames in the workbench, then inspect support-hand contact and shoulder fit.

**Acceptance:** The imported character is correctly scaled and oriented, animates cleanly and holds the exported rifle without manual offsets in the viewer.

### 3. Prove aim and reload before polishing the assets

Author hold, aim and reload against the intended rifle geometry. Export a support-hand target, muzzle, magazine reference and relevant moving parts. Add named clip markers for magazine removal and insertion and synchronize any weapon-side animation. Record compatible clips and any pairing-specific adjustments with the character and weapon versions.

Final geometry and textures can follow once the interaction geometry is stable. Recheck the pairing when grip, stock, magazine, attachments or animation timing change. The game can read presentation markers while retaining ownership of reload duration, ammo changes and firing eligibility.

**Acceptance:** The exported pair aims and reloads in the viewer. Hands, magazine and moving parts line up at the relevant markers.

### 4. Build the character and traversal testbed

Provide a browser workbench that loads the exported runtime package and offers
both inspection tools and repeatable physical scenarios.

The inspection view should support orbit, zoom, clip playback and scrubbing,
skeleton visibility, attachment displays, contact markers, manual LOD selection
and optional ragdoll-profile overlays.

Build a fixed traversal testbed with:

- flat ground, slopes, shallow steps and uneven terrain
- stairs and small drops
- a ladder with documented rung spacing
- a rope with documented hand-over-hand spacing
- low, medium and high vault obstacles
- mantle surfaces with documented ledge height and depth
- narrow ledges and clearance tests
- optional moving platforms when the target game requires them

Each fixture should expose its relevant dimensions. Add scripted scenarios that
exercise the full transition:

approach → enter interaction → traverse → exit → resume locomotion

Use the testbed to inspect hand and foot contacts, body clearance, root motion,
timing, facing direction and transitions back to normal movement. Start with
scripted traversal paths. The future game will decide whether traversal is
allowed, how collision works and how the player moves through the world.

Author idle, walk, run, turn, jump, fall and land clips. Record reference
locomotion speeds. Add additive hit reactions for the head, torso, left arm and
right arm, and trigger them while standing or moving. Add a downed clip. Keep
bone names stable for a later ragdoll adapter. An optional draft ragdoll
profile may describe collider shapes, offsets, joint anchors and limits and
appear as a static overlay.

Record traversal metadata with each clip, including reference ladder rung
spacing, rope hand spacing, climb speed, vault or mantle height, entry
clearance and exit clearance where applicable.

**Acceptance:**

- A revised animation can be re-exported and previewed without code changes.
- Limb reactions remain readable while running and blend back into the current
  pose.
- Ladder, rope, vault and mantle clips align with their reference fixtures.
- Hand and foot contacts remain plausible through entry, traversal and exit.
- The same exported package works in an independent browser scene.
- The testbed reports the measurements and package version used for each
  scenario.

### 5. Add LODs and measure performance

Author near and far character meshes with the same deformation skeleton and clips. Preserve the silhouette and important visual details. Use the same scene, camera, machine and number of animated pairs to compare file size, mesh and material counts, draw calls and frame time. Let the game choose its LOD thresholds and animation update frequency. Author a reduced skeleton and remap weights only if measurements show a need.

**Acceptance:** The far LOD remains readable at its intended screen size and measurements show what changes when it is used.

### 6. Publish and verify the handoff

The release contains:

- **Character package:** Rigged GLB, LODs, animation clips, attachments, locomotion reference speeds and hit region names.
- **Rifle package:** GLB with grip reference, support-hand target, muzzle, magazine reference and any moving parts or clips the pairing uses.
- **Pairing data:** Character and weapon IDs and tested versions, compatible clip references and any adjustments needed to reproduce the fit.
- **Documentation:** Manifest version, alignment and timing conventions, usage examples and verification notes.

Load the exact release in a clean browser scene outside the workbench. Demonstrate rifle attachment, aim, reload, marker lookup, limb reactions and LOD switching from the package and its documented conventions.

**Release gate:** Update one animation in Blender, publish a new package version and see it in the external scene by updating the package reference. Record checks actually run and any remaining manual checks.

## After v0.1

1. **Second rifle:** Change grip or magazine placement and verify which clips can be shared. Use support-hand IK if needed. Create a reload variant where the mechanism requires one.
2. **First vehicle:** Block out a seat, controls, entry and exit references, and hand and foot targets. Test one entry, seated pose and exit before final art. Publish a tested character–vehicle pairing.
3. **Traversal:** Add a fixed ledge and ladder setup when the game needs them. Document authored dimensions and contacts with the clips. The game owns climb eligibility and movement.
4. **Ragdoll:** Integrate the profile with the game's chosen physics engine and tune against actual collision geometry. Preserve the downed animation as a usable presentation option.

---

## Ready-to-copy AGENTS.md

Copy the text inside the following block to `AGENTS.md` in the new repo.

```markdown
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
```
