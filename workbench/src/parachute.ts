/**
 * The parachute on a character, from the packages the game gets. Reference for integrators (docs/asset-contract.md, section 13).
 *
 *   /parachute.html?who=rugged_operator&side=olive&view=whole|back|front|under|player|crowd|…&clip=fall&t=0.4&gun=rifle_generic&level=auto&out=1&half=1&dist=40&still=1
 *
 * `crowd` hangs 32 people 25 to 220 m away, each with the level its size in the picture asks for.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { animationPackageOf, packages } from './packages';

interface Place { position: number[]; quaternion: number[] }
interface Level { level: number; node?: string; screenHeightMin?: number }
interface Chute {
  files: { canopy: string; textures: { normal: string; orm: string }; colours: Record<string, string> };
  canopy: { shapes: string[]; lods: Level[] }; harness: { lods: Level[]; hidesSockets: string[] };
  wearers: Record<string, { file: string; canopy: Place & { bone: string }; chest: { bone: string; places: Record<string, Place> } }>;
}
const pkg = packages.find((p) => p.manifest.id === 'equipment.parachute_generic')!, m = pkg.manifest as unknown as Chute;
const files = import.meta.glob('../../art/equipment/parachute_generic/export/textures/*.ktx2', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;
const texUrl = (f: string) => files[`../../art/equipment/parachute_generic/export/${f}`];
const q = new URLSearchParams(location.search), $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T, still = q.has('still');

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled = true;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x9fb6cc); scene.fog = new THREE.Fog(0x9fb6cc, 150, 900);
scene.add(new THREE.HemisphereLight(0xdfe8f2, 0x8a8068, 2.4));
const sun = new THREE.DirectionalLight(0xfff3e0, 3.6); sun.position.set(6, 12, 9); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
Object.assign(sun.shadow.camera, { left: -5, right: 5, top: 9, bottom: -5, near: 1, far: 40 }); scene.add(sun);
const camera = new THREE.PerspectiveCamera(50, 1, 0.05, 1500), controls = new OrbitControls(camera, renderer.domElement);
const loader = new GLTFLoader().setKTX2Loader(new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer)).setMeshoptDecoder(MeshoptDecoder), ktx = loader.ktx2Loader!;
const cache = new Map<string, Promise<Awaited<ReturnType<typeof loader.loadAsync>>>>(), load = (u: string) => cache.get(u) ?? (cache.set(u, loader.loadAsync(u)), cache.get(u)!);

// ---- one material for each side; both share the normal and the roughness/metal picture
const tex = async (f: string, colour = false) => { const t = await ktx.loadAsync(texUrl(f)); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; };
const [normalMap, orm] = await Promise.all([tex(m.files.textures.normal), tex(m.files.textures.orm)]);
const materials: Record<string, THREE.MeshStandardMaterial> = {};
for (const [side, f] of Object.entries(m.files.colours)) materials[side] = new THREE.MeshStandardMaterial({ map: await tex(f, true), normalMap, roughnessMap: orm, metalnessMap: orm, metalness: 1, roughness: 1, vertexColors: true, side: THREE.DoubleSide });

const at = (o: THREE.Object3D, p: Place) => { o.position.fromArray(p.position); o.quaternion.fromArray(p.quaternion); return o; };
const byLevel = (o: THREE.Object3D, prefix: string) => [0, 1, 2].map((i) => o.getObjectByName(`${prefix}_lod${i}`) as THREE.Mesh);
const idOf = (kind: string, name: string) => packages.find((p) => p.manifest.id === `${kind}.${name}`)!;

/** A character with its parachute. */
async function jumper(who: string, side: string, gun: string) {
  const c = idOf('character', who), w = m.wearers[`character.${who}`], group = new THREE.Group();
  const bodies = await Promise.all(c.manifest.files.lods!.map(async (l) => { const r = SkeletonUtils.clone((await load(c.url(l.file)!)).scene); for (const n of c.manifest.defaultHidden ?? []) { const o = r.getObjectByName(n); if (o) o.visible = false; } group.add(r); return r; }));
  const own = SkeletonUtils.clone((await load(pkg.url(w.file)!)).scene), wing = (await load(pkg.url(m.files.canopy)!)).scene.clone(true);
  // The harness has its own copy of the bones it needs. Bind its meshes to the character's bones of the same name and drop the copy.
  const hang = bodies.map((body) => {
    const on = (name: string) => byLevel(own, name).map((src) => {
      const s = src as THREE.SkinnedMesh, k = new THREE.SkinnedMesh(s.geometry, materials[side]);
      k.bind(new THREE.Skeleton(s.skeleton.bones.map((b) => body.getObjectByName(b.name) as THREE.Bone), s.skeleton.boneInverses), new THREE.Matrix4());
      k.castShadow = k.receiveShadow = true; k.frustumCulled = false; body.add(k); return k;
    });
    return { worn: on('harness'), empty: on('harness_empty') };
  });
  const canopies = byLevel(wing, 'canopy'); canopies.forEach((x) => { x.material = materials[side]; x.morphTargetInfluences = x.morphTargetInfluences!.slice(); x.castShadow = x.receiveShadow = true; x.frustumCulled = false; });
  const chest = new THREE.Group();
  if (gun) { const g = idOf('weapon', gun); chest.add((await load(g.url(g.manifest.files.model)!)).scene.clone(true)); chest.traverse((o) => { o.castShadow = true; }); }
  const mixers = bodies.map((b) => new THREE.AnimationMixer(b)), clips = (await load(animationPackageOf(c.manifest)!.url(animationPackageOf(c.manifest)!.manifest.files.animations)!)).animations;
  const show = (body: number, pack: number, canopy: number, out: boolean) => {
    bodies.forEach((b, i) => { b.visible = i === body; hang[i].worn.forEach((x, l) => { x.visible = !out && l === pack; }); hang[i].empty.forEach((x, l) => { x.visible = out && l === pack; }); });
    canopies.forEach((x, l) => { x.visible = out && l === canopy; });
    bodies[body].getObjectByName(w.canopy.bone)!.add(at(wing, w.canopy));
    if (gun) bodies[body].getObjectByName(w.chest.bone)!.add(at(chest, w.chest.places[`weapon.${gun}`]));
  };
  /** The canopy keeps upright while the man moves under it: only its foot follows the bone. */
  const upright = () => { const b = wing.parent!; b.updateWorldMatrix(true, false); const r = new THREE.Quaternion(), g = new THREE.Quaternion(); b.getWorldQuaternion(r); group.getWorldQuaternion(g); wing.quaternion.copy(r.invert().multiply(g)); };
  return { group, canopies, clips, show, upright,
    play: (name: string, t: number | null) => mixers.forEach((x) => { x.stopAllAction(); const k = clips.find((v) => v.name === name); if (k) { x.clipAction(k).play(); x.setTime(t ?? 0); } }),
    step: (dt: number) => mixers.forEach((x) => x.update(dt)),
    shape: (v: Record<string, number>) => canopies.forEach((x) => { for (const [n, i] of Object.entries(x.morphTargetDictionary!)) x.morphTargetInfluences![i] = v[n] ?? 0; }) };
}
type Jumper = Awaited<ReturnType<typeof jumper>>;

// ---- controls
const names = Object.keys(m.wearers).map((n) => n.split('.')[1]), guns = Object.keys(Object.values(m.wearers)[0].chest.places).map((n) => n.split('.')[1]);
const VIEWS: Record<string, [number[], number[], number]> = {              // where the camera stands, what it looks at (metres, +Z forward), opening angle
  whole: [[8, 3.2, 11], [0, 4.2, 0], 45], above: [[7, 10, -10], [0, 4.6, 0], 45], back: [[-1.3, 1.6, -2.2], [0, 1.25, 0], 38], front: [[1.0, 1.5, 2.3], [0, 1.25, 0], 38], side: [[2.6, 1.3, 0], [0, 1.25, 0], 36],
  under: [[0, 1.68, 0.12], [0, 7, 0.8], 90], player: [[0, 2.3, -4.6], [0, 3.6, 1.2], 75], far: [[20, 3, 60], [0, 4, 0], 45], crowd: [[0, 2, 0], [0, 26, -100], 60] };
const fill = (id: string, list: string[], value: string) => { const s = $<HTMLSelectElement>(id); for (const n of list) s.append(new Option(n || 'none', n)); s.value = q.get(id) ?? value; s.onchange = () => { q.set(id, s.value); if (id === 'side' || id === 'who' || id === 'gun' || id === 'view') { history.replaceState(null, '', `?${q}`); void rebuild(); } }; };
fill('who', names, names[0]); fill('side', Object.keys(m.files.colours), 'olive'); fill('view', Object.keys(VIEWS), 'whole'); fill('gun', ['', ...guns], guns[0]);
$<HTMLSelectElement>('level').value = q.get('level') ?? 'auto'; if (q.has('out')) $<HTMLInputElement>('out').checked = q.get('out') !== '0';
const value: Record<string, number> = {};
for (const s of m.canopy.shapes.filter((x) => x !== 'open')) { const l = document.createElement('label'), r = document.createElement('input'); r.type = 'range'; r.min = '0'; r.max = '1'; r.step = '0.01'; r.value = q.get(s) ?? '0'; value[s] = +r.value; r.oninput = () => { value[s] = +r.value; }; l.append(`${s} `, r); $('shapes').append(l); }

let people: Jumper[] = [], ready = false, run = 0;
async function rebuild() {
  const mine = ++run; ready = false;
  const view = $<HTMLSelectElement>('view').value, crowd = view === 'crowd', side = $<HTMLSelectElement>('side').value, who = $<HTMLSelectElement>('who').value, made: Jumper[] = [];
  for (let i = 0; i < (crowd ? 32 : 1); i++) {
    const j = await jumper(crowd ? names[i % names.length] : who, crowd ? Object.keys(materials)[i % 2] : side, crowd ? guns[i % guns.length] : $<HTMLSelectElement>('gun').value);
    if (crowd) { const d = 25 + 195 * (i / 31) ** 1.3, a = (((i * 7) % 32) / 31 - 0.5) * 1.3; j.group.position.set(Math.sin(a) * d, 4 + ((i * 11) % 32) * 0.022 * d, -Math.cos(a) * d); j.group.rotation.y = i * 2.4; }
    made.push(j);
  }
  if (mine !== run) return;
  people.forEach((p) => p.group.removeFromParent()); people = made; people.forEach((p) => scene.add(p.group));
  const [from, to, fov] = VIEWS[view]; camera.position.fromArray(from); controls.target.fromArray(to); camera.fov = fov; camera.updateProjectionMatrix();
  if (q.has('dist')) camera.position.sub(controls.target).setLength(+q.get('dist')!).add(controls.target);
  controls.update();
  const s = $<HTMLSelectElement>('clip'); if (!s.options.length) { fill('clip', ['', ...people[0].clips.map((c) => c.name)], people[0].clips.some((c) => c.name === 'fall') ? 'fall' : ''); s.addEventListener('change', () => people.forEach((p) => p.play(s.value, null))); }
  people.forEach((p) => p.play(s.value, q.has('t') ? +q.get('t')! : null)); ready = true;
}
if (still) $('bar').style.display = 'none';
const pick = (lods: Level[], share: number) => { const i = lods.findIndex((l) => l.screenHeightMin === undefined || share >= l.screenHeightMin); return i < 0 ? lods.length - 1 : i; };
const size = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }; addEventListener('resize', size); size();
let last = performance.now(), frames = 0, shown = 0, fps = 0;
renderer.setAnimationLoop((now) => {
  const dt = Math.min(0.1, (now - last) / 1000); last = now; controls.update();
  if (!ready) return;
  const level = $<HTMLSelectElement>('level').value, out = $<HTMLInputElement>('out').checked, used: Record<string, number> = {};
  for (const p of people) {
    const d = camera.position.distanceTo(p.group.position), share = (h: number) => h / (2 * Math.max(d, 0.1) * Math.tan(camera.fov * Math.PI / 360));
    const pack = level === 'auto' ? pick(m.harness.lods, share(1.85)) : +level, canopy = level === 'auto' ? pick(m.canopy.lods, share(8)) : +level;
    p.show(Math.min(1, pack), pack, canopy, out); if (!q.has('t')) p.step(dt); p.shape(value); p.upright(); p.group.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) o.layers.set($<HTMLSelectElement>('view').value === 'under' ? 1 : 0); }); used[`pack ${pack}, canopy ${canopy}`] = (used[`pack ${pack}, canopy ${canopy}`] ?? 0) + 1;
  }
  renderer.render(scene, camera); frames++; if (now - shown > 500) { fps = frames * 1000 / (now - shown); shown = now; frames = 0; }
  $('info').textContent = `${renderer.info.render.triangles.toLocaleString('en')} triangles with shadows · ${renderer.info.render.calls} draw calls · ${fps.toFixed(0)} fps\n${Object.entries(used).map(([k, n]) => `${n} × ${k}`).join(' · ')}`;
  document.body.dataset.ready = '1';
});
void rebuild();
