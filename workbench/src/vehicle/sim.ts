/**
 * Small drive simulation for judging a vehicle in the workbench: one rigid body on four real
 * quarter-car corners (spring, damper, bump stops, unsprung wheel, tyre spring) with a friction-circle
 * tyre. It stands in for the game's physics and ships in no package.
 */
import * as THREE from 'three';
import type { Tuning, VehicleDef, WheelState } from './rig';

export interface Input { throttle: number; brake: number; steer: number; handbrake: boolean }
interface Corner extends WheelState {
  mount: THREE.Vector3; y: number; vy: number; load: number; omega: number; drive: boolean; steers: boolean; hand: boolean; radius: number; grip: number; anchor: THREE.Vector3 | null;
}
const G = 9.81, STEP = 1 / 480;
/** Points of the body that can touch the ground (left, up, fwd from the root): bumpers, sills, roof, turret. */
const HULL = [[1, 0.6, 2.5], [1, 0.6, -2.5], [1.05, 1.3, 2.2], [1.05, 1.3, -2.3], [0.9, 1.95, 0.35], [0.9, 1.95, -1.25], [0.5, 2.37, -0.1]]
  .flatMap(([x, y, z]) => [new THREE.Vector3(x, y, z), new THREE.Vector3(-x, y, z)]);
const v3 = () => new THREE.Vector3();

export class VehicleSim {
  readonly pos = v3(); readonly quat = new THREE.Quaternion(); readonly vel = v3(); readonly omega = v3();
  readonly wheels: Corner[];
  tune: Tuning;
  steer = 0; speed = 0; wasReverse = false;
  /** Largest values since the last call to peaks(). */
  private pk = { rollDeg: 0, pitchDeg: 0, travelMin: 0, travelMax: 0, airborne: 0 };
  private acc = 0; private lastVel = v3(); private lastOmega = v3();
  private linAcc = v3(); private angAcc = v3();
  private inertia: THREE.Vector3;
  private safe = { x: 0, z: 0, yaw: 0 };

  constructor(readonly def: VehicleDef, private ground: (x: number, z: number) => number) {
    this.tune = { ...def.tuning };
    this.wheels = def.wheels.map((w) => ({
      mount: new THREE.Vector3(w.centre[0], w.centre[1] - this.tune.cogUp, w.centre[2]), travel: 0, steer: 0, spin: 0, y: 0, vy: 0, load: 0, omega: 0,
      radius: w.radius, grip: 1, drive: w.drive, steers: w.steer, hand: w.handbrake, anchor: null,
    }));
    const m = this.tune.massKg, [a, h, l] = [2.1, 1.4, 4.9];
    this.inertia = new THREE.Vector3((m / 12) * (h * h + l * l), (m / 12) * (a * a + l * l), (m / 12) * (a * a + h * h));
    this.reset(0, 0, 0);
  }

  reset(x: number, z: number, yaw: number) {
    // Stand on the local ground: heights under the four wheels give the slope and the height.
    const flat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);
    const p = this.wheels.map((w) => { const v = w.mount.clone().applyQuaternion(flat); v.x += x; v.z += z; v.y = this.contact(v.x, v.z, yaw, w.radius) - this.def.wheels[0].radius; return v; });
    const left = v3().addVectors(p[0], p[2]).sub(p[1]).sub(p[3]).normalize(), ahead = v3().addVectors(p[0], p[1]).sub(p[2]).sub(p[3]).normalize();
    const up = v3().crossVectors(ahead, left).normalize();
    ahead.crossVectors(left, up).normalize();
    this.quat.setFromRotationMatrix(new THREE.Matrix4().makeBasis(left, up, ahead));
    this.pos.set(x, p.reduce((s, v) => s + v.y, 0) / 4, z).addScaledVector(up, this.tune.cogUp);
    for (const v of [this.vel, this.omega, this.lastVel, this.lastOmega, this.linAcc, this.angAcc]) v.set(0, 0, 0);
    this.steer = this.acc = 0;
    for (const w of this.wheels) {
      const at = w.mount.clone().applyQuaternion(this.quat).add(this.pos);
      Object.assign(w, { travel: 0, steer: 0, spin: 0, omega: 0, load: 0, y: at.y, vy: 0, anchor: null });
    }
  }

  private get sprung() { return this.tune.massKg / 4 - this.tune.unsprungKgPerWheel; }

  /** Height of a wheel centre resting on the ground: the tyre circle rolled over the profile, so a
   * kerb lifts it early and a narrow hole does not swallow it. */
  private contact(x: number, z: number, yaw: number, r: number): number {
    const s = Math.sin(yaw), c = Math.cos(yaw);
    let best = -1e9;
    for (let i = -4; i <= 4; i++) {
      const d = (i / 4) * r * 0.92;
      best = Math.max(best, this.ground(x + s * d, z + c * d) + Math.sqrt(r * r - d * d));
    }
    return best;
  }

  update(dt: number, input: Input) {
    this.acc = Math.min(this.acc + dt, 0.1);
    while (this.acc >= STEP) { this.step(input); this.acc -= STEP; }
    // Last resort: never leave the truck in a state it cannot come back from.
    if (![this.pos.x, this.pos.y, this.pos.z, this.vel.length(), this.omega.length(), this.quat.w].every(Number.isFinite)) this.reset(this.safe.x, this.safe.z, this.safe.yaw);
    else {
      const f = v3().set(0, 0, 1).applyQuaternion(this.quat);
      this.safe = { x: this.pos.x, z: this.pos.z, yaw: Math.atan2(f.x, f.z) };
    }
  }

  private step(input: Input) {
    const T = this.tune, dt = STEP, q = this.quat, m = T.massKg;
    const up = v3().set(0, 1, 0).applyQuaternion(q), fwd = v3().set(0, 0, 1).applyQuaternion(q);
    this.speed = this.vel.dot(fwd);
    const ms = this.sprung, wn = 2 * Math.PI * T.rideHz, k = ms * wn * wn, sag = (ms * G) / k, cc = 2 * Math.sqrt(k * ms);
    const { bump, droop, steerMaxDeg } = this.def.suspension;
    // Steering slows down and shrinks with speed.
    const lim = THREE.MathUtils.degToRad(steerMaxDeg) / (1 + (this.speed / 17) ** 2);
    const want = input.steer * lim, rate = 1.9 * dt;
    this.steer += THREE.MathUtils.clamp(want - this.steer, -rate, rate);

    const F = v3().set(0, -(m - 4 * T.unsprungKgPerWheel) * G, 0), M = v3();
    const arm = v3(), f = v3(), pv = v3(), wf = v3(), ws = v3(), yaw = Math.atan2(fwd.x, fwd.z);
    const driven = this.wheels.filter((w) => w.drive).length;
    const engine = input.throttle * Math.min(T.driveForceN, T.powerW / Math.max(3, Math.abs(this.speed)))
      * Math.max(0, 1 - (Math.abs(this.speed) / (this.speed * input.throttle < 0 ? 99 : input.throttle < 0 ? 6 : T.topSpeed)) ** 4);
    for (const w of this.wheels) {
      arm.copy(w.mount).applyQuaternion(q);
      const px = this.pos.x + arm.x + up.x * w.travel, pz = this.pos.z + arm.z + up.z * w.travel;
      const restY = this.pos.y + arm.y;
      pv.crossVectors(this.omega, arm).add(this.vel);
      if (up.y < 0.4) {                                   // on its side: the wheels hang, the body takes the ground
        w.travel = -droop; w.y = restY - droop * up.y; w.vy = pv.y; w.load = 0; w.anchor = null;
        continue;
      }
      // A wheel cannot leave its suspension: past the end of its travel it moves with the body.
      const low = restY - (droop + 0.03) * up.y, high = restY + (bump + 0.05) * up.y;
      if (w.y < low) { w.y = low; w.vy = Math.max(w.vy, pv.y); } else if (w.y > high) { w.y = high; w.vy = Math.min(w.vy, pv.y); }
      w.travel = (w.y - restY) / up.y;
      const td = (w.vy - pv.y) / up.y;
      // Spring from its static sag; a damper that gives way to sharp bumps and resists a fast kick back; progressive stops at both ends.
      let fs = k * (w.travel + sag) + cc * (td > 0 ? T.dampingBump : T.dampingRebound) * td * (td > 0 ? 1 / (1 + td * 0.35) : 1 + Math.min(1.2, 2.2 * Math.max(0, -td - 0.25)));
      const over = w.travel - bump * 0.7, under = w.travel + droop * 0.92;
      // The bump stop swallows a landing: it pushes back with only a fraction of the force it took to squash it.
      if (over > 0) fs += (k * 3 * over + 2.5e7 * over * over) * (0.12 + 0.88 * THREE.MathUtils.smoothstep(td, -0.25, 0.05)) + 9000 * Math.max(0, td);
      if (under < 0) fs += k * 14 * under + 4000 * Math.min(0, td);
      // Tyre: a stiff spring on the rolled profile; it can only push.
      const gy = this.contact(px, pz, yaw + w.steer, w.radius);
      const sink = ((m / 4) * G) / T.tyreStiffness;
      // Squashed flat in a hard landing (over 2.5 cm past its rest shape), it springs back with little force:
      // the dampers cannot help there, because the suspension is already on its stops.
      const d = gy - w.y, flat = Math.max(0, d - 0.025);
      const back = 1 - 0.85 * THREE.MathUtils.smoothstep(w.vy, 0, 0.3);
      const load = Math.max(0, T.tyreStiffness * (d - flat + flat * back + sink) - (d > 0 ? 2600 : 900) * w.vy);
      w.load = load;
      w.vy += ((load - fs * up.y) / T.unsprungKgPerWheel - G) * dt;
      w.y += w.vy * dt;
      f.copy(up).multiplyScalar(fs);
      F.add(f); M.add(v3().crossVectors(arm, f));

      const ack = w.steers && Math.abs(this.steer) > 1e-4
        ? Math.atan(1 / (1 / Math.tan(this.steer) - w.mount.x / this.def.wheelbase)) : 0;                    // inner wheel turns more
      w.steer = ack;
      wf.set(Math.sin(yaw + ack), 0, Math.cos(yaw + ack)); ws.set(wf.z, 0, -wf.x);
      const c = v3().copy(arm); c.y = w.y - w.radius - this.pos.y;                                              // contact patch from the centre of mass
      pv.crossVectors(this.omega, c).add(this.vel);
      const vf = pv.dot(wf), vs = pv.dot(ws), cap = T.friction * w.grip * load;
      const locked = input.handbrake && w.hand;
      let fx = (engine / driven) - Math.tanh(vf * 3) * (load * 0.018 + 0.45 * vf * vf / 4);
      fx -= Math.tanh(vf * 3) * (locked ? cap : input.brake * T.brakeG * load);
      // Off the throttle the engine holds the truck back.
      if (input.throttle === 0) fx -= Math.tanh(vf * 1.5) * T.engineBrakeG * load;
      // Rear tyres are stiffer and grip a little more than the front, so the truck runs wide instead of swinging its tail.
      let fy = -cap * (w.steers ? 1 : 1.05) * Math.sin(1.3 * Math.atan((w.steers ? 7 : 14) * Math.atan2(vs, Math.max(2, Math.abs(vf)))));
      // Parked: each tyre holds its spot on the ground, as far as its grip allows.
      if (input.throttle === 0 && load > 0 && this.vel.length() < 0.35 && this.omega.length() < 0.3) {
        const at = v3().copy(this.pos).add(c);
        w.anchor ??= at.clone();
        const hold = at.sub(w.anchor), kh = 150000, ch = 15000;
        fx = -kh * hold.dot(wf) - ch * vf;
        fy = -kh * hold.dot(ws) - ch * vs;
        if (Math.hypot(fx, fy) > cap) w.anchor = null;
      } else w.anchor = null;
      const tot = Math.hypot(fx, fy);
      if (tot > cap && tot > 0) { fx *= cap / tot; fy *= cap / tot; }
      f.copy(wf).multiplyScalar(fx).addScaledVector(ws, fy);
      // Slopes push sideways through the contact normal.
      const e = 0.25, sx = (this.ground(px + e, pz) - this.ground(px - e, pz)) / (2 * e), sz = (this.ground(px, pz + e) - this.ground(px, pz - e)) / (2 * e);
      f.x -= load * THREE.MathUtils.clamp(sx, -0.5, 0.5); f.z -= load * THREE.MathUtils.clamp(sz, -0.5, 0.5);
      F.add(f); M.add(v3().crossVectors(c, f));
      const target = locked ? 0 : vf / w.radius;
      w.omega += (target - w.omega) * Math.min(1, dt * (load > 100 ? 60 : 0.6));
      w.spin = (w.spin + w.omega * dt) % (Math.PI * 2 * 390);
      if (load <= 0) this.pk.airborne += dt / 4;
      this.pk.travelMin = Math.min(this.pk.travelMin, w.travel);
      this.pk.travelMax = Math.max(this.pk.travelMax, w.travel);
    }
    // Light stability control: nudges the turn rate towards what the steering asks for and the grip allows. Off with the handbrake.
    if (!input.handbrake && this.speed > 4) {
      const most = (0.85 * T.friction * G) / this.speed, grounded = this.wheels.filter((w) => w.load > 0).length / 4;
      const turn = THREE.MathUtils.clamp((this.speed * Math.tan(this.steer)) / this.def.wheelbase, -most, most);
      M.y += grounded * THREE.MathUtils.clamp(30000 * (turn - this.omega.y), -8000, 8000);
    }
    // Body against the ground, for rollovers and hard bottoming.
    for (const h of HULL) {
      arm.set(h.x, h.y - T.cogUp, h.z).applyQuaternion(q);
      const deep = this.ground(this.pos.x + arm.x, this.pos.z + arm.z) - (this.pos.y + arm.y);
      if (deep <= 0) continue;
      pv.crossVectors(this.omega, arm).add(this.vel);
      const n = Math.max(0, 160000 * Math.min(deep, 0.5) - 14000 * pv.y), slip = Math.hypot(pv.x, pv.z);
      f.set((-pv.x / Math.max(slip, 0.3)) * 0.5 * n, n, (-pv.z / Math.max(slip, 0.3)) * 0.5 * n);
      F.add(f); M.add(v3().crossVectors(arm, f));
    }
    // The wheels carry their own weight and inertia vertically; sideways the whole vehicle moves as one.
    this.vel.x += (F.x * dt) / m; this.vel.z += (F.z * dt) / m;
    this.vel.y += (F.y * dt) / (m - 4 * T.unsprungKgPerWheel);
    const qi = q.clone().invert(), wl = this.omega.clone().applyQuaternion(qi), ml = M.applyQuaternion(qi);
    const I = this.inertia, gy = v3().crossVectors(wl, v3().copy(wl).multiply(I));
    wl.add(ml.sub(gy).divide(I).multiplyScalar(dt)).multiplyScalar(1 - 0.05 * dt);
    this.omega.copy(wl).applyQuaternion(q);
    this.pos.addScaledVector(this.vel, dt);
    const a = this.omega.length();
    if (a > 1e-9) q.premultiply(new THREE.Quaternion().setFromAxisAngle(this.omega.clone().divideScalar(a), a * dt)).normalize();
    // Smoothed accelerations for the secondary motion.
    const s = Math.min(1, dt * 90);
    this.linAcc.lerp(v3().copy(this.vel).sub(this.lastVel).divideScalar(dt), s); this.lastVel.copy(this.vel);
    this.angAcc.lerp(v3().copy(this.omega).sub(this.lastOmega).divideScalar(dt), s); this.lastOmega.copy(this.omega);
    const { roll, pitch } = this.attitude();
    if (Math.abs(roll) > Math.abs(this.pk.rollDeg)) this.pk.rollDeg = roll;
    if (Math.abs(pitch) > Math.abs(this.pk.pitchDeg)) this.pk.pitchDeg = pitch;
  }

  /** Degrees against the horizon. roll + = leaning right, pitch + = nose down. */
  attitude() {
    const l = v3().set(1, 0, 0).applyQuaternion(this.quat), f = v3().set(0, 0, 1).applyQuaternion(this.quat);
    return { roll: THREE.MathUtils.radToDeg(Math.asin(l.y)), pitch: -THREE.MathUtils.radToDeg(Math.asin(f.y)) };
  }

  /** Acceleration minus gravity at a root-space point, in body axes (the rig's secondary motion input). */
  specificForce = (p: THREE.Vector3, out: THREE.Vector3): THREE.Vector3 => {
    const r = v3().set(p.x, p.y - this.tune.cogUp, p.z).applyQuaternion(this.quat);
    out.copy(this.linAcc).add(v3().crossVectors(this.angAcc, r)).add(v3().crossVectors(this.omega, v3().crossVectors(this.omega, r)));
    out.y += G;
    return out.applyQuaternion(this.quat.clone().invert());
  };

  /** Place the vehicle's root (ground, wheelbase centre) from the body. */
  apply(root: THREE.Object3D) {
    root.quaternion.copy(this.quat);
    root.position.set(0, -this.tune.cogUp, 0).applyQuaternion(this.quat).add(this.pos);
  }

  peaks() { const p = { ...this.pk }; this.pk = { rollDeg: 0, pitchDeg: 0, travelMin: 0, travelMax: 0, airborne: 0 }; return p; }
}
