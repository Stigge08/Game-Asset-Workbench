/**
 * Delete superseded review renders: keep the newest image of each stage and view, and every report.
 *
 *   npm run renders:prune                     # dry run over every art/<category>/<asset>/renders/
 *   npm run renders:prune -- <asset> [...]    # only these assets (folder names)
 *   npm run renders:prune -- --apply          # delete
 *
 * A stage render is named <pass>_<view>.png. The pass names its stage: "03f" and "03e" are passes of
 * stage 03, "08b-2" is pass 2 of stage 08b, "08i" is pass i of stage 08. Of the images that share a
 * stage and a view, only the newest (by modification time) is kept. JSON reports, files in
 * sub-folders and images whose name does not start with a stage number (bake previews such as
 * cloth_ao_1k.png, workbench screenshots G_*.png) are never touched. Renders are gitignored
 * and rebuilt by the stages, so this only frees disk space.
 */
import { existsSync, readdirSync, statSync, unlinkSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const args = process.argv.slice(2).filter((a) => a !== '--');
const apply = args.includes('--apply');
const only = args.filter((a) => !a.startsWith('--'));

/** The stage a pass prefix belongs to, or null for a file that is not a stage render. */
export function stageOf(prefix: string): string | null {
  if (!/^\d\d/.test(prefix)) return null;
  return prefix.includes('-') ? prefix.split('-')[0] : prefix.slice(0, 2);
}

const dirs: string[] = [];
for (const cat of readdirSync(join(root, 'art'))) {
  const catDir = join(root, 'art', cat);
  if (!statSync(catDir).isDirectory()) continue;
  for (const asset of readdirSync(catDir)) {
    const r = join(catDir, asset, 'renders');
    if (existsSync(r) && (!only.length || only.includes(asset))) dirs.push(r);
  }
}
const unknown = only.filter((a) => !dirs.some((d) => d.endsWith(`/${a}/renders`)));
if (unknown.length) {
  console.error(`no renders folder for: ${unknown.join(', ')}`);
  process.exit(2);
}

let files = 0;
let bytes = 0;
for (const dir of dirs) {
  const groups = new Map<string, { f: string; t: number; size: number }[]>();
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    if (!f.endsWith('.png') || !f.includes('_') || !statSync(p).isFile()) continue;
    const cut = f.indexOf('_');
    const stage = stageOf(f.slice(0, cut));
    if (!stage) continue;
    const key = `${stage}|${f.slice(cut + 1)}`;
    const st = statSync(p);
    groups.set(key, [...(groups.get(key) ?? []), { f, t: st.mtimeMs, size: st.size }]);
  }
  const stale = [...groups.values()].flatMap((g) => g.sort((a, b) => b.t - a.t).slice(1));
  if (!stale.length) continue;
  const kb = stale.reduce((s, x) => s + x.size, 0);
  console.log(`${relative(root, dir)}: ${stale.length} superseded image(s), ${(kb / 1e6).toFixed(1)} MB`);
  for (const x of stale.sort((a, b) => a.f.localeCompare(b.f))) {
    console.log(`  ${apply ? 'deleted' : 'would delete'} ${x.f}`);
    if (apply) unlinkSync(join(dir, x.f));
  }
  files += stale.length;
  bytes += kb;
}
console.log(`\n${files} image(s), ${(bytes / 1e6).toFixed(1)} MB ${apply ? 'deleted' : 'to delete (dry run; add --apply)'}`);
