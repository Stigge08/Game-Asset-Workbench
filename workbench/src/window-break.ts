/**
 * The burst of a breaking window, from window_break.json of building.village. Reference for the game: every place is worked out from the
 * time alone, so nothing is simulated or sent over the network, and one window is two draw calls (glass and wood) while it lasts.
 *
 *   const burst = new WindowBurst(list, { glass_bit: geometry, wood_bit: geometry }, glassMaterial, woodMaterial); scene.add(burst);
 *   burst.position / .quaternion as the window block; burst.at(secondsSinceItBroke, { outwards, floor })
 */
import * as THREE from 'three';

export interface Piece { node: string; at: number[]; turn: number; size: number[]; speed: number[]; axis: number[]; spin: number }
export interface WindowBreak { gravity: number; whole: string; broken: string; pieces: Piece[] }

const Z = new THREE.Vector3(0, 0, 1), FLAT = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);
/** Seconds a piece lies there before it is taken away, and how long it takes to shrink to nothing. */
export const LIES = 6, GOES = 0.5;

/** Where a piece is `t` seconds after the blow. `outwards`: broken from the room. `floor`: height it lands on, from the block's foot. */
export function piecePlace(p: Piece, i: number, t: number, gravity: number, outwards: boolean, floor: number, out: THREE.Matrix4) {
  const rest = floor + 0.006 + 0.0004 * (i % 12), up = p.speed[1], down = (up + Math.sqrt(up * up + 2 * gravity * Math.max(0, p.at[1] - rest))) / gravity, s = Math.min(t, down), start = new THREE.Quaternion().setFromAxisAngle(Z, p.turn);
  const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...p.axis).normalize(), p.spin * s).multiply(start), lie = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), p.turn + i * 2.4).multiply(FLAT);
  q.slerp(lie, THREE.MathUtils.smoothstep(t, down - 0.07, down)); const k = 1 - THREE.MathUtils.smoothstep(t, LIES, LIES + GOES);
  return out.compose(new THREE.Vector3(p.at[0] + p.speed[0] * s, Math.max(rest, p.at[1] + up * s - gravity / 2 * s * s), p.at[2] + (outwards ? -1 : 1) * p.speed[2] * s), q, new THREE.Vector3(...p.size).multiplyScalar(k));
}

export class WindowBurst extends THREE.Group {
  private sets: { mesh: THREE.InstancedMesh; pieces: { p: Piece; i: number }[] }[] = [];
  constructor(private list: WindowBreak, shapes: Record<string, THREE.BufferGeometry>, glass: THREE.Material, wood: THREE.Material) {
    super();
    for (const [node, geometry] of Object.entries(shapes)) {
      const pieces = list.pieces.map((p, i) => ({ p, i })).filter((x) => x.p.node === node), mesh = new THREE.InstancedMesh(geometry, node.startsWith('glass') ? glass : wood, pieces.length);
      mesh.frustumCulled = false; mesh.castShadow = !node.startsWith('glass'); this.sets.push({ mesh, pieces }); this.add(mesh);
    }
    this.visible = false;
  }
  /** `t` below 0, or after the pieces are gone: nothing is drawn. */
  at(t: number, { outwards = false, floor = 0 } = {}) {
    this.visible = t >= 0 && t < LIES + GOES; if (!this.visible) return;
    const m = new THREE.Matrix4(); for (const { mesh, pieces } of this.sets) { pieces.forEach(({ p, i }, k) => mesh.setMatrixAt(k, piecePlace(p, i, t, this.list.gravity, outwards, floor, m))); mesh.instanceMatrix.needsUpdate = true; }
  }
}
