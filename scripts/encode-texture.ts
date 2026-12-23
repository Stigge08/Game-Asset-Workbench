/**
 * Encode one PNG as a standalone KTX2 colour texture (ETC1S, mipmaps), e.g. a vehicle paint scheme
 * that replaces a material's base colour map (asset-contract §10).
 *
 *   tsx scripts/encode-texture.ts <in.png> <out.ktx2> [size] [quality 1-255]
 */
import { readFileSync, statSync, writeFileSync } from 'node:fs';
import { encodeToKTX2 } from 'ktx2-encoder';
import sharp from 'sharp';

const [input, output, size = '2048', quality = '192'] = process.argv.slice(2);
if (!input || !output) {
  console.error('usage: tsx scripts/encode-texture.ts <in.png> <out.ktx2> [size] [quality]');
  process.exit(2);
}
const png = await sharp(readFileSync(input)).resize(Number(size), Number(size), { withoutEnlargement: true }).png().toBuffer();
const imageDecoder = async (buffer: Uint8Array) => {
  const { data, info } = await sharp(buffer).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data: new Uint8Array(data), width: info.width, height: info.height };
};
writeFileSync(output, await encodeToKTX2(new Uint8Array(png), {
  isUASTC: false, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, qualityLevel: Number(quality), compressionLevel: 2, generateMipmap: true, isKTX2File: true, imageDecoder,
}));
console.log(`encode-texture: ${output} (${(statSync(output).size / 1024).toFixed(0)} KB)`);
