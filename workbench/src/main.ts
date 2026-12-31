import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { CSS2DObject, CSS2DRenderer } from 'three/addons/renderers/CSS2DRenderer.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { animationPackageOf, clipUrls, packages, type ClipInfo, type Package, type Ragdoll } from './packages';
import { Playtest } from './playtest';
import { ragdollStandIn } from './standin';
import { buildFixtures, Runner, SCENARIOS, type Stage } from './testbed';

// ---------------------------------------------------------------- DOM
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const ui = {
  viewport: $('viewport'), pkg: $<HTMLSelectElement>('pkg'), lod: $<HTMLSelectElement>('lod'), pkgInfo: $('pkg-info'),
  clip: $<HTMLSelectElement>('clip'), play: $<HTMLButtonElement>('play'), rate: $<HTMLInputElement>('rate'),
  scrub: $<HTMLInputElement>('scrub'), markers: $('markers'), clipInfo: $('clip-info'), treadmill: $<HTMLInputElement>('treadmill'),
  skeleton: $<HTMLInputElement>('skeleton'), sockets: $<HTMLInputElement>('sockets'), wire: $<HTMLInputElement>('wire'),
  ruler: $<HTMLInputElement>('ruler'), ragdoll: $<HTMLInputElement>('ragdoll'), applyTurn: $<HTMLInputElement>('applyturn'),
  testbed: $<HTMLInputElement>('testbed'), scenario: $<HTMLSelectElement>('scenario'), run: $<HTMLButtonElement>('run'),
  stopScn: $<HTMLButtonElement>('stopscn'), scnReport: $('scnreport'), scnRaw: $('scnraw'), scnRawBox: $<HTMLDetailsElement>('scnrawbox'),
  fixLabels: $<HTMLInputElement>('fixlabels'), follow: $<HTMLInputElement>('follow'), centre: $<HTMLButtonElement>('centre'),
  dropIn: $<HTMLButtonElement>('dropin'), hit: $<HTMLSelectElement>('hit'), fire: $<HTMLButtonElement>('fire'), autoHit: $<HTMLInputElement>('autohit'), helmet: $<HTMLInputElement>('helmet'), weapon: $<HTMLSelectElement>('weapon'), medium: $<HTMLSelectElement>('medium'), stow: $<HTMLInputElement>('stow'), stats: $('stats'), errors: $('errors'),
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
// Without a bias, every lit surface shadows itself in fine stripes (shadow acne): it read as netting
// on the face and darkened the skin. normalBias offsets along the surface normal, in world units.
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.03;
scene.add(sun, new THREE.HemisphereLight(0xdfe6ee, 0x4a4036, 0.6));

const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.ShadowMaterial({ opacity: 0.35 }));
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
const grid = new THREE.GridHelper(20, 20, 0x8a8c92, 0x6a6c72); // 1 m cells
// The water's surface while a clip with `surface` plays (asset contract, section 16); its lines run past him with the treadmill.
const water = new THREE.Group(), ripples = new THREE.GridHelper(12, 24, 0xbfd8e4, 0x9fc0d0);
Object.assign(ripples.material as THREE.LineBasicMaterial, { transparent: true, opacity: 0.35, depthWrite: false });
water.add(new THREE.Mesh(new THREE.PlaneGeometry(12, 12).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x2f6f86, transparent: true, opacity: 0.42, roughness: 0.25, side: THREE.DoubleSide, depthWrite: false })), ripples);
water.visible = false;
/** The edge of `swim_climb`: a block whose top front edge is where the clip has it. */
const quay = new THREE.Mesh(new THREE.BoxGeometry(2, 3, 2).translate(0, -1.5, 1), new THREE.MeshStandardMaterial({ color: 0x77736b, roughness: 0.9 }));
quay.visible = false;
scene.add(ground, grid, water, quay);
/** A clip with `rootPath` is shown in place: ground, water and edge go past him the other way. */
function passBy(t: number) {
  const K = clipInfo?.rootPath?.keys;
  if (clipInfo?.surface === undefined) { if (water.visible || quay.visible) water.visible = quay.visible = false; return; }
  let f = 0, u = 0;
  if (K) { const i = Math.max(1, K.findIndex((k) => k[0] >= t)), a = K[i - 1], b = K[i] ?? a, q = b[0] > a[0] ? Math.min(1, (t - a[0]) / (b[0] - a[0])) : 0; f = a[1] + (b[1] - a[1]) * q; u = a[3] + (b[3] - a[3]) * q; }
  water.visible = true;
  water.position.set(0, clipInfo.surface - u, K ? -(f % 0.5) : 0);
  const e = clipInfo.edge;
  quay.visible = !!e;
  if (e) quay.position.set(0, clipInfo.surface + e.height - u, e.ahead - f);
}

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
interface Loaded {
  pkg: Package; group: THREE.Group; lods: Lod[]; clips: THREE.AnimationClip[]; height: number;
  /** Clip info from the manifest that holds the clips: the class animation package for a character. */
  clipInfos: ClipInfo[];
  /** Additive clips, converted to differences from their reference frame (asset contract §6). */
  additive: Map<string, THREE.AnimationClip>;
}
let current: Loaded | null = null;
let activeLod = 0;
let action: THREE.AnimationAction[] = [];
let clipInfo: ClipInfo | undefined;
let playing = true;
/** True from Run until the user picks a clip or package or presses Stop: the character stays where
 * the scenario left it, among its fixtures. */
let inScenario = false;
/** The playtest while the user has dropped in (see enterPlaytest); null in the viewer. */
let play: Playtest | null = null;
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
  const lodDefs = m.type === 'character' || m.type === 'vehicle' || m.type === 'emplacement' ? (m.files.lods ?? [])
    // A weapon's close-up level (first person) shows as LOD0, the level everyone else sees as LOD1.
    : m.files.closeUp ? [{ level: 0, file: m.files.closeUp }, { level: 1, file: m.files.model ?? '' }] : [{ level: 0, file: m.files.model ?? '' }];
  for (const def of lodDefs) {
    const url = pkg.url(def.file);
    if (!url) {
      fail(`${m.id}: LOD${def.level} file '${def.file}' is listed in manifest.json but was not exported.`);
      continue;
    }
    const gltf = await loadGltf(url);
    const root = gltf.scene.clone(true);
    rebindSkinnedClone(gltf.scene, root);
    // three.js keeps a skinned mesh's bounds from the pose it was first drawn in. The helmet's stayed at
    // head height (1.70 m), so a close camera on the downed pose culled the helmet and headset.
    root.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) o.frustumCulled = false; });
    for (const n of m.defaultHidden ?? []) {
      const node = root.getObjectByName(n);
      if (node) node.visible = false;
      else fail(`${m.id}: defaultHidden node '${n}' not found in LOD${def.level}.`);
    }
    group.add(root);
    lods.push({ level: def.level, root, mixer: new THREE.AnimationMixer(root), ...measure(root) });
  }
  let clips: THREE.AnimationClip[] = [];
  // A character plays its body class's animation package (contract 0.9); a weapon its own model's clips.
  const ap = m.type === 'character' ? animationPackageOf(m) : undefined;
  if (m.type === 'character' && !ap) fail(`${m.id}: animation package '${m.animations?.id ?? '(not set)'}' not found; export the body class reference character.`);
  const clipInfos = (ap ? ap.manifest.clips : m.clips) ?? [];
  const animUrl = ap || m.type === 'character' || m.type === 'vehicle' || m.type === 'emplacement' ? undefined : pkg.url(m.files.model);
  if (ap) clips = (await Promise.all(clipUrls(ap).map(loadGltf))).flatMap((g) => g.animations);
  if (animUrl) clips = (await loadGltf(animUrl)).animations;
  for (const c of clipInfos) {
    if (!clips.some((k) => k.name === c.name)) fail(`${ap?.manifest.id ?? m.id}: clip '${c.name}' is in manifest.json but not in the animation file.`);
  }
  const additive = new Map<string, THREE.AnimationClip>();
  for (const c of clipInfos) {
    const clip = clips.find((k) => k.name === c.name);
    if (c.additive && clip) additive.set(c.name, THREE.AnimationUtils.makeClipAdditive(clip.clone(), c.referenceFrame ?? 0, undefined, 30));
  }
  if (m.files.ragdoll && !pkg.json(m.files.ragdoll)) fail(`${m.id}: ragdoll profile '${m.files.ragdoll}' is listed but missing.`);
  const box = new THREE.Box3().setFromObject(group);
  return { pkg, group, lods, clips, clipInfos, additive, height: box.isEmpty() ? 0 : box.max.y - box.min.y };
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
    const names = m.type === 'character' ? (m.sockets ?? []) : m.type === 'vehicle' || m.type === 'emplacement' ? (m.nodes ?? []) : ['grip', 'support_hand', 'muzzle', 'magazine', ...(m.nodes ?? [])];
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
  const rag = m.files.ragdoll ? current.pkg.json<Ragdoll>(m.files.ragdoll) : undefined;
  if (ui.ragdoll.checked && rag) {
    // Draft colliders on their bones; joint anchors coloured by type (ball: cyan, hinge: orange).
    const mat = new THREE.MeshBasicMaterial({ color: 0x7fe0a0, wireframe: true, depthTest: false, transparent: true, opacity: 0.55 });
    for (const b of rag.bodies) {
      const bone = lod.root.getObjectByName(b.bone);
      if (!bone) {
        fail(`${m.id}: ragdoll bone '${b.bone}' not found in LOD${lod.level}.`);
        continue;
      }
      const geo = b.shape === 'box'
        ? new THREE.BoxGeometry(...(b.halfExtents ?? [0.05, 0.05, 0.05]).map((v) => v * 2) as [number, number, number])
        : new THREE.CapsuleGeometry(b.radius ?? 0.05, (b.halfHeight ?? 0) * 2, 4, 10);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.fromArray(b.center);
      mesh.renderOrder = 9;
      mesh.userData.wbHelper = true;
      bone.add(mesh);
    }
    for (const j of rag.joints) {
      const bone = lod.root.getObjectByName(j.child);
      if (!bone) continue;
      const dot = new THREE.Mesh(new THREE.SphereGeometry(0.018, 8, 6),
        new THREE.MeshBasicMaterial({ color: j.type === 'hinge' ? 0xffa040 : 0x40d0ff, depthTest: false }));
      dot.renderOrder = 10;
      dot.userData.wbHelper = true;
      bone.add(dot);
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

/** Upper-body clips made for the crouch are shown over the first pose of crouch_idle's legs, with the upper body's rotation kept (contract §6). */
const CROUCHED = /_crouch_|^stick_charge_ground$/, LEGS = /^(root|pelvis|thigh|calf|foot|ball|helper_glute|helper_knee|socket_holster|socket_tool)/;
const crouchShown = new WeakMap<THREE.AnimationClip, THREE.AnimationClip>();
function overCrouch(clip: THREE.AnimationClip): THREE.AnimationClip {
  const legs = CROUCHED.test(clip.name) ? current?.clips.find((c) => c.name === 'crouch_idle') : undefined;
  if (!legs) return clip;
  let made = crouchShown.get(clip);
  if (made) return made;
  const turn = (c: THREE.AnimationClip, bone: string, t: number) => {
    const track = c.tracks.find((k) => k.name === `${bone}.quaternion`) as (THREE.KeyframeTrack & { createInterpolant(result?: Float32Array): THREE.Interpolant }) | undefined;
    const rest = track ? undefined : findNode(bone)?.quaternion;
    return track ? new THREE.Quaternion().fromArray(track.createInterpolant(new Float32Array(4)).evaluate(t) as ArrayLike<number>) : rest?.clone() ?? new THREE.Quaternion();
  };
  const times: number[] = [], spine: number[] = [], back = turn(legs, 'pelvis', 0).invert(), n = Math.ceil(clip.duration * 30);
  for (let k = 0; k <= n; k++) {
    const t = Math.min(clip.duration, k / 30);
    times.push(t);
    spine.push(...back.clone().multiply(turn(clip, 'pelvis', t)).multiply(turn(clip, 'spine_01', t)).toArray());
  }
  const lower = legs.tracks.filter((k) => LEGS.test(k.name)).map((k) => {
    const still = k.clone(), size = k.getValueSize();
    still.times = k.times.slice(0, 1);
    still.values = k.values.slice(0, size);
    return still;
  });
  made = new THREE.AnimationClip(clip.name, clip.duration, [...clip.tracks.filter((k) => !LEGS.test(k.name) && k.name !== 'spine_01.quaternion'), ...lower, new THREE.QuaternionKeyframeTrack('spine_01.quaternion', times, spine)]);
  crouchShown.set(clip, made);
  return made;
}

function setClip(name: string) {
  // Stop everything, including actions a scenario crossfaded out: a faded-out action is left
  // disabled at weight 0, and play() alone would not bring it back (the clip would not move).
  current?.lods.forEach((l) => l.mixer.stopAllAction());
  action = [];
  if (!current) return;
  current.group.rotation.y = 0;
  const clip = current.clips.find((c) => c.name === name);
  clipInfo = current.clipInfos.find((c) => c.name === name);
  ui.markers.innerHTML = '';
  if (!clip) {
    ui.clipInfo.textContent = current.clips.length ? '' : 'No clips exported yet.';
    return;
  }
  const shown = overCrouch(clip);
  action = current.lods.map((l) => {
    const a = l.mixer.clipAction(shown);
    a.reset();
    a.setEffectiveTimeScale(1).setEffectiveWeight(1);
    a.setLoop(clipInfo?.loop === false ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
    a.clampWhenFinished = true;
    return a.play();
  });
  playing = true;
  ui.play.textContent = 'Pause';
  centreOnCharacter(false);
  ui.scrub.max = String(clip.duration);
  for (const mk of clipInfo?.markers ?? []) {
    const s = document.createElement('span');
    s.textContent = mk.name;
    s.style.left = `${(mk.time / clip.duration) * 100}%`;
    ui.markers.appendChild(s);
  }
  const speed = clipInfo?.referenceSpeed;
  ui.clipInfo.textContent = `${clip.duration.toFixed(3)} s · ${Math.round(clip.duration * 30)} frames @30` + (speed ? ` · ${speed} m/s reference` : '')
    + (clipInfo?.moveDirection && clipInfo.moveDirection !== 'forward' ? ` · moves ${clipInfo.moveDirection}` : '')
    + (clipInfo?.turnDeg ? ` · turns ${clipInfo.turnDeg}°` : '') + (clipInfo?.holdLastFrame ? ' · holds last frame' : '');
  ui.treadmill.disabled = !speed;
  if (!speed) ui.treadmill.checked = false;
}

/** Stow sockets by loadout slot (asset contract §3, standard loadout). */
const STOW: Record<string, string[]> = {
  heavy: ['socket_back_heavy'], medium: ['socket_back'], light: ['socket_holster_r'],
  grenade: ['socket_grenade_r', 'socket_grenade_c', 'socket_grenade_l'], tool: ['socket_tool'], pack: [], mount: ['socket_flashlight'],
};
/** Items with places of their own, by the manifest's `use`; the first one is taken in the hand. Packs, charges and the repair tool hang only on the class that carries them (`carries` in its manifest). */
const STOW_USE: Record<string, string[]> = { smoke: ['socket_smoke_r', 'socket_smoke_l'], light: ['socket_flashlight'] };

/** One weapon package in the scene: a hand copy on socket_hand_r and a copy on each stow socket. */
interface Carried { pkg: Package; hand: THREE.Object3D; stowed: { socket: string; root: THREE.Object3D }[]; mag?: Mag; carry: number; parts: Map<string, Part>; home?: { pos: THREE.Vector3; quat: THREE.Quaternion }; taken?: boolean }
/** A moving part of the weapon in hand and its place at rest. */
interface Part { node: THREE.Object3D; home: THREE.Object3D; pos: THREE.Vector3; quat: THREE.Quaternion }
interface Mag { node: THREE.Object3D; home: THREE.Object3D; local: THREE.Matrix4; out: boolean }
let carried: Carried[] = [];

/** Loadout test: every weapon package is loaded once per socket it can occupy; updateLoadout()
 * shows the right copies each frame, from the picked item or the playing clip's markers. */
let attachGen = 0;
async function attachWeapon() {
  const gen = ++attachGen; // a newer call (LOD, package or loadout change) supersedes this one
  carried.forEach((c) => [c.hand, ...c.stowed.map((x) => x.root)].forEach((r) => r.removeFromParent()));
  carried = [];
  if (!current || current.pkg.manifest.type !== 'character') return;
  const next: Carried[] = [];
  for (const w of packages.filter((p) => p.manifest.type === 'weapon')) {
    const url = w.url(w.manifest.files.model);
    if (!url) {
      fail(`${w.manifest.id}: model file not exported.`);
      continue;
    }
    const gltf = await loadGltf(url);
    if (gen !== attachGen || !current) return;
    const make = (socketName: string) => {
      const socket = findNode(socketName);
      if (!socket) {
        fail(`${current!.pkg.manifest.id}: ${socketName} missing; cannot attach ${w.manifest.id}.`);
        return null;
      }
      const root = gltf.scene.clone(true);
      measure(root);
      socket.add(root); // asset-contract §4: identity transform, origin == grip
      return root;
    };
    const pack = w.manifest.slot === 'pack';
    const hand = make(pack ? 'socket_hand_l' : 'socket_hand_r');
    if (!hand) continue;
    const by = current.pkg.manifest.pairings?.find((p) => p.with === w.manifest.id)?.handNode ?? (pack ? 'hand' : undefined);
    const grip = by ? hand.getObjectByName(by) : undefined;
    if (grip) { // held by a node of its own instead of the origin (asset contract §3, Tools)
      hand.updateMatrixWorld(true);
      const local = hand.matrixWorld.clone().invert().multiply(grip.matrixWorld).invert();
      local.decompose(hand.position, hand.quaternion, hand.scale);
    }
    const stowed = (current.pkg.manifest.carries?.[w.manifest.id] ?? (w.manifest.use ? STOW_USE[w.manifest.use] ?? [] : STOW[w.manifest.slot ?? 'medium'] ?? []))
      .flatMap((socket) => {
      const root: THREE.Object3D | null = make(socket);
      return root ? [{ socket, root }] : [];
    });
    const node = hand.getObjectByName('magazine');
    next.push({ pkg: w, hand, stowed, carry: -1, parts: new Map(), mag: node ? { node, home: node.parent!, local: node.matrix.clone(), out: false } : undefined });
  }
  // The flashlight has a copy on every gun that has a place for it.
  const light = next.find((c) => c.pkg.manifest.slot === 'mount');
  for (const c of next) if (light) c.hand.getObjectByName('flashlight')?.add(light.stowed[0]?.root.clone(true) ?? light.hand.clone(true));
  carried = next;
  updateLoadout();
}

const markerTime = (info: ClipInfo | undefined, name: string) => info?.markers?.find((m) => m.name === name)?.time;

/** The clip's hand carries in order: which hand takes the item, and when (contract §3). */
function carryMarkers(info: ClipInfo | undefined): { hand: 'r' | 'l'; time: number }[] {
  return (['r', 'l'] as const).flatMap((hand) => {
    const time = markerTime(info, `attach_hand_${hand}`);
    return time === undefined ? [] : [{ hand, time }];
  }).sort((x, y) => x.time - y.time);
}

/** Which item the clip has in hand at time t, by its markers (contract §3). undefined: no pairing. */
function pairedInHand(info: ClipInfo | undefined, t: number): { id: string | null; slot?: string; spawned: boolean; carry: number } | undefined {
  // A clip that fits several items (ready_charge) plays with the one this class carries.
  const fits = current?.pkg.manifest.pairings?.filter((x) => x.clips?.includes(info?.name ?? ''));
  const p = fits?.find((x) => current?.pkg.manifest.carries?.[x.with]) ?? fits?.[0];
  if (!p) return undefined;
  const attach = markerTime(info, 'attach_hand'), stow = markerTime(info, 'attach_stow');
  const grip = markerTime(info, 'attach_grip');
  const spawn = markerTime(info, 'grenade_spawn'), release = markerTime(info, 'grenade_release');
  const taken = carryMarkers(info).filter((m) => t >= m.time).length - 1;
  let held = true, carry = -1;   // carry: index of the running hand carry, before the grip (draw) or before the stow
  if (attach !== undefined) {
    held = t >= attach;
    if (!held) carry = taken;
  } else if (stow !== undefined) {
    held = t < stow;
    if (held) carry = taken;
  } else if (grip !== undefined) carry = t < grip ? taken : -1;       // in hand all through, for a while in the left
  else if (spawn !== undefined) held = t >= spawn && (release === undefined || t < release);
  const stuck = markerTime(info, 'charge_stick');
  if (stuck !== undefined) held = t < stuck;                        // from here the charge is part of the world
  return { id: held || carry >= 0 ? p.with : null, slot: p.slot, spawned: spawn !== undefined && t >= spawn, carry };
}

/** In the viewer, the playing clip and the "In hand" pick drive the loadout; in the playtest, its upper-body layer does. */
function updateLoadout() {
  if (!carried.length) return;
  const src = play ? play.loadout() : { info: clipInfo, t: action[0]?.time ?? 0, selected: ui.weapon.value || null };
  const t = src.t;
  const paired = pairedInHand(src.info, t);
  // One medium weapon is carried at a time; clips paired with the carbine play with whichever it is.
  const isMedium = (m: Package['manifest']) => (m.slot ?? 'medium') === 'medium';
  // Lying down the gun waits in the left hand while the right one throws: then the grenade is a second item in hand.
  // A pack goes in the left hand while the right one keeps the gun; the picked one, else the first.
  const also = current?.pkg.manifest.pairings?.filter((p) => (p.slot === 'grenade' || p.slot === 'pack') && p.with !== paired?.id && p.clips?.includes(src.info?.name ?? ''));
  const thrown = also?.find((p) => p.with === ui.weapon.value) ?? also?.[0];
  const spawnAt = markerTime(src.info, 'grenade_spawn') ?? markerTime(src.info, 'pack_take') ?? Infinity;
  const releaseAt = markerTime(src.info, 'grenade_release') ?? markerTime(src.info, 'pack_release') ?? Infinity;
  const asked = paired ? paired.id : src.selected;
  // Clips that move the weapon's own parts belong to the weapon they are paired with.
  const inHand = !src.info?.nodeTracks && carried.some((c) => c.pkg.manifest.id === asked && isMedium(c.pkg.manifest)) ? ui.medium.value : asked;
  for (const c of carried) {
    const second = !!thrown && paired?.slot !== 'grenade' && c.pkg.manifest.id === thrown.with;
    const held = c.pkg.manifest.id === inHand || (second && t >= spawnAt && t < releaseAt);
    c.hand.visible = held;
    if (c.pkg.manifest.slot === 'pack') slideInHand(c, second ? (t - spawnAt) / PACK_EASE : 1);
    fitStowed(c, src.info, t);                 // first: a hand carry starts from the stowed copy
    if (!updateTaken(c, held && !second && (paired?.carry ?? -1) >= 0 ? src.info : undefined, t)) updateCarry(c, held && !second ? paired?.carry ?? -1 : -1, src.info, t);
    for (const s of c.stowed) {
      // Of several of a kind, the one in the hand leaves its own place empty; the light sits on the gun when that has a place for it.
      const takenOut = c.pkg.manifest.slot === 'mount' ? held || carried.some((g) => g.pkg.manifest.id === inHand && !!g.hand.getObjectByName('flashlight')) : c.pkg.manifest.slot === 'grenade'
        ? s === c.stowed[0] && (held || (second && t >= spawnAt) || !!(paired?.spawned && paired.slot === 'grenade'))
        : (held || (second && t >= spawnAt)) && (s === c.stowed[0] || !current?.pkg.manifest.carries?.[c.pkg.manifest.id]);
      s.root.visible = ui.stow.checked && !takenOut && (!isMedium(c.pkg.manifest) || c.pkg.manifest.id === ui.medium.value);
    }
    if (c.mag) updateMagazine(c, held, src.info, t);
    updateParts(c, held ? src.info : undefined, t);
  }
}

/** Seconds a pack takes from its place on the body into the hand (contract §3). */
const PACK_EASE = 0.1;
function slideInHand(c: Carried, k: number) {
  c.home ??= { pos: c.hand.position.clone(), quat: c.hand.quaternion.clone() };
  c.hand.position.copy(c.home.pos);
  c.hand.quaternion.copy(c.home.quat);
  const from = c.stowed[0]?.root;
  if (k >= 1 || k < 0 || !from || !c.hand.parent) return;
  c.hand.parent.updateWorldMatrix(true, false);
  from.updateWorldMatrix(true, false);
  const pos = new THREE.Vector3(), quat = new THREE.Quaternion();
  c.hand.parent.matrixWorld.clone().invert().multiply(from.matrixWorld).decompose(pos, quat, new THREE.Vector3());
  const e = THREE.MathUtils.smoothstep(k, 0, 1);
  c.hand.position.lerpVectors(pos, c.home.pos, e);
  c.hand.quaternion.slerpQuaternions(quat, c.home.quat, e);
}

/** An item on its way between the leg and the hands (contract §3, Tools): in the left hand by the clip's `held`, growing from its size on the leg. */
function updateTaken(c: Carried, info: ClipInfo | undefined, t: number): boolean {
  const right = findNode('socket_hand_r'), left = findNode('socket_hand_l'), place = c.stowed[0]?.root;
  c.home ??= { pos: c.hand.position.clone(), quat: c.hand.quaternion.clone() };
  if (!info?.held || !right || !left || !place?.parent) {
    if (c.taken && right) {
      right.add(c.hand);
      c.hand.position.copy(c.home.pos);
      c.hand.quaternion.copy(c.home.quat);
      c.hand.scale.setScalar(1);
    }
    c.taken = false;
    return false;
  }
  const from = markerTime(info, 'attach_hand_l')!, put = markerTime(info, 'attach_stow'), to = put ?? markerTime(info, 'attach_hand')!;
  const small = place.parent.scale.x, u = THREE.MathUtils.smoothstep(t, from, to), size = small + (1 - small) * (put === undefined ? u : 1 - u);
  const pos = new THREE.Vector3().fromArray(info.held.position).multiplyScalar(size), quat = new THREE.Quaternion().fromArray(info.held.quaternion);
  const e = THREE.MathUtils.smoothstep(put === undefined ? t - from : put - t, 0, PACK_EASE);      // from and to its own place
  if (e < 1) {
    left.updateWorldMatrix(true, false);
    place.updateWorldMatrix(true, false);
    const p0 = new THREE.Vector3(), q0 = new THREE.Quaternion();
    left.matrixWorld.clone().invert().multiply(place.matrixWorld).decompose(p0, q0, new THREE.Vector3());
    pos.lerpVectors(p0, pos, e);
    quat.slerpQuaternions(q0, quat, e);
  }
  left.add(c.hand);
  c.hand.position.copy(pos);
  c.hand.quaternion.copy(quat);
  c.hand.scale.setScalar(size);
  c.taken = true;
  return true;
}

/** stowFit (contract §3): the character's own fit of a stowed gun, eased out over the part of a draw clip
 * before the first hand takes the gun, and in over 0.3 s after a stow, so the clips meet it at the bare socket. */
function fitStowed(c: Carried, info: ClipInfo | undefined, t: number) {
  const fits = current?.pkg.manifest.stowFit?.[c.pkg.manifest.id];
  if (!fits) return;
  const fit = fits.over?.[ui.medium.value] ?? fits;
  const mine = current?.pkg.manifest.pairings?.some((p) => p.clips?.includes(info?.name ?? '') && p.slot === (c.pkg.manifest.slot ?? 'medium'));
  const draw = markerTime(info, 'attach_hand'), stow = markerTime(info, 'attach_stow');
  let w = 1;
  if (mine && draw !== undefined) w = 1 - THREE.MathUtils.smoothstep(t, 0, Math.min(draw, ...carryMarkers(info).map((m) => m.time)));
  else if (mine && stow !== undefined) w = THREE.MathUtils.smoothstep(t, stow, stow + 0.3);
  for (const s of c.stowed) {
    s.root.position.fromArray(fit.position).multiplyScalar(w);
    s.root.quaternion.identity().slerp(new THREE.Quaternion().fromArray(fit.quaternion), w);
  }
}

/** attach_hand_r / attach_hand_l (contract §3): the item is parented to that hand's socket keeping
 * its world transform, so its offset is the one at the marker, from where it was then (the stowed
 * copy on a draw, the gripped copy on a stow, or the other hand). Leaving the last carry puts it
 * back on socket_hand_r with the identity grip alignment. Scrubbing re-creates the chain of
 * offsets marker by marker, as a play-through would. */
function updateCarry(c: Carried, want: number, info: ClipInfo | undefined, t: number) {
  if (want === c.carry) return;
  const lod = current?.lods.find((l) => l.level === activeLod);
  const hands = { r: findNode('socket_hand_r'), l: findNode('socket_hand_l') };
  if (!hands.r || !hands.l || !lod) return;
  const home = () => {
    hands.r!.add(c.hand);
    c.hand.position.set(0, 0, 0);
    c.hand.quaternion.identity();
    c.hand.scale.set(1, 1, 1);
  };
  const chain = carryMarkers(info);
  // The playtest is already at the marker, so it takes the item from where it is now.
  const first = play && want > 0 && want === c.carry + 1 ? want : 0;
  if (first === 0) home();
  for (let i = first; i <= want; i++) {
    if (!play) lod.mixer.setTime(chain[i].time);
    lod.root.updateMatrixWorld(true);
    const from = i === 0 && markerTime(info, 'attach_hand') !== undefined ? c.stowed[0]?.root ?? c.hand : c.hand;
    const local = hands[chain[i].hand]!.matrixWorld.clone().invert().multiply(from.matrixWorld);
    hands[chain[i].hand]!.add(c.hand);
    local.decompose(c.hand.position, c.hand.quaternion, c.hand.scale);
  }
  if (want >= 0 && !play) lod.mixer.setTime(t);
  c.carry = want;
}

/** Value of a [seconds, value] track: held outside its keys, eased between them. */
function trackAt(keys: [number, number][] | undefined, t: number): number {
  if (!keys?.length) return 0;
  const i = keys.findIndex((k) => k[0] > t);
  if (i === 0) return keys[0][1];
  if (i < 0) return keys[keys.length - 1][1];
  return THREE.MathUtils.lerp(keys[i - 1][1], keys[i][1], THREE.MathUtils.smoothstep(t, keys[i - 1][0], keys[i][0]));
}

/** nodeTracks and handItem (contract §6): the weapon's own parts follow the clip; without them they rest. */
function updateParts(c: Carried, info: ClipInfo | undefined, t: number) {
  const tracks = info?.nodeTracks ?? {};
  for (const name of Object.keys(tracks)) {
    const node = c.parts.has(name) ? undefined : c.hand.getObjectByName(name);
    if (node) c.parts.set(name, { node, home: node.parent!, pos: node.position.clone(), quat: node.quaternion.clone() });
  }
  for (const [name, p] of c.parts) {
    const tr = tracks[name] ?? {}, item = info?.handItem;
    const socket = item?.node === name && t >= item.from && t < item.to ? findNode(item.socket) : null;
    const parent = socket ?? p.home;
    if (p.node.parent !== parent) parent.add(p.node);
    if (socket) {
      p.node.position.fromArray(item!.position);
      p.node.quaternion.fromArray(item!.quaternion);
    } else {
      p.node.position.set(p.pos.x, p.pos.y + trackAt(tr.up, t), p.pos.z + trackAt(tr.along, t));
      p.node.quaternion.copy(p.quat).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), THREE.MathUtils.degToRad(trackAt(tr.turnDeg, t))));
    }
    p.node.visible = (tr.visible?.filter((k) => k[0] <= t).pop() ?? tr.visible?.[0] ?? [0, 1])[1] === 1;
  }
}

/** mag_out: the magazine node goes to socket_hand_l keeping its world transform; mag_in: it
 * returns to the weapon at its own local transform (contract §3). Scrubbing into the middle
 * re-creates the hand offset at mag_out, as a play-through would. */
function updateMagazine(c: Carried, held: boolean, info: ClipInfo | undefined, t: number) {
  const mag = c.mag!;
  const out = markerTime(info, 'mag_out'), back = markerTime(info, 'mag_in');
  const want = held && out !== undefined && back !== undefined && t >= out && t < back;
  if (want === mag.out) return;
  const handL = findNode('socket_hand_l');
  const lod = current?.lods.find((l) => l.level === activeLod);
  if (want && handL && lod) {
    if (!play) lod.mixer.setTime(out!);
    lod.root.updateMatrixWorld(true);
    mag.home.add(mag.node);
    mag.node.matrix.copy(mag.local).decompose(mag.node.position, mag.node.quaternion, mag.node.scale);
    mag.node.updateMatrixWorld(true);
    handL.attach(mag.node);
    if (!play) lod.mixer.setTime(t);
  } else {
    mag.home.add(mag.node);
    mag.local.decompose(mag.node.position, mag.node.quaternion, mag.node.scale);
  }
  mag.out = want;
}

async function selectPackage(id: string) {
  exitPlaytest();
  leaveScenario();
  if (current) scene.remove(current.group);
  current = null;
  const pkg = packages.find((p) => p.manifest.id === id);
  if (!pkg) return;
  current = await loadPackage(pkg);
  scene.add(current.group);
  const m = pkg.manifest;
  const ap = animationPackageOf(m);
  ui.pkgInfo.textContent = `${m.type} · v${m.version} · ${current.lods.length} LOD(s) · ${current.clips.length} clip(s)${ap ? ` from ${ap.manifest.id} ${ap.manifest.version}` : ''}`;
  ui.lod.innerHTML = '';
  current.lods.forEach((l) => option(ui.lod, String(l.level), `LOD${l.level} · ${l.tris.toLocaleString()} tris`));
  ui.clip.innerHTML = '';
  ui.hit.innerHTML = '';
  current.clips.forEach((c) => option(current!.additive.has(c.name) ? ui.hit : ui.clip, c.name, c.name));
  if ([...ui.clip.options].some((o) => o.value === 'idle')) ui.clip.value = 'idle';   // start relaxed, not mid-aim
  ui.hit.disabled = ui.fire.disabled = !current.additive.size;
  current.lods[0]?.mixer.addEventListener('finished', onFinished);
  ui.weapon.disabled = m.type !== 'character';
  setLod(current.lods[0]?.level ?? 0);
  applyRemovable();
  setClip(ui.clip.value);
  centreOnCharacter(true);
}

ui.pkg.onchange = () => selectPackage(ui.pkg.value);
ui.lod.onchange = () => setLod(Number(ui.lod.value));
ui.clip.onchange = () => {
  leaveScenario();
  setClip(ui.clip.value);
};
/** Play an additive reaction once on top of the playing clip, on every LOD. */
function fireHit(name = ui.hit.value) {
  const add = current?.additive.get(name);
  if (!current || !add) return;
  for (const l of current.lods) {
    const a = l.mixer.clipAction(add);
    a.setLoop(THREE.LoopOnce, 1);
    a.clampWhenFinished = false;
    a.reset().play();
  }
}
ui.fire.onclick = () => fireHit();
setInterval(() => ui.autoHit.checked && playing && !play && fireHit(), 2000);

/** A finished turn rotates the character by turnDeg and starts again from there (as the game would). */
function onFinished(e: { action: THREE.AnimationAction }) {
  if (!current || runner || e.action !== action[0]) return;
  if (clipInfo?.turnDeg && ui.applyTurn.checked) {
    current.group.rotation.y += THREE.MathUtils.degToRad(clipInfo.turnDeg);
    action.forEach((a) => a.reset().play());
  }
}

ui.play.onclick = () => {
  if (action[0] && action[0].paused) {           // a finished one-shot clip: play it again
    action.forEach((a) => a.reset().play());
    playing = true;
    ui.play.textContent = 'Pause';
    return;
  }
  playing = !playing;
  ui.play.textContent = playing ? 'Pause' : 'Play';
};
ui.scrub.oninput = () => {
  playing = false;
  ui.play.textContent = 'Play';
  action.forEach((a) => (a.paused = false));       // a one-shot clip that has ended stands still otherwise
  current?.lods.forEach((l) => l.mixer.setTime(Number(ui.scrub.value)));
};
[ui.skeleton, ui.sockets, ui.wire, ui.ruler, ui.ragdoll].forEach((el) => (el.onchange = rebuildHelpers));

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
ui.weapon.onchange = () => {
  if ([...ui.medium.options].some((o) => o.value === ui.weapon.value)) ui.medium.value = ui.weapon.value;
  updateLoadout();
};
ui.medium.onchange = () => {
  if ([...ui.medium.options].some((o) => o.value === ui.weapon.value)) ui.weapon.value = ui.medium.value;
  updateLoadout();
};
ui.stow.onchange = updateLoadout;
document.querySelectorAll<HTMLButtonElement>('[data-view]').forEach((b) => (b.onclick = () => {
  centreOnCharacter(false);
  const d = camera.position.distanceTo(controls.target);
  const yaw = { front: 0, side: -Math.PI / 2, back: Math.PI }[b.dataset.view as 'front' | 'side' | 'back'] + (current?.group.rotation.y ?? 0);
  camera.position.set(controls.target.x + Math.sin(yaw) * d, controls.target.y, controls.target.z + Math.cos(yaw) * d);
}));

// ---------------------------------------------------------------- camera: follow or free roam
/** The point the camera looks at: the pelvis of the visible LOD (follows vaults, falls and the
 * downed pose), or the group origin plus hip height for packages without one. */
function focusPoint(out = new THREE.Vector3()) {
  if (!current) return out.set(0, 0.95, 0);
  const pelvis = current.lods.find((l) => l.level === activeLod)?.root.getObjectByName('pelvis');
  if (pelvis) return pelvis.getWorldPosition(out);
  current.group.getWorldPosition(out);
  out.y += Math.min(0.95, current.height * 0.55 || 0.95);
  return out;
}
const followPt = new THREE.Vector3(0, 0.95, 0);
/** Snap the view onto the character. full: also reset to a front view at the default distance
 * ('chase': a raised view from behind, which sees over the fixtures ahead and passed); otherwise
 * keep the current angle and distance. */
function centreOnCharacter(full: boolean | 'chase') {
  current?.group.updateMatrixWorld(true);
  focusPoint(followPt);
  const offset = camera.position.clone().sub(controls.target);
  if (full === 'chase') {
    const yaw = current?.group.rotation.y ?? 0;
    offset.set(Math.sin(yaw) * -3.4 + Math.cos(yaw) * 1.6, 1.5, Math.cos(yaw) * -3.4 - Math.sin(yaw) * 1.6);
  } else if (full) {
    const yaw = current?.group.rotation.y ?? 0;
    const d = current?.pkg.manifest.type === 'character' ? 4.2 : current?.pkg.manifest.type === 'vehicle' ? 9 : current?.pkg.manifest.type === 'emplacement' ? 8 : 1.6;
    offset.set(Math.sin(yaw) * d, 0.35, Math.cos(yaw) * d);
  }
  controls.target.copy(followPt);
  camera.position.copy(followPt).add(offset);
}
ui.centre.onclick = () => centreOnCharacter(true);
const applyFollow = () => { controls.enablePan = !ui.follow.checked; if (ui.follow.checked) centreOnCharacter(false); };
ui.follow.onchange = applyFollow;
applyFollow();

for (const p of packages) {
  if (p.manifest.type === 'animations' || ['equipment', 'ship'].includes(p.manifest.type as string)) continue;     // shown through the characters that use them; the parachute and the ship on their own pages, parachute.html and ship.html
  option(ui.pkg, p.manifest.id, `${p.manifest.id} (${p.manifest.version})`);
  if (p.manifest.type === 'weapon') option(ui.weapon, p.manifest.id, p.manifest.id);
  if (p.manifest.type === 'weapon' && (p.manifest.slot ?? 'medium') === 'medium') option(ui.medium, p.manifest.id, p.manifest.id);
}
ui.medium.value = 'weapon.rifle_generic';   // the one the characters are paired with
if (!packages.length) fail('No packages found under art/*/*/export/manifest.json. Run an export script first.');
else selectPackage(packages.find((p) => p.manifest.type === 'character')?.manifest.id ?? packages[0].manifest.id).then(() => {
  ui.pkg.value = current?.pkg.manifest.id ?? '';
}).catch((e) => fail(String(e)));

// ---------------------------------------------------------------- traversal testbed
const fixtures = buildFixtures();
let runner: Runner | null = null;
SCENARIOS.forEach((sc) => option(ui.scenario, sc.id, sc.name));
/** CSS2DRenderer only updates labels that are in the scene: hide the label elements by hand when
 * the fixtures leave it, or they stay on screen where they were last drawn. */
const applyLabels = () => fixtures.traverse((o) => {
  if (!(o instanceof CSS2DObject)) return;
  o.visible = ui.fixLabels.checked;
  if (!fixtures.parent || !o.visible) o.element.style.display = 'none';
});
const showFixtures = () => {
  const want = ui.testbed.checked || inScenario || !!play;
  if (want && !fixtures.parent) scene.add(fixtures);
  if (!want && fixtures.parent) scene.remove(fixtures);
  applyLabels();
};
ui.testbed.onchange = showFixtures;
ui.fixLabels.onchange = applyLabels;
applyLabels();

/** The viewer as the runner sees it: crossfades on every LOD, hits, foot positions. */
const stage = (): Stage => ({
  group: current!.group,
  version: `${current!.pkg.manifest.id}@${current!.pkg.manifest.version}`,
  info: (name) => current!.clipInfos.find((c) => c.name === name),
  hit: (name) => fireHit(name),
  feet: () => {
    const root = current!.lods.find((l) => l.level === activeLod)?.root;
    return ['ball_l', 'ball_r'].map((n) => root?.getObjectByName(n)?.getWorldPosition(new THREE.Vector3())).filter((v): v is THREE.Vector3 => !!v);
  },
  ragdollPose: (name, seed) => {
    // No physics in the workbench: the clip's first pose with the limbs thrown loose stands in for a
    // settled ragdoll, so the blend into the clip (blendIn) can be judged.
    const src = current!.clips.find((c) => c.name === name);
    if (!src) return '';
    const clip = ragdollStandIn(src, seed);
    current!.clips = current!.clips.filter((c) => c.name !== clip.name).concat(clip);
    return clip.name;
  },
  settle: () => {
    current!.lods.forEach((l) => l.mixer.update(0));
    current!.group.updateMatrixWorld(true);
  },
  duration: (name) => current!.clips.find((c) => c.name === name)?.duration ?? 0,
  play: (name, fade, once, at = 0) => {
    const clip = current!.clips.find((c) => c.name === name);
    if (!clip) return 0;
    const next = current!.lods.map((l, i) => {
      const a = l.mixer.clipAction(clip);
      const prev = action[i];
      a.enabled = true;
      a.setEffectiveTimeScale(1).setEffectiveWeight(1);
      a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
      a.clampWhenFinished = true;
      a.reset().play();
      a.time = at;
      if (prev && prev !== a) {
        if (fade > 0) prev.crossFadeTo(a, fade, false);
        else prev.stop();
      }
      return a;
    });
    action = next;
    clipInfo = current!.clipInfos.find((c) => c.name === name);
    if ([...ui.clip.options].some((o) => o.value === name)) ui.clip.value = name;
    ui.scrub.max = String(clip.duration);
    return clip.duration;
  },
});

/** The report as a few readable lines; the full JSON stays one click away (and in the console). */
function showReport(r: ReturnType<Runner['report']>, stopped: boolean) {
  const fc = r.footClearance_cm;
  ui.scnReport.innerHTML = '';
  const lines = [
    `${stopped ? 'Stopped' : 'Finished'}: ${r.scenario} · ${r.package}`,
    `${r.distance_m} m in ${r.duration_s} s`,
    fc.frames ? `Foot clearance ${fc.min} to ${fc.max} cm over ${fc.frames} frames` : '',
    `Clips: ${r.clips.join(', ')}`,
    ...r.notes.map((n) => `• ${n}`),
  ].filter(Boolean);
  for (const t of lines) {
    const d = document.createElement('div');
    d.textContent = t;
    ui.scnReport.appendChild(d);
  }
  ui.scnRaw.textContent = JSON.stringify(r, null, 1);
  ui.scnRawBox.hidden = false;
  ui.scnRawBox.open = false;
}
function clearReport(text = '') {
  ui.scnReport.textContent = text;
  ui.scnRaw.textContent = '';
  ui.scnRawBox.hidden = true;
}

function stopScenario(report = true, stopped = false) {
  if (!runner) return;
  if (report) {
    const r = runner.report();
    showReport(r, stopped);
    console.info('testbed report', JSON.stringify(r));
  }
  runner = null;
}
/** Back to the viewer: character at the origin, fixtures as the checkbox says. */
function leaveScenario() {
  if (!inScenario) return;
  stopScenario(false);
  inScenario = false;
  if (current) { current.group.position.set(0, 0, 0); current.group.rotation.y = 0; }
  showFixtures();
}
ui.run.onclick = () => {
  if (!current || current.pkg.manifest.type !== 'character') return;
  stopScenario(false);
  const sc = SCENARIOS.find((x) => x.id === ui.scenario.value);
  if (!sc) return;
  ui.treadmill.checked = false;
  playing = true;
  ui.play.textContent = 'Pause';
  current.lods.forEach((l) => l.mixer.stopAllAction());   // a clean start, whatever played before
  action = [];
  inScenario = true;
  runner = new Runner(sc, stage());
  showFixtures();
  centreOnCharacter('chase');
  clearReport(`Running ${sc.name} …`);
};
ui.scenario.onchange = () => clearReport();
// Dev hook for headless checks: ?scenario=<id> runs that scenario once the character has loaded.
const autoScenario = new URLSearchParams(location.search).get('scenario');
if (autoScenario) {
  const wait = setInterval(() => {
    if (!current || current.pkg.manifest.type !== 'character') return;
    clearInterval(wait);
    ui.scenario.value = autoScenario;
    ui.run.click();
  }, 200);
}
ui.stopScn.onclick = () => {
  if (!inScenario) return;
  stopScenario(true, true);
  leaveScenario();
  setClip(ui.clip.value);
};

// ---------------------------------------------------------------- loop
const clock = new THREE.Clock();
let frameMs = 16;
let treadmillT = 0;
renderer.setAnimationLoop(() => {
  const t0 = performance.now();
  const dt = clock.getDelta();
  const rate = Number(ui.rate.value) || 1;
  if (play) {
    play.update(dt);
    updateLoadout();
    renderer.render(scene, camera);
    labels.render(scene, camera);
    return;
  }
  if (playing && runner) {
    runner.update(dt * rate);
    if (runner.done) stopScenario();
  }
  if (playing) current?.lods.forEach((l) => l.mixer.update(dt * rate));
  const a = action[0];
  if (a && playing) ui.scrub.value = String(a.time);
  passBy(a?.time ?? 0);
  updateLoadout();
  if (ui.treadmill.checked && clipInfo?.referenceSpeed && playing) {
    treadmillT += dt * rate;
    // The character faces +Z (its left is +X); the ground moves opposite moveDirection.
    const d = ({ forward: [0, 1], backward: [0, -1], left: [1, 0], right: [-1, 0] } as Record<string, number[]>)[clipInfo.moveDirection ?? 'forward'];
    const s = (clipInfo.referenceSpeed * treadmillT) % 1;
    grid.position.set(-d[0] * s, grid.position.y, -d[1] * s);
    ripples.position.set(-d[0] * s, 0.002, -d[1] * s);
  } else if (!ui.treadmill.checked) grid.position.set(0, grid.position.y, 0);
  if (ui.follow.checked && current) {
    // Smoothly keep the pelvis centred; the camera keeps its angle and distance (orbit and zoom work).
    const goal = focusPoint(new THREE.Vector3());
    followPt.lerp(goal, 1 - Math.exp(-dt * 10));
    const delta = followPt.clone().sub(controls.target);
    controls.target.add(delta);
    camera.position.add(delta);
  }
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

// ---------------------------------------------------------------- playtest (drop in)
/** Take control of the loaded character in the testbed course (workbench/src/playtest.ts). */
async function enterPlaytest() {
  if (!current || current.pkg.manifest.type !== 'character' || play) return;
  const cur = current;
  stopScenario(false);
  leaveScenario();
  // The items the character is paired with, for thrown grenades; the LOD0 source for target dummies.
  const items = new Map<string, THREE.Object3D>();
  for (const p of cur.pkg.manifest.pairings ?? []) {
    const w = packages.find((x) => x.manifest.id === (p.slot === 'medium' ? ui.medium.value : p.with));
    const url = w?.url(w.manifest.files.model);
    if (url && p.slot) items.set(p.slot, (await loadGltf(url)).scene);
  }
  const lod0Url = cur.pkg.url(cur.pkg.manifest.files.lods?.[0]?.file);
  const lod0 = lod0Url ? (await loadGltf(lod0Url)).scene : undefined;
  if (current !== cur) return;
  ui.weapon.value = '';
  playing = true;
  controls.enabled = false;
  document.body.classList.add('playing');
  resize();
  play = new Playtest({
    scene, camera, renderer, viewport: ui.viewport, sun, manifest: cur.pkg.manifest, group: cur.group,
    roots: cur.lods.map((l) => l.root), mixers: cur.lods.map((l) => l.mixer),
    activeRoot: () => cur.lods.find((l) => l.level === activeLod)?.root,
    clips: cur.clips, clipInfos: cur.clipInfos, additive: cur.additive, height: cur.height, fixtures,
    ragdoll: cur.pkg.manifest.files.ragdoll ? cur.pkg.json<Ragdoll>(cur.pkg.manifest.files.ragdoll) : undefined,
    spawnClone: () => {
      const root = lod0 ? SkeletonUtils.clone(lod0) : new THREE.Group();
      root.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; }
      });
      for (const n of cur.pkg.manifest.defaultHidden ?? []) { const node = root.getObjectByName(n); if (node) node.visible = false; }
      return root;
    },
    tubeRounds: packages.find((x) => x.manifest.id === ui.medium.value)?.manifest.referenceDimensions?.tubeRounds,
    itemScene: (slot) => { const s = items.get(slot); return s ? s.clone(true) : undefined; },
    exit: exitPlaytest,
  });
  showFixtures();
}
function exitPlaytest() {
  if (!play) return;
  play.dispose();
  play = null;
  document.body.classList.remove('playing');
  resize();
  controls.enabled = true;
  if (current) { current.group.position.set(0, 0, 0); current.group.rotation.y = 0; }
  applyRemovable();
  showFixtures();
  setClip(ui.clip.value);
  centreOnCharacter(true);
}
ui.dropIn.onclick = () => { enterPlaytest().catch((e) => fail(String(e))); };
// ?play drops straight into the playtest once the character has loaded.
if (new URLSearchParams(location.search).has('play')) {
  const wait = setInterval(() => {
    if (!current || current.pkg.manifest.type !== 'character' || !carried.length) return;
    clearInterval(wait);
    ui.dropIn.click();
  }, 200);
}

// Dev hook for headless checks: ?debug exposes the scene, the loaded package and the playtest as window.wb.
if (new URLSearchParams(location.search).has('debug')) Object.assign(window, { wb: { scene, camera, controls, get current() { return current; }, get play() { return play; } } });
