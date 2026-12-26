// Draws the class sheets. node docs/class-looks/draw.mjs <folder with the plain body renders> <folder with sharp's package.json> iron|rebels|outlines
// The two sides can run side by side; `outlines` afterwards uses the figures they left in the first folder.
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { W, H, TOP, defs } from './kit.mjs';
import camoTile from './camo.mjs';
import { CLASSES } from './classes.mjs';

const [bases, modules, only] = process.argv.slice(2), out = dirname(fileURLToPath(import.meta.url));
const sharp = createRequire(join(modules, 'package.json'))('sharp');
const D = defs(await camoTile(sharp)), img = {};
const base = (n) => (img[n] ??= `data:image/png;base64,${readFileSync(join(bases, `${n}.png`)).toString('base64')}`);
const figure = async (c, v) => sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 ${TOP} ${W} ${H}">${D}${c[v].behind ?? ''}<image href="${base(`${c.base}_${v}`)}" x="0" y="0" width="1900" height="1900"/>${c[v].over ?? ''}${c.head[v]}</svg>`), { unlimited: true }).png().toBuffer();
const text = (x, y, s, size, o = '') => `<text x="${x}" y="${y}" font-family="Segoe UI, Arial, sans-serif" font-size="${size}" fill="#23211e" ${o}>${s.replace(/&/g, '&amp;')}</text>`;
const wrap = (s, n) => s.split(' ').reduce((a, w) => ((a.at(-1) + w).length > n ? a.push(w + ' ') : (a[a.length - 1] += w + ' '), a), ['']);
const figs = {};
for (const [side, S] of Object.entries(CLASSES)) {
  if (only === 'outlines') { for (const c of S.list) figs[`${side}/${c.name}`] = Object.fromEntries(['front', 'back'].map((v) => [v, readFileSync(join(bases, `fig_${side}_${c.name}_${v}.png`))])); continue; }
  if (only !== side) continue;
  const r = await Promise.all(S.list.flatMap((c) => ['front', 'back'].map((v) => figure(c, v))));
  S.list.forEach((c, i) => { figs[`${side}/${c.name}`] = { front: r[2 * i], back: r[2 * i + 1] }; for (const [j, v] of ['front', 'back'].entries()) writeFileSync(join(bases, `fig_${side}_${c.name}_${v}.png`), r[2 * i + j]); });
  // sheet: five columns; heads close up on top, whole figures below
  const cw = 1000, k = 0.62, fw = Math.round(1360 * k), top = 190, headY = top + 70, headH = 420, figY = headY + headH + 30, figH = Math.round(H * k), noteY = figY + figH + 60, SH = noteY + 290, layers = [], step = Math.round(720 * k);
  let svg = text(40, 88, S.title, 72, 'font-weight="700"') + text(40, 142, S.sub, 36);
  for (let i = 0; i < 5; i++) {
    const c = S.list[i], x = i * cw, f = figs[`${side}/${c.name}`];
    svg += `<rect x="${x + 14}" y="${top}" width="${cw - 28}" height="${SH - top - 14}" rx="16" fill="${i % 2 ? '#d9d6cd' : '#d2cfc5'}"/>`;
    for (const [j, v] of ['front', 'back'].entries()) {
      layers.push({ input: await sharp(f[v]).extract({ left: 650, top: 70, width: 600, height: 560 }).resize({ height: headH }).png().toBuffer(), left: x + 28 + j * 488, top: headY });
      layers.push({ input: await sharp(f[v]).extract({ left: 270, top: 0, width: 1360, height: H }).resize(Math.round(fw * 0.565), Math.round(figH * 0.565)).png().toBuffer(), left: x + 16 + j * 486, top: figY });
    }
    const y = figY + figH * 0.565;
    svg += text(x + cw / 2, y + 66, c.name.toUpperCase(), 60, 'font-weight="700" text-anchor="middle"') + text(x + 264, y + 8, 'front', 26, 'text-anchor="middle"') + text(x + 750, y + 8, 'back', 26, 'text-anchor="middle"');
    let q = y + 118; for (const l of wrap(c.sign, 52)) { svg += text(x + 40, q, l, 34, 'font-weight="600"'); q += 42; } q += 8; for (const l of wrap('Hard or dear: ' + c.hard, 60)) { svg += text(x + 40, q, l, 30); q += 37; }
  }
  const height = Math.round(figY + figH * 0.565 + 420);
  await sharp({ create: { width: 5 * cw, height, channels: 3, background: '#e4e1d8' } }).composite([{ input: Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${5 * cw}" height="${height}">${svg.replaceAll(`height="${SH - top - 14}"`, `height="${height - top - 14}"`)}</svg>`), left: 0, top: 0 }, ...layers]).jpeg({ quality: 88 }).toFile(join(out, `${side}.jpg`));
}
if (only === 'outlines') {
  // outlines: all ten in black, large, then at the size they have at 50 m on a 1080 screen with a 60 degree view, and that enlarged
  const px = 1080 / (2 * 50 * Math.tan(Math.PI / 6)) / 1000, small = Math.round(H * px), layers = [], cw = 480, w = 10 * cw, names = Object.keys(figs); let svg = text(40, 80, 'ALL TEN AS OUTLINES', 64, 'font-weight="700"') + text(40, 130, 'Front above, back below. Bottom rows: the size they have at 50 m on a 1920 x 1080 screen, and the same picture enlarged 5 times, in black and in colour.', 32);
  const black = async (b, W2, H2) => { const a = await sharp(b).extract({ left: 270, top: 0, width: 1360, height: H }).resize(W2, H2).extractChannel(3).raw().toBuffer(); const o = Buffer.alloc(W2 * H2 * 4); for (let i = 0; i < a.length; i++) { o[4 * i] = o[4 * i + 1] = o[4 * i + 2] = 18; o[4 * i + 3] = a[i]; } return sharp(o, { raw: { width: W2, height: H2, channels: 4 } }).png().toBuffer(); };
  const sw = Math.round(1360 * px);
  for (const [i, n] of names.entries()) {
    const x = i * cw, [s, c] = n.split('/'), f = figs[n], fh = 700, fw = Math.round((1360 / H) * fh);
    svg += text(x + cw / 2, 190, c, 38, 'font-weight="700" text-anchor="middle"') + text(x + cw / 2, 226, s === 'iron' ? 'Iron Division' : 'Rebels', 28, 'text-anchor="middle"');
    for (const [j, v] of ['front', 'back'].entries()) layers.push({ input: await black(f[v], fw, fh), left: x + Math.round((cw - fw) / 2), top: 240 + j * (fh + 10) });
    const tiny = await black(f.front, sw, small), col = await sharp(f.front).extract({ left: 270, top: 0, width: 1360, height: H }).resize(sw, small).png().toBuffer();
    layers.push({ input: tiny, left: x + Math.round(cw / 2) - sw, top: 1690 }, { input: col, left: x + Math.round(cw / 2) + 8, top: 1690 });
    for (const [j, t] of [tiny, col].entries()) layers.push({ input: await sharp(t).resize(sw * 5, small * 5, { kernel: 'nearest' }).png().toBuffer(), left: x + 80 + j * 180, top: 1770 });
  }
  await sharp({ create: { width: w, height: 1770 + small * 5 + 40, channels: 3, background: '#d9d6cd' } }).composite([{ input: Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${1770 + small * 5 + 40}">${svg}</svg>`), left: 0, top: 0 }, ...layers]).jpeg({ quality: 90 }).toFile(join(out, 'outlines.jpg'));
  console.log('size at 50 m:', small, 'px for', H, 'mm');
}
