/** A charge that goes off on the ground: a burst of burning gas that turns to rolling smoke, and dirt thrown out with smoke trailing behind it. */
const fly = (o, t) => { const k = (1 - Math.exp(-o.drag * t)) / o.drag, g = 9.81 / o.drag; return [o.vx * k, o.vy * k, .2 + (o.vz + g) * k - g * t]; };
export default (spec, rnd) => {
  const lobes = Array.from({ length: 40 }, (_, k) => { const a = k * 2.4 + rnd() * .6, e = .05 + 1.45 * rnd() ** .8, v = 5.5 + 12.5 * rnd(), c = Math.cos(e); return { dx: Math.cos(a) * c, dy: Math.sin(a) * c, dz: Math.sin(e) * 1.25, v, r: .09 + .12 * rnd(), end: .04 + .08 * rnd(), fuel: .6 + .4 * rnd() }; });
  const trails = Array.from({ length: 18 }, (_, k) => { const a = k * 2.4 + 1, e = .5 + .95 * rnd(), v = 7 + 7 * rnd(); return { vx: Math.cos(a) * Math.cos(e) * v, vy: Math.sin(a) * Math.cos(e) * v, vz: Math.sin(e) * v, drag: 1.3, r: .09 + .05 * rnd(), life: .35 + .35 * rnd() }; });
  const skirt = Array.from({ length: 20 }, (_, k) => ({ r: .07 + .2 * rnd() ** 2, a: k * .314 + .4 * rnd(), v: 2 + 7 * rnd(), end: .1 + .1 * rnd() }));
  return (t) => [
    ...(t < .03 ? [{ x: 0, y: 0, z: .35, r: .42, fuel: 1, heat: 1.4, up: 5, swell: 40, patch: .06, bare: .35 }] : []),
    ...lobes.filter((o) => t < o.end).map((o) => { const d = .25 + o.v * t * .55; return { x: o.dx * d, y: o.dy * d, z: .2 + o.dz * d, r: o.r, fuel: o.fuel, heat: 1.0, smoke: .7, up: o.dz * o.v, vx: o.dx * o.v, vy: o.dy * o.v, swell: 14, patch: .05, bare: .38 }; }),
    ...trails.filter((o) => t > .03 && t < o.life).map((o) => { const [x, y, z] = fly(o, t), k = 1 - t / o.life; return { x, y, z: Math.max(z, .05), r: o.r * (.5 + .5 * k), smoke: .35 + 1.1 * k, heat: .25 * k, fuel: .35 * k * k, up: o.vz * .25, vx: o.vx * .25, vy: o.vy * .25, patch: .07, bare: .2 }; }),
    ...skirt.filter((o) => t < o.end).map((o) => { const d = .5 + o.v * t; return { x: Math.cos(o.a) * d, y: Math.sin(o.a) * d, z: .1, r: o.r, flat: .8, smoke: .9, up: .6, vx: Math.cos(o.a) * o.v, vy: Math.sin(o.a) * o.v, patch: .04, bare: .4 }; })];
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
export const shape = (k, x, z, part) => k * (1 - ease(-.35, .3, Math.hypot(x / 2.45, Math.max(0, z - 1.9) / 2.9) * 2.5 - 2.3 + .16 * Math.sin(Math.atan2(z - 1.5, x) * 7 + z * 2) + .1 * Math.sin(x * 5 - z * 4))) * (1 - ease(.8, 1, part)) * ease(-.05, .12, z + .03 * Math.sin(x * 9)) * (1 - ease(4.6, 5.2, z)) * (1 - ease(2.3, 2.7, Math.abs(x)));
/** Earth in thin spikes, and a few clods that fall back. */
export const particles = (spec, rnd) => {
  const spikes = Array.from({ length: 34 }, () => ({ a: rnd() * 6.28, e: .55 + .95 * rnd(), v: 7 + 8 * rnd() })), P = [];
  for (let i = 0; i < 9000; i++) { const s = spikes[Math.floor(rnd() * 34)], u = rnd() ** .7, v = s.v * (.15 + .85 * u), a = s.a + (rnd() - .5) * .12, e = s.e + (rnd() - .5) * .07; P.push({ x: (rnd() - .5) * .3, z: .05, vx: Math.cos(a) * Math.cos(e) * v, vz: Math.sin(e) * v, size: .012 + .022 * rnd() ** 3, start: .02, life: .35 + .75 * rnd(), drag: 1.6, grow: .05, light: .35 + .35 * rnd(), thick: .8 }); }
  for (let i = 0; i < 260; i++) { const a = rnd() * 6.28, e = .5 + .95 * rnd(), v = 4 + 8 * rnd(); P.push({ x: 0, z: .1, vx: Math.cos(a) * Math.cos(e) * v, vz: Math.sin(e) * v, size: .012 + .022 * rnd() ** 2, start: .02, life: .9 + .7 * rnd(), drag: .4, light: .35 + .3 * rnd(), thick: 3 }); }
  return P;
};
