/** Helicopter test flight page (workbench/fly.html). The flight model is only good enough to judge the look:
 * the game owns the real one. Shows a shipped package, or in the dev server the build in source/ before there is one. */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import { packages } from '../packages';
import { WreckPreview, type WreckDef, type WreckRecord } from './wreck';

declare const __REPO__: string;
interface Rotor { bone: string; axis: number[]; rpm: number; radius: number; blades: string[]; blur: string; tilt?: string; droopDeg?: number; coneDeg?: number }
interface Joint { bone: string; axis: number[]; minDeg: number; maxDeg: number; kind: string }
interface HeliDef {
  rotors: Rotor[]; joints: Joint[]; links: { bone: string; target: string }[];
  wheels: { name: string; wheel: string; arm: string; caster?: string; radius: number }[];
  collision?: { name: string; bone: string; centre: number[]; size: number[]; glass?: boolean }[];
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
scene.fog = new THREE.Fog(0xa9bccb, 150, 480);
const dome = new THREE.Scene();
dome.add(new THREE.HemisphereLight(0x9fc0e0, 0x8d7f63, 3), new THREE.Mesh(new THREE.SphereGeometry(10), new THREE.MeshStandardMaterial({ side: THREE.BackSide })));
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(dome, 0.02).texture;
scene.environmentIntensity = 0.8;
const sun = new THREE.DirectionalLight(0xfff1dc, 3);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -10, right: 10, top: 10, bottom: -10, near: 1, far: 90 });
sun.shadow.bias = -0.0005;
sun.shadow.normalBias = 0.03;
const ground = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x8f8468, roughness: 1 }));
ground.receiveShadow = true;
const grid = new THREE.GridHelper(1200, 120, 0x5f5844, 0x7b7158);
grid.position.y = 0.01;
const pad = new THREE.Mesh(new THREE.RingGeometry(7.6, 8, 64).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0xe8e3d2 }));
pad.position.y = 0.02;
scene.add(new THREE.HemisphereLight(0xcfe2f5, 0xb3a27c, 2.2), sun, sun.target, ground, grid, pad);
const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 1200);
camera.position.set(-11, 6, -17);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.enableDamping = true;
orbit.enablePan = false;
orbit.maxPolarAngle = Math.PI * 0.7;
function resize() {
  const { clientWidth: w, clientHeight: h } = view;
  renderer.setSize(w, h); labels.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

// ---------------------------------------------------------------- the helicopter
let def: HeliDef, model: THREE.Object3D, bodyHeight = 0;
const bones = new Map<string, THREE.Object3D>(), rest = new Map<string, { p: THREE.Vector3; q: THREE.Quaternion }>();
const helpers = new THREE.Group(), boxes: THREE.Object3D[] = [];
const bone = (n: string) => { const b = bones.get(n); if (!b) throw new Error(`Missing bone ${n}`); return b; };
const q1 = new THREE.Quaternion(), v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), X = new THREE.Vector3(1, 0, 0);
const joint = (n: string) => def.joints.find((j) => j.bone === n);
function turn(n: string, deg: number, axis?: number[]) {
  const j = joint(n), d = j ? clamp(deg, j.minDeg, j.maxDeg) : deg;
  bone(n).quaternion.copy(rest.get(n)!.q).multiply(q1.setFromAxisAngle(v1.fromArray(axis ?? j!.axis), degToRad(d)));
}

async function load() {
  // ?build shows the latest unexported build instead of the package
  const query = new URLSearchParams(location.search);
  const p = query.has('build') && __REPO__ ? undefined : packages.find((x) => x.manifest.type === 'vehicle' && 'rotors' in ((x.manifest as unknown as { vehicle: object }).vehicle ?? {}) && !('wreck' in x.manifest));
  let url: string, lod = 0, m: { id: string; version: string; vehicle: HeliDef; triangles: number | number[] };
  if (p) { 
    const { lods } = (p.manifest as unknown as { files: { lods: { level: number; file: string }[] } }).files, levels = $('lod') as HTMLSelectElement;
    lod = lods.some((l) => l.level === Number(query.get('lod'))) ? Number(query.get('lod')) : 0;
    levels.replaceChildren(...lods.map((l) => new Option(`LOD${l.level}`, String(l.level), false, l.level === lod)));
    levels.onchange = () => { query.set('lod', levels.value); location.search = String(query); };
    m = p.manifest as unknown as typeof m; url = p.url(lods.find((l) => l.level === lod)!.file)!;
  }
  else if (__REPO__) {
    const dir = `/@fs/${__REPO__}/art/vehicles/attack_heli_generic/source/`;
    const r = await fetch(`${dir}manifest_base.json`);
    if (!r.ok) throw new Error('No helicopter build found. Run art/vehicles/_template/stages/build.sh first.');
    m = await r.json(); url = `${dir}attack_heli_generic_raw.glb`;
  } else throw new Error('No helicopter package under art/vehicles/*/export/ yet.');
  const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
  const g = await new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder).loadAsync(url);
  def = m.vehicle; model = g.scene;
  model.traverse((o) => {
    bones.set(o.name, o); rest.set(o.name, { p: o.position.clone(), q: o.quaternion.clone() });
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.frustumCulled = false;
    const mat = mesh.material as THREE.MeshStandardMaterial;
    mesh.castShadow = !mat.transparent; mesh.receiveShadow = true;
    if (mat.name.endsWith('_blur')) { mat.depthWrite = false; blurMat = mat; }
  });
  bodyHeight = bone('body').position.y;
  scene.add(model);
  for (const n of bones.keys()) if (/^(seat|entry|eye|socket|step|light)_/.test(n)) {
    const div = document.createElement('div');
    div.className = 'label3d'; div.textContent = n.replace(/^socket_/, '');
    const a = new THREE.AxesHelper(0.25), l = new CSS2DObject(div);
    a.add(l); a.userData.at = n; helpers.add(a);
  }
  scene.add(helpers);
  for (const c of def.collision ?? []) {
    const b = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(...(c.size as [number, number, number]))), new THREE.LineBasicMaterial({ color: c.glass ? 0x40c8ff : 0xffb020 }));
    model.updateWorldMatrix(true, true);
    b.position.fromArray(c.centre);
    bone(c.bone).attach(b); b.visible = false; boxes.push(b);
  }
  const w = packages.find((x) => (x.manifest as { wreck?: WreckRecord }).wreck?.of === m.id), levels = w?.manifest.files.lods;
  const file = w?.url(levels?.[Math.min(lod, levels.length - 1)]?.file);                // the wreck has fewer levels than the helicopter
  if (w && file) {
    const burnt = (await new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder).loadAsync(file)).scene, r = w.manifest as unknown as { wreck: WreckRecord; vehicle: WreckDef };
    let n = 0;
    burnt.traverse((o) => { const k = o as THREE.Mesh; if (k.isMesh) { k.castShadow = k.receiveShadow = true; k.frustumCulled = false; n += k.geometry.index!.count / 3; } });
    wreck = new WreckPreview(burnt, r.wreck, r.vehicle, () => 0);
    scene.add(burnt);
    $('wreck-info').textContent = `${w.manifest.id} ${w.manifest.version} · ${n.toLocaleString('en')} triangles · ${r.wreck.loose.length} loose parts`;
  } else { $('wreck-info').textContent = 'No wreck package yet.'; $<HTMLButtonElement>('blow').disabled = true; }
  for (const [id, n] of [['gy', 'gun_yaw'], ['gp', 'gun_pitch']] as const) { const j = joint(n)!; input(id).min = String(j.minDeg); input(id).max = String(j.maxDeg); }
  $('info').textContent = `${m.id} ${m.version} · ${[m.triangles].flat()[lod].toLocaleString('en')} triangles${p ? '' : ' · work in progress'}`;
}

// ---------------------------------------------------------------- flight: tilt gives sideways push, springy wheels on the ground
let blurMat: THREE.MeshStandardMaterial | undefined;
const keys = new Set<string>();
const S = { pos: new THREE.Vector3(), vel: new THREE.Vector3(), yaw: 0, pitch: 0, roll: 0, yawRate: 0, spin: 0, doors: 0, recoil: 0, burst: 0, t: 0 };
let engine = false, open = false, auto = false, angle = 0, tailAngle = 0;
const roll = [0, 0, 0];
const wheelTravel = () => { const j = joint('gear_l')!; return { min: j.minDeg, max: j.maxDeg }; };
let wreck: WreckPreview | null = null;
function reset() { repair(); S.pos.set(0, 0, 0); S.vel.set(0, 0, 0); S.yaw = S.pitch = S.roll = S.yawRate = S.t = 0; auto = false; }
function repair() { wreck?.stop(); model.visible = true; $('blow').textContent = 'Shoot it down (B)'; }
/** Swap the helicopter for its wreck where it is, or bring it back on the ground there. */
function blow() {
  if (!wreck) return;
  if (wreck.active) { repair(); S.pos.y = 0; S.vel.set(0, 0, 0); return; }
  auto = false; setEngine(false); S.spin = 0;
  wreck.start(model, S.vel, input('throw').checked);
  model.visible = false; helpers.visible = false;
  $('blow').textContent = 'Repair it (B)';
}
function setEngine(on: boolean) { engine = on; $('engine').textContent = on ? 'Stop the engines' : 'Start the engines'; }

function step(dt: number) {
  S.spin = clamp(S.spin + (engine ? dt / 5 : S.pos.y < 0.05 ? -dt / 8 : 0), 0, 1);
  const k = (a: string) => (keys.has(a) ? 1 : 0), lift = S.spin > 0.92;
  let fwd = k('KeyW') - k('KeyS'), side = k('KeyQ') - k('KeyE'), yaw = k('KeyA') - k('KeyD'), up = k('Space') - Math.max(k('ShiftLeft'), k('ShiftRight'));
  if (auto) {                                                                 // take off, hover, one round, land where it started
    if (!engine) setEngine(true);
    if (lift) S.t += dt;
    const t = S.t;
    if (t < 3.5) up = 0.75;
    else if (t < 6) up = 0;
    else if (t < 26) {                                                       // follow a circle: aim at a point ahead on it
      const a = ((t - 6) / 20) * 2 * Math.PI, tx = 34 * (1 - Math.cos(a)), tz = 34 * Math.sin(a), want = Math.atan2(tx - S.pos.x, tz - S.pos.z);
      const err = Math.atan2(Math.sin(want - S.yaw), Math.cos(want - S.yaw));
      yaw = clamp(err * 2.2, -1, 1); side = clamp(err * 1.1, -0.8, 0.8); fwd = clamp(Math.hypot(tx - S.pos.x, tz - S.pos.z) / 9, 0, 1);
    } else {
      const c = Math.cos(S.yaw), s = Math.sin(S.yaw), ex = -S.pos.x * 0.22 - S.vel.x * 0.42, ez = -S.pos.z * 0.22 - S.vel.z * 0.42;
      fwd = clamp(ex * s + ez * c, -0.8, 0.8); side = clamp(ex * c - ez * s, -0.6, 0.6); yaw = clamp(-Math.atan2(Math.sin(S.yaw), Math.cos(S.yaw)) * 1.5, -1, 1);
      if (Math.hypot(S.pos.x, S.pos.z) < 1.2 && t > 30) up = -clamp(S.pos.y * 0.25, 0.10, 0.5);
      if (t > 32 && S.pos.y < 0.01) { auto = false; setEngine(false); }
    }
  }
  const air = S.pos.y > 0.12, hold = lift && (air || up > 0);
  S.pitch = damp(S.pitch, hold && air ? fwd * 0.24 : 0, 2.2, dt);
  S.roll = damp(S.roll, hold && air ? -side * 0.22 - S.yawRate * clamp(S.vel.length() / 40, 0, 0.35) : 0, 2.2, dt);
  S.yawRate = damp(S.yawRate, air && lift ? yaw * 0.9 : 0, 2.5, dt);
  S.yaw += S.yawRate * dt;
  const c = Math.cos(S.yaw), s = Math.sin(S.yaw), af = Math.tan(S.pitch) * 9.8, as = -Math.tan(S.roll) * 9.8, drag = air ? 0.16 : 3;
  S.vel.x += (af * s + as * c - S.vel.x * drag) * dt;
  S.vel.z += (af * c - as * s - S.vel.z * drag) * dt;
  if (hold) S.vel.y = damp(S.vel.y, up * 5, 1.6, dt);
  else S.vel.y -= 9.8 * dt * (S.pos.y > 0 ? 1 : 0);
  if (S.pos.y < 0) S.vel.y += (-S.pos.y * 260 - S.vel.y * 22) * dt;           // wheels
  if (!hold && Math.abs(S.pos.y) < 0.004 && Math.abs(S.vel.y) < 0.2) { S.pos.y = 0; S.vel.y = 0; }
  S.pos.addScaledVector(S.vel, dt);
  S.pos.y = Math.max(S.pos.y, -0.15);
  S.doors = damp(S.doors, open ? 1 : 0, 4, dt);
  if (S.burst > 0) { S.burst -= dt; S.recoil = (S.burst * 10) % 1; } else S.recoil = 0;
}

const local = new THREE.Vector3(), euler = new THREE.Euler(0, 0, 0, 'YXZ');
function pose(dt: number) {
  model.position.copy(S.pos);
  model.quaternion.setFromEuler(euler.set(S.pitch, S.yaw, S.roll));
  bone('body').position.y = bodyHeight + (S.spin > 0.3 && S.spin < 0.9 ? Math.sin(performance.now() / 28) * 0.002 : 0);
  // rotors
  const blur = input('blur').checked && S.spin > 0.55, fade = clamp((S.spin - 0.55) / 0.3, 0, 1);
  angle += dt * S.spin * S.spin * (def.rotors[0].rpm / 60) * 2 * Math.PI;
  tailAngle += dt * S.spin * S.spin * (def.rotors[1].rpm / 60) * 2 * Math.PI;
  def.rotors.forEach((r, i) => {
    bone(r.bone).quaternion.copy(rest.get(r.bone)!.q).multiply(q1.setFromAxisAngle(v1.fromArray(r.axis), i ? tailAngle : angle));
    const bend = r.coneDeg !== undefined ? THREE.MathUtils.lerp(-(r.droopDeg ?? 0), r.coneDeg * clamp(0.35 + S.vel.y * 0.05, 0.2, 1), S.spin * S.spin) : 0;
    for (const b of r.blades) {
      const o = bone(b);
      o.scale.setScalar(blur ? 1e-4 : 1);
      if (bend) {                                                             // raise the tip: turn about the level axis square to the blade
        const along = local.set(0, 1, 0).applyQuaternion(rest.get(b)!.q), flat = v2.crossVectors(along, v1.fromArray(r.axis)).normalize();
        o.quaternion.copy(q1.setFromAxisAngle(flat, degToRad(bend))).multiply(rest.get(b)!.q);
      }
    }
    bone(r.blur).scale.setScalar(blur ? 1 : 1e-4);
    if (r.tilt) bone(r.tilt).quaternion.copy(rest.get(r.tilt)!.q).multiply(q1.setFromEuler(new THREE.Euler(clamp(S.pitch * 0.5, -0.1, 0.1), 0, clamp(S.roll * 0.5, -0.1, 0.1))));
  });
  if (blurMat) blurMat.opacity = fade;
  // gun, sensor, canopies
  const gy = Number(input('gy').value), gp = Number(input('gp').value);
  turn('gun_yaw', gy); turn('gun_pitch', gp); turn('sensor_yaw', gy); turn('sensor_pitch', gp);
  local.copy(rest.get('gun_barrel')!.p); local.z -= 0.07 * S.recoil;
  bone('gun_barrel').position.copy(local);
  for (const j of def.joints) if (j.kind === 'door') turn(j.bone, S.doors * j.maxDeg);
  // landing gear: hangs in the air, carries the weight on the ground
  const g = Number(input('gear').value), travel = wheelTravel(), air = clamp(S.pos.y / 0.12, 0, 1);
  const deg = g !== 0 ? (g > 0 ? g * travel.max : -g * travel.min) : S.pos.y >= 0 ? air * travel.min : clamp(-S.pos.y / 0.16, 0, 1) * travel.max;
  def.wheels.forEach((w, i) => {
    turn(w.arm, deg);
    if (S.pos.y < 0.12) roll[i] += ((S.vel.x * Math.sin(S.yaw) + S.vel.z * Math.cos(S.yaw)) * dt) / w.radius;
    bone(w.wheel).quaternion.copy(rest.get(w.wheel)!.q).multiply(q1.setFromAxisAngle(X, roll[i]));
  });
  model.updateWorldMatrix(true, true);
  for (const l of def.links) bone(l.bone).quaternion.copy(rest.get(l.bone)!.q);
  model.updateWorldMatrix(true, true);
  for (const l of def.links) {                                                // each half of a strut keeps pointing at the other
    const o = bone(l.bone), to = o.parent!.worldToLocal(bone(l.target).getWorldPosition(new THREE.Vector3())).sub(o.position).normalize();
    o.quaternion.premultiply(q1.setFromUnitVectors(restAim(l), to));
  }
  helpers.visible = input('frames').checked;
  if (helpers.visible) for (const h of helpers.children) { const b = bone(h.userData.at); b.getWorldPosition(h.position); b.getWorldQuaternion(h.quaternion); }
  for (const h of helpers.children) h.children[0].visible = helpers.visible;
  for (const b of boxes) b.visible = input('boxes').checked;
}
const aims = new Map<string, THREE.Vector3>();
/** Direction from a strut half to its target in its parent's axes, in the rest pose. */
function restAim(l: { bone: string; target: string }) {
  let a = aims.get(l.bone);
  if (!a) {
    const at = (n: string) => { const m = new THREE.Matrix4(); for (let o: THREE.Object3D | null = bone(n); o && o !== model; o = o.parent) { const r = rest.get(o.name)!; m.premultiply(new THREE.Matrix4().compose(r.p, r.q, new THREE.Vector3(1, 1, 1))); } return m; };
    const parent = bone(l.bone).parent!, p = parent === model ? new THREE.Matrix4() : at(parent.name);
    a = new THREE.Vector3().setFromMatrixPosition(at(l.target)).applyMatrix4(p.invert()).sub(rest.get(l.bone)!.p).normalize();
    aims.set(l.bone, a);
  }
  return a;
}

// ---------------------------------------------------------------- controls and loop
const buttons: Record<string, () => void> = {
  engine: () => { auto = false; setEngine(!engine); },
  auto: () => { reset(); auto = true; },
  doors: () => { open = !open; $('doors').textContent = open ? 'Close the canopies (O)' : 'Open the canopies (O)'; },
  blow,
  fire: () => { S.burst = 0.9; },
};
for (const [id, fn] of Object.entries(buttons)) $(id).onclick = () => { fn(); $(id).blur(); };
addEventListener('keydown', (e) => {
  if (e.target instanceof HTMLInputElement && e.target.type !== 'range' && e.target.type !== 'checkbox') return;
  if (['Space', 'KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE'].includes(e.code)) { e.preventDefault(); auto = false; if (e.code === 'Space' && !engine) setEngine(true); }
  if (e.code === 'KeyR') reset();
  if (e.code === 'KeyO' && !e.repeat) buttons.doors();
  if (e.code === 'KeyB' && !e.repeat) blow();
  if (e.code === 'KeyF') buttons.fire();
  keys.add(e.code);
});
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());
const target = new THREE.Vector3(), before = new THREE.Vector3();
let last = performance.now(), yawWas = 0, frame = 0;
function follow() {                                                          // the camera goes along and turns with the heading, not with the lean
  target.copy(S.pos).add(v1.set(0, 2.2, 0));
  camera.position.add(target.clone().sub(before));
  camera.position.sub(target).applyAxisAngle(v2.set(0, 1, 0), S.yaw - yawWas).add(target);
  before.copy(target); yawWas = S.yaw;
  orbit.target.copy(target); orbit.update();
  camera.position.y = Math.max(camera.position.y, 0.3);
  sun.target.position.copy(S.pos); sun.position.copy(S.pos).add(v1.set(-14, 30, -18));
}
function advance(dt: number) {
  if (wreck?.active) {                                                        // the wreck leads, the camera follows it
    wreck.update(dt);
    S.pos.set(wreck.root.position.x, Math.max(0, wreck.root.position.y), wreck.root.position.z); S.vel.set(0, 0, 0); S.pitch = S.roll = S.yawRate = 0;
    follow();
    return;
  }
  for (let t = dt; t > 1e-6; t -= 1 / 120) step(Math.min(t, 1 / 120)); pose(dt); follow();
}
function tick() {
  const now = performance.now(), dt = Math.min(0.05, (now - last) / 1000) * (input('slow').checked ? 0.25 : 1);
  last = now;
  advance(dt);
  renderer.render(scene, camera); labels.render(scene, camera);
  if (frame++ % 10 === 0) $('stats').textContent = `Height   ${Math.max(0, S.pos.y).toFixed(1)} m\nSpeed    ${(Math.hypot(S.vel.x, S.vel.z) * 3.6).toFixed(0)} km/h\nRotor    ${(S.spin * 100).toFixed(0)} %\nDraws    ${renderer.info.render.calls}`;
}
load().then(() => {
  before.set(0, 2.2, 0); orbit.target.copy(before);
  renderer.setAnimationLoop(tick);
  Object.assign(window, { heli: { S, advance, buttons, get wreck() { return wreck; }, set: (id: string, v: string) => { input(id).value = v; }, camera } });       // for screenshots and checks
  document.body.dataset.ready = '1';
}).catch(fail);
