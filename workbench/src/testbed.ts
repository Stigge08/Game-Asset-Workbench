/**
 * Traversal testbed: fixed fixtures with documented dimensions and scripted scenarios that run the
 * shipped clips through them (ASSET_PIPELINE_IMPLEMENTATION.md step 4, docs/traversal-testbed.md).
 *
 * Frame: three.js, metres, +Y up; the character faces +Z at heading 0. The course runs along +Z in
 * four lanes. Everything here is presentation: the game owns collision, movement and eligibility.
 */
import * as THREE from 'three';
import { CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import type { ClipInfo } from './packages';

// ---------------------------------------------------------------- fixtures
export interface Fixture {
  name: string;
  kind: 'box' | 'ramp' | 'ladder' | 'rope' | 'bar';
  /** Lane centre x, near edge z, width (x), depth (z), height (top) and bottom; ramps rise h0 → h. */
  x: number; z: number; w: number; d: number; h: number; y0?: number; h0?: number;
  walkable?: boolean;
  dims: Record<string, number | string>;
}

const LANE = { drops: -7.5, slopes: -4.5, steps: -1.5, vaults: 1.5, climb: 4.5, open: 7.5 };
const deg = THREE.MathUtils.degToRad;
const rise = (len: number, a: number) => +(len * Math.tan(deg(a))).toFixed(3);

/** Stair standard (asset contract section 8): rise 0.175 m, going 0.28 m. */
export const STAIR = { rise: 0.175, going: 0.28 };
/** Gait phase at which the testbed enters and leaves a stair loop: right foot planted, left foot
 * high in its swing (stance is 0.62 of the cycle), so the walk and the stair clip agree. */
const STAIR_PHASE = 0.8;

/** Steps down from `top`: n risers, the last one onto the floor at z + (n - 1) * run. */
function stairsDown(x: number, z: number, top: number, n: number, r: number, run: number, w: number, name: string): Fixture[] {
  return Array.from({ length: n - 1 }, (_, i): Fixture => ({
    name: `${name}_${i + 1}`, kind: 'box' as const, x, z: z + i * run, w, d: run, h: +(top - r * (i + 1)).toFixed(3), walkable: true,
    dims: (i === 0 ? { rise: r, going: run, steps: n } : {}) as Fixture['dims'],
  }));
}

function stairs(x: number, z: number, base: number, n: number, r: number, run: number, w: number, name: string): Fixture[] {
  return Array.from({ length: n }, (_, i): Fixture => ({
    name: `${name}_${i + 1}`, kind: 'box' as const, x, z: z + i * run, w, d: run * (n - i), h: base + r * (i + 1), walkable: true,
    dims: (i === 0 ? { rise: r, run, steps: n } : {}) as Fixture['dims'],
  }));
}

const up10 = rise(3, 10), down15 = rise(1 / Math.tan(deg(15)) * up10, 15);
const BUMPS: Fixture[] = Array.from({ length: 12 }, (_, i): Fixture => ({
  name: `uneven_${i + 1}`, kind: 'box' as const, x: LANE.slopes - 0.6 + (i % 3) * 0.6, z: 10 + Math.floor(i / 3) * 0.75,
  w: 0.5, d: 0.6, h: [0.03, 0.05, 0.02, 0.06, 0.04, 0.03, 0.05, 0.02, 0.04, 0.06, 0.03, 0.05][i], walkable: true,
  dims: (i === 0 ? { heights: '0.02–0.06 m', cells: '0.5 × 0.6 m' } : {}) as Fixture['dims'],
}));

export const FIXTURES: Fixture[] = [
  // Lane A: slopes and uneven ground
  { name: 'slope_up_10deg', kind: 'ramp', x: LANE.slopes, z: 2, w: 1.8, d: 3, h0: 0, h: up10, walkable: true, dims: { angle: '10°', length: 3, rise: up10 } },
  { name: 'slope_top', kind: 'box', x: LANE.slopes, z: 5, w: 1.8, d: 2, h: up10, walkable: true, dims: { height: up10 } },
  { name: 'slope_down_15deg', kind: 'ramp', x: LANE.slopes, z: 7, w: 1.8, d: +(up10 / Math.tan(deg(15))).toFixed(3), h0: up10, h: 0, walkable: true,
    dims: { angle: '15°', drop: down15 } },
  ...BUMPS,
  // Lane B: a standard flight up (6 risers to 1.05 m), a landing, a standard flight down (contract section 8)
  ...stairs(LANE.steps, 2.0, 0, 6, STAIR.rise, STAIR.going, 1.6, 'stair_up'),
  { name: 'stair_landing', kind: 'box', x: LANE.steps, z: 2.0 + 6 * STAIR.going, w: 1.6, d: 1.5, h: 6 * STAIR.rise, walkable: true, dims: { height: 1.05, length: 1.5 } },
  ...stairsDown(LANE.steps, 2.0 + 6 * STAIR.going + 1.5, 6 * STAIR.rise, 6, STAIR.rise, STAIR.going, 1.6, 'stair_down'),
  // Lane E: shallow steps, a steeper non-standard stair (for foot IK in the game), small drops
  ...stairs(LANE.drops, 2.0, 0, 3, 0.10, 0.40, 1.6, 'shallow_step'),
  { name: 'step_landing', kind: 'box', x: LANE.drops, z: 3.2, w: 1.6, d: 0.8, h: 0.30, walkable: true, dims: { height: 0.3 } },
  ...stairs(LANE.drops, 4.0, 0.30, 5, 0.18, 0.28, 1.6, 'stair_steep'),
  { name: 'stair_top', kind: 'box', x: LANE.drops, z: 5.4, w: 1.6, d: 1.6, h: 1.20, walkable: true, dims: { height: 1.2 } },
  { name: 'drop_0.25', kind: 'box', x: LANE.drops, z: 7.0, w: 1.6, d: 1.0, h: 0.95, walkable: true, dims: { drop: 0.25 } },
  { name: 'drop_0.45', kind: 'box', x: LANE.drops, z: 8.0, w: 1.6, d: 1.0, h: 0.50, walkable: true, dims: { drop: 0.45, next: '0.50 to the ground' } },
  // Lane C: vaults and mantle (vault_low and vault_medium match VAULT_LOW and VAULT_MED in 08d_motion.py)
  { name: 'vault_low', kind: 'box', x: LANE.vaults, z: 2.0, w: 2.0, d: 0.25, h: 0.50, dims: { height: 0.5, depth: 0.25, clip: 'vault_low' } },
  { name: 'vault_medium', kind: 'box', x: LANE.vaults, z: 5.0, w: 2.0, d: 0.30, h: 1.00, dims: { height: 1.0, depth: 0.3, clip: 'vault_medium' } },
  { name: 'vault_high', kind: 'box', x: LANE.vaults, z: 8.0, w: 2.0, d: 0.30, h: 1.30, dims: { height: 1.3, depth: 0.3, clip: 'none yet' } },
  { name: 'mantle_ledge', kind: 'box', x: LANE.vaults, z: 11.0, w: 2.0, d: 0.60, h: 1.50, dims: { 'ledge height': 1.5, 'ledge depth': 0.6, clip: 'none yet' } },
  // Lane D: ladder, rope, narrow ledge, clearance bars
  { name: 'ladder', kind: 'ladder', x: LANE.climb, z: 3.0, w: 0.45, d: 0.06, h: 4.0, dims: { 'rung spacing': 0.30, width: 0.45, height: 4.0, clip: 'none yet' } },
  { name: 'rope', kind: 'rope', x: LANE.climb, z: 6.0, w: 0.035, d: 0.035, h: 5.5, y0: 0.5, dims: { diameter: 0.035, length: 5.0, 'hand spacing': 0.30, clip: 'none yet' } },
  { name: 'narrow_ledge', kind: 'box', x: LANE.climb, z: 8.0, w: 0.20, d: 4.0, h: 0.30, walkable: true, dims: { width: 0.2, height: 0.3, length: 4.0 } },
  { name: 'clearance_1.60', kind: 'bar', x: LANE.climb, z: 13.0, w: 2.0, d: 0.08, h: 1.60, dims: { clearance: 1.6 } },
  { name: 'clearance_1.35', kind: 'bar', x: LANE.climb, z: 14.5, w: 2.0, d: 0.08, h: 1.35, dims: { clearance: 1.35, clip: 'crouch_walk' } },
];

/**
 * Standard stair flights (contract section 8) in "up" terms: walking `dir` along Z climbs. riser0 is
 * the Z of the first riser going up. At distance s = dir × (z − riser0) past it, the pitch line
 * through the tread middles is base + rise × (s / going + 0.5), for s in (−going/2, (n − 0.5) × going).
 * Lane B's down flight is an up flight walked from the far end.
 */
export interface Flight { name: string; x: number; w: number; dir: 1 | -1; riser0: number; n: number; rise: number; going: number; base: number }
export const FLIGHTS: Flight[] = [
  { name: 'stair_up', x: LANE.steps, w: 1.6, dir: 1, riser0: 2.0, n: 6, rise: STAIR.rise, going: STAIR.going, base: 0 },
  { name: 'stair_down', x: LANE.steps, w: 1.6, dir: -1, riser0: +(2.0 + 6 * STAIR.going + 1.5 + 5 * STAIR.going).toFixed(3), n: 6,
    rise: STAIR.rise, going: STAIR.going, base: 0 },
];

/** Height of the walkable surface under (x, z): the highest walkable fixture there, else 0. */
export function groundHeight(x: number, z: number): number {
  let y = 0;
  for (const f of FIXTURES) {
    if (!f.walkable || Math.abs(x - f.x) > f.w / 2 || z < f.z || z > f.z + f.d) continue;
    const top = f.kind === 'ramp' ? (f.h0 ?? 0) + ((f.h - (f.h0 ?? 0)) * (z - f.z)) / f.d : f.h;
    y = Math.max(y, top);
  }
  return y;
}

export function buildFixtures(): THREE.Group {
  const g = new THREE.Group();
  g.name = 'testbed';
  const mat = new THREE.MeshStandardMaterial({ color: 0x9a948a, roughness: 0.9 });
  const metal = new THREE.MeshStandardMaterial({ color: 0x6d7076, roughness: 0.5, metalness: 0.6 });
  const rope = new THREE.MeshStandardMaterial({ color: 0x8a7350, roughness: 1 });
  const add = (m: THREE.Mesh) => { m.castShadow = m.receiveShadow = true; g.add(m); return m; };
  for (const f of FIXTURES) {
    const y0 = f.y0 ?? 0;
    if (f.kind === 'box') {
      add(new THREE.Mesh(new THREE.BoxGeometry(f.w, f.h - y0, f.d), mat)).position.set(f.x, y0 + (f.h - y0) / 2, f.z + f.d / 2);
    } else if (f.kind === 'ramp') {
      const [x0, x1, z0, z1, a, b] = [f.x - f.w / 2, f.x + f.w / 2, f.z, f.z + f.d, f.h0 ?? 0, f.h];
      const v = [x0, 0, z0, x1, 0, z0, x1, 0, z1, x0, 0, z1, x0, a, z0, x1, a, z0, x1, b, z1, x0, b, z1];
      const idx = [4, 6, 5, 4, 7, 6, 0, 1, 2, 0, 2, 3, 0, 4, 5, 0, 5, 1, 3, 2, 6, 3, 6, 7, 0, 3, 7, 0, 7, 4, 1, 5, 6, 1, 6, 2];
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
      geo.setIndex(idx);
      geo.computeVertexNormals();
      add(new THREE.Mesh(geo.toNonIndexed(), mat)).geometry.computeVertexNormals();
    } else if (f.kind === 'ladder') {
      for (const s of [-1, 1]) add(new THREE.Mesh(new THREE.BoxGeometry(0.04, f.h, 0.05), metal)).position.set(f.x + (s * f.w) / 2, f.h / 2, f.z);
      for (let y = 0.3; y < f.h - 0.05; y += 0.3) {
        const r = add(new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, f.w, 8), metal));
        r.rotation.z = Math.PI / 2;
        r.position.set(f.x, y, f.z);
      }
      add(new THREE.Mesh(new THREE.BoxGeometry(1.6, f.h + 0.2, 0.2), mat)).position.set(f.x, (f.h + 0.2) / 2, f.z + 0.18);
    } else if (f.kind === 'rope') {
      add(new THREE.Mesh(new THREE.CylinderGeometry(f.w / 2, f.w / 2, f.h - y0, 8), rope)).position.set(f.x, (f.h + y0) / 2, f.z);
      add(new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.12, 0.12), metal)).position.set(f.x, f.h + 0.06, f.z);
      for (const s of [-1, 1]) add(new THREE.Mesh(new THREE.BoxGeometry(0.1, f.h + 0.12, 0.1), metal)).position.set(f.x + s * 0.6, (f.h + 0.12) / 2, f.z);
    } else if (f.kind === 'bar') {
      add(new THREE.Mesh(new THREE.BoxGeometry(f.w, 0.08, f.d), metal)).position.set(f.x, f.h + 0.04, f.z);
      for (const s of [-1, 1]) add(new THREE.Mesh(new THREE.BoxGeometry(0.06, f.h + 0.08, 0.06), metal)).position.set(f.x + (s * f.w) / 2, (f.h + 0.08) / 2, f.z);
    }
    if (Object.keys(f.dims).length) {
      const div = document.createElement('div');
      div.className = 'label3d fixture';
      div.textContent = `${f.name.replace(/_\d+$/, '')} · ${Object.entries(f.dims).map(([k, v]) => `${k} ${v}`).join(' · ')}`;
      const label = new CSS2DObject(div);
      label.position.set(f.x, Math.max(f.h, f.h0 ?? 0) + 0.25, f.z);
      g.add(label);
    }
  }
  return g;
}

// ---------------------------------------------------------------- scenarios
type Move = 'walk' | 'run' | 'crouch_walk' | 'stairs_up' | 'stairs_down';
type Step =
  | { move: Move; dist: number }
  | { approach: string; move: Move; clip: string }   // move until the origin is at the clip's entryDistance from the fixture's near face
  | { play: string }
  | { idle: number; clip?: string }
  | { ragdoll: number; into: string }                 // stand-in for the game's ragdoll: fall into a loose pose, hold, blend into the clip
  | { hits: string[]; every: number };

export interface Scenario { id: string; name: string; start: [number, number]; heading?: number; steps: Step[]; fixtures: string[] }

const HITS = ['hit_head', 'hit_torso', 'hit_arm_l', 'hit_arm_r'];
export const SCENARIOS: Scenario[] = [
  { id: 'hits_moving', name: 'Walk → run with hit reactions → idle hits', start: [LANE.open, 0], fixtures: [],
    steps: [{ hits: HITS, every: 0.8 }, { move: 'walk', dist: 4 }, { move: 'run', dist: 10 }, { idle: 3 }, { hits: [], every: 0 }, { idle: 0.6 }] },
  { id: 'slopes', name: 'Slopes 10° up / 15° down and uneven ground', start: [LANE.slopes, 0], fixtures: ['slope_up_10deg', 'slope_down_15deg', 'uneven'],
    steps: [{ move: 'walk', dist: 13.5 }, { idle: 1 }] },
  { id: 'stairs', name: 'Standard stairs: up 6, landing, down 6', start: [LANE.steps, -0.6], fixtures: ['stair_up', 'stair_landing', 'stair_down'],
    steps: [{ approach: 'stair_up_1', move: 'walk', clip: 'stairs_up' }, { move: 'stairs_up', dist: 6 * STAIR.going }, { move: 'walk', dist: 0.3 },
      { approach: 'stair_down_1', move: 'walk', clip: 'stairs_down' }, { move: 'stairs_down', dist: 6 * STAIR.going }, { move: 'walk', dist: 1.2 }, { idle: 1 }] },
  { id: 'stairs_drops', name: 'Shallow steps, steep stair (walk, no foot IK), drops 0.25 / 0.45 / 0.50', start: [LANE.drops, 0.5],
    fixtures: ['shallow_step', 'stair_steep', 'drop_0.25', 'drop_0.45'], steps: [{ move: 'walk', dist: 10.5 }, { idle: 1 }] },
  { id: 'vault_low', name: 'Walk → vault_low (step-on, two strides) → walk (no slow-down)', start: [LANE.vaults, -1.5], fixtures: ['vault_low'],
    steps: [{ approach: 'vault_low', move: 'walk', clip: 'vault_low' }, { play: 'vault_low' }, { move: 'walk', dist: 0.8 }, { idle: 1 }] },
  { id: 'vault_low_run', name: 'Run → vault_low_run → run', start: [LANE.vaults, -4.0], fixtures: ['vault_low'],
    steps: [{ approach: 'vault_low', move: 'run', clip: 'vault_low_run' }, { play: 'vault_low_run' }, { move: 'run', dist: 0.5 }, { idle: 1 }] },
  { id: 'vault_medium', name: 'Run → vault_medium (left hand plant, carbine in hand) → run', start: [LANE.vaults, 2.6], fixtures: ['vault_medium'],
    steps: [{ approach: 'vault_medium', move: 'run', clip: 'vault_medium' }, { play: 'vault_medium' }, { move: 'run', dist: 0.9 }, { idle: 1 }] },
  { id: 'crouch', name: 'Walk → crouch → crouch-walk under the 1.35 m bar → stand', start: [LANE.climb, 12.3], fixtures: ['clearance_1.60', 'clearance_1.35'],
    steps: [{ move: 'walk', dist: 0.3 }, { play: 'stand_to_crouch' }, { idle: 1.0, clip: 'crouch_idle' }, { move: 'crouch_walk', dist: 2.8 },
      { idle: 1.0, clip: 'crouch_idle' }, { play: 'crouch_to_stand' }, { idle: 1 }] },
  { id: 'turns', name: 'Turns in place between walks', start: [LANE.open, 0], fixtures: [],
    steps: [{ idle: 0.5 }, { play: 'turn_l_90' }, { move: 'walk', dist: 2 }, { play: 'turn_r_90' }, { play: 'turn_r_90' }, { move: 'walk', dist: 2 }, { play: 'turn_l_90' }, { idle: 1 }] },
  { id: 'jump', name: 'Run → jump → fall → land', start: [LANE.open, 0], fixtures: [],
    steps: [{ move: 'run', dist: 5 }, { play: 'jump' }, { move: 'walk', dist: 1 }, { idle: 1 }] },
  { id: 'downed', name: 'Run → killed (ragdoll stand-in, 3 s) → downed_recover → downed_wave', start: [LANE.open, 0], fixtures: [],
    steps: [{ move: 'run', dist: 5 }, { ragdoll: 3, into: 'downed_recover' }, { play: 'downed_recover' }, { idle: 4, clip: 'downed_wave' }] },
  { id: 'downed_fall', name: 'Run → downed fall (no ragdoll; held)', start: [LANE.open, 0], fixtures: [],
    steps: [{ move: 'run', dist: 6 }, { play: 'downed' }] },
];

/** What the runner needs from the viewer. */
export interface Stage {
  group: THREE.Group;
  /** Crossfade to a clip (fade 0: cut), starting at `at` seconds; returns its duration in seconds, or 0 if missing. */
  play(name: string, fade: number, once: boolean, at?: number): number;
  hit(name: string): void;
  info(name: string): ClipInfo | undefined;
  /** Duration of a clip in seconds, or 0 if missing. */
  duration(name: string): number;
  /** World positions of the ball joints of both feet in the visible LOD. */
  feet(): THREE.Vector3[];
  /** Apply the current clips to the skeleton now (so a pose can be measured before the first frame). */
  settle(): void;
  /** A held stand-in for a settled ragdoll: the first pose of `clip` with the limbs thrown loose
   * (seeded); returns the name of the one-frame clip it adds, or '' if `clip` is missing. */
  ragdollPose(clip: string, seed: number): string;
  version: string;
}

export interface Report {
  scenario: string; package: string; clips: string[]; distance_m: number; duration_s: number;
  footClearance_cm: { min: number; max: number; frames: number }; notes: string[];
}

const G = 9.81;

/** Runs one scenario frame by frame: locomotion at the reference speeds with ground following, drops
 * as fall → land, one-shot clips with their turnDeg / travel applied at the end, timed hits. */
export class Runner {
  private i = -1;
  private t = 0;            // time in the current step
  private wait = 0;         // one-shot clip duration
  private left = 0;         // distance left in a move step
  private hold: { y: number; z: number } | null = null;   // root height held after a flight until the root passes z
  /** Root height blended over a crossfade where the root jumps (on and off a flight), so both clips keep the planted foot in place. */
  private yBlend: { from: number; t: number; dur: number } | null = null;
  private gaitAt = 0;       // start time of the gait after a flight (same gait phase as the stair clip had)
  private enterAt = 0;      // start time of the next stair loop (its foot_r_down marker after an approach)
  /** Stair move in progress: pitch-line start (s from the first riser or nosing), base height, direction,
   * distance done, clip start time, speed, duration and the current pitch-line height. */
  private stair: { s0: number; base: number; sg: number; d: number; at: number; v: number; dur: number; y: number } | null = null;
  private heading = 0;
  private vy = 0;
  private air: 'none' | 'fall' | 'land' = 'none';
  private hitList: string[] = [];
  private hitEvery = 0;
  private hitT = 0;
  private hitN = 0;
  private restBall = 0;
  private clear = { min: Infinity, max: -Infinity, frames: 0 };
  private used = new Set<string>();
  private dist = 0;
  private elapsed = 0;
  private notes: string[] = [];
  private jumpPhase = 0;
  private fallen = false;
  done = false;

  constructor(private sc: Scenario, private st: Stage) {
    st.group.position.set(sc.start[0], groundHeight(sc.start[0], sc.start[1]), sc.start[1]);
    this.heading = sc.heading ?? 0;
    st.group.rotation.y = this.heading;
    this.cut('idle', true, 0);
    st.settle();
    const balls = st.feet();
    this.restBall = balls.length ? Math.min(...balls.map((b) => b.y)) - st.group.position.y : 0;
    this.next();
  }

  private fwd() { return new THREE.Vector3(Math.sin(this.heading), 0, Math.cos(this.heading)); }
  private cut(name: string, loop: boolean, fade = 0.2, at = 0) { this.used.add(name); return this.st.play(name, fade, !loop, at); }
  private speed(move: string) { return this.st.info(move)?.referenceSpeed ?? ({ run: 3.5, crouch_walk: 0.9 } as Record<string, number>)[move] ?? 1.4; }

  private next() {
    this.i++;
    this.t = 0;
    const s = this.sc.steps[this.i];
    if (!s) { this.finish(); return; }
    if (this.stair && !('move' in s && this.st.info(s.move)?.stairs)) {
      // Off a flight (at STAIR_PHASE after the right foot lands on the top landing or the floor, the
      // left foot high in its swing): the root goes from the pitch line to the surface under the planted
      // foot, blended over the crossfade, and stays at that height until the root passes that foot.
      // The gait resumes at the stair clip's phase (both clips have foot_l_down at 0, foot_r_down at half).
      const g = this.st.group, sd = this.stair;
      const planted = this.st.feet().reduce((a, b) => (b.y - groundHeight(b.x, b.z) < a.y - groundHeight(a.x, a.z) ? b : a));
      this.hold = { y: groundHeight(planted.x, planted.z), z: planted.z };
      this.yBlend = { from: g.position.y, t: 0, dur: 0.2 };
      const ts = sd.at + sd.d / sd.v;
      this.gaitAt = (ts % sd.dur) / sd.dur;   // phase; scaled by the gait's duration below
      this.stair = null;
    }
    if ('approach' in s) {
      // Walk or run until the origin is at the clip's entry distance from the fixture (the course runs along +Z).
      const f = FIXTURES.find((x) => x.name === s.approach);
      const info = this.st.info(s.clip);
      if (!info) this.notes.push(`clip '${s.clip}' missing`);
      let entry = info?.traversal?.entryDistance ?? info?.stairs?.entryDistance ?? 0;
      // A traversal clip starts on its gait's foot_l_down pose (phase 0). A stair loop is entered at
      // phase STAIR_PHASE of the cycle before its time 0: the right foot stands on the floor (or
      // landing) before the flight and the left foot is high in its swing towards the first tread,
      // so the entity starts that much further back.
      let phase = 0;
      this.enterAt = 0;
      this.gaitAt = 0;
      if (info?.stairs) {
        const v = info.referenceSpeed ?? 0, cyc = v > 0 ? (info.stairs.stepsPerCycle ?? 2) * info.stairs.going / v : 0;
        this.enterAt = STAIR_PHASE * cyc;
        entry += v * (cyc - this.enterAt);
        phase = STAIR_PHASE;
      }
      this.left = f ? Math.max(0, f.z - entry - this.st.group.position.z) : 0;
      // Phase-sync the gait so it reaches that phase as the origin reaches the entry point.
      const dur = this.st.duration(s.move);
      this.cut(s.move, true, 0.2, dur > 0 ? (((phase * dur - this.left / this.speed(s.move)) % dur) + dur) % dur : 0);
    } else if ('move' in s) {
      this.left = s.dist;
      const info = this.st.info(s.move);
      if (info?.stairs) {
        // The entity rides the contract's pitch line through the tread middles, extended past
        // both ends of the flight: height = base + sg * rise * (s / going + 0.5).
        const at = this.enterAt, v = info.referenceSpeed ?? 0;
        const g = this.st.group;
        const dur = this.cut(s.move, true, 0.2, at);
        this.stair = { s0: -((info.stairs.entryDistance ?? 0) + v * (at > 0 ? dur - at : 0)), base: g.position.y,
                       sg: s.move === 'stairs_down' ? -1 : 1, d: 0, at, v, dur, y: g.position.y };
        this.yBlend = { from: g.position.y, t: 0, dur: 0.2 };
        this.enterAt = 0;
      } else {
        this.cut(s.move, true, 0.2, this.gaitAt * this.st.duration(s.move));
      }
      this.gaitAt = 0;
    }
    else if ('idle' in s) this.cut(s.clip ?? 'idle', true);
    else if ('ragdoll' in s) {
      const name = this.st.ragdollPose(s.into, 7);
      if (!name) { this.notes.push(`clip '${s.into}' missing: no ragdoll stand-in`); this.next(); return; }
      this.cut(name, true, 0.35);
      this.notes.push(`killed: ragdoll stand-in for ${s.ragdoll} s, then ${s.into}`);
    }
    else if ('hits' in s) { this.hitList = s.hits; this.hitEvery = s.every; this.hitT = 0; this.next(); }
    else if ('play' in s) {
      if (s.play === 'jump') { this.jumpPhase = 0; this.fallen = false; this.wait = this.cut('jump_start', false); }
      else this.wait = this.cut(s.play, false, this.st.info(s.play)?.blendIn ?? 0.2);
      if (!this.wait) { this.notes.push(`clip '${s.play}' missing`); this.next(); }
    }
  }

  private finish() {
    this.done = true;
  }

  update(dt: number) {
    if (this.done) return;
    this.t += dt;
    this.elapsed += dt;
    const s = this.sc.steps[this.i];
    const g = this.st.group;
    // timed additive hits on top of whatever plays
    if (this.hitList.length) {
      this.hitT += dt;
      if (this.hitT >= this.hitEvery) {
        this.hitT = 0;
        const h = this.hitList[this.hitN++ % this.hitList.length];
        this.used.add(h);
        this.st.hit(h);
      }
    }
    if ('move' in s) {
      const speed = this.speed(s.move);
      const step = Math.min(this.left, speed * dt);
      const p = g.position.clone().addScaledVector(this.fwd(), step);
      const onStairs = s.move.startsWith('stairs_');
      let ground = groundHeight(p.x, p.z);
      if (this.hold) { if (p.z < this.hold.z) ground = this.hold.y; else this.hold = null; }
      if (onStairs && this.stair) {
        this.stair.d += step;
        const sd = this.stair;
        ground = sd.base + sd.sg * STAIR.rise * ((sd.s0 + sd.d) / STAIR.going + 0.5);
      }
      let blended: number | null = null;
      if (this.yBlend) {
        const b = this.yBlend;
        b.t += dt;
        const e = Math.min(1, b.t / b.dur);   // linear, like the crossfade weights
        blended = b.from + (ground - b.from) * e;
        if (e >= 1) this.yBlend = null;
      }
      if (this.air === 'none' && !onStairs && blended === null && ground < g.position.y - 0.15) {        // walked off an edge
        this.air = 'fall';
        this.vy = 0;
        this.cut('fall', true, 0.12);
        this.notes.push(`drop ${(g.position.y - ground).toFixed(2)} m at z ${p.z.toFixed(2)}`);
      }
      if (this.air === 'fall') {
        this.vy -= G * dt;
        p.y = g.position.y + this.vy * dt;
        if (p.y <= ground) { p.y = ground; this.air = 'land'; this.wait = this.cut('land', false, 0.05); this.t = 0; }
      } else if (this.air === 'land') {
        p.copy(g.position);                                            // land is in place
        if (this.t >= this.wait * 0.6) { this.air = 'none'; this.cut(s.move, true, 0.25); }
      } else {
        // root follows steps and slopes (smoothed); on a stair clip it rides the pitch line exactly
        p.y = blended ?? (onStairs ? ground : p.y + (ground - p.y) * Math.min(1, dt * 12));
        this.measure();
      }
      if (this.air !== 'land') { this.dist += p.distanceTo(g.position); this.left -= step; }
      g.position.copy(p);
      if (this.left <= 1e-4 && this.air === 'none') this.next();
    } else if ('idle' in s) {
      if (this.t >= s.idle) this.next();
    } else if ('ragdoll' in s) {
      if (this.t >= s.ragdoll) this.next();
    } else if ('play' in s) {
      if (s.play === 'jump') { this.updateJump(dt); return; }
      if (this.t >= this.wait) {
        const info = this.st.info(s.play);
        if (info?.turnDeg) { this.heading += deg(info.turnDeg); g.rotation.y = this.heading; }
        const tr = info?.travel;
        if (tr) {
          const start = g.position.clone();
          g.position.addScaledVector(this.fwd(), tr.forward);
          this.dist += tr.forward;
          const trav = info?.traversal;
          if (trav) {
            const f = FIXTURES.find((x) => x.name === trav.fixture);
            if (f) {
              const entry = f.z - start.z, exit = g.position.z - (f.z + f.d);
              this.notes.push(`${s.play}: entry ${entry.toFixed(2)} m (clip ${trav.entryDistance}), exit ${exit.toFixed(2)} m (clip ${trav.exitDistance}), obstacle ${f.h} × ${f.d} m (clip ${trav.obstacleHeight} × ${trav.obstacleDepth})`);
            }
          }
        }
        const after = this.sc.steps[this.i + 1];
        // turned / travelled end pose = next clip's start in the new frame: cut, no crossfade
        if (info?.turnDeg || tr) this.cut(after && 'move' in after ? after.move : 'idle', true, 0);
        if (info?.holdLastFrame) this.notes.push(`${s.play}: holds its last frame`);
        this.next();
      }
    }
  }

  /** jump_start until its takeoff marker, a ballistic hop with fall, then land. */
  private updateJump(dt: number) {
    const g = this.st.group;
    const takeoff = this.st.info('jump_start')?.markers?.find((m) => m.name === 'takeoff')?.time ?? 0.4;
    const speed = 3.0;
    if (this.jumpPhase === 0) {
      if (this.t >= takeoff) { this.jumpPhase = 1; this.vy = 3.2; this.t = 0; }
    } else if (this.jumpPhase === 1) {
      if (!this.fallen && this.t > this.wait - takeoff) { this.cut('fall', true, 0.15); this.fallen = true; }
      this.vy -= G * dt;
      g.position.addScaledVector(this.fwd(), speed * dt);
      g.position.y += this.vy * dt;
      this.dist += speed * dt;
      const ground = groundHeight(g.position.x, g.position.z);
      if (g.position.y <= ground && this.vy < 0) {
        g.position.y = ground;
        this.jumpPhase = 2;
        this.wait = this.cut('land', false, 0.05);
        this.t = 0;
        this.notes.push(`jump: takeoff at the '${'takeoff'}' marker (${takeoff} s), ${speed} m/s forward, 3.2 m/s up`);
      }
    } else if (this.t >= this.wait * 0.7) {
      this.next();
    }
  }

  /** Foot clearance on the ground: lowest ball joint above the surface under it, minus its rest height. */
  private measure() {
    const balls = this.st.feet();
    if (!balls.length) return;
    const c = Math.min(...balls.map((b) => b.y - groundHeight(b.x, b.z))) - this.restBall;
    this.clear.min = Math.min(this.clear.min, c);
    this.clear.max = Math.max(this.clear.max, c);
    this.clear.frames++;
  }

  report(): Report {
    const cm = (v: number) => (Number.isFinite(v) ? +(v * 100).toFixed(1) : 0);
    return {
      scenario: this.sc.id, package: this.st.version, clips: [...this.used],
      distance_m: +this.dist.toFixed(2), duration_s: +this.elapsed.toFixed(2),
      footClearance_cm: { min: cm(this.clear.min), max: cm(this.clear.max), frames: this.clear.frames },
      notes: this.notes,
    };
  }
}
