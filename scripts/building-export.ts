/**
 * Turn the village blocks from Blender into the runtime package building.village (docs/asset-contract.md, section 11).
 *
 *   npm run building:export -- art/buildings/village        (after scripts/export.py)
 *
 * Reads source/blocks_raw.glb, leaves.json, window_break.json and table.json and the baked surfaces; writes export/.
 */
import { copyFileSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune, quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const dir = resolve(process.argv[2] ?? ''), json = (...p: string[]) => JSON.parse(readFileSync(join(dir, ...p), 'utf8'));
const spec = json('building.json'), out = join(dir, 'export'), MAPS = ['albedo', 'normal', 'arh'] as const;
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(join(dir, 'source', 'blocks_raw.glb')), root = doc.getRoot();
const blocks: Record<string, { near?: string; far?: string; triangles: number[]; bounds?: { min: number[]; max: number[] } }> = {};
for (const node of root.listNodes()) {
  const [, name, level] = node.getName().match(/^(.*)_(whole|far)$/)!, b = (blocks[name] ??= { triangles: [0, 0] }), min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9];
  for (const p of node.getMesh()!.listPrimitives()) {
    b.triangles[level === 'far' ? 1 : 0] += p.getIndices()!.getCount() / 3;
    p.getAttribute('POSITION')!.getMinNormalized([]).forEach((v, i) => { min[i] = Math.min(min[i], v); }); p.getAttribute('POSITION')!.getMaxNormalized([]).forEach((v, i) => { max[i] = Math.max(max[i], v); });
    for (const [s, type] of [['COLOR_0', 255], ['_SURFACE', 1]] as const) {   // both fit in bytes; a surface number stays a plain number
      const a = p.getAttribute(s)!, n = a.getElementSize(), data = new Uint8Array(a.getCount() * n), el: number[] = [];
      for (let i = 0; i < a.getCount(); i++) { a.getElement(i, el); for (let k = 0; k < n; k++) data[i * n + k] = Math.round(Math.min(255, Math.max(0, el[k] * type))); }
      a.setArray(data).setNormalized(type === 255);
    }
  }
  if (level === 'far') b.far = node.getName(); else { b.near = node.getName(); b.bounds = { min: min.map((v) => +v.toFixed(3)), max: max.map((v) => +v.toFixed(3)) }; }
}
// Positions stay float: quantized positions need a node scale, and instancing wants identity transforms.
await doc.transform(weld(), prune({ keepAttributes: true }), reorder({ encoder: MeshoptEncoder, target: 'performance' }), quantize({ pattern: /^NORMAL$/, quantizeNormal: 10 }));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
mkdirSync(join(out, 'textures'), { recursive: true });
await io.write(join(out, 'village_blocks.glb'), doc);
for (const f of ['table.json']) copyFileSync(join(dir, f), join(out, f));
for (const f of ['leaves.json', 'window_break.json']) copyFileSync(join(dir, 'source', f), join(out, f));
const textures: Record<string, string> = {}, surfaces = (spec.surfaces as string[]).map((name, layer) => {
  const m = json('surfaces', name, 'export', 'manifest.json');
  for (const map of MAPS) { const f = `textures/${name}_${map}.ktx2`; copyFileSync(join(dir, 'surfaces', name, 'export', m.files.textures[map]), join(out, f)); textures[`${name}_${map}`] = f; }
  return { name, layer, version: m.version, tileMetres: m.tileMetres, meanAlbedoLinear: m.meanAlbedoLinear };
});
writeFileSync(join(out, 'manifest.json'), JSON.stringify({
  manifestVersion: 1, units: { length: 'metre', up: '+Y', outside: '+Z' }, id: `building.${spec.name}`, type: 'building', version: spec.version,
  files: { model: 'village_blocks.glb', table: 'table.json', leaves: 'leaves.json', windowBreak: 'window_break.json', textures },
  grid: { cellMetres: 3, storeyMetres: 3 }, farFromMetres: spec.farFromMetres, materials: ['solid', 'glass'],
  attributes: { TEXCOORD_0: 'one unit is 3 m', COLOR_0: 'R shade, G faces a room, B wear or slab number, A dry (1) or streaked by rain (0)', _SURFACE: 'number of the surface; +16 on door leaves, +32 on gables' },
  surfaceNumbers: ['outer', 'inner', 'wood', 'paint', 'core', 'stone', 'glass', 'iron', 'sill', 'planks', 'floor', 'roof'],
  channels: { normal: 'OpenGL (+Y up)', arh: { r: 'ambientOcclusion', g: 'roughness', b: 'height' } }, surfaces, blocks,
  provenance: { sources: ['Modelled and baked in this repo; no scans or photos'], license: 'Own work', authoredWith: 'Blender 5.3.1' },
}, null, 1).replace(/\[\s+([^[\]{}]*?)\s+\]/g, (_, a: string) => `[${a.replace(/\s*\n\s*/g, ' ')}]`) + '\n');
console.log(`village_blocks.glb ${(statSync(join(out, 'village_blocks.glb')).size / 1024).toFixed(0)} KB · ${Object.keys(blocks).length} blocks · textures ${(Object.values(textures).reduce((s, f) => s + statSync(join(out, f)).size, 0) / 1048576).toFixed(1)} MB`);
