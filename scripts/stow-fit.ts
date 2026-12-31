/**
 * Fits the stowed long guns to each character's back: npm run stow:fit [-- --write] [-- <character> ...]
 *
 * The stow sockets are the same for every character and gun, but backs and guns differ. For every
 * character this finds the small shift and turn that lay each medium weapon, and the launcher over it,
 * as close to the back as they go without sinking in, in standing, walking and running poses together.
 * The pistol gets one fixed shift into the shared holster.
 * A gun that the search cannot place well has its own fit in the character's character.json, under `stow_fit`; it is used as it stands;
 * `launcherTip` there sets how far the launcher over it is tipped (degrees).
 * --write stores the result as `stowFit` in the character's export manifest (asset contract, section 3).
 * Run it after exporting a character or a long gun.
 */
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { NodeIO, type Document, type Node } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import * as THREE from 'three';
import { readClips } from './anims.js';

const ART = resolve('art');
const CELL = 0.006, SPAN = 400;
const POSES: [string, number][] = [['idle', 0], ['idle', 0.5], ['walk', 0.25], ['run', 0.25]]; // clip, part of its length
const CLEAR = -0.006;                      // at the tightest places the gun presses this far into cloth and webbing
const SINK = 0.04;                         // share of the gun that may press into cloth and pouches
const MAX = { lift: 0.06, pitch: 14, roll: 12 };
const LIMBS = /^(clavicle|upperarm|lowerarm|hand|thumb|index|middle|ring|pinky|thigh|calf|foot|ball|toe)/; // arms hang outside the guns; legs swing clear or brush the barrel
/** The pistol, on every character: 24 mm back on the thigh and 9 mm in, so the slide runs down the middle of the template's holster channel. */
const HOLSTERED: Fit = { position: [0.009, -0.024, 0], quaternion: [0, 0, 0, 1] };
const write = process.argv.includes('--write');
const only = process.argv.slice(2).filter((a) => !a.startsWith('--'));
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
interface Fit { position: number[]; quaternion: number[] }
type Field = Float32Array;

const manifests = (dir: string) => readdirSync(join(ART, dir)).map((d) => join(ART, dir, d, 'export')).filter((d) => existsSync(join(d, 'manifest.json')))
  .map((d) => ({ dir: d, m: JSON.parse(readFileSync(join(d, 'manifest.json'), 'utf8')) }));
const read = async (file: string) => { const d = await io.read(file); await d.transform(dequantize()); return d; };
const mat = (n: Node) => new THREE.Matrix4().fromArray(n.getWorldMatrix());

/** Triangles in world space, 9 numbers each; without the limbs. */
function triangles(doc: Document): Float32Array {
  const out: number[] = [];
  for (const n of doc.getRoot().listNodes()) {
    const mesh = n.getMesh(), skin = n.getSkin();
    if (!mesh) continue;
    const joints = skin?.listJoints() ?? [];
    const ibm = skin?.getInverseBindMatrices();
    const bone = joints.map((j, i) => mat(j).multiply(new THREE.Matrix4().fromArray(ibm!.getElement(i, []))));
    const world = mat(n);
    for (const p of mesh.listPrimitives()) {
      const pos = p.getAttribute('POSITION')!, J = p.getAttribute('JOINTS_0'), W = p.getAttribute('WEIGHTS_0'), idx = p.getIndices();
      const v: (THREE.Vector3 | null)[] = [];
      for (let i = 0; i < pos.getCount(); i++) {
        const a = new THREE.Vector3().fromArray(pos.getElement(i, []));
        if (!skin || !J || !W) { v.push(a.applyMatrix4(world)); continue; }
        const j = J.getElement(i, []), w = W.getElement(i, []), s = new THREE.Vector3();
        let sum = 0, top = 0;
        for (let k = 0; k < 4; k++) if (w[k] > 0) { s.addScaledVector(a.clone().applyMatrix4(bone[j[k]]), w[k]); sum += w[k]; if (w[k] > w[top]) top = k; }
        v.push(LIMBS.test(joints[j[top]].getName()) ? null : s.multiplyScalar(1 / sum));
      }
      const count = idx ? idx.getCount() : v.length;
      for (let i = 0; i < count; i += 3) {
        const t = [0, 1, 2].map((k) => v[idx ? idx.getScalar(i + k) : i + k]);
        if (t.every((q) => q)) out.push(...t.flatMap((q) => q!.toArray()));
      }
    }
  }
  return Float32Array.from(out);
}

/** Per cell of the socket's (forward, up) plane: the lowest or highest left coordinate. NaN: empty. */
function field(tris: Float32Array, to: THREE.Matrix4, lowest: boolean): Field {
  const h = new Float32Array(SPAN * SPAN).fill(NaN), v = [0, 1, 2].map(() => new THREE.Vector3());
  const cell = (x: number) => Math.floor(x / CELL) + SPAN / 2;
  const put = (i: number, j: number, x: number) => {
    if (i < 0 || j < 0 || i >= SPAN || j >= SPAN) return;
    const o = h[i * SPAN + j];
    if (Number.isNaN(o) || (lowest ? x < o : x > o)) h[i * SPAN + j] = x;
  };
  for (let t = 0; t < tris.length; t += 9) {
    v.forEach((q, i) => q.fromArray(tris, t + i * 3).applyMatrix4(to));       // x left, y up, z forward
    v.forEach((q) => put(cell(q.z), cell(q.y), q.x));
    const [a, b, c] = v, d = (b.z - a.z) * (c.y - a.y) - (b.y - a.y) * (c.z - a.z);
    if (Math.abs(d) < 1e-12) continue;
    const z0 = Math.max(0, cell(Math.min(a.z, b.z, c.z))), z1 = Math.min(SPAN - 1, cell(Math.max(a.z, b.z, c.z)));
    const y0 = Math.max(0, cell(Math.min(a.y, b.y, c.y))), y1 = Math.min(SPAN - 1, cell(Math.max(a.y, b.y, c.y)));
    for (let i = z0; i <= z1; i++) for (let j = y0; j <= y1; j++) {
      const z = (i + 0.5 - SPAN / 2) * CELL, y = (j + 0.5 - SPAN / 2) * CELL;
      const p = ((z - a.z) * (c.y - a.y) - (y - a.y) * (c.z - a.z)) / d, q = ((b.z - a.z) * (y - a.y) - (b.y - a.y) * (z - a.z)) / d;
      if (p >= 0 && q >= 0 && p + q <= 1) put(i, j, a.x + p * (b.x - a.x) + q * (c.x - a.x));
    }
  }
  return h;
}
const highest = (...f: Field[]) => f.reduce((a, b) => a.map((x, i) => (Number.isNaN(x) ? b[i] : Number.isNaN(b[i]) ? x : Math.max(x, b[i]))));

/** How far the gun must be lifted for at most SINK of it to press in, and how far it then hangs off on average. */
function rest(gun: Field, back: Field) {
  const gaps: number[] = [];
  for (let i = 0; i < gun.length; i++) if (!Number.isNaN(gun[i]) && !Number.isNaN(back[i])) gaps.push(gun[i] - back[i]);
  if (gaps.length < 20) return { lift: 0, float: 0 };
  gaps.sort((a, b) => a - b);
  const lift = Math.max(CLEAR - gaps[Math.floor(gaps.length * SINK)], -0.018 - gaps[0]);        // and nothing deeper than 18 mm
  return { lift, float: gaps.reduce((s, g) => s + Math.min(0.12, Math.max(0, g + lift)), 0) / gaps.length };
}

function pose(doc: Document, anim: Document, clip: string, part: number) {
  const nodes = new Map(doc.getRoot().listNodes().map((n) => [n.getName(), n]));
  const a = anim.getRoot().listAnimations().find((x) => x.getName() === clip);
  if (!a) throw new Error(`clip ${clip} is missing`);
  for (const c of a.listChannels()) {
    const n = nodes.get(c.getTargetNode()!.getName()), s = c.getSampler()!, out = s.getOutput()!;
    if (!n) continue;
    const v: number[] = out.getElement(Math.min(out.getCount() - 1, Math.round(part * (out.getCount() - 1))), []);
    if (c.getTargetPath() === 'rotation') n.setRotation(v as [number, number, number, number]);
    else if (c.getTargetPath() === 'translation') n.setTranslation(v as [number, number, number]);
  }
}
const turned = (lift: number, pitch: number, roll: number, along = 0, up = 0) => new THREE.Matrix4().makeTranslation(lift, up, along)
  .multiply(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(0, THREE.MathUtils.degToRad(pitch), THREE.MathUtils.degToRad(roll), 'YZX')));

/** Best lift, pitch (about the gun's up axis), roll (about the bore) and slide along the back over all poses. */
function best(gun: Float32Array, backs: Field[]) {
  let top = { cost: Infinity, lift: 0, pitch: 0, roll: 0, along: 0, up: 0, float: 0 };
  const attempt = (pitch: number, roll: number, along: number, up: number) => {
    if (Math.abs(pitch) > MAX.pitch || Math.abs(roll) > MAX.roll) return;
    const low = field(gun, turned(0, pitch, roll, along, up), true);
    const r = backs.map((b) => rest(low, b)), lift = Math.max(...r.map((x) => x.lift));
    const float = r.reduce((s, x) => s + x.float + lift - x.lift, 0) / r.length;
    const cost = float + 0.0004 * Math.abs(roll) + 0.0001 * Math.abs(pitch) + 0.15 * Math.hypot(along, up) + Math.max(0, Math.abs(lift) - MAX.lift);
    if (cost < top.cost) top = { cost, lift, pitch, roll, along, up, float };
  };
  for (const along of [-0.12, -0.08, -0.04, 0]) for (const up of [-0.04, 0, 0.04]) for (const p of [-6, -2, 2, 6]) for (const r of [-6, 0, 6]) attempt(p, r, along, up);
  for (const step of [2, 1]) { const { pitch, roll, along, up } = top; for (const p of [-step, 0, step]) for (const r of [-step, 0, step]) for (const a of [-step, 0, step]) attempt(pitch + p, roll + r, Math.max(-0.12, along + a * 0.01), up); }
  return top;
}
const asFit = (m: THREE.Matrix4): Fit => {
  const p = new THREE.Vector3(), q = new THREE.Quaternion();
  m.decompose(p, q, new THREE.Vector3());
  return { position: p.toArray().map((x) => +x.toFixed(4)), quaternion: q.toArray().map((x) => +x.toFixed(5)) };
};

const guns = manifests('weapons').filter(({ m }) => (m.slot ?? 'medium') === 'medium'), heavy = manifests('weapons').find(({ m }) => m.slot === 'heavy')!;
const mesh = new Map<string, Float32Array>();
for (const g of [...guns, heavy]) mesh.set(g.m.id, triangles(await read(join(g.dir, g.m.files.model))));
const anims = new Map<string, Document>();
for (const { dir, m } of manifests('animations')) anims.set(m.id, await readClips(read, join(dir, 'manifest.json')));
for (const { dir, m } of manifests('characters')) {
  if (only.length && !only.some((o) => m.id.endsWith(o))) continue;
  const doc = await read(join(dir, m.files.lods[0].file)), node = (n: string) => doc.getRoot().listNodes().find((x) => x.getName() === n)!;
  const backs: Field[] = [];
  let toMedium = new THREE.Matrix4();
  for (const [clip, part] of POSES) {
    pose(doc, anims.get(m.animations.id)!, clip, part);
    const inv = mat(node('socket_back')).invert();
    backs.push(field(triangles(doc), inv, false));
    toMedium = inv.multiply(mat(node('socket_back_heavy')));                 // both sockets ride on spine_03: the same in every pose
  }
  const spec = join(dir, '..', 'character.json'), given: Record<string, Fit & { launcherTip?: number }> = existsSync(spec) ? JSON.parse(readFileSync(spec, 'utf8')).stow_fit ?? {} : {};
  const fit: Record<string, Fit & { over?: Record<string, Fit> }> = {}, over: Record<string, Fit> = {};
  for (const g of guns) {
    const set = given[g.m.id];
    const b = set ? null : best(mesh.get(g.m.id)!, backs);
    const M = b ? turned(b.lift, b.pitch, b.roll, b.along, b.up) : new THREE.Matrix4().compose(new THREE.Vector3().fromArray(set.position), new THREE.Quaternion().fromArray(set.quaternion), new THREE.Vector3(1, 1, 1));
    const now = backs.map((x) => rest(field(mesh.get(g.m.id)!, new THREE.Matrix4(), true), x)), was = now.reduce((s, x) => s + x.float - x.lift, 0) / now.length;
    fit[g.m.id] = asFit(M);
    // The launcher lies over the back and this gun; its left axis points away from the back too.
    const under = field(mesh.get(g.m.id)!, M, false), covers = backs.map((x) => highest(x, under));
    const L = mesh.get(heavy.m.id)!;
    let h = { cost: Infinity, move: new THREE.Matrix4(), float: 0, lift: 0, turn: 0 };
    for (let turn = set?.launcherTip ?? -14; turn <= (set?.launcherTip ?? 14); turn += 2) {                            // tips the tube's ends toward or away from the back
      const axis = new THREE.Vector3(1, 0, 0).applyQuaternion(new THREE.Quaternion()).cross(new THREE.Vector3(0, 0, 1).transformDirection(toMedium)).normalize();
      const at = new THREE.Vector3().setFromMatrixPosition(toMedium);
      const R = new THREE.Matrix4().makeTranslation(at.x, at.y, at.z).multiply(new THREE.Matrix4().makeRotationAxis(axis, THREE.MathUtils.degToRad(turn))).multiply(new THREE.Matrix4().makeTranslation(-at.x, -at.y, -at.z));
      const low = field(L, R.clone().multiply(toMedium), true), r = covers.map((c) => rest(low, c)), lift = Math.max(...r.map((x) => x.lift));
      const float = r.reduce((s, x) => s + x.float + lift - x.lift, 0) / r.length;
      if (float < h.cost) h = { cost: float, move: new THREE.Matrix4().makeTranslation(lift, 0, 0).multiply(R), float, lift, turn };
    }
    over[g.m.id] = asFit(toMedium.clone().invert().multiply(h.move).multiply(toMedium));
    const mm = (x: number) => Math.round(x * 1000);
    console.log(`${m.id} ${g.m.id}: ${b ? `moved ${mm(b.lift)} mm, up the back ${-mm(b.along)}, across ${mm(b.up)}, tipped ${b.pitch.toFixed(1)}, rolled ${b.roll.toFixed(1)} deg; off the back ${mm(was)} -> ${mm(b.float)} mm` : 'as set in character.json'} | launcher over it: moved ${mm(h.lift)} mm, tipped ${h.turn}`);
  }
  fit[heavy.m.id] = { ...over['weapon.rifle_generic'], over };
  for (const { m: w } of manifests('weapons')) if (w.slot === 'light') fit[w.id] = HOLSTERED;
  if (write) {
    const file = join(dir, 'manifest.json');
    writeFileSync(file, `${JSON.stringify({ ...JSON.parse(readFileSync(file, 'utf8')), stowFit: fit }, null, 2)}\n`);
  }
}
