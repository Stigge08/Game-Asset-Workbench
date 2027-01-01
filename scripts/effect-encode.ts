/**
 * Encode a rendered flipbook to runtime KTX2 textures and write its manifest (docs/environment-contract.md §5).
 *
 *   npx tsx scripts/effect-encode.ts art/effects/<name>
 */
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const dir = resolve(process.argv[2] ?? '');
const json = (...p: string[]) => JSON.parse(readFileSync(join(dir, ...p), 'utf8'));
const spec = json('effect.json'), rep = json('source', 'report.json'), template = json('..', '_template', 'template.json');
if (rep.framePixels !== spec.framePixels) throw new Error(`source/ holds a ${rep.framePixels} px preview; run the full build first`);
// Premultiplied light can never exceed coverage. If it does, the image was saved un-multiplied and thin smoke would glow.
// A flame film has only heat, and a smoke film made by gas.mjs only light: the game reads nothing else of them.
const maps = spec.kind === 'flame' ? ['heat'] : spec.kind === 'smoke' ? ['light'] : ['light', 'heat'];
const px = maps.includes('light') ? await sharp(join(dir, 'source', 'light.png')).raw().toBuffer() : Buffer.alloc(0);
let covered = 0, over = 0;
for (let i = 0; i < px.length; i += 4) if (px[i + 3] > 8) { covered++; if (Math.max(px[i], px[i + 1], px[i + 2]) > px[i + 3] + 3) over++; }
if (over > covered * 0.005) throw new Error(`light.png is not premultiplied: light exceeds coverage in ${((100 * over) / covered).toFixed(1)}% of the covered pixels`);
mkdirSync(join(dir, 'export'), { recursive: true });
const job = fileURLToPath(new URL('./ktx-job.ts', import.meta.url));
const files: Record<string, string> = {};
for (const [map, kind] of [['light', 'data'], ['heat', spec.kind ? 'finemask' : 'mask']].filter(([m]) => maps.includes(m))) {
  files[map] = `${spec.name}_${map}.ktx2`;
  execFileSync(process.execPath, ['--import', 'tsx', job, join(dir, 'source', `${map}.png`), join(dir, 'source', files[map]), kind], { stdio: ['ignore', 'ignore', 'inherit'] });
  copyFileSync(join(dir, 'source', files[map]), join(dir, 'export', files[map]));
}
const manifest = {
  manifestVersion: 1, id: `effect.${spec.name}`, type: 'effect', version: spec.version, template: `${template.id}@${template.version}`,
  files: { textures: files },
  flipbook: {
    columns: spec.columns, rows: spec.rows, frames: rep.frames, framePixels: spec.framePixels, fps: spec.fps, loop: spec.loop, duration: rep.duration, ...(spec.fpsEnd ? { frameStarts: rep.frameStarts } : {}),
    order: 'rows from the top left', right: '+U', up: '-V',
    sizeMetres: spec.sizeMetres, ...(spec.heightMetres ? { heightMetres: spec.heightMetres } : {}), origin: [0.5, Number((1 - spec.groundOffset / (spec.heightMetres ?? spec.sizeMetres)).toFixed(4))],
    heatEndFrame: rep.heatEndFrame, ...(spec.smokeColour ? { smokeColourLinear: spec.smokeColour } : {}), bounds: rep.bounds,
  },
  channels: { ...(maps.includes('light') ? { light: { r: 'litFromRight', g: 'litFromLeft', b: 'litFromAbove', a: 'coverage' } } : {}), ...(maps.includes('heat') ? { heat: { r: 'heat' } } : {}), premultiplied: true, blend: 'ONE, ONE_MINUS_SRC_ALPHA', colourSpace: 'linear' },
  provenance: { sources: ['Simulated and rendered in this repo; no footage or photos'], license: 'Own work', authoredWith: spec.kind ? 'Own gas solver (art/effects/_template/gas.js, WebGPU)' : 'Blender 5.3.1' },
};
writeFileSync(join(dir, 'export', 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(Object.values(files).map((f) => `${f} ${(statSync(join(dir, 'export', f)).size / 1024).toFixed(0)} KB`).join(' · '));
