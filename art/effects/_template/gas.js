// Gas on the graphics card: burning fuel, hot air and smoke in a box of cells, solved with WebGPU and looked at along +Y.
// Runs in a headless browser started by gas.mjs. x is right, y is depth, z is up; lengths in metres, times in seconds.
const job = await (await fetch('/job.json')).json(), S = job.sim, [nx, ny, nz] = S.cells, H = S.cell, MAXSRC = 96;
const say = (m) => fetch('/log', { method: 'POST', body: String(m) });
const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
const dev = await adapter.requestDevice({ requiredLimits: { maxStorageBufferBindingSize: Math.min(adapter.limits.maxStorageBufferBindingSize, 2 ** 30), maxBufferSize: Math.min(adapter.limits.maxBufferSize, 2 ** 30) } });
dev.addEventListener('uncapturederror', (e) => say('GPU ' + e.error.message)); dev.lost.then((e) => say('LOST ' + e.message));
const SB = GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC | GPUBufferUsage.COPY_DST;
const tex = () => dev.createTexture({ size: [nx, ny, nz], dimension: '3d', format: 'rgba16float', usage: GPUTextureUsage.STORAGE_BINDING | GPUTextureUsage.TEXTURE_BINDING }).createView();
const buf = (n, usage = SB) => dev.createBuffer({ size: n, usage });
const U = buf(144, GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST), SRC = buf(MAXSRC * 64), P = buf(nx * ny * nz * 4), D = buf(nx * ny * nz * 4);
const samp = dev.createSampler({ magFilter: 'linear', minFilter: 'linear' });
const COMMON = /* wgsl */`
struct Params { n: vec4u, dt: f32, time: f32, h: f32, buoy: f32, vort: f32, burn: f32, cool: f32, expand: f32, drag: f32, turb: f32, turbSize: f32, smoke: f32, smokeFade: f32, edge: f32, heat: f32, sources: f32, soot: f32, tLow: f32, tHigh: f32, smokeThick: f32, tMax: f32, seed: f32, wide: f32, tall: f32, ground: f32, omega: f32, a: f32, b: f32, weight: f32, stir: f32, blend: f32, pad1: f32 };
@group(0) @binding(0) var<uniform> u: Params;
fn inside(p: vec3i) -> bool { return all(p >= vec3i(0)) && all(p < vec3i(u.n.xyz)); }
fn at(p: vec3i) -> u32 { return u32(p.x) + u.n.x * (u32(p.y) + u.n.y * u32(p.z)); }
fn rnd(p: vec3f) -> f32 { let q = fract(p * vec3f(.1031, .11369, .13787)); let r = q + dot(q, q.yzx + 19.19); return fract((r.x + r.y) * r.z); }
fn noise(p: vec3f) -> f32 { let i = floor(p); let f = fract(p); let w = f * f * (3. - 2. * f);
  return mix(mix(mix(rnd(i), rnd(i + vec3f(1,0,0)), w.x), mix(rnd(i + vec3f(0,1,0)), rnd(i + vec3f(1,1,0)), w.x), w.y), mix(mix(rnd(i + vec3f(0,0,1)), rnd(i + vec3f(1,0,1)), w.x), mix(rnd(i + vec3f(0,1,1)), rnd(i + vec3f(1,1,1)), w.x), w.y), w.z); }
`;
const T3 = (b, n) => `@group(0) @binding(${b}) var ${n}: texture_3d<f32>;`, W3 = (b, n) => `@group(0) @binding(${b}) var ${n}: texture_storage_3d<rgba16float, write>;`, SM = (b) => `@group(0) @binding(${b}) var s: sampler;`;
const MAIN = '@compute @workgroup_size(8,4,8) fn main(@builtin(global_invocation_id) g: vec3u) { let i = vec3i(g); if (any(g >= u.n.xyz)) { return; }';
const BACK = `let p = vec3f(g) + .5; let N = vec3f(u.n.xyz); let k = u.dt / u.h; let v0 = textureLoad(V, i, 0).xyz; let mid = textureSampleLevel(V, s, (p - .5 * k * v0) / N, 0.).xyz; let b = p - k * mid;`;
const code = {
  // carry everything along: first a plain step back, then a correction that keeps the fine detail
  carry: T3(1, 'V') + T3(2, 'Q') + W3(3, 'V1') + W3(4, 'Q1') + SM(5) + MAIN + BACK + `
    let out = any(b < vec3f(0.)) || any(b > N); textureStore(V1, i, textureSampleLevel(V, s, b / N, 0.) * select(1., .6, out)); textureStore(Q1, i, select(textureSampleLevel(Q, s, b / N, 0.), vec4f(0.), out)); }`,
  correct: T3(1, 'V') + T3(2, 'Q') + T3(3, 'V1') + T3(4, 'Q1') + W3(5, 'V2') + W3(6, 'Q2') + SM(7) + MAIN + BACK + `
    let f = p + k * mid; var v = textureLoad(V1, i, 0); var q = textureLoad(Q1, i, 0);
    if (all(b > vec3f(1.)) && all(b < N - 1.) && all(f > vec3f(1.)) && all(f < N - 1.)) {
      let c = vec3i(floor(b - .5)); var vl = vec4f(1e9); var vh = -vl; var ql = vl; var qh = -vl;
      for (var z = 0; z < 2; z++) { for (var y = 0; y < 2; y++) { for (var x = 0; x < 2; x++) { let o = c + vec3i(x, y, z); let a = textureLoad(V, o, 0); let e = textureLoad(Q, o, 0); vl = min(vl, a); vh = max(vh, a); ql = min(ql, e); qh = max(qh, e); } } }
      v = clamp(v + .5 * (textureLoad(V, i, 0) - textureSampleLevel(V1, s, f / N, 0.)), vl, vh); q = clamp(q + .5 * (textureLoad(Q, i, 0) - textureSampleLevel(Q1, s, f / N, 0.)), ql, qh);
    }
    textureStore(V2, i, v); textureStore(Q2, i, q); }`,
  curl: T3(1, 'V') + W3(2, 'C') + MAIN + `
    let m = vec3i(u.n.xyz) - 1; let x = textureLoad(V, min(i + vec3i(1,0,0), m), 0).xyz - textureLoad(V, max(i - vec3i(1,0,0), vec3i(0)), 0).xyz; let y = textureLoad(V, min(i + vec3i(0,1,0), m), 0).xyz - textureLoad(V, max(i - vec3i(0,1,0), vec3i(0)), 0).xyz; let z = textureLoad(V, min(i + vec3i(0,0,1), m), 0).xyz - textureLoad(V, max(i - vec3i(0,0,1), vec3i(0)), 0).xyz;
    let w = vec3f(y.z - z.y, z.x - x.z, x.y - y.x) / (2. * u.h); textureStore(C, i, vec4f(w, length(w))); }`,
  // Q: fuel left, heat, smoke, how fast it burns now
  burn: T3(1, 'V') + T3(2, 'Q') + T3(3, 'C') + W3(4, 'V1') + W3(5, 'Q1') + `struct Source { p: vec4f, s: vec4f, m: vec4f, v: vec4f }; @group(0) @binding(6) var<storage, read> src: array<Source>;` + MAIN + `
    var v = textureLoad(V, i, 0).xyz; var q = max(textureLoad(Q, i, 0), vec4f(0.)); let m = vec3i(u.n.xyz) - 1; let x = vec3f((f32(i.x) + .5) - f32(u.n.x) * .5, (f32(i.y) + .5) - f32(u.n.y) * .5, f32(i.z) + .5) * u.h;
    // fuel burns from the outside in, where it has air
    let d = min(q.x, u.dt * u.burn * (u.edge + (1. - u.edge) * 4. * q.x * (1. - min(q.x, 1.)))); q.x -= d; q.y = min(q.y + d * u.heat, u.tMax); q.z += d * u.smoke; q.w = d / u.dt;
    if (u.blend > 0.) { let z = (textureLoad(Q, min(i + vec3i(1,0,0), m), 0).z + textureLoad(Q, max(i - vec3i(1,0,0), vec3i(0)), 0).z + textureLoad(Q, min(i + vec3i(0,1,0), m), 0).z + textureLoad(Q, max(i - vec3i(0,1,0), vec3i(0)), 0).z + textureLoad(Q, min(i + vec3i(0,0,1), m), 0).z + textureLoad(Q, max(i - vec3i(0,0,1), vec3i(0)), 0).z) / 6.; q.z = mix(q.z, z, min(.8, u.dt * u.blend)); }      // small lumps of smoke melt together
    let t = q.y / u.tMax; q.y = max(0., q.y - u.dt * u.cool * (t * t * t * u.tMax + .15 * q.y)); q.z = max(0., q.z * exp(-u.dt * u.smokeFade) - u.dt * f32(u.n.w) * .001 * smoothstep(.35, .85, x.z / u.tall));      // thin parts go first, more of it higher up
    let c = textureLoad(C, i, 0); let g1 = vec3f(textureLoad(C, min(i + vec3i(1,0,0), m), 0).w - textureLoad(C, max(i - vec3i(1,0,0), vec3i(0)), 0).w, textureLoad(C, min(i + vec3i(0,1,0), m), 0).w - textureLoad(C, max(i - vec3i(0,1,0), vec3i(0)), 0).w, textureLoad(C, min(i + vec3i(0,0,1), m), 0).w - textureLoad(C, max(i - vec3i(0,0,1), vec3i(0)), 0).w);
    v += u.dt * (vec3f(0., 0., u.buoy * q.y - u.weight * q.z) + u.vort * u.h * cross(g1 / (length(g1) + 1e-3), c.xyz));
    // uneven air that keeps changing, without wind of its own
    let a = x / u.turbSize; let w = u.time * 1.7 + u.seed; v += u.dt * u.turb * mix(1., min(1., q.y + q.x), u.stir) * vec3f(sin(a.y * 1.9 + w) + cos(a.z * 2.3 - w * 1.3) + .6 * sin(a.z * 5.1 + a.y * 3. + w * 2.1), sin(a.z * 2.1 + w * 1.1) + cos(a.x * 1.7 + w * .8) + .6 * cos(a.x * 4.7 - w * 1.9), .5 * (sin(a.x * 2.2 - w) + cos(a.y * 2.6 + w * 1.2)));
    // a little thickness in the air, or the cells split into stripes
    let near = (textureLoad(V, min(i + vec3i(1,0,0), m), 0).xyz + textureLoad(V, max(i - vec3i(1,0,0), vec3i(0)), 0).xyz + textureLoad(V, min(i + vec3i(0,1,0), m), 0).xyz + textureLoad(V, max(i - vec3i(0,1,0), vec3i(0)), 0).xyz + textureLoad(V, min(i + vec3i(0,0,1), m), 0).xyz + textureLoad(V, max(i - vec3i(0,0,1), vec3i(0)), 0).xyz) / 6.; v += .35 * (near - textureLoad(V, i, 0).xyz);
    v *= exp(-u.dt * u.drag);
    for (var k = 0u; k < u32(u.sources); k++) { let o = src[k]; let r = (x - o.p.xyz) / (o.p.w * vec3f(1., 1., o.m.x)); let l = dot(r, r); if (l > 1.6) { continue; }
      let n = noise(vec3f(x.xy / o.m.y, x.z / o.m.y - u.time * 2.2) + f32(k) * 7.3) ; let on = clamp((1.25 - l) * 2., 0., 1.) * clamp((n - o.m.z) * 5., 0., 1.); if (on <= 0.) { continue; }
      q.x = max(q.x, o.s.x * on); q.y = max(q.y, o.s.z * on); q.z = max(q.z, o.s.w * on); v.z = mix(v.z, o.s.y, on * min(1., u.dt * 30.)); q.w += on * o.m.w;      // m.w: gas that swells, v: thrown sideways
      if (o.v.w > 0.) { let w = on * min(1., u.dt * 60.); v.x = mix(v.x, o.v.x, w); v.y = mix(v.y, o.v.y, w); } }
    // the last cells before the open sides and the top calm the flow, so nothing bounces back
    let e = min(min(f32(min(i.x, m.x - i.x)), f32(min(i.y, m.y - i.y))), f32(m.z - i.z)); let hold = clamp(e / 6., 0., 1.); q.x *= mix(.9, 1., hold); q.y *= mix(.93, 1., hold);
    if (i.z == 0) { v.z = max(v.z, 0.); }
    textureStore(V1, i, vec4f(clamp(v, vec3f(-30.), vec3f(30.)), 0.)); textureStore(Q1, i, q); }`,
  spread: T3(1, 'V') + T3(2, 'Q') + '@group(0) @binding(3) var<storage, read_write> D: array<f32>; fn vv(p: vec3i) -> vec3f { return textureLoad(V, clamp(p, vec3i(0), vec3i(u.n.xyz) - 1), 0).xyz; }' + MAIN + `
    let down = select(vv(i - vec3i(0,0,1)).z, -vv(i).z, i.z == 0); D[at(i)] = ((vv(i + vec3i(1,0,0)).x - vv(i - vec3i(1,0,0)).x + vv(i + vec3i(0,1,0)).y - vv(i - vec3i(0,1,0)).y + vv(i + vec3i(0,0,1)).z - down) * .5 / u.h - u.expand * textureLoad(Q, i, 0).w) * u.h * u.h; }`,
  press: ['red', 'black'].map((n, c) => `
    @compute @workgroup_size(8,4,8) fn ${n}(@builtin(global_invocation_id) g: vec3u) { let i = vec3i(i32(g.x) * 2 + ((i32(g.y) + i32(g.z) + ${c}) & 1), vec2i(g.yz)); if (!inside(i)) { return; } let c = P[at(i)];
      let s = pp(i + vec3i(1,0,0), c) + pp(i - vec3i(1,0,0), c) + pp(i + vec3i(0,1,0), c) + pp(i - vec3i(0,1,0), c) + pp(i + vec3i(0,0,1), c) + pp(i - vec3i(0,0,1), c); P[at(i)] = mix(c, (s - D[at(i)]) / 6., u.omega); }`).join('')
    .replace(/^/, '@group(0) @binding(1) var<storage, read_write> P: array<f32>; @group(0) @binding(2) var<storage, read_write> D: array<f32>; fn pp(p: vec3i, c: f32) -> f32 { if (p.z < 0) { return c; } if (!inside(p)) { return 0.; } return P[at(p)]; }'),
  push: T3(1, 'V') + W3(2, 'V1') + '@group(0) @binding(3) var<storage, read_write> P: array<f32>; fn pp(p: vec3i, c: f32) -> f32 { if (p.z < 0) { return c; } if (!inside(p)) { return 0.; } return P[at(p)]; }' + MAIN + `
    let c = P[at(i)]; textureStore(V1, i, vec4f(textureLoad(V, i, 0).xyz - vec3f(pp(i + vec3i(1,0,0), c) - pp(i - vec3i(1,0,0), c), pp(i + vec3i(0,1,0), c) - pp(i - vec3i(0,1,0), c), pp(i + vec3i(0,0,1), c) - pp(i - vec3i(0,0,1), c)) * .5 / u.h, 0.)); }`,
  // The picture: light given off along each line of sight (glow), and how much of it smoke and soot in front let through.
  // For smoke: light that reaches it from the right, the left and above, times its share of what is seen, and the cover.
  look: T3(1, 'Q') + SM(2) + '@group(0) @binding(3) var<storage, read_write> O: array<f32>; fn qq(p: vec3f) -> vec4f { return textureSampleLevel(Q, s, p / vec3f(u.n.xyz), 0.); }' + `
    fn shade(p: vec3f, d: vec3f) -> f32 { var q = p + d * 2.; var t = 0.; for (var k = 0; k < 220; k++) { if (any(q < vec3f(0.)) || any(q > vec3f(u.n.xyz))) { break; } t += qq(q).z * 3.; q += d * 3.; } let o = t * u.h * u.smokeThick; return .65 * exp(-o) + .35 * exp(-o * .22); }
    @compute @workgroup_size(8,8) fn main(@builtin(global_invocation_id) g: vec3u) { let W = u32(u.a); let R = u32(u.b); if (g.x >= W || g.y >= R) { return; }
      let x = ((f32(g.x) + .5) / u.a - .5) * u.wide / u.h + f32(u.n.x) * .5; let z = (u.tall * (1. - (f32(g.y) + .5) / u.b) - u.ground) / u.h; var glow = 0.; var l = vec3f(0.); var see = 1.; var clear = 1.;      // clear: what smoke alone lets through
     
      if (z > 0. && z < f32(u.n.z)) { let d = u.h / 3.; for (var y = 0u; y < u.n.y * 3u; y++) { let p = vec3f(x, (f32(y) + .5) / 3., z);      // three looks per cell, or thick smoke shows its slices
        let q = qq(p); let e = smoothstep(u.tLow, u.tHigh, q.y) * (.35 + .65 * q.y / u.tMax); glow += see * e * d; let w = 1. - exp(-q.z * u.smokeThick * d);
        if (w > .0003 && u.smokeThick > 0.) { l += clear * w * vec3f(shade(p, vec3f(1,0,0)), shade(p, vec3f(-1,0,0)), shade(p, vec3f(0,0,1))); } see *= exp(-e * u.soot * d) * (1. - w); clear *= 1. - w; } }
      let o = (g.y * W + g.x) * 5u; O[o] = glow; O[o + 1u] = l.x; O[o + 2u] = l.y; O[o + 3u] = l.z; O[o + 4u] = 1. - clear; }`,
};
const pipe = async (k, entryPoint = 'main') => { const module = dev.createShaderModule({ code: COMMON + code[k] }); const info = await module.getCompilationInfo(); for (const m of info.messages) if (m.type === 'error') await say(`${k}:${m.lineNum} ${m.message}`); return dev.createComputePipeline({ layout: 'auto', compute: { module, entryPoint } }); };
const PI = {}; for (const k of Object.keys(code)) if (k !== 'press') PI[k] = await pipe(k); PI.red = await pipe('press', 'red'); PI.black = await pipe('press', 'black');
const bind = (p, ...r) => dev.createBindGroup({ layout: PI[p].getBindGroupLayout(0), entries: [U, ...r].map((x, binding) => ({ binding, resource: x instanceof GPUBuffer ? { buffer: x } : x })) });
const V = [tex(), tex(), tex()], Q = [tex(), tex(), tex()], C = tex(), px = job.picture, OUT = buf(px[0] * px[1] * 20), READ = dev.createBuffer({ size: px[0] * px[1] * 20, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
const B = { carry: bind('carry', V[0], Q[0], V[1], Q[1], samp), correct: bind('correct', V[0], Q[0], V[1], Q[1], V[2], Q[2], samp), curl: bind('curl', V[2], C), burn: bind('burn', V[2], Q[2], C, V[1], Q[0], SRC), spread: bind('spread', V[1], Q[0], D), red: bind('red', P, D), black: bind('black', P, D), push: bind('push', V[1], V[0], P), look: bind('look', Q[0], samp, OUT) };
const set = (time, omega, dt, n) => { const A = S.ageing, w = A ? Math.min(1, Math.max(0, (time - A.from) / (A.to - A.from))) : 0, aged = (k) => (S[k] ?? 0) + ((A?.[k] ?? S[k] ?? 0) - (S[k] ?? 0)) * w, d = new ArrayBuffer(144), L = job.look; new Uint32Array(d, 0, 4).set([nx, ny, nz, Math.round((S.smokeThin ?? 0) * 1000)]); new Float32Array(d, 16).set([dt, time, H, S.buoyancy, aged('vorticity'), S.burn, S.cool, S.expand, S.drag, aged('turbulence'), aged('turbulenceSize'), S.smoke, S.smokeFade, S.edge, S.heat, n / 16, L.soot ?? 0, L.tLow ?? .2, L.tHigh ?? .6, L.smokeThick ?? 0, S.tMax, S.seed ?? 0, job.size[0], job.size[1], job.ground, omega, px[0], px[1], S.weight ?? 0, aged('stirHot'), aged('blend') / (H * H) * .01, 0]); dev.queue.writeBuffer(U, 0, d); };
let time = 0; const t0 = performance.now();
for (let f = 0; f < job.frames; f++) {
  for (const { dt, sources } of job.steps[f]) {
    time += dt; if (sources.length) dev.queue.writeBuffer(SRC, 0, new Float32Array(sources)); set(time, 1.7, dt, sources.length); const e = dev.createCommandEncoder(), c = e.beginComputePass();
    const run = (k, x = nx / 8, y = ny / 4, z = nz / 8) => { c.setPipeline(PI[k]); c.setBindGroup(0, B[k]); c.dispatchWorkgroups(Math.ceil(x), Math.ceil(y), Math.ceil(z)); };
    run('carry'); run('correct'); run('curl'); run('burn'); run('spread'); for (let k = 0; k < S.pressure; k++) { run('red', nx / 16 + .5); run('black', nx / 16 + .5); } run('push'); c.end(); dev.queue.submit([e.finish()]); await dev.queue.onSubmittedWorkDone();
  }
  if (f >= job.warmup) {
    const e = dev.createCommandEncoder(), c = e.beginComputePass(); c.setPipeline(PI.look); c.setBindGroup(0, B.look); c.dispatchWorkgroups(Math.ceil(px[0] / 8), Math.ceil(px[1] / 8)); c.end(); e.copyBufferToBuffer(OUT, 0, READ, 0, READ.size); dev.queue.submit([e.finish()]);
    await READ.mapAsync(GPUMapMode.READ); await fetch('/frame', { method: 'POST', body: READ.getMappedRange().slice(0) }); READ.unmap();
  }
  if (f % 20 === 0) say(`frame ${f} of ${job.frames}, ${((performance.now() - t0) / 1000).toFixed(1)} s`);
}
await fetch('/done', { method: 'POST' });
