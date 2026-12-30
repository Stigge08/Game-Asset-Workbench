/**
 * Places for what is carried on a body or a gun (asset contract, sections 3 and 4):
 *
 *   npm run places [-- <asset folder name> ...]          write the places into the exported files
 *   npm run places -- --check [<character> ...]          how far each carried item gets into guns, limbs, ground and other items
 *
 * An asset's places.json says where they are. A character's place is either on the skin of its clothes,
 *   { "on": "spine_03", "dir": 113, "height": 1.18 }     dir: degrees from straight ahead, + to its left; height in metres, standing in `idle`; "aside": metres to the side of the middle, for a face that does not look away from the body
 * or on the top of a shoulder, { "on": "spine_03", "left": -0.215, "forward": -0.01, "tilt": 15 }. A gun's is { "at": [forward, up, left] } in mm.
 * `item` names the thing his class carries there; those go into the manifest as `carries`. Charges and the repair tool are written smaller than
 * they are in the hand (`size` below): the place's node is turned for the item and scaled, so the item still hangs on it with no offset.
 * They are written as plain nodes: only the JSON part of a GLB changes, so meshes, textures, bones and clips stay byte for byte.
 * Run it again after an export of the asset; scripts/char.ts does that after stage 09.
 */
import { spawn } from 'node:child_process';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { NodeIO, type Document, type Node } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import * as THREE from 'three';
import { readClips } from './anims.js';

interface Place { on?: string; dir?: number; height?: number; aside?: number; sink?: number; left?: number; forward?: number; tilt?: number; at?: number[]; item?: string }
interface Item { id: string; size: [number, number, number]; centre: [number, number, number]; round?: boolean; tipped?: boolean; turn?: THREE.Matrix4 }
/** The item each place is made for: size left, up, forward (m), the middle of that box from the item's origin. */
const PACK: Item = { id: 'medpack', size: [0.12, 0.092, 0.043], centre: [0, 0, 0.0215] };
const SMOKE: Item = { id: 'smoke_grenade', size: [0.052, 0.132, 0.054], centre: [0, -0.001, 0.002], round: true };
const GRENADE: Item = { id: 'grenade_generic', size: [0.062, 0.088, 0.066], centre: [0, 0.01, 0], round: true, tipped: true };
const LIGHT: Item = { id: 'flashlight', size: [0.03, 0.034, 0.076], centre: [0, -0.017, 0] };
/** An item hung on the leg smaller than it is: `box` is its bounds (min, max) in its own axes; side, up and out say which of these point to the soldier's side, up and away from him. */
function hung(id: string, scale: number, box: [number[], number[]], side: number[], up: number[], out: number[]): Item {
  const v = (a: number[]) => new THREE.Vector3().fromArray(a), axes = [v(side), v(up), v(out)], lo = v(box[0]), hi = v(box[1]), mid = lo.clone().add(hi).multiplyScalar(0.5), ext = hi.sub(lo);
  const size = axes.map((a) => Math.abs(a.dot(ext)) * scale) as Item['size'];
  const turn = new THREE.Matrix4().makeBasis(axes[0], axes[1], axes[2]).transpose().scale(v([scale, scale, scale]));       // item axes to place axes
  turn.setPosition(mid.applyMatrix4(turn).negate().add(v([0, 0, size[2] / 2])));                                            // its back on the clothes, its middle on the place
  return { id, size, centre: [0, 0, size[2] / 2], turn };
}
const HUNG: Record<string, Item> = {
  breach_pack: hung('breach_pack', 0.5, [[-0.114, 0, -0.142], [0.114, 0.089, 0.196]], [-1, 0, 0], [0, 0, 1], [0, 1, 0]),
  proximity_bomb: hung('proximity_bomb', 0.48, [[-0.127, 0, -0.133], [0.099, 0.069, 0.112]], [1, 0, 0], [0, 0, -1], [0, 1, 0]),
  repair_tool: hung('repair_tool', 0.7, [[-0.033, -0.101, -0.069], [0.033, 0.114, 0.24]], [0, -1, 0], [0, 0, -1], [1, 0, 0]),
};
const itemOf = (socket: string, p: Place) => HUNG[p.item ?? ''] ?? ITEMS[socket];
export const ITEMS: Record<string, Item> = { socket_pack_l: PACK, socket_pack_r: PACK, socket_grenade_c: GRENADE, socket_smoke_l: SMOKE, socket_smoke_r: SMOKE, socket_flashlight: LIGHT };
const POSES: [clip: string, part: number, gun?: string, legs?: string][] = [
  ['idle', 0], ['walk', 0], ['walk', 0.25], ['walk', 0.5], ['walk', 0.75], ['walk_back', 0], ['walk_back', 0.5], ['crouch_walk', 0], ['crouch_walk', 0.5], ['run', 0], ['run', 0.5], ['sprint', 0.25], ['crouch_idle', 0], ['ready_medium', 0, 'rifle_generic'], ['ready_medium', 0, 'rifle_generic', 'crouch_idle'],
  ['aim_medium', 0, 'rifle_generic'], ['aim_medium', 0, 'rifle_generic', 'crouch_idle'], ['aim_light', 0, 'pistol_generic'], ['aim_heavy', 0, 'launcher_generic'],
  ['prone_idle', 0, 'rifle_generic'], ['aim_prone_medium', 0, 'rifle_generic'], ['prone_crawl', 0, 'rifle_generic'], ['prone_crawl', 0.5, 'rifle_generic'], ['aim_prone_heavy', 0, 'launcher_generic'], ['aim_prone_light', 0, 'pistol_generic'],
];

const ART = resolve('art'), argv = process.argv.slice(2), check = argv.includes('--check'), only = argv.filter((a) => !a.startsWith('--'));
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const read = async (f: string) => { const d = await io.read(f); await d.transform(dequantize()); return d; };
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), mat = (n: Node) => new THREE.Matrix4().fromArray(n.getWorldMatrix());
const json = (f: string) => JSON.parse(readFileSync(f, 'utf8'));
type Rig = { doc: Document; nodes: Map<string, Node>; rest: Map<Node, [number[], number[]]> };
interface Skin { v: THREE.Vector3[]; tri: number[]; bone: string[] }
const REGION = (b: string) => /^(hand|thumb|index|middle|ring|pinky|lowerarm|upperarm|helper_(del|elb))/.test(b) ? 'arm' : /^(thigh|calf|foot|ball|helper_(kn|gl))/.test(b) ? 'leg' : /^(head|neck)/.test(b) ? 'head' : 'trunk';

function pose(r: Rig, anim: Document, clip: string, part: number, legs?: string) {
  const play = (name: string, p: number, keep: (n: Node) => boolean) => {
    const a = anim.getRoot().listAnimations().find((x) => x.getName() === name);
    if (!a) throw new Error(`clip ${name} is missing`);
    for (const c of a.listChannels()) {
      const n = r.nodes.get(c.getTargetNode()!.getName()), o = c.getSampler()!.getOutput()!;
      if (!n || !keep(n)) continue;
      const v = o.getElement(Math.round(p * (o.getCount() - 1)), []) as number[];
      if (c.getTargetPath() === 'rotation') n.setRotation(v as [number, number, number, number]);
      else if (c.getTargetPath() === 'translation') n.setTranslation(v as [number, number, number]);
    }
  };
  for (const [n, [t, q]] of r.rest) { n.setTranslation(t as [number, number, number]); n.setRotation(q as [number, number, number, number]); }
  play(clip, part, () => true);
  if (!legs) return;
  const spine = r.nodes.get('spine_01')!, upper = new Set<Node>(), q = (n: Node) => new THREE.Quaternion().fromArray(n.getWorldRotation());
  spine.traverse((n) => { upper.add(n); });
  const own = q(spine);
  play(legs, 0, (n) => !upper.has(n));
  spine.setRotation(q(spine.getParentNode()!).invert().multiply(own).toArray() as [number, number, number, number]);
}

function skinned(doc: Document): Skin {
  const out: Skin = { v: [], tri: [], bone: [] }, p0 = V();
  for (const n of doc.getRoot().listNodes()) {
    const mesh = n.getMesh(), skin = n.getSkin();
    if (!mesh || !skin) continue;
    const J = skin.listJoints(), ib = skin.getInverseBindMatrices()!, B = J.map((j, i) => mat(j).multiply(new THREE.Matrix4().fromArray(ib.getElement(i, []))));
    for (const p of mesh.listPrimitives()) {
      const P = p.getAttribute('POSITION')!, JA = p.getAttribute('JOINTS_0')!, WA = p.getAttribute('WEIGHTS_0')!, ix = p.getIndices()!, base = out.v.length, top: number[] = [];
      for (let i = 0; i < P.getCount(); i++) {
        const q = P.getElement(i, []), j = JA.getElement(i, []), w = WA.getElement(i, []), s = V();
        let sum = 0, t = 0;
        for (let k = 0; k < 4; k++) if (w[k] > 0) { s.addScaledVector(p0.fromArray(q).applyMatrix4(B[j[k]]), w[k]); sum += w[k]; if (w[k] > w[t]) t = k; }
        out.v.push(s.multiplyScalar(1 / sum)); top.push(j[t]);
      }
      for (let i = 0; i < ix.getCount(); i += 3) { for (let k = 0; k < 3; k++) out.tri.push(base + ix.getScalar(i + k)); out.bone.push(J[top[ix.getScalar(i)]].getName()); }
    }
  }
  return out;
}

/** Points about every `step` over a triangle. */
function fill(a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, step: number, out: number[]) {
  const m = Math.max(1, Math.ceil(Math.max(a.distanceTo(b), b.distanceTo(c), c.distanceTo(a)) / step));
  for (let x = 0; x <= m; x++) for (let y = 0; y <= m - x; y++) { const z = m - x - y; out.push((a.x * x + b.x * y + c.x * z) / m, (a.y * x + b.y * y + c.y * z) / m, (a.z * x + b.z * y + c.z * z) / m); }
}

const pathOf = (kind: string, name: string) => join(ART, kind, name, 'export');
const lod0 = (name: string) => join(pathOf('characters', name), json(join(pathOf('characters', name), 'manifest.json')).files.lods[0].file);
async function rig(name: string): Promise<Rig> {
  const doc = await read(lod0(name)), list = doc.getRoot().listNodes();
  return { doc, nodes: new Map(list.map((n) => [n.getName(), n])), rest: new Map(list.map((n) => [n, [n.getTranslation(), n.getRotation()] as [number[], number[]]])) };
}
const clips = () => readClips(read, join(ART, 'animations/male_operator/export/manifest.json'));

/** Where a character's places are: node transforms under their bones, found on its clothes as it stands in `idle`. */
async function solve(name: string, spec: Record<string, Place>, r: Rig, anim: Document) {
  pose(r, anim, 'idle', 0);
  const s = skinned(r.doc), out: Record<string, { parent: string; matrix: THREE.Matrix4; turn?: THREE.Matrix4 }> = {}, hit = V();
  for (const [socket, p] of Object.entries(spec)) {
    const item = itemOf(socket, p), half = item.size.map((x) => x / 2), limb = REGION(p.on!);
    if (!r.nodes.has(p.on!)) throw new Error(`${name} ${socket}: no bone ${p.on}`);
    const solid = s.bone.map((b) => p.height === undefined ? REGION(b) === 'trunk' : REGION(b) === 'trunk' || (limb === 'leg' && REGION(b) === 'leg'));
    const cast = (o: THREE.Vector3, d: THREE.Vector3) => {
      const ray = new THREE.Ray(o, d); let best = Infinity;
      for (let i = 0; i < s.bone.length; i++) if (solid[i] && ray.intersectTriangle(s.v[s.tri[i * 3]], s.v[s.tri[i * 3 + 1]], s.v[s.tri[i * 3 + 2]], false, hit)) best = Math.min(best, hit.distanceTo(o));
      return best;
    };
    const F = new THREE.Matrix4();
    if (p.height !== undefined) {
      const a = THREE.MathUtils.degToRad(p.dir!), n = V(Math.sin(a), 0, Math.cos(a)), side = V(n.z, 0, -n.x), c = V(0, p.height, -0.02).addScaledVector(n, 0.8).addScaledVector(side, p.aside ?? 0), ds: number[] = [];
      for (const u of item.round ? [-0.3, 0, 0.3] : [-0.6, -0.2, 0.2, 0.6]) for (const v of [-0.8, 0, 0.8]) ds.push(cast(c.clone().addScaledVector(side, u * half[0]).setY(p.height + v * half[1]), n.clone().negate()));
      ds.sort((x, y) => x - y);
      const back = item.round ? half[2] - item.centre[2] : 0;                                 // the item's origin from the clothes
      F.makeBasis(side, V(0, 1, 0), n).setPosition(c.addScaledVector(n, -ds[2] - (p.sink ?? 0.004) + back));
      if (item.tipped) {                                                                       // as socket_grenade_l and _r: turned for the fingers of the hand that takes it
        const f = V(0.71, 0, 0.71).applyAxisAngle(V(0, 1, 0), a + Math.PI / 2).normalize(), up = V(-0.5, 0.71, 0.5).applyAxisAngle(V(0, 1, 0), a + Math.PI / 2);
        up.addScaledVector(f, -up.dot(f)).normalize();
        const at = V().setFromMatrixPosition(F);
        F.makeBasis(V().crossVectors(up, f), up, f).setPosition(at);
      }
    } else {
      const t = THREE.MathUtils.degToRad(p.tilt ?? 0), fwd = V(0, Math.sin(t), Math.cos(t)), out_ = V(0, fwd.z, -fwd.y), c = V(p.left!, 1.5, p.forward!), ds: number[] = [];
      for (const u of [-0.8, 0, 0.8]) for (const v of [-0.4, 0, 0.4]) ds.push(cast(c.clone().add(V(u * half[0])).addScaledVector(fwd, v * half[2]).addScaledVector(out_, 0.5), out_.clone().negate()));
      ds.sort((x, y) => x - y);
      F.makeBasis(V(-1), out_.clone().negate(), fwd).setPosition(c.addScaledVector(out_, 0.5 - ds[1] - (p.sink ?? 0.003)));       // clamp down on the strap: the lamp stands on it, upside down
    }
    const local = mat(r.nodes.get(p.on!)!).invert().multiply(F), pos = V(), q = new THREE.Quaternion(), sc = V();
    local.decompose(pos, q, sc);
    if (sc.distanceTo(V(1, 1, 1)) > 0.01) throw new Error(`${name} ${socket}: the bone is scaled`);
    out[socket] = { parent: p.on!, matrix: new THREE.Matrix4().compose(pos, q, V(1, 1, 1)), turn: item.turn };
  }
  return out;
}

/** Adds or moves nodes in the JSON part of a GLB; the binary part is copied as it is. */
function patch(file: string, add: Record<string, { parent: string; matrix: THREE.Matrix4; turn?: THREE.Matrix4 }>) {
  const b = readFileSync(file), len = b.readUInt32LE(12), g = JSON.parse(b.subarray(20, 20 + len).toString('utf8')) as { nodes: { name?: string; children?: number[]; translation?: number[]; rotation?: number[]; scale?: number[] }[] };
  for (const [name, { parent, matrix, turn }] of Object.entries(add)) {
    const p = V(), q = new THREE.Quaternion(), sc = V(); (turn ? matrix.clone().multiply(turn) : matrix).decompose(p, q, sc);
    const at = g.nodes.findIndex((n) => n.name === parent);
    if (at < 0) throw new Error(`${file}: no node ${parent}`);
    let i = g.nodes.findIndex((n) => n.name === name);
    if (i < 0) i = g.nodes.push({ name }) - 1;
    for (const n of g.nodes) if (n.children?.includes(i)) { n.children = n.children.filter((c) => c !== i); if (!n.children.length) delete n.children; }
    (g.nodes[at].children ??= []).push(i);
    g.nodes[i].translation = p.toArray().map((x) => +x.toFixed(5)); g.nodes[i].rotation = q.toArray().map((x) => +x.toFixed(6));
    if (turn) g.nodes[i].scale = sc.toArray().map((x) => +x.toFixed(4)); else delete g.nodes[i].scale;
  }
  let text = Buffer.from(JSON.stringify(g), 'utf8');
  text = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, 0x20)]);
  const rest = b.subarray(20 + len), head = Buffer.from(b.subarray(0, 20));
  head.writeUInt32LE(20 + text.length + rest.length, 8); head.writeUInt32LE(text.length, 12);
  writeFileSync(file, Buffer.concat([head, text, rest]));
}

async function checkCharacter(name: string, all: Record<string, Place>) {
  const other = Object.values(all).some((p) => p.item), spec = Object.fromEntries(Object.entries(all).filter(([k, p]) => !other || p.item || !k.startsWith('socket_pack')));   // a place his class leaves empty is not measured
  const r = await rig(name), anim = await clips(), places = await solve(name, spec, r, anim), man = json(join(pathOf('characters', name), 'manifest.json')), guns = new Map<string, number[]>();
  const gun = async (id: string) => {
    if (!guns.has(id)) {
      const d = await read(join(pathOf('weapons', id), `${id}.glb`)), pts: number[] = [];
      for (const n of d.getRoot().listNodes()) for (const p of n.getMesh()?.listPrimitives() ?? []) { const P = p.getAttribute('POSITION')!, ix = p.getIndices()!, W = mat(n), v = (i: number) => V().fromArray(P.getElement(ix.getScalar(i), [])).applyMatrix4(W); for (let i = 0; i < ix.getCount(); i += 3) fill(v(i), v(i + 1), v(i + 2), 0.012, pts); }
      guns.set(id, pts);
    }
    return guns.get(id)!;
  };
  const moved = (pts: number[], M: THREE.Matrix4, out: number[] = []) => { const v = V(); for (let i = 0; i < pts.length; i += 3) { v.fromArray(pts, i).applyMatrix4(M); out.push(v.x, v.y, v.z); } return out; };
  const boxPts = (it: Item) => { const o: number[] = [], h = it.size.map((x) => x / 2), S = [-1, -0.5, 0, 0.5, 1]; for (const x of S) for (const y of S) for (const z of S) if (Math.max(Math.abs(x), Math.abs(y), Math.abs(z)) === 1) o.push(it.centre[0] + x * h[0], it.centre[1] + y * h[1], it.centre[2] + z * h[2]); return o; };
  const worst: Record<string, Record<string, [number, string]>> = {};
  const note = (s: string, what: string, d: number, at: string) => { if (d > 0.003 && d > (worst[s]?.[what]?.[0] ?? 0)) (worst[s] ??= {})[what] = [d, at]; };
  for (const [clip, part, g, legs] of POSES) {
    pose(r, anim, clip, part, legs);
    const s = skinned(r.doc), obs: Record<string, number[]> = { arm: [], leg: [], head: [], trunk: [], gun: [], stowed: [], ground: [] }, label = `${clip}${legs ? ' crouched' : ''}${part ? ' ' + part : ''}`;
    s.bone.forEach((b, i) => fill(s.v[s.tri[i * 3]], s.v[s.tri[i * 3 + 1]], s.v[s.tri[i * 3 + 2]], 0.012, obs[REGION(b)]));
    if (g) moved(await gun(g), mat(r.nodes.get('socket_hand_r')!), obs.gun);
    for (const [id, sock] of [['rifle_generic', 'socket_back'], ['launcher_generic', 'socket_back_heavy'], ['pistol_generic', 'socket_holster_r']]) if (id !== g) {
      const f = man.stowFit?.[`weapon.${id}`] ?? { position: [0, 0, 0], quaternion: [0, 0, 0, 1] };
      moved(await gun(id), mat(r.nodes.get(sock)!).multiply(new THREE.Matrix4().compose(V().fromArray(f.position), new THREE.Quaternion().fromArray(f.quaternion), V(1, 1, 1))), obs.stowed);
    }
    const at = Object.fromEntries(Object.entries(places).map(([k, p]) => [k, mat(r.nodes.get(p.parent)!).multiply(p.matrix)])) as Record<string, THREE.Matrix4>;
    for (const k of ['socket_grenade_l', 'socket_grenade_r']) at[k] = mat(r.nodes.get(k)!);
    for (const k of Object.keys(places)) {
      const it = itemOf(k, spec[k]), e = at[k].clone().invert().elements, h = it.size.map((x) => x / 2), own = REGION(places[k].parent);
      const depth = (o: number[]) => { let d = 0; for (let i = 0; i < o.length; i += 3) { const x = o[i], y = o[i + 1], z = o[i + 2]; let m = Infinity; for (let a = 0; a < 3 && m > d; a++) m = Math.min(m, h[a] - Math.abs(e[a] * x + e[a + 4] * y + e[a + 8] * z + e[a + 12] - it.centre[a])); if (m > d) d = m; } return d; };
      for (const [what, o] of Object.entries(obs)) if (what !== own) note(k, what, depth(o), label);
      if (clip === 'idle') note(k, 'own clothes', depth(obs[own]), label);
      for (const [j, M] of Object.entries(at)) if (j !== k) note(k, j.slice(7), depth(moved(boxPts(spec[j] ? itemOf(j, spec[j]) : GRENADE), M)), label);
      const q = moved(boxPts(it), at[k]); let low = 0; for (let i = 1; i < q.length; i += 3) low = Math.max(low, -q[i]); note(k, 'ground', low, label);
    }
  }
  console.log(`## ${name}: mm inside, at the worst of ${POSES.length} poses`);
  for (const k of Object.keys(places)) console.log(`  ${k.padEnd(18)} ${Object.entries(worst[k] ?? {}).map(([w, [d, a]]) => `${w} ${(d * 1000).toFixed(0)} (${a})`).join(', ') || 'clear'}`);
}

const assets = ['characters', 'weapons'].flatMap((kind) => readdirSync(join(ART, kind)).filter((n) => existsSync(join(ART, kind, n, 'places.json')) && existsSync(join(pathOf(kind, n), 'manifest.json')) && (!only.length || only.includes(n))).map((name) => ({ kind, name })));
if (only.length && !assets.length) { console.error(`no places.json for ${only.join(', ')}`); process.exit(2); }
if (check) {
  const chars = assets.filter((a) => a.kind === 'characters');
  if (chars.length > 1) {                                   // one process each, side by side
    const done = await Promise.all(chars.map((c) => new Promise<[string, number]>((ok) => { const p = spawn(process.execPath, ['node_modules/tsx/dist/cli.mjs', 'scripts/places.ts', '--check', c.name]); let t = ''; p.stdout.on('data', (d) => { t += d; }); p.stderr.on('data', (d) => { t += d; }); p.on('close', (n) => ok([t, n ?? 1])); })));
    done.forEach(([t]) => process.stdout.write(t)); process.exit(done.some(([, n]) => n) ? 1 : 0);
  }
  for (const c of chars) await checkCharacter(c.name, json(join(ART, 'characters', c.name, 'places.json')));
} else {
  const anim = assets.some((a) => a.kind === 'characters') ? await clips() : undefined;
  for (const { kind, name } of assets) {
    const dir = pathOf(kind, name), spec = json(join(ART, kind, name, 'places.json')) as Record<string, Place>, mf = join(dir, 'manifest.json'), m = json(mf), names = Object.keys(spec);
    if (kind === 'characters') {
      const at = await solve(name, spec, await rig(name), anim!);
      for (const l of m.files.lods) patch(join(dir, l.file), at);
      m.sockets = [...new Set([...m.sockets, ...names])];
      const carries: Record<string, string[]> = {};
      for (const [k, p] of Object.entries(spec)) if (p.item) (carries[`weapon.${p.item}`] ??= []).push(k);
      if (Object.keys(carries).length) m.carries = carries; else delete m.carries;
    } else {
      const at = Object.fromEntries(Object.entries(spec).map(([k, p]) => [k, { parent: name, matrix: new THREE.Matrix4().makeTranslation(p.at![2] / 1000, p.at![1] / 1000, p.at![0] / 1000) }]));
      for (const f of [m.files.model, m.files.closeUp].filter(Boolean)) patch(join(dir, f), at);
      m.nodes = [...new Set([...(m.nodes ?? []), ...names])].sort();
      if (m.nodeFrames) for (const k of names) m.nodeFrames[k] = { origin_fwd_up_left_m: spec[k].at!.map((x) => x / 1000), forward: [1, 0, 0], up: [0, 1, 0] };
    }
    writeFileSync(mf, JSON.stringify(m, null, 2) + '\n');
    console.log(`${name}: ${names.join(', ')}`);
  }
}
