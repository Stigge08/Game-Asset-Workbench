/**
 * Turn a raw Blender GLB export into a browser runtime file (asset-contract §7).
 *
 *   npm run optimize -- <in.glb> <out.glb> [--tex 2048] [--no-ktx2]
 *
 * Steps: dedup → prune → resample clips → resize textures → KTX2 (UASTC normals,
 * ETC1S colour/ORM) → quantize → meshopt geometry/animation compression.
 */
import { statSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, quantize, resample, textureCompress } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { ktx2 } from 'ktx2-encoder/gltf-transform';
import sharp from 'sharp';

const args = process.argv.slice(2);
const [input, output] = args.filter((a, i) => !a.startsWith('--') && !(args[i - 1] ?? '').startsWith('--tex'));
if (!input || !output) {
  console.error('usage: npm run optimize -- <in.glb> <out.glb> [--tex 2048] [--no-ktx2]');
  process.exit(2);
}
const texIdx = args.indexOf('--tex');
const texSize = texIdx >= 0 ? Number(args[texIdx + 1]) : 2048;
const useKtx2 = !args.includes('--no-ktx2');

const imageDecoder = async (buffer: Uint8Array) => {
  const { data, info } = await sharp(buffer).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data: new Uint8Array(data), width: info.width, height: info.height };
};

async function main() {
  await MeshoptDecoder.ready;
  await MeshoptEncoder.ready;
  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

  const doc = await io.read(input);
  await doc.transform(
    dedup(),
    prune({ keepLeaves: true, keepAttributes: false }), // keepLeaves: sockets are empty leaf nodes
    resample({ tolerance: 1e-4 }),
    // Resize only; leave encoding to KTX2 below (or keep PNG with --no-ktx2).
    textureCompress({ encoder: sharp, resize: [texSize, texSize] }),
  );
  if (useKtx2) {
    await doc.transform(
      ktx2({ slots: /^normalTexture$/, isUASTC: true, isNormalMap: true, isPerceptual: false, uastcLDRQualityLevel: 2,
             enableRDO: true, rdoQualityLevel: 1, needSupercompression: true, generateMipmap: true, isKTX2File: true, imageDecoder }),
      ktx2({ slots: /^(baseColorTexture|emissiveTexture)$/, isUASTC: false, isPerceptual: true, isSetKTX2SRGBTransferFunc: true,
             qualityLevel: 192, compressionLevel: 2, generateMipmap: true, isKTX2File: true, imageDecoder }),
      ktx2({ slots: /^(metallicRoughnessTexture|occlusionTexture)$/, isUASTC: false, isPerceptual: false,
             qualityLevel: 192, compressionLevel: 2, generateMipmap: true, isKTX2File: true, imageDecoder }),
    );
  }
  await doc.transform(
    quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeWeight: 8 }),
    meshopt({ encoder: MeshoptEncoder, level: 'medium' }),
  );
  await io.write(output, doc);
  const kb = (p: string) => (statSync(p).size / 1024).toFixed(0);
  console.log(`optimize: ${input} (${kb(input)} KB) → ${output} (${kb(output)} KB) · tex ≤ ${texSize}px · ${useKtx2 ? 'KTX2' : 'PNG'}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
