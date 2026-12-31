/**
 * Clip joins: how well the end of one clip meets the start of the next, measured on the exported
 * animation package (asset-contract §5, "Clip joins").
 *
 *   npm run blend-check -- [package folder] [--strict]
 *
 * For every join it reports, over all bones: the largest position gap (mm), the largest rotation gap
 * (degrees) and the largest jump in bone speed (m/s). "cut" joins are played without a fade, so the
 * poses must match. "fade" joins are crossfaded and may differ a little; feet that differ slide during
 * the fade. Loops are checked at their seam (legs left out of the speed there: every locomotion loop
 * starts on a foot landing, where a leg does stop). The root is left out: turns and traversals leave it
 * still and the game moves the entity. --strict exits 1 when a join is over its limit.
 */
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO, type Node } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import * as THREE from 'three';
import { readClips } from './anims.js';

type Kind = 'cut' | 'fade';
/** [from, to, kind]: from's last frame -> to's first frame. */
const JOINS: [string, string, Kind][] = [
  ['swim_enter', 'swim_slow', 'cut'], ['swim_slow', 'swim_exit', 'cut'], ['swim_slow', 'dive_down', 'cut'], ['dive_down', 'dive_swim', 'cut'], ['dive_swim', 'dive_up', 'cut'], ['dive_up', 'swim_idle', 'cut'],
  ['swim_idle', 'swim_climb', 'cut'], ['swim_idle', 'swim_shot', 'cut'],
  ['turn_l_90', 'idle', 'cut'], ['turn_r_90', 'idle', 'cut'], ['idle', 'turn_l_90', 'fade'], ['idle', 'turn_r_90', 'fade'],
  ['idle', 'jump_start', 'fade'], ['jump_start', 'fall', 'cut'], ['land', 'idle', 'cut'],
  ['idle', 'stand_to_crouch', 'fade'], ['stand_to_crouch', 'crouch_idle', 'cut'],
  ['crouch_idle', 'crouch_to_stand', 'fade'], ['crouch_to_stand', 'idle', 'cut'],
  ['vault_low', 'walk', 'cut'], ['walk', 'vault_low', 'fade'],
  ['vault_low_run', 'run', 'cut'], ['run', 'vault_low_run', 'fade'],
  ['vault_medium', 'run', 'cut'], ['run', 'vault_medium', 'fade'],
  ['vault_window', 'walk', 'cut'], ['walk', 'vault_window', 'fade'], ['vault_window_run', 'run', 'cut'], ['run', 'vault_window_run', 'fade'],
  ['ready_medium', 'break_window', 'fade'], ['break_window', 'ready_medium', 'cut'], ['break_window', 'vault_window', 'fade'],
  ['downed_recover', 'downed_wave', 'cut'], ['downed_wave', 'downed_get_up', 'fade'], ['downed_get_up', 'idle', 'cut'],
  ['idle', 'revive_other_enter', 'fade'], ['revive_other_enter', 'revive_other_loop', 'cut'], ['revive_other_loop', 'revive_other_exit', 'fade'], ['revive_other_exit', 'idle', 'cut'],
  ['crouch_to_prone', 'prone_idle', 'cut'], ['prone_idle', 'prone_to_crouch', 'fade'], ['reload_prone_medium', 'prone_idle', 'cut'], ['prone_idle', 'reload_prone_medium', 'fade'], ['prone_idle', 'aim_prone_medium', 'fade'],
  ['draw_medium', 'ready_medium', 'cut'], ['ready_medium', 'stow_medium', 'fade'], ['reload_medium', 'ready_medium', 'cut'],
  ['ready_medium', 'reload_medium', 'fade'], ['draw_light', 'aim_light', 'cut'], ['aim_light', 'stow_light', 'fade'],
  ['aim_light', 'reload_light', 'fade'], ['reload_light', 'aim_light', 'cut'],
  ['draw_heavy', 'aim_heavy', 'cut'], ['aim_heavy', 'stow_heavy', 'fade'],
  ['aim_heavy', 'fire_heavy', 'cut'], ['fire_heavy', 'aim_heavy', 'cut'], ['aim_heavy', 'reload_heavy', 'fade'], ['reload_heavy', 'aim_heavy', 'cut'],
  ['aim_medium', 'fire_pump', 'cut'], ['fire_pump', 'aim_medium', 'cut'],
  ['ready_medium', 'reload_shell_start', 'fade'], ['reload_shell_start', 'reload_shell_load', 'cut'], ['reload_shell_load', 'reload_shell_load', 'cut'],
  ['reload_shell_load', 'reload_shell_end', 'cut'], ['reload_shell_end', 'ready_medium', 'cut'],
  ['crouch_to_prone_heavy', 'prone_idle_heavy', 'cut'], ['prone_idle_heavy', 'prone_to_crouch_heavy', 'fade'],
  ['prone_idle_heavy', 'aim_prone_heavy', 'fade'], ['aim_prone_heavy', 'fire_prone_heavy', 'cut'], ['fire_prone_heavy', 'aim_prone_heavy', 'cut'],
  ['prone_idle_heavy', 'reload_prone_heavy', 'fade'], ['reload_prone_heavy', 'prone_idle_heavy', 'cut'],
  ['aim_prone_medium', 'fire_prone_pump', 'cut'], ['fire_prone_pump', 'aim_prone_medium', 'cut'],
  ['prone_idle', 'reload_prone_shell_start', 'fade'], ['reload_prone_shell_start', 'reload_prone_shell_load', 'cut'], ['reload_prone_shell_load', 'reload_prone_shell_load', 'cut'],
  ['reload_prone_shell_load', 'reload_prone_shell_end', 'cut'], ['reload_prone_shell_end', 'prone_idle', 'cut'],
  ['crouch_to_prone_light', 'prone_idle_light', 'cut'], ['prone_idle_light', 'prone_to_crouch_light', 'fade'], ['prone_idle_light', 'aim_prone_light', 'fade'],
  ['aim_repair', 'use_repair', 'cut'], ['use_repair', 'aim_repair', 'cut'], ['ready_charge', 'stick_charge_wall', 'fade'], ['ready_charge', 'stick_charge_ground', 'fade'], ['ready_detonator', 'press_detonator', 'cut'], ['press_detonator', 'ready_detonator', 'cut'],
  ['aim_prone_light', 'fire_prone_light', 'cut'], ['fire_prone_light', 'aim_prone_light', 'cut'], ['prone_idle_light', 'reload_prone_light', 'fade'], ['reload_prone_light', 'prone_idle_light', 'cut'],
  ['draw_prone_light', 'prone_idle_light', 'cut'], ['prone_idle_light', 'stow_prone_light', 'fade'], ['stow_prone_light', 'draw_prone_light', 'cut'],
  ['downed_wave', 'draw_downed_light', 'fade'], ['draw_downed_light', 'aim_downed_light', 'cut'], ['aim_downed_light', 'reload_downed_light', 'fade'], ['reload_downed_light', 'aim_downed_light', 'cut'],
  ['aim_downed_light', 'stow_downed_light', 'fade'], ['stow_downed_light', 'downed_wave', 'fade'],
  ['idle', 'vehicle_enter_driver', 'fade'], ['vehicle_enter_driver', 'vehicle_drive', 'cut'], ['vehicle_drive', 'vehicle_exit_driver', 'fade'], ['vehicle_exit_driver', 'idle', 'cut'],
  ['skydive_idle', 'parachute_open', 'fade'], ['parachute_open', 'parachute_idle', 'cut'], ['parachute_idle', 'parachute_flare', 'fade'], ['parachute_flare', 'parachute_land', 'cut'], ['parachute_land', 'idle', 'cut'],
  ['idle', 'rappel_hook', 'fade'], ['rappel_hook', 'rappel_slide', 'cut'], ['rappel_slide', 'rappel_land', 'fade'], ['rappel_land', 'ready_medium', 'cut'],
  ['rappel_slide', 'rappel_stop', 'fade'], ['rappel_stop', 'rappel_hang', 'cut'], ['rappel_hang', 'rappel_let_go', 'fade'], ['rappel_let_go', 'skydive_idle', 'cut'], ['rappel_slide', 'rappel_shot', 'fade'],
  ['ready_light', 'grapple_start', 'fade'], ['grapple_start', 'grapple_climb', 'cut'], ['grapple_climb', 'grapple_hang', 'fade'], ['grapple_hang', 'grapple_side_l', 'fade'], ['grapple_hang', 'grapple_side_r', 'fade'],
  ['grapple_climb', 'grapple_window', 'fade'], ['grapple_window', 'crouch_idle', 'cut'], ['grapple_climb', 'grapple_roof', 'fade'], ['grapple_roof', 'crouch_idle', 'cut'],
  ['grapple_hang', 'grapple_pistol_draw', 'cut'], ['grapple_pistol_draw', 'grapple_aim_r', 'cut'], ['grapple_aim_r', 'grapple_pistol_reload', 'cut'], ['grapple_pistol_reload', 'grapple_aim_r', 'cut'], ['grapple_aim_r', 'grapple_pistol_stow', 'cut'], ['grapple_pistol_stow', 'grapple_hang', 'cut'],
  ['draw_grapple', 'aim_light', 'cut'], ['aim_light', 'stow_grapple', 'fade'],
  ['stow_medium', 'idle', 'fade'], ['stow_light', 'idle', 'fade'], ['stow_heavy', 'idle', 'fade'], ['grenade_throw', 'idle', 'fade'],
  ['prone_idle', 'grenade_throw_prone', 'fade'], ['grenade_throw_prone', 'prone_idle', 'cut'], ['prone_idle_light', 'grenade_throw_prone_light', 'fade'], ['grenade_throw_prone_light', 'prone_idle_light', 'cut'],
  ['ready_medium', 'throw_pack_medium', 'fade'], ['throw_pack_medium', 'ready_medium', 'cut'], ['ready_light', 'throw_pack_light', 'fade'], ['throw_pack_light', 'ready_light', 'cut'],
  ['ready_medium', 'throw_pack_crouch_medium', 'fade'], ['throw_pack_crouch_medium', 'ready_medium', 'cut'], ['ready_light', 'throw_pack_crouch_light', 'fade'], ['throw_pack_crouch_light', 'ready_light', 'cut'],
  ['prone_idle', 'throw_pack_prone', 'fade'], ['throw_pack_prone', 'prone_idle', 'cut'], ['prone_idle_light', 'throw_pack_prone_light', 'fade'], ['throw_pack_prone_light', 'prone_idle_light', 'cut'],
  // Lying down (08x). prone_idle_light with empty hands is the pose in the middle.
  ['prone_idle', 'stow_prone_medium', 'fade'], ['stow_prone_medium', 'prone_idle_light', 'cut'], ['prone_idle_light', 'draw_prone_medium', 'fade'], ['draw_prone_medium', 'prone_idle', 'cut'], ['stow_prone_medium', 'draw_prone_breach', 'cut'], ['prone_idle_light', 'draw_prone_breach', 'fade'], ['draw_prone_breach', 'ready_prone_charge', 'cut'], ['ready_prone_charge', 'stow_prone_breach', 'fade'], ['stow_prone_breach', 'prone_idle_light', 'cut'], ['prone_idle_light', 'draw_prone_bomb', 'fade'], ['draw_prone_bomb', 'ready_prone_charge', 'cut'], ['ready_prone_charge', 'stow_prone_bomb', 'fade'], ['stow_prone_bomb', 'prone_idle_light', 'cut'], ['prone_idle_light', 'draw_prone_repair', 'fade'], ['draw_prone_repair', 'ready_prone_repair', 'cut'], ['ready_prone_repair', 'stow_prone_repair', 'fade'], ['stow_prone_repair', 'prone_idle_light', 'cut'], ['ready_prone_charge', 'stick_prone_charge_wall', 'fade'], ['stick_prone_charge_wall', 'prone_idle_light', 'cut'], ['ready_prone_charge', 'stick_prone_charge_ground', 'fade'], ['stick_prone_charge_ground', 'prone_idle_light', 'cut'], ['aim_prone_repair', 'use_prone_repair', 'cut'], ['use_prone_repair', 'aim_prone_repair', 'fade'], ['ready_prone_detonator', 'press_prone_detonator', 'fade'], ['press_prone_detonator', 'ready_prone_detonator', 'cut'], ['prone_idle_light', 'raise_prone_binoculars', 'fade'], ['raise_prone_binoculars', 'look_prone_binoculars', 'cut'], ['look_prone_binoculars', 'lower_prone_binoculars', 'fade'], ['lower_prone_binoculars', 'prone_idle_light', 'cut'],
  ['idle', 'draw_breach', 'fade'], ['draw_breach', 'ready_charge', 'cut'], ['ready_charge', 'stow_breach', 'fade'], ['stow_breach', 'idle', 'fade'], ['idle', 'draw_bomb', 'fade'], ['draw_bomb', 'ready_charge', 'cut'], ['ready_charge', 'stow_bomb', 'fade'], ['stow_bomb', 'idle', 'fade'], ['idle', 'draw_repair', 'fade'], ['draw_repair', 'ready_repair', 'cut'], ['ready_repair', 'stow_repair', 'fade'], ['stow_repair', 'idle', 'fade'],
  ['crouch_idle', 'draw_crouch_breach', 'fade'], ['draw_crouch_breach', 'ready_charge', 'cut'], ['ready_charge', 'stow_crouch_breach', 'fade'], ['stow_crouch_breach', 'crouch_idle', 'fade'], ['crouch_idle', 'draw_crouch_bomb', 'fade'], ['draw_crouch_bomb', 'ready_charge', 'cut'], ['ready_charge', 'stow_crouch_bomb', 'fade'], ['stow_crouch_bomb', 'crouch_idle', 'fade'], ['crouch_idle', 'draw_crouch_repair', 'fade'], ['draw_crouch_repair', 'ready_repair', 'cut'], ['ready_repair', 'stow_crouch_repair', 'fade'], ['stow_crouch_repair', 'crouch_idle', 'fade'],
];
/** The vaults carry the carbine in the right hand, and locomotion has free arms, so arm bones are left out there. */
const ARMS_FREE = /vault/;
const ARM = /^(clavicle|upperarm|lowerarm|hand|thumb|index|middle|ring|pinky|socket|upperarm_twist|lowerarm_twist)/;
/** Loadout clips play on the upper body (asset-contract §4): their legs never join idle's. */
const UPPER_ONLY = /^(?!.*prone)(stow_|grenade_|throw_pack_|draw_(crouch_)?(breach|bomb|repair))/;
const LOWER = /^(pelvis|thigh|calf|foot|ball|root)/;
const LIMIT: Record<Kind | 'loop', { mm: number; deg: number; speed: number }> = {
  cut: { mm: 15, deg: 3, speed: 0.6 }, fade: { mm: 60, deg: 12, speed: 1.5 }, loop: { mm: 2, deg: 0.5, speed: 0.6 },
};

const args = process.argv.slice(2);
const strict = args.includes('--strict');
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const dir = resolve(args.find((a) => !a.startsWith('--')) ?? join(root, 'art/animations/male_operator/export'));
const manifestPath = join(dir, 'manifest.json');
if (!existsSync(manifestPath)) { console.error(`No manifest.json in ${dir}`); process.exit(1); }
interface ClipMeta { name: string; loop?: boolean; turnDeg?: number; travel?: { forward: number; left: number; up: number } }
const manifest = JSON.parse(readFileSync(manifestPath, 'utf8')) as { version: string; files: { animations: string }; clips: ClipMeta[] };
const meta = new Map(manifest.clips.map((c) => [c.name, c]));

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await readClips((f) => io.read(f), manifestPath);

type Pose = Map<string, THREE.Matrix4>;
const nodes = doc.getRoot().listNodes();
const parent = new Map<Node, Node>();
for (const n of nodes) for (const c of n.listChildren()) parent.set(c, n);
const clips = new Map(doc.getRoot().listAnimations().map((a) => {
  const channels = a.listChannels().map((ch) => {
    const s = ch.getSampler()!;
    const input = s.getInput()!, output = s.getOutput()!;
    const times = Array.from({ length: input.getCount() }, (_, i) => input.getScalar(i));
    return { node: ch.getTargetNode()!, path: ch.getTargetPath()!, times, step: s.getInterpolation() === 'STEP',
      values: Array.from({ length: output.getCount() }, (_, i) => output.getElement(i, [])) };
  });
  return [a.getName(), { channels, end: Math.max(...channels.map((c) => c.times[c.times.length - 1])) }] as const;
}));

function sample(name: string, t: number): Pose {
  const local = new Map<Node, { t: number[]; r: number[]; s: number[] }>();
  for (const n of nodes) local.set(n, { t: [...n.getTranslation()], r: [...n.getRotation()], s: [...n.getScale()] });
  for (const c of clips.get(name)!.channels) {
    let i = 0;
    while (i < c.times.length - 1 && c.times[i + 1] <= t) i++;
    const j = Math.min(i + 1, c.times.length - 1);
    const u = c.step || j === i ? 0 : Math.min(1, Math.max(0, (t - c.times[i]) / (c.times[j] - c.times[i])));
    const a = c.values[i], b = c.values[j], l = local.get(c.node)!;
    if (c.path === 'rotation') l.r = new THREE.Quaternion(...(a as unknown as Q)).normalize()
      .slerp(new THREE.Quaternion(...(b as unknown as Q)).normalize(), u).toArray();
    else if (c.path === 'translation') l.t = a.map((v, k) => v + (b[k] - v) * u);
    else if (c.path === 'scale') l.s = a.map((v, k) => v + (b[k] - v) * u);
  }
  const world = new Map<Node, THREE.Matrix4>();
  const get = (n: Node): THREE.Matrix4 => {
    let m = world.get(n);
    if (!m) {
      const l = local.get(n)!;
      m = new THREE.Matrix4().compose(new THREE.Vector3().fromArray(l.t), new THREE.Quaternion(...(l.r as Q)), new THREE.Vector3().fromArray(l.s));
      const p = parent.get(n);
      if (p) m.premultiply(get(p));
      world.set(n, m);
    }
    return m;
  };
  return new Map(nodes.map((n) => [n.getName(), get(n)]));
}

/** Moving bones: not the root, meshes or sockets on the root. */
const BONES = new Set(nodes.map((n) => n.getName()).filter((n) => n !== 'root' && !/^(socket_|rig|Armature)/.test(n)));
type Q = [number, number, number, number];
const H = 1 / 30;
/** Pose and per-bone velocity at a clip's start or end; `fix` takes the end frame of a turn or traversal to the next clip's frame. */
function edge(name: string, at: 'start' | 'end') {
  const end = clips.get(name)!.end, m = meta.get(name);
  const p0 = sample(name, at === 'start' ? 0 : end - H), p1 = sample(name, at === 'start' ? H : end);
  const fix = new THREE.Matrix4();
  if (at === 'end' && m?.travel) fix.makeTranslation(-m.travel.left, -m.travel.up, -m.travel.forward);
  if (at === 'end' && m?.turnDeg) fix.premultiply(new THREE.Matrix4().makeRotationY(THREE.MathUtils.degToRad(-m.turnDeg)));
  const pose = at === 'start' ? p0 : p1, out = new Map<string, { m: THREE.Matrix4; v: THREE.Vector3 }>();
  // A traversal moves its body through the clip and locomotion is in place: compare speeds without the travel.
  const drift = new THREE.Vector3();
  const speed = (m as { referenceSpeed?: number } | undefined)?.referenceSpeed;
  if (m?.travel && speed) drift.set(0, 0, speed);
  for (const [k, mat] of pose) {
    const v = new THREE.Vector3().setFromMatrixPosition(p1.get(k)!).sub(new THREE.Vector3().setFromMatrixPosition(p0.get(k)!)).divideScalar(H).sub(drift);
    out.set(k, { m: fix.clone().multiply(mat), v: v.applyQuaternion(new THREE.Quaternion().setFromRotationMatrix(fix)) });
  }
  return out;
}
function compare(a: ReturnType<typeof edge>, b: ReturnType<typeof edge>, use: (bone: string) => boolean, legSpeed = true) {
  const worst = { mm: 0, mmAt: '', deg: 0, degAt: '', speed: 0, speedAt: '', foot: 0 };
  for (const [k, x] of a) {
    const y = b.get(k);
    if (!y || !use(k) || !BONES.has(k)) continue;
    const mm = new THREE.Vector3().setFromMatrixPosition(x.m).distanceTo(new THREE.Vector3().setFromMatrixPosition(y.m)) * 1000;
    const deg = THREE.MathUtils.radToDeg(new THREE.Quaternion().setFromRotationMatrix(x.m).angleTo(new THREE.Quaternion().setFromRotationMatrix(y.m)));
    const sp = x.v.distanceTo(y.v);
    if (mm > worst.mm) { worst.mm = mm; worst.mmAt = k; }
    if (deg > worst.deg) { worst.deg = deg; worst.degAt = k; }
    if (sp > worst.speed && (legSpeed || !/^(thigh|calf|foot|ball)/.test(k))) { worst.speed = sp; worst.speedAt = k; }
    if (/^foot_/.test(k)) worst.foot = Math.max(worst.foot, mm);
  }
  return worst;
}

let bad = 0;
const row = (label: string, kind: Kind | 'loop', w: ReturnType<typeof compare>) => {
  const l = LIMIT[kind], over = w.mm > l.mm || w.deg > l.deg || w.speed > l.speed;
  if (over) bad++;
  console.log(`${over ? 'OVER' : 'ok  '} ${kind.padEnd(4)} ${label.padEnd(34)} ${w.mm.toFixed(1).padStart(7)} mm ${w.mmAt.padEnd(14)} ${w.deg.toFixed(1).padStart(6)} deg ${w.degAt.padEnd(14)} ${w.speed.toFixed(2).padStart(6)} m/s ${w.speedAt.padEnd(14)} feet ${w.foot.toFixed(1)} mm`);
};
console.log(`${dir} ${manifest.version}`);
for (const [a, b, kind] of JOINS) {
  if (!clips.has(a) || !clips.has(b)) { console.log(`MISSING ${a} -> ${b}`); bad++; continue; }
  const use = (k: string) => !(ARMS_FREE.test(a + b) && ARM.test(k)) && !(UPPER_ONLY.test(a) && LOWER.test(k));
  row(`${a} -> ${b}`, kind, compare(edge(a, 'end'), edge(b, 'start'), use));
}
for (const c of manifest.clips) if (c.loop && clips.has(c.name)) row(`${c.name} seam`, 'loop', compare(edge(c.name, 'end'), edge(c.name, 'start'), () => true, false));

/** Vehicle clips: does the hand in the exported clip stay on the door or the wheel while the door follows doorTrack? */
const MAX_OFF = 15;
const bodyClass = JSON.parse(readFileSync(join(root, 'art/characters/_template/body_classes/male_operator.json'), 'utf8')) as {
  vehicles?: Record<string, Record<string, number[]>> };
const V = (p: number[]) => new THREE.Vector3(p[2], p[1], p[0]);           // (forward, up, left) to glTF axes
interface VehicleMeta { class: string; doorTrack?: [number, number][]; holds?: { hand: string; point: string; from: number; to: number }[];
  start: { node?: string; fwdUpLeft?: number[]; headingDeg: number } }
for (const c of manifest.clips) {
  const v = (c as { vehicle?: VehicleMeta }).vehicle, pts = v && bodyClass.vehicles?.[v.class];
  if (!v?.holds || !pts || !clips.has(c.name)) continue;
  const start = new THREE.Matrix4().makeRotationY(THREE.MathUtils.degToRad(v.start.headingDeg)).setPosition(V(v.start.fwdUpLeft ?? pts.seat));
  const door = (t: number) => {
    const k = v.doorTrack ?? [[0, 0]];
    const i = Math.max(0, k.findIndex((p) => p[0] >= t)), a = k[Math.max(0, i - 1)], b = k[i];
    const deg = t >= k[k.length - 1][0] ? k[k.length - 1][1] : b[0] === a[0] ? b[1] : a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]);
    const h = V(pts.hinge);
    return new THREE.Matrix4().makeTranslation(h).multiply(new THREE.Matrix4().makeRotationY(THREE.MathUtils.degToRad(-deg))).multiply(new THREE.Matrix4().makeTranslation(h.clone().negate()));
  };
  for (const h of v.holds) {
    let worst = 0, when = 0, first: THREE.Vector3 | undefined;
    for (let t = h.from; t <= h.to + 1e-6; t += H) {
      const hand = new THREE.Vector3().setFromMatrixPosition(start.clone().multiply(sample(c.name, t).get(`socket_hand_${h.hand}`)!));
      const local = h.point === 'wheel' ? hand : hand.applyMatrix4(door(t).invert());
      first ??= local.clone();                                             // it holds where it took hold, near the point
      const off = Math.max(local.distanceTo(first), h.point === 'wheel' ? 0 : local.distanceTo(V(pts[h.point])) - 0.04) * 1000;
      if (off > worst) { worst = off; when = t; }
    }
    if (worst > MAX_OFF) bad++;
    console.log(`${worst > MAX_OFF ? 'OVER' : 'ok  '} hold ${`${c.name} hand_${h.hand} on ${h.point}`.padEnd(44)} ${worst.toFixed(1).padStart(7)} mm at ${when.toFixed(2)} s`);
  }
}
console.log(bad ? `${bad} join(s) over the limit` : 'All joins inside the limits');
if (bad && strict) process.exit(1);
