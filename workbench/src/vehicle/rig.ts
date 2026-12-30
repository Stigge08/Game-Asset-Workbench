/**
 * Poses a vehicle package from its manifest (asset contract section 10): suspension kinematics,
 * links, joints and secondary motion. Nothing here knows physics: give it wheel travel, steering and
 * the body's acceleration, from any engine. A game can copy this file as its reference player.
 *
 * Frame: glTF axes, +X left, +Y up, +Z forward. Every bone rests with root axes unless noted.
 */
import * as THREE from 'three';

export interface WheelDef {
  name: string; wheel: string; upright: string; armLower: string; armUpper: string;
  /** Suspension type `strut`: the carriage that slides straight up and down, and which way this wheel steers. */
  carrier?: string; steerSign?: 1 | -1;
  side: 1 | -1; steer: boolean; drive: boolean; handbrake: boolean; centre: [number, number, number]; radius: number; width: number;
  /** Rubber that can lose its air or come off: bones of the round and the flat tyre, one of them at scale 1, and the radii without air and without rubber. */
  tyre?: string; flat?: string; flatRadius?: number; rimRadius?: number;
}
export interface Secondary { bones: string[]; weights?: number[]; kind: 'whip' | 'mount' | 'hang'; hz: number; damping: number; leverM: number; maxDeg: number; maxRollDeg?: number }
export interface Joint { bone: string; axis: [number, number, number]; minDeg: number; maxDeg: number; kind: string; continuous?: boolean }
export interface Tuning {
  massKg: number; cogUp: number; unsprungKgPerWheel: number; rideHz: number; dampingBump: number; dampingRebound: number;
  tyreStiffness: number; friction: number; driveForceN: number; powerW: number; brakeG: number; engineBrakeG: number; topSpeed: number;
}
export interface VehicleDef {
  body: string; wheelbase: number; track: number; wheels: WheelDef[];
  suspension: {
    type?: string; bump: number; droop: number; steerMaxDeg: number;
    /** `strut` only: how far the wheels are pulled up in the water. */
    retract?: number;
    kinematics: { travel: number[]; lateral: number[]; camberDeg: number[]; lowerDeg: number[]; upperDeg: number[] };
    steering: { rack?: string; armM?: number; wheel: string; wheelRatio: number };
  };
  links: { bone: string; target: string; stretch?: boolean }[];
  propshafts: { bone: string; ratio: number }[];
  joints: Joint[]; secondary: Secondary[]; tuning: Tuning;
  seats: { name: string; node: string; door: string | null; entry: string | null }[];
}

export interface WheelState { travel: number; steer: number; spin: number }

const rad = THREE.MathUtils.degToRad;
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);

interface Rest { bone: THREE.Object3D; pos: THREE.Vector3; quat: THREE.Quaternion }
interface Swing { def: Secondary; rests: Rest[]; pitch: number; roll: number; vp: number; vr: number; at: THREE.Vector3 }

export class VehicleRig {
  private rest = new Map<string, Rest>();
  private links: { r: Rest; target: THREE.Object3D; dir: THREE.Vector3; len: number; stretch: boolean }[] = [];
  readonly swings: Swing[] = [];
  /** Scales how far every secondary part moves; 1 = as authored. */
  sway = 1;
  readonly jointAngles = new Map<string, number>();

  constructor(readonly root: THREE.Object3D, readonly def: VehicleDef) {
    root.updateMatrixWorld(true);
    const inv = root.matrixWorld.clone().invert();
    const at = (o: THREE.Object3D) => o.getWorldPosition(new THREE.Vector3()).applyMatrix4(inv);
    for (const l of def.links) {
      const r = this.get(l.bone), target = this.get(l.target).bone;
      const d = r.bone.parent!.worldToLocal(target.getWorldPosition(new THREE.Vector3())).sub(r.pos);
      this.links.push({ r, target, len: d.length(), dir: d.normalize(), stretch: !!l.stretch });
    }
    for (const s of def.secondary) {
      const rests = s.bones.map((b) => this.get(b));
      this.swings.push({ def: s, rests, pitch: 0, roll: 0, vp: 0, vr: 0, at: at(rests[0].bone) });
    }
  }

  private get(name: string): Rest {
    let r = this.rest.get(name);
    if (!r) {
      const bone = this.root.getObjectByName(name);
      if (!bone) throw new Error(`vehicle bone '${name}' is missing`);
      this.rest.set(name, r = { bone, pos: bone.position.clone(), quat: bone.quaternion.clone() });
    }
    return r;
  }

  /** Interpolate one kinematics column at a wheel travel (metres, bump +). */
  private kin(col: 'lateral' | 'camberDeg' | 'lowerDeg' | 'upperDeg', t: number): number {
    const k = this.def.suspension.kinematics, n = k.travel.length;
    const f = THREE.MathUtils.clamp(((t - k.travel[0]) / (k.travel[n - 1] - k.travel[0])) * (n - 1), 0, n - 1);
    const i = Math.min(n - 2, Math.floor(f));
    return k[col][i] + (k[col][i + 1] - k[col][i]) * (f - i);
  }

  /** Suspension, steering, wheels, drive line and links. steer is the road wheel angle in radians, + = left. */
  pose(wheels: WheelState[], steer: number) {
    const s = this.def.suspension, q = new THREE.Quaternion();
    this.def.wheels.forEach((w, i) => {
      const st = wheels[i];
      if (w.carrier) {                                    // strut: straight up and down
        const c = this.get(w.carrier);
        c.bone.position.y = c.pos.y + THREE.MathUtils.clamp(st.travel, -s.droop, s.retract ?? s.bump);
        this.get(w.upright).bone.quaternion.setFromAxisAngle(Y, st.steer * (w.steerSign ?? 1));
        this.get(w.wheel).bone.quaternion.setFromAxisAngle(X, st.spin);
        return;
      }
      const t = THREE.MathUtils.clamp(st.travel, -s.droop, s.bump);
      const up = this.get(w.upright);
      up.bone.position.set(up.pos.x + w.side * this.kin('lateral', t), up.pos.y + t, up.pos.z);
      up.bone.quaternion.setFromAxisAngle(Z, w.side * rad(this.kin('camberDeg', t))).multiply(q.setFromAxisAngle(Y, st.steer));
      this.get(w.armLower).bone.quaternion.setFromAxisAngle(Z, w.side * rad(this.kin('lowerDeg', t)));
      this.get(w.armUpper).bone.quaternion.setFromAxisAngle(Z, w.side * rad(this.kin('upperDeg', t)));
      this.get(w.wheel).bone.quaternion.setFromAxisAngle(X, st.spin);
    });
    if (s.steering.rack) {
      const rack = this.get(s.steering.rack);
      // The steer arms point backward, so a left turn pushes the rack to the right.
      rack.bone.position.x = rack.pos.x - s.steering.armM! * Math.sin(steer);
    }
    this.setJoint(s.steering.wheel, THREE.MathUtils.radToDeg(steer) * s.steering.wheelRatio);
    const spin = (wheels[0].spin + wheels[1].spin) / 2, spinR = (wheels[2].spin + wheels[3].spin) / 2;
    this.def.propshafts?.forEach((p, i) => {
      const r = this.get(p.bone);                       // +Y runs along the shaft
      r.bone.quaternion.copy(r.quat).multiply(q.setFromAxisAngle(Y, (i ? spinR : spin) * p.ratio));
    });
    this.poseLinks();
  }

  /** Aim the rods and rams whose ends moved. */
  poseLinks() {
    const q = new THREE.Quaternion();
    this.get(this.def.body).bone.updateWorldMatrix(true, true);
    const v = new THREE.Vector3();
    for (const l of this.links) {
      l.r.bone.parent!.worldToLocal(l.target.getWorldPosition(v)).sub(l.r.pos);
      const len = v.length();
      l.r.bone.quaternion.copy(q.setFromUnitVectors(l.dir, v.divideScalar(len))).multiply(l.r.quat);
      if (l.stretch) l.r.bone.scale.y = len / l.len;
    }
  }

  /** Turn a door, the hood, the turret, … to an angle in degrees, inside its limits. */
  setJoint(bone: string, deg: number) {
    const j = this.def.joints.find((x) => x.bone === bone);
    if (!j) return;
    const a = j.continuous ? deg : THREE.MathUtils.clamp(deg, j.minDeg, j.maxDeg);
    this.jointAngles.set(bone, a);
    const r = this.get(bone);
    r.bone.quaternion.copy(r.quat).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...j.axis), rad(a)));
  }

  /**
   * Secondary motion: damped pendulums driven by the specific force at each part.
   * force(p) returns acceleration minus gravity at a root-space point, in root axes; at rest (0, 9.81, 0).
   * whip and mount parts are springy stalks that lag behind the body; hang parts swing under their pivot.
   */
  updateSecondary(dt: number, force: (p: THREE.Vector3, out: THREE.Vector3) => THREE.Vector3) {
    const f = new THREE.Vector3();
    const n = Math.max(1, Math.ceil(dt * 240)), h = dt / n;
    for (const s of this.swings) {
      const w = 2 * Math.PI * s.def.hz, lim = rad(s.def.maxDeg), limR = rad(s.def.maxRollDeg ?? s.def.maxDeg), sg = s.def.kind === 'hang' ? 1 : -1;
      force(s.at, f);
      for (let i = 0; i < n; i++) {
        // +pitch (about +X) moves the top forward; +roll (about +Z) moves the top to the right.
        s.vp += (-w * w * s.pitch - 2 * s.def.damping * w * s.vp + (sg * f.z) / s.def.leverM) * h;
        s.vr += (-w * w * s.roll - 2 * s.def.damping * w * s.vr - (sg * f.x) / s.def.leverM) * h;
        s.pitch += s.vp * h;
        s.roll += s.vr * h;
        // Soft stop: past the limit the part loses its speed instead of jumping back.
        if (Math.abs(s.pitch) > lim) { s.pitch = Math.sign(s.pitch) * lim; s.vp *= -0.2; }
        if (Math.abs(s.roll) > limR) { s.roll = Math.sign(s.roll) * limR; s.vr *= -0.2; }
      }
    }
    // Several modes may share bones (the antenna): add their angles, then write each bone once.
    const sum = new Map<Rest, [number, number]>();
    for (const s of this.swings) s.rests.forEach((r, i) => {
      const a = sum.get(r) ?? [0, 0], k = (s.def.weights?.[i] ?? 1) * this.sway;
      a[0] += s.pitch * k;
      a[1] += s.roll * k;
      sum.set(r, a);
    });
    const e = new THREE.Euler();
    for (const [r, [p, o]] of sum) r.bone.quaternion.setFromEuler(e.set(p, 0, o)).multiply(r.quat);
  }

  resetSecondary() { for (const s of this.swings) s.pitch = s.roll = s.vp = s.vr = 0; }
}
