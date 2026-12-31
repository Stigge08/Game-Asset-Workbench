/**
 * Paints the hangar ship's two sets of textures and packs them (docs/asset-contract.md, section 17).
 *
 *   npm run ship:textures -- art/ships/hangar_ship_generic
 *
 * plates: one square of steel plates, 12 x 12 m, repeats in both directions; the vertex colours give it its grey.
 * detail: one sheet of flat pieces with holes (railings, window frames, pipes, doors, marks). Its places are in build.py, SHEET.
 */
import { mkdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import sharp from 'sharp';
import { texture } from './equipment-lib';

const dir = resolve(process.argv[2] ?? ''), master = join(dir, 'textures_master'), repo = resolve(dir, '../../..'), N = 1024;
for (const d of [master, join(dir, 'source/raw'), join(dir, 'export/textures')]) mkdirSync(d, { recursive: true });

// ---- plates
let seed = 7; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 2 ** 32; };
/** Soft noise that repeats: n cells across. */
function noise(n: number, m = n) {
  const g = Float32Array.from({ length: n * m }, rnd), s = (t: number) => t * t * (3 - 2 * t);
  return (x: number, y: number) => { const u = (x / N) * n, v = (y / N) * m, i = Math.floor(u), j = Math.floor(v), a = s(u - i), b = s(v - j), q = (p: number, r: number) => g[((r % m) + m) % m * n + ((p % n) + n) % n]; return (q(i, j) * (1 - a) + q(i + 1, j) * a) * (1 - b) + (q(i, j + 1) * (1 - a) + q(i + 1, j + 1) * a) * b; };
}
const big = noise(5), mid = noise(17), small = noise(70), fine = noise(300), run = noise(120, 9), rows = 4, tone = Array.from({ length: 16 }, rnd);
const height = new Float32Array(N * N), rust = new Float32Array(N * N), dirt = new Float32Array(N * N), shade = new Float32Array(N * N);
for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
  const k = y * N + x, h = N / rows, r = Math.floor(y / h), off = (r % 2) * (N / 4), px = (x + off) % N, c = Math.floor(px / (N / 2)), dx = Math.min(px % (N / 2), N / 2 - (px % (N / 2))), dy = Math.min(y % h, h - (y % h)), d = Math.min(dx, dy);
  const weld = Math.exp(-((d / 1.3) ** 2)), bow = Math.min(1, d / 60);                      // a bead of weld; the plate sinks a little between its frames
  height[k] = weld * 1.0 - bow * 1.6 + (big(x, y) - 0.5) * 5 + (fine(x, y) - 0.5) * 0.05;
  rust[k] = Math.max(0, mid(x, y) * 0.6 + small(x, y) * 0.55 - 0.8) * 2.4 * Math.exp(-d / 14) + Math.max(0, small(x, y) + fine(x, y) * 0.35 - 1.2) * 1.2;
  dirt[k] = 0.55 * big(x, y) + 0.3 * mid(x, y) + 0.08 * run(x, y) + 0.08 + 0.3 * Math.exp(-d / 9);
  shade[k] = 0.95 + 0.06 * tone[r * 2 + c] - 0.12 * dirt[k] + 0.02 * (fine(x, y) - 0.5) - 0.1 * weld;
}
const col = Buffer.alloc(N * N * 3), nor = Buffer.alloc(N * N * 3), orm = Buffer.alloc(N * N * 3), byte = (v: number) => Math.max(0, Math.min(255, Math.round(v * 255)));
for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
  const k = y * N + x, at = (a: number, b: number) => height[((b + N) % N) * N + ((a + N) % N)], r = Math.min(1, rust[k]);
  const g = [shade[k], shade[k], shade[k] * 0.995], o = [0.62, 0.42, 0.29];
  for (let i = 0; i < 3; i++) col[3 * k + i] = byte(g[i] * (1 - r * 0.75) + o[i] * r * 0.75);
  const nx = (at(x - 1, y) - at(x + 1, y)) * 0.55, ny = (at(x, y + 1) - at(x, y - 1)) * 0.55, l = Math.hypot(nx, ny, 1);
  nor[3 * k] = byte((nx / l) * 0.5 + 0.5); nor[3 * k + 1] = byte((ny / l) * 0.5 + 0.5); nor[3 * k + 2] = byte((1 / l) * 0.5 + 0.5);
  orm[3 * k] = byte(1 - 0.25 * Math.max(0, dirt[k] - 0.5)); orm[3 * k + 1] = byte(0.62 + 0.3 * dirt[k] + 0.2 * r); orm[3 * k + 2] = byte(0.0);
}
for (const [n, b] of [['plates_colour', col], ['plates_normal', nor], ['plates_orm', orm]] as const) await sharp(b, { raw: { width: N, height: N, channels: 3 } }).png().toFile(join(master, `${n}.png`));

// ---- detail: 2048 px across are 8 m in the strips
const box = (x: number, y: number, w: number, h: number, f: string, more = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}" ${more}/>`, many = (n: number, f: (i: number) => string) => Array.from({ length: n }, (_, i) => f(i)).join('');
const pipe = (y: number, r: number, a: string, b: string) => `<linearGradient id="p${y}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${a}"/><stop offset=".35" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>${box(0, y - r, 2048, 2 * r, `url(#p${y})`)}`;
const rail = many(4, (i) => box(i * 512 + 244, 4, 24, 252, '#8d9296')) + [6, 88, 170].map((y) => box(0, y, 2048, 16, '#a3a8ac')).join('') + box(0, 226, 2048, 30, '#7d8286');
const frames = box(0, 256, 2048, 26, '#777d82') + box(0, 484, 2048, 28, '#666c71') + many(4, (i) => box(i * 512 - 18, 256, 36, 256, '#70767b') + box(i * 512 - 18 + 6, 256, 5, 256, '#a2a7ab')) + box(2030, 256, 18, 256, '#70767b');
const pipes = pipe(552, 26, '#a8adb0', '#4d5256') + pipe(618, 18, '#a5523f', '#4a211a') + pipe(664, 12, '#b0b4b6', '#565b5f') + pipe(722, 30, '#8d9398', '#3e4347') + many(8, (i) => box(i * 256 + 118, 516, 18, 248, '#5a6064') + box(i * 256 + 118, 516, 5, 248, '#8b9195'));
const hazard = box(0, 768, 2048, 128, '#c9a227') + many(17, (i) => `<path d="M${i * 128 - 64} 896l64-128h64l-64 128z" fill="#1e1f20"/>`) ;
const cell = (c: number, r: number, s: string) => `<svg x="${c * 512}" y="${1024 + r * 512}" width="512" height="512" viewBox="0 0 512 512">${s}</svg>`;
const door = box(96, 8, 320, 496, '#4f555a', 'rx="46"') + box(116, 28, 280, 456, '#8a9095', 'rx="36"') + box(128, 40, 256, 432, '#7b8186', 'rx="30"') + [110, 256, 400].map((y) => box(104, y - 12, 44, 24, '#3a3f43') + box(364, y - 12, 44, 24, '#3a3f43')).join('') + `<circle cx="256" cy="256" r="44" fill="none" stroke="#33383b" stroke-width="12"/>` + box(212, 251, 88, 10, '#33383b') + box(251, 212, 10, 88, '#33383b');
const vent = box(8, 8, 496, 496, '#666c70', 'rx="8"') + box(32, 32, 448, 448, '#202326') + many(11, (i) => box(32, 40 + i * 40, 448, 20, '#7f858a') + box(32, 40 + i * 40, 448, 5, '#a9aeb2'));
const lockers = many(4, (i) => box(i * 128 + 2, 4, 124, 504, '#5f6b66') + box(i * 128 + 8, 10, 112, 492, '#75827c') + many(4, (j) => box(i * 128 + 34, 50 + j * 16, 60, 6, '#39413d')) + box(i * 128 + 96, 240, 10, 44, '#2f3532'));
const ring = `<circle cx="256" cy="256" r="232" fill="none" stroke="#d8d9d6" stroke-width="26"/><circle cx="256" cy="256" r="150" fill="none" stroke="#d8d9d6" stroke-width="12"/>` + many(4, (i) => `<path d="M256 10v70" stroke="#d8d9d6" stroke-width="22" transform="rotate(${i * 90} 256 256)"/>`);
const screen = box(0, 0, 512, 512, '#0b1a1c') + many(9, (i) => `<path d="M${i * 64} 0v512M0 ${i * 64}h512" stroke="#1d4a4d" stroke-width="3"/>`) + `<path d="M150 90q90-60 190 10t60 190q-70 110-190 70t-120-120q10-90 60-150z" fill="#2f6a4c" stroke="#7fd6a0" stroke-width="6"/><circle cx="256" cy="256" r="190" fill="none" stroke="#6fd4d8" stroke-width="4"/><path d="M256 30v452M30 256h452" stroke="#6fd4d8" stroke-width="3"/><circle cx="300" cy="210" r="14" fill="#ff7a4d"/>`;
const ladder = box(150, 0, 34, 512, '#8b9094') + box(328, 0, 34, 512, '#8b9094') + many(6, (i) => box(170, 34 + i * 85, 172, 20, '#a5aaad'));
const board = box(24, 24, 464, 464, '#5d6469', 'rx="10"') + box(44, 44, 424, 424, '#7e868b') + box(70, 70, 170, 120, '#2a2f32') + many(5, (i) => box(280, 74 + i * 34, 60, 16, ['#d05a3c', '#d9b23a', '#5fae5a', '#5fae5a', '#d9b23a'][i]) + box(360, 74 + i * 34, 80, 16, '#3b4145')) + many(3, (i) => box(80 + i * 125, 290, 90, 130, '#6a7277') + box(116 + i * 125, 310, 18, 60, '#2b3033'));
const hose = box(30, 20, 452, 472, '#6d7479', 'rx="12"') + box(48, 38, 416, 436, '#33393d') + many(6, (i) => `<ellipse cx="246" cy="${262 + i * 5}" rx="${74 + i * 17}" ry="${104 + i * 17}" fill="none" stroke="${i % 2 ? '#b7ab90' : '#cfc4a8'}" stroke-width="15"/>`) + box(206, 60, 84, 60, '#a8352a', 'rx="8"') + `<path d="M404 330l18 92h-36z" fill="#b98f3e"/>` + box(394, 296, 20, 40, '#8f6d2c');
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048">${rail}${frames}${pipes}${hazard}${cell(0, 0, door)}${cell(1, 0, vent)}${cell(2, 0, lockers)}${cell(3, 0, ring)}${cell(0, 1, screen)}${cell(1, 1, ladder)}${cell(2, 1, board)}${cell(3, 1, hose)}</svg>`;
// wear over all of it, and the colour carried on under the holes so that no dark edge shows
const { data: d } = await sharp(Buffer.from(svg)).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
for (let y = 0; y < 2048; y++) for (let x = 0; x < 2048; x++) { const k = 4 * (y * 2048 + x), w = 1 - 0.22 * (0.6 * mid(x % N, y % N) + 0.4 * small(x % N, y % N)); if (d[k + 3] < 128) { d[k] = d[k + 1] = 140; d[k + 2] = 142; } else for (let i = 0; i < 3; i++) d[k + i] = Math.round(d[k + i] * w); }
await sharp(d, { raw: { width: 2048, height: 2048, channels: 4 } }).png().toFile(join(master, 'detail_colour.png'));

// ---- the line round the hull, one texture for each side: above its name (22 x 2.6 m), below the plain line
for (const [side, name, colour] of [['iron', 'IRON DIVISION', '#23507f'], ['rebels', 'REBELS', '#a8421c']] as const) {
  const edge = (y: number) => box(0, y, 1024, 30, '#e4e4de') + box(0, y + 482, 1024, 30, '#e4e4de');
  const t = `<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024">${box(0, 0, 1024, 1024, colour)}${edge(0)}${edge(512)}<g transform="translate(512 397) scale(.255 1)"><text text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="400" letter-spacing="24" fill="#ecece6">${name}</text></g></svg>`;
  const { data: p } = await sharp(Buffer.from(t)).removeAlpha().raw().toBuffer({ resolveWithObject: true });
  for (let y = 0; y < 1024; y++) for (let x = 0; x < 1024; x++) { const k = y * 1024 + x, w = 0.97 - 0.3 * Math.max(0, dirt[k] - 0.3), r = Math.min(0.7, Math.max(0, small(x, y) + fine(x, y) * 0.3 - 0.98) * 3); for (let i = 0; i < 3; i++) p[3 * k + i] = Math.round((p[3 * k + i] * (1 - r) + [112, 116, 120][i] * r) * w); }
  await sharp(p, { raw: { width: 1024, height: 1024, channels: 3 } }).png().toFile(join(master, `team_${side}.png`));
}

for (const [n, kind, size] of [['plates_colour', 'color', 1024], ['plates_normal', 'normal', 1024], ['plates_orm', 'mask', 512], ['detail_colour', 'color', 1024], ['team_iron', 'color', 1024], ['team_rebels', 'color', 1024]] as const) await texture(dir, repo, 'ship', n, kind, size);
