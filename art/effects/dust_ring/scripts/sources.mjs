/** Dust that a blast drives out along the ground: a fast rolling front, and slower dust behind it that boils up. */
export default (spec, rnd) => {
  const front = Array.from({ length: 46 }, (_, k) => ({ a: k * .1366 + .2 * rnd(), v: 7 + 11 * rnd(), lift: .6 + 3 * rnd() ** 2, r: .05 + .2 * rnd() ** 2, end: .1 + .12 * rnd(), s: .6 + .5 * rnd() }));
  const back = Array.from({ length: 30 }, (_, k) => ({ a: k * 2.4, d: .3 * Math.sqrt(k), v: 2 + 5 * rnd(), lift: 2.5 + 3 * rnd(), r: .07 + .22 * rnd() ** 2, start: .03 * rnd(), end: .1 + .14 * rnd() }));
  return (t) => [
    ...front.filter((o) => t < o.end).map((o) => { const d = .12 + o.v * (1 - Math.exp(-3.4 * t)) / 3.4, v = o.v * Math.exp(-3.4 * t); return { x: Math.cos(o.a) * d, y: Math.sin(o.a) * d, z: .1, r: o.r, flat: .9, smoke: o.s, heat: .4, up: o.lift, vx: Math.cos(o.a) * v, vy: Math.sin(o.a) * v, swell: 4, patch: .035, bare: .42 }; }),
    ...back.filter((o) => t > o.start && t < o.end).map((o) => { const d = o.d + o.v * t * .6; return { x: Math.cos(o.a) * d, y: Math.sin(o.a) * d, z: .1, r: o.r, smoke: .7, heat: .6, up: o.lift, vx: Math.cos(o.a) * o.v, vy: Math.sin(o.a) * o.v, swell: 3, patch: .04, bare: .42 }; })];
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
export const shape = (k, x, z, part) => k * (1 - ease(.5, 1, part)) * ease(-.08, .18, z + .04 * Math.sin(x * 7) + .03 * Math.sin(x * 19)) * (1 - ease(2.35, 3.1, Math.abs(x) + .25 * Math.sin(z * 4.5 + x * .6 - part * 5) + .25 * z));
/** Grit in low spikes over the dust. */
export const particles = (spec, rnd) => {
  const spikes = Array.from({ length: 110 }, () => ({ a: rnd() * 6.28, e: .15 + 1 * rnd(), v: 5 + 7 * rnd() })), P = [];
  for (let i = 0; i < 6000; i++) { const s = spikes[Math.floor(rnd() * 110)], v = s.v * (.15 + .85 * rnd() ** .7), a = s.a + (rnd() - .5) * .14, e = s.e + (rnd() - .5) * .08; P.push({ x: (rnd() - .5) * .5, z: .05, vx: Math.cos(a) * Math.cos(e) * v, vz: Math.sin(e) * v, size: .010 + .018 * rnd() ** 3, start: 0, life: .3 + .7 * rnd(), drag: 1.8, grow: .05, light: .3 + .3 * rnd(), thick: .8 }); }
  // clods: few, dark and heavy, so their arcs show
  for (let i = 0; i < 120; i++) { const a = rnd() * 6.28, e = .5 + .9 * rnd(), v = 3.5 + 5.5 * rnd(); P.push({ x: (rnd() - .5) * .6, z: .05, vx: Math.cos(a) * Math.cos(e) * v, vz: Math.sin(e) * v, size: .012 + .026 * rnd() ** 2, start: 0, life: 1.2 + .9 * rnd(), drag: .25, light: .12 + .2 * rnd(), thick: 4 }); }
  return P;
};
