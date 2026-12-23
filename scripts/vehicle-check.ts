/**
 * Drive a vehicle package through the test course without a browser and check that it behaves:
 *
 *   npm run vehicle-check [-- <name>]
 *
 * Settles level, leans and dives within believable limits, uses its suspension travel without
 * living on the stops, never rolls over or produces NaN, and its links stay attached.
 */
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { VehicleRig, type VehicleDef } from '../workbench/src/vehicle/rig';
import { VehicleSim, type Input } from '../workbench/src/vehicle/sim';
import { height } from '../workbench/src/vehicle/track';

const name = process.argv[2] ?? 'patrol_generic';
const dir = `art/vehicles/${name}/export`;
const manifest = JSON.parse(readFileSync(`${dir}/manifest.json`, 'utf8'));
const def = manifest.vehicle as VehicleDef;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(`${dir}/${manifest.files.lods[0].file}`);
const objs = new Map(doc.getRoot().listNodes().map((n) => {
  const o = new THREE.Object3D();
  o.name = n.getName();
  o.position.fromArray(n.getTranslation()); o.quaternion.fromArray(n.getRotation()); o.scale.fromArray(n.getScale());
  return [n, o] as const;
}));
for (const [n, o] of objs) for (const c of n.listChildren()) o.add(objs.get(c)!);
const root = [...objs.values()].find((o) => o.name === 'root')!;
root.removeFromParent();
const rig = new VehicleRig(root, def), sim = new VehicleSim(def, height);

let failed = 0;
const check = (ok: boolean, what: string) => { if (!ok) failed++; console.log(`${ok ? '✓' : '✗'} ${what}`); };
const none: Input = { throttle: 0, brake: 0, steer: 0, handbrake: false };
const swing = () => ({ antenna: 0, shackle: 0 });
let sw = swing(), stretch = 0, damperMin = 9, damperMax = 0;
const v = new THREE.Vector3(), w = new THREE.Vector3();
function run(seconds: number, input: () => Input, until = () => false) {
  for (let t = 0; t < seconds && !until(); t += 1 / 60) {
    sim.update(1 / 60, input());
    sim.apply(root);
    rig.pose(sim.wheels, sim.steer);
    rig.updateSecondary(1 / 60, sim.specificForce);
    root.updateMatrixWorld(true);
    const d = THREE.MathUtils.radToDeg;
    sw.antenna = Math.max(sw.antenna, d(Math.hypot(rig.swings[0].pitch, rig.swings[0].roll)));
    const hang = rig.swings.find((s) => s.def.kind === 'hang')!;
    sw.shackle = Math.max(sw.shackle, d(Math.hypot(hang.pitch, hang.roll)));
    // Shafts and rods may change length a little (a real one plunges); the damper rod must stay in its tube.
    for (const l of def.links) {
      const now = root.getObjectByName(l.bone)!.getWorldPosition(v).distanceTo(root.getObjectByName(l.target)!.getWorldPosition(w));
      const k = now / (rest[l.bone] ??= now);
      if (/^(halfshaft|tie_rod)/.test(l.bone)) stretch = Math.max(stretch, Math.abs(k - 1));
      if (l.bone.startsWith('damper_body')) { damperMin = Math.min(damperMin, k); damperMax = Math.max(damperMax, k); }
    }
  }
}
const rest: Record<string, number> = {};
const report = (label: string) => {
  const p = sim.peaks();
  console.log(`  ${label.padEnd(26)} roll ${p.rollDeg.toFixed(1)}° pitch ${p.pitchDeg.toFixed(1)}° travel ${(p.travelMin * 100).toFixed(1)}..${(p.travelMax * 100).toFixed(1)} cm air ${p.airborne.toFixed(2)} s antenna ${sw.antenna.toFixed(0)}° shackle ${sw.shackle.toFixed(0)}°`);
  sw = swing();
  return p;
};
const hold = (kmh: number, steer = 0): (() => Input) => () => {
  const e = kmh / 3.6 - sim.speed;
  return { throttle: Math.max(0, Math.min(1, e * 0.8)), brake: Math.max(0, Math.min(1, -e * 0.3)), steer, handbrake: false };
};
/** Follow the lane centre. */
const lane = (kmh: number): (() => Input) => () => {
  const f = new THREE.Vector3(0, 0, 1).applyQuaternion(sim.quat);
  return { ...hold(kmh)(), steer: THREE.MathUtils.clamp(-sim.pos.x * 0.25 - Math.atan2(f.x, f.z) * 2, -1, 1) };
};

// Doors swing out: the handle ends up well outside the closed body side.
for (const j of def.joints.filter((x) => x.kind === 'door')) {
  const handle = root.getObjectByName(j.bone.replace('door_', 'handle_'))!, x = () => { root.updateMatrixWorld(true); return Math.abs(handle.getWorldPosition(v).x); };
  const shut = x();
  rig.setJoint(j.bone, Math.abs(j.minDeg) > j.maxDeg ? j.minDeg : j.maxDeg);
  const open = x();
  rig.setJoint(j.bone, 0);
  check(open > shut + 0.4, `${j.bone} opens outward (handle moves ${((open - shut) * 100).toFixed(0)} cm out)`);
}

sim.reset(-60, -100, 0); run(2, () => none);
let p = report('standing');
check(Math.abs(p.rollDeg) < 0.1 && Math.abs(p.pitchDeg) < 0.1 && Math.max(p.travelMax, -p.travelMin) < 0.004, 'stands level at its authored ride height');
run(9, () => ({ ...none, throttle: 1 })); p = report('full throttle'); const top = sim.speed * 3.6;
check(p.pitchDeg < -0.4 && p.pitchDeg > -4, `squats under power (reached ${top.toFixed(0)} km/h in 9 s)`);
run(6, () => ({ ...none, brake: 1 }), () => sim.speed < 0.2); p = report('full brake');
check(p.pitchDeg > 0.8 && p.pitchDeg < 5, 'dives under braking');
sim.reset(-60, -100, 0); run(6, hold(45)); sim.peaks(); sw = swing(); run(4, hold(45, 1)); p = report('hard left at 45 km/h');
check(p.rollDeg > 2 && p.rollDeg < 7, 'leans out of the corner by 2 to 7 degrees');
let worst = 0, upright = true, max = 0;
for (const [label, z, end, kmh] of [['alternating bumps', 14, 50, 20], ['washboard', 52, 78, 35], ['kerb', 78, 96, 15], ['side slope', 100, 130, 20],
  ['potholes', 137, 152, 20], ['hump', 158.5, 172, 35], ['rough ground', 211, 250, 25]] as const) {
  sim.reset(0, z - 8, 0); sim.vel.z = kmh / 3.6; sim.peaks(); sw = swing();
  run(20, lane(kmh), () => sim.pos.z > end);
  p = report(`${label} ${kmh} km/h`);
  worst = Math.max(worst, Math.abs(p.rollDeg)); max = Math.max(max, p.travelMax);
  upright &&= sim.pos.z > end && Math.abs(sim.attitude().roll) < 25 && Number.isFinite(sim.pos.y);
}
// Landings: one dip, then still. Counted from touchdown to the last visible movement.
for (const [label, kmh] of [['0.8 m drop', 0], ['jump at 50 km/h', 50]] as const) {
  sim.reset(kmh ? 0 : -60, kmh ? 148 : -60, 0);
  if (kmh) sim.vel.z = kmh / 3.6; else { sim.pos.y += 0.8; for (const c of sim.wheels) c.y += 0.68; }
  let air = 0, t = 0, down = -1, moving = 0, rise = 0;
  run(6, () => {
    t += 1 / 60;
    if (sim.wheels.every((c) => c.load <= 0)) { air += 1 / 60; if (kmh) down = -1; } else if (down < 0 && air > 0.15 && (!kmh || sim.pos.z > 164)) down = t;
    const h = sim.pos.y - sim.tune.cogUp - height(sim.pos.x, sim.pos.z);
    if (down >= 0) { if (Math.abs(h) > 0.012 || Math.abs(sim.attitude().pitch) > 0.5) moving = t; if (t > down + 0.2) rise = Math.max(rise, h); }
    return kmh ? hold(kmh)() : none;
  }, () => sim.pos.z > 205);                                                    // stop before the rough ground
  report(label);
  check(down >= 0 && moving > down && moving - down < 1.6 && rise < 0.14, `${label}: settles ${(moving - down).toFixed(2)} s after landing, rebounds ${(rise * 100).toFixed(0)} cm`);
}
// Turning circle at walking pace: distance across, centre of the outer front wheel.
sim.reset(-60, -60, 0); run(3, hold(9, 1)); { const xs: number[] = []; run(14, () => { xs.push(sim.pos.x); return hold(9, 1)(); });
  const d = Math.max(...xs) - Math.min(...xs) + def.track; console.log(`  turning circle at 9 km/h     ${d.toFixed(1)} m across`); check(d < 13, 'turns within 13 m'); }
sim.peaks(); check(upright, 'finishes every section upright');
check(max < def.suspension.bump + 0.015, `bump stops hold (largest compression ${(max * 100).toFixed(1)} cm of ${def.suspension.bump * 100})`);
// ---- found by the driving playtest: each of these failed once
const finite = () => [...sim.pos.toArray(), ...sim.quat.toArray(), ...sim.vel.toArray(), ...sim.wheels.map((c) => c.y)].every(Number.isFinite);
const bad: string[] = [];
for (let z = 6; z <= 248; z += 3) for (const x of [-3, 0, 3]) {
  sim.reset(x, z, z % 2 ? 0 : 1.2);
  for (let i = 0; i < 90 && finite(); i++) sim.update(1 / 60, none);
  if (!finite() || Math.abs(sim.attitude().roll) > 40) bad.push(`${x},${z}`);
}
check(!bad.length, `restarts safely anywhere on the course${bad.length ? ` (fails at ${bad.length} spots: ${bad.slice(0, 5).join(' ')} …)` : ''}`);
const broke: string[] = [], rolls: string[] = [];
for (const kmh of [30, 50, 70, 80, 90, 100]) for (const steer of [null, 0.6, -0.6]) {
  sim.reset(0, 88, 0); sim.vel.z = kmh / 3.6; sim.peaks();
  let t = 0;
  while (t < 6 && finite()) { t += 1 / 60; sim.update(1 / 60, steer === null || sim.pos.z < 104 ? lane(kmh)() : hold(kmh, steer)()); }
  if (!finite()) broke.push(`${kmh}${steer === null ? '' : steer > 0 ? ' left' : ' right'}`);
  if (steer === null) rolls.push(`${kmh}: ${Math.abs(sim.peaks().rollDeg).toFixed(0)}°`);
}
check(!broke.length, `side slope at any speed never breaks the simulation${broke.length ? ` (breaks at ${broke.join(', ')})` : ''}`);
console.log(`  side slope lean by speed    ${rolls.join('  ')}`);
const yawRate = () => THREE.MathUtils.radToDeg(sim.omega.y);
for (const [kmh, gas] of [[50, 1], [70, 1], [90, 1], [90, 0]] as const) {
  sim.reset(-150, -300, 0); sim.vel.z = kmh / 3.6; run(1.5, hold(kmh));
  const r: number[] = []; let slide = 0;
  for (let i = 0; i < 300; i++) {
    sim.update(1 / 60, { ...none, throttle: gas, steer: 1 });
    if (i >= 30) r.push(yawRate());
    const f = new THREE.Vector3(0, 0, 1).applyQuaternion(sim.quat);
    slide = Math.max(slide, Math.abs(THREE.MathUtils.radToDeg(Math.atan2(sim.vel.x * f.z - sim.vel.z * f.x, sim.vel.x * f.x + sim.vel.z * f.z))));
  }
  const lo = Math.min(...r), hi = Math.max(...r);
  check(lo > 0.55 * hi || lo > 14, `held turn from ${kmh} km/h${gas ? '' : ', off the throttle'} keeps turning (${lo.toFixed(0)} to ${hi.toFixed(0)}°/s, slides ${slide.toFixed(0)}°)`);
}
sim.reset(-60, -300, 0); sim.vel.z = 60 / 3.6; { const z = sim.pos.z; let t = 0; while (sim.speed > 0.3 && t < 120) { sim.update(1 / 60, none); t += 1 / 60; }
  check(sim.pos.z - z < 260, `coasts from 60 km/h to a stop in ${(sim.pos.z - z).toFixed(0)} m, ${t.toFixed(0)} s`); }
for (const handbrake of [false, true]) { sim.reset(0, 110, 0); for (let i = 0; i < 120; i++) sim.update(1 / 60, { ...none, handbrake }); const p0 = sim.pos.clone();
  for (let i = 0; i < 600; i++) sim.update(1 / 60, { ...none, handbrake });
  check(sim.pos.distanceTo(p0) < 0.05, `stands still on the side slope${handbrake ? ' with the handbrake' : ''} (moves ${(sim.pos.distanceTo(p0) * 100).toFixed(0)} cm in 10 s)`); }
sim.reset(-60, -300, 0); sim.vel.z = 50 / 3.6; run(1, hold(50)); { const y0 = Math.atan2(...(new THREE.Vector3(0, 0, 1).applyQuaternion(sim.quat).toArray().filter((_, i) => i !== 1) as [number, number])); let y = y0, turned = 0;
  for (let i = 0; i < 180; i++) { sim.update(1 / 60, { ...none, handbrake: true, steer: 1 }); const f = new THREE.Vector3(0, 0, 1).applyQuaternion(sim.quat), n = Math.atan2(f.x, f.z); turned += Math.atan2(Math.sin(n - y), Math.cos(n - y)); y = n; }
  check(turned > 1.4, `handbrake turn from 50 km/h still swings round (${THREE.MathUtils.radToDeg(turned).toFixed(0)}°)`); }
check(stretch < 0.09, `half shafts and tie rods change length by at most ${(stretch * 100).toFixed(1)} %`);
// The tube is 0.60 of the rest length and the rod 0.58: less than 0.60 bottoms out, more than 1.18 pulls apart.
check(damperMin > 0.62 && damperMax < 1.16, `damper rods stay in their tubes (${damperMin.toFixed(2)} to ${damperMax.toFixed(2)} of rest length)`);
process.exit(failed ? 1 : 0);
