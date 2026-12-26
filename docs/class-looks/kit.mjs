// Drawing kit for the class sheets: shaded vector shapes on top of a plain render of our own soldier. 1 px = 1 mm.
// x = 950 is the middle of the body, y = 1900 the ground; the drawing area starts 220 mm above the head.
export const W = 1900, TOP = -220, H = 1900 - TOP;
const f = (n) => n.toFixed(1);
/** Polygon with rounded corners. */
export const rp = (pts, r = 14) => {
  const n = pts.length; let d = '';
  for (let i = 0; i < n; i++) {
    const [px, py] = pts[(i + n - 1) % n], [x, y] = pts[i], [qx, qy] = pts[(i + 1) % n];
    const a = Math.hypot(px - x, py - y) || 1, b = Math.hypot(qx - x, qy - y) || 1, k = Math.min(r, a / 2, b / 2);
    d += `${i ? 'L' : 'M'}${f(x + ((px - x) * k) / a)} ${f(y + ((py - y) * k) / a)}Q${f(x)} ${f(y)} ${f(x + ((qx - x) * k) / b)} ${f(y + ((qy - y) * k) / b)}`;
  }
  return d + 'Z';
};
export const flip = ([x, y]) => [W - x, y];
/** Smooth open or closed curve through points. */
export const curve = (p, closed = false) => {
  const n = p.length, at = (i) => (closed ? p[(i + n) % n] : p[Math.max(0, Math.min(n - 1, i))]); let d = `M${f(p[0][0])} ${f(p[0][1])}`;
  for (let i = 0; i < (closed ? n : n - 1); i++) { const a = at(i - 1), b = at(i), c = at(i + 1), e = at(i + 2); d += `C${f(b[0] + (c[0] - a[0]) / 6)} ${f(b[1] + (c[1] - a[1]) / 6)} ${f(c[0] - (e[0] - b[0]) / 6)} ${f(c[1] - (e[1] - b[1]) / 6)} ${f(c[0])} ${f(c[1])}`; }
  return d + (closed ? 'Z' : '');
};
export const path = (d, fill, k = 'mid', extra = '') => `<path d="${d}" fill="${fill}" filter="url(#${k})" ${extra}/>`;
export const flat = (d, fill, extra = '') => `<path d="${d}" fill="${fill}" ${extra}/>`;
export const poly = (pts, fill, r = 14, k = 'mid') => path(rp(pts, r), fill, k);
export const blob = (pts, fill, k = 'soft') => path(curve(pts, true), fill, k);
export const turn = (x, y, cx, cy, a) => { const c = Math.cos((a * Math.PI) / 180), s = Math.sin((a * Math.PI) / 180); return [cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c]; };
export const quad = (cx, cy, w, h, a = 0) => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => turn(cx + (i * w) / 2, cy + (j * h) / 2, cx, cy, a));
export const box = (cx, cy, w, h, fill, { r = 12, a = 0, k = 'mid' } = {}) => poly(quad(cx, cy, w, h, a), fill, r, k);
export const oval = (cx, cy, rx, ry, fill, { a = 0, k = 'mid', extra = '' } = {}) => `<g filter="url(#${k})"><ellipse cx="${f(cx)}" cy="${f(cy)}" rx="${rx}" ry="${ry}" fill="${fill}" transform="rotate(${a} ${f(cx)} ${f(cy)})" ${extra}/></g>`;
export const band = (pts, w, col, k = 'thin', cap = 'butt') => `<path d="${curve(pts)}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="${cap}" stroke-linejoin="round" filter="url(#${k})"/>`;
export const line = (pts, w, col, o = 1, dash = '') => `<path d="${curve(pts)}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" opacity="${o}" ${dash ? `stroke-dasharray="${dash}"` : ''}/>`;
export const both = (fn) => fn((p) => p, 1) + fn(flip, -1);

export const pouch = (cx, cy, w, h, col, a = 0, clip = '#2c2a27') => {
  const t = (x, y) => turn(cx + x, cy + y, cx, cy, a);
  return box(cx, cy, w, h, col, { r: 13, a }) + poly([t(-w / 2 - 3, -h / 2 - 5), t(w / 2 + 3, -h / 2 - 5), t(w / 2 + 3, -h * 0.08), t(0, h * 0.02), t(-w / 2 - 3, -h * 0.08)], col, 9, 'thin') + box(...t(0, -h * 0.03), w * 0.2, h * 0.2, clip, { r: 4, a, k: 'thin' });
};
export const molle = (x0, x1, ys, col = '#00000055') => ys.map((y) => { let s = line([[x0, y], [x1, y]], 9, col, 0.5); for (let x = x0 + 18; x < x1; x += 38) s += line([[x, y - 5], [x, y + 5]], 3, '#000', 0.45); return s; }).join('');
export const cross = (cx, cy, s, bg = '#2f6b46') => box(cx, cy, s, s, bg, { r: s * 0.1, k: 'thin' }) + flat(rp(quad(cx, cy, s * 0.66, s * 0.22), 2), '#eeeae0') + flat(rp(quad(cx, cy, s * 0.22, s * 0.66), 2), '#eeeae0');
export const bolt = (x, y, r = 6, c = '#8b8780') => oval(x, y, r, r, c, { k: 'thin' });
export const wear = (seed, col, clipId, o = 0.5) => `<rect x="0" y="${TOP}" width="${W}" height="${H}" fill="${col}" filter="url(#rust${seed})" clip-path="url(#${clipId})" opacity="${o}"/>`;

const vol = (id, blur, depth, amb, dy, sh, edge, rough = 0.55) => `<filter id="${id}" x="-40%" y="-40%" width="180%" height="180%" color-interpolation-filters="sRGB">
 <feGaussianBlur in="SourceAlpha" stdDeviation="${blur}" result="b"/><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="4" seed="4" result="n"/>
 <feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0.10 0.10 0 0 0" result="na"/><feComposite in="b" in2="na" operator="arithmetic" k2="1" k3="${rough}" result="bump"/>
 <feDiffuseLighting in="bump" surfaceScale="${depth}" diffuseConstant="1.25" lighting-color="#fff4e6" result="l"><feDistantLight azimuth="-62" elevation="52"/></feDiffuseLighting>
 <feComposite in="SourceGraphic" in2="l" operator="arithmetic" k1="0.95" k2="${amb}" result="c"/><feComposite in="c" in2="SourceAlpha" operator="in" result="lit"/>
 <feMorphology in="SourceAlpha" operator="erode" radius="${edge}" result="er"/><feGaussianBlur in="er" stdDeviation="${edge * 0.8}" result="erb"/><feComposite in="SourceAlpha" in2="erb" operator="out" result="rim"/><feFlood flood-color="#120e0a" flood-opacity="0.55"/><feComposite in2="rim" operator="in" result="rimc"/>
 <feGaussianBlur in="SourceAlpha" stdDeviation="${sh}"/><feOffset dx="${-dy * 0.4}" dy="${dy}"/><feComponentTransfer result="s"><feFuncA type="linear" slope="0.55"/></feComponentTransfer><feColorMatrix in="s" type="matrix" values="0 0 0 0 0.03  0 0 0 0 0.025  0 0 0 0 0.02  0 0 0 1 0" result="sc"/>
 <feMerge><feMergeNode in="sc"/><feMergeNode in="lit"/><feMergeNode in="rimc"/></feMerge></filter>`;
export const defs = (camo) => `<defs>${vol('thin', 3, 4, 0.12, 4, 5, 2)}${vol('mid', 9, 11, 0.10, 8, 9, 3)}${vol('hard', 5, 9, 0.12, 9, 10, 3)}${vol('soft', 18, 20, 0.12, 9, 10, 3)}${vol('dome', 34, 34, 0.14, 12, 12, 4, 0.12)}
 <filter id="dirt" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.016 0.022" numOctaves="5" seed="9" result="n"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.7 1.3 0 0 -1.12" result="m"/><feGaussianBlur in="SourceGraphic" stdDeviation="14" result="g"/><feComposite in="g" in2="SourceAlpha" operator="in" result="g"/><feComposite in="g" in2="m" operator="in"/></filter>
 <filter id="smear" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.016 0.022" numOctaves="5" seed="9" result="n"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.7 1.3 0 0 -1.12" result="m"/><feGaussianBlur in="SourceGraphic" stdDeviation="26" result="g"/><feComposite in="g" in2="m" operator="in"/></filter>
 <filter id="glass" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur in="SourceAlpha" stdDeviation="6" result="b"/><feSpecularLighting in="b" surfaceScale="8" specularConstant="1.1" specularExponent="28" lighting-color="#ffffff" result="s"><feDistantLight azimuth="-62" elevation="50"/></feSpecularLighting><feComposite in="s" in2="SourceAlpha" operator="in" result="ss"/><feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="ss"/></feMerge></filter>
 <pattern id="camo" width="512" height="512" patternUnits="userSpaceOnUse"><image href="${camo}" width="512" height="512"/></pattern>
 <pattern id="net" width="26" height="26" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0H26M0 0V26" stroke="#2f2a1e" stroke-width="5" fill="none"/></pattern></defs>`;
