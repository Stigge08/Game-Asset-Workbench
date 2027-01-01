/**
 * Validator self-test: builds tiny fixture packages in a temp dir and checks that
 * every class of broken reference produces an actionable error.
 *
 *   npm test
 */
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Document, NodeIO } from '@gltf-transform/core';

const repo = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const io = new NodeIO();

/** The first 80 bytes of a KTX2 file: all the validator reads of a ground texture. */
function ktx2(path: string, w: number, h: number, levels: number) {
  const b = Buffer.alloc(80);
  Buffer.from([0xab, 0x4b, 0x54, 0x58, 0x20, 0x32, 0x30, 0xbb, 0x0d, 0x0a, 0x1a, 0x0a]).copy(b);
  b.writeUInt32LE(w, 20); b.writeUInt32LE(h, 24); b.writeUInt32LE(levels, 40);
  writeFileSync(path, b);
}

/** A skinned-free stand-in: a node hierarchy with the given names and one animation. */
async function glb(path: string, nodes: string[], anim?: { name: string; duration: number }, morphs?: string[]) {
  const doc = new Document();
  const buf = doc.createBuffer();
  const scene = doc.createScene();
  const created = nodes.map((n) => doc.createNode(n));
  created.forEach((n, i) => (i === 0 ? scene.addChild(n) : created[0].addChild(n)));
  if (morphs) created[0].setMesh(doc.createMesh('m').setExtras({ targetNames: morphs }));
  if (anim) {
    const input = doc.createAccessor().setType('SCALAR').setArray(new Float32Array([0, anim.duration])).setBuffer(buf);
    const output = doc.createAccessor().setType('VEC3').setArray(new Float32Array([0, 0, 0, 0, 0.1, 0])).setBuffer(buf);
    const sampler = doc.createAnimationSampler().setInput(input).setOutput(output);
    const channel = doc.createAnimationChannel().setTargetNode(created[0]).setTargetPath('translation').setSampler(sampler);
    doc.createAnimation(anim.name).addSampler(sampler).addChannel(channel);
  }
  await io.write(path, doc);
}

function pkg(root: string, cat: string, name: string, manifest: object) {
  const dir = join(root, 'art', cat, name, 'export');
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, 'manifest.json'), JSON.stringify(manifest, null, 2));
  return dir;
}

async function main() {
  const root = mkdtempSync(join(tmpdir(), 'gaw-validate-'));
  let failed = 0;
  try {
    // Valid animation package + character + weapon (contract 0.9); then broken copies.
    const okA = pkg(root, 'animations', 'good_class', {
      manifestVersion: 1, id: 'animations.good_class', type: 'animations', version: '0.1.0', bodyClass: 'good_class',
      files: { animations: 'good_class_anims.glb', animationsLater: 'good_class_later.glb' }, skeleton: { root: 'root' },
      clips: [{ name: 'swim', file: 'animationsLater', loop: true, markers: [{ name: 'splash', time: 1.5 }] }, { name: 'walk', loop: true, referenceSpeed: 1.4, markers: [{ name: 'foot_l_down', time: 0.5 }],
                canopy: { packed: [[0, 1], [0.5, 0]], bow_l: [[0, 0]] }, nodeTracks: { grip: { along: [[0, 0], [0.5, 0.1]], visible: [[0, 1]] } }, handItem: { node: 'grip', socket: 'socket_hand_l', from: 0, to: 0.5, position: [0, 0, 0], quaternion: [0, 0, 0, 1] } }],
      provenance: { sources: ['test'] },
    });
    await glb(join(okA, 'good_class_anims.glb'), ['root', 'pelvis', 'head'], { name: 'walk', duration: 1.07 });
    await glb(join(okA, 'good_class_later.glb'), ['root', 'pelvis', 'head'], { name: 'swim', duration: 2 });
    const ok = pkg(root, 'characters', 'good', {
      manifestVersion: 1, id: 'character.good', type: 'character', version: '0.1.0', bodyClass: 'good_class',
      animations: { id: 'animations.good_class', versions: '^0.1.0' },
      files: { lods: [{ level: 0, file: 'good_lod0.glb' }] },
      skeleton: { root: 'root' },
      sockets: ['socket_hand_r', 'socket_hand_l', 'socket_back', 'socket_back_heavy', 'socket_holster_r', 'socket_grenade_l', 'socket_grenade_r', 'socket_tool', 'socket_head', 'socket_grenade_c', 'socket_smoke_l', 'socket_smoke_r', 'socket_pack_l', 'socket_pack_r', 'socket_flashlight'],
      hitRegions: { head: ['head'] },
      pairings: [{ with: 'weapon.rifle', versions: '^0.1.0', clips: ['walk'] }],
      provenance: { sources: ['test'] },
    });
    const bones = ['root', 'pelvis', 'head', 'socket_hand_r', 'socket_hand_l', 'socket_back', 'socket_back_heavy', 'socket_holster_r', 'socket_grenade_l', 'socket_grenade_r', 'socket_tool', 'socket_head', 'socket_grenade_c', 'socket_smoke_l', 'socket_smoke_r', 'socket_pack_l', 'socket_pack_r', 'socket_flashlight'];
    await glb(join(ok, 'good_lod0.glb'), bones);
    const w = pkg(root, 'weapons', 'rifle', {
      manifestVersion: 1, id: 'weapon.rifle', type: 'weapon', version: '0.1.0', files: { model: 'rifle.glb' },
      provenance: { sources: ['test'] },
    });
    await glb(join(w, 'rifle.glb'), ['grip', 'support_hand', 'muzzle', 'magazine', 'stock_butt']);

    const vehicle = {
      body: 'body', wheels: [{ name: 'fl', wheel: 'wheel_fl', upright: 'upright_fl', radius: 0.5, centre: [0.9, 0.5, 1.6] }],
      suspension: { bump: 0.1, droop: 0.1, kinematics: { travel: [-0.1, 0, 0.1], lateral: [0, 0, 0] } },
      joints: [{ bone: 'door_fl', axis: [0, 1, 0], minDeg: 0, maxDeg: 68 }],
      secondary: [{ bones: ['antenna_01'], weights: [1], hz: 1.2, damping: 0.1, leverM: 1 }],
      seats: [{ name: 'driver', node: 'seat_driver', door: 'door_fl', entry: null }],
    };
    const car = pkg(root, 'vehicles', 'car', {
      manifestVersion: 1, id: 'vehicle.car', type: 'vehicle', version: '0.1.0', files: { lods: [{ level: 0, file: 'car.glb' }] }, vehicle, provenance: { sources: ['test'] },
    });
    const carBones = ['root', 'body', 'wheel_fl', 'upright_fl', 'door_fl', 'antenna_01', 'seat_driver'];
    await glb(join(car, 'car.glb'), carBones);
    const { suspension: _, ...noSuspension } = vehicle;
    const rotor = { bone: 'main_rotor', axis: [0, 1, 0], rpm: 290, radius: 6, blades: ['blade_1'], blur: 'main_rotor_blur' };
    const pilot = [{ name: 'driver', node: 'seat_driver', door: 'door_fl', entry: null, controls: true }];
    const heliPkg = (n: string, r: object, more: object = { seats: pilot }) => pkg(root, 'vehicles', n, {
      manifestVersion: 1, id: `vehicle.${n}`, type: 'vehicle', version: '0.1.0', vehicleClass: 'attack_helicopter', files: { lods: [{ level: 0, file: 'h.glb' }] }, vehicle: { ...noSuspension, rotors: [r], ...more }, provenance: { sources: ['test'] },
    });
    const heliBones = [...carBones, 'main_rotor', 'blade_1', 'main_rotor_blur'];
    await glb(join(heliPkg('heli', rotor, { seats: pilot, slides: [{ bone: 'door_fl', axis: [0, 0, -1], min: 0, max: 2.4, kind: 'door' }] }), 'h.glb'), heliBones);
    const side = (k: string) => ({ side: 1, roll: `track_${k}`, pitch: 0.16, links: 87, sprocket: 'wheel_fl', teeth: 12, idler: 'wheel_fl', idlerRadius: 0.3, wheels: [{ wheel: 'wheel_fl', arm: 'upright_fl', track: 'body', centre: [1, 0.4, 2], radius: 0.36 }] });
    const { wheels: _w, ...noWheels } = noSuspension;
    const tankPkg = (n: string, more: object) => pkg(root, 'vehicles', n, {
      manifestVersion: 1, id: `vehicle.${n}`, type: 'vehicle', version: '0.1.0', vehicleClass: 'tank', files: { lods: [{ level: 0, file: 't.glb' }] }, provenance: { sources: ['test'] },
      vehicle: { ...noWheels, seats: pilot, tracks: [side('l'), side('r')], suspension: { bump: 0.2, droop: 0.1, armLength: 0.4, armRise: 0.2 }, gun: { bone: 'body', recoil: 0.3, muzzle: 'body' }, joints: [{ bone: 'body', axis: [0, 1, 0], kind: 'turret', continuous: true }], ...more },
    });
    await glb(join(tankPkg('tank', {}), 't.glb'), carBones, undefined, ['track_l', 'track_r']);
    const strutWheel = { name: 'fl', wheel: 'wheel_fl', upright: 'upright_fl', carrier: 'body', steerSign: 1, radius: 0.5, centre: [0.9, 0.5, 1.6] }, strut = { type: 'strut', bump: 0.15, droop: 0.12, retract: 0.45, steering: { wheel: 'body' } };
    const jet = { nozzle: 'wheel_fl', bucket: 'upright_fl', outlet: 'body', yawDeg: 25, bucketDeg: 70 };
    const boatPkg = (n: string, more: object) => pkg(root, 'vehicles', n, {
      manifestVersion: 1, id: `vehicle.${n}`, type: 'vehicle', version: '0.1.0', vehicleClass: 'attack_boat', files: { lods: [{ level: 0, file: 'b.glb' }] }, provenance: { sources: ['test'] },
      vehicle: { ...noWheels, seats: pilot, boat: { waterline: 0, jets: [jet] }, ...more },
    });
    await glb(join(boatPkg('boat', {}), 'b.glb'), carBones);
    await glb(join(boatPkg('amphibian', { wheels: [strutWheel], suspension: strut, boat: { waterline: 1.1, jets: [jet], dry: [{ half: 0.9, profile: [[0, 0], [1, 0], [1, 1]] }] } }), 'b.glb'), carBones);
    const loosePart = { bone: 'door_fl', massKg: 48, box: { centre: [0, 0, 0], size: [0.1, 1, 1], yawDeg: 0 } };
    const pose = { position: [0, -0.2, 0], quaternion: [0, 0, 0, 1] };
    const burntPkg = (id: string, wreck: object) => ({
      manifestVersion: 1, id, type: 'vehicle', version: '0.1.0', files: { lods: [{ level: 0, file: 'w.glb' }] }, vehicle: { body: 'body' }, wreck, provenance: { sources: ['test'] },
    });
    const burnt = pkg(root, 'vehicles', 'burnt', burntPkg('vehicle.car_burnt', { of: 'vehicle.car', settle: { whole: pose, partsGone: pose }, loose: [loosePart] }));
    await glb(join(burnt, 'w.glb'), carBones);
    const textures = { albedo: 'g_albedo.ktx2', normal: 'g_normal.ktx2', arh: 'g_arh.ktx2' };
    const g = pkg(root, 'ground', 'good', {
      manifestVersion: 1, id: 'ground.good', type: 'ground', version: '0.1.0', files: { textures },
      tileMetres: 3, heightRangeMetres: 0.05, provenance: { sources: ['test'] },
    });
    for (const f of Object.values(textures)) ktx2(join(g, f), 1024, 1024, 11);
    const sheets = { light: 'x_light.ktx2', heat: 'x_heat.ktx2' };
    const flipbook = { columns: 8, rows: 8, frames: 64, framePixels: 192, fps: 30, loop: false, sizeMetres: 5, origin: [0.5, 0.9], heatEndFrame: 20, bounds: Array(64).fill([0.1, 0.1, 0.9, 0.9]) };
    const snd = pkg(root, 'sounds', 'good', { manifestVersion: 1, id: 'sounds.good', type: 'sounds', version: '0.1.0', files: {}, formats: ['ogg', 'm4a'],
      sounds: { shot: { files: ['shot_1'], seconds: 0.5, source: [{ prompt: 'a', seed: 1 }] }, word: { files: ['shot_1'], seconds: 0.5, source: [{ prompt: 'a', voice: 'v', speed: 1 }] } }, provenance: { sources: ['test'] } });
    writeFileSync(join(snd, 'shot_1.ogg'), 'OggS....');
    writeFileSync(join(snd, 'shot_1.m4a'), '\0\0\0\x20ftypM4A ');
    const fx = pkg(root, 'effects', 'good', { manifestVersion: 1, id: 'effect.good', type: 'effect', version: '0.1.0', files: { textures: sheets }, flipbook, provenance: { sources: ['test'] } });
    for (const f of Object.values(sheets)) ktx2(join(fx, f), 1536, 1536, 11);
    const oneMap = pkg(root, 'effects', 'good_flame', { manifestVersion: 1, id: 'effect.good_flame', type: 'effect', version: '0.1.0', files: { textures: { heat: sheets.heat } }, flipbook: { ...flipbook, heightMetres: 2.5 }, provenance: { sources: ['test'] } });
    ktx2(join(oneMap, sheets.heat), 1536, 1536, 11);

    const hull = { shape: 'hull', points: [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]] }, box3 = { min: [0, 0, 0], max: [1, 1, 1] };
    const rockGlb = async (dir: string, names: string[], move = 0, colour = true) => {
      const d = new Document(), b = d.createBuffer(), scene = d.createScene(), v3 = () => d.createAccessor().setType('VEC3').setArray(new Float32Array(9)).setBuffer(b), mat = d.createMaterial('r');
      for (const n of names) { const p = d.createPrimitive().setMaterial(mat).setAttribute('POSITION', v3()).setAttribute('NORMAL', v3()); if (colour) p.setAttribute('COLOR_0', v3()); scene.addChild(d.createNode(n).setTranslation([move, 0, 0]).setMesh(d.createMesh().addPrimitive(p))); }
      await new NodeIO().write(join(dir, 'r.glb'), d);
    };
    const rk = pkg(root, 'rocks', 'good', { manifestVersion: 1, id: 'rock.good', type: 'rock', version: '0.1.0', files: { model: 'r.glb' }, surface: { ground: 'ground.good' }, provenance: { sources: ['test'] },
      variants: [{ id: 'a', kind: 'stone', baseDepth: 0.1, bounds: box3, collision: [hull], lods: [{ level: 0, node: 'g_a_lod0', triangles: 1 }, { level: 1, node: 'g_a_lod1', triangles: 1 }] }] });
    await rockGlb(rk, ['g_a_lod0', 'g_a_lod1']);
    const kitGlb = async (dir: string, names: string[], surface = 0, move = 0) => {
      const d = new Document(), b = d.createBuffer(), scene = d.createScene(), acc = (t: 'SCALAR' | 'VEC2' | 'VEC3' | 'VEC4', n: number, v = 0) => d.createAccessor().setType(t).setArray(new Float32Array(3 * n).fill(v)).setBuffer(b), mat = d.createMaterial('solid');
      for (const n of names) scene.addChild(d.createNode(n).setTranslation([move, 0, 0]).setMesh(d.createMesh().addPrimitive(d.createPrimitive().setMaterial(mat).setAttribute('POSITION', acc('VEC3', 3)).setAttribute('NORMAL', acc('VEC3', 3)).setAttribute('TEXCOORD_0', acc('VEC2', 2)).setAttribute('COLOR_0', acc('VEC4', 4)).setAttribute('_SURFACE', acc('SCALAR', 1, surface)))));
      await new NodeIO().write(join(dir, 'k.glb'), d);
    };
    const kit = (name: string, node: string, over: object) => {
      const files = { model: 'k.glb', table: 'table.json', leaves: 'leaves.json', textures: { a_albedo: 'a1.ktx2', a_normal: 'a2.ktx2', a_arh: 'a3.ktx2' } };
      const dir = pkg(root, 'buildings', name, { manifestVersion: 1, id: `building.${name}`, type: 'building', version: '0.1.0', files, farFromMetres: 30, surfaces: [{ name: 'a', layer: 0 }], blocks: { wall: { near: 'wall_whole', far: 'wall_far', triangles: [1, 1], bounds: box3 } }, provenance: { sources: ['test'] }, ...over });
      for (const f of Object.values(files.textures)) ktx2(join(dir, f), 1024, 1024, 11);
      writeFileSync(join(dir, 'table.json'), JSON.stringify({ blocks: { wall: [{ node, at: [0, 0, 0], turn: 0 }] }, steps: { choices: [2], switchAt: [] }, extras: {} })); writeFileSync(join(dir, 'leaves.json'), '{"leaves":{}}');
      return dir;
    };
    /** A burst that names `node`. */
    const burst = (dir: string, node: string, n = 1) => { const f = join(dir, 'manifest.json'), m = JSON.parse(readFileSync(f, 'utf8')); m.files.windowBreak = 'b.json'; writeFileSync(f, JSON.stringify(m)); writeFileSync(join(dir, 'b.json'), JSON.stringify({ whole: 'wall', broken: 'wall', pieces: Array.from({ length: n }, () => ({ node, at: [0, 0, 0], size: [1, 1, 1], speed: [0, 0, -1], axis: [1, 0, 0] })) })); return dir; };
    await kitGlb(burst(kit('good', 'wall', {}), 'wall'), ['wall_whole', 'wall_far']);
    // Parachute: a canopy with shapes in three levels, a harness bound to the wearer's bones, and the textures.
    const chute = async (name: string, over: object, bad = false) => {
      const place = { position: [0, 0, 0], quaternion: [0, 0, 0, 1] }, files = { canopy: 'c.glb', ground: 'g.glb', textures: { normal: 'n.ktx2', orm: 'o.ktx2' }, colours: { olive: 'a.ktx2' } };
      const dir = pkg(root, 'equipment', name, { manifestVersion: 1, id: `equipment.${name}`, type: 'equipment', version: '0.1.0', files, provenance: { sources: ['test'] },
        canopy: { shapes: ['open', 'half'], lods: [0, 1, 2].map((level) => ({ level, node: `canopy_lod${level}`, triangles: 1 })) },
        ground: { lods: [0, 1, 2].map((level) => ({ level, node: `ground_lod${level}`, triangles: 1 })), fall: [{ time: 0, shape: 'half' }, { time: bad ? 0 : 1, shape: null }] },
        wearers: { 'character.good': { versions: '^0.1.0', file: 'h.glb', triangles: { worn: [1, 1, 1], empty: [1, 1, 1] }, canopy: { bone: 'pelvis', ...place }, chest: { bone: 'pelvis', places: { 'weapon.rifle': place } } } }, ...over });
      for (const [file, names] of [['c.glb', ['canopy']], ['g.glb', ['ground']], ['h.glb', ['harness', 'harness_empty']]] as const) {
        const d = new Document(), b = d.createBuffer(), scene = d.createScene(), acc = (t: 'SCALAR' | 'VEC2' | 'VEC3' | 'VEC4', n: number) => d.createAccessor().setType(t).setArray(t === 'SCALAR' ? new Uint16Array([0, 1, 2]) : new Float32Array(3 * n)).setBuffer(b);
        const skin = file === 'h.glb' && !bad ? d.createSkin() : null;
        if (file === 'h.glb') { const bone = d.createNode('pelvis').setTranslation([0, bad ? 1 : 0, 0]); scene.addChild(bone); (skin ?? d.createSkin()).addJoint(bone); }
        for (const n of names) for (const i of bad ? [0, 1] : [0, 1, 2]) {
          const p = d.createPrimitive().setIndices(acc('SCALAR', 1)).setAttribute('POSITION', acc('VEC3', 3)).setAttribute('TEXCOORD_0', acc('VEC2', 2));
          if (!bad) p.setAttribute('COLOR_0', acc('VEC4', 4));
          scene.addChild(d.createNode(`${n}_lod${i}`).setMesh(d.createMesh().addPrimitive(p).setExtras({ targetNames: bad ? [] : ['half'] })).setSkin(skin));
        }
        await new NodeIO().write(join(dir, file), d);
      }
      for (const x of bad ? ['a', 'n'] : ['a', 'n', 'o']) ktx2(join(dir, `${x}.ktx2`), 1024, 1024, 11);
    };
    await chute('good', {});
    // Rope: eight parts in their levels, one of them with a shape, and a place on the belt.
    // The grappling hook is checked the same way, with parts, a shape and a place of its own.
    const rope = async (name: string, bad = false, grapple = false) => {
      const PARTS: Record<string, number> = grapple ? { launcher: 3, hook: 3, rope: 3, short: 3 } : { rope: 3, short: 3, top: 2, end: 2, coil: 3, hook: 2, sling: 2, clip: 2 };
      const dir = pkg(root, 'equipment', name, { manifestVersion: 1, id: `equipment.${name}`, type: 'equipment', kind: grapple ? 'grapple' : 'rope', version: '0.1.0', files: { model: 'r.glb', textures: { colour: 'a.ktx2', normal: 'n.ktx2', orm: 'o.ktx2' } }, provenance: { sources: ['test'] },
        parts: Object.fromEntries(Object.entries(PARTS).map(([p, n]) => [p, Array.from({ length: n }, (_, level) => ({ level, node: `${p}_lod${level}`, triangles: bad && p === 'hook' ? 9 : 1 }))])),
        rope: { radius: 0.02, length: 20, piece: 0.5, short: 0.06, ...(bad || grapple ? {} : { start: -0.2 }) }, ...(grapple ? { hookLoaded: [0, 0, 0], ropeOut: bad ? [0] : [0, 0, 0] } : { sling: { length: 0.1, loose: 0.1, hookFoot: -0.1, clipBow: [0, 0, 0] } }),
        wearers: { 'character.good': { versions: '^0.1.0', [grapple ? 'launcher' : 'clip']: { bone: 'pelvis', position: [0, 0, 0], quaternion: [0, 0, 0, bad ? 2 : 1] } } } });
      const d = new Document(), b = d.createBuffer(), scene = d.createScene(), acc = (t: 'SCALAR' | 'VEC2' | 'VEC3' | 'VEC4', n: number) => d.createAccessor().setType(t).setArray(t === 'SCALAR' ? new Uint16Array([0, 1, 2]) : new Float32Array(3 * n)).setBuffer(b);
      for (const [p, n] of Object.entries(PARTS)) for (let i = 0; i < n; i++) if (!(bad && p === 'coil' && i === 2)) scene.addChild(d.createNode(`${p}_lod${i}`).setMesh(d.createMesh().addPrimitive(d.createPrimitive().setIndices(acc('SCALAR', 1)).setAttribute('POSITION', acc('VEC3', 3)).setAttribute('TEXCOORD_0', acc('VEC2', 2)).setAttribute('COLOR_0', acc('VEC4', 4))).setExtras({ targetNames: bad ? [] : [grapple ? 'open' : 'loose'] })));
      await new NodeIO().write(join(dir, 'r.glb'), d);
      for (const x of bad ? ['a', 'n'] : ['a', 'n', 'o']) ktx2(join(dir, `${x}.ktx2`), 512, 512, 10);
    };
    await rope('good_rope'); await rope('good_grapple', false, true);
    const plantGlb = async (dir: string, names: string[], ok = true) => {
      const d = new Document(), b = d.createBuffer(), scene = d.createScene(), acc = (t: 'VEC2' | 'VEC3' | 'VEC4', n: number) => d.createAccessor().setType(t).setArray(new Float32Array(3 * n)).setBuffer(b), mat = d.createMaterial('p_leaves').setAlphaMode(ok ? 'MASK' : 'BLEND');
      for (const n of names) { const p = d.createPrimitive().setMaterial(mat).setAttribute('POSITION', acc('VEC3', 3)).setAttribute('NORMAL', acc('VEC3', 3)).setAttribute('TEXCOORD_0', acc('VEC2', 2)).setAttribute('COLOR_0', acc('VEC3', 3)); if (ok) p.setAttribute('_WIND', acc('VEC4', 4)); scene.addChild(d.createNode(n).setTranslation([ok ? 0 : 1, 0, 0]).setMesh(d.createMesh().addPrimitive(p))); }
      await new NodeIO().write(join(dir, 'p.glb'), d);
    };
    const lodsOf = (id: string, n: number, triangles = 1) => Array.from({ length: n }, (_, level) => ({ level, node: `${id}_lod${level}`, triangles }));
    const pl = pkg(root, 'plants', 'good', { manifestVersion: 1, id: 'plant.good', type: 'plant', version: '0.1.0', files: { model: 'p.glb' }, provenance: { sources: ['test'] },
      variants: [{ id: 'a', kind: 'bush', bounds: box3, lods: lodsOf('pa', 3), shadow: { node: 'pa_shadow', triangles: 1 } }, { id: 'b', kind: 'ground', bounds: box3, lods: lodsOf('pb', 2) }] });
    await plantGlb(pl, ['pa_lod0', 'pa_lod1', 'pa_lod2', 'pa_shadow', 'pb_lod0', 'pb_lod1']);

    const run = () => spawnSync(process.execPath, ['--import', 'tsx', join(repo, 'scripts/validate.ts'), '--root', root], { encoding: 'utf8', cwd: repo });
    const good = run();
    if (good.status !== 0) {
      failed++;
      console.log('✗ valid fixtures should pass\n' + good.stdout + good.stderr);
    } else console.log('✓ valid fixtures pass');

    await glb(join(heliPkg('bad_heli', { ...rotor, axis: [0, 2, 0], blur: undefined, blades: ['blade_9'] }), 'h.glb'), heliBones);
    await glb(join(tankPkg('bad_tank', { tracks: [side('l')], gun: undefined, breakable: [{ bone: 'dish', massKg: 0 }] }), 't.glb'), carBones);
    await glb(join(boatPkg('bad_boat', { wheels: [{ ...strutWheel, carrier: undefined }], suspension: { ...strut, retract: 0.1 }, boat: { waterline: -1, jets: [{ ...jet, nozzle: 'jet_gone', yawDeg: 0 }], dry: [{ half: 0, profile: [] }] } }), 'b.glb'), carBones);
    await glb(join(boatPkg('no_jets', { boat: { waterline: 0, jets: [] } }), 'b.glb'), carBones);
    await glb(join(heliPkg('no_pilot', rotor, { slides: [{ bone: 'door_fl', axis: [0, 0, -2], min: 1, max: 2 }, { bone: 'door_gone', axis: [0, 0, 1], min: 0, max: 1 }], collision: [{ name: 'a', bone: 'body', centre: [0, 1, 0], size: [1, 0, 1] }] }), 'h.glb'), heliBones);
    const wreck = pkg(root, 'vehicles', 'wreck', {
      manifestVersion: 1, id: 'vehicle.wreck', type: 'vehicle', version: '0.1.0', files: { lods: [{ level: 0, file: 'wreck.glb' }], paintSchemes: [{ name: 'sand' }, { name: 'green', baseColor: { M_gone: 'gone.ktx2' } }] }, provenance: { sources: ['test'] },
      vehicle: { ...vehicle, wheels: [{ ...vehicle.wheels[0], wheel: 'wheel_gone', tyre: 'door_fl', flat: 'door_fl', flatRadius: 0.6, centre: [0.9, 0.7, 1.6] }],
        suspension: { bump: 0.2, droop: 0.1, kinematics: { travel: [-0.1, 0, 0.1], lateral: [0, 0] } },
        joints: [{ bone: 'door_fl', axis: [0, 2, 0], minDeg: 10, maxDeg: 68 }], secondary: [{ ...vehicle.secondary[0], weights: [1, 2] }] },
    });
    await glb(join(wreck, 'wreck.glb'), carBones);
    const badBurnt = pkg(root, 'vehicles', 'bad_burnt', burntPkg('vehicle.bad_burnt', { of: 'vehicle.nope', settle: { whole: { ...pose, quaternion: [0, 0, 0, 2] } }, loose: [{ ...loosePart, massKg: 0 }, { ...loosePart, bone: 'hood' }] }));
    await glb(join(badBurnt, 'w.glb'), carBones);
    const bare = pkg(root, 'vehicles', 'bare', { manifestVersion: 1, id: 'vehicle.bare', type: 'vehicle', version: '0.1.0', files: { lods: [{ level: 0, file: 'bare.glb' }] }, provenance: { sources: ['test'] } });
    await glb(join(bare, 'bare.glb'), carBones);

    const badA = pkg(root, 'animations', 'bad_class', {
      manifestVersion: 1, id: 'animations.bad_class', type: 'animations', version: '0.1.0', bodyClass: 'bad_class',
      files: { animations: 'bad_anims.glb', animationsLater: 'bad_later.glb' }, skeleton: { root: 'root' },
      clips: [{ name: 'dive', file: 'animations' }, { name: 'run', loop: true }, { name: 'idle', markers: [{ name: 'late', time: 9 }], canopy: { wide: [[0, 1]], half: [[0, 2]], packed: [[0, 1], [9, 0]] }, nodeTracks: { pump: { along: [[0.5, 0], [0.2, 1]], sideways: [[0, 1]], turnDeg: [[0, 0], [5, 1]] }, gone: { up: [[0, 0]] } },
                handItem: { node: 'round', socket: 'socket_back', from: 1, to: 0.5, position: [0, 0, 0], quaternion: [0, 0, 0, 2] } },
              { name: 'walk_strafe_l', referenceSpeed: 0.9, moveDirection: 'sideways' },
              { name: 'shuffle', moveDirection: 'left' }],
    });
    await glb(join(badA, 'bad_anims.glb'), ['root', 'spine_77'], { name: 'idle', duration: 2 });
    await glb(join(badA, 'bad_later.glb'), ['root'], { name: 'dive', duration: 2 });
    const bad = pkg(root, 'characters', 'bad', {
      manifestVersion: 1, id: 'character.good', type: 'character', version: '0.1.0', bodyClass: 'other_class',
      animations: { id: 'animations.bad_class', versions: '^0.2.0' },
      files: { lods: [{ level: 0, file: 'bad_lod0.glb' }, { level: 1, file: 'missing_lod1.glb' }], animations: 'bad_anims.glb' },
      skeleton: { root: 'root' },
      sockets: ['socket_hand_r', 'socket_typo'],
      hitRegions: { torso: ['spine_99'] },
      pairings: [{ with: 'weapon.nope', clips: ['reload'] }, { with: 'weapon.rifle', versions: '^0.2.0', clips: ['idle'] }],
    });
    await glb(join(bad, 'bad_lod0.glb'), ['root', 'socket_hand_r']);
    pkg(root, 'characters', 'noanims', {
      manifestVersion: 1, id: 'character.noanims', type: 'character', version: '0.1.0',
      files: { lods: [{ level: 0, file: 'noanims_lod0.glb' }] }, skeleton: { root: 'root' },
    });
    await glb(join(root, 'art', 'characters', 'noanims', 'export', 'noanims_lod0.glb'), bones);
    pkg(root, 'characters', 'badver', {
      manifestVersion: 1, id: 'character.badver', type: 'character', version: '0.1', files: { lods: [] },
    });
    const bs = pkg(root, 'sounds', 'bad', { manifestVersion: 1, id: 'sounds.bad', type: 'sounds', version: '0.1.0', files: {}, formats: ['ogg', 'm4a'],
      sounds: { shot: { files: ['shot_1', 'shot_2'], seconds: 0.5, alternativeTo: 'nope', source: [{ prompt: 'a', seed: 1 }] } } });
    writeFileSync(join(bs, 'shot_1.ogg'), 'RIFF');
    writeFileSync(join(bs, 'stray.ogg'), 'OggS');
    const badFx = pkg(root, 'effects', 'bad', { manifestVersion: 1, id: 'effect.bad', type: 'effect', version: '0.1.0', files: { textures: sheets }, flipbook: { ...flipbook, framePixels: 128, bounds: [[0, 0, 2, 1]] } });
    ktx2(join(badFx, sheets.light), 1536, 1536, 1);
    const bg = pkg(root, 'ground', 'bad', { manifestVersion: 1, id: 'ground.bad', type: 'ground', version: '0.1.0', files: { textures } });
    ktx2(join(bg, 'g_albedo.ktx2'), 1024, 512, 11);
    ktx2(join(bg, 'g_normal.ktx2'), 1024, 1024, 1);
    const br = pkg(root, 'rocks', 'bad', { manifestVersion: 1, id: 'rock.bad', type: 'rock', version: '0.1.0', files: { model: 'r.glb' },
      variants: [{ id: 'a', kind: 'stone', collision: [{ shape: 'mesh' }], lods: [{ level: 0, node: 'b_a_lod0', triangles: 7 }] }, { id: 'b', kind: 'pebble' }] });
    await rockGlb(br, ['b_a_lod0'], 1, false);
    await kitGlb(burst(kit('bad', 'tower', { surfaces: [{ name: 'b', layer: 1 }], blocks: { wall: { near: 'wall_whole', triangles: [7] } } }), 'shard'), ['wall_whole', 'spare_far'], 13, 1);
    await chute('bad', { wearers: {
      'character.good': { versions: '^0.2.0', file: 'h.glb', triangles: { worn: [7, 1, 1], empty: [1, 1, 1] }, canopy: { bone: 'spine_03', position: [0, 0, 0], quaternion: [0, 0, 0, 2] }, chest: { bone: 'pelvis', places: { 'weapon.nope': { position: [0, 0, 0], quaternion: [0, 0, 0, 1] } } } },
      'character.nobody': { file: 'gone.glb', canopy: { bone: 'pelvis', position: [0, 0, 0], quaternion: [0, 0, 0, 1] } } } }, true);
    await rope('bad_rope', true); await rope('bad_grapple', true, true);
    const bp = pkg(root, 'plants', 'bad', { manifestVersion: 1, id: 'plant.bad', type: 'plant', version: '0.1.0', files: { model: 'p.glb' },
      variants: [{ id: 'a', kind: 'bush', lods: lodsOf('qa', 2, 9) }, { id: 'b', kind: 'cactus' }] });
    await plantGlb(bp, ['qa_lod0'], false);
    const bt = pkg(root, 'trees', 'bad', {
      manifestVersion: 1, id: 'tree.bad', type: 'tree', version: '0.1.0', files: { model: 'bad.glb' },
      variants: [{ id: 'a', impostor: { node: 'bad_a_impostor', views: 8 }, lods: [{ level: 0, node: 'bad_a_lod0', triangles: 5 }, { level: 1, node: 'bad_a_lod1', triangles: 1 }] }],
    });
    const td = new Document(); const tb = td.createBuffer();
    const prim = td.createPrimitive().setMaterial(td.createMaterial('bad_leaves').setAlphaMode('BLEND'))
      .setAttribute('POSITION', td.createAccessor().setType('VEC3').setArray(new Float32Array(9)).setBuffer(tb));
    td.createScene().addChild(td.createNode('bad_a_lod0').setTranslation([1, 0, 0]).setMesh(td.createMesh().addPrimitive(prim)));
    td.getRoot().listScenes()[0].addChild(td.createNode('bad_a_impostor').setMesh(td.createMesh().addPrimitive(td.createPrimitive().setMaterial(td.createMaterial('bad_impostor'))
      .setAttribute('POSITION', td.createAccessor().setType('VEC3').setArray(new Float32Array(9)).setBuffer(tb)))));
    await io.write(join(bt, 'bad.glb'), td);
    const res = run();
    const expect: [string, RegExp][] = [
      ['exit code 1', /./],
      ['duplicate id', /duplicate id 'character\.good'/],
      ['bad semver', /version '0\.1' is not semver/],
      ['missing file', /missing file 'missing_lod1\.glb'/],
      ['missing socket', /socket 'socket_typo' listed in manifest is missing/],
      ['missing clip', /clip not found in animation file/],
      ['locomotion speed', /locomotion clip has no referenceSpeed/],
      ['marker past end', /time 9\.000s is past clip end 2\.000s/],
      ['canopy track shape', /canopy\.wide is not a shape/],
      ['canopy track value', /canopy\.half must be \[seconds, 0 to 1\]/],
      ['canopy track past end', /canopy\.packed runs past the clip end/],
      ['node track order', /nodeTracks\.pump\.along must be \[seconds, value\] pairs/],
      ['node track kind', /nodeTracks\.pump\.sideways is not along/],
      ['node track past end', /nodeTracks\.pump\.turnDeg runs past the clip end/],
      ['node track without the part', /plays with 'weapon\.rifle', which has no node 'gone'/],
      ['hand item node', /handItem\.node 'round' has no nodeTracks/],
      ['hand item socket', /handItem\.socket 'socket_back' is not a hand/],
      ['hand item times', /handItem runs from 1 to 0\.5/],
      ['hand item quaternion', /handItem needs a position and a unit quaternion/],
      ['bad moveDirection', /invalid moveDirection 'sideways'/],
      ['moveDirection without speed', /moveDirection without referenceSpeed/],
      ['missing hit bone', /missing bone 'spine_99'/],
      ['unknown pairing', /pairs with unknown asset 'weapon\.nope'/],
      ['pairing version range', /'weapon\.rifle' is 0\.1\.0, outside the tested range '\^0\.2\.0'/],
      ['pairing clip not in the animation package', /references clip 'reload' that animations\.bad_class does not list/],
      ['animation package version range', /'animations\.bad_class' is 0\.1\.0, outside '\^0\.2\.0'/],
      ['animation package body class', /body class 'other_class' differs from the clips' 'bad_class'/],
      ['animation bone missing in the character', /animation file targets bone 'spine_77' that LOD0 lacks/],
      ['clip in another file than it names', /clip 'dive' is not in the file it names, 'animations'/],
      ['clip file holds a clip of the other', /'animationsLater' holds clip 'dive', which the manifest puts in the other file/],
      ['clip files with different skeletons', /the two clip files have different skeletons/],
      ['character ships its own clips', /character lists its own animations file or clips/],
      ['character without animation package', /character\.noanims: animations is not set/],
      ['vehicle bone missing', /vehicle\.wreck LOD0: wheels\.fl names missing node 'wheel_gone'/],
      ['vehicle wheel off the ground', /vehicle\.wreck: wheel 'fl' does not stand on the ground/],
      ['vehicle kinematics range', /vehicle\.wreck: suspension\.kinematics does not cover droop to bump/],
      ['vehicle kinematics column', /vehicle\.wreck: suspension\.kinematics\.lateral does not match travel/],
      ['vehicle joint limits', /vehicle\.wreck: joint 'door_fl' has limits 10\.\.68/],
      ['vehicle joint axis', /vehicle\.wreck: joint 'door_fl' axis is not a unit vector/],
      ['vehicle secondary weights', /vehicle\.wreck: secondary 'antenna_01' has 2 weights for 1 bones/],
      ['tank with one track', /vehicle\.bad_tank: a tank needs two tracks/],
      ['tank without shape keys', /vehicle\.bad_tank LOD0: shape key 'track_l' is missing/],
      ['tank without a gun', /vehicle\.bad_tank: vehicle\.gun needs/],
      ['flat tyre', /vehicle\.wreck: wheel '.*' needs tyre, flat, flatRadius and rimRadius together/],
      ['breakable part', /vehicle\.bad_tank: breakable part 'dish' needs massKg and a box/],
      ['boat waterline', /vehicle\.bad_boat: boat\.waterline must be 0 or more/],
      ['boat without jets', /vehicle\.no_jets: boat\.jets is empty/],
      ['jet angles', /vehicle\.bad_boat: jet 'jet_gone' needs yawDeg and bucketDeg above 0/],
      ['jet bone', /vehicle\.bad_boat LOD0: boat\.jets names missing node 'jet_gone'/],
      ['boat dry room', /vehicle\.bad_boat: boat\.dry needs half above 0/],
      ['strut suspension', /vehicle\.bad_boat: a strut suspension needs bump, droop and retract/],
      ['strut wheel', /vehicle\.bad_boat: wheel 'fl' needs a carrier and steerSign/],
      ['rotor blade missing', /vehicle\.bad_heli LOD0: rotors names missing node 'blade_9'/],
      ['rotor without a blur bone', /rotor 'main_rotor' needs blades and a blur bone/],
      ['rotor axis', /rotor 'main_rotor' needs rpm and radius above 0 and a unit axis/],
      ['seat that flies', /vehicle\.no_pilot: exactly one seat must have controls: true/],
      ['slide limits', /vehicle\.no_pilot: slide 'door_fl' has limits 1\.\.2/],
      ['slide axis', /vehicle\.no_pilot: slide 'door_fl' axis is not a unit vector/],
      ['slide bone', /vehicle\.no_pilot LOD0: slides names missing node 'door_gone'/],
      ['collision box size', /vehicle\.no_pilot: collision box 'a' needs a centre and a size above 0/],
      ['paint scheme default', /vehicle\.wreck: files\.paintSchemes needs exactly one default/],
      ['paint scheme file', /paint scheme 'green': missing file 'gone\.ktx2'/],
      ['paint scheme material', /paint scheme 'green' names material 'M_gone' that LOD0 lacks/],
      ['vehicle record missing', /vehicle\.bare: vehicle record is missing/],
      ['wreck of an unknown vehicle', /wreck\.of names unknown vehicle 'vehicle\.nope'/],
      ['wreck pose not a unit quaternion', /wreck\.settle\.whole needs a position and a unit quaternion/],
      ['wreck pose missing', /wreck\.settle\.partsGone needs a position/],
      ['wreck part without mass', /loose part 'door_fl' needs massKg/],
      ['wreck part without bone', /wreck\.loose names missing node 'hood'/],
      ['sound file missing', /sounds\.bad shot: missing file 'shot_1\.m4a'/],
      ['sound file format', /'shot_1\.ogg' is not an ogg file/],
      ['sound without a source', /sounds\.bad shot: source needs a prompt and seed/],
      ['sound alternative', /alternativeTo names unknown sound 'nope'/],
      ['stray sound file', /'stray\.ogg' is not listed/],
      ['effect grid', /effect\.bad: flipbook is 8x8 frames of 128 px/],
      ['effect frame bounds', /effect\.bad: flipbook\.bounds needs one box/],
      ['effect texture missing', /effect\.bad: missing texture 'heat'/],
      ['effect sheet size', /'x_light\.ktx2' is 1536x1536/],
      ['effect without mips', /'x_light\.ktx2' has no mip levels/],
      ['ground texture missing', /ground\.bad: missing texture 'arh'/],
      ['ground texture not square', /'g_albedo\.ktx2' is 1024x512/],
      ['ground texture without mips', /'g_normal\.ktx2' has 1 mip levels/],
      ['ground tile size', /ground\.bad: tileMetres is not set/],
      ['building far node', /building\.bad wall far: node is missing/],
      ['building transform', /building\.bad wall near: node has a transform/],
      ['building surface number', /building\.bad wall near: has an unknown surface number/],
      ['building triangle count', /building\.bad wall near: manifest says 7 triangles/],
      ['building stray node', /building\.bad: node 'spare_far' is not listed/],
      ['building table', /building\.bad: table: 'wall' names 'tower'/],
      ['building window break', /building\.bad: window break: names 'shard'/],
      ['building surface files', /building\.bad: surface 'b' has no albedo/],
      ['building layer order', /building\.bad: surface 'b' is not layer 0/],
      ['rope part', /equipment\.bad_rope coil_lod2: node is missing/],
      ['rope triangle count', /equipment\.bad_rope hook_lod0: manifest says 9 triangles, the file has 1/],
      ['rope measure', /equipment\.bad_rope: rope\.start is not a number/],
      ['slack sling', /equipment\.bad_rope sling_lod0: shape 'loose' is missing/],
      ['rope texture', /equipment\.bad_rope: missing texture 'orm'/],
      ['belt clip', /equipment\.bad_rope: wearer 'character\.good': clip needs a bone/],
      ['hook shape', /equipment\.bad_grapple hook_lod0: shape 'open' is missing/],
      ['hook place in the launcher', /equipment\.bad_grapple: ropeOut needs three numbers/],
      ['launcher on the thigh', /equipment\.bad_grapple: wearer 'character\.good': launcher needs a bone/],
      ['parachute shape', /equipment\.bad canopy_lod0: shape 'half' is missing/],
      ['fallen canopy shape', /equipment\.bad ground_lod0: shape 'half' is missing/],
      ['fallen canopy level', /equipment\.bad ground_lod2: node is missing/],
      ['fallen canopy times', /equipment\.bad: ground\.fall needs rising times/],
      ['parachute level', /equipment\.bad canopy_lod2: node is missing/],
      ['parachute texture', /equipment\.bad: missing texture 'orm'/],
      ['parachute vertex colours', /equipment\.bad canopy_lod0: has no vertex colours/],
      ['harness triangle count', /equipment\.bad harness_lod0: manifest says 7 triangles, the file has 1/],
      ['harness not bound', /h\.glb harness_lod0: is not bound to a skeleton/],
      ['canopy bone', /equipment\.bad h\.glb: bone 'spine_03' is missing/],
      ['canopy place', /wearer 'character\.good': canopy needs a position and a unit quaternion/],
      ['harness file', /equipment\.bad: missing file 'gone\.glb'/],
      ['harness of an unknown character', /equipment\.bad wearer 'character\.nobody': names an unknown character/],
      ['harness of an older character', /wearer 'character\.good': the character is 0\.1\.0, outside/],
      ['harness bone moved', /wearer 'character\.good': bone 'pelvis' is not where the character has it/],
      ['gun across the chest', /has a place for unknown weapon 'weapon\.nope'/],
      ['rock surface', /rock\.bad: surface\.ground does not name/],
      ['rock kind', /rock\.bad: variant 'b' has unknown kind 'pebble'/],
      ['rock collision', /rock\.bad: variant 'a' needs convex hulls/],
      ['rock base', /rock\.bad: variant 'a' needs bounds and baseDepth/],
      ['rock LOD count', /rock\.bad: variant 'a' has 1 LODs/],
      ['rock transform', /b_a_lod0: node has a transform/],
      ['rock occlusion', /b_a_lod0: has no normals or no occlusion/],
      ['rock triangle count', /b_a_lod0: manifest says 7 triangles/],
      ['plant kind', /plant\.bad: variant 'b' has unknown kind 'cactus'/],
      ['plant bounds', /plant\.bad: variant 'a' has no bounds/],
      ['plant LOD count', /plant\.bad: variant 'a' has 2 LODs/],
      ['plant shadow', /plant\.bad: variant 'a' has no shadow shape/],
      ['plant node missing', /qa_lod1: node is missing/],
      ['plant transform', /qa_lod0: node has a transform/],
      ['plant vertex layout', /qa_lod0: vertex layout is/],
      ['plant alpha', /qa_lod0: leaves do not use alpha mode MASK/],
      ['plant triangle count', /qa_lod0: manifest says 9 triangles/],
      ['tree LOD node missing', /tree\.bad bad_a_lod1: LOD node is missing/],
      ['tree node transform', /bad_a_lod0: node has a transform/],
      ['tree wind data', /bad_a_lod0: no four-channel _WIND/],
      ['tree leaf blending', /leaves use alpha mode BLEND/],
      ['tree triangle count', /manifest says 5 triangles, the mesh has 1/],
      ['tree bounds', /variant 'a' has no bounds/],
      ['impostor textures', /impostor 'bad_a_impostor' lacks its colour, normal or shade/],
      ['impostor size', /impostor 'bad_a_impostor' has no row, width, height or depthRange/],
      ['tree collision', /variant 'a' has no collision shape/],
      ['actionable fix line', /→ /],
    ];
    for (const [label, re] of expect) {
      const pass = label === 'exit code 1' ? res.status === 1 : re.test(res.stdout);
      if (!pass) failed++;
      console.log(`${pass ? '✓' : '✗'} broken fixture: ${label}`);
    }
    if (failed) console.log('\n--- validator output ---\n' + res.stdout);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
  console.log(failed ? `\n${failed} check(s) failed` : '\nall validator checks passed');
  process.exit(failed ? 1 : 0);
}

main();
