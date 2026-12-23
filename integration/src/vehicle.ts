/**
 * Independent vehicle scene: loads the *published* vehicle package (release/) the way a game would,
 * with nothing but the manifest and the asset contract (section 10), and checks the handoff:
 *
 *   1. load      every listed file; same material and bone names in every LOD
 *   2. frame     +Y up, front towards +Z, wheels on the ground, size as the manifest says
 *   3. corner    pose the suspension from the contract's formula; every link reaches its target
 *   4. joints    doors, hood and turret turn about their documented axis; handles follow their door
 *   5. paint     swap a paint scheme by material name and back
 *   6. lod       pick by screenHeightMin
 *   7. perf      same scene, camera and load for each LOD
 *
 * ?vehicle=<id>@<version> overrides integration/packages.json; ?perf=0 skips timing; a wreck package gets its
 * own checks (same bones as the intact vehicle, resting poses on the ground, loose parts and their boxes); ?show=paint|lod|corner
 * picks the final picture. The report is logged as `integration report {…}`.
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import refs from '../packages.json';

interface Wheel { name: string; wheel: string; upright: string; armLower: string; armUpper: string; side: number; steer: boolean; centre: number[]; radius: number }
interface Vehicle {
  wheels: Wheel[]; bounds: Record<'fwd' | 'up' | 'left', [number, number]>; wheelbase: number;
  suspension: { bump: number; droop: number; kinematics: Record<string, number[]> };
  links: { bone: string; target: string; stretch?: boolean }[];
  joints: { bone: string; axis: number[]; minDeg: number; maxDeg: number; kind: string }[];
}
interface Pose { position: number[]; quaternion: number[] }
interface Wreck { of: string; settle: { whole: Pose; partsGone: Pose }; loose: { bone: string; massKg: number; box: { centre: number[]; size: number[]; yawDeg: number } }[] }
interface Manifest {
  wreck?: Wreck;
  id: string; version: string; nodes: string[]; vehicle: Vehicle;
  files: { lods: { level: number; file: string; screenHeightMin?: number }[]; paintSchemes?: { name: string; default?: boolean; baseColor?: Record<string, string> }[] };
}
const q = new URLSearchParams(location.search), $ = (id: string) => document.getElementById(id)!;
const checks: { name: string; ok: boolean; detail: unknown }[] = [];
const check = (name: string, ok: boolean, detail: unknown) => {
  checks.push({ name, ok, detail });
  $('checks').innerHTML = checks.map((c) => `<div class="${c.ok ? 'ok' : 'bad'}">${c.ok ? '✔' : '✘'} ${c.name}</div>`).join('');
};
const r3 = (n: number) => Math.round(n * 1000) / 1000, rad = THREE.MathUtils.degToRad;

const view = $('view'), renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(view.clientWidth, view.clientHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
view.appendChild(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, view.clientWidth / view.clientHeight, 0.05, 300);
scene.background = new THREE.Color(0x8fa3b5);
const sun = new THREE.DirectionalLight(0xfff0dc, 3.2);
sun.position.set(6, 10, 7);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.03;
Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 });
const ground = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.MeshStandardMaterial({ color: 0x8b7b5e, roughness: 1 }));
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(sun, new THREE.HemisphereLight(0xe2ecf5, 0x7a6a50, 1.6), ground);

async function main() {
  const ref = q.get('vehicle') ?? refs.vehicle, [id, version] = ref.split('@'), base = `./packages/${id}/${version}/`;
  $('refs').textContent = ref;
  const res = await fetch(`${base}manifest.json`);
  if (!res.ok) throw new Error(`${ref} is not published (npm run publish:packages)`);
  const m = (await res.json()) as Manifest, v = m.vehicle;
  const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
  const loader = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);

  // 1. load
  const lods = await Promise.all(m.files.lods.map(async (l) => ({ ...l, scene: (await loader.loadAsync(base + l.file)).scene })));
  const meshes = (o: THREE.Object3D) => { const a: THREE.SkinnedMesh[] = []; o.traverse((x) => { if ((x as THREE.SkinnedMesh).isSkinnedMesh) a.push(x as THREE.SkinnedMesh); }); return a; };
  const bones = (o: THREE.Object3D) => meshes(o)[0].skeleton.bones.map((b) => b.name).sort().join();
  const tris = lods.map((l) => meshes(l.scene).reduce((s, x) => s + x.geometry.index!.count / 3, 0));
  check('load: every LOD, one rig', lods.every((l) => bones(l.scene) === bones(lods[0].scene)) && m.nodes.every((n) => lods.every((l) => l.scene.getObjectByName(n))),
    { triangles: tris, drawCalls: lods.map((l) => meshes(l.scene).length) });
  lods.forEach((l) => l.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; } }));
  const car = lods[0].scene, get = (n: string) => car.getObjectByName(n)!;
  scene.add(car);
  car.updateMatrixWorld(true);
  const at = (n: string) => get(n).getWorldPosition(new THREE.Vector3());

  if (m.wreck) {
    const i = await fetch(`./packages/${refs.vehicle.replace('@', '/')}/manifest.json`), im = (await i.json()) as Manifest;
    const intact = (await loader.loadAsync(`./packages/${refs.vehicle.replace('@', '/')}/${im.files.lods[0].file}`)).scene;
    checkWreck(m.wreck, im.id, lods.map((l) => l.scene), intact);
    return finish();
  }

  // 2. frame
  const box = new THREE.Box3(), p = new THREE.Vector3();
  for (const s of meshes(car)) for (let i = 0; i < s.geometry.attributes.position.count; i += 3) box.expandByPoint(s.getVertexPosition(i, p).applyMatrix4(s.matrixWorld));
  const front = v.wheels.filter((w) => w.steer), size = box.getSize(new THREE.Vector3());
  const gap = Math.max(...v.wheels.map((w) => at(w.wheel).distanceTo(new THREE.Vector3(...(w.centre as [number, number, number])))));
  check('frame: metres, +Y up, front towards +Z', front.every((w) => at(w.wheel).z > 1) && gap < 0.002 && Math.abs(box.min.y) < 0.03 && Math.abs(size.z - (v.bounds.fwd[1] - v.bounds.fwd[0])) < 0.05,
    { size: size.toArray().map(r3), lowest: r3(box.min.y), wheelCentreError: r3(gap) });

  // 3. corner: the contract's formula, written from its text
  const rest = new Map<string, { p: THREE.Vector3; q: THREE.Quaternion }>();
  car.traverse((o) => rest.set(o.name, { p: o.position.clone(), q: o.quaternion.clone() }));
  const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
  const turn = (n: string, ...t: [THREE.Vector3, number][]) => { const e = rest.get(n)!, r = new THREE.Quaternion(); for (const [a, g] of t) r.multiply(new THREE.Quaternion().setFromAxisAngle(a, g)); get(n).quaternion.copy(r.multiply(e.q)); };
  const K = v.suspension.kinematics, col = (k: string, t: number) => { const i = Math.max(1, K.travel.findIndex((x) => x >= t - 1e-9)), a = K.travel[i - 1], b = K.travel[i]; return THREE.MathUtils.lerp(K[k][i - 1], K[k][i], (t - a) / (b - a)); };
  const len = new Map(v.links.map((l) => [l.bone, at(l.bone).distanceTo(at(l.target))]));
  function pose(travel: number[], steerDeg: number) {
    v.wheels.forEach((w, i) => {
      const t = travel[i];
      get(w.upright).position.copy(rest.get(w.upright)!.p).add(new THREE.Vector3(w.side * col('lateral', t), t, 0));
      turn(w.upright, [Z, w.side * rad(col('camberDeg', t))], [Y, w.steer ? rad(steerDeg) : 0]);
      turn(w.armLower, [Z, w.side * rad(col('lowerDeg', t))]);
      turn(w.armUpper, [Z, w.side * rad(col('upperDeg', t))]);
    });
    car.updateMatrixWorld(true);
    for (const l of v.links) {
      const b = get(l.bone), d = at(l.target).sub(at(l.bone)), pq = b.parent!.getWorldQuaternion(new THREE.Quaternion()).invert();
      b.quaternion.setFromUnitVectors(Y, d.clone().normalize().applyQuaternion(pq));
      if (l.stretch) b.scale.y = d.length() / len.get(l.bone)!;
      b.updateMatrixWorld(true);
    }
  }
  const { bump, droop } = v.suspension;
  let ball = 0, spring = [9, 0];
  for (const [t, s] of [[[bump, -droop, 0.05, -0.05], 0], [[-droop, bump, -0.05, 0.05], 0], [[0, 0, 0, 0], 25]] as [number[], number][]) {
    pose(t, s);
    v.wheels.forEach((w, i) => { ball = Math.max(ball, Math.abs(at(w.wheel).y - w.centre[1] - t[i])); });
    for (const l of v.links.filter((x) => x.bone.startsWith('spring_'))) { const y = get(l.bone).scale.y; spring = [Math.min(spring[0], y), Math.max(spring[1], y)]; }
  }
  check('corner: suspension poses from the contract', ball < 0.03 && spring[0] > 0.6 && spring[1] < 1.5, { wheelHeightError: r3(ball), springStretch: spring.map(r3) });
  pose([0, 0, 0, 0], 0);

  // 4. joints
  const moved: Record<string, number> = {};
  for (const j of v.joints.filter((x) => x.kind === 'door')) {
    const h = `handle_${j.bone.slice(5)}`, a = at(h), open = Math.abs(j.minDeg) > j.maxDeg ? j.minDeg : j.maxDeg;
    turn(j.bone, [new THREE.Vector3(...(j.axis as [number, number, number])), rad(open)]);
    car.updateMatrixWorld(true);
    moved[j.bone] = r3((at(h).x - a.x) * Math.sign(a.x));
    turn(j.bone);
  }
  check('joints: doors open outwards and carry their handle', Object.values(moved).length === 4 && Object.values(moved).every((d) => d > 0.4), moved);

  // 5. paint
  const mats = new Map<string, THREE.MeshStandardMaterial>();
  meshes(car).forEach((x) => mats.set((x.material as THREE.Material).name, x.material as THREE.MeshStandardMaterial));
  const other = m.files.paintSchemes?.find((s) => !s.default);
  if (other) {
    const got: string[] = [];
    for (const [name, file] of Object.entries(other.baseColor ?? {})) {
      const t = await ktx2.loadAsync(base + file);
      t.colorSpace = THREE.SRGBColorSpace;
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      const mat = mats.get(name);
      if (mat?.map) { got.push(`${name} ${t.image.width}px`); if (q.get('show') === 'paint') mat.map = t; }
    }
    check(`paint: scheme '${other.name}' fits by material name`, got.length === Object.keys(other.baseColor ?? {}).length, got);
  }

  // 6. lod
  const height = v.bounds.up[1] - v.bounds.up[0], fov = Math.tan(rad(camera.fov / 2));
  const choose = (d: number) => lods.findIndex((l) => height / (2 * d * fov) >= (l.screenHeightMin ?? 0));
  check('lod: nearer to farther picks 0, 1, 2', [6, 25, 120].map(choose).join() === '0,1,2', { at6m: choose(6), at25m: choose(25), at120m: choose(120) });

  // 7. perf: eight vehicles, same camera; gl.finish makes the time include the GPU
  const perf: Record<string, unknown> = {};
  if (q.get('perf') !== '0') {
    camera.position.set(14, 9, 20);
    camera.lookAt(0, 0, 0);
    car.visible = false;
    for (const [i, l] of lods.entries()) {
      const g = new THREE.Group();
      for (let k = 0; k < 8; k++) { const c = clone(l.scene); c.visible = true; c.position.set((k % 4) * 3.6 - 5.4, 0, k < 4 ? -4 : 4); g.add(c); }
      scene.add(g);
      const gl = renderer.getContext(), px = new Uint8Array(4), ms: number[] = [];
      for (let f = 0; f < 45; f++) {
        const t = performance.now();
        renderer.render(scene, camera);
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        if (f >= 15) ms.push(performance.now() - t);
      }
      ms.sort((a, b) => a - b);
      perf[`lod${i}`] = { medianMs: r3(ms[15]), drawCalls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
      scene.remove(g);
    }
    car.visible = true;
    check('perf: 8 vehicles per LOD timed', true, perf);
  }

  // final picture
  const show = q.get('show');
  if (show === 'lod') lods.forEach((l, i) => { l.scene.position.x = (1 - i) * 3.4; scene.add(l.scene); });
  if (show === 'corner') { pose([bump, -droop, -droop, bump], 25); turn('door_fl', [Y, rad(-60)]); turn('hood', [X, rad(-50)]); }
  camera.position.set(...((show === 'lod' ? [6, 5, 13] : [5.2, 2.2, 6.6]) as [number, number, number]));
  camera.lookAt(0, 1, 0);
  finish();
}

/** Asset contract section 10, wrecks: written from its text. */
function checkWreck(w: Wreck, intactId: string, lods: THREE.Object3D[], intact: THREE.Object3D) {
  const skinned = (o: THREE.Object3D) => { const a: THREE.SkinnedMesh[] = []; o.traverse((x) => { if ((x as THREE.SkinnedMesh).isSkinnedMesh) a.push(x as THREE.SkinnedMesh); }); return a; };
  const car = lods[0], root = car.getObjectByName('root')!, names = new Set(w.loose.map((l) => l.bone));
  intact.updateMatrixWorld(true);
  lods.forEach((l) => l.updateMatrixWorld(true));
  let off = 0, missing = 0;
  for (const b of skinned(intact)[0].skeleton.bones) {
    const other = car.getObjectByName(b.name);
    if (!other) missing++;
    else off = Math.max(off, other.getWorldPosition(new THREE.Vector3()).distanceTo(b.getWorldPosition(new THREE.Vector3())));
  }
  check('wreck: the intact vehicle\'s bones, in the same places', w.of === intactId && missing === 0 && off < 0.002, { of: w.of, missing, furthestOff: r3(off) });
  check('wreck: one draw call per LOD', lods.every((l) => skinned(l).length === 1), lods.map((l) => skinned(l).length));

  /** Bounds per loose part (and the rest) in world space, optionally in axes turned by yaw. */
  const measure = (yaw: Record<string, number> = {}) => {
    const out: Record<string, THREE.Box3> = {}, p = new THREE.Vector3();
    for (const s of skinned(car)) {
      s.skeleton.update();
      const own = s.skeleton.bones.map((b) => { for (let x: THREE.Object3D | null = b; x; x = x.parent) if (names.has(x.name)) return x.name; return 'body'; });
      for (let i = 0; i < s.geometry.attributes.position.count; i++) {
        const n = own[s.geometry.attributes.skinIndex.getX(i)];
        s.getVertexPosition(i, p).applyMatrix4(s.matrixWorld).applyAxisAngle(new THREE.Vector3(0, 1, 0), -rad(yaw[n] ?? 0));
        (out[n] ??= new THREE.Box3()).expandByPoint(p);
      }
    }
    return out;
  };
  const boxes = measure(Object.fromEntries(w.loose.map((l) => [l.bone, l.box.yawDeg])));
  const wrong = w.loose.map((l) => {
    const size = boxes[l.bone].getSize(new THREE.Vector3()), mid = boxes[l.bone].getCenter(new THREE.Vector3()).applyAxisAngle(new THREE.Vector3(0, 1, 0), rad(l.box.yawDeg));
    const at = car.getObjectByName(l.bone)!.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(...(l.box.centre as [number, number, number])));
    return Math.max(size.distanceTo(new THREE.Vector3(...(l.box.size as [number, number, number]))), mid.distanceTo(at));
  });
  check('wreck: every loose part fills its physics box', Math.max(...wrong) < 0.01, { parts: w.loose.length, largestError: r3(Math.max(...wrong)) });

  const settle = (p: Pose) => { root.position.set(...(p.position as [number, number, number])); root.quaternion.set(...(p.quaternion as [number, number, number, number])); car.updateMatrixWorld(true); return measure(); };
  const whole = Math.min(...Object.values(settle(w.settle.whole)).map((b) => b.min.y)), gone = settle(w.settle.partsGone).body.min.y;
  check('wreck: both resting poses touch the ground', Math.abs(whole) < 0.01 && Math.abs(gone) < 0.01, { whole: r3(whole), partsGone: r3(gone) });

  // final picture: the parts lie beside it
  scene.add(car);
  car.traverse((o) => { o.frustumCulled = false; });
  root.updateMatrixWorld(true);
  w.loose.forEach((l, i) => {
    const b = car.getObjectByName(l.bone)!, to = new THREE.Vector3(i % 2 ? -2.4 : 2.4, l.bone.startsWith('wheel') ? 0.31 : 0.62, 2.6 - (i >> 1) * 1.7);
    b.position.copy(b.parent!.worldToLocal(to));
  });
  camera.position.set(5.2, 3.2, 7.2);
  camera.lookAt(0, 0.7, 0);
}

function finish() {
  renderer.setAnimationLoop(() => renderer.render(scene, camera));
  const report = { package: $('refs').textContent, ok: checks.every((c) => c.ok), checks };
  $('report').textContent = JSON.stringify(report, null, 1);
  console.log(`integration report ${JSON.stringify(report)}`);
  document.body.dataset.done = report.ok ? 'ok' : 'failed';
}
main().catch((e) => { check(`failed: ${(e as Error).message}`, false, String(e)); console.error(e); document.body.dataset.done = 'failed'; });
