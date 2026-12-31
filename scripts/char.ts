/**
 * Build a character from the humanoid template (art/characters/_template/stages).
 *
 *   npm run char -- <character> [--from <stage>] [--to <stage>] [--stage <stage>[,<stage>]] [--list] [-- stage args]
 *   npm run char:rebuild-all -- [--from <stage>] …    (the same as: npm run char -- --all …)
 *
 * <character> is a folder in art/characters/. --all builds every character, the reference character
 * of each body class first, because it writes the class animation package the others use. A
 * character that is not its class's reference skips the clip stages (08 to 08w).
 * A stage is named by its key (01, 02, …, 08b, 08c, 08d, 08e, 08f, 08g, 08h, 08i, 08j, 08k, 08l, 08m, 08n, 08o, 08p, 08r, 08s, 08u, 08t, 08w, 08v, 08x, 09, 10) or its full script name. With no option every stage runs, in build order.
 * Stage environment flags (NO_RENDER, ONLY, DIAG, …) pass through. Each stage runs in its own
 * headless Blender process; the run stops at the first failing stage.
 */
import { spawnSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';

/** Build order. 05_texture reads the animated file, so it runs after the 08 stages. */
export const STAGES = [
  '01_body', '02_clothing', '03_gear', '04_uv_bake', '06_rig', '07_skin', '08_anim',
  '08b_weapon_anim', '08c_motion', '08d_motion', '08e_locomotion', '08f_vehicle', '08g_revive', '08h_prone', '08i_getup', '08j_launchers', '08k_pistol_prone', '08l_tools', '08m_prone_throw', '08n_parachute', '08o_pack_throw', '08p_grenade_take', '08r_rappel', '08s_downed_pistol', '08u_leg_take', '08t_grapple', '08w_swim', '08v_window_vault', '08x_prone_tools', '05_texture', '09_lod_export', '10_pairing',
];

const root = resolve(import.meta.dirname, '..');
const stagesDir = resolve(root, 'art/characters/_template/stages');

function fail(msg: string): never {
  console.error(msg);
  console.error('usage: npm run char -- <character>|--all [--from <stage>] [--to <stage>] [--stage <a,b>] [--list] [-- stage args]');
  process.exit(2);
}

function stageIndex(key: string): number {
  const i = STAGES.findIndex((s) => s === key || s.split('_')[0] === key);
  if (i < 0) fail(`unknown stage "${key}"; stages: ${STAGES.map((s) => s.split('_')[0]).join(' ')}`);
  return i;
}

const argv = process.argv.slice(2).filter((a, i) => !(i === 0 && a === '--'));
const sep = argv.indexOf('--');
const opts = sep < 0 ? argv : argv.slice(0, sep);
const extra = sep < 0 ? [] : argv.slice(sep + 1);

let name: string | undefined;
let from = 0;
let to = STAGES.length - 1;
let only: number[] | undefined;
let list = false;
let all = false;
for (let i = 0; i < opts.length; i++) {
  const a = opts[i];
  if (a === '--from') from = stageIndex(opts[++i]);
  else if (a === '--to') to = stageIndex(opts[++i]);
  else if (a === '--stage') only = opts[++i].split(',').map(stageIndex);
  else if (a === '--list') list = true;
  else if (a === '--all') all = true;
  else if (a.startsWith('--')) fail(`unknown option ${a}`);
  else if (!name) name = a;
  else fail(`unexpected argument ${a}`);
}
const charactersDir = resolve(root, 'art/characters');

/** Body class reference character for a character folder (from its character.json). */
function referenceOf(name: string): string | undefined {
  const spec = resolve(charactersDir, name, 'character.json');
  if (!existsSync(spec)) return undefined;
  const cls = (JSON.parse(readFileSync(spec, 'utf8')) as { body_class?: string }).body_class;
  const body = resolve(root, 'art/characters/_template/body_classes', `${cls}.json`);
  return existsSync(body) ? (JSON.parse(readFileSync(body, 'utf8')) as { reference_character?: string }).reference_character : undefined;
}

let names: string[];
if (all) {
  if (name) fail('give a character name or --all, not both');
  const found = readdirSync(charactersDir).filter((n) => !n.startsWith('_') && existsSync(resolve(charactersDir, n, 'character.json')));
  names = found.sort((a, b) => Number(referenceOf(b) === b) - Number(referenceOf(a) === a) || a.localeCompare(b));
  if (!names.length) fail('no character folders with a character.json in art/characters/');
} else {
  if (!name) fail('missing character name (or --all)');
  const dir = resolve(charactersDir, name);
  if (name.startsWith('_') || !existsSync(dir) || !statSync(dir).isDirectory()) fail(`art/characters/${name} is not a character folder`);
  names = [name];
}

const selected = only ? [...new Set(only)].sort((a, b) => a - b) : STAGES.map((_, i) => i).filter((i) => i >= from && i <= to);
const plan = names.map((n) => {
  const reference = referenceOf(n) === n;
  // Only the class's reference character builds clips; the others use its animation package.
  return { name: n, reference, run: selected.filter((i) => reference || !STAGES[i].startsWith('08')) };
});
if (list) {
  for (const p of plan) console.log(`${p.name}${p.reference ? ' (reference)' : ''}: ${p.run.map((i) => STAGES[i]).join(' ')}`);
  process.exit(0);
}

const candidates = [process.env.BLENDER, '/Applications/Blender.app/Contents/MacOS/Blender', 'blender'].filter(Boolean) as string[];
const blender = candidates.find((c) => c === 'blender' || existsSync(c))!;

for (const p of plan) {
  for (const i of p.run) {
    const stage = STAGES[i];
    const t0 = Date.now();
    console.log(`\n=== ${p.name} ${stage} ===`);
    const res = spawnSync(
      blender,
      ['-b', '--factory-startup', '--python-exit-code', '1', '--python', resolve(stagesDir, `${stage}.py`), '--', ...extra],
      { stdio: 'inherit', env: { ...process.env, CHARACTER: p.name } },
    );
    const secs = ((Date.now() - t0) / 1000).toFixed(0);
    if (res.status !== 0) {
      console.error(`=== ${p.name} ${stage} failed after ${secs} s (exit ${res.status ?? res.signal}) ===`);
      process.exit(res.status ?? 1);
    }
    console.log(`=== ${stage} done in ${secs} s ===`);
    if (stage === '09_lod_export' && !process.env.CLIPS_ONLY && existsSync(resolve(charactersDir, p.name, 'places.json'))) {      // the places for packs, grenades and the light
      const r = spawnSync(process.execPath, [resolve(root, 'node_modules/tsx/dist/cli.mjs'), resolve(root, 'scripts/places.ts'), p.name], { stdio: 'inherit', cwd: root });
      if (r.status) process.exit(r.status);
    }
  }
}
