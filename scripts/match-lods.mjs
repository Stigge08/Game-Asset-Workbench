/**
 * Compare foliage colour and coverage of neighbouring trees in an env.html screenshot (views impostor, switch2, switch3).
 *   node scripts/match-lods.mjs <shot.png>
 * "darkness" is the total light the tree takes from the sky: what the eye sees at a distance, whatever the edge mix.
 * "solid ratio" compares only pixels with no sky beside them, so thin edges do not tint the result: judge colour by it.
 * Take the shot large (--size 2800x2000) when the trees are far away. Prints, per pair, the mean linear colour of tree pixels and the pixel count: right / left should be near 1.
 */
import sharp from 'sharp';
const { data, info } = await sharp(process.argv[2]).removeAlpha().raw().toBuffer({ resolveWithObject: true });
const { width: w, height: h } = info; const lin = (v) => ((v / 255 + 0.055) / 1.055) ** 2.4;
const sky = [0, 1, 2].map((c) => data[(60 * w + w / 2) * 3 + c]);
let horizon = 0; for (let y = 100; y < h; y++) { let d = 0; for (let c = 0; c < 3; c++) d += Math.abs(data[(y * w + 5) * 3 + c] - sky[c]); if (d > 60) { horizon = y; break; } }
const tree = (x, y) => { let d = 0; for (let c = 0; c < 3; c++) d += Math.abs(data[(y * w + x) * 3 + c] - sky[c]); return d > 90; };
const col = Array.from({ length: w }, () => [0, 0, 0, 0, 0, 0, 0, 0, 0]);
for (let y = 80; y < horizon - 6; y++) for (let x = 0; x < w; x++) {
  const p = (y * w + x) * 3; let d = 0; for (let c = 0; c < 3; c++) d += Math.abs(data[p + c] - sky[c]);
  if (d > 8) for (let c = 0; c < 3; c++) col[x][4] += lin(sky[c]) - lin(data[p + c]);
  if (d > 90) { for (let c = 0; c < 3; c++) col[x][c] += lin(data[p + c]); col[x][3]++;
    if (x > 0 && x < w - 1 && tree(x - 1, y) && tree(x + 1, y) && tree(x, y - 1) && tree(x, y + 1)) { for (let c = 0; c < 3; c++) col[x][5 + c] += lin(data[p + c]); col[x][8]++; } }
}
const trees = []; let cur = null, gap = 0;
for (let x = 0; x < w; x++) { if (col[x][3]) { if (!cur || gap > 7) trees.push((cur = Array(9).fill(0))); gap = 0; for (let c = 0; c < 9; c++) cur[c] += col[x][c]; } else gap++; }
const real = trees.filter((t) => t[3] > 150);
for (let i = 0; i + 1 < real.length; i += 2) {
  const [a, b] = [real[i], real[i + 1]]; const m = (t) => t.slice(0, 3).map((v) => v / t[3]), solid = (t) => t.slice(5, 8).map((v) => v / t[8]);
  console.log(`pair ${i / 2}: left ${m(a).map((v) => v.toFixed(4))} right ${m(b).map((v) => v.toFixed(4))} ratio ${m(b).map((v, c) => (v / m(a)[c]).toFixed(2))} coverage ${(b[3] / a[3]).toFixed(2)} darkness ${(b[4] / a[4]).toFixed(2)} solid ratio ${solid(b).map((v, c) => (v / solid(a)[c]).toFixed(2))}`);
}
