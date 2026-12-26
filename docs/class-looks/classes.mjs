// The ten classes. Every class is { base, front: { behind, over }, back: { behind, over } }; `behind` is drawn before the body.
// Front view: the soldier's left is on the right of the picture. Back view: the other way round.
import { rp, flip, curve, path, flat, poly, blob, turn, quad, box, oval, band, line, both, pouch, molle, cross, bolt, W } from './kit.mjs';

const COY = '#93805d', DCOY = '#6f5e44', WEB = '#5d553f', DARK = '#3a3835', BLUE = '#3f86d6', CAMO = 'url(#camo)', TAN = '#a8966f', GLASS = '#1d2b33';
const COAT = '#8fadc6', SLATE = '#64839f', DSLATE = '#4a6178', CANVAS = '#7d7560', LEATHER = '#694c35', DLEATHER = '#4b3626', STEEL = '#85878a', RUST = '#83583c', RED = '#d24a21', GREY = '#a5a297', BRASS = '#b8904a';
const side = (m, pts) => pts.map(m);

// ------------------------------------------------------------------ shared pieces
const armPatch = (m, col, w = 62, h = 50) => { const c = m([640, 512]), a = m([1, 0])[0] > 100 ? 39 : -39; return box(...c, w, h, col, { a: -a, r: 6, k: 'thin' }); };
const armband = (m, col, at = 0.42, w = 74, l = 158) => { const p = m([733 - 238 * at, 396 + 297 * at]), s = m([1, 0])[0] > 100 ? -1 : 1; return box(...p, l, w, col, { a: -s * -38.7, r: 10 }) + line(quad(...p, l * 0.86, w * 0.1, s * 38.7).slice(0, 2), 4, '#00000088'); };
const belt = (col, buckle = DARK) => poly([[762, 838], [1138, 838], [1140, 894], [760, 894]], col, 8, 'thin') + (buckle ? box(950, 866, 70, 50, buckle, { r: 7, k: 'thin' }) : '');
const plate = (col, k = 'mid', d = 0) => poly([[830 - d, 420], [868 - d * 0.5, 372], [1032 + d * 0.5, 372], [1070 + d, 420], [1086 + d, 640], [1062 + d, 782 + d * 0.4], [838 - d, 782 + d * 0.4], [814 - d, 640]], col, 26, k);
const straps = (col, w = 62) => both((m) => band(side(m, [[862, 392], [838, 345], [826, 318]]), w, col, 'mid'));
const backStraps = (col, w = 62) => both((m) => band(side(m, [[850, 410], [842, 350], [838, 316]]), w, col, 'mid'));
const kneepad = (m, col, strap) => box(...m([775, 1262]), 168, 26, strap, { k: 'thin' }) + box(...m([780, 1385]), 160, 26, strap, { k: 'thin' }) + poly(side(m, [[715, 1255], [835, 1255], [846, 1330], [822, 1405], [728, 1405], [704, 1330]]), col, 34, 'mid') + poly(side(m, [[738, 1290], [812, 1290], [818, 1335], [800, 1372], [750, 1372], [732, 1335]]), col, 22, 'thin');
const kneeback = (m, strap) => box(...m([775, 1262]), 160, 26, strap, { k: 'thin' }) + box(...m([780, 1385]), 152, 26, strap, { k: 'thin' });
const cable = (pts, col, w = 11) => band(pts, w, col, 'thin', 'round');
const roll = (x, y, rx, ry, col) => oval(x, y, rx, ry, col, { k: 'mid' }) + oval(x, y, rx * 0.62, ry * 0.62, col, { k: 'thin' }) + oval(x, y, rx * 0.24, ry * 0.24, '#2b2722', { k: 'thin' });
const rounds = (pts, col = BRASS, n = 16, len = 62) => { // ammunition belt along a curve
  let s = ''; const seg = pts.length - 1;
  const at = (t) => { const i = Math.min(seg - 1, Math.floor(t * seg)), u = t * seg - i, a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], e = pts[Math.min(seg, i + 2)]; const q = (k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - e[k]) * u * u + (3 * b[k] - a[k] - 3 * c[k] + e[k]) * u * u * u); return [q(0), q(1)]; };
  for (let i = 0; i < n; i++) { const p = at((i + 0.5) / n), q = at(Math.min(1, (i + 0.9) / n)), a = (Math.atan2(q[1] - p[1], q[0] - p[0]) * 180) / Math.PI; s += flat(rp(quad(...p, 15, len, a), 6), col) + flat(rp(quad(...turn(p[0], p[1] - len * 0.38, ...p, a), 11, len * 0.26, a), 5), '#8a5a35') + flat(rp(quad(...p, 21, len * 0.24, a), 2), '#2e2c29'); }
  return `<g filter="url(#thin)">${s}</g>`;
};
const charge = (x, y, w, h, col, tape, a = 0) => box(x, y, w, h, col, { a, r: 8 }) + box(...turn(x, y - h * 0.2, x, y, a), w + 4, h * 0.16, tape, { a, r: 3, k: 'thin' }) + box(...turn(x, y + h * 0.26, x, y, a), w * 0.5, h * 0.2, DARK, { a, r: 4, k: 'thin' }) + oval(...turn(x + w * 0.1, y + h * 0.26, x, y, a), 4, 4, '#ff6a3a', { k: 'thin' });
const chin = (col) => both((m) => line(side(m, [[862, 205], [880, 262], [925, 306]]), 11, col)) ;
const cups = (col, mark, rx = 34, ry = 50, y = 192, d = 0) => both((m) => oval(...m([846 - d, y]), rx, ry, '#26241f', { k: 'mid' }) + oval(...m([838 - d, y]), rx * 0.8, ry * 0.84, col, { k: 'mid' }) + (mark ? box(...m([834 - d, y]), 10, 34, mark, { r: 4, k: 'thin' }) : ''));

// ------------------------------------------------------------------ headgear: front and back
const dome = (w, top, brow, col, sideY = brow + 30, k = 'dome') => path(`M${950 - w} ${sideY}C${950 - w - 6} ${top + 40} ${950 - w * 0.62} ${top} 950 ${top}C${950 + w * 0.62} ${top} ${950 + w + 6} ${top + 40} ${950 + w} ${sideY}L${950 + w * 0.80} ${brow + 8}Q950 ${brow - 16} ${950 - w * 0.80} ${brow + 8}Z`, col, k);
const bowl = (w, top, low, col, k = 'dome') => path(`M${950 - w} ${low}C${950 - w - 8} ${top + 40} ${950 - w * 0.62} ${top} 950 ${top}C${950 + w * 0.62} ${top} ${950 + w + 8} ${top + 40} ${950 + w} ${low}Q950 ${low + 26} ${950 - w} ${low}Z`, col, k);
const H = {
  tactical: {
    front: chin(WEB) + cups('#6b624b', BLUE) + dome(112, 18, 128, CAMO, 176) + both((m) => poly(side(m, [[838, 128], [852, 104], [866, 150], [850, 172]]), DARK, 6, 'thin'))
      + box(950, 92, 62, 56, DARK, { r: 8, k: 'thin' }) + box(950, 40, 40, 60, '#2e2c2a', { r: 8 })
      + both((m) => box(...m([914, -18]), 54, 104, '#34322f', { r: 14 }) + oval(...m([914, -70]), 25, 13, GLASS, { k: 'thin' })) + box(950, -4, 40, 26, '#34322f', { r: 6, k: 'thin' })
      + poly([[868, 228], [900, 246], [1000, 246], [1032, 228], [1026, 290], [986, 330], [914, 330], [874, 290]], '#4c463a', 20) + [270, 288, 306].map((y) => line([[918, y], [982, y]], 7, '#15130f', 0.9)).join('') + both((m) => band(side(m, [[872, 238], [852, 196]]), 16, WEB)),
    back: both((m) => box(...m([914, -6]), 54, 130, '#34322f', { r: 14 })) + box(950, 4, 60, 40, '#2e2c2a', { r: 6 }) + cups('#6b624b', BLUE) + bowl(112, 18, 206, CAMO) + box(950, 128, 104, 58, '#6e6147', { r: 8, k: 'thin' }) + both((m) => band(side(m, [[862, 208], [910, 262], [950, 268]]), 15, WEB)) + oval(950, 236, 24, 24, DARK, { k: 'thin' }),
  },
  smooth: {
    front: chin(WEB) + path('M824 214C808 70 864 6 950 6C1036 6 1092 70 1076 214L1046 224C1040 176 1030 146 1008 134Q950 118 892 134C870 146 860 176 854 224Z', TAN, 'dome') + band([[838, 118], [890, 100], [950, 94], [1010, 100], [1062, 118]], 20, WEB)
      + box(950, 92, 84, 48, DARK, { r: 12 }) + oval(932, 92, 17, 17, '#f4f1dc', { k: 'thin' }) + oval(968, 92, 17, 17, '#f4f1dc', { k: 'thin' }) + cross(1052, 168, 44) + box(848, 168, 26, 40, BLUE, { r: 5, k: 'thin' }),
    back: path('M824 232C808 70 864 6 950 6C1036 6 1092 70 1076 232Q950 268 824 232Z', TAN, 'dome') + band([[832, 118], [890, 130], [950, 134], [1010, 130], [1068, 118]], 20, WEB) + cross(950, 190, 62) + box(950, 134, 54, 30, DARK, { r: 6, k: 'thin' }),
  },
  shield: {
    front: chin(WEB) + dome(138, -2, 118, CAMO, 196) + both((m) => poly(side(m, [[806, 150], [840, 128], [872, 150], [872, 282], [838, 318], [812, 286]]), COY, 14) + bolt(...m([838, 176]), 9) + bolt(...m([838, 268]), 7) + box(...m([836, 224]), 12, 46, BLUE, { r: 4, k: 'thin' }))
      + poly([[838, 92], [1062, 92], [1070, 128], [830, 128]], DARK, 10) + `<path d="${rp([[846, 122], [1054, 122], [1060, 214], [1040, 292], [860, 292], [840, 214]], 26)}" fill="#7f97a0" fill-opacity="0.42" stroke="#1d2226" stroke-width="7" filter="url(#glass)"/>` + line([[880, 150], [866, 262]], 9, '#ffffff', 0.35),
    back: both((m) => poly(side(m, [[806, 150], [850, 140], [862, 290], [816, 290]]), COY, 14)) + bowl(138, -2, 226, CAMO) + poly([[836, 212], [1064, 212], [1078, 300], [822, 300]], COY, 22) + line([[850, 256], [1050, 256]], 6, '#00000066') + box(950, 120, 120, 56, '#6e6147', { r: 8, k: 'thin' }),
  },
  boonie: {
    front: cups('#4a4536', BLUE, 30, 46, 204, 4) + band([[862, 224], [880, 270], [908, 284]], 8, '#22201c', 'thin', 'round') + oval(916, 284, 12, 9, '#22201c', { k: 'thin' })
      + path('M846 116C850 34 890 8 950 8C1010 8 1050 34 1054 116Z', CAMO, 'dome') + band([[850, 98], [950, 112], [1050, 98]], 26, WEB)
      + path('M742 132C800 92 1100 92 1158 132C1150 164 1060 160 950 150C840 160 750 164 742 132Z', CAMO, 'soft') + flat('M742 132C800 92 1100 92 1158 132C1150 164 1060 160 950 150C840 160 750 164 742 132Z', 'url(#net)', 'opacity="0.55"') + flat('M850 100C856 36 890 10 950 10C1010 10 1044 36 1050 100Z', 'url(#net)', 'opacity="0.5"')
      + [[764, 142, -14, 96], [800, 150, 8, 130], [838, 154, -6, 74], [1066, 154, 6, 80], [1102, 150, -8, 122], [1138, 142, 12, 104], [880, 40, -30, 70], [1012, 34, 26, 76]].map(([x, y, a, l], i) => blob([[x - 12, y], [x + 12, y - 4], [x + 15 + a * 0.4, y + l * 0.5], [x + a, y + l], [x - 13 + a * 0.6, y + l * 0.55]], ['#7c6b45', '#5d5a35', '#4c4028'][i % 3], 'thin')).join(''),
    back: cups('#4a4536', BLUE, 30, 46, 204, 4) + path('M846 124C850 34 890 8 950 8C1010 8 1050 34 1054 124Z', CAMO, 'dome') + band([[850, 106], [950, 120], [1050, 106]], 26, WEB) + path('M742 136C800 100 1100 100 1158 136C1146 190 1060 196 950 196C840 196 754 190 742 136Z', CAMO, 'soft') + flat('M742 136C800 100 1100 100 1158 136C1146 190 1060 196 950 196C840 196 754 190 742 136Z', 'url(#net)', 'opacity="0.55"')
      + [[770, 168, -10, 110], [810, 182, 10, 150], [858, 190, -8, 120], [905, 192, 6, 160], [955, 192, -6, 130], [1004, 192, 10, 158], [1050, 190, -4, 116], [1094, 182, 8, 146], [1130, 168, 10, 108]].map(([x, y, a, l], i) => blob([[x - 13, y], [x + 13, y - 3], [x + 16 + a * 0.4, y + l * 0.5], [x + a, y + l], [x - 14 + a * 0.6, y + l * 0.55]], ['#7c6b45', '#5d5a35', '#4c4028'][i % 3], 'thin')).join(''),
  },
  work: {
    front: chin(WEB) + dome(118, 4, 112, '#b39c6b', 160) + band([[950, 6], [950, 96]], 26, '#a18a5b', 'mid') + both((m) => band(side(m, [[904, 14], [896, 98]]), 12, '#a18a5b')) + poly([[838, 112], [1062, 112], [1088, 146], [950, 160], [812, 146]], '#9d8757', 14)
      + band([[836, 90], [950, 74], [1064, 90]], 20, DARK) + both((m) => poly(side(m, [[866, 48], [940, 46], [944, 92], [930, 104], [880, 104], [862, 86]]), '#2b2a28', 16) + poly(side(m, [[878, 58], [930, 57], [932, 88], [886, 92]]), '#b97a2a', 12, 'glass'))
      + both((m) => band(side(m, [[838, 118], [818, 176]]), 14, DARK)) + cups('#2f2d2a', BLUE, 46, 62, 204, 12),
    back: cups('#2f2d2a', BLUE, 46, 62, 204, 12) + bowl(118, 4, 184, '#b39c6b') + band([[950, 8], [950, 178]], 26, '#a18a5b', 'mid') + both((m) => band(side(m, [[902, 14], [890, 176]]), 12, '#a18a5b')) + band([[834, 90], [950, 104], [1066, 90]], 20, DARK) + box(950, 200, 90, 24, WEB, { r: 6, k: 'thin' }),
  },
  // -------- rebels
  cage: {
    front: chin(DLEATHER) + both((m) => poly(side(m, [[826, 150], [864, 146], [870, 262], [834, 250]]), RUST, 6) + bolt(...m([848, 236]), 6) + poly(side(m, [[860, 214], [880, 214], [890, 330], [868, 318]]), STEEL, 4, 'thin')) + poly([[858, 206], [1042, 206], [1042, 226], [858, 226]], STEEL, 3, 'thin') + poly([[866, 306], [1034, 306], [1022, 334], [878, 334]], STEEL, 4, 'thin') + [906, 935, 965, 994].map((x, i) => poly([[x - 5, 220], [x + 5, 220], [x + 5, 312], [x - 5, 312]], i === 2 ? RUST : STEEL, 2, 'thin')).join('') + poly([[880, 262], [1020, 258], [1020, 268], [880, 272]], RUST, 2, 'thin')
      + path('M828 156C822 40 878 -4 950 -4C1022 -4 1078 40 1072 156L1086 168Q950 116 814 168Z', STEEL, 'dome') + path('M926 -4L974 -4L980 128Q950 122 920 128Z', RED, 'thin') + box(886, 70, 58, 44, RUST, { a: -14, r: 5, k: 'thin' }) + [[864, 62], [904, 54], [870, 88], [910, 80]].map(([x, y]) => bolt(x, y, 4)).join('') + both((m) => bolt(...m([848, 150]), 11)),
    back: path('M828 176C822 40 878 -4 950 -4C1022 -4 1078 40 1072 176L1086 192Q950 238 814 192Z', STEEL, 'dome') + path('M926 -4L974 -4L982 216Q950 222 918 216Z', RED, 'thin') + box(1016, 110, 66, 52, RUST, { a: 12, r: 5, k: 'thin' }) + [[994, 92], [1036, 100], [998, 122], [1040, 130]].map(([x, y]) => bolt(x, y, 4)).join(''),
  },
  visor: {
    front: chin(LEATHER) + path('M842 156C834 48 884 14 950 14C1016 14 1066 48 1058 156Q950 118 842 156Z', '#b9b5a6', 'dome') + band([[842, 138], [950, 112], [1058, 138]], 18, CANVAS) + both((m) => bolt(...m([846, 128]), 14, '#5f5d58')) + cross(1032, 92, 40)
      + `<path d="M838 122C836 20 874 -52 950 -56C1026 -52 1064 20 1062 122C1040 66 1000 48 950 48C900 48 860 66 838 122Z" fill="#cfe0e6" fill-opacity="0.44" stroke="#40484c" stroke-width="7" filter="url(#glass)"/>`,
    back: `<path d="M850 60C870 -30 900 -54 950 -56C1000 -54 1030 -30 1050 60Z" fill="#cfe0e6" fill-opacity="0.4" stroke="#40484c" stroke-width="6" filter="url(#glass)"/>` + path('M842 192C834 48 884 14 950 14C1016 14 1066 48 1058 192Q950 226 842 192Z', '#b9b5a6', 'dome') + band([[842, 150], [950, 176], [1058, 150]], 18, CANVAS) + cross(950, 104, 58) + box(950, 200, 60, 28, LEATHER, { r: 6, k: 'thin' }),
  },
  heavy: {
    front: both((m) => poly(side(m, [[822, 150], [784, 262], [812, 300], [868, 288], [866, 190]]), DSLATE, 16)) + chin(DLEATHER) + cups('#3b3a37', RED, 44, 62, 210, 6) + path('M806 162C800 26 866 -10 950 -10C1034 -10 1100 26 1094 162L1120 178Q950 118 780 178Z', DSLATE, 'dome') + band([[806, 132], [950, 100], [1094, 132]], 26, DLEATHER) + box(950, 104, 70, 40, STEEL, { r: 5, k: 'thin' }) + both((m) => bolt(...m([924, 104]), 5) + bolt(...m([862, 52]), 8)),
    back: cups('#3b3a37', RED, 44, 62, 210, 6) + path('M806 170C800 26 866 -10 950 -10C1034 -10 1100 26 1094 170L1112 190Q950 240 788 190Z', DSLATE, 'dome') + band([[800, 138], [950, 168], [1100, 138]], 26, DLEATHER) + poly([[800, 190], [1100, 190], [1140, 318], [1040, 344], [860, 344], [760, 318]], DSLATE, 24, 'soft') + [232, 276].map((y) => line([[792 - (y - 232) * 0.3, y], [950, y + 24], [1108 + (y - 232) * 0.3, y]], 7, '#00000077')).join(''),
  },
  weld: {
    front: chin(DLEATHER) + path('M840 158C832 52 884 18 950 18C1016 18 1068 52 1060 158Q950 122 840 158Z', SLATE, 'dome') + poly([[846, 128], [1054, 128], [1066, 152], [950, 164], [834, 152]], DSLATE, 10) + band([[838, 112], [950, 92], [1062, 112]], 20, LEATHER) + both((m) => bolt(...m([842, 104]), 18, '#55524c'))
      + poly([[838, 96], [848, -30], [886, -96], [1014, -96], [1052, -30], [1062, 96], [1000, 72], [900, 72]], '#4a4743', 34, 'mid') + box(950, -14, 142, 62, '#77736a', { r: 10 }) + box(950, -14, 116, 40, '#17301f', { r: 6, k: 'glass' }) + line([[876, 44], [1024, 44]], 7, '#00000088') + box(900, -68, 34, 20, RUST, { a: -20, r: 4, k: 'thin' }) + poly([[1004, -84], [1030, -58], [1040, 10], [1026, 12]], RED, 6, 'thin'),
    back: poly([[852, 40], [876, -84], [1024, -84], [1048, 40]], '#3c3a36', 34) + path('M840 190C832 52 884 18 950 18C1016 18 1068 52 1060 190Q950 222 840 190Z', SLATE, 'dome') + band([[838, 112], [950, 138], [1062, 112]], 22, LEATHER) + box(950, 134, 54, 38, DARK, { r: 6, k: 'thin' }) + both((m) => bolt(...m([842, 104]), 18, '#55524c')) + line([[950, 24], [950, 200]], 5, '#00000066'),
  },
};

// ------------------------------------------------------------------ Iron Division
const ironMark = (m) => armPatch(m, BLUE, 48, 62);
const pauldron = (m, col, n = 3, big = 1) => { let s = ''; for (let i = n - 1; i >= 0; i--) { const t = 0.10 + i * 0.17 * big, p = [733 - 238 * t, 396 + 297 * t], a = 38.7, w = 186 * big - i * 14, h = 96 * big; const q = quad(...p, w, h, a).map((x, k) => [x[0] - (k === 0 || k === 3 ? 10 : 0), x[1]]); s += poly(q.map(m), col, 26 * big, 'mid'); } return s; };
const satchel = (cx, cy, w, h, col, flap, crossSize, bg) => box(cx, cy, w, h, col, { r: 22 }) + poly([[cx - w / 2 - 5, cy - h / 2 - 8], [cx + w / 2 + 5, cy - h / 2 - 8], [cx + w / 2 + 5, cy + h * 0.16], [cx - w / 2 - 5, cy + h * 0.16]], flap, 18) + cross(cx, cy - h * 0.16, crossSize, bg) + [-0.3, 0.3].map((d) => box(cx + w * d, cy + h * 0.24, 24, h * 0.36, WEB, { r: 5, k: 'thin' }) + box(cx + w * d, cy + h * 0.2, 32, 24, DARK, { r: 5, k: 'thin' })).join('');

export const CLASSES = {
  iron: {
    title: 'IRON DIVISION', sub: 'Our side: issued, professional, straight lines. Brown camouflage, small blue markers.',
    list: [
      { name: 'Assault', base: 'iron', head: H.tactical, sign: 'Broad shoulders, slim back, breach charges on the chest', hard: 'Shoulder guards must follow the arm when aiming; today\'s helmet and vest can be reused.',
        front: { over: both((m) => pauldron(m, COY) + ironMark(m)) + belt(WEB) + straps(DCOY) + plate(COY) + molle(842, 1058, [436]) + poly([[818, 640], [838, 690], [838, 782], [816, 770]], DCOY, 6) + [874, 950, 1026].map((x) => charge(x, 520, 66, 136, '#b9ab86', BLUE)).join('') + cable([[874, 456], [912, 432], [950, 456], [988, 432], [1026, 456]], '#1f1d1a', 7) + [880, 950, 1020].map((x) => pouch(x, 690, 62, 128, DCOY)).join('') + pouch(790, 920, 84, 110, DCOY) + pouch(1112, 920, 84, 110, DCOY) + both((m) => kneepad(m, DCOY, WEB)) },
        back: { over: both((m) => pauldron(m, COY) + kneeback(m, WEB)) + belt(WEB, null) + backStraps(DCOY) + plate(COY) + molle(842, 1058, [560, 604, 648, 692, 736]) + box(950, 452, 150, 58, '#6e6147', { r: 8, k: 'thin' }) + box(950, 452, 74, 24, BLUE, { r: 4, k: 'thin' }) + pouch(840, 926, 96, 104, DCOY) + pouch(1060, 926, 96, 104, DCOY) } },
      { name: 'Medic', base: 'iron', head: H.smooth, sign: 'Large square bag with a white cross on green', hard: 'The bag hangs on the left hip: it must swing clear of the leg in the run, sit and crawl clips.',
        front: { behind: satchel(1206, 1010, 300, 318, TAN, '#8f7d58', 118),
          over: both((m) => ironMark(m)) + belt(WEB) + band([[838, 330], [930, 560], [1060, 760], [1128, 860]], 44, WEB, 'mid') + straps(DCOY, 48) + poly([[842, 440], [872, 410], [1028, 410], [1058, 440], [1062, 730], [838, 730]], COY, 24) + molle(858, 1042, [448]) + pouch(890, 640, 84, 120, DCOY) + pouch(1008, 640, 84, 120, DCOY)
            + cross(1012, 506, 58) + [868, 906].map((x) => box(x, 520, 24, 116, '#2e2c29', { r: 6 }) + box(x, 486, 34, 18, BLUE, { r: 4, k: 'thin' })).join('') + band([[950, 470], [950, 560]], 9, STEEL) + band([[962, 470], [946, 560]], 9, STEEL) + both((m) => oval(...m([938, 578]), 11, 15, 'none', { k: 'thin', extra: 'stroke="#d8d2c2" stroke-width="7"' }))
            + pouch(790, 926, 92, 112, DCOY) },
        back: { over: both((m) => ironMark(m)) + belt(WEB, null) + backStraps(DCOY, 48) + poly([[842, 440], [872, 410], [1028, 410], [1058, 440], [1062, 730], [838, 730]], COY, 24) + molle(858, 1042, [600, 644, 688]) + box(950, 490, 130, 56, '#6e6147', { r: 8, k: 'thin' }) + band([[1062, 330], [970, 560], [850, 760], [790, 860]], 44, WEB, 'mid') + satchel(716, 1010, 300, 318, TAN, '#8f7d58', 118) + pouch(1090, 926, 92, 112, DCOY) } },
      { name: 'Support', base: 'iron', head: H.shield, sign: 'The widest: thick collar, big ammo pack, hanging belt', hard: 'The dearest one: collar against a turning head, and the pack must sit low to leave room for the rocket launcher.',
        front: { behind: box(950, 690, 560, 380, DCOY, { r: 34, k: 'hard' }) + both((m) => box(...m([700, 600]), 60, 34, DARK, { r: 6 }) + box(...m([694, 760]), 30, 70, BLUE, { r: 5, k: 'thin' })),
          over: both((m) => pauldron(m, CAMO, 3, 1.18)) + belt(WEB) + straps(COY, 86) + plate(COY, 'mid', 26) + poly([[800, 350], [846, 268], [896, 330], [950, 346], [1004, 330], [1054, 268], [1100, 350], [1062, 420], [838, 420]], COY, 24, 'mid') + poly([[850, 700], [1050, 700], [1034, 960], [950, 1006], [866, 960]], COY, 30) + line([[862, 812], [1038, 812]], 6, '#00000066') + molle(830, 1070, [458, 500])
            + [850, 950, 1050].map((x) => pouch(x, 610, 88, 142, DCOY)).join('') + rounds([[676, 800], [640, 930], [690, 1050], [800, 1040], [850, 930]], BRASS, 19) + box(860, 900, 84, 60, DARK, { r: 8 }) + both((m) => box(...m([1000 - 340, 470]), 40, 54, BLUE, { a: m([1, 0])[0] > 100 ? -39 : 39, r: 5, k: 'thin' })) + both((m) => kneepad(m, COY, WEB)) },
        back: { over: both((m) => pauldron(m, CAMO, 3, 1.18) + kneeback(m, WEB)) + belt(WEB, null) + plate(COY, 'mid', 26) + poly([[800, 350], [846, 262], [950, 250], [1054, 262], [1100, 350], [1062, 420], [838, 420]], COY, 24) + box(950, 700, 560, 400, DCOY, { r: 34, k: 'mid' }) + box(950, 548, 580, 96, COY, { r: 24 }) + [780, 950, 1120].map((x) => box(x, 700, 34, 400, WEB, { r: 6, k: 'thin' }) + box(x, 604, 48, 36, DARK, { r: 6, k: 'thin' })).join('') + molle(700, 1200, [780, 830]) + box(1064, 548, 90, 34, BLUE, { r: 5, k: 'thin' }) + rounds([[1216, 780], [1268, 900], [1232, 1010], [1130, 1000]], BRASS, 15) } },
      { name: 'Recon', base: 'iron', head: H.boonie, sign: 'Slim, soft outline, hat instead of a helmet', hard: 'The netting is cheap as cut-out strips, but they need the cloth motion the rebels\' hood already has.',
        front: { behind: band([[1096, 420], [1150, 1010]], 74, '#5a5038', 'mid', 'round'),
          over: belt(WEB) + poly([[850, 520], [1050, 520], [1056, 720], [844, 720]], COY, 18) + pouch(888, 650, 72, 118, DCOY) + pouch(1012, 650, 72, 118, DCOY) + pouch(1106, 926, 88, 108, DCOY)
            + net([[846, 320], [760, 340], [640, 440], [560, 560], [640, 610], [730, 560], [790, 600], [850, 540], [910, 590], [950, 520], [990, 590], [1050, 540], [1110, 600], [1170, 560], [1260, 610], [1340, 560], [1260, 440], [1140, 340], [1054, 320], [950, 372]], 1)
            + both((m) => band(side(m, [[880, 330], [908, 480], [926, 560]]), 14, DARK)) + both((m) => poly(side(m, [[902, 540], [944, 540], [946, 640], [896, 648]]), '#34322d', 12) + oval(...m([920, 646]), 29, 15, GLASS, { k: 'thin' })) + box(950, 578, 26, 44, '#34322d', { r: 6 }) + box(1130, 470, 40, 34, BLUE, { a: 30, r: 5, k: 'thin' }) },
        back: { over: belt(WEB, null) + poly([[850, 520], [1050, 520], [1056, 720], [844, 720]], COY, 18) + net([[846, 300], [760, 336], [640, 440], [560, 560], [640, 610], [730, 580], [780, 660], [850, 620], [910, 700], [960, 630], [1010, 700], [1060, 620], [1130, 660], [1170, 580], [1260, 610], [1340, 560], [1260, 440], [1140, 336], [1054, 300]], 2) + band([[1060, 330], [780, 1010]], 26, WEB, 'mid') + band([[842, 420], [758, 1020]], 84, '#6a5e42', 'mid', 'round') + [[836, 470], [800, 720], [768, 950]].map(([x, y]) => box(x, y, 96, 24, DARK, { a: 8, r: 5, k: 'thin' })).join('') + pouch(1070, 926, 92, 106, DCOY) } },
      { name: 'Engineer', base: 'iron', head: H.work, sign: 'Tool belt and tall tool pack with handles sticking up', hard: 'Handles beside the head: they must fold or shorten when he lies down and sits in a vehicle, and share the back with the rocket launcher.',
        front: { behind: tools(-1) + box(950, 560, 330, 420, DCOY, { r: 26 }) + band([[1110, 380], [1118, 60], [1108, -150]], 9, '#1f1d1a', 'thin', 'round'),
          over: both((m) => ironMark(m)) + belt('#7a5f3d', DARK) + straps(DCOY, 56) + poly([[836, 420], [872, 380], [1028, 380], [1064, 420], [1076, 770], [824, 770]], COY, 24) + line([[950, 390], [950, 765]], 7, '#00000088') + molle(842, 936, [430]) + molle(964, 1058, [430]) + pouch(890, 540, 96, 100, DCOY) + pouch(1010, 540, 96, 100, DCOY) + pouch(890, 690, 96, 120, DCOY) + pouch(1010, 690, 96, 120, DCOY) + [858, 878].map((x, i) => box(x, 470, 12, 74, i ? BLUE : STEEL, { r: 4, k: 'thin' })).join('')
            + pouch(778, 940, 104, 130, '#7a5f3d') + pouch(1122, 940, 104, 130, '#7a5f3d') + band([[1040, 880], [1044, 1080]], 24, '#8b8780', 'mid', 'round') + box(1040, 890, 84, 40, '#4a4844', { r: 8 }) + band([[866, 890], [858, 1040]], 20, BLUE, 'mid', 'round') + both((m) => kneepad(m, '#3f3c37', WEB))
            + box(1392, 672, 116, 176, '#262523', { a: -39, r: 14 }) + box(1392, 672, 90, 142, '#2d5a78', { a: -39, r: 6, k: 'glass' }) },
        back: { behind: tools(1) + band([[790, 380], [782, 60], [792, -150]], 9, '#1f1d1a', 'thin', 'round'), over: both((m) => kneeback(m, WEB)) + belt('#7a5f3d', null) + box(950, 570, 340, 460, DCOY, { r: 26 }) + box(950, 372, 350, 80, COY, { r: 18 }) + pouch(950, 640, 230, 200, COY) + both((m) => box(...m([800, 610]), 60, 220, COY, { r: 12 })) + box(950, 470, 150, 34, BLUE, { r: 5, k: 'thin' }) + pouch(824, 940, 110, 124, '#7a5f3d') + pouch(1076, 940, 110, 124, '#7a5f3d') + roll(950, 930, 62, 62, '#33312d') } },
    ],
  },
  rebels: {
    title: 'REBELS', sub: 'The other side: homemade, worn, mixed gear. Slate blue, orange-red markers.',
    list: [
      { name: 'Assault', base: 'rvest', head: H.cage, sign: 'Broad scrap-metal shoulders, slim back, breach charges on the chest', hard: 'Shoulder plates must follow the arm when aiming. The face guard is flat strips, cheap.',
        front: { over: both((m) => scrap(m)) + armband((p) => flip(p), RED, 0.66) + band([[822, 620], [950, 640], [1078, 620]], 40, LEATHER, 'mid') + charge(872, 560, 74, 150, '#8c8573', RED, -4) + charge(956, 566, 70, 142, '#a09883', RED, 3) + charge(1036, 556, 72, 150, '#7f7a6b', RED, -2) + cable([[872, 490], [910, 454], [956, 494], [1000, 456], [1036, 484]], '#8f2f18', 8) + pouch(796, 928, 92, 112, CANVAS) + pouch(1104, 928, 92, 112, LEATHER) },
        back: { over: both((m) => scrap(m)) + armband((p) => p, RED, 0.66) + band([[822, 640], [950, 656], [1078, 640]], 40, LEATHER, 'mid') + pouch(860, 930, 104, 104, CANVAS) + pouch(1050, 930, 104, 104, LEATHER) } },
      { name: 'Medic', base: 'rcoat', head: H.visor, sign: 'Large square bandage bag with a white cross on green, long jacket', hard: 'The long coat needs a skirt that moves with the legs; the rebel Recon\'s tunic already has one to build on.',
        front: { behind: satchel(1206, 1016, 292, 310, '#a59c84', CANVAS, 112), over: coat(1) + belt(LEATHER) + band([[838, 330], [930, 560], [1060, 760], [1128, 860]], 40, LEATHER, 'mid') + armband((p) => p, RED) + [[872, 640], [872, 706], [946, 706]].map(([x, y]) => oval(x, y, 32, 28, '#d9d2bf', { k: 'mid' }) + oval(x, y, 15, 13, '#bdb49d', { k: 'thin' }) + oval(x, y, 5, 5, '#6d6653', { k: 'thin' })).join('') + box(908, 760, 150, 30, CANVAS, { r: 8 }) + pouch(806, 940, 100, 116, CANVAS) },
        back: { over: coat(2) + belt(LEATHER, null) + band([[1062, 330], [970, 560], [850, 760], [790, 860]], 40, LEATHER, 'mid') + armband(flip, RED) + satchel(716, 1016, 292, 310, '#a59c84', CANVAS, 112) + [1010, 1084].map((x) => oval(x, 926, 36, 32, '#d9d2bf', { k: 'mid' }) + oval(x, 926, 16, 14, '#bdb49d', { k: 'thin' })).join('') } },
      { name: 'Support', base: 'rjacket', head: H.heavy, sign: 'The widest: padded shoulders, ammo belt across the chest, ammo box on the back', hard: 'Real rounds cost triangles: the belt becomes one strip with a drawn picture. The box sits low, under the rocket launcher.',
        front: { behind: box(950, 700, 520, 320, '#5a5f4c', { r: 14, k: 'hard' }) + both((m) => box(...m([704, 610]), 40, 60, STEEL, { r: 6 })),
          over: both((m) => padded(m)) + poly([[826, 420], [866, 380], [1034, 380], [1074, 420], [1082, 770], [818, 770]], LEATHER, 26, 'soft') + belt(DLEATHER, STEEL) + [866, 950, 1034].map((x) => pouch(x, 690, 78, 136, CANVAS)).join('') + rounds([[800, 380], [900, 500], [1010, 640], [1100, 800]], BRASS, 25, 76) + rounds([[700, 790], [660, 920], [710, 1040], [810, 1020], [846, 910]], BRASS, 18) + box(...[1268, 490], 74, 84, RED, { a: 39, r: 8, k: 'thin' }) + pouch(1110, 930, 96, 116, CANVAS) },
        back: { over: both((m) => padded(m)) + belt(DLEATHER, null) + poly([[826, 420], [866, 380], [1034, 380], [1074, 420], [1082, 770], [818, 770]], LEATHER, 26, 'soft') + box(950, 700, 520, 330, '#5a5f4c', { r: 14 }) + box(950, 560, 536, 64, '#6a6f59', { r: 10 }) + both((m) => band(side(m, [[800, 540], [800, 860]]), 34, LEATHER, 'mid') + box(...m([800, 604]), 46, 40, STEEL, { r: 5, k: 'thin' })) + box(950, 730, 170, 70, '#4c5140', { r: 6, k: 'thin' }) + line([[890, 730], [1010, 730]], 14, RED, 0.9) + band([[900, 528], [900, 506], [1000, 506], [1000, 528]], 14, DARK) + box(632, 490, 74, 84, RED, { a: -39, r: 8, k: 'thin' }) + rounds([[1200, 800], [1246, 910], [1210, 1000], [1120, 990]], BRASS, 14) } },
      { name: 'Recon', base: 'rrecon', head: { front: '', back: flat(curve([[908, 76], [950, 62], [992, 76], [996, 108], [950, 124], [904, 108]], true), '#7a96af') }, sign: 'Slim, soft outline, hood and scarf (as today)', hard: 'Already in the game: nothing to build.', front: { over: '' }, back: { over: '' } },
      { name: 'Engineer', base: 'rjacket', head: H.weld, sign: 'Tool belt and tall tool pack with handles sticking up', hard: 'The apron must bend with the thighs when sitting and crouching. The mask and its cap come off as one piece.',
        front: { behind: tools(-1, true) + box(950, 560, 320, 400, CANVAS, { r: 40, k: 'soft' }),
          over: armband((p) => flip(p), RED, 0.3, 40) + both((m) => band(side(m, [[890, 440], [862, 360], [842, 320]]), 34, DLEATHER, 'mid')) + poly([[868, 430], [1032, 430], [1056, 560], [1082, 800], [1120, 1090], [1090, 1210], [810, 1210], [780, 1090], [818, 800], [844, 560]], LEATHER, 30, 'soft') + line([[950, 980], [950, 1200]], 6, '#00000066') + box(950, 560, 130, 100, DLEATHER, { r: 12 }) + [918, 944, 972].map((x, i) => box(x, 512, 12, 78, [STEEL, RED, STEEL][i], { r: 4, k: 'thin' })).join('') + band([[870, 1000], [880, 1100]], 14, '#2b1d13', 'soft')
            + belt(DLEATHER, STEEL) + pouch(792, 940, 108, 128, CANVAS) + roll(1130, 960, 82, 82, '#38352f') + roll(1096, 1034, 54, 54, '#a4511f') + band([[884, 870], [878, 1060]], 24, STEEL, 'mid', 'round') + poly([[850, 1050], [866, 1092], [880, 1074], [896, 1092], [908, 1050], [878, 1030]], STEEL, 8) + blob([[1000, 880], [1052, 880], [1062, 990], [1044, 1080], [1024, 1020], [1006, 1070], [994, 980]], RED) },
        back: { behind: tools(1, true), over: armband((p) => p, RED, 0.3, 40) + belt(DLEATHER, null) + band([[842, 330], [1060, 830]], 30, DLEATHER, 'mid') + band([[1058, 330], [840, 830]], 30, DLEATHER, 'mid') + box(950, 580, 330, 440, CANVAS, { r: 44, k: 'soft' }) + box(950, 392, 340, 74, LEATHER, { r: 22 }) + both((m) => band(side(m, [[866, 420], [866, 790]]), 30, DLEATHER, 'mid') + box(...m([866, 560]), 44, 36, STEEL, { r: 5, k: 'thin' })) + box(990, 680, 130, 120, SLATE, { a: 6, r: 6, k: 'thin' }) + pouch(1096, 940, 104, 124, CANVAS) + roll(790, 960, 82, 82, '#38352f') + roll(834, 1034, 54, 54, '#a4511f') } },
    ],
  },
};

// ------------------------------------------------------------------ larger pieces used above (hoisted)
function net(pts, seed) {
  const tones = ['#7c6b45', '#5d5a35', '#8b7a50', '#4c4028']; let s = path(curve(pts, true), CAMO, 'soft') + flat(curve(pts, true), 'url(#net)', 'opacity="0.6"');
  pts.forEach(([x, y], i) => { if (y < 380) return; for (let j = 0; j < 3; j++) { const a = ((i * 37 + j * 53 + seed * 19) % 50) - 25, l = 60 + ((i * 29 + j * 41) % 60), X = x + (j - 1) * 30, Y = y - 26 - j * 8; s += blob([[X - 14, Y], [X + 14, Y - 4], [X + 15 + a * 0.4, Y + l * 0.5], [X + a, Y + l], [X - 13 + a * 0.6, Y + l * 0.55]], tones[(i + j) % 4], 'thin'); } });
  return s;
}
function tools(d, home = false) { // handles above the pack; d: 1 as seen from the back
  const x = (v) => 950 + d * v, wood = home ? '#8a6238' : '#a98a55';
  return band([[x(-130), 420], [x(-196), 20]], 40, wood, 'mid', 'round') + band([[x(-254), 26], [x(-140), 4]], 38, home ? '#6b4a2b' : DARK, 'mid', 'round') // spade with a T-handle
    + band([[x(118), 420], [x(178), 60]], 32, home ? RED : '#4d4a45', 'mid', 'round') + band([[x(150), 420], [x(256), 90]], 32, home ? RED : '#4d4a45', 'mid', 'round') // bolt cutters
    + band([[x(162), 150], [x(182), 34]], 44, '#24221f', 'mid', 'round') + band([[x(232), 164], [x(268), 60]], 44, '#24221f', 'mid', 'round') + (home ? '' : box(x(154), 200, 42, 26, BLUE, { r: 4, k: 'thin' }) + box(x(218), 210, 42, 26, BLUE, { r: 4, k: 'thin' }));
}
function scrap(m) {
  return poly([[826, 318], [736, 278], [630, 330], [618, 446], [752, 486], [826, 428]].map(m), '#8a8c8e', 16) + poly([[684, 372], [566, 402], [500, 520], [628, 612], [748, 500]].map(m), RUST, 14) + poly([[694, 330], [782, 322], [790, 380], [706, 398]].map(m), RED, 6, 'thin') + [[652, 360], [652, 436], [796, 420], [552, 512], [630, 580], [716, 498]].map((p) => bolt(...m(p), 8)).join('') + line([[600, 470], [660, 520]].map(m), 5, '#00000077');
}
function padded(m) {
  return poly([[836, 326], [736, 306], [634, 362], [560, 470], [520, 580], [622, 668], [724, 580], [812, 470]].map(m), SLATE, 50, 'soft') + [[[700, 322], [786, 466]], [[628, 382], [742, 540]], [[566, 474], [676, 612]]].map((l) => band(l.map(m), 9, DSLATE, 'thin', 'round')).join('');
}
function coat(v) {
  if (v === 2) return band([[846, 318], [950, 336], [1054, 318]], 46, COAT, 'mid');
  return both((m) => poly([[876, 284], [936, 372], [900, 420], [838, 330]].map(m), COAT, 8, 'mid') + poly([[776, 960], [872, 950], [872, 1064], [764, 1074]].map(m), COAT, 8, 'thin') + band([[770, 964], [874, 954]].map(m), 26, DSLATE, 'thin'))
    + line([[950, 400], [954, 830]], 7, DSLATE) + [470, 560, 650, 740].map((y) => bolt(968, y, 8, '#4c4a45')).join('');
}
