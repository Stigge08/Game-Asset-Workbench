/**
 * How far the parachute's pack and straps get into what a character carries, during the jump:
 *
 *   npm run equipment:check [-- <character> ...]
 *
 * Reads the exported packages. Each carried item is taken as its box, so the numbers are a little on the safe side.
 * What gets in deeper than a few millimetres belongs in `harness.hidesSockets` (asset contract, section 13).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { NodeIO, getBounds, type Document, type Node } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import * as THREE from 'three';
import { readClips } from './anims.js';

const POSES: [string, number, string][] = [['skydive_idle', 0, 'harness_lod0'], ['skydive_dive', 0.5, 'harness_lod0'], ['parachute_idle', 0, 'harness_empty_lod0'], ['parachute_flare', 1, 'harness_empty_lod0'], ['parachute_land', 0.15, 'harness_empty_lod0'], ['parachute_land', 0.4, 'harness_empty_lod0']];
/** What hangs in the places that are the same for every class; `carries` in the manifest gives the rest. */
const COMMON: Record<string, string> = { socket_grenade_l: 'grenade_generic', socket_grenade_r: 'grenade_generic', socket_grenade_c: 'grenade_generic', socket_smoke_l: 'smoke_grenade', socket_smoke_r: 'smoke_grenade', socket_flashlight: 'flashlight', socket_holster_r: 'pistol_generic' };

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const read = async (f: string) => { const d = await io.read(f); await d.transform(dequantize()); return d; };
const json = (f: string) => JSON.parse(readFileSync(f, 'utf8')), world = (n: Node) => new THREE.Matrix4().fromArray(n.getWorldMatrix());
const chute = 'art/equipment/parachute_generic/export', pack = json(join(chute, 'manifest.json')), hidden = new Set<string>(pack.harness.hidesSockets);
const anim = await readClips(read, 'art/animations/male_operator/export/manifest.json'), clips = new Map(anim.getRoot().listAnimations().map((a) => [a.getName(), a]));
const boxes = new Map<string, THREE.Box3>();
const box = async (item: string) => {
  if (!boxes.has(item)) { const f = json(`art/weapons/${item}/export/manifest.json`).files.model, b = getBounds((await read(`art/weapons/${item}/export/${f}`)).getRoot().listScenes()[0]); boxes.set(item, new THREE.Box3(new THREE.Vector3(...b.min), new THREE.Vector3(...b.max))); }
  return boxes.get(item)!;
};
const pose = (nodes: Map<string, Node>, clip: string, part: number) => {
  for (const c of clips.get(clip)!.listChannels()) {
    const n = nodes.get(c.getTargetNode()!.getName()), o = c.getSampler()!.getOutput()!; if (!n) continue;
    const v = o.getElement(Math.round(part * (o.getCount() - 1)), []) as number[];
    if (c.getTargetPath() === 'rotation') n.setRotation(v as [number, number, number, number]); else if (c.getTargetPath() === 'translation') n.setTranslation(v as [number, number, number]);
  }
};
const named = (d: Document) => new Map(d.getRoot().listNodes().map((n) => [n.getName(), n]));

/** Points about every 6 mm over a skinned mesh, as it is posed now. */
function points(node: Node) {
  const skin = node.getSkin()!, ib = skin.getInverseBindMatrices()!, B = skin.listJoints().map((j, i) => world(j).multiply(new THREE.Matrix4().fromArray(ib.getElement(i, [])))), out: THREE.Vector3[] = [], t = new THREE.Vector3();
  for (const p of node.getMesh()!.listPrimitives()) {
    const P = p.getAttribute('POSITION')!, J = p.getAttribute('JOINTS_0')!, W = p.getAttribute('WEIGHTS_0')!, ix = p.getIndices()!;
    const v = Array.from({ length: P.getCount() }, (_, i) => { const q = P.getElement(i, []), j = J.getElement(i, []), w = W.getElement(i, []), s = new THREE.Vector3(); w.forEach((x, k) => { if (x > 0) s.addScaledVector(t.fromArray(q).applyMatrix4(B[j[k]]), x); }); return s; });
    for (let i = 0; i < ix.getCount(); i += 3) {
      const [a, b, c] = [0, 1, 2].map((k) => v[ix.getScalar(i + k)]), m = Math.max(1, Math.ceil(Math.max(a.distanceTo(b), b.distanceTo(c), c.distanceTo(a)) / 0.006));
      for (let x = 0; x <= m; x++) for (let y = 0; y <= m - x; y++) out.push(new THREE.Vector3().addScaledVector(a, x / m).addScaledVector(b, y / m).addScaledVector(c, (m - x - y) / m));
    }
  }
  return out;
}

const only = process.argv.slice(2);
for (const [id, w] of Object.entries(pack.wearers) as [string, { file: string }][]) {
  const who = id.split('.')[1]; if (only.length && !only.includes(who)) continue;
  const m = json(`art/characters/${who}/export/manifest.json`), body = named(await read(`art/characters/${who}/export/${m.files.lods[0].file}`)), worn = named(await read(join(chute, w.file)));
  const items: Record<string, string> = { ...COMMON }; for (const [item, at] of Object.entries((m.carries ?? {}) as Record<string, string[]>)) for (const s of at) items[s] = item.split('.')[1];
  const deep: Record<string, [number, string]> = {};
  for (const [clip, part, mesh] of POSES) {
    pose(body, clip, part); pose(worn, clip, part);
    const pts = points(worn.get(mesh)!), p = new THREE.Vector3();
    for (const [socket, item] of Object.entries(items)) {
      const node = body.get(socket); if (!node) continue;
      const M = world(node), inv = M.clone().invert(), size = M.getMaxScaleOnAxis(), b = await box(item);
      for (const q of pts) {
        p.copy(q).applyMatrix4(inv);
        const d = size * Math.min(p.x - b.min.x, b.max.x - p.x, p.y - b.min.y, b.max.y - p.y, p.z - b.min.z, b.max.z - p.z);
        if (d > 0.003 && d > (deep[socket]?.[0] ?? 0)) deep[socket] = [d, clip];
      }
    }
  }
  const shown = Object.entries(deep).filter(([s]) => !hidden.has(s)), away = Object.entries(deep).filter(([s]) => hidden.has(s)), say = (l: typeof shown) => l.map(([s, [d, c]]) => `${s} ${Math.round(d * 1000)} mm (${c})`).join(', ') || 'none';
  console.log(`${who}: in what stays visible: ${say(shown)}\n   in what the game hides: ${say(away)}`);
}
