/**
 * Independent integration scene: loads the *published* packages (release/) the way a game would,
 * using only the manifest and the asset contract, and checks the handoff:
 *
 *   1. load       every listed file and clip; the character's animation package (contract 0.9) is
 *                 the one pinned in packages.json and must be inside the range the character names
 *   2. frame      height and facing (contract §1: +Y up, character faces +Z)
 *   3. rifle      attach to socket_hand_r with no offset; support hand on support_hand in aim
 *   3b. layers    legs from each locomotion clip, upper body (spine_01 down) from aim_medium with
 *                 spine_01 keeping the clip's rotation (contract 0.10): the muzzle aims as authored
 *   4. reload     marker lookup; magazine to socket_hand_l at mag_out, seated again at mag_in
 *   5. hits       hit region lookup → additive clip over walk and run; blends back
 *   6. lod        switch by the manifest's screenHeightMin; LOD1 visible beyond the threshold
 *   7. perf       same scene, camera and load (N character-rifle pairs walking): LOD0 vs LOD1
 *
 * The package references are integration/packages.json ("<id>@<version>", like a game's lock
 * file); ?character=, ?animations= and ?rifle= override them. The report is shown in the panel and logged as `integration report {…}`.
 * ?perf=0 skips the timing run; ?pairs=<n> sets the load (default 24); ?show=lod ends on LOD0 and
 * LOD1 side by side at the switch distance.
 */
import * as THREE from 'three';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import refs from '../packages.json';

// ---------------------------------------------------------------- package access (manifest only)
interface ClipInfo { name: string; loop?: boolean; additive?: boolean; referenceFrame?: number; referenceSpeed?: number; moveDirection?: string; markers?: { name: string; time: number }[] }
interface Pairing { with: string; versions: string; slot?: string; stowSockets?: string[]; handSocket?: string; supportNode?: string; clips?: string[]; offset?: unknown }
interface Manifest {
  id: string; version: string; type: string;
  animations?: { id: string; versions: string };
  files: { lods?: { level: number; file: string; screenHeightMin?: number }[]; animations?: string; animationsLater?: string; model?: string; ragdoll?: string };
  clips?: ClipInfo[]; pairings?: Pairing[]; hitRegions?: Record<string, string[]>; defaultHidden?: string[]; sockets?: string[];
}
interface Pkg { id: string; version: string; base: string; manifest: Manifest; bytes: number }

const q = new URLSearchParams(location.search);
const refOf = (k: 'character' | 'animations' | 'rifle') => q.get(k) ?? (refs as Record<string, string>)[k];

async function openPackage(ref: string): Promise<Pkg> {
  const [id, version] = ref.split('@');
  const base = `./packages/${id}/${version}/`;
  const res = await fetch(base + 'manifest.json');
  if (!res.ok) throw new Error(`${ref}: no published manifest at ${base} (run npm run publish:packages)`);
  const manifest = (await res.json()) as Manifest;
  if (manifest.id !== id || manifest.version !== version) throw new Error(`${ref}: manifest says ${manifest.id}@${manifest.version}`);
  return { id, version, base, manifest, bytes: 0 };
}

/** ^x.y.z (same major; for 0.x the same minor) or an exact version. */
function satisfies(version: string, range: string): boolean {
  const p = (s: string) => s.replace(/^\^/, '').split('.').map(Number);
  const [a, b, c] = p(version), [x, y, z] = p(range);
  if (!range.startsWith('^')) return a === x && b === y && c === z;
  if (a !== x) return false;
  if (x === 0 && b !== y) return false;
  return b > y || (b === y && c >= z);
}

// ---------------------------------------------------------------- three.js setup
const view = document.getElementById('view')!;
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(1);
renderer.setSize(view.clientWidth, view.clientHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
view.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x3a3d42);
const camera = new THREE.PerspectiveCamera(45, view.clientWidth / view.clientHeight, 0.05, 200);
const sun = new THREE.DirectionalLight(0xffffff, 2.4);
sun.position.set(3, 6, 4);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.bias = -0.0004;      // no shadow acne (striped self-shadowing) on skin and weapons
sun.shadow.normalBias = 0.03;
Object.assign(sun.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12 });
scene.add(sun, new THREE.HemisphereLight(0xdfe6ee, 0x4a4036, 0.9));
const ground = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), new THREE.MeshStandardMaterial({ color: 0x55585c, roughness: 1 }));
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

const ktx2 = new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer);
const loader = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
async function load(pkg: Pkg, file: string): Promise<GLTF> {
  const res = await fetch(pkg.base + file);
  if (!res.ok) throw new Error(`${pkg.id}@${pkg.version}: ${file} listed in the manifest but not published`);
  const buf = await res.arrayBuffer();
  pkg.bytes += buf.byteLength;
  return loader.parseAsync(buf, pkg.base);
}

// ---------------------------------------------------------------- checks
interface Check { name: string; ok: boolean; detail: Record<string, unknown> }
const checks: Check[] = [];
const check = (name: string, ok: boolean, detail: Record<string, unknown>) => { checks.push({ name, ok, detail }); render(); };
const r3 = (n: number) => Math.round(n * 1000) / 1000;
const r1 = (n: number) => Math.round(n * 10) / 10;
const wpos = (o: THREE.Object3D) => o.getWorldPosition(new THREE.Vector3());
const angleDeg = (a: THREE.Quaternion, b: THREE.Quaternion) => THREE.MathUtils.radToDeg(a.angleTo(b));

function render(report?: unknown) {
  document.getElementById('checks')!.innerHTML = checks
    .map((c) => `<div class="${c.ok ? 'ok' : 'bad'}">${c.ok ? '✔' : '✘'} ${c.name}</div>`).join('');
  if (report) document.getElementById('report')!.textContent = JSON.stringify(report, null, 1);
}

/** One character instance as a game would hold it: both LOD roots, one mixer each. */
class Actor {
  group = new THREE.Group();
  lods: { level: number; root: THREE.Object3D; mixer: THREE.AnimationMixer; min: number }[] = [];
  active = 0;
  constructor(src: { level: number; scene: THREE.Object3D; min: number }[], hidden: string[]) {
    for (const s of src) {
      const root = cloneSkinned(s.scene);
      for (const n of hidden) { const h = root.getObjectByName(n); if (h) h.visible = false; }
      root.traverse((o) => { if ((o as THREE.Mesh).isMesh) { o.castShadow = true; o.frustumCulled = false; } });
      this.group.add(root);
      this.lods.push({ level: s.level, root, mixer: new THREE.AnimationMixer(root), min: s.min });
    }
    this.setLod(0);
  }
  get root() { return this.lods[this.active].root; }
  get mixer() { return this.lods[this.active].mixer; }
  node(name: string) { return this.root.getObjectByName(name); }
  setLod(i: number) {
    const prev = this.lods[this.active];
    this.active = i;
    this.lods.forEach((l, k) => { l.root.visible = k === i; });
    // carry the playing actions' times over so the switch does not pop
    if (prev && prev !== this.lods[i]) {
      for (const a of (prev.mixer as unknown as { _actions: THREE.AnimationAction[] })._actions) {
        const b = this.lods[i].mixer.clipAction(a.getClip(), undefined, a.blendMode);
        b.time = a.time; b.weight = a.getEffectiveWeight(); b.enabled = a.enabled; if (a.isRunning()) b.play();
      }
    }
  }
}

async function main() {
  const t0 = performance.now();
  const charRef = refOf('character'), animRef = refOf('animations'), rifleRef = refOf('rifle');
  document.getElementById('refs')!.textContent = `${charRef} · ${animRef} · ${rifleRef}`;
  const ch = await openPackage(charRef);
  const an = await openPackage(animRef);
  const rf = await openPackage(rifleRef);
  const m = ch.manifest;
  const want = m.animations;
  if (!want || want.id !== an.id || !satisfies(an.version, want.versions)) {
    throw new Error(`${charRef} needs ${want ? `${want.id}@${want.versions}` : 'an animation package'}; packages.json pins ${animRef}`);
  }

  // 1. load ------------------------------------------------------------------
  const lodDefs = (m.files.lods ?? []).slice().sort((a, b) => a.level - b.level);
  const lodGltf = await Promise.all(lodDefs.map((d) => load(ch, d.file)));
  const clipFiles = [an.manifest.files.animations, an.manifest.files.animationsLater].filter((f): f is string => !!f);   // a game loads the second in the background
  const anims = (await Promise.all(clipFiles.map((f) => load(an, f)))).flatMap((g) => g.animations);
  const rifleGltf = await load(rf, rf.manifest.files.model!);
  const missingClips = (an.manifest.clips ?? []).map((c) => c.name).filter((n) => !anims.some((a) => a.name === n));
  const pairing = (m.pairings ?? []).find((p) => p.with === rf.id);
  check('load: files and clips from the manifest', missingClips.length === 0 && lodGltf.length >= 2, {
    character: `${ch.id}@${ch.version}`, animations: `${an.id}@${an.version} (character needs ${want.versions})`, rifle: `${rf.id}@${rf.version}`,
    lods: lodDefs.map((d) => d.file), clips: anims.length, missingClips,
    downloadKB: Math.round((ch.bytes + an.bytes + rf.bytes) / 1024), loadMs: Math.round(performance.now() - t0),
  });
  check('pairing: rifle version within the tested range', !!pairing && satisfies(rf.version, pairing.versions), {
    pairing: pairing ? { versions: pairing.versions, handSocket: pairing.handSocket, offset: pairing.offset, clips: pairing.clips } : null,
  });

  const clip = (n: string) => anims.find((a) => a.name === n)!;
  const info = (n: string) => (an.manifest.clips ?? []).find((c) => c.name === n);
  const src = lodDefs.map((d, i) => ({ level: d.level, scene: lodGltf[i].scene, min: d.screenHeightMin ?? 0 }));
  const hero = new Actor(src, m.defaultHidden ?? []);
  scene.add(hero.group);

  // 2. frame -------------------------------------------------------------------
  const idle = hero.mixer.clipAction(clip('idle'));
  idle.play();
  hero.mixer.setTime(0);
  hero.group.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(hero.root);
  const ballL = wpos(hero.node('ball_l')!), footL = wpos(hero.node('foot_l')!);
  check('frame: height and facing (+Y up, faces +Z)', box.max.y > 1.75 && box.max.y < 1.95 && Math.abs(box.min.y) < 0.05 && ballL.z > footL.z, {
    height_m: r3(box.max.y - box.min.y), floor_m: r3(box.min.y), toeAheadOfAnkle_m: r3(ballL.z - footL.z),
  });

  // 3. rifle attach + aim -----------------------------------------------------
  const rifle = rifleGltf.scene;
  const handSocket = hero.node(pairing?.handSocket ?? 'socket_hand_r')!;
  handSocket.add(rifle); // contract §4: origin == grip, identity transform, pairing offset null
  idle.stop();
  const aim = hero.mixer.clipAction(clip('aim_medium'));
  aim.play();
  const aimT = clip('aim_medium').duration * 0.9;
  hero.mixer.setTime(aimT);
  hero.group.updateMatrixWorld(true);
  const support = rifle.getObjectByName(pairing?.supportNode ?? 'support_hand')!;
  const handL = hero.node('socket_hand_l')!;
  const muzzle = rifle.getObjectByName('muzzle')!;
  const bore = wpos(muzzle).sub(wpos(handSocket));
  const supportGap = wpos(support).distanceTo(wpos(handL));
  check('rifle: attached with no offset; support hand on support_hand in aim', !!pairing && pairing.offset === null && supportGap < 0.03 && bore.z > 0.3, {
    supportGap_m: r3(supportGap), muzzleForward_m: r3(bore.z), muzzleHeight_m: r3(wpos(muzzle).y),
  });

  // 3b. layers: locomotion legs + weapon upper body; spine_01 keeps the weapon clip's rotation (contract §6) ----
  aim.stop();
  const upperSet = new Set<string>();
  hero.node('spine_01')!.traverse((o) => upperSet.add(o.name));
  const part = (c: THREE.AnimationClip, upper: boolean) =>
    new THREE.AnimationClip(`${c.name}:${upper ? 'upper' : 'legs'}`, c.duration, c.tracks.filter((t) => upperSet.has(t.name.split('.')[0]) === upper));
  const spine = hero.node('spine_01')!, pelvis = hero.node('pelvis')!;
  // A bone's local rotation in a clip at time t (its rest rotation if the clip has no track for it).
  const restQ: Record<string, THREE.Quaternion> = {};
  const sample = (c: THREE.AnimationClip, bone: 'pelvis' | 'spine_01', t: number) => {
    const tr = c.tracks.find((k) => k.name === `${bone}.quaternion`);
    return tr ? new THREE.Quaternion().fromArray(new THREE.QuaternionLinearInterpolant(tr.times, tr.values, 4, new Float32Array(4)).evaluate(t)) : restQ[bone].clone();
  };
  const muzzleDir = () => {
    hero.group.updateMatrixWorld(true);
    const b = wpos(muzzle).sub(wpos(handSocket)).normalize();
    return [r1(THREE.MathUtils.radToDeg(Math.atan2(b.x, b.z))), r1(-THREE.MathUtils.radToDeg(Math.asin(b.y)))];
  };
  // rest rotations: from the bind pose of a fresh, unanimated copy of LOD0
  const bind = lodGltf[0].scene;
  restQ.pelvis = bind.getObjectByName('pelvis')!.quaternion.clone();
  restQ.spine_01 = bind.getObjectByName('spine_01')!.quaternion.clone();
  const aimClip = clip('aim_medium');
  const upperAim = hero.mixer.clipAction(part(aimClip, true));
  // reference: the muzzle over the clip's own legs
  const own = hero.mixer.clipAction(aimClip); own.play(); own.time = aimT; hero.mixer.update(0); const ownDir = muzzleDir(); own.stop();
  const layerTests: Record<string, { dirDeg: number[][]; plainDeg: number[][] }> = {};
  for (const legsName of ['walk', 'run', 'walk_back', 'run_back', 'walk_strafe_l', 'walk_strafe_r', 'run_strafe_l', 'run_strafe_r']) {
    if (!clip(legsName)) continue;
    const legs = hero.mixer.clipAction(part(clip(legsName), false));
    legs.play(); upperAim.play();
    const t: { dirDeg: number[][]; plainDeg: number[][] } = { dirDeg: [], plainDeg: [] };
    for (let k = 0; k < 4; k++) {
      legs.time = (clip(legsName).duration * k) / 4; upperAim.time = aimT;
      hero.mixer.update(0);
      // plain layering: spine_01 local from the weapon clip (written every frame, as the mixer may skip it)
      spine.quaternion.copy(sample(aimClip, 'spine_01', aimT));
      t.plainDeg.push(muzzleDir());
      // contract: spine_01 = legs pelvis^-1 x weapon-clip pelvis x weapon-clip spine_01
      spine.quaternion.copy(pelvis.quaternion.clone().invert().multiply(sample(aimClip, 'pelvis', aimT)).multiply(sample(aimClip, 'spine_01', aimT)));
      t.dirDeg.push(muzzleDir());
    }
    legs.stop(); upperAim.stop();
    layerTests[legsName] = t;
  }
  const layerOk = Object.keys(layerTests).length >= 8 && Object.values(layerTests).every((t) =>
    t.dirDeg.every(([y, p]) => Math.abs(y - ownDir[0]) <= 1 && Math.abs(p - ownDir[1]) <= 1));
  check('layers: locomotion legs under aim_medium, upper body keeps the clip\'s rotation; muzzle within 1° of its own aim', layerOk, {
    ownLegsDeg: ownDir, tests: layerTests,
  });

  // 4. reload: markers drive the magazine (presentation only) ------------------
  const reloadInfo = info('reload_medium')!;
  const reload = hero.mixer.clipAction(clip('reload_medium'));
  reload.setLoop(THREE.LoopOnce, 1).clampWhenFinished = true;
  reload.play();
  hero.mixer.setTime(0);
  const mag = rifle.getObjectByName('magazine')!;
  const home = mag.parent!, local = mag.matrix.clone();
  const fired: { name: string; time: number }[] = [];
  let seatError = NaN;
  const markers = (reloadInfo.markers ?? []).slice().sort((a, b) => a.time - b.time);
  const dt = 1 / 60;
  for (let t = 0; t <= clip('reload_medium').duration + dt; t += dt) {
    const before = reload.time;
    hero.mixer.update(dt);
    hero.group.updateMatrixWorld(true);
    for (const mk of markers) {
      if (mk.time > before && mk.time <= reload.time) {
        fired.push({ name: mk.name, time: r3(reload.time) });
        if (mk.name === 'mag_out') handL.attach(mag);
        if (mk.name === 'mag_in') {
          const inHand = wpos(mag);
          home.add(mag);
          local.decompose(mag.position, mag.quaternion, mag.scale);
          mag.updateMatrixWorld(true);
          seatError = inHand.distanceTo(wpos(mag));
        }
      }
    }
  }
  check('reload: marker lookup; magazine leaves at mag_out and seats at mag_in', fired.map((f) => f.name).join() === 'mag_out,mag_in' && seatError < 0.02, {
    markers: reloadInfo.markers, fired, magazineSeatError_m: r3(seatError),
  });
  reload.stop();

  // 5. hits: region lookup → additive clip over walk and run ---------------------
  const regionOf = (bone: string) => Object.entries(m.hitRegions ?? {}).find(([, bones]) => bones.includes(bone))?.[0];
  const hitTests = [] as Record<string, unknown>[];
  let hitsOk = true;
  for (const [base, bone] of [['walk', 'lowerarm_l'], ['run', 'spine_02'], ['walk', 'head']] as const) {
    const region = regionOf(bone)!;
    const name = `hit_${region}`;
    const ci = info(name);
    const add = THREE.AnimationUtils.makeClipAdditive(clip(name).clone(), ci?.referenceFrame ?? 0, undefined, 30);
    const plain = new Actor(src, m.defaultHidden ?? []), hit = new Actor(src, m.defaultHidden ?? []);
    const probe = region === 'arm_l' ? 'upperarm_l' : region === 'head' ? 'head' : 'spine_02';
    const sample = (t: number) => {
      for (const a of [plain, hit]) {
        a.mixer.stopAllAction();
        const b = a.mixer.clipAction(clip(base)); b.play(); b.time = 0.5 + t;
        if (a === hit) { const h = a.mixer.clipAction(add, undefined, THREE.AdditiveAnimationBlendMode); h.setLoop(THREE.LoopOnce, 1); h.play(); h.time = t; }
        a.mixer.update(0);
        a.root.updateMatrixWorld(true);
      }
      return angleDeg(plain.node(probe)!.quaternion, hit.node(probe)!.quaternion);
    };
    const peak = sample(0.07), after = sample(0.6);
    const ok = !!ci?.additive && peak > 2 && after < 0.5;
    hitsOk &&= ok;
    hitTests.push({ base, hitBone: bone, region, clip: name, probe, peakDeg: r3(peak), after0_6sDeg: r3(after) });
  }
  check('hits: region → additive clip, readable over walk and run, blends back', hitsOk, { tests: hitTests });

  // 6. LOD switch by screenHeightMin -------------------------------------------
  scene.remove(hero.group);
  const lodTest = new Actor(src, m.defaultHidden ?? []);
  scene.add(lodTest.group);
  lodTest.mixer.clipAction(clip('walk')).play();
  const threshold = lodTest.lods[0].min;
  const screenFrac = (dist: number) => 1.83 / (2 * dist * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
  let switchAt = NaN;
  const seen: Record<string, number> = {};
  for (let d = 1; d <= 40; d += 0.25) {
    const want = screenFrac(d) >= threshold ? 0 : 1;
    if (want !== lodTest.active) { lodTest.setLod(want); if (want === 1 && Number.isNaN(switchAt)) switchAt = d; }
    seen[`lod${lodTest.active}`] = (seen[`lod${lodTest.active}`] ?? 0) + 1;
  }
  const lod1Visible = lodTest.lods[1].root.visible && !lodTest.lods[0].root.visible;
  const lod1Running = lodTest.lods[1].mixer.existingAction(clip('walk'))?.isRunning() ?? false;
  check('lod: LOD1 below screenHeightMin; animation carries over', lod1Visible && lod1Running && switchAt > 3 && switchAt < 12, {
    screenHeightMin: threshold, fovDeg: camera.fov, switchDistance_m: switchAt, lod1Visible, lod1Running,
  });
  scene.remove(lodTest.group);

  // Show: hero with the rifle in aim, and LOD0 / LOD1 side by side
  scene.add(hero.group);
  hero.group.position.set(-0.6, 0, 0);
  hero.mixer.stopAllAction();
  hero.mixer.clipAction(clip('aim_medium')).play();
  hero.mixer.setTime(aimT);
  const show1 = new Actor(src, m.defaultHidden ?? []);
  show1.setLod(1);
  show1.group.position.set(0.7, 0, -0.3);
  show1.mixer.clipAction(clip('walk')).play();
  scene.add(show1.group);
  camera.position.set(0.4, 1.35, 4.2);
  camera.lookAt(0.1, 0.95, 0);
  renderer.render(scene, camera);

  // 7. perf ---------------------------------------------------------------------
  const perf: Record<string, unknown> = {};
  if (q.get('perf') !== '0') {
    const pairs = Number(q.get('pairs') ?? 24);
    scene.remove(hero.group, show1.group);
    const cam = { pos: new THREE.Vector3(0, 6, 14), look: new THREE.Vector3(0, 0.9, -3) };
    for (const level of [0, 1]) {
      const crowd: Actor[] = [];
      for (let i = 0; i < pairs; i++) {
        const a = new Actor(src, m.defaultHidden ?? []);
        a.setLod(level);
        a.group.position.set((i % 6 - 2.5) * 1.6, 0, -Math.floor(i / 6) * 2.2);
        const w = a.mixer.clipAction(clip('walk')); w.play(); w.time = (i * 0.37) % clip('walk').duration;
        const stow = a.node((pairing?.stowSockets ?? ['socket_back'])[0]);
        if (stow) stow.add(rifleGltf.scene.clone(true));
        scene.add(a.group);
        crowd.push(a);
      }
      camera.position.copy(cam.pos); camera.lookAt(cam.look);
      const res = await measure(crowd, 3000);
      perf[`lod${level}`] = { pairs, ...res };
      crowd.forEach((a) => scene.remove(a.group));
      renderer.renderLists.dispose();
    }
    const l0 = perf.lod0 as { cpuMs: number; triangles: number; drawCalls: number };
    const l1 = perf.lod1 as { cpuMs: number; triangles: number; drawCalls: number };
    const g0 = (perf.lod0 as { gpuMs: number }).gpuMs, g1 = (perf.lod1 as { gpuMs: number }).gpuMs;
    perf.lod1VsLod0 = { cpuMs: r3(l1.cpuMs / l0.cpuMs), gpuMs: g0 > 0 ? r3(g1 / g0) : 'not available', triangles: r3(l1.triangles / l0.triangles), drawCalls: r3(l1.drawCalls / l0.drawCalls) };
    perf.files = { ...(await fileSizes(ch)), ...(await fileSizes(an)) };
    perf.device = { userAgent: navigator.userAgent, renderer: gpuName(), viewport: [view.clientWidth, view.clientHeight], pixelRatio: 1 };
    scene.add(hero.group, show1.group);
    camera.position.set(0.4, 1.35, 4.2); camera.lookAt(0.1, 0.95, 0);
  }
  hero.mixer.update(0);

  if (q.get('show') === 'lod') {
    // LOD0 and LOD1 side by side at the switch distance: the far LOD at its intended screen size
    hero.mixer.stopAllAction(); hero.setLod(0); hero.mixer.clipAction(clip('walk')).play();
    handSocket.remove(rifle);
    const d = Number.isNaN(switchAt) ? 9 : switchAt;
    hero.group.position.set(-0.45, 0, -d); show1.group.position.set(0.45, 0, -d);
    camera.position.set(0, 1.0, 0); camera.lookAt(0, 0.95, -d);
  }
  const report = { package: `${ch.id}@${ch.version}`, rifle: `${rf.id}@${rf.version}`, passed: checks.every((c) => c.ok), checks, perf };
  render(report);
  console.info('integration report', JSON.stringify(report));
  document.body.dataset.done = '1';
  renderer.setAnimationLoop(() => {
    const d = clock.getDelta();
    show1.mixer.update(d);
    if (q.get('show') === 'lod') hero.mixer.update(d);
    renderer.render(scene, camera);
  });
}

const clock = new THREE.Clock();

/** Average CPU cost of update + render per frame, achieved frame rate, draw calls, triangles. */
function measure(crowd: Actor[], ms: number): Promise<Record<string, number>> {
  return new Promise((resolve) => {
    let frames = 0, cpu = 0, start = 0, last = performance.now();
    const warm = 30;
    // GPU time per frame where the browser exposes timer queries (EXT_disjoint_timer_query_webgl2)
    const gl = renderer.getContext() as WebGL2RenderingContext;
    const tq = gl.getExtension('EXT_disjoint_timer_query_webgl2') as { TIME_ELAPSED_EXT: number; GPU_DISJOINT_EXT: number } | null;
    const open: WebGLQuery[] = [];
    let gpu = 0, gpuN = 0;
    const poll = () => {
      while (open.length && gl.getQueryParameter(open[0], gl.QUERY_RESULT_AVAILABLE)) {
        const qy = open.shift()!;
        if (!gl.getParameter(tq!.GPU_DISJOINT_EXT)) { gpu += gl.getQueryParameter(qy, gl.QUERY_RESULT) / 1e6; gpuN++; }
        gl.deleteQuery(qy);
      }
    };
    renderer.setAnimationLoop(() => {
      const now = performance.now();
      const d = Math.min(0.05, (now - last) / 1000);
      last = now;
      const c0 = performance.now();
      for (const a of crowd) a.mixer.update(d);
      const qy = tq && frames > warm ? gl.createQuery() : null;
      if (qy) gl.beginQuery(tq!.TIME_ELAPSED_EXT, qy);
      renderer.render(scene, camera);
      if (qy) { gl.endQuery(tq!.TIME_ELAPSED_EXT); open.push(qy); }
      if (tq) poll();
      const c1 = performance.now();
      if (frames === warm) start = now;
      if (frames > warm) cpu += c1 - c0;
      frames++;
      if (frames > warm && now - start >= ms) {
        renderer.setAnimationLoop(null);
        const n = frames - warm - 1;
        resolve({ cpuMs: r3(cpu / n), gpuMs: gpuN ? r3(gpu / gpuN) : -1, fps: Math.round((n / (now - start)) * 1000 * 10) / 10, drawCalls: renderer.info.render.calls, triangles: renderer.info.render.triangles });
      }
    });
  });
}

async function fileSizes(pkg: Pkg) {
  const out: Record<string, number> = {};
  for (const f of [...(pkg.manifest.files.lods ?? []).map((l) => l.file), pkg.manifest.files.animations, pkg.manifest.files.animationsLater].filter((x): x is string => !!x)) {
    const r = await fetch(pkg.base + f, { method: 'HEAD' });
    out[f] = Math.round(Number(r.headers.get('content-length') ?? 0) / 1024);
  }
  return out;
}

function gpuName() {
  const gl = renderer.getContext();
  const ext = gl.getExtension('WEBGL_debug_renderer_info');
  return ext ? String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : 'unknown';
}

main().catch((e) => {
  check('run', false, { error: String(e) });
  render({ passed: false, error: String(e), checks });
  console.error('integration report', JSON.stringify({ passed: false, error: String(e), checks }));
  document.body.dataset.done = '1';
});
