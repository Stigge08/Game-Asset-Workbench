/** What the exporters of equipment share (equipment-export.ts, rope-export.ts): reading and writing the models, and their set of textures. */
import { spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, rmSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { type Document, type Node, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune, quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
export const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
export const round = (a: number[], n = 4) => a.map((v) => +v.toFixed(n) + 0);
export const triangles = (node: Node) => node.getMesh()!.listPrimitives().reduce((s, p) => s + p.getIndices()!.getCount() / 3, 0);
/** The manifest as text, with short lists on one line. */
export const manifestText = (m: unknown) => JSON.stringify(m, null, 1).replace(/\[\s+([^[\]{}]*?)\s+\]/g, (_, a: string) => `[${a.replace(/\s*\n\s*/g, ' ')}]`) + '\n';

export function emptyExport(out: string) {
  rmSync(out, { recursive: true, force: true });
  mkdirSync(join(out, 'textures'), { recursive: true });
}

/** One material, vertex colours as bytes, packed; writes the file. */
export async function finish(doc: Document, out: string, file: string, material: string, doubleSided: boolean) {
  for (const m of doc.getRoot().listMaterials()) m.setName(material).setDoubleSided(doubleSided).setBaseColorFactor([1, 1, 1, 1]).setMetallicFactor(1).setRoughnessFactor(1);
  for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
    const a = p.getAttribute('COLOR_0');
    if (!a) throw new Error(`${file}: ${mesh.getName()} has no vertex colours`);
    const el: number[] = [], data = new Uint8Array(a.getCount() * 4);
    for (let i = 0; i < a.getCount(); i++) { a.getElement(i, el); for (let k = 0; k < 3; k++) data[4 * i + k] = Math.round(255 * Math.min(1, Math.max(0, el[k]))); data[4 * i + 3] = 255; }
    a.setType('VEC4').setArray(data).setNormalized(true);
  }
  // Positions stay float: a node without a scale is simpler to hang on a bone and to draw many times.
  await doc.transform(weld(), prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder, target: 'performance' }), quantize({ pattern: /^(NORMAL|WEIGHTS_0)$/, patternTargets: /^NORMAL$/, quantizeNormal: 10, quantizeWeight: 8 }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(join(out, file), doc);
  console.log(`${file}: ${(statSync(join(out, file)).size / 1024).toFixed(0)} KB`);
}

/** textures_master/<png>.png at `size` as KTX2 in export/textures; gives the path for the manifest. */
export async function texture(dir: string, repo: string, name: string, png: string, kind: 'color' | 'normal' | 'mask', size: number) {
  const small = join(dir, 'source', 'raw', `${png}_${size}.png`), made = join(dir, 'source', 'raw', `${png}.ktx2`), file = `textures/${name}_${png}.ktx2`;
  await sharp(join(dir, 'textures_master', `${png}.png`)).resize(size, size).png().toFile(small);
  const run = spawnSync(process.execPath, ['--import', 'tsx', join(repo, 'scripts/ktx-job.ts'), small, made, kind], { cwd: repo, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(run.stderr);
  copyFileSync(made, join(dir, 'export', file));
  console.log(`${file}: ${(statSync(join(dir, 'export', file)).size / 1024).toFixed(0)} KB`);
  return file;
}
