// Early package for the game: the untextured build as one level, before textures and detail levels exist.
// Usage: node preview.mjs <asset dir>   (after build.sh; writes export/<name>_lod0.glb and export/manifest.json)
import { execFileSync } from 'node:child_process';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, join, resolve } from 'node:path';

const dir = resolve(process.argv[2]), name = basename(dir), repo = resolve(dir, '../../..');
const spec = JSON.parse(readFileSync(join(dir, 'vehicle.json'), 'utf8'));
if (!spec.version.includes('-preview')) throw new Error(`version ${spec.version} is not a preview: use package.sh`);
mkdirSync(join(dir, 'export'), { recursive: true });
execFileSync(process.execPath, [join(repo, 'node_modules/tsx/dist/cli.mjs'), 'scripts/optimize.ts', join(dir, 'source', `${name}_raw.glb`), join(dir, 'export', `${name}_lod0.glb`)], { cwd: repo, stdio: 'inherit' });
const { version, triangles, vehicleClass, ...m } = JSON.parse(readFileSync(join(dir, 'source/manifest_base.json'), 'utf8'));
const template = JSON.parse(readFileSync(new URL('../template.json', import.meta.url), 'utf8'));
writeFileSync(join(dir, 'export/manifest.json'), JSON.stringify({
  ...m, version: spec.version, vehicleClass, template: `${template.id}@${template.version}`,
  files: { lods: [{ level: 0, file: `${name}_lod0.glb` }] }, triangles: [triangles],
  provenance: { sources: [`Authored in this repo by script (art/vehicles/${name}/scripts)`], license: 'Project-owned' },
}, null, 2) + '\n');
console.log(`[preview] ${m.id} ${spec.version}, ${triangles} triangles`);
