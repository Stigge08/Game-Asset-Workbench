/**
 * Playtest: drop into the loaded character and play it in the traversal course. It uses the shipped
 * clips, sockets, markers, pairings and draft ragdoll profile exactly as the asset contract describes
 * them, so it doubles as a hands-on check of a package and as a reference for the game's own
 * controller (docs/game-build-recommendations.md).
 *
 * Everything here is presentation. Movement, collision, damage and ammunition are deliberately simple
 * stand-ins: the game owns the real ones (AGENTS.md, asset contract §3 and §6).
 *
 * Frame: three.js, metres, +Y up; heading 0 faces +Z, and +X is the character's left.
 */
import * as THREE from 'three';
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import type { ClipInfo, Manifest, Marker, Ragdoll } from './packages';
import { FIXTURES, FLIGHTS, groundHeight, type Flight } from './testbed';
import { ragdollStandIn } from './standin';

/** What the playtest needs from the workbench. */
export interface PlayHost {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  renderer: THREE.WebGLRenderer;
  viewport: HTMLElement;
  sun: THREE.DirectionalLight;
  manifest: Manifest;
  /** The player: the package's group, with one root and one mixer per LOD. */
  group: THREE.Group;
  roots: THREE.Object3D[];
  mixers: THREE.AnimationMixer[];
  activeRoot(): THREE.Object3D | undefined;
  clips: THREE.AnimationClip[];
  /** The manifest entries for those clips (timing, markers, speeds, traversal data). */
  clipInfos: ClipInfo[];
  /** Additive clips, already converted to differences from their reference frame. */
  additive: Map<string, THREE.AnimationClip>;
  ragdoll?: Ragdoll;
  height: number;
  /** The testbed fixtures (bullet hits, camera collision). */
  fixtures: THREE.Object3D;
  /** A new skinned copy of LOD0 with the defaultHidden nodes hidden (target dummies). */
  spawnClone(): THREE.Object3D;
  /** A new copy of the item paired for a slot ('grenade' for the thrown grenade), if it was loaded. */
  itemScene(slot: string): THREE.Object3D | undefined;
  /** Rounds in the medium weapon's tube when it is loaded round by round (the grenade launcher). */
  tubeRounds?: number;
  exit(): void;
}

type Slot = 'heavy' | 'medium' | 'light';
type Part = 'full' | 'lower' | 'upper';
type Mode = 'ground' | 'air' | 'traverse' | 'downed';

const { clamp, degToRad: deg } = THREE.MathUtils;
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const damp = (rate: number, dt: number) => 1 - Math.exp(-rate * dt);
const UP = new THREE.Vector3(0, 1, 0);

/**
 * Movement, input and camera numbers shared with Game03 (its shared/sim.js MOVE, public/js/main.js and
 * fieldkit/input/devices.js at 0b09502). Gameplay feel is the game's call: keep these in step with it
 * (docs/playtest.md, "Shared with Game03").
 */
const MOVE = {
  sprint: 5.2,       // m/s: the run clip played faster (×1.5) until there is a sprint clip
  step: 0.4,         // highest step taken without a clip, m
  radius: 0.3,       // body radius, m
  tall: 1.86,        // standing height, m
  low: 1.3,          // crouched height, m (contract section 8: the crouched helmet stays below 1.30)
  jump: 3.9,         // take-off speed, m/s
  gravity: 11.5,     // m/s²
  jumpSkip: 0.2,     // jump_start starts this far in (the wind-up is skipped), s
  accel: 11.2,       // ground speed response, 1/s (Game03: 0.17 per 60 Hz tick)
  airAccel: 1.83,    // air control while a direction is held, 1/s (0.03 per tick)
  turnRate: 9.6,     // legs toward the movement, rad/s (0.16 per tick)
  crouchTurn: 3.6,   // crouched legs toward the aim, rad/s (0.06 per tick)
  aimBack: 1.75,     // aiming and moving further than this off the aim yaw walks backwards, rad
  aimTurn: 1.2,      // aiming while standing: a turn clip when the aim is further off than this, rad
  hardLand: 2.4,     // the land clip only for a landing faster than this (and no move input), m/s
  drop: 0.2,         // a drop deeper than this falls, m
  vaultSpan: 3,      // a vaultable wall within this distance stops Space from jumping, m
  vaultReach: 0.35,  // holding Space vaults once the wall is within entry + this, m
  vaultSquare: 0.8,  // the heading must be this square on to the wall (|cos|), about 37°
  vaultRun: 2.2,     // above this speed a low wall takes the running vault, m/s
  pitchLimit: 1.35,  // rad
  stairSpeed: 0.95,  // speed cap on stairs, up and down, m/s (Game03 owner's decision; the clips play at about 2×)
  stairLead: 0.7,    // the cap starts this far before the ramp, so a sprinter has slowed by the hand-over, m
};
const CAM = { dist: 3.3, aimDist: 1.55, side: 0.42, aimSide: 0.66, fov: 62, aimFov: 46, eye: 1.58, eyeCrouch: 1.12, eyeDown: 0.7 };
/** The fastest a gait clip plays (sprint is the run clip at ×1.49). Stair clips are position-driven instead. */
const MAX_PLAYBACK = 1.5;
const RADIUS = MOVE.radius;
const G = 9.81;             // projectiles
const BOUNDS = 19.5;        // the workbench ground is 40 × 40 m
const LOOK = 0.0022;        // rad per pixel, as Game03
const SPAWN = { x: 3, z: -3, yaw: 0 };
/** Game03's keys: 1 rifle, 2 pistol, 3 launcher; the same key again holsters. */
const SLOT_KEY: Record<string, Slot> = { Digit1: 'medium', Digit2: 'light', Digit3: 'heavy' };
const SLOT_NAME: Record<Slot, string> = { heavy: 'launcher', medium: 'rifle', light: 'pistol' };
const MAG: Record<Slot, number> = { heavy: 1, medium: 30, light: 15 };
const DAMAGE: Record<string, number> = { head: 100, torso: 34, arm_l: 20, arm_r: 20, leg_l: 25, leg_r: 25 };
/** Bones that belong to the lower-body layer; everything else is upper body (spine_01 and up). */
const LOWER = /^(root|pelvis|thigh|calf|foot|ball|helper_glute|helper_knee|socket_holster|socket_tool)/;
/** Share of the aim yaw and pitch that each spine bone takes. */
const SPINE: [string, number][] = [['spine_01', 0.3], ['spine_02', 0.35], ['spine_03', 0.35]];
const GAITS = new Set(['walk', 'run', 'crouch_walk']);
const STAND_IN = 'playtest_ragdoll_standin';

/** Cover walls at the target range, built to the traversal standards (contract section 8). */
const RANGE_WALLS = [
  { name: 'cover_low', x: 9.6, z: -1.2, w: 0.25, d: 2.4, h: 0.5, label: 'cover_low · 0.50 × 0.25 · vault_low / vault_low_run' },
  { name: 'cover_medium', x: 9.6, z: 3.0, w: 0.3, d: 2.4, h: 1.0, label: 'cover_medium · 1.00 × 0.30 · vault_medium' },
];
const DUMMIES: { name: string; kind: 'idle' | 'walk' | 'run'; c: [number, number]; r: number; yaw?: number }[] = [
  { name: 'A · idle', kind: 'idle', c: [12.5, 2], r: 0, yaw: -Math.PI / 2 },
  { name: 'B · walk', kind: 'walk', c: [13, 9], r: 2 },
  { name: 'C · run', kind: 'run', c: [12.5, -6], r: 3.5 },
];

// ---------------------------------------------------------------- collision volumes
interface Box { name: string; minX: number; maxX: number; minZ: number; maxZ: number; bottom: number; top: number; bar?: boolean }

/** Solid volumes: the non-walkable testbed fixtures, bars, ladder wall, rope posts and the range walls.
 * Walkable fixtures are handled as surfaces by groundHeight(). */
function solids(): Box[] {
  const out: Box[] = [];
  const post = (name: string, x: number, z: number, top: number, s = 0.06) =>
    out.push({ name, minX: x - s / 2, maxX: x + s / 2, minZ: z - s / 2, maxZ: z + s / 2, bottom: 0, top });
  for (const f of FIXTURES) {
    if (f.kind === 'box' && !f.walkable) {
      out.push({ name: f.name, minX: f.x - f.w / 2, maxX: f.x + f.w / 2, minZ: f.z, maxZ: f.z + f.d, bottom: f.y0 ?? 0, top: f.h });
    } else if (f.kind === 'bar') {
      out.push({ name: f.name, minX: f.x - f.w / 2, maxX: f.x + f.w / 2, minZ: f.z - f.d / 2, maxZ: f.z + f.d / 2, bottom: f.h, top: f.h + 0.08, bar: true });
      for (const s of [-1, 1]) post(`${f.name}_post`, f.x + (s * f.w) / 2, f.z, f.h + 0.08);
    } else if (f.kind === 'ladder') {
      out.push({ name: f.name, minX: f.x - 0.8, maxX: f.x + 0.8, minZ: f.z - 0.03, maxZ: f.z + 0.28, bottom: 0, top: f.h + 0.2 });
    } else if (f.kind === 'rope') {
      for (const s of [-1, 1]) post(`${f.name}_post`, f.x + s * 0.6, f.z, f.h + 0.12, 0.1);
    }
  }
  for (const w of RANGE_WALLS) out.push({ name: w.name, minX: w.x - w.w / 2, maxX: w.x + w.w / 2, minZ: w.z, maxZ: w.z + w.d, bottom: 0, top: w.h });
  return out;
}

/** Ray against a box footprint in the XZ plane: entry distance and the outward normal of the entry face. */
function rayBox(px: number, pz: number, dx: number, dz: number, b: Box): { t: number; nx: number; nz: number } | null {
  let t0 = -Infinity, t1 = Infinity, nx = 0, nz = 0;
  for (const axis of ['x', 'z'] as const) {
    const p = axis === 'x' ? px : pz, d = axis === 'x' ? dx : dz;
    const lo = axis === 'x' ? b.minX : b.minZ, hi = axis === 'x' ? b.maxX : b.maxZ;
    if (Math.abs(d) < 1e-9) { if (p < lo || p > hi) return null; continue; }
    let a = (lo - p) / d, c = (hi - p) / d, n = -1;
    if (a > c) { [a, c] = [c, a]; n = 1; }
    if (a > t0) { t0 = a; nx = axis === 'x' ? n : 0; nz = axis === 'z' ? n : 0; }
    t1 = Math.min(t1, c);
  }
  return t0 <= t1 && t0 >= 0 ? { t: t0, nx, nz } : null;
}

/** Dispose the geometry and materials of objects this playtest made. */
function disposeTree(obj: THREE.Object3D) {
  obj.traverse((o) => {
    const m = o as THREE.Mesh;
    m.geometry?.dispose();
    (Array.isArray(m.material) ? m.material : m.material ? [m.material] : []).forEach((x) => x.dispose());
  });
}

// ---------------------------------------------------------------- animation layers
/** The player's clips, with lower-body and upper-body variants made on demand. */
class Rig {
  private variants = new Map<string, THREE.AnimationClip>();
  private clips: THREE.AnimationClip[];
  constructor(readonly mixers: THREE.AnimationMixer[], clips: THREE.AnimationClip[]) { this.clips = [...clips]; }
  has(name: string) { return this.clips.some((c) => c.name === name); }
  /** Free the mixers' actions for the variants this rig made (the mixers outlive the playtest). */
  uncache() { for (const c of this.variants.values()) this.mixers.forEach((m) => m.uncacheClip(c)); this.variants.clear(); }
  add(clip: THREE.AnimationClip) { this.clips = this.clips.filter((c) => c.name !== clip.name).concat(clip); }
  clip(name: string, part: Part): THREE.AnimationClip | undefined {
    const src = this.clips.find((c) => c.name === name);
    if (!src || part === 'full') return src;
    const key = `${part}:${name}`;
    let c = this.variants.get(key);
    if (!c) {
      c = new THREE.AnimationClip(`${name}__${part}`, src.duration, src.tracks.filter((t) => LOWER.test(t.name.split('.')[0]) === (part === 'lower')));
      this.variants.set(key, c);
    }
    return c;
  }
}

/**
 * Fade an action from its weight now to `to`. three.js fadeIn/fadeOut/crossFadeTo always start from 0 or 1,
 * so a fade that interrupts another one would jump (a quick aim tap, a draw right after a holster).
 * _scheduleFading is AnimationAction's own internal helper in three r188; it is not public API.
 */
function fadeAction(a: THREE.AnimationAction, from: number, to: number, dur: number) {
  (a as unknown as { _scheduleFading(d: number, from: number, to: number): void })._scheduleFading(dur, from, to);
}
/** The weight an action has right now: 0 unless it is playing. A clamped finished one-shot (paused) and a
 * position-driven stair clip (time scale 0) still count; isRunning() would say 0 for both. */
const weightNow = (a: THREE.AnimationAction) => (a.enabled && a.isScheduled() ? a.getEffectiveWeight() : 0);

/** One animation layer: the clip it plays on every LOD mixer, crossfades and marker crossings. */
class Layer {
  name = '';
  part: Part = 'full';
  loop = true;
  scale = 1;
  private acts: THREE.AnimationAction[] = [];
  private prevT = 0;
  constructor(private rig: Rig) {}
  get active() { return this.acts.length > 0; }
  get time() { return this.acts[0]?.time ?? 0; }
  set time(t: number) { this.acts.forEach((a) => (a.time = t)); }
  get duration() { return this.acts[0]?.getClip().duration ?? 0; }
  play(name: string, part: Part, o: { fade?: number; loop?: boolean; at?: number; scale?: number; sync?: boolean } = {}): boolean {
    const clip = this.rig.clip(name, part);
    if (!clip) return false;
    const fade = o.fade ?? 0.2, loop = o.loop ?? true, at = o.at ?? 0, scale = o.scale ?? 1;
    this.acts = this.rig.mixers.map((m, i) => {
      const a = m.clipAction(clip);
      const prev = this.acts[i];
      const was = weightNow(a);   // it may still be fading out from an earlier switch
      a.reset();
      a.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity);
      a.clampWhenFinished = !loop;
      a.setEffectiveWeight(1).setEffectiveTimeScale(scale);
      a.time = at;
      a.play();
      if (prev && prev !== a) {
        // sync: the outgoing gait takes the new one's tempo while it fades, so both stay on the same foot.
        if (o.sync) prev.setEffectiveTimeScale(scale * prev.getClip().duration / clip.duration);
        if (fade > 0) { fadeAction(prev, weightNow(prev), 0, fade); fadeAction(a, was, 1, fade); }
        else prev.stop();
      } else if (!prev && fade > 0) fadeAction(a, was, 1, fade);
      return a;
    });
    Object.assign(this, { name, part, loop, scale });
    this.prevT = at - 1e-4;
    return true;
  }
  setScale(s: number) {
    if (s === this.scale) return;
    this.scale = s;
    this.acts.forEach((a) => a.setEffectiveTimeScale(s));
  }
  stop(fade: number) {
    this.acts.forEach((a) => (fade > 0 ? fadeAction(a, weightNow(a), 0, fade) : a.stop()));
    this.acts = [];
    this.name = '';
  }
  /** Markers crossed since the last call (loops wrap; reversed playback runs backwards). */
  crossed(markers: Marker[] | undefined): string[] {
    const t = this.time, p = this.prevT;
    this.prevT = t;
    if (!markers?.length || !this.active || t === p) return [];
    if (this.scale < 0) {   // backwards (walking backwards); a loop wraps from 0 to the end
      if (t < p) return markers.filter((m) => m.time >= t && m.time < p).map((m) => m.name);
      return this.loop ? markers.filter((m) => m.time < p || m.time >= t).map((m) => m.name) : [];
    }
    if (t > p) return markers.filter((m) => m.time > p && m.time <= t).map((m) => m.name);
    if (!this.loop) return [];
    return markers.filter((m) => m.time > p || m.time <= t).map((m) => m.name);
  }
}

// ---------------------------------------------------------------- sound (WebAudio noise bursts)
class Sfx {
  muted = false;
  private ctx?: AudioContext;
  private noise?: AudioBuffer;
  wake() {
    if (!this.ctx) {
      this.ctx = new AudioContext();
      this.noise = this.ctx.createBuffer(1, this.ctx.sampleRate, this.ctx.sampleRate);
      const d = this.noise.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    this.ctx.resume().catch(() => {});
  }
  play(kind: 'step' | 'shot' | 'pistol' | 'rocket' | 'boom' | 'click' | 'mag' | 'land', vol = 1) {
    const ctx = this.ctx;
    if (!ctx || !this.noise || this.muted) return;
    const [type, freq, dur, gain] = ({
      step: ['lowpass', 600, 0.06, 0.12], land: ['lowpass', 380, 0.12, 0.3], shot: ['bandpass', 1500, 0.14, 0.55],
      pistol: ['bandpass', 2300, 0.1, 0.45], rocket: ['lowpass', 900, 0.5, 0.5], boom: ['lowpass', 260, 1.3, 1.0],
      click: ['highpass', 4200, 0.025, 0.25], mag: ['bandpass', 3000, 0.05, 0.2],
    } as const)[kind];
    const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(), t = ctx.currentTime;
    src.buffer = this.noise;
    f.type = type;
    f.frequency.value = freq;
    g.gain.setValueAtTime(gain * vol, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f).connect(g).connect(ctx.destination);
    src.start(t, Math.random() * 0.5, dur);
  }
  close() { this.ctx?.close().catch(() => {}); this.ctx = undefined; }
}

// ---------------------------------------------------------------- target dummies
interface Dummy {
  name: string; kind: 'idle' | 'walk' | 'run'; c: THREE.Vector2; r: number; theta: number;
  group: THREE.Group; root: THREE.Object3D; mixer: THREE.AnimationMixer; colliders: THREE.Mesh[];
  loco?: THREE.AnimationAction; downed?: THREE.AnimationAction;
  hp: number; helmet: boolean; downT: number; label: HTMLDivElement;
}
interface Effect { obj: THREE.Object3D; t: number; life: number; tick?: (k: number) => void }
interface Projectile { kind: 'grenade' | 'rocket'; obj: THREE.Object3D; vel: THREE.Vector3; t: number; fuse: number }
interface Vault { clip: string; info: ClipInfo; box: Box; nx: number; nz: number; entry: number; speed: number; dist: number }
interface BaseShot { name: string; t: number; dur: number; lock: boolean; cancelAfter?: number; turnDeg?: number; onEnd?: () => void }

// ---------------------------------------------------------------- the playtest
export class Playtest {
  private rig: Rig;
  private base: Layer;
  private upper: Layer;
  private info = new Map<string, ClipInfo>();
  private slotItem = new Map<string, string>();
  private boxes = solids();
  private extras = new THREE.Group();
  private blockers: THREE.Object3D[] = [];
  private dummies: Dummy[] = [];
  private fx: Effect[] = [];
  private projectiles: Projectile[] = [];
  private sfx = new Sfx();
  private hitboxMat = new THREE.MeshBasicMaterial({ color: 0x7fe0a0, wireframe: true, transparent: true, opacity: 0.6, depthTest: false });
  private flash = new THREE.PointLight(0xffc070, 0, 5, 2);
  private blast = new THREE.PointLight(0xff9a40, 0, 14, 2);
  private ray = new THREE.Raycaster();

  // input
  private keys = new Set<string>();
  private pressed: string[] = [];
  private mouse = { left: false, right: false, leftEdge: false };
  private paused = true;
  /** Dev hook only: headless checks have no pointer lock, so resume() plays as if the pointer were locked. */
  private fakeLock = false;
  private lockRefused = false;

  // camera
  private yaw = SPAWN.yaw;
  private pitch = -0.08;
  private camDist = CAM.dist;
  private curDist = CAM.dist;
  private side = 1;
  private curSide = CAM.side;
  private kick = 0;
  private shake = 0;
  private pivot = new THREE.Vector3();

  // body
  private mode: Mode = 'ground';
  private legYaw = SPAWN.yaw;
  private vel = new THREE.Vector2();   // world x, world z (m/s)
  private vy = 0;
  private crouched = false;
  private crouchWant = false;          // C toggles the request; it applies on the ground when there is headroom (Game03)
  private gait = 'idle';
  private baseShot: BaseShot | null = null;
  private jumpWind = -1;               // time to takeoff while in jump_start; -1 when airborne
  private trav: (Vault & { t: number; dur: number; from: THREE.Vector2; to: THREE.Vector2; fromYaw: number; toYaw: number }) | null = null;
  private stair: { clip: string; pitch: number } | null = null;
  private downed: { phase: 'ragdoll' | 'recover' | 'wave' | 'hold'; t: number; dur: number } | null = null;
  private kills = 0;
  private aiming = false;              // right mouse, as Game03: locked pointer, an item in hand, grounded, not busy
  private aimFacing = false;           // aiming, or just fired or throwing: the spine turns toward the camera
  private twistW = 0;
  private spineClean = new Map<THREE.Object3D, THREE.Quaternion>();

  // loadout
  private equipped: Slot | null = null;
  private want: Slot | null = null;
  private upperShot: { name: string; t: number; dur: number; onEnd: () => void } | null = null;
  private grenade: { resume: Slot | null } | null = null;
  private ammo: Record<Slot, number> = { ...MAG };
  private heavyReload = 0;
  private fireCd = 0;
  private lastFire = -10;
  private now = 0;

  // HUD
  private dom: { root: HTMLDivElement; hud: HTMLPreElement; cross: HTMLDivElement; help: HTMLDivElement; pause: HTMLDivElement; pauseMsg: HTMLParagraphElement };
  private markerLog: string[] = [];
  private log: string[] = [];
  private noted = new Set<string>();
  private frameMs = 16;
  private saved: { fov: number; sun: THREE.Vector3; shadow: number[] };
  private spineCache = new Map<THREE.Object3D, THREE.Object3D[]>();
  /** Geometry and materials this playtest made (not the package's, which the dummies and grenades share). */
  private owned: { dispose(): void }[] = [];

  constructor(private h: PlayHost) {
    this.rig = new Rig(h.mixers, h.clips);
    this.base = new Layer(this.rig);
    this.upper = new Layer(this.rig);
    this.ammo.medium = this.cap('medium');
    for (const c of h.clipInfos) this.info.set(c.name, c);
    for (const p of h.manifest.pairings ?? []) if (p.slot) this.slotItem.set(p.slot, p.with);
    h.mixers.forEach((m) => m.stopAllAction());
    h.group.position.set(SPAWN.x, 0, SPAWN.z);
    h.group.rotation.y = this.legYaw;
    this.base.play('idle', 'full', { fade: 0 });
    this.pivot.set(SPAWN.x, CAM.eye, SPAWN.z);

    const sc = h.sun.shadow.camera;
    this.saved = { fov: h.camera.fov, sun: h.sun.position.clone(), shadow: [sc.left, sc.right, sc.top, sc.bottom, sc.far] };
    Object.assign(sc, { left: -9, right: 9, top: 9, bottom: -9, far: 40 });
    sc.updateProjectionMatrix();
    h.camera.fov = CAM.fov;
    h.camera.updateProjectionMatrix();

    this.buildRange();
    h.fixtures.traverse((o) => (o as THREE.Mesh).isMesh && this.blockers.push(o));
    this.extras.add(this.flash, this.blast);
    h.scene.add(this.extras);
    this.dom = this.buildDom();
    this.listen(true);
    this.note(`Target range to the left (+X). Cover walls follow the traversal standards.`);
  }

  // ---------------------------------------------------------------- public
  /** What the workbench's loadout display shows: the upper layer's clip and time, and the item in hand. */
  loadout(): { info?: ClipInfo; t: number; selected: string | null } {
    const name = this.upper.active ? this.upper.name : '';
    return { info: name ? this.info.get(name) : undefined, t: this.upper.time, selected: this.equipped ? this.slotItem.get(this.equipped) ?? null : null };
  }

  update(dt: number) {
    const t0 = performance.now();
    dt = Math.min(dt, 0.05);
    this.now += dt;
    const inp = this.readInput();
    for (const code of this.pressed.splice(0)) this.onKey(code);
    this.aiming = inp.aim && this.equipped !== null && !this.busy();
    this.updateWeapons(dt, inp);
    this.aimFacing = this.mode !== 'downed' && this.mode !== 'traverse'
      && (this.aiming || (this.equipped !== null && this.now - this.lastFire < 1.0) || this.upperShot?.name === 'grenade_throw');
    // Keep the base layer's variant in step with the upper layer (full body when nothing is held).
    const part = this.part();
    if ((this.mode === 'ground' || this.mode === 'air') && this.base.active && this.base.part !== part) {
      this.base.play(this.base.name, part, { fade: 0.2, loop: this.base.loop, at: this.base.time, scale: this.base.scale });
    }
    if (this.mode === 'ground') this.updateGround(dt, inp);
    else if (this.mode === 'air') this.updateAir(dt, inp);
    else if (this.mode === 'traverse') this.updateTraverse(dt);
    else this.updateDowned(dt);
    this.restoreSpine();
    for (const m of this.h.mixers) m.update(dt);
    this.dispatchMarkers();
    this.applyAim(dt);
    this.updateDummies(dt);
    this.updateProjectiles(dt);
    this.updateFx(dt);
    this.updateCamera(dt);
    this.updateSun();
    this.mouse.leftEdge = false;
    this.frameMs = this.frameMs * 0.95 + (performance.now() - t0) * 0.05;
    this.hud(dt);
  }

  dispose() {
    this.listen(false);
    if (document.pointerLockElement) document.exitPointerLock();
    this.dom.root.remove();
    this.extras.traverse((o) => o instanceof CSS2DObject && o.element.remove());
    this.h.scene.remove(this.extras);
    for (const d of this.dummies) {
      d.mixer.stopAllAction();
      d.mixer.uncacheRoot(d.root);
      d.root.traverse((o) => (o as THREE.SkinnedMesh).isSkinnedMesh && (o as THREE.SkinnedMesh).skeleton.dispose());   // each clone has its own bone texture
    }
    for (const p of [...this.projectiles]) this.removeProjectile(p);
    for (const e of this.fx) { this.h.scene.remove(e.obj); disposeTree(e.obj); }
    this.fx = [];
    this.owned.forEach((o) => o.dispose());
    this.hitboxMat.dispose();
    this.h.mixers.forEach((m) => m.stopAllAction());
    const standIn = this.rig.clip(STAND_IN, 'full');
    if (standIn) this.h.mixers.forEach((m) => m.uncacheClip(standIn));
    this.rig.uncache();
    const sc = this.h.sun.shadow.camera;
    [sc.left, sc.right, sc.top, sc.bottom, sc.far] = this.saved.shadow;
    sc.updateProjectionMatrix();
    this.h.sun.position.copy(this.saved.sun);
    this.h.sun.target.position.set(0, 0, 0);
    this.h.sun.target.updateMatrixWorld();
    this.h.camera.fov = this.saved.fov;
    this.h.camera.updateProjectionMatrix();
    this.sfx.close();
  }

  /** Dev hooks for headless checks (window.wb.play). resume() plays without pointer lock, which headless Chrome lacks. */
  resume() { this.fakeLock = true; this.unpause(); }
  press(code: string) { this.pressed.push(code); }
  hold(code: string, on = true) { if (on) this.keys.add(code); else this.keys.delete(code); }
  button(which: 'left' | 'right', on = true) { this.mouse[which] = on; if (which === 'left' && on) this.mouse.leftEdge = true; }
  look(yaw: number, pitch = this.pitch) { this.yaw = yaw; this.pitch = clamp(pitch, -MOVE.pitchLimit, MOVE.pitchLimit); }
  state() {
    const p = this.h.group.position;
    return {
      mode: this.mode, base: this.base.name, part: this.base.part, upper: this.upper.name, equipped: this.equipped, crouched: this.crouched,
      aiming: this.aiming, legYaw: +this.legYaw.toFixed(3), fov: +this.h.camera.fov.toFixed(1),
      pos: [p.x, p.y, p.z].map((v) => +v.toFixed(3)), speed: +this.vel.length().toFixed(2), ammo: { ...this.ammo },
      dummies: this.dummies.map((d) => ({ name: d.name, hp: d.hp, helmet: d.helmet, downed: d.downT >= 0 })), markers: [...this.markerLog], log: [...this.log],
    };
  }

  // ---------------------------------------------------------------- input (Game03's keys and pointer lock)
  private locked() { return this.fakeLock || document.pointerLockElement === this.h.renderer.domElement; }

  private readInput() {
    const live = !this.paused;
    const k = (c: string) => live && this.keys.has(c);
    const f = (k('KeyW') ? 1 : 0) - (k('KeyS') ? 1 : 0);
    const s = (k('KeyD') ? 1 : 0) - (k('KeyA') ? 1 : 0);
    // camera forward (sin yaw, cos yaw); camera right (−cos yaw, sin yaw), since +X is the left
    const wx = Math.sin(this.yaw) * f - Math.cos(this.yaw) * s, wz = Math.cos(this.yaw) * f + Math.sin(this.yaw) * s;
    const len = Math.hypot(wx, wz);
    return {
      wish: len > 0 ? new THREE.Vector2(wx / len, wz / len) : null,
      walk: k('AltLeft') || k('AltRight'),
      sprint: k('ShiftLeft') || k('ShiftRight'),
      jump: k('Space'),
      aim: live && this.locked() && this.mouse.right,
      fire: live && this.locked() && this.mouse.left,
    };
  }

  private handlers = {
    keydown: (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) return;
      // Alt held to walk: stop the browser's Alt shortcuts (Alt+D, Alt+F on Windows and Linux) taking the focus.
      if (/^(Space|Tab|Alt|Digit)/.test(e.code) || (e.altKey && !this.paused)) e.preventDefault();
      if (e.code === 'Tab') { if (!e.repeat) { if (this.paused) this.requestLock(); else this.pause(); } return; }
      if (e.code === 'Escape' && !this.paused && !document.pointerLockElement) { this.pause(); return; }
      if (this.paused) return;
      this.keys.add(e.code);
      if (!e.repeat) this.pressed.push(e.code);
    },
    keyup: (e: KeyboardEvent) => { this.keys.delete(e.code); },
    mousedown: (e: MouseEvent) => {
      if (e.target !== this.h.renderer.domElement) return;
      if (this.paused || !this.locked()) { this.requestLock(); return; }   // as Game03: the click that takes the lock does not fire
      this.sfx.wake();
      if (e.button === 0) this.button('left');
      if (e.button === 2) this.button('right');
    },
    mouseup: (e: MouseEvent) => {
      if (e.button === 0) this.mouse.left = false;
      if (e.button === 2) this.mouse.right = false;
    },
    mousemove: (e: MouseEvent) => {
      if (this.paused || !this.locked()) return;
      this.yaw -= e.movementX * LOOK;
      this.pitch = clamp(this.pitch - e.movementY * LOOK, -MOVE.pitchLimit, MOVE.pitchLimit);
    },
    wheel: (e: WheelEvent) => { if (!this.paused) this.camDist = clamp(this.camDist + e.deltaY * 0.002, 1.4, 6); },
    contextmenu: (e: Event) => e.preventDefault(),
    lockchange: () => {
      if (document.pointerLockElement === this.h.renderer.domElement) { this.lockRefused = false; this.unpause(); }
      else if (!this.fakeLock && !this.paused) this.pause();
    },
    lockerror: () => { this.lockRefused = true; this.pause(); },
    blur: () => { this.keys.clear(); this.mouse.left = this.mouse.right = false; },
  };

  private listen(on: boolean) {
    const f = on ? 'addEventListener' : 'removeEventListener';
    const hd = this.handlers;
    window[f]('keydown', hd.keydown as EventListener);
    window[f]('keyup', hd.keyup as EventListener);
    window[f]('mousedown', hd.mousedown as EventListener);
    window[f]('mouseup', hd.mouseup as EventListener);
    window[f]('mousemove', hd.mousemove as EventListener);
    window[f]('blur', hd.blur);
    this.h.viewport[f]('wheel', hd.wheel as EventListener);
    this.h.viewport[f]('contextmenu', hd.contextmenu);
    document[f]('pointerlockchange', hd.lockchange);
    document[f]('pointerlockerror', hd.lockerror);
  }

  /** Play needs the pointer lock, as in Game03; play starts when the browser grants it (pointerlockchange). */
  private requestLock() {
    this.sfx.wake();
    try {
      const r = this.h.renderer.domElement.requestPointerLock() as unknown as Promise<void> | undefined;
      r?.catch?.(() => this.handlers.lockerror());
    } catch { this.handlers.lockerror(); }
  }

  private unpause() {
    this.paused = false;
    this.dom.pause.hidden = true;
    this.sfx.wake();
  }

  private pause() {
    this.paused = true;
    this.fakeLock = false;
    if (document.pointerLockElement === this.h.renderer.domElement) document.exitPointerLock();
    this.dom.pause.hidden = false;
    this.dom.pauseMsg.hidden = !this.lockRefused;
    this.keys.clear();
    this.mouse.left = this.mouse.right = false;
  }

  /** Game03: weapon commands only on the ground and when nothing else is going on. */
  private busy() { return this.mode !== 'ground' || !!this.upperShot || !!this.grenade || !!this.baseShot?.lock; }

  private onKey(code: string) {
    if (code in SLOT_KEY) {
      if (this.busy()) return;
      const s = SLOT_KEY[code];
      if (!this.slotItem.has(s)) this.note(`no ${SLOT_NAME[s]} paired with this character`);
      else this.want = this.want === s ? null : s;   // the same key again holsters
      return;
    }
    switch (code) {
      case 'KeyG':
        if (this.busy()) break;
        if (!this.rig.has('grenade_throw') || !this.slotItem.has('grenade')) { this.note('no grenade_throw clip or grenade pairing'); break; }
        this.grenade = { resume: this.equipped };
        this.want = null;
        break;
      case 'KeyR': if (!this.busy()) this.reload(); break;
      case 'KeyC': {
        if (this.mode === 'downed') break;
        this.crouchWant = !this.crouchWant;
        const p = this.h.group.position;
        if (!this.crouchWant && this.crouched && this.blocked(p.x, p.z, p.y, MOVE.tall)) this.note('no headroom: stands up once there is room');
        break;
      }
      case 'Space': this.jump(); break;
      case 'KeyK': if (this.mode !== 'downed') this.kill(); break;
      case 'KeyE': if (this.mode === 'downed') this.revive(); break;
      case 'KeyH': this.dom.help.hidden = !this.dom.help.hidden; break;
      case 'KeyJ': {
        const names = [...this.h.additive.keys()].filter((n) => n.startsWith('hit_'));
        if (names.length) this.hitSelf(names[Math.floor(Math.random() * names.length)]);
        break;
      }
      case 'KeyQ': this.side = -this.side; break;
      case 'KeyB': this.dummies.forEach((d) => d.colliders.forEach((c) => (c.visible = !c.visible))); break;
      case 'KeyM': this.sfx.muted = !this.sfx.muted; this.note(this.sfx.muted ? 'sound off' : 'sound on'); break;
    }
  }

  // ---------------------------------------------------------------- body: shared helpers
  private part(): Part { return this.upper.active ? 'lower' : 'full'; }
  private ref(name: string, fallback: number) { return this.info.get(name)?.referenceSpeed ?? fallback; }
  private fwd(yaw = this.legYaw) { return new THREE.Vector2(Math.sin(yaw), Math.cos(yaw)); }
  /** Turn the legs toward `to` at no more than `rate` rad/s (Game03 turns by a fixed amount per tick). */
  private turnToward(to: number, rate: number, dt: number) {
    this.legYaw += clamp(wrap(to - this.legYaw), -rate * dt, rate * dt);
  }

  /** The speed the input asks for (Game03: Alt walks, Shift sprints, aiming walks). */
  private targetSpeed(inp: ReturnType<Playtest['readInput']>) {
    if (!inp.wish) return 0;
    if (this.crouched) return this.ref('crouch_walk', 0.84);
    if (inp.walk || this.aiming) return this.ref('walk', 1.4);
    return inp.sprint ? MOVE.sprint : this.ref('run', 3.5);
  }

  /** Inside a solid volume (footprint grown by the body radius) between y and y + height. */
  private blocked(x: number, z: number, y: number, height: number): boolean {
    for (const b of this.boxes) {
      if (x > b.minX - RADIUS && x < b.maxX + RADIUS && z > b.minZ - RADIUS && z < b.maxZ + RADIUS && b.top > y + 0.05 && b.bottom < y + height) return true;
    }
    return Math.abs(x) > BOUNDS || Math.abs(z) > BOUNDS;
  }

  /** A standing dummy in the way. A move that takes the body further from a dummy is always allowed,
   * so a dummy that walks into the player cannot trap it. */
  private dummyBlocks(x: number, z: number) {
    const p = this.h.group.position, r = RADIUS + 0.3;
    return this.dummies.some((d) => {
      if (d.downT >= 0) return false;
      const { x: dx, z: dz } = d.group.position;
      const after = Math.hypot(x - dx, z - dz);
      return after < r && after < Math.hypot(p.x - dx, p.z - dz);
    });
  }

  /** The surface under (x, z) for a body at height y: walkable fixtures, and the tops of solid boxes it already stands on. */
  private surface(x: number, z: number, y: number): number {
    let s = groundHeight(x, z);
    for (const b of this.boxes) {
      if (!b.bar && x >= b.minX && x <= b.maxX && z >= b.minZ && z <= b.maxZ && b.top <= y + 0.05) s = Math.max(s, b.top);
    }
    return s;
  }

  /** Move by (dx, dz), sliding along whatever blocks the full move. */
  private tryMove(dx: number, dz: number) {
    const p = this.h.group.position;
    const hgt = this.crouched ? MOVE.low : MOVE.tall;
    const ok = (x: number, z: number) => !this.blocked(x, z, p.y, hgt) && !this.dummyBlocks(x, z) && this.surface(x, z, p.y) - p.y <= MOVE.step;
    if (ok(p.x + dx, p.z + dz)) { p.x += dx; p.z += dz; return true; }
    if (Math.abs(dx) > 1e-6 && ok(p.x + dx, p.z)) { p.x += dx; this.vel.y *= 0.6; return false; }
    if (Math.abs(dz) > 1e-6 && ok(p.x, p.z + dz)) { p.z += dz; this.vel.x *= 0.6; return false; }
    this.vel.multiplyScalar(0.5);
    return false;
  }

  /** Play a one-shot on the base layer. lock: no movement until it ends; cancelAfter: movement input cancels it after this many seconds. */
  private startBaseShot(name: string, o: Omit<BaseShot, 'name' | 't' | 'dur'> & { fade?: number; part?: Part }) {
    if (!this.base.play(name, o.part ?? this.part(), { fade: o.fade ?? 0.15, loop: false })) return false;
    this.baseShot = { name, t: 0, dur: this.base.duration, lock: o.lock, cancelAfter: o.cancelAfter, turnDeg: o.turnDeg, onEnd: o.onEnd };
    return true;
  }

  /** Base layer to `name` unless it already plays it. Gaits keep their phase when they swap (all start on foot_l_down). */
  private ensureBase(name: string, scale = 1, fade = 0.25) {
    const part = this.part();
    if (this.base.name === name && this.base.part === part) { this.base.setScale(scale); return; }
    let at = 0;
    const sync = GAITS.has(name) && GAITS.has(this.base.name) && this.base.duration > 0;
    if (sync) {
      const dur = this.rig.clip(name, 'full')?.duration ?? 0;
      at = ((this.base.time / this.base.duration) % 1) * dur;
    }
    this.base.play(name, part, { fade, at, scale, sync });
  }

  private visualYaw() {
    const s = this.baseShot;
    return s?.turnDeg ? this.legYaw + deg(s.turnDeg) * Math.min(1, s.t / s.dur) : this.legYaw;
  }

  /** Which standard flight the body is on, the pitch-line height there and, when walking along it, the stair clip and its phase.
   * The clip is driven by position, so the feet stay on the treads at any speed (contract §6, stairs). */
  private stairAt(): { f: Flight; pitch: number; clip?: string; phase?: number } | null {
    const p = this.h.group.position;
    if (this.crouched) return null;
    for (const f of FLIGHTS) {
      if (Math.abs(p.x - f.x) > f.w / 2) continue;
      const s = f.dir * (p.z - f.riser0);
      if (s <= -f.going / 2 || s >= (f.n - 0.5) * f.going) continue;
      const pitch = f.base + f.rise * (s / f.going + 0.5);
      const speed = this.vel.length();
      if (speed < 0.1) return { f, pitch };
      const along = (f.dir * this.vel.y) / speed;
      const facing = Math.abs(wrap(this.legYaw - Math.atan2(this.vel.x, this.vel.y))) < deg(45);
      if (Math.abs(along) < 0.6 || !facing) return { f, pitch };
      const clip = along > 0 ? 'stairs_up' : 'stairs_down';
      const st = this.info.get(clip)?.stairs;
      if (!st || !this.rig.has(clip)) return { f, pitch };
      const cyc = (st.stepsPerCycle ?? 2) * st.going;
      const dist = (along > 0 ? s : (f.n - 1) * f.going - s) + (st.entryDistance ?? 0);
      return { f, pitch, clip, phase: (((dist / cyc) % 1) + 1) % 1 };
    }
    return null;
  }

  /** Moving along a standard flight, or within 0.7 m of its ramp toward it (Game03 slows the body before the hand-over).
   * The ramp starts half a tread before the first riser. */
  private nearStairs(): boolean {
    const p = this.h.group.position, speed = this.vel.length();
    if (this.crouched || speed < 0.1) return false;
    for (const f of FLIGHTS) {
      if (Math.abs(p.x - f.x) > f.w / 2) continue;
      const along = (f.dir * this.vel.y) / speed;
      if (Math.abs(along) < 0.6) continue;
      const s = f.dir * (p.z - f.riser0), lo = -f.going / 2, hi = (f.n - 0.5) * f.going;
      if (along > 0 ? s > lo - MOVE.stairLead && s < hi : s < hi + MOVE.stairLead && s > lo) return true;
    }
    return false;
  }

  // ---------------------------------------------------------------- body: ground
  private updateGround(dt: number, inp: ReturnType<Playtest['readInput']>) {
    const g = this.h.group, p = g.position;

    // one-shots on the base layer (crouch transitions, land, turns in place)
    const shot = this.baseShot;
    if (shot) {
      shot.t += dt;
      // A cancelled turn keeps legYaw: the clip's own turn fades out with the crossfade, so nothing snaps.
      if (inp.wish && shot.cancelAfter !== undefined && shot.t >= shot.cancelAfter) this.baseShot = null;
      else if (shot.t >= shot.dur) { this.baseShot = null; shot.onEnd?.(); }
    }
    let locked = !!this.baseShot?.lock;
    if (!locked) { this.applyCrouch(); locked = !!this.baseShot?.lock; }

    // Game03: holding Space vaults a standard obstacle ahead once it is within the clip's entry distance + 0.35 m
    if (inp.jump && !locked && this.canVault()) {
      const v = this.findVault();
      if (v && v.dist <= v.entry + MOVE.vaultReach) { this.startVault(v); return; }
    }

    // speed: Game03's response, about 11 per second toward the wanted speed
    const target = locked ? 0 : this.targetSpeed(inp);
    const goal = inp.wish ? inp.wish.clone().multiplyScalar(target) : new THREE.Vector2();
    this.vel.lerp(goal, damp(MOVE.accel, dt));
    const st = this.stairAt();
    this.stair = st?.clip ? { clip: st.clip, pitch: st.pitch } : null;
    if (this.stair || this.nearStairs()) {
      if (this.vel.length() > MOVE.stairSpeed) this.vel.setLength(MOVE.stairSpeed);
    }
    if (!locked) this.tryMove(this.vel.x * dt, this.vel.y * dt);
    const speed = this.vel.length();

    // facing (Game03): the legs turn to the movement; aiming and moving more than 1.75 rad off the aim walks backwards.
    // Standing and aiming: a turn clip past 1.2 rad; crouched, the legs follow the aim slowly.
    let back = false;
    const moveYaw = speed > 0.15 ? Math.atan2(this.vel.x, this.vel.y) : null;
    if (moveYaw !== null && !locked) {
      let to = moveYaw;
      if (this.aiming && Math.abs(wrap(moveYaw - this.yaw)) > MOVE.aimBack) { to += Math.PI; back = true; }
      this.turnToward(to, MOVE.turnRate, dt);
    } else if (moveYaw === null && this.aimFacing && !this.baseShot) {
      const off = wrap(this.yaw - this.legYaw);
      if (this.crouched) this.turnToward(this.yaw, MOVE.crouchTurn, dt);
      else if (Math.abs(off) > MOVE.aimTurn) {
        const name = off > 0 ? 'turn_l_90' : 'turn_r_90';
        const turnDeg = this.info.get(name)?.turnDeg;
        if (turnDeg && this.rig.has(name)) {
          this.startBaseShot(name, { lock: false, cancelAfter: 0, turnDeg, fade: 0.15, onEnd: () => {
            this.legYaw += deg(turnDeg);
            g.rotation.y = this.legYaw;
            this.base.play(this.crouched ? 'crouch_idle' : 'idle', this.part(), { fade: 0 });
          } });
        } else this.turnToward(this.yaw, MOVE.turnRate, dt);
      }
    }
    g.rotation.y = this.legYaw;

    // height: the pitch line on a stair clip, else the surface (smoothed); walking off an edge falls
    const surf = this.surface(p.x, p.z, p.y);
    if (this.stair) p.y += (this.stair.pitch - p.y) * damp(20, dt);
    else if (surf < p.y - MOVE.drop) { this.startFall(); return; }
    else p.y += (surf - p.y) * damp(14, dt);

    if (this.baseShot) return;
    if (this.stair) {
      this.ensureBase(this.stair.clip, 0, 0.2);
      this.base.time = (st!.phase ?? 0) * this.base.duration;
      return;
    }
    const name = this.pickGait(speed, !!inp.wish);
    const refSpeed = this.ref(name, name === 'run' ? 3.5 : name === 'crouch_walk' ? 0.84 : 1.4);
    const scale = GAITS.has(name) ? clamp(speed / refSpeed, 0.55, MAX_PLAYBACK) * (back ? -1 : 1) : 1;
    this.ensureBase(name, scale, this.base.name === 'idle' || name === 'idle' ? 0.25 : 0.3);
  }

  private pickGait(speed: number, wish: boolean): string {
    if (this.crouched) return speed > 0.12 || (wish && speed > 0.05) ? 'crouch_walk' : 'crouch_idle';
    let g = this.gait;
    if (g === 'idle') { if (speed > 0.2) g = speed > 2.5 ? 'run' : 'walk'; }
    else if (g === 'walk') { if (speed > 2.5) g = 'run'; else if (speed < 0.12) g = 'idle'; }
    else if (speed < 2.1) g = speed < 0.12 ? 'idle' : 'walk';
    this.gait = g;
    return g;
  }

  /** Apply the crouch request (Game03): on the ground, not during a locked one-shot, and standing up needs headroom.
   * The transition clip plays only when standing still. */
  private applyCrouch() {
    if (this.crouchWant === this.crouched) return;
    const moving = this.vel.length() > 0.3;
    if (this.crouchWant) {
      this.crouched = true;
      if (!moving) this.startBaseShot('stand_to_crouch', { lock: true });
      return;
    }
    const p = this.h.group.position;
    if (this.blocked(p.x, p.z, p.y, MOVE.tall)) return;
    this.crouched = false;
    if (!moving) this.startBaseShot('crouch_to_stand', { lock: true });
  }

  /** Space pressed. Game03: no jump while crouched, and none with a vaultable wall ahead (holding Space vaults it). */
  private jump() {
    if (this.mode !== 'ground' || this.crouched || this.baseShot?.lock) return;
    if (this.findVault()) return;   // also during a one-shot: holding Space vaults once it ends
    this.mode = 'air';
    this.baseShot = null;
    this.vy = 0;
    const takeoff = this.info.get('jump_start')?.markers?.find((m) => m.name === 'takeoff')?.time ?? 0.4;
    if (this.upperShot) {
      // Game03: with an upper-body one-shot playing (draw, reload, throw), leave the ground at once.
      this.vy = MOVE.jump;
      this.jumpWind = -1;
      this.base.play('jump_start', this.part(), { fade: 0.1, loop: false, at: takeoff });
    } else {
      // jump_start from 0.2 s (the wind-up is skipped), then a ballistic hop from its takeoff marker
      const at = Math.min(MOVE.jumpSkip, takeoff);
      this.base.play('jump_start', this.part(), { fade: 0.1, loop: false, at });
      this.jumpWind = takeoff - at;
    }
  }

  private startFall() {
    this.mode = 'air';
    this.jumpWind = -1;
    this.vy = 0;
    this.baseShot = null;
    this.base.play('fall', this.part(), { fade: 0.15 });
  }

  // ---------------------------------------------------------------- body: air
  private updateAir(dt: number, inp: ReturnType<Playtest['readInput']>) {
    const p = this.h.group.position;
    if (this.jumpWind >= 0) {
      this.jumpWind -= dt;
      if (this.jumpWind < 0) this.vy = MOVE.jump;
    } else {
      this.vy -= MOVE.gravity * dt;
      p.y += this.vy * dt;
      if (this.base.name === 'jump_start' && this.base.time >= this.base.duration - 0.02) this.base.play('fall', this.part(), { fade: 0.15 });
    }
    // Game03: a little air control, only while a direction is held
    if (inp.wish) this.vel.lerp(inp.wish.clone().multiplyScalar(this.targetSpeed(inp)), damp(MOVE.airAccel, dt));
    this.tryMove(this.vel.x * dt, this.vel.y * dt);
    const surf = this.surface(p.x, p.z, p.y);
    if (this.jumpWind < 0 && this.vy <= 0 && p.y <= surf) {
      const down = -this.vy;
      p.y = surf;
      this.vy = 0;
      this.mode = 'ground';
      const hard = down > MOVE.hardLand;
      this.sfx.play('land', hard ? 1 : 0.6);
      // Game03: the land clip only for a hard landing with no move input and nothing in progress
      if (hard && !inp.wish && !this.upperShot) this.startBaseShot('land', { lock: false, cancelAfter: 0.12, fade: 0.05 });
    }
  }

  // ---------------------------------------------------------------- body: traversal
  /** A traversal clip takes the whole body, so not while crouched or during a draw, stow, reload or throw:
   * cutting those short would lose their outcome (a grenade would be thrown again). */
  private canVault() { return !this.crouched && !this.upperShot && !this.grenade; }

  /** The standard obstacle straight ahead (0.2 to 3 m, square on within about 37°) and the traversal clip for it
   * (contract §6). A low wall takes the running vault above 2.2 m/s (Game03). */
  private findVault(): Vault | null {
    const p = this.h.group.position;
    const speed = this.vel.length();
    const dir = speed > 0.3 ? this.vel.clone().normalize() : this.fwd();
    let best: Vault | null = null;
    for (const b of this.boxes) {
      const hgt = b.top - p.y;
      if (b.bar || hgt < 0.3 || hgt > 1.3 || b.bottom > p.y + 0.05) continue;
      const hit = rayBox(p.x, p.z, dir.x, dir.y, b);
      if (!hit) continue;
      if (-(dir.x * hit.nx + dir.y * hit.nz) < MOVE.vaultSquare) continue;
      const lateral = hit.nx !== 0 ? [p.z, b.minZ, b.maxZ] : [p.x, b.minX, b.maxX];
      if (lateral[0] < lateral[1] + 0.35 || lateral[0] > lateral[2] - 0.35) continue;
      const depth = hit.nx !== 0 ? b.maxX - b.minX : b.maxZ - b.minZ;
      const dist = hit.nx === -1 ? b.minX - p.x : hit.nx === 1 ? p.x - b.maxX : hit.nz === -1 ? b.minZ - p.z : p.z - b.maxZ;
      if (dist < 0.2 || dist > MOVE.vaultSpan || (best && dist >= best.dist)) continue;
      const fits = [...this.info].filter(([name, info]) => {
        const tr = info.traversal;
        return !!tr && !!info.travel && this.rig.has(name)
          && Math.abs(hgt - (tr.obstacleHeight ?? 0)) <= 0.12 && Math.abs(depth - (tr.obstacleDepth ?? 0)) <= 0.12;
      }).sort((a, c) => (a[1].traversal!.approachSpeed ?? 0) - (c[1].traversal!.approachSpeed ?? 0));
      if (!fits.length) continue;
      const [clip, info] = speed > MOVE.vaultRun ? fits[fits.length - 1] : fits[0];
      const tr = info.traversal!;
      best = { clip, info, box: b, nx: hit.nx, nz: hit.nz, entry: tr.entryDistance ?? 1, speed: tr.approachSpeed ?? 1.4, dist };
    }
    return best;
  }

  /** Start the clip where the body is, and blend the body to the clip's entry distance, square on, over 0.3 s (Game03). */
  private startVault(v: Vault) {
    const p = this.h.group.position;
    if (!this.base.play(v.clip, 'full', { fade: 0.15, loop: false })) return;
    this.mode = 'traverse';
    this.baseShot = null;
    this.vel.set(0, 0);
    // Closer than the entry distance, the body blends back from the wall: not into anything behind it.
    let back = v.dist - v.entry;
    if (back < 0) {
      for (const k of [1, 0.75, 0.5, 0.25, 0]) {
        const x = p.x - v.nx * back * k, z = p.z - v.nz * back * k;
        if (k === 0 || (!this.blocked(x, z, p.y, MOVE.tall) && this.surface(x, z, p.y) - p.y <= MOVE.step && p.y - this.surface(x, z, p.y) <= MOVE.drop)) { back *= k; break; }
      }
    }
    this.trav = {
      ...v, t: 0, dur: this.base.duration,
      from: new THREE.Vector2(p.x, p.z), to: new THREE.Vector2(p.x - v.nx * back, p.z - v.nz * back),
      fromYaw: this.legYaw, toYaw: Math.atan2(-v.nx, -v.nz),
    };
    this.note(`${v.clip}: from ${v.dist.toFixed(2)} m, entry ${v.entry} m`);
  }

  /** The root stays still in the clip; at its end, move the entity by `travel` and go on in the clip's gait (contract §6). */
  private updateTraverse(dt: number) {
    const tv = this.trav!, g = this.h.group, p = g.position;
    tv.t += dt;
    const k = THREE.MathUtils.smoothstep(tv.t / 0.3, 0, 1);
    p.x = THREE.MathUtils.lerp(tv.from.x, tv.to.x, k);
    p.z = THREE.MathUtils.lerp(tv.from.y, tv.to.y, k);
    this.legYaw = tv.fromYaw + wrap(tv.toYaw - tv.fromYaw) * k;
    g.rotation.y = this.legYaw;
    if (tv.t < tv.dur) return;
    const tr = tv.info.travel!;
    const f = this.fwd(), left = new THREE.Vector2(f.y, -f.x);
    p.x += f.x * tr.forward + left.x * tr.left;
    p.z += f.y * tr.forward + left.y * tr.left;
    p.y = this.surface(p.x, p.z, p.y + tr.up + 0.05);
    const gait = tv.speed > 2.3 ? 'run' : 'walk';
    this.gait = gait;
    this.vel.copy(f).multiplyScalar(tv.speed);
    this.trav = null;
    this.mode = 'ground';
    this.base.play(gait, this.part(), { fade: 0, at: 0 });
    this.note(`${tv.clip}: done, moved ${tr.forward} m`);
  }

  // ---------------------------------------------------------------- body: killed and downed
  private kill() {
    const p = this.h.group.position;
    p.y = this.surface(p.x, p.z, p.y + 0.05);   // killed in the air: down on the surface below
    this.mode = 'downed';
    this.equipped = this.want = null;
    this.grenade = null;
    this.upperShot = null;
    this.trav = null;
    this.baseShot = null;
    this.crouched = this.crouchWant = false;
    this.vel.set(0, 0);
    this.vy = 0;
    this.jumpWind = -1;
    const recover = this.rig.clip('downed_recover', 'full');
    if (recover) {
      // No physics here: a seeded loose pose stands in for the settled ragdoll (asset contract §6).
      const old = this.rig.clip(STAND_IN, 'full');
      if (old) this.h.mixers.forEach((m) => m.uncacheClip(old));
      const standIn = ragdollStandIn(recover, 7 + 13 * this.kills++, STAND_IN);
      this.rig.add(standIn);
      this.base.play(standIn.name, 'full', { fade: 0.35 });
      this.downed = { phase: 'ragdoll', t: 0, dur: 3 };
      this.note('killed: ragdoll stand-in for 3 s, then downed_recover → downed_wave. E: get up');
    } else {
      this.base.play('downed', 'full', { fade: 0.15, loop: false });
      this.downed = { phase: 'hold', t: 0, dur: Infinity };
    }
  }

  private updateDowned(dt: number) {
    const d = this.downed!;
    d.t += dt;
    if (d.t < d.dur) return;
    if (d.phase === 'ragdoll' && this.base.play('downed_recover', 'full', { fade: this.info.get('downed_recover')?.blendIn ?? 0.4, loop: false })) {
      Object.assign(d, { phase: 'recover', t: 0, dur: this.base.duration });
    } else if (d.phase === 'recover' && this.base.play('downed_wave', 'full', { fade: 0.2 })) {
      Object.assign(d, { phase: 'wave', t: 0, dur: Infinity });
    }
  }

  private revive() {
    this.mode = 'ground';
    this.downed = null;
    this.gait = 'idle';
    this.crouched = this.crouchWant = false;
    this.base.play('idle', 'full', { fade: 0.8 });
  }

  private hitSelf(name: string) {
    const add = this.h.additive.get(name);
    if (!add) return;
    for (const m of this.h.mixers) {
      const a = m.clipAction(add);
      a.setLoop(THREE.LoopOnce, 1);
      a.clampWhenFinished = false;
      a.reset().play();
    }
    this.note(`self: ${name}`);
  }

  /** Put back the spine pose the mixer wrote last frame. The mixer only writes a bone when its blended value
   * changes, so without this a constant track (a held pose) would keep last frame's aim offset and add to it. */
  private restoreSpine() {
    for (const [b, q] of this.spineClean) b.quaternion.copy(q);
    this.spineClean.clear();
  }

  /** Procedural aim offset: after the clips, turn the spine toward the camera (yaw and pitch), shared over three bones. */
  private applyAim(dt: number) {
    this.twistW += ((this.aimFacing ? 1 : 0) - this.twistW) * damp(10, dt);
    if (this.twistW < 0.01) return;
    const yaw = clamp(wrap(this.yaw - this.visualYaw()), -deg(100), deg(100)) * this.twistW;
    const pitch = clamp(this.pitch + this.kick, -deg(55), deg(55)) * this.twistW;
    const right = new THREE.Vector3(-Math.cos(this.yaw), 0, Math.sin(this.yaw));
    const qy = new THREE.Quaternion(), qp = new THREE.Quaternion(), pq = new THREE.Quaternion(), d = new THREE.Quaternion();
    for (const root of this.h.roots) {
      let bones = this.spineCache.get(root);
      if (!bones) { bones = SPINE.map(([n]) => root.getObjectByName(n)).filter((b): b is THREE.Object3D => !!b); this.spineCache.set(root, bones); }
      if (bones.length !== SPINE.length) continue;
      bones.forEach((b, i) => {
        const k = SPINE[i][1];
        this.spineClean.set(b, b.quaternion.clone());
        d.multiplyQuaternions(qp.setFromAxisAngle(right, pitch * k), qy.setFromAxisAngle(UP, yaw * k));
        b.parent!.getWorldQuaternion(pq);
        b.quaternion.premultiply(pq.clone().invert().multiply(d).multiply(pq));
      });
    }
  }

  // ---------------------------------------------------------------- loadout: draw, stow, held poses, reload, grenade
  private updateWeapons(dt: number, inp: ReturnType<Playtest['readInput']>) {
    this.fireCd -= dt;
    if (this.heavyReload > 0 && (this.heavyReload -= dt) <= 0) this.ammo.heavy = MAG.heavy;
    if (this.mode === 'downed' || this.mode === 'traverse') {
      if (this.upper.active) this.upper.stop(0.15);
      this.upperShot = null;
      return;
    }
    if (this.upperShot && (this.upperShot.t += dt) >= this.upperShot.dur) {
      const s = this.upperShot;
      this.upperShot = null;
      s.onEnd();
    }
    if (!this.upperShot) {
      // A slot change chains a stow and a draw (contract §3, standard loadout).
      if (this.equipped !== this.want) {
        const e = this.equipped, w = this.want;
        if (e) this.startUpper(`stow_${e}`, () => { this.equipped = null; });
        else if (w) this.startUpper(`draw_${w}`, () => { this.equipped = w; });
      } else if (this.grenade && !this.equipped) {
        const g = this.grenade;
        this.startUpper('grenade_throw', () => { this.grenade = null; this.want = g.resume; });
      }
    }
    if (!this.upperShot) {
      const held = this.heldClip(this.aiming || this.now - this.lastFire < 1.0);
      if (held) { if (this.upper.name !== held) this.upper.play(held, 'upper', { fade: 0.15 }); }
      else if (this.upper.active) this.upper.stop(0.25);
    }
    if (inp.fire && this.equipped && !this.upperShot && this.fireCd <= 0) this.fire();
  }

  private startUpper(name: string, onEnd: () => void, fade = 0.15) {
    if (!this.upper.play(name, 'upper', { fade, loop: false })) { this.note(`clip '${name}' missing: skipped`); onEnd(); return; }
    this.upperShot = { name, t: 0, dur: this.upper.duration, onEnd };
  }

  private heldClip(aiming: boolean): string | null {
    const e = this.equipped;
    if (!e) return null;
    const pick = (...names: string[]) => names.find((n) => this.rig.has(n)) ?? null;
    if (e === 'medium') return aiming ? pick('aim_medium', 'ready_medium') : pick('ready_medium', 'aim_medium');
    return pick(`aim_${e}`);
  }

  private cap(slot: Slot) { return slot === 'medium' ? this.h.tubeRounds ?? MAG.medium : MAG[slot]; }

  private reload() {
    const e = this.equipped;
    if (!e || this.upperShot || this.ammo[e] >= this.cap(e) || this.mode === 'downed') return;
    if (e === 'heavy' && !this.rig.has('reload_heavy')) return;
    if (e === 'medium' && this.h.tubeRounds) {
      // Round by round: get ready, one clip per round, pump.
      const next = () => {
        if (this.ammo.medium >= this.cap('medium')) this.startUpper('reload_shell_end', () => {}, 0);
        else this.startUpper('reload_shell_load', () => { this.ammo.medium++; next(); }, 0);
      };
      this.startUpper('reload_shell_start', next);
      return;
    }
    this.startUpper(`reload_${e}`, () => { this.ammo[e] = MAG[e]; });
  }

  // ---------------------------------------------------------------- firing (hitscan, rocket, grenade)
  private fire() {
    const slot = this.equipped!;
    const tube = slot === 'medium' && !!this.h.tubeRounds;
    if ((slot !== 'medium' || tube) && !this.mouse.leftEdge) return;            // pistol and launchers: one shot per click
    if (this.ammo[slot] <= 0) {
      if (this.mouse.leftEdge) { this.sfx.play('click'); this.reload(); }
      return;
    }
    this.ammo[slot]--;
    this.lastFire = this.now;
    this.fireCd = slot === 'medium' ? 0.1 : slot === 'light' ? 0.16 : 1.0;
    const muzzle = this.muzzleWorld();
    const aim = this.aimHit();
    this.flash.position.copy(muzzle);
    this.flash.intensity = 4;
    if (slot === 'heavy' || tube) {
      this.startUpper(tube ? 'fire_pump' : 'fire_heavy', () => {}, 0.05);
      if (!tube && !this.rig.has('reload_heavy')) this.heavyReload = 2.5;
      this.sfx.play('rocket');
      this.kick += deg(3);
      const dir = aim.point.clone().sub(muzzle).normalize();
      const body = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.32, 8), new THREE.MeshStandardMaterial({ color: 0x55594f, roughness: 0.6 }));
      body.quaternion.setFromUnitVectors(UP, dir);
      body.position.copy(muzzle);
      this.h.scene.add(body);
      this.projectiles.push({ kind: 'rocket', obj: body, vel: dir.multiplyScalar(45), t: 0, fuse: 4 });
      return;
    }
    this.sfx.play(slot === 'medium' ? 'shot' : 'pistol');
    this.kick += deg(slot === 'medium' ? 0.55 : 1.1);
    this.tracer(muzzle, aim.point);
    this.puff(aim.point, 0xb8b0a0, 0.05, 0.25);
    if (aim.dummy && aim.region) this.damage(aim.dummy, aim.region, (DAMAGE[aim.region] ?? 25) * (slot === 'light' ? 0.8 : 1), slot === 'medium' ? 'rifle' : 'pistol');
  }

  private socketWorld(name: string) {
    const out = new THREE.Vector3();
    const s = this.h.activeRoot()?.getObjectByName(name);
    return s ? s.getWorldPosition(out) : this.h.group.getWorldPosition(out).setY(this.h.group.position.y + 1.3);
  }

  /** The muzzle of the visible item on socket_hand_r. */
  private muzzleWorld(): THREE.Vector3 {
    const socket = this.h.activeRoot()?.getObjectByName('socket_hand_r');
    const item = socket?.children.find((c) => c.visible && c.getObjectByName('muzzle'));
    return item ? item.getObjectByName('muzzle')!.getWorldPosition(new THREE.Vector3()) : this.socketWorld('socket_hand_r');
  }

  /** Where the crosshair points: dummy hitboxes (the draft ragdoll shapes), fixtures, cover walls or the ground. */
  private aimHit(): { point: THREE.Vector3; dummy?: Dummy; region?: string } {
    const cam = this.h.camera, dir = cam.getWorldDirection(new THREE.Vector3());
    const skip = Math.max(0, this.pivot.clone().sub(cam.position).dot(dir));   // start level with the character, not behind it
    this.ray.set(cam.position.clone().addScaledVector(dir, skip), dir);
    this.ray.far = 300;
    const hits = this.ray.intersectObjects([...this.dummies.flatMap((d) => d.colliders), ...this.blockers], false);
    const ground = this.ray.ray.intersectPlane(new THREE.Plane(UP, 0), new THREE.Vector3());
    const first = hits[0];
    const groundDist = ground ? ground.distanceTo(this.ray.ray.origin) : Infinity;
    if (first && first.distance < groundDist) {
      const ud = first.object.userData as { dummy?: Dummy; region?: string };
      return { point: first.point, dummy: ud.dummy, region: ud.region };
    }
    return { point: ground ?? this.ray.ray.at(300, new THREE.Vector3()) };
  }

  private throwGrenade() {
    const obj = this.h.itemScene('grenade');
    if (!obj) return;
    const hand = this.h.activeRoot()?.getObjectByName('socket_hand_r');
    if (hand) { hand.getWorldPosition(obj.position); hand.getWorldQuaternion(obj.quaternion); }
    const dir = this.h.camera.getWorldDirection(new THREE.Vector3());
    const vel = dir.multiplyScalar(12).add(new THREE.Vector3(this.vel.x, 3, this.vel.y));
    this.h.scene.add(obj);
    this.projectiles.push({ kind: 'grenade', obj, vel, t: 0, fuse: 2.5 });
  }

  private updateProjectiles(dt: number) {
    for (const pr of [...this.projectiles]) {
      pr.t += dt;
      const p = pr.obj.position;
      if (pr.kind === 'rocket') {
        const step = pr.vel.length() * dt;
        this.ray.set(p, pr.vel.clone().normalize());
        this.ray.far = step;
        const hit = this.ray.intersectObjects([...this.dummies.flatMap((d) => d.colliders), ...this.blockers], false)[0];
        const groundT = pr.vel.y < 0 ? -p.y / pr.vel.y : Infinity;
        if (hit || groundT <= dt || pr.t > pr.fuse) {
          this.explode(hit ? hit.point : groundT <= dt ? p.clone().addScaledVector(pr.vel, groundT) : p.clone());
          this.removeProjectile(pr);
          continue;
        }
        p.addScaledVector(pr.vel, dt);
        if (Math.random() < 0.6) this.puff(p.clone(), 0x9a9690, 0.06, 0.5);
      } else {
        pr.vel.y -= G * dt;
        p.addScaledVector(pr.vel, dt);
        for (const b of this.boxes) {
          if (p.x < b.minX || p.x > b.maxX || p.z < b.minZ || p.z > b.maxZ || p.y < b.bottom || p.y > b.top) continue;
          // push out along the shallowest axis and bounce
          const pen = [[p.x - b.minX, 'x', b.minX - 0.01], [b.maxX - p.x, 'x', b.maxX + 0.01], [p.z - b.minZ, 'z', b.minZ - 0.01],
            [b.maxZ - p.z, 'z', b.maxZ + 0.01], [b.top - p.y, 'y', b.top + 0.01]] as [number, 'x' | 'y' | 'z', number][];
          const [, axis, to] = pen.reduce((a, c) => (c[0] < a[0] ? c : a));
          p[axis] = to;
          pr.vel[axis] *= -0.35;
        }
        const s = this.surface(p.x, p.z, p.y);
        if (p.y < s + 0.04) {
          p.y = s + 0.04;
          if (pr.vel.y < 0) pr.vel.y *= -0.3;
          pr.vel.x *= 0.6;
          pr.vel.z *= 0.6;
          if (Math.abs(pr.vel.y) < 0.6) pr.vel.y = 0;
        }
        if (pr.vel.lengthSq() > 0.05) { pr.obj.rotation.x += dt * 9; pr.obj.rotation.z += dt * 4; }
        if (pr.t > pr.fuse) { this.explode(p.clone()); this.removeProjectile(pr); }
      }
    }
  }

  private removeProjectile(pr: Projectile) {
    this.h.scene.remove(pr.obj);
    if (pr.kind === 'rocket') disposeTree(pr.obj);   // the grenade is a copy of the package's item: its geometry is shared
    this.projectiles = this.projectiles.filter((x) => x !== pr);
  }

  private explode(at: THREE.Vector3) {
    this.sfx.play('boom');
    this.blast.position.copy(at).y += 0.5;
    this.blast.intensity = 60;
    const fire = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12),
      new THREE.MeshBasicMaterial({ color: 0xffb050, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    fire.position.copy(at);
    this.effect(fire, 0.35, (k) => { fire.scale.setScalar(0.2 + 2.3 * k); (fire.material as THREE.MeshBasicMaterial).opacity = 1 - k; });
    const smoke = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 10), new THREE.MeshStandardMaterial({ color: 0x5d5a55, transparent: true, depthWrite: false, roughness: 1 }));
    smoke.position.copy(at);
    this.effect(smoke, 1.8, (k) => { smoke.scale.setScalar(0.5 + 2.5 * Math.sqrt(k)); smoke.position.y = at.y + k * 1.2; (smoke.material as THREE.MeshStandardMaterial).opacity = 0.6 * (1 - k); });
    for (const d of this.dummies) {
      const dist = d.group.position.clone().setY(d.group.position.y + 1).distanceTo(at);
      if (dist < 6) this.damage(d, 'torso', 140 * (1 - dist / 6), 'blast');
    }
    this.shake = Math.max(this.shake, 0.5 * Math.max(0, 1 - this.h.group.position.distanceTo(at) / 18));
  }

  private tracer(from: THREE.Vector3, to: THREE.Vector3) {
    const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([from, to]),
      new THREE.LineBasicMaterial({ color: 0xffe0a0, transparent: true, opacity: 0.9 }));
    this.effect(line, 0.06, (k) => ((line.material as THREE.LineBasicMaterial).opacity = 0.9 * (1 - k)));
  }

  private puff(at: THREE.Vector3, color: number, size: number, life: number) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(1, 8, 6), new THREE.MeshBasicMaterial({ color, transparent: true, depthWrite: false }));
    m.position.copy(at);
    this.effect(m, life, (k) => { m.scale.setScalar(size * (1 + 3 * k)); (m.material as THREE.MeshBasicMaterial).opacity = 0.8 * (1 - k); });
  }

  private effect(obj: THREE.Object3D, life: number, tick: (k: number) => void) {
    tick(0);
    this.h.scene.add(obj);
    this.fx.push({ obj, t: 0, life, tick });
  }

  private updateFx(dt: number) {
    this.flash.intensity = Math.max(0, this.flash.intensity - dt * 80);
    this.blast.intensity = Math.max(0, this.blast.intensity - dt * 150);
    for (const e of [...this.fx]) {
      e.t += dt;
      const k = Math.min(1, e.t / e.life);
      e.tick?.(k);
      if (k >= 1) {
        this.h.scene.remove(e.obj);
        disposeTree(e.obj);
        this.fx = this.fx.filter((x) => x !== e);
      }
    }
  }

  // ---------------------------------------------------------------- markers (presentation cues)
  private dispatchMarkers() {
    const crossed = [
      ...this.base.crossed(this.info.get(this.base.name)?.markers),
      ...this.upper.crossed(this.info.get(this.upper.name)?.markers),
    ];
    for (const m of crossed) {
      this.markerLog.push(m);
      if (m.startsWith('foot_')) this.sfx.play('step', this.base.name === 'run' ? 1 : 0.6);
      else if (m === 'grenade_release') this.throwGrenade();
      else if (m === 'grenade_pin' || m.startsWith('attach_')) this.sfx.play('click', 0.7);
      else if (m === 'mag_out' || m === 'mag_in') this.sfx.play('mag');
      else if (m === 'hand_l_down' || m === 'downed_ground' || m === 'downed_elbow') this.sfx.play('land', 0.5);
    }
    if (this.markerLog.length > 6) this.markerLog.splice(0, this.markerLog.length - 6);
  }

  // ---------------------------------------------------------------- target range
  private buildRange() {
    const mat = new THREE.MeshStandardMaterial({ color: 0x8f8a80, roughness: 0.9 });
    this.owned.push(mat);
    for (const w of RANGE_WALLS) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w.w, w.h, w.d), mat);
      this.owned.push(m.geometry);
      m.position.set(w.x, w.h / 2, w.z + w.d / 2);
      m.castShadow = m.receiveShadow = true;
      this.extras.add(m);
      this.blockers.push(m);
      this.label(w.label, new THREE.Vector3(w.x, w.h + 0.25, w.z + w.d / 2), 'fixture');
    }
    this.label('Target range · idle, walking and running dummies · hitboxes = draft ragdoll shapes (B)', new THREE.Vector3(12.5, 2.6, 2), 'fixture');
    const regions = Object.entries(this.h.manifest.hitRegions ?? {});
    for (const def of DUMMIES) {
      const root = this.h.spawnClone();
      const group = new THREE.Group();
      group.add(root);
      group.position.set(def.c[0], 0, def.c[1]);
      group.rotation.y = def.yaw ?? 0;
      const colliders: THREE.Mesh[] = [];
      const mixer = new THREE.AnimationMixer(root);
      const div = document.createElement('div');
      div.className = 'label3d';
      const lbl = new CSS2DObject(div);
      lbl.position.set(0, 2.05, 0);
      group.add(lbl);
      const dummy: Dummy = { name: def.name, kind: def.kind, c: new THREE.Vector2(...def.c), r: def.r, theta: 0, group, root, mixer, colliders, hp: 100, helmet: true, downT: -1, label: div };
      for (const b of this.h.ragdoll?.bodies ?? []) {
        const bone = root.getObjectByName(b.bone);
        if (!bone) continue;
        const geo = b.shape === 'box'
          ? new THREE.BoxGeometry(...(b.halfExtents ?? [0.05, 0.05, 0.05]).map((v) => v * 2) as [number, number, number])
          : new THREE.CapsuleGeometry(b.radius ?? 0.05, (b.halfHeight ?? 0) * 2, 4, 10);
        this.owned.push(geo);
        const mesh = new THREE.Mesh(geo, this.hitboxMat);
        mesh.position.fromArray(b.center);
        mesh.visible = false;
        mesh.renderOrder = 9;
        mesh.userData = { dummy, region: regions.find(([, bones]) => bones.includes(b.bone))?.[0] ?? 'torso' };
        bone.add(mesh);
        colliders.push(mesh);
      }
      if (!colliders.length) this.note('no ragdoll profile: the dummies have no hitboxes');
      const clip = this.h.clips.find((c) => c.name === def.kind) ?? this.h.clips.find((c) => c.name === 'idle');
      if (clip) dummy.loco = mixer.clipAction(clip).play();
      this.setGear(dummy, true);
      this.extras.add(group);
      this.dummies.push(dummy);
    }
  }

  private label(text: string, at: THREE.Vector3, cls = '') {
    const div = document.createElement('div');
    div.className = `label3d ${cls}`;
    div.textContent = text;
    const l = new CSS2DObject(div);
    l.position.copy(at);
    this.extras.add(l);
  }

  /** Removable gear (contract §3): hide the worn copy and show the hair variant that goes with it. */
  private setGear(d: Dummy, worn: boolean) {
    d.helmet = worn;
    const r = this.h.manifest.removable?.find((x) => x.node === 'helmet');
    if (!r) return;
    const node = d.root.getObjectByName(r.node);
    if (node) node.visible = worn;
    const on = d.root.getObjectByName((worn ? r.hairWhenWorn : r.hairWhenRemoved) ?? '');
    const off = d.root.getObjectByName((worn ? r.hairWhenRemoved : r.hairWhenWorn) ?? '');
    if (on) on.visible = true;
    if (off) off.visible = false;
  }

  private damage(d: Dummy, region: string, amount: number, source: string) {
    if (d.downT >= 0) return;
    let dmg = Math.round(amount);
    if (region === 'head' && d.helmet && source !== 'blast') { this.setGear(d, false); dmg = 0; this.note(`${d.name}: helmet shot off (removable node hidden, hair swapped)`); }
    let clipName = `hit_${region}`;
    if (!this.h.additive.has(clipName)) {
      const fallback = 'hit_torso';
      if (!this.noted.has(clipName)) { this.noted.add(clipName); this.note(`no ${clipName} clip: played ${fallback}`); }
      clipName = fallback;
    }
    const add = this.h.additive.get(clipName);
    if (add) { const a = d.mixer.clipAction(add); a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = false; a.reset().play(); }
    d.hp = Math.max(0, d.hp - dmg);
    this.dom.cross.classList.remove('hit');
    void this.dom.cross.offsetWidth;
    this.dom.cross.classList.add('hit');
    if (dmg) this.note(`${d.name}: ${region} −${dmg} (${source}, ${clipName})`);
    if (d.hp <= 0) {
      d.downT = 0;
      const clip = this.h.clips.find((c) => c.name === 'downed');
      if (clip) {
        const a = d.mixer.clipAction(clip);
        a.reset().setLoop(THREE.LoopOnce, 1);
        a.clampWhenFinished = true;
        a.play();
        if (d.loco) d.loco.crossFadeTo(a, 0.15, false);
        d.downed = a;
      }
      this.note(`${d.name}: down (downed clip, held). Back in 4 s`);
    }
  }

  private updateDummies(dt: number) {
    for (const d of this.dummies) {
      if (d.downT >= 0) {
        d.downT += dt;
        if (d.downT > 4) {
          d.downT = -1;
          d.hp = 100;
          this.setGear(d, true);
          if (d.loco && d.downed) { d.loco.reset().play(); d.downed.crossFadeTo(d.loco, 0.6, false); }
        }
      } else if (d.r > 0) {
        const v = this.ref(d.kind, d.kind === 'run' ? 3.5 : 1.4);
        d.theta += (v / d.r) * dt;
        d.group.position.set(d.c.x + d.r * Math.cos(d.theta), 0, d.c.y + d.r * Math.sin(d.theta));
        d.group.rotation.y = Math.atan2(-Math.sin(d.theta), Math.cos(d.theta));
      }
      d.mixer.update(dt);
      d.label.textContent = `${d.name} · ${d.downT >= 0 ? 'down' : `${d.hp} hp`}${d.helmet ? '' : ' · no helmet'}`;
    }
  }

  // ---------------------------------------------------------------- camera and light
  private updateCamera(dt: number) {
    const cam = this.h.camera, g = this.h.group.position;
    const aiming = this.aiming;
    // The pivot follows the entity at a fixed eye height, so the camera does not sway with the gait.
    // During a traversal clip the entity stands still while the body moves, so it follows the pelvis then.
    let goal: THREE.Vector3;
    if (this.mode === 'traverse') {
      const pel = this.h.activeRoot()?.getObjectByName('pelvis')?.getWorldPosition(new THREE.Vector3()) ?? g.clone().setY(g.y + 1);
      goal = pel.setY(pel.y + CAM.eye - 1);
    } else {
      goal = new THREE.Vector3(g.x, g.y + (this.mode === 'downed' ? CAM.eyeDown : this.crouched ? CAM.eyeCrouch : CAM.eye), g.z);
    }
    this.pivot.x += (goal.x - this.pivot.x) * damp(14, dt);
    this.pivot.z += (goal.z - this.pivot.z) * damp(14, dt);
    this.pivot.y += (goal.y - this.pivot.y) * damp(9, dt);
    this.curDist += ((aiming ? CAM.aimDist : this.camDist) - this.curDist) * damp(11, dt);
    this.curSide += ((aiming ? CAM.aimSide : CAM.side) * this.side - this.curSide) * damp(11, dt);
    const fov = aiming ? CAM.aimFov : CAM.fov;
    if (Math.abs(cam.fov - fov) > 0.05) { cam.fov += (fov - cam.fov) * damp(11, dt); cam.updateProjectionMatrix(); }
    this.kick *= Math.exp(-dt * 9);
    this.shake *= Math.exp(-dt * 5);
    const p = this.pitch + this.kick + (Math.random() - 0.5) * this.shake * 0.05;
    const y = this.yaw + (Math.random() - 0.5) * this.shake * 0.05;
    const d = new THREE.Vector3(Math.sin(y) * Math.cos(p), Math.sin(p), Math.cos(y) * Math.cos(p));
    const right = new THREE.Vector3(-Math.cos(y), 0, Math.sin(y));
    const shoulder = this.pivot.clone().addScaledVector(right, this.curSide);
    const want = shoulder.clone().addScaledVector(d, -this.curDist);
    // pull in when a fixture is between the character and the camera
    const toCam = want.clone().sub(this.pivot);
    const len = toCam.length();
    this.ray.set(this.pivot, toCam.normalize());
    this.ray.far = len;
    const hit = this.ray.intersectObjects(this.blockers, false)[0];
    const pos = hit ? this.pivot.clone().addScaledVector(toCam, Math.max(0.2, hit.distance - 0.15)) : want;
    pos.y = Math.max(pos.y, this.surface(pos.x, pos.z, pos.y) + 0.15);
    cam.position.copy(pos);
    cam.lookAt(pos.clone().add(d));
  }

  private updateSun() {
    const s = this.h.sun, p = this.h.group.position;
    s.target.position.set(p.x, 0, p.z);
    s.target.updateMatrixWorld();
    s.position.copy(this.saved.sun).add(s.target.position);
  }

  // ---------------------------------------------------------------- HUD
  private note(msg: string) {
    this.log.push(msg);
    if (this.log.length > 4) this.log.shift();
    return msg;
  }

  private buildDom() {
    const root = document.createElement('div');
    root.className = 'pt';
    root.innerHTML = `
      <pre class="pt-hud"></pre>
      <div class="pt-cross"></div>
      <div class="pt-help">WASD move · Shift sprint · Alt walk · Space jump, or hold it at a standard obstacle to vault · C crouch<br>
        1 rifle · 2 pistol · 3 launcher (the same key again holsters) · G grenade · R reload · LMB fire · RMB aim<br>
        K go down · E get up · H this help · Tab or Esc pause · workbench only: Q shoulder · wheel zoom · J hit me · B hitboxes · M sound</div>
      <div class="pt-pause"><div>
        <h2>Playtest</h2>
        <p>Play the loaded character in the traversal course with its loadout, and test it on the dummies at the target range.
        Everything comes from the shipped package: clips, sockets, markers, pairings and the draft ragdoll profile.</p>
        <p class="muted">Movement, collision, damage and ammunition are simple stand-ins. The game owns the real ones.
        First person is not available yet: it needs the arms-only meshes and a camera socket in the asset contract.</p>
        <p class="muted">The controls are Game03's (docs/playtest.md). Click anywhere here to play; Tab or Esc pauses.</p>
        <p class="pt-refused" hidden>The browser refused the pointer lock. Wait a second and click again.</p>
        <div class="row"><button data-act="resume">Play</button><button data-act="leave">Leave playtest</button></div>
      </div></div>`;
    this.h.viewport.appendChild(root);
    const q = <T extends HTMLElement>(s: string) => root.querySelector(s) as T;
    const pause = q<HTMLDivElement>('.pt-pause');
    // A click anywhere on the card takes the pointer lock (the browser needs a click for it), except Leave.
    pause.onclick = (e) => { if ((e.target as HTMLElement).dataset.act !== 'leave') this.requestLock(); };
    q<HTMLButtonElement>('[data-act=leave]').onclick = () => this.h.exit();
    return { root, hud: q<HTMLPreElement>('.pt-hud'), cross: q<HTMLDivElement>('.pt-cross'), help: q<HTMLDivElement>('.pt-help'), pause, pauseMsg: q<HTMLParagraphElement>('.pt-refused') };
  }

  private crouchHint() {
    if (this.crouchWant === this.crouched || this.mode !== 'ground') return '';
    const p = this.h.group.position;
    if (this.baseShot?.lock) return ' · after the transition';
    return this.crouched && this.blocked(p.x, p.z, p.y, MOVE.tall) ? ' · waiting for headroom' : '';
  }

  private hud(dt: number) {
    const info = this.h.renderer.info.render, speed = this.vel.length();
    const fps = dt > 0 ? 1 / dt : 0;
    const e = this.equipped;
    const body = this.mode === 'traverse' ? `${this.base.name} (traversal)`
      : this.mode === 'downed' ? `${this.base.name.replace('playtest_', '')} (downed)`
      : `${this.base.name}${this.base.part === 'lower' ? ' (legs)' : ''}${this.stair ? ' · position-driven' : this.base.scale !== 1 ? ` ×${this.base.scale.toFixed(2)}` : ''}`;
    this.dom.hud.textContent = [
      `PLAYTEST  ${this.h.manifest.id}@${this.h.manifest.version}`,
      `${fps.toFixed(0)} fps · playtest ${this.frameMs.toFixed(1)} ms · ${info.calls} draws · ${(info.triangles / 1000).toFixed(0)}k tris`,
      `body    ${body} · ${speed.toFixed(2)} m/s${this.crouched ? ' · crouched' : ''}${this.crouchHint()}`,
      `upper   ${this.upper.active ? this.upper.name : '—'}${this.aiming ? ' · aiming' : this.aimFacing ? ' · aim offset' : ''}`,
      `in hand ${e ? `${SLOT_NAME[e]} ${this.ammo[e]}/${this.cap(e)}${e === 'heavy' && this.heavyReload > 0 ? ' (reloading)' : ''}` : this.grenade ? 'grenade' : '—'}`,
      `markers ${this.markerLog.join(' · ') || '—'}`,
      ...this.log.map((l) => `· ${l}`),
    ].join('\n');
  }
}
