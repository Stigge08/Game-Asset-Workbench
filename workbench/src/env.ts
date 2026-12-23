/**
 * Environment asset view: the shipped tree and ground packages in the renderer the game uses.
 *
 *   /env.html?view=variants|lods|close|trunk|under|ground|grove&still=1&sun=120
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
const urls = import.meta.glob(['../../art/trees/*/export/*.glb', '../../art/ground/*/export/*.ktx2'], { eager: true, query: '?url', import: 'default' }) as Record<string, string>;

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
  const [gp, g] = Object.entries(grounds)[0] ?? []; const [tp, t] = Object.entries(trees)[0] ?? [];
  if (!gp || !tp) throw new Error('No ground or tree package found under art/.');
  const base = (p: string) => p.slice(0, p.lastIndexOf('/') + 1);
  const tex = async (k: string, srgb = false) => {
    const x = await ktx2.loadAsync(urls[base(gp) + g.files.textures[k]]); x.wrapS = x.wrapT = THREE.RepeatWrapping; x.repeat.setScalar(400 / g.tileMetres); x.anisotropy = 16;
    x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; return x;
  };
  const [map, normalMap, arh, model] = await Promise.all([tex('albedo', true), tex('normal'), tex('arh'), gltf.loadAsync(urls[base(tp) + t.files.model])]);
  const plane = new THREE.PlaneGeometry(400, 400); plane.setAttribute('uv1', plane.attributes.uv);
  const floor = new THREE.Mesh(plane, new THREE.MeshStandardMaterial({ map, normalMap, aoMap: arh, roughnessMap: arh, metalness: 0 }));
  dressGround(floor.material);
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  prepare(model.scene, t.variants[0].impostor?.views ?? 8);
  /** LOD level, or 3 for the far stand-in. */
  const node = (v: number, l: number) => { const name = l === 3 ? t.variants[v].impostor?.node ?? '(no impostor)' : t.variants[v].lods[l].node; const n = model.scene.getObjectByName(name); if (!n) throw new Error(`${name} missing`); return n.clone(); };
  const stage = new THREE.Group(); scene.add(stage);
  const put = (v: number, l: number, x: number, z = 0, r = 0) => { const n = node(v, l); n.position.set(x, 0, z); n.rotation.y = r; stage.add(n); return n; };
  const cam = (p: number[], a: number[], fov = 40) => { camera.position.fromArray(p); controls.target.fromArray(a); camera.fov = fov; };
  let extent = 16; const fog = scene.fog;
  const views: Record<string, () => void> = {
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
