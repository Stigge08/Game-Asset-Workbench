/**
 * Turn a plant family's raw geometry and leaf sheet into its runtime package (docs/environment-contract.md §3).
 *
 *   npm run plant:export -- art/plants/<name>
 *
 * One GLB holds every plant, level and shadow shape, one material and two KTX2 textures, so a game can draw them all together.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRTextureBasisu } from '@gltf-transform/extensions';
import { prune, quantize, reorder } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

const dir = resolve(process.argv[2] ?? '');
const spec = JSON.parse(readFileSync(join(dir, 'plant.json'), 'utf8'));
const template = JSON.parse(readFileSync(join(dir, '..', '_template', 'template.json'), 'utf8'));
const src = (f: string) => join(dir, 'source', f);
const info = JSON.parse(readFileSync(src('plant.json'), 'utf8'));
const t0 = Date.now();

await sharp(src('leaf_normal.png')).resize(spec.sheet / 2).png().toFile(src('leaf_normal_half.png'));
await Promise.all([['leaf_color.png', 'leaf_color.ktx2', 'cutout:4x2'], ['leaf_normal_half.png', 'leaf_normal.ktx2', 'normal']].map(([a, b, k]) => new Promise<void>((ok, bad) => {
  spawn(process.execPath, ['--import', 'tsx', fileURLToPath(new URL('./ktx-job.ts', import.meta.url)), src(a), src(b), k], { stdio: ['ignore', 'ignore', 'inherit'] })
    .on('exit', (c) => (c === 0 ? ok() : bad(new Error(`${a} failed`))));
})));

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(src('plant_raw.glb'));
doc.createExtension(KHRTextureBasisu).setRequired(true);
const tex = (f: string) => doc.createTexture(`${spec.name}_${f}`).setImage(new Uint8Array(readFileSync(src(`${f}.ktx2`)))).setMimeType('image/ktx2');
const mats = doc.getRoot().listMaterials();
if (mats.length !== 1) throw new Error(`Expected one material, found ${mats.map((m) => m.getName())}`);
mats[0].setBaseColorTexture(tex('leaf_color')).setNormalTexture(tex('leaf_normal')).setBaseColorFactor([1, 1, 1, 1]).setMetallicFactor(0).setRoughnessFactor(0.8).setAlphaMode('MASK').setAlphaCutoff(0.5).setDoubleSided(true);
for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
  for (const need of ['NORMAL', 'TEXCOORD_0', 'COLOR_0', '_WIND']) if (!p.getAttribute(need)) throw new Error(`${mesh.getName()} has no ${need}`);
  for (const [name, n] of [['COLOR_0', 3], ['_WIND', 4]] as const) {
    const a = p.getAttribute(name)!; const out = new Uint8Array(a.getCount() * n); const el: number[] = [];
    for (let i = 0; i < a.getCount(); i++) { a.getElement(i, el); for (let c = 0; c < n; c++) out[i * n + c] = Math.round(Math.min(1, Math.max(0, el[c])) * 255); }
    a.setType(n === 3 ? 'VEC3' : 'VEC4').setArray(out).setNormalized(true);
  }
}
// As for trees: keep _WIND, and keep positions as floats so nodes need no transform.
await doc.transform(prune({ keepAttributes: true }), reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ pattern: /^NORMAL$/, quantizeNormal: 10 }));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
mkdirSync(join(dir, 'export'), { recursive: true });
const file = join(dir, 'export', `${spec.name}.glb`);
await io.write(file, doc);
const manifest = {
  manifestVersion: 1, units: { length: 'metre', up: '+Y', origin: 'plant centre at ground level' }, id: `plant.${spec.name}`, type: 'plant', version: spec.version, template: `${template.id}@${template.version}`,
  files: { model: `${spec.name}.glb` }, baseDepth: spec.baseDepth, materials: { leaves: `${spec.name}_leaves` },
  wind: { attribute: '_WIND', r: 'trunkBend', g: 'branchBend', b: 'leafFlutter', a: 'phase' }, alphaCutoff: 0.5, shade: { attribute: 'COLOR_0', meaning: 'shade inside the plant' },
  variants: info.variants.map((v: any) => ({ ...v, lods: v.lods.map((l: any, i: number) => ({ level: i, ...l, screenHeightMin: spec.screens[v.kind][i] })) })),
  provenance: { sources: ['Modelled and baked in this repo; photos were looked at, never used as textures'], license: 'Own work', authoredWith: 'Blender 5.3.1' },
};
writeFileSync(join(dir, 'export', 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(`${spec.name}.glb ${(statSync(file).size / 1024).toFixed(0)} KB · ${((Date.now() - t0) / 1000).toFixed(0)} s`);
