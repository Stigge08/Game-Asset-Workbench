/**
 * Turn the grappling hook from Blender into its runtime package (docs/asset-contract.md, section 15).
 *
 *   npm run grapple:export -- art/equipment/grapple_generic        (after build.py with RAW=1, and TEX=1 once it is painted)
 */
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { Matrix4, Quaternion, Vector3 } from 'three';
import { emptyExport, finish, io, manifestText, round, texture, triangles } from './equipment-lib';

const dir = resolve(process.argv[2] ?? ''), repo = resolve(dir, '../../..'), json = (...p: string[]) => JSON.parse(readFileSync(join(dir, ...p), 'utf8'));
const spec = json('equipment.json'), places = json('source', 'raw', 'places.json'), out = join(dir, 'export'), name = spec.id.split('.')[1] as string;
const painted = existsSync(join(dir, 'textures_master', 'colour.png'));
emptyExport(out);
const doc = await io.read(join(dir, 'source', 'raw', 'grapple.glb')), nodes = doc.getRoot().listNodes();
const levels = (part: string) => nodes.filter((n) => n.getName().startsWith(`${part}_lod`)).sort((a, b) => a.getName().localeCompare(b.getName()))
  .map((n, level) => ({ level, node: n.getName(), triangles: triangles(n), ...(spec.screenHeightMin[part]?.[level] ? { screenHeightMin: spec.screenHeightMin[part][level] } : {}) }));
const parts = Object.fromEntries(['launcher', 'hook', 'rope', 'short'].map((p) => [p, levels(p)]));

/**
 * The launcher on the outside of his right thigh, muzzle down and grip to the rear, so far out that it just touches his clothes:
 * three boxes (frame with barrel, reel, grip) are pushed in from the side on to the trousers in his resting pose.
 */
const W = spec.worn, BOX: [number[], number[]][] = W.boxes;                    // [middle, half size]: up side of the launcher, against its bore, out from the leg
async function thigh(file: string, hidden: string[]) {
  const root = (await io.read(file)).getRoot(), bone = root.listNodes().find((n) => n.getName() === W.bone)!;
  const a = (W.direction * Math.PI) / 180, n = new Vector3(Math.sin(a), 0, Math.cos(a)), side = new Vector3(n.z, 0, -n.x), up = new Vector3(0, 1, 0);
  const F = new Matrix4().makeBasis(side, up, n).setPosition(new Matrix4().fromArray(bone.getWorldMatrix()).elements[12], W.height, -0.02), inv = F.clone().invert();
  const el: number[] = [], J: number[] = [], Q: number[] = [], sum = new Matrix4(), one = new Matrix4(), v = new Vector3();
  let far = 0;
  for (const node of root.listNodes()) {
    const skin = node.getSkin(), mesh = node.getMesh();
    if (!skin || !mesh || hidden.includes(node.getName())) continue;
    const ibm = skin.getInverseBindMatrices()!, joints = skin.listJoints(), bones = joints.map((j, i) => new Matrix4().fromArray(j.getWorldMatrix()).multiply(new Matrix4().fromArray(ibm.getElement(i, [] as number[]))));
    for (const p of mesh.listPrimitives()) {
      const pos = p.getAttribute('POSITION')!, ji = p.getAttribute('JOINTS_0')!, wi = p.getAttribute('WEIGHTS_0')!, ix = p.getIndices()!;
      const leg: boolean[] = [], pts = Array.from({ length: pos.getCount() }, (_, i) => {
        pos.getElement(i, el); ji.getElement(i, J); wi.getElement(i, Q); sum.elements.fill(0);
        let top = 0;
        for (let k = 0; k < 4; k++) if (Q[k] > 0) { if (Q[k] > Q[top]) top = k; one.copy(bones[J[k]]).multiplyScalar(Q[k]); for (let e = 0; e < 16; e++) sum.elements[e] += one.elements[e]; }
        leg.push(/^(thigh_r|calf_r|pelvis|helper_(glute|knee)\w*_r)/.test(joints[J[top]].getName()));
        return new Vector3().fromArray(el).applyMatrix4(sum).applyMatrix4(inv);
      });
      for (let i = 0; i < ix.getCount(); i += 3) {
        const [q, r, s] = [0, 1, 2].map((k) => ix.getScalar(i + k));
        if (!leg[q] || pts[q].z < 0 || pts[q].z > 0.3) continue;
        const m = Math.max(1, Math.ceil(Math.max(pts[q].distanceTo(pts[r]), pts[r].distanceTo(pts[s]), pts[s].distanceTo(pts[q])) / 0.012));
        for (let x = 0; x <= m; x++) for (let y = 0; y <= m - x; y++) {
          v.set(0, 0, 0).addScaledVector(pts[q], x / m).addScaledVector(pts[r], y / m).addScaledVector(pts[s], (m - x - y) / m);
          for (const [c, h] of BOX) if (Math.abs(v.x - c[0]) < h[0] && Math.abs(v.y - c[1]) < h[1]) far = Math.max(far, v.z + h[2]);
        }
      }
    }
  }
  // the package's own axes: +Z the way it shoots (down), +Y its sights (to the front)
  const at = F.clone().setPosition(new Vector3().setFromMatrixPosition(F).addScaledVector(n, far - W.sink).addScaledVector(side, 0)), y = side.clone(), z = up.clone().negate();
  const world = new Matrix4().makeBasis(new Vector3().crossVectors(y, z), y, z).setPosition(new Vector3(-W.back, 0, 0).applyMatrix4(at)), p = new Vector3(), q = new Quaternion();
  new Matrix4().fromArray(bone.getWorldMatrix()).invert().multiply(world).decompose(p, q, new Vector3());
  return { far, launcher: { bone: W.bone, position: round(p.toArray()), quaternion: round(q.toArray(), 5) } };
}
const wearers: Record<string, unknown> = {};
for (const c of readdirSync(join(repo, 'art/characters'))) {
  const file = join(repo, 'art/characters', c, 'export/manifest.json');
  if (c.startsWith('_') || !existsSync(file)) continue;
  const m = JSON.parse(readFileSync(file, 'utf8')), { far, launcher } = await thigh(join(repo, 'art/characters', c, 'export', m.files.lods[0].file), m.defaultHidden ?? []);
  if (far < 0.08 || far > 0.3) throw new Error(`${c}: no thigh found (${far})`);
  console.log(`${c}: launcher ${(far * 1000).toFixed(0)} mm out from the thigh bone`);
  wearers[m.id] = { versions: `^${m.version}`, launcher };
}
await finish(doc, out, `${name}.glb`, 'M_grapple', !painted);
const textures = painted ? { colour: await texture(dir, repo, name, 'colour', 'color', 512), normal: await texture(dir, repo, name, 'normal', 'normal', 512), orm: await texture(dir, repo, name, 'orm', 'mask', 256) } : {};
writeFileSync(join(out, 'manifest.json'), manifestText({
  manifestVersion: 1, id: spec.id, type: 'equipment', kind: 'grapple', version: spec.version,
  files: { model: `${name}.glb`, textures },
  material: { name: 'M_grapple', wrap: 'repeat', doubleSided: false, vertexColour: 'darkness: multiply the colour with it' },
  parts,
  rope: { radius: spec.rope.radius, length: spec.rope.length, piece: spec.rope.piece, short: spec.rope.short },
  // glTF axes: x left, y up, z forward, from the launcher's origin (its grip)
  hookLoaded: round([places.hookLoaded[2], places.hookLoaded[1], places.hookLoaded[0]]), ropeOut: round([places.ropeOut[2], places.ropeOut[1], places.ropeOut[0]]),
  wearers,
  provenance: { sources: ['Modelled in this repo by script; no scans or photos', 'Use after US Army FM 90-10-1 (1993), 5-12 and 5-13, and FM 3-06.11 (2002), 3-11 (public domain)'], license: 'Project-owned', authoredWith: 'Blender 5.3.1' },
}));
console.log('manifest.json written');
