/** Fire up the crown of a spruce: branches that catch and flare all the way up a narrow cone, so it licks upwards fast. */
export default (spec, rnd) => {
  const n = 46, twigs = Array.from({ length: n }, (_, k) => { const h = ((k + rnd()) / n) ** 1.15, side = k % 3, a = [.3, 2.5, 4.4][side] + (rnd() - .5) * 1.3, r = (1.15 - .95 * h) * (.6 + .4 * rnd());
    return { side, h, x: Math.cos(a) * r, y: Math.sin(a) * r, z: .1 + 4.2 * h, r: .10 + .13 * rnd() * (1.2 - h), tall: (.55 + .5 * rnd()) * (1.1 - .45 * h), beat: .5 + .6 * rnd(), phase: rnd() * 6.28, slow: 1.2 + 1.2 * rnd(), turn: rnd() * 6.28 }; });
  return (t) => twigs.map((o) => { const on = .5 + .4 * Math.sin(t * 6.28 / o.beat + o.phase) + .25 * Math.sin(t * 6.28 / o.slow + o.turn) + .55 * Math.sin(t * 4.3 - o.h * 5 + o.side * 2.1);
    return { x: o.x, y: o.y, z: o.z, r: o.r, flat: .6, fuel: Math.max(0, o.tall * on), up: 1.5 + 2 * o.tall, heat: .25, patch: .09, bare: .3 }; });
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** Top, foot and sides burn away in rags that climb twice per loop, so pieces can stand above one another without a seam. */
export const shape = (h, x, z, part) => {
  const climb = z * 2 * Math.PI / 3.5 - part * 4 * Math.PI, rag = .22 * Math.sin(climb + 1.3 * Math.sin(x * 2)) + .12 * Math.sin(climb * 2 + x * 4);
  return Math.max(0, h - .9 * ease(5.0, 6.5, z + rag) - .7 * (1 - ease(-.15, .75, z + .25 * Math.sin(x * 5 + 1) + .12 * Math.sin(x * 13))) - .9 * ease(-.35, .15, Math.abs(x) + rag * .3 - (1.65 - .15 * Math.max(0, z))));
};
