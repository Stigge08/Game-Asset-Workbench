/**
 * Turn the rappelling rope from Blender into its runtime package (docs/asset-contract.md, section 14).
 *
 *   npm run rope:export -- art/equipment/rappel_rope_generic        (after build.py with RAW=1 TEX=1)
 */
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { Matrix4, Quaternion, Vector3 } from 'three';
import { emptyExport, finish, io, manifestText, round, texture, triangles } from './equipment-lib';

const dir = resolve(process.argv[2] ?? ''), repo = resolve(dir, '../../..'), json = (...p: string[]) => JSON.parse(readFileSync(join(dir, ...p), 'utf8'));
const spec = json('equipment.json'), places = json('source', 'raw', 'places.json'), out = join(dir, 'export'), name = spec.id.split('.')[1] as string;
emptyExport(out);
const doc = await io.read(join(dir, 'source', 'raw', 'rope.glb')), nodes = doc.getRoot().listNodes();
const levels = (part: string) => nodes.filter((n) => n.getName().startsWith(`${part}_lod`)).sort((a, b) => a.getName().localeCompare(b.getName()))
  .map((n, level) => ({ level, node: n.getName(), triangles: triangles(n), ...(spec.screenHeightMin[part]?.[level] ? { screenHeightMin: spec.screenHeightMin[part][level] } : {}) }));
const parts = Object.fromEntries(['rope', 'short', 'top', 'end', 'coil', 'hook', 'sling', 'clip'].map((p) => [p, levels(p)]));

/** How far his front stands out at height y, from the character's own package in its resting pose (the outermost point within 15 mm of the middle and from 30 mm below to 50 mm above). */
async function front(file: string, hidden: string[], y: number) {
  const root = (await io.read(file)).getRoot(), pelvis = root.listNodes().find((n) => n.getName() === 'pelvis')!;
  let far = -1;
  const el: number[] = [], J: number[] = [], W: number[] = [], sum = new Matrix4(), one = new Matrix4();
  for (const node of root.listNodes()) {
    const skin = node.getSkin(), mesh = node.getMesh();
    if (!skin || !mesh || hidden.includes(node.getName())) continue;
    const ibm = skin.getInverseBindMatrices()!, bones = skin.listJoints().map((j, i) => new Matrix4().fromArray(j.getWorldMatrix()).multiply(new Matrix4().fromArray(ibm.getElement(i, [] as number[]))));
    for (const p of mesh.listPrimitives()) {
      const pos = p.getAttribute('POSITION')!, joints = p.getAttribute('JOINTS_0')!, weights = p.getAttribute('WEIGHTS_0')!, ix = p.getIndices()!;
      const pts = Array.from({ length: pos.getCount() }, (_, i) => {
        pos.getElement(i, el); joints.getElement(i, J); weights.getElement(i, W);
        sum.elements.fill(0);
        for (let k = 0; k < 4; k++) if (W[k] > 0) { one.copy(bones[J[k]]).multiplyScalar(W[k]); for (let e = 0; e < 16; e++) sum.elements[e] += one.elements[e]; }
        return new Vector3().fromArray(el).applyMatrix4(sum);
      });
      for (let i = 0; i < ix.getCount(); i += 3) {                              // rays from the front through nine points
        const [a, b, c] = [0, 1, 2].map((k) => pts[ix.getScalar(i + k)]), d = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y);
        if (Math.abs(d) < 1e-12) continue;
        for (const x of [-0.015, 0, 0.015]) for (const dy of [-0.03, 0, 0.03, 0.05]) {
          const u = ((x - a.x) * (c.y - a.y) - (c.x - a.x) * (y + dy - a.y)) / d, v = ((b.x - a.x) * (y + dy - a.y) - (x - a.x) * (b.y - a.y)) / d;
          if (u >= 0 && v >= 0 && u + v <= 1) far = Math.max(far, a.z + u * (b.z - a.z) + v * (c.z - a.z));
        }
      }
    }
  }
  const p = new Vector3(), q = new Quaternion();
  new Matrix4().fromArray(pelvis.getWorldMatrix()).invert().multiply(new Matrix4().makeTranslation(0, y, far + 0.003)).decompose(p, q, new Vector3());
  return { far, clip: { bone: 'pelvis', position: round(p.toArray()), quaternion: round(q.toArray(), 5) } };
}
// The clip lies on the belt: the same height on every body, only as far out as his clothes are thick.
const wearers: Record<string, unknown> = {};
for (const c of readdirSync(join(repo, 'art/characters'))) {
  const file = join(repo, 'art/characters', c, 'export/manifest.json');
  if (c.startsWith('_') || !existsSync(file)) continue;
  const m = JSON.parse(readFileSync(file, 'utf8')), { far, clip } = await front(join(repo, 'art/characters', c, 'export', m.files.lods[0].file), m.defaultHidden ?? [], spec.clip.height);
  if (far < 0.05 || far > 0.4) throw new Error(`${c}: no belt found (${far})`);
  console.log(`${c}: belt ${(far * 1000).toFixed(0)} mm ahead of his middle`);
  wearers[m.id] = { versions: `^${m.version}`, clip };
}
await finish(doc, out, `${name}.glb`, 'M_rappel_rope', false);
const textures = { colour: await texture(dir, repo, name, 'colour', 'color', 512), normal: await texture(dir, repo, name, 'normal', 'normal', 512), orm: await texture(dir, repo, name, 'orm', 'mask', 256) };
writeFileSync(join(out, 'manifest.json'), manifestText({
  manifestVersion: 1, id: spec.id, type: 'equipment', kind: 'rope', version: spec.version,
  files: { model: `${name}.glb`, textures },
  material: { name: 'M_rappel_rope', wrap: 'repeat', doubleSided: false, vertexColour: 'darkness: multiply the colour with it' },
  parts,
  rope: { radius: spec.rope.radius, length: spec.rope.length, piece: spec.rope.piece, short: spec.rope.short, start: places.ropeStart },
  sling: { length: spec.sling.length, loose: spec.sling.loose, hookFoot: places.hookFoot, clipBow: [0, places.clipBow[1], round([-places.clipBow[0]])[0]] },
  wearers,
  provenance: { sources: ['Modelled and painted in this repo by script; no scans or photos', 'Position on the rope after US Army TC 21-24, Rappelling (public domain)'], license: 'Project-owned', authoredWith: 'Blender 5.3.1' },
}));
console.log('manifest.json written');
