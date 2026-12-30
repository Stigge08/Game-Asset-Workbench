/**
 * Down the ropes from the transport helicopter, from the packages the game gets. Reference for integrators (docs/asset-contract.md, section 14).
 *
 *   /rappel.html?what=ground|shoot|letgo|shot&view=side|door|ground|follow|close|under&who=mixed|rugged_operator|…&height=12&t=1.2&level=auto&still=1&speed=0.5
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { animationPackageOf, clipUrls, packages } from './packages';

interface Level { level: number; node: string; screenHeightMin?: number }
interface Kit {
  files: { model: string; textures: Record<'colour' | 'normal' | 'orm', string> };
  parts: Record<'rope' | 'short' | 'top' | 'end' | 'coil' | 'hook' | 'sling' | 'clip', Level[]>;
  rope: { radius: number; length: number; piece: number; short: number; start: number };
  sling: { length: number; loose: number; hookFoot: number; clipBow: number[] };
  wearers: Record<string, { clip: { bone: string; position: number[]; quaternion: number[] } }>;
}
interface RopeClip { name: string; loop?: boolean; markers?: { name: string; time: number }[]; rootPath?: { keys: number[][] }; ropeGrip?: Record<'l' | 'r', [number, number, number]>; ropeAhead?: number; ropeLeft?: number; ropePull?: number }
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
  private sets = (['rope', 'short'] as const).map((part) => kit.parts[part].map((l) => { const m = new THREE.InstancedMesh((model.getObjectByName(l.node) as THREE.Mesh).geometry, material, part === 'rope' ? 260 : 800); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m; }));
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
const clips = (await Promise.all(clipUrls(anim).map(load))).flatMap((g) => g.animations), lengthOf = (n: string) => clips.find((c) => c.name === n)!.duration, mark = (c: string, n: string) => clipInfo.get(c)!.markers!.find((m) => m.name === n)!.time;
const AHEAD = clipInfo.get('rappel_land')!.ropeAhead ?? 0.29, PATH = clipInfo.get('rappel_hook')!.rootPath!.keys, TOUCH = mark('rappel_land', 'foot_l_down'), FAST = 7, SOFT = 1.6;
const path = (t: number) => { let i = 1; while (i < PATH.length - 1 && PATH[i][0] < t) i++; const [a, b] = [PATH[i - 1], PATH[i]], w = Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); return a.map((x, k) => x + (b[k] - x) * w); };

type What = 'ground' | 'shoot' | 'letgo' | 'shot';
const what = () => $<HTMLSelectElement>('what').value as What, ease = (x: number) => { const u = Math.min(1, Math.max(0, x)); return u * u * (3 - 2 * u); };
const stopped = mark('rappel_stop', 'stopped'), HANG = clipInfo.get('rappel_hang')!.ropeAhead!, AIM = clipInfo.get('rappel_aim')!, GONE = 1.45;   // GONE: his root's height over the end of the rope when he has stopped
/** What he does with his hands while he hangs: draw, aim, reload, aim, stow. */
const HANDS: [string, number][] = [['draw_medium', lengthOf('draw_medium')], ['aim_medium', 5], ['reload_medium', lengthOf('reload_medium')], ['aim_medium', 2.5], ['stow_medium', lengthOf('stow_medium')]], SHOOT = HANDS.reduce((s, x) => s + x[1], 0);
// Weapon clips over other legs (section 6): the legs from one clip, spine_01 and up from another, and the trunk keeps the direction the weapon clip gave it.
const LOWER = /^(root|pelvis|thigh|calf|foot|ball|helper_glute|helper_knee|socket_holster|socket_tool)/, SPINE: [string, number][] = [['spine_01', 0.3], ['spine_02', 0.35], ['spine_03', 0.35]];
const halves = clips.map((c) => ({ name: c.name, low: new THREE.AnimationClip(c.name + '_low', c.duration, c.tracks.filter((t) => LOWER.test(t.name))), up: new THREE.AnimationClip(c.name + '_up', c.duration, c.tracks.filter((t) => !LOWER.test(t.name) && t.name !== 'spine_01.quaternion')) }));
const quat = (clip: string, bone: string) => { const t = clips.find((c) => c.name === clip)!.tracks.find((x) => x.name === `${bone}.quaternion`); if (!t) return (_: number, rest: THREE.Quaternion) => rest.clone(); const i = new THREE.QuaternionLinearInterpolant(t.times, t.values, 4, new Float32Array(4)); return (s: number, _: THREE.Quaternion) => new THREE.Quaternion().fromArray(i.evaluate(s) as unknown as number[]); };
const trunk = new Map(clips.map((c) => { const a = quat(c.name, 'pelvis'), b = quat(c.name, 'spine_01'); return [c.name, (s: number, rest: THREE.Quaternion[]) => a(s, rest[0]).multiply(b(s, rest[1]))]; }));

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
  const mixer = new THREE.AnimationMixer(body), low = new Map(halves.map((k) => [k.name, mixer.clipAction(k.low)])), upper = new Map(halves.map((k) => [k.name, mixer.clipAction(k.up)]));
  const eye = ship.getObjectByName(`socket_rope_${station}`)!, stand = ship.getObjectByName(`stand_rope_${station}`)!, yaw = station[0] === 'l' ? Math.PI / 2 : -Math.PI / 2;
  const fist = (s: 'l' | 'r') => body.getObjectByName(`socket_hand_${s}`)!, w = (o: THREE.Object3D) => o.getWorldPosition(V()), HOLD = clipInfo.get('rappel_slide')!.ropeGrip!, held = (s: 'l' | 'r') => fist(s).localToWorld(V(...HOLD[s]));
  let away = 0;                                                             // how far the free rope is pushed to the side after he let go

  /** Seconds the whole way takes from this height of the sill. */
  const hookT = PATH[PATH.length - 1][0], [endF, , endUp] = PATH[PATH.length - 1].slice(1), v0 = -(PATH[PATH.length - 1][3] - PATH[PATH.length - 2][3]) / (PATH[PATH.length - 1][0] - PATH[PATH.length - 2][0]), brake = (FAST + SOFT) / 2 * TOUCH;
  void endF;
  const plan = (h: number) => {
    const mode = what(), stopAt = h + (eye.getWorldPosition(V()).y - stand.getWorldPosition(V()).y) - kit.rope.length + GONE, short = FAST * stopped / 2;
    const fall = mode === 'ground' ? h + endUp - brake : mode === 'shot' ? 5 : h + endUp - stopAt - short, gain = (FAST * FAST - v0 * v0) / (2 * 9), ta = gain < fall ? (FAST - v0) / 9 : (Math.sqrt(v0 * v0 + 18 * Math.max(0, fall)) - v0) / 9, slide = ta + Math.max(0, fall - gain) / FAST;
    return { slide, down: (s: number) => s < ta ? v0 * s + 4.5 * s * s : v0 * ta + 4.5 * ta * ta + FAST * (s - ta), stopAt, short, total: hookT + slide + (mode === 'ground' ? lengthOf('rappel_land') : mode === 'shoot' ? lengthOf('rappel_stop') + SHOOT + 2.2 : mode === 'letgo' ? lengthOf('rappel_stop') + 1 + 2.4 : 2.2) };
  };
  const rest = [pelvis.quaternion.clone(), body.getObjectByName('spine_01')!.quaternion.clone()];
  const bent = new Map<THREE.Object3D, THREE.Quaternion>();
  type Mix = [string, number, number][];
  const timeOf = (n: string, t: number) => { const L = lengthOf(n); return clipInfo.get(n)?.loop ? t % L : Math.min(t, L - 1e-4); };
  const pose = (legs: Mix, hands: Mix = legs, pitch = 0) => {
    for (const [set, list] of [[low, legs], [upper, hands]] as const) { set.forEach((a) => { a.enabled = false; }); for (const [n, t, k] of list) { if (k <= 0) continue; const a = set.get(n)!; a.enabled = true; a.paused = true; a.time = timeOf(n, t); a.setEffectiveWeight(k); a.play(); } }
    for (const [b, q] of bent) b.quaternion.copy(q); bent.clear();            // the mixer only writes what has changed, so take last frame's bend away first
    mixer.update(0);
    let q: THREE.Quaternion | null = null, sum = 0; for (const [n, t, k] of hands) { if (k <= 0) continue; const w_ = trunk.get(n)!(timeOf(n, t), rest); sum += k; q = q ? q.slerp(w_, k / sum) : w_; }
    body.getObjectByName('spine_01')!.quaternion.copy(pelvis.quaternion).invert().multiply(q!);
    if (pitch) for (const [n, k] of SPINE) { const b = body.getObjectByName(n)!; bent.set(b, b.quaternion.clone()); b.parent!.updateWorldMatrix(true, false); const x = V(1, 0, 0).applyQuaternion(root.getWorldQuaternion(new THREE.Quaternion())).applyQuaternion(b.parent!.getWorldQuaternion(new THREE.Quaternion()).invert()); b.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(x, -pitch * k)); }
  };
  const fallen = (s: number, v: number) => v * s + 4.5 * s * s;
  return { root, plan, body,
    /** Everything at t seconds after he starts to hook on; before that he stands in the door. */
    set(t: number, level: number) {
      const o = w(stand), h = o.y, p = plan(h), out = V(0, 0, 1).applyAxisAngle(V(0, 1, 0), yaw), left = V(1, 0, 0).applyAxisAngle(V(0, 1, 0), yaw), tl = t - hookT - p.slide;
      const mode = what(); let name = 'rappel_hook', at_ = t, turn = 0, f = 0, l = 0, y = h, ropeAt: number[] | null = null, k = 0, armed = false, push = 0;
      if (t < 0) { name = 'idle'; at_ = t + 100; pose([['idle', t + 100, 1]]); }
      else if (t < hookT) { const k = path(t); [f, l, y, turn] = [k[1], k[2], h + k[3], k[4]]; pose([[name, t, 1]]); }
      else {
        // he swung out from the door; the rope brings him back under its eye on the way down
        const s = Math.min(1, (t - hookT) / 0.9), home = STAND + AHEAD; f = home + (PATH[PATH.length - 1][1] - home) * (1 - s * s * (3 - 2 * s)); turn = -180;
        if (tl < 0) { name = 'rappel_slide'; at_ = t - hookT; y = h + endUp - p.down(t - hookT); pose([[name, at_, 1]]); }
        else if (mode === 'shot') { const fast = Math.min(FAST, v0 + 9 * (t - hookT)); name = 'rappel_shot'; at_ = tl; y = Math.max(-0.75, h + endUp - p.down(p.slide) - fallen(tl, fast)); const a = ease(tl / 0.1); pose([['rappel_slide', t - hookT, 1 - a], [name, tl, a]]); }
        else if (mode !== 'ground') {
          const S = lengthOf('rappel_stop'), th = tl - S; y = p.stopAt + p.short * (1 - Math.min(1, tl / stopped)) ** 2; ropeAt = [AHEAD + (HANG - AHEAD) * ease((tl - 0.5) / 1.1), 0];
          if (th < 0) { name = 'rappel_stop'; at_ = tl; const a = ease(tl / 0.1); pose([['rappel_slide', t - hookT, 1 - a], [name, tl, a]]); }
          else if (mode === 'letgo' && th > 1) {
            const g = th - 1, L = lengthOf('rappel_let_go'), off = mark('rappel_let_go', 'hands_off'); name = 'rappel_let_go'; at_ = g; const K = clipInfo.get(name)!.rootPath?.keys ?? [[0, 0], [1, 0]]; let i = 1; while (i < K.length - 1 && K[i][0] < g) i++; push = g > K[i][0] ? K[i][1] + (g - K[i][0]) * 0.7 * -1 : K[i - 1][1] + (K[i][1] - K[i - 1][1]) * (g - K[i - 1][0]) / (K[i][0] - K[i - 1][0]); y -= g > off ? fallen(g - off, 0) : 0; const a = ease(g / 0.2); pose(g < L ? [['rappel_hang', th, 1 - a], [name, g, a]] : [['skydive_idle', g - L, 1]]);
          } else {
            name = 'rappel_hang'; at_ = th; const s = mode === 'shoot' ? th - 0.6 : -1, end = SHOOT - s; k = s > 0 && end > 0 ? ease(s / 0.3) * ease(end / 0.3) : 0;
            const hands: Mix = [['rappel_hang', th, 1 - k]]; let i = 0, u = s; while (i < HANDS.length - 1 && u > HANDS[i][1]) u -= HANDS[i++][1];
            if (k > 0) hands.push([HANDS[i][0], u, k]);
            const drawn = mark('draw_medium', 'attach_hand'), put = clipInfo.get('stow_medium')!.markers!.find((m) => m.name.startsWith('attach'))!.time; armed = k > 0 && (i === 0 ? u >= drawn : i < 4 || u < put);
            const aimed = s > 0 ? ease((s - 1.5) / 0.5) * ease((end - 1.2) / 0.5) : 0, look = Math.sin(Math.max(0, s - 1.5) * 1.1); turn = -180 + 170 * ease(s / 1.6) * ease((end + 0.4) / 1.6) + aimed * 28 * look;
            ropeAt = [HANG + (AIM.ropeAhead! - HANG) * k, AIM.ropeLeft! * k]; root.rotation.y = yaw + turn * Math.PI / 180; root.updateWorldMatrix(true, true);
            pose([['rappel_hang', th, 1 - k], ['rappel_aim', th, k]], hands, aimed * (-0.3 + 0.35 * Math.sin(Math.max(0, s - 1.5) * 0.8)));
          }
        }
        else { name = 'rappel_land'; at_ = tl; y = tl < TOUCH ? brake - FAST * tl + (FAST - SOFT) / TOUCH * tl * tl / 2 : 0; const L = lengthOf(name); pose(tl < L ? [[name, tl, 1]] : [['ready_medium', tl - L, 1]]); }
      }
      root.rotation.y = yaw + turn * Math.PI / 180;
      if (ropeAt) { const e = w(eye), r = new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), root.rotation.y), back = 1 - ease((t - hookT) / 0.9); root.position.set(e.x, y, e.z).add(V(-ropeAt[1], 0, push - ropeAt[0]).applyQuaternion(r)).addScaledVector(out, back * 0.4); }
      else root.position.copy(o).addScaledVector(out, f).addScaledVector(left, l); root.position.y = y;
      root.updateWorldMatrix(true, true);
      const inHand = armed || (name === 'rappel_land' && at_ >= mark('rappel_land', 'gun_in_hand')), holder = body.getObjectByName(inHand ? 'socket_hand_r' : 'socket_back')!; if (rifle.parent !== holder) holder.add(rifle);
      // ---- the rope: from the eye through the guide hand to the hook, round the hip to the brake hand, and down (section 14)
      const E = w(eye), bow = w(bowAt), on = name === 'rappel_slide' || (name === 'rappel_hook' && at_ >= mark(name, 'hook_on')) || (/_(land|shot)$/.test(name) && at_ < mark(name, 'hands_off')) || /_(stop|hang)$/.test(name) || (name === 'rappel_let_go' && at_ < mark(name, 'hook_off')), locked = /_(hang|let_go)$/.test(name) || (name === 'rappel_stop' && at_ >= mark(name, 'locked'));
      const pq = pelvis.getWorldQuaternion(new THREE.Quaternion()).multiply(tab.quaternion), ahead = V(0, 0, 1).applyQuaternion(pq), side = V(1, 0, 0).applyQuaternion(pq);
      const far = kit.sling.length - kit.sling.hookFoot, ropeUp = name === 'rappel_hook' ? E.clone().sub(bow).normalize() : V(0, 1, 0), dir = ropeUp.multiplyScalar(0.32).add(ahead).addScaledVector(side, k * AIM.ropePull!).normalize(), L = held('l'), R = held('r'), lod = Math.min(level, 1);
      const thumb = (s: 'l' | 'r') => { const m = fist(s).matrixWorld.elements; return V(m[4], m[5], m[6]).normalize(); };
      let hook = bow.clone().addScaledVector(dir, far), up = dir;
      if (!on && (name === 'rappel_hook' || name === 'idle')) { up = thumb('r'); hook = w(fist('r')).addScaledVector(up, 0.055); }
      else if (!on) { up = V(0, 1, 0).addScaledVector(ahead, 0.1).normalize(); hook = bow.clone().addScaledVector(up, -far * 0.6).addScaledVector(ahead, 0.02); }
      const start = -kit.rope.start; let first: THREE.Vector3;
      const longDown = (from: THREE.Vector3) => { const len = Math.min(from.y - 0.02, kit.rope.length - Math.max(0, E.y - from.y)), low = V(from.x, from.y - len, from.z); if (len > 0) ropes.lay([from, low], false, level); return low; };
      let low: THREE.Vector3;
      if (on) {
        const guided = k < 0.15 && name !== 'rappel_hook' || name === 'rappel_hook' && at_ > mark(name, 'feet_off') - 0.25; first = guided ? L : hook;
        const top = E.clone().addScaledVector(first.clone().sub(E).normalize(), start);
        ropes.lay([top, first], false, level); if (guided) ropes.lay([L, hook], true, level);
        if (locked) {                                                       // twice round itself over the hook, then down
          const d = E.clone().sub(hook).normalize(), e1 = d.clone().cross(V(0, 0, 1)).normalize(), e2 = d.clone().cross(e1), turns: THREE.Vector3[] = [hook.clone().addScaledVector(d, 0.03)];
          for (let i = 0; i <= 32; i++) turns.push(hook.clone().addScaledVector(d, 0.05 + 0.09 * i / 32).addScaledVector(e1, 0.041 * Math.cos(i * Math.PI / 8)).addScaledVector(e2, 0.041 * Math.sin(i * Math.PI / 8)));
          const under = hook.clone().add(V(0, -0.25, 0)); turns.push(hook.clone().addScaledVector(e1, 0.05), under); ropes.lay(turns, true, level); low = longDown(under);
        } else {
        const T = thumb('r'), below = R.clone().add(V(0, -0.5, 0)).addScaledVector(ahead, -0.02);
        ropes.lay(bezier(hook, hook.clone().addScaledVector(side, -0.084).add(V(0, -0.12, 0)), R.clone().addScaledVector(T, 0.15).addScaledVector(side, -0.10), R), true, level);
        ropes.lay(bezier(R, R.clone().addScaledVector(T, -0.14), below.clone().add(V(0, 0.22, 0)), below), true, level); low = below.y > 0.3 ? longDown(below) : below; } away = 0;
      } else {
        away = name === 'rappel_land' ? Math.min(0.5, Math.max(0, at_ - mark('rappel_land', 'hands_off')) * 0.9) : 0;           // the free rope swings clear of him
        const foot = E.clone().addScaledVector(side, away); foot.y = 0.02; if (E.y > kit.rope.length) foot.y = E.y - kit.rope.length; first = foot;
        ropes.lay([E.clone().addScaledVector(foot.clone().sub(E).normalize(), start), foot], false, level); low = foot;
      }
      tops.forEach((m, i) => { m.visible = i === lod; m.position.copy(E); m.quaternion.setFromUnitVectors(V(0, 1, 0), E.clone().sub(first).normalize()); m.quaternion.multiply(new THREE.Quaternion()); });
      ends.forEach((m, i) => { m.visible = i === lod; m.position.copy(low); m.quaternion.identity(); if (low.y < 0.35) { m.position.y = 0.05; m.rotation.set(Math.PI / 2 * 0.98, 0, 0.6); } });
      // ---- hook and sling: the strap goes slack by its own length
      const gone = name === 'rappel_land' && inHand || (name === 'rappel_land' && at_ > lengthOf(name)); kits.forEach((k, i) => { k.hook.visible = k.sling.visible = k.clip.visible = i === lod && level < 2 && !gone; });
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
const fill = (id: string, list: string[], value: string) => { const s = $<HTMLSelectElement>(id); for (const n of list) s.append(new Option(n, n)); s.value = q.get(id) ?? value; s.onchange = () => { q.set(id, s.value); history.replaceState(null, '', `?${q}`); if (id === 'who') void rebuild(); else place(); if (id === 'what') clock = 0; }; };
fill('what', ['ground', 'shoot', 'letgo', 'shot'], 'ground'); fill('view', ['side', 'door', 'ground', 'follow', 'close', 'under'], 'side'); fill('who', ['mixed', ...names], 'mixed');
$<HTMLInputElement>('height').value = q.get('height') ?? '12'; $<HTMLInputElement>('speed').value = q.get('speed') ?? '1'; $<HTMLSelectElement>('level').value = q.get('level') ?? 'auto';
const view = () => $<HTMLSelectElement>('view').value, height = () => Math.max(what() === 'ground' ? 5 : 32, +$<HTMLInputElement>('height').value);       // the rope is 20 m: higher up it does not reach the ground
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
  const round = men[0].plan(height() + 0.72).total + LATE[3] + (what() === 'ground' ? 2.2 : 0.6); clock = q.has('t') ? +q.get('t')! : (clock + dt) % round;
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
