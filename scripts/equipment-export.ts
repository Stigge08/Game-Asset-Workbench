/**
 * Turn a parachute from Blender into its runtime package (docs/asset-contract.md, section 13).
 *
 *   npm run equipment:export -- art/equipment/parachute_generic        (after build.py with PACK=1 TEX=1)
 *
 * Reads source/raw/*.glb, source/raw/places.json and textures_master/; writes export/.
 * Every harness gets the bones of its own character, exactly as that character's package has them, so a game can bind it by name.
 */
import { spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { type Document, type Node, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune, quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { Matrix4, Quaternion, Vector3 } from 'three';
import sharp from 'sharp';

const dir = resolve(process.argv[2] ?? ''), repo = resolve(dir, '../../..'), json = (...p: string[]) => JSON.parse(readFileSync(join(dir, ...p), 'utf8'));
const spec = json('equipment.json'), places = json('source', 'raw', 'places.json'), out = join(dir, 'export'), name = spec.id.split('.')[1] as string;
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
rmSync(out, { recursive: true, force: true });
mkdirSync(join(out, 'textures'), { recursive: true });

const round = (a: number[], n = 4) => a.map((v) => +v.toFixed(n) + 0);
/** From Blender's axes (up +Z, front -Y) to glTF's. */
const TURN = new Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1);
const triangles = (node: Node) => node.getMesh()!.listPrimitives().reduce((s, p) => s + p.getIndices()!.getCount() / 3, 0);

async function finish(doc: Document, file: string) {
  for (const m of doc.getRoot().listMaterials()) m.setName('M_parachute').setDoubleSided(true).setBaseColorFactor([1, 1, 1, 1]).setMetallicFactor(1).setRoughnessFactor(1);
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

// ---- the canopy
const LEVELS = spec.levels.map((_: unknown, level: number) => level) as number[];
const canopy = await io.read(join(dir, 'source', 'raw', 'canopy.glb')), states = Object.keys(spec.states).filter((n) => n !== 'open');
const lods = LEVELS.map((level) => {
  const node = canopy.getRoot().listNodes().find((n) => n.getName() === `canopy_lod${level}`)!, limit = spec.screenHeightMin.canopy[level];
  const keys = node.getMesh()!.getExtras().targetNames as string[];
  if (keys.join() !== states.join()) throw new Error(`canopy_lod${level} has the shapes ${keys.join()}`);
  return { level, node: node.getName(), triangles: triangles(node), ...(limit ? { screenHeightMin: limit } : {}) };
});
await finish(canopy, `${name}_canopy.glb`);

// ---- the canopy on the ground, with the moments of its fall
const heap = await io.read(join(dir, 'source', 'raw', 'ground.glb')), moments = spec.ground.moments as number[], falls = moments.map((_, i) => `fall_${i}`);
const lying = (spec.ground.levels as unknown[]).map((_, level) => {
  const node = heap.getRoot().listNodes().find((n) => n.getName() === `ground_lod${level}`)!, limit = spec.ground.screenHeightMin[level];
  if ((node.getMesh()!.getExtras().targetNames as string[]).join() !== falls.join()) throw new Error(`ground_lod${level} has the wrong shapes`);
  return { level, node: node.getName(), triangles: triangles(node), ...(limit ? { screenHeightMin: limit } : {}) };
});
await finish(heap, `${name}_ground.glb`);

// ---- one pack with harness for each character
const wearers: Record<string, unknown> = {};
for (const [who, at] of Object.entries(places.wearers) as [string, { riser: number[]; chest: Record<string, number[][]> }][]) {
  const manifest = JSON.parse(readFileSync(join(repo, 'art/characters', who, 'export/manifest.json'), 'utf8'));
  const body = await io.read(join(repo, 'art/characters', who, 'export', manifest.files.lods[0].file));
  const doc = await io.read(join(dir, 'source', 'raw', `${who}.glb`)), root = doc.getRoot(), scene = root.listScenes()[0];
  const theirs = new Map(body.getRoot().listNodes().map((n) => [n.getName(), n])), mine = new Map<string, Node>();
  const meshes = root.listNodes().filter((n) => n.getMesh());
  const skins = new Map(meshes.map((m) => [m, m.getSkin()!.listJoints().map((j) => j.getName())]));
  for (const m of meshes) { const w = m.getWorldMatrix(); if (w.some((v, i) => Math.abs(v - (i % 5 ? 0 : 1)) > 1e-5)) throw new Error(`${who} ${m.getName()} is not at the origin`); }
  // The bones come from the character's own package. Blender turns bones on the way in and out, so its own are of no use here.
  const old = root.listNodes().filter((n) => !n.getMesh());
  const bone = (n: string): Node => {
    if (mine.has(n)) return mine.get(n)!;
    const from = theirs.get(n);
    if (!from) throw new Error(`${who} has no bone ${n}`);
    const node = doc.createNode(n).setTranslation(from.getTranslation()).setRotation(from.getRotation()).setScale(from.getScale());
    mine.set(n, node);
    const parent = from.getParentNode();
    if (parent) bone(parent.getName()).addChild(node); else scene.addChild(node);
    return node;
  };
  const used = new Map<string, number>();
  for (const m of meshes) {                                                  // only the bones that carry something
    const names = skins.get(m)!;
    for (const p of m.getMesh()!.listPrimitives()) {
      const J = p.getAttribute('JOINTS_0')!, W = p.getAttribute('WEIGHTS_0')!, j: number[] = [], w: number[] = [];
      if (p.getAttribute('JOINTS_1')) throw new Error(`${who}: more than four bones on a point`);
      const data = new Uint8Array(J.getCount() * 4);
      for (let i = 0; i < J.getCount(); i++) {
        J.getElement(i, j); W.getElement(i, w);
        for (let k = 0; k < 4; k++) if (w[k] > 0) { const n = names[j[k]]; if (!used.has(n)) used.set(n, used.size); data[4 * i + k] = used.get(n)!; }
      }
      J.setArray(data);
    }
    m.setSkin(null);
  }
  root.listSkins().forEach((s) => s.dispose());
  for (const m of meshes) scene.addChild(m);
  old.forEach((n) => n.dispose());
  const skin = doc.createSkin('harness'), bind = new Float32Array(16 * used.size);
  for (const [n, i] of used) { skin.addJoint(bone(n)); bind.set(new Matrix4().fromArray(theirs.get(n)!.getWorldMatrix()).invert().elements, 16 * i); }
  skin.setInverseBindMatrices(doc.createAccessor('bind').setType('MAT4').setArray(bind).setBuffer(root.listBuffers()[0]));
  for (const m of meshes) m.setSkin(skin);

  const spine = new Matrix4().fromArray(theirs.get('spine_03')!.getWorldMatrix()).invert();
  const local = (world: Matrix4) => { const p = new Vector3(), q = new Quaternion(); spine.clone().multiply(world).decompose(p, q, new Vector3()); return { position: round(p.toArray()), quaternion: round(q.toArray(), 5) }; };
  const [x, y, z] = at.riser, chest: Record<string, unknown> = {};
  for (const [gun, m] of Object.entries(at.chest)) chest[`weapon.${gun}`] = local(TURN.clone().multiply(new Matrix4().set(...(m.flat() as Parameters<Matrix4['set']>))).multiply(TURN.clone().invert()));
  const file = `${name}_${who}.glb`, count = (n: string) => LEVELS.map((l) => triangles(meshes.find((m) => m.getName() === `${n}_lod${l}`)!));
  wearers[manifest.id] = { versions: `^${manifest.version}`, file, triangles: { worn: count('harness'), empty: count('harness_empty') }, canopy: { bone: 'spine_03', ...local(new Matrix4().makeTranslation(x, z, -y)) }, chest: { bone: 'spine_03', places: chest } };
  await finish(doc, file);
}

// ---- one set of textures for everything
const textures: Record<string, string> = {};
for (const [key, png, kind, size] of [['colour_olive', 'colour_olive', 'color', 1024], ['colour_sand', 'colour_sand', 'color', 1024], ['normal', 'normal', 'normal', 1024], ['orm', 'orm', 'mask', 512]] as const) {
  const small = join(dir, 'source', 'raw', `${png}_${size}.png`), made = join(dir, 'source', 'raw', `${png}.ktx2`);
  await sharp(join(dir, 'textures_master', `${png}.png`)).resize(size, size).png().toFile(small);
  const run = spawnSync(process.execPath, ['--import', 'tsx', join(repo, 'scripts/ktx-job.ts'), small, made, kind], { cwd: repo, encoding: 'utf8' });
  if (run.status !== 0) throw new Error(run.stderr);
  copyFileSync(made, join(out, (textures[key] = `textures/${name}_${png}.ktx2`)));
  console.log(`${textures[key]}: ${(statSync(join(out, textures[key])).size / 1024).toFixed(0)} KB`);
}
const { olive, sand } = { olive: textures.colour_olive, sand: textures.colour_sand };
const limits = spec.screenHeightMin.harness as number[];
writeFileSync(join(out, 'manifest.json'), JSON.stringify({
  manifestVersion: 1, id: spec.id, type: 'equipment', kind: 'parachute', version: spec.version,
  files: { canopy: `${name}_canopy.glb`, ground: `${name}_ground.glb`, textures: { normal: textures.normal, orm: textures.orm }, colours: { olive, sand } },
  material: { name: 'M_parachute', wrap: 'repeat', doubleSided: true, vertexColour: 'darkness: multiply the colour with it' },
  canopy: { origin: 'between the shoulders, where the risers are fixed', shapes: ['open', ...states], lods, riserHalfGapMetres: places.riserHalfGap },
  ground: { origin: 'on the ground, under the risers when he lets go; +Z is his heading', lods: lying, fall: [...moments.map((f, i) => ({ time: +((f - 1) / 30).toFixed(3), shape: falls[i] })), { time: spec.ground.rest, shape: null }] },
  harness: { nodes: { worn: 'harness_lod*', empty: 'harness_empty_lod*' }, lods: LEVELS.map((level) => ({ level, ...(limits[level] ? { screenHeightMin: limits[level] } : {}) })), hidesSockets: ['socket_back', 'socket_back_heavy', 'socket_smoke_l', 'socket_smoke_r', 'socket_grenade_c', 'socket_flashlight'] },
  wearers,
  provenance: { sources: ['Modelled and painted in this repo by script; no scans or photos'], license: 'Project-owned', authoredWith: 'Blender 5.3.1' },
}, null, 1).replace(/\[\s+([^[\]{}]*?)\s+\]/g, (_, a: string) => `[${a.replace(/\s*\n\s*/g, ' ')}]`) + '\n');
console.log('manifest.json written');
