/**
 * Publish runtime packages as versioned, portable release folders.
 *
 *   npm run publish:packages                 # every package under art/*\/*\/export/
 *   npm run publish:packages -- <id> [<id>]  # only these package ids
 *
 * For each package: runs the validator in strict mode, then copies manifest.json, every file
 * the manifest lists, any file a GLB references by URI, the asset contract and the integration guide into
 *   release/packages/<id>/<version>/
 * and updates release/index.json (versions and latest per id). A published version is never
 * changed: publishing the same version with different bytes fails and asks for a version bump.
 */
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const REPO = join(dirname(fileURLToPath(import.meta.url)), '..');
const RELEASE = join(REPO, 'release');
const only = process.argv.slice(2).filter((a) => !a.startsWith('--'));

interface Manifest {
  id: string; version: string; type: string;
  wearers?: Record<string, { file: string }>;
  formats?: string[];
  sounds?: Record<string, { files?: string[] }>;
  files: { lods?: { file: string }[]; animations?: string; animationsLater?: string; ragdoll?: string; model?: string; closeUp?: string; [k: string]: unknown };
}

const sha = (p: string) => createHash('sha256').update(readFileSync(p)).digest('hex');

function packageDirs(): string[] {
  const out: string[] = [];
  for (const kind of readdirSync(join(REPO, 'art'))) {
    const kdir = join(REPO, 'art', kind);
    if (!statSync(kdir).isDirectory()) continue;
    for (const name of readdirSync(kdir)) {
      const exp = join(kdir, name, 'export');
      if (existsSync(join(exp, 'manifest.json'))) out.push(exp);
    }
  }
  return out;
}

/** External files a GLB points at (images or buffers with a relative uri). */
function glbUris(path: string): string[] {
  const b = readFileSync(path);
  if (b.readUInt32LE(0) !== 0x46546c67) return [];
  const len = b.readUInt32LE(12);
  const json = JSON.parse(b.subarray(20, 20 + len).toString('utf8'));
  return [...(json.images ?? []), ...(json.buffers ?? [])]
    .map((x: { uri?: string }) => x.uri)
    .filter((u: string | undefined): u is string => !!u && !u.startsWith('data:'));
}

function listedFiles(m: Manifest): string[] {
  const f = m.files;
  const sounds = Object.values(m.sounds ?? {}).flatMap((s) => (s.files ?? []).flatMap((n) => (m.formats ?? []).map((x) => `${n}.${x}`)));
  const worn = m.type === 'equipment' && !f.canopy ? Object.values(f.textures as Record<string, string>) : m.type === 'equipment' ? [f.canopy as string, ...Object.values(f.textures as Record<string, string>), ...Object.values(f.colours as Record<string, string>), ...Object.values(m.wearers ?? {}).map((w) => w.file)] : [];
  return [...sounds, ...worn, ...(f.lods ?? []).map((l) => l.file), ...((f.paintSchemes ?? []) as { baseColor?: Record<string, string> }[]).flatMap((x) => Object.values(x.baseColor ?? {})), f.walk as string | undefined, ...(m.type === 'ship' ? Object.values((f.textures ?? {}) as Record<string, string>) : []), f.animations, f.animationsLater, f.ragdoll, f.model, f.closeUp, ...(m.type === 'building' ? [f.table, f.leaves, f.windowBreak, ...Object.values(f.textures as Record<string, string>)] as string[] : [])].filter((x): x is string => !!x);
}

const v = spawnSync(process.execPath, ['--import', 'tsx', join(REPO, 'scripts/validate.ts'), '--strict'], { cwd: REPO, encoding: 'utf8' });
process.stdout.write(v.stdout);
if (v.status !== 0) {
  console.error(v.stderr);
  console.error('publish: the validator failed in strict mode; nothing was published.');
  process.exit(1);
}

const indexPath = join(RELEASE, 'index.json');
const index: { packages: Record<string, { versions: string[]; latest: string; type: string }> } =
  existsSync(indexPath) ? JSON.parse(readFileSync(indexPath, 'utf8')) : { packages: {} };
const semverKey = (s: string) => s.split('.').map((n) => n.padStart(6, '0')).join('.');
let failed = false;

for (const dir of packageDirs()) {
  const m = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8')) as Manifest;
  if (only.length && !only.includes(m.id)) continue;
  const files = new Set(['manifest.json', ...listedFiles(m)]);
  for (const f of [...files]) if (f.endsWith('.glb')) glbUris(join(dir, f)).forEach((u) => files.add(u));
  const dest = join(RELEASE, 'packages', m.id, m.version);
  const changed = [...files].filter((f) => existsSync(join(dest, f)) && sha(join(dest, f)) !== sha(join(dir, f)));
  if (changed.length) {
    console.error(`publish: ${m.id}@${m.version} is already published with different ${changed.join(', ')}. Bump the version in the export stage and publish again.`);
    failed = true;
    continue;
  }
  mkdirSync(dest, { recursive: true });
  const sums: Record<string, string> = {};
  for (const f of files) {
    const src = join(dir, f);
    if (!existsSync(src)) {
      console.error(`publish: ${m.id}: ${f} is referenced but missing in ${relative(REPO, dir)}.`);
      failed = true;
      continue;
    }
    mkdirSync(dirname(join(dest, f)), { recursive: true });
    copyFileSync(src, join(dest, f));
    sums[f] = sha(src);
  }
  copyFileSync(join(REPO, 'docs/asset-contract.md'), join(dest, 'asset-contract.md'));
  copyFileSync(join(REPO, 'docs/integration-guide.md'), join(dest, 'integration-guide.md'));
  writeFileSync(join(dest, 'SHA256SUMS'), Object.entries(sums).map(([f, h]) => `${h}  ${f}`).join('\n') + '\n');
  const e = index.packages[m.id] ?? { versions: [], latest: m.version, type: m.type };
  if (!e.versions.includes(m.version)) e.versions.push(m.version);
  e.versions.sort((a, b) => semverKey(a).localeCompare(semverKey(b)));
  e.latest = e.versions[e.versions.length - 1];
  e.type = m.type;
  index.packages[m.id] = e;
  const kb = Math.round([...files].reduce((s, f) => s + (existsSync(join(dest, f)) ? statSync(join(dest, f)).size : 0), 0) / 1024);
  console.log(`published ${m.id}@${m.version} → ${relative(REPO, dest)} (${files.size} files, ${kb} KB)`);
}

mkdirSync(RELEASE, { recursive: true });
writeFileSync(indexPath, JSON.stringify(index, null, 2) + '\n');
if (failed) process.exit(1);
