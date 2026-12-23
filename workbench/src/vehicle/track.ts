/** Suspension test course: one lane along +Z with labelled features on an open field. */
import * as THREE from 'three';

export const LANE = 4;                         // half width of the lane (m)
export const LENGTH = 250;
export const FEATURES = [
  { name: 'Alternating bumps · 12 cm', z: 24 }, { name: 'Washboard · 5 cm', z: 58 }, { name: 'Kerb · 15 cm', z: 84 },
  { name: 'Side slope · 14°', z: 95 }, { name: 'Potholes · 12 cm', z: 134 }, { name: 'Hump · 0.7 m', z: 158 }, { name: 'Rough ground', z: 212 },
];
const cosBump = (d: number, half: number) => (Math.abs(d) >= half ? 0 : 0.5 + 0.5 * Math.cos((Math.PI * d) / half));
const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

export function height(x: number, z: number): number {
  if (z < 18 || z > LENGTH || Math.abs(x) > LANE + 1) return 0;
  const edge = 1 - smooth(LANE - 0.5, LANE + 1, Math.abs(x));
  let y = 0;
  for (let i = 0; i < 6; i++) {                                              // one side at a time
    const side = i % 2 ? -1 : 1;
    y += 0.12 * cosBump(z - (26 + i * 3.4), 0.7) * smooth(0, 0.3, x * side);
  }
  if (z > 58 && z < 74) y += 0.025 * (1 - Math.cos((2 * Math.PI * (z - 58)) / 0.8));
  y += 0.15 * smooth(84, 84.05, z) * (1 - smooth(89, 89.05, z));
  y += Math.tan(THREE.MathUtils.degToRad(14)) * (x + LANE) * smooth(92, 106, z) * (1 - smooth(116, 132, z));
  for (const [px, pz] of [[1, 135], [-1, 139], [1, 143], [-0.9, 146], [0.9, 146]]) y -= 0.12 * cosBump(Math.hypot(x - px, z - pz), 0.9);
  y += 0.7 * cosBump(z - 161, 5);
  if (z > 210) {
    const r = Math.sin(x * 1.7 + z * 0.9) * 0.5 + Math.sin(x * 0.8 - z * 1.63 + 1) * 0.35 + Math.sin(z * 2.9 + x * 2.3) * 0.15;
    y += 0.1 * (r + 0.6) * smooth(210, 216, z) * (1 - smooth(LENGTH - 8, LENGTH, z));
  }
  return y * edge;
}

export function buildTrack(): THREE.Group {
  const g = new THREE.Group();
  const dirt = new THREE.MeshStandardMaterial({ color: 0x9a8a70, roughness: 1, vertexColors: true });
  const w = 2 * LANE + 2, nx = 80, nz = (LENGTH - 18) * 10;
  const geo = new THREE.PlaneGeometry(w, LENGTH - 18, nx, nz).rotateX(-Math.PI / 2).translate(0, 0, (LENGTH + 18) / 2);
  const p = geo.attributes.position, c = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), z = p.getZ(i), h = height(x, z);
    p.setY(i, h + 0.004);
    const mark = Math.floor(z) % 2 ? 0.93 : 1, k = (0.86 + Math.max(-0.2, Math.min(0.25, h * 0.9))) * mark;
    c.set([k, k, k], i * 3);
  }
  geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
  geo.computeVertexNormals();
  const lane = new THREE.Mesh(geo, dirt);
  lane.receiveShadow = lane.castShadow = true;
    // The field would cover the potholes: leave the lane open.
  const holes = new THREE.Shape([[-250, -350], [250, -350], [250, 350], [-250, 350]].map(([x, y]) => new THREE.Vector2(x, y)));
  holes.holes.push(new THREE.Path([[-w / 2, 18], [w / 2, 18], [w / 2, LENGTH], [-w / 2, LENGTH]].map(([x, y]) => new THREE.Vector2(x, y))));
  const field = new THREE.Mesh(new THREE.ShapeGeometry(holes).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x857860, roughness: 1, side: THREE.BackSide }));
  field.position.y = -0.002;
  field.receiveShadow = true;
  const n = field.geometry.attributes.normal;
  for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, -1, 0);                   // BackSide flips it to +Y
  const grid = new THREE.GridHelper(400, 80, 0x6f644f, 0x776b56);
  grid.position.y = 0.001;
  const cones = new THREE.InstancedMesh(new THREE.ConeGeometry(0.15, 0.5, 12).translate(0, 0.25, 0), new THREE.MeshStandardMaterial({ color: 0xd8571c }), 8);
  for (let i = 0; i < 8; i++) cones.setMatrixAt(i, new THREE.Matrix4().makeTranslation(-18, 0, 10 + i * 15));   // slalom beside the lane
  cones.castShadow = true;
  g.add(lane, field, grid, cones);
  return g;
}
