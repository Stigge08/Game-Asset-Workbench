/**
 * Environment asset view: the shipped tree and ground packages in the renderer the game uses.
 *
 *   /env.html?view=variants|lods|close|trunk|under|ground|cliff|cliffnear|rockflat|grove&still=1&sun=120
 *
 * still=1 also stops drawing once the picture has settled, until the camera or view changes.
 * sun turns the light about the vertical, in degrees: 0 is the usual light from the front left, 180 from behind.
 *
 * still=1 freezes the wind for repeatable screenshots. The leaf material setup here is the reference for
 * integrators (docs/environment-contract.md §3).
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

interface Tree { id: string; files: { model: string }; variants: { id: string; height: number; lods: { node: string; triangles: number }[]; impostor?: { node: string; views: number } }[] }
interface Ground { id: string; tileMetres: number; files: { textures: Record<string, string> } }
const trees = import.meta.glob('../../art/trees/*/export/manifest.json', { eager: true, import: 'default' }) as Record<string, Tree>;
const grounds = import.meta.glob('../../art/ground/*/export/manifest.json', { eager: true, import: 'default' }) as Record<string, Ground>;
interface Rocks { id: string; files: { model: string }; variants: { id: string; height: number; lods: { node: string; triangles: number }[] }[] }
const rockSets = import.meta.glob('../../art/rocks/*/export/manifest.json', { eager: true, import: 'default' }) as Record<string, Rocks>;
interface Plants { id: string; files: { model: string }; variants: { id: string; species: string; kind: string; height: number; lods: { node: string; triangles: number }[]; shadow?: { node: string } }[] }
const plantSets = import.meta.glob('../../art/plants/*/export/manifest.json', { eager: true, import: 'default' }) as Record<string, Plants>;
const urls = import.meta.glob(['../../art/plants/*/export/*.glb', '../../art/trees/*/export/*.glb', '../../art/rocks/*/export/*.glb', '../../art/ground/*/export/*.ktx2'], { eager: true, query: '?url', import: 'default' }) as Record<string, string>;

const q = new URLSearchParams(location.search);
const still = q.has('still');
const info = document.getElementById('info')!;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: still });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 0.9;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(q.has('sky') ? `#${q.get('sky')}` : 0xa9c0d6);
scene.fog = new THREE.Fog(0xa9c0d6, 60, 420);
const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 900);
const controls = new OrbitControls(camera, renderer.domElement);
scene.add(new THREE.HemisphereLight(0xd6deea, 0x6a6444, 2.0));
const sun = new THREE.DirectionalLight(0xfff0d8, 4.2);
sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
scene.add(sun, sun.target);

const ktx2 = new KTX2Loader().setTranscoderPath('/basis/').detectSupport(renderer);
const gltf = new GLTFLoader().setKTX2Loader(ktx2).setMeshoptDecoder(MeshoptDecoder);
const time = { value: 0 }, gust = { value: still ? 0 : 1 };

const WIND = /* glsl */`
  vec3 origin = vec3(modelMatrix[3].x, 0., modelMatrix[3].z);
  #ifdef USE_INSTANCING
    origin += vec3(instanceMatrix[3].x, 0., instanceMatrix[3].z);
  #endif
  float sway = sin(uTime * .9 + origin.x * .12 + origin.z * .09), ph = _wind.a * 6.283;
  transformed.x += uGust * (_wind.r * _wind.r * (.16 + .10 * sway));
  transformed.z += uGust * _wind.r * _wind.r * .06 * sin(uTime * .7 + origin.z * .1);
  transformed.y += uGust * _wind.g * .07 * sin(uTime * 1.7 + ph);
  transformed += uGust * _wind.b * .012 * sin(uTime * 6.1 + ph * 3. + position.zxy * 5.);`;

/** Sunlight that passes through the needles, strongest when looking toward the sun. */
const THROUGH = /* glsl */`float through = pow(clamp(dot(-normalize(vViewPosition), -directionalLights[0].direction) * -.5 + .5, 0., 1.), 3.);
        reflectedLight.directDiffuse += directionalLights[0].color * diffuseColor.rgb * vec3(.9, 1.05, .6) * through * .07;`;

/** Wind for both materials. Leaves also get three fixes a plain glTF material lacks. */
function dress(m: THREE.MeshStandardMaterial, leaves: boolean, depth = false) {
  m.onBeforeCompile = (s) => {
    s.uniforms.uTime = time; s.uniforms.uGust = gust;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 _wind; uniform float uTime, uGust;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${WIND}`);
    if (!leaves) return;
    // 1. The mips keep the leaves' coverage at alpha 0.5, so a cut there is right at every distance. Alpha to coverage
    //    (MSAA) smooths it over one pixel.
    if (!depth) s.fragmentShader = s.fragmentShader.replace('#include <alphatest_fragment>', `
      diffuseColor.a = clamp((diffuseColor.a - .5) / clamp(fwidth(diffuseColor.a), .001, .15) + .5, 0., 1.); if (diffuseColor.a < .05) discard;`)
      .replace('#include <opaque_fragment>', 'gl_FragColor = vec4(outgoingLight, diffuseColor.a);');
    if (depth) return;
    // 2. Crown normals point out of the crown on both sides of a card, so do not flip them on back faces.
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0;\nvec3 normal = normalize(vNormal);\nmat3 tbn = getTangentFrame(-vViewPosition, normal, vNormalMapUv);\nvec3 nonPerturbedNormal = normal;')
      // 3. Light through the needles when looking toward the sun.
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      #if NUM_DIR_LIGHTS > 0
        ${THROUGH}
      #endif
      reflectedLight.directSpecular *= .3;                             // needles scatter light; a flat card would shine grey`);
  };
  m.customProgramCacheKey = () => `env-${leaves}-${depth}`;
}

/**
 * Far stand-in: a card that turns about Y to face the camera and shows the nearest of the baked views.
 * The normal map is in the card's own frame, so ordinary lighting works once the normal turns with it.
 */
function dressImpostor(m: THREE.MeshStandardMaterial, views: number) {
  m.alphaToCoverage = true;
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <uv_vertex>', `#include <uv_vertex>
      mat4 toWorld = modelMatrix;
      #ifdef USE_INSTANCING
        toWorld = modelMatrix * instanceMatrix;
      #endif
      vec3 toCam = transpose(mat3(toWorld)) * vec3(cameraPosition.x - toWorld[3].x, 0., cameraPosition.z - toWorld[3].z);
      float yaw = atan(toCam.x, toCam.z), shift = mod(floor(yaw / 6.2831853 * ${views}. + .5), ${views}.) / ${views}.;
      vMapUv.x += shift; vNormalMapUv.x += shift; vAoMapUv.x += shift;`)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(sin(yaw), 0., cos(yaw));')
      .replace('#include <begin_vertex>', 'vec3 transformed = vec3(position.x * cos(yaw), position.y, -position.x * sin(yaw));');
    s.fragmentShader = s.fragmentShader.replace('#include <alphatest_fragment>', `diffuseColor.a = clamp((diffuseColor.a - .5) / clamp(fwidth(diffuseColor.a), .001, .15) + .5, 0., 1.); if (diffuseColor.a < .05) discard;
      diffuseColor.rgb *= texture2D(aoMap, vAoMapUv).r;               // crown shade, as COLOR_0 on the detailed trees`)
      .replace('#include <aomap_fragment>', '').replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      // A detailed crown keeps part of the sun off itself; a flat card cannot, and would turn lighter and yellower.
      reflectedLight.directDiffuse *= mix(.25, .85, texture2D(aoMap, vAoMapUv).r); reflectedLight.indirectDiffuse *= 1.85; reflectedLight.directSpecular *= .05;
      #if NUM_DIR_LIGHTS > 0
        ${THROUGH}
      #endif`)
      .replace('#include <opaque_fragment>', 'gl_FragColor = vec4(outgoingLight, diffuseColor.a);');
  };
  m.customProgramCacheKey = () => `env-impostor-${views}`;
}

/**
 * Meadow colour over distance. A 3 m tile cannot carry large patches without repeating them, so lusher and drier
 * areas come from world-space noise at about 20 m and 4 m, which never lines up with the tile.
 */
function dressGround(m: THREE.MeshStandardMaterial) {
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vGround;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGround = (modelMatrix * vec4(position, 1.)).xz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec2 vGround;
      float gHash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float gNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
        return mix(mix(gHash(i), gHash(i + vec2(1, 0)), f.x), mix(gHash(i + vec2(0, 1)), gHash(i + vec2(1, 1)), f.x), f.y) * 2. - 1.; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      vec2 gp = mat2(.8, .6, -.6, .8) * vGround;                      // turned, so the noise grid follows no axis
      float dry = clamp(gNoise(gp / 20.) * .75 + gNoise(gp / 4.3 + 17.) * .65 + gNoise(gp / 1.7 + 51.) * .27, -1., 1.);
      diffuseColor.rgb *= mix(vec3(.76, .88, .80), vec3(1.32, 1.12, 1.14), dry * .5 + .5);`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + dry * .05, 0., 1.);')
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directSpecular *= .3;')    // grass does not shine like a sheet when looking toward the sun;
  };
  m.customProgramCacheKey = () => 'env-ground';
}

/** The cliff in the preview: a wall with buttresses and ledges and an outcrop beside it. The game brings its own terrain. */
function cliffShape() {
  const hash = (x: number, y: number) => { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); };
  const noise = (x: number, y: number) => {
    const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), w = g * g * (3 - 2 * g);
    return (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - w) + (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * w;
  };
  const wall = new THREE.PlaneGeometry(70, 1, 280, 72); const a = wall.attributes.position;
  for (let i = 0; i < a.count; i++) {
    const x = a.getX(i), t = a.getY(i) + 0.5, top = 11 + 4 * noise(x * .11 + 3, 1) + 1.6 * noise(x * .45, 9);
    const y = t * 1.25 * top - 0.5, over = Math.max(0, y - top);
    const step = y / 2.6 + noise(x * .13, 5) * 1.5, part = step % 1, rise = Math.min(1, part / .45), ledge = (Math.floor(step) + rise * rise * (3 - 2 * rise)) * .8;
    const z = -Math.min(y, top) * .22 - ledge - 5.5 * noise(x * .10, y * .03 + 7) - 1.5 * noise(x * .5, y * .4) - over * 5;
    a.setXYZ(i, x, Math.min(y, top + over * .15), z);
  }
  const rock = new THREE.IcosahedronGeometry(1, 24), b = rock.attributes.position, n = new THREE.Vector3();
  for (let i = 0; i < b.count; i++) {
    n.fromBufferAttribute(b, i); let r = 1.25;
    for (let k = 0; k < 14; k++) { const c = hash(k, 1) * 2 - 1, q = hash(k, 2) * 6.283, w = Math.sqrt(1 - c * c); const d = n.x * w * Math.cos(q) + n.y * c + n.z * w * Math.sin(q); if (d > .05) r = Math.min(r, (.72 + .3 * hash(k, 3)) / d); }
    n.multiplyScalar(r); b.setXYZ(i, n.x * 1.7, n.y * 1.15 + .5, n.z * 1.4);
  }
  return [wall, rock].map((g) => { g.computeVertexNormals(); return g; });
}

/**
 * Rock on any slope, without stretching. Each point uses the two world planes it faces most (two samples per map;
 * three planes cost half as much again and look the same here). V points up on walls, so ledges stay level.
 * Broad colour from world noise hides the repeat, as on the meadow.
 */
function dressRock(m: THREE.MeshStandardMaterial, tile: number, macro = true) {
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRockP; varying vec3 vRockN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nmat4 rockM = modelMatrix;\n#ifdef USE_INSTANCING\nrockM = modelMatrix * instanceMatrix;\n#endif\nvRockP = (rockM * vec4(position, 1.)).xyz; vRockN = mat3(rockM) * normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vRockP; varying vec3 vRockN;
      // Texture position on the plane facing axis a (0 x, 1 y, 2 z). The image's top row is v = 0, so v runs against the image's up.
      vec2 rockUv(vec3 p, int a) { return (a == 0 ? vec2(p.z, -p.y) : a == 1 ? vec2(p.x, -p.z) : vec2(p.x, -p.y)) / ${tile.toFixed(3)}; }
      vec3 rockBend(vec3 t, int a) { return a == 0 ? vec3(0., t.y, t.x) : a == 1 ? vec3(t.x, 0., t.y) : vec3(t.x, t.y, 0.); }
      float rHash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float rNoise(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
        return mix(mix(mix(rHash(i), rHash(i + vec3(1,0,0)), f.x), mix(rHash(i + vec3(0,1,0)), rHash(i + vec3(1,1,0)), f.x), f.y),
                   mix(mix(rHash(i + vec3(0,0,1)), rHash(i + vec3(1,0,1)), f.x), mix(rHash(i + vec3(0,1,1)), rHash(i + vec3(1,1,1)), f.x), f.y), f.z) * 2. - 1.; }`)
      .replace('#include <map_fragment>', `
      vec3 rP = vRockP${macro ? ' + vec3(rNoise(vRockP / 8. + 5.) * 1.3, rNoise(vRockP * vec3(.11, .05, .11) + 60.) * 1.9, rNoise(vRockP / 8. + 90.) * 1.3)' : ''};   // slow drift, so repeats never line up in rows
      vec3 rN = normalize(vRockN), rA = abs(rN), rDx = dFdx(rP), rDy = dFdy(rP);
      int a1 = rA.x > rA.y && rA.x > rA.z ? 0 : rA.y > rA.z ? 1 : 2;
      int a3 = rA.x < rA.y && rA.x < rA.z ? 0 : rA.y < rA.z ? 1 : 2; if (a3 == a1) a3 = (a1 + 1) % 3; int a2 = 3 - a1 - a3;
      vec2 rW = clamp((vec2(rA[a1], rA[a2]) - .5773) / (1. - .5773), 0., 1.); rW = pow(rW, vec2(.7)) + vec2(1e-4, 0.); rW /= rW.x + rW.y;
      vec2 u1 = rockUv(rP, a1), u2 = rockUv(rP, a2), x1 = rockUv(rDx, a1), y1 = rockUv(rDy, a1), x2 = rockUv(rDx, a2), y2 = rockUv(rDy, a2);
      bool two = rW.y > .004;                                                                                        // most points need one plane
      vec3 h1 = textureGrad(roughnessMap, u1, x1, y1).rgb, h2 = two ? textureGrad(roughnessMap, u2, x2, y2).rgb : h1;
      // The same rock once more, 4.3 times as large: big beds and ledges, and shading that no 5 m repeat follows.
      const float RB = ${macro ? '.2326' : '0.'}; vec2 off = vec2(.37, .61);
      vec3 b1 = textureGrad(roughnessMap, u1 * RB + off, x1 * RB, y1 * RB).rgb, b2 = two ? textureGrad(roughnessMap, u2 * RB + off, x2 * RB, y2 * RB).rgb : b1;
      vec2 rH = rW * (vec2(h1.b, h2.b) + .25); rH = max(rH - max(rH.x, rH.y) * .8, 0.); rW = rH / (rH.x + rH.y);      // the higher surface wins at a change of plane
      vec3 rARH = h1 * rW.x + h2 * rW.y, rBig = b1 * rW.x + b2 * rW.y;
      ${macro ? 'rARH.r *= smoothstep(.25, .85, rBig.r) * .55 + .45;' : ''}
      vec3 c1 = textureGrad(map, u1, x1, y1).rgb; diffuseColor.rgb *= two ? c1 * rW.x + textureGrad(map, u2, x2, y2).rgb * rW.y : c1;
      ${macro ? 'diffuseColor.rgb *= mix(vec3(.72, .73, .75), vec3(1.16, 1.15, 1.13), smoothstep(.25, .75, rBig.b)) * mix(vec3(.62, .58, .50), vec3(1.), smoothstep(.45, .85, rBig.r));' : ''}
      ${macro ? `float rM = clamp(rNoise(vRockP / 17.) * .8 + rNoise(vRockP / 5.1 + 9.) * .4 + rNoise(vRockP / 1.9 + 23.) * .1, -1., 1.);
      float rStain = smoothstep(.15, .7, rNoise(vRockP * vec3(2.8, .13, 2.8) + 40.) + .35 * rNoise(vRockP * vec3(9., .4, 9.))) * smoothstep(-.2, .5, rNoise(vRockP / 6. + 70.)) * (1. - rA.y);                       // water marks run down walls
      diffuseColor.rgb *= mix(vec3(.82, .84, .87), vec3(1.18, 1.15, 1.10), rM * .5 + .5) * mix(1., .62, rStain);` : ''}`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * rARH.g;')
      .replace('#include <normal_fragment_maps>', `
      vec3 t1 = textureGrad(normalMap, u1, x1, y1).xyz * 2. - 1., t2 = two ? textureGrad(normalMap, u2, x2, y2).xyz * 2. - 1. : vec3(0., 0., 1.);
      ${macro ? `vec3 g1 = textureGrad(normalMap, u1 * RB + off, x1 * RB, y1 * RB).xyz * 2. - 1., g2 = two ? textureGrad(normalMap, u2 * RB + off, x2 * RB, y2 * RB).xyz * 2. - 1. : vec3(0., 0., 1.);
      t1.xy += g1.xy / max(g1.z, .3) * t1.z * .9; t2.xy += g2.xy / max(g2.z, .3) * t2.z * .9;` : ''}
      t1.z = max(t1.z, .2); t2.z = max(t2.z, .2);
      normal = normalize((viewMatrix * vec4(normalize(rN + rockBend(t1 / t1.z, a1) * rW.x + rockBend(t2 / t2.z, a2) * rW.y), 0.)).xyz);`)
      .replace('#include <aomap_fragment>', `reflectedLight.indirectDiffuse *= rARH.r; reflectedLight.indirectSpecular *= rARH.r;
      reflectedLight.directDiffuse *= .5 + .5 * rARH.r;                                                               // joints are too narrow for the shadow map`);
  };
  m.customProgramCacheKey = () => `env-rock-${tile}-${macro}`;
}

const shadowOnly = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
const depthOf = new Map<THREE.Material, THREE.MeshDepthMaterial>();
function prepare(root: THREE.Object3D, views: number) {
  root.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    const m = o.material as THREE.MeshStandardMaterial;
    if (m.name.endsWith('_impostor')) { if (!m.alphaToCoverage) dressImpostor(m, views); return; }
    const leaves = m.name.endsWith('_leaves');
    if (!depthOf.has(m)) {
      dress(m, leaves);
      if (leaves) m.alphaToCoverage = true;
      if (m.map) m.map.anisotropy = 8;
      const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: leaves ? m.map : null, alphaTest: leaves ? m.alphaTest : 0, side: THREE.DoubleSide });
      dress(d as unknown as THREE.MeshStandardMaterial, leaves, true);
      depthOf.set(m, d);
    }
    o.castShadow = o.receiveShadow = true; o.customDepthMaterial = depthOf.get(m);
  });
}

const err = (e: unknown) => { info.textContent = `Error: ${(e as Error).message ?? e}`; document.body.dataset.done = 'error'; console.error(e); };
async function main() {
  const pick = (n: string) => Object.entries(grounds).find(([, x]) => x.id === `ground.${n}`) ?? [];
  const [gp, g] = pick(q.get('ground') ?? 'meadow'); const [rp, r] = pick('rock'); const [tp, t] = Object.entries(trees)[0] ?? [];
  if (!gp || !tp) throw new Error('No ground or tree package found under art/.');
  const base = (p: string) => p.slice(0, p.lastIndexOf('/') + 1);
  const tex = async (k: string, srgb = false, from = gp, pkg = g) => {
    const x = await ktx2.loadAsync(urls[base(from!) + pkg!.files.textures[k]]); x.wrapS = x.wrapT = THREE.RepeatWrapping; x.repeat.setScalar(400 / pkg!.tileMetres); x.anisotropy = 16;
    x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; return x;
  };
  const [map, normalMap, arh, model] = await Promise.all([tex('albedo', true), tex('normal'), tex('arh'), gltf.loadAsync(urls[base(tp) + t.files.model])]);
  const plane = new THREE.PlaneGeometry(400, 400); plane.setAttribute('uv1', plane.attributes.uv);
  const floor = new THREE.Mesh(plane, new THREE.MeshStandardMaterial({ map, normalMap, aoMap: arh, roughnessMap: arh, metalness: 0 }));
  floor.material.normalScale.set(1, -1);                       // KTX2 rows start at the top of the image; GLTFLoader does the same
  if (g!.id === 'ground.meadow') dressGround(floor.material);
  const rock = rp && r ? new THREE.MeshStandardMaterial({ metalness: 0 }) : null;
  if (rock) {
    [rock.map, rock.normalMap, rock.roughnessMap] = await Promise.all([tex('albedo', true, rp, r), tex('normal', false, rp, r), tex('arh', false, rp, r)]); rock.aoMap = rock.roughnessMap;
    dressRock(rock, r!.tileMetres, !q.has('plain'));
  }
  const cliff = (rocks = true) => {
    if (!rock) throw new Error('No rock ground package found.');
    const [wall, stone] = cliffShape(); const add = (geo: THREE.BufferGeometry, x: number, y: number, z: number, k = 1, turn = 0) => { const n = new THREE.Mesh(geo, rock); n.position.set(x, y, z); n.scale.setScalar(k); n.rotation.y = turn; n.castShadow = n.receiveShadow = true; stage.add(n); };
    add(wall, 0, 0, -8); if (rocks) { add(stone, -4.5, 0, 0, 1.2); add(stone, 5.6, -.2, -1.5, .7, 2); add(stone, 8.2, -.1, 1, .4, 4); }
  };
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  prepare(model.scene, t.variants[0].impostor?.views ?? 8);
  /** LOD level, or 3 for the far stand-in. */
  const node = (v: number, l: number) => { const name = l === 3 ? t.variants[v].impostor?.node ?? '(no impostor)' : t.variants[v].lods[l].node; const n = model.scene.getObjectByName(name); if (!n) throw new Error(`${name} missing`); return n.clone(); };
  const stage = new THREE.Group(); scene.add(stage);
  const put = (v: number, l: number, x: number, z = 0, r = 0) => { const n = node(v, l); n.position.set(x, 0, z); n.rotation.y = r; stage.add(n); return n; };
  const cam = (p: number[], a: number[], fov = 40) => { camera.position.fromArray(p); controls.target.fromArray(a); camera.fov = fov; };
  let extent = 16; const fog = scene.fog;
  // Loose rocks: the cliffs' own material plus the occlusion stored in their vertices.
  const [rockPath, rs] = Object.entries(rockSets)[0] ?? []; let loose: THREE.Object3D | null = null;
  if (rs && rock) { loose = (await gltf.loadAsync(urls[rockPath!.replace("manifest.json", rs.files.model)])).scene; const m = rock.clone(); m.onBeforeCompile = rock.onBeforeCompile; m.vertexColors = true; loose.traverse((o) => { if (o instanceof THREE.Mesh) { o.material = m; o.castShadow = o.receiveShadow = true; } }); }
  const rockAt = (id: string, l: number, x: number, z = 0, turn = 0, y = 0) => { const v = rs!.variants.find((v) => v.id === id)!; const n = loose!.getObjectByName(v.lods[Math.min(l, v.lods.length - 1)].node)!.clone(); n.position.set(x, y, z); n.rotation.y = turn; stage.add(n); return n; };
  // Bushes and ground plants. Only the simple shape casts a bush's shadow; ground plants cast none.
  const [plantPath, ps] = Object.entries(plantSets)[0] ?? []; let greens: THREE.Object3D | null = null;
  if (ps) { greens = (await gltf.loadAsync(urls[plantPath!.replace('manifest.json', ps.files.model)])).scene; prepare(greens, 1); }
  const plantAt = (id: string, l: number, x: number, z = 0, turn = 0, k = 1) => {
    const v = ps!.variants.find((v) => v.id === id)!, g = new THREE.Group(), n = greens!.getObjectByName(v.lods[Math.min(l, v.lods.length - 1)].node)!.clone() as THREE.Mesh; n.castShadow = false; g.add(n);
    if (v.shadow) { const s = greens!.getObjectByName(v.shadow.node)!.clone() as THREE.Mesh, m = shadowOnly; s.material = m; s.castShadow = true; s.receiveShadow = false; g.add(s); }
    g.position.set(x, 0, z); g.rotation.y = turn; g.scale.setScalar(k); stage.add(g); return g;
  };
  const views: Record<string, () => void> = {
    plants: () => {                                                                                                 // the plants where they belong: beside a spruce, rocks and grass
      const rnd = (() => { let s = 11; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
      put(1, 0, -4.6, -6.5); put(0, 0, 6.5, -11, 2); put(2, 0, -11, -14, 1); rockAt('boulder_b', 0, 2.9, -2.6, 1); rockAt('stone_c', 0, 1.3, -1.2, 2); rockAt('stone_b', 0, 4.6, -.9, 4);
      plantAt('juniper_a', 0, .1, -3.2, .5); plantAt('juniper_a', 0, 5.4, -4.6, 2.6, .8); plantAt('juniper_a', 0, 8.6, -7.4, 4, 1.15); plantAt('juniper_a', 0, 1.6, -9, 1.4, 1.1);
      for (const [x, z] of [[-2.4, -2.3], [-3.7, -3.4], [-2.7, -4.6], [-5.4, -3.6], [-1.7, -5.8], [-6.6, -5], [-4.1, -1.9], [3.9, -1.3]]) plantAt('fern_a', 0, x + rnd() * .3, z, rnd() * 6.3, .8 + rnd() * .4);
      cam([-.6, 1.65, 4.2], [.1, .75, -3.2], 55); extent = 13;
    },
    bush: () => { plantAt('juniper_a', Number(q.get('lod') ?? 0), 0, 0, Number(q.get('turn') ?? 0)); cam([0, 1.65, 4], [0, .6, 0], 42); extent = 5; },
    fern: () => { plantAt('fern_a', Number(q.get('lod') ?? 0), 0, 0, Number(q.get('turn') ?? 0)); cam([0, 1.5, 1.9], [0, .3, 0], 42); extent = 3; },
    plantlods: () => { [0, 1, 2].forEach((l) => plantAt('juniper_a', l, (l - 1) * 3.2, -1)); [0, 1].forEach((l) => plantAt('fern_a', l, (l - .5) * 1.8, 1.4)); cam([0, 1.65, 6.4], [0, .5, 0], 48); extent = 8; },
    // Each pair of levels at the distance and view where the game would switch.
    plantswitch: () => { for (let i = 0; i < 3; i++) { plantAt('juniper_a', 0, i * 5 - 6.4, -8, i * 2); plantAt('juniper_a', 1, i * 5 - 3.8, -8, i * 2); plantAt('fern_a', 0, i * 3 - 3.6, -2, i); plantAt('fern_a', 1, i * 3 - 2.3, -2, i); } cam([0, 1.7, 8], [0, 1, -8], 62); extent = 16; },
    plantfar: () => { for (let i = 0; i < 4; i++) { plantAt('juniper_a', 1, i * 7 - 12.5, -37, i * 2); plantAt('juniper_a', 2, i * 7 - 9, -37, i * 2); } cam([0, 1.7, 8], [0, 1, -37], 30); extent = 45; },
    rocks: () => { let x = -6.2; for (const [id, w] of [['stone_a', .8], ['stone_b', 1], ['stone_c', 1.3], ['boulder_a', 2.3], ['boulder_b', 3.4], ['boulder_c', 5.2]] as const) { rockAt(id, Number(q.get('lod') ?? 0), x + w / 2, 0, Number(q.get('turn') ?? 0)); x += w; } cam([.8, 1.9, 13.5], [.8, 1.1, 0], 42); extent = 12; },
    rocklods: () => { ['boulder_c', 'boulder_b', 'cliff_a'].forEach((id, r) => [0, 1, 2].forEach((l) => rockAt(id, l, (l - 1) * (r === 2 ? 11 : 6), [4, 9, -5][r]))); cam([0, 5, 27], [0, 1.8, 0], 44); extent = 22; },
    outcrop: () => { rockAt('cliff_a', Number(q.get('lod') ?? 0), 0, 0, Number(q.get('turn') ?? 0)); cam([2.5, 1.7, 13], [0, 3, 0], 50); extent = 14; },
    boulder: () => { rockAt('boulder_c', 0, 0, 0, Number(q.get('turn') ?? 0)); rockAt('boulder_a', 0, 2.9, 1.2, 2); rockAt('stone_c', 0, 1.6, 2.3, 1); rockAt('stone_b', 0, 2.2, 2.7, 3); rockAt('stone_a', 0, .9, 2.8, 5); cam([1.2, 1.7, 6.8], [.5, 1.2, 0], 50); extent = 9; },
    foot: () => {                                                                                                   // what the rocks are for: an outcrop, and fallen rock heaped against a cliff
      cliff(false); stage.updateMatrixWorld(true); const wall = stage.children.find((o) => o instanceof THREE.Mesh)!, ray = new THREE.Raycaster();
      const face = (x: number, y = .8) => { ray.set(new THREE.Vector3(x, y, 25), new THREE.Vector3(0, 0, -1)); return ray.intersectObject(wall)[0]?.point.z ?? -12; };
      const rnd = (() => { let s = 5; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
      rockAt('cliff_a', 0, -8.5, face(-8.5) - .3, .12, -.4); rockAt('cliff_a', 0, 13, face(13) - .2, -.3, -1.4);
      const tall = (x: number) => 3.3 * Math.exp(-((x - 1.5) ** 2) / 26) + .9 * Math.exp(-((x + 15) ** 2) / 14) + .25, run = 1.55;      // height of the heap at the wall, and its slope of about 33 degrees
      const base = new THREE.PlaneGeometry(50, 1, 100, 8), bp = base.attributes.position;
      for (let i = 0; i < bp.count; i++) { const x = bp.getX(i), t = bp.getY(i) + .5, h = tall(x); bp.setXYZ(i, x, h * t - .22, face(x) - .4 + h * run * (1 - t)); } base.computeVertexNormals(); const bed = new THREE.Mesh(base, rock!); bed.receiveShadow = true; stage.add(bed);
      for (let i = 0; i < 620; i++) {
        const x = (rnd() - .5) * 40, h = tall(x), far = rnd() ** 1.25 * 1.35, big = rnd() * (.55 + far * .6), z = face(x) + far * h * run, y = Math.max(0, h * (1 - far)) - .1;
        const id = big > .97 ? 'boulder_b' : big > .80 ? 'boulder_a' : big > .55 ? 'stone_c' : big > .3 ? 'stone_b' : 'stone_a', n = rockAt(id, 0, x, z, rnd() * 6.3, y); n.scale.setScalar(id.startsWith('stone') ? .8 + rnd() * .9 : .5 + rnd() * .6); if (y > .1) n.rotation.set((rnd() - .5) * .5, rnd() * 6.3, (rnd() - .5) * .5);
      }
      rockAt('boulder_c', 0, 8.4, face(8.4) + 5.2, 2.2); rockAt('boulder_b', 0, -3.4, face(-3.4) + 6.4, 1.1); rockAt('boulder_a', 0, 2.2, face(2.2) + 7.4, 4); rockAt('boulder_a', 0, 5.2, face(5.2) + 6.6, .4);
      for (let i = 0; i < 46; i++) { const c = [[4, 7.4], [-1, 7.6], [10, 7.2], [-4.5, 7.6]][i % 4], x = c[0] + (rnd() - .5) * 4.2; rockAt(['stone_a', 'stone_a', 'stone_b', 'stone_c'][Math.floor(rnd() * 4)], 0, x, face(c[0]) + c[1] + (rnd() - .5) * 3.2, rnd() * 6.3).scale.setScalar(.7 + rnd() * .6); }
      cam([1, 1.7, 9], [.5, 2.2, -6], 60); extent = 26;
   },
    variants: () => { [0, 1, 2].forEach((v) => put(v, 0, (v - 1) * 8.5)); cam([0, 5, 38], [0, 9.3, 0]); },
    lods: () => { [0, 1, 2].forEach((l) => put(0, l, (l - 1) * 8)); cam([0, 5, 38], [0, 8.3, 0]); },
    lodfar: () => { [0, 1, 2].forEach((l) => put(0, l, (l - 1) * 10)); cam([0, 3, 110], [0, 8, 0], 22); },
    // Neighbouring levels side by side, each pair at the distance and field of view where the game switches.
    switch1: () => { for (let v = 0; v < 3; v++) { put(v, 0, v * 13.6 - 17); put(v, 1, v * 13.6 - 10.2); } cam([0, 1.7, 28], [0, 8, 0], 62); extent = 30; },
    switch2: () => { for (let v = 0; v < 3; v++) { put(v, 1, v * 22 - 28); put(v, 2, v * 22 - 18); } cam([0, 1.7, 60], [0, 9, 0], 62); extent = 40; },
    switch3: () => { for (let v = 0; v < 3; v++) { put(v, 2, v * 26 - 32, -80, v); put(v, 3, v * 26 - 20, -80, v); } cam([0, 1.7, 60], [0, 9, -80], 62); extent = 60; },
    impostor: () => { for (let v = 0; v < 3; v++) { put(v, 0, v * 18 - 22, 0, v * 0.7); put(v, 3, v * 18 - 14, 0, v * 0.7); } cam([0, 5, 90], [0, 9, 0], 32); extent = 32; },
    close: () => { put(1, 0, 0); cam([1.2, 1.7, 5.4], [0, 2.4, 0], 55); extent = 9; },
    trunk: () => { put(2, 0, 0); cam([1.0, 1.7, 3.0], [0, 1.5, 0], 55); extent = 9; },
    under: () => { put(0, 0, 0); cam([2.4, 1.7, 3.2], [0, 9, 0], 70); },
    ground: () => { put(1, 0, -7, -16); cam([0, 1.7, 0], [0, 0.2, -5], 60); },
    cliff: () => { cliff(); put(1, 0, -17, -3); put(0, 0, 15, -5, 2); cam([1, 1.7, 21], [0, 5, -8], 60); extent = 32; },
    cliffnear: () => { cliff(false); cam([2, 1.7, -4.5], [0.5, 2.3, -14], 55); extent = 16; },
    rockflat: () => { const n = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), rock!); n.rotation.x = -Math.PI / 2; n.position.y = .02; n.receiveShadow = true; stage.add(n); cam([0, 1.7, 0], [0, 0.2, -5], 60); },
    wall: () => { const n = new THREE.Mesh(new THREE.PlaneGeometry(40, 14), rock!); n.position.set(0, 7, -8); n.receiveShadow = true; stage.add(n); cam([0, 1.7, 10], [0, 6, -8], 60); },
    // Straight down on one tile, for checking light direction against the source images.
    top: () => { if (!q.has('ground')) { const n = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), rock!); n.rotation.x = -Math.PI / 2; n.position.y = .02; stage.add(n); } cam([2.5, 40, 2.501], [2.5, 0, 2.5], 7.1525); scene.fog = null; },
    grove: () => {
      const rnd = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
      for (let i = 0; i < 90; i++) { const x = (rnd() - 0.5) * 110, z = -12 - rnd() * 95; const l = Math.hypot(x, z) < 34 ? 0 : Math.hypot(x, z) < 65 ? 1 : 2; const n = put(Math.floor(rnd() * 3), l, x, z, rnd() * 6.28); n.scale.setScalar(0.8 + rnd() * 0.35); }
      cam([0, 1.7, 8], [0, 6, -30], 55); extent = 60;
    },
  };
  const sel = document.getElementById('view') as HTMLSelectElement; for (const v of Object.keys(views)) sel.add(new Option(v, v));
  const show = (v: string) => {
    stage.clear(); extent = 16; scene.fog = v.startsWith('switch') ? null : fog; floor.scale.setScalar(1); (views[v] ?? views.variants)(); sel.value = v; camera.updateProjectionMatrix(); controls.update();
    sun.position.set(-0.62, 0.95, 0.75).multiplyScalar(60).applyAxisAngle(new THREE.Vector3(0, 1, 0), (Number(q.get('sun')) || 0) * Math.PI / 180); if (extent > 40) { sun.position.z -= 40; sun.target.position.set(0, 0, -40); } else sun.target.position.set(0, 0, 0);
    Object.assign(sun.shadow.camera, { left: -extent, right: extent, top: extent * 1.3, bottom: -extent, near: 1, far: 200 }); sun.shadow.camera.updateProjectionMatrix();
  };
  sel.onchange = () => show(sel.value);
  (document.getElementById('wind') as HTMLInputElement).onchange = (e) => { gust.value = (e.target as HTMLInputElement).checked ? 1 : 0; };
  show(q.get('view') ?? 'variants');
  const size = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }; size(); addEventListener('resize', size);
  let frames = 0;
  const wake = () => { frames = Math.min(frames, 12); }; controls.addEventListener('change', wake); addEventListener('resize', wake); sel.addEventListener('change', wake);
  renderer.setAnimationLoop((ms) => {
    if (!still) time.value = ms / 1000; else if (frames > 40) return;
    controls.update(); renderer.render(scene, camera);
    if (++frames % 20 === 5) info.textContent = `${t.id}   ${t.variants.map((v) => `${v.id}: ${v.lods.map((l) => l.triangles).join(' / ')}`).join('   ')}\n${renderer.info.render.calls} draw calls · ${renderer.info.render.triangles.toLocaleString()} triangles (with shadows)`;
    if (frames === 12) document.body.dataset.done = '1';
  });
}
main().catch(err);
