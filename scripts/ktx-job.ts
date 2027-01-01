/**
 * Encode one PNG to KTX2 in its own process: ktx-job.ts <in.png> <out.ktx2> <color|normal|data|mask|finemask|cutout:CxR>. Skips unchanged input.
 *
 * cutout:CxR is for leaves on an atlas of C by R cells. Averaging thins leaves out with every mip, because less and less
 * alpha stays above the alpha test. Each mip of each cell gets its alpha scaled so that the part above 0.5 stays equal to
 * the cell's true coverage. The encoder cannot take ready-made mips, so each is encoded alone and joined into one file.
 *
 * DRAFT=1 encodes fast and larger, for trying things out.
 */
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { read, write } from 'ktx-parse';
import { encodeToKTX2 } from 'ktx2-encoder';
import sharp from 'sharp';

const [input, output, kind] = process.argv.slice(2);
const png = readFileSync(input);
const draft = !!process.env.DRAFT;
const common = { generateMipmap: true, isKTX2File: true };
const uastc = { ...common, isUASTC: true, isPerceptual: false, needSupercompression: true, ...(draft ? { uastcLDRQualityLevel: 0 } : { uastcLDRQualityLevel: 2, enableRDO: true, rdoQualityLevel: 1.5 }) };
const cells = /^cutout:(\d+)x(\d+)$/.exec(kind)?.slice(1).map(Number);
const options = kind === 'color'
  ? { ...common, isUASTC: false, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, qualityLevel: 230, compressionLevel: 2 }
  : kind === 'mask' ? { ...common, isUASTC: false, isPerceptual: false, qualityLevel: 230, compressionLevel: 2 }
  : kind === 'finemask' ? { ...common, isUASTC: false, isPerceptual: false, qualityLevel: 255, compressionLevel: 4, maxEndpointClusters: 16128, maxSelectorClusters: 16128 }   // same format on the card as mask, fewer blocks to see
  : cells ? { ...uastc, generateMipmap: false, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, ...(draft ? {} : { uastcLDRQualityLevel: 1 }) }
    : { ...uastc, isNormalMap: kind === 'normal' };
const raw = (w: number, h: number, data: Uint8Array) => ({ ...options, imageDecoder: async () => ({ data, width: w, height: h }) });

const toLin = Float32Array.from({ length: 256 }, (_, i) => (i / 255 <= 0.04045 ? i / 255 / 12.92 : ((i / 255 + 0.055) / 1.055) ** 2.4));
const toByte = (x: number) => Math.round(255 * (x <= 0.0031308 ? x * 12.92 : 1.055 * x ** (1 / 2.4) - 0.055));

async function cutout(cols: number, rows: number) {
  const { data, info } = await sharp(png).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  let [w, h] = [info.width, info.height];
  let px = new Float32Array(w * h * 4);
  for (let i = 0; i < w * h; i++) { for (let c = 0; c < 3; c++) px[4 * i + c] = toLin[data[4 * i + c]]; px[4 * i + 3] = data[4 * i + 3] / 255; }
  const each = (cx: number, cy: number, f: (i: number) => void) => {
    for (let y = Math.floor((cy * h) / rows); y < Math.floor(((cy + 1) * h) / rows); y++) for (let x = Math.floor((cx * w) / cols); x < Math.floor(((cx + 1) * w) / cols); x++) f(4 * (y * w + x) + 3);
  };
  const want: number[] = [];
  for (let c = 0; c < cols * rows; c++) { let s = 0, n = 0; each(c % cols, Math.floor(c / cols), (i) => { s += px[i]; n++; }); want.push(s / n); }
  const levels: ReturnType<typeof read>[] = []; const log: string[] = [];
  for (;;) {
    const scale: number[] = [];
    for (let c = 0; c < cols * rows; c++) {
      const a: number[] = []; each(c % cols, Math.floor(c / cols), (i) => a.push(px[i]));
      // The alpha that exactly the wanted share of texels exceeds is moved to 0.5. Tiny mips have no such value: leave them.
      const k = Math.round(want[c] * a.length); a.sort((x, y) => y - x);
      scale.push(a.length < 16 || k < 1 ? scale[c] ?? 1 : Math.min(3, Math.max(0.5, 0.5 / Math.max((a[k - 1] + (a[k] ?? 0)) / 2, 1e-3))));
    }
    const out = new Uint8Array(w * h * 4);
    for (let i = 0; i < w * h; i++) for (let c = 0; c < 3; c++) out[4 * i + c] = toByte(Math.min(1, px[4 * i + c]));
    for (let c = 0; c < cols * rows; c++) each(c % cols, Math.floor(c / cols), (i) => { out[i] = Math.round(255 * Math.min(1, px[i] * scale[c])); });
    log.push(scale.slice(0, 1).map((v) => v.toFixed(2)).join());
    levels.push(read(await encodeToKTX2(new Uint8Array(png), raw(w, h, out))));
    if (w === 1 && h === 1) break;
    const [W, H] = [Math.max(1, w >> 1), Math.max(1, h >> 1)]; const next = new Float32Array(W * H * 4);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      let wt = 0; const s = [0, 0, 0, 0];                       // colour weighted by alpha, so gaps do not tint the leaves
      for (const [dx, dy] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
        const p = 4 * (Math.min(h - 1, y * 2 + dy) * w + Math.min(w - 1, x * 2 + dx)); const a = px[p + 3] + 1e-3; wt += a;
        for (let c = 0; c < 3; c++) s[c] += px[p + c] * a; s[3] += px[p + 3] / 4;
      }
      for (let c = 0; c < 3; c++) next[4 * (y * W + x) + c] = s[c] / wt; next[4 * (y * W + x) + 3] = s[3];
    }
    px = next; w = W; h = H;
  }
  const file = levels[0]; file.levels = levels.map((l) => l.levels[0]); file.levelCount = file.levels.length;
  console.error(`  alpha scale of the first cell per mip: ${log.join(' ')}`);
  return write(file);
}

const key = createHash('sha256').update(png).update(JSON.stringify([options, kind, 3])).digest('hex');
if (!(existsSync(output) && existsSync(`${output}.key`) && readFileSync(`${output}.key`, 'utf8') === key)) {
  const t0 = Date.now();
  if (cells) writeFileSync(output, await cutout(cells[0], cells[1]));
  else {
    const { data, info } = await sharp(png).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
    writeFileSync(output, await encodeToKTX2(new Uint8Array(png), raw(info.width, info.height, new Uint8Array(data))));
  }
  writeFileSync(`${output}.key`, key);
  console.error(`  ${output.split(/[\\/]/).pop()}: ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
