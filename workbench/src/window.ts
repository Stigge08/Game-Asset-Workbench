/**
 * In through a window of the village: vault_window, vault_window_run and break_window with the window that breaks (docs/asset-contract.md, sections 6 and 11).
 *
 *   /window.html?way=break|open|run|runopen&from=out|in&who=rugged_operator|…&view=before|behind|side&t=1.2&still=1&speed=0.5
 *
 * Reference for the game: `plan()` says which clip plays when and where the soldier's root is; the root moves on by `travel` when a clip ends.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { animationPackageOf, clipUrls, packages } from './packages';
import { WindowBurst, type WindowBreak } from './window-break';

interface Clip { name: string; loop?: boolean; markers?: { name: string; time: number }[]; travel?: { forward: number }; traversal?: { entryDistance: number; approachSpeed: number } }
const q = new URLSearchParams(location.search), $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T, still = q.has('still'), find = (id: string) => packages.find((p) => p.manifest.id === id)!;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled = true; document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xa9bccd); scene.add(new THREE.HemisphereLight(0xdfe8f2, 0x8a8068, 2.3));
const sun = new THREE.DirectionalLight(0xfff3e0, 3.2); sun.position.set(4, 8, 6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 25 }); scene.add(sun);
const ground = new THREE.Mesh(new THREE.CircleGeometry(60, 48).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x7d7355, roughness: 1 })); ground.receiveShadow = true; scene.add(ground);
const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 200), controls = new OrbitControls(camera, renderer.domElement), loader = new GLTFLoader().setKTX2Loader(new KTX2Loader().setTranscoderPath('./basis/').detectSupport(renderer)).setMeshoptDecoder(MeshoptDecoder);

// ---- the wall: blocks of the village kit in plain colours
const one = (g: Record<string, unknown>) => Object.values(g)[0];
const blocks = (await loader.loadAsync(one(import.meta.glob('../../art/buildings/village/export/village_blocks.glb', { eager: true, query: '?url', import: 'default' })) as string)).scene;
const PAINT: Record<number, number> = { 0: 0xb9ab8f, 1: 0xcfc8b8, 2: 0x5c4a36, 3: 0x4b5a55, 4: 0x9a9084, 5: 0x9b9587, 6: 0xbfd4da, 7: 0x2d2d2f, 8: 0xa39c8d, 9: 0x7a6144, 10: 0x6e573d, 11: 0x4a4d54 };
const pane = new THREE.MeshStandardMaterial({ color: PAINT[6], roughness: 0.1, side: THREE.DoubleSide, transparent: true, opacity: 0.45 }), wood = new THREE.MeshStandardMaterial({ color: PAINT[2], roughness: 0.9 });
const shape = (n: string) => { const list: THREE.Mesh[] = []; blocks.getObjectByName(`${n}_whole`)!.traverse((o) => { if ((o as THREE.Mesh).isMesh) list.push(o as THREE.Mesh); }); return list; };
function block(name: string, x: number) {
  const g = new THREE.Group(); g.position.x = x; scene.add(g);
  for (const m of shape(name)) {
    const geo = m.geometry.clone(), S = geo.getAttribute('_surface'), col = new Float32Array(S.count * 3), c = new THREE.Color(); for (let i = 0; i < S.count; i++) c.setHex(PAINT[Math.round(S.getX(i)) % 16] ?? 0x999999).toArray(col, i * 3); geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const glass = (m.material as THREE.Material).name === 'glass', mesh = new THREE.Mesh(geo, glass ? pane : new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9 })); mesh.castShadow = !glass; mesh.receiveShadow = true; g.add(mesh);
  }
  return g;
}
for (const x of [-3, 3]) block('wall', x); for (const x of [-1.5, 1.5]) block('corner', x);
const whole = block('window', 0), open = block('window_open', 0), burst = new WindowBurst(one(import.meta.glob('../../art/buildings/village/export/window_break.json', { eager: true, import: 'default' })) as WindowBreak, { glass_bit: shape('glass_bit')[0].geometry, wood_bit: shape('wood_bit')[0].geometry }, pane, wood); scene.add(burst);

// ---- the soldier, the carbine in his right hand and the launcher on his back
const names = packages.filter((p) => p.manifest.id.startsWith('character.')).map((p) => p.manifest.id.slice(10)), pick = (id: string, list: [string, string][], v: string) => { const e = $<HTMLSelectElement>(id); for (const [a, b] of list) e.add(new Option(b, a)); e.value = v; e.onchange = () => { q.set(id, e.value); q.delete('t'); location.search = q.toString(); }; return e.value; };
const who = pick('who', names.map((n) => [n, n.replace('_', ' ')]), q.get('who') ?? 'rugged_operator'), way = pick('way', [['break', 'Whole window: breaks it, climbs in'], ['open', 'Open window: walks up, climbs in'], ['run', 'Whole window: runs, jumps through'], ['runopen', 'Open window: runs, jumps through']], q.get('way') ?? 'break'), from = pick('from', [['out', 'into the house'], ['in', 'out of the house']], q.get('from') ?? 'out');
const c = find(`character.${who}`), body = (await loader.loadAsync(c.url(c.manifest.files.lods![0].file)!)).scene, fit = (c.manifest as unknown as { stowFit?: Record<string, { position: number[]; quaternion: number[] }> }).stowFit ?? {}; scene.add(body);
for (const n of c.manifest.defaultHidden ?? []) { const o = body.getObjectByName(n); if (o) o.visible = false; }
for (const [id, socket] of [['rifle_generic', 'socket_hand_r'], ['launcher_generic', 'socket_back_heavy'], ['pistol_generic', 'socket_holster_r']]) { const g = find(`weapon.${id}`), o = (await loader.loadAsync(g.url(g.manifest.files.model)!)).scene, f = fit[`weapon.${id}`]; if (f && socket === 'socket_back_heavy') { o.position.fromArray(f.position); o.quaternion.fromArray(f.quaternion); } body.getObjectByName(socket)!.add(o); }
body.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; } });
const anim = animationPackageOf(c.manifest)!, info = new Map((anim.manifest.clips as unknown as Clip[]).map((x) => [x.name, x])), clips = (await loader.loadAsync(clipUrls(anim)[0])).animations, mixer = new THREE.AnimationMixer(body), acts = new Map<string, THREE.AnimationAction>(), len = (n: string) => clips.find((x) => x.name === n)!.duration;
for (const n of ['walk', 'run', 'ready_medium', 'break_window', 'vault_window', 'vault_window_run']) acts.set(n, mixer.clipAction(clips.find((x) => x.name === n)!));

/** What plays when: clip, start, time in the clip at its start, fade in, and how far he stands from the middle of the wall (+ before it), with his speed in a gait. */
interface Step { clip: string; at: number; from: number; fade: number; before: number; speed: number }
const broken = way === 'open' || way === 'runopen';
function plan() {
  const list: Step[] = [], run = way.startsWith('run'), vault = run ? 'vault_window_run' : 'vault_window', T = info.get(vault)!, E = T.traversal!.entryDistance + 0.15, gait = run ? 'run' : 'walk', v = run ? 3.5 : 1.4; let s = 0;
  if (way === 'break') { list.push({ clip: 'ready_medium', at: 0, from: 0, fade: 0, before: E, speed: 0 }, { clip: 'break_window', at: 0.5, from: 0, fade: 0.15, before: E, speed: 0 }); s = 0.5 + len('break_window'); }
  else { const n = Math.ceil((run ? 0.9 : 1.2) / len(gait)) * len(gait); list.push({ clip: gait, at: 0, from: 0, fade: 0, before: E + v * n, speed: v }); s = n; }
  list.push({ clip: vault, at: s, from: 0, fade: way === 'break' ? 0.2 : 0.12, before: E, speed: 0 }); s += len(vault);
  list.push({ clip: gait, at: s, from: 0, fade: 0, before: E - T.travel!.forward, speed: v });
  const hit = list.find((x) => info.get(x.clip)!.markers?.some((m) => m.name === 'window_break'))!; return { list, end: s + (run ? 0.6 : 1.1), breaks: broken ? -1 : hit.at + info.get(hit.clip)!.markers!.find((m) => m.name === 'window_break')!.time };
}
const P = plan(), dir = from === 'out' ? 1 : -1;
function show(t: number) {
  const k = P.list.filter((x) => x.at <= t + 1e-6).length - 1, now = P.list[k], old = P.list[k - 1], w = now.fade && t - now.at < now.fade ? (t - now.at) / now.fade : 1;
  acts.forEach((a) => { a.enabled = false; }); for (const [x, weight] of [[now, w], [old, 1 - w]] as const) if (x && weight > 0) { const a = acts.get(x.clip)!, L = len(x.clip), s = t - x.at; a.enabled = true; a.paused = true; a.play(); a.setEffectiveWeight(weight); a.time = info.get(x.clip)!.loop ? s % L : Math.min(s, L - 1e-4); }
  mixer.update(0); body.position.set(0, 0, dir * (now.before - now.speed * (t - now.at))); body.rotation.y = dir > 0 ? Math.PI : 0;
  const since = P.breaks < 0 ? 1e3 : t - P.breaks; whole.visible = since < 0; open.visible = since >= 0; burst.at(P.breaks < 0 ? -1 : since, { outwards: dir < 0 });
  $('info').textContent = `${now.clip}  ${(t - now.at).toFixed(2)} s   ${(renderer.info.render.triangles / 1000).toFixed(0)} k triangles with shadows`;
}
const VIEWS: Record<string, [number[], number[]]> = { before: [[2.3, 1.9, 3.7], [0, 1.05, 0.1]], behind: [[-2.4, 1.8, -3.9], [0, 1.0, -0.5]], side: [[4.9, 1.6, 1.0], [0, 1.0, 0]] };
const view = $<HTMLSelectElement>('view'); for (const [a, b] of [['before', 'from where he starts'], ['behind', 'from where he lands'], ['side', 'from the side']]) view.add(new Option(b, a));
const look = () => { const [p, a] = VIEWS[view.value], z = dir; camera.position.set(p[0], p[1], p[2] * z); controls.target.set(a[0], a[1], a[2] * z); controls.update(); }; view.value = q.get('view') ?? 'before'; view.onchange = look; look();
const speed = $<HTMLInputElement>('speed'); speed.value = q.get('speed') ?? '1'; let t = +(q.get('t') ?? 0), last = performance.now(), frames = 0;
const size = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }; size(); addEventListener('resize', size); (window as unknown as { plan: unknown }).plan = P;
renderer.setAnimationLoop((n) => { const d = Math.min(0.1, (n - last) / 1000); last = n; if (!still && !q.has('t')) t += d * +speed.value; if (t > P.end + 1) t = 0; show(Math.min(t, P.end)); controls.update(); renderer.render(scene, camera); if (++frames === 5) document.body.dataset.ready = '1'; });
