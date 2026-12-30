/**
 * Paints the one set of pictures for the rope, the black plastic, the green paint and the steel: node scripts/paint.mjs   (in the asset folder)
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
function rope(u, v) {                                                  // plaited sheath, 11 mm thick: 35 mm round, 100 mm a repeat
  const a = 6 * u + 14 * v, b = 6 * u - 14 * v, i = Math.floor(a), j = Math.floor(b), over = mod(i + j, 2) === 0;
  const across = (over ? a - i : b - j) - 0.5, along = (over ? b - j : a - i) - 0.5, id = over ? mod(i, 6) : 6 + mod(j, 6);
  const dome = Math.sqrt(clamp(1 - (across * 1.96) ** 2)) * (0.62 + 0.38 * Math.cos(along * Math.PI * 0.95)), worn = cloud(u, v, 4, 5, 3);
  const base = id % 6 === 0 ? [0.12, 0.13, 0.10] : [0.40, 0.355, 0.255], k = (0.45 + 0.55 * dome) * (0.80 + 0.34 * worn);
  return [0.55 * dome, base[0] * k, base[1] * k, base[2] * k, 0.45 + 0.55 * dome, 0.88 - 0.06 * dome, 0];
}
function black(u, v) {                                                 // moulded plastic, fine grain, rubbed grey here and there
  const w = cloud(u, v, 5, 6, 21), grain = hash(Math.round(u * 245), Math.round(v * 1024), 23), rub = smooth(clamp((cloud(u, v, 9, 12, 27) - 0.62) / 0.2)), g = mix(0.045 + 0.020 * w, 0.115, 0.55 * rub);
  return [0.05 * grain, g, g * 1.01, g * 1.03, 1, mix(0.62 + 0.08 * grain, 0.48, rub), 0];
}
function green(u, v) {                                                 // paint over aluminium, chipped to the metal in small spots
  const w = cloud(u, v, 5, 6, 41), dust = cloud(u, v, 3, 4, 45), chip = cloud(u, v, 26, 26, 49) > 0.80 ? 1 : 0, scratch = noise(u, v, 60, 3, 53) > 0.965 ? 0.6 : 0, m = Math.max(chip, scratch);
  const c = [0.150, 0.160, 0.105].map((x) => x * (0.80 + 0.36 * w) + 0.035 * dust);
  return [0.08 * (1 - m), mix(c[0], 0.42, m), mix(c[1], 0.42, m), mix(c[2], 0.41, m), 1, mix(0.62 + 0.10 * w, 0.38, m), m];
}
function steel(u, v) {                                                 // dark treated steel, rubbed bright in places
  const w = cloud(u, v, 5, 8, 61), rub = smooth(clamp((cloud(u, v, 9, 24, 67) - 0.60) / 0.20)), line = noise(u, v, 48, 6, 71), pit = hash(Math.round(u * 170), Math.round(v * 512), 73) > 0.985 ? 1 : 0;
  const g = mix(0.27 + 0.08 * w, 0.44 + 0.08 * line, rub) * (1 - 0.35 * pit);
  return [0.02 * line - 0.03 * pit, g * 0.98, g, g * 1.02, 1, mix(0.50 + 0.1 * w, 0.31 + 0.08 * line, rub), 1];
}
const STRIP = [[0.01, 0.23, rope, true], [0.25, 0.49, black, true], [0.51, 0.75, green, true], [0.77, 0.99, steel, true]];
for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
  const s = (x + 0.5) / N, k = s < 0.24 ? 0 : s < 0.50 ? 1 : s < 0.76 ? 2 : 3, [lo, hi, f, round] = STRIP[k], u = (s - lo) / (hi - lo);
  const p = f(round ? mod(u, 1) : clamp(u, 0.001, 0.999), 1 - (y + 0.5) / N), i = y * N + x;
  height[i] = p[0];
  for (let c = 0; c < 3; c++) { colour[3 * i + c] = p[1 + c]; orm[3 * i + c] = p[4 + c]; }
}
const to8 = (v) => Math.round(255 * clamp(v)), rgb = Buffer.alloc(3 * N * N), ao = Buffer.alloc(3 * N * N), nrm = Buffer.alloc(3 * N * N);
const seam = (x) => [0.24, 0.50, 0.76].some((e) => Math.abs(x / N - e) < 0.0015);
for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
  const i = y * N + x, at = (a, b) => height[mod(b, N) * N + clamp(a, 0, N - 1)], rope_ = x / N < 0.24, px = (rope_ ? 157 : 500) / N, py = (rope_ ? 100 : 250) / N;
  let dx = seam(x) ? 0 : (at(x + 1, y) - at(x - 1, y)) / (2 * px), dy = (at(x, y - 1) - at(x, y + 1)) / (2 * py);
  const l = Math.hypot(dx, dy, 1);
  for (let c = 0; c < 3; c++) { rgb[3 * i + c] = to8(colour[3 * i + c]); ao[3 * i + c] = to8(orm[3 * i + c]); }
  [-dx / l, -dy / l, 1 / l].forEach((v, c) => { nrm[3 * i + c] = to8(v * 0.5 + 0.5); });
}
const raw = { raw: { width: N, height: N, channels: 3 } };
await Promise.all([['colour', rgb], ['orm', ao], ['normal', nrm]].map(([n, b]) => sharp(b, raw).png().toFile(join(dir, `${n}.png`))));
console.log('painted', dir);
