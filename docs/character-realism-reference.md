# Character realism reference

Read this before authoring, rigging or animating a humanoid in this repo. It turns research on anatomy, movement, load carriage and clothing into numbers and rules the Blender build is checked against.

First target: **Rugged Operator** (`Image Reference Library/Charachters/Rugged operator/`). He is 183 cm, 86 kg, an athletic male aged 34, in combat clothing with a plate carrier, belt kit, drop-leg holster, helmet with headset and knee pads.

**How to read the numbers.** Each value has one of three labels:

- **[S]** sourced: a citation is listed in [Sources](#sources).
- **[T]** textbook value: widely reproduced in biomechanics and clinical texts; verify against the primary source before using it for physics.
- **[R]** artist rule of thumb: use it as a check, not as a constant.

---

## 1. Body proportions

### Population baseline

| Measure | ANSUR II male (US Army, n = 4,082) | Label |
|---|---|---|
| Stature | mean 175.6 cm, SD 6.9; 5th–95th percentile 165.5–187.0 cm | [S] |
| Biacromial breadth | mean 41.6 cm, SD 1.9 | [S] |

At 183 cm the operator sits around the **85th–90th percentile**. Scale breadths with him; do not stretch an average body. Scaled biacromial breadth is about **43.3 cm**.

### Target dimensions at 183 cm

These use the Drillis & Contini segment ratios (as reproduced in Winter) **[T]**. The body generator must land within ±2 cm of each one.

| Landmark (height from floor) | Ratio × H | cm |
|---|---|---|
| Top of head | 1.000 | 183.0 |
| Eye | 0.936 | 171.3 |
| Chin | 0.870 | 159.2 |
| Shoulder (acromion) | 0.818 | 149.7 |
| Chest (nipple) | 0.720 | 131.8 |
| Elbow | 0.630 | 115.3 |
| Hip (greater trochanter) | 0.530 | 97.0 |
| Wrist | 0.485 | 88.8 |
| Knuckle | 0.377 | 69.0 |
| Knee | 0.285 | 52.2 |
| Ankle | 0.039 | 7.1 |

| Length / breadth | Ratio × H | cm |
|---|---|---|
| Upper arm | 0.186 | 34.0 |
| Forearm | 0.146 | 26.7 |
| Hand | 0.108 | 19.8 |
| Thigh | 0.245 | 44.8 |
| Shank | 0.246 | 45.0 |
| Foot length | 0.152 | 27.8 |
| Shoulder width (bideltoid) | 0.259 | 47.4 |
| Hip width | 0.191 | 35.0 |

**Sanity checks [R]:**

- About 7.5 heads tall (head ≈ 24 cm).
- Crotch near half of stature.
- With arms relaxed, the elbow is at the navel/waist and the fingertips reach mid-thigh.
- Arm span ≈ stature.

An athletic build reads through a broad trapezius and deltoid mass, a visible V-taper, and forearms thicker than average. It does not mean bodybuilder bulk. The sheets show a lean operator with a slight neck-forward posture.

### Arm girths

From ANSUR II, US Army men **[S]**. Flexed values are taken with the elbow at 90° and the fist clenched. A relaxed limb measures about 1–2 cm less.

| Girth | 5th | 50th | 95th | Operator target (relaxed, as modelled) |
|---|---|---|---|---|
| Forearm, flexed | 27.5 | 31.0 | 34.8 | **30.5 cm**: about 75th percentile flexed, a user request for strong forearms |
| Biceps, flexed | 30.3 | 35.7 | 41.8 | about 32 cm relaxed (measured 31.8) |
| Wrist | 16.2 | 17.6 (mean 17.59) | 19.1 | **17.5 cm** |

The forearm-to-wrist ratio has a median of 1.76 (1.63–1.91) **[R]**. The operator's ratio is 30.5 / 17.5 = 1.74. Forearms read strongly because the rolled sleeves leave them visible.

### Hands

- Thumb: two phalanges (proximal and distal). Its metacarpal joins only the trapezium, so it moves independently of the other metacarpals **[S]**. The rig needs a **separate CMC bone (`thumb_01`)** with its own opposition axis, angled about 45° out of the palm plane **[T]**.
- Finger phalanx lengths shrink from proximal to distal. The Fibonacci ratio claim is **refuted** **[S]**, so do not use it. Take proportions from the mesh.
- Gloves add 3–5 mm on each surface and stiffen the knuckles. Keep knuckle loops so the glove creases over the joints. Hand poses come from the *Tactical Gloved Hand Interaction Studies* sheet.

## 2. Segment mass and centre of mass

From Dempster's data as adapted by Winter **[T]**. Applied to 86 kg. These figures feed the later ragdoll profile and inform weight-shift posing.

| Segment | Mass fraction | kg (86 kg body) | COM from proximal joint (fraction of segment length) |
|---|---|---|---|
| Head + neck | 0.081 | 6.97 | — (near the ear canal) |
| Trunk | 0.497 | 42.74 | 0.50 |
| Upper arm | 0.028 | 2.41 | 0.436 |
| Forearm | 0.016 | 1.38 | 0.430 |
| Hand | 0.006 | 0.52 | 0.506 |
| Thigh | 0.100 | 8.60 | 0.433 |
| Shank | 0.0465 | 4.00 | 0.433 |
| Foot | 0.0145 | 1.25 | 0.50 |

**Gear adds 15–20 kg, mostly on the trunk** (see §5). That raises the combined centre of mass and moves it forward, because the front of the carrier is heavier than the back. Verify these fractions against the BMClab data file before copying them into a ragdoll config.

## 3. Joint range of motion

Values are healthy-adult active ROM as commonly cited from AAOS and clinical tables **[S]/[T]**. Set rig limit constraints at **these values**. Set ragdoll limits about 10% tighter. With gear on, use the **"Geared"** column for animation.

| Joint | Motion | Normal | Geared (operator) |
|---|---|---|---|
| Neck | flexion / extension | 45° / 45° | 40° / 30° (helmet hits the carrier collar) |
| Neck | rotation each way | 60–80° | 60° |
| Thoracic + lumbar | flexion | ~80° (combined) | carrier makes the thorax nearly rigid; bend comes from lumbar and hips |
| Thoracic + lumbar | rotation each way | ~30–45° | ~20° (carrier) |
| Shoulder | flexion / extension | 180° / 60° | 170° / 50° (straps) |
| Shoulder | abduction | 180° | 160° |
| Shoulder | internal / external rotation | 70° / 90° | 70° / 90° |
| Elbow | flexion | 140–150° | 135° (sleeve bunching + biceps) |
| Forearm | pronation / supination | 80° / 80° | same |
| Wrist | flexion / extension | 60–80° / 60–70° | 60° / 60° (glove cuff) |
| Wrist | radial / ulnar deviation | 20° / 30° | same |
| Hip | flexion / extension | 128° / 17° | ~110° / 17° (belt and pouches block deep flexion) |
| Hip | abduction / adduction | 33° / 14° | same |
| Hip | internal / external rotation | 42° / 44° | same |
| Knee | flexion | 0–135° | 0–130° (knee pad and cargo bulk) |
| Ankle | dorsiflexion / plantarflexion | 20° / 50° | 15° / 35° (high-top boot) |
| Ankle | inversion / eversion | 35° / 15° | 20° / 10° (boot) |

## 4. Locomotion

All locomotion clips are authored **in place** at **30 fps**. Each clip's reference speed is recorded in the manifest.

### Walk [S]/[T]

- **Cadence:** 115–120 steps/min unloaded **[S]**. Loaded, use about **112 steps/min**.
- **Stride:** 1.5–1.7 m (stride = two steps) **[S]**.
- **COM path:** smooth sinusoid, about **5 cm peak-to-peak vertically and laterally** **[S]**. Lowest point at double support, highest at midstance. Lateral sway goes toward the stance leg.
- **Phase timing [T]:** stance 60%, swing 40%. Two double-support periods of about 10% each.
- **Joint angles in the cycle [T]:**

  | Joint | Values |
  |---|---|
  | Hip | ~30° flexion at heel strike, ~10° extension at terminal stance |
  | Knee | ~15–20° flexion in loading response (shock absorption), near-straight at midstance, ~60° peak in swing |
  | Ankle | heel strike neutral, ~10° plantarflexion at foot-flat, ~10° dorsiflexion late stance, ~15–20° plantarflexion at toe-off |
  | Pelvis | rotation ~±4° (transverse), list (drop of swing side) ~5°, tilt ~±2° |

- **Counter-rotation:** pelvis and thorax rotate opposite each other. Arms swing opposite to the legs. The head stays stable to keep the gaze level.
- The classic "six determinants" model overstates how much pelvic rotation and list flatten the COM path **[S]**. Animate the angles above, but do not exaggerate them to "smooth" the body.

### Walk-to-run and speeds [S]

- The preferred walk-to-run transition is about **2.0 m/s** (7.2 km/h). Overground it is a gradual mix from 1.9 to 3.0 m/s, so blend clips across that band rather than switching at one speed **[S]**.
- **Reference speeds for v0.1 clips:**

| Clip | Speed | Cadence (steps/min) | Stride | Cycle | Frames @ 30 fps |
|---|---|---|---|---|---|
| `walk` | 1.4 m/s | 112 | 1.50 m | 1.071 s | 32 |
| `run` | 3.5 m/s | 165 | 2.55 m | 0.727 s | 22 |
| `sprint` (later) | 6.0 m/s | 190 | 3.79 m | 0.632 s | 19 |

Stride = speed ÷ (cadence ÷ 2 ÷ 60). Round the clip to whole frames and record the **exact** reference speed derived from the rounded length, so feet do not slide.

### Run [S]/[T]

- **Flight phase:** both feet are off the ground at once. Stance is under 50% of the cycle (duty factor < 0.5) **[S]**.
- **Contact time** drops as speed rises **[S]**. At 3.5 m/s use about 0.22–0.26 s of contact per foot **[T]**.
- **Foot strike:** rearfoot or midfoot at slow speed, forefoot when sprinting **[S]**. Boots favour rear and midfoot; use midfoot for `run`.
- **Vertical oscillation:** about 6–10 cm **[T]**. Lower oscillation correlates with better economy **[S]**, so do not bounce the character.
- **Swing knee** flexes about 90–110°. Arms bend about 90° at the elbow and swing mostly forward and back, slightly across the body **[T]**.
- **Trunk lean:** evidence on it is inconclusive **[S]**. Use a slight forward lean from the ankles (about 5–8°) plus the load lean from §5.

### Sprint, backward and sideways (clip batch 1) [S]/[T]

These clips play under the weapon upper bodies (`aim_*`, `ready_*`), which the game layers from `spine_01` up. The legs therefore keep the pelvis facing forward: its yaw only oscillates around zero, like the forward gaits.

| Clip | Speed | Cadence (steps/min) | Stride | Stance | Frames @ 30 fps |
|---|---|---|---|---|---|
| `sprint` | 5.2 m/s | 189 | 3.29 m | 28 % | 19 |
| `walk_back` | 0.97 m/s | 106 | 1.10 m | 66 % | 34 |
| `run_back` | 2.5 m/s | 180 | 1.67 m | 40 % | 20 |
| `walk_strafe_l`, `walk_strafe_r` | 0.93 m/s | 180 | 0.62 m | 60 % | 20 |
| `run_strafe_l`, `run_strafe_r` | 2.4 m/s | 240 | 1.20 m | 30 % | 15 |

- **Loaded sprint:** the unloaded `sprint` reference is 6.0 m/s (table above). Data on sprinting in armour is thin. Fit and load slow the sprint, but no study gives a clean percentage **[S]**. The game asked for about 5.2 m/s, so use the loaded rule from §5: a shorter stride and a cadence close to the unloaded one. Land on the forefoot or midfoot **[S]**, with the heel only brushing the ground. Use contact of about 0.18 s, a 12–15° forward lean (sprint plus load), and arms at about 90° at the elbow with a bigger swing than `run` **[T]**.
- **Backward walking:** it is slower than forward walking, with shorter steps, usually a lower cadence and a longer stance **[S]**. Contact goes toe first, then the heel; the foot leaves the ground heel last. Hip, knee and ankle patterns are close to a time-reversed forward walk **[S]** (Thorstensson 1986; Grasso et al. 1998). So build `walk_back` as a forward gait with backward-walking numbers, played in reverse.
- **Backward running:** it has a higher stride frequency and a shorter stride than forward running at the same speed. Stride length is what limits its speed **[S]**. The toe lands first. Build it the same way as `walk_back`.
- **Sideways while aiming:** step sideways without crossing the feet, hips square to the front **[T]**: lead foot out, trailing foot in. A long sidestep is about 0.6 m **[S]**. The stance width stays between about 0.2 and 0.8 m between the ankles, so the stride (one lead step plus one trailing step) is short. A natural sideways walk is therefore slower than a forward walk. The fast variant adds a flight phase (a shuffle): duty factor under 0.5, knees bent in an athletic stance.
- **Speed range in the game:** the game may play a locomotion clip up to 1.5× its `referenceSpeed`. The game wants 1.4 m/s and 3.5 m/s in every direction. The walking and running variants reach those within 1.5× (0.97 × 1.5 = 1.46, 0.93 × 1.5 = 1.40, 2.5 × 1.5 = 3.75, 2.4 × 1.5 = 3.6) without overstretching the gait.

## 5. Load carriage (the operator's gear)

**Weight on the body [S]:**

| Item | Weight |
|---|---|
| Plate carrier with plates + basic loadout | ~10–18 kg |
| Fighting load incl. weapon | ~16–20 kg |
| Medium plate | ~2.5 kg each |

**Use 17 kg** for the operator: carrier, belt, holster, helmet and a slung rifle.

**Motion effects:**

- **Forward trunk and head lean increase with load.** This is the most consistent finding **[S]**. Add about 3–6° of forward trunk lean to walk and idle.
- Armour and fighting load **increase double-support time, reduce the range of trunk tilt, and increase vertical hip excursion** **[S]**. Keep the shoulders quieter and let the hips do more work.
- **Stride-length findings conflict between studies** **[S]**. Use a slightly shorter stride with higher cadence, which the review also suggests reduces stress.
- The carrier makes the thorax rigid, so bends, crouches and pick-ups move into the lumbar spine and hips. Do not curl the upper back in the `crouch` or `pick up` poses.
- **Landing:** peak ground reaction force is 2–5× body weight for 30–100 cm drops, and higher with body-borne load **[S]**. Show a deep absorb (hips and knees flex, arms counterbalance) and a recovery of about 0.3–0.5 s. Less knee and hip flexion at contact means harder landings **[S]**, so a stiff-legged landing reads as wrong.
- Gear inertia makes the carrier and pouches lag by 1–3 frames on stops and turns. Do this with baked bone offsets, not physics (§7).

## 6. Clothing and gear behaviour

### Fabric

- **Combat shirt and trousers:** 50/50 nylon-cotton (NYCO) ripstop, **220–265 gsm (6.5–7.8 oz/yd²)** **[S]**. It is mid-stiff with a poplin-like hand **[S]**.
- **Visual consequence:** broad, angular folds with crisp ridges, **not** fine silky wrinkles. Folds rarely go below about 1.5 cm wavelength except where fabric is compressed hard (behind the knee, inside the elbow, rolled sleeves).
- **Camo:** a generic multi-terrain pattern (§11). Its scale must read at both LODs: blobs about 4–10 cm on the body. The pattern must stretch under tension (knees, shoulders, back) rather than slide.

### Fold vocabulary by location

These are the seven classic drapery folds **[S]**.

| Fold | Where on the operator | Why |
|---|---|---|
| **Pipe** | trouser legs below the cargo pockets; sleeve under the forearm | fabric hanging from one support |
| **Zigzag / compression** | back of knee, inside elbow, waist under the belt, boot blousing | a tube bent or compressed |
| **Spiral** | forearm sleeve and calf when the limb twists | cloth wrapped around a rotating cylinder |
| **Half-lock** | front of knee and elbow at sharp bends; ankles at the boot top | tube changes direction abruptly |
| **Diaper** | seat of the trousers between the thighs in a squat or kneel; slack straps between two anchors | fabric suspended between two points |
| **Drop** | strap tails, pull tabs, pouch flaps, sling slack | hangs from a single point |
| **Inert** | cloth resting on the ground in prone and crawl | lies limp on a surface |

### Anchors and tension

Fabric hangs from **anchors**. Folds radiate from the anchors toward the nearest bending joint, and tension lines run between anchors.

| Anchor | Effect |
|---|---|
| Shoulders and carrier straps | Shirt hangs from here. Tension runs diagonally across the back when arms reach forward. |
| Carrier bottom edge and belt | The shirt is trapped and compressed, so compression folds form around the waist. |
| Belt | Trousers hang from here. Pouches pull the belt down slightly at the front. |
| Drop-leg holster straps | Pin the thigh fabric. Expect folds above and below the straps, smooth fabric under them. |
| Knee pads | Rigid shells strapped over fabric. Fabric bunches above and below. |
| Boot tops (blousing) | Trousers tucked or bloused. Stacked compression folds at the ankle. |
| Rolled sleeves | A thin, flat roll (2–3 layers, about 1 cm proud of the sleeve, 3–4 cm wide) pushed to mid-forearm, as on the reference sheets. It grips the forearm and is rigid relative to it. |
| Gloves | Cuff covers the wrist. Velcro strap cinches it. |

### Rigid versus soft

| Rigid: one bone, no weights across a joint | Soft: skinned to the body |
|---|---|
| Plates and carrier body, helmet, headset cups, knee-pad shells, holster and pistol, magazines, pouches (as blocks), boots (lower), radio | Shirt, trousers, gloves (on finger bones), cummerbund edges, boot upper (to the shank) |

Straps, strap tails, sling, antenna and pull tabs are the only **secondary-motion** candidates.

## 7. Rig and deformation requirements

These follow from §1–6.

- **Deform skeleton (≤ 80 bones):**
  - root, pelvis, spine ×3, neck, head
  - clavicles, upper arms with 1 twist bone each, forearms with 1 twist bone each, hands
  - thumb ×3 (incl. CMC), four fingers ×3
  - thighs with 1 twist bone each, shanks, feet, toes
  - helpers: shoulder (deltoid), elbow (point), glute, knee (front)
  - sockets and gear bones (see `asset-contract.md`)
- **Order of fixes for joint problems:** topology and weights first, then twist and helper bones, then corrective shapes. Corrective shapes are not used in v0.1 because morph targets are costly in the browser **[S]**. Problem joints are the shoulder, underarm, elbow, hip/groin and knee **[S]**.
- **Topology:** at least 3 edge loops across the elbow and knee. The shoulder is laid out to survive a 170° raise. The face has loops around the eyes and mouth. Fingers have 3 loops per knuckle.
- **Limits:** rig constraints match §3. Joint centres follow anatomy: the knee axis sits slightly behind centre, the elbow axis below the epicondyles, the hip joint at the femoral head (not at the trochanter landmark). The femoral-head centre sits about level with the tip of the greater trochanter and 8–9 cm medial to its outer surface (heads about 17–18 cm apart in men; Bell et al. 1990 places it 30 % of the inter-ASIS distance below and 36 % lateral to the mid-ASIS point). The knee flexion axis runs through the femoral condyles, about 60 % of knee depth from the front.

## 8. Runtime cloth strategy (v0.1)

V0.1 has no physics engine. The game owns physics.

1. **Skinned clothing** with folds **baked into the normal map** from a high-poly cloth simulation in the A-pose. Large folds are kept in the mesh silhouette.
2. **Helper bones** keep volume at joints so pose-dependent folds read correctly.
3. **Secondary motion** (strap tails, sling, gear lag) is **baked into bones** inside each clip, from a Blender simulation or by hand. Bones are preferred over morph targets because they survive modifiers and LODs and cost little in the browser **[S]**.
4. **Later, on demonstrated need only:** spring bones at runtime, or a live cloth solver. These are heavier and bring clipping and tuning problems **[S]**.

## 9. Acceptance checklist

**Body**

- [ ] Height 183 cm ±1, foot-level origin, faces +Z in glTF (glTF spec front). §1 landmarks are within ±2 cm.
- [ ] Silhouette overlay matches the front and side of the turnaround sheet.

**Deformation**

ROM stress poses, each rendered to a contact sheet:

- [ ] arms overhead
- [ ] deep squat
- [ ] one-knee kneel
- [ ] prone on elbows
- [ ] rifle shouldered
- [ ] full neck turn

Every pose must pass these checks:

- [ ] no collapsed volume at shoulder, elbow, hip or knee
- [ ] no gear interpenetrating the body by more than 1 cm
- [ ] rigid gear never bends

**Cloth**

- [ ] Folds match the §6 fold map and anchors.
- [ ] Camo stretches rather than slides.
- [ ] Folds read at LOD0 and LOD1.

**Motion**

- [ ] Walk and run hit their cadence and stride within 5%.
- [ ] No foot sliding at the recorded speed in the workbench lane.
- [ ] Loaded lean is present.
- [ ] Head stays stable.
- [ ] Landing absorbs.

**Budget**

- [ ] Within the `asset-contract.md` limits.

## 10. Reference-sheet mapping

| Sheet | Used for |
|---|---|
| Weathered operator four-view turnaround | proportion and silhouette overlay, gear placement |
| Reference and gear studies | specs (183 cm / 86 kg / 34), palette, gear breakdown, head |
| Movement pose sheet | idle, walk, run, sprint, crouch poses |
| Six-pose tactical operator | kneel, prone, crawl, jump, land, slide |
| Six-pose traversal | ladder, vault, ledge (post-v0.1) |
| Six-pose multicam operator | turn, lean, cover, interactions (post-v0.1) |
| Gloved hand interaction studies | hand pose library, glove creasing |
| With stowed launcher | back-socket capacity (post-v0.1) |

## 11. Provenance and branding

- The body base comes from MPFB2 / MakeHuman. Its output is CC0. Record the MPFB version in the asset's provenance file.
- The reference sheets name real product styles (for example "Ops-Core style" helmet, "MultiCam"). **Model generic gear with no logos, trademarks or copied proprietary patterns.** Use a generic multi-terrain camo, a generic bump helmet and a generic carbine.

---

## Sources

**Anthropometry**

- [ANSUR II measurement definitions (UMTRI)](https://mreed.umtri.umich.edu/Anthro/ANSUR%20II%20Measurement%20Definitions.pdf)
- [Arm and wrist girth summaries (secondary source)](https://vanninwatches.com/articles/average-wrist-size)

- ANSUR II summary statistics, Gordon et al. 2014 — [DTIC ADA611869](https://apps.dtic.mil/sti/pdfs/ADA611869.pdf)
- [ANSUR II anthropometric database (DHA)](https://ph.health.mil/topics/workplacehealth/ergo/Pages/Anthropometric-Database.aspx)
- [ANSUR II public data, Penn State OpenLab](https://www.openlab.psu.edu/ansur2/)
- [ANSUR II data explorer](https://ergoassessment.cam/ansur-2-data-explorer/)

**Segment parameters**

- [BMClab: body segment parameters (Dempster adapted by Winter)](https://nbviewer.jupyter.org/github/demotu/BMC/blob/master/notebooks/BodySegmentParameters.ipynb)
- [Bionumbers 109721: segment masses (Winter)](https://bionumbers.hms.harvard.edu/bionumber.aspx?id=109721)

**Joint range of motion**

- [AAOS hip ROM normative table (PMC8167346)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8167346/table/table1-1941738120953418)
- [ROM standards comparison incl. AAOS (BMC Sports Sci Med Rehabil)](https://bmcsportsscimedrehabil.biomedcentral.com/articles/10.1186/1758-2555-4-32/tables/2)
- [CDC Joint Range of Motion Study](https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html)
- [Physiopedia ROM normative values](https://www.physio-pedia.com:443/Range_of_Motion_Normative_Values)

**Gait**

- [Kinematic analyses of gait (OUHSC)](https://ouhsc.edu/bserdac/dthompso/web/gait/KNMATICS/gait.htm)
- [Gait review, cadence and stride (PMC2816028)](https://pmc.ncbi.nlm.nih.gov/articles/PMC2816028)
- [Quantitative evaluation of the major determinants of human gait, J Biomech 2014](https://www.doi.org/10.1016/j.jbiomech.2014.02.002)
- [AAPM&R: biomechanics of normal gait](https://now.aapmr.org/biomechanics-normal-gait/)

**Walk-to-run transition**

- [Transition from walking to running](https://en.wikipedia.org/wiki/Transition_from_walking_to_running)
- [Preferred transition speed (PubMed 16286854)](https://pubmed.ncbi.nlm.nih.gov/16286854/)
- [Overground gait transitions (arXiv 2501.00720)](https://arxiv.org/html/2501.00720v3)

**Running**

- [Running economy and biomechanics review (PubMed 26816209)](https://pubmed.ncbi.nlm.nih.gov/26816209/)
- [Running technique and economy (PubMed 28263283)](https://pubmed.ncbi.nlm.nih.gov/28263283/)
- [Running biomechanics meta-analysis 2024 (Sports Med)](https://link.springer.com/content/pdf/10.1007/s40279-024-01997-3.pdf)
- [Running gait variables (PMC8323463)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8323463)

**Backward and sideways gait**

- Thorstensson A. 1986, How is the normal locomotor program modified to produce backward walking? Exp Brain Res 61:664–668.
- Grasso R, Bianchi L, Lacquaniti F. 1998, Motor patterns for human gait: backward versus forward locomotion. J Neurophysiol 80:1868–1885.
- [Backward walking: spatiotemporal parameters (PMC9674413)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9674413/)
- [Backward walking gait analysis, Donno et al. 2023 (Sensors 23:4671)](https://re.public.polimi.it/retrieve/67fbaf94-3969-4805-beb5-c00192b730b5/7.%20Donno%20Sensors-23-04671.pdf)
- [Backward walking: complexity, symmetry and variability, Walsh & Taylor 2019](https://radar.brookes.ac.uk/radar/file/5253486a-e714-4c9d-9ffd-9e48db30db4b/1/Complexity%20symmetry%20variability%20-%202019%20-%20Walsh%20Taylor.pdf)
- [Backward running mechanics (University of Oregon)](https://pages.uoregon.edu/btbates/backward/alan2.htm)
- [Backward running: stride frequency and length (CORE 161882308)](https://core.ac.uk/download/161882308.pdf)
- [Sidestep and crossover strategies (PMC4362666)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4362666)
- [Lateral step length (PMC6501204, figure 3)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6501204/figure/F3)
- [Sprinting with body armour and load (DTIC ADA617177)](https://apps.dtic.mil/sti/pdfs/ADA617177.pdf)
- [Armour fit and mobility (Montana State ScholarWorks 1/8704)](https://scholarworks.montana.edu/handle/1/8704)

**Load carriage**

- [Effects of military load carriage on kinematics of gait (PubMed 20496244)](https://pubmed.ncbi.nlm.nih.gov/20496244/)
- [Natick: body armor and fighting load effects (DTIC ADA332749)](https://apps.dtic.mil/sti/pdfs/ADA332749.pdf)
- [Walsh & Low 2021: military load carriage review](https://radar.brookes.ac.uk/radar/file/48e81c11-9b2d-4b2c-ac64-f32100d482c8/1/Military%20load%20carriage%20-%202021%20-%20Walsh%20Low.pdf)
- [Attwells et al. 2006 (Warwick WRAP)](https://wrap.warwick.ac.uk/53203)
- [Army plate carrier weights (army.mil)](https://www.army.mil/article/28822)
- [Plate carrier loadout weights (vendor blog, rough guide)](https://crateclub.com/blogs/loadout/how-much-does-a-plate-carrier-weigh-understanding-the-weight-of-tactical-gear)

**Landing**

- [Landing with body-borne load (PMC6364912)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6364912)
- [Landing flexion and GRF (PMC3737885)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3737885)

**Hand**

- [Metacarpal–phalanx proportions (PMC2423386)](https://pmc.ncbi.nlm.nih.gov/articles/PMC2423386)
- [Fibonacci and the hand (Kellogg / J Hand Surg)](https://www.kellogg.northwestern.edu/academics-research/research/detail/2003/the-fibonacci-sequence-relationship-to-the-human-hand)
- [Hand](https://en.wikipedia.org/wiki/Hand)

**Cloth folds**

- [Proko: review of the 7 folds](https://www.proko.com/lesson/a-review-of-the-7-folds)
- [Pluralsight: fold types for drawing clothing](https://www.pluralsight.com/blog/creative-professional/the-6-fold-types-every-illustrator-should-know-for-drawing-clothing)
- [Hogarth, *Drawing the Draped Figure* (Dover)](https://mitpressbookstore.mit.edu/book/9780486418025)

**Fabric**

- [Carrington 50/50 ripstop specs](https://www.carrington.co.uk/en/fabric/nevada)
- [Rocky Woods NYCO ripstop](https://rockywoods.com/products/mid-weight-nylon-cotton-ripstop-duro-cam-sold-per-yard)
- [Canadian NYCO cloth specification (annex C4)](https://canadabuys.canada.ca/documents/pub/att/2020/03/20/8ff67275b971fbf4a1d57f47ddaf60d0/annex_c4_-_specification_for_cloth_nyco_multicam_ow_repellent_treated_-_en_v0-1bc.pdf)

**Rigging**

- [Autodesk: pose space deformation](https://help.autodesk.com/cloudhelp/ENU/MayaCRE-CharacterAnimation/files/GUID-00699C13-8CA1-450C-937D-57C7B3DFD8C6.htm)
- [O'Reilly: correctives](https://www.oreilly.com/library/view/a-complete-guide/9781000934786/xhtml/C_030_c27.xhtml)

**Runtime cloth**

- [Codrops: Blender cloth simulation to three.js (2025)](https://tympanus.net/codrops/2025/08/20/exporting-a-cloth-simulation-from-blender-to-an-interactive-three-js-scene/)
- [Spring Decomposed Skinning (Eurographics)](https://bartuakyurek.github.io/publications/SDS)
- [three.js forum: cloth physics to glTF](https://discourse.threejs.org/t/cloth-physics-to-gltf/6561)
- [Blender glTF exporter manual](https://docs.blender.org/manual/en/3.5/addons/import_export/scene_gltf2.html)
