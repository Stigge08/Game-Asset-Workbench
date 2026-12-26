// A drawing of a whole base, on the game's own layout (layout.json, written from shared/fort.js). Not an asset: it shows how the
// blocks could look before any is modelled. ?view=<name of VIEWS>. Measures are the game's (M and KIT in shared/houses.js).
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import layout from './layout.json';

type V3 = [number, number, number];
const VIEWS: Record<string, { eye: V3; at: V3; fov: number; labels?: boolean }> = {
  base: { eye: [-52, 60, -84], at: [-3, -5, -5], fov: 41, labels: true },
  gate: { eye: [5, 1.7, -52], at: [13, 2.3, -36], fov: 50 },
  bunkers: { eye: [-46, 5.6, -47], at: [-30, 2.4, -36.5], fov: 50 },
  hangar: { eye: [10, 5.5, 3], at: [33, 2.6, 18], fov: 50 },
  barracks: { eye: [-7, 5, 15], at: [-19, 1.2, 33], fov: 52 },
  fuel: { eye: [5.2, 2.3, 6.6], at: [0.4, 0.8, 0.6], fov: 45 },
  breaks: { eye: [18.5, 1.8, -46.5], at: [24.5, 1.7, -39], fov: 48 },
};
const q = new URLSearchParams(location.search), name = q.get('view') || 'base', view = VIEWS[name];
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); renderer.setSize(innerWidth, innerHeight); document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.95;
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xb9c6cf); scene.fog = new THREE.Fog(0xb9c6cf, 110, 330);
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.35;
scene.add(new THREE.HemisphereLight(0xcfe0ee, 0x5d5a48, 0.9));
const sun = new THREE.DirectionalLight(0xfff0d8, 3.1), span = name === 'base' ? 66 : 24; const mid = new THREE.Vector3(...(name === 'base' ? [0, 0, 0] : view.at) as V3);
sun.position.copy(mid).add(new THREE.Vector3(-46, 62, -34)); sun.target.position.copy(mid); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span, near: 1, far: 190 }); sun.shadow.normalBias = 0.05; scene.add(sun, sun.target);

// ---- one material: the colour of each part, worn by the weather where it is concrete ----
const RAW = 0, PAINT = 1;
const C = { conc: 0x9a978d, light: 0xaaa79c, plinth: 0x7d7a71, seam: 0x4b4944, slab: 0x8f8d86, steel: 0x4a4f50, green: 0x5b6248, dark: 0x23272a, yellow: 0xc79a2b, white: 0xd8d6cd, rust: 0x6d4631, glass: 0x1a2429, red: 0x8d3527 };
const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92 });
mat.onBeforeCompile = (s) => {
  s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float raw; varying float vRaw; varying vec3 vAt; varying vec3 vUp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRaw = raw; vAt = (modelMatrix * vec4(position, 1.)).xyz; vUp = normal;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
    varying float vRaw; varying vec3 vAt; varying vec3 vUp;
    float h3(vec3 p) { p = fract(p * .3183 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
    float n3(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
    float f3(vec3 p) { return .5 * n3(p) + .25 * n3(p * 2.1 + 3.) + .15 * n3(p * 4.3 + 7.) + .1 * n3(p * 9.1); }`).replace('#include <color_fragment>', `#include <color_fragment>
    { float big = f3(vAt * .7), fine = f3(vAt * 7.), side = 1. - abs(vUp.y); vec3 along = vec3(vAt.x * 5., vAt.y * .35, vAt.z * 5.);
      float run = smoothstep(.5, .78, f3(along)) * side, foot = smoothstep(.8, 0., vAt.y + (big - .5) * .7) * side;
      vec3 worn = diffuseColor.rgb * (.72 + .42 * big + .16 * (fine - .5)); worn = mix(worn, worn * vec3(.56, .55, .52), run * .7); worn = mix(worn, vec3(.23, .2, .14), foot * .5);
      worn = mix(worn, worn * vec3(.8, .86, .68), smoothstep(.55, .75, f3(vAt * 1.6 + 40.)) * .35);
      diffuseColor.rgb = mix(diffuseColor.rgb * (.86 + .22 * big), worn, vRaw); }`);
};
type Part = THREE.BufferGeometry; let bag: Part[] = []; const base = new THREE.Matrix4();
const keep = (g: Part, colour: number, raw: number) => { if (g.index) g = g.toNonIndexed(); g.deleteAttribute('uv'); const n = g.attributes.position.count, c = new THREE.Color(colour), a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set([c.r, c.g, c.b], i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); g.setAttribute('raw', new THREE.BufferAttribute(new Float32Array(n).fill(raw), 1)); g.applyMatrix4(base); bag.push(g); };
/** A box with worn-off edges (e), or a plain one. */
const box = (x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, colour = C.conc, raw = 1, e = 0) => {
  if (!e) { keep(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), colour, raw); return; }
  const s = new THREE.Shape(), a = x0 + e, b = x1 - e, c = y0 + e, d = y1 - e; s.moveTo(a, c); s.lineTo(b, c); s.lineTo(b, d); s.lineTo(a, d); s.closePath();
  keep(new THREE.ExtrudeGeometry(s, { depth: z1 - z0 - 2 * e, bevelEnabled: true, bevelThickness: e, bevelSize: e, bevelSegments: 1 }).translate(0, 0, z0 + e), colour, raw); };
const rod = (a: V3, b: V3, r: number, colour: number, seg = 10) => { const p = new THREE.Vector3(...a), d = new THREE.Vector3(...b).sub(p), l = d.length(); keep(new THREE.CylinderGeometry(r, r, l, seg).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize())).translate(...p.addScaledVector(d, l / 2).toArray() as V3), colour, PAINT); };

// ---- the blocks. Round the middle of a cell's floor: x along the wall, y up, z out through it ----
const H = 1.5, W = 0.15, IN = H - W, TOP = 2.75, F0 = H - W, F1 = H + W;
const holes = (xs: number[], ys: number[], z: number) => { for (const x of xs) for (const y of ys) keep(new THREE.CircleGeometry(0.022, 8).translate(x, y, z + 0.003), C.seam, 0); };
const seam = (x0: number, x1: number, y0: number, y1: number, z: number) => box(x0, x1, y0, y1, z - 0.01, z + 0.002, C.seam, 0);
/** What every outer wall has: a proud foot, joints of the casting and the holes of its ties, outside; plain inside. */
const face = (skip?: (x: number, y: number) => boolean) => { for (const x of [-IN + 0.35, 0.02 + 0, IN - 0.35]) for (const y of [0.75, 1.9, 2.5]) if (!skip?.(x, y)) holes([x], [y], F1); };
const B: Record<string, () => void> = {
  wall() { box(-IN, IN, 0, TOP, F0, F1); box(-IN, IN, 0, 0.35, F1 - 0.01, F1 + 0.05, C.plinth, 1, 0.02); seam(-IN, IN, 1.594, 1.606, F1); seam(-0.006, 0.006, 0.35, TOP, F1); face(); },
  window() { box(-IN, IN, 0, 1, F0, F1); box(-IN, IN, 2.25, TOP, F0, F1); box(-IN, -0.6, 1, 2.25, F0, F1); box(0.6, IN, 1, 2.25, F0, F1); box(-IN, IN, 0, 0.35, F1 - 0.01, F1 + 0.05, C.plinth, 1, 0.02);
    box(-0.72, 0.72, 0.92, 1.0, F1 - 0.05, F1 + 0.07, C.light, 1, 0.015); box(-0.72, 0.72, 2.25, 2.34, F1 - 0.05, F1 + 0.06, C.light, 1, 0.015); face((x, y) => Math.abs(x) < 0.7 && y > 0.9 && y < 2.4);
    const flap = bag.length; box(-0.66, 0.66, -0.98, 0, 0, 0.035, C.green, 0, 0.01); for (const x of [-0.45, 0.45]) box(x - 0.03, x + 0.03, -0.95, 0.04, 0.03, 0.055, C.steel, 0); const tip = base.clone().multiply(new THREE.Matrix4().makeRotationX(-1.05).setPosition(0, 2.33, F1 + 0.06)).multiply(base.clone().invert()); for (const g of bag.slice(flap)) g.applyMatrix4(tip);
    for (const x of [-0.6, 0.6]) rod([x, 1.45, F1], [x, 1.93, F1 + 0.72], 0.012, C.steel, 6); },   // a steel flap over it, propped open
  door() { box(-IN, -0.65, 0, TOP, F0, F1); box(0.65, IN, 0, TOP, F0, F1); box(-0.65, 0.65, 2.2, TOP, F0, F1); for (const s of [-1, 1]) box(s * 0.68 - 0.05, s * 0.68 + 0.05, 0, 2.28, F0 - 0.02, F1 + 0.03, C.green, 0); box(-0.73, 0.73, 2.2, 2.3, F0 - 0.02, F1 + 0.03, C.green, 0); face((x) => Math.abs(x) < 0.7);
    box(-0.65, -0.59, 0.03, 2.18, F1 - 0.05, F1 + 1.12, C.green, 0, 0.01); box(-0.68, -0.56, 1.0, 1.05, F1 + 0.88, F1 + 1.0, C.steel, 0); },   // the leaf, standing open
  gate() { box(-IN, IN, 2.7, TOP, F0, F1); box(-IN, IN, 2.55, 2.72, F0 + 0.02, F1 + 0.08, C.green, 0, 0.01); rod([-IN, 2.62, F1 + 0.1], [IN, 2.62, F1 + 0.1], 0.03, C.steel); box(-IN, IN, 0, 0.02, F0, F1 + 0.2, C.steel, 0); for (let i = 0; i < 6; i++) for (const s of [-1, 1]) box(s * IN - 0.03, s * IN + 0.03, i * 0.4, i * 0.4 + 0.2, F0 - 0.01, F1 + 0.02, C.yellow, 0); },
  corner() { box(IN, F1, 0, 3, IN, F1, C.light, 1, 0.025); },
  band() { box(-IN, IN, -0.25, 0, F0, F1, C.light); box(-IN, IN, -0.1, 0.0, F1 - 0.02, F1 + 0.05, C.light, 1, 0.012); },
  floor() { box(-H, H, -0.25, 0, -H, H, C.slab); },
  slit_l() { slit(-IN, H, -1); }, slit_r() { slit(-H, IN, 1); },
  rampart() { box(-H, H, -0.3, 0.35, 1.0, 1.5, C.plinth, 1, 0.02); box(-H, H, 0.35, 3.4, 1.07, 1.43); box(-H, H, 3.4, 3.7, 1.0, 1.5, C.light, 1, 0.03); for (const s of [-1, 1]) box(s < 0 ? -H + 0.008 : H - 0.2, s < 0 ? -H + 0.2 : H - 0.008, 0.35, 3.4, 1.0, 1.5, C.conc, 1, 0.02);
    for (const z of [1.43]) { seam(-H + 0.2, H - 0.2, 1.894, 1.906, z); holes([-0.95, -0.3, 0.3, 0.95], [0.75, 1.5, 2.3, 3.05], z); } for (const s of [-1, 1]) box(s * 0.75 - 0.05, s * 0.75 + 0.05, 3.695, 3.72, 1.2, 1.3, C.seam, 0); },
  fuel() { box(-1.2, 1.2, 0, 0.28, -1.2, 1.2, C.plinth, 1, 0.03); box(-1.1, 1.1, 0.2, 0.285, -1.1, 1.1, C.seam, 0);
    keep(new THREE.CapsuleGeometry(0.62, 1.06, 5, 28).rotateZ(Math.PI / 2).scale(1, 1, 1).translate(0, 1.2, -0.38), C.green, 0); for (const x of [-0.5, 0.5]) { box(x - 0.09, x + 0.09, 0.28, 0.85, -0.95, 0.2, C.conc, 1, 0.02); keep(new THREE.TorusGeometry(0.625, 0.018, 6, 28).rotateY(Math.PI / 2).translate(x, 1.2, -0.38), C.steel, 0); }
    keep(new THREE.CylinderGeometry(0.24, 0.24, 0.12, 18).translate(0, 1.85, -0.38), C.steel, 0); rod([0.55, 1.75, -0.38], [0.55, 2.28, -0.38], 0.03, C.steel); keep(new THREE.CylinderGeometry(0.06, 0.06, 0.05, 10).translate(0.55, 2.27, -0.38), C.steel, 0);
    box(-0.02, 0.62, 0.28, 1.5, 0.55, 1.0, C.yellow, 0, 0.025); box(0.06, 0.54, 1.05, 1.38, 0.99, 1.01, C.dark, 0); box(0.12, 0.48, 1.18, 1.3, 1.005, 1.018, C.white, 0); box(-0.02, 0.62, 0.62, 0.68, 0.995, 1.008, C.seam, 0);
    rod([-0.35, 0.95, 0.3], [-0.35, 0.95, 0.75], 0.035, C.steel); rod([-0.35, 0.95, 0.75], [0, 0.95, 0.75], 0.035, C.steel); keep(new THREE.TorusGeometry(0.075, 0.014, 6, 16).translate(-0.35, 1.08, 0.75), C.red, 0); rod([-0.35, 0.95, 0.75], [-0.35, 1.08, 0.75], 0.012, C.steel);
    const hose = new THREE.CatmullRomCurve3([[0.62, 1.25, 0.78], [0.8, 1.25, 0.8], [0.88, 0.8, 0.85], [0.8, 0.42, 0.9], [0.7, 0.6, 0.95], [0.67, 1.0, 0.86]].map((p) => new THREE.Vector3(...p as V3))); keep(new THREE.TubeGeometry(hose, 28, 0.026, 8), C.dark, 0); box(0.62, 0.7, 0.95, 1.16, 0.8, 0.9, C.steel, 0, 0.01); },
  helipad() { box(-1.05, -0.65, 0, 0.012, -1.4, 1.4, C.white, 1); box(0.65, 1.05, 0, 0.012, -1.4, 1.4, C.white, 1); box(-0.65, 0.65, 0, 0.012, -0.2, 0.2, C.white, 1); keep(new THREE.RingGeometry(3.75, 4.05, 72).rotateX(-Math.PI / 2).translate(0, 0.012, 0), C.yellow, 1); },
};
function slit(x0: number, x1: number, s: number) { box(x0, x1, 0, 1.05, F0, F1); box(x0, x1, 2.3, TOP, F0, F1); box(x0, x1, 0, 0.35, F1 - 0.01, F1 + 0.05, C.plinth, 1, 0.02); seam(x0, x1, 0.694, 0.706, F1); box(x0, x1, 2.28, 2.42, F0 - 0.03, F1 + 0.05, C.steel, 0, 0.01); box(x0, x1, 1.0, 1.06, F0 - 0.03, F1 + 0.05, C.light, 1, 0.012); const e = s < 0 ? x0 : x1; box(e - 0.05, e + 0.05, 1.05, 2.3, F0 - 0.03, F1 + 0.05, C.steel, 0); }
/** The wall with pieces shot out of it, on the lines the game breaks it along. */
function broken(gone: number[]) {
  const xs = [-H, -0.75, 0, 0.75, H], ys = [-0.3, 0.35, 1.1, 1.9, 2.8, 3.7], r = (n: number) => (Math.sin(n * 91.7) * 4373.1 % 1 + 1) % 1;
  for (let j = 0; j < 5; j++) for (let i = 0; i < 4; i++) { const n = j * 4 + i; if (gone.includes(n)) continue; const open = (a: number, b: number) => a >= 0 && a < 4 && b >= 0 && b < 5 && gone.includes(b * 4 + a), nibble = (o: boolean, k: number) => (o ? 0.02 + 0.09 * r(n * 5 + k) : 0);
    const x0 = xs[i], x1 = xs[i + 1], y0 = ys[j], y1 = ys[j + 1], s = new THREE.Shape(), l = open(i - 1, j), R = open(i + 1, j), u = open(i, j + 1), d = open(i, j - 1), pt: [number, number][] = [];
    const side = (ax: number, ay: number, bx: number, by: number, o: boolean, k: number) => { const m = o ? 6 : 1; for (let t = 0; t < m; t++) { const f = t / m, off = o && t ? nibble(true, k * 7 + t) : 0; pt.push([ax + (bx - ax) * f + (ay === by ? 0 : (ax > (x0 + x1) / 2 ? -off : off)), ay + (by - ay) * f + (ax === bx ? 0 : (ay > (y0 + y1) / 2 ? -off : off))]); } };
    side(x0, y0, x1, y0, d, 1); side(x1, y0, x1, y1, R, 2); side(x1, y1, x0, y1, u, 3); side(x0, y1, x0, y0, l, 4); pt.forEach(([x, y], k) => (k ? s.lineTo(x, y) : s.moveTo(x, y)));
    const thick = j === 0 || j === 4 || false, z0 = thick ? 1.0 : 1.07; keep(new THREE.ExtrudeGeometry(s, { depth: thick ? 0.5 : 0.36, bevelEnabled: false }).translate(0, 0, z0), j === 0 ? C.plinth : j === 4 ? C.light : C.conc, 1); }
  for (const n of gone) { const i = n % 4, j = n >> 2; for (let k = 0; k < 2; k++) { const x = xs[i] + 0.2 + 0.36 * k, b = 0.12 * (r(n + k) - 0.5), up = gone.includes(n - 4) ? 0 : 0.22 + 0.3 * r(n * 3 + k); if (up) rod([x, ys[j] - 0.05, 1.2], [x + b, ys[j] + up, 1.2 + b * 1.4], 0.011, C.rust, 6); if (!gone.includes(n + 4) && j < 4) rod([x, ys[j + 1] + 0.05, 1.3], [x - b, ys[j + 1] - 0.2 - 0.25 * r(n + 9 * k), 1.3 + b], 0.011, C.rust, 6); } }
  for (let k = 0; k < 34; k++) { const a = 0.06 + 0.2 * r(k) ** 2, g = new THREE.DodecahedronGeometry(a, 0), out = r(k * 7) > 0.35; g.scale(1.3, 0.8, 1).rotateY(k).rotateX(k * 0.7).translate(-0.4 + (r(k * 3) - 0.5) * 3.2, a * 0.45, out ? 1.7 + 1.7 * r(k * 5) ** 1.5 : 0.75 - 1.2 * r(k * 5)); keep(g, k % 3 ? C.conc : C.light, 1); }
}
const sign = (text: string, w: number, h: number, colour = '#d8d6cd') => { const c = document.createElement('canvas'); c.width = 1024; c.height = Math.round(1024 * h / w); const x = c.getContext('2d')!; x.fillStyle = colour; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `800 ${c.height * 0.9}px "Arial Narrow", Arial`; x.fillText(text, 512, c.height * 0.54, 1000); x.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 900; i++) { x.globalAlpha = 0.5; x.fillRect(Math.random() * 1024, Math.random() * c.height, 5 * Math.random(), 5 * Math.random()); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, transparent: true, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -2 })); m.receiveShadow = true; return m; };
const stencil = (text: string, w: number, h: number, x: number, y: number, z: number, turn: number, colour?: string) => { const m = sign(text, w, h, colour); m.position.set(x, y, z); m.rotation.y = turn * Math.PI / 180; scene.add(m); };

let blocks = 0, tris = 0; const Y = 0.0625, up = new THREE.Vector3(0, 1, 0);
for (const h of layout.houses) {
  const house = new THREE.Matrix4().makeRotationAxis(up, h.turns * Math.PI / 2).setPosition(h.x, Y, h.z); let n = 0;
  for (const [kind, i, j, f, s] of h.blocks as [string, number, number, number, number][]) {
    base.makeRotationAxis(up, s * Math.PI / 2).setPosition((i + 0.5 - h.w / 2) * 3, f * 3, (j + 0.5 - h.d / 2) * 3).premultiply(house); blocks++;
    if (h.name === 'wall 0 end' && kind === 'rampart' && n++ === 2) broken([9, 10, 13, 14, 15, 17, 18, 6, 19]); else B[kind]();
    if (h.name === 'apron' && kind === 'floor') { box(-H, H, 0.0005, 0.002, H - 0.012, H + 0.012, C.seam, 0); box(H - 0.012, H + 0.012, 0.0005, 0.002, -H, H, C.seam, 0); }
  }
}
// ---- what the drawing adds to the game's blocks: marked "new" in the notes ----
base.identity(); const world = (q4: number, x: number, z: number) => { for (let k = 0; k < q4; k++) [x, z] = [z, -x]; return [x, z] as const; };
for (const g of [0, 1]) { const [x, z] = world(g, 10.5, -38.75); base.makeRotationAxis(up, g * Math.PI / 2).setPosition(x, Y, z);
  for (const s of [-1, 1]) { box(s * 4.75 - 0.25, s * 4.75 + 0.25, -0.3, 4.1, -0.3, 0.3, C.light, 1, 0.04); for (let i = 0; i < 5; i++) box(s * 4.75 - 0.257, s * 4.75 + 0.257, 0.2 + i * 0.4, 0.4 + i * 0.4, -0.307, 0.307, i & 1 ? C.dark : C.yellow, 0); rod([s * 4.75, 4.1, 0], [s * 4.75, 4.3, 0], 0.05, C.steel); keep(new THREE.SphereGeometry(0.12, 14, 10).translate(s * 4.75, 4.38, 0), C.white, 0); }
  box(-4.5, 4.5, -0.02, 0.012, 0.42, 0.62, C.steel, 0); const X = 5.05; for (const y of [0.18, 1.35, 2.55]) rod([X, y, 0.55], [X + 8.6, y, 0.55], 0.045, C.green); for (let i = 0; i < 24; i++) rod([X + 8.6 * i / 23, 0.18, 0.55], [X + 8.6 * i / 23, 2.75, 0.55], i % 23 ? 0.018 : 0.05, C.green, 6); }   // the steel leaf, slid open behind the wall
base.identity();
for (const [x, y, z, sx, sy, sz] of [[-23, 3, 32.5, 1.3, 0.7, 0.9], [-13, 3, 33.6, 0.9, 0.55, 0.9]] as number[][]) { box(x - sx / 2, x + sx / 2, y + Y, y + Y + sy, z - sz / 2, z + sz / 2, C.steel, 0, 0.03); for (let i = 1; i < 5; i++) box(x - sx / 2 + 0.06, x + sx / 2 - 0.06, y + Y + sy * i / 5, y + Y + sy * i / 5 + 0.03, z - sz / 2 - 0.006, z - sz / 2, C.dark, 0); }
stencil('HANGAR', 5.5, 0.75, 25.83, 5.2, 16.5, -90);
stencil('BARRACKS', 3.2, 0.42, -18, 2.52, 28.33, 180);
const solid = new THREE.Mesh(mergeGeometries(bag)!, mat); tris = solid.geometry.attributes.position.count / 3; solid.castShadow = solid.receiveShadow = true; scene.add(solid);

// ---- the ground ----
const ground = new THREE.MeshStandardMaterial({ roughness: 1 }); ground.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = (modelMatrix * vec4(position, 1.)).xyz;');
  s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vAt; float h2(vec2 p) { vec3 a = fract(vec3(p.xyx) * .1031); a += dot(a, a.yzx + 33.33); return fract((a.x + a.y) * a.z); }
    float n2(vec2 x) { vec2 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1,0)), f.x), mix(h2(i + vec2(0,1)), h2(i + 1.), f.x), f.y); } float f2(vec2 p) { return .45 * n2(p) + .28 * n2(p * 2.3) + .17 * n2(p * 5.1) + .1 * n2(p * 13.); }`).replace('#include <color_fragment>', `
    { vec2 p = vAt.xz; float a = f2(p * .25), b = f2(p * 3.), e = max(abs(p.x), abs(p.y)) + (a - .5) * 5.; vec3 grass = mix(vec3(.045, .065, .02), vec3(.11, .115, .045), a) * (.6 + .8 * b), gravel = mix(vec3(.21, .19, .155), vec3(.14, .125, .1), a) * (.7 + .6 * b);
      float road = min(max(abs(p.x - 10.5) - 3.4, p.y + 20.), max(abs(p.y + 10.5) - 3.4, p.x + 20.)) + (a - .5) * 2.; float yard = 1. - smoothstep(37.5, 40.5, e); float k = max(yard * smoothstep(.72, .55, f2(p * .12 + 9.)), smoothstep(.6, -.4, road)); diffuseColor.rgb = mix(grass, gravel, k); }`); };
const land = new THREE.Mesh(new THREE.PlaneGeometry(900, 900).rotateX(-Math.PI / 2), ground); land.receiveShadow = true; scene.add(land);

// ---- the models that stand in it ----
const ktx2 = new KTX2Loader().setTranscoderPath('/basis/').detectSupport(renderer), gltf = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
declare const __REPO__: string; const near = (dir: string) => `/@fs/${dir[0] === "-" ? __REPO__.replace(/-[a-z]+$/, "") : __REPO__}${dir}`, missing: string[] = [];
const at = async (path: string, spots: { x: number; z: number; yaw: number }[], y = Y) => { try { const g = await gltf.loadAsync(near(path)); spots.forEach((s, i) => { const o = i ? cloneScene(g.scene) : g.scene; o.position.set(s.x, y, s.z); o.rotation.y = s.yaw; o.traverse((m) => { if (m instanceof THREE.Mesh) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; } }); scene.add(o); }); } catch { missing.push(path); } };
import { clone as cloneScene } from 'three/examples/jsm/utils/SkeletonUtils.js';
const { yard, guns } = layout;
await Promise.all([
  at('/art/vehicles/attack_heli_generic/export/attack_heli_generic_lod1.glb', yard.pads.slice(0, 2)), at('/art/vehicles/patrol_generic/export/patrol_generic_lod1.glb', yard.cars),
  at('-tank/art/vehicles/tank_generic/export/tank_generic_lod1.glb', [yard.tank]), at('-transport/art/vehicles/transport_heli_generic/export/transport_heli_generic_lod1.glb', yard.pads.slice(2, 3)),
  at('-guns/art/emplacements/aa_gun_generic/export/aa_gun_generic_lod0.glb', guns.filter((g) => !g.kind)), at('-guns/art/emplacements/at_gun_generic/export/at_gun_generic_lod0.glb', guns.filter((g) => g.kind)),
]);
const camera = new THREE.PerspectiveCamera(view.fov, innerWidth / innerHeight, 0.1, 700); camera.position.set(...view.eye); camera.lookAt(...view.at); camera.updateMatrixWorld();
if (view.labels) for (const [t, x, y, z] of [['Gate', 10.5, 4.6, -39], ['Second gate', -39, 4.6, -10.5], ['Corner bunker, anti-air gun', -36, 5.5, -36], ['Wall bunker, anti-tank gun', 0, 3.4, -36], ['Wall, 3.7 m', 30, 4, -39], ['Helicopter fuel', 0, 2.8, 0], ['Helipad', 12, 1.5, 12], ['Hangar', 32, 6.6, 16.5], ['Vehicle fuel', 35.5, 2.8, 16.5], ['Barracks', -18, 3.8, 33]] as [string, number, number, number][]) { if (t === 'Vehicle fuel') continue; const p = new THREE.Vector3(x, y, z).project(camera), e = document.createElement('div'); e.className = 'l'; e.textContent = t; e.style.left = `${(p.x + 1) / 2 * innerWidth}px`; e.style.top = `${(1 - p.y) / 2 * innerHeight - 24}px`; document.body.append(e); }
renderer.render(scene, camera); renderer.render(scene, camera);
document.getElementById('info')!.textContent = `done: ${blocks} blocks, ${tris} triangles in the drawing; missing: ${missing.join(' ') || 'none'}`;
