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
  work: {
    front: chin(WEB) + dome(118, 4, 112, '#b39c6b', 160) + band([[950, 6], [950, 96]], 26, '#a18a5b', 'mid') + both((m) => band(side(m, [[904, 14], [896, 98]]), 12, '#a18a5b')) + poly([[838, 112], [1062, 112], [1088, 146], [950, 160], [812, 146]], '#9d8757', 14)
      + band([[836, 90], [950, 74], [1064, 90]], 20, DARK) + both((m) => poly(side(m, [[866, 48], [940, 46], [944, 92], [930, 104], [880, 104], [862, 86]]), '#2b2a28', 16) + poly(side(m, [[878, 58], [930, 57], [932, 88], [886, 92]]), '#b97a2a', 12, 'glass'))
      + both((m) => band(side(m, [[838, 118], [818, 176]]), 14, DARK)) + cups('#2f2d2a', BLUE, 46, 62, 204, 12),
    back: cups('#2f2d2a', BLUE, 46, 62, 204, 12) + bowl(118, 4, 184, '#b39c6b') + band([[950, 8], [950, 178]], 26, '#a18a5b', 'mid') + both((m) => band(side(m, [[902, 14], [890, 176]]), 12, '#a18a5b')) + band([[834, 90], [950, 104], [1066, 90]], 20, DARK) + box(950, 200, 90, 24, WEB, { r: 6, k: 'thin' }),
  },
  // -------- rebels
  pack: { // cigarettes of an invented brand under the strap
    front: chin(DLEATHER) + path('M828 156C822 40 878 -4 950 -4C1022 -4 1078 40 1072 156L1086 168Q950 116 814 168Z', STEEL, 'dome') + dirt('M828 156C822 40 878 -4 950 -4C1022 -4 1078 40 1072 156L1086 168Q950 116 814 168Z', 0.7) + path('M926 -4L974 -4L980 128Q950 122 920 128Z', RED, 'thin') + smokes(1030, 62, 13) + band([[826, 118], [886, 98], [950, 92], [1014, 98], [1074, 118]], 24, DLEATHER, 'mid') + bolt(862, 60, 5),
    back: path('M828 176C822 40 878 -4 950 -4C1022 -4 1078 40 1072 176L1086 192Q950 238 814 192Z', STEEL, 'dome') + dirt('M828 176C822 40 878 -4 950 -4C1022 -4 1078 40 1072 176L1086 192Q950 238 814 192Z', 0.7) + path('M926 -4L974 -4L982 216Q950 222 918 216Z', RED, 'thin') + band([[828, 126], [886, 140], [950, 146], [1014, 140], [1072, 126]], 24, DLEATHER, 'mid') + box(950, 145, 46, 34, STEEL, { r: 5, k: 'thin' }),
  },
  dirty: {
    front: chin(LEATHER) + path('M842 156C834 48 884 14 950 14C1016 14 1066 48 1058 156Q950 118 842 156Z', '#e6e2d6', 'dome') + dirt('M842 156C834 48 884 14 950 14C1016 14 1066 48 1058 156Q950 118 842 156Z', 0.8) + band([[842, 138], [950, 112], [1058, 138]], 18, '#5f4c38') + box(890, 62, 56, 40, '#8f8871', { a: -16, r: 5, k: 'thin' }) + line([[968, 34], [990, 62], [984, 88]], 5, '#4a3c2b', 0.8) + cross(1022, 84, 40),
    back: path('M842 192C834 48 884 14 950 14C1016 14 1066 48 1058 192Q950 226 842 192Z', '#e6e2d6', 'dome') + dirt('M842 192C834 48 884 14 950 14C1016 14 1066 48 1058 192Q950 226 842 192Z', 0.8) + band([[842, 150], [950, 176], [1058, 150]], 18, '#5f4c38') + cross(950, 100, 58) + box(1012, 60, 50, 38, '#8f8871', { a: 14, r: 5, k: 'thin' }),
  },
  heavy: {
    front: both((m) => poly(side(m, [[822, 150], [784, 262], [812, 300], [868, 288], [866, 190]]), DSLATE, 16)) + chin(DLEATHER) + cups('#3b3a37', RED, 44, 62, 210, 6) + path('M806 162C800 26 866 -10 950 -10C1034 -10 1100 26 1094 162L1120 178Q950 118 780 178Z', DSLATE, 'dome') + band([[806, 132], [950, 100], [1094, 132]], 26, DLEATHER) + box(950, 104, 70, 40, STEEL, { r: 5, k: 'thin' }) + both((m) => bolt(...m([924, 104]), 5) + bolt(...m([862, 52]), 8)),
    back: cups('#3b3a37', RED, 44, 62, 210, 6) + path('M806 170C800 26 866 -10 950 -10C1034 -10 1100 26 1094 170L1112 190Q950 240 788 190Z', DSLATE, 'dome') + band([[800, 138], [950, 168], [1100, 138]], 26, DLEATHER) + poly([[800, 190], [1100, 190], [1140, 318], [1040, 344], [860, 344], [760, 318]], DSLATE, 24, 'soft') + [232, 276].map((y) => line([[792 - (y - 232) * 0.3, y], [950, y + 24], [1108 + (y - 232) * 0.3, y]], 7, '#00000077')).join(''),
  },
  goggles: { // the shape and goggles of today's rebel_jacket, in black
    front: chin(DLEATHER) + path('M832 150C826 42 880 4 950 4C1020 4 1074 42 1068 150L1078 168Q950 124 822 168Z', '#2d2c2b', 'dome') + band([[828, 146], [950, 112], [1072, 146]], 26, '#4a4339', 'mid') + both((m) => oval(...m([912, 72]), 38, 32, '#3c3a37') + oval(...m([912, 72]), 26, 21, '#9fb4bb', { k: 'glass' })) + box(950, 72, 26, 12, '#3c3a37', { r: 4, k: 'thin' }) + both((m) => band(side(m, [[878, 74], [836, 96]]), 16, '#4a4339')) + line([[1010, 30], [1034, 48]], 5, '#8a8780', 0.7),
    back: path('M832 176C826 42 880 4 950 4C1020 4 1074 42 1068 176L1078 192Q950 230 822 192Z', '#2d2c2b', 'dome') + band([[832, 100], [950, 126], [1068, 100]], 18, '#4a4339', 'mid') + band([[828, 164], [950, 194], [1072, 164]], 26, '#4a4339', 'mid') + line([[890, 40], [920, 58]], 5, '#8a8780', 0.7),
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
      { name: 'Assault', base: 'ironfull', head: { front: '', back: '' }, sign: 'Today\'s soldier, unchanged', hard: 'Only the hair changes: it shines too much in the sun.', front: { over: '' }, back: { over: '' } },
      { name: 'Medic', base: 'iron', head: H.smooth, sign: 'Large square bag with a white cross on green', hard: 'The bag hangs on the left hip: it must swing clear of the leg in the run, sit and crawl clips.',
        front: { behind: satchel(1206, 1010, 300, 318, TAN, '#8f7d58', 118),
          over: both((m) => ironMark(m)) + belt(WEB) + band([[838, 330], [930, 560], [1060, 760], [1128, 860]], 44, WEB, 'mid') + straps(DCOY, 48) + poly([[842, 440], [872, 410], [1028, 410], [1058, 440], [1062, 730], [838, 730]], COY, 24) + molle(858, 1042, [448]) + pouch(890, 640, 84, 120, DCOY) + pouch(1008, 640, 84, 120, DCOY)
            + cross(1012, 506, 58) + [868, 906].map((x) => box(x, 520, 24, 116, '#2e2c29', { r: 6 }) + box(x, 486, 34, 18, BLUE, { r: 4, k: 'thin' })).join('') + band([[950, 470], [950, 560]], 9, STEEL) + band([[962, 470], [946, 560]], 9, STEEL) + both((m) => oval(...m([938, 578]), 11, 15, 'none', { k: 'thin', extra: 'stroke="#d8d2c2" stroke-width="7"' }))
            + pouch(790, 926, 92, 112, DCOY) + holster() },
        back: { over: both((m) => ironMark(m)) + belt(WEB, null) + backStraps(DCOY, 48) + poly([[842, 440], [872, 410], [1028, 410], [1058, 440], [1062, 730], [838, 730]], COY, 24) + molle(858, 1042, [600, 644, 688]) + box(950, 490, 130, 56, '#6e6147', { r: 8, k: 'thin' }) + band([[1062, 330], [970, 560], [850, 760], [790, 860]], 44, WEB, 'mid') + satchel(716, 1010, 300, 318, TAN, '#8f7d58', 118) + pouch(1090, 926, 92, 112, DCOY) + holster(1) } },
      { name: 'Support', base: 'iron', head: H.shield, sign: 'The widest: thick collar, broad shoulders, heavy side bag with a belt hanging down', hard: 'The dearest one: the collar against a turning head. The belt hangs beside the leg and needs a little sway.',
        front: { behind: ammoBag(1210, 990, COY, DCOY),
          over: both((m) => pauldron(m, CAMO, 3, 1.18)) + belt(WEB) + straps(COY, 86) + band([[832, 330], [930, 560], [1060, 760], [1128, 860]], 50, WEB, 'mid') + plate(COY, 'mid', 26) + poly([[800, 350], [846, 268], [896, 330], [950, 346], [1004, 330], [1054, 268], [1100, 350], [1062, 420], [838, 420]], COY, 24, 'mid') + poly([[850, 700], [1050, 700], [1034, 960], [950, 1006], [866, 960]], COY, 30) + line([[862, 812], [1038, 812]], 6, '#00000066') + molle(830, 1070, [458, 500])
            + [850, 950, 1050].map((x) => pouch(x, 610, 88, 142, DCOY)).join('') + both((m) => box(...m([1000 - 340, 470]), 40, 54, BLUE, { a: m([1, 0])[0] > 100 ? -39 : 39, r: 5, k: 'thin' })) + both((m) => kneepad(m, COY, WEB)) + holster() },
        back: { over: both((m) => pauldron(m, CAMO, 3, 1.18) + kneeback(m, WEB)) + belt(WEB, null) + plate(COY, 'mid', 26) + molle(842, 1058, [560, 604, 648, 692, 736]) + poly([[800, 350], [846, 262], [950, 250], [1054, 262], [1100, 350], [1062, 420], [838, 420]], COY, 24) + box(950, 478, 110, 34, BLUE, { r: 5, k: 'thin' }) + band([[1080, 400], [980, 600], [850, 770], [780, 860]], 50, WEB, 'mid') + ammoBag(712, 990, COY, DCOY, -1) + holster(1) } },
      { name: 'Recon', base: 'iron', head: { front: '', back: '' }, sign: 'Slim, soft outline, bare head', hard: 'The netting is cheap as cut-out strips, but they need the cloth motion the rebels\' hood already has.',
        front: { behind: '',
          over: belt(WEB) + poly([[850, 520], [1050, 520], [1056, 720], [844, 720]], COY, 18) + pouch(888, 650, 72, 118, DCOY) + pouch(1012, 650, 72, 118, DCOY) + pouch(1106, 926, 88, 108, DCOY)
            + net([[846, 320], [760, 340], [640, 440], [560, 560], [640, 610], [730, 560], [790, 600], [850, 540], [910, 590], [950, 520], [990, 590], [1050, 540], [1110, 600], [1170, 560], [1260, 610], [1340, 560], [1260, 440], [1140, 340], [1054, 320], [950, 372]], 1)
            + both((m) => band(side(m, [[880, 330], [908, 480], [926, 560]]), 14, DARK)) + both((m) => poly(side(m, [[902, 540], [944, 540], [946, 640], [896, 648]]), '#34322d', 12) + oval(...m([920, 646]), 29, 15, GLASS, { k: 'thin' })) + box(950, 578, 26, 44, '#34322d', { r: 6 }) + holster() + box(1130, 470, 40, 34, BLUE, { a: 30, r: 5, k: 'thin' }) },
        back: { over: belt(WEB, null) + poly([[850, 520], [1050, 520], [1056, 720], [844, 720]], COY, 18) + net([[846, 300], [760, 336], [640, 440], [560, 560], [640, 610], [730, 580], [780, 660], [850, 620], [910, 700], [960, 630], [1010, 700], [1060, 620], [1130, 660], [1170, 580], [1260, 610], [1340, 560], [1260, 440], [1140, 336], [1054, 300]], 2) + pouch(1070, 926, 92, 106, DCOY) + holster(1) } },
      { name: 'Engineer', base: 'iron', head: H.work, sign: 'One big wrench above the left shoulder, low tool bag with handles', hard: 'The wrench stands beside the head: it must sink or lean when he lies down, sits, or carries the rocket launcher.',
        front: { behind: wrench(1) + toolBag(1196, 962, '#7a5f3d', '#5f4a30'),
          over: both((m) => ironMark(m)) + belt('#7a5f3d', DARK) + straps(DCOY, 56) + poly([[836, 420], [872, 380], [1028, 380], [1064, 420], [1076, 770], [824, 770]], COY, 24) + line([[950, 390], [950, 765]], 7, '#00000088') + molle(842, 936, [430]) + molle(964, 1058, [430]) + pouch(890, 540, 96, 100, DCOY) + pouch(1010, 540, 96, 100, DCOY) + pouch(890, 690, 96, 120, DCOY) + pouch(1010, 690, 96, 120, DCOY) + [858, 878].map((x, i) => box(x, 470, 12, 74, i ? BLUE : STEEL, { r: 4, k: 'thin' })).join('')
            + pouch(800, 940, 96, 124, '#7a5f3d') + band([[1040, 880], [1044, 1060]], 24, '#8b8780', 'mid', 'round') + box(1040, 890, 84, 40, '#4a4844', { r: 8 }) + band([[884, 890], [878, 1030]], 20, BLUE, 'mid', 'round') + both((m) => kneepad(m, '#3f3c37', WEB)) + holster()
            + box(1392, 672, 116, 176, '#262523', { a: -39, r: 14 }) + box(1392, 672, 90, 142, '#2d5a78', { a: -39, r: 6, k: 'glass' }) },
        back: { over: both((m) => kneeback(m, WEB)) + belt('#7a5f3d', null) + backStraps(DCOY, 56) + poly([[836, 420], [872, 380], [1028, 380], [1064, 420], [1076, 770], [824, 770]], COY, 24) + molle(842, 1058, [600, 644, 688]) + box(1000, 470, 110, 34, BLUE, { r: 5, k: 'thin' }) + wrench(-1) + toolBag(720, 962, '#7a5f3d', '#5f4a30') + pouch(1076, 940, 110, 124, '#7a5f3d') + holster(1) } },
    ],
  },
  rebels: {
    title: 'REBELS', sub: 'The other side: homemade, worn, mixed gear. Slate blue, orange-red markers.',
    list: [
      { name: 'Assault', base: 'rvest', head: H.pack, sign: 'Broad scrap-metal shoulders, slim back, breach charges on the chest', hard: 'Shoulder plates must follow the arm when aiming. The pack under the strap comes off with the helmet.',
        front: { over: both((m) => scrap(m)) + armband((p) => flip(p), RED, 0.66) + band([[822, 620], [950, 640], [1078, 620]], 40, LEATHER, 'mid') + charge(872, 560, 74, 150, '#8c8573', RED, -4) + charge(956, 566, 70, 142, '#a09883', RED, 3) + charge(1036, 556, 72, 150, '#7f7a6b', RED, -2) + cable([[872, 490], [910, 454], [956, 494], [1000, 456], [1036, 484]], '#8f2f18', 8) + pouch(796, 928, 92, 112, CANVAS) + pouch(1104, 928, 92, 112, LEATHER) + holster() },
        back: { over: both((m) => scrap(m)) + armband((p) => p, RED, 0.66) + band([[822, 640], [950, 656], [1078, 640]], 40, LEATHER, 'mid') + pouch(860, 930, 104, 104, CANVAS) + pouch(1050, 930, 104, 104, LEATHER) + holster(1) } },
      { name: 'Medic', base: 'rcoat', head: H.dirty, sign: 'Large square bandage bag with a white cross on green, patched long jacket', hard: 'The long jacket moves with the legs: the rebel Recon\'s tunic already has a skirt to build on.',
        front: { behind: satchel(1206, 1016, 292, 310, '#a59c84', CANVAS, 112) + soil([[1070, 1050], [1350, 1010], [1350, 1165], [1070, 1165]], 0.8), over: coat(1) + grime(0) + belt(LEATHER) + patches(0) + poly([[846, 420], [880, 400], [930, 420], [934, 800], [838, 800]], '#6f5a3e', 20, 'soft') + band([[838, 330], [930, 560], [1060, 760], [1128, 860]], 40, LEATHER, 'mid') + armband((p) => p, RED) + [[872, 520], [872, 588]].map(([x, y]) => oval(x, y, 32, 28, '#c9c0a8', { k: 'mid' }) + oval(x, y, 15, 13, '#a89e86', { k: 'thin' }) + oval(x, y, 5, 5, '#6d6653', { k: 'thin' })).join('') + pouch(884, 716, 84, 110, '#5d6047') + pouch(806, 940, 100, 116, '#6b5a44') + band([[1010, 890], [1016, 960], [1004, 1030]], 34, '#c9c0a8', 'mid', 'round') + holster() },
        back: { over: coat(2) + grime(1) + patches(1) + belt(LEATHER, null) + band([[1062, 330], [970, 560], [850, 760], [790, 860]], 40, LEATHER, 'mid') + armband(flip, RED) + satchel(716, 1016, 292, 310, '#a59c84', CANVAS, 112) + soil([[575, 1010], [860, 1050], [860, 1165], [575, 1165]], 0.8) + pouch(1050, 930, 96, 104, '#5d6047') + holster(1) } },
      { name: 'Support', base: 'rjacket', head: H.heavy, sign: 'The widest: thick collar, padded shoulders, heavy side bag with a belt hanging down', hard: 'Real rounds cost triangles: the belts become strips with a drawn picture. The hanging one needs a little sway.',
        front: { behind: ammoBag(1210, 990, '#5a5f4c', '#6a6f59'),
          over: both((m) => padded(m)) + poly([[826, 420], [866, 380], [1034, 380], [1074, 420], [1082, 770], [818, 770]], LEATHER, 26, 'soft') + belt(DLEATHER, STEEL) + collar(0) + [866, 950, 1034].map((x) => pouch(x, 690, 78, 136, CANVAS)).join('') + rounds([[812, 420], [900, 520], [1010, 660], [1110, 850]], BRASS, 25, 76) + box(...[1268, 490], 74, 84, RED, { a: 39, r: 8, k: 'thin' }) + holster() },
        back: { over: both((m) => padded(m)) + belt(DLEATHER, null) + poly([[826, 420], [866, 380], [1034, 380], [1074, 420], [1082, 770], [818, 770]], LEATHER, 26, 'soft') + line([[950, 440], [950, 760]], 6, '#00000066') + collar(1) + band([[1088, 420], [990, 600], [860, 770], [790, 860]], 50, DLEATHER, 'mid') + box(632, 490, 74, 84, RED, { a: -39, r: 8, k: 'thin' }) + ammoBag(712, 990, '#5a5f4c', '#6a6f59', -1) + pouch(1060, 930, 100, 108, CANVAS) + holster(1) } },
      { name: 'Recon', base: 'rrecon', head: { front: '', back: flat(curve([[908, 76], [950, 62], [992, 76], [996, 108], [950, 124], [904, 108]], true), '#7a96af') }, sign: 'Slim, soft outline, hood and scarf (as today)', hard: 'Already in the game: nothing to build.', front: { over: '' }, back: { over: '' } },
      { name: 'Engineer', base: 'rjacket', head: H.goggles, sign: 'One big wrench above the left shoulder, low tool bag with handles, leather vest', hard: 'The wrench stands beside the head: it must sink or lean when he lies down, sits, or carries the rocket launcher.',
        front: { behind: wrench(1, true) + toolBag(1196, 962, '#5c5140', LEATHER),
          over: armband((p) => flip(p), RED, 0.3, 40) + both((m) => poly([[866, 330], [900, 420], [934, 500], [938, 800], [812, 800], [806, 620], [826, 470], [806, 380]].map(m), LEATHER, 22, 'soft') + band([[868, 336], [902, 424], [932, 504], [934, 796]].map(m), 9, DLEATHER, 'thin')) + pouch(874, 700, 88, 104, DLEATHER) + box(1022, 560, 74, 84, DLEATHER, { r: 8 }) + [1004, 1024, 1042].map((x, i) => box(x, 510, 12, 74, [STEEL, RED, STEEL][i], { r: 4, k: 'thin' })).join('')
            + belt(DLEATHER, STEEL) + pouch(800, 940, 104, 124, CANVAS) + band([[884, 870], [878, 1040]], 24, STEEL, 'mid', 'round') + blob([[1000, 880], [1052, 880], [1062, 990], [1044, 1080], [1024, 1020], [1006, 1070], [994, 980]], RED) + holster() },
        back: { over: armband((p) => p, RED, 0.3, 40) + belt(DLEATHER, null) + poly([[838, 340], [1062, 340], [1090, 400], [1072, 480], [1094, 640], [1086, 806], [814, 806], [806, 640], [828, 480], [810, 400]], LEATHER, 24, 'soft') + band([[826, 720], [950, 736], [1074, 720]], 14, DLEATHER, 'thin') + box(1010, 600, 100, 92, SLATE, { a: 6, r: 6, k: 'thin' }) + wrench(-1, true) + toolBag(720, 962, '#5c5140', LEATHER) + pouch(1076, 940, 104, 124, CANVAS) + holster(1) } },
    ],
  },
};

// ------------------------------------------------------------------ larger pieces used above (hoisted)
function net(pts, seed) {
  const tones = ['#7c6b45', '#5d5a35', '#8b7a50', '#4c4028']; let s = path(curve(pts, true), CAMO, 'soft') + flat(curve(pts, true), 'url(#net)', 'opacity="0.6"');
  pts.forEach(([x, y], i) => { if (y < 380) return; for (let j = 0; j < 3; j++) { const a = ((i * 37 + j * 53 + seed * 19) % 50) - 25, l = 60 + ((i * 29 + j * 41) % 60), X = x + (j - 1) * 30, Y = y - 26 - j * 8; s += blob([[X - 14, Y], [X + 14, Y - 4], [X + 15 + a * 0.4, Y + l * 0.5], [X + a, Y + l], [X - 13 + a * 0.6, Y + l * 0.55]], tones[(i + j) % 4], 'thin'); } });
  return s;
}
function wrench(d, home = false) { // open spanner beside the head; d: 1 from the front, -1 from the back
  const x = (v) => 950 + d * v, col = home ? '#8a6a52' : '#8d8f91', tape = home ? RED : BLUE;
  return band([[x(112), 770], [x(168), 110]], 50, col, 'mid', 'round') + line([[x(118), 740], [x(160), 210]], 12, '#00000055')
    + poly([[136, 140], [104, 70], [116, -20], [158, -62], [166, 6], [196, 22], [220, -2], [222, -70], [256, -20], [252, 74], [206, 138]].map(([a, b]) => [x(a), b]), col, 14, 'mid') + box(x(154), 270, 60, 44, tape, { a: d * 5, r: 5, k: 'thin' })
    + (d < 0 ? [430, 660].map((y) => box(x(112 + (770 - y) * 0.085), y, 96, 40, home ? DLEATHER : WEB, { a: d * 5, r: 6, k: 'thin' })).join('') : '');
}
function toolBag(cx, cy, col, trim) { // low roll with two handles and tool ends
  return band([[cx - 95, cy - 50], [cx - 66, cy - 130], [cx, cy - 146], [cx + 66, cy - 130], [cx + 95, cy - 50]], 18, trim, 'mid')
    + band([[cx + 40, cy - 40], [cx + 62, cy - 108]], 20, '#24221f', 'thin', 'round') + band([[cx - 30, cy - 40], [cx - 44, cy - 100]], 16, STEEL, 'thin', 'round')
    + poly([[cx - 178, cy - 58], [cx + 178, cy - 58], [cx + 190, cy], [cx + 172, cy + 74], [cx - 172, cy + 74], [cx - 190, cy]], col, 48, 'soft') + line([[cx - 160, cy - 34], [cx + 160, cy - 34]], 7, '#00000088') + [-0.55, 0.55].map((q) => box(cx + 178 * q, cy + 6, 30, 136, trim, { r: 5, k: 'thin' })).join('');
}
function ammoBag(cx, cy, col, flap, d = 1) { // wide and heavy, open: a belt hangs out, far down the outside of the leg
  const o = (v) => cx + d * v;
  return poly([[cx - 176, cy - 120], [cx + 176, cy - 120], [cx + 192, cy + 60], [cx + 150, cy + 128], [cx - 150, cy + 128], [cx - 192, cy + 60]], col, 44, 'soft') + rounds([[o(-120), cy - 128], [o(-40), cy - 160], [o(50), cy - 158], [o(118), cy - 120], [o(140), cy + 10], [o(134), cy + 170], [o(142), cy + 330], [o(128), cy + 430]], BRASS, 34, 66)
    + poly([[cx - 184, cy - 92], [cx + 80, cy - 92], [cx + 80, cy + 34], [cx - 184, cy + 34]], flap, 20) + [-120, -10].map((x) => box(cx + x, cy + 36, 28, 90, WEB, { r: 5, k: 'thin' }) + box(cx + x, cy + 30, 36, 26, DARK, { r: 5, k: 'thin' })).join('');
}
function holster(back) { const m = back ? flip : (p) => p; return box(...m([704, 1100]), 62, 176, '#2b2a28', { r: 16 }) + box(...m([700, 1010]), 44, 62, '#1f1e1d', { r: 10, a: back ? 6 : -6 }) + band([[742, 1080], [838, 1084]].map(m), 26, WEB, 'thin') + band([[742, 1150], [838, 1154]].map(m), 26, WEB, 'thin'); }
function dirt(d, o) { return `<g opacity="${o}">${path(d, '#4a3824', 'dirt')}</g>`; }
function soil(pts, o = 1) { return `<g opacity="${o}">${path(rp(pts, 30), '#4a3824', 'smear')}</g>`; }
function smokes(x, y, a) { // a pack of cigarettes, invented brand
  const t = (p, q) => turn(x + p, y + q, x, y, a);
  return [-14, -3, 9].map((p, i) => box(...t(p, -46 - i * 3), 9, 22, '#e9e2d2', { a, r: 2, k: 'thin' })).join('') + box(x, y, 56, 78, '#d8cfb4', { a, r: 4, k: 'thin' }) + flat(rp(quad(...t(0, -24), 56, 24, a), 2), '#2f6d68') + flat(rp(quad(...t(0, 4), 30, 30, a + 45), 2), '#c98a2b') + `<text x="${x}" y="${y - 19}" transform="rotate(${a} ${x} ${y})" font-family="Arial" font-weight="700" font-size="13" text-anchor="middle" fill="#efe8d6">VOSTREL</text>`;
}
function grime(v) { return soil([[800, 860], [1100, 860], [1130, 1090], [770, 1090]], 0.95) + soil([[830, 380], [1070, 380], [1080, 830], [820, 830]], 0.6) + both((m) => soil([[640, 500], [690, 560], [540, 690], [490, 625]].map(m), 0.8)); }
function patches(v) {
  const p = (x, y, w, h, col, a) => box(x, y, w, h, col, { a, r: 5, k: 'thin' }) + `<path d="${rp(quad(x, y, w - 14, h - 14, a), 4)}" fill="none" stroke="#d9cfb6" stroke-width="4" stroke-dasharray="10 9" opacity="0.8"/>`;
  return v ? p(1030, 640, 120, 104, '#6f7c63', 7) + p(880, 1010, 96, 90, '#7a6a55', -6) + p(560, 560, 90, 76, '#7a6a55', -39) : p(1020, 640, 100, 88, '#6f7c63', -6) + p(870, 1040, 96, 84, '#8a5a4a', 5) + p(1340, 562, 92, 78, '#7a6a55', 39);
}
function collar(v) { return poly([[776, 356], [838, 254], [896, 322], [950, 340], [1004, 322], [1062, 254], [1124, 356], [1070, 432], [830, 432]], SLATE, 40, 'soft') + line(v ? [[826, 340], [950, 366], [1074, 340]] : [[818, 350], [900, 388], [1000, 388], [1082, 350]], 8, DSLATE); }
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
