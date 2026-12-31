/**
 * The hangar ship: look at it from outside, or walk through it (docs/asset-contract.md, section 17).
 *
 *   /ship.html?view=front|stern|deck|dock|tower|far&walk=spawn_boats_2|post_1|…&look=degrees&level=auto|0|1|2&inside=0&fill=0&gun=1&turn=60&tilt=20&lift=50&still=1
 *
 * Walking: W A S D or the button, drag to look. The walking surface is the package's `files.walk`; the lift is added to it here, as the game must.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { animationPackageOf, clipUrls, packages } from './packages';

interface Place { position: number[]; quaternion: number[] }
interface Gun { turn: string; tilt: string; barrels: string[]; restYawDeg: number; tiltDeg: number[]; recoilMetres: number; blockedYawDeg: number[][] }
interface Ship { files: { lods: { level: number; file: string; triangles: number; fromMetres: number }[]; walk: string; textures: Record<string, string> }; inside: string[]; guns: Gun[]; lift: { node: string; travel: number }; places: Record<string, Place>; version: string }
const q = new URLSearchParams(location.search), $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T, still = q.has('still'), find = (id: string) => packages.find((p) => p.manifest.id === id)!;
const pack = find('ship.hangar_ship_generic'), M = pack.manifest as unknown as Ship;

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.ACESFilmicToneMapping; document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xa9bccd); scene.fog = new THREE.Fog(0xa9bccd, 500, 2600); scene.add(new THREE.HemisphereLight(0xe6eef6, 0x77756c, 3.2));
const sun = new THREE.DirectionalLight(0xfff3e0, 3); sun.position.set(80, 140, 110); scene.add(sun);
const water = new THREE.Mesh(new THREE.CircleGeometry(3000, 48).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x27485a, roughness: 0.5 })); scene.add(water);
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 5000), controls = new OrbitControls(camera, renderer.domElement); controls.maxPolarAngle = Math.PI / 2 - 0.01;
const loader = new GLTFLoader().setKTX2Loader(new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer)).setMeshoptDecoder(MeshoptDecoder), get = async (u?: string) => (await loader.loadAsync(u!)).scene;

const [lod0, lod1, lod2, walkable] = await Promise.all([...M.files.lods.map((l) => get(pack.url(l.file))), get(pack.url(M.files.walk))]);
const lods = [lod0, lod1, lod2]; scene.add(...lods);
// the two materials; every level shares them (reference for the game)
const files = import.meta.glob('../../art/ships/*/export/textures/*.ktx2', { eager: true, query: '?url', import: 'default' }) as Record<string, string>, ktx = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer), map = async (n: string, colour = false) => { const t = await ktx.loadAsync(Object.entries(files).find(([k]) => k.endsWith(M.files.textures[n]))![1]); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; return t; };
const [plates, bumps, orm, sheet] = await Promise.all([map('plates_colour', true), map('plates_normal'), map('plates_orm'), map('detail_colour', true)]);
const steel = new THREE.MeshStandardMaterial({ map: plates, normalMap: bumps, roughnessMap: orm, vertexColors: true, metalness: 0 }), detail = new THREE.MeshStandardMaterial({ map: sheet, alphaTest: 0.4, side: THREE.DoubleSide, roughness: 0.7 });
const [iron, rebels] = await Promise.all([map('team_iron', true), map('team_rebels', true)]), team = new THREE.MeshStandardMaterial({ map: iron, roughness: 0.7 });
for (const l of lods) l.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.material = (m.material as THREE.Material).name === 'ship_detail' ? detail : (m.material as THREE.Material).name === 'ship_team' ? team : steel; });
walkable.updateMatrixWorld(true);
const solids: THREE.Mesh[] = []; walkable.traverse((o) => { if ((o as THREE.Mesh).isMesh) solids.push(o as THREE.Mesh); });
lod0.updateMatrixWorld(true); lod0.getObjectByName(M.lift.node)!.traverse((o) => { if ((o as THREE.Mesh).isMesh) solids.push(o as THREE.Mesh); });
const at = (o: THREE.Object3D, p: Place) => { o.position.fromArray(p.position); o.quaternion.fromArray(p.quaternion); return o; };

// ---- vehicles and soldiers of the game, for scale
const crew = new THREE.Group(), mixers: THREE.AnimationMixer[] = []; scene.add(crew);
async function fill() {
  const cars: [string, string][] = [['attack_heli_generic', 'place_pad_1'], ['attack_heli_generic', 'place_pad_2'], ['transport_heli_generic', 'place_pad_3'], ['amphib_transport_generic', 'place_transport_1'], ['amphib_transport_generic', 'place_transport_2'], ['attack_boat_generic', 'place_boat_1'], ['attack_boat_generic', 'place_boat_2']], c = find('character.rugged_operator'), anim = animationPackageOf(c.manifest)!;
  const models = new Map<string, Promise<THREE.Group>>(), car = (n: string) => { if (!models.has(n)) { const v = find(`vehicle.${n}`); models.set(n, get(v.url(v.manifest.files.lods![1].file))); } return models.get(n)!; };
  await Promise.all(cars.map(async ([n, p]) => { const o = at(clone(await car(n)), M.places[p]); o.userData.at = p; crew.add(o); }));
  const clip = (await loader.loadAsync(clipUrls(anim)[0])).animations.find((a) => a.name === 'idle')!;
  await Promise.all(['post_1', 'post_2', 'place_commander', ...[1, 4, 7].flatMap((i) => [`spawn_boats_${i}`, `spawn_deck_${i}`])].map(async (p) => {
    const b = await get(c.url(c.manifest.files.lods![1].file)); for (const n of c.manifest.defaultHidden ?? []) { const o = b.getObjectByName(n); if (o) o.visible = false; }
    b.traverse((o) => { o.frustumCulled = false; }); const m = new THREE.AnimationMixer(b); m.clipAction(clip).play(); m.update(0.5); mixers.push(m); b.name = p; crew.add(at(b, M.places[p]));
  }));
}

// ---- planes that do not exist yet: plain shapes with the size they may have, nose to +Z, middle on the origin
const SIZES = { fighter: { span: 10, length: 15, height: 4.5 }, bomber: { span: 18, length: 17, height: 4.8 } };
const planes = new THREE.Group(), flying: Record<string, THREE.Object3D> = {}; scene.add(planes);
function plane(kind: keyof typeof SIZES) {
  const { span: w, length: l, height: h } = SIZES[kind], g = new THREE.Group(), m = new THREE.MeshStandardMaterial({ color: kind === 'bomber' ? 0xc98a3a : 0x3a86c9, roughness: 0.8, side: THREE.DoubleSide }), b = kind === 'bomber', r = b ? 1.1 : 0.8, y = b ? 2 : 1.7;
  const flat = (p: number[][], at: number) => { const s = new THREE.Shape(p.map(([x, z]) => new THREE.Vector2(x, z))), q = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: 0.18, bevelEnabled: false }).rotateX(Math.PI / 2), m); q.position.y = at; g.add(q); };
  const both = (p: number[][], at: number) => { flat(p, at); flat(p.map(([x, z]) => [-x, z]), at); };
  const body = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.75, r, l * 0.72, 10).rotateX(Math.PI / 2), m), nose = new THREE.Mesh(new THREE.ConeGeometry(r * 0.75, l * 0.28, 10).rotateX(Math.PI / 2), m); body.position.set(0, y, -l * 0.14); nose.position.set(0, y, l * 0.36); g.add(body, nose);
  both(b ? [[0, 3], [w / 2, -1], [w / 2, -3], [0, -2]] : [[0, 2.5], [w / 2, -2.6], [w / 2, -4], [0, -4.2]], y); both([[0, -l / 2 + 3], [w * 0.22, -l / 2 + 1.2], [w * 0.22, -l / 2], [0, -l / 2]], y + 0.2);
  const fin = new THREE.Mesh(new THREE.BoxGeometry(0.2, h - y, 2.6), m); fin.position.set(0, y + (h - y) / 2, -l / 2 + 1.5); g.add(fin);
  for (const [x, z] of [[0, l * 0.3], [1.6, -1.5], [-1.6, -1.5]]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.3, y, 0.5), m); leg.position.set(x, y / 2, z); g.add(leg); }
  return g;
}
for (const [k, p] of [['fighter', 'place_fighter_1'], ['fighter', 'place_fighter_2'], ['bomber', 'place_bomber']] as const) planes.add(at(plane(k), M.places[p]));
for (const k of ['fighter', 'bomber'] as const) { flying[k] = plane(k); flying[k].position.set(M.places.landing_start.position[0], 12, 0); planes.add(flying[k]); }

/** Every point of the things given, in metres on the ship. */
function points(list: THREE.Object3D[]) {
  const out: THREE.Vector3[] = [], v = new THREE.Vector3(); scene.updateMatrixWorld(true);
  for (const o of list) o.traverse((c) => { const m = c as THREE.SkinnedMesh; if (!m.isMesh) return; const n = m.geometry.getAttribute('position').count; for (let i = 0; i < n; i++) out.push(m.localToWorld(m.getVertexPosition(i, v)).clone()); });
  return out;
}
/** Room beside the wing tip when a plane runs down the middle of the strip, and room round the parked ones. */
function measure() {
  const strip = M.places.landing_start.position[0], out: Record<string, string> = {}, things: Record<string, THREE.Vector3[]> = {}, add = (n: string, o: THREE.Object3D[]) => { things[n] = points(o); };
  const cars = crew.children.filter((o) => o.userData.at?.startsWith('place_pad')); for (const c of cars) add(c.userData.at.replace('place_pad_', 'helicopter '), [c]);
  add('tower', [lod0.getObjectByName('tower')!]); planes.children.slice(0, 3).forEach((p, i) => add(['fighter 1', 'fighter 2', 'bomber'][i], [p]));
  M.guns.forEach((g, i) => { const c = new THREE.Vector3().setFromMatrixPosition(lod0.getObjectByName(g.turn)!.matrixWorld), r = Math.hypot(4.3, 4.4); things[`gun ${i + 1}`] = Array.from({ length: 72 }, (_, k) => new THREE.Vector3(c.x + r * Math.cos(k * Math.PI / 36), 15, c.z + r * Math.sin(k * Math.PI / 36))); });
  for (const [k, z] of Object.entries(SIZES)) for (const [n, p] of Object.entries(things)) { const near = p.filter((v) => v.y > 12.2 && v.y < 25 && (n !== 'tower' || v.x > -12)); out[`${k} on the strip past ${n}`] = (strip - z.span / 2 - Math.max(...near.map((v) => v.x))).toFixed(1); }
  const gap = (a: string, b: string) => { let d = 1e9; const A = things[a].filter((v) => v.y > 12.2), B = things[b].filter((v) => v.y > 12.2); for (const p of A) for (const q of B) d = Math.min(d, Math.hypot(p.x - q.x, p.z - q.z)); out[`parked: ${a} to ${b}`] = d.toFixed(1); };
  gap('fighter 1', 'fighter 2'); gap('fighter 1', 'tower'); gap('bomber', 'gun 1'); return out;
}

// ---- views and places
const VIEWS: Record<string, [string, number[], number[]]> = { front: ['Front, left', [95, 48, 130], [0, 6, 5]], right: ['Front, right', [-105, 38, 125], [0, 8, 10]], stern: ['Stern', [32, 18, -150], [0, 6, -50]], deck: ['Over the deck', [70, 75, -45], [-3, 12, -22]], tower: ['Tower', [26, 32, 48], [-14, 17, -2]], dock: ['Boat hangar', [3, 5.5, -96], [0, 1, -30]], above: ['From above', [0.01, 175, 0], [0, 0, 0]], pass: ['Along the strip', [10, 19, 84], [6, 13, 0]], side: ['Side, left', [105, 14, 25], [0, 9, 5]], far: ['From 700 m', [430, 60, 550], [0, 8, 0]] };
const STARTS: Record<string, string> = { '': 'not walking', spawn_boats_2: 'spawn area: boats', spawn_deck_2: 'spawn area: deck', hangar_floor: 'aircraft hangar', landing_start: 'deck, stern', place_commander: "commander's bridge", post_1: 'command post 1', post_2: 'command post 2' };
const options = (id: string, list: [string, string][], v: string) => { const e = $<HTMLSelectElement>(id); for (const [a, b] of list) e.add(new Option(b, a)); e.value = v; return e; };
const view = options('view', Object.entries(VIEWS).map(([k, v]) => [k, v[0]]), q.get('view') ?? 'front'), start = options('walk', Object.entries(STARTS), q.get('walk') ?? '');
for (const id of ['level', 'team', 'flying', 'run', 'gun', 'turn', 'tilt', 'lift']) if (q.has(id)) $<HTMLInputElement>(id).value = id === 'gun' ? String(+q.get(id)! - 1) : q.get(id)!;
for (const id of ['inside', 'fill', 'planes']) if (q.get(id) === '0') $<HTMLInputElement>(id).checked = false;
const man = new THREE.Vector3(); let yaw = 0, pitch = 0, fall = 0, walking = false;
const look = () => { walking = false; start.value = ''; $('go').style.display = 'none'; controls.enabled = true; camera.position.fromArray(VIEWS[view.value][1]); controls.target.fromArray(VIEWS[view.value][2]); controls.update(); };
const board = () => { if (!start.value) return look(); const p = M.places[start.value], d = new THREE.Vector3(0, 0, 1).applyQuaternion(new THREE.Quaternion().fromArray(p.quaternion)); walking = true; controls.enabled = false; $('go').style.display = 'block'; man.fromArray(p.position); yaw = Math.atan2(d.x, d.z) + THREE.MathUtils.degToRad(+(q.get('look') ?? 0)); pitch = 0; fall = 0; };
view.onchange = look; start.onchange = () => { q.delete('look'); board(); };

// ---- walking
const keys = new Set<string>(); let hold = false, drag: [number, number] | null = null;
addEventListener('keydown', (e) => keys.add(e.code)); addEventListener('keyup', (e) => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
$('go').onpointerdown = () => { hold = true; }; addEventListener('pointerup', () => { hold = false; drag = null; });
renderer.domElement.addEventListener('pointerdown', (e) => { drag = [e.clientX, e.clientY]; });
addEventListener('pointermove', (e) => { if (!walking || !drag || e.target !== renderer.domElement) return; yaw -= (e.clientX - drag[0]) * 0.005; pitch = THREE.MathUtils.clamp(pitch - (e.clientY - drag[1]) * 0.005, -1.4, 1.4); drag = [e.clientX, e.clientY]; });
const ray = new THREE.Raycaster(), hit = (from: THREE.Vector3, dir: THREE.Vector3, far: number) => { ray.set(from, dir); ray.far = far; return ray.intersectObjects(solids, false)[0]; }, DOWN = new THREE.Vector3(0, -1, 0);
function step(dt: number) {
  const f = (keys.has('KeyW') || keys.has('ArrowUp') || hold ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0), s = (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0) - (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0);
  if (f || s) {
    const v = new THREE.Vector3(Math.sin(yaw) * f + Math.cos(yaw) * s, 0, Math.cos(yaw) * f - Math.sin(yaw) * s).normalize().multiplyScalar((keys.has('ShiftLeft') ? 8 : 4) * dt);
    for (const a of ['x', 'z'] as const) { const d = new THREE.Vector3(); d[a] = Math.sign(v[a]); if (v[a] && ![0.45, 1.6].some((h) => hit(man.clone().setY(man.y + h), d, 0.35 + Math.abs(v[a])))) man[a] += v[a]; }
  }
  const g = hit(man.clone().setY(man.y + 1), DOWN, 200), y = g ? g.point.y : -1.35;
  if (man.y - y > 0.4) { fall += 9.81 * dt; man.y = Math.max(y, man.y - fall * dt); } else { man.y = y; fall = 0; }
  if (man.y < -1.35) man.y = -1.35;
}

// ---- what moves
let shot = 9; $('fire').onclick = () => { shot = 0; };
const aim = M.guns.map((g) => [g.restYawDeg, 5]), num = (id: string) => +$<HTMLInputElement>(id).value, gun = $<HTMLSelectElement>('gun'), show = () => { $<HTMLInputElement>('turn').value = String(aim[+gun.value][0]); $<HTMLInputElement>('tilt').value = String(aim[+gun.value][1]); };
gun.onchange = show; for (const id of ['turn', 'tilt']) $(id).oninput = () => { aim[+gun.value] = [num('turn'), num('tilt')]; };
if (q.has('turn') || q.has('tilt')) aim[+gun.value] = [q.has('turn') ? num('turn') : aim[+gun.value][0], num('tilt')]; else show();
const clock = new THREE.Clock(); let time = 0, text = 0;
function frame() {
  const dt = still ? 0 : Math.min(clock.getDelta(), 0.05), w = innerWidth, h = innerHeight; time += dt; shot += dt;
  if (renderer.domElement.width !== Math.floor(w * renderer.getPixelRatio()) || renderer.domElement.height !== Math.floor(h * renderer.getPixelRatio())) { renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  for (const l of lods) {
    l.getObjectByName('radar')!.rotation.y = time * 0.8; const lift = l.getObjectByName(M.lift.node)!; lift.position.y = 12 + M.lift.travel * num('lift') / 100;
    M.guns.forEach((g, i) => { l.getObjectByName(g.turn)!.rotation.set(0, THREE.MathUtils.degToRad(aim[i][0]), 0); l.getObjectByName(g.tilt)!.rotation.set(-THREE.MathUtils.degToRad(aim[i][1]), 0, 0); const back = i === +gun.value ? (shot < 0.08 ? shot / 0.08 : Math.max(0, 1 - (shot - 0.08) / 1.2)) : 0; for (const b of g.barrels) l.getObjectByName(b)!.position.z = -g.recoilMetres * back; });
  }
  team.map = $<HTMLSelectElement>('team').value === 'rebels' ? rebels : iron;
  planes.visible = $<HTMLInputElement>('planes').checked; for (const k in flying) { flying[k].visible = $<HTMLSelectElement>('flying').value === k; flying[k].position.z = num('run'); }
  if (walking) { step(dt); camera.position.set(man.x, man.y + 1.7, man.z); camera.lookAt(man.x + Math.sin(yaw) * Math.cos(pitch), man.y + 1.7 + Math.sin(pitch), man.z + Math.cos(yaw) * Math.cos(pitch)); }
  else controls.update();
  const d = camera.position.length(), pick = $<HTMLSelectElement>('level').value, n = pick === 'auto' ? (d > M.files.lods[2].fromMetres ? 2 : d > M.files.lods[1].fromMetres ? 1 : 0) : +pick, inn = $<HTMLInputElement>('inside').checked;
  lods.forEach((l, i) => { l.visible = i === n; }); for (const p of M.inside) { const o = lod0.getObjectByName(p); if (o) o.visible = inn; }
  crew.visible = $<HTMLInputElement>('fill').checked; for (const o of crew.children) o.visible = !(walking && o.name && o.position.distanceTo(man) < 0.8); mixers.forEach((m) => { if (crew.visible) m.update(dt); });
  renderer.render(scene, camera);
  if ((text -= dt) <= 0) {
    text = 0.3; const g = M.guns[+gun.value], a = aim[+gun.value][0], b = g.blockedYawDeg.some(([x, y]) => a >= x && a <= y);
    let t = 0; lods[n].traverseVisible((o) => { const m = o as THREE.Mesh; if (m.isMesh) t += m.geometry.index!.count / 3; });
    $('info').textContent = `Ship ${M.version}, ${['near', 'middle', 'far'][n]}: ${t} triangles${walking ? ' · W A S D or the button to walk, Shift to run, drag to look' : ` · ${Math.round(d)} m away`}${b ? '\nThis gun would point into the ship here: the game must not let it fire' : ''}`;
  }
  if (!still) requestAnimationFrame(frame);
}
if (start.value) board(); else look();
if ($<HTMLInputElement>('fill').checked) { const f = fill(); if (still) await f; }
else $('fill').addEventListener('change', () => void fill(), { once: true });
frame(); if (still) { frame(); if (q.has('measure')) $('info').textContent = JSON.stringify(measure(), null, 1); document.title = 'ready'; }
