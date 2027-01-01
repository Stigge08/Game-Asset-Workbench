/**
 * Effect preview: the shipped flipbooks on camera-facing cards, lit by a movable sun.
 *
 *   /effects.html?effect=explosion|all&night=1&sun=60&frame=12
 *
 * frame=N holds one frame for repeatable screenshots. The material here is the reference for integrators
 * (docs/environment-contract.md §5).
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';

interface Flipbook { columns: number; rows: number; frames: number; fps: number; loop: boolean; duration: number; frameStarts?: number[]; sizeMetres: number; heightMetres?: number; origin: [number, number]; heatEndFrame: number; smokeColourLinear?: number[]; bounds: number[][] }
interface Effect { id: string; files: { textures: { light?: string; heat?: string } }; flipbook: Flipbook }
const manifests = import.meta.glob('../../art/effects/*/export/manifest.json', { eager: true, import: 'default' }) as Record<string, Effect>;
const urls = import.meta.glob('../../art/effects/*/export/*.ktx2', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;

const q = new URLSearchParams(location.search);
const el = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const still = q.has('frame') ? Number(q.get('frame')) : null;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still !== null });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NeutralToneMapping;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, 0.1, 500), controls = new OrbitControls(camera, renderer.domElement);
const sun = new THREE.DirectionalLight(0xfff0d8, 3), sky = new THREE.HemisphereLight(0xd6deea, 0x6a6444, 1.6);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), new THREE.MeshStandardMaterial({ color: 0x4c5030, roughness: 1 })); floor.rotation.x = -Math.PI / 2;
const post = new THREE.Mesh(new THREE.BoxGeometry(.4, 1.8, .3), new THREE.MeshStandardMaterial({ color: 0x8a8d90 }));      // a person's height, for scale
scene.add(sun, sky, floor);

const shared = { uSun: { value: new THREE.Vector3() }, uSunColour: { value: new THREE.Color() }, uSky: { value: new THREE.Color() }, uUp: { value: new THREE.Vector3() }, uRight: { value: new THREE.Vector3() } };
function material(light: THREE.Texture, heat: THREE.Texture, f: Flipbook) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { ...shared, tLight: { value: light }, tHeat: { value: heat }, uGrid: { value: new THREE.Vector2(f.columns, f.rows) }, uFrame: { value: 0 }, uFrames: { value: f.frames }, uLoop: { value: f.loop ? 1 : 0 },
      uColour: { value: new THREE.Color().fromArray(f.smokeColourLinear ?? [.2, .19, .18]) } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: /* glsl */`
      uniform sampler2D tLight, tHeat; uniform vec2 uGrid; uniform float uFrame, uFrames, uLoop; uniform vec3 uSun, uSunColour, uSky, uUp, uRight, uColour; varying vec2 vUv;
      vec2 cell(float f) { return (vec2(mod(f, uGrid.x), floor(f / uGrid.x)) + vUv) / uGrid; }                        // vUv.y runs down, as in the file
      vec3 display(vec3 c) { return sRGBTransferOETF(vec4(max(toneMapping(c), 0.), 1.)).rgb; }
      void main() {
        float a = floor(uFrame), k = uFrame - a, b = uLoop > .5 ? mod(a + 1., uFrames) : min(a + 1., uFrames - 1.);     // blend neighbours: smooth at any frame rate
        vec4 l = mix(texture2D(tLight, cell(a)), texture2D(tLight, cell(b)), k); float h = mix(texture2D(tHeat, cell(a)).r, texture2D(tHeat, cell(b)).r, k);
        float x = dot(uSun, uRight), y = dot(uSun, uUp), z = 1. - abs(x) - abs(y);                                      // light from in front or behind uses the average
        float below = min(l.r, l.g), mean = (l.r + l.g + l.b + below) * .25, lit = max(x, 0.) * l.r + max(-x, 0.) * l.g + max(y, 0.) * l.b + max(-y, 0.) * below + max(z, 0.) * mean;
        vec3 smoke = uColour / 3.1416 * (uSunColour * lit + uSky * mix(mean, l.b, .4));
        h = max(h - .02, 0.) / .98; vec3 fire = vec3(3.2 * pow(h, 1.4), 1.75 * pow(h, 2.2), .35 * pow(h, 4.));
        // The page blends in display colours, so the smoke is converted at full strength and weighted after; converting it weighted gives bright rims.
        vec3 s = display(smoke / max(l.a, .004)) * l.a;
        // Bright flame hides what is behind it; only added, it turns pink against the sky.
        vec3 f = display(fire); float hide = .85 * max(f.r, f.g);
        gl_FragColor = vec4(s * (1. - hide) + f, 1. - (1. - l.a) * (1. - hide));
      }`,
  });
}

/** Frame, with its fraction, after `s` seconds. Without frameStarts the rate is constant. */
function frameAt(f: Flipbook, s: number) {
  if (s >= f.duration) return f.frames; if (!f.frameStarts) return s * f.fps;
  let i = f.frames - 1; while (f.frameStarts[i] > s) i--;
  return i + (s - f.frameStarts[i]) / ((f.frameStarts[i + 1] ?? f.duration) - f.frameStarts[i]);
}
const list = Object.entries(manifests).map(([path, m]) => ({ path: path.slice(0, path.lastIndexOf('/') + 1), m, name: m.id.split('.')[1] }));
interface Card { mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>; f: Flipbook; x: number; name: string; outline: THREE.LineLoop }
const cards: Card[] = [];
async function main() {
  if (!list.length) throw new Error('No effect package found under art/effects.');
  const ktx2 = new KTX2Loader().setTranscoderPath('/basis/').detectSupport(renderer);
  const load = async (u: string) => { const t = await ktx2.loadAsync(u); t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.anisotropy = 4; return t; };
  const none = new THREE.DataTexture(new Uint8Array(4), 1, 1); none.needsUpdate = true;
  await Promise.all(list.map(async (e) => {
    const pick = (f?: string) => f ? load(urls[e.path + f]) : Promise.resolve(none), [light, heat] = await Promise.all([pick(e.m.files.textures.light), pick(e.m.files.textures.heat)]);      // a film may have only one of them
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(8), 2)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const mesh = new THREE.Mesh(g, material(light, heat, e.m.flipbook)); mesh.frustumCulled = false;
    const outline = new THREE.LineLoop(g.clone().setIndex([0, 1, 2, 3]), new THREE.LineBasicMaterial({ color: 0xffd060 })); outline.geometry.setAttribute('position', g.attributes.position); outline.frustumCulled = false; mesh.add(outline);
    cards.push({ mesh, f: e.m.flipbook, x: 0, name: e.name, outline });
  }));
  cards.sort((a, b) => a.name.localeCompare(b.name));
  const sel = el<HTMLSelectElement>('effect'); for (const n of ['all', ...cards.map((c) => c.name)]) sel.add(new Option(n.replace('_', ' '), n));
  sel.value = q.get('effect') ?? 'all'; if (!sel.value) sel.value = 'all';
  for (const id of ['night', 'slow', 'outline'] as const) el<HTMLInputElement>(id).checked = q.has(id);
  if (q.has('sun')) el<HTMLInputElement>('sun').value = q.get('sun')!;
  let shown: Card[] = [];
  const show = () => {
    for (const c of cards) scene.remove(c.mesh); shown = cards.filter((c) => sel.value === 'all' || c.name === sel.value);
    const total = shown.reduce((s, c) => s + c.f.sizeMetres, 0); let x = -total / 2;
    for (const c of shown) { c.x = x + c.f.sizeMetres / 2; x += c.f.sizeMetres; scene.add(c.mesh); }
    const tall = Math.max(...shown.map((c) => c.f.heightMetres ?? c.f.sizeMetres), ...shown.map((c) => c.f.sizeMetres * .5)); post.position.set(-total / 2 - .3, .9, 0); scene.add(post);
    const dist = Math.max(tall * 1.75, total * .85 / Math.max(innerWidth / innerHeight, .5) * 1.55); camera.position.set(0, 1.7, dist); controls.target.set(0, tall * .42, 0);
  };
  sel.onchange = show; show();
  const size = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }; size(); addEventListener('resize', size);
  let t = 0, last = 0, drawn = 0; const v = new THREE.Vector3();
  renderer.setAnimationLoop((ms) => {
    t += Math.min((ms - last) / 1000, .1) * (el<HTMLInputElement>('slow').checked ? .25 : 1); last = ms;
    const night = el<HTMLInputElement>('night').checked, a = Number(el<HTMLInputElement>('sun').value) * Math.PI / 180;
    sun.position.set(Math.sin(a) * .8, .62, Math.cos(a) * .8).normalize(); sun.intensity = night ? .06 : 4.2; sky.intensity = night ? .06 : 2;
    scene.background = new THREE.Color(night ? 0x06080c : 0xa9c0d6);
    controls.update(); camera.updateMatrixWorld();
    shared.uSun.value.copy(sun.position); shared.uSunColour.value.copy(sun.color).multiplyScalar(sun.intensity); shared.uSky.value.setRGB(.84, .87, .92).multiplyScalar(sky.intensity);
    let area = 0; const info: string[] = [];
    for (const c of shown) {
      const f = c.f, now = f.loop ? t % f.duration : t % (f.duration + .8), frame = still ?? frameAt(f, now), i = Math.min(Math.floor(frame), f.frames - 1), over = frame >= f.frames;
      const n = f.loop ? (i + 1) % f.frames : Math.min(i + 1, f.frames - 1), p = f.bounds[i], r = f.bounds[n], full = !el<HTMLInputElement>('tight').checked;
      const b = full ? [0, 0, 1, 1] : [Math.min(p[0], r[0]), Math.min(p[1], r[1]), Math.max(p[2], r[2]), Math.max(p[3], r[3])];   // cover both blended frames
      const P = c.mesh.geometry.attributes.position as THREE.BufferAttribute, U = c.mesh.geometry.attributes.uv as THREE.BufferAttribute, s = f.sizeMetres, t2 = f.heightMetres ?? s;
      ([[b[0], b[3]], [b[2], b[3]], [b[2], b[1]], [b[0], b[1]]] as const).forEach(([u, w], k) => { P.setXYZ(k, (u - f.origin[0]) * s, (f.origin[1] - w) * t2, 0); U.setXY(k, u, w); }); P.needsUpdate = U.needsUpdate = true;
      c.mesh.position.set(c.x, 0, 0); v.copy(camera.position).setY(0); c.mesh.lookAt(v); c.mesh.updateMatrixWorld(); c.mesh.visible = !over; c.outline.visible = el<HTMLInputElement>('outline').checked;
      c.mesh.material.uniforms.uFrame.value = Math.min(frame, f.frames - .001); area += (b[2] - b[0]) * (b[3] - b[1]);
      shared.uRight.value.setFromMatrixColumn(c.mesh.matrixWorld, 0); shared.uUp.value.set(0, 1, 0);
      info.push(`${c.name.replaceAll('_', ' ')}: frame ${i + 1} of ${f.frames}, ${f.duration.toFixed(1)} s${f.loop ? ', loops' : ''}, ${f.sizeMetres}${f.heightMetres ? ` x ${f.heightMetres}` : ''} m, card ${Math.round((b[2] - b[0]) * (b[3] - b[1]) * 100)}% of the frame`);
    }
    renderer.render(scene, camera); if (++drawn % 6 === 1) el('info').textContent = info.join('\n');
    if (drawn === 12) document.body.dataset.done = '1';
  });
}
main().catch((e) => { el('info').textContent = `Error: ${(e as Error).message ?? e}`; document.body.dataset.done = 'error'; console.error(e); });
