/** A charge that goes off in water: jets that shoot up, stall and fall back in curtains of drops, with mist round them. */
export default (spec, rnd) => {
  const jets = Array.from({ length: 12 }, (_, k) => ({ a: k * 2.4, lean: .04 + .22 * rnd(), v: 7 + 6 * rnd(), end: .15 + .4 * rnd() ** 2, r: .08 + .07 * rnd() })), skirt = Array.from({ length: 18 }, (_, k) => ({ a: k * .349 + .2 * rnd(), v: 4 + 4 * rnd(), end: .15 + .12 * rnd() }));
  const fall = Array.from({ length: 12 }, (_, k) => ({ a: k * 2.4, d: .25 + 1.1 * rnd(), start: .9 + .7 * rnd() }));
  return (t) => [
    ...jets.filter((o) => t < o.end).map((o) => ({ x: Math.cos(o.a) * .2, y: Math.sin(o.a) * .2, z: .15, r: o.r, smoke: 1.8, up: o.v, vx: Math.cos(o.a) * o.v * o.lean, vy: Math.sin(o.a) * o.v * o.lean, patch: .06, bare: .3 })),
    ...skirt.filter((o) => t < o.end).map((o) => { const d = .35 + o.v * t * .5; return { x: Math.cos(o.a) * d, y: Math.sin(o.a) * d, z: .08, r: .11, smoke: .7, up: 1.2, vx: Math.cos(o.a) * o.v, vy: Math.sin(o.a) * o.v, patch: .07, bare: .3 }; }),
    ...fall.filter((o) => t > o.start && t < o.start + .3).map((o) => ({ x: Math.cos(o.a) * o.d, y: Math.sin(o.a) * o.d, z: .08, r: .16, flat: .6, smoke: .5, up: 1.3, vx: Math.cos(o.a) * 1.4, vy: Math.sin(o.a) * 1.4, patch: .08, bare: .3 }))];
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
export const shape = (k, x, z, part) => k * (1 - ease(.78, 1, part)) * ease(-.05, .12, z + .03 * Math.sin(x * 11)) * (1 - ease(2.7, 3.15, Math.abs(x)));
/** The water itself. Ragged sheets: drops of one strand leave together, the fast ones first, so each strand stretches and breaks up. */
export const particles = (spec, rnd) => {
  const P = [], put = (n, strands, v, lean, size, thick, light, life, drag, wide) => {
    const S = Array.from({ length: strands }, () => ({ a: rnd() * 6.28, l: lean[0] + (lean[1] - lean[0]) * rnd(), v: v[0] + (v[1] - v[0]) * rnd() ** 1.5, w: .25 + 1.5 * rnd() ** 2, b: .66 + .55 * rnd(), t: .05 * rnd() }));
    for (let i = 0; i < n; i++) { const s = S[Math.floor(rnd() * strands)], u = Math.min(1, .1 + .9 * rnd() ** .8 * (1 - .12 * rnd() ** 3)), f = (.25 + 1 - u) * wide * s.w, a = s.a + (rnd() - .5) * .25 * (1 + f), l = s.l + (rnd() - .5) * (.015 + .07 * f), w = s.v * u;
      P.push({ x: Math.cos(s.a) * .18 + (rnd() - .5) * .1, z: .02, vx: Math.cos(a) * Math.sin(l) * w, vz: Math.cos(l) * w, size: size[0] + (size[1] - size[0]) * rnd() ** 3, start: s.t + .04 * rnd(), life: life[0] + (life[1] - life[0]) * rnd(), drag, grow: .03, light: Math.min(1, light * s.b * (.85 + .3 * rnd())), thick }); } };
  put(60000, 150, [6, 15.5], [0, .24], [.008, .030], .30, .97, [1.5, 2.1], .35, 1);       // the column
  put(22000, 110, [4.5, 12.5], [.15, .55], [.008, .024], .6, 1, [1.3, 2], .5, .6);            // spikes that lean out
  put(14000, 90, [2.5, 7], [.6, 1.25], [.010, .026], .55, .92, [.5, 1.1], .7, .6);           // crown at the foot
  // heavy clumps of the core that come down late
  put(18000, 70, [5, 14], [0, .3], [.018, .06], .5, .97, [1.8, 2.1], .25, .5);
  return P;
};
