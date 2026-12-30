/** Discover runtime packages (art/<category>/<name>/export/) at build time. */

export interface Marker { name: string; time: number }
export interface ClipInfo {
  name: string; /** The key in `files` of the clip file it is in (asset contract §5). */ file?: string; loop?: boolean; referenceSpeed?: number; /** Swimming: height of the water's surface over the root, m. */ surface?: number; /** The way of his root over the clip: [s, forward, left, up m, turn deg]. */ rootPath?: { keys: number[][] }; /** The edge he climbs: over the surface and ahead of his root, m. */ edge?: { height: number; ahead: number }; /** What the game turns him about under water. */ pivot?: number[]; markers?: Marker[];
  /** Additive clip: play as the difference from `referenceFrame` (asset contract §6). */
  additive?: boolean; referenceFrame?: number;
  /** Turn in place: rotate the entity by this many degrees (+ = left, about +Y) when the clip ends. */
  turnDeg?: number;
  holdLastFrame?: boolean;
  /** Traversal clip: how far the body ends from where it started (the root stays): move the entity. */
  travel?: { forward: number; left: number; up: number };
  /** Traversal clip: the fixture it was authored against and its reference dimensions. */
  traversal?: { fixture: string; obstacleHeight?: number; obstacleDepth?: number; entryDistance?: number;
                exitDistance?: number; approachSpeed?: number; hand?: string | null; leadLeg?: string };
  /** Stair clip (contract section 8): step size it was authored for; start it at entryDistance from the first riser. */
  stairs?: { rise: number; going: number; stepsPerCycle: number; entryDistance?: number };
  /** In-place locomotion: the direction the entity moves at referenceSpeed (missing = forward). */
  moveDirection?: 'forward' | 'backward' | 'left' | 'right';
  /** Clip that starts from a ragdoll: the pose it starts in, and the blend from the ragdoll pose in seconds. */
  startPose?: string; blendIn?: number;
  /** Vehicle clip (contract section 6): where it starts and ends on the vehicle, and the door's opening angle over time. */
  vehicle?: { class: string; seat: string; door?: string; doorTrack?: [number, number][];
              holds?: { hand: 'l' | 'r'; point: string; from: number; to: number }[];
              start: VehiclePlace; end?: VehiclePlace };
  /** Weapon clip: how the weapon's own parts move, [seconds, value] eased between (contract §6, moving parts of a weapon). */
  nodeTracks?: Record<string, NodeTrack>;
  /** Weapon clip: a part that a hand holds between two times, with its place in that hand's socket. */
  /** Taking an item from the leg or putting it back: how it lies in socket_hand_l at its full size (contract section 3, Tools). */
  held?: { position: number[]; quaternion: number[] };
  handItem?: { node: string; socket: string; from: number; to: number; position: number[]; quaternion: number[] };
}
export interface NodeTrack { along?: [number, number][]; up?: [number, number][]; turnDeg?: [number, number][]; visible?: [number, number][] }
export interface VehiclePlace { node?: string; fwdUpLeft?: [number, number, number]; headingDeg: number }
/** Draft ragdoll profile (asset contract §6): shapes in bone-local frames, joint limits in degrees. */
export interface Ragdoll {
  bodies: { name: string; bone: string; mass: number; shape: 'box' | 'capsule'; center: number[];
            halfExtents?: number[]; radius?: number; halfHeight?: number }[];
  joints: { child: string; parent: string; type: 'ball' | 'hinge'; limitsDeg: Record<'x' | 'y' | 'z', number[]> }[];
}
export interface StowFit { position: number[]; quaternion: number[] }
export interface Manifest {
  manifestVersion: number;
  id: string;
  type: 'character' | 'weapon' | 'vehicle' | 'animations' | 'emplacement';
  /** Character: its body class's animation package (contract 0.9), which holds the clips and clip info. */
  animations?: { id: string; versions: string };
  bodyClass?: string;
  /** Template that built the package, e.g. "humanoid_base@1.2.0". */
  template?: string;
  /** Weapon: measures, for example the rounds a tube holds. */
  referenceDimensions?: { tubeRounds?: number };
  /** Weapon loadout slot (asset contract §3); a weapon without one is medium. */
  slot?: 'heavy' | 'medium' | 'light' | 'grenade' | 'tool' | 'pack' | 'mount';
  /** What a tool is for: repair, detonator or charge (asset contract section 3, Tools). */
  use?: string;
  /** Character: how each long gun lies in its stow socket (asset contract §3); `over`: with that gun under the launcher. */
  stowFit?: Record<string, StowFit & { over?: Record<string, StowFit> }>;
  version: string;
  files: { lods?: { level: number; file: string; screenHeightMin?: number }[]; animations?: string; animationsLater?: string; model?: string; closeUp?: string; ragdoll?: string };
  skeleton?: { root: string; boneCount?: number };
  sockets?: string[];
  /** Character: what his class carries on his body, by item id, and on which sockets (asset contract section 3). */
  carries?: Record<string, string[]>;
  nodes?: string[];
  clips?: ClipInfo[];
  hitRegions?: Record<string, string[]>;
  /** Mesh nodes the game hides at spawn (e.g. the bare-head hair variant). */
  defaultHidden?: string[];
  /** Gear the game can remove in play; the worn copy is toggled by node visibility. */
  removable?: { node: string; bone: string; socket?: string; hairWhenWorn?: string; hairWhenRemoved?: string }[];
  /** Tested pairings (asset contract §3 and §6): which clips play with which item. */
  pairings?: { with: string; versions?: string; slot?: string; stowSockets?: string[]; handSocket?: string; handNode?: string; clips?: string[] }[];
}

export interface Package {
  manifest: Manifest;
  /** Resolve a file named in the manifest to a served URL, or undefined if it was not exported. */
  url(file: string | undefined): string | undefined;
  /** A JSON side file named in the manifest (e.g. the ragdoll profile), or undefined. */
  json<T>(file: string | undefined): T | undefined;
}

const manifests = import.meta.glob('../../art/*/*/export/manifest.json', { eager: true, import: 'default' }) as Record<string, Manifest>;
const glbs = import.meta.glob('../../art/*/*/export/*.{glb,ktx2}', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;
const sideJson = import.meta.glob('../../art/*/*/export/*_ragdoll.json', { eager: true, import: 'default' }) as Record<string, unknown>;

export const packages: Package[] = Object.entries(manifests)
  .filter(([, manifest]) => (manifest.type as string) !== 'sounds') // nothing to show in a 3D view
  .map(([path, manifest]) => {
    const dir = path.slice(0, path.lastIndexOf('/') + 1);
    return {
      manifest,
      url: (file: string | undefined) => (file ? glbs[dir + file] : undefined),
      json: <T>(file: string | undefined) => (file ? (sideJson[dir + file] as T | undefined) : undefined),
    };
  })
  .sort((a, b) => a.manifest.id.localeCompare(b.manifest.id));

/** The animation package a character names (contract 0.9), if it is in the repo. */
export function animationPackageOf(m: Manifest): Package | undefined {
  return m.animations ? packages.find((p) => p.manifest.id === m.animations!.id && p.manifest.type === 'animations') : undefined;
}

/** Every clip file of an animation package, the one needed before play first (asset contract §5, "Two clip files"). */
export const clipUrls = (p: Package) => [p.manifest.files.animations, p.manifest.files.animationsLater].filter((f): f is string => !!f).map((f) => {
  const url = p.url(f);
  if (!url) throw new Error(`${p.manifest.id}: animation file '${f}' is missing.`);
  return url;
});
