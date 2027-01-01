/**
 * Validate every runtime package under art/<category>/<name>/export/manifest.json
 * against docs/asset-contract.md.
 *
 *   npm run validate                 # all packages, budgets are warnings
 *   npm run validate -- --strict     # budget misses fail the run
 *   npm run validate -- --root <dir> # validate another tree (tests, release checkouts)
 *
 * Contract 0.9: a character names its body class's animation package (type `animations`) instead of
 * shipping clips; the cross-package checks below resolve that reference.
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Document, ImageUtils, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { ANIM_FILES } from './anims.js';

const args = process.argv.slice(2);
const strict = args.includes('--strict');
const rootArg = args.indexOf('--root');
const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const root = rootArg >= 0 ? resolve(args[rootArg + 1]) : repoRoot;

type Level = 'error' | 'warn';
const issues: { level: Level; where: string; msg: string; fix?: string }[] = [];
const report = (level: Level, where: string, msg: string, fix?: string) => issues.push({ level, where, msg, fix });

// ---- contract constants (keep in step with docs/asset-contract.md) --------------------
const BUDGET = {
  character: { lod0Tris: 40_000, lod1Tris: 12_000, materials: 3, joints: 80, lod0Tex: 2048, lod1Tex: 1024, packageBytes: 8 * 1024 * 1024 },
  weapon: { tris: 8_000, materials: 2, tex: 1024, closeTris: 16_000, closeTex: 2048, packageBytes: 6 * 1024 * 1024 },
  vehicle: { tris: [100_000, 35_000, 8_000], materials: 4, joints: 128, tex: [2048, 1024, 512], packageBytes: 8 * 1024 * 1024 },
  attack_helicopter: { tris: [80_000, 25_000, 6_000, 1_200], materials: 4, joints: 128, tex: [2048, 1024, 512, 256], packageBytes: 8 * 1024 * 1024 },
  transport_helicopter: { tris: [80_000, 25_000, 6_000, 1_200], materials: 5, joints: 128, tex: [2048, 1024, 512, 256], packageBytes: 8 * 1024 * 1024 },
  tank: { tris: [100_000, 35_000, 8_000, 1_500], materials: 1, joints: 128, tex: [2048, 1024, 512, 256], packageBytes: 8 * 1024 * 1024 },
  wreck: { tris: [45_000, 15_000, 4_000], materials: 1, joints: 128, tex: [1024, 1024, 512], packageBytes: 3 * 1024 * 1024 },
  tree: { lodTris: [7_000, 2_000, 600], materials: 3, tex: 2048, packageBytes: 6 * 1024 * 1024 },
  rock: { lodTris: { boulder: [3_000, 800, 100], cliff: [3_000, 800, 100], stone: [600, 100] } as Record<string, number[]>, hullPoints: 32, packageBytes: 1024 * 1024 },
  plant: { lodTris: { bush: [600, 150, 8], ground: [200, 60] } as Record<string, number[]>, shadowTris: 100, tex: 2048, packageBytes: 4 * 1024 * 1024 },
  ground: { tex: 2048, packageBytes: 9 * 1024 * 1024 },
  /** Per block, near and far. The kit's textures are shared by every house on the map. */
  building: { nearTris: 500, farTris: 90, burstTris: 300, materials: 2, tex: 1024, modelBytes: 1024 * 1024, packageBytes: 12 * 1024 * 1024 },
  /** Fixed gun, whole or destroyed, near to far. One material each. */
  emplacement: { tris: [9_000, 3_000, 2_200], tex: 2048, packageBytes: 10 * 1024 * 1024 },
  /** Whole ship with its insides, near to far, and the surface one walks on. */
  ship: { tris: [15_000, 5_000, 1_000], walkTris: 3_000, materials: 3, tex: 2048, packageBytes: 10 * 1024 * 1024 },
  /** Parachute: canopy with lines, and one pack with harness, near to far. One material for all of it. */
  equipment: { canopyTris: [4_000, 1_700, 400], groundTris: [1_800, 600, 150], harnessTris: [3_000, 700, 250], tex: 1024, packageBytes: 2 * 1024 * 1024 },
  /** Rappelling rope with hook and sling, near to far, for each part. One material for all of it. */
  rope: { tris: { rope: [24, 12, 6], short: [24, 12, 6], top: [1_300, 250], end: [900, 100], coil: [6_500, 1_500, 250], hook: [500, 100], sling: [600, 120], clip: [600, 150] } as Record<string, number[]>, tex: 512, packageBytes: 1024 * 1024 },
  /** Grappling hook: launcher, hook and thin rope, near to far. One material for all of it. */
  grapple: { tris: { launcher: [2_400, 350, 150], hook: [560, 100, 70], rope: [16, 10, 6], short: [16, 10, 6] } as Record<string, number[]>, tex: 512, packageBytes: 512 * 1024 },
  /** All flipbooks share one grid, so the game can stack them in one texture array. */
  effect: { columns: 8, rows: 8, framePixels: 192, packageBytes: 4 * 1024 * 1024 },
  /** All sound packages together (docs/sound-contract.md). */
  sounds: { oggBytes: 5 * 1024 * 1024, seconds: 250 },
  radio: { oggBytes: 3 * 1024 * 1024, seconds: 300 },   // the radio voices have their own (docs/sound-contract.md)
  /** Average clip-file bytes per clip (asset contract §7). */
  clipBytes: 200 * 1024,
  /** The clip file that loads in the background after the first (asset contract §5 and §7). */
  laterBytes: 2 * 1024 * 1024,
};
// Standard loadout sockets (asset contract 0.2).
const CHARACTER_SOCKETS = [
  'socket_hand_r', 'socket_hand_l', 'socket_back', 'socket_back_heavy', 'socket_holster_r',
  'socket_grenade_l', 'socket_grenade_r', 'socket_tool', 'socket_head',
  'socket_grenade_c', 'socket_smoke_l', 'socket_smoke_r', 'socket_pack_l', 'socket_pack_r', 'socket_flashlight',   // contract 0.28
];
/** Required weapon nodes by loadout slot (asset contract §3). A manifest without a slot is a medium weapon. */
const WEAPON_NODES: Record<string, string[]> = {
  heavy: ['grip', 'support_hand', 'muzzle', 'stock_butt'],
  medium: ['grip', 'support_hand', 'muzzle', 'magazine', 'stock_butt'],   // `load_port` in place of `magazine`: loaded round by round
  light: ['grip', 'muzzle', 'magazine'],
  grenade: ['grip'],
  tool: ['grip'],
  pack: ['grip', 'hand'],
  mount: ['grip', 'beam'],
};
const LOCOMOTION = /^(walk|run|sprint|jog|crouch_walk)/;
const ID_RE = /^(character|weapon|vehicle|animations|ground|tree|effect|rock|plant|sounds|building|emplacement|equipment|ship)\.[a-z0-9_]+$/;
const SEMVER_RE = /^\d+\.\d+\.\d+(-[0-9a-z.-]+)?$/i;

/** Does version satisfy range? Supports an exact version and the caret form "^x.y.z" (npm rules:
 * below 1.0.0 the minor version is the compatibility line). Returns null for other ranges. */
export function satisfies(range: string, version: string): boolean | null {
  const parse = (v: string) => v.split('-')[0].split('.').map(Number);
  if (SEMVER_RE.test(range)) return range === version;
  if (!range.startsWith('^') || !SEMVER_RE.test(range.slice(1)) || !SEMVER_RE.test(version)) return null;
  const [a, b, c] = parse(range.slice(1));
  const [x, y, z] = parse(version);
  const atLeast = x > a || (x === a && (y > b || (y === b && z >= c)));
  if (!atLeast) return false;
  if (a > 0) return x === a;
  if (b > 0) return x === 0 && y === b;
  return x === 0 && y === 0 && z === c;
}

// ---- manifest types --------------------------------------------------------------------
interface Marker { name: string; time: number }
interface Clip {
  name: string; /** Animation package: the key in `files` of the file it is in. */ file?: string; loop?: boolean; referenceSpeed?: number; markers?: Marker[];
  additive?: boolean; referenceFrame?: number; turnDeg?: number; holdLastFrame?: boolean; moveDirection?: string;
  travel?: { forward?: number; left?: number; up?: number }; traversal?: { fixture?: string; [k: string]: unknown };
  vehicle?: { class?: string; seat?: string; door?: string; doorTrack?: [number, number][] };
  nodeTracks?: Record<string, Record<string, [number, number][]>>;
  handItem?: { node: string; socket: string; from: number; to: number; position: number[]; quaternion: number[] };
  placed?: { position: number[]; quaternion: number[] };
  /** Clip that takes an item from the leg or puts it back: its place in socket_hand_l at full size (contract section 3). */
  held?: { position: number[]; quaternion: number[] };
  /** Parachute clips: the canopy's shapes over the clip. */
  canopy?: Record<string, number[][]>;
  /** The way of his root over the clip, for the game: seconds, forward, left, up (m), turn (deg). */
  rootPath?: { keys?: number[][] };
  /** Clip on a rope: the middle of the rope in each hand socket's own frame (m). */
  ropeGrip?: Record<string, number[]>;
  /** Clip on a rope: how far ahead of his root the rope comes down (m). */
  ropeAhead?: number;
  /** ... how far to his left (m), and how far the sling is led to that side (share of straight ahead). */
  ropeLeft?: number; ropePull?: number;
  /** Clip on a wall (section 15): the wall's face ahead of his root, how fast he climbs and goes to his left (m/s), the sill or the roof's edge over his root and ahead of it, the window's middle to his left (m). */
  wallAhead?: number; climbSpeed?: number; sideSpeed?: number; sillAbove?: number; windowLeft?: number; edgeAbove?: number; edgeAhead?: number;
  /** ... where the pistol points: to his left and up (deg). */
  aimDirection?: number[];
}
/** Extra triangles per LOD for flat tyres, which wait at zero size beside the round ones. */
const FLAT_TYRES = [5_000, 1_200, 1_000];
/** Vehicle record (asset contract section 10). */
interface VehicleRecord {
  body?: string;
  wheels?: { name: string; wheel: string; upright?: string; carrier?: string; steerSign?: number; arm?: string; caster?: string; armLower?: string; armUpper?: string; tyre?: string; flat?: string; flatRadius?: number; rimRadius?: number; radius: number; centre: number[] }[];
  suspension?: { type?: string; retract?: number; bump: number; droop: number; armLength?: number; armRise?: number; kinematics?: Record<string, number[]>; steering?: { rack?: string; wheel: string } };
  /** Boats, also those that drive on land. */
  boat?: { waterline: number; jets: { nozzle: string; bucket: string; outlet: string; yawDeg: number; bucketDeg: number }[]; dry?: { half: number; profile: number[][] }[] };
  links?: { bone: string; target: string }[];
  propshafts?: { bone: string }[];
  joints?: { bone: string; axis: number[]; minDeg?: number; maxDeg?: number; continuous?: boolean; kind?: string; rpm?: number }[];
  /** Parts that slide, metres along a bone-local axis. */
  slides?: { bone: string; axis: number[]; min: number; max: number; kind?: string }[];
  /** Tanks: take the place of `wheels`. */
  tracks?: { side: number; roll: string; pitch: number; links: number; sprocket: string; teeth: number; idler: string; idlerRadius: number; wheels: { wheel: string; arm: string; track: string; centre: number[]; radius: number }[] }[];
  gun?: { bone: string; recoil: number; muzzle: string };
  /** Parts that can be shot off, written like a wreck's loose parts. */
  breakable?: WreckRecord['loose'];
  /** Aircraft: takes the place of `suspension`. */
  rotors?: { bone: string; axis: number[]; rpm: number; radius: number; blades: string[]; blur: string; tilt?: string }[];
  secondary?: { bones: string[]; weights?: number[]; hz: number; damping: number; leverM: number }[];
  seats?: { name: string; node: string; door?: string | null; entry?: string | null; eye?: string; controls?: boolean }[];
  collision?: { name: string; bone: string; centre: number[]; size: number[] }[];
}
/** Burnt-out variant of a vehicle (asset-contract §10): how it settles and what comes loose. */
interface WreckRecord {
  of: string;
  settle?: Record<string, { position: number[]; quaternion: number[] }>;
  loose?: { bone: string; massKg: number; box: { centre: number[]; size: number[]; yawDeg?: number } }[];
  effects?: { name: string; at: number[] }[];
}
interface Place { position: number[]; quaternion: number[] }
interface Wearer { clip?: Place & { bone: string }; launcher?: Place & { bone: string }; versions?: string; file: string; triangles: { worn: number[]; empty: number[] }; canopy: Place & { bone: string }; chest?: { bone: string; places: Record<string, Place> } }
interface Manifest {
  manifestVersion: number;
  id: string;
  type: 'character' | 'weapon' | 'vehicle' | 'animations' | 'ground' | 'tree' | 'effect' | 'rock' | 'plant' | 'sounds' | 'building' | 'emplacement' | 'equipment' | 'ship';
  /** Fixed gun (docs/asset-contract.md section 12). */
  kind?: string;
  joints?: Record<string, { axis: number[]; continuous?: boolean; minDeg?: number; maxDeg?: number }>;
  /** Effect flipbook (docs/environment-contract.md §5). */
  flipbook?: { columns: number; rows: number; frames: number; framePixels: number; fps: number; loop: boolean; sizeMetres: number; heightMetres?: number; origin: number[]; heatEndFrame: number; bounds: number[][] };
  version: string;
  /** Character: the body class's animation package (contract 0.9). */
  animations?: { id: string; versions: string };
  bodyClass?: string;
  vehicleClass?: string;
  template?: string;
  builtFrom?: string;
  slot?: string;
  stowFit?: Record<string, { position: number[]; quaternion: number[]; over?: Record<string, { position: number[]; quaternion: number[] }> }>;
  files: { lods?: { level: number; file: string; screenHeightMin?: number }[]; wreck?: { level: number; file: string; screenHeightMin?: number }[]; animations?: string; animationsLater?: string; model?: string; closeUp?: string; ragdoll?: string; paintSchemes?: { name: string; default?: boolean; baseColor?: Record<string, string> }[]; textures?: Record<string, string>; table?: string; leaves?: string; windowBreak?: string; canopy?: string; ground?: string; colours?: Record<string, string> };
  /** Parachute (docs/asset-contract.md section 13). */
  /** Rope: its parts with their levels, and its measures (m). */
  parts?: Record<string, { level: number; node: string; triangles: number }[]>; rope?: Record<string, number>; hookLoaded?: number[]; ropeOut?: number[]; sling?: { length?: number; loose?: number; hookFoot?: number; clipBow?: number[] };
  canopy?: { shapes?: string[]; lods?: { level: number; node: string; triangles: number }[] };
  /** Parachute: the canopy lying on the ground, and which shape it has at which time of its fall. */
  ground?: { lods?: { level: number; node: string; triangles: number }[]; fall?: { time: number; shape: string | null }[] };
  wearers?: Record<string, Wearer>;
  /** Building kit (docs/asset-contract.md section 11). */
  blocks?: Record<string, { near?: string; far?: string; triangles?: number[]; bounds?: { min: number[]; max: number[] } }>;
  surfaces?: { name: string; layer: number }[];
  farFromMetres?: number;
  /** Ground (docs/environment-contract.md §2). */
  tileMetres?: number;
  heightRangeMetres?: number;
  /** Tree (docs/environment-contract.md §3). */
  surface?: { ground: string };
  variants?: { id: string; kind?: string; baseDepth?: number; lods?: { level: number; node: string; triangles: number; screenHeightMin?: number }[]; collision?: { shape: string; points?: number[][] }[]; bounds?: { min: number[]; max: number[] }; shadow?: { node: string; triangles: number }; impostor?: { node: string; views: number; row?: number; width?: number; height?: number; depthRange?: number } }[];
  skeleton?: { root: string; boneCount?: number };
  sockets?: string[];
  /** Character: what the class carries on its body, by item id, and where (asset contract section 3). */
  carries?: Record<string, string[]>;
  nodes?: string[];
  clips?: Clip[];
  hitRegions?: Record<string, string[]>;
  pairings?: { with: string; versions?: string; handNode?: string; clips?: string[]; offset?: unknown }[];
  vehicle?: VehicleRecord;
  formats?: string[];
  sounds?: Record<string, { files?: string[]; gain?: number; seconds?: number; samples?: number[]; alternativeTo?: string; source?: { prompt?: string; seed?: number; voice?: string; speed?: number }[] }>;
  wreck?: WreckRecord;
  provenance?: { sources?: string[]; license?: string };
  meshNodes?: string[];
  defaultHidden?: string[];
  removable?: { node: string; bone: string; socket?: string; hairWhenWorn?: string; hairWhenRemoved?: string }[];
}

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

function findManifests(): string[] {
  const out: string[] = [];
  const art = join(root, 'art');
  if (!existsSync(art)) return out;
  for (const cat of readdirSync(art)) {
    const catDir = join(art, cat);
    if (!statSync(catDir).isDirectory()) continue;
    for (const name of readdirSync(catDir)) {
      const m = join(catDir, name, 'export', 'manifest.json');
      if (existsSync(m)) out.push(m);
    }
  }
  return out;
}

interface GlbStats {
  nodes: Set<string>;
  animations: Map<string, number>; // name -> duration (s)
  tris: number;
  materials: number;
  maxJoints: number;
  hasJoints1: boolean;
  morphTargets: number;
  morphs: Set<string>;
  maxTexture: number;
  materialNames: Set<string>;
}

function stats(doc: Document): GlbStats {
  const r = doc.getRoot();
  const s: GlbStats = {
    nodes: new Set(r.listNodes().map((n) => n.getName())),
    animations: new Map(),
    tris: 0,
    materials: r.listMaterials().length,
    maxJoints: 0, morphs: new Set(r.listMeshes().flatMap((x) => (x.getExtras().targetNames as string[] | undefined) ?? [])),
    hasJoints1: false,
    morphTargets: 0,
    maxTexture: 0,
    materialNames: new Set(r.listMaterials().map((x) => x.getName())),
  };
  for (const anim of r.listAnimations()) {
    let end = 0;
    for (const sampler of anim.listSamplers()) {
      const input = sampler.getInput();
      if (input) end = Math.max(end, input.getMax([0])[0]);
    }
    s.animations.set(anim.getName(), end);
  }
  // Count triangles per mesh instance (node), not per mesh definition.
  for (const node of r.listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4) continue;
      const idx = prim.getIndices();
      const pos = prim.getAttribute('POSITION');
      s.tris += (idx ? idx.getCount() : pos ? pos.getCount() : 0) / 3;
      if (prim.getAttribute('JOINTS_1')) s.hasJoints1 = true;
      s.morphTargets = Math.max(s.morphTargets, prim.listTargets().length);
    }
  }
  for (const skin of r.listSkins()) s.maxJoints = Math.max(s.maxJoints, skin.listJoints().length);
  for (const tex of r.listTextures()) {
    const img = tex.getImage();
    if (!img) continue;
    const size = ImageUtils.getSize(img, tex.getMimeType());
    if (size) s.maxTexture = Math.max(s.maxTexture, size[0], size[1]);
  }
  return s;
}

async function load(where: string, dir: string, file: string | undefined, what: string): Promise<GlbStats | null> {
  if (!file) {
    report('error', where, `files.${what} is not set`, `Add the ${what} file name to manifest.json.`);
    return null;
  }
  const path = join(dir, file);
  if (!existsSync(path)) {
    report('error', where, `missing file '${file}' (files.${what})`, `Re-run the export script or fix the file name in manifest.json.`);
    return null;
  }
  try {
    return stats(await io.read(path));
  } catch (e) {
    report('error', where, `cannot parse '${file}': ${(e as Error).message}`, 'Re-export the GLB from Blender.');
    return null;
  }
}

/** Ship (asset-contract §17): three levels, the walking surface, and every node the manifest names. */
async function checkShip(m: Manifest, where: string, dir: string, bytes: number) {
  const S = m as unknown as { inside: string[]; damage: string[]; guns: { turn: string; tilt: string; barrels: string[]; muzzles: string[]; post: string }[]; lift: { node: string }; radar: { node: string }; places: Record<string, Place> }, B = BUDGET.ship, see = 'Run scripts/build.py of the ship (asset-contract §17).';
  if (m.files.lods?.length !== B.tris.length) report('error', where, `files.lods needs ${B.tris.length} levels`, see);
  const moving = [...(S.guns ?? []).flatMap((g) => [g.turn, g.tilt, ...g.barrels, ...g.muzzles]), S.lift?.node, S.radar?.node];
  for (const [i, lod] of (m.files.lods ?? []).entries()) {
    const s = await load(where, dir, lod.file, `lods ${i}`), at = `${where} lods ${i}`;
    if (!s) continue;
    for (const n of new Set([...moving, ...(i === 0 ? [...(S.inside ?? []), ...(S.damage ?? [])] : [])])) if (!s.nodes.has(n)) report('error', at, `node '${n}' missing`, see);
    const said = (lod as { triangles?: number }).triangles;
    if (said !== s.tris) report('error', at, `manifest says ${said} triangles, the file has ${s.tris}`, see);
    budget(at, 'triangles', s.tris, B.tris[i] ?? 0);
    budget(at, 'materials', s.materials, B.materials);
    budget(at, 'max texture size', s.maxTexture, B.tex, 'px');
  }
  for (const [k, f] of Object.entries((m.files as { textures?: Record<string, string> }).textures ?? {})) if (!existsSync(join(dir, f))) report('error', where, `missing texture '${f}' (files.textures.${k})`, 'Run npm run ship:textures.');
  const walk = await load(where, dir, (m.files as { walk?: string }).walk, 'walk');
  if (walk) budget(where, 'walking surface triangles', walk.tris, B.walkTris);
  for (const g of S.guns ?? []) if (!S.places?.[g.post]) report('error', where, `${g.turn}: its command post '${g.post}' is not in places`, see);
  for (const [n, p] of Object.entries(S.places ?? {})) if (p.position?.length !== 3 || p.quaternion?.length !== 4 || Math.abs(Math.hypot(...p.quaternion) - 1) > 1e-3) report('error', where, `places.${n} is not a position and a unit quaternion`, see);
  budget(where, 'package size', Math.round(bytes / 1024), Math.round(B.packageBytes / 1024), ' KB');
}

function checkShape(m: Manifest, where: string): boolean {
  let ok = true;
  const need = (cond: boolean, msg: string, fix: string) => {
    if (!cond) {
      report('error', where, msg, fix);
      ok = false;
    }
  };
  need(m.manifestVersion === 1, `manifestVersion is ${m.manifestVersion}, expected 1`, 'Set "manifestVersion": 1.');
  need(typeof m.id === 'string' && ID_RE.test(m.id), `id '${m.id}' does not match <type>.<snake_name>`, 'Use e.g. "character.rugged_operator".');
  need(['character', 'weapon', 'vehicle', 'animations', 'ground', 'tree', 'effect', 'rock', 'plant', 'sounds', 'building', 'emplacement', 'equipment', 'ship'].includes(m.type), `type '${m.type}' is not character|weapon|vehicle|animations|ground|tree|effect|rock|plant|sounds|building|emplacement|equipment|ship`, 'Fix "type".');
  need(typeof m.id === 'string' && m.id.startsWith(`${m.type}.`), `id '${m.id}' does not start with type '${m.type}.'`, 'Make id prefix match type.');
  need(typeof m.version === 'string' && SEMVER_RE.test(m.version), `version '${m.version}' is not semver`, 'Use MAJOR.MINOR.PATCH.');
  need(typeof m.files === 'object' && m.files !== null, 'files is missing', 'Add a "files" object.');
  return ok;
}

/** Node names of every weapon that loaded, by id. */
const weaponNodes = new Map<string, Set<string>>();

/** A weapon clip's moving parts (asset-contract §6, "Moving parts of a weapon"). */
function checkNodeTracks(clip: Clip, at: string, duration: number | undefined) {
  const see = 'asset-contract §6: moving parts of a weapon.';
  for (const [node, tracks] of Object.entries(clip.nodeTracks ?? {})) {
    for (const [kind, keys] of Object.entries(tracks)) {
      const w = `nodeTracks.${node}.${kind}`;
      if (!['along', 'up', 'turnDeg', 'visible'].includes(kind)) report('error', at, `${w} is not along, up, turnDeg or visible`, see);
      else if (!keys.length || keys.some((k, i) => k.length !== 2 || !k.every(Number.isFinite) || k[0] < 0 || (i > 0 && k[0] <= keys[i - 1][0]))) {
        report('error', at, `${w} must be [seconds, value] pairs in rising time order`, see);
      } else if (duration !== undefined && keys[keys.length - 1][0] > duration + 1e-3) report('error', at, `${w} runs past the clip end`, see);
      else if (kind === 'visible' && keys.some((k) => k[1] !== 0 && k[1] !== 1)) report('error', at, `${w} must be 0 or 1`, see);
    }
  }
  const put = clip.placed;
  if (put && (put.position?.length !== 3 || put.quaternion?.length !== 4 || Math.abs(Math.hypot(...put.quaternion) - 1) > 1e-3)) report('error', at, 'placed needs a position and a unit quaternion', see);
  if (put && !clip.markers?.some((m) => m.name === 'charge_stick')) report('error', at, 'placed without a charge_stick marker', see);
  for (const [shape, keys] of Object.entries(clip.canopy ?? {})) {        // asset-contract §13: the canopy's shapes over the clip
    const w = `canopy.${shape}`, sec = 'asset-contract §13: clips.';
    if (!['packed', 'half', 'turn_l', 'turn_r', 'flare', 'bow_l', 'bow_r'].includes(shape)) report('error', at, `${w} is not a shape of the canopy`, sec);
    else if (!keys.length || keys.some((k, i) => k.length !== 2 || !k.every(Number.isFinite) || k[0] < 0 || k[1] < 0 || k[1] > 1 || (i > 0 && k[0] <= keys[i - 1][0]))) report('error', at, `${w} must be [seconds, 0 to 1] pairs in rising time order`, sec);
    else if (duration !== undefined && keys[keys.length - 1][0] > duration + 1e-3) report('error', at, `${w} runs past the clip end`, sec);
  }
  const h = clip.handItem;
  if (!h) return;
  if (!clip.nodeTracks?.[h.node]) report('error', at, `handItem.node '${h.node}' has no nodeTracks`, see);
  if (h.socket !== 'socket_hand_l' && h.socket !== 'socket_hand_r') report('error', at, `handItem.socket '${h.socket}' is not a hand`, see);
  if (!(h.from >= 0 && h.to > h.from && (duration === undefined || h.to <= duration + 1e-3))) report('error', at, `handItem runs from ${h.from} to ${h.to}`, see);
  if (h.position?.length !== 3 || h.quaternion?.length !== 4 || Math.abs(Math.hypot(...h.quaternion) - 1) > 1e-3) report('error', at, 'handItem needs a position and a unit quaternion', see);
}

function checkClips(m: Manifest, where: string, anims: Map<string, number> | null) {
  const seen = new Set<string>();
  (m.clips ?? []).forEach((clip, i) => {
    const at = `${where} clips[${i}] '${clip.name}'`;
    if (seen.has(clip.name)) report('error', at, 'duplicate clip name', 'Clip names must be unique within a package.');
    seen.add(clip.name);
    const duration = anims?.get(clip.name);
    if (anims && duration === undefined) {
      report('error', at, `clip not found in animation file (has: ${[...anims.keys()].join(', ') || 'none'})`,
        'Rename the Blender action or fix the clip name in manifest.json.');
    }
    if (LOCOMOTION.test(clip.name) && !(typeof clip.referenceSpeed === 'number' && clip.referenceSpeed > 0)) {
      report('error', at, 'locomotion clip has no referenceSpeed', 'Record the in-place speed in m/s (see character-realism-reference §4).');
    }
    if (clip.additive !== undefined && typeof clip.additive !== 'boolean') report('error', at, 'additive must be a boolean', 'asset-contract §6: additive clips.');
    if (clip.referenceFrame !== undefined) {
      if (!clip.additive) report('warn', at, 'referenceFrame on a clip that is not additive', 'Set "additive": true or drop referenceFrame.');
      if (!Number.isInteger(clip.referenceFrame) || clip.referenceFrame < 0) report('error', at, `invalid referenceFrame ${clip.referenceFrame}`, 'A frame index ≥ 0 (30 fps).');
      else if (duration !== undefined && clip.referenceFrame / 30 > duration + 1e-3) report('error', at, 'referenceFrame is past the clip end', 'Use a frame inside the clip.');
    }
    if (clip.turnDeg !== undefined && !(typeof clip.turnDeg === 'number' && Math.abs(clip.turnDeg) <= 360 && clip.turnDeg !== 0)) {
      report('error', at, `invalid turnDeg ${clip.turnDeg}`, 'Degrees about +Y, non-zero, within ±360.');
    }
    if (clip.holdLastFrame !== undefined && clip.loop) report('error', at, 'holdLastFrame on a looping clip', 'A held clip must not loop.');
    if (clip.moveDirection !== undefined) {
      if (!['forward', 'backward', 'left', 'right'].includes(clip.moveDirection)) report('error', at, `invalid moveDirection '${clip.moveDirection}'`, 'One of forward, backward, left, right (asset-contract §6).');
      else if (!(typeof clip.referenceSpeed === 'number' && clip.referenceSpeed > 0)) report('error', at, 'moveDirection without referenceSpeed', 'A clip that moves needs its in-place speed in m/s.');
    }
    if (clip.vehicle !== undefined) {
      const v = clip.vehicle;
      if (!v.class || !v.seat) report('error', at, 'vehicle clip without class or seat', 'asset-contract §6: vehicle clips.');
      const track = v.doorTrack ?? [];
      if (v.door && track.length < 2) report('error', at, 'vehicle clip names a door but has no doorTrack', 'Pairs of [seconds, degrees open].');
      if (track.some((p, i) => p.length !== 2 || !p.every(Number.isFinite) || p[1] < 0 || (i > 0 && p[0] <= track[i - 1][0]))) {
        report('error', at, 'doorTrack must be [seconds, degrees open >= 0] pairs in rising time order', 'asset-contract §6: vehicle clips.');
      }
    }
    if (clip.rootPath) {
      const k = clip.rootPath.keys ?? [], end = duration;
      if (k.length < 2 || k.some((x, i) => x.length !== 5 || !x.every(Number.isFinite) || (i > 0 && x[0] <= k[i - 1][0])) || k[0].some((x) => Math.abs(x) > 1e-6)) report('error', at, 'rootPath.keys needs rows of five numbers with rising times, from all zeros', 'asset-contract §14: clips.');
      else if (end !== undefined && Math.abs(k[k.length - 1][0] - end) > 0.02) report('error', at, 'rootPath.keys must end when the clip ends', 'asset-contract §14: clips.');
      if (clip.loop) report('error', at, 'rootPath on a looping clip', 'asset-contract §14: clips.');
    }
    for (const k of ['ropeAhead', 'ropeLeft', 'ropePull'] as const) if (clip[k] !== undefined && !Number.isFinite(clip[k])) report('error', at, `${k} is not a number`, 'asset-contract §14: clips.');
    for (const k of ['wallAhead', 'climbSpeed', 'sideSpeed', 'sillAbove', 'windowLeft', 'edgeAbove', 'edgeAhead'] as const) if (clip[k] !== undefined && !Number.isFinite(clip[k])) report('error', at, `${k} is not a number`, 'asset-contract §15: clips.');
    if (clip.aimDirection && (clip.aimDirection.length !== 2 || !clip.aimDirection.every(Number.isFinite))) report('error', at, 'aimDirection needs two numbers', 'asset-contract §15: clips.');
    if (clip.ropeGrip && ['l', 'r'].some((s) => clip.ropeGrip![s]?.length !== 3 || !clip.ropeGrip![s].every(Number.isFinite))) report('error', at, 'ropeGrip needs a place for l and r', 'asset-contract §14: clips.');
    if (clip.travel !== undefined) {
      const t = clip.travel;
      if (![t.forward, t.left, t.up].every((v) => typeof v === 'number' && Number.isFinite(v))) report('error', at, 'travel needs numeric forward, left and up (m)', 'asset-contract §6: traversal clips.');
      if (clip.loop) report('error', at, 'travel on a looping clip', 'Traversal clips with travel play once.');
    }
    if (clip.traversal !== undefined && typeof clip.traversal.fixture !== 'string') report('error', at, 'traversal.fixture must name the reference fixture', 'See docs/traversal-testbed.md.');
    checkNodeTracks(clip, at, duration);
    (clip.markers ?? []).forEach((mk, j) => {
      if (typeof mk.time !== 'number' || mk.time < 0) report('error', `${at} markers[${j}] '${mk.name}'`, `invalid time ${mk.time}`, 'Marker times are seconds ≥ 0.');
      else if (duration !== undefined && mk.time > duration + 1e-3) {
        report('error', `${at} markers[${j}] '${mk.name}'`, `time ${mk.time.toFixed(3)}s is past clip end ${duration.toFixed(3)}s`,
          'Move the Blender timeline marker inside the action range and re-export.');
      }
    });
  });
}

/** Optional draft ragdoll profile (asset-contract §6): parses, bones exist in LOD0, sane shapes and joints. */
function checkRagdoll(where: string, path: string, lod0: GlbStats | null) {
  const at = `${where} ragdoll`;
  if (!existsSync(path)) {
    report('error', at, `missing file '${path}'`, 'Re-run the export or drop files.ragdoll.');
    return;
  }
  let r: { bodies?: { name: string; bone: string; mass: number; shape: string; radius?: number; halfExtents?: number[] }[];
           joints?: { child: string; parent: string; type: string }[] };
  try { r = JSON.parse(readFileSync(path, 'utf8')); } catch (e) {
    report('error', at, `does not parse: ${e}`, 'Re-run the export.');
    return;
  }
  const names = new Set((r.bodies ?? []).map((b) => b.name));
  for (const b of r.bodies ?? []) {
    if (lod0 && !lod0.nodes.has(b.bone)) report('error', at, `body '${b.name}' names bone '${b.bone}' that LOD0 lacks`, 'Use deform bone names.');
    if (!(b.mass > 0)) report('error', at, `body '${b.name}' has no mass`, 'Masses are kg > 0.');
    const size = b.shape === 'capsule' ? b.radius ?? 0 : Math.min(...(b.halfExtents ?? [0]));
    if (!(size > 0)) report('error', at, `body '${b.name}' has an empty ${b.shape}`, 'Check the shape fit in the export.');
  }
  for (const j of r.joints ?? []) {
    if (!names.has(j.child) || !names.has(j.parent)) report('error', at, `joint ${j.parent}→${j.child} names a missing body`, 'Joints connect listed bodies.');
    if (j.type !== 'ball' && j.type !== 'hinge') report('error', at, `joint ${j.child} has type '${j.type}'`, 'ball | hinge.');
  }
}

function budget(where: string, label: string, value: number, limit: number, unit = '') {
  if (value > limit) report('warn', where, `${label} ${value.toLocaleString()}${unit} exceeds budget ${limit.toLocaleString()}${unit}`, 'See asset-contract §7.');
}

/** Seamless texture set (docs/environment-contract.md §2): three KTX2 maps, square, power of two, with full mip chains. */
function checkGround(m: Manifest, where: string, dir: string) {
  for (const map of ['albedo', 'normal', 'arh']) {
    const file = m.files.textures?.[map];
    if (!file || !existsSync(join(dir, file))) {
      report('error', where, `missing texture '${map}' (${file ?? 'not listed'})`, 'Run scripts/ground-encode.ts.');
      continue;
    }
    const b = readFileSync(join(dir, file));
    if (b.length < 80 || b.toString('latin1', 1, 7) !== 'KTX 20') {
      report('error', where, `'${file}' is not a KTX2 file`, 'Run scripts/ground-encode.ts.');
      continue;
    }
    const [w, h, levels] = [b.readUInt32LE(20), b.readUInt32LE(24), b.readUInt32LE(40)];
    if (w !== h || (w & (w - 1)) !== 0) report('error', where, `'${file}' is ${w}x${h}`, 'Ground tiles are square powers of two.');
    if (levels !== Math.log2(Math.max(w, h)) + 1) report('error', where, `'${file}' has ${levels} mip levels`, 'Encode with a full mip chain; tiles shimmer without it.');
    budget(where, `${map} texture size`, w, BUDGET.ground.tex, 'px');
  }
  if (!(typeof m.tileMetres === 'number' && m.tileMetres > 0)) report('error', where, 'tileMetres is not set', 'Metres covered by one repeat.');
  if (!(typeof m.heightRangeMetres === 'number' && m.heightRangeMetres > 0)) report('error', where, 'heightRangeMetres is not set', 'Metres between height 0 and 1.');
}

/** Effect flipbooks (docs/environment-contract.md §5): one or two KTX2 sheets on the shared grid (flames need only heat, smoke only light), and what the game needs to play them. */
function checkEffect(m: Manifest, where: string, dir: string) {
  const B = BUDGET.effect, f = m.flipbook;
  if (!f) { report('error', where, 'flipbook is missing', 'Run npm run effect:encode.'); return; }
  if (f.columns !== B.columns || f.rows !== B.rows || f.framePixels !== B.framePixels) report('error', where, `flipbook is ${f.columns}x${f.rows} frames of ${f.framePixels} px`, `Use ${B.columns}x${B.rows} of ${B.framePixels} px, so all effects fit one texture array.`);
  if (f.frames !== f.columns * f.rows) report('error', where, `flipbook has ${f.frames} frames for ${f.columns * f.rows} cells`, 'Fill the grid.');
  if (!(f.fps > 0 && f.sizeMetres > 0 && (f.heightMetres ?? 1) > 0 && f.origin?.length === 2)) report('error', where, 'flipbook needs fps, sizeMetres and origin', 'Run npm run effect:encode.');
  if (f.bounds?.length !== f.frames || f.bounds.some((b) => b.length !== 4 || b.some((x) => !(x >= 0 && x <= 1)) || b[2] < b[0] || b[3] < b[1])) report('error', where, 'flipbook.bounds needs one box from 0 to 1 per frame', 'Run the effect build again.');
  const maps = ['light', 'heat'].filter((x) => m.files.textures?.[x]);
  if (!maps.length) report('error', where, 'has neither light nor heat', 'Run npm run effect:encode.');
  if (!maps.includes('heat') && f.heatEndFrame > 0) report('error', where, 'heatEndFrame is set without a heat texture', 'Run npm run effect:encode.');
  for (const map of maps) {
    const file = m.files.textures?.[map];
    if (!file || !existsSync(join(dir, file))) { report('error', where, `missing texture '${map}' (${file ?? 'not listed'})`, 'Run npm run effect:encode.'); continue; }
    const b = readFileSync(join(dir, file));
    if (b.length < 80 || b.toString('latin1', 1, 7) !== 'KTX 20') { report('error', where, `'${file}' is not a KTX2 file`, 'Run npm run effect:encode.'); continue; }
    const [w, h, levels] = [b.readUInt32LE(20), b.readUInt32LE(24), b.readUInt32LE(40)];
    if (w !== f.columns * f.framePixels || h !== f.rows * f.framePixels) report('error', where, `'${file}' is ${w}x${h}`, 'The sheet does not match its grid.');
    if (levels < 2) report('error', where, `'${file}' has no mip levels`, 'Encode with mipmaps.');
  }
}

/** Sound packages (docs/sound-contract.md): every listed file in every format, and how each was made. */
const soundTotals = { sounds: { oggBytes: 0, seconds: 0 }, radio: { oggBytes: 0, seconds: 0 } };
function checkSounds(m: Manifest, where: string, dir: string) {
  const kind = m.id === 'sounds.radio' ? 'radio' : 'sounds', soundTotal = soundTotals[kind], all = kind === 'radio' ? 'the radio voices' : 'all sound packages';
  const magic: Record<string, (b: Buffer) => boolean> = { ogg: (b) => b.toString('latin1', 0, 4) === 'OggS', m4a: (b) => b.toString('latin1', 4, 8) === 'ftyp' };
  if (!m.formats?.length || m.formats.some((f) => !magic[f])) report('error', where, 'formats must list ogg and/or m4a', 'docs/sound-contract.md.');
  const entries = Object.entries(m.sounds ?? {});
  if (!entries.length) report('error', where, 'sounds is empty', 'Run art/sounds/_template/pack.py.');
  const listed = new Set<string>();
  for (const [id, s] of entries) {
    const at = `${where} ${id}`;
    if (!/^[a-z0-9_]+$/.test(id)) report('error', at, 'sound id is not snake_case', 'Use lower case letters, digits and _.');
    if (!s.files?.length) { report('error', at, 'has no files', 'Remove the sound or build it.'); continue; }
    if (!((s.seconds ?? 0) > 0)) report('error', at, 'seconds is not set', 'Length of each file.');
    if (s.source?.length !== s.files.length || s.source.some((x) => !x.prompt || !(Number.isInteger(x.seed) || (x.voice && (x.speed ?? 0) > 0)))) report('error', at, 'source needs a prompt and seed (speech: text, voice and speed) for each file', 'Every generated file must be traceable.');
    if (s.samples && s.samples.length !== s.files.length) report('error', at, 'samples needs one length per file', 'Loops only.');
    if (s.alternativeTo && !m.sounds![s.alternativeTo]) report('error', at, `alternativeTo names unknown sound '${s.alternativeTo}'`, 'Name a sound of this package.');
    soundTotal.seconds += (s.seconds ?? 0) * s.files.length;
    for (const name of s.files) for (const f of m.formats ?? []) {
      const path = join(dir, `${name}.${f}`);
      listed.add(`${name}.${f}`);
      if (!existsSync(path)) { report('error', at, `missing file '${name}.${f}'`, 'Run pack.py again.'); continue; }
      const b = readFileSync(path);
      if (!magic[f]?.(b)) report('error', at, `'${name}.${f}' is not an ${f} file`, 'Run pack.py again.');
      if (f === 'ogg') soundTotal.oggBytes += b.length;
    }
  }
  for (const f of readdirSync(dir)) if (f !== 'manifest.json' && !listed.has(f)) report('error', where, `'${f}' is not listed in the manifest`, 'Remove it or list it.');
  budget(where, `ogg of ${all}`, Math.round(soundTotal.oggBytes / 1024), BUDGET[kind].oggBytes / 1024, ' KB');
  budget(where, `length of ${all}`, Math.round(soundTotal.seconds), BUDGET[kind].seconds, ' s');
}

/** Trees (docs/environment-contract.md §3): nodes, counts, identity transforms, wind data and material setup. */
async function checkTree(m: Manifest, where: string, dir: string) {
  if (!m.files.model || !existsSync(join(dir, m.files.model))) {
    report('error', where, `missing file '${m.files.model}' (files.model)`, 'Run npm run tree:export.');
    return;
  }
  const r = (await io.read(join(dir, m.files.model))).getRoot();
  const nodes = new Map(r.listNodes().map((n) => [n.getName(), n]));
  if (!m.variants?.length) report('error', where, 'variants is empty', 'List every variant with its LODs.');
  for (const v of m.variants ?? []) {
    if (!v.collision?.length) report('error', where, `variant '${v.id}' has no collision shape`, 'Add a capsule for the trunk.');
    if (!v.impostor) report('warn', where, `variant '${v.id}' has no far stand-in`, 'Run 04_impostor.py and export again.');
    else {
      const card = nodes.get(v.impostor.node)?.getMesh();
      if (!card) report('error', where, `impostor node '${v.impostor.node}' is missing from the model`, 'Export again.');
      const mat = card?.listPrimitives()[0]?.getMaterial();
      if (card && !(mat?.getBaseColorTexture() && mat.getNormalTexture() && mat.getOcclusionTexture())) report('error', where, `impostor '${v.impostor.node}' lacks its colour, normal or shade and depth texture`, 'Run 04_impostor.py and export again.');
      if (![v.impostor.row, v.impostor.width, v.impostor.height, v.impostor.depthRange].every((x) => typeof x === 'number')) report('error', where, `impostor '${v.impostor.node}' has no row, width, height or depthRange`, 'Export again.');
    }
    if (v.bounds?.min?.length !== 3 || v.bounds.max?.length !== 3) report('error', where, `variant '${v.id}' has no bounds`, 'Export again.');
    for (const lod of v.lods ?? []) {
      const at = `${where} ${lod.node}`;
      const node = nodes.get(lod.node); const mesh = node?.getMesh();
      if (!node || !mesh) { report('error', at, 'LOD node is missing from the model', 'Re-run the tree stage and export.'); continue; }
      if (node.getTranslation().some((x) => Math.abs(x) > 1e-6) || node.getScale().some((x) => Math.abs(x - 1) > 1e-6) || Math.abs(Math.abs(node.getRotation()[3]) - 1) > 1e-6) {
        report('error', at, 'node has a transform', 'Instanced meshes use the geometry directly: apply transforms and keep positions unquantized.');
      }
      let tris = 0;
      for (const prim of mesh.listPrimitives()) {
        tris += (prim.getIndices()?.getCount() ?? prim.getAttribute('POSITION')!.getCount()) / 3;
        const wind = prim.getAttribute('_WIND');
        if (!wind || wind.getElementSize() !== 4) report('error', at, 'no four-channel _WIND attribute', 'Export with attributes and keep them when pruning.');
        const mat = prim.getMaterial();
        if (mat?.getName().endsWith('_leaves') && mat.getAlphaMode() !== 'MASK') report('error', at, `leaves use alpha mode ${mat.getAlphaMode()}`, 'Use MASK; blending is too slow and needs sorting.');
      }
      if (tris !== lod.triangles) report('error', at, `manifest says ${lod.triangles} triangles, the mesh has ${tris}`, 'Re-run the export.');
      budget(at, 'triangles', tris, BUDGET.tree.lodTris[lod.level] ?? BUDGET.tree.lodTris[2]);
    }
  }
  budget(where, 'materials', r.listMaterials().length, BUDGET.tree.materials);
  for (const t of r.listTextures()) {
    const size = t.getImage() && ImageUtils.getSize(t.getImage()!, t.getMimeType());
    if (size) budget(where, `${t.getName()} size`, Math.max(...size), BUDGET.tree.tex, 'px');
  }
}

/** Loose rocks (docs/environment-contract.md §3): textureless geometry that the game colours with a ground package. */
async function checkPlant(m: Manifest, where: string, dir: string) {
  if (!m.files.model || !existsSync(join(dir, m.files.model))) { report('error', where, `missing file '${m.files.model}' (files.model)`, 'Run npm run plant:export.'); return; }
  const r = (await io.read(join(dir, m.files.model))).getRoot(), nodes = new Map(r.listNodes().map((n) => [n.getName(), n]));
  if (!m.variants?.length) report('error', where, 'variants is empty', 'List every plant with its LODs.');
  for (const v of m.variants ?? []) {
    const limits = BUDGET.plant.lodTris[v.kind ?? ''];
    if (!limits) { report('error', where, `variant '${v.id}' has unknown kind '${v.kind}'`, 'Use bush or ground.'); continue; }
    if (v.bounds?.min?.length !== 3 || v.bounds.max?.length !== 3) report('error', where, `variant '${v.id}' has no bounds`, 'Export again.');
    if (v.lods?.length !== limits.length) report('error', where, `variant '${v.id}' has ${v.lods?.length ?? 0} LODs`, `A ${v.kind} has ${limits.length}.`);
    if (v.kind === 'bush' && !v.shadow) report('error', where, `variant '${v.id}' has no shadow shape`, 'Bushes cast their shadow from a simple closed shape.');
    for (const lod of [...(v.lods ?? []), ...(v.shadow ? [{ ...v.shadow, level: -1 }] : [])]) {
      const at = `${where} ${lod.node}`, node = nodes.get(lod.node), mesh = node?.getMesh();
      if (!node || !mesh) { report('error', at, 'node is missing from the model', 'Build and export again.'); continue; }
      if (node.getTranslation().some((x) => Math.abs(x) > 1e-6) || node.getScale().some((x) => Math.abs(x - 1) > 1e-6) || Math.abs(Math.abs(node.getRotation()[3]) - 1) > 1e-6) report('error', at, 'node has a transform', 'Instanced meshes use the geometry directly.');
      let tris = 0;
      for (const p of mesh.listPrimitives()) {
        tris += (p.getIndices()?.getCount() ?? p.getAttribute('POSITION')!.getCount()) / 3;
        // One vertex layout for all, so a game can put every plant in one batch.
        if (p.listSemantics().slice().sort().join() !== 'COLOR_0,NORMAL,POSITION,TEXCOORD_0,_WIND') report('error', at, `vertex layout is ${p.listSemantics().join()}`, 'Every plant mesh has POSITION, NORMAL, TEXCOORD_0, COLOR_0 and _WIND.');
        if (p.getMaterial()?.getAlphaMode() !== 'MASK') report('error', at, 'leaves do not use alpha mode MASK', 'Blending is too slow and needs sorting.');
      }
      if (tris !== lod.triangles) report('error', at, `manifest says ${lod.triangles} triangles, the mesh has ${tris}`, 'Export again.');
      budget(at, 'triangles', tris, lod.level < 0 ? BUDGET.plant.shadowTris : limits[lod.level] ?? limits[limits.length - 1]);
    }
  }
  budget(where, 'materials', r.listMaterials().length, 1);
  for (const t of r.listTextures()) { const size = t.getImage() && ImageUtils.getSize(t.getImage()!, t.getMimeType()); if (size) budget(where, `${t.getName()} size`, Math.max(...size), BUDGET.plant.tex, 'px'); }
}

async function checkRock(m: Manifest, where: string, dir: string) {
  if (!m.files.model || !existsSync(join(dir, m.files.model))) { report('error', where, `missing file '${m.files.model}' (files.model)`, 'Run npm run rock:export.'); return; }
  const r = (await io.read(join(dir, m.files.model))).getRoot(), nodes = new Map(r.listNodes().map((n) => [n.getName(), n]));
  if (!m.surface?.ground?.startsWith('ground.')) report('error', where, 'surface.ground does not name a ground package', 'Set "ground" in rock.json.');
  if (!m.variants?.length) report('error', where, 'variants is empty', 'List every variant with its LODs.');
  for (const v of m.variants ?? []) {
    const limits = BUDGET.rock.lodTris[v.kind ?? ''];
    if (!limits) { report('error', where, `variant '${v.id}' has unknown kind '${v.kind}'`, 'Use boulder, cliff or stone.'); continue; }
    if (!v.collision?.length || v.collision.some((c) => c.shape === 'hull' ? !(c.points && c.points.length >= 4 && c.points.length <= BUDGET.rock.hullPoints) : c.shape !== 'box')) report('error', where, `variant '${v.id}' needs convex hulls of 4 to ${BUDGET.rock.hullPoints} points, or boxes`, 'Never use a triangle mesh for collision.');
    if (v.bounds?.min?.length !== 3 || v.bounds.max?.length !== 3 || !(v.baseDepth! > 0)) report('error', where, `variant '${v.id}' needs bounds and baseDepth`, 'Export again.');
    if (v.lods?.length !== limits.length) report('error', where, `variant '${v.id}' has ${v.lods?.length ?? 0} LODs`, `A ${v.kind} has ${limits.length}.`);
    for (const lod of v.lods ?? []) {
      const at = `${where} ${lod.node}`, node = nodes.get(lod.node), mesh = node?.getMesh();
      if (!node || !mesh) { report('error', at, 'LOD node is missing from the model', 'Build and export again.'); continue; }
      if (node.getTranslation().some((x) => Math.abs(x) > 1e-6) || node.getScale().some((x) => Math.abs(x - 1) > 1e-6) || Math.abs(Math.abs(node.getRotation()[3]) - 1) > 1e-6) report('error', at, 'node has a transform', 'Instanced meshes use the geometry directly.');
      let tris = 0;
      for (const p of mesh.listPrimitives()) {
        tris += (p.getIndices()?.getCount() ?? p.getAttribute('POSITION')!.getCount()) / 3;
        if (!p.getAttribute('NORMAL') || !p.getAttribute('COLOR_0')) report('error', at, 'has no normals or no occlusion in COLOR_0', 'Export again.');
      }
      if (tris !== lod.triangles) report('error', at, `manifest says ${lod.triangles} triangles, the mesh has ${tris}`, 'Export again.');
      budget(at, 'triangles', tris, limits[lod.level] ?? limits[limits.length - 1]);
    }
  }
  budget(where, 'materials', r.listMaterials().length, 1);
  if (r.listTextures().length) report('error', where, 'has textures of its own', 'Rocks use the ground package named in surface.ground.');
}

/** Building kits (docs/asset-contract.md section 11): both levels of every block, one vertex layout, the table and the surfaces. */
async function checkBuilding(m: Manifest, where: string, dir: string) {
  const { model, table, leaves, textures = {} } = m.files, listed = [model, table, leaves, ...Object.values(textures)];
  for (const f of listed) if (!f || !existsSync(join(dir, f))) report('error', where, `missing file '${f}'`, 'Run npm run building:export.');
  if (!model || !table || !leaves || listed.some((f) => !f || !existsSync(join(dir, f)))) return;
  if (!((m.farFromMetres ?? 0) > 0)) report('error', where, 'farFromMetres is not set', 'Set it in building.json.');
  const r = (await io.read(join(dir, model))).getRoot(), nodes = new Map(r.listNodes().map((n) => [n.getName(), n])), used = new Set<string>(), blocks = m.blocks ?? {};
  if (!Object.keys(blocks).length) report('error', where, 'blocks is empty', 'Export again.');
  for (const [id, b] of Object.entries(blocks)) {
    if (b.bounds?.min?.length !== 3 || b.bounds.max?.length !== 3) report('error', where, `block '${id}' has no bounds`, 'Export again.');
    for (const [level, name] of [b.near, b.far].entries()) {
      const at = `${where} ${id} ${level ? 'far' : 'near'}`, node = nodes.get(name ?? ''), mesh = node?.getMesh();
      if (!node || !mesh) { report('error', at, 'node is missing from the model', 'Every block has a near and a far node.'); continue; }
      used.add(name!);
      if (node.getTranslation().some((x) => Math.abs(x) > 1e-6) || node.getScale().some((x) => Math.abs(x - 1) > 1e-6) || Math.abs(Math.abs(node.getRotation()[3]) - 1) > 1e-6) report('error', at, 'node has a transform', 'Instanced meshes use the geometry directly.');
      let tris = 0;
      for (const p of mesh.listPrimitives()) {
        tris += (p.getIndices()?.getCount() ?? p.getAttribute('POSITION')!.getCount()) / 3;
        if (p.listSemantics().slice().sort().join() !== 'COLOR_0,NORMAL,POSITION,TEXCOORD_0,_SURFACE') report('error', at, `vertex layout is ${p.listSemantics().join()}`, 'Every block has POSITION, NORMAL, TEXCOORD_0, COLOR_0 and _SURFACE.');
        const s = p.getAttribute('_SURFACE')?.getArray(), glass = p.getMaterial()?.getName() === 'glass';
        if (s?.some((v) => !Number.isInteger(v) || (v & 15) > 11 || v > 43 || (v & 15) === 6 !== glass)) report('error', at, 'has an unknown surface number, or glass on the wrong material', 'Numbers are 0 to 11, + 16 on door leaves, + 32 on gables; 6 is glass.');
      }
      if (tris !== b.triangles?.[level]) report('error', at, `manifest says ${b.triangles?.[level]} triangles, the mesh has ${tris}`, 'Export again.');
      budget(at, 'triangles', tris, level ? BUDGET.building.farTris : BUDGET.building.nearTris);
    }
  }
  for (const n of nodes.keys()) if (!used.has(n)) report('error', where, `node '${n}' is not listed in blocks`, 'Export again.');
  const t = JSON.parse(readFileSync(join(dir, table), 'utf8')) as { blocks: Record<string, { node: string; at: number[] }[]>; steps: { choices: number[]; switchAt: number[] }; extras: Record<string, unknown> };
  for (const [name, list] of Object.entries(t.blocks)) {
    if (!list.length) report('error', where, `table: '${name}' has no node`, 'Give it at least one.');
    for (const e of list) for (const id of e.node.includes('*') ? t.steps.choices.map((n) => e.node.replace('*', String(n))) : [e.node]) if (!blocks[id] || e.at?.length !== 3) report('error', where, `table: '${name}' names '${id}', which is no block, or has no place`, 'Fix table.json.');
  }
  if (t.steps.switchAt.length !== t.steps.choices.length - 1) report('error', where, 'table: steps.switchAt needs one number fewer than choices', 'Fix table.json.');
  for (const id of Object.values(t.extras).flatMap((x) => (Array.isArray(x) ? x as string[] : []))) if (!blocks[id]) report('error', where, `table: extras names '${id}', which is no block`, 'Fix table.json.');
  for (const [id, l] of Object.entries((JSON.parse(readFileSync(join(dir, leaves), 'utf8')) as { leaves: Record<string, { block: string }> }).leaves)) if (!blocks[id] || !blocks[l.block]) report('error', where, `leaves: '${id}' or its block '${l.block}' is missing`, 'Export again.');
  if (m.files.windowBreak) {
    const file = join(dir, m.files.windowBreak); if (!existsSync(file)) report('error', where, `missing file '${m.files.windowBreak}'`, 'Run npm run building:export.');
    else {
      const w = JSON.parse(readFileSync(file, 'utf8')) as { whole: string; broken: string; pieces: { node: string; at: number[]; size: number[]; speed: number[]; axis: number[] }[] };
      for (const id of new Set([w.whole, w.broken, ...w.pieces.map((p) => p.node)])) if (!blocks[id]) report('error', where, `window break: names '${id}', which is no block`, 'Export again.');
      if (w.pieces.some((p) => [p.at, p.size, p.speed, p.axis].some((v) => v?.length !== 3 || !v.every(Number.isFinite)))) report('error', where, 'window break: a piece lacks a place, size, speed or axis', 'Export again.');
      budget(where, 'window break triangles', w.pieces.reduce((n, p) => n + (blocks[p.node]?.triangles?.[0] ?? 0), 0), BUDGET.building.burstTris);
    }
  }
  for (const [i, s] of (m.surfaces ?? []).entries()) {
    if (s.layer !== i) report('error', where, `surface '${s.name}' is not layer ${i}`, 'Layers follow the order of the list.');
    for (const map of ['albedo', 'normal', 'arh']) {
      const f = textures[`${s.name}_${map}`]; if (!f) { report('error', where, `surface '${s.name}' has no ${map}`, 'Export again.'); continue; }
      const b = readFileSync(join(dir, f)), size = b.length > 28 && b.toString('latin1', 1, 7) === 'KTX 20' ? [b.readUInt32LE(20), b.readUInt32LE(24)] : null;
      if (!size) report('error', where, `'${f}' is not a KTX2 file`, 'Encode the surface again.'); else budget(where, `${f} size`, Math.max(...size), BUDGET.building.tex, 'px');
    }
  }
  if (!m.surfaces?.length) report('error', where, 'surfaces is empty', 'Export again.');
  budget(where, 'materials', r.listMaterials().length, BUDGET.building.materials);
  budget(where, 'model size', Math.round(statSync(join(dir, model)).size / 1024), BUDGET.building.modelBytes / 1024, ' KB');
}

function dirBytes(dir: string): number {
  let total = 0;
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    const st = statSync(p);
    total += st.isDirectory() ? dirBytes(p) : f.endsWith('.json') || f.endsWith('.md') ? 0 : st.size;
  }
  return total;
}

/** What the cross-package checks need from each package. */
interface Checked { lod0?: GlbStats; anims?: GlbStats; /** Files that must be there before play. */ bytes: number }

async function validatePackage(path: string, m: Manifest): Promise<Checked> {
  const dir = dirname(path);
  const where = `${m.id ?? relative(root, path)}`;
  const out: Checked = { bytes: dirBytes(dir) };

  for (const [id, f] of Object.entries(m.stowFit ?? {})) for (const x of [f, ...Object.values(f.over ?? {})])
    if (x.position?.length !== 3 || Math.hypot(...x.position) > 0.15 || x.quaternion?.length !== 4 || Math.abs(Math.hypot(...x.quaternion) - 1) > 0.001)
      report('error', where, `stowFit of ${id} is not a small move and a unit quaternion`, 'Run npm run stow:fit -- --write (asset-contract §3).');
  if (m.type === 'character') {
    const lods = m.files.lods ?? [];
    if (!lods.length) report('error', where, 'files.lods is empty', 'List at least LOD0.');
    const levels = new Set<number>();
    const lodStats: (GlbStats | null)[] = [];
    for (const [i, lod] of lods.entries()) {
      if (levels.has(lod.level)) report('error', where, `duplicate LOD level ${lod.level}`, 'Each LOD level appears once.');
      levels.add(lod.level);
      const s = await load(`${where} lods[${i}]`, dir, lod.file, `lods[${i}].file`);
      lodStats.push(s);
      if (!s) continue;
      const lw = `${where} ${lod.file}`;
      const skelRoot = m.skeleton?.root ?? 'root';
      if (!s.nodes.has(skelRoot)) report('error', lw, `skeleton root node '${skelRoot}' not found`, 'Name the root bone per asset-contract §3.');
      for (const [id, at] of Object.entries(m.carries ?? {})) for (const sock of at) if (!(m.sockets ?? []).includes(sock)) report('error', where, `carries ${id} on '${sock}', which is not one of its sockets`, 'Run npm run places.');
      for (const sock of m.sockets ?? []) {
        if (!s.nodes.has(sock)) report('error', lw, `socket '${sock}' listed in manifest is missing`, 'Add the socket bone in 06_rig.py or remove it from sockets.');
      }
      const toggled = [...(m.meshNodes ?? []), ...(m.defaultHidden ?? []),
        ...(m.removable ?? []).flatMap((r) => [r.node, r.bone, r.socket, r.hairWhenWorn, r.hairWhenRemoved])]
        .filter((n): n is string => !!n);
      for (const n of new Set(toggled)) {
        if (!s.nodes.has(n)) report('error', lw, `node '${n}' named in meshNodes/defaultHidden/removable is missing`, 'Export the mesh node with this exact name (09 export script) or fix manifest.json.');
      }
      for (const [region, bones] of Object.entries(m.hitRegions ?? {})) {
        for (const b of bones) if (!s.nodes.has(b)) report('error', lw, `hitRegions.${region} references missing bone '${b}'`, 'Fix the bone name.');
      }
      if (s.animations.size) report('warn', lw, `LOD file contains ${s.animations.size} animation(s)`, 'Keep clips in the animations file (asset-contract §5).');
      const B = BUDGET.character;
      budget(lw, 'triangles', s.tris, lod.level === 0 ? B.lod0Tris : B.lod1Tris);
      budget(lw, 'materials', s.materials, B.materials);
      budget(lw, 'skin joints', s.maxJoints, B.joints);
      budget(lw, 'max texture size', s.maxTexture, lod.level === 0 ? B.lod0Tex : B.lod1Tex, 'px');
      if (s.hasJoints1) report('warn', lw, 'more than 4 influences per vertex (JOINTS_1 present)', 'Limit weights to 4 in 07_skin.py.');
      if (s.morphTargets) report('warn', lw, `${s.morphTargets} morph targets`, 'v0.1 uses helper bones instead of morph targets.');
    }
    for (const want of CHARACTER_SOCKETS) {
      if (!(m.sockets ?? []).includes(want)) report('warn', where, `standard socket '${want}' not declared`, 'Characters should expose the standard sockets.');
    }
    // LODs must share one skeleton.
    const [a, ...rest] = lodStats.filter((s): s is GlbStats => !!s);
    if (a) for (const b of rest) {
      const missing = [...a.nodes].filter((n) => isBone(n) && !b.nodes.has(n));
      if (missing.length) report('error', where, `LODs do not share the skeleton; missing in a lower LOD: ${missing.slice(0, 5).join(', ')}`, 'Export every LOD from the same armature.');
    }
    out.lod0 = a;
    if (!m.animations || typeof m.animations.id !== 'string' || typeof m.animations.versions !== 'string') {
      report('error', where, 'animations is not set (contract 0.9: { "id": "animations.<body class>", "versions": "^x.y.z" })',
        'Name the body class animation package; re-run the export stage 09.');
    }
    if (m.files.animations || m.clips?.length) {
      report('error', where, 'character lists its own animations file or clips', 'Contract 0.9: clips live in the body class animation package; re-run stage 09.');
    }
    if (m.files.ragdoll) checkRagdoll(where, join(dir, m.files.ragdoll), a ?? null);
  } else if (m.type === 'animations') {
    const s = await load(where, dir, m.files.animations, 'animations');
    const later = m.files.animationsLater ? await load(where, dir, m.files.animationsLater, 'animationsLater') : null;
    if (s) checkClipFiles(m, where, dir, s, later, out);
    if (s) {
      out.anims = s;
      if (s.tris > 0) report('warn', where, `animation file contains ${s.tris} triangles`, 'Export the skeleton only (asset-contract §5).');
      if (!s.nodes.has(m.skeleton?.root ?? 'root')) report('error', where, `skeleton root '${m.skeleton?.root ?? 'root'}' not found`, 'Export the class skeleton with the clips.');
      const n = m.clips?.length ?? 0;
      if (!n) report('error', where, 'no clips listed', 'List every clip of the animation file.');
      else budget(where, 'average clip size', Math.round(ANIM_FILES.reduce((b, k) => b + (m.files[k] && existsSync(join(dir, m.files[k]!)) ? statSync(join(dir, m.files[k]!)).size : 0), 0) / n / 1024), Math.round(BUDGET.clipBytes / 1024), ' KB');
    }
    if (!m.bodyClass) report('error', where, 'bodyClass is not set', 'Name the body class the clips were built for.');
    checkClips(m, where, s ? s.animations : null);
  } else if (m.type === 'weapon') {
    const slot = m.slot ?? 'medium';
    if (!(slot in WEAPON_NODES)) report('error', where, `slot '${slot}' is not ${Object.keys(WEAPON_NODES).join('|')}`, 'Fix "slot" (asset-contract §3).');
    const s = await load(where, dir, m.files.model, 'model');
    if (s) {
      weaponNodes.set(m.id, new Set(s.nodes));
      for (const n of [...(WEAPON_NODES[slot] ?? WEAPON_NODES.medium), ...(m.nodes ?? [])]) {
        if (n === 'magazine' && s.nodes.has('load_port')) continue;
        if (!s.nodes.has(n)) report('error', where, `required node '${n}' missing`, 'Add an empty with this exact name in the weapon .blend.');
      }
      budget(where, 'triangles', s.tris, BUDGET.weapon.tris);
      budget(where, 'materials', s.materials, BUDGET.weapon.materials);
      budget(where, 'max texture size', s.maxTexture, BUDGET.weapon.tex, 'px');
      if (m.files.closeUp) {
        const c = await load(where, dir, m.files.closeUp, 'closeUp');
        if (c) {
          for (const n of s.nodes) if (!c.nodes.has(n)) report('error', where, `node '${n}' is missing from the close-up level`, 'Export both levels from the same scene.');
          budget(where, 'close-up triangles', c.tris, BUDGET.weapon.closeTris);
          budget(where, 'close-up materials', c.materials, BUDGET.weapon.materials);
          budget(where, 'close-up max texture size', c.maxTexture, BUDGET.weapon.closeTex, 'px');
        }
      }
      budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(BUDGET.weapon.packageBytes / 1024), ' KB');
      checkClips(m, where, s.animations.size ? s.animations : (m.clips?.length ? new Map() : null));
    }
  } else if (m.type === 'emplacement') {
    const B = BUDGET.emplacement;
    for (const [what, lods] of [['lods', m.files.lods], ['wreck', m.files.wreck]] as const) {
      if (lods?.length !== B.tris.length) report('error', where, `files.${what} needs ${B.tris.length} levels`, 'Run package.py (art/emplacements/_template).');
      for (const [i, lod] of (lods ?? []).entries()) {
        const s = await load(where, dir, lod.file, `${what} ${i}`), at = `${where} ${what} ${i}`;
        if (!s) continue;
        for (const n of new Set(['foot', 'turn', 'tilt', 'muzzle', ...(m.kind === 'sentry' ? [] : ['gunner']), ...(m.nodes ?? [])])) if (!s.nodes.has(n)) report('error', at, `required node '${n}' missing`, 'Name it in emplacement.json (asset-contract §12).');
        budget(at, 'triangles', s.tris, B.tris[i] ?? B.tris[B.tris.length - 1]);
        budget(at, 'materials', s.materials, 1);
        budget(at, 'max texture size', s.maxTexture, B.tex, 'px');
      }
    }
    for (const n of ['turn', 'tilt']) {
      const j = m.joints?.[n];
      if (!j || (!j.continuous && !((j.minDeg ?? 0) < (j.maxDeg ?? 0)))) report('error', where, `joints.${n} has no range`, 'Give minDeg and maxDeg, or continuous.');
    }
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(B.packageBytes / 1024), ' KB');
  } else if (m.type === 'ship') {
    await checkShip(m, where, dir, out.bytes);
  } else if (m.type === 'equipment') {
    const kind = (m as { kind?: string }).kind, rope = kind === 'rope' || kind === 'grapple' ? kind : null;
    await (rope ? checkRope(m, where, dir, rope) : checkEquipment(m, where, dir));
    // A parachute has one harness for each outfit, and a soldier needs only his own: count everything else and the largest of them.
    const own = Object.values(m.wearers ?? {}).flatMap((w) => (w.file && existsSync(join(dir, w.file)) ? [statSync(join(dir, w.file)).size] : []));
    const bytes = out.bytes - own.reduce((a, b) => a + b, 0) + Math.max(0, ...own);
    budget(where, rope ? 'package size' : 'size for one outfit', Math.round(bytes / 1024), Math.round(BUDGET[rope ?? 'equipment'].packageBytes / 1024), ' KB');
  } else if (m.type === 'tree') {
    await checkTree(m, where, dir);
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(BUDGET.tree.packageBytes / 1024), ' KB');
  } else if (m.type === 'plant') {
    await checkPlant(m, where, dir);
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(BUDGET.plant.packageBytes / 1024), ' KB');
  } else if (m.type === 'rock') {
    await checkRock(m, where, dir);
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(BUDGET.rock.packageBytes / 1024), ' KB');
  } else if (m.type === 'building') {
    await checkBuilding(m, where, dir);
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(BUDGET.building.packageBytes / 1024), ' KB');
  } else if (m.type === 'sounds') {
    checkSounds(m, where, dir);
  } else if (m.type === 'effect') {
    checkEffect(m, where, dir);
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(BUDGET.effect.packageBytes / 1024), ' KB');
  } else if (m.type === 'ground') {
    checkGround(m, where, dir);
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(BUDGET.ground.packageBytes / 1024), ' KB');
  } else {
    const B = m.wreck ? BUDGET.wreck : m.vehicleClass === 'attack_helicopter' ? BUDGET.attack_helicopter : m.vehicleClass === 'transport_helicopter' ? BUDGET.transport_helicopter : m.vehicleClass === 'tank' ? BUDGET.tank : m.vehicle?.wheels?.some((w) => w.flat) ? { ...BUDGET.vehicle, tris: BUDGET.vehicle.tris.map((n, i) => n + FLAT_TYRES[i]) } : BUDGET.vehicle, found: GlbStats[] = [];
    if (!m.files.lods?.length) report('error', where, 'files.lods is empty', 'List at least LOD0.');
    for (const lod of m.files.lods ?? []) {
      const s = await load(where, dir, lod.file, `lods[${lod.level}].file`);
      if (!s) continue;
      found.push(s);
      const lw = `${where} ${lod.file}`, at = <T>(a: T[]) => a[Math.min(lod.level, a.length - 1)];
      budget(lw, 'triangles', s.tris, at(B.tris));
      budget(lw, 'materials', s.materials, B.materials);
      budget(lw, 'skin joints', s.maxJoints, B.joints);
      budget(lw, 'max texture size', s.maxTexture, at(B.tex), 'px');
    }
    if (m.wreck) checkWreck(where, m.wreck, found);
    else checkVehicle(where, m, found);
    checkSchemes(where, dir, m, found);
    budget(where, 'package size', Math.round(out.bytes / 1024), Math.round(B.packageBytes / 1024), ' KB');
  }
  if (!m.provenance?.sources?.length) report('warn', where, 'provenance.sources is empty', 'Record where the asset came from (asset-contract §6).');
  return out;
}

/** Two clip files (asset contract §5): each clip is in the file its `file` names and in no other, both have the same bones, and only the first counts as needed before play. */
function checkClipFiles(m: Manifest, where: string, dir: string, first: GlbStats, later: GlbStats | null, out: Checked) {
  const has: Record<string, GlbStats | null> = { animations: first, animationsLater: later }, see = 'asset-contract §5, Two clip files; run stage 09.';
  const listed = new Map((m.clips ?? []).map((c) => [c.name, c.file ?? 'animations']));
  for (const [name, key] of listed) if (!has[key]?.animations.has(name)) report('error', where, `clip '${name}' is not in the file it names, '${key}'`, see);
  for (const k of ANIM_FILES) for (const n of has[k]?.animations.keys() ?? []) if (listed.get(n) !== k) report('error', where, `'${k}' holds clip '${n}', which the manifest ${listed.has(n) ? 'puts in the other file' : 'does not list'}`, see);
  if (!later) return;
  if (first.nodes.size !== later.nodes.size || [...later.nodes].some((n) => !first.nodes.has(n))) report('error', where, 'the two clip files have different skeletons', see);
  for (const [n, t] of later.animations) first.animations.set(n, t);   // from here on, all clips together
  const size = statSync(join(dir, m.files.animationsLater!)).size;
  out.bytes -= size;
  budget(where, 'later clip file', Math.round(size / 1024), Math.round(BUDGET.laterBytes / 1024), ' KB');
}

/** Rappelling rope and grappling hook: every part in every level, the sling's slack shape or the hook's open one, the shared textures, and a place on the body for each wearer. */
async function checkRope(m: Manifest, where: string, dir: string, kind: 'rope' | 'grapple') {
  const hook = kind === 'grapple', see = hook ? 'asset-contract §15; run npm run grapple:export.' : 'asset-contract §14; run npm run rope:export.', B = BUDGET[kind], [shaped, shape, place] = hook ? ['hook', 'open', 'launcher'] as const : ['sling', 'loose', 'clip'] as const;
  for (const k of ['colour', 'normal', 'orm']) {
    const f = m.files.textures?.[k];
    if (!f || !existsSync(join(dir, f))) { report('error', where, `missing texture '${k}'`, see); continue; }
    const head = readFileSync(join(dir, f));
    budget(`${where} ${k}`, 'texture size', Math.max(head.readUInt32LE(20), head.readUInt32LE(24)), B.tex, 'px');
    if (head.readUInt32LE(40) < 2) report('error', where, `texture ${k} has no mip levels`, see);
  }
  for (const k of ['radius', 'length', 'piece', 'short', ...(hook ? [] : ['start'])]) if (!Number.isFinite(m.rope?.[k])) report('error', where, `rope.${k} is not a number`, see);
  if (hook) { for (const k of ['hookLoaded', 'ropeOut'] as const) if (m[k]?.length !== 3 || !m[k]!.every(Number.isFinite)) report('error', where, `${k} needs three numbers`, see); }
  else if (![m.sling?.length, m.sling?.loose, m.sling?.hookFoot].every((x) => Number.isFinite(x)) || m.sling?.clipBow?.length !== 3) report('error', where, 'sling needs length, loose, hookFoot and clipBow', see);
  const root = m.files.model && existsSync(join(dir, m.files.model)) ? (await io.read(join(dir, m.files.model))).getRoot() : null;
  if (!root) report('error', where, `missing file '${m.files.model}'`, see);
  for (const [part, limits] of Object.entries(B.tris)) {
    if (m.parts?.[part]?.length !== limits.length) report('error', where, `parts.${part} needs ${limits.length} levels`, see);
    for (const l of root ? m.parts?.[part] ?? [] : []) {
      const at = `${where} ${l.node}`, mesh = root!.listNodes().find((n) => n.getName() === l.node)?.getMesh(), prims = mesh?.listPrimitives() ?? [], tris = prims.reduce((s, p) => s + (p.getIndices()?.getCount() ?? 0) / 3, 0);
      if (!mesh) { report('error', at, 'node is missing or has no mesh', see); continue; }
      if (tris !== l.triangles) report('error', at, `manifest says ${l.triangles} triangles, the file has ${tris}`, see);
      if (prims.some((p) => !p.getAttribute('COLOR_0') || !p.getAttribute('TEXCOORD_0'))) report('error', at, 'has no vertex colours or no texture coordinates', see);
      if (part === shaped && !((mesh.getExtras().targetNames as string[] | undefined) ?? []).includes(shape)) report('error', at, `shape '${shape}' is missing`, see);
      budget(at, 'triangles', tris, limits[l.level] ?? 0);
      budget(at, 'materials', prims.length, 1);
    }
  }
  if (!Object.keys(m.wearers ?? {}).length) report('error', where, 'wearers is empty', see);
  for (const [who, w] of Object.entries(m.wearers ?? {})) { const p = w[place]; if (!p?.bone || p.position?.length !== 3 || p.quaternion?.length !== 4 || Math.abs(Math.hypot(...p.quaternion) - 1) > 1e-3) report('error', where, `wearer '${who}': ${place} needs a bone, a position and a unit quaternion`, see); }
}

/** Parachute: every level of the canopy with every shape, one harness for each wearer, and the shared textures. */
async function checkEquipment(m: Manifest, where: string, dir: string) {
  const see = 'asset-contract §13; run npm run equipment:export.', B = BUDGET.equipment;
  const place = (p: Place | undefined, what: string) => {
    if (p?.position?.length !== 3 || p?.quaternion?.length !== 4 || Math.abs(Math.hypot(...p.quaternion) - 1) > 1e-3) report('error', where, `${what} needs a position and a unit quaternion`, see);
  };
  const read = async (file: string | undefined) => {
    if (!file || !existsSync(join(dir, file))) { report('error', where, `missing file '${file}'`, see); return null; }
    return (await io.read(join(dir, file))).getRoot();
  };
  const tris = (n: import('@gltf-transform/core').Node) => n.getMesh()?.listPrimitives().reduce((s, p) => s + (p.getIndices()?.getCount() ?? 0) / 3, 0) ?? 0;
  const mesh = (root: import('@gltf-transform/core').Root, name: string, listed: number | undefined, limit: number) => {
    const n = root.listNodes().find((x) => x.getName() === name), at = `${where} ${name}`;
    if (!n?.getMesh()) { report('error', at, 'node is missing or has no mesh', see); return null; }
    if (tris(n) !== listed) report('error', at, `manifest says ${listed} triangles, the file has ${tris(n)}`, see);
    if (n.getMesh()!.listPrimitives().some((p) => !p.getAttribute('COLOR_0') || !p.getAttribute('TEXCOORD_0'))) report('error', at, 'has no vertex colours or no texture coordinates', see);
    budget(at, 'triangles', tris(n), limit);
    budget(at, 'materials', n.getMesh()!.listPrimitives().length, 1);
    return n;
  };
  const textures = { ...m.files.textures, ...Object.fromEntries(Object.entries(m.files.colours ?? {}).map(([k, v]) => [`colour ${k}`, v])) };
  if (!m.files.textures?.normal || !m.files.textures?.orm || !Object.keys(m.files.colours ?? {}).length) report('error', where, 'needs files.textures.normal, files.textures.orm and files.colours', see);
  for (const [k, f] of Object.entries(textures)) {
    if (!existsSync(join(dir, f))) { report('error', where, `missing texture '${k}'`, see); continue; }
    const head = readFileSync(join(dir, f));
    budget(`${where} ${k}`, 'texture size', Math.max(head.readUInt32LE(20), head.readUInt32LE(24)), B.tex, "px");
    if (head.readUInt32LE(40) < 2) report("error", where, `texture ${k} has no mip levels`, see);
  }
  const wing = await read(m.files.canopy), shapes = (m.canopy?.shapes ?? []).filter((x) => x !== 'open');
  if (m.canopy?.lods?.length !== B.canopyTris.length) report('error', where, `canopy.lods needs ${B.canopyTris.length} levels`, see);
  for (const l of wing ? m.canopy?.lods ?? [] : []) {
    const n = mesh(wing!, l.node, l.triangles, B.canopyTris[l.level] ?? 0), has = (n?.getMesh()?.getExtras().targetNames as string[] | undefined) ?? [];
    for (const x of n ? shapes : []) if (!has.includes(x)) report('error', `${where} ${l.node}`, `shape '${x}' is missing`, see);
  }
  if (m.ground) {
    const heap = await read(m.files.ground), fall = m.ground.fall ?? [];
    if (m.ground.lods?.length !== B.groundTris.length) report('error', where, `ground.lods needs ${B.groundTris.length} levels`, see);
    if (!fall.length || fall.some((k, i) => i > 0 && !(k.time > fall[i - 1].time)) || fall.at(-1)!.shape !== null) report('error', where, 'ground.fall needs rising times and must end with shape null (lying)', see);
    for (const l of heap ? m.ground.lods ?? [] : []) {
      const n = mesh(heap!, l.node, l.triangles, B.groundTris[l.level] ?? 0), has = (n?.getMesh()?.getExtras().targetNames as string[] | undefined) ?? [];
      for (const k of n ? fall : []) if (k.shape && !has.includes(k.shape)) report('error', `${where} ${l.node}`, `shape '${k.shape}' is missing`, see);
    }
  }
  if (!Object.keys(m.wearers ?? {}).length) report('error', where, 'wearers is empty', see);
  for (const [who, w] of Object.entries(m.wearers ?? {})) {
    place(w.canopy, `wearer '${who}': canopy`);
    for (const [gun, p] of Object.entries(w.chest?.places ?? {})) place(p, `wearer '${who}': ${gun}`);
    const root = await read(w.file);
    if (!root) continue;
    for (const [key, name] of [['worn', 'harness'], ['empty', 'harness_empty']] as const) for (const [i, limit] of B.harnessTris.entries()) {
      if (mesh(root, `${name}_lod${i}`, w.triangles?.[key]?.[i], limit)?.getSkin() === null) report('error', `${where} ${w.file} ${name}_lod${i}`, 'is not bound to a skeleton', see);
    }
    const nodes = new Set(root.listNodes().map((n) => n.getName()));
    for (const b of [w.canopy?.bone, w.chest?.bone]) if (b && !nodes.has(b)) report('error', `${where} ${w.file}`, `bone '${b}' is missing`, see);
  }
}

/** A parachute fits the characters it was made for: they exist in a tested version, have the bones in the same place, and the guns exist. */
async function checkWearers(m: Manifest, dir: string, all: { path: string; m: Manifest }[]) {
  for (const [who, w] of Object.entries(m.wearers ?? {})) {
    const at = `${m.id} wearer '${who}'`, c = all.find((x) => x.m.id === who && x.m.type === 'character');
    if (!c) { report('error', at, 'names an unknown character', 'Fix the id or add that package.'); continue; }
    if (satisfies(w.versions ?? '', c.m.version) !== true) report('error', at, `the character is ${c.m.version}, outside the tested range '${w.versions}'`, w.clip ? 'Export the rope again (asset-contract §14).' : 'Fit the harness again (asset-contract §13).');
    for (const g of Object.keys(w.chest?.places ?? {})) if (!all.some((x) => x.m.id === g)) report('error', at, `has a place for unknown weapon '${g}'`, 'Fix the id.');
    const theirs = c.m.files.lods?.[0]?.file, mine = join(dir, w.file ?? '');
    if (!theirs || !existsSync(join(dirname(c.path), theirs)) || !w.file || !existsSync(mine)) continue;
    const bones = new Map((await io.read(join(dirname(c.path), theirs))).getRoot().listNodes().map((n) => [n.getName(), n.getWorldMatrix()]));
    for (const j of (await io.read(mine)).getRoot().listSkins().flatMap((s) => s.listJoints())) {
      const b = bones.get(j.getName()), own = j.getWorldMatrix();
      if (!b || b.some((v, i) => Math.abs(v - own[i]) > 1e-3)) report('error', at, `bone '${j.getName()}' is not where the character has it`, 'Fit the harness again (asset-contract §13).');
    }
  }
}

/** Paint schemes: one default (the maps inside the LODs); every other scheme brings files for materials all LODs have. */
function checkSchemes(where: string, dir: string, m: Manifest, lods: GlbStats[]) {
  const list = m.files.paintSchemes ?? [];
  if (list.length && list.filter((x) => x.default).length !== 1) report('error', where, 'files.paintSchemes needs exactly one default scheme', 'Mark the scheme the LOD files carry with "default": true.');
  for (const x of list) {
    if (!x.default && !Object.keys(x.baseColor ?? {}).length) report('error', where, `paint scheme '${x.name}' has no baseColor files`, 'asset-contract §10.');
    for (const [mat, file] of Object.entries(x.baseColor ?? {})) {
      if (!existsSync(join(dir, file))) report('error', where, `paint scheme '${x.name}': missing file '${file}'`, 'Re-run the export stage.');
      lods.forEach((l, i) => { if (i < 2 && !l.materialNames.has(mat)) report('error', where, `paint scheme '${x.name}' names material '${mat}' that LOD${i} lacks`, 'Material names match across LODs.'); });
    }
  }
}

/** Wreck record: both resting poses, and loose parts with a bone in every LOD, a mass and a box. */
function checkWreck(where: string, w: WreckRecord, lods: GlbStats[]) {
  const nums = (a: number[] | undefined, n: number) => a?.length === n && a.every(Number.isFinite);
  for (const k of ['whole', 'partsGone']) {
    const p = w.settle?.[k];
    if (!nums(p?.position, 3) || !nums(p?.quaternion, 4) || Math.abs(Math.hypot(...p!.quaternion) - 1) > 1e-3) report('error', where, `wreck.settle.${k} needs a position and a unit quaternion`, 'asset-contract §10; re-run the export stage.');
  }
  if (!w.loose?.length) report('error', where, 'wreck.loose is empty', 'List the parts the game may throw.');
  for (const p of w.loose ?? []) {
    if (!(p.massKg > 0) || !nums(p.box?.centre, 3) || !nums(p.box?.size, 3) || p.box.size.some((x) => !(x > 0))) report('error', where, `loose part '${p.bone}' needs massKg and a box with centre and size`, 'asset-contract §10.');
    lods.forEach((l, i) => { if (!l.nodes.has(p.bone)) report('error', `${where} LOD${i}`, `wreck.loose names missing node '${p.bone}'`, 'Every LOD shares the rig.'); });
  }
}

/** Vehicle record: every bone it names exists in each LOD, and its numbers can be played. */
function checkVehicle(where: string, m: Manifest, lods: GlbStats[]) {
  const v = m.vehicle;
  if (!v) {
    report('error', where, 'vehicle record is missing', 'Add "vehicle" (asset-contract §10); re-run the export stage.');
    return;
  }
  const s = v.suspension, bones = new Map<string, string>();
  const name = (n: string | null | undefined, from: string) => { if (n) bones.set(n, from); };
  name(v.body ?? 'body', 'body');
  const tank = m.vehicleClass === 'tank';
  if (tank) {
    if (v.tracks?.length !== 2) report('error', where, 'a tank needs two tracks', 'asset-contract §10, Tanks.');
    for (const t of v.tracks ?? []) {
      for (const b of [t.sprocket, t.idler, ...(t.wheels ?? []).flatMap((w) => [w.wheel, w.arm, w.track])]) name(b, `tracks.${t.roll}`);
      if (!(t.pitch > 0 && t.links > 0 && t.teeth > 0 && t.idlerRadius > 0) || !t.wheels?.length || t.wheels.some((w) => !(w.radius > 0) || w.centre?.length !== 3)) report('error', where, `track '${t.roll}' needs pitch, links, teeth, idlerRadius and wheels with radius and centre`, 'asset-contract §10, Tanks.');
      if (lods[0] && !lods[0].morphs.has(t.roll)) report('error', `${where} LOD0`, `shape key '${t.roll}' is missing`, 'Export the tracks with their shape keys.');
    }
    name(v.gun?.bone, 'gun'); name(v.gun?.muzzle, 'gun');
    if (!(v.gun && v.gun.recoil > 0)) report('error', where, 'vehicle.gun needs a bone, a muzzle and a recoil above 0', 'asset-contract §10, Tanks.');
    if (v.seats?.filter((x) => x.controls).length !== 1) report('error', where, 'exactly one seat must have controls: true', 'Mark the seat that drives.');
  }
  for (const b of v.breakable ?? []) {
    name(b.bone, 'breakable');
    if (!(b.massKg > 0) || b.box?.centre?.length !== 3 || b.box?.size?.length !== 3) report('error', where, `breakable part '${b.bone}' needs massKg and a box`, 'asset-contract §10.');
  }
  const boat = v.boat;
  if (boat) {
    if (!(boat.waterline >= 0)) report('error', where, 'boat.waterline must be 0 or more', 'Metres above the root: asset-contract §10, Boats.');
    if (!boat.jets?.length) report('error', where, 'boat.jets is empty', 'List every water jet.');
    for (const j of boat.jets ?? []) {
      name(j.nozzle, 'boat.jets'); name(j.bucket, 'boat.jets'); name(j.outlet, 'boat.jets');
      if (!(j.yawDeg > 0 && j.bucketDeg > 0)) report('error', where, `jet '${j.nozzle}' needs yawDeg and bucketDeg above 0`, 'asset-contract §10, Boats.');
    }
    for (const d of boat.dry ?? []) if (!(d.half > 0) || !(d.profile?.length >= 3) || d.profile.some((p) => p.length !== 2)) report('error', where, 'boat.dry needs half above 0 and a profile of at least 3 [z, y] points', 'asset-contract §10, Boats.');
  }
  if (!tank && !boat && !v.wheels?.length) report('error', where, 'vehicle.wheels is empty', 'List every road wheel.');
  for (const w of v.wheels ?? []) {
    for (const b of [w.wheel, w.upright, w.carrier, w.armLower, w.armUpper, w.arm, w.caster, w.tyre, w.flat]) name(b, `wheels.${w.name}`);
    if ((w.tyre || w.flat) && !(w.tyre && w.flat && w.radius > w.flatRadius! && w.flatRadius! > w.rimRadius! && w.rimRadius! > 0)) report('error', where, `wheel '${w.name}' needs tyre, flat, flatRadius and rimRadius together, each smaller than the one before`, 'asset-contract §10.');
    if (!(w.radius > 0) || w.centre?.length !== 3) report('error', where, `wheel '${w.name}' needs a radius and a centre`, 'Metres, glTF axes.');
    else if (Math.abs(w.centre[1] - w.radius) > 0.005) report('error', where, `wheel '${w.name}' does not stand on the ground (centre ${w.centre[1]}, radius ${w.radius})`, 'At rest the wheel centre is one radius above the origin plane.');
  }
  for (const l of v.links ?? []) { name(l.bone, 'links'); name(l.target, 'links'); }
  for (const p of v.propshafts ?? []) name(p.bone, 'propshafts');
  for (const j of v.joints ?? []) {
    name(j.bone, 'joints');
    if (!j.continuous && !(j.minDeg! <= 0 && j.maxDeg! >= 0 && j.minDeg! < j.maxDeg!)) report('error', where, `joint '${j.bone}' has limits ${j.minDeg}..${j.maxDeg}`, 'Limits enclose the rest angle 0.');
    if (Math.abs(Math.hypot(...(j.axis ?? [])) - 1) > 1e-3) report('error', where, `joint '${j.bone}' axis is not a unit vector`, 'Use e.g. [0, 1, 0].');
  }
  for (const j of v.slides ?? []) {
    name(j.bone, 'slides');
    if (!(j.min <= 0 && j.max >= 0 && j.min < j.max)) report('error', where, `slide '${j.bone}' has limits ${j.min}..${j.max}`, 'Limits in metres enclose the rest place 0.');
    if (Math.abs(Math.hypot(...(j.axis ?? [])) - 1) > 1e-3) report('error', where, `slide '${j.bone}' axis is not a unit vector`, 'Use e.g. [0, 0, -1].');
  }
  for (const x of v.secondary ?? []) {
    for (const b of x.bones) name(b, 'secondary');
    if (x.weights && x.weights.length !== x.bones.length) report('error', where, `secondary '${x.bones[0]}' has ${x.weights.length} weights for ${x.bones.length} bones`, 'One weight per bone.');
    if (!(x.hz > 0 && x.damping > 0 && x.leverM > 0)) report('error', where, `secondary '${x.bones[0]}' needs hz, damping and leverM above 0`, 'asset-contract §10.');
  }
  for (const x of v.seats ?? []) { name(x.node, 'seats'); name(x.door, 'seats'); name(x.entry, 'seats'); name(x.eye, 'seats'); }
  if (v.rotors?.length && v.seats?.filter((x) => x.controls).length !== 1) report('error', where, 'exactly one seat must have controls: true', 'Mark the seat that flies.');
  for (const c of v.collision ?? []) {
    name(c.bone, 'collision');
    if (c.centre?.length !== 3 || c.size?.length !== 3 || !c.size.every((x) => x > 0)) report('error', where, `collision box '${c.name}' needs a centre and a size above 0`, 'Metres, glTF axes.');
  }
  if (!v.seats?.length) report('warn', where, 'vehicle has no seats', 'List the seats characters can use.');
  for (const r of v.rotors ?? []) {
    for (const b of [r.bone, r.blur, r.tilt, ...(r.blades ?? [])]) name(b, 'rotors');
    if (!r.blur || !r.blades?.length) report('error', where, `rotor '${r.bone}' needs blades and a blur bone`, 'asset-contract §10, Helicopters.');
    if (!(r.rpm > 0 && r.radius > 0) || Math.abs(Math.hypot(...(r.axis ?? [])) - 1) > 1e-3) report('error', where, `rotor '${r.bone}' needs rpm and radius above 0 and a unit axis`, 'asset-contract §10, Helicopters.');
  }
  if (!s && v.rotors?.length) { /* aircraft: the landing gear are plain joints */ }
  else if (!s && boat && !v.wheels?.length) { /* only floats */ }
  else if (!s) report('error', where, 'vehicle.suspension is missing', 'asset-contract §10.');
  else if (tank) { if (!(s.bump > 0 && s.droop > 0 && s.armLength! > 0)) report('error', where, 'a tank\'s suspension needs bump, droop and armLength', 'asset-contract §10, Tanks.'); }
  else if (s.type === 'strut') {
    name(s.steering?.wheel, 'steering');
    if (!(s.bump > 0 && s.droop > 0 && s.retract! >= s.bump)) report('error', where, 'a strut suspension needs bump, droop and retract, and retract at least bump', 'asset-contract §10, Boats.');
    for (const w of v.wheels ?? []) if (!w.carrier || Math.abs(w.steerSign ?? 0) !== 1) report('error', where, `wheel '${w.name}' needs a carrier and steerSign 1 or -1`, 'asset-contract §10, Boats.');
  } else {
    name(s.steering?.rack, 'steering'); name(s.steering?.wheel, 'steering');
    const t = s.kinematics?.travel ?? [];
    if (t.length < 2 || t.some((x, i) => i > 0 && x <= t[i - 1])) report('error', where, 'suspension.kinematics.travel must rise', 'Re-run the kinematics table.');
    else if (Math.abs(t[0] + s.droop) > 1e-3 || Math.abs(t[t.length - 1] - s.bump) > 1e-3) report('error', where, 'suspension.kinematics does not cover droop to bump', 'Re-run the kinematics table.');
    for (const [k, col] of Object.entries(s.kinematics ?? {})) {
      if (col.length !== t.length || col.some((x) => !Number.isFinite(x))) report('error', where, `suspension.kinematics.${k} does not match travel`, 'Every column has one finite value per travel sample.');
    }
  }
  for (const n of m.nodes ?? []) name(n, 'nodes');
  lods.forEach((l, i) => { for (const [b, from] of bones) if (!l.nodes.has(b)) report('error', `${where} LOD${i}`, `${from} names missing node '${b}'`, 'Fix the bone name; every LOD shares the rig.'); });
}

function isBone(name: string) {
  return /^(root|pelvis|spine_|neck_|head$|clavicle_|upperarm|lowerarm|hand_|thumb_|index_|middle_|ring_|pinky_|thigh|calf_|foot_|ball_|helper_|socket_)/.test(name);
}

async function main() {
  const files = findManifests();
  const manifests: { path: string; m: Manifest }[] = [];
  for (const path of files) {
    try {
      manifests.push({ path, m: JSON.parse(readFileSync(path, 'utf8')) });
    } catch (e) {
      report('error', relative(root, path), `invalid JSON: ${(e as Error).message}`, 'Fix the JSON syntax.');
    }
  }
  const ids = new Map<string, string>();
  const wellFormed = new Set<string>();
  for (const { path, m } of manifests) {
    const rel = relative(root, path);
    // Duplicate IDs are reported even when the manifest has other shape errors.
    if (typeof m.id === 'string') {
      if (ids.has(m.id)) report('error', rel, `duplicate id '${m.id}' (also in ${ids.get(m.id)})`, 'Asset IDs must be unique across the repo.');
      else ids.set(m.id, rel);
    }
    if (checkShape(m, rel)) wellFormed.add(path);
  }
  const checked = new Map<string, Checked>();
  for (const { path, m } of manifests) {
    if (!wellFormed.has(path)) continue;
    checked.set(m.id, await validatePackage(path, m));
  }
  for (const { path, m } of manifests) {
    if (m.wreck && !manifests.some((x) => x.m.id === m.wreck!.of && x.m.type === 'vehicle' && !x.m.wreck)) report('error', relative(root, path), `wreck.of names unknown vehicle '${m.wreck.of}'`, 'Name the intact vehicle package.');
  }
  for (const { path, m } of manifests) if (m.type === 'equipment' && wellFormed.has(path)) await checkWearers(m, dirname(path), manifests);
  const byId = (id: string) => manifests.find((x) => x.m.id === id && wellFormed.has(x.path))?.m;
  for (const { path, m } of manifests) {
    if (!wellFormed.has(path)) continue;
    // A character's animation package: present, in range, same body class, skeleton covered.
    let clipSource: Manifest = m;
    if (m.type === 'character' && m.animations && typeof m.animations.id === 'string') {
      const at = `${m.id} animations`;
      const a = byId(m.animations.id);
      if (!a || a.type !== 'animations') report('error', at, `names unknown animation package '${m.animations.id}'`, 'Export the body class reference character (stage 09) or fix the id.');
      else {
        clipSource = a;
        const ok = satisfies(m.animations.versions, a.version);
        if (ok === false) report('error', at, `'${a.id}' is ${a.version}, outside '${m.animations.versions}'`, 'Re-test the character with that clip set and update versions (asset-contract §2).');
        else if (ok === null) report('warn', at, `version range '${m.animations.versions}' is not checked`, 'Use an exact version or ^x.y.z.');
        if (m.bodyClass && a.bodyClass && m.bodyClass !== a.bodyClass) report('error', at, `body class '${m.bodyClass}' differs from the clips' '${a.bodyClass}'`, 'Use the animation package of the character\'s body class.');
        const lod0 = checked.get(m.id)?.lod0, anims = checked.get(a.id)?.anims;
        if (lod0 && anims) {
          for (const n of anims.nodes) if (isBone(n) && !lod0.nodes.has(n)) report('error', at, `animation file targets bone '${n}' that LOD0 lacks`, 'Characters of a body class share its skeleton; rebuild from the template.');
        }
        const total = (checked.get(m.id)?.bytes ?? 0) + (checked.get(a.id)?.bytes ?? 0);
        budget(m.id, 'first download (character + first clip file)', Math.round(total / 1024), Math.round(BUDGET.character.packageBytes / 1024), ' KB');
      }
    }
    for (const [i, p] of (m.pairings ?? []).entries()) {
      if (!ids.has(p.with)) report('error', `${m.id} pairings[${i}]`, `pairs with unknown asset '${p.with}'`, 'Fix the id or add that package.');
      else if (p.versions) {
        const other = manifests.find((x) => x.m.id === p.with)?.m;
        const ok = other ? satisfies(p.versions, other.version) : null;
        if (ok === false) report('error', `${m.id} pairings[${i}]`, `'${p.with}' is ${other!.version}, outside the tested range '${p.versions}'`,
          'Re-test the pairing and update its versions, or restore a compatible package version (asset-contract §2).');
        else if (ok === null && other) report('warn', `${m.id} pairings[${i}]`, `version range '${p.versions}' is not checked`, 'Use an exact version or ^x.y.z.');
      }
      if (p.handNode && weaponNodes.has(p.with) && !weaponNodes.get(p.with)!.has(p.handNode)) report('error', `${m.id} pairings[${i}]`, `handNode '${p.handNode}' is not a node of '${p.with}'`, 'Fix the name (asset-contract §3, Tools).');
      for (const c of p.clips ?? []) {
        if (!(clipSource.clips ?? []).some((k) => k.name === c)) report('error', `${m.id} pairings[${i}]`, `references clip '${c}' that ${clipSource === m ? 'the package' : clipSource.id} does not list`, 'Add the clip or fix the name.');
        const has = weaponNodes.get(p.with);
        for (const n of Object.keys((clipSource.clips ?? []).find((k) => k.name === c)?.nodeTracks ?? {})) {
          if (has && !has.has(n)) report('error', `${m.id} pairings[${i}]`, `clip '${c}' plays with '${p.with}', which has no node '${n}'`, 'Fix nodeTracks or the weapon (asset-contract §6).');
        }
      }
    }
  }

  const errors = issues.filter((i) => i.level === 'error' || (strict && i.level === 'warn'));
  for (const i of issues) {
    const tag = i.level === 'error' ? '\x1b[31mERROR\x1b[0m' : '\x1b[33mWARN \x1b[0m';
    console.log(`${tag} ${i.where}: ${i.msg}${i.fix ? `\n       → ${i.fix}` : ''}`);
  }
  console.log(`\n${manifests.length} package(s) checked · ${issues.filter((i) => i.level === 'error').length} error(s) · ${issues.filter((i) => i.level === 'warn').length} warning(s)${strict ? ' · strict' : ''}`);
  if (!manifests.length) console.log('No manifests found under art/*/*/export/.');
  process.exit(errors.length ? 1 : 0);
}

main();
