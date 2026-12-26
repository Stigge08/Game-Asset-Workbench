// A small repeating tile in the tones of our own brown camouflage, made from noise.
const hash = (x, y, s) => { const v = Math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453; return v - Math.floor(v); };
const noise = (x, y, n, s) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v), h = (p, q) => hash(((p % n) + n) % n, ((q % n) + n) % n, s); return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b; };
const fbm = (x, y, n, s) => noise(x * n, y * n, n, s) * 0.62 + noise(x * n * 2, y * n * 2, n * 2, s + 9) * 0.26 + noise(x * n * 4, y * n * 4, n * 4, s + 5) * 0.12;
export default async (sharp, size = 512) => {
  const px = Buffer.alloc(size * size * 3), pal = [[136, 112, 80], [101, 77, 54], [164, 141, 104], [70, 54, 40]];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const u = x / size, v = y / size; let c = pal[0];
    if (fbm(u, v, 7, 1) > 0.53) c = pal[1]; if (fbm(u, v, 8, 23) > 0.63) c = pal[2]; if (fbm(u, v, 11, 41) > 0.67) c = pal[3];
    px.set(c, (y * size + x) * 3);
  }
  return `data:image/png;base64,${(await sharp(px, { raw: { width: size, height: size, channels: 3 } }).png().toBuffer()).toString('base64')}`;
};
