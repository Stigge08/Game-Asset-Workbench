/**
 * House blocks in the renderer the game uses: one material for every solid surface, one for glass.
 *
 *   /houses.html?set=kit|game&view=front|village|slate|…&level=auto|near|far&still=1&sun=0&open=0&ground=12&roof=1
 *   &broken=0.4  seconds since the front windows broke (empty: whole) · &outwards=1 broken from the room
 *   &shadow=near  near blocks throw their own shadow (normally the far ones do) · &time=1 GPU time · &shader=far|lean|plain on every block (lean: near, with half the noise)
 *
 * The material below is the reference for integrators. Each face carries a surface number (_SURFACE); the three
 * maps of all surfaces lie in three texture arrays; a small table per look (plaster, stone, boards) turns the number into layer and
 * tint, and every instance names its look. So all houses share one material, and each block is one draw call.
 * `set=game` builds the game's own village through the package's table.json (house-table.ts).
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { WindowBurst, type WindowBreak } from './window-break';
import { nodesOf, spot, type Table } from './house-table';

const kit = import.meta.glob(['../../art/buildings/village/export/*.glb', '../../art/buildings/village/export/textures/*.ktx2'], { eager: true, query: '?url', import: 'default' }) as Record<string, string>;
const url = (end: string) => { const k = Object.keys(kit).find((p) => p.endsWith(end)); if (!k) throw new Error(`${end} is missing: export the blocks and bake the surfaces first`); return kit[k]; };
const q = new URLSearchParams(location.search), still = q.has('still'), info = document.getElementById('info')!;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.25;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xa9c0d6); scene.fog = new THREE.Fog(0xa9c0d6, 60, 420);
const camera = new THREE.PerspectiveCamera(40, 1, 0.05, 900), controls = new OrbitControls(camera, renderer.domElement);
scene.add(new THREE.HemisphereLight(0xdfe6f0, 0x8b877c, 3.0));
const sun = new THREE.DirectionalLight(0xfff6ea, 4.4); sun.castShadow = true; sun.shadow.mapSize.set(8192, 4096); sun.shadow.bias = -0.0001; sun.shadow.normalBias = 0.02;
Object.assign(sun.shadow.camera, { left: -24, right: 26, top: 20, bottom: -20, near: 1, far: 120 }); scene.add(sun, sun.target);

const LAYERS = ['stone', 'plaster', 'boards', 'core', 'slate', 'shingle'] as const;
const [STONE, PLASTER, BOARDS, CORE, SLATE, SHINGLE] = [0, 1, 2, 3, 4, 5];
type Tint = [number, number, number, number];                        // colour, layer
const pack = (f: string) => Object.entries(import.meta.glob(['../../art/buildings/village/export/*.json', '../../art/buildings/village/test_houses.json'], { eager: true, import: 'default' })).find(([k]) => k.endsWith(f))![1];
const nodeTable = pack('/table.json') as Table, village = pack('/test_houses.json') as { kinds: string[]; houses: { x: number; y: number; z: number; t: number; w: number; d: number; m: number; b: number[][] }[] }, farFrom = (pack('/manifest.json') as { farFromMetres: number }).farFromMetres;
const leaves = (Object.values(import.meta.glob('../../art/buildings/village/export/leaves.json', { eager: true, import: 'default' }))[0] as { leaves: Record<string, { block: string; hinge: number[]; opensDegrees: number; besideSideWallDegrees: number }> }).leaves;
interface Look { outer: Tint; cover: Tint; under?: Tint; paint: [number, number, number] }
const LOOKS: Record<string, Look> = {                                // the order is the game's: PLASTER, STONE, WOOD
  plaster: { outer: [1.38, 1.30, 1.12, PLASTER], cover: [.84, .92, .93, SLATE], under: [1.75, 1.74, 1.74, STONE], paint: [.20, .042, .030] },
  stone: { outer: [1.75, 1.76, 1.80, STONE], cover: [.84, .92, .93, SLATE], paint: [.045, .105, .078] },
  boards: { outer: [1.45, 1.36, 1.24, BOARDS], cover: [1.15, 1.10, 1.02, SHINGLE], paint: [.13, .145, .15] },
};
/** Surface numbers 0 to 11: outer, inner, wood, paint, core, cut stone, glass, iron, sill, bare planks, floor boards, roof cover. */
const table = (l: Look): Tint[] => [l.outer, [1.25, 1.24, 1.18, PLASTER], [.58, .47, .38, BOARDS], [1.4, 1.3, 1.2, BOARDS], [1.2, 1.17, 1.12, CORE], [1.75, 1.76, 1.78, STONE], [0, 0, 0, 0], [.026, .021, .019, -1], [.62, .64, .67, PLASTER], [1.12, 1.0, .86, BOARDS], [1.0, .92, .82, BOARDS], l.cover];

/** Joins single KTX2 textures of equal size and format into one array. */
function stack(t: THREE.CompressedTexture[], srgb: boolean) {
  const mips = t[0].mipmaps!.map((m, i) => {
    const part = t.map((x) => x.mipmaps![i].data as Uint8Array), data = new Uint8Array(part.reduce((s, p) => s + p.length, 0)); let o = 0;
    for (const p of part) { data.set(new Uint8Array(p.buffer, p.byteOffset, p.byteLength), o); o += p.length; }
    return { data, width: m.width, height: m.height };
  });
  const a = new THREE.CompressedArrayTexture(mips as unknown as ImageData[], t[0].image.width, t[0].image.height, t.length, t[0].format as THREE.CompressedPixelFormat, t[0].type);
  a.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; a.wrapS = a.wrapT = THREE.RepeatWrapping; a.anisotropy = 16; a.minFilter = THREE.LinearMipmapLinearFilter; a.magFilter = THREE.LinearFilter; a.needsUpdate = true;
  return { a, bytes: mips.reduce((s, m) => s + m.data.length, 0) };
}

const HEAD = /* glsl */`
  precision highp sampler2DArray;
  uniform sampler2DArray tAlbedo, tNormal, tArh; uniform vec4 uTable[36], uUnder[3]; uniform vec3 uPaint[3]; uniform float uNeed[3];
  varying vec2 vTile; varying float vSurface, vLook; varying vec4 vPaint; varying vec3 vWorld;
  float hHash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float hNoise(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(mix(hHash(i), hHash(i + vec3(1, 0, 0)), f.x), mix(hHash(i + vec3(0, 1, 0)), hHash(i + vec3(1, 1, 0)), f.x), f.y),
               mix(mix(hHash(i + vec3(0, 0, 1)), hHash(i + vec3(1, 0, 1)), f.x), mix(hHash(i + vec3(0, 1, 1)), hHash(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
  #if defined(HOUSE_FAR) || defined(HOUSE_LEAN)
  float hSum(vec3 p) { return .5 + (hNoise(p) - .5) * .70 + (hNoise(p * 2.03 + 7.) - .5) * .36; }                 // two octaves, spread like the four
  #else
  float hSum(vec3 p) { return hNoise(p) * .52 + hNoise(p * 2.03 + 7.) * .27 + hNoise(p * 4.1 + 3.) * .14 + hNoise(p * 8.3) * .07; }
  #endif
  vec3 houseNormal; float houseRough, houseAo;`;

const COLOUR = /* glsl */`
  int id = int(vSurface + .5), look = int(vLook + .5); vec4 row = uTable[look * 12 + id]; float layer = max(row.a, 0.);
  #ifdef HOUSE_FAR
  vec3 alb = texture(tAlbedo, vec3(vTile, layer)).rgb, nor = vec3(.5, .5, 1.), arh = vec3(.86, .86, .5);      // one read; the other two maps only matter up close
  #else
  vec3 alb = texture(tAlbedo, vec3(vTile, layer)).rgb, nor = texture(tNormal, vec3(vTile, layer)).xyz, arh = texture(tArh, vec3(vTile, layer)).rgb;
  #endif
  alb *= row.rgb; if (row.a < 0.) { alb = row.rgb; nor = vec3(.5, .5, 1.); arh = vec3(1., .85, .5); }
  float room = vPaint.g, wear = vPaint.b, streak = 1. - vPaint.a, n = hSum(vWorld * 1.6), big = hSum(vWorld * .55);
  // Fine grain up close, where 3 mm per pixel is too coarse for wood; it fades out before it can shimmer.
  #ifndef HOUSE_FAR
  if ((layer == 2. || layer == 5.) && row.a >= 0.) { vec2 g = vTile * 3.; float seen = 1. - smoothstep(.15, .55, max(length(vec2(dFdx(g.x), dFdy(g.x))) * 420., length(vec2(dFdx(g.y), dFdy(g.y))) * 14.));
    if (seen > 0.) { float l = hNoise(vec3(g.x * 420., g.y * 9., 3.)) * .6 + hNoise(vec3(g.x * 170., g.y * 5., 9.)) * .4; alb *= mix(1., .62 + .76 * l, seen * .75) * (1. - .45 * seen * smoothstep(.70, .80, l)); } }
  #endif
  // Paint flakes off along the grain, from some boards more than from others (wear).
  if (id == 3) alb = mix(uPaint[look] * (.8 + .4 * n), alb, smoothstep(.835, .885, arh.b * .45 + hSum(vWorld * vec3(13., 1.3, 13.)) * .80 + n * .20 + (wear - .35) * .26 + .16 * (1. - smoothstep(.0, .55, vWorld.y))));
  #ifdef HOUSE_FAR
  if (id == 3) alb *= .88;                                               // the straps and joints the far shutters lack
  #endif
  // The outer coat has come off where the wear allows it: plaster over stone outside, plaster over rubble inside.
  vec4 under = id == 0 ? uUnder[look] : vec4(1.2, 1.2, 1.2, 3.); float need = id == 0 ? uNeed[look] : id == 1 ? 1.05 : 9.;
  if (need < 5.) { float k = wear * .75 + n + (big - .5) * .5 + (hSum(vWorld * 13.) - .5) * .22, f = smoothstep(need, need + .015, k); vec3 at = vec3(vTile, under.a);
    alb *= 1. + .22 * smoothstep(need - .03, need - .005, k);          // the broken edge is clean and catches the light
    alb = mix(alb, texture(tAlbedo, at).rgb * under.rgb * mix(.45, 1., smoothstep(need, need + .07, k)), f);
    #ifndef HOUSE_FAR
    nor = mix(nor, texture(tNormal, at).xyz, f); arh = mix(arh, texture(tArh, at).rgb, f);
    #endif
  }
  // Weather, in world space, so nothing repeats with the 3 m tile. Height is measured from the foot of the house.
  // Floor boards: dark in the corners, worn pale where people walk, with dust.
  if (id == 10) { alb *= 1. + .55 * smoothstep(.88, 1., wear);          // the front edges of the steps, polished by boots
    float tread = smoothstep(.40, .62, big * .8 + n * .3 + (wear - .5) * .35); alb *= mix(vec3(.62, .58, .54), vec3(1.12, 1.10, 1.06), tread); arh.g = mix(arh.g, .62, tread * .5); alb = mix(alb, vec3(.20, .175, .14), .30 * smoothstep(.54, .72, hSum(vWorld * 2.6 + 11.) + (1. - arh.r) * .30 + (hSum(vWorld * 21.) - .5) * .25 - tread * .10)); }
  else if (row.a >= 0.) { float outside = 1. - room; bool plank = layer == 2. || layer == 5.; vec3 fine = vWorld * (plank ? vec3(9., .8, 9.) : vec3(5.));
    float speck = hSum(fine), h = max(vWorld.y, .16) - (n - .5) * 1.1 - (big - .5) * .8 - (plank ? (speck - .5) * .8 : 0.);
    alb *= mix(vec3(1.), mix(vec3(.80, .79, .77), vec3(1.10, 1.08, 1.05), smoothstep(.32, .68, big)), .4 + .6 * outside);
    float run = smoothstep(0., .22, hSum(vWorld * vec3(12., .30, 12.)) - .86 + .50 * streak) * outside; alb *= mix(vec3(1.), vec3(.62, .59, .52), run);      // rain runs, below sills and eaves
    alb *= mix(vec3(1.), vec3(.56, .53, .46), (1. - smoothstep(.0, .75, h)) * (.3 + .7 * outside));
    alb = mix(alb, vec3(.075, .088, .036), (plank ? .22 : .5) * outside * (1. - smoothstep(.10, .60, h)) * smoothstep(.30, .42, speck - arh.r * .22));
    alb = mix(alb, vec3(.105, .092, .068), .6 * outside * (1. - smoothstep(-.20, .25, h))); }
  // The roof. wear: 0 to .45 is a slab's own number, .5 a slab cut by the block's edge, 1 the ridge.
  if (id == 11) { float own = wear > .47 ? .5 : wear / .45; bool top = wear > .9;
    alb *= (.74 + .46 * own) * (own > .95 ? 1.45 : own < .05 ? .62 : 1.); if (top) alb *= layer == 5. ? vec3(.40, .40, .42) : vec3(.60, .60, .62);
    alb *= mix(vec3(.60, .62, .60), vec3(1.10), smoothstep(.34, .62, big * .8 + n * .2));                     // broad damp and dry areas
    float moss = smoothstep(.60, .70, big * .50 + hSum(vWorld * 2.3 + 5.) * .46 + (1. - arh.r) * .22 + (hSum(vWorld * 19.) - .5) * .42 + (own < .16 ? .05 : 0.) - (arh.b - .5) * .10);
    #ifdef HOUSE_FAR
    float lap = fract(vTile.y * 16.); alb *= .86 * (1. - .45 * (1. - smoothstep(.10, .22, lap))); moss *= .7;                 // the edge of each course, which the near blocks have as shape
    #endif
    alb = mix(alb, mix(vec3(.040, .046, .021), vec3(.084, .088, .034), hSum(vWorld * 31.)), .88 * moss); arh.g = mix(arh.g, .95, moss); }
  if (id == 8 && wear > .9) alb = mix(alb * vec3(.40, .39, .36), vec3(.115, .118, .088), .6 * smoothstep(.52, .62, hSum(vWorld * 9.)));     // the chimney's hood: soot and lichen
  if (id == 5) { float clump = hSum(vWorld * 38.), soil = smoothstep(.62, .74, wear + (hSum(vWorld * 7.) - .5) * 1.5 + (clump - .5) * 1.1 + (.5 - arh.b) * .4); alb = mix(alb, mix(vec3(.060, .050, .034), vec3(.056, .061, .029), smoothstep(.45, .6, n)) * (.45 + 1.1 * clump), .85 * soil); }   // soil and moss on the ledge of the foot
  houseAo = arh.r * vPaint.r; houseRough = arh.g; houseNormal = nor * 2. - 1.;
  diffuseColor.rgb = alb * mix(1., vPaint.r, .5);`;

const NORMAL = /* glsl */`
  { vec3 dx = dFdx(-vViewPosition), dy = dFdy(-vViewPosition); vec2 du = dFdx(vTile), dv = dFdy(vTile);
    vec3 p1 = cross(dy, normal), p2 = cross(normal, dx), T = p1 * du.x + p2 * dv.x, B = -(p1 * du.y + p2 * dv.y);  // image up is -v
    float s = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-12)) * faceDirection; normal = normalize(T * s * houseNormal.x + B * s * houseNormal.y + normal * max(houseNormal.z, .2)); }`;

function material(maps: Record<string, THREE.Texture>, far: boolean) {
  const looks = Object.values(LOOKS);
  const m = new THREE.MeshStandardMaterial({ metalness: 0, shadowSide: THREE.FrontSide })          // back faces as casters leak light at the joints;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { tAlbedo: { value: maps.albedo }, tNormal: { value: maps.normal }, tArh: { value: maps.arh }, uTable: { value: looks.flatMap((l) => table(l).map((r) => new THREE.Vector4(...r))) }, uUnder: { value: looks.map((l) => new THREE.Vector4(...(l.under ?? l.outer))) }, uPaint: { value: looks.map((l) => new THREE.Vector3(...l.paint)) }, uNeed: { value: looks.map((l) => (l.under ? .75 : 9)) } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float _surface, look; attribute vec4 color; varying vec2 vTile; varying float vSurface, vLook; varying vec4 vPaint; varying vec3 vWorld;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vTile = uv; vSurface = _surface; vLook = look; vPaint = color; vec4 hw = vec4(position, 1.);
        #ifdef USE_INSTANCING
          hw = instanceMatrix * hw;
        #endif
        vWorld = (modelMatrix * hw).xyz;
        if (_surface > 10.5 && _surface < 11.5 && color.b < .47) {  // every whole slab gets its own number, different in each block
          vec4 seat = vec4(0., 0., 0., 1.);
          #ifdef USE_INSTANCING
            seat = instanceMatrix * seat;
          #endif
          vPaint.b = .45 * fract(sin(dot(floor(seat.xyz * 4. + .5), vec3(12.99, 78.23, 37.72)) + color.b * 971.) * 437.585); }
        if (_surface > 31.5) {                                             // a gable: shift its pattern by its place along the wall and up it, so it runs on
          vSurface = _surface - 32.; vec4 at = vec4(0., 0., 0., 1.); vec3 way = vec3(1., 0., 0.);
          #ifdef USE_INSTANCING
            at = instanceMatrix * at; way = normalize(mat3(instanceMatrix) * way);
          #endif
          vTile += vec2((normal.z > 0. ? 1. : -1.) * dot(at.xyz, way), -at.y) / 3.; }
        else if (_surface > 15.5) {                                             // a door leaf: its hinge stays put, so stains measured from there do not swim
          vSurface = _surface - 16.; vec4 pivot = vec4(0., 0., 0., 1.);
          #ifdef USE_INSTANCING
            pivot = instanceMatrix * pivot;
          #endif
          vWorld = (modelMatrix * pivot).xyz + position; }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${HEAD}`).replace('#include <map_fragment>', COLOUR)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = houseRough;').replace('#include <normal_fragment_maps>', NORMAL)
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= houseAo; reflectedLight.indirectSpecular *= houseAo; reflectedLight.directSpecular *= .5;');
  };
  const lean = !far && q.get('shader') === 'lean'; if (far || lean) m.defines = { ...m.defines, [far ? 'HOUSE_FAR' : 'HOUSE_LEAN']: '' };
  m.customProgramCacheKey = () => (far ? 'house-far' : lean ? 'house-lean' : 'house-solid');
  return m;
}

async function main() {
  const ktx2 = new KTX2Loader().setTranscoderPath('/basis/').detectSupport(renderer), gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); let bytes = 0; const maps: Record<string, THREE.Texture> = {};
  await Promise.all((['albedo', 'normal', 'arh'] as const).map(async (map) => { const s = stack(await Promise.all(LAYERS.map((l) => ktx2.loadAsync(url(`/${l}_${map}.ktx2`)))), map === 'albedo'); maps[map] = s.a; bytes += s.bytes; }));
  const fine = await gltf.loadAsync(url('village_blocks.glb'));
  const glass = new THREE.MeshStandardMaterial({ color: 0x0b1011, roughness: .08, envMapIntensity: 1 }), clear = new THREE.MeshStandardMaterial({ color: 0xc4d6da, roughness: .06, side: THREE.DoubleSide, transparent: true, opacity: .5 }), plain = new THREE.MeshStandardMaterial({ color: 0x8a857a, roughness: .9 }), near = q.get('shader') === 'plain' ? plain : material(maps, q.get('shader') === 'far'), solid = [near, q.get('shader') === 'plain' ? plain : material(maps, q.get('shader') !== 'near')];
  const NAMES = Object.keys(LOOKS), game = q.get('set') === 'game';
  const parts = new Map<string, { g: THREE.BufferGeometry; glass: boolean }[]>(), tris: Record<string, number> = {};
  for (const n of fine.scene.children) { const list: { g: THREE.BufferGeometry; glass: boolean }[] = []; n.traverse((o) => { if (o instanceof THREE.Mesh) list.push({ g: o.geometry, glass: (o.material as THREE.Material).name === 'glass' }); }); parts.set(n.name, list); tris[n.name] = list.reduce((s, l) => s + l.g.index!.count / 3, 0); }

  interface Item { node: string; look: number; at: THREE.Matrix4; top: boolean; house: number; broken?: boolean }
  const items: Item[] = [], panes: { x: number; look: string }[] = []; let roofing = false;
  const put = (look: string, name: string, x: number, z: number, turn = 0, y = 0) => { items.push({ node: name, look: NAMES.indexOf(look), at: new THREE.Matrix4().makeRotationY(turn * Math.PI / 180).setPosition(x, y, z), top: roofing, house: -1 }); };
  /** A room of 2 x 1 squares, open at the top. Turns are counterclockwise from above; the front looks to +z. */
  const room = (look: string, x: number, front: string[]) => {
    const trim = look === 'boards' ? 'trim' : 'quoin';
    front.forEach((b, i) => { const c = x + 1.5 + 3 * i; put(look, b, c, 0); if (b === 'window') { items.at(-1)!.broken = false; put(look, 'window_open', c, 0); items.at(-1)!.broken = true; panes.push({ x: c, look }); } put(look, 'wall', c, -3, 180); for (const [z, t] of [[0, 0], [-3, 180]]) { put(look, 'band', c, z, t, 2.75); put(look, 'base', c, z, t); } put(look, 'floor', c, -1.5); });
    for (const z of [0, -3]) for (let i = 0; i < 3; i++) { put(look, 'corner', x + 3 * i, z, z ? (i === 0 ? -90 : 180) : i === 2 ? 90 : 0); put(look, 'base_corner', x + 3 * i, z); if (i === 1) put(look, 'joint', x + 3, z, 0, 2.75); }
    for (const [cx, t] of [[x, -90], [x + 6, 90]]) { put(look, 'wall', cx, -1.5, t); put(look, 'band', cx, -1.5, t, 2.75); put(look, 'base', cx, -1.5, t); }
    put(look, 'base', x + 3, -1.5, 90); put(look, trim, x, 0, 0); put(look, trim, x + 6, 0, 90); put(look, trim, x + 6, -3, 180); put(look, trim, x, -3, -90);
  };
  /** Two storeys, 2 x 2 squares, front left open to look inside; the stairs climb away from the front along the right wall. */
  const tall = (look: string, x: number) => {
    for (const y of [0, 3]) {
      for (const [dz, i] of [[-1.5, 0], [-4.5, 1]]) { put(look, i && y ? 'window' : 'wall', x, dz, -90, y); put(look, 'wall', x + 6, dz, 90, y); put(look, y || i ? 'wall' : 'window', x + 1.5 + 3 * i, -6, 180, y); }
      for (const [cx, cz, t] of [[0, 0, 0], [6, 0, 90], [6, -6, 180], [0, -6, -90]]) { put(look, 'corner', x + cx, cz, t, y); put(look, 'quoin', x + cx, cz, t, y); }
      put(look, 'corner', x, -3, -90, y); put(look, 'corner', x + 6, -3, 90, y); put(look, 'corner', x + 3, -6, 180, y);
      for (const [cx, cz, t] of [[1.5, 0, 0], [4.5, 0, 0], [1.5, -6, 180], [4.5, -6, 180], [0, -1.5, -90], [0, -4.5, -90], [6, -1.5, 90], [6, -4.5, 90], [3, -1.5, 90], [3, -4.5, 90], [1.5, -3, 0], [4.5, -3, 0]]) { if (!y) put(look, 'base', cx + x, cz, t); if (y || cx !== 4.5 || cz !== -3) put(look, 'band', cx + x, cz, t, y + 2.75); }
      for (const [cx, cz] of [[3, -3], [3, 0], [3, -6], [0, -3], [6, -3]]) put(look, 'joint', x + cx, cz, 0, y + 2.75); if (!y) put(look, 'base_corner', x + 3, -3);
      put(look, 'floor', x + 1.5, -1.5, 0, y); put(look, 'floor', x + 1.5, -4.5, 180, y); if (!y) { put(look, 'floor', x + 4.5, -1.5, 180); put(look, 'floor', x + 4.5, -4.5); }
    }
    put(look, 'corner', x + 3, 0, 0); put(look, 'stairs', x + 4.5, -3); put(look, 'floor_stairs', x + 4.5, -3, 0, 3);
    for (const z of [1.233, -.099, -1.433]) put(look, 'rail', x + 4.41, z - 3, 90, 3); put(look, 'rail', x + 5.145, 1.94 - 3, 0, 3);
  };
  /** Pitched roof over nx x ny squares, ridge along x: the same rules as house() in scripts/blocks.py. */
  const roof = (look: string, x: number, nx: number, ny: number, top: number, stack = -1) => {
    roofing = true; const W = 3 * nx, D = 3 * ny;
    for (const [turn, z0, d] of [[0, 0, 1], [180, -D, -1]]) for (let r = 0; r < ny; r++) {
      const z = z0 - d * 1.5 * r, y = top + 1.05 * r;
      for (let i = 0; i < nx; i++) { put(look, 'roof', x + 1.5 + 3 * i, z, turn, y); if (!r) put(look, 'eaves', x + 1.5 + 3 * i, z, turn, y); }
      for (const side of [0, 1]) { const lr = (side === 0) === (d > 0) ? 'l' : 'r', t = side ? 90 : -90, gz = z0 - d * (r + .5) * 1.5;
        put(look, `verge_${lr}`, x + W * side, z, turn, y); if (!r) put(look, `eaves_${lr}`, x + W * side, z, turn, y);
        put(look, (d < 0) === (side === 0) ? 'gable_l' : 'gable_r', x + W * side, gz, t, y); for (let k = 0; k < r; k++) put(look, 'gable_fill', x + W * side, gz, t, top + 1.05 * k); }
    }
    for (let i = 0; i < nx; i++) put(look, 'ridge', x + 1.5 + 3 * i, -D / 2, 0, top + 1.05 * ny);
    put(look, 'ridge_l', x, -D / 2, 0, top + 1.05 * ny); put(look, 'ridge_r', x + W, -D / 2, 0, top + 1.05 * ny);
    if (stack >= 0) put(look, 'chimney', x + stack, -D / 2 - .55, 180, top + 1.05 * ny - .56);
    roofing = false;
  };
  const centres: { at: THREE.Vector3; r: number }[] = [];
  if (game) for (const [n, h] of village.houses.entries()) {
    const H = new THREE.Matrix4().makeRotationY(h.t * Math.PI / 8).setPosition(h.x, h.y, h.z), top = Math.max(...h.b.map((b) => b[3])); centres.push({ at: new THREE.Vector3(h.x, h.y + 3, h.z), r: Math.hypot(h.w, h.d) * 1.5 });
    for (const [k, i, j, f, s, up] of h.b) { const b = { kind: village.kinds[k], i, j, f, s, h: up }; for (const p of nodesOf(nodeTable, h, b, spot(h, b))) items.push({ node: p.node, look: h.m, at: p.at.premultiply(H), top: /^(roof|eaves|ridge|gable)/.test(b.kind), house: n }); }
    if (h.m !== 2) items.push({ node: 'chimney', look: h.m, at: new THREE.Matrix4().makeRotationY(Math.PI).setPosition((n % 2 ? .5 : h.w - .5) * 3 - h.w * 1.5, top * 3 + h.d * 1.05 - .56, -.55).premultiply(H), top: true, house: n });
  }
  else {
  roof('stone', -11, 2, 1, 3, 4.5); roof('plaster', -3, 2, 1, 3); roof('boards', 5, 2, 1, 3); roof('plaster', 13, 2, 2, 6, 1.5);
  tall('plaster', 13);
  room('stone', -11, ['door', 'window']); room('plaster', -3, ['window', 'door']); room('boards', 5, ['door_wide', 'window']);
  }
  const doors: { m: THREE.Mesh; max: number }[] = [];
  if (!game) for (const [look, block, x] of [['stone', 'door', -9.5], ['plaster', 'door', 1.5], ['boards', 'door_wide', 6.5]] as const) for (const [n, l] of Object.entries(leaves)) if (l.block === block) {
    const g = parts.get(`${n}_whole`)![0].g.clone(); g.setAttribute('look', new THREE.InstancedBufferAttribute(new Float32Array([NAMES.indexOf(look)]), 1)); const m = new THREE.InstancedMesh(g, near, 1); m.setMatrixAt(0, new THREE.Matrix4()); m.frustumCulled = false; m.position.set(x + l.hinge[0], l.hinge[1], l.hinge[2]); m.castShadow = m.receiveShadow = true; scene.add(m); if (n === 'door_leaf') put(look, 'doorstep', x, 0); doors.push({ m, max: (l.hinge[0] < 0 && look !== 'plaster' ? l.besideSideWallDegrees : l.opensDegrees) * Math.PI / 180 });
  }
  // One instanced mesh per node, level and material. The game fills them the same way, once for all houses.
  const ghost = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, shadowSide: THREE.FrontSide }), shadowFar = q.get('shadow') !== 'near';
  const meshes = new Map<string, THREE.InstancedMesh[]>(), count = new Map<string, number>(); for (const i of items) count.set(i.node, (count.get(i.node) ?? 0) + 1);
  for (const [node, n] of count) for (const role of ['near', 'far', ...(shadowFar ? ['shadow'] : [])]) meshes.set(`${node}|${role}`, parts.get(`${node}_${role === 'near' ? 'whole' : 'far'}`)!.map((p) => {
    const g = p.g.clone(); g.setAttribute('look', new THREE.InstancedBufferAttribute(new Float32Array(n), 1)); const m = new THREE.InstancedMesh(g, role === 'shadow' ? ghost : p.glass ? (node === 'window_open' ? clear : glass) : solid[role === 'far' ? 1 : 0], n);
    m.castShadow = role === 'shadow' || !shadowFar; m.receiveShadow = role !== 'shadow'; m.frustumCulled = false; scene.add(m); return m;
  }));
  // The burst of the front windows, one pair of meshes each here; a game keeps two instanced meshes for all of them.
  const smash = document.getElementById('broken') as HTMLInputElement, since = () => Number(smash.value) / 1000, bit = (n: string, look: string) => { const g = parts.get(`${n}_whole`)![0].g.clone(), k = list.pieces.length; g.setAttribute('look', new THREE.InstancedBufferAttribute(new Float32Array(k).fill(NAMES.indexOf(look)), 1)); return g; };
  const list = pack('/window_break.json') as WindowBreak;
  const bursts = panes.map((p) => { const b = new WindowBurst(list, { glass_bit: bit('glass_bit', p.look), wood_bit: bit('wood_bit', p.look) }, clear, near); b.position.x = p.x; scene.add(b); return b; });
  smash.value = q.has('broken') ? String(Number(q.get('broken')) * 1000) : '-20';
  const level = document.getElementById('level') as HTMLSelectElement, lid = document.getElementById('lid') as HTMLInputElement; let filled = ''; const drawn = [0, 0];
  const fill = () => {
    const isFar = centres.map((c) => level.value === 'far' || (level.value === 'auto' && camera.position.distanceTo(c.at) - c.r > farFrom)), key = `${level.value}${lid.checked}${isFar}${since() >= 0}`; if (key === filled) return; filled = key;
    for (const l of meshes.values()) for (const m of l) m.count = 0; drawn[0] = drawn[1] = 0;
    for (const i of items) { if ((i.top && !lid.checked) || (i.broken !== undefined && i.broken !== since() >= 0)) continue; const far = i.house < 0 ? level.value === 'far' : isFar[i.house]; drawn[far ? 1 : 0]++; for (const role of [far ? 'far' : 'near', 'shadow']) for (const m of meshes.get(`${i.node}|${role}`) ?? []) { (m.geometry.getAttribute('look') as THREE.InstancedBufferAttribute).setX(m.count, i.look); m.setMatrixAt(m.count++, i.at); } }
    for (const l of meshes.values()) for (const m of l) { m.visible = m.count > 0; m.instanceMatrix.needsUpdate = true; m.geometry.getAttribute('look').needsUpdate = true; } frames = 0;
  };
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: 0x77705f, roughness: 1 })); floor.rotation.x = -Math.PI / 2; floor.position.y = -.12; floor.receiveShadow = true; scene.add(floor);

  const within = (n: number, a: number[], b: number[], f: number): [number[], number[], number] => { const h = village.houses[n], m = new THREE.Matrix4().makeRotationY(h.t * Math.PI / 8).setPosition(h.x, h.y, h.z), v = (p: number[]) => new THREE.Vector3(...p).applyMatrix4(m).toArray(); return [v(a), v(b), f]; };
  const views: Record<string, [number[], number[], number]> = game ? { square: [[17, 1.75, 1], [27, 3, 17], 60], lane: [[-8, 2.2, 3], [6, 3, 15], 60], air: [[62, 34, 52], [14, 1, 0], 46], barn: [[-8, 2.4, 14], [-24, 2.6, 18], 50], gate: [[-14.6, 1.7, 14.5], [-19, 1.0, 17], 55], steps: [[-12, 1.2, -3], [-16, .9, -8], 55], hall: within(1, [.9, 1.65, 2.4], [4.7, 1.3, -1.2], 66), inner: within(1, [5.0, 1.65, 2.3], [0, 1.3, -.6], 66), post: within(1, [-4.6, 1.65, -1.6], [0, 1.4, .3], 60), upstairs: within(1, [1.0, 4.65, 2.4], [4.8, 3.3, -.9], 66), below: within(1, [1.0, 1.55, -2.2], [4.4, 2.9, .9], 70), landing: within(1, [3.4, 4.65, -2.3], [4.9, 3.2, 1.2], 70), front: within(1, [3.5, 2.0, 9.6], [-.8, 2.9, 2], 58), corner: within(1, [8.6, 2.0, 6.6], [4.6, 3.4, 1.4], 62), joint: within(1, [2.2, 2.7, 5.2], [.1, 2.9, 3.1], 46), far30: within(1, [12, 3.5, 31], [0, 3.2, 0], 24), far30b: within(12, [-26, 3.5, 20], [0, 2.6, 0], 24), switch: [[-34, 5, -46], [17, 3, 0], 32] } : { window: [[-.5, 1.75, 2.4], [-1.55, 1.5, 0], 50], window_in: [[-.6, 1.6, -2.6], [-1.5, 1.2, 0], 62], front: [[0, 2, 23], [0, 1.6, 0], 36], village: [[-12, 7.5, 21], [4, 2.4, -2], 42], slate: [[-9.4, 4.9, 4.2], [-8, 3.5, -.6], 48], shingle: [[7.4, 4.7, 4.0], [8.6, 3.4, -.5], 48], close: [[-7.8, 4.05, 1.9], [-7.9, 3.35, -.1], 45], gable: [[25.5, 5.2, 4.5], [19, 6.2, -3], 50], verge: [[-2.6, 2.2, 3.4], [-5.0, 3.3, .3], 48], ridge: [[-4.2, 6.3, 1.6], [-6.4, 4.2, -1.8], 46], attic: [[14.0, 4.7, -.8], [16.6, 7.1, -3.6], 72], beams: [[15.2, 5.2, -4.6], [18.6, 7.0, -1.6], 66], stack: [[-4.6, 5.6, -5.0], [-6.5, 4.1, -2.05], 40], behind: [[20.5, 8.5, -17], [16, 5.6, -5], 46], stone: [[-7, 1.6, 2.9], [-6, 1.5, 0], 52], plaster: [[-.4, 1.65, 2.8], [-1.6, 1.5, 0], 52], wood: [[8.6, 1.6, 3.6], [10, 1.4, 0], 50], door: [[1.9, 1.55, 3.3], [1.5, 1.2, 0], 52], barn: [[7.4, 1.6, 4.4], [6.5, 1.3, 0], 48], step: [[3.9, .5, 3.6], [1.3, -.25, .3], 50], slope: [[-3.2, .1, 6.5], [-7.5, .3, 0], 50], section: [[16, 3.2, 8.5], [16, 2.7, -3], 50], stairs: [[15.2, 1.65, -.6], [17.6, 1.5, -3.4], 62], under: [[14.6, 1.5, -5.2], [18, 1.2, -3.2], 66], underfoot: [[14.3, 1.65, -.5], [15, 0, -3], 58], ceiling: [[14, 1.5, -.6], [15.4, 2.9, -3.2], 66], landing: [[14.2, 4.7, -5.4], [17.3, 3.3, -2.2], 66], down: [[17.7, 4.65, -5.3], [17.7, 2.2, -2.6], 66], side: [[-7.7, 1.65, -2.7], [-9.6, 1.1, -.1], 62], loft: [[8.7, 1.65, -2.75], [6.9, 1.15, 0], 62], hall: [[2.5, 1.65, -2.75], [1.3, 1.15, 0], 62], foot: [[-1.4, 1.0, 2], [-2.4, .5, 0], 50], inside: [[-8.2, 1.65, -2.6], [-6.4, 1.4, 0], 62] };
  const sel = document.getElementById('view') as HTMLSelectElement, turn = document.getElementById('sun') as HTMLInputElement, open = document.getElementById('open') as HTMLInputElement; for (const v of Object.keys(views)) sel.add(new Option(v, v)); let frames = 0;
  const light = () => { sun.position.set(-.55, .85, .75).multiplyScalar(50).applyAxisAngle(new THREE.Vector3(0, 1, 0), Number(turn.value) * Math.PI / 180); if (game) { sun.target.position.copy(controls.target).setY(0); sun.position.add(sun.target.position); } frames = 0; };
  const show = (v: string) => { const [p, t, f] = views[v] ?? Object.values(views)[0]; camera.position.set(p[0], p[1], p[2]); controls.target.set(t[0], t[1], t[2]); camera.fov = f; camera.updateProjectionMatrix(); controls.update(); sel.value = v; light(); frames = 0; };
  const ground = document.getElementById('ground') as HTMLInputElement, lower = () => { floor.position.y = -Number(ground.value) / 100; frames = 0; }; ground.oninput = lower; ground.min = game ? '0' : ground.min; ground.value = q.get('ground') ?? (game ? '0' : '12'); lower();
  lid.checked = q.get('roof') !== '0';
  const swing = () => { for (const d of doors) d.m.rotation.y = d.max * Number(open.value) / 100; frames = 0; }; open.oninput = lid.onchange = smash.oninput = swing; open.value = q.get('open') ?? '0'; swing();
  sel.onchange = () => show(sel.value); turn.oninput = light; turn.value = q.get('sun') ?? '0'; level.value = q.get('level') ?? 'auto'; show(q.get('view') ?? Object.keys(views)[0]); level.onchange = () => { frames = 0; };
  const set = document.getElementById('set') as HTMLSelectElement; set.value = game ? 'game' : 'kit'; set.onchange = () => { location.search = `?set=${set.value}`; };
  const gl = renderer.getContext() as WebGL2RenderingContext, timer = q.has('time') ? gl.getExtension('EXT_disjoint_timer_query_webgl2') : null, asked: WebGLQuery[] = [], took: number[] = [];
  const size = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); frames = 0; }; size(); addEventListener('resize', size); controls.addEventListener('change', () => { frames = 0; });
  renderer.setAnimationLoop(() => {
    if (still && frames > 40) return;
    controls.update(); fill(); for (const b of bursts) b.at(since(), { outwards: q.has('outwards'), floor: q.has('outwards') ? floor.position.y : 0 }); const query = timer && took.length < 60 ? gl.createQuery() : null; if (query) gl.beginQuery(timer.TIME_ELAPSED_EXT, query);
    renderer.render(scene, camera); if (query) { gl.endQuery(timer.TIME_ELAPSED_EXT); asked.push(query); }
    while (asked.length && gl.getQueryParameter(asked[0], gl.QUERY_RESULT_AVAILABLE)) took.push(gl.getQueryParameter(asked.shift()!, gl.QUERY_RESULT) / 1e6);
    if (++frames % 20 === 5) info.textContent = `${game ? `${drawn[0]} blocks near, ${drawn[1]} far` : `Triangles per block, near/far: ${Object.entries(tris).filter(([k]) => k.endsWith('_whole')).map(([k, v]) => `${k.replace('_whole', '')} ${v}/${tris[k.replace('_whole', '_far')]}`).join(' · ')}`}\n${took.length > 20 ? `GPU ${took.slice().sort((a, b) => a - b)[took.length >> 1].toFixed(2)} ms · ` : ''}${renderer.info.render.calls} draw calls · ${renderer.info.render.triangles.toLocaleString()} triangles (with shadows) · surfaces ${(bytes / 1048576).toFixed(1)} MB on the graphics card`;
    if (frames === 12) document.body.dataset.done = '1';
  });
}
main().catch((e) => { info.textContent = String(e); console.error(e); });
