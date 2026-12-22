import * as THREE from 'three';

/**
 * A held stand-in for a settled ragdoll. The workbench has no physics, so it takes the first pose of
 * `src` and throws the limbs loose (seeded, so runs repeat). This lets you judge the blend into a
 * clip that starts from a ragdoll (blendIn, asset contract §6). Returns a one-frame clip.
 */
export function ragdollStandIn(src: THREE.AnimationClip, seed: number, name = `ragdoll_standin_${src.name}`): THREE.AnimationClip {
  let r = seed;
  const rnd = () => ((r = (r * 16807) % 2147483647) / 2147483647) * 2 - 1;
  const loose = /upperarm|lowerarm|thigh|calf|head|neck|spine|hand/;
  const tracks = src.tracks.map((tr) => {
    const n = tr.getValueSize();
    const v = Array.from(tr.values.slice(0, n));
    if (tr instanceof THREE.QuaternionKeyframeTrack && loose.test(tr.name)) {
      const q = new THREE.Quaternion().fromArray(v);
      const amt = /head|neck|spine/.test(tr.name) ? 0.18 : 0.35;               // radians
      q.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(rnd() * amt, rnd() * amt, rnd() * amt))).toArray(v);
    }
    const T = tr.constructor as new (n: string, t: number[], v: number[]) => THREE.KeyframeTrack;
    return new T(tr.name, [0], v);
  });
  return new THREE.AnimationClip(name, 1, tracks);
}
