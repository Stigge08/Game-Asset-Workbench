/**
 * From the game's blocks to the nodes of building.village, by table.json. Reference for the game: `house` and `block` are its own
 * (shared/houses.js), and `place` is spot(house, block).
 */
import * as THREE from 'three';

export interface Entry { node: string; at: number[]; turn: number | null; when?: 'end' | 'along' | 'inside' | 'left' | 'right' | 'deep'; looks?: string[]; scaleY?: 'h' | 'h/steps' }
export interface Table { blocks: Record<string, Entry[]>; steps: { riser: number; choices: number[]; switchAt: number[] }; looks: { names: string[] } }
export interface House { w: number; d: number; m: number }
export interface Block { kind: string; i: number; j: number; s: number; h: number }

const CELL = 3, Y = new THREE.Vector3(0, 1, 0);
/** Every node that draws a block, with its matrix in the house's frame. */
export function nodesOf(table: Table, house: House, b: Block, place: number[]): { node: string; at: THREE.Matrix4 }[] {
  const east = b.i + (b.s < 2 ? 1 : 0), south = b.j + (b.s === 0 || b.s === 3 ? 1 : 0);                       // the grid point a corner stands on
  const ew = east === 0 || east === house.w, ns = south === 0 || south === house.d;
  const is = {
    end: ew && ns, along: ew !== ns, inside: !ew && !ns, deep: b.h > 1.5,
    left: b.s === 0 ? b.i === 0 : b.i === house.w - 1, right: b.s === 0 ? b.i === house.w - 1 : b.i === 0,
  };
  const side = ns ? (south ? 0 : 2) : east ? 1 : 3, own = new THREE.Matrix4().makeRotationAxis(Y, b.s * Math.PI / 2).setPosition(place[0], place[1], place[2]);
  return table.blocks[b.kind].filter((e) => (!e.when || is[e.when]) && (!e.looks || e.looks.includes(table.looks.names[house.m]))).map((e) => {
    let node = e.node, tall = 1; const { riser, choices, switchAt } = table.steps;
    if (e.scaleY === 'h') tall = b.h;
    if (e.scaleY === 'h/steps') { const n = choices[switchAt.filter((q) => b.h / riser > q).length]; node = node.replace('*', String(n)); tall = b.h / (n * riser); }
    const turn = e.turn === null ? (side - b.s) * 90 : e.turn, m = new THREE.Matrix4().makeRotationAxis(Y, turn * Math.PI / 180).setPosition(e.at[0], e.at[1], e.at[2]).scale(new THREE.Vector3(1, tall, 1));
    return { node, at: m.premultiply(own) };
  });
}

/** spot() of the game's shared/houses.js, for the test houses here. */
export function spot(h: House, b: Block & { f: number }): number[] {
  const x = (b.i + .5) * CELL - h.w * 1.5, z = (b.j + .5) * CELL - h.d * 1.5, y = b.f * 3, quarter = (a: number, c: number) => (b.s === 0 ? [a, c] : b.s === 1 ? [c, -a] : b.s === 2 ? [-a, -c] : [-c, a]);
  if (b.kind === 'ridge') return [x, y + h.d * 1.05, 0];
  if (b.kind === 'roof') { const [a, c] = quarter(0, -b.h * 1.5); return [x + a, y + b.h * 1.05, z + c]; }
  if (b.kind.startsWith('gable')) { const col = Math.floor(b.h), [a, c] = quarter((col + .5) * 1.5 - h.d * 1.5, 0); return [x + a, y + (b.h - col) * 8 * 1.05, c]; }
  return [x, y, z];
}
