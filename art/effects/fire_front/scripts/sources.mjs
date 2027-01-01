/** A piece of a fire line in dry grass from the side: tufts that flare up one after another along its whole width. */
export default (spec, rnd) => {
  const n = 30, kinds = [.5, 1.05, .6, 1.2, .5, .8, .7, 1.15, .45], tufts = Array.from({ length: n }, (_, k) => ({
    x: -2.5 + 5 * (k + .2 + .6 * rnd()) / n, y: (rnd() - .5) * .7, r: .07 + .09 * rnd(), tall: kinds[k % 9] * (.8 + .3 * rnd()), beat: .45 + .5 * rnd(), phase: rnd() * 6.28, slow: 1.3 + rnd(), turn: rnd() * 6.28 }));
  return (t) => tufts.map((o) => { const on = .62 + .3 * Math.sin(t * 6.28 / o.beat + o.phase) + .3 * Math.sin(t * 6.28 / o.slow + o.turn), end = Math.min(1, .45 + .8 * (2.5 - Math.abs(o.x)));
    return { x: o.x + .07 * Math.sin(t * 2.3 + o.turn), y: o.y, z: .04, r: o.r, flat: .7, fuel: Math.max(0, o.tall * on * end), up: .8 + 1.6 * o.tall, heat: .25, patch: .06, bare: .3 }; });
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** The ends burn away in rags instead of a straight fade, and the foot sinks into the grass. The rags climb twice per loop, so the loop closes. */
const wob = (x) => Math.sin(x * 7.3 + 1) * .4 + Math.sin(x * 17.9 + 2.2 * Math.sin(x * 3.1)) * .35 + Math.sin(x * 43.7 + 3 * Math.sin(x * 5.3)) * .25;
export const shape = (h, x, z, part) => {
  const side = Math.sign(x), climb = z * 2 * Math.PI / 2.5 - part * 4 * Math.PI, rag = .14 * Math.sin(climb + side) + .09 * Math.sin(climb * 2 + 1.3 * side) + .05 * Math.sin(x * 9 + 2 * climb);
  const end = ease(0, .7, 2.45 - Math.abs(x) + rag * ease(0, .5, z) - .08), low = .10 + .10 * Math.sin(x * 2.9 + 1.2 * Math.sin(x * 1.7)) + .05 * wob(x * 1.9 + 4), foot = .5 + .5 * ease(0, .55, z + .15 * wob(x)), blade = ease(low - .10, low + .20, z);
  return Math.max(0, h - (1 - end) * .7 - .8 * ease(1.55, 2.25, z)) * end ** .5 * foot * blade;
};
