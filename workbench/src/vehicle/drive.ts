/** Vehicle test drive page (workbench/drive.html): loads the shipped package and drives it over the course. */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import { animationPackageOf, packages } from '../packages';
import { VehicleRig, type VehicleDef } from './rig';
import { VehicleSim, type Input } from './sim';
import { WreckPreview, type WreckDef, type WreckRecord } from './wreck';
import { buildTrack, FEATURES, height, LENGTH } from './track';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const input = (id: string) => $<HTMLInputElement>(id);
const fail = (e: unknown) => { $('errors').textContent += `${e}\n`; console.error(e); };
const params = new URLSearchParams(location.search);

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
scene.background = new THREE.Color(0xb9c2c9);
scene.fog = new THREE.Fog(0xb9c2c9, 90, 260);
/** Outdoor light: a plain sky over sand, so glass and paint reflect what a driving vehicle would. */
function sky() {
  const s = new THREE.Scene(), g = new THREE.SphereGeometry(10, 32, 32), n = g.attributes.position.count, c = new Float32Array(n * 3), k = new THREE.Color();
  const low = new THREE.Color(0xd9dde0), high = new THREE.Color(0x5f8fc4), sand = new THREE.Color(0x9c8a68);
  for (let i = 0; i < n; i++) { const y = g.attributes.position.getY(i) / 10; (y < -0.02 ? k.copy(sand) : k.lerpColors(low, high, Math.min(1, Math.pow(Math.max(0, y), 0.6)))).toArray(c, i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  s.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
  return s;
}
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(sky(), 0.02).texture;
scene.environmentIntensity = 0.9;
const sun = new THREE.DirectionalLight(0xfff1dc, 3);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 1, far: 40 });
sun.shadow.bias = -0.0005;
sun.shadow.normalBias = 0.03;
scene.add(sun, sun.target, buildTrack());
for (const f of FEATURES) scene.add(label(f.name, new THREE.Vector3(-5.6, 1.1, f.z)));
const camera = new THREE.PerspectiveCamera(42, 1, 0.05, 600);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.enableDamping = true;
orbit.enablePan = false;
orbit.maxPolarAngle = Math.PI * 0.62;
function resize() {
  const { clientWidth: w, clientHeight: h } = view;
  renderer.setSize(w, h); labels.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

function label(text: string, at?: THREE.Vector3) {
  const div = document.createElement('div');
  div.className = 'label3d';
  div.textContent = text;
  const o = new CSS2DObject(div);
  if (at) o.position.copy(at);
  return o;
}

// ---------------------------------------------------------------- vehicle
const vehicles = packages.filter((p) => p.manifest.type === 'vehicle' && !('wreck' in p.manifest) && !('rotors' in ((p.manifest as unknown as { vehicle?: object }).vehicle ?? {})));
let rig: VehicleRig, sim: VehicleSim, def: VehicleDef, root: THREE.Object3D;
const frames = new THREE.Group();
let shells: { solid: THREE.SkinnedMesh; core: THREE.SkinnedMesh; shell: THREE.SkinnedMesh }[] = [];
/** Split the body mesh for the see-through view: the shell (body, doors, hood above the floor) fades, the
 * wheels, suspension and chassis stay solid. */
function split(m: THREE.SkinnedMesh) {
  const g = m.geometry, idx = g.index!, sk = g.attributes.skinIndex, inside = /_int$/.test((m.material as THREE.Material).name), p = new THREE.Vector3();
  const all = m.skeleton.bones.map((b) => /^(door_|hood|turret|mg_)/.test(b.name));
  const fades = m.skeleton.bones.map((b) => /^(body|door_|hood|turret|mg_|mirror_|wiper_|cargo_|jerrycan_|steering_wheel)/.test(b.name));
  const parts: [number[], number[]] = [[], []];
  for (let i = 0; i < idx.count; i += 3) {
    const a = idx.getX(i);
    let top = 0, out = 0;
    for (let k = 0; k < 3; k++) { m.getVertexPosition(idx.getX(i + k), p); p.applyMatrix4(m.matrixWorld); top = Math.max(top, p.y); out = Math.max(out, Math.abs(p.x)); }
    parts[all[sk.getX(a)] || (fades[sk.getX(a)] && (inside || top > 0.75 || out > 0.98)) ? 1 : 0].push(a, idx.getX(i + 1), idx.getX(i + 2));
  }
  const make = (ix: number[], mat: THREE.Material) => {
    const geo = new THREE.BufferGeometry();
    for (const [k, v] of Object.entries(g.attributes)) geo.setAttribute(k, v);
    geo.setIndex(ix);
    const s = new THREE.SkinnedMesh(geo, mat);
    s.bind(m.skeleton, m.bindMatrix);
    s.frustumCulled = s.visible = false;
    m.parent!.add(s);
    return s;
  };
  const ghost = (m.material as THREE.MeshStandardMaterial).clone();
  Object.assign(ghost, { transparent: true, opacity: 0.16, depthWrite: false });
  shells.push({ solid: m, core: make(parts[0], m.material as THREE.Material), shell: make(parts[1], ghost) });
}
const xray = () => shells.forEach((s) => { s.solid.visible = !input('xray').checked; s.core.visible = s.shell.visible = input('xray').checked; });
/** Paint schemes (asset contract section 10): a scheme swaps the base colour maps by material name. */
type Scheme = { name: string; default?: boolean; baseColor?: Record<string, string> };
/** The vehicle's burnt-out package, loaded with it so the swap happens in one frame. */
let wreck: WreckPreview | null = null;
let repaint: (name: string) => Promise<void> = async () => {};
async function load(id: string, lod = 0) {
  const p = vehicles.find((x) => x.manifest.id === id)!;
  const url = p.url(p.manifest.files.lods?.[lod]?.file);
  if (!url) throw new Error(`${id}: LOD${lod} was not exported`);
  const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
  const loader = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
  const w = packages.find((x) => (x.manifest as { wreck?: WreckRecord }).wreck?.of === id), file = w?.manifest.files.lods?.[lod]?.file;
  const [gltf, burnt] = await Promise.all([loader.loadAsync(url), w && w.url(file) ? loader.loadAsync(w.url(file)!) : null]);
  if (wreck) scene.remove(wreck.scene);
  wreck = null;
  if (root) scene.remove(root.parent!);
  scene.add(gltf.scene);
  root = gltf.scene.getObjectByName('root')!;
  let tris = 0, draws = 0;
  shells = [];
  const opaque: THREE.SkinnedMesh[] = [];
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((o) => {
    const m = o as THREE.SkinnedMesh;
    if (!m.isMesh) return;
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    tris += m.geometry.index!.count / 3; draws++;
    const mat = m.material as THREE.MeshStandardMaterial;
    if (!mat.transparent) opaque.push(m);
  });
  const own = new Map<THREE.MeshStandardMaterial, THREE.Texture | null>();
  gltf.scene.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.map) own.set(m, m.map); });
  const schemes = (p.manifest.files as { paintSchemes?: Scheme[] }).paintSchemes ?? [];
  repaint = async (name) => {
    const s = schemes.find((x) => x.name === name);
    for (const [m, map] of own) {
      const file = s?.baseColor?.[m.name], src = file && p.url(file);
      if (file && !src) throw new Error(`${id}: ${file} was not exported`);
      const t = src ? await ktx2.loadAsync(src) : map;
      if (src && t) { t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; }
      m.map = t;
      shells.forEach((x) => { if (x.solid.material === m) (x.shell.material as THREE.MeshStandardMaterial).map = t; });
    }
  };
  const paint = $<HTMLSelectElement>('paint'), had = paint.value || params.get('paint') || '';
  paint.replaceChildren(...schemes.map((s) => new Option(s.name, s.name)));
  if (schemes.some((s) => s.name === had)) paint.value = had;
  const levels = $<HTMLSelectElement>('lod');
  levels.replaceChildren(...(p.manifest.files.lods ?? []).map((l) => new Option(`LOD${l.level}`, String(l.level))));
  levels.value = String(lod);
  own.forEach((t) => { if (t) t.anisotropy = 8; });
  opaque.forEach(split);
  if (schemes.length) await repaint(paint.value);
  xray();
  def = (p.manifest as unknown as { vehicle: VehicleDef }).vehicle;
  rig = new VehicleRig(root, def);
  sim = new VehicleSim(def, height);
  $('info').textContent = `${p.manifest.version} · ${tris.toLocaleString()} triangles · ${draws} draw calls`;
  if (w && burnt) {
    const m = w.manifest as unknown as { wreck: WreckRecord; vehicle: WreckDef };
    let n = 0;
    burnt.scene.traverse((o) => { const k = o as THREE.SkinnedMesh; if (k.isMesh) { k.castShadow = k.receiveShadow = true; k.frustumCulled = false; n += k.geometry.index!.count / 3; } });
    wreck = new WreckPreview(burnt.scene, m.wreck, m.vehicle, height);
    scene.add(burnt.scene);
    // Compile its shader and upload its textures now, not at the moment of the swap.
    burnt.scene.visible = true;
    renderer.compile(scene, camera);
    burnt.scene.traverse((o) => { const t = ((o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined); if (t) for (const x of [t.map, t.normalMap, t.roughnessMap, t.aoMap]) if (x) renderer.initTexture(x); });
    burnt.scene.visible = false;
    $('wreck-info').textContent = `${w.manifest.id} ${w.manifest.version} · ${n.toLocaleString()} triangles · ${m.wreck.loose.length} loose parts`;
  } else $('wreck-info').textContent = 'This vehicle has no wreck package.';
  buildJoints();
  buildTyres();
  await crew(loader, (p.manifest as { vehicleClass?: string }).vehicleClass);
  frames.clear();
  for (const n of p.manifest.nodes ?? []) {
    const o = root.getObjectByName(n);
    if (!o) { fail(`${id}: node '${n}' is missing`); continue; }
    const ax = new THREE.AxesHelper(0.12);
    (ax.material as THREE.Material).depthTest = false;
    ax.add(label(n));
    ax.visible = false;
    ax.userData.frame = true;
    o.add(ax);
  }
  showFrames();
  defaults();
  restart(0, 6);
}
/** One button per wheel: whole, flat, shot off, whole again. */
const TYRE = ['whole', 'flat', 'off'] as const;
let tyres: number[] = [];
function setTyre(i: number, state: number) {
  const w = def.wheels[i], c = sim.wheels[i];
  if (!w.tyre || !w.flat) return;
  tyres[i] = state;
  root.getObjectByName(w.tyre)!.scale.setScalar(state === 0 ? 1 : 1e-4);
  root.getObjectByName(w.flat)!.scale.setScalar(state === 1 ? 1 : 1e-4);
  c.radius = [w.radius, w.flatRadius!, w.rimRadius!][state]; c.grip = [1, 0.7, 0.45][state];
  $(`tyre_${i}`).textContent = `${w.name}: ${TYRE[state]}`;
}
function buildTyres() {
  $('tyres').replaceChildren(...def.wheels.flatMap((w, i) => {
    if (!w.tyre) return [];
    const b = document.createElement('button');
    b.id = `tyre_${i}`; b.textContent = `${w.name}: whole`;
    b.onclick = () => { setTyre(i, (tyres[i] + 1) % 3); b.blur(); };
    return [b];
  }));
  tyres = def.wheels.map(() => 0);
}
/** The operator at the wheel, to see how much of a driver shows from outside. Only the driver has a clip so far. */
let driver: THREE.AnimationMixer | null = null;
async function crew(loader: GLTFLoader, vehicleClass?: string) {
  driver = null;
  const seat = def.seats?.find((s) => s.name === 'driver'), man = packages.find((x) => x.manifest.id === 'character.rugged_operator'), anims = man && animationPackageOf(man.manifest);
  const drive = anims?.manifest.clips?.find((c) => c.name === 'vehicle_drive'), clipFile = anims?.manifest.files[(drive?.file ?? 'animations') as 'animations' | 'animationsLater'];
  if (!seat || !man || !anims || !clipFile || drive?.vehicle?.class !== vehicleClass) return;
  const [body, moves] = await Promise.all([loader.loadAsync(man.url(man.manifest.files.lods![0].file)!), loader.loadAsync(anims.url(clipFile)!)]);
  const clip = moves.animations.find((a) => a.name === 'vehicle_drive');
  if (!clip) return;
  body.scene.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.frustumCulled = false; o.castShadow = o.receiveShadow = true; } });
  body.scene.name = 'crew';
  root.getObjectByName(seat.node)!.add(body.scene);
  driver = new THREE.AnimationMixer(body.scene);
  driver.clipAction(clip).play();
  driver.update(0);
  body.scene.visible = input('crew').checked;
}
function restart(x = 0, z = 6, yaw = 0) {
  repair();
  sim.reset(x, z, yaw);
  rig.resetSecondary();
  sim.apply(root);
  root.updateMatrixWorld(true);
  follow(1, true);
}

function repair() {
  wreck?.stop();
  root.parent!.visible = true;
  frames.visible = true;
  showFrames();
  $('blow').textContent = 'Blow it up (B)';
  ($('blow') as HTMLButtonElement).disabled = !wreck;
}
/** Swap the vehicle for its wreck where it stands, or bring it back there. */
function blow() {
  if (!wreck) return;
  if (wreck.active) { restart(sim.pos.x, sim.pos.z, yawOf()); return; }
  auto = false;
  wreck.start(root, sim.vel, input('throw').checked);
  root.parent!.visible = false;
  root.traverse((o) => { if (o.userData.frame) (o.children[0] as CSS2DObject).element.style.display = 'none'; });
  $('blow').textContent = 'Repair it (B)';
}

// ---------------------------------------------------------------- input
const keys = new Set<string>();
const DRIVE = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'];
/** Q and E turn the turret, T and G tilt the roof gun. They move the sliders. */
const GUN = ['KeyQ', 'KeyE', 'KeyT', 'KeyG'];
function aimGun(dt: number) {
  const k = (a: string) => (keys.has(a) ? 1 : 0), t = input('turret'), g = input('gun-tilt');
  const turn = k('KeyQ') - k('KeyE'), tilt = k('KeyT') - k('KeyG');
  if (turn) t.value = String(((Number(t.value) + turn * 70 * dt + 540) % 360) - 180);
  if (tilt) g.value = String(Number(g.value) + tilt * 25 * dt);
  rig.setJoint('turret', Number(t.value));
  rig.setJoint('mg_yaw', Number(input('gun-turn').value));
  rig.setJoint('mg_pitch', -Number(g.value));
}
/** S brakes to a stop and holds there; only pressing it again at a standstill reverses. */
let reverse = false;
addEventListener('keydown', (e) => {
  if ((e.code === 'KeyS' || e.code === 'ArrowDown') && !e.repeat) reverse = sim.speed < 0.8;
  if (DRIVE.includes(e.code)) { e.preventDefault(); keys.add(e.code); auto = false; (document.activeElement as HTMLElement)?.blur(); }
  if (GUN.includes(e.code)) { keys.add(e.code); (document.activeElement as HTMLElement)?.blur(); }
  if (e.code === 'KeyR') restart(sim.pos.x, sim.pos.z, yawOf());
  if (e.code === 'KeyB' && !e.repeat) blow();
  if (e.code === 'KeyC') setCam((cam + 1) % CAMS.length);
});
addEventListener('keyup', (e) => keys.delete(e.code));
addEventListener('blur', () => keys.clear());
let auto = params.has('auto');
/** Speeds the automatic drive holds from each z on (km/h). */
const PLAN: [number, number][] = [[-99, 25], [18, 18], [50, 32], [76, 14], [94, 20], [128, 18], [150, 45], [172, 30], [204, 22], [LENGTH, 45]];
function controls(): Input {
  if (auto) {
    const f = new THREE.Vector3(0, 0, 1).applyQuaternion(sim.quat), yaw = Math.atan2(f.x, f.z);
    const past = sim.pos.z > LENGTH + 5;
    const kmh = PLAN.filter(([z]) => sim.pos.z >= z).at(-1)![1], e = kmh / 3.6 - sim.speed;
    if (sim.pos.z > LENGTH + 90) restart();
    // After the course: a slalom at speed, then back to the start.
    const steer = past ? Math.sin((sim.pos.z - LENGTH) / 9) * 0.9 : THREE.MathUtils.clamp(-sim.pos.x * 0.25 - yaw * 2, -1, 1);
    return { throttle: THREE.MathUtils.clamp(e * 0.8, 0, 1), brake: THREE.MathUtils.clamp(-e * 0.3, 0, 1), steer, handbrake: false };
  }
  const has = (...k: string[]) => k.some((x) => keys.has(x));
  const fwd = has('KeyW', 'ArrowUp'), back = has('KeyS', 'ArrowDown');
  const brake = (back && (sim.speed > 0.8 || !reverse)) || (fwd && sim.speed < -0.8);
  return { throttle: brake ? 0 : fwd ? 1 : back ? -0.6 : 0, brake: brake ? 1 : 0, handbrake: has('Space'),
           steer: (has('KeyA', 'ArrowLeft') ? 1 : 0) - (has('KeyD', 'ArrowRight') ? 1 : 0) };
}

// ---------------------------------------------------------------- cameras
type Cam = { name: string; from: [number, number, number]; at: [number, number, number]; rigid?: boolean; on?: string };
const CAMS: Cam[] = [
  { name: 'Chase', from: [0.4, 3.1, -8.4], at: [0, 1.2, 0.6] }, { name: 'Side', from: [8.2, 1.3, 0.3], at: [0, 1, 0] },
  { name: 'Front', from: [-2.6, 1.2, 7.4], at: [0, 1.0, 0] },
  { name: 'Front wheel', from: [2.9, 0.85, 3.6], at: [0.75, 0.6, 1.6] }, { name: 'Under', from: [0.2, 0.32, 4.6], at: [0, 0.55, 1.5] },
  { name: 'Driver', from: [0.5, 1.657, -0.08], at: [0.5, 1.6, 1.2], rigid: true },
  { name: 'Gunner', from: [0, 2.324, -0.36], at: [0, 2.324, 1], rigid: true, on: 'turret' },
];
let cam = 0;
const lastPos = new THREE.Vector3(), target = new THREE.Vector3();
let lastYaw = 0;
CAMS.forEach((c, i) => {
  const b = document.createElement('button');
  b.textContent = c.name;
  b.onclick = () => setCam(i);
  $('cams').appendChild(b);
});
function setCam(i: number) { cam = i; follow(1, true); }
const yawOf = () => { const f = new THREE.Vector3(0, 0, 1).applyQuaternion(sim.quat); return Math.atan2(f.x, f.z); };
/** Move the camera with the vehicle: it follows position and heading, not lean, so sway stays visible. */
function follow(dt: number, snap = false) {
  const c = CAMS[cam], Y = new THREE.Vector3(0, 1, 0);
  if (c.rigid) {
    orbit.enabled = false;
    const ride = (p: THREE.Vector3) => {                                        // eyes that turn with the turret go round its axis
      const pivot = c.on && def.joints.some((j) => j.bone === c.on) ? new THREE.Vector3(0, 0, -0.42) : null;
      if (pivot) p.sub(pivot).applyAxisAngle(Y, THREE.MathUtils.degToRad(rig.jointAngles.get(c.on!) ?? 0)).add(pivot);
      return p.applyMatrix4(root.matrixWorld);
    };
    ride(camera.position.set(...c.from));
    camera.up.copy(Y).applyQuaternion(root.quaternion);
    camera.lookAt(ride(target.set(...c.at)));
    return;
  }
  orbit.enabled = true;
  camera.up.copy(Y);
  const base = new THREE.Vector3(sim.pos.x, height(sim.pos.x, sim.pos.z), sim.pos.z), yaw = yawOf();
  if (snap) {
    lastPos.copy(base); lastYaw = yaw;
    orbit.target.set(...c.at).applyAxisAngle(Y, yaw).add(base);
    camera.position.set(...c.from).applyAxisAngle(Y, yaw).add(base);
  } else {
    const turn = Math.atan2(Math.sin(yaw - lastYaw), Math.cos(yaw - lastYaw)) * Math.min(1, dt * 4);
    base.y = lastPos.y + (base.y - lastPos.y) * Math.min(1, dt * 5);
    for (const v of [camera.position, orbit.target]) v.sub(lastPos).applyAxisAngle(Y, turn).add(base);
    lastYaw += turn; lastPos.copy(base);
  }
  orbit.update();
}

// ---------------------------------------------------------------- panel
const goal = new Map<string, number>();
function buildJoints() {
  $('joints').innerHTML = '';
  goal.clear();
  for (const j of def.joints.filter((x) => x.kind === 'door' || x.kind === 'hood')) {
    const b = document.createElement('button');
    b.textContent = j.bone.replace('_', ' ');
    const open = Math.abs(j.minDeg) > Math.abs(j.maxDeg) ? j.minDeg : j.maxDeg;
    b.onclick = () => goal.set(j.bone, goal.get(j.bone) ? 0 : open);
    $('joints').appendChild(b);
  }
}
function tune() {
  const t = def.tuning, k = Number(input('damp').value);
  sim.tune.rideHz = Number(input('hz').value);
  sim.tune.dampingBump = t.dampingBump * k;
  sim.tune.dampingRebound = t.dampingRebound * k;
  rig.sway = Number(input('sway').value);
  $('hz-v').textContent = `${sim.tune.rideHz.toFixed(2)} Hz`;
  $('damp-v').textContent = `× ${k.toFixed(2)}`;
  $('sway-v').textContent = `× ${rig.sway.toFixed(2)}`;
}
function defaults() { input('hz').value = String(def.tuning.rideHz); input('damp').value = input('sway').value = '1'; tune(); }
for (const id of ['hz', 'damp', 'sway']) input(id).oninput = tune;
$('defaults').onclick = defaults;
const showFrames = () => root?.traverse((o) => {
  if (!o.userData.frame) return;
  o.visible = input('frames').checked;
  (o.children[0] as CSS2DObject).element.style.display = o.visible ? '' : 'none';
});
input('frames').onchange = showFrames;
input('xray').onchange = xray;
input('crew').onchange = () => { const c = root.getObjectByName('crew'); if (c) c.visible = input('crew').checked; };
$('blow').onclick = () => { blow(); $('blow').blur(); };
$('auto').onclick = () => { if (wreck?.active) restart(sim.pos.x, sim.pos.z, yawOf()); auto = !auto; if (auto && sim.pos.z > LENGTH) restart(); };
const go = $<HTMLSelectElement>('goto');
go.append(new Option('Start', '6'), ...FEATURES.map((f) => new Option(f.name, String(f.z - 9))), new Option('Slalom cones (open field)', 'slalom'));
go.onchange = () => { if (go.value === 'slalom') restart(-20, 0); else restart(0, Number(go.value)); go.blur(); };
const pick = $<HTMLSelectElement>('pkg');
for (const p of vehicles) pick.append(new Option(p.manifest.id, p.manifest.id));
pick.onchange = () => load(pick.value).catch(fail);
$<HTMLSelectElement>('paint').onchange = (e) => { repaint((e.target as HTMLSelectElement).value).catch(fail); (e.target as HTMLElement).blur(); };
$<HTMLSelectElement>('lod').onchange = (e) => { load(pick.value, Number((e.target as HTMLSelectElement).value)).catch(fail); (e.target as HTMLElement).blur(); };

// ---------------------------------------------------------------- loop
let last = performance.now(), wiper = 0, ready = false, fps = 60;
const peak = { roll: 0, pitch: 0 };
function frame(dt: number) {
  if (wreck?.active) {                                                        // the wreck leads; the hidden vehicle goes along so cameras keep working
    wreck.update(dt);
    root.position.copy(wreck.root.position); root.quaternion.copy(wreck.root.quaternion);
    root.updateMatrixWorld(true);
    sim.pos.copy(root.position); sim.quat.copy(root.quaternion); sim.speed = wreck.speed;
    return;
  }
  sim.update(dt, controls());
  driver?.update(dt);
  sim.apply(root);
  rig.pose(sim.wheels, sim.steer);
  for (const [b, g] of goal) {
    const a = rig.jointAngles.get(b) ?? 0;
    rig.setJoint(b, a + (g - a) * (1 - Math.exp(-dt * 5)));
  }
  aimGun(dt);
  wiper = input('wipers').checked ? wiper + dt * 4.2 : 0;
  const sweep = 40 * (1 - Math.cos(wiper));
  rig.setJoint('wiper_l', -sweep); rig.setJoint('wiper_r', sweep);
  rig.updateSecondary(dt, sim.specificForce);
  root.updateMatrixWorld(true);
  const a = sim.attitude(), d = Math.exp(-dt * 0.7);
  peak.roll = Math.max(Math.abs(a.roll), peak.roll * d); peak.pitch = Math.max(Math.abs(a.pitch), peak.pitch * d);
}
renderer.setAnimationLoop(() => {
  const now = performance.now(), real = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (!ready) return;
  if (!frozen) frame(real * (input('slow').checked ? 0.25 : 1));
  if (!frozen) follow(real);
  draw(real);
});
let frozen = false;
function draw(real: number) {
  sun.target.position.copy(sim.pos);
  sun.position.copy(sim.pos).add(new THREE.Vector3(7, 14, 5));
  renderer.render(scene, camera);
  labels.render(scene, camera);
  fps += (1 / Math.max(real, 1e-3) - fps) * 0.05;
  const a = sim.attitude(), bar = (t: number) => {
    const n = Math.round(((t + def.suspension.droop) / (def.suspension.bump + def.suspension.droop)) * 16);
    return '▕' + '█'.repeat(Math.max(0, Math.min(16, n))).padEnd(16, '·') + '▏';
  };
  $('stats').textContent = [
    `speed   ${(sim.speed * 3.6).toFixed(0).padStart(4)} km/h`, `lean    ${a.roll.toFixed(1).padStart(5)}°  (recent ${peak.roll.toFixed(1)}°)`,
    `pitch   ${a.pitch.toFixed(1).padStart(5)}°  (recent ${peak.pitch.toFixed(1)}°)`, '', 'wheel travel (full = compressed)',
    ...sim.wheels.map((w, i) => `${def.wheels[i].name} ${bar(w.travel)} ${(w.travel * 100).toFixed(1).padStart(5)} cm`), '',
    `draw calls ${renderer.info.render.calls} · ${fps.toFixed(0)} fps`].join('\n');
  ($('auto') as HTMLButtonElement).textContent = auto ? 'Stop automatic driving' : 'Drive the course for me';
}
if (!vehicles.length) fail('No vehicle packages under art/vehicles/*/export/.');
else load(vehicles[0].manifest.id, Number(params.get('lod') ?? 0)).then(() => { ready = true; document.body.dataset.ready = '1'; }).catch(fail);

// Dev hook for headless checks (?debug): step to an exact moment instead of waiting in real time.
if (params.has('debug')) Object.assign(window, { drive: {
  get sim() { return sim; }, get rig() { return rig; }, get wreck() { return wreck; }, height, blow, setCam, goal, restart, setTyre, set auto(v: boolean) { auto = v; },
  advance(seconds: number) { frozen = true; for (let t = 0; t < seconds; t += 1 / 60) { frame(1 / 60); follow(1 / 60); } draw(1 / 60); },
} });
