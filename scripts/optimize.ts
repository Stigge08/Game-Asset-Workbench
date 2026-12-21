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
 *   --normal-rdo <l>     UASTC rate-distortion level for normal maps (default 1; higher is smaller)
 *   --raw                stop before KTX2, quantize and meshopt: a plain GLB that Blender can
 *                        import, for review renders of the exact runtime geometry
 */
import { statSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, quantize, resample, simplify, textureCompress, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { ktx2 } from 'ktx2-encoder/gltf-transform';
import sharp from 'sharp';

const args = process.argv.slice(2);
const VALUE_FLAGS = ['--tex', '--ao-tex', '--simplify', '--simplify-error', '--normal-rdo'];
const [input, output] = args.filter((a, i) => !a.startsWith('--') && !VALUE_FLAGS.includes(args[i - 1] ?? ''));
if (!input || !output) {
  console.error('usage: npm run optimize -- <in.glb> <out.glb> [--tex 2048] [--no-ktx2]');
  process.exit(2);
}
const texIdx = args.indexOf('--tex');
const texSize = texIdx >= 0 ? Number(args[texIdx + 1]) : 2048;
const raw = args.includes('--raw');
const useKtx2 = !args.includes('--no-ktx2') && !raw;
const num = (flag: string, dflt: number) => (args.includes(flag) ? Number(args[args.indexOf(flag) + 1]) : dflt);
const simplifyRatio = num('--simplify', 1);
const simplifyError = num('--simplify-error', 0.004);
const normalRdo = num('--normal-rdo', 1);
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

const imageDecoder = async (buffer: Uint8Array) => {
  const { data, info } = await sharp(buffer).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data: new Uint8Array(data), width: info.width, height: info.height };
};

async function main() {
  await MeshoptDecoder.ready;
  await MeshoptEncoder.ready;
  await MeshoptSimplifier.ready;
  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

  const doc = await io.read(input);
  await doc.transform(
    dedup(),
    prune({ keepLeaves: true, keepAttributes: false }), // keepLeaves: sockets are empty leaf nodes
    resample({ tolerance: 1e-4 }),
  );
  const trisIn = triangles(doc);
  if (simplifyRatio < 1) {
    await doc.transform(weld(), simplify({ simplifier: MeshoptSimplifier, ratio: simplifyRatio, error: simplifyError, lockBorder: false }));
  }
  await doc.transform(
    // Resize only; leave encoding to KTX2 below (or keep PNG with --no-ktx2). Ambient occlusion is
    // low-frequency, so it ships at half size by default.
    textureCompress({ encoder: sharp, resize: [aoSize, aoSize], slots: /^occlusionTexture$/ }),
    textureCompress({ encoder: sharp, resize: [texSize, texSize] }),
  );
  if (useKtx2) {
    await doc.transform(
      ktx2({ slots: /^normalTexture$/, isUASTC: true, isNormalMap: true, isPerceptual: false, uastcLDRQualityLevel: 2,
             enableRDO: true, rdoQualityLevel: normalRdo, needSupercompression: true, generateMipmap: true, isKTX2File: true, imageDecoder }),
      ktx2({ slots: /^(baseColorTexture|emissiveTexture)$/, isUASTC: false, isPerceptual: true, isSetKTX2SRGBTransferFunc: true,
             qualityLevel: 192, compressionLevel: 2, generateMipmap: true, isKTX2File: true, imageDecoder }),
      ktx2({ slots: /^(metallicRoughnessTexture|occlusionTexture)$/, isUASTC: false, isPerceptual: false,
             qualityLevel: 192, compressionLevel: 2, generateMipmap: true, isKTX2File: true, imageDecoder }),
    );
  }
  if (!raw) {
    await doc.transform(
      quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeWeight: 8 }),
      meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
    );
  }
  await io.write(output, doc);
  const kb = (p: string) => (statSync(p).size / 1024).toFixed(0);
  const trisOut = triangles(doc);
  console.log(`optimize: ${input} (${kb(input)} KB) → ${output} (${kb(output)} KB) · tex ≤ ${texSize}px · ${useKtx2 ? 'KTX2' : 'PNG'}` +
    ` · tris ${trisIn} → ${trisOut}${raw ? ' · raw' : ''}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
