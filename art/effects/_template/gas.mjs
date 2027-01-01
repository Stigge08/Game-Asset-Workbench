/**
 * Flame and smoke films from our own gas solver (gas.js, on the graphics card in a headless Chrome).
 *
 *   node art/effects/_template/gas.mjs art/effects/<name> [--preview] [--reuse-sim]
 *
 * Reads <name>/effect.json and <name>/scripts/sources.mjs, whose default export gives the sources for a time in seconds.
 * Writes sheets, review pictures and report.json to <name>/source/ (not in git); then run npm run effect:encode.
 */
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { closeSync, existsSync, mkdirSync, mkdtempSync, openSync, readFileSync, rmSync, writeFileSync, writeSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';

const args = process.argv.slice(2), dir = resolve(args[0]), here = dirname(fileURLToPath(import.meta.url)), PREVIEW = args.includes('--preview'), REUSE = args.includes('--reuse-sim');
const spec = JSON.parse(readFileSync(join(dir, 'effect.json'), 'utf8')), out = join(dir, 'source'), raw = join(out, 'raw.bin'); mkdirSync(out, { recursive: true });
const N = spec.columns * spec.rows, PX = spec.framePixels, WIDE = spec.sizeMetres, TALL = spec.heightMetres ?? WIDE, GROUND = spec.groundOffset, { overlap = 0, warmup = 0, look } = spec, flame = spec.kind === 'flame', started = Date.now();
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
export const random = (seed) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

// When each frame is shown. A blast is fast at first and its smoke lingers: after fastFrames the rate eases from fps down to fpsEnd.
const frames = warmup + N + overlap, starts = [0];
for (let i = 0; i < frames; i++) { const late = (i - (spec.fastFrames ?? N)) / Math.max(N - (spec.fastFrames ?? 0), 1); starts.push(starts[i] + 1 / (spec.fpsEnd && late > 0 ? spec.fps * (spec.fpsEnd / spec.fps) ** Math.min(1, late * 1.6) : spec.fps)); }

if (!REUSE) {
  const s = { ...spec.sim }; s.cell *= PREVIEW ? 1.6 : 1; s.cells = spec.simBox.map((b) => Math.ceil(b / s.cell / 8) * 8);
  const make = (await import(pathToFileURL(join(dir, 'scripts', 'sources.mjs')).href)).default(spec, random(spec.seed ?? 1));
  // a source: place (x, y, z), size, fuel, upward speed, heat and smoke it starts with, how flat it is, size of its patches, how much of it is bare, how hard it swells, speed sideways
  const list = (t) => make(t).flatMap((o) => [o.x, o.y, o.z, o.r, o.fuel ?? 0, o.up ?? 1, o.heat ?? 0, o.smoke ?? 0, o.flat ?? 1, o.patch ?? .1, o.bare ?? .2, o.swell ?? 0, o.vx ?? 0, o.vy ?? 0, 0, o.vx === undefined ? 0 : 1]);
  const steps = Array.from({ length: frames }, (_, f) => { const d = starts[f + 1] - starts[f], n = Math.max(s.steps, Math.ceil(d * s.steps * spec.fps - 1e-6)); return Array.from({ length: n }, (_, k) => ({ dt: d / n, sources: list(starts[f] + d * k / n) })); });
  const job = { sim: s, look, steps, frames, warmup, size: [WIDE, TALL], ground: GROUND, picture: [PX, PX] };
  console.log(`${s.cells.join(' x ')} cells of ${(s.cell * 100).toFixed(1)} cm, ${frames} frames and ${steps.flat().length} steps`);
  const fd = openSync(raw, 'w'); let end; const done = new Promise((r) => (end = r));
  const server = createServer((q, r) => {
    const parts = []; q.on('data', (d) => parts.push(d)); q.on('end', () => {
      const b = Buffer.concat(parts); let body = '', type = 'text/plain';
      if (q.url === '/') { body = '<script type="module" src="/gas.js"></script>'; type = 'text/html'; } else if (q.url === '/gas.js') { body = readFileSync(join(here, 'gas.js')); type = 'text/javascript'; } else if (q.url === '/job.json') body = JSON.stringify(job);
      else if (q.url === '/frame') writeSync(fd, b); else if (q.url === '/log') { console.log(' ', b.toString()); if (/^(GPU|LOST|\w+:\d+ )/.test(b.toString())) end(false); } else if (q.url === '/done') end(true);
      r.writeHead(200, { 'content-type': type }); r.end(body);
    });
  }).listen(0, '127.0.0.1');
  await new Promise((r) => server.once('listening', r));
  const profile = mkdtempSync(join(tmpdir(), 'gas-')), chrome = spawn(process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', `--user-data-dir=${profile}`, '--no-first-run', '--enable-unsafe-webgpu', '--force_high_performance_gpu', `http://127.0.0.1:${server.address().port}/`], { stdio: 'ignore' });
  let alive = 0; server.on('request', () => (alive = Date.now())); alive = Date.now(); const watch = setInterval(() => Date.now() - alive > 60000 && end(false), 1000);
  const ok = await done; clearInterval(watch); chrome.kill(); server.close(); server.closeAllConnections(); closeSync(fd); await new Promise((r) => setTimeout(r, 400)); try { rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); } catch {}
  if (!ok) { console.error('The simulation stopped.'); process.exit(1); }
  console.log(`simulated ${((Date.now() - started) / 1000).toFixed(0)} s`);
}

const all = new Float32Array(readFileSync(raw).buffer.slice(0)), A = PX * PX, get = (f, k) => { const o = new Float32Array(A); for (let i = 0; i < A; i++) o[i] = all[(f * A + i) * 5 + k]; return o; };
if (all.length !== (N + overlap) * A * 5) throw new Error('raw.bin does not hold the expected frames');
// The first frames continue where the last ones stop. Flames are mixed by strength squared, so the join is as bright as the rest.
const channel = (k) => Array.from({ length: N }, (_, f) => { const a = get(f, k); if (f < overlap) { const b = get(N + f, k), w = ease(0, 1, (f + .5) / overlap); for (let i = 0; i < A; i++) a[i] = flame ? Math.sqrt(a[i] ** 2 * w + b[i] ** 2 * (1 - w)) : a[i] * w + b[i] * (1 - w); } return a; });
const high = (F, q) => { const v = []; for (const f of F) for (let i = 0; i < A; i += 7) if (f[i] > 1e-4) v.push(f[i]); v.sort((a, b) => a - b); return v[Math.floor(v.length * q)] || 1; };
const metres = (i) => [((i % PX) + .5) / PX * WIDE - WIDE / 2, TALL - GROUND - (Math.floor(i / PX) + .5) / PX * TALL];
const frame = Float32Array.from({ length: A }, (_, i) => { const r = (c) => ease(.008, .05, Math.min(c + .5, PX - c - .5) / PX); return r(i % PX) * r(Math.floor(i / PX)); });
/**
 * Drops, clods and spray on their way through the air, over the gas. Each has a place, speed (m/s), size (m), start and life (s), drag, grow (m/s),
 * light (0 to 1) and thick (how much one of them covers). They shade one another from the right, the left and above.
 */
function drawParticles(f, P, now, span) {
  const tau = new Float32Array(A), bright = new Float32Array(A), px = WIDE / PX, pz = TALL / PX;
  for (const p of P) for (let s = 0; s < 4; s++) {
    const t = now - p.start - s * Math.min(span * .6, .03) / 4; if (t <= 0 || t > p.life) continue;
    const k = (1 - Math.exp(-p.drag * t)) / p.drag, g = (spec.look.gravity ?? 9.81) / p.drag, z = p.z + (p.vz + g) * k - g * t; if (z < 0) continue;
    const x = p.x + p.vx * k, size = p.size + (p.grow ?? 0) * t, rx = Math.max(size / px, .55), rz = Math.max(size / pz, .55), cx = (x / WIDE + .5) * PX - .5, cy = (TALL - GROUND - z) / TALL * PX - .5;
    const o = p.thick * .25 * (size * size / (px * pz)) / (rx * rz) * (p.size / size) ** 1.5 * Math.min(1, (p.life - t) / (.35 * p.life)) * Math.min(1, t * 40);
    for (let y = Math.max(0, Math.ceil(cy - 2 * rz)); y <= Math.min(PX - 1, cy + 2 * rz); y++) for (let a = Math.max(0, Math.ceil(cx - 2 * rx)); a <= Math.min(PX - 1, cx + 2 * rx); a++) { const w = o * Math.exp(-1.4 * (((a - cx) / rx) ** 2 + ((y - cy) / rz) ** 2)); tau[y * PX + a] += w; bright[y * PX + a] += w * p.light; }
  }
  const L = [0, 1, 2].map(() => new Float32Array(A)), k = spec.look.shade ?? .09;      // what stands between a place and the light on each side
  for (let y = 0; y < PX; y++) { let r = 0, l = 0; for (let x = 0; x < PX; x++) { const i = y * PX + x, j = y * PX + PX - 1 - x; L[1][i] = l; l += tau[i]; L[0][j] = r; r += tau[j]; } }
  for (let x = 0; x < PX; x++) { let u = 0; for (let y = 0; y < PX; y++) { const i = y * PX + x; L[2][i] = u; u += tau[i]; } }
  for (let i = 0; i < A; i++) { const t = tau[i]; if (t < 1e-4) continue; const a = (1 - Math.exp(-t)) * frame[i], b = bright[i] / t; for (let m = 0; m < 3; m++) f[i * 4 + m] = f[i * 4 + m] * (1 - a) + a * b * (.3 + .7 * Math.exp(-k * L[m][i])); f[i * 4 + 3] = f[i * 4 + 3] * (1 - a) + a; }
}
const sources = await import(pathToFileURL(join(dir, 'scripts', 'sources.mjs')).href); let lost = 0;
const sheetOf = (F, C) => { const W = PX * spec.columns, b = Buffer.alloc(W * PX * spec.rows * C); F.forEach((f, n) => { const ox = (n % spec.columns) * PX, oy = Math.floor(n / spec.columns) * PX; for (let i = 0; i < A; i++) for (let c = 0; c < C; c++) b[((oy + Math.floor(i / PX)) * W + ox + (i % PX)) * C + c] = Math.round(255 * Math.min(1, Math.max(0, f[i * (f.length / A) + (f.length > A ? c : 0)]))); }); return sharp(b, { raw: { width: W, height: PX * spec.rows, channels: C } }).png(); };
let F, seen, heat = null;
if (flame || spec.kind === 'both') {
  F = channel(0); const top = high(F, look.white);
  F = F.map((f, n) => f.map((v, i) => { let h = (1 - Math.exp(-1.6 * v / top)) / (1 - Math.exp(-1.6)); h = Math.max(0, (Math.min(1, h) ** look.gamma - look.cut) / (1 - look.cut)); const [x, z] = metres(i); if (sources.shape) h = sources.shape(h, x, z, n / N, true); lost = Math.max(lost, h * (1 - frame[i])); return h * frame[i]; }));
  if (look.bleed) F = F.map((f) => {      // light spreads a little inside a fireball, so the seams between its lumps glow too
    const R = look.bleed, r = Math.ceil(R * 2), w = Array.from({ length: 2 * r + 1 }, (_, i) => Math.exp(-(((i - r) / R) ** 2))), sum = w.reduce((a, b) => a + b); let g = f;
    for (const d of [1, PX]) { const o = new Float32Array(A); for (let i = 0; i < A; i++) { const p = d === 1 ? i % PX : Math.floor(i / PX); let t = 0; for (let k = -r; k <= r; k++) if (p + k >= 0 && p + k < PX) t += g[i + k * d] * w[k + r]; o[i] = t / sum; } g = o; }
    return f.map((v, i) => Math.max(v, .15 * v + .85 * g[i])); });
  await sheetOf(F, 3).toFile(join(out, 'heat.png')); seen = heat = F;
}
if (!flame) {
  const c = [1, 2, 3, 4].map(channel);
  F = c[0].map((_, n) => { const f = new Float32Array(A * 4); for (let i = 0; i < A; i++) { const [x, z] = metres(i); let k = sources.shape ? sources.shape(1, x, z, n / N) : 1; lost = Math.max(lost, c[3][n][i] * k * (1 - frame[i])); k *= frame[i] * ease(look.haze ?? .01, (look.haze ?? .01) * 3, c[3][n][i]); const a = c[3][n][i]; for (let m = 0; m < 3; m++) f[i * 4 + m] = a > 1e-4 ? a * Math.min(1, c[m][n][i] / a) ** (look.contrast ?? 1) * k : 0; f[i * 4 + 3] = a * k; } return f; });
  if (sources.particles) { const P = sources.particles(spec, random((spec.seed ?? 1) + 5)); F.forEach((f, n) => drawParticles(f, P, starts[n + 1], starts[n + 1] - starts[n])); }
  await sheetOf(F, 4).toFile(join(out, 'light.png')); seen = F.map((f) => { const o = new Float32Array(A); for (let i = 0; i < A; i++) o[i] = f[i * 4 + 3]; return o; });
  if (heat) seen = seen.map((a, n) => a.map((v, i) => Math.max(v, heat[n][i])));
}
if (heat && !flame) writeFileSync(join(out, 'heat.bin'), Buffer.concat(heat.map((f) => Buffer.from(f.buffer))));
writeFileSync(join(out, 'film.bin'), Buffer.concat(F.map((f) => Buffer.from(f.buffer))));
const bounds = seen.map((f) => { let b = [PX, PX, 0, 0]; for (let i = 0; i < A; i++) if (f[i] > .02) { const x = i % PX, y = Math.floor(i / PX); b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)]; } if (b[2] < b[0]) return [0, 0, 0, 0]; return [b[0] - 1, b[1] - 1, b[2] + 2, b[3] + 2].map((v) => +(Math.min(PX, Math.max(0, v)) / PX).toFixed(3)); });
const step = seen.map((f, n) => { const g = seen[(n + 1) % N]; let s = 0; for (let i = 0; i < A; i++) s += Math.abs(f[i] - g[i]); return s; }), mean = step.reduce((a, b) => a + b) / N, share = (q) => { let s = 0; for (const f of seen) for (const v of f) if (v > q) s++; return +(s / N / A).toFixed(3); };
const report = { bounds, duration: +starts[N].toFixed(4), ...(spec.fpsEnd ? { frameStarts: starts.slice(0, N).map((v) => +v.toFixed(4)) } : {}), frames: N, framePixels: PX, heatEndFrame: heat ? heat.reduce((l, f, n) => (f.some((v) => v > .06) ? n + 1 : l), 0) : 0, usedArea: +(bounds.reduce((s, b) => s + (b[2] - b[0]) * (b[3] - b[1]), 0) / N).toFixed(3), litArea: share(.08), cutAtEdge: +lost.toFixed(3), loopStep: +(step[N - 1] / mean).toFixed(2), biggestStep: +(Math.max(...step) / mean).toFixed(2), brightness: seen.filter((_, n) => n % 8 === 0).map((f) => +(f.reduce((a, b) => a + b) / A).toFixed(3)), preview: PREVIEW, seconds: Math.round((Date.now() - started) / 1000) };
writeFileSync(join(out, 'report.json'), JSON.stringify(report, null, 1)); console.log('REPORT', JSON.stringify({ ...report, bounds: undefined, frameStarts: undefined }));
