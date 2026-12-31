/** Boat test page (workbench/boat.html): a beach, a lake and any vehicle with a `boat` record, also one that drives on land.
 * The floating and driving are only good enough to judge the look: the game owns the real physics.
 * Shows a shipped package, or in the dev server the build in source/ (?build=<asset folder>). */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import { packages } from '../packages';
import { VehicleRig, type Joint, type VehicleDef, type WheelState } from './rig';
import { WreckPreview, type WreckDef, type WreckRecord } from './wreck';

declare const __REPO__: string;
interface Jet { nozzle: string; bucket: string; outlet: string; yawDeg: number; bucketDeg: number }
interface Boat { waterline: number; jets: Jet[]; dry?: { half: number; profile: [number, number][] }[] }
type BoatDef = Omit<VehicleDef, 'tuning'> & { boat: Boat; collision?: { bone: string; centre: number[]; size: number[]; pitchDeg?: number }[]; bounds: Record<'fwd' | 'up' | 'left', [number, number]>; tuning: { cogUp: number; topSpeed?: number; waterTopSpeed: number; waterTurnDegPerS: number } };
interface BoatManifest { id: string; version: string; vehicle: BoatDef; triangles: number | number[] }
/** Boats still being built, offered by the dev server. */
const BUILDS = ['amphib_transport_generic', 'attack_boat_generic'];

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const input = (id: string) => $<HTMLInputElement>(id);
const fail = (e: unknown) => { $('errors').textContent += `${e}\n`; console.error(e); };
const { clamp, damp, degToRad, radToDeg, smoothstep } = THREE.MathUtils;

const view = $('viewport');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
view.appendChild(renderer.domElement);
const labels = new CSS2DRenderer();
labels.domElement.style.cssText = 'position:absolute;inset:0;pointer-events:none';
view.appendChild(labels.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xa9bccb);
scene.fog = new THREE.Fog(0xa9bccb, 120, 420);
const dome = new THREE.Scene();
dome.add(new THREE.HemisphereLight(0x9fc0e0, 0x8d7f63, 3), new THREE.Mesh(new THREE.SphereGeometry(10), new THREE.MeshStandardMaterial({ side: THREE.BackSide })));
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(dome, 0.02).texture;
scene.environmentIntensity = 0.8;
const sun = new THREE.DirectionalLight(0xfff1dc, 3);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 60 });
sun.shadow.bias = -0.0005;
sun.shadow.normalBias = 0.03;
scene.add(new THREE.HemisphereLight(0xcfe2f5, 0xb3a27c, 1.6), sun, sun.target);
const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 900);
camera.position.set(-9, 5, 13);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.enableDamping = true;
orbit.enablePan = false;
function resize() {
  const { clientWidth: w, clientHeight: h } = view;
  renderer.setSize(w, h); labels.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

// ---------------------------------------------------------------- the beach, the lake and its waves (still water is y = 0)
const LAND = 1.3, DEEP = -5;
/** Dry field up to z = 0, a beach of about 1 in 8 down into the lake, and an island 170 m out. */
export function ground(x: number, z: number): number {
  const beach = LAND + (DEEP - LAND) * smoothstep(z, 0, 60), out = Math.hypot(x, (z - 175) * 1.2);
  return Math.max(beach, DEEP + (LAND + 0.6 - DEEP) * (1 - smoothstep(out, 14, 60))) + 0.05 * Math.sin(x * 0.7 + z * 0.31) * Math.sin(z * 0.53 - x * 0.2);
}
const WAVES: [number, number, number, number][] = [[0.5, 0.86, 13, 0.10], [-0.6, 0.8, 7.3, 0.05], [0.95, -0.3, 4.1, 0.022]];   // direction x, z, length, height
let clock = 0;
function wave(x: number, z: number): number {
  let y = 0;
  for (const [dx, dz, len, h] of WAVES) { const k = (2 * Math.PI) / len; y += h * Math.sin((x * dx + z * dz) * k - Math.sqrt(9.81 * k) * clock); }
  return y * Number(input('waves').value) * smoothstep(-ground(x, z), -0.2, 2.5);
}
{
  const g = new THREE.PlaneGeometry(500, 500, 250, 250).rotateX(-Math.PI / 2).translate(0, 0, 110), p = g.attributes.position, c = new Float32Array(p.count * 3), k = new THREE.Color();
  const wet = new THREE.Color(0x6f6248), sand = new THREE.Color(0xb7a57f), grass = new THREE.Color(0x7d8154);
  for (let i = 0; i < p.count; i++) {
    const y = ground(p.getX(i), p.getZ(i)); p.setY(i, y);
    k.copy(wet).lerp(sand, smoothstep(y, -0.1, 0.35)).lerp(grass, smoothstep(y, 0.85, 1.25)).multiplyScalar(0.95 + 0.1 * Math.random()).toArray(c, i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 })); m.receiveShadow = true; scene.add(m);
}
const SPAN = 64, CELLS = 128, STEPM = SPAN / CELLS;
const waterMaterial = new THREE.MeshStandardMaterial({ color: 0x24454a, roughness: 0.12, metalness: 0, transparent: true, opacity: 0.86 });
/** Fine water that follows the boat, and a flat sheet with a hole for it out to the horizon. */
const near = new THREE.Mesh(new THREE.PlaneGeometry(SPAN, SPAN, CELLS, CELLS).rotateX(-Math.PI / 2), waterMaterial);
near.frustumCulled = false; near.receiveShadow = true; near.renderOrder = 3;
const sheet = new THREE.Shape([[-450, -450], [450, -450], [450, 450], [-450, 450]].map(([x, y]) => new THREE.Vector2(x, y))), h2 = SPAN / 2;
sheet.holes.push(new THREE.Path([[-h2, -h2], [-h2, h2], [h2, h2], [h2, -h2]].map(([x, y]) => new THREE.Vector2(x, y))));
const far = new THREE.Mesh(new THREE.ShapeGeometry(sheet).rotateX(-Math.PI / 2), waterMaterial);
far.renderOrder = 3; scene.add(near, far);
function water(x: number, z: number) {
  const cx = Math.round(x / STEPM) * STEPM, cz = Math.round(z / STEPM) * STEPM, p = near.geometry.attributes.position as THREE.BufferAttribute, N = near.geometry.attributes.normal as THREE.BufferAttribute;
  near.position.set(cx, 0, cz); far.position.set(cx, 0, cz);
  const n = CELLS + 1, a = p.array as Float32Array;
  for (let i = 0; i < p.count; i++) {
    const px = a[i * 3], pz = a[i * 3 + 2], edge = smoothstep(h2 - Math.max(Math.abs(px), Math.abs(pz)), 0, 9);
    a[i * 3 + 1] = edge ? wave(cx + px, cz + pz) * edge : 0;
  }
  for (let r = 0; r < n; r++) for (let q = 0; q < n; q++) {                                   // normals from the neighbours, plus fine ripples
    const i = r * n + q, l = a[(q ? i - 1 : i) * 3 + 1], e = a[(q < n - 1 ? i + 1 : i) * 3 + 1], u = a[(r ? i - n : i) * 3 + 1], d = a[(r < n - 1 ? i + n : i) * 3 + 1];
    v1.set((l - e) / (2 * STEPM), 1, (u - d) / (2 * STEPM)).normalize();
    N.setXYZ(i, v1.x, v1.y, v1.z);
  }
  p.needsUpdate = N.needsUpdate = true;
}

// ---------------------------------------------------------------- spray and foam
/** A soft round drop. */
const dot = document.createElement('canvas'); dot.width = dot.height = 32;
{ const c = dot.getContext('2d')!, g = c.createRadialGradient(16, 16, 0, 16, 16, 16); g.addColorStop(0, '#fff'); g.addColorStop(0.4, '#ffffffa0'); g.addColorStop(1, '#fff0'); c.fillStyle = g; c.fillRect(0, 0, 32, 32); }
const DROPS = 1400, drops = Array.from({ length: DROPS }, () => ({ p: new THREE.Vector3(0, -99, 0), v: new THREE.Vector3(), life: 0, foam: false }));
const spray = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(DROPS * 3), 3)),
  new THREE.PointsMaterial({ color: 0xeef4f5, size: 0.42, map: new THREE.CanvasTexture(dot), transparent: true, opacity: 0.5, depthWrite: false }));
spray.frustumCulled = false; spray.renderOrder = 4; scene.add(spray);
let next = 0;
const rnd = (a: number) => (Math.random() - 0.5) * 2 * a;
function splash(at: THREE.Vector3, vel: THREE.Vector3, spread: number, foam: boolean) {
  const d = drops[next = (next + 1) % DROPS];
  d.p.copy(at).add(v2.set(rnd(0.08), rnd(0.05), rnd(0.08))); d.v.copy(vel).add(v2.set(rnd(spread), rnd(spread * 0.6), rnd(spread))); d.life = foam ? 3.5 : 1.2; d.foam = foam;
}
function moveDrops(dt: number) {
  const a = spray.geometry.attributes.position as THREE.BufferAttribute;
  drops.forEach((d, i) => {
    if (d.life > 0) {
      d.life -= dt; d.p.addScaledVector(d.v, dt);
      if (!d.foam) { d.v.y -= 9.8 * dt; if (d.p.y < wave(d.p.x, d.p.z)) { d.foam = true; d.life = 1.2 + Math.random() * 2; d.v.multiplyScalar(0.12); } }
      if (d.foam) { d.p.y = wave(d.p.x, d.p.z) + 0.02; d.v.multiplyScalar(1 - 1.2 * dt); }
    } else d.p.y = -99;
    a.setXYZ(i, d.p.x, d.p.y, d.p.z);
  });
  a.needsUpdate = true;
}

// ---------------------------------------------------------------- the boat
const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), q1 = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1), euler = new THREE.Euler(0, 0, 0, 'YXZ'), hull = new THREE.Matrix4();
let def: BoatDef, model: THREE.Object3D, rig: VehicleRig, draught = 0.6, bottom = 0;
let floats: { x: number; z: number }[] = [];
const boxes: THREE.Object3D[] = [], outlets: THREE.Object3D[] = [], bows: THREE.Vector3[] = [], helpers = new THREE.Group(), lines = new THREE.Group(), sliders = new Map<string, HTMLInputElement>();
let wheels: WheelState[] = [];
let wreck: WreckPreview | null = null;

async function load() {
  const query = new URLSearchParams(location.search), which = $('which') as HTMLSelectElement;
  const ready = packages.filter((p) => !('wreck' in p.manifest) && 'boat' in ((p.manifest as { vehicle?: object }).vehicle ?? {}));
  const builds: string[] = [];
  if (__REPO__) for (const b of BUILDS) { const r = await fetch(`/@fs/${__REPO__}/art/vehicles/${b}/source/manifest_base.json`).catch(() => null); if (r?.ok && r.headers.get('content-type')?.includes('json')) builds.push(b); }
  const list = [...ready.map((p) => ({ key: p.manifest.id, text: p.manifest.id })), ...builds.map((b) => ({ key: `build:${b}`, text: `${b} (work in progress)` }))];
  if (!list.length) throw new Error('No boat found. Build one first with art/vehicles/_template/stages/build.sh.');
  const asked = query.has('build') ? `build:${query.get('build')}` : query.get('boat'), key = list.some((l) => l.key === asked) ? asked! : list[0].key;
  which.replaceChildren(...list.map((l) => new Option(l.text, l.key, false, l.key === key)));
  which.onchange = () => { location.search = which.value.startsWith('build:') ? `?build=${which.value.slice(6)}` : `?boat=${which.value}`; };
  let m: BoatManifest, url: string, lod = 0;
  if (key.startsWith('build:')) {
    const dir = `/@fs/${__REPO__}/art/vehicles/${key.slice(6)}/source/`;
    m = await (await fetch(`${dir}manifest_base.json`)).json(); url = `${dir}${key.slice(6)}_textured.glb`;                    // the painted one if someone exported it, else the plain build
    const r = await fetch(url, { method: 'HEAD' }).catch(() => null);
    if (!r?.ok || r.headers.get('content-type')?.includes('html')) url = `${dir}${key.slice(6)}_raw.glb`;
    ($('lod').parentElement as HTMLElement).style.display = 'none';
  } else {
    const p = ready.find((x) => x.manifest.id === key)!, { lods } = (p.manifest as unknown as { files: { lods: { level: number; file: string }[] } }).files, levels = $('lod') as HTMLSelectElement;
    lod = lods.some((l) => l.level === Number(query.get('lod'))) ? Number(query.get('lod')) : 0;
    levels.replaceChildren(...lods.map((l) => new Option(`LOD${l.level}`, String(l.level), false, l.level === lod)));
    levels.onchange = () => { query.set('lod', levels.value); location.search = String(query); };
    m = p.manifest as unknown as BoatManifest; url = p.url(lods.find((l) => l.level === lod)!.file)!;
  }
  const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
  model = (await new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder).loadAsync(url)).scene;
  def = m.vehicle; def.wheels ??= []; def.links ??= []; def.secondary ??= []; def.joints ??= [];
  model.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (mesh.isMesh) { mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true; }
    if (/^wheel_\w+_flat$/.test(o.name)) o.scale.setScalar(0.001);                            // whole tyres on
    if (/^(seat|entry|socket|stand|light)_/.test(o.name)) {
      const div = document.createElement('div');
      div.className = 'label3d'; div.textContent = o.name.replace(/^socket_/, '');
      const a = new THREE.AxesHelper(0.25); a.add(new CSS2DObject(div)); a.userData.at = o; helpers.add(a);
    }
  });
  rig = new VehicleRig(model, def as unknown as VehicleDef);
  wheels = def.wheels.map(() => ({ travel: 0, steer: 0, spin: 0 }));
  const { waterline: W, jets } = def.boat, L = def.bounds.fwd, half = def.bounds.left[1] * 0.8;
  draught = def.wheels.length ? W * 0.55 : -def.bounds.up[0]; bottom = W - draught;           // the wheels hang below the hull
  floats = [0.42, 0, -0.42].flatMap((k) => [1, -1].map((s) => ({ x: s * half, z: k * (L[1] - L[0]) + (L[0] + L[1]) / 2 })));
  for (const j of jets) outlets.push(model.getObjectByName(j.outlet)!);
  for (const s of [1, -1]) bows.push(new THREE.Vector3(s * half * 0.85, W, L[1] * 0.78));
  const amber = new THREE.LineBasicMaterial({ color: 0xffb020 });
  lines.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([[half * 1.3, L[1]], [-half * 1.3, L[1]], [-half * 1.3, L[0]], [half * 1.3, L[0]]].map(([x, z]) => new THREE.Vector3(x, W, z))), amber));
  // The room below the waterline that must stay dry: it only writes depth, after the boat and before the water, so no water shows in it.
  for (const d of def.boat.dry ?? []) {
    const g = new THREE.ExtrudeGeometry(new THREE.Shape(d.profile.map(([z, y]) => new THREE.Vector2(-z, y))), { depth: d.half * 2, bevelEnabled: false }).rotateY(Math.PI / 2).translate(-d.half, 0, 0);
    const lid = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide, transparent: true }));
    lid.renderOrder = 2; model.add(lid); lines.add(new THREE.LineSegments(new THREE.EdgesGeometry(g), amber));
  }
  model.add(lines); scene.add(model, helpers); model.updateWorldMatrix(true, true);
  for (const c of def.collision ?? []) {
    const b = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(...(c.size as [number, number, number]))), new THREE.LineBasicMaterial({ color: 0xffb020 }));
    b.position.fromArray(c.centre); b.rotation.x = degToRad(c.pitchDeg ?? 0); model.getObjectByName(c.bone)!.attach(b); boxes.push(b);
  }
  if (!def.wheels.length) { $('wheels-row').style.display = 'none'; $('auto').textContent = 'Show me: a round on the water'; }
  for (const j of def.joints as Joint[]) if (/^(turret|gun|ramp|door|hatch)$/.test(j.kind)) {
    // Right on the slider is right for a turret, up for a gun and open for the rest.
    const flip = j.kind === 'turret' || j.kind === 'gun' || Math.abs(j.minDeg) > Math.abs(j.maxDeg), s = document.createElement('input'), l = document.createElement('label');
    Object.assign(s, { type: 'range', step: 'any', min: String(flip ? -j.maxDeg : j.minDeg), max: String(flip ? -j.minDeg : j.maxDeg), value: '0' });
    s.dataset.sign = flip ? '-1' : '1'; l.append(`${j.bone.replaceAll('_', ' ')} `, s); $('parts').append(l); sliders.set(j.bone, s);
  }
  const w = packages.find((x) => (x.manifest as { wreck?: WreckRecord }).wreck?.of === m.id), burnt = w?.url(w.manifest.files.lods?.[lod]?.file);
  if (w && burnt) {
    const gone = (await new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder).loadAsync(burnt)).scene, r = w.manifest as unknown as { wreck: WreckRecord; vehicle: WreckDef; triangles: number[] };
    gone.traverse((o) => { const mesh = o as THREE.Mesh; if (mesh.isMesh) { mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true; } });
    scene.add(gone);
    wreck = new WreckPreview(gone, r.wreck, r.vehicle, ground);                                 // in deep water it ends on the bottom
    $('wreck-info').textContent = `${w.manifest.id} ${w.manifest.version} · ${r.triangles[lod].toLocaleString('en')} triangles · ${r.wreck.loose.length} loose parts. On the water it sinks to the bottom.`;
  } else { $('wreck-info').textContent = 'No wreck package yet.'; ($('blow') as HTMLButtonElement).disabled = true; }
  $('info').textContent = `${m.id} ${m.version} · ${[m.triangles].flat()[lod].toLocaleString('en')} triangles${key.startsWith('build:') ? ' · work in progress' : ''}`;
}

const keys = new Set<string>();
const S = { x: 0, z: 0, yaw: 0, v: 0, w: 0, y: 0, vy: 0, pitch: 0, vp: 0, roll: 0, vr: 0, steer: 0, lift: 0, bucket: 0, wet: 0, dry: 1, spin: 0, side: 0, foam: 0 };
let auto = 0;
const G3 = { vel: new THREE.Vector3(), acc: new THREE.Vector3(), w: new THREE.Vector3(), wa: new THREE.Vector3() };
function repair() { wreck?.stop(); model.visible = true; $('blow').textContent = 'Blow it up (B)'; }
/** Swap the boat for its wreck where it is, or bring it back. */
function blow() {
  if (!wreck) return;
  if (wreck.active) { reset(); return; }
  auto = 0; pose();
  wreck.start(model, new THREE.Vector3(Math.sin(S.yaw) * S.v, 0, Math.cos(S.yaw) * S.v), input('throw').checked);
  model.visible = false; $('blow').textContent = 'Repair (B)';
}
function reset() {
  repair();
  const z = def.wheels.length ? -22 : 62;
  Object.assign(S, { x: 0, z, yaw: 0, v: 0, w: 0, y: def.wheels.length ? ground(0, z) : -def.boat.waterline, vy: 0, pitch: 0, vp: 0, roll: 0, vr: 0, steer: 0, lift: 0, bucket: 0, spin: 0, side: 0 });
  auto = 0; G3.vel.set(0, 0, 0); G3.w.set(0, 0, 0); rig.resetSecondary();
}

/** Wheels and hull push up where they touch the ground or lie in the water; both at once on the beach. */
function step(dt: number) {
  clock += dt;
  const k = (a: string) => (keys.has(a) ? 1 : 0), T = def.tuning, s = def.suspension;
  let go = k('KeyW') - k('KeyS'), turn = k('KeyA') - k('KeyD');
  if (auto) {                                                                                 // out, round, and back up the beach
    if (auto === 1 && S.z > 95) auto = 2;
    const home = auto === 2, to = home ? Math.PI : 0, off = home ? S.x : -S.x;
    turn = clamp(Math.atan2(Math.sin(to + clamp(off * 0.05, -0.6, 0.6) - S.yaw), Math.cos(to + clamp(off * 0.05, -0.6, 0.6) - S.yaw)) * 1.6, -1, 1);
    go = 0.85;
    if (home && S.z < (def.wheels.length ? -14 : 62)) { auto = 0; go = 0; }
  }
  const brake = k('Space');
  hull.compose(v1.set(S.x, S.y, S.z), q1.setFromEuler(euler.set(S.pitch, S.yaw, S.roll)), one);
  let up = 0, tp = 0, tr = 0, touch = 0, wet = 0, load = 0;
  for (const f of floats) {
    v1.set(f.x, bottom, f.z).applyMatrix4(hull);
    const n = clamp((wave(v1.x, v1.z) - v1.y) / draught, 0, 2.4) / floats.length;
    up += n; wet += Math.min(1, n * floats.length) / floats.length; tp -= n * f.z * 0.55; tr += n * f.x * 1.6;
  }
  const n = def.wheels.length || 4;
  def.wheels.forEach((w, i) => {
    v1.set(w.centre[0], 0, w.centre[2]).applyMatrix4(hull);
    const gy = Math.max(ground(v1.x, v1.z), ground(v1.x + Math.sin(S.yaw) * 0.3, v1.z + Math.cos(S.yaw) * 0.3) - 0.05), raise = S.lift * (s as { retract?: number }).retract!, t = gy - v1.y;
    const c = S.lift > 0.02 ? Math.max(raise - s.droop * (1 - S.lift), Math.min(t, raise)) : clamp(t, -s.droop, s.bump);
    wheels[i].travel = damp(wheels[i].travel, c, 30, dt);
    const f = t > c - 0.01 ? Math.max(0, 1 + (c - raise) / s.droop) + Math.max(0, t - Math.max(s.bump, raise)) * 45 : 0;
    if (f > 0) touch += 1 / n;
    load += f / n; up += f / n; tp -= (f / n) * w.centre[2] * 0.6; tr += (f / n) * w.centre[0];
  });
  if (!def.wheels.length) for (const f of floats) {                                            // a boat that only floats runs aground on its keel
    v1.set(f.x, bottom, f.z).applyMatrix4(hull);
    const d = Math.max(0, ground(v1.x, v1.z) - v1.y) * 8; up += d / floats.length; tp -= (d * f.z) / floats.length; touch += d > 0 ? 1 / floats.length : 0;
  }
  S.wet = wet; S.dry = Math.min(1, load) * (touch ? 1 : 0);
  // Wheels up once afloat; down again when the bottom comes close ahead.
  const depth = -Math.max(ground(S.x, S.z), ground(S.x + Math.sin(S.yaw) * 12 * Math.sign(S.v || 1), S.z + Math.cos(S.yaw) * 12 * Math.sign(S.v || 1))), mode = ($('wheels') as HTMLSelectElement).value;
  const lift = mode === 'auto' ? (wet > 0.85 && depth > 2.3 ? 1 : 0) : mode === 'up' && wet > 0.5 ? 1 : 0;
  if (def.wheels.length) S.lift += clamp(lift - S.lift, -dt / 3, dt / 3);

  const land = def.wheels.length ? S.dry : 0, top = land * (T.topSpeed ?? 0) * 0.75 + (1 - land) * T.waterTopSpeed, want = brake ? 0 : go * (go < 0 ? 0.35 : 1) * top;
  const aground = !def.wheels.length && touch > 0;
  S.v += clamp(want - S.v, -(land * (brake ? 6 : 2) + (1 - land) * 1.1 + (aground ? 3 : 0)) * dt, (land * 2.2 + (1 - land) * 1.3) * dt);
  if (aground && S.v * Math.cos(S.yaw) < 0) S.v *= 1 - 3 * dt;
  S.steer = damp(S.steer, turn, 5, dt);
  const dir = S.v < -0.05 ? -1 : 1, ax = degToRad(s?.steerMaxDeg ?? 0);
  const onLand = def.wheels.length ? (S.v * 2 * Math.tan(ax * S.steer)) / def.wheelbase : 0;                                          // both axles steer
  const onWater = degToRad(T.waterTurnDegPerS) * S.steer * dir * clamp(0.25 + Math.abs(S.v) / T.waterTopSpeed, 0, 1) * (go || Math.abs(S.v) > 0.3 ? 1 : 0);
  S.w = damp(S.w, land * onLand + (1 - land) * onWater, land > 0.5 ? 8 : 1.6, dt);
  S.yaw += S.w * dt;
  S.side = damp(S.side, (1 - land) * -S.w * S.v * 0.45, 1.5, dt);                              // it slides outwards in a turn on the water
  S.x += (Math.sin(S.yaw) * S.v - Math.cos(S.yaw) * -S.side * -1) * dt; S.z += (Math.cos(S.yaw) * S.v - Math.sin(S.yaw) * S.side) * dt;
  S.bucket = damp(S.bucket, go < 0 && wet > 0.4 ? 1 : 0, 5, dt);
  S.spin += (def.wheels.length ? ((land > 0.05 || (go && S.lift < 0.5) ? S.v : 0) / def.wheels[0].radius) * dt : 0);

  S.vy += (9.81 * (up - 1) - S.vy * 3.4) * dt; S.y += S.vy * dt;
  const push = (want - S.v) / Math.max(1, T.waterTopSpeed), plane = (1 - land) * wet * (S.v / T.waterTopSpeed);
  S.vp += (tp * 4.2 - S.vp * 3.2 - (land * 0.10 + 0.16) * clamp(push, -1, 1) - plane * Math.abs(plane) * 0.13) * dt; S.pitch += S.vp * dt;      // the bow lifts
  S.vr += (tr * 3.4 - S.vr * 2.8 + (land - (1 - land) * 0.7) * S.w * S.v * 0.12) * dt; S.roll += S.vr * dt;

  // what the loose gear feels
  const a = v1.set(Math.sin(S.yaw) * S.v, S.vy, Math.cos(S.yaw) * S.v), e = Math.min(1, dt * 60);
  G3.acc.lerp(v2.copy(a).sub(G3.vel).divideScalar(dt), e); G3.vel.copy(a);
  const w = v2.set(S.vp, S.w, S.vr); G3.wa.lerp(new THREE.Vector3().copy(w).sub(G3.w).divideScalar(dt), e); G3.w.copy(w);
  const inv = q1.setFromEuler(euler.set(S.pitch, S.yaw, S.roll)).clone().invert(), rough = Math.min(1, Math.abs(S.v) / 6) * (0.3 + land), d = S.spin * 0.6 + clock * 2;
  rig.updateSecondary(dt, (p, out) => {
    const at = new THREE.Vector3(p.x, p.y - T.cogUp, p.z);
    return out.copy(G3.acc).setY(G3.acc.y + 9.81).applyQuaternion(inv).add(new THREE.Vector3().crossVectors(G3.wa, at)).add(new THREE.Vector3().crossVectors(G3.w, new THREE.Vector3().crossVectors(G3.w, at)))
      .add(new THREE.Vector3(Math.sin(d * 1.3) + Math.sin(d * 3.1), Math.sin(d * 4.7), Math.sin(d * 1.9 + 1)).multiplyScalar(0.6 * rough));
  });
  // water from the jets and the bow
  S.foam += dt * (wet > 0.4 ? 1 : 0);
  while (S.foam > 1 / 110) {
    S.foam -= 1 / 110;
    if (go) for (const o of outlets) {
      o.getWorldPosition(v1); const y = S.yaw - degToRad(def.boat.jets[0].yawDeg) * S.steer, b = S.bucket > 0.5 ? 1 : -1;
      splash(v1.clone(), new THREE.Vector3(Math.sin(y) * b * 5 + Math.sin(S.yaw) * S.v, b < 0 ? 0.7 : -0.6, Math.cos(y) * b * 5 + Math.cos(S.yaw) * S.v), 0.7, false);
    }
    if (S.v > 1.5) for (const p of bows) {
      if (Math.random() > S.v / T.waterTopSpeed) continue;
      const at = p.clone().applyMatrix4(hull), side = Math.sign(p.x); at.y = wave(at.x, at.z) + 0.05;
      splash(at, new THREE.Vector3(Math.cos(S.yaw) * side * 1.5 + Math.sin(S.yaw) * S.v * 0.5, 0.9, -Math.sin(S.yaw) * side * 1.5 + Math.cos(S.yaw) * S.v * 0.5), 0.6, false);
    }
  }
}

function pose() {
  hull.compose(v1.set(S.x, S.y, S.z), q1.setFromEuler(euler.set(S.pitch, S.yaw, S.roll)), one).decompose(model.position, model.quaternion, model.scale);
  const down = 1 - S.lift;
  for (const [b, s] of sliders) rig.setJoint(b, Number(s.value) * Number(s.dataset.sign));
  for (const j of def.joints as (Joint & { rpm?: number })[]) if (j.kind === 'radar') rig.setJoint(j.bone, (clock * (j.rpm ?? 0) * 6) % 360);
  for (const j of def.boat.jets) { rig.setJoint(j.nozzle, -j.yawDeg * S.steer); rig.setJoint(j.bucket, -j.bucketDeg * S.bucket); }
  const steer = degToRad(def.suspension?.steerMaxDeg ?? 0) * S.steer * down;
  wheels.forEach((w) => { w.steer = steer; w.spin = S.spin; });
  if (def.wheels.length) rig.pose(wheels, steer); else rig.poseLinks();
  for (const b of boxes) b.visible = input('boxes').checked;
  lines.visible = input('line').checked; helpers.visible = input('frames').checked;
  if (helpers.visible) for (const h of helpers.children) { const b = h.userData.at as THREE.Object3D; b.getWorldPosition(h.position); b.getWorldQuaternion(h.quaternion); }
}

addEventListener('keydown', (e) => {
  if ((e.target as HTMLElement).tagName === 'SELECT') return;
  if (['Space', 'ArrowUp', 'ArrowDown'].includes(e.code)) e.preventDefault();
  keys.add(e.code);
  if (e.repeat) return;
  if (e.code === 'KeyR') reset();
  if (e.code === 'KeyB') blow();
  if (/^Key[WASD]$/.test(e.code)) auto = 0;
});
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());
for (const b of document.querySelectorAll<HTMLButtonElement>('#touch button')) {
  b.style.touchAction = 'none';
  b.onpointerdown = () => { auto = 0; keys.add(b.dataset.key!); };
  b.onpointerup = b.onpointerleave = b.onpointercancel = () => keys.delete(b.dataset.key!);
}
$('blow').onclick = blow;
$('auto').onclick = () => { reset(); auto = 1; };

let last = performance.now(), fps = 60, shown = 0;
const focus = new THREE.Vector3(), before = new THREE.Vector3(0, 1.3, 0);
orbit.target.copy(before);
function advance(dt: number) {
  const span = Math.min(dt, 0.1) * (input('slow').checked ? 0.25 : 1);
  if (wreck?.active) { clock += span; wreck.update(span); Object.assign(S, { x: wreck.root.position.x, y: wreck.root.position.y, z: wreck.root.position.z, v: wreck.speed }); }
  else for (let t = span; t > 1e-6; t -= 1 / 120) step(Math.min(t, 1 / 120));
  moveDrops(span); pose(); water(S.x, S.z);
  focus.set(S.x, S.y + 1.3, S.z);
  camera.position.add(v1.subVectors(focus, before)); orbit.target.copy(focus); before.copy(focus);
  sun.target.position.copy(focus); sun.position.copy(focus).add(v1.set(-9, 19, 12));
}
function frame(now: number) {
  const dt = (now - last) / 1000; last = now;
  if (dt > 0) fps += (1 / dt - fps) * 0.05;
  advance(dt); orbit.update(dt); renderer.render(scene, camera); labels.render(scene, camera);
  if (now - shown > 200) {
    shown = now;
    const place = S.wet > 0.85 && S.dry < 0.1 ? 'afloat' : S.wet > 0.1 ? 'in the shallows' : 'on land';
    $('stats').textContent = `Speed    ${(S.v * 3.6).toFixed(0)} km/h, ${place}\n${def.wheels.length ? `Wheels   ${Math.round(S.lift * 100)} % pulled up\n` : ''}Bow      ${(-radToDeg(S.pitch)).toFixed(1)}° up  lean ${(-radToDeg(S.roll)).toFixed(1)}°\nSits     ${(-S.y).toFixed(2)} m deep\nDraws    ${renderer.info.render.calls} (with shadows)\n${fps.toFixed(0)} frames/s`;
  }
}
load().then(() => { reset(); renderer.setAnimationLoop(frame); Object.assign(window, { boat: { S, camera, orbit, advance, keys, input, sliders, renderer, scene, frame, blow, wreck: () => wreck, auto: () => { reset(); auto = 1; }, on: () => auto } }); }).catch(fail);
