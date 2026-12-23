/**
 * Turn a tree's raw geometry and baked textures into its runtime package (docs/environment-contract.md §3).
 *
 *   npm run tree:export -- art/trees/<name> [--prepare]
 *
 * One GLB holds every variant and LOD, two materials and four KTX2 textures, plus the far stand-in cards with their
 * own small material once 04_impostor.py has run (it needs the colours that --prepare writes, and nothing else). Occlusion is multiplied into the
 * base colour (it is small-scale contact shade) so a tree needs no third texture per material.
 */
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, statSync } from 'node:fs';
import { writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRTextureBasisu } from '@gltf-transform/extensions';
import { prune, quantize, reorder } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

const dir = resolve(process.argv[2] ?? '');
const spec = JSON.parse(readFileSync(join(dir, 'tree.json'), 'utf8'));
const info = JSON.parse(readFileSync(join(dir, 'source', 'tree.json'), 'utf8'));
const src = (f: string) => join(dir, 'source', f);
/** Where each level stops, for a 17 m tree at the game's 62 degree view: about 25, 60 and 140 m. */
const SCREEN = [0.56, 0.24, 0.1];
const t0 = Date.now();

async function shaded(kind: string, strength: number) {
  const { data, info: i } = await sharp(src(`${kind}_albedo.png`)).raw().toBuffer({ resolveWithObject: true });
  const ao = await sharp(src(`${kind}_ao.png`)).extractChannel(0).raw().toBuffer();
  for (let p = 0; p < i.width * i.height; p++) {
    const k = Math.max(0.12, 1 - strength + (strength * ao[p]) / 255) ** (1 / 2.2);
    for (let c = 0; c < 3; c++) data[p * i.channels + c] *= k;
  }
  await sharp(data, { raw: { width: i.width, height: i.height, channels: i.channels } }).png().toFile(src(`${kind}_color.png`));
}
await Promise.all([shaded('leaf', 1.15), shaded('bark', 0.7), sharp(src('leaf_normal.png')).resize(spec.atlas / 2).png().toFile(src('leaf_normal_half.png'))]);
if (process.argv.includes('--prepare')) process.exit(0);
const jobs: [string, string, string][] = [['leaf_color.png', 'leaf_color.ktx2', 'cutout:4x2'], ['leaf_normal_half.png', 'leaf_normal.ktx2', 'normal'],
  ['bark_color.png', 'bark_color.ktx2', 'color'], ['bark_normal.png', 'bark_normal.ktx2', 'normal']];
const imp = existsSync(src('impostor.json')) ? JSON.parse(readFileSync(src('impostor.json'), 'utf8')) : null;
if (imp) jobs.push(['impostor_albedo.png', 'impostor_color.ktx2', `cutout:${imp.views}x${imp.rows}`], ['impostor_shade.png', 'impostor_shade.ktx2', 'data'], ['impostor_normal.png', 'impostor_normal.ktx2', 'normal']);
await Promise.all(jobs.map(([a, b, k]) => new Promise<void>((ok, bad) => {
  spawn(process.execPath, ['--import', 'tsx', fileURLToPath(new URL('./ktx-job.ts', import.meta.url)), src(a), src(b), k], { stdio: ['ignore', 'ignore', 'inherit'] })
    .on('exit', (c) => (c === 0 ? ok() : bad(new Error(`${a} failed`))));
})));

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(src('tree_raw.glb'));
doc.createExtension(KHRTextureBasisu).setRequired(true);
const tex = (f: string) => doc.createTexture(`${spec.name}_${f}`).setImage(new Uint8Array(readFileSync(src(`${f}.ktx2`)))).setMimeType('image/ktx2');
for (const m of doc.getRoot().listMaterials()) {
  const leaf = m.getName().endsWith('_leaves');
  const k = leaf ? 'leaf' : 'bark';
  m.setBaseColorTexture(tex(`${k}_color`)).setNormalTexture(tex(`${k}_normal`)).setBaseColorFactor([1, 1, 1, 1]).setMetallicFactor(0).setRoughnessFactor(leaf ? 0.82 : 0.92);
  if (leaf) m.setAlphaMode('MASK').setAlphaCutoff(0.5).setDoubleSided(true);
  else m.setAlphaMode('OPAQUE').setDoubleSided(false);
}
for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
  for (const need of ['NORMAL', 'TEXCOORD_0', 'COLOR_0', '_WIND']) if (!p.getAttribute(need)) throw new Error(`${mesh.getName()} has no ${need}`);
  // 8 bits are plenty for shade and wind; colour drops its alpha.
  for (const [name, n] of [['COLOR_0', 3], ['_WIND', 4]] as const) {
    const a = p.getAttribute(name)!; const out = new Uint8Array(a.getCount() * n); const el: number[] = [];
    for (let i = 0; i < a.getCount(); i++) { a.getElement(i, el); for (let c = 0; c < n; c++) out[i * n + c] = Math.round(Math.min(1, Math.max(0, el[c])) * 255); }
    a.setType(n === 3 ? 'VEC3' : 'VEC4').setArray(out).setNormalized(true);
  }
}
if (imp) {
  const mat = doc.createMaterial(`${spec.name}_impostor`).setBaseColorTexture(tex('impostor_color')).setNormalTexture(tex('impostor_normal')).setOcclusionTexture(tex('impostor_shade'))
    .setMetallicFactor(0).setRoughnessFactor(0.85).setAlphaMode('MASK').setAlphaCutoff(0.5);
  const buf = doc.getRoot().listBuffers()[0]; const scene = doc.getRoot().listScenes()[0];
  const acc = (type: 'VEC2' | 'VEC3' | 'SCALAR', a: Float32Array<ArrayBuffer> | Uint16Array<ArrayBuffer>) => doc.createAccessor().setType(type).setArray(a).setBuffer(buf);
  imp.variants.forEach((v: { id: string; width: number; height: number }, r: number) => {
    const w = v.width / 2, u = 1 / imp.views, v0 = (r + 1) / imp.rows, v1 = (r + 0.03) / imp.rows;                        // glTF v runs down
    const prim = doc.createPrimitive().setMaterial(mat).setIndices(acc('SCALAR', new Uint16Array([0, 1, 2, 0, 2, 3])))
      .setAttribute('POSITION', acc('VEC3', new Float32Array([-w, 0, 0, w, 0, 0, w, v.height * 0.97, 0, -w, v.height * 0.97, 0])))
      .setAttribute('NORMAL', acc('VEC3', new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1])))
      .setAttribute('TEXCOORD_0', acc('VEC2', new Float32Array([0, v0, u, v0, u, v1, 0, v1])));
    const name = `${spec.name}_${v.id}_impostor`;
    scene.addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(prim)));
  });
}
// keepAttributes: pruning would drop _WIND, which no glTF material reads.
// Positions stay float: quantized positions need a node scale, and instancing wants identity transforms.
await doc.transform(prune({ keepAttributes: true }), reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ pattern: /^NORMAL$/, quantizeNormal: 10 }));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
mkdirSync(join(dir, 'export'), { recursive: true });
const file = join(dir, 'export', `${spec.name}.glb`);
await io.write(file, doc);
/** Card size and place in the atlas; view 0 looks from +Z, later views step toward +X. */
const cell = (id: string) => {
  const row = imp.variants.findIndex((x: { id: string }) => x.id === id); const c = imp.variants[row];
  return { row, rows: imp.rows, width: c.width, height: +(c.height * 0.97).toFixed(3), viewStepDegrees: 360 / imp.views, firstView: '+Z', viewOrder: 'toward +X', depthRange: c.depthRange };
};
const manifest = {
  manifestVersion: 1, units: { length: 'metre', up: '+Y', origin: 'trunk centre at ground level' }, id: `tree.${spec.name}`, type: 'tree', version: spec.version, files: { model: `${spec.name}.glb` },
  baseDepth: info.baseDepth, materials: { bark: `${spec.name}_bark`, leaves: `${spec.name}_leaves` },
  wind: { attribute: '_WIND', r: 'trunkBend', g: 'branchBend', b: 'leafFlutter', a: 'phase' }, alphaCutoff: 0.5, shade: { attribute: 'COLOR_0', meaning: 'crown occlusion' },
  ...(imp ? { impostor: { material: `${spec.name}_impostor`, baseColorTexture: 'albedo without light or shade, alpha', normalTexture: 'card frame: right, up, toward the viewer', occlusionTexture: { r: 'crownShade', b: 'depth: 0.5 is the card, 0 and 1 are depthRange metres behind and in front' } } } : {}),
  variants: info.variants.map((v: any) => ({ id: v.id, height: v.height, radius: v.radius, bounds: v.bounds,
    lods: v.lods.map((l: any, i: number) => ({ level: i, node: l.node, triangles: l.triangles, screenHeightMin: imp || i < v.lods.length - 1 ? SCREEN[i] : undefined })),
    ...(imp ? { impostor: { node: `${spec.name}_${v.id}_impostor`, triangles: 2, views: imp.views, ...cell(v.id) } } : {}), collision: v.collision })),
  provenance: { sources: ['Modelled and baked in this repo; no scans or photos'], license: 'Own work', authoredWith: 'Blender 5.3.1' },
};
writeFileSync(join(dir, 'export', 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(`${spec.name}.glb ${(statSync(file).size / 1024).toFixed(0)} KB · ${((Date.now() - t0) / 1000).toFixed(0)} s`);
for (const n of doc.getRoot().listNodes()) if (n.getMesh() && (n.getTranslation().some((x) => Math.abs(x) > 1e-6) || n.getScale().some((x) => Math.abs(x - 1) > 1e-6))) throw new Error(`${n.getName()} has a transform; instancing needs identity`);
