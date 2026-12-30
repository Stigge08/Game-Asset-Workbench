/**
 * How far a held weapon sinks into the body in the shipped files, per character, weapon and clip:
 *
 *   npm run hold:check -- <weapon folder> <clip>[@<legs clip>] ... [--char a,b] [--anims <glb>] [--at 0,0.5]
 *
 * The weapon hangs in socket_hand_r as in the game (by its `hand` node when it has one); with @<legs clip> the pelvis and legs come from that clip
 * (asset contract, layering). Prints the deepest point per body region, how many sample points are inside, and
 * the bore's pitch (+ = muzzle up). Forearms and hands are left out: they hold the weapon.
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { NodeIO, type Document, type Node } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import * as THREE from 'three';
import { readClips } from './anims.js';

const ART = resolve('art'), argv = process.argv.slice(2);
const opt = (n: string) => { const i = argv.indexOf(n); return i < 0 ? undefined : argv.splice(i, 2)[1]; };
const only = opt('--char')?.split(','), animFile = opt('--anims') ?? join(ART, 'animations/male_operator/export/manifest.json');
const at = (opt('--at') ?? '0,0.5').split(',').map(Number);
const [weapon, ...clips] = argv;
if (!weapon || !clips.length) { console.error('usage: hold-check <weapon folder> <clip>[@<legs>] ...'); process.exit(2); }
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const read = async (f: string) => { const d = await io.read(f); await d.transform(dequantize()); return d; };
const manifest = (kind: string, id: string) => JSON.parse(readFileSync(join(ART, kind, id, 'export/manifest.json'), 'utf8'));
const near = (kind: string, id: string) => { const m = manifest(kind, id); const f = kind === 'characters' ? (m.files?.lods ?? m.lods)[0] : `${id}.glb`; return join(ART, kind, id, 'export', typeof f === 'string' ? f : f.file ?? f.path ?? f.url); };

const HANDS = /^(lowerarm|hand|thumb|index|middle|ring|pinky)/;
const region = (b: string) => /^(thigh|calf|foot|ball|toe)/.test(b) ? 'leg' : /^upperarm/.test(b) ? 'upperarm' : /^clavicle/.test(b) ? 'shoulder' : /^(head|neck)/.test(b) ? 'head' : 'trunk';

function pose(doc: Document, anim: Document, clip: string, part: number, keep: (n: string) => boolean) {
  const nodes = new Map(doc.getRoot().listNodes().map((n) => [n.getName(), n]));
  const a = anim.getRoot().listAnimations().find((x) => x.getName() === clip);
  if (!a) throw new Error(`clip ${clip} is missing`);
  for (const c of a.listChannels()) {
    const n = nodes.get(c.getTargetNode()!.getName()), s = c.getSampler()!, out = s.getOutput()!;
    if (!n || !keep(n.getName())) continue;
    const v = out.getElement(Math.round(part * (out.getCount() - 1)), []) as number[];
    if (c.getTargetPath() === 'rotation') n.setRotation(v as [number, number, number, number]);
    else if (c.getTargetPath() === 'translation') n.setTranslation(v as [number, number, number]);
  }
}

/** World triangles (9 numbers) and the bone that moves each most. */
function skinned(doc: Document) {
  const tri: number[] = [], bone: string[] = [], a = new THREE.Vector3();
  for (const n of doc.getRoot().listNodes()) {
    const mesh = n.getMesh(), skin = n.getSkin();
    if (!mesh || !skin) continue;
    const J = skin.listJoints(), ibm = skin.getInverseBindMatrices()!;
    const M = J.map((j, i) => new THREE.Matrix4().fromArray(j.getWorldMatrix()).multiply(new THREE.Matrix4().fromArray(ibm.getElement(i, []))));
    for (const p of mesh.listPrimitives()) {
      const P = p.getAttribute('POSITION')!, JA = p.getAttribute('JOINTS_0')!, WA = p.getAttribute('WEIGHTS_0')!, ix = p.getIndices()!;
      const v = new Float32Array(P.getCount() * 3), top: number[] = [];
      for (let i = 0; i < P.getCount(); i++) {
        const q = P.getElement(i, []), j = JA.getElement(i, []), w = WA.getElement(i, []), s = new THREE.Vector3();
        let sum = 0, t = 0;
        for (let k = 0; k < 4; k++) if (w[k] > 0) { s.addScaledVector(a.fromArray(q).applyMatrix4(M[j[k]]), w[k]); sum += w[k]; if (w[k] > w[t]) t = k; }
        s.multiplyScalar(1 / sum).toArray(v, i * 3); top.push(j[t]);
      }
      for (let i = 0; i < ix.getCount(); i += 3) {
        const c = [0, 1, 2].map((k) => ix.getScalar(i + k)), b = J[top[c[0]]].getName();
        if (HANDS.test(b)) continue;
        for (const k of c) tri.push(v[k * 3], v[k * 3 + 1], v[k * 3 + 2]);
        bone.push(b);
      }
    }
  }
  return { tri: Float32Array.from(tri), bone };
}

/** Points about every 12 mm over the weapon's surface, in its root space. */
function samples(doc: Document) {
  const seen = new Map<string, THREE.Vector3>(), v = [0, 1, 2].map(() => new THREE.Vector3());
  for (const n of doc.getRoot().listNodes()) for (const p of n.getMesh()?.listPrimitives() ?? []) {
    const P = p.getAttribute('POSITION')!, ix = p.getIndices()!, M = new THREE.Matrix4().fromArray(n.getWorldMatrix());
    for (let i = 0; i < ix.getCount(); i += 3) {
      v.forEach((q, k) => q.fromArray(P.getElement(ix.getScalar(i + k), [])).applyMatrix4(M));
      const m = Math.max(1, Math.ceil(Math.max(v[0].distanceTo(v[1]), v[1].distanceTo(v[2]), v[2].distanceTo(v[0])) / 0.012));
      for (let x = 0; x <= m; x++) for (let y = 0; y <= m - x; y++) {
        const q = new THREE.Vector3().addScaledVector(v[0], x / m).addScaledVector(v[1], y / m).addScaledVector(v[2], (m - x - y) / m);
        seen.set(q.toArray().map((c) => Math.round(c / 0.012)).join(), q);
      }
    }
  }
  return [...seen.values()];
}

const DIRS = [[1, .13, .07], [-1, .11, -.09], [.08, 1, .12], [.1, -.17, 1], [-.12, .09, -1], [.6, .6, .5], [-.6, .5, -.6]].map((d) => new THREE.Vector3(...d).normalize());
/** A point is inside when most rays from it first meet the back of a surface. */
function depths(pts: THREE.Vector3[], body: ReturnType<typeof skinned>) {
  const out: { d: number; region: string; p: THREE.Vector3; i: number }[] = [], T = new THREE.Triangle(), near = new THREE.Vector3(), box = new THREE.Box3().setFromPoints(pts).expandByScalar(0.02);
  const n = body.bone.length, t = body.tri;
  const bb = new THREE.Box3().setFromArray(t).intersect(box);
  if (bb.isEmpty()) return out;
  pts.forEach((p, i) => {
    if (!bb.containsPoint(p)) return;
    let back = 0;
    for (const d of DIRS) {
      let best = Infinity, side = 0;
      for (let k = 0, o = 0; k < n; k++, o += 9) {
        const ax = t[o], ay = t[o + 1], az = t[o + 2], e1x = t[o + 3] - ax, e1y = t[o + 4] - ay, e1z = t[o + 5] - az, e2x = t[o + 6] - ax, e2y = t[o + 7] - ay, e2z = t[o + 8] - az;
        const px = d.y * e2z - d.z * e2y, py = d.z * e2x - d.x * e2z, pz = d.x * e2y - d.y * e2x, det = e1x * px + e1y * py + e1z * pz;
        if (Math.abs(det) < 1e-14) continue;
        const sx = p.x - ax, sy = p.y - ay, sz = p.z - az, u = (sx * px + sy * py + sz * pz) / det;
        if (u < 0 || u > 1) continue;
        const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x, v = (d.x * qx + d.y * qy + d.z * qz) / det;
        if (v < 0 || u + v > 1) continue;
        const h = (e2x * qx + e2y * qy + e2z * qz) / det;
        if (h > 1e-6 && h < best) { best = h; side = det; }
      }
      if (side < 0) back++;
    }
    if (back < 5) return;
    let best = Infinity, b = '';
    for (let k = 0, o = 0; k < n; k++, o += 9) {
      T.a.fromArray(t, o); T.b.fromArray(t, o + 3); T.c.fromArray(t, o + 6);
      const d = T.closestPointToPoint(p, near).distanceToSquared(p);
      if (d < best) { best = d; b = body.bone[k]; }
    }
    out.push({ d: Math.sqrt(best), region: region(b), p, i });
  });
  return out;
}

const gunDoc = await read(near('weapons', weapon)), anim = await (animFile.endsWith('.json') ? readClips(read, animFile) : read(animFile)), gun = samples(gunDoc);
const own = gunDoc.getRoot().listNodes().find((n) => n.getName() === 'hand');       // a charge is held by this node instead of its origin
if (own) { const M = new THREE.Matrix4().fromArray(own.getWorldMatrix()).invert(); gun.forEach((p) => p.applyMatrix4(M)); }
const chars = readdirSync(join(ART, 'characters')).filter((c) => !c.startsWith('_') && existsSync(join(ART, 'characters', c, 'export/manifest.json')) && (!only || only.includes(c)));
console.log(`${weapon}: ${gun.length} points`);
for (const c of chars) {
  const doc = await read(near('characters', c));
  for (const spec of clips) for (const part of at) {
    const [up, legs] = spec.split('@');
    const upper = new Set<string>();
    const spine = doc.getRoot().listNodes().find((n) => n.getName() === 'spine_01')!, turn = (n: Node) => new THREE.Quaternion().fromArray(n.getWorldRotation());
    spine.traverse((n) => upper.add(n.getName()));
    pose(doc, anim, up, part, () => true);
    if (legs) {                                                 // the upper body keeps the direction it has in its own clip
      const own = turn(spine);
      pose(doc, anim, legs, part, (n) => !upper.has(n) || n === 'spine_01');
      spine.setRotation(turn(spine.getParentNode()!).invert().multiply(own).toArray() as [number, number, number, number]);
    }
    const hand = doc.getRoot().listNodes().find((n) => n.getName() === 'socket_hand_r')!;
    const W = new THREE.Matrix4().fromArray(hand.getWorldMatrix());
    const fwd = new THREE.Vector3(0, 0, 1).transformDirection(W);
    const hits = depths(gun.map((p) => p.clone().applyMatrix4(W)), skinned(doc));
    const by: Record<string, string> = {};
    for (const r of new Set(hits.map((h) => h.region))) {
      const l = hits.filter((h) => h.region === r), w = l.reduce((x, y) => (y.d > x.d ? y : x)), g = gun[w.i];
      by[r] = `${(w.d * 1000).toFixed(0)} mm (${l.length} pts, gun fwd ${(g.z * 1000).toFixed(0)} up ${(g.y * 1000).toFixed(0)} left ${(g.x * 1000).toFixed(0)})`;
    }
    console.log(`${c} ${spec} ${part}: pitch ${(Math.asin(fwd.y) * 57.2958).toFixed(0)} yaw ${(Math.atan2(fwd.x, fwd.z) * 57.2958).toFixed(0)}`, JSON.stringify(by));
  }
}
