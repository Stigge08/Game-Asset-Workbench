/**
 * Down the ropes from the transport helicopter, from the packages the game gets. Reference for integrators (docs/asset-contract.md, section 14).
 *
 *   /rappel.html?view=side|door|ground|follow|close|under&who=mixed|rugged_operator|…&height=12&t=1.2&level=auto&still=1&speed=0.5
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { animationPackageOf, packages } from './packages';

interface Level { level: number; node: string; screenHeightMin?: number }
interface Kit {
  files: { model: string; textures: Record<'colour' | 'normal' | 'orm', string> };
  parts: Record<'rope' | 'short' | 'top' | 'end' | 'coil' | 'hook' | 'sling' | 'clip', Level[]>;
  rope: { radius: number; length: number; piece: number; short: number; start: number };
  sling: { length: number; loose: number; hookFoot: number; clipBow: number[] };
  wearers: Record<string, { clip: { bone: string; position: number[]; quaternion: number[] } }>;
}
interface RopeClip { name: string; loop?: boolean; markers?: { name: string; time: number }[]; rootPath?: { keys: number[][] }; ropeGrip?: Record<'l' | 'r', [number, number, number]>; ropeAhead?: number }
const pkg = packages.find((p) => p.manifest.id === 'equipment.rappel_rope_generic')!, kit = pkg.manifest as unknown as Kit;
const files = import.meta.glob('../../art/equipment/rappel_rope_generic/export/textures/*.ktx2', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;
const q = new URLSearchParams(location.search), $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T, still = q.has('still'), V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled = true;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xa9bccd); scene.fog = new THREE.Fog(0xa9bccd, 120, 700);
scene.add(new THREE.HemisphereLight(0xdfe8f2, 0x8a8068, 2.4));
const sun = new THREE.DirectionalLight(0xfff3e0, 3.4); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 16, bottom: -16, near: 1, far: 70 }); scene.add(sun, sun.target);
const ground = new THREE.Mesh(new THREE.CircleGeometry(300, 48).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x7d7355, roughness: 1 })); ground.receiveShadow = true; scene.add(ground);
const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 1500), controls = new OrbitControls(camera, renderer.domElement);
const ktx = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer), loader = new GLTFLoader().setKTX2Loader(ktx).setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, ReturnType<typeof loader.loadAsync>>(), load = (u: string) => cache.get(u) ?? (cache.set(u, loader.loadAsync(u)), cache.get(u)!);
const idOf = (kind: string, name: string) => packages.find((p) => p.manifest.id === `${kind}.${name}`)!;

// ---- the kit: one material for everything
const tex = async (f: string, colour = false) => { const t = await ktx.loadAsync(files[`../../art/equipment/rappel_rope_generic/export/${f}`]); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (colour) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; };
const [map, normalMap, orm] = await Promise.all([tex(kit.files.textures.colour, true), tex(kit.files.textures.normal), tex(kit.files.textures.orm)]);
const material = new THREE.MeshStandardMaterial({ map, normalMap, roughnessMap: orm, metalnessMap: orm, metalness: 1, roughness: 1, vertexColors: true });
const model = (await load(pkg.url(kit.files.model)!)).scene;
type Part = keyof Kit['parts'];
const mesh = (part: Part, level: number) => { const s = model.getObjectByName(kit.parts[part][Math.min(level, kit.parts[part].length - 1)].node) as THREE.Mesh, m = new THREE.Mesh(s.geometry, material); m.morphTargetInfluences = s.morphTargetInfluences?.slice(); m.morphTargetDictionary = s.morphTargetDictionary; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m; };

/** Every rope of the scene in at most one draw for each level and length of piece. */
class Ropes {
  private sets = (['rope', 'short'] as const).map((part) => kit.parts[part].map((l) => { const m = new THREE.InstancedMesh((model.getObjectByName(l.node) as THREE.Mesh).geometry, material, part === 'rope' ? 260 : 400); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m; }));
  private n = [[0, 0, 0], [0, 0, 0]];
  begin() { this.n = [[0, 0, 0], [0, 0, 0]]; }
  /** Pieces from the first to the last of these points, each stretched a little so that they come out even. */
  lay(line: THREE.Vector3[], short: boolean, level: number) {
    const size = short ? kit.rope.short : kit.rope.piece, run = [0], s = +short, up = V(0, 1, 0);
    for (let i = 1; i < line.length; i++) run.push(run[i - 1] + line[i].distanceTo(line[i - 1]));
    const total = run[run.length - 1]; if (total < 1e-3) return;
    const on = (d: number) => { let k = 1; while (k < run.length - 1 && run[k] < d) k++; return line[k - 1].clone().lerp(line[k], (d - run[k - 1]) / Math.max(1e-6, run[k] - run[k - 1])); };
    const count = Math.max(1, Math.round(total / size));
    for (let i = 0, a = on(0); i < count; i++) {
      const b = on(total * (i + 1) / count), d = a.clone().sub(b), l = d.length();
      this.sets[s][level].setMatrixAt(this.n[s][level]++, new THREE.Matrix4().compose(a, new THREE.Quaternion().setFromUnitVectors(up, d.divideScalar(l)), V(1, l / size, 1))); a = b;
    }
  }
  end() { this.sets.forEach((x, s) => x.forEach((m, l) => { m.count = this.n[s][l]; m.visible = m.count > 0; m.instanceMatrix.needsUpdate = true; })); }
}
const ropes = new Ropes();
const bezier = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, n = 14) => new THREE.CubicBezierCurve3(a, b, c, d).getPoints(n);

// ---- the helicopter
const heli = idOf('vehicle', 'transport_heli_generic'), ship = (await load(heli.url(heli.manifest.files.lods![0].file)!)).scene;
ship.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; if (/blur/.test(m.name)) m.visible = false; } });
const v = (heli.manifest as unknown as { vehicle: { slides: { bone: string; axis: number[]; max: number }[]; rotors: { bone: string; axis: number[]; blur?: string }[] } }).vehicle;
for (const s of v.slides) ship.getObjectByName(s.bone)!.position.addScaledVector(V(...(s.axis as [number, number, number])), s.max);
scene.add(ship);

// ---- a man on his rope
const anim = animationPackageOf(idOf('character', 'rugged_operator').manifest)!, clipInfo = new Map((anim.manifest.clips as unknown as RopeClip[]).map((c) => [c.name, c]));
const clips = (await load(anim.url(anim.manifest.files.animations!)!)).animations, lengthOf = (n: string) => clips.find((c) => c.name === n)!.duration, mark = (c: string, n: string) => clipInfo.get(c)!.markers!.find((m) => m.name === n)!.time;
const AHEAD = clipInfo.get('rappel_land')!.ropeAhead ?? 0.29, PATH = clipInfo.get('rappel_hook')!.rootPath!.keys, TOUCH = mark('rappel_land', 'foot_l_down'), FAST = 7, SOFT = 1.6;
const path = (t: number) => { let i = 1; while (i < PATH.length - 1 && PATH[i][0] < t) i++; const [a, b] = [PATH[i - 1], PATH[i]], w = Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); return a.map((x, k) => x + (b[k] - x) * w); };

async function soldier(who: string, station: string) {
  const c = idOf('character', who), root = new THREE.Group(), body = SkeletonUtils.clone((await load(c.url(c.manifest.files.lods![0].file)!)).scene);
  for (const n of c.manifest.defaultHidden ?? []) { const o = body.getObjectByName(n); if (o) o.visible = false; }
  body.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; } });
  root.add(body); scene.add(root);
  const gun = async (id: string, socket: string) => { const g = idOf('weapon', id), o = (await load(g.url(g.manifest.files.model)!)).scene.clone(true); o.traverse((x) => { x.castShadow = true; }); body.getObjectByName(socket)?.add(o); return o; };
  const rifle = await gun('rifle_generic', 'socket_back'); await gun('launcher_generic', 'socket_back_heavy');
  const kits = [0, 1].map((l) => { const g = { hook: mesh('hook', l), sling: mesh('sling', l), clip: mesh('clip', l) }; scene.add(g.hook, g.sling); return g; });
  const at = kit.wearers[`character.${who}`].clip, pelvis = body.getObjectByName(at.bone)!, tab = new THREE.Group(), bowAt = new THREE.Object3D();
  tab.position.fromArray(at.position); tab.quaternion.fromArray(at.quaternion); bowAt.position.fromArray(kit.sling.clipBow); tab.add(bowAt, ...kits.map((k) => k.clip)); pelvis.add(tab);
  const tops = [0, 1].map((l) => mesh('top', l)), ends = [0, 1].map((l) => mesh('end', l)); scene.add(...tops, ...ends);
  const mixer = new THREE.AnimationMixer(body), actions = new Map(clips.map((k) => [k.name, mixer.clipAction(k)]));
  const eye = ship.getObjectByName(`socket_rope_${station}`)!, stand = ship.getObjectByName(`stand_rope_${station}`)!, yaw = station[0] === 'l' ? Math.PI / 2 : -Math.PI / 2;
  const fist = (s: 'l' | 'r') => body.getObjectByName(`socket_hand_${s}`)!, w = (o: THREE.Object3D) => o.getWorldPosition(V()), HOLD = clipInfo.get('rappel_slide')!.ropeGrip!, held = (s: 'l' | 'r') => fist(s).localToWorld(V(...HOLD[s]));
  let away = 0;                                                             // how far the free rope is pushed to the side after he let go

  /** Seconds the whole way takes from this height of the sill. */
  const hookT = PATH[PATH.length - 1][0], [endF, , endUp] = PATH[PATH.length - 1].slice(1), v0 = -(PATH[PATH.length - 1][3] - PATH[PATH.length - 2][3]) / (PATH[PATH.length - 1][0] - PATH[PATH.length - 2][0]), brake = (FAST + SOFT) / 2 * TOUCH;
  void endF;
  const plan = (h: number) => {
    const fall = h + endUp - brake, gain = (FAST * FAST - v0 * v0) / (2 * 9), ta = gain < fall ? (FAST - v0) / 9 : (Math.sqrt(v0 * v0 + 18 * Math.max(0, fall)) - v0) / 9, slide = ta + Math.max(0, fall - gain) / FAST;
    return { slide, down: (s: number) => s < ta ? v0 * s + 4.5 * s * s : v0 * ta + 4.5 * ta * ta + FAST * (s - ta), total: hookT + slide + lengthOf('rappel_land') };
  };
  const pose = (list: [string, number, number][]) => { actions.forEach((a) => { a.enabled = false; }); for (const [n, t, k] of list) { const a = actions.get(n)!; if (k <= 0) continue; a.enabled = true; a.paused = true; a.time = clipInfo.get(n)?.loop ? t % a.getClip().duration : Math.min(t, a.getClip().duration - 1e-4); a.setEffectiveWeight(k); a.play(); } mixer.update(0); };
  return { root, plan, body,
    /** Everything at t seconds after he starts to hook on; before that he stands in the door. */
    set(t: number, level: number) {
      const o = w(stand), h = o.y, p = plan(h), out = V(0, 0, 1).applyAxisAngle(V(0, 1, 0), yaw), left = V(1, 0, 0).applyAxisAngle(V(0, 1, 0), yaw), tl = t - hookT - p.slide;
      let name = 'rappel_hook', at_ = t, turn = 0, f = 0, l = 0, y = h;
      if (t < 0) { name = 'idle'; at_ = t + 100; pose([['idle', t + 100, 1]]); }
      else if (t < hookT) { const k = path(t); [f, l, y, turn] = [k[1], k[2], h + k[3], k[4]]; pose([[name, t, 1]]); }
      else {
        // he swung out from the door; the rope brings him back under its eye on the way down
        const s = Math.min(1, (t - hookT) / 0.9), home = STAND + AHEAD; f = home + (PATH[PATH.length - 1][1] - home) * (1 - s * s * (3 - 2 * s)); turn = -180;
        if (tl < 0) { name = 'rappel_slide'; at_ = t - hookT; y = h + endUp - p.down(t - hookT); pose([[name, at_, 1]]); }
        else { name = 'rappel_land'; at_ = tl; y = tl < TOUCH ? brake - FAST * tl + (FAST - SOFT) / TOUCH * tl * tl / 2 : 0; const L = lengthOf(name); pose(tl < L ? [[name, tl, 1]] : [['ready_medium', tl - L, 1]]); }
      }
      root.position.copy(o).addScaledVector(out, f).addScaledVector(left, l); root.position.y = y; root.rotation.y = yaw + turn * Math.PI / 180;
      root.updateWorldMatrix(true, true);
      const inHand = name === 'rappel_land' && at_ >= mark('rappel_land', 'gun_in_hand'), holder = body.getObjectByName(inHand ? 'socket_hand_r' : 'socket_back')!; if (rifle.parent !== holder) holder.add(rifle);
      // ---- the rope: from the eye through the guide hand to the hook, round the hip to the brake hand, and down (section 14)
      const E = w(eye), bow = w(bowAt), on = name === 'rappel_slide' || (name === 'rappel_hook' && at_ >= mark(name, 'hook_on')) || (name === 'rappel_land' && at_ < mark(name, 'hands_off'));
      const pq = pelvis.getWorldQuaternion(new THREE.Quaternion()).multiply(tab.quaternion), ahead = V(0, 0, 1).applyQuaternion(pq), side = V(1, 0, 0).applyQuaternion(pq);
      const far = kit.sling.length - kit.sling.hookFoot, ropeUp = name === 'rappel_hook' ? E.clone().sub(bow).normalize() : V(0, 1, 0), dir = ropeUp.multiplyScalar(0.32).add(ahead).normalize(), L = held('l'), R = held('r'), lod = Math.min(level, 1);
      const thumb = (s: 'l' | 'r') => { const m = fist(s).matrixWorld.elements; return V(m[4], m[5], m[6]).normalize(); };
      let hook = bow.clone().addScaledVector(dir, far), up = dir;
      if (!on && (name === 'rappel_hook' || name === 'idle')) { up = thumb('r'); hook = w(fist('r')).addScaledVector(up, 0.055); }
      else if (!on) { up = V(0, 1, 0).addScaledVector(ahead, 0.1).normalize(); hook = bow.clone().addScaledVector(up, -far * 0.6).addScaledVector(ahead, 0.02); }
      const start = -kit.rope.start; let first: THREE.Vector3;
      const longDown = (from: THREE.Vector3) => { const len = Math.min(from.y - 0.02, kit.rope.length - Math.max(0, E.y - from.y)), low = V(from.x, from.y - len, from.z); if (len > 0) ropes.lay([from, low], false, level); return low; };
      let low: THREE.Vector3;
      if (on) {
        const guided = name !== 'rappel_hook' || at_ > mark(name, 'feet_off') - 0.25; first = guided ? L : hook;
        const top = E.clone().addScaledVector(first.clone().sub(E).normalize(), start);
        ropes.lay([top, first], false, level); if (guided) ropes.lay([L, hook], true, level);
        const T = thumb('r'), below = R.clone().add(V(0, -0.5, 0)).addScaledVector(ahead, -0.02);
        ropes.lay(bezier(hook, hook.clone().addScaledVector(side, -0.084).add(V(0, -0.12, 0)), R.clone().addScaledVector(T, 0.15).addScaledVector(side, -0.10), R), true, level);
        ropes.lay(bezier(R, R.clone().addScaledVector(T, -0.14), below.clone().add(V(0, 0.22, 0)), below), true, level); low = below.y > 0.3 ? longDown(below) : below; away = 0;
      } else {
        away = name === 'rappel_land' ? Math.min(0.5, Math.max(0, at_ - mark('rappel_land', 'hands_off')) * 0.9) : 0;           // the free rope swings clear of him
        const foot = E.clone().addScaledVector(side, away); foot.y = 0.02; if (E.y > kit.rope.length) foot.y = E.y - kit.rope.length; first = foot;
        ropes.lay([E.clone().addScaledVector(foot.clone().sub(E).normalize(), start), foot], false, level); low = foot;
      }
      tops.forEach((m, i) => { m.visible = i === lod; m.position.copy(E); m.quaternion.setFromUnitVectors(V(0, 1, 0), E.clone().sub(first).normalize()); m.quaternion.multiply(new THREE.Quaternion()); });
      ends.forEach((m, i) => { m.visible = i === lod; m.position.copy(low); m.quaternion.identity(); if (low.y < 0.35) { m.position.y = 0.05; m.rotation.set(Math.PI / 2 * 0.98, 0, 0.6); } });
      // ---- hook and sling: the strap goes slack by its own length
      const gone = inHand || (name === 'rappel_land' && at_ > lengthOf(name)); kits.forEach((k, i) => { k.hook.visible = k.sling.visible = k.clip.visible = i === lod && level < 2 && !gone; });
      const X = new THREE.Vector3().crossVectors(up, ahead); if (X.lengthSq() < 1e-4) X.copy(side); X.normalize();
      const basis = new THREE.Matrix4().makeBasis(X, up, new THREE.Vector3().crossVectors(X, up)), foot = hook.clone().addScaledVector(up, kit.sling.hookFoot), d = bow.clone().sub(foot), D = Math.max(0.03, d.length()), S = kit.sling.length;
      const Y = d.clone().multiplyScalar(-1 / D), Z = ahead.clone().addScaledVector(Y, -ahead.dot(Y)).normalize(), slack = D < S ? 2 * D / Math.PI * Math.sqrt(S / D - 1) : 0;
      for (const k of kits) { k.hook.position.copy(hook); k.hook.quaternion.setFromRotationMatrix(basis); k.sling.position.copy(foot); k.sling.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(Y, Z), Y, Z)); k.sling.scale.set(1, D / S, 1); k.sling.morphTargetInfluences![0] = Math.min(1, slack / kit.sling.loose); }
      return name;
    },
    remove() { root.removeFromParent(); for (const o of [...tops, ...ends, ...kits.flatMap((k) => [k.hook, k.sling])]) o.removeFromParent(); } };
}
const STAND = 0.5;                                                          // m, from the standing place out to the rope
type Soldier = Awaited<ReturnType<typeof soldier>>;

// ---- controls
const names = Object.keys(kit.wearers).map((n) => n.split('.')[1]);
const fill = (id: string, list: string[], value: string) => { const s = $<HTMLSelectElement>(id); for (const n of list) s.append(new Option(n, n)); s.value = q.get(id) ?? value; s.onchange = () => { q.set(id, s.value); history.replaceState(null, '', `?${q}`); if (id === 'who') void rebuild(); else place(); }; };
fill('view', ['side', 'door', 'ground', 'follow', 'close', 'under'], 'side'); fill('who', ['mixed', ...names], 'mixed');
$<HTMLInputElement>('height').value = q.get('height') ?? '12'; $<HTMLInputElement>('speed').value = q.get('speed') ?? '1'; $<HTMLSelectElement>('level').value = q.get('level') ?? 'auto';
const view = () => $<HTMLSelectElement>('view').value, height = () => +$<HTMLInputElement>('height').value;
function place() {
  const h = height(), set = (p: number[], t: number[], fov: number) => { camera.position.set(p[0], p[1], p[2]); controls.target.set(t[0], t[1], t[2]); camera.fov = fov; camera.updateProjectionMatrix(); };
  ship.position.set(0, h, 0); ship.updateWorldMatrix(true, true); sun.position.set(14, h + 14, 14); sun.target.position.set(1, h * 0.5, 1);
  if (view() === 'side') set([h * 0.75 + 9, h * 0.55, 9], [1.5, h * 0.55, 1], 48); else if (view() === 'door') set([-0.55, h + 2.25, 1.0], [2.3, h + 0.9, 1.2], 70); else if (view() === 'ground') set([6.5, 1.7, 6], [1.9, h * 0.32, 1.2], 62); else if (view() === 'under') set([3.2, 1.2, 4.2], [1.6, h, 1.2], 60);
  else { controls.target.set(2.1, h + 1.2, 0.65); camera.position.copy(controls.target).add(view() === 'follow' ? V(2.4, 0.5, 3.4) : V(0.9, 0.5, 1.9)); camera.fov = 40; camera.updateProjectionMatrix(); }
  controls.update();
}
$('height').oninput = () => { q.set('height', $<HTMLInputElement>('height').value); place(); };
let men: Soldier[] = [], run = 0;
async function rebuild() {
  const mine = ++run, who = $<HTMLSelectElement>('who').value, made: Soldier[] = [];
  for (const [i, s] of ['l1', 'l2', 'r1', 'r2'].entries()) made.push(await soldier(who === 'mixed' ? names[(i + names.indexOf('rugged_operator')) % names.length] : who, s));
  if (mine !== run) { made.forEach((m) => m.remove()); return; }
  men.forEach((m) => m.remove()); men = made;
}
if (still) $('bar').style.display = 'none';
const size = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }; addEventListener('resize', size); size(); place();
const LATE = [0, 0.7, 0.35, 1.05];                                          // s: the four do not jump in the same moment
let clock = 0, last = performance.now(), frames = 0, shown = 0, fps = 0; const was = V();
renderer.setAnimationLoop((now) => {
  const dt = Math.min(0.1, (now - last) / 1000) * +$<HTMLInputElement>('speed').value; last = now;
  if (!men.length) return;
  const round = men[0].plan(height() + 0.72).total + LATE[3] + 2.2; clock = q.has('t') ? +q.get('t')! : (clock + dt) % round;
  for (const r of v.rotors) { const o = ship.getObjectByName(r.bone)!; o.rotation.y = r.axis[1] * now / 1000 * 25.1 * (still ? 0 : 1); }
  ropes.begin();
  const level = $<HTMLSelectElement>('level').value, used: string[] = [];
  men.forEach((m, i) => {
    const d = camera.position.distanceTo(m.root.position), share = 1.85 / (2 * Math.max(0.1, d) * Math.tan(camera.fov * Math.PI / 360)), l = level === 'auto' ? kit.parts.rope.findIndex((x) => x.screenHeightMin === undefined || share >= x.screenHeightMin) : +level;
    used.push(`${m.set(clock - (q.has('t') ? 0 : 0.4) - LATE[i], l)} (${l})`);
  });
  ropes.end();
  if (view() === 'follow' || view() === 'close') { const p = men[0].root.position.clone().add(V(0, 1.15, 0)); if (was.lengthSq()) camera.position.add(p.clone().sub(controls.target)); else camera.position.add(p.clone().sub(controls.target)); controls.target.copy(p); was.copy(p); }
  controls.update(); renderer.render(scene, camera); frames++; if (now - shown > 500) { fps = frames * 1000 / (now - shown); shown = now; frames = 0; }
  $('info').textContent = `${renderer.info.render.triangles.toLocaleString('en')} triangles with shadows · ${renderer.info.render.calls} draw calls · ${fps.toFixed(0)} fps\n${used.join(' · ')}`;
  document.body.dataset.ready = '1';
});
void rebuild();
