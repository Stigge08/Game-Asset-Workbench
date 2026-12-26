/**
 * Preview of a vehicle blowing up: swaps in its wreck package, eases it down to the resting pose from the manifest
 * and throws the loose parts (asset contract §10). The parts use a small box solver that is only good enough to check
 * masses, boxes and pivots; the game runs its own physics.
 */
import * as THREE from 'three';

type V3 = [number, number, number];
interface Pose { position: V3; quaternion: [number, number, number, number] }
export interface WreckRecord {
  of: string; settle: { whole: Pose; partsGone: Pose };
  loose: { bone: string; massKg: number; box: { centre: V3; size: V3; yawDeg: number } }[];
  effects: { name: string; at: V3 }[];
}
/** Helicopters have no wheelbase and track: a footprint of 3 by 2 m stands in for them. */
export interface WreckDef { wheelbase?: number; track?: number; bounds: { up: [number, number] } }

const G = 9.81;
export const STEP = 1 / 240;
const vec = () => new THREE.Vector3();

/** One loose part: a box moving about its centre of mass, and how its bone sits in that box. */
export class Part {
  readonly pos = vec(); readonly vel = vec(); readonly spin = vec(); readonly quat = new THREE.Quaternion();
  asleep = false;
  private still = 0;
  private readonly rest: { parent: THREE.Object3D; pos: THREE.Vector3; quat: THREE.Quaternion };
  private readonly boneFromBox: THREE.Matrix4;
  private readonly inertia: THREE.Vector3;
  private readonly corners: THREE.Vector3[];

  constructor(readonly bone: THREE.Object3D, root: THREE.Object3D, readonly def: WreckRecord['loose'][number], readonly order: number) {
    this.rest = { parent: bone.parent!, pos: bone.position.clone(), quat: bone.quaternion.clone() };
    const inRoot = root.matrixWorld.clone().invert().multiply(bone.matrixWorld), [w, h, l] = def.box.size, m = def.massKg / 12;
    // The box in root space: its centre is measured along the root's axes, its size along axes turned by yawDeg.
    const box = new THREE.Matrix4().makeRotationY(THREE.MathUtils.degToRad(def.box.yawDeg));
    box.setPosition(vec().setFromMatrixPosition(inRoot).add(vec().fromArray(def.box.centre)));
    this.boxInRoot = box;
    this.boneFromBox = box.clone().invert().multiply(inRoot);
    this.inertia = new THREE.Vector3(m * (h * h + l * l), m * (w * w + l * l), m * (w * w + h * h));
    this.corners = [-1, 1].flatMap((x) => [-1, 1].flatMap((y) => [-1, 1].map((z) => new THREE.Vector3((x * w) / 2, (y * h) / 2, (z * l) / 2))));
  }
  readonly boxInRoot: THREE.Matrix4;

  /** Start where the part hangs on the vehicle, thrown away from its middle. */
  launch(root: THREE.Object3D, carried: THREE.Vector3) {
    const at = root.matrixWorld.clone().multiply(this.boxInRoot), wheel = this.bone.name.startsWith('wheel');
    at.decompose(this.pos, this.quat, vec());
    const local = vec().setFromMatrixPosition(this.boxInRoot), side = Math.sign(local.x) || 1, turn = Math.sin(this.order * 2.4);
    const hood = this.bone.name === 'hood';
    this.vel.set(hood ? 0.8 * turn : side * (wheel ? 3.4 : 4.2 + turn), hood ? 7.5 : wheel ? 2.6 : 3.8 + turn, hood ? -1.2 : local.z * 0.7);
    this.spin.set(hood ? -4 : 1.6 * turn, 1.5 * turn, wheel ? -side * 2 : -side * (2.5 + turn));
    const facing = new THREE.Quaternion().setFromRotationMatrix(root.matrixWorld);
    this.vel.applyQuaternion(facing).add(carried);
    this.spin.applyQuaternion(facing);
    this.asleep = false;
    this.still = 0;
  }

  /** Change of spin (world) from an impulse at `arm`. */
  private turned(arm: THREE.Vector3, impulse: THREE.Vector3) {
    const inv = this.quat.clone().invert();
    return vec().crossVectors(arm, impulse).applyQuaternion(inv).divide(this.inertia).applyQuaternion(this.quat);
  }

  step(ground: (x: number, z: number) => number) {
    if (this.asleep) return;
    const mass = this.def.massKg, arm = vec(), v = vec(), n = vec(), t = vec();
    this.vel.y -= G * STEP;
    let deepest = 0;
    for (const c of this.corners) {
      arm.copy(c).applyQuaternion(this.quat);
      const x = this.pos.x + arm.x, z = this.pos.z + arm.z, deep = ground(x, z) - (this.pos.y + arm.y);
      if (deep <= 0) continue;
      deepest = Math.max(deepest, deep);
      n.set(ground(x - 0.05, z) - ground(x + 0.05, z), 0.1, ground(x, z - 0.05) - ground(x, z + 0.05)).normalize();
      v.crossVectors(this.spin, arm).add(this.vel);
      const into = v.dot(n);
      if (into >= 0) continue;
      const give = (d: THREE.Vector3) => 1 / mass + vec().crossVectors(this.turned(arm, d), arm).dot(d);
      const push = (-into * (into < -1 ? 1.2 : 1)) / give(n);
      this.hit(arm, n, push);
      t.crossVectors(this.spin, arm).add(this.vel).addScaledVector(n, -vec().crossVectors(this.spin, arm).add(this.vel).dot(n));
      const slide = t.length();
      if (slide > 1e-5) { t.divideScalar(slide); this.hit(arm, t, -Math.min(slide / give(t), 0.6 * push)); }
    }
    this.pos.addScaledVector(this.vel, STEP);
    this.pos.y += Math.max(0, deepest - 0.004) * 0.15;
    const w = this.spin.length();
    if (w > 1e-6) this.quat.premultiply(new THREE.Quaternion().setFromAxisAngle(v.copy(this.spin).divideScalar(w), w * STEP)).normalize();
    this.spin.multiplyScalar(1 - 0.4 * STEP);
    this.still = deepest > 0 && this.vel.lengthSq() < 0.02 && this.spin.lengthSq() < 0.05 ? this.still + STEP : 0;
    this.asleep = this.still > 0.4;
  }
  private hit(arm: THREE.Vector3, dir: THREE.Vector3, size: number) {
    const j = dir.clone().multiplyScalar(size);
    this.vel.addScaledVector(j, 1 / this.def.massKg);
    this.spin.add(this.turned(arm, j));
  }

  /** Put the bone where the box is, whatever its parent does. */
  pose() {
    const world = new THREE.Matrix4().compose(this.pos, this.quat, new THREE.Vector3(1, 1, 1)).multiply(this.boneFromBox);
    world.premultiply(this.rest.parent.matrixWorld.clone().invert()).decompose(this.bone.position, this.bone.quaternion, vec());
  }
  attach() { this.bone.position.copy(this.rest.pos); this.bone.quaternion.copy(this.rest.quat); }
}

export class WreckPreview {
  readonly root: THREE.Object3D;
  readonly parts: Part[];
  /** Where the vehicle's root would stand on the ground, before settling. */
  readonly pos = vec();
  active = false; speed = 0;
  private yaw = 0; private time = 0; private rest = 0; private thrown = false; private fall = 0.35;
  private readonly slide = vec(); private readonly from = { pos: vec(), quat: new THREE.Quaternion() };

  constructor(readonly scene: THREE.Object3D, readonly record: WreckRecord, readonly def: WreckDef, private ground: (x: number, z: number) => number) {
    this.root = scene.getObjectByName('root')!;
    scene.updateMatrixWorld(true);
    this.parts = record.loose.map((l, i) => {
      const bone = scene.getObjectByName(l.bone);
      if (!bone) throw new Error(`wreck: loose part '${l.bone}' has no bone`);
      return new Part(bone, this.root, l, i);
    });
    scene.visible = false;
  }

  /** Take over from the driving vehicle at its exact place and speed. */
  start(vehicle: THREE.Object3D, velocity: THREE.Vector3, throwParts: boolean) {
    const f = new THREE.Vector3(0, 0, 1).applyQuaternion(vehicle.quaternion);
    this.yaw = Math.atan2(f.x, f.z);
    this.from.pos.copy(vehicle.position); this.from.quat.copy(vehicle.quaternion);
    this.pos.copy(vehicle.position);
    this.slide.copy(velocity).setY(0);
    this.root.position.copy(vehicle.position); this.root.quaternion.copy(vehicle.quaternion);
    this.parts.forEach((p) => p.attach());
    this.root.updateMatrixWorld(true);
    this.time = this.rest = 0;
    this.thrown = throwParts;
    if (throwParts) this.parts.forEach((p) => p.launch(this.root, velocity));
    this.scene.visible = this.active = true;
    this.update(0);
  }
  stop() { this.scene.visible = this.active = false; this.parts.forEach((p) => p.attach()); }

  /** The ground plane under the vehicle: height and tilt from the four wheel positions. */
  private stand(quat: THREE.Quaternion) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), a = (this.def.wheelbase ?? 3) / 2, b = (this.def.track ?? 2) / 2;
    const p = [[b, a], [-b, a], [b, -a], [-b, -a]].map(([x, z]) => { const wx = this.pos.x + c * x + s * z, wz = this.pos.z - s * x + c * z; return new THREE.Vector3(wx, this.ground(wx, wz), wz); });
    const left = vec().addVectors(p[0], p[2]).sub(p[1]).sub(p[3]).normalize(), ahead = vec().addVectors(p[0], p[1]).sub(p[2]).sub(p[3]).normalize();
    const up = vec().crossVectors(ahead, left).normalize();
    ahead.crossVectors(left, up).normalize();
    quat.setFromRotationMatrix(new THREE.Matrix4().makeBasis(left, up, ahead));
    this.pos.y = p.reduce((h, v) => h + v.y, 0) / 4;
  }

  update(dt: number) {
    this.time += dt;
    this.speed = this.slide.length();
    if (this.speed > 0) { this.pos.addScaledVector(this.slide, dt); this.slide.multiplyScalar(Math.max(0, 1 - (5.5 * dt) / this.speed)); }
    const quat = new THREE.Quaternion(), pose = this.record.settle[this.thrown ? 'partsGone' : 'whole'];
    this.stand(quat);
    // Drop at about the speed of gravity, however high it was, then stay.
    this.fall = Math.max(0.35, Math.sqrt((2 * Math.max(0, this.from.pos.y - this.pos.y)) / G));
    const k = Math.min(1, (this.time / this.fall) ** 2), to = vec().fromArray(pose.position).applyQuaternion(quat).add(this.pos);
    quat.multiply(new THREE.Quaternion().fromArray(pose.quaternion));
    this.root.position.lerpVectors(this.from.pos, to, k).setX(to.x).setZ(to.z);
    this.root.quaternion.slerpQuaternions(this.from.quat, quat, k);
    this.root.updateMatrixWorld(true);
    if (!this.thrown) return;
    for (this.rest += dt; this.rest >= STEP; this.rest -= STEP) this.parts.forEach((p) => p.step(this.ground));
    this.parts.forEach((p) => p.pose());
    this.root.updateMatrixWorld(true);
  }
  get settled() { return this.time > this.fall + 0.05 && this.speed === 0 && (!this.thrown || this.parts.every((p) => p.asleep)); }
}
