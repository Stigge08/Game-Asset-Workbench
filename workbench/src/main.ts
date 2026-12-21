import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import { packages, type ClipInfo, type Package } from './packages';

// ---------------------------------------------------------------- DOM
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const ui = {
  viewport: $('viewport'), pkg: $<HTMLSelectElement>('pkg'), lod: $<HTMLSelectElement>('lod'), pkgInfo: $('pkg-info'),
  clip: $<HTMLSelectElement>('clip'), play: $<HTMLButtonElement>('play'), rate: $<HTMLInputElement>('rate'),
  scrub: $<HTMLInputElement>('scrub'), markers: $('markers'), clipInfo: $('clip-info'), treadmill: $<HTMLInputElement>('treadmill'),
  skeleton: $<HTMLInputElement>('skeleton'), sockets: $<HTMLInputElement>('sockets'), wire: $<HTMLInputElement>('wire'),
  ruler: $<HTMLInputElement>('ruler'), helmet: $<HTMLInputElement>('helmet'), weapon: $<HTMLSelectElement>('weapon'), stats: $('stats'), errors: $('errors'),
};
const errors: string[] = [];
function fail(msg: string) {
  errors.push(msg);
  ui.errors.textContent = errors.join('\n');
  console.error(msg);
}

// ---------------------------------------------------------------- renderer / scene
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
ui.viewport.appendChild(renderer.domElement);
const labels = new CSS2DRenderer();
labels.domElement.style.cssText = 'position:absolute;inset:0;pointer-events:none';
ui.viewport.appendChild(labels.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x55575c);
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.6;
const sun = new THREE.DirectionalLight(0xffffff, 2.2);
sun.position.set(2.5, 5, 3.5);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -2, right: 2, top: 2.5, bottom: -0.5, near: 0.5, far: 15 });
scene.add(sun, new THREE.HemisphereLight(0xdfe6ee, 0x4a4036, 0.6));

const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ opacity: 0.35 }));
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
const grid = new THREE.GridHelper(20, 20, 0x8a8c92, 0x6a6c72); // 1 m cells
scene.add(ground, grid);

const camera = new THREE.PerspectiveCamera(35, 1, 0.05, 100);
camera.position.set(0, 1.3, 4.2);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0.95, 0);
controls.enableDamping = true;

function resize() {
  const { clientWidth: w, clientHeight: h } = ui.viewport;
  renderer.setSize(w, h);
  labels.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

// ---------------------------------------------------------------- loading
const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
const loader = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, Promise<GLTF>>();
const loadGltf = (url: string) => {
  if (!cache.has(url)) cache.set(url, loader.loadAsync(url));
  return cache.get(url)!;
};

interface Lod { level: number; root: THREE.Object3D; mixer: THREE.AnimationMixer; tris: number; bones: number; materials: number }
interface Loaded { pkg: Package; group: THREE.Group; lods: Lod[]; clips: THREE.AnimationClip[]; height: number }
let current: Loaded | null = null;
let activeLod = 0;
let action: THREE.AnimationAction[] = [];
let clipInfo: ClipInfo | undefined;
let playing = true;
let weaponRoot: THREE.Object3D | null = null;
const helpers = new THREE.Group();
scene.add(helpers);

function measure(root: THREE.Object3D) {
  let tris = 0;
  const bones = new Set<THREE.Bone>();
  const mats = new Set<THREE.Material>();
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (m.isMesh) {
      const g = m.geometry;
      tris += (g.index ? g.index.count : g.attributes.position.count) / 3;
      (Array.isArray(m.material) ? m.material : [m.material]).forEach((x) => mats.add(x));
      m.castShadow = true;
      m.receiveShadow = true;
      if ((m as THREE.SkinnedMesh).isSkinnedMesh) (m as THREE.SkinnedMesh).skeleton.bones.forEach((b) => bones.add(b));
    }
  });
  return { tris, bones: bones.size, materials: mats.size };
}

async function loadPackage(pkg: Package): Promise<Loaded> {
  const m = pkg.manifest;
  const group = new THREE.Group();
  group.name = m.id;
  const lods: Lod[] = [];
  const lodDefs = m.type === 'character' ? (m.files.lods ?? []) : [{ level: 0, file: m.files.model ?? '' }];
  for (const def of lodDefs) {
    const url = pkg.url(def.file);
    if (!url) {
      fail(`${m.id}: LOD${def.level} file '${def.file}' is listed in manifest.json but was not exported.`);
      continue;
    }
    const gltf = await loadGltf(url);
    const root = gltf.scene.clone(true);
    rebindSkinnedClone(gltf.scene, root);
    for (const n of m.defaultHidden ?? []) {
      const node = root.getObjectByName(n);
      if (node) node.visible = false;
      else fail(`${m.id}: defaultHidden node '${n}' not found in LOD${def.level}.`);
    }
    group.add(root);
    lods.push({ level: def.level, root, mixer: new THREE.AnimationMixer(root), ...measure(root) });
  }
  let clips: THREE.AnimationClip[] = [];
  const animUrl = m.type === 'character' ? pkg.url(m.files.animations) : pkg.url(m.files.model);
  if (m.files.animations && !animUrl) fail(`${m.id}: animations file '${m.files.animations}' is missing.`);
  if (animUrl) clips = (await loadGltf(animUrl)).animations;
  for (const c of m.clips ?? []) {
    if (!clips.some((k) => k.name === c.name)) fail(`${m.id}: clip '${c.name}' is in manifest.json but not in the animation file.`);
  }
  const box = new THREE.Box3().setFromObject(group);
  return { pkg, group, lods, clips, height: box.isEmpty() ? 0 : box.max.y - box.min.y };
}

/** Object3D.clone() does not rebind skeletons; use SkeletonUtils-style rebinding by name. */
function rebindSkinnedClone(source: THREE.Object3D, clone: THREE.Object3D) {
  const byName = new Map<string, THREE.Object3D>();
  clone.traverse((o) => byName.set(o.name, o));
  const srcMeshes: THREE.SkinnedMesh[] = [];
  source.traverse((o) => (o as THREE.SkinnedMesh).isSkinnedMesh && srcMeshes.push(o as THREE.SkinnedMesh));
  let i = 0;
  clone.traverse((o) => {
    const sm = o as THREE.SkinnedMesh;
    if (!sm.isSkinnedMesh) return;
    const src = srcMeshes[i++];
    const bones = src.skeleton.bones.map((b) => byName.get(b.name) as THREE.Bone);
    sm.bind(new THREE.Skeleton(bones, src.skeleton.boneInverses), src.bindMatrix);
  });
}

// ---------------------------------------------------------------- UI wiring
function option(sel: HTMLSelectElement, value: string, text: string) {
  const o = document.createElement('option');
  o.value = value;
  o.textContent = text;
  sel.appendChild(o);
}

function findNode(name: string): THREE.Object3D | undefined {
  return current?.lods.find((l) => l.level === activeLod)?.root.getObjectByName(name);
}

function rebuildHelpers() {
  helpers.clear();
  current?.lods.forEach((l) => l.root.traverse((o) => o.children.filter((c) => c.userData.wbHelper).forEach((c) => o.remove(c))));
  if (!current) return;
  const lod = current.lods.find((l) => l.level === activeLod);
  if (!lod) return;
  if (ui.skeleton.checked) {
    const sh = new THREE.SkeletonHelper(lod.root);
    (sh.material as THREE.LineBasicMaterial).depthTest = false;
    helpers.add(sh);
  }
  const m = current.pkg.manifest;
  if (ui.sockets.checked) {
    const names = m.type === 'character' ? (m.sockets ?? []) : ['grip', 'support_hand', 'muzzle', 'magazine', ...(m.nodes ?? [])];
    for (const n of names) {
      const node = lod.root.getObjectByName(n);
      if (!node) {
        fail(`${m.id}: socket/node '${n}' not found in LOD${lod.level}.`);
        continue;
      }
      const axes = new THREE.AxesHelper(0.08);
      (axes.material as THREE.LineBasicMaterial).depthTest = false;
      axes.renderOrder = 10;
      const div = document.createElement('div');
      div.className = 'label3d';
      div.textContent = n;
      const label = new CSS2DObject(div);
      axes.add(label);
      axes.userData.wbHelper = true;
      node.add(axes);
    }
  }
  if (ui.ruler.checked && current.height > 0) {
    const h = current.height;
    const geo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-0.5, 0, 0), new THREE.Vector3(-0.5, h, 0),
      new THREE.Vector3(-0.58, h, 0), new THREE.Vector3(-0.42, h, 0)]);
    const line = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0xd0a85c }));
    const div = document.createElement('div');
    div.className = 'label3d';
    div.textContent = `${h.toFixed(3)} m`;
    const label = new CSS2DObject(div);
    label.position.set(-0.5, h + 0.05, 0);
    helpers.add(line, label);
  }
  lod.root.traverse((o) => {
    const mesh = o as THREE.Mesh;
    if (mesh.isMesh) (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).forEach((mat) => ((mat as THREE.MeshStandardMaterial).wireframe = ui.wire.checked));
  });
}

function setLod(level: number) {
  activeLod = level;
  current?.lods.forEach((l) => (l.root.visible = l.level === level));
  attachWeapon();
  rebuildHelpers();
}

function setClip(name: string) {
  action.forEach((a) => a.stop());
  action = [];
  if (!current) return;
  const clip = current.clips.find((c) => c.name === name);
  clipInfo = current.pkg.manifest.clips?.find((c) => c.name === name);
  ui.markers.innerHTML = '';
  if (!clip) {
    ui.clipInfo.textContent = current.clips.length ? '' : 'No clips exported yet.';
    return;
  }
  action = current.lods.map((l) => {
    const a = l.mixer.clipAction(clip);
    a.setLoop(clipInfo?.loop === false ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
    a.clampWhenFinished = true;
    return a.play();
  });
  ui.scrub.max = String(clip.duration);
  for (const mk of clipInfo?.markers ?? []) {
    const s = document.createElement('span');
    s.textContent = mk.name;
    s.style.left = `${(mk.time / clip.duration) * 100}%`;
    ui.markers.appendChild(s);
  }
  const speed = clipInfo?.referenceSpeed;
  ui.clipInfo.textContent = `${clip.duration.toFixed(3)} s · ${Math.round(clip.duration * 30)} frames @30` + (speed ? ` · ${speed} m/s reference` : '');
  ui.treadmill.disabled = !speed;
  if (!speed) ui.treadmill.checked = false;
}

async function attachWeapon() {
  if (weaponRoot) weaponRoot.removeFromParent();
  weaponRoot = null;
  const id = ui.weapon.value;
  if (!id || !current) return;
  const wpkg = packages.find((p) => p.manifest.id === id);
  const url = wpkg?.url(wpkg.manifest.files.model);
  if (!wpkg || !url) return fail(`${id}: model file not exported.`);
  const socket = findNode('socket_hand_r');
  if (!socket) return fail(`${current.pkg.manifest.id}: socket_hand_r missing; cannot attach ${id}.`);
  weaponRoot = (await loadGltf(url)).scene.clone(true);
  measure(weaponRoot);
  socket.add(weaponRoot); // asset-contract §4: identity transform, origin == grip
}

async function selectPackage(id: string) {
  if (current) scene.remove(current.group);
  current = null;
  const pkg = packages.find((p) => p.manifest.id === id);
  if (!pkg) return;
  current = await loadPackage(pkg);
  scene.add(current.group);
  const m = pkg.manifest;
  ui.pkgInfo.textContent = `${m.type} · v${m.version} · ${current.lods.length} LOD(s) · ${current.clips.length} clip(s)`;
  ui.lod.innerHTML = '';
  current.lods.forEach((l) => option(ui.lod, String(l.level), `LOD${l.level} · ${l.tris.toLocaleString()} tris`));
  ui.clip.innerHTML = '';
  current.clips.forEach((c) => option(ui.clip, c.name, c.name));
  ui.weapon.disabled = m.type !== 'character';
  setLod(current.lods[0]?.level ?? 0);
  applyRemovable();
  setClip(ui.clip.value);
}

ui.pkg.onchange = () => selectPackage(ui.pkg.value);
ui.lod.onchange = () => setLod(Number(ui.lod.value));
ui.clip.onchange = () => setClip(ui.clip.value);
ui.play.onclick = () => {
  playing = !playing;
  ui.play.textContent = playing ? 'Pause' : 'Play';
};
ui.scrub.oninput = () => {
  playing = false;
  ui.play.textContent = 'Play';
  current?.lods.forEach((l) => l.mixer.setTime(Number(ui.scrub.value)));
};
[ui.skeleton, ui.sockets, ui.wire, ui.ruler].forEach((el) => (el.onchange = rebuildHelpers));

/** Removable gear test: hide the worn copies and swap the hair variant, as the game would. */
function applyRemovable() {
  const worn = ui.helmet.checked;
  for (const lod of current?.lods ?? []) {
    for (const r of current!.pkg.manifest.removable ?? []) {
      const node = lod.root.getObjectByName(r.node);
      if (!node) {
        fail(`${current!.pkg.manifest.id}: removable node '${r.node}' not found in LOD${lod.level}.`);
        continue;
      }
      node.visible = worn;
      const on = lod.root.getObjectByName((worn ? r.hairWhenWorn : r.hairWhenRemoved) ?? '');
      const off = lod.root.getObjectByName((worn ? r.hairWhenRemoved : r.hairWhenWorn) ?? '');
      if (on) on.visible = true;
      if (off) off.visible = false;
    }
  }
}
ui.helmet.onchange = applyRemovable;
ui.weapon.onchange = attachWeapon;
document.querySelectorAll<HTMLButtonElement>('[data-view]').forEach((b) => (b.onclick = () => {
  const d = camera.position.distanceTo(controls.target);
  const dir = { front: [0, 0, 1], side: [-1, 0, 0], back: [0, 0, -1] }[b.dataset.view as 'front' | 'side' | 'back'];
  camera.position.set(controls.target.x + dir[0] * d, controls.target.y, controls.target.z + dir[2] * d);
}));

for (const p of packages) {
  option(ui.pkg, p.manifest.id, `${p.manifest.id} (${p.manifest.version})`);
  if (p.manifest.type === 'weapon') option(ui.weapon, p.manifest.id, p.manifest.id);
}
if (!packages.length) fail('No packages found under art/*/*/export/manifest.json. Run an export script first.');
else selectPackage(packages.find((p) => p.manifest.type === 'character')?.manifest.id ?? packages[0].manifest.id).then(() => {
  ui.pkg.value = current?.pkg.manifest.id ?? '';
}).catch((e) => fail(String(e)));

// ---------------------------------------------------------------- loop
const clock = new THREE.Clock();
let frameMs = 16;
let treadmillT = 0;
renderer.setAnimationLoop(() => {
  const t0 = performance.now();
  const dt = clock.getDelta();
  const rate = Number(ui.rate.value) || 1;
  if (playing) current?.lods.forEach((l) => l.mixer.update(dt * rate));
  const a = action[0];
  if (a && playing) ui.scrub.value = String(a.time);
  if (ui.treadmill.checked && clipInfo?.referenceSpeed && playing) {
    treadmillT += dt * rate;
    grid.position.z = -((clipInfo.referenceSpeed * treadmillT) % 1); // character faces +Z, ground moves −Z
  } else if (!ui.treadmill.checked) grid.position.z = 0;
  controls.update();
  renderer.render(scene, camera);
  labels.render(scene, camera);
  frameMs = frameMs * 0.95 + (performance.now() - t0) * 0.05;
  const info = renderer.info.render;
  const lod = current?.lods.find((l) => l.level === activeLod);
  ui.stats.textContent = [
    `draw calls   ${info.calls}`,
    `triangles    ${info.triangles.toLocaleString()}`,
    `cpu frame    ${frameMs.toFixed(2)} ms`,
    lod ? `model tris   ${lod.tris.toLocaleString()}` : '',
    lod ? `bones        ${lod.bones}` : '',
    lod ? `materials    ${lod.materials}` : '',
    current ? `height       ${current.height.toFixed(3)} m` : '',
    `textures     ${renderer.info.memory.textures}`,
  ].filter(Boolean).join('\n');
});
