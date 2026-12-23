/**
 * Headless browser screenshots over the Chrome DevTools Protocol; no npm dependencies.
 *
 *   node --experimental-websocket scripts/shot.mjs <url> <out-prefix> [--wait "<js expr>"] [--click "#id,#id2"] [--size 1600x1000] [--print "<js expr>"]
 *
 * Opens <url> in headless Chrome, waits until the --wait expression is truthy (default: the
 * workbench package info mentions "LOD"), lets three frames settle, then saves
 * <out-prefix>.png. With --click, it clicks each selector in turn and saves
 * <out-prefix>_<n>.png after each one. --print writes the value of an expression to stdout.
 * --steps "<js>;;<js>" runs each expression in turn and saves <out-prefix>_s<n>.png after it.
 * Console errors are printed. Set CHROME to the browser
 * binary if it is not at the default macOS or Windows path.
 */
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const args = process.argv.slice(2);
const opt = (name, def) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : def; };
const [url, out] = args;
if (!url || !out) { console.error('usage: shot.mjs <url> <out-prefix> [--wait expr] [--click sel,sel] [--size WxH]'); process.exit(2); }
const waitExpr = opt('--wait', "(document.getElementById('pkg-info')?.textContent || '').includes('LOD')");
const clicks = (opt('--click', '') || '').split(',').filter(Boolean);
const printExpr = opt('--print', '');
const [w, h] = opt('--size', '1600x1000').split('x').map(Number);
const win = process.platform === 'win32';
const chrome = process.env.CHROME || (win ? 'C:/Program Files/Google/Chrome/Application/chrome.exe' : '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
const steps = (opt('--steps', '') || '').split(';;').map((x) => x.trim()).filter(Boolean);
const port = 9300 + Math.floor(Math.random() * 500);
const profile = mkdtempSync(join(tmpdir(), 'shot-'));
const proc = spawn(chrome, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
  `--use-angle=${win ? 'd3d11' : 'metal'}`, `--window-size=${w},${h}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// A crashed browser never answers: give up instead of waiting for ever.
setTimeout(() => { console.error(`no answer from Chrome for ${url}`); try { proc.kill(); } catch { /* already closing */ } process.exit(1); }, 90_000 + 3_000 * (clicks.length + steps.length)).unref();

let ws, seq = 0;
const pending = new Map();
const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  const id = ++seq;
  pending.set(id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params, sessionId }));
});

try {
  let ver;
  for (let i = 0; i < 50 && !ver; i++) {
    try { ver = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json(); } catch { await sleep(200); }
  }
  if (!ver) throw new Error('Chrome did not start');
  ws = new WebSocket(ver.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener('open', r, { once: true }));
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id); pending.delete(m.id);
      m.error ? p.reject(new Error(m.error.message)) : p.resolve(m.result);
    } else if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) {
      const text = m.params.args.map((a) => a.value ?? a.description ?? '').join(' ');
      if (!/deprecated|has been removed/.test(text)) console.log(`console.${m.params.type}:`, text);
    } else if (m.method === 'Runtime.exceptionThrown') {
      console.log('exception:', m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
    }
  });
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const s = (m, p) => send(m, p, sessionId);
  await s('Runtime.enable');
  await s('Page.enable');
  await s('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: false });
  await s('Page.navigate', { url });
  const evalJs = async (expr) => (await s('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true })).result.value;
  const t0 = Date.now();
  while (!(await evalJs(waitExpr))) {
    if (Date.now() - t0 > 60_000) throw new Error(`timed out waiting for: ${waitExpr}`);
    await sleep(250);
  }
  const settle = () => evalJs('new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => r(1)))))');
  const shoot = async (path) => {
    await settle(); await sleep(400); await settle();
    const { data } = await s('Page.captureScreenshot', { format: 'png' });
    writeFileSync(path, Buffer.from(data, 'base64'));
    console.log('saved', path);
  };
  await sleep(1500);
  await shoot(`${out}.png`);
  if (printExpr) console.log(await evalJs(printExpr));
  for (let i = 0; i < steps.length; i++) {
    await evalJs(steps[i]);
    await shoot(`${out}_s${i + 1}.png`);
  }
  for (let i = 0; i < clicks.length; i++) {
    await evalJs(`document.querySelector(${JSON.stringify(clicks[i])})?.click()`);
    await sleep(600);
    await shoot(`${out}_${i + 1}.png`);
  }
} catch (e) {
  console.error(String(e));
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch { /* closing */ }
  try { proc.kill(); } catch { /* already closing */ }
  process.exit(process.exitCode ?? 0);                         // do not wait for a slow browser shutdown
}
