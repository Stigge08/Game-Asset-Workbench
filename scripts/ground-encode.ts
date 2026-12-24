/**
 * Encode a baked ground tile to runtime KTX2 textures and write its manifest.
 *
 *   npx tsx scripts/ground-encode.ts art/ground/<name>
 *   npx tsx scripts/ground-encode.ts art/buildings/<kit>/surfaces/<name>
 *
 * Reads source/*.png and source/report.json from the bake; writes export/<name>_{albedo,normal,arh}.ktx2
 * and export/manifest.json (docs/environment-contract.md §2). The textures are encoded in parallel processes.
 * UASTC with rate-distortion takes minutes at 2048, so a map whose pixels and settings are unchanged is kept.
 */
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { encodeToKTX2 } from 'ktx2-encoder';
import sharp from 'sharp';

const dir = resolve(process.argv[2] ?? '');
const only = process.argv[3];
const wall = existsSync(join(dir, 'surface.json'));                 // a building surface: same maps and template as a ground
const spec = JSON.parse(readFileSync(join(dir, wall ? 'surface.json' : 'ground.json'), 'utf8'));
const src = (f: string) => join(dir, 'source', f);
const out = (map: string) => join(dir, 'export', `${spec.name}_${map}.ktx2`);
const template = JSON.parse(readFileSync(fileURLToPath(new URL('../art/ground/_template/template.json', import.meta.url)), 'utf8'));
const templateVersion = `${template.id}@${template.version}`;
const MAPS = ['albedo', 'normal', 'arh'] as const;

const sha = (p: string) => createHash('sha256').update(readFileSync(p)).digest('hex');

const imageDecoder = async (buffer: Uint8Array) => {
  const { data, info } = await sharp(buffer).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data: new Uint8Array(data), width: info.width, height: info.height };
};

async function encode(map: (typeof MAPS)[number]) {
  let png: Buffer;
  if (map === 'arh') {
    // Occlusion, roughness and height are smoother than colour: half size.
    const size = spec.resolution / 2;
    const one = (f: string) => sharp(src(f)).toColourspace('b-w').resize(size, size, { kernel: 'cubic' }).extractChannel(0).raw({ depth: 'uchar' });
    const [r, g] = await Promise.all(['ao.png', 'roughness.png'].map((f) => one(f).toBuffer()));
    const h16 = await sharp(src('height.png')).toColourspace('grey16').resize(size, size, { kernel: 'cubic' }).extractChannel(0).raw({ depth: 'ushort' }).toBuffer();
    const h = new Uint16Array(h16.buffer, h16.byteOffset, h16.length / 2);
    const rgb = Buffer.alloc(size * size * 3);
    for (let i = 0; i < size * size; i++) { rgb[3 * i] = r[i]; rgb[3 * i + 1] = g[i]; rgb[3 * i + 2] = Math.round(h[i] / 257); }
    png = await sharp(rgb, { raw: { width: size, height: size, channels: 3 } }).png().toBuffer();
  } else png = readFileSync(src(`${map}.png`));
  const common = { generateMipmap: true, isKTX2File: true, imageDecoder };
  const uastc = { ...common, isUASTC: true, isPerceptual: false, uastcLDRQualityLevel: 2, enableRDO: true, rdoQualityLevel: 1.5, needSupercompression: true };
  const options = map === 'albedo'
    ? { ...common, isUASTC: false, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, qualityLevel: 230, compressionLevel: 2 }
    : { ...uastc, isNormalMap: map === 'normal' };
  const key = createHash('sha256').update(png).update(JSON.stringify(options)).digest('hex');
  const stamp = src(`${map}.encoded`);
  if (existsSync(out(map)) && existsSync(stamp) && readFileSync(stamp, 'utf8') === key + sha(out(map))) { console.error(`  ${map}: unchanged`); return; }
  const t0 = Date.now();
  const data = await encodeToKTX2(new Uint8Array(png), options);
  writeFileSync(out(map), data);
  writeFileSync(stamp, key + sha(out(map)));
  console.error(`  ${map}: ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}

mkdirSync(join(dir, 'export'), { recursive: true });
if (only) await encode(only as (typeof MAPS)[number]);
else {
  const t0 = Date.now();
  await Promise.all(MAPS.map((m) => new Promise<void>((ok, bad) => {
    spawn(process.execPath, ['--import', 'tsx', fileURLToPath(import.meta.url), dir, m], { stdio: ['ignore', 'ignore', 'inherit'] })
      .on('exit', (c) => (c === 0 ? ok() : bad(new Error(`${m} failed`))));
  })));
  const rep = JSON.parse(readFileSync(src('report.json'), 'utf8'));
  if (rep.resolution !== spec.resolution) throw new Error(`source/ holds a ${rep.resolution}px preview bake; run the full bake first`);
  const manifest = {
    manifestVersion: 1, id: `${wall ? 'surface' : 'ground'}.${spec.name}`, type: wall ? 'surface' : 'ground', version: spec.version,
    files: { textures: Object.fromEntries(MAPS.map((m) => [m, `${spec.name}_${m}.ktx2`])) },
    template: templateVersion,
    tileMetres: spec.tileMetres, heightRangeMetres: rep.heightRangeMetres,
    channels: { normal: 'OpenGL (+Y up)', arh: { r: 'ambientOcclusion', g: 'roughness', b: 'height' } },
    meanAlbedoLinear: rep.meanAlbedoLinear,
    provenance: { sources: ['Modelled and baked in this repo; no scans or photos'], license: 'Own work', authoredWith: 'Blender 5.3.1' },
  };
  writeFileSync(join(dir, 'export', 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
  console.log(MAPS.map((m) => `${m} ${(statSync(out(m)).size / 1024).toFixed(0)} KB`).join(' · '), `· ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
