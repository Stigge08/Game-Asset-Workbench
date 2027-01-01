/** Thick black smoke from a burning wreck, with the fire showing at its foot. */
export default (spec, rnd) => {
  const n = 26, pools = Array.from({ length: n }, (_, k) => { const a = k * 2.4, d = .8 * Math.sqrt((k + .3) / n); return { x: Math.cos(a) * d, y: k % 5 < 2 && k < 14 ? -.55 - .35 * rnd() : Math.sin(a) * d * .85, burns: k % 5 < 2 && k < 14, r: k % 5 < 2 ? .2 + .1 * rnd() : .12 + .11 * rnd(), tall: .7 + .5 * rnd(), beat: .7 + .6 * rnd(), phase: rnd() * 6.28, slow: 1.5 + rnd(), turn: rnd() * 6.28 }; });
  return (t) => pools.map((o) => { const on = .6 + .35 * Math.sin(t * 6.28 / o.beat + o.phase) + .3 * Math.sin(t * 6.28 / o.slow + o.turn);
    return { x: o.x + .1 * Math.sin(t * 1.7 + o.turn), y: o.y, z: .12, r: o.r, flat: .6, fuel: o.burns ? Math.max(.25, 1.2 * o.tall * on) : 0, up: 1.2 + 1.6 * o.tall * on, heat: .5, smoke: .5 + .9 * Math.max(0, on), patch: .08, bare: .3 }; });
};
const ease = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
/** Trims the sides to a ragged column that widens, and the top where the card ends. */
export const shape = (k, x, z, part, hot) => {
  const climb = z * 4 * Math.PI / 7 - part * 4 * Math.PI, lump = .25 * Math.sin(climb + 1.3 * Math.sin(x)) + .16 * Math.sin(climb * 2 + x * 2) + .1 * Math.sin(x * 4 + climb);
  if (hot) k *= 1 - ease(1.3, 2.3, z + .5 * lump);      // flames stay at the foot
  return k * (1 - ease(5.2, 6.6, z + 1.9 * lump)) * (1 - ease(-.5, .4, Math.abs(x) + .8 * lump - Math.min(3, 1.0 + .42 * z))) * ease(-.1, .15, z + .15 * lump);
};
