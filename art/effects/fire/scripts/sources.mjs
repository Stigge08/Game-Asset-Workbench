/** Open fire on wreckage or fuel: a handful of burning pools that flare in turn, with thin smoke. */
export default (spec, rnd) => {
  const n = 13, pools = Array.from({ length: n }, (_, k) => { const a = k * 2.4, d = .58 * Math.sqrt((k + .3) / n); return { x: Math.cos(a) * d * 1.15, y: Math.sin(a) * d * .8, r: .07 + .06 * rnd(), tall: (1.15 - .65 * d / .58) * (.75 + .5 * rnd()), beat: .4 + .45 * rnd(), phase: rnd() * 6.28, slow: 1.2 + rnd(), turn: rnd() * 6.28 }; });
  return (t) => pools.map((o) => { const on = .65 + .3 * Math.sin(t * 6.28 / o.beat + o.phase) + .3 * Math.sin(t * 6.28 / o.slow + o.turn);
    return { x: o.x + .04 * Math.sin(t * 2.3 + o.turn), y: o.y, z: .03, r: o.r, flat: .6, fuel: Math.max(0, o.tall * on), up: .7 + 1.1 * o.tall, heat: .25, patch: .05, bare: .28 }; });
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
const wob = (x) => Math.sin(x * 15 + 1) * .5 + Math.sin(x * 37 + 2 * Math.sin(x * 7)) * .5;
export const shape = (h, x, z, part) => {
  const climb = z * 4 * Math.PI / 2.3 - part * 4 * Math.PI, rag = .08 * Math.sin(climb + 1.3 * Math.sin(x * 3)) + .05 * Math.sin(climb * 2 + x * 6);
  const foot = .6 + .4 * ease(0, .35, z + .08 * wob(x)), low = .04 + .04 * Math.sin(x * 7 + 1) + .02 * wob(x * 1.7);
  return h * (1 - ease(1.55, 2.05, z + rag)) * (1 - ease(.82, 1.08, Math.abs(x) + rag)) * foot * ease(low - .05, low + .09, z);
};
