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
const N = spec.columns * spec.rows, PX = spec.framePixels, WIDE = spec.sizeMetres, TALL = spec.heightMetres ?? WIDE, GROUND = spec.groundOffset, { overlap, warmup, look } = spec, flame = spec.kind === 'flame', started = Date.now();
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
export const random = (seed) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

if (!REUSE) {
  const s = { ...spec.sim }; s.cell *= PREVIEW ? 1.6 : 1; s.cells = spec.simBox.map((b) => Math.ceil(b / s.cell / 8) * 8); s.dt = (spec.simSpeed ?? 1) / spec.fps / s.steps;
  const make = (await import(pathToFileURL(join(dir, 'scripts', 'sources.mjs')).href)).default(spec, random(spec.seed ?? 1)), frames = warmup + N + overlap;
  // a source: place (x, y, z), size, fuel, upward speed, heat and smoke it starts with, how flat it is, size of its patches and how much of it is bare
  const sources = Array.from({ length: frames }, (_, f) => make((f / spec.fps) * (spec.simSpeed ?? 1)).flatMap((o) => [o.x, o.y, o.z, o.r, o.fuel ?? 0, o.up ?? 1, o.heat ?? 0, o.smoke ?? 0, o.flat ?? 1, o.patch ?? .1, o.bare ?? .2, 0]));
  const job = { sim: s, look, sources, frames, warmup, size: [WIDE, TALL], ground: GROUND, picture: [PX, PX] };
  console.log(`${s.cells.join(' x ')} cells of ${(s.cell * 100).toFixed(1)} cm, ${frames} frames of ${s.steps} steps`);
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
const sources = await import(pathToFileURL(join(dir, 'scripts', 'sources.mjs')).href); let lost = 0;
const sheetOf = (F, C) => { const W = PX * spec.columns, b = Buffer.alloc(W * PX * spec.rows * C); F.forEach((f, n) => { const ox = (n % spec.columns) * PX, oy = Math.floor(n / spec.columns) * PX; for (let i = 0; i < A; i++) for (let c = 0; c < C; c++) b[((oy + Math.floor(i / PX)) * W + ox + (i % PX)) * C + c] = Math.round(255 * Math.min(1, Math.max(0, f[i * (f.length / A) + (f.length > A ? c : 0)]))); }); return sharp(b, { raw: { width: W, height: PX * spec.rows, channels: C } }).png(); };
let F, seen;
if (flame) {
  F = channel(0); const top = high(F, look.white);
  F = F.map((f, n) => f.map((v, i) => { let h = (1 - Math.exp(-1.6 * v / top)) / (1 - Math.exp(-1.6)); h = Math.max(0, (Math.min(1, h) ** look.gamma - look.cut) / (1 - look.cut)); const [x, z] = metres(i); if (sources.shape) h = sources.shape(h, x, z, n / N); lost = Math.max(lost, h * (1 - frame[i])); return h * frame[i]; }));
  await sheetOf(F, 3).toFile(join(out, 'heat.png')); seen = F;
} else {
  const c = [1, 2, 3, 4].map(channel);
  F = c[0].map((_, n) => { const f = new Float32Array(A * 4); for (let i = 0; i < A; i++) { const [x, z] = metres(i); let k = sources.shape ? sources.shape(1, x, z, n / N) : 1; lost = Math.max(lost, c[3][n][i] * k * (1 - frame[i])); k *= frame[i] * ease(look.haze ?? .01, (look.haze ?? .01) * 3, c[3][n][i]); for (let m = 0; m < 4; m++) f[i * 4 + m] = c[m][n][i] * k; } return f; });
  await sheetOf(F, 4).toFile(join(out, 'light.png')); seen = F.map((f) => { const o = new Float32Array(A); for (let i = 0; i < A; i++) o[i] = f[i * 4 + 3]; return o; });
}
writeFileSync(join(out, 'film.bin'), Buffer.concat(F.map((f) => Buffer.from(f.buffer))));
const bounds = seen.map((f) => { let b = [PX, PX, 0, 0]; for (let i = 0; i < A; i++) if (f[i] > .02) { const x = i % PX, y = Math.floor(i / PX); b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)]; } return [b[0] - 1, b[1] - 1, b[2] + 2, b[3] + 2].map((v) => +(Math.min(PX, Math.max(0, v)) / PX).toFixed(3)); });
const step = seen.map((f, n) => { const g = seen[(n + 1) % N]; let s = 0; for (let i = 0; i < A; i++) s += Math.abs(f[i] - g[i]); return s; }), mean = step.reduce((a, b) => a + b) / N, share = (q) => { let s = 0; for (const f of seen) for (const v of f) if (v > q) s++; return +(s / N / A).toFixed(3); };
const report = { bounds, duration: +(N / spec.fps).toFixed(4), frames: N, framePixels: PX, heatEndFrame: flame ? N : 0, usedArea: +(bounds.reduce((s, b) => s + (b[2] - b[0]) * (b[3] - b[1]), 0) / N).toFixed(3), litArea: share(.08), cutAtEdge: +lost.toFixed(3), loopStep: +(step[N - 1] / mean).toFixed(2), biggestStep: +(Math.max(...step) / mean).toFixed(2), brightness: seen.filter((_, n) => n % 8 === 0).map((f) => +(f.reduce((a, b) => a + b) / A).toFixed(3)), preview: PREVIEW, seconds: Math.round((Date.now() - started) / 1000) };
writeFileSync(join(out, 'report.json'), JSON.stringify(report, null, 1)); console.log('REPORT', JSON.stringify({ ...report, bounds: undefined }));
