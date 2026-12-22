/** Discover runtime packages (art/<category>/<name>/export/) at build time. */

export interface Marker { name: string; time: number }
export interface ClipInfo { name: string; loop?: boolean; referenceSpeed?: number; markers?: Marker[] }
export interface Manifest {
  manifestVersion: number;
  id: string;
  type: 'character' | 'weapon' | 'vehicle';
  /** Weapon loadout slot (asset contract §3); a weapon without one is medium. */
  slot?: 'heavy' | 'medium' | 'light' | 'grenade' | 'tool';
  version: string;
  files: { lods?: { level: number; file: string; screenHeightMin?: number }[]; animations?: string; model?: string };
  skeleton?: { root: string; boneCount?: number };
  sockets?: string[];
  nodes?: string[];
  clips?: ClipInfo[];
  hitRegions?: Record<string, string[]>;
  /** Mesh nodes the game hides at spawn (e.g. the bare-head hair variant). */
  defaultHidden?: string[];
  /** Gear the game can remove in play; the worn copy is toggled by node visibility. */
  removable?: { node: string; bone: string; socket?: string; hairWhenWorn?: string; hairWhenRemoved?: string }[];
  /** Tested pairings (asset contract §3 and §6): which clips play with which item. */
  pairings?: { with: string; versions?: string; slot?: string; stowSockets?: string[]; handSocket?: string; clips?: string[] }[];
}

export interface Package {
  manifest: Manifest;
  /** Resolve a file named in the manifest to a served URL, or undefined if it was not exported. */
  url(file: string | undefined): string | undefined;
}

const manifests = import.meta.glob('../../art/*/*/export/manifest.json', { eager: true, import: 'default' }) as Record<string, Manifest>;
const glbs = import.meta.glob('../../art/*/*/export/*.glb', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;

export const packages: Package[] = Object.entries(manifests)
  .map(([path, manifest]) => {
    const dir = path.slice(0, path.lastIndexOf('/') + 1);
    return { manifest, url: (file: string | undefined) => (file ? glbs[dir + file] : undefined) };
  })
  .sort((a, b) => a.manifest.id.localeCompare(b.manifest.id));
