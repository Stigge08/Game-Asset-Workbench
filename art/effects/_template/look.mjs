/**
 * Pictures of a film in source/, in the game's own colours: node art/effects/_template/look.mjs art/effects/<name> [--film]
 *   source/review.png   nine moments of one card
 *   source/scene.png    cards together as the game sets them: a line of mirrored pieces, or pieces above one another
 *   --film              also source/scene.webp, the same scene moving
 */
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import sharp from 'sharp';

const dir = resolve(process.argv[2]), out = join(dir, 'source'), spec = JSON.parse(readFileSync(join(dir, 'effect.json'), 'utf8')), PX = spec.framePixels, N = spec.columns * spec.rows, flame = spec.kind === 'flame', C = flame ? 1 : 4, both = spec.kind === 'both';
const Cn = C, film = new Float32Array(readFileSync(join(out, 'film.bin')).buffer.slice(0)), W = spec.sizeMetres, T = spec.heightMetres ?? W, G = spec.groundOffset;
/** Value c of frame f (may lie between two) at u, v from 0 to 1. */
const H = both ? new Float32Array(readFileSync(join(out, 'heat.bin')).buffer.slice(0)) : null;
const at = (f, u, v, c, d = film, C = Cn) => { const x = Math.min(PX - 1.001, Math.max(0, u * PX - .5)), y = Math.min(PX - 1.001, Math.max(0, v * PX - .5)), i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, q = (n) => { const o = ((n % N) * PX * PX + j * PX + i) * C + c; return (d[o] * (1 - a) + d[o + C] * a) * (1 - b) + (d[o + PX * C] * (1 - a) + d[o + PX * C + C] * a) * b; }; const n = Math.floor(f), k = f - n; return q(n) * (1 - k) + q(n + 1) * k; };
const shown = (c) => (1 - Math.exp(-.9 * c));
function picture(w, h, px, cards, bg) {
  const o = new Float32Array(px[0] * px[1] * 3); for (let y = 0; y < px[1]; y++) for (let x = 0; x < px[0]; x++) { const z = h * (1 - (y + .5) / px[1]), i = (y * px[0] + x) * 3, b = bg(z); for (let c = 0; c < 3; c++) o[i + c] = b[c]; }
  for (const k of cards) for (let y = 0; y < px[1]; y++) for (let x = 0; x < px[0]; x++) {
    const X = ((x + .5) / px[0] - .5) * w, z = h * (1 - (y + .5) / px[1]), s = k.size ?? 1; let u = (X - k.x) / (W * s) + .5; const v = 1 - (z - k.z + G * s) / (T * s); if (u < 0 || u > 1 || v < 0 || v > 1) continue; if (k.mirror) u = 1 - u; const i = (y * px[0] + x) * 3;
    const glow = (c) => { const q = Math.max(0, c - .02) / .98; if (q < .03) return; const f = [8 * q ** 1.35, 4.4 * q ** 2, 2.2 * q ** 3.4].map(shown), a = .85 * Math.max(f[0], f[1]); for (let c = 0; c < 3; c++) o[i + c] = o[i + c] * (1 - a) + f[c]; };
    if (flame) glow(at(k.frame, u, v, 0)); else { const l = [0, 1, 2, 3].map((c) => at(k.frame, u, v, c)), a = l[3]; if (a >= .004) { const mean = (l[0] + l[1] + l[2] + Math.min(l[0], l[1])) / 4, L = k.mirror ? l[1] : l[0], lit = .55 * L + .6 * l[2] + .15 * mean; for (let c = 0; c < 3; c++) o[i + c] = o[i + c] * (1 - a) + a * shown(spec.smokeColour[c] * (lit * [4.2, 3.9, 3.4][c] + mean * [1.5, 1.7, 2][c]) / Math.max(a, .004)); } if (both) glow(at(k.frame, u, v, 0, H, 1)); }
  }
  const b = Buffer.alloc(o.length); for (let i = 0; i < o.length; i++) b[i] = 255 * Math.min(1, Math.max(0, o[i])) ** (1 / 2.2); return b;
}
const dusk = (z) => (z < .02 ? [.012, .012, .009] : [.02, .026, .035]), day = (z) => (z < 0 ? [.1, .1, .05] : [.3, .42, .58]), bg = flame ? dusk : day;
const one = flame ? (W > T ? [480, Math.round(480 * T / W)] : [Math.round(560 * W / T), 560]) : [384, 384], cols = W > T ? 2 : flame ? 8 : 4, pick = Array.from({ length: 8 }, (_, i) => spec.loop ? i * N / 8 : [1, 3, 7, 13, 21, 31, 43, 55][i]);
await sharp({ create: { width: cols * one[0], height: one[1] * 8 / cols, channels: 3, background: '#000' } }).composite(pick.map((f, i) => ({ input: picture(W, T, one, [{ x: 0, z: G, frame: f }], bg), raw: { width: one[0], height: one[1], channels: 3 }, left: (i % cols) * one[0], top: Math.floor(i / cols) * one[1] }))).png().toFile(join(out, 'review.png'));
const scene = (f) => (spec.scene ?? [{ x: 0, z: 0 }]).map((c) => ({ ...c, frame: (f + (c.shift ?? 0) * N) % N })), [sw, sh] = spec.sceneSize ?? [W, T], size = [1120, Math.round(1120 * sh / sw / 2) * 2]; if (size[1] > 800) { size[0] = Math.round(800 * sw / sh / 2) * 2; size[1] = 800; }
await sharp({ create: { width: size[0], height: size[1] * 2, channels: 3, background: '#000' } }).composite((spec.loop ? [0, 30] : [12, 34]).map((f, i) => ({ input: picture(sw, sh, size, scene(f), bg), raw: { width: size[0], height: size[1], channels: 3 }, left: 0, top: i * size[1] }))).png().toFile(join(out, 'scene.png'));
if (process.argv.includes('--film')) { const frames = Buffer.concat(Array.from({ length: N }, (_, f) => picture(sw, sh, size, scene(f), bg))); await sharp(frames, { raw: { width: size[0], height: size[1] * N, channels: 3, pageHeight: size[1] }, limitInputPixels: false }).webp({ quality: 80, loop: 0, delay: Array(N).fill(Math.round(1000 / spec.fps)), effort: 2 }).toFile(join(out, 'scene.webp')); }
