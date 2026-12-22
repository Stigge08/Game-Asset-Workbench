/**
 * Run a Blender pipeline script headless.
 *
 *   npm run blender -- art/weapons/rifle_generic/scripts/<script>.py [-- script args]
 *
 * Character stages run through npm run char (scripts/char.ts), which sets CHARACTER.
 *
 * Set BLENDER=/path/to/blender to override the default macOS location.
 */
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';

const candidates = [
  process.env.BLENDER,
  '/Applications/Blender.app/Contents/MacOS/Blender',
  'blender',
].filter(Boolean) as string[];
const blender = candidates.find((c) => c === 'blender' || existsSync(c))!;

const [script, ...rest] = process.argv.slice(2).filter((a, i) => !(i === 0 && a === '--'));
if (!script) {
  console.error('usage: npm run blender -- <script.py> [-- args]');
  process.exit(2);
}
const extra = rest[0] === '--' ? rest.slice(1) : rest;
const res = spawnSync(blender, ['-b', '--factory-startup', '--python-exit-code', '1', '--python', resolve(script), '--', ...extra], {
  stdio: 'inherit',
});
process.exit(res.status ?? 1);
