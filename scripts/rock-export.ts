/**
 * Turn a rock family's raw geometry into its runtime package (docs/environment-contract.md §3).
 *
 *   npm run rock:export -- art/rocks/<name>
 *
 * Rocks have no textures and no UVs: the game colours them with the ground texture named in rock.json, projected in
 * world space. COLOR_0 holds occlusion as one grey value.
 */
import { mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune, quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const dir = resolve(process.argv[2] ?? '');
const json = (...p: string[]) => JSON.parse(readFileSync(join(dir, ...p), 'utf8'));
const spec = json('rock.json'), info = json('source', 'rock.json'), template = json('..', '_template', 'template.json');
const ground = json('..', '..', 'ground', spec.ground.split('.')[1], 'export', 'manifest.json');
/** Share of the screen height below which the next level takes over. */
const SCREEN = [0.16, 0.05];

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(join(dir, 'source', 'rock_raw.glb'));
const root = doc.getRoot();
for (const m of root.listMaterials()) m.setBaseColorFactor([...(ground.meanAlbedoLinear as [number, number, number]), 1]).setMetallicFactor(0).setRoughnessFactor(0.9).setDoubleSided(false);
for (const mesh of root.listMeshes()) for (const p of mesh.listPrimitives()) {
  for (const need of ['POSITION', 'NORMAL', 'COLOR_0']) if (!p.getAttribute(need)) throw new Error(`${mesh.getName()} has no ${need}`);
  for (const s of p.listSemantics()) if (!['POSITION', 'NORMAL', 'COLOR_0'].includes(s)) p.setAttribute(s, null);
  const a = p.getAttribute('COLOR_0')!, out = new Uint8Array(a.getCount() * 3), el: number[] = [];
  for (let i = 0; i < a.getCount(); i++) { a.getElement(i, el); out.fill(Math.round(Math.min(1, Math.max(0, el[0])) * 255), i * 3, i * 3 + 3); }
  a.setType('VEC3').setArray(out).setNormalized(true);
}
// Positions stay float: quantized positions need a node scale, and instancing wants identity transforms.
await doc.transform(weld(), prune({ keepAttributes: true }), reorder({ encoder: MeshoptEncoder, target: 'performance' }), quantize({ pattern: /^NORMAL$/, quantizeNormal: 10 }));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
mkdirSync(join(dir, 'export'), { recursive: true });
const file = join(dir, 'export', `${spec.name}.glb`);
await io.write(file, doc);
const manifest = {
  manifestVersion: 1, units: { length: 'metre', up: '+Y', origin: 'rock centre at ground level' }, id: `rock.${spec.name}`, type: 'rock', version: spec.version, template: `${template.id}@${template.version}`,
  files: { model: `${spec.name}.glb` }, material: `${spec.name}_rock`,
  surface: { ground: spec.ground, groundVersion: ground.version, projection: 'world space, as on cliffs' }, shade: { attribute: 'COLOR_0', meaning: 'occlusion' },
  variants: info.variants.map((v: any) => ({ ...v, lods: v.lods.map((l: any, i: number) => ({ level: i, node: l.node, triangles: l.triangles, ...(i < v.lods.length - 1 ? { screenHeightMin: SCREEN[i + (3 - v.lods.length)] } : {}) })) })),
  provenance: { sources: ['Modelled in this repo; no scans or photos'], license: 'Own work', authoredWith: 'Blender 5.3.1' },
};
writeFileSync(join(dir, 'export', 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
console.log(`${spec.name}.glb ${(statSync(file).size / 1024).toFixed(0)} KB · ${info.variants.map((v: any) => `${v.id} ${v.lods.map((l: any) => l.triangles).join('/')}`).join(' · ')}`);
