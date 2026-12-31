/**
 * Turn a raw Blender GLB export into a browser runtime file (asset-contract §7).
 *
 *   npm run optimize -- <in.glb> <out.glb> [--tex 2048] [--no-ktx2] [--simplify 0.3] [--simplify-error 0.004] [--raw]
 *
 * Steps: dedup → prune → resample clips → [simplify for a lower LOD] → resize textures → KTX2
 * (UASTC normals, ETC1S colour/ORM) → quantize → meshopt geometry/animation compression.
 *
 *   --simplify <ratio>   target index ratio per primitive (meshoptimizer; UV seams and skin
 *                        attributes are kept, so the result stays on the same skeleton)
 *   --simplify-error <e> max error relative to the mesh size (default 0.004)
 *   --ao-tex <size>      max size of occlusion textures (default: half of --tex)
 *   --set-tex <l>        smaller maps of every kind for some texture sets: skin=1024
 *   --normal-tex <l>     smaller normal maps for some texture sets, by the start of the image name: cloth=1024,gear=1024
 *   --normal-rdo <l>     UASTC rate-distortion level for normal maps (default 1; higher is smaller)
 *   --drop-normals       remove normal maps (far LODs, where they add little; saves download and GPU work)
 *   --color-quality <q>  ETC1S quality for base colour, 1-255 (default 192)
 *   --orm-quality <q>    ETC1S quality for ORM / occlusion / metallic-roughness, 1-255 (default 192)
 *   --anim-tol <t>       resample tolerance for animation channels (default 1e-4)
 *   --keep-keys          skip resampling: every channel of a clip keeps the baked frame times, so
 *                        dedup shares one time accessor per clip. Smaller for many-channel clip
 *                        files, where per-channel accessor JSON outweighs the compressed keys
 *   --meshopt <level>    meshopt level: medium (lossless, default) or high (quantized animation
 *                        keys with filters: the smallest clip files)
 *   --anim-quantize      drop, per clip, channels that hold the node's rest value throughout,
 *                        and store rotation keys as normalized int16
 *                        (KHR_mesh_quantization; three.js GLTFLoader reads them)
 *   --clips-of <manifest.json>:<file key>  keep only the clips the manifest puts in that file
 *                        (each clip's `file`, asset-contract §5); every one of them must be there
 *   --hide <n,n>         these nodes start at size 0.0001: parts the game shows later, such as a flat tyre
 *   --raw                stop before KTX2, quantize and meshopt: a plain GLB that Blender can
 *                        import, for review renders of the exact runtime geometry
 */
import { readFileSync, statSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRMeshQuantization } from '@gltf-transform/extensions';
import { compactPrimitive, dedup, meshopt, prune, quantize, resample, simplify, textureCompress, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { ktx2 } from 'ktx2-encoder/gltf-transform';
import sharp from 'sharp';

const args = process.argv.slice(2);
const VALUE_FLAGS = ['--tex', '--ao-tex', '--normal-tex', '--set-tex', '--simplify', '--simplify-error', '--normal-rdo', '--anim-tol', '--meshopt', '--color-quality', '--orm-quality', '--hide', '--clips-of'];
const [input, output] = args.filter((a, i) => !a.startsWith('--') && !VALUE_FLAGS.includes(args[i - 1] ?? ''));
if (!input || !output) {
  console.error('usage: npm run optimize -- <in.glb> <out.glb> [--tex 2048] [--no-ktx2]');
  process.exit(2);
}
const texIdx = args.indexOf('--tex');
const texSize = texIdx >= 0 ? Number(args[texIdx + 1]) : 2048;
const raw = args.includes('--raw');
const dropNormals = args.includes('--drop-normals');
const useKtx2 = !args.includes('--no-ktx2') && !raw;
const num = (flag: string, dflt: number) => (args.includes(flag) ? Number(args[args.indexOf(flag) + 1]) : dflt);
const simplifyRatio = num('--simplify', 1);
const simplifyError = num('--simplify-error', 0.004);
const normalTex = (args.includes('--normal-tex') ? args[args.indexOf('--normal-tex') + 1] : '').split(',').filter(Boolean).map((p) => p.split('='));
for (const [set, px] of normalTex) if (!set || !(Number(px) > 0)) throw new Error(`--normal-tex: expected set=size, got "${set}=${px}"`);
const setTex = (args.includes('--set-tex') ? args[args.indexOf('--set-tex') + 1] : '').split(',').filter(Boolean).map((p) => p.split('='));
for (const [set, px] of setTex) if (!set || !(Number(px) > 0)) throw new Error(`--set-tex: expected set=size, got "${set}=${px}"`);
const normalRdo = num('--normal-rdo', 1);
const colorQuality = num('--color-quality', 192);
const ormQuality = num('--orm-quality', 192);
const animTol = num('--anim-tol', 1e-4);
const animQuantize = args.includes('--anim-quantize');
const keepKeys = args.includes('--keep-keys');
const meshoptLevel = args.includes('--meshopt') && args[args.indexOf('--meshopt') + 1] === 'high' ? 'high' : 'medium';
const aoSize = num('--ao-tex', texSize / 2);

function triangles(doc: import('@gltf-transform/core').Document): number {
  let t = 0;
  for (const mesh of doc.getRoot().listMeshes()) {
    for (const prim of mesh.listPrimitives()) {
      if (prim.getMode() !== 4) continue;
      const idx = prim.getIndices();
      t += (idx ? idx.getCount() : (prim.getAttribute('POSITION')?.getCount() ?? 0)) / 3;
    }
  }
  return t;
}

/** Drop channels that stay at the rest value; int16 rotation keys (asset-contract §7). */
function quantizeAnimations(doc: import('@gltf-transform/core').Document): void {
  const root = doc.getRoot();
  const anims = root.listAnimations();
  const rest = (node: import('@gltf-transform/core').Node, path: string): number[] | null =>
    path === 'translation' ? node.getTranslation() : path === 'scale' ? node.getScale()
      : path === 'rotation' ? node.getRotation() : null;
  // Per clip: a channel whose every key equals the node's rest value carries nothing. A player
  // fills an unanimated property with its rest value (three.js PropertyMixer: original state),
  // alone and in crossfades, so the pose is unchanged. Rotations match up to sign (q and -q).
  const atRest = (out: ArrayLike<number>, r: number[]) => {
    const n = r.length;
    for (let k = 0; k < out.length; k += n) {
      let same = true, flip = true;
      for (let i = 0; i < n; i++) {
        if (Math.abs(out[k + i] - r[i]) > 1e-4) same = false;
        if (Math.abs(out[k + i] + r[i]) > 1e-4) flip = false;
      }
      if (!same && !(n === 4 && flip)) return false;
    }
    return true;
  };
  let dropped = 0;
  for (const a of anims) {
    for (const ch of a.listChannels()) {
      const node = ch.getTargetNode(), path = ch.getTargetPath();
      const r = node && path ? rest(node, path) : null;
      const out = ch.getSampler()?.getOutput()?.getArray();
      if (!r || !out || !atRest(out, r)) continue;
      const smp = ch.getSampler();
      ch.dispose();
      if (smp && smp.listParents().every((p) => p === a)) smp.dispose();
      dropped++;
    }
  }
  let quantized = 0;
  for (const a of anims) {
    for (const ch of a.listChannels()) {
      if (ch.getTargetPath() !== 'rotation') continue;
      const acc = ch.getSampler()?.getOutput();
      const src = acc?.getArray();
      if (!acc || !src || !(src instanceof Float32Array)) continue;
      const q = new Int16Array(src.length);
      for (let i = 0; i < src.length; i++) q[i] = Math.round(Math.max(-1, Math.min(1, src[i])) * 32767);
      acc.setArray(q).setNormalized(true);
      quantized++;
    }
  }
  if (quantized) doc.createExtension(KHRMeshQuantization).setRequired(true);
  console.log(`anim-quantize: dropped ${dropped} rest-value channels, ${quantized} rotation channels to int16`);
}

/** Shortest decimal that reads back as the same float32. */
const f32 = (x: number) => {
  for (let p = 1; p < 17; p++) {
    const s = Number(x.toPrecision(p));
    if (Math.fround(s) === Math.fround(x)) return s;
  }
  return x;
};

/**
 * Rewrite a GLB's JSON chunk without values the glTF 2.0 schema defines as defaults
 * (accessor/bufferView byteOffset 0, accessor normalized false, sampler interpolation LINEAR)
 * and with accessor bounds in shortest float32 form. Lossless: a loader reads the same data.
 * Clip files hold thousands of channels, so their JSON outweighs the compressed keys.
 */
function compactGlb(glb: Uint8Array): Uint8Array {
  const dv = new DataView(glb.buffer, glb.byteOffset, glb.byteLength);
  const jsonLen = dv.getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(glb.subarray(20, 20 + jsonLen)));
  for (const a of json.accessors ?? []) {
    if (a.byteOffset === 0) delete a.byteOffset;
    if (a.normalized === false) delete a.normalized;
    if (a.min) a.min = a.min.map(f32);
    if (a.max) a.max = a.max.map(f32);
  }
  for (const v of json.bufferViews ?? []) if (v.byteOffset === 0) delete v.byteOffset;
  for (const an of json.animations ?? []) for (const s of an.samplers ?? []) if (s.interpolation === 'LINEAR') delete s.interpolation;
  let text = new TextEncoder().encode(JSON.stringify(json));
  const pad = (4 - (text.length % 4)) % 4;
  if (pad) text = Uint8Array.from([...text, ...new Array(pad).fill(0x20)]);
  const rest = glb.subarray(20 + jsonLen);
  const out = new Uint8Array(20 + text.length + rest.length);
  const ov = new DataView(out.buffer);
  out.set(glb.subarray(0, 12));
  ov.setUint32(8, out.length, true);
  ov.setUint32(12, text.length, true);
  ov.setUint32(16, 0x4e4f534a, true); // 'JSON'
  out.set(text, 20);
  out.set(rest, 20 + text.length);
  return out;
}

const imageDecoder = async (buffer: Uint8Array) => {
  const { data, info } = await sharp(buffer).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data: new Uint8Array(data), width: info.width, height: info.height };
};

/** --clips-of: drop every clip that the manifest puts in another file. */
function keepClips(doc: import('@gltf-transform/core').Document, spec: string) {
  const cut = spec.lastIndexOf(':'), key = spec.slice(cut + 1);
  const listed = (JSON.parse(readFileSync(spec.slice(0, cut), 'utf8')) as { clips: { name: string; file: string }[] }).clips;
  const want = new Set(listed.filter((c) => c.file === key).map((c) => c.name));
  for (const a of doc.getRoot().listAnimations()) if (!want.delete(a.getName())) for (const x of [...a.listChannels(), ...a.listSamplers(), a]) x.dispose();   // a sampler left behind keeps its keys in the file
  if (want.size) throw new Error(`--clips-of: ${key} lacks ${[...want].join(', ')}`);
}

/** Simplify around the vertices whose `_LOCK` attribute is 1 (vehicle template, `lods.lock`). False when the file has none. */
function simplifyLocked(doc: import('@gltf-transform/core').Document): boolean {
  const prims = doc.getRoot().listMeshes().flatMap((m) => m.listPrimitives());
  if (!prims.some((p) => p.getAttribute('_LOCK'))) return false;
  for (const p of prims) {
    const at = p.getAttribute('POSITION')!, index = p.getIndices()!, mark = p.getAttribute('_LOCK'), n = at.getCount();
    const lock = Uint8Array.from({ length: n }, (_, i) => (mark && mark.getScalar(i) > 0.5 ? 1 : 0));
    const [kept] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(index.getArray()!), new Float32Array(at.getArray()!), 3, new Float32Array(n), 1, [0], lock,
      Math.floor((index.getCount() * simplifyRatio) / 3) * 3, simplifyError);
    p.setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(kept)).setBuffer(index.getBuffer()));
    p.setAttribute('_LOCK', null);
    compactPrimitive(p);
  }
  return true;
}

async function main() {
  await MeshoptDecoder.ready;
  await MeshoptEncoder.ready;
  await MeshoptSimplifier.ready;
  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

  const doc = await io.read(input);
  if (args.includes('--clips-of')) keepClips(doc, args[args.indexOf('--clips-of') + 1]);
  if (dropNormals) for (const m of doc.getRoot().listMaterials()) m.setNormalTexture(null);
  await doc.transform(
    dedup(),
    prune({ keepLeaves: true, keepAttributes: false }), // keepLeaves: sockets are empty leaf nodes
    ...(keepKeys ? [] : [resample({ tolerance: animTol })]),
  );
  const hide = args.includes('--hide') ? args[args.indexOf('--hide') + 1].split(',') : [];
  for (const n of hide) {
    const node = doc.getRoot().listNodes().find((x) => x.getName() === n);
    if (!node) throw new Error(`--hide: no node ${n}`);
    node.setScale([1e-4, 1e-4, 1e-4]); // the bind pose keeps size 1, so setting the scale to 1 shows the part
  }
  if (animQuantize) quantizeAnimations(doc);
  const trisIn = triangles(doc);
  if (simplifyRatio < 1) {
    await doc.transform(weld());
    if (!simplifyLocked(doc)) await doc.transform(simplify({ simplifier: MeshoptSimplifier, ratio: simplifyRatio, error: simplifyError, lockBorder: false }));
  }
  await doc.transform(
    // Resize only; leave encoding to KTX2 below (or keep PNG with --no-ktx2). Ambient occlusion is
    // low-frequency, so it ships at half size by default.
    textureCompress({ encoder: sharp, resize: [aoSize, aoSize], slots: /^occlusionTexture$/ }),
    textureCompress({ encoder: sharp, resize: [texSize, texSize] }),
    ...setTex.map(([set, px]) => textureCompress({ encoder: sharp, resize: [Number(px), Number(px)], pattern: new RegExp(`^${set}`) })),
    ...normalTex.map(([set, px]) => textureCompress({ encoder: sharp, resize: [Number(px), Number(px)], slots: /^normalTexture$/, pattern: new RegExp(`^${set}`) })),
  );
  if (useKtx2) {
    await doc.transform(
      ktx2({ slots: /^normalTexture$/, isUASTC: true, isNormalMap: true, isPerceptual: false, uastcLDRQualityLevel: 2,
             enableRDO: true, rdoQualityLevel: normalRdo, needSupercompression: true, generateMipmap: true, isKTX2File: true, imageDecoder }),
      ktx2({ slots: /^(baseColorTexture|emissiveTexture)$/, isUASTC: false, isPerceptual: true, isSetKTX2SRGBTransferFunc: true,
             qualityLevel: colorQuality, compressionLevel: 2, generateMipmap: true, isKTX2File: true, imageDecoder }),
      ktx2({ slots: /^(metallicRoughnessTexture|occlusionTexture)$/, isUASTC: false, isPerceptual: false,
             qualityLevel: ormQuality, compressionLevel: 2, generateMipmap: true, isKTX2File: true, imageDecoder }),
    );
  }
  if (!raw) {
    await doc.transform(
      quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeWeight: 8 }),
      meshopt({ encoder: MeshoptEncoder, level: meshoptLevel }),
    );
  }
  // GLB: write, then drop schema defaults from the JSON chunk (compactGlb).
  if (output.endsWith('.glb')) writeFileSync(output, compactGlb(await io.writeBinary(doc)));
  else await io.write(output, doc);
  const kb = (p: string) => (statSync(p).size / 1024).toFixed(0);
  const trisOut = triangles(doc);
  console.log(`optimize: ${input} (${kb(input)} KB) → ${output} (${kb(output)} KB) · tex ≤ ${texSize}px · ${useKtx2 ? 'KTX2' : 'PNG'}` +
    ` · tris ${trisIn} → ${trisOut}${raw ? ' · raw' : ''}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
