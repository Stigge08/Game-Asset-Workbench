/**
 * The grappling hook, from the packages the game gets. Reference for integrators (docs/asset-contract.md, section 15).
 *
 *   /grapple.html?what=window|glass|roof|wear&stop=1&view=side|back|close|inside|front&who=rugged_operator|…&t=1.2&level=auto&still=1&speed=0.5
 *   what=try: climb, swing, shoot and go in yourself, with the keys or the buttons on the screen
 *   what=wear: every soldier with the launcher on his thigh, in the clip &clip=idle|crouch_idle|run|prone_idle|…
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { animationPackageOf, clipUrls, packages } from './packages';

interface Level { level: number; node: string; screenHeightMin?: number }
interface Frame { bone: string; position: number[]; quaternion: number[] }
interface Kit { files: { model: string; textures: Record<'colour' | 'normal' | 'orm', string> }; parts: Record<string, Level[]>; rope: { radius: number; length: number; piece: number; short: number }; hookLoaded: number[]; ropeOut: number[]; sling: { length: number; loose: number; hookFoot: number; clipBow: number[] }; wearers: Record<string, { clip: Frame; launcher: Frame }> }
interface Clip { name: string; loop?: boolean; markers?: { name: string; time: number }[]; rootPath?: { keys: number[][] }; ropeGrip?: Record<'l' | 'r', number[]>; ropeAhead?: number; wallAhead?: number; climbSpeed?: number; sillAbove?: number; windowLeft?: number; edgeAbove?: number; edgeAhead?: number; sideSpeed?: number; referenceSpeed?: number }
const q = new URLSearchParams(location.search), $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T, still = q.has('still'), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion();
const find = (id: string) => packages.find((p) => p.manifest.id === id)!;
const files = import.meta.glob('../../art/equipment/*/export/textures/*.ktx2', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled = true;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xa9bccd); scene.fog = new THREE.Fog(0xa9bccd, 60, 300);
scene.add(new THREE.HemisphereLight(0xdfe8f2, 0x8a8068, 2.3));
const sun = new THREE.DirectionalLight(0xfff3e0, 3.2); sun.position.set(5, 9, 7); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 9, bottom: -7, near: 1, far: 30 }); scene.add(sun);
const ground = new THREE.Mesh(new THREE.CircleGeometry(120, 48).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x7d7355, roughness: 1 })); ground.receiveShadow = true; scene.add(ground);
const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 400), controls = new OrbitControls(camera, renderer.domElement);
const ktx = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer), loader = new GLTFLoader().setKTX2Loader(ktx).setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, ReturnType<typeof loader.loadAsync>>(), load = (u: string) => cache.get(u) ?? (cache.set(u, loader.loadAsync(u)), cache.get(u)!);

// ---- the two kits: the hook with its launcher and rope, and the belt clip with sling and link of the rappelling rope
async function equipment(id: string) {
  const pkg = find(`equipment.${id}`), kit = pkg.manifest as unknown as Kit, T = kit.files.textures;
  const tex = async (f: string, colour = false) => { const t = await ktx.loadAsync(files[`../../art/equipment/${id}/export/${f}`]); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; };
  const [map, normalMap, orm] = await Promise.all([tex(T.colour, true), tex(T.normal), tex(T.orm)]), material = new THREE.MeshStandardMaterial({ map, normalMap, roughnessMap: orm, metalnessMap: orm, metalness: 1, roughness: 1, vertexColors: true });
  const model = (await load(pkg.url(kit.files.model)!)).scene, geometry = (part: string, l: number) => (model.getObjectByName(kit.parts[part][Math.min(l, kit.parts[part].length - 1)].node) as THREE.Mesh);
  return { kit, material, geometry, mesh: (part: string, l: number) => { const s = geometry(part, l), m = new THREE.Mesh(s.geometry, material); m.morphTargetInfluences = s.morphTargetInfluences?.slice(); m.morphTargetDictionary = s.morphTargetDictionary; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m; } };
}
const [grapple, belt] = await Promise.all([equipment('grapple_generic'), equipment('rappel_rope_generic')]);

/** The rope: pieces laid along lines, one draw for each level and length of piece. */
class Ropes {
  private sets = (['rope', 'short'] as const).map((part) => grapple.kit.parts[part].map((_, l) => { const m = new THREE.InstancedMesh(grapple.geometry(part, l).geometry, grapple.material, part === 'rope' ? 80 : 500); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m; }));
  private n = [[0, 0, 0], [0, 0, 0]];
  begin() { this.n = [[0, 0, 0], [0, 0, 0]]; }
  lay(line: THREE.Vector3[], short: boolean, level: number) {
    const size = short ? grapple.kit.rope.short : grapple.kit.rope.piece, run = [0], s = +short;
    for (let i = 1; i < line.length; i++) run.push(run[i - 1] + line[i].distanceTo(line[i - 1]));
    const total = run[run.length - 1]; if (total < 1e-3) return;
    const on = (d: number) => { let k = 1; while (k < run.length - 1 && run[k] < d) k++; return line[k - 1].clone().lerp(line[k], (d - run[k - 1]) / Math.max(1e-6, run[k] - run[k - 1])); }, count = Math.max(1, Math.round(total / size));
    for (let i = 0, a = on(0); i < count; i++) { const b = on(total * (i + 1) / count), d = a.clone().sub(b), l = d.length(); this.sets[s][level].setMatrixAt(this.n[s][level]++, new THREE.Matrix4().compose(a, Q().setFromUnitVectors(V(0, 1, 0), d.divideScalar(l)), V(1, l / size, 1))); a = b; }
  }
  end() { this.sets.forEach((x, s) => x.forEach((m, l) => { m.count = this.n[s][l]; m.visible = m.count > 0; m.instanceMatrix.needsUpdate = true; })); }
}
const ropes = new Ropes();

// ---- the house front: blocks of the village kit in plain colours, two floors and the roof
const blocks = (await load((Object.values(import.meta.glob('../../art/buildings/village/export/village_blocks.glb', { eager: true, query: '?url', import: 'default' })) as string[])[0])).scene;
const PAINT: Record<number, number> = { 0: 0xb9ab8f, 1: 0xcfc8b8, 2: 0x5c4a36, 3: 0x4b5a55, 4: 0x9a9084, 5: 0x9b9587, 6: 0x223038, 7: 0x2d2d2f, 8: 0xa39c8d, 9: 0x7a6144, 10: 0x6e573d, 11: 0x4a4d54 };
const house = new THREE.Group(); scene.add(house);
/** A block without the triangles `drop` names; colours from its surface numbers. */
function block(name: string, at: number[], drop?: (c: THREE.Vector3, surface: number) => boolean) {
  const g = new THREE.Group(); g.position.fromArray(at);
  blocks.getObjectByName(`${name}_whole`)!.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return;
    const geo = m.geometry.toNonIndexed(), P = geo.getAttribute('position'), S = geo.getAttribute('_surface') as THREE.BufferAttribute, col = new Float32Array(P.count * 3), keep: number[] = [], c = new THREE.Color();
    for (let i = 0; i < P.count; i += 3) { const s = Math.round(S.getX(i)) % 16, mid = V((P.getX(i) + P.getX(i + 1) + P.getX(i + 2)) / 3, (P.getY(i) + P.getY(i + 1) + P.getY(i + 2)) / 3, (P.getZ(i) + P.getZ(i + 1) + P.getZ(i + 2)) / 3); if (!drop?.(mid, s)) keep.push(i, i + 1, i + 2); c.setHex(PAINT[s] ?? 0x999999); for (let k = 0; k < 3; k++) c.toArray(col, (i + k) * 3); }
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.setIndex(keep);
    const glass = (m.material as THREE.Material).name === 'glass', mesh = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: glass ? 0.12 : 0.9, transparent: glass, opacity: glass ? 0.55 : 1 })); mesh.castShadow = !glass; mesh.receiveShadow = true; g.add(mesh);
  });
  house.add(g); return g;
}
const sash = (c: THREE.Vector3, s: number) => s === 6 || (s === 2 && Math.abs(c.x) < 0.52 && c.y > 1.075 && c.y < 2.175 && Math.abs(c.z) < 0.14);
/** A window he can go in by: x of its middle, its floor, with and without the pane and its bars, and whether that is gone. */
interface Hole { x: number; floor: number; whole: THREE.Group; open: THREE.Group; gone: boolean }
const TRY = q.get('what') === 'try', FLOORS = TRY ? 3 : 2, TOP = 3 * FLOORS, holes: Hole[] = [];
for (const i of [-1, 0, 1]) {
  for (let h = 0; h < FLOORS; h++) { const at = [3 * i, 3 * h, 0]; if (h && (!i || (TRY && i > 0))) holes.push({ x: 3 * i, floor: 3 * h, open: block('window', at, sash), whole: block('window', at), gone: false }); else block(h && i < 0 ? 'window' : 'wall', at); block('band', [3 * i, 3 * h + 2.75, 0]); }
  block('eaves', [3 * i, TOP, 0]); block('roof', [3 * i, TOP, 0]);
}
for (const x of [-4.5, -1.5, 1.5, 4.5]) for (let h = 0; h < FLOORS; h++) block('corner', [x, 3 * h, 0]);
for (let h = 1; h < FLOORS; h++) {
  const room = new THREE.Mesh(new THREE.BoxGeometry(8.7, 0.1, 2.9), new THREE.MeshStandardMaterial({ color: 0x6e573d, roughness: 1 })); room.position.set(0, 3 * h - 0.05, -1.6); room.receiveShadow = true; house.add(room);
  const back = new THREE.Mesh(new THREE.BoxGeometry(8.7, 3, 0.1), new THREE.MeshStandardMaterial({ color: 0x8d8576, roughness: 1 })); back.position.set(0, 3 * h + 1.5, -3.1); back.receiveShadow = true; house.add(back);
}
if (TRY) { sun.shadow.camera.top = 13; sun.shadow.camera.updateProjectionMatrix(); }
const shards = Array.from({ length: 60 }, (_, i) => { const r = (k: number) => { const x = Math.sin(i * 91.7 + k * 37.3) * 43758.5; return x - Math.floor(x); }, wood = i % 9 === 0, g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(wood ? [-0.02, -0.18, 0, 0.02, -0.18, 0, 0, 0.18, 0] : [-0.09 * r(1) - 0.02, -0.07, 0, 0.08 * r(2) + 0.02, -0.03, 0, 0.03, 0.10 * r(3) + 0.03, 0], 3)); g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: wood ? 0x5c4a36 : 0xbfd4da, roughness: 0.15, side: THREE.DoubleSide, transparent: !wood, opacity: wood ? 1 : 0.6 })); scene.add(m); return { m, at: V((r(4) - 0.5) * 1.0, 4.1 + r(5) * 1.05, 0), v: V((r(6) - 0.5) * 1.4, r(7) * 1.1, -0.8 - r(8) * 2.2), w: 4 + 9 * r(9), a: r(10) * 6 }; });

// ---- clips
const anim = animationPackageOf(find('character.rugged_operator').manifest)!, info = new Map((anim.manifest.clips as unknown as Clip[]).map((c) => [c.name, c])), clips = (await Promise.all(clipUrls(anim).map(load))).flatMap((g) => g.animations);
const len = (n: string) => clips.find((c) => c.name === n)!.duration, mark = (c: string, n: string) => info.get(c)!.markers!.find((m) => m.name === n)!.time, ease = (x: number) => { const u = Math.min(1, Math.max(0, x)); return u * u * (3 - 2 * u); };
const LOWER = /^(root|pelvis|thigh|calf|foot|ball|helper_glute|helper_knee|socket_holster|socket_tool)/, SPINE: [string, number][] = [['spine_01', 0.3], ['spine_02', 0.35], ['spine_03', 0.35]];
const halves = clips.map((c) => ({ name: c.name, low: new THREE.AnimationClip(c.name + '_low', c.duration, c.tracks.filter((t) => LOWER.test(t.name))), up: new THREE.AnimationClip(c.name + '_up', c.duration, c.tracks.filter((t) => !LOWER.test(t.name) && t.name !== 'spine_01.quaternion')) }));
const quat = (clip: string, bone: string) => { const t = clips.find((c) => c.name === clip)!.tracks.find((x) => x.name === `${bone}.quaternion`); if (!t) return (_: number, rest: THREE.Quaternion) => rest.clone(); const i = new THREE.QuaternionLinearInterpolant(t.times, t.values, 4, new Float32Array(4)); return (s: number, _: THREE.Quaternion) => Q().fromArray(i.evaluate(s) as unknown as number[]); };
const trunk = new Map(clips.map((c) => { const a = quat(c.name, 'pelvis'), b = quat(c.name, 'spine_01'); return [c.name, (s: number, rest: THREE.Quaternion[]) => a(s, rest[0]).multiply(b(s, rest[1]))]; }));
type Mix = [string, number, number][];

async function soldier(who: string) {
  const c = find(`character.${who}`), root = new THREE.Group(), body = SkeletonUtils.clone((await load(c.url(c.manifest.files.lods![0].file)!)).scene), fit = (c.manifest as unknown as { stowFit?: Record<string, { position: number[]; quaternion: number[] }> }).stowFit ?? {};
  for (const n of c.manifest.defaultHidden ?? []) { const o = body.getObjectByName(n); if (o) o.visible = false; }
  body.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; } });
  root.add(body); scene.add(root);
  const gun = async (id: string, socket: string) => { const g = find(`weapon.${id}`), o = (await load(g.url(g.manifest.files.model)!)).scene.clone(true), f = fit[`weapon.${id}`]; o.traverse((x) => { x.castShadow = true; }); if (f && socket !== 'socket_holster_r') { o.position.fromArray(f.position); o.quaternion.fromArray(f.quaternion); } body.getObjectByName(socket)?.add(o); return o; };
  await gun('rifle_generic', 'socket_back'); await gun('launcher_generic', 'socket_back_heavy'); const pistol = await gun('pistol_generic', 'socket_holster_r');
  const w = grapple.kit.wearers[`character.${who}`].launcher, thigh = new THREE.Group(); thigh.position.fromArray(w.position); thigh.quaternion.fromArray(w.quaternion); body.getObjectByName(w.bone)!.add(thigh);
  const tool = new THREE.Group(), guns = [0, 1, 2].map((l) => { const m = grapple.mesh('launcher', l); tool.add(m); return m; }), hooks = [0, 1, 2].map((l) => grapple.mesh('hook', l)); thigh.add(tool); scene.add(...hooks);
  const b = belt.kit.wearers[`character.${who}`].clip, tab = new THREE.Group(), bow = new THREE.Object3D(), pelvis = body.getObjectByName(b.bone)!; tab.position.fromArray(b.position); tab.quaternion.fromArray(b.quaternion); bow.position.fromArray(belt.kit.sling.clipBow); const link = { hook: belt.mesh('hook', 0), sling: belt.mesh('sling', 0), clip: belt.mesh('clip', 0) }; tab.add(bow, link.clip); pelvis.add(tab); scene.add(link.hook, link.sling);
  const mixer = new THREE.AnimationMixer(body), low = new Map(halves.map((k) => [k.name, mixer.clipAction(k.low)])), upper = new Map(halves.map((k) => [k.name, mixer.clipAction(k.up)])), rest = [pelvis.quaternion.clone(), body.getObjectByName('spine_01')!.quaternion.clone()], bent = new Map<THREE.Object3D, THREE.Quaternion>();
  const time = (n: string, t: number) => { const L = len(n); return info.get(n)?.loop ? ((t % L) + L) % L : Math.min(Math.max(0, t), L - 1e-4); };
  /** Legs from one mix of clips, spine_01 and up from another; the trunk keeps the direction the upper clips gave it; `pitch` bends the spine up. */
  const pose = (legs: Mix, hands: Mix = legs, pitch = 0) => {
    for (const [set, list] of [[low, legs], [upper, hands]] as const) { set.forEach((a) => { a.enabled = false; }); for (const [n, t, k] of list) { if (k <= 0) continue; const a = set.get(n)!; a.enabled = true; a.paused = true; a.time = time(n, t); a.setEffectiveWeight(k); a.play(); } }
    for (const [o, r] of bent) o.quaternion.copy(r); bent.clear(); mixer.update(0);
    let s: THREE.Quaternion | null = null, sum = 0; for (const [n, t, k] of hands) { if (k <= 0) continue; const x = trunk.get(n)!(time(n, t), rest); sum += k; s = s ? s.slerp(x, k / sum) : x; }
    body.getObjectByName('spine_01')!.quaternion.copy(pelvis.quaternion).invert().multiply(s!);
    if (pitch) for (const [n, k] of SPINE) { const o = body.getObjectByName(n)!; bent.set(o, o.quaternion.clone()); o.parent!.updateWorldMatrix(true, false); const x = V(1, 0, 0).applyQuaternion(root.getWorldQuaternion(Q())).applyQuaternion(o.parent!.getWorldQuaternion(Q()).invert()); o.quaternion.premultiply(Q().setFromAxisAngle(x, -pitch * k)); }
  };
  return { root, body, pose, tool, thigh, guns, hooks, pistol, link, bow, tab, socket: (n: string) => body.getObjectByName(n)! };
}
type Man = Awaited<ReturnType<typeof soldier>>;

const FACE = 0.15, START = 'grapple_start', CLIMB = 'grapple_climb', AHEAD = info.get(CLIMB)!.ropeAhead!, WALL = info.get(CLIMB)!.wallAhead!, SPEED = info.get(CLIMB)!.climbSpeed!, HOLD = info.get(CLIMB)!.ropeGrip!, BACK = 3.2;
/** What he does while he hangs: [clip, seconds]. */
const SHOOT: [string, number][] = [['grapple_pistol_draw', len('grapple_pistol_draw')], ['grapple_aim_r', 1.3], ['grapple_aim_up', 1.6], ['grapple_aim_l', 1.6], ['grapple_aim_down', 1.6], ['grapple_aim_r', 0.9], ['grapple_pistol_reload', len('grapple_pistol_reload')], ['grapple_aim_r', 0.8], ['grapple_pistol_stow', len('grapple_pistol_stow')], ['grapple_hang', 0.5]], SHOT = SHOOT.reduce((s, x) => s + x[1], 0);

/** Try it yourself: where the rope hangs, between two rows of windows. */
const ROPE_X = 1.15;
/** What he does on the rope when somebody steers him: his root swings about the edge the rope goes over. */
interface Live { tilt: number; at: THREE.Vector3; mix: Mix; name: string; now: number; pistol: boolean; line: number; clamp: boolean; kick: number }
function plan() {
  const what = $<HTMLSelectElement>('what').value, roof = what === 'roof' || what === 'try', top = roof ? 'grapple_roof' : what === 'glass' ? 'grapple_window_break' : 'grapple_window', T = info.get(top)!, x = what === 'try' ? ROPE_X : roof ? 3 : -(-T.windowLeft! || 0.35);
  // where the rope goes over: the front of the sill or of the eaves; and where the hook has caught
  const edge = roof ? V(x, TOP - 0.233, 0.602) : V(x, 3 + 1.012, 0.211), hook = roof ? V(x, edge.y + 1.5 * 0.676 + 0.03, 0.602 - 1.5) : V(x, 3 + 1.03, -0.13), rise = edge.y - (roof ? T.edgeAbove! : T.sillAbove!), cycles = Math.max(1, Math.round(rise / (SPEED * len(CLIMB)))), stop = $<HTMLInputElement>('stop').checked ? 1 + Math.floor((cycles - 1) / 2) : 0;
  const walk = 1.6 / 1.0, t: Record<string, number> = { draw: 0.5 }; void walk;
  t.aim = t.draw + len('draw_grapple'); t.fire = t.aim + 0.7; t.caught = t.fire + 0.45; t.walk = t.caught + 0.5; t.start = t.walk + BACK / 1.45; t.climb = t.start + len(START); t.halt = stop ? t.climb + stop * len(CLIMB) : Infinity; t.go = stop ? t.halt + 0.25 + SHOT + 0.25 : t.climb; t.top = t.climb + cycles * len(CLIMB) + (stop ? t.go - t.halt : 0); t.end = t.top + len(top); t.total = t.end + 1.6;
  return { what, roof, top, x, edge, hook, rise, cycles, t };
}
let bend = 1.5;
/** Where the clamp sits: on the rope between his lower hand and his belt, as far out as the sling lets it. */
function clampAt(m: Man, L3: (y: number) => THREE.Vector3, fist: (h: 'l' | 'r') => THREE.Vector3, y: number) {
  const S = belt.kit.sling, bow = m.bow.getWorldPosition(V()), held = (['l', 'r'] as const).map(fist).filter((h) => h.distanceTo(L3(h.y)) < 0.05 && h.y > bow.y + 0.12).map((h) => h.y), hand = L3(held.length ? Math.min(...held) : Math.max(y + 1.3, bow.y + 0.2));
  return { hand, hook: bow.clone().add(hand.clone().sub(bow).setLength(S.length - S.hookFoot)) };
}
function set(m: Man, p: ReturnType<typeof plan>, s: number, level: number, live?: Live) {
  const { t, x, edge, hook, top } = p, wall = V(x, 0, FACE + WALL), f = V(0, 0, -1), root = m.root, at = wall.clone(); root.rotation.set(0, Math.PI, 0);
  let name = '', now = 0, onRope = 0, clamp = 0, pistol = false, tool = false, line = 1; const target = Math.atan2(hook.y - 1.45, BACK + 0.9);
  if (live) { at.copy(live.at).setZ(wall.z + live.at.z); root.quaternion.premultiply(Q().setFromAxisAngle(V(0, 0, 1), live.tilt)); ({ name, now, pistol, line } = live); onRope = line; clamp = +live.clamp; m.pose(live.mix, live.mix, live.kick); }
  else if (s < t.walk) {
    at.z += BACK; tool = s >= t.draw + mark('draw_grapple', 'attach_hand'); const up = ease((s - t.aim + 0.25) / 0.6) * (1 - ease((s - t.caught) / 0.5)), D = s - t.draw, low = ease((s - t.caught) / 0.45);
    name = D < 0 ? 'idle' : s < t.aim ? 'draw_grapple' : 'aim_light'; now = D < 0 ? s : s < t.aim ? D : s - t.aim; const k = ease(D / 0.2);
    m.pose([['idle', s, 1 - k], ['aim_light', 0, k]], D < 0 ? [['idle', s, 1]] : [['idle', s, 1 - k], [name, now, k * (1 - low)], ['ready_light', s, k * low]], up * target);
  } else if (s < t.start) { const d = s - t.walk, k = ease(d / 0.25) * ease((t.start - s) / 0.25); at.z += BACK * (1 - d / (t.start - t.walk)); tool = true; name = 'walk'; now = d; m.pose([['walk', d, k], ['ready_light', d, 1 - k]], [['ready_light', d, 1]]); }
  else if (s < t.climb) { name = START; now = s - t.start; tool = now < mark(START, 'launcher_stow'); onRope = ease((now - 0.3) / 0.3); clamp = +(now >= mark(START, 'clamp_on')); const k = ease(now / 0.15); m.pose([['ready_light', s, 1 - k], [START, now, k]]); }
  else if (s < t.top) {
    const L = len(CLIMB); let c = s - t.climb; onRope = clamp = 1; name = CLIMB;
    if (s >= t.halt && s < t.go) {
      c = t.halt - t.climb; const h = s - t.halt, k = ease(h / 0.25) * ease((t.go - s) / 0.25), mix: Mix = [[CLIMB, c, 1 - k]]; let u = h - 0.25, i = 0; while (i < SHOOT.length - 1 && u > SHOOT[i][1]) u -= SHOOT[i++][1];
      name = h < 0.25 ? 'grapple_hang' : SHOOT[i][0]; now = Math.max(0, u); const prev = i ? SHOOT[i - 1][0] : 'grapple_hang', a = prev === name || i === 0 ? 1 : ease(now / (prev.startsWith('grapple_aim') && name.startsWith('grapple_aim') ? 0.35 : 0.08)); if (h < 0.25) mix.push(['grapple_hang', 0, k]); else mix.push([prev, len(prev) - 1e-3, k * (1 - a)], [name, now, k * a]);
      pistol = i > 0 && i < 8 || (i === 0 && u >= mark('grapple_pistol_draw', 'attach_hand')) || (i === 8 && u < mark('grapple_pistol_stow', 'attach_stow')); m.pose(mix);
    } else { if (s >= t.go && t.halt < Infinity) c -= t.go - t.halt; now = c; m.pose([[CLIMB, c, 1]]); }
    at.y = p.rise * c / (p.cycles * L);
  } else {
    name = top; now = s - t.top; const K = info.get(top)!.rootPath!.keys, L = len(top), u = Math.min(now, L); let i = 1; while (i < K.length - 1 && K[i][0] < u) i++; const k = Math.min(1, (u - K[i - 1][0]) / (K[i][0] - K[i - 1][0])), g = K[i - 1].map((v, j) => v + (K[i][j] - v) * k);
    at.add(V(-g[2], p.rise + g[3], -g[1])); m.pose(now < L ? [[top, now, 1]] : [['crouch_idle', now - L, 1]]); clamp = onRope = 1 - ease((now - 0.45) / 0.35); line = onRope; clamp = +(now < 0.6);
  }
  root.position.copy(at); root.updateWorldMatrix(true, true);
  const holder = m.socket(tool ? 'socket_hand_r' : 'socket_back'); if (tool) { if (m.tool.parent !== holder) holder.add(m.tool); } else if (m.tool.parent !== m.thigh) m.thigh.add(m.tool);
  const ph = m.socket(pistol ? 'socket_hand_r' : 'socket_holster_r'); if (m.pistol.parent !== ph) ph.add(m.pistol);
  root.updateWorldMatrix(true, true);
  // ---- hook: in the launcher, in the air, caught
  const loaded = m.tool.localToWorld(V().fromArray(grapple.kit.hookLoaded)), out = m.tool.localToWorld(V().fromArray(grapple.kit.ropeOut)), tq = m.tool.getWorldQuaternion(Q()), fly = (s - t.fire) / (t.caught - t.fire), mid = V(x, edge.y + (p.roof ? 1.5 : 0.35), edge.z + 0.1);
  const path = (u: number) => new THREE.QuadraticBezierCurve3(loaded, mid, hook).getPoint(Math.min(1, Math.max(0, u))), lies = Q().setFromUnitVectors(V(0, 0, 1), p.roof ? V(0, 0.56, -0.828) : V(0, -0.05, -1).normalize());
  m.hooks.forEach((h, l) => { h.visible = l === level; h.morphTargetInfluences![0] = fly > 0 ? ease(fly / 0.25) : 0; if (fly <= 0) { h.position.copy(loaded); h.quaternion.copy(tq); } else if (fly < 1) { h.position.copy(path(fly)); h.quaternion.setFromUnitVectors(V(0, 0, 1), path(fly + 0.02).sub(path(fly - 0.02)).normalize()).slerp(lies, ease((fly - 0.8) / 0.2)); } else { h.position.copy(hook); h.quaternion.copy(lies); } });
  m.guns.forEach((g, l) => { g.visible = l === level; });
  // ---- rope: hook, over the edge, to his upper hand, down past the clamp at his belt, and to the ground
  const lodR = Math.min(2, level), slack = (a: THREE.Vector3, b: THREE.Vector3, d: number, n = 14) => new THREE.QuadraticBezierCurve3(a, a.clone().lerp(b, 0.5).add(V(0, -2 * d, 0)), b).getPoints(n), lean = live ? Math.tan(live.tilt) : 0, L3 = (y: number) => V(x + (edge.y - y) * lean, y, FACE + WALL - AHEAD);
  const fist = (h: 'l' | 'r') => m.socket(`socket_hand_${h}`).localToWorld(V().fromArray(HOLD[h]));
  if (fly > 0 && fly < 1) ropes.lay(slack(m.hooks[0].position.clone(), out, 0.12), false, lodR);
  else if (fly >= 1) {
    ropes.lay([hook, edge.clone().add(V(0, 0.012, 0))], true, lodR);
    if (s < t.start + 0.4) ropes.lay(slack(edge.clone().add(V(0, 0.006, 0.006)), s < t.start + 0.3 ? out : fist('l'), 0.10 + 0.25 * (1 - (at.z - wall.z) / BACK)), false, lodR);
    const foot = V(x + 0.12, 0.012, FACE + WALL - AHEAD + 0.1);
    if (s >= t.start + 0.3) {
      const low = clampAt(m, L3, fist, at.y), near = (['l', 'r'] as const).map(fist).filter((h) => Math.hypot(h.x - L3(h.y).x, h.z - L3(0).z) < 0.035).map((h) => h.y), want = near.length ? Math.max(...near) : at.y + 1.2; bend = still || Math.abs(want - bend) > 1 ? want : bend + (want - bend) * 0.35;
      const free = V(edge.x, 0, edge.z + 0.03), hang = (y: number) => free.clone().setY(y).lerp(L3(y), line), upper = hang(Math.min(bend, edge.y - 0.12)), under = clamp ? low.hook.clone() : hang(Math.max(live ? 0.3 : 0.5, at.y + 0.6));
      ropes.lay([edge.clone().add(V(0, 0.006, 0.006)), upper], false, lodR); if (clamp && line > 0.99) { ropes.lay([upper, low.hand], true, lodR); ropes.lay([low.hand, under], true, lodR); } else ropes.lay([upper, under], false, lodR); if (under.y > 0.1) ropes.lay(new THREE.QuadraticBezierCurve3(under, V(under.x, Math.min(0.25, under.y / 2), under.z), foot).getPoints(8), false, lodR);
    }
    const pile: THREE.Vector3[] = []; for (let i = 0; i <= 60; i++) { const a = i * 0.55, r = 0.16 + 0.05 * Math.sin(i * 1.7); pile.push(foot.clone().add(V(Math.cos(a) * r - 0.12, 0.004 + i * 0.0006, Math.sin(a) * r))); } ropes.lay(pile, true, lodR);
  }
  // ---- the clamp: the rappelling rope's belt clip, sling and link, on the rope as high as the sling lets it
  const show = level < 2 && s >= t.start && s < t.end - 0.4 && !(live && !live.clamp), S = belt.kit.sling, far = S.length - S.hookFoot, b = m.bow.getWorldPosition(V()), ahead = V(0, 0, 1).applyQuaternion(m.tab.getWorldQuaternion(Q())), side = V(1, 0, 0).applyQuaternion(m.tab.getWorldQuaternion(Q())); link: { m.link.clip.visible = m.link.hook.visible = m.link.sling.visible = show; if (!show) break link;
    const h = clamp ? clampAt(m, L3, fist, at.y).hook : b.clone().addScaledVector(ahead, 0.02).add(V(0, -far * 0.6, 0)), up = clamp ? h.clone().sub(b).normalize() : V(0, 1, 0).addScaledVector(ahead, 0.1).normalize(), X = V().crossVectors(up, ahead).normalize();
    const basis = new THREE.Matrix4().makeBasis(X, up, V().crossVectors(X, up)), foot = h.clone().addScaledVector(up, S.hookFoot), e = b.clone().sub(foot), D = Math.max(0.03, e.length()), Y = e.clone().multiplyScalar(-1 / D), Z = ahead.clone().addScaledVector(Y, -ahead.dot(Y)).normalize();
    m.link.hook.position.copy(h); m.link.hook.quaternion.setFromRotationMatrix(basis); m.link.sling.position.copy(foot); m.link.sling.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(Y, Z), Y, Z)); m.link.sling.scale.set(1, D / S.length, 1); m.link.sling.morphTargetInfluences![0] = D < S.length ? Math.min(1, 2 * D / Math.PI * Math.sqrt(S.length / D - 1) / S.loose) : 0; void side; }
  // ---- the pane
  if (!live) shatter(holes[0], p.what === 'glass' ? s - t.top - mark('grapple_window_break', 'window_break') : p.what === 'window' ? 1e3 : -1, p.what === 'glass');
  void f; return { name, now, at };
}
/** The pane `broken` seconds after he broke it (below 0: whole). */
function shatter(h: Hole, broken: number, pieces: boolean) {
  h.whole.visible = broken < 0; h.open.visible = broken >= 0;
  shards.forEach((g) => { g.m.visible = pieces && broken >= 0 && broken < 3; if (!g.m.visible) return; const y = g.at.y + g.v.y * broken - 4.9 * broken * broken, land = y < 3.02; g.m.position.set(g.at.x + g.v.x * Math.min(broken, 0.7), Math.max(3.02, y), g.at.z + g.v.z * Math.min(broken, 0.6)).add(V(h.x, h.floor - 3, 0)); g.m.rotation.set(land ? Math.PI / 2 : g.a + g.w * broken, g.a, land ? g.a : g.w * broken * 0.6); });
}

// ---- controls
const opts = (id: string, list: [string, string][], value: string) => { const e = $<HTMLSelectElement>(id); for (const [v, label] of list) e.add(new Option(label, v)); e.value = value; return e; };
const names = packages.filter((p) => p.manifest.id.startsWith('character.') && grapple.kit.wearers[p.manifest.id]).map((p) => p.manifest.id.slice(10));
const what = opts('what', [['window', 'Open window'], ['glass', 'Window with glass'], ['roof', 'Roof'], ['try', 'Try it yourself'], ['wear', 'On the body']], q.get('what') ?? 'window'), who = opts('who', names.map((n) => [n, n.replace('_', ' ')]), q.get('who') ?? 'rugged_operator');
const view = opts('view', [['side', 'From the side'], ['back', 'From behind'], ['close', 'Close, follows'], ['closeback', 'Close from behind'], ['front', 'Along the wall'], ['inside', 'From inside'], ['hands', 'The hands'], ['free', 'Free']], q.get('view') ?? 'side'), speed = $<HTMLInputElement>('speed'), levelSel = $<HTMLSelectElement>('level'); speed.value = q.get('speed') ?? '1'; levelSel.value = q.get('level') ?? 'auto'; $<HTMLInputElement>('stop').checked = q.get('stop') === '1';
let man: Man;
function look(at: THREE.Vector3, p: ReturnType<typeof plan>) {
  const c = V(at.x, at.y + 1.05, at.z - 0.3), y = (p.roof ? 3.6 : 2.7); controls.enabled = view.value === 'free'; if (view.value === 'free') { controls.update(); return; }
  const V2: Record<string, [THREE.Vector3, THREE.Vector3]> = { side: [V(p.x - 7.2, y + 0.4, 5.5), V(p.x, y, 1.0)], back: [V(p.x + 1.8, y + 0.6, 9), V(p.x, y, 0)], close: [c.clone().add(V(-2.6, 0.35, 1.6)), c], closeback: [c.clone().add(V(1.5, 0.6, 2.6)), c], front: q.has('far') ? [c.clone().add(V(-+q.get('far')!, 0, 0)), c] : [V(p.x - 5.6, y, 0.95), V(p.x, y, 0.55)], inside: [V(p.x + 1.9, 4.7, -2.9), V(p.x + 0.3, 3.95, 0)] };
  if (view.value === 'hands') { const bone = q.get('at'), h = bone ? man.socket(bone).getWorldPosition(V()) : man.socket('socket_hand_l').getWorldPosition(V()).lerp(man.socket('socket_hand_r').getWorldPosition(V()), 0.5), a = THREE.MathUtils.degToRad(+(q.get('yaw') ?? -60)); V2.hands = [h.clone().add(V(Math.sin(a), 0.25, Math.cos(a)).multiplyScalar(+(q.get('far') ?? 0.75))), h]; }
  const [a, b] = V2[view.value]; camera.position.copy(a); controls.target.copy(b); camera.lookAt(b);
}
/** The camera behind him, a little to the side; it eases after him. Drag turns it. */
const eye = V(), turnBy = { x: THREE.MathUtils.degToRad(+(q.get('yaw') ?? 20)), y: 0.12 }; if (TRY) { controls.enabled = false; let a: PointerEvent | null = null; renderer.domElement.onpointerdown = (e) => { a = e; }; addEventListener('pointerup', () => { a = null; }); renderer.domElement.onpointermove = (e) => { if (a) { turnBy.x = Math.max(-1.35, Math.min(1.35, turnBy.x - (e.clientX - a.clientX) * 0.005)); turnBy.y = Math.max(-0.5, Math.min(1.1, turnBy.y + (e.clientY - a.clientY) * 0.005)); a = e; } }; renderer.domElement.style.touchAction = 'none'; for (const id of ['view', 'stop']) $(id).parentElement!.hidden = true; }
function follow(at: THREE.Vector3) {
  const c = V(at.x, at.y + 1.15, at.z), far = +(q.get('far') ?? 5.2) * Math.max(1, 1.05 / Math.sqrt(camera.aspect)); if (!eye.y || eye.distanceTo(c) > 6) eye.copy(c); eye.lerp(c, 0.12);
  camera.position.copy(eye).add(V(Math.sin(turnBy.x) * Math.cos(turnBy.y), Math.sin(turnBy.y), Math.cos(turnBy.x) * Math.cos(turnBy.y)).multiplyScalar(far)); camera.position.y = Math.max(0.3, camera.position.y); camera.lookAt(eye);
}
view.onchange = () => { if (view.value === 'free') controls.update(); };
if (still) $('bar').style.display = 'none'; if (q.has('clean')) for (const k of ['pad', 'hint']) $(k).style.display = 'none';
const resize = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }; addEventListener('resize', resize); resize();

/** Try it yourself: what the game does with the clips. Keys: arrows or WASD, E goes in, F pistol, space shoots, R again. */
function tryIt(p: ReturnType<typeof plan>) {
  const held = new Set<string>(), T = p.t, G = 9.81, SIDE = info.get('grapple_side_r')!.sideSpeed!, hop = len('grapple_side_r'), ROOF = info.get('grapple_roof')!.edgeAbove!, IN = info.get('grapple_window')!, el = (id: string) => $<HTMLButtonElement>(id);
  let mode: 'shoot' | 'rope' | 'ease' | 'in' | 'done' = 'shoot', s = 0, L = 0, tilt = 0, turn = 0, climb = 0, wUp = 0, wSide = 0, step = 0, idle = 0, gun: 'away' | 'draw' | 'out' | 'stow' = 'away', g = 0, aims: Record<string, number> = { r: 1, up: 0, l: 0, down: 0 }, aim = 'r', kick = 0, hole: Hole | null = null, clip = '', now = 0, from = { at: V(), tilt: 0 }, broke = -1, wait: '' | 'go' = '', asked = 0, hint = '';
  const goal = V(), live: Live = { tilt: 0, at: V(), mix: [], name: '', now: 0, pistol: false, line: 1, clamp: true, kick: 0 };
  const ready = () => { mode = 'rope'; L = p.edge.y; tilt = turn = climb = wUp = wSide = 0; gun = 'away'; hole = null; broke = -1; for (const h of holes) { h.gone = false; shatter(h, -1, true); } };
  const root = () => V(p.x + L * Math.sin(tilt), p.edge.y - L * Math.cos(tilt), 0);
  /** The window within reach, or the roof. */
  const reach = (): { hole: Hole | null; at: THREE.Vector3 } | null => { const a = root(); for (const h of holes) { const to = V(h.x + IN.windowLeft!, h.floor + 1.012 - IN.sillAbove!, 0); if (Math.abs(to.x - a.x) < 0.5 && Math.abs(to.y - a.y) < 0.55) return { hole: h, at: to }; } return L < ROOF + 0.35 && Math.abs(tilt) < 0.2 ? { hole: null, at: V(p.x, p.edge.y - ROOF, 0) } : null; };
  const go = () => { if (mode !== 'rope') return; if (gun !== 'away') { wait = 'go'; if (gun === 'out') { gun = 'stow'; g = 0; } return; } const r = reach(); if (!r) { asked = 0.7; return; } asked = 0; hole = r.hole; goal.copy(r.at); from = { at: root(), tilt }; mode = 'ease'; now = 0; clip = !hole ? 'grapple_roof' : hole.gone ? 'grapple_window' : 'grapple_window_break'; };
  const pistol = () => { if (mode !== 'rope') return; if (gun === 'away') { gun = 'draw'; g = 0; aim = 'r'; aims = { r: 1, up: 0, l: 0, down: 0 }; } else if (gun === 'out') { gun = 'stow'; g = 0; } };
  const press = (k: string) => { if (k === 'go') go(); else if (k === 'pistol') pistol(); else if (k === 'fire') { if (gun === 'out') kick = 1; } else if (k === 'again') { if (mode === 'shoot') s = T.climb; ready(); } else held.add(k); };
  const KEYS: Record<string, string> = { ArrowLeft: 'left', a: 'left', ArrowRight: 'right', d: 'right', ArrowUp: 'up', w: 'up', ArrowDown: 'down', s: 'down', e: 'go', Enter: 'go', f: 'pistol', ' ': 'fire', r: 'again' }, key = (e: KeyboardEvent) => KEYS[e.key.length === 1 ? e.key.toLowerCase() : e.key];
  addEventListener('keydown', (e) => { const k = key(e); if (k) { e.preventDefault(); if (!e.repeat) press(k); } }); addEventListener('keyup', (e) => { const k = key(e); if (k) held.delete(k); }); addEventListener('blur', () => held.clear());
  $('pad').hidden = false; document.body.classList.add('try'); for (const b of Array.from(document.querySelectorAll<HTMLButtonElement>('#pad button'))) { const k = b.dataset.k!; b.onpointerdown = (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); press(k); }; b.onpointerup = b.onpointercancel = () => held.delete(k); b.oncontextmenu = (e) => e.preventDefault(); }
  if (q.has('hang')) { ready(); s = T.climb; }
  let script = (q.get('play') ?? '').split(',').filter(Boolean).map((x) => x.split(':'));                    // play=right:1.2,go:0.5: hold these keys for so long, for tests
  const near = (v: number, to: number, d: number, tau: number) => v + (to - v) * (1 - Math.exp(-d / tau));
  const tick = (d: number): { live?: Live; s: number } => {
    if (broke >= 0 && hole) { broke += d; shatter(hole, broke, true); }
    el('go').disabled = !(mode === 'rope' && reach()); el('pistol').textContent = gun === 'away' ? 'Pistol' : 'Put away'; el('fire').disabled = gun !== 'out'; el('again').textContent = mode === 'shoot' ? 'Skip' : 'Again';
    hint = mode === 'shoot' ? 'He shoots the hook on to the roof' : gun === 'out' ? 'The arrows aim' : mode === 'rope' && reach() ? (reach()!.hole ? 'He can go in here' : 'He can go on to the roof') : mode === 'rope' ? 'Up and down climb, left and right run along the wall' : mode === 'done' ? 'Again: back on the rope' : ''; $('hint').textContent = hint;
    if (mode === 'shoot') { s += d * 1.3; if (s < T.climb) return { s }; ready(); }
    kick = near(kick, 0, d, 0.07); live.kick = kick * 0.05; live.line = 1; live.clamp = true; live.pistol = false;
    if (mode === 'rope') {
      if (asked > 0) { asked -= d; if (reach()) go(); }                            // pressed just before he gets there
      const armed = gun !== 'away', dx = armed ? 0 : +held.has('right') - +held.has('left'), dy = armed ? 0 : +held.has('up') - +held.has('down'), v = L * turn;
      // ---- the swing: gravity pulls him back under the edge, his legs push him along the wall
      const push = dx ? Math.min(3.6, Math.max(-3.6, 7 * (dx * 1.5 - v))) : -(armed ? 3 : 1.1) * v; turn += (-G * Math.sin(tilt) + push) / Math.max(1, L - 1.05) * d; tilt += turn * d; if (!dx && Math.abs(tilt) < 0.004 && Math.abs(turn) < 0.01) { tilt *= 0.9; turn *= 0.9; }
      const L0 = L; L = Math.max(ROOF, Math.min(p.edge.y / Math.cos(tilt), L - dy * SPEED * d)); climb += (L0 - L) / SPEED; if (dy > 0 && L <= ROOF + 1e-3 && Math.abs(tilt) < 0.2) go();
      const run = Math.min(1, Math.max(0, (Math.abs(v) - 0.12) / 0.45)); wSide = near(wSide, run, d, 0.1); wUp = near(wUp, dy && Math.abs(L - L0) > 1e-5 ? 1 : 0, d, 0.09); step += v * d / Math.abs(SIDE) / hop; idle += d;
      const up = wUp * (1 - wSide), side = v > 0 ? 'grapple_side_r' : 'grapple_side_l', phase = v > 0 ? step : -step, rest = 1 - up - wSide;
      live.mix = [[CLIMB, climb, up], [side, phase * hop, wSide], ['grapple_hang', idle, rest]]; live.name = up > 0.5 ? CLIMB : wSide > 0.5 ? side : 'grapple_hang'; live.now = idle;
      if (armed) {
        g += d; const n = gun === 'draw' ? 'grapple_pistol_draw' : 'grapple_pistol_stow';
        if (gun === 'out') { for (const k of ['up', 'down']) if (held.has(k)) aim = k; if (held.has('left')) aim = 'l'; if (held.has('right')) aim = 'r'; for (const k in aims) aims[k] = near(aims[k], +(k === aim), d, 0.13); const sum = Object.values(aims).reduce((a, b) => a + b, 0); live.mix = Object.entries(aims).map(([k, w]) => [`grapple_aim_${k}`, idle, w / sum] as [string, number, number]); live.name = `grapple_aim_${aim}`; live.pistol = true; }
        else {
          const k = ease(g / 0.15), a = gun === 'stow' ? Object.entries(aims).map(([x, w]) => [`grapple_aim_${x}`, idle, w * (1 - k)] as [string, number, number]) : [['grapple_hang', idle, 1 - k] as [string, number, number]]; live.mix = [...a, [n, g, 1 - a.reduce((x, y) => x + y[2], 0)]]; live.name = n; live.now = g; live.pistol = gun === 'draw' ? g >= mark(n, 'attach_hand') : g < mark(n, 'attach_stow');
          if (g >= len(n)) { gun = gun === 'draw' ? 'out' : 'away'; if (gun === 'away' && wait) { wait = ''; go(); } }
        }
      }
      live.at.copy(root()); live.tilt = tilt;
    } else if (mode === 'ease') {                                  // the rope still, his body upright, at the place the clip starts from
      now += d; const k = ease(now / 0.35); live.at.copy(from.at).lerp(goal, k); live.tilt = Math.atan2(live.at.x - p.x, p.edge.y - live.at.y); live.mix = [['grapple_hang', idle, 1 - k], [clip, 0, k]]; live.name = clip; live.now = 0; if (now >= 0.35) { mode = 'in'; now = 0; }
    } else {
      now += d; const n = len(clip), K = info.get(clip)!.rootPath!.keys, u = Math.min(now, n); let i = 1; while (i < K.length - 1 && K[i][0] < u) i++; const k = Math.min(1, Math.max(0, (u - K[i - 1][0]) / (K[i][0] - K[i - 1][0]))), a = K[i - 1].map((v, j) => v + (K[i][j] - v) * k);
      live.at.set(goal.x - a[2], goal.y + a[3], -a[1]); live.tilt = 0; live.line = 1 - ease((now - 0.45) / 0.35); live.clamp = now < 0.6; live.mix = now < n ? [[clip, now, 1]] : [['crouch_idle', now - n, 1]]; live.name = clip; live.now = u;
      if (hole && !hole.gone && now >= mark('grapple_window_break', 'window_break')) { hole.gone = true; broke = 0; } if (now > n) mode = 'done';
    }
    return { live, s: T.climb };
  };
  return (d: number) => {
    if (!still) return tick(d);
    for (const [k, t] of script) { if (k !== 'wait') press(k); for (let i = 0; i < Math.round(+t * 60); i++) tick(1 / 60); held.delete(k); } script = []; $('hint').dataset.state = JSON.stringify({ mode, tilt: +THREE.MathUtils.radToDeg(tilt).toFixed(1), speed: +(L * turn).toFixed(2), x: +root().x.toFixed(2), y: +root().y.toFixed(2), clip: live.name }); return tick(0);
  };
}

if (what.value === 'wear') {
  house.visible = false; shards.forEach((g) => { g.m.visible = false; }); const clip = q.get('clip') ?? 'idle', yaw = THREE.MathUtils.degToRad(+(q.get('yaw') ?? 60)), dx = +(q.get('gap') ?? 1.15), men = await Promise.all(names.map(soldier));
  men.forEach((m, i) => { m.root.position.set((i - (men.length - 1) / 2) * dx, 0, 0); m.root.rotation.y = yaw; m.pose([[clip, +(q.get('t') ?? 0), 1]]); m.root.updateWorldMatrix(true, true); m.link.hook.visible = m.link.sling.visible = m.link.clip.visible = false; m.guns.forEach((g, l) => { g.visible = l === 0; }); m.hooks.forEach((h, l) => { h.visible = l === 0; h.position.copy(m.tool.localToWorld(V().fromArray(grapple.kit.hookLoaded))); h.quaternion.copy(m.tool.getWorldQuaternion(Q())); }); });
  controls.target.set(0, 0.9, 0); camera.position.set(0, 1.3, +(q.get('far') ?? 13)); controls.update(); $('info').textContent = names.join('  ·  '); what.onchange = () => { location.search = `?what=${what.value}`; };
  renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); document.body.dataset.ready = '1'; });
} else {
  man = await soldier(who.value); let p = plan(), steer = TRY ? tryIt(p) : null, clock = 0, last = performance.now();
  who.onchange = async () => { const next = await soldier(who.value); scene.remove(man.root, ...man.hooks, man.link.hook, man.link.sling); man = next; clock = 0; };
  what.onchange = () => { if (TRY || what.value === 'wear' || what.value === 'try') { location.search = '?what=' + what.value; return; } p = plan(); clock = 0; }; $<HTMLInputElement>('stop').onchange = () => { p = plan(); clock = 0; };
  const at0 = q.get('from') ? p.t[q.get('from')!] : 0;                       // from=top&t=0.5: half a second after a step of the plan begins
  const frame = () => {
    const n = performance.now(), d = Math.min(0.05, (n - last) / 1000); last = n; clock = still ? at0 + +(q.get('t') ?? 0) : (clock + d * +speed.value) % p.t.total;
    const dist = camera.position.distanceTo(man.root.position.clone().add(V(0, 1, 0))), share = 1.85 / (2 * dist * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))), level = levelSel.value === 'auto' ? (share > 0.35 ? 0 : share > 0.14 ? 1 : 2) : +levelSel.value;
    const free = steer?.(still ? 0 : d * +speed.value); ropes.begin(); const r = set(man, p, free ? free.s : clock, level, free?.live); ropes.end(); if (steer) follow(r.at); else look(r.at, p); renderer.render(scene, camera);
    $('info').textContent = `${r.name}  ${r.now.toFixed(2)} s   level ${level}   ${(renderer.info.render.triangles / 1000).toFixed(0)} k triangles, ${renderer.info.render.calls} draws`; document.body.dataset.ready = '1'; (window as unknown as { plan: unknown }).plan = p.t;
  };
  renderer.setAnimationLoop(frame);
}
