/**
 * Paints the one set of pictures for the rope, the straps, the cloth and the steel: node scripts/paint.mjs   (in the asset folder)
 * Four strips side by side (STRIP in build.py), each repeats upwards. Everything is computed here; no scans or photos.
 */
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const N = 1024, dir = join(dirname(fileURLToPath(import.meta.url)), '..', 'textures_master');
const height = new Float32Array(N * N), colour = new Float32Array(3 * N * N), orm = new Float32Array(3 * N * N);
const hash = (x, y, s) => { let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const mod = (a, n) => ((a % n) + n) % n, smooth = (t) => t * t * (3 - 2 * t), clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
/** Noise that repeats after 1 in v, and after 1 in u; nu, nv: cells. */
function noise(u, v, nu, nv, s) {
  const x = u * nu, y = v * nv, i = Math.floor(x), j = Math.floor(y), a = smooth(x - i), b = smooth(y - j), h = (p, q) => hash(mod(p, nu), mod(q, nv), s);
  return mix(mix(h(i, j), h(i + 1, j), a), mix(h(i, j + 1), h(i + 1, j + 1), a), b);
}
const cloud = (u, v, nu, nv, s) => (noise(u, v, nu, nv, s) + noise(u, v, 2 * nu, 2 * nv, s + 1) / 2 + noise(u, v, 4 * nu, 4 * nv, s + 2) / 4) / 1.75;

/** Each returns [height mm, r, g, b, occlusion, roughness, metal]. u 0..1 across the strip, v 0..1 upwards. */
function rope(u, v) {                                                  // plaited sheath: 16 bundles, 125 mm round, 250 mm a repeat
  const a = 8 * u + 16 * v, b = 8 * u - 16 * v, i = Math.floor(a), j = Math.floor(b), over = mod(i + j, 2) === 0;
  const across = (over ? a - i : b - j) - 0.5, along = (over ? b - j : a - i) - 0.5, id = over ? mod(i, 8) : 8 + mod(j, 8);
  const dome = Math.sqrt(clamp(1 - (across * 1.96) ** 2)) * (0.62 + 0.38 * Math.cos(along * Math.PI * 0.95));
  const yarn = Math.sin((across * 7 + along * 0.5) * Math.PI * 2) * 0.5 + 0.5, worn = cloud(u, v, 5, 6, 3), fuzz = hash(Math.round(u * 420), Math.round(v * 1024), 7);
  const mark = id === 0, base = mark ? [0.34, 0.30, 0.205] : [0.105, 0.112, 0.088];
  const k = (0.42 + 0.58 * dome) * (0.86 + 0.14 * yarn) * (0.82 + 0.34 * worn) * (0.94 + 0.12 * fuzz), dust = 0.020 * worn * dome;
  return [1.7 * dome + 0.13 * yarn * dome, base[0] * k + dust, base[1] * k + dust * 0.95, base[2] * k + dust * 0.8, 0.45 + 0.55 * dome, 0.86 - 0.06 * dome, 0];
}
function web(u, v) {                                                   // herringbone strap, 125 mm a repeat, about 26 mm wide
  const rows = 52, cols = 14, x = u * cols, col = Math.floor(x), y = v * rows + (col % 2 ? x - col : 1 - (x - col)) * 1.0, t = mod(y, 1);
  const rib = Math.sin(t * Math.PI), gap = Math.sin((x - col) * Math.PI) ** 0.4, edge = clamp(Math.min(u, 1 - u) / 0.05), w = cloud(u, v, 3, 5, 21), h = rib * gap;
  const seam = Math.abs(Math.abs(u - 0.5) - 0.40) < 0.013 && mod(v * 34, 1) < 0.66;
  const k = (0.62 + 0.38 * h) * (0.80 + 0.36 * w) * (0.75 + 0.25 * edge);
  const c = seam ? [0.24, 0.21, 0.15] : [0.43, 0.375, 0.265];
  return [0.42 * h + (seam ? 0.35 : 0) - 0.5 * (1 - edge), c[0] * k, c[1] * k, c[2] * k, 0.65 + 0.35 * h, 0.84, 0];
}
function cloth(u, v) {                                                 // heavy canvas, 250 mm a repeat
  const nx = 96, ny = 140, a = Math.sin(u * nx * Math.PI) ** 2, b = Math.sin(v * ny * Math.PI) ** 2, on = (Math.floor(u * nx) + Math.floor(v * ny)) % 2, h = on ? a : b;
  const w = cloud(u, v, 4, 5, 41), scuff = smooth(clamp((cloud(u, v, 7, 9, 47) - 0.60) / 0.16)), k = (0.74 + 0.26 * h) * (0.78 + 0.42 * w);
  return [0.22 * h + 0.5 * w, mix(0.185 * k, 0.29, 0.38 * scuff), mix(0.195 * k, 0.27, 0.38 * scuff), mix(0.135 * k, 0.20, 0.38 * scuff), 0.75 + 0.25 * h, 0.88, 0];
}
function steel(u, v) {                                                 // dark treated steel, rubbed bright in places
  const w = cloud(u, v, 5, 8, 61), rub = smooth(clamp((cloud(u, v, 9, 24, 67) - 0.60) / 0.20)), line = noise(u, v, 48, 6, 71), pit = hash(Math.round(u * 170), Math.round(v * 512), 73) > 0.985 ? 1 : 0;
  const g = mix(0.27 + 0.08 * w, 0.44 + 0.08 * line, rub) * (1 - 0.35 * pit);
  return [0.02 * line - 0.03 * pit, g * 0.98, g, g * 1.02, 1, mix(0.50 + 0.1 * w, 0.31 + 0.08 * line, rub), 1];
}
const STRIP = [[0.01, 0.41, rope, true], [0.43, 0.61, web, false], [0.63, 0.80, cloth, true], [0.82, 0.99, steel, true]];
const WIDE = 0.315 * 1000;                                              // 0.4 of the picture is 126 mm of rope
for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
  const s = (x + 0.5) / N, k = s < 0.42 ? 0 : s < 0.62 ? 1 : s < 0.81 ? 2 : 3, [lo, hi, f, round] = STRIP[k], u = (s - lo) / (hi - lo);
  const p = f(round ? mod(u, 1) : clamp(u, 0.001, 0.999), 1 - (y + 0.5) / N), i = y * N + x;
  height[i] = p[0];
  for (let c = 0; c < 3; c++) { colour[3 * i + c] = p[1 + c]; orm[3 * i + c] = p[4 + c]; }
}
const to8 = (v) => Math.round(255 * clamp(v)), rgb = Buffer.alloc(3 * N * N), ao = Buffer.alloc(3 * N * N), nrm = Buffer.alloc(3 * N * N);
const seam = (x) => (Math.abs(x / N - 0.42) < 0.0015 || Math.abs(x / N - 0.62) < 0.0015 || Math.abs(x / N - 0.81) < 0.0015);
for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
  const i = y * N + x, at = (a, b) => height[mod(b, N) * N + clamp(a, 0, N - 1)], px = WIDE / N, py = (x / N > 0.42 && x / N < 0.62 ? 125 : 250) / N;
  let dx = seam(x) ? 0 : (at(x + 1, y) - at(x - 1, y)) / (2 * px), dy = (at(x, y - 1) - at(x, y + 1)) / (2 * py);
  const l = Math.hypot(dx, dy, 1);
  for (let c = 0; c < 3; c++) { rgb[3 * i + c] = to8(colour[3 * i + c]); ao[3 * i + c] = to8(orm[3 * i + c]); }
  [-dx / l, -dy / l, 1 / l].forEach((v, c) => { nrm[3 * i + c] = to8(v * 0.5 + 0.5); });
}
const raw = { raw: { width: N, height: N, channels: 3 } };
await Promise.all([['colour', rgb], ['orm', ao], ['normal', nrm]].map(([n, b]) => sharp(b, raw).png().toFile(join(dir, `${n}.png`))));
console.log('painted', dir);
