/** Tank test drive page (workbench/tank.html). The driving is only good enough to judge the look: the game owns the real
 * physics. Shows a shipped package, or in the dev server the build in source/ before there is one (?build). */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import { packages } from '../packages';
import { VehicleRig, type Secondary, type VehicleDef } from './rig';
import { Part, STEP, WreckPreview, type WreckDef, type WreckRecord } from './wreck';
import { FEATURES, LENGTH, buildTrack, height } from './track';

declare const __REPO__: string;
interface Joint { bone: string; axis: number[]; minDeg?: number; maxDeg?: number; kind: string; continuous?: boolean; rpm?: number; overHull?: { fromDeg: number; toDeg: number; maxDeg: number } }
interface Side { side: number; roll: string; pitch: number; sprocket: string; teeth: number; idler: string; idlerRadius: number; wheels: { wheel: string; arm: string; track: string; centre: number[]; radius: number }[] }
export interface TankDef {
  tracks: Side[]; joints: Joint[]; suspension: { bump: number; droop: number; armLength: number; armRise: number }; gun: { bone: string; recoil: number };
  secondary?: Secondary[]; breakable?: WreckRecord['loose'];
  collision?: { bone: string; centre: number[]; size: number[] }[]; tuning: { topSpeed: number; reverseSpeed: number; turretDegPerS: number; gunDegPerS: number };
}

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const input = (id: string) => $<HTMLInputElement>(id);
const fail = (e: unknown) => { $('errors').textContent += `${e}\n`; console.error(e); };
const { clamp, damp, degToRad } = THREE.MathUtils;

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
Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 60 });
sun.shadow.bias = -0.0005;
sun.shadow.normalBias = 0.03;
scene.add(new THREE.HemisphereLight(0xcfe2f5, 0xb3a27c, 1.6), sun, sun.target, buildTrack());
const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 900);
camera.position.set(-8, 4.2, 11);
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

let def: TankDef, model: THREE.Object3D;
const bones = new Map<string, THREE.Object3D>(), rest = new Map<string, { p: THREE.Vector3; q: THREE.Quaternion }>();
const chains: THREE.Mesh[] = [], helpers = new THREE.Group(), boxes: THREE.Object3D[] = [];
const bone = (n: string) => { const b = bones.get(n); if (!b) throw new Error(`Missing bone ${n}`); return b; };
const q1 = new THREE.Quaternion(), v1 = new THREE.Vector3(), X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0);
const turn = (n: string, axis: THREE.Vector3, rad: number) => bone(n).quaternion.copy(rest.get(n)!.q).multiply(q1.setFromAxisAngle(axis, rad));

async function load() {
  const query = new URLSearchParams(location.search);
  const p = query.has('build') && __REPO__ ? undefined : packages.find((x) => (x.manifest as { vehicleClass?: string }).vehicleClass === 'tank' && !('wreck' in x.manifest));
  let url: string, lod = 0, m: { id: string; version: string; vehicle: TankDef; triangles: number | number[] };
  if (p) {
    const { lods } = (p.manifest as unknown as { files: { lods: { level: number; file: string }[] } }).files, levels = $('lod') as HTMLSelectElement;
    lod = lods.some((l) => l.level === Number(query.get('lod'))) ? Number(query.get('lod')) : 0;
    levels.replaceChildren(...lods.map((l) => new Option(`LOD${l.level}`, String(l.level), false, l.level === lod)));
    levels.onchange = () => { query.set('lod', levels.value); location.search = String(query); };
    m = p.manifest as unknown as typeof m; url = p.url(lods.find((l) => l.level === lod)!.file)!;
  } else if (__REPO__) {
    const dir = `/@fs/${__REPO__}/art/vehicles/tank_generic/source/`, r = await fetch(`${dir}manifest_base.json`);
    if (!r.ok) throw new Error('No tank build found. Run art/vehicles/_template/stages/build.sh first.');
    m = await r.json(); url = `${dir}tank_generic_raw.glb`;
  } else throw new Error('No tank package under art/vehicles/*/export/ yet.');
  const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
  model = (await new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder).loadAsync(url)).scene;
  def = m.vehicle;
  model.traverse((o) => {
    bones.set(o.name, o); rest.set(o.name, { p: o.position.clone(), q: o.quaternion.clone() });
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true;
    if (mesh.morphTargetDictionary) chains.push(mesh);
  });
  scene.add(model);
  for (const n of bones.keys()) if (/^(seat|entry|socket|step|light|hand)_/.test(n)) {
    const div = document.createElement('div');
    div.className = 'label3d'; div.textContent = n.replace(/^socket_/, '');
    const a = new THREE.AxesHelper(0.25); a.add(new CSS2DObject(div)); a.userData.at = n; helpers.add(a);
  }
  scene.add(helpers);
  model.updateWorldMatrix(true, true);
  for (const c of def.collision ?? []) {
    const b = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(...(c.size as [number, number, number]))), new THREE.LineBasicMaterial({ color: 0xffb020 }));
    b.position.fromArray(c.centre); bone(c.bone).attach(b); boxes.push(b);
  }
  const onTurret = (n: string) => { let up = false; bone(n).traverseAncestors((a) => { up ||= a.name === 'turret'; }); return up; };
  for (const top of [false, true]) {
    const secondary = (def.secondary ?? []).filter((s) => onTurret(s.bones[0]) === top);
    sways.push({ top, rig: new VehicleRig(model, { links: [], joints: [], secondary } as unknown as VehicleDef) });
  }
  if (def.breakable?.[0]) {
    radar = new Part(bone(def.breakable[0].bone), bone('turret'), def.breakable[0], 0);
    const s = def.breakable[0].box;                                                          // what a click has to hit
    target = new THREE.Mesh(new THREE.BoxGeometry(...s.size)); target.visible = false;
    target.position.fromArray(s.centre); bone(def.breakable[0].bone).add(target);
  }
  const w = packages.find((x) => (x.manifest as { wreck?: WreckRecord }).wreck?.of === m.id), levels = w?.manifest.files.lods;
  const file = w?.url(levels?.[Math.min(lod, levels.length - 1)]?.file);                      // the wreck has fewer levels than the tank
  if (w && file) {
    const burnt = (await new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder).loadAsync(file)).scene, r = w.manifest as unknown as { wreck: WreckRecord; vehicle: WreckDef };
    let n = 0;
    burnt.traverse((o) => { const k = o as THREE.Mesh; if (k.isMesh) { k.castShadow = k.receiveShadow = true; k.frustumCulled = false; n += k.geometry.index!.count / 3; } });
    wreck = new WreckPreview(burnt, r.wreck, r.vehicle, height);
    scene.add(burnt);
    $('wreck-info').textContent = `${w.manifest.id} ${w.manifest.version} · ${n.toLocaleString('en')} triangles · ${r.wreck.loose.length} loose parts`;
  } else { $('wreck-info').textContent = 'No wreck package yet.'; $<HTMLButtonElement>('blow').disabled = true; }
  const g = def.joints.find((j) => j.bone === 'gun')!;
  input('gp').min = String(-g.maxDeg!); input('gp').max = String(-g.minDeg!); input('gp').value = '0';   // right on the slider = up
  $('info').textContent = `${m.id} ${m.version} · ${[m.triangles].flat()[lod].toLocaleString('en')} triangles${p ? '' : ' · work in progress'}`;
}

const sways: { top: boolean; rig: VehicleRig }[] = [];
let radar: Part | undefined, target: THREE.Mesh | undefined, off = false, spare = 0;
const sparks = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(60), 3)), new THREE.PointsMaterial({ color: 0xffc266, size: 0.07 }));
const flying = Array.from({ length: 20 }, () => new THREE.Vector3());
let sparkling = 0;
sparks.visible = false; sparks.frustumCulled = false; scene.add(sparks);
/** The radar breaks off at its foot and falls to the ground, or is put back. */
function shootRadar(gone = !off) {
  if (!radar || gone === off) return;
  off = gone; $('radar').textContent = `${off ? 'Put the radar back' : 'Shoot off the radar'} (G)`;
  if (!off) { radar.attach(); return; }
  model.updateWorldMatrix(true, true);
  const p = radar.bone.getWorldPosition(new THREE.Vector3()), a = sparks.geometry.attributes.position as THREE.BufferAttribute;
  radar.launch(bone('turret'), v1.set(Math.sin(S.yaw) * S.v, 0, Math.cos(S.yaw) * S.v));
  flying.forEach((f, i) => { a.setXYZ(i, p.x, p.y, p.z); f.set(Math.random() - 0.5, Math.random() * 0.9, Math.random() - 0.5).multiplyScalar(7); });
  spare = 0; sparkling = 0.5; sparks.visible = true;
}
function loosen(dt: number) {
  if (sparkling > 0) {
    sparkling -= dt; sparks.visible = sparkling > 0;
    const a = sparks.geometry.attributes.position as THREE.BufferAttribute;
    flying.forEach((f, i) => { f.y -= 9.8 * dt; a.setXYZ(i, a.getX(i) + f.x * dt, a.getY(i) + f.y * dt, a.getZ(i) + f.z * dt); });
    a.needsUpdate = true;
  }
  if (off && radar) for (spare += dt; spare >= STEP; spare -= STEP) radar.step(height);
}

/** What the loose gear feels: the hull's acceleration, the shake of the tracks, and the turret's own turning. */
const G3 = { vel: new THREE.Vector3(), acc: new THREE.Vector3(), w: [new THREE.Vector3(), new THREE.Vector3()], wa: [new THREE.Vector3(), new THREE.Vector3()], turret: 0 };
function sway(dt: number) {
  const s = Math.min(1, dt * 60), a = new THREE.Vector3(), r = new THREE.Vector3(), d = rolled[0] + rolled[1];
  a.set(Math.sin(S.yaw) * S.v, S.vy, Math.cos(S.yaw) * S.v);
  G3.acc.lerp(r.copy(a).sub(G3.vel).divideScalar(dt), s); G3.vel.copy(a);
  const inv = q1.setFromEuler(euler.set(S.pitch, S.yaw, S.roll)).clone().invert();
  const shake = Math.min(1, (Math.abs(S.v) + Math.abs(S.w)) / 7), rough = new THREE.Vector3(Math.sin(d * 0.41) + Math.sin(d * 1.13 + 1), Math.sin(d * 1.9), Math.sin(d * 0.53 + 2) + Math.sin(d * 1.37)).multiplyScalar(0.8 * shake);
  sways.forEach(({ top, rig }, i) => {
    const w = r.set(S.vp, S.w + (top ? (S.turret - G3.turret) / dt : 0), S.vr);
    G3.wa[i].lerp(a.copy(w).sub(G3.w[i]).divideScalar(dt), s); G3.w[i].copy(w);
    rig.updateSecondary(dt, (p, out) => {
      const at = new THREE.Vector3(p.x, p.y - 1.05, p.z);
      if (top) at.applyAxisAngle(Y, S.turret);
      out.copy(G3.acc).setY(G3.acc.y + 9.81).applyQuaternion(inv).add(rough);
      out.add(new THREE.Vector3().crossVectors(G3.wa[i], at)).add(new THREE.Vector3().crossVectors(G3.w[i], new THREE.Vector3().crossVectors(G3.w[i], at)));
      return top ? out.applyAxisAngle(Y, -S.turret) : out;                                    // in the axes of what the part sits on
    });
  });
  G3.turret = S.turret;
}

const keys = new Set<string>();
const S = { x: 0, z: 0, yaw: 0, v: 0, w: 0, y: 0, vy: 0, pitch: 0, vp: 0, roll: 0, vr: 0, turret: 0, gun: 0, mg: 0, recoil: 0, hatch: 0, radar: 0 };
const rolled = [0, 0], travel: number[][] = [[], []];
let auto = false, open = false, ty = 0, gp = 0;
const at = new THREE.Vector3(), hull = new THREE.Matrix4(), one = new THREE.Vector3(1, 1, 1), euler = new THREE.Euler(0, 0, 0, 'YXZ');
let wreck: WreckPreview | null = null;
function repair() { wreck?.stop(); model.visible = true; $('blow').textContent = 'Blow it up (B)'; }
/** Swap the tank for its wreck where it is, or bring it back there. */
function blow() {
  if (!wreck) return;
  if (wreck.active) { repair(); return; }
  auto = false;
  wreck.start(model, v1.set(Math.sin(S.yaw) * S.v, 0, Math.cos(S.yaw) * S.v), input('throw').checked);
  S.v = S.w = 0; model.visible = helpers.visible = false;
  $('blow').textContent = 'Repair it (B)';
}
function reset() { repair(); Object.assign(S, { x: 0, z: 0, yaw: 0, v: 0, w: 0, y: 0, vy: 0, pitch: 0, vp: 0, roll: 0, vr: 0 }); auto = false; G3.vel.set(0, 0, 0); for (const s of sways) s.rig.resetSecondary(); shootRadar(false); }
function fire() { if (wreck?.active || S.recoil > 0.02) return; S.recoil = 1; const a = S.turret; S.vp -= 0.32 * Math.cos(a); S.vr -= 0.28 * Math.sin(a); }

/** Springs over the road wheels: every wheel pushes the hull up, sideways differences lean it. */
function step(dt: number) {
  const k = (a: string) => (keys.has(a) ? 1 : 0), T = def.tuning;
  let go = k('KeyW') - k('KeyS'), yaw = k('KeyA') - k('KeyD');
  if (auto) {
    go = S.z < LENGTH + 12 ? 0.42 : 0; yaw = clamp((-Math.atan2(S.x, 14) - S.yaw) * 2, -1, 1);
    if (S.z > LENGTH + 12) auto = false;
  }
  const want = go > 0 ? go * T.topSpeed : go * T.reverseSpeed, brake = k('Space');
  S.v += clamp((brake ? 0 : want) - S.v, -(brake || !go ? 5.5 : 3.2) * dt, 2.4 * dt);
  S.w = damp(S.w, yaw * (Math.abs(S.v) > 2 ? 0.55 : 0.75), 4, dt);
  S.yaw += S.w * dt; S.x += Math.sin(S.yaw) * S.v * dt; S.z += Math.cos(S.yaw) * S.v * dt;
  hull.compose(at.set(S.x, S.y, S.z), q1.setFromEuler(euler.set(S.pitch, S.yaw, S.roll)), one);
  let up = 0, tp = 0, tr = 0;
  def.tracks.forEach((side, s) => side.wheels.forEach((wh, i) => {
    v1.set(wh.centre[0], 0, wh.centre[2]).applyMatrix4(hull);
    const t = height(v1.x, v1.z) - v1.y, c = clamp(t, -def.suspension.droop, def.suspension.bump);
    travel[s][i] = c;
    const f = Math.max(0, 1 + c / 0.115) + Math.max(0, t - def.suspension.bump) * 60;        // weight share, then the bump stop
    up += f; tp -= f * wh.centre[2]; tr += f * wh.centre[0];
  }));
  const n = def.tracks.length * def.tracks[0].wheels.length;
  S.vy += (9.8 * (up / n - 1) - S.vy * 4.2) * dt; S.y += S.vy * dt;
  S.vp += ((tp / n) * 3.6 - S.vp * 3.6) * dt; S.pitch += S.vp * dt;
  S.vr += ((tr / n) * 4.6 - S.vr * 4.2) * dt; S.roll += S.vr * dt;
  S.vp -= (go && !brake ? Math.sign(want - S.v) * 0.05 : S.v ? -Math.sign(S.v) * 0.12 * Math.min(1, Math.abs(S.v)) : 0) * dt;
  def.tracks.forEach((side, s) => { rolled[s] += (S.v - S.w * side.side * side.wheels[0].centre[0] * side.side) * dt; });
  const aim = (now: number, to: number, rate: number) => { const d = Math.atan2(Math.sin(to - now), Math.cos(to - now)); return now + clamp(d, -rate * dt, rate * dt); };
  const q = k('KeyE') - k('KeyQ'), e = k('ArrowUp') - k('ArrowDown');                          // keys move the sliders; right on the slider = right
  if (q) { ty += q * T.turretDegPerS * dt; ty = ((ty + 540) % 360) - 180; input('ty').value = String(ty); }
  if (e) { gp = clamp(gp + e * T.gunDegPerS * 0.5 * dt, Number(input('gp').min), Number(input('gp').max)); input('gp').value = String(gp); }
  S.turret = aim(S.turret, -degToRad(ty), degToRad(T.turretDegPerS));
  S.mg = aim(S.mg, -degToRad(Number(input('my').value)), 2.5);
  const g = def.joints.find((j) => j.bone === 'gun')!, deg = ((S.turret * 180) / Math.PI + 360) % 360, h = g.overHull;
  const low = h && deg > h.fromDeg - 8 && deg < h.toDeg + 8 ? h.maxDeg : g.maxDeg!;           // lift the gun over the engine deck
  S.gun = aim(S.gun, degToRad(Math.min(low, -gp)), degToRad(T.gunDegPerS));
  S.recoil = Math.max(0, S.recoil - dt / 0.9);
  S.hatch = damp(S.hatch, open ? 1 : 0, 4, dt);
  if (!off) S.radar += ((def.joints.find((j) => j.kind === 'radar')?.rpm ?? 0) / 60) * 2 * Math.PI * dt;
  sway(dt); loosen(dt);
}

function pose() {
  hull.compose(at.set(S.x, S.y, S.z), q1.setFromEuler(euler.set(S.pitch, S.yaw, S.roll)), one);
  hull.decompose(model.position, model.quaternion, model.scale);
  const { armLength: L, armRise: R } = def.suspension, reach = Math.hypot(L, R);
  def.tracks.forEach((side, s) => {
    const turns = rolled[s] / side.pitch, phase = turns - Math.floor(turns);
    for (const c of chains) { const i = c.morphTargetDictionary![side.roll]; if (i !== undefined) c.morphTargetInfluences![i] = phase; }
    turn(side.sprocket, X, (turns * 2 * Math.PI) / side.teeth);
    turn(side.idler, X, rolled[s] / side.idlerRadius);
    side.wheels.forEach((w, i) => {
      const t = travel[s][i] ?? 0, a = Math.asin(R / reach) - Math.asin((R - t) / reach);
      turn(w.arm, X, a);
      turn(w.wheel, X, rolled[s] / w.radius - a);
      bone(w.track).position.copy(rest.get(w.track)!.p).add(v1.set(0, t, 0));
    });
  });
  turn('turret', Y, S.turret); turn('gun', X, S.gun); turn('mg_yaw', Y, S.mg);
  for (const j of def.joints) if (j.kind === 'radar') turn(j.bone, Y, S.radar);
  const kick = S.recoil > 0.9 ? (1 - S.recoil) / 0.1 : Math.pow(S.recoil / 0.9, 1.6);        // back in 0.09 s, home in 0.8 s
  bone(def.gun.bone).position.copy(rest.get(def.gun.bone)!.p).add(v1.set(0, 0, -def.gun.recoil * (S.recoil ? kick : 0)));
  for (const j of def.joints) if (j.kind === 'door') turn(j.bone, v1.clone().fromArray(j.axis), degToRad(S.hatch * (Math.abs(j.minDeg!) > Math.abs(j.maxDeg!) ? j.minDeg! : j.maxDeg!)));
  if (off && radar) { model.updateWorldMatrix(true, true); radar.pose(); }
  for (const b of boxes) b.visible = input('boxes').checked;
  helpers.visible = input('frames').checked;
  if (helpers.visible) for (const h of helpers.children) { const b = bone(h.userData.at); b.getWorldPosition(h.position); b.getWorldQuaternion(h.quaternion); }
}

addEventListener('keydown', (e) => {
  if ((e.target as HTMLElement).tagName === 'SELECT') return;
  if (['Space', 'ArrowUp', 'ArrowDown'].includes(e.code)) e.preventDefault();
  keys.add(e.code);
  if (e.repeat) return;
  if (e.code === 'KeyR') reset();
  if (e.code === 'KeyG') shootRadar();
  if (e.code === 'KeyF') fire();
  if (e.code === 'KeyB') blow();
  if (e.code === 'KeyO') $('hatches').click();
  if (/^Key[WASD]$/.test(e.code)) auto = false;
});
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());
$('auto').onclick = () => { reset(); auto = true; };
$('fire').onclick = fire;
$('blow').onclick = blow;
$('radar').onclick = () => shootRadar();
input('ty').oninput = () => { ty = Number(input('ty').value); };
input('gp').oninput = () => { gp = Number(input('gp').value); };
const down = new THREE.Vector2(), ray = new THREE.Raycaster();
renderer.domElement.addEventListener('pointerdown', (e) => down.set(e.clientX, e.clientY));
renderer.domElement.addEventListener('pointerup', (e) => {                                   // a click without dragging is a shot
  if (off || !target || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 4) return;
  const r = renderer.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2), camera);
  if (ray.intersectObject(target).length) shootRadar(true);
});
$('hatches').onclick = () => { open = !open; $('hatches').textContent = `${open ? 'Close' : 'Open'} the hatches (O)`; };

let last = performance.now(), fps = 60, shown = 0;
const focus = new THREE.Vector3(), before = new THREE.Vector3(0, 1.3, 0);
orbit.target.copy(before);
function advance(dt: number) {
  const span = Math.min(dt, 0.1) * (input('slow').checked ? 0.25 : 1);
  if (wreck?.active) { wreck.update(span); Object.assign(S, { x: wreck.pos.x, y: wreck.pos.y, z: wreck.pos.z }); }         // the wreck leads, the camera follows it
  else { for (let t = span; t > 1e-6; t -= 1 / 120) step(Math.min(t, 1 / 120)); pose(); }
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
    const f = FEATURES.filter((q) => q.z < S.z + 3).at(-1);
    $('stats').textContent = `Speed    ${(S.v * 3.6).toFixed(0)} km/h\nNow on   ${f?.name ?? 'flat ground'}\nTurret   ${(-(S.turret * 180) / Math.PI).toFixed(0)}° right  gun ${((-S.gun * 180) / Math.PI).toFixed(1)}° up\nDraws    ${renderer.info.render.calls} (with shadows)\nTriangles ${renderer.info.render.triangles.toLocaleString('en')} (with shadows)\n${fps.toFixed(0)} frames/s`;
  }
}
load().then(() => { reset(); renderer.setAnimationLoop(frame); Object.assign(window, { tank: { S, camera, orbit, advance, input, keys, renderer, bones, shootRadar, blow, wreck: () => wreck } }); }).catch(fail);
