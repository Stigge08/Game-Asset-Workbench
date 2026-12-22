# Review: rugged_operator — 08d animation — pass 1

Reviewer: reference-reviewer (Opus 5.5, effort high). Input: 46 workbench
sheets in `renders/08d_review/` (package 0.5.2), the 08b and 08c reports,
contract section 8, and the user's notes 1–5.

**Verdict: PASS WITH FIXES overall, with three REDO items:** draw_heavy/stow_heavy,
vault_low, and stairs (the new clips). The rest of the set reads correctly at
game distance. The main problems are the low-ready and aim head posture, the
zombie arms in jump and fall, the weak arm hits, and the wind-up in
grenade_throw.

## Findings

| # | Clip | Sev | Time / view | Problem | Concrete fix |
|---|---|---|---|---|---|
| 1 | draw_heavy, stow_heavy | high | draw 0.23–1.07 s, stow 0.73–1.57 s; right + back34 | Right upper arm 28.3° past the shoulder limit. The elbow goes straight back at shoulder height and the right hand ends behind the left shoulder blade; the arm reads as passing through the carrier. 197 launcher vertices inside the body. Cause: the launcher grip lies across the spine. | Rebuild per note 4. Never target a hand behind the spine. Right arm: extension ≤40°, internal rotation ≤50°. |
| 2 | ready_medium (end of draw_medium) | high | whole loop; draw 1.25–1.50 | Head pitched about 35–40° down; he looks at the gun instead of scanning. | Raise head + neck about 25°: face near vertical, gaze 5–10° below horizontal, neck flexion ≤10°. Keep muzzle 35° down. Fix aim (#5) first, then add the lift. |
| 3 | vault_low | high | whole clip | 0.83 m/s with very uneven pelvis speed (0.47 → 0.5 → 1.7 → 0.2 m/s). Starts and ends feet-together: stop, step, stop. 11.6 mm floor penetration at 0.50 s; 9.6 mm/frame ball slide at 0.43 s. | Re-key (note 1). Don't just compress time. |
| 4 | stairs scenario | high | stairs_drops 1.4–3.4 s | Feet sink into treads, down to −32 cm. | New stair clips (note 2). |
| 5 | aim_medium | medium | loop | Head bowed about 30°; eye 22.7 mm off the sight line (aim_heavy 0.9 mm). | Raise head 12–15°, rest as neck protraction. Raise butt 2–3 cm. Eye error < 5 mm. |
| 6 | draw_medium, stow_medium | medium | draw 0.75–1.00 s | Rifle passes through right hip and holster (93 verts inside). Right shoulder 2.4° over at 0.43–0.57 s. | At `side_m` (0.95 s) move rifle 6–8 cm out (x −0.36 → −0.43) and 5 cm back. Ease the 0.45 s reach by 3°. |
| 7 | grenade_throw | medium | 0.90–1.13 s | Wind-up hand beside the helmet, only 8 cm behind the shoulder. Hand misses target by 29.5 mm; shoulder 7.6° over at 1.13 s. No pin pull. | Cocked hand 25–30 cm behind and 15–20 cm above the shoulder, elbow at shoulder height ~90°. Twist −12 → −20°, pelvis yaw −20 → −30°. Pin pull 0.55–0.75 s at the sternum. Recovery 1.5 → 2.0 s. |
| 8 | jump_start, fall | medium | jump 0.40–0.50, fall loop | Arms dead straight forward ("zombie"). Takeoff knees still ~20° bent, heels barely up. | Takeoff: knees ≤10°, ankles plantarflexed 30–35°, arms driving up 110–130° with elbows 20–30°. Air/fall: arms abducted 45–65°, forward 20–30°, elbows 40–60°, knees 60–80°, flail ±10°. |
| 9 | hit_arm_l, hit_arm_r | medium | 0.07–0.22 s | Reads as torso twist only; hand moves 5–8 cm. | Shoulder extension +20–25°, abduction +10–15°, elbow +25°, clavicle +8°, hand opens; trunk twist 8–10° and head 10° toward the hit. |
| 10 | testbed | medium | — | Stair fixture rise 0.18 vs contract 0.175. | Set the stairs to 0.175 × 0.28. |
| 11 | land | low | 0.14 s | Arms hang to the knees, head drops at absorb. | Arms abducted 30–45°, hands at knee height out to the sides; head up 15°. |
| 12 | reload_medium, reload_light | low | 1.57–1.67, 1.50–1.73 s | Left upper arm 3.4° / 4.1° over limit at the pouch. | Pouch hand target 3 cm forward, or pole elbow 10 cm outward. |
| 13 | docs | low | — | 08b comment says the launcher is stowed "muzzle down"; contract and renders say muzzle over the left shoulder. | Fix the comment. |
| 14 | testbed camera | low | scenario_vault_low 4.3 s | Tall fixture blocks the follow camera mid-vault. | Semi-transparent occluders while following, or raise the camera. |

**Helmet in downed:** the helmet stays on in every downed frame in these
renders. Likely the skinned-bounds culling; recheck with a low camera.

## User's notes

### 1. vault_low speed
Re-key instead of retiming. One walk cycle, 32 frames (1.067 s), travel ≈ 1.49 m,
linear pelvis forward keys (±3 %). Start and end on walk's `foot_l_down`
phase. Left heel strikes ~0.40 m before the face; right lands ~0.30 m past
the back face at ~0.55 s. Lead (right) hip 75–85°, knee 100–110° at the
crest (~0.33 s), sole ≥8 cm over the top; pelvis rises 5–7 cm. Trail (left)
toe-off ~0.65 s: hip 70–80°, abduction 15°, external rotation 15–20°, knee
110–120°. Left arm forward 30–40°; trunk lean 5–8°; head down 15° at
0.2–0.5 s. Entry ≈ 0.70 m, exit ≈ 0.55 m (solve in Blender).

**vault_low_run (3.5 m/s):** 30 frames (1.0 s), travel 3.5 m. Left takeoff
1.0–1.1 m before the face; flight ~0.4 s; pelvis +15 cm. Lead knee drive
90–100° hip flexion, ≥10 cm clearance. Trail leg abducted 30–40°, external
rotation 30°, knee 100–120°. Trunk forward 20–25° from the hips. Right lands
0.8–0.9 m past the back face, knee 30–40°. Markers `foot_l_down` 0 /
`foot_r_down` ~0.57 / `foot_l_down` 1.0.

### 2. Stairs
One tread per step. **stairs_up:** ~100 steps/min, 36 frames, 0.56 m per
cycle, ≈ 0.47 m/s; hip ~60–65° at placement; knee ~60° at contact, 90–95° in
swing; ankle dorsiflexion capped at 15° (boot) so the heel rises early; ball
lands ~2/3 onto the tread; toe clears the nosing by ≥4 cm. **stairs_down:**
~110 steps/min, 33 frames, ≈ 0.51 m/s; forefoot first at 15–20°
plantarflexion; heel overhangs 3–5 cm; trailing knee ~90° in late stance;
heel clears the nosing by ≥3 cm. Both: pelvis bob ±1.5 cm; author against
the fixture in world space, then subtract the linear root motion; check
slide; `foot_*_down` markers with the first contact on tread 1. Shallow
steps (0.10 / 0.40) stay walk plus game IK.

### 3. downed
Keep the per-key floor solve; don't reuse the whole-body frame lift (30
mm/frame slide). Solve contacts per limb. Supine start: legs 25–30° apart,
feet turned out, arms abducted 30–45°, head turned ~20°. **Pitfall:** the
stowed launcher and carbine lie under the back and will prop and roll the
torso; check penetration with the props stowed, or decide with the game
whether back weapons drop on death.
**downed_recover (~1.6 s):** 0.2–0.5 s head centres and lifts, right knee
bends 40–60°; 0.5–1.1 s left elbow under the shoulder (extension 30–40°,
abduction 20–30°, elbow 90–100°), trunk rises to ~33–35° and rolls 15–20°
left, right hand on the belly; 1.1–1.6 s settle and breathe.
**downed_wave (~2.4 s loop):** right shoulder flexion 120–140°, elbow ~30°,
hand above head height; three waves at ~1.25 Hz (forearm ±25°, wrist ±15°);
head turned 20°; chest breathing ±1 cm.

### 4. Launcher draw
The user's idea as stated puts the tube on the wrong shoulder (muzzle is
stowed over the left shoulder; aim_heavy fires from the right). Recommended
path, ~1.9 s, keeping the stow:
- 0–0.35 s: left hand reaches over the left shoulder to the front grip
  (shoulder flexion ~145°, external rotation 60°, elbow 115°); head turns
  right 15° and tilts 8° (≥5 cm helmet clearance).
- 0.35–0.70 s: left hand lifts the muzzle 10 cm and pushes the tube ~20 cm
  down-right along its axis; the pistol grip moves to the right lower back.
- ~0.70 s: right hand takes the grip (extension ≤40°, elbow 60–80°).
- 0.75–1.15 s: right hand swings the muzzle out and forward round the right
  hip, 10–15 cm off the body.
- 1.10–1.20 s: left hand re-takes the front grip.
- 1.15–1.55 s: both hands lift the tube onto the right shoulder (right
  abduction ~80°).
- 1.5–1.9 s: head to the sight last. stow_heavy is the same path reversed.
Needs an `attach_hand_l` marker (support_hand to socket_hand_l) in the
contract.

### 5. New clips
**vault_medium (1.0 × 0.30):** author at run speed (3.5 m/s). Left takeoff
0.8–1.0 m out; left hand plants on the near edge with fingers curled (wrist
extension ≤55°). Pelvis peaks 1.30–1.35 m; legs pass on the right while the
pelvis yaws 30–45° left. Shoulder over the hand, elbow 10–20°. Rifle in the
right hand muzzle-up ≥10 cm over the top. Right foot lands 0.6–0.8 m past
the back face, knees 40–60°. Check the stowed launcher against the wall top.
**Crouch** (helmet ≤1.30 m): staggered stance, left foot flat, right heel up
6–8 cm; pelvis ~0.47 m, knees 100–110°, hips ≤105°, trunk forward 25° from
the hips → helmet top ~1.26 m. Neck extension ~25° to look level.
crouch_walk: ~105 steps/min, 34 frames, 1.1 m stride → ~0.97 m/s, bob ≤2 cm,
double support ~20 %. stand_to_crouch 0.40 s, crouch_to_stand 0.50 s.
**Pitfall:** the stowed carbine muzzle hangs to knee height; a 0.5 m pelvis
drop puts it at the floor. Measure it per frame and raise or tilt
`socket_back` if needed. Check pads, pouches and holster at deep flexion.

## Matches well
aim_heavy (eye 0.9 mm off the sight); draw_light/stow_light; aim_light;
reload_light; reload_medium; jump_start counter-movement; land recovery;
hit_head and hit_torso; grenade_throw release; idle.
