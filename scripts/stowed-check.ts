/**
 * How deep the guns on the back get into head, arms and legs while clips play:
 *
 *   npm run stow:check -- <clip,clip,...> [<character> ...]
 *
 * For whole-body clips in which the guns stay on the back (swimming, climbing). From the bone straight out through each point of the gun
 * to the cloth: what lies inside counts. Every other frame, all medium guns and both launchers of the pairings, with the character's own stowFit.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { NodeIO, type Node } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
import * as THREE from 'three';
import { readClips } from './anims.js';

const [names, ...only] = process.argv.slice(2), who = only.length ? only : ['rugged_operator'];
if (!names) throw new Error('usage: npm run stow:check -- <clip,clip,...> [<character> ...]');
const GUNS: [string, string][] = [['rifle_generic', 'socket_back'], ['smg_generic', 'socket_back'], ['marksman_generic', 'socket_back'], ['lmg_generic', 'socket_back'], ['launcher_generic', 'socket_back_heavy']];
/** bone, its end, and the largest thickness looked at (m). */
const PARTS: [string, string, string, number][] = ['l', 'r'].flatMap((s) => [['leg', `thigh_${s}`, `calf_${s}`, 0.13], ['leg', `calf_${s}`, `foot_${s}`, 0.10], ['foot', `foot_${s}`, `ball_${s}`, 0.09], ['arm', `upperarm_${s}`, `lowerarm_${s}`, 0.10], ['arm', `lowerarm_${s}`, `hand_${s}`, 0.08], ['arm', `hand_${s}`, `middle_01_${s}`, 0.06]] as [string, string, string, number][]);
PARTS.push(['head', 'head', 'socket_head', 0.16]);

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const read = async (f: string) => { const d = await io.read(f); await d.transform(dequantize()); return d; };
const json = (f: string) => JSON.parse(readFileSync(f, 'utf8')), world = (n: Node) => new THREE.Matrix4().fromArray(n.getWorldMatrix());
const anim = await readClips(read, 'art/animations/male_operator/export/manifest.json');
const guns = new Map<string, THREE.Vector3[]>();
for (const [id] of GUNS) {
  const seen = new Map<string, THREE.Vector3>();
  for (const n of (await read(`art/weapons/${id}/export/${json(`art/weapons/${id}/export/manifest.json`).files.model}`)).getRoot().listNodes()) for (const p of n.getMesh()?.listPrimitives() ?? []) {
    const P = p.getAttribute('POSITION')!, M = world(n); if (/lod[1-9]/.test(n.getName())) continue;
    for (let i = 0; i < P.getCount(); i++) { const v = new THREE.Vector3().fromArray(P.getElement(i, [])).applyMatrix4(M); seen.set(v.toArray().map((x) => Math.round(x / 0.012)).join(), v); }      // a point about every 12 mm
  }
  guns.set(id, [...seen.values()]);
}

for (const c of who) {
  const m = json(join('art/characters', c, 'export/manifest.json')), doc = await read(join('art/characters', c, 'export', m.files.lods[0].file)), nodes = new Map(doc.getRoot().listNodes().map((n) => [n.getName(), n]));
  for (const name of names.split(',')) {
    const clip = anim.getRoot().listAnimations().find((a) => a.getName() === name); if (!clip) throw new Error(`no clip ${name}`);
    const chans = clip.listChannels(), frames = Math.max(...chans.map((x) => x.getSampler()!.getOutput()!.getCount())), length = Math.max(...chans.map((x) => x.getSampler()!.getInput()!.getMax([])[0])), worst: Record<string, [number, number]> = {};
    for (let f = 0; f < frames; f += 2) {
      const u = f / Math.max(1, frames - 1);
      for (const x of chans) {
        const n = nodes.get(x.getTargetNode()!.getName()), o = x.getSampler()!.getOutput()!; if (!n) continue;
        const v = o.getElement(Math.round(u * (o.getCount() - 1)), []) as number[];
        if (x.getTargetPath() === 'rotation') n.setRotation(v as [number, number, number, number]); else if (x.getTargetPath() === 'translation') n.setTranslation(v as [number, number, number]);
      }
      const tris = new Map<string, THREE.Vector3[]>(), t = new THREE.Vector3();
      for (const n of nodes.values()) {
        const mesh = n.getMesh(), skin = n.getSkin(); if (!mesh || !skin || (m.defaultHidden ?? []).includes(n.getName())) continue;
        const J = skin.listJoints(), ib = skin.getInverseBindMatrices()!, B = J.map((j, i) => world(j).multiply(new THREE.Matrix4().fromArray(ib.getElement(i, [])))), jn = J.map((j) => j.getName());
        for (const p of mesh.listPrimitives()) {
          const P = p.getAttribute('POSITION')!, JA = p.getAttribute('JOINTS_0')!, WA = p.getAttribute('WEIGHTS_0')!, ix = p.getIndices()!, top: string[] = [];
          const v = Array.from({ length: P.getCount() }, (_, i) => { const q = P.getElement(i, []), j = JA.getElement(i, []), w = WA.getElement(i, []), s = new THREE.Vector3(); let k0 = 0; w.forEach((x, k) => { if (x > w[k0]) k0 = k; if (x > 0) s.addScaledVector(t.fromArray(q).applyMatrix4(B[j[k]]), x); }); top.push(jn[j[k0]]); return s; });
          for (let i = 0; i < ix.getCount(); i += 3) {
            const a = ix.getScalar(i), b = top[a], s = b.slice(-2), key = /^(thigh|calf|helper_(kn|gl))/.test(b) ? `leg${s}` : /^(foot|ball)/.test(b) ? `foot${s}` : /^(upperarm|lowerarm|hand|thumb|index|middle|ring|pinky|helper_(del|elb))/.test(b) ? `arm${s}` : /^head/.test(b) ? 'head' : '';
            if (key) (tris.get(key) ?? tris.set(key, []).get(key)!).push(v[a], v[ix.getScalar(i + 1)], v[ix.getScalar(i + 2)]);
          }
        }
      }
      for (const [id, socket] of GUNS) {
        const fit = m.stowFit?.[`weapon.${id}`], M = world(nodes.get(socket)!); if (fit) M.multiply(new THREE.Matrix4().compose(new THREE.Vector3().fromArray(fit.position), new THREE.Quaternion().fromArray(fit.quaternion), new THREE.Vector3(1, 1, 1)));
        const pts = guns.get(id)!.map((p) => p.clone().applyMatrix4(M));
        for (const [part, from, to, far] of PARTS) {
          const a = new THREE.Vector3().setFromMatrixPosition(world(nodes.get(from)!)), b = nodes.get(to) ? new THREE.Vector3().setFromMatrixPosition(world(nodes.get(to)!)) : a, line = new THREE.Line3(a, b), key = part === 'head' ? 'head' : part + from.slice(-2), T = tris.get(key) ?? [], o = new THREE.Vector3(), hit = new THREE.Vector3();
          for (const p of pts) {
            line.closestPointToPoint(p, true, o); const r = p.distanceTo(o); if (r > far || r < 1e-4) continue;
            const ray = new THREE.Ray(o.clone(), p.clone().sub(o).divideScalar(r)); let out = 0;
            for (let i = 0; i < T.length; i += 3) if (ray.intersectTriangle(T[i], T[i + 1], T[i + 2], false, hit)) out = Math.max(out, Math.min(hit.distanceTo(o), far + 0.03));
            const k = `${id.replace('_generic', '')} in ${key}`; if (out - r > 0.004 && out - r > (worst[k]?.[0] ?? 0)) worst[k] = [out - r, u * length];
          }
        }
      }
    }
    console.log(`${c} ${name}: ${Object.entries(worst).map(([k, [d, at]]) => `${k} ${Math.round(d * 1000)} mm at ${at.toFixed(2)} s`).join(', ') || 'clear'}`);
  }
}
