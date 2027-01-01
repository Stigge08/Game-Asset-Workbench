/** The column over a large fire: wide puffs of hot smoke that roll as they climb. */
export default (spec, rnd) => {
  const n = 13, puffs = Array.from({ length: n }, (_, k) => ({ a: k * 2.4, d: 3.1 * Math.sqrt(k / n), r: 1.1 + .8 * rnd(), beat: 1.6 + 1.6 * rnd(), phase: rnd() * 6.28, turn: rnd() * 6.28 }));
  return (t) => puffs.map((o) => { const on = .55 + .45 * Math.sin(t * 6.28 / o.beat + o.phase);
    return { x: Math.cos(o.a) * o.d + .5 * Math.sin(t * .8 + o.turn), y: Math.sin(o.a) * o.d, z: .5, r: o.r * (.75 + .35 * on), flat: .7, fuel: 0, up: 2 + 3 * on, heat: .3 + 1.2 * on, smoke: .1 + .9 * on, patch: .7, bare: .2 }; });
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** Thins out towards the top and the sides along lumps that climb once per loop. */
export const shape = (k, x, z, part) => {
  const climb = z * 2 * Math.PI / 25 * 2 - part * 4 * Math.PI, lump = .9 * Math.sin(climb + 1.3 * Math.sin(x * .3)) + .6 * Math.sin(climb * 2 + x * .5) + .4 * Math.sin(x * .9 + climb);
  return k * (1 - ease(13, 22.5, z + 1.3 * lump + 1.7 * Math.sin(x * .42 + climb * .5) + 1.0 * Math.sin(x * .27 - climb + 2))) * (1 - ease(-1.8, 1.4, Math.abs(x) + .8 * lump - Math.min(10, 5.2 + .32 * z))) * ease(-.6, 3.4, z + .5 * lump);
};
