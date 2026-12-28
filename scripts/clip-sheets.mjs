/**
 * Contact sheets of shipped clips as the workbench draws them (textures, lighting, weapons from the
 * pairings), for animation reviews. Headless Chrome over the DevTools Protocol, like shot.mjs.
 *
 *   node --experimental-websocket scripts/clip-sheets.mjs <workbench-url> <out-dir> <spec.json>
 *
 * spec.json: [{ "clip": "reload_medium", "views": ["right", "front34"], "frames": 6,
 *               "hit": "hit_head" (optional: fire this additive on top), "wide": false,
 *               "scenario": "stairs_drops" (instead of clip: run it and capture every "every" s, "views": ["left"]) }]
 *
 * The workbench must be built with the ?debug hook (window.wb). Writes <out-dir>/<name>_<view>.png,
 * one row of frames per view with the time under each frame.
 */
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';

const [url, outDir, specPath] = process.argv.slice(2);
if (!url || !outDir || !specPath) { console.error('usage: clip-sheets.mjs <url> <out-dir> <spec.json>'); process.exit(2); }
const spec = JSON.parse(readFileSync(specPath, 'utf8'));
mkdirSync(outDir, { recursive: true });
const W = 1600, H = 1000, VW = 1300;           // the 3D viewport is the page minus the 300 px panel
const chrome = process.env.CHROME || (process.platform === 'win32' ? 'C:/Program Files/Google/Chrome/Application/chrome.exe' : '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
const port = 9300 + Math.floor(Math.random() * 500);
const proc = spawn(chrome, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), 'sheets-'))}`,
  `--use-angle=${process.platform === 'win32' ? 'd3d11' : 'metal'}`, `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Camera offsets per view (character faces +Z; its left is +X), and the vertical framing.
const VIEWS = { left: [3.6, 0.25, 0], right: [-3.6, 0.25, 0], front34: [1.9, 0.45, 3.1], back34: [-1.9, 0.45, -3.1], front: [0, 0.3, 3.6], top34: [2.2, 2.6, 2.2] };

let ws, seq = 0;
const pending = new Map();
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  const id = ++seq;
  pending.set(id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params, sessionId }));
});

try {
  let ver;
  for (let i = 0; i < 50 && !ver; i++) { try { ver = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); } }
  if (!ver) throw new Error('Chrome did not start');
  ws = new WebSocket(ver.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r, { once: true }));
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.reject(new Error(m.error.message)) : p.resolve(m.result); }
    else if (m.method === 'Runtime.exceptionThrown') console.log('exception:', m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
  });
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const s = (m, p) => send(m, p, sessionId);
  await s('Runtime.enable');
  await s('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await s('Page.navigate', { url });
  const js = async (expr) => {
    const r = await s('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  };
  const t0 = Date.now();
  while (!(await js("!!window.wb && (document.getElementById('pkg-info')?.textContent || '').includes('LOD')"))) {
    if (Date.now() - t0 > 60_000) throw new Error('workbench did not load (is it built with the ?debug hook?)');
    await sleep(250);
  }
  await sleep(1500);
  await js(`(() => { const f = document.getElementById('follow'); if (f.checked) f.click(); const r = document.getElementById('ruler'); if (r.checked) r.click(); })()`);
  const frame = () => js('new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))');
  const shoot = async () => {
    await frame(); await sleep(120); await frame();
    const { data } = await s('Page.captureScreenshot', { format: 'png' });
    return Buffer.from(data, 'base64');
  };
  // Aim the camera at the pelvis from a view offset (scaled by dist), with the target lifted to frame the body.
  const aim = (view, dist, lowFrame) => js(`(() => {
    const V = ${JSON.stringify(VIEWS)}[${JSON.stringify(view)}];
    const root = wb.current.lods[0].root; root.updateMatrixWorld(true);
    const p = root.getObjectByName('pelvis').getWorldPosition(wb.camera.position.clone());
    const g = wb.current.group; const yaw = g.rotation.y; const c = Math.cos(yaw), sn = Math.sin(yaw);
    const ox = V[0] * c + V[2] * sn, oz = -V[0] * sn + V[2] * c;
    const ty = ${lowFrame ? 'Math.max(0.35, p.y)' : 'Math.max(0.9, p.y)'};
    wb.controls.target.set(p.x, ty, p.z);
    wb.camera.position.set(p.x + ox * ${dist}, ty + V[1] * ${dist}, p.z + oz * ${dist});
    wb.controls.update();
  })()`);
  const label = (text, w) => Buffer.from(`<svg width="${w}" height="34"><rect width="100%" height="100%" fill="#1c1d20"/><text x="${w / 2}" y="23" font-family="Menlo, monospace" font-size="18" fill="#d0a85c" text-anchor="middle">${text}</text></svg>`);
  const sheet = async (shots, labels, cw, out) => {
    const tiles = await Promise.all(shots.map(async (buf, i) => sharp({ create: { width: cw, height: H + 34, channels: 3, background: '#1c1d20' } })
      .composite([{ input: await sharp(buf).extract({ left: Math.round((VW - cw) / 2), top: 0, width: cw, height: H }).toBuffer(), left: 0, top: 0 },
        { input: label(labels[i], cw), left: 0, top: H }]).png().toBuffer()));
    const full = await sharp({ create: { width: cw * tiles.length, height: H + 34, channels: 3, background: '#000' } })
      .composite(tiles.map((t, i) => ({ input: t, left: i * cw, top: 0 }))).png().toBuffer();
    await sharp(full).resize({ height: 640 }).png().toFile(out);       // sharp resizes before compositing: two steps
    console.log('saved', out);
  };

  for (const item of spec) {
    const cw = item.wide ? 1100 : 560;
    const dist = item.dist ?? 1.0;
    if (item.scenario) {
      // Run a testbed scenario in real time and capture it every `every` seconds from a following side view.
      await js(`(() => { const sc = document.getElementById('scenario'); sc.value = ${JSON.stringify(item.scenario)}; document.getElementById('run').click(); })()`);
      for (const view of item.views) {
        const shots = [], labels = [];
        const start = Date.now();
        while (!(await js("(document.getElementById('scnreport').textContent || '').match(/Finished|Stopped/)")) && shots.length < (item.max ?? 14)) {
          await aim(view, dist, true);
          shots.push(await shoot());
          labels.push(`${((Date.now() - start) / 1000).toFixed(1)} s`);
          await sleep((item.every ?? 0.6) * 1000);
        }
        await sheet(shots, labels, cw, join(outDir, `${item.name ?? item.scenario}_${view}.png`));
      }
      await js("document.getElementById('stopscn').click()");
      continue;
    }
    // Restart the clip for every view: a one-shot action that reached its end stays paused, and
    // setTime would then hold its first frame.
    const select = () => js(`(() => {
      const c = document.getElementById('clip'); c.value = ${JSON.stringify(item.clip)}; c.dispatchEvent(new Event('change'));
      const p = document.getElementById('play'); if (p.textContent === 'Pause') p.click();
      ${item.hit ? `const h = document.getElementById('hit'); h.value = ${JSON.stringify(item.hit)}; document.getElementById('fire').click();` : ''}
      return wb.current.clips.find((k) => k.name === ${JSON.stringify(item.hit ?? item.clip)}).duration;
    })()`);
    const dur = await select();
    const n = item.frames ?? 6;
    const times = item.times ?? Array.from({ length: n }, (_, i) => +(dur * i / (n - 1)).toFixed(3));
    for (const view of item.views) {
      await select();
      const shots = [];
      for (const t of times) {
        await js(`wb.current.lods.forEach((l) => l.mixer.setTime(${t}))`);
        await aim(view, dist, item.low);
        shots.push(await shoot());
      }
      await sheet(shots, times.map((t) => `${item.hit ?? item.clip} ${t.toFixed(2)} s`), cw, join(outDir, `${item.name ?? item.hit ?? item.clip}_${view}.png`));
    }
  }
} catch (e) {
  console.error(String(e));
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch { /* closing */ }
  proc.kill();
}
