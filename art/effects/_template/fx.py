"""Shared effect template: simulates fire and smoke in Blender and renders it to a flipbook that the game can light.

  blender -b --factory-startup --python art/effects/<name>/scripts/build.py -- <effect.json> [--preview] [--reuse-sim]

An effect's build.py does `from fx import *`, places its sources with blob() and calls finish(). The camera looks
along +Y at a square window of sizeMetres; x is right, z is up. Light is not baked in: three channels hold how much
light from the right, left and above reaches the viewer; the fourth is coverage. Heat has its own sheet. Writes to <effect>/source/ (gitignored).
"""
import glob, json, math, os, random, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
import bpy, openvdb
import numpy as np
import OpenImageIO as oiio

argv = sys.argv[sys.argv.index("--") + 1:]
SPEC_PATH = os.path.abspath(argv[0]); SPEC = json.load(open(SPEC_PATH))
PREVIEW, REUSE = "--preview" in argv, "--reuse-sim" in argv
OUT = os.path.join(os.path.dirname(SPEC_PATH), "source"); CACHE = os.path.join(OUT, "sim")
os.makedirs(OUT, exist_ok=True); os.chdir(OUT)                                  # the simulator drops a noise file in the current folder
COLS, ROWS, SIZE = SPEC["columns"], SPEC["rows"], SPEC["sizeMetres"]
FRAMES = COLS * ROWS
WARM, OVERLAP = SPEC.get("warmup", 0), SPEC.get("overlap", 0)      # a loop skips its start-up and blends its end into its start
STEP = SPEC.get("step", 1)                                    # simulated frames per shown frame
TOTAL = WARM + (FRAMES + OVERLAP) * STEP
ROOM = SPEC.get("simRoom", 1)                                   # simulated space against the frame: smoke spreads under the top of its space as under a ceiling
SPACE = SIZE * ROOM
RES = round(SPEC["simResolution"] * ROOM) // (2 if PREVIEW else 1)
PX = SPEC["framePixels"] // (2 if PREVIEW else 1)
# When each frame is shown. A blast is fast at first and its smoke lingers: after fastFrames the rate eases from fps down to fpsEnd.
STARTS = [0.0]
for i_ in range(FRAMES):
    late = (i_ - SPEC.get("fastFrames", FRAMES)) / max(FRAMES - SPEC.get("fastFrames", 0), 1)
    STARTS.append(STARTS[-1] + 1 / (SPEC["fps"] * (SPEC["fpsEnd"] / SPEC["fps"]) ** min(1, late * 1.6) if late > 0 and "fpsEnd" in SPEC else SPEC["fps"]))
t0 = time.time()
random.seed(SPEC.get("seed", 11))

sc = bpy.context.scene
for o_ in list(bpy.data.objects):
    bpy.data.objects.remove(o_)
sc.render.fps = SPEC["fps"] * STEP; sc.frame_start = 1; sc.frame_end = TOTAL
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, SPACE / 2 - SPEC["groundOffset"])); DOMAIN = bpy.context.object
DOMAIN.scale = (SPACE,) * 3
if REUSE:                                                     # changing any domain setting deletes the saved simulation, so leave it alone
    from types import SimpleNamespace
    D = SimpleNamespace()
else:
    m_ = DOMAIN.modifiers.new("f", "FLUID"); m_.fluid_type = "DOMAIN"; D = m_.domain_settings
D.domain_type = "GAS"; D.resolution_max = RES; D.cache_directory = CACHE; D.cache_type = "ALL"
D.cache_frame_start = 1; D.cache_frame_end = TOTAL; D.cache_data_format = "OPENVDB"
D.use_adaptive_timesteps = True; D.use_noise = True; D.noise_scale = 2; D.use_dissolve_smoke = True
for k_, v_ in SPEC["sim"].items():
    setattr(D, k_, v_)
for s_ in ("front", "back", "left", "right", "top"):
    setattr(D, f"use_collision_border_{s_}", False)
D.use_collision_border_bottom = True


def blob(x, y, z, r, vel, out, end, fuel, start=1, density=1.0):
    """A ball that gives off burning gas (fuel > 0) or plain smoke from frame `start` to `end`; `out` is speed along its surface normals."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(x, y, z)); o = bpy.context.object
    fm = o.modifiers.new("f", "FLUID"); fm.fluid_type = "FLOW"; f = fm.flow_settings
    f.flow_type = "BOTH" if fuel else "SMOKE"; f.flow_behavior = "INFLOW"; f.fuel_amount = fuel or 1; f.density = density
    f.temperature = 2.5 if fuel else .3; f.surface_distance = .5
    f.use_initial_velocity = True; f.velocity_normal = out; f.velocity_coord = vel
    if start > 1:
        f.use_inflow = False; f.keyframe_insert("use_inflow", frame=1)
    f.use_inflow = True; f.keyframe_insert("use_inflow", frame=start)
    f.use_inflow = False; f.keyframe_insert("use_inflow", frame=end)
    return o


def turbulence(strength, size, flow=0):
    """Uneven air that keeps a plume from standing still. Call it before the sources."""
    if not REUSE:
        bpy.ops.object.effector_add(type="TURBULENCE", location=(0, 0, 1)); f = bpy.context.object.field; f.strength = strength; f.size = size; f.flow = flow; f.seed = SPEC.get("seed", 11)


PUFFS = []


def spray(n, up, out, size, grow, life, density=.5, start=1, brightness=.95, drag=.25, spread=.1, strands=0):
    """Clouds of fine spray or dirt that are thrown up and fall back: soft balls on ballistic paths, for shapes gas cannot make.
    up and out are speeds (m/s), size (m), life (s) as (low, high); grow is how much a ball widens per second. Strands bundle them into spikes."""
    r = np.random.default_rng(len(PUFFS) + 50); a, vz, vr = r.random(n) * 2 * math.pi, up[0] + (up[1] - up[0]) * r.random(n) ** .8, r.uniform(*out, n)
    if strands:
        k = r.integers(0, strands, n); t = r.random(n) ** .6; a = (r.random(strands) * 2 * math.pi)[k] + r.normal(0, .05, n); top = r.uniform(.45, 1, strands)[k]
        vz = up[1] * top * (.25 + .75 * t); vr = r.uniform(*out, strands)[k] * (.25 + .75 * t); vz = vz * r.normal(1, .06, n); vr = vr + r.normal(0, .12, n)      # frayed, not a string of beads
    PUFFS.append(dict(x=r.normal(0, spread, n), vx=np.cos(a) * vr, depth=np.sin(a) * vr, vz=vz, size=r.uniform(*size, n), life=r.uniform(*life, n), grow=grow, density=density * r.uniform(.5, 1.2, n), start=start, light=brightness * r.uniform(.38, 1.1, n), drag=drag))


def draw_puffs(f, i):
    for d in PUFFS:
        t = STARTS[i] - (d["start"] - 1) / SPEC["fps"]                            # real time, so falling things fall at the right speed while the smoke lingers
        if t < 0:
            continue
        k = (1 - np.exp(-d["drag"] * t)) / d["drag"]; z = .04 + (d["vz"] + 9.81 / d["drag"]) * k - 9.81 / d["drag"] * t; x = d["x"] + d["vx"] * k
        s = d["size"] * (.35 + min(t * 6, .65)) + d["grow"] * t; o = d["density"] * np.clip((d["life"] - t) / (.35 * d["life"]), 0, 1) * np.clip(z / .12 + .5, 0, 1) * (d["size"] / s) ** .8
        half = np.percentile(abs(x), 80) + .1
        for q in np.argsort(-d["depth"]):                                         # far ones first
            if o[q] < .01:
                continue
            c, w, m = (x[q] + SIZE / 2) / SIZE * PX, (SIZE - SPEC["groundOffset"] - max(z[q], 0)) / SIZE * PX, s[q] / SIZE * PX
            a0, a1, b0, b1 = max(int(c - 2.2 * m), 0), min(int(c + 2.2 * m) + 2, PX), max(int(w - 2.2 * m), 0), min(int(w + 2.2 * m) + 2, PX)
            if a0 >= a1 or b0 >= b1:
                continue
            u, v = np.meshgrid((np.arange(a0, a1) - c) / m, (np.arange(b0, b1) - w) / m); g = (np.exp(-(u * u + v * v) * 1.3) * o[q]).astype(np.float32)[..., None]
            side = np.clip(x[q] / half, -1, 1) * .28; l = d["light"][q] * np.array([.62 + side, .62 - side, .74 + .2 * min(z[q] / 3, 1), .4])
            lit = np.clip(l + np.stack([u * .10, -u * .10, -v * .12, v * .06], -1), 0, 1); p = f[b0:b1, a0:a1]; p *= 1 - g; p[..., :4] += lit * g; p[..., 4:5] += g


DROPS = []


def drops(n, speed, steep, size, life, start=1, drag=.6, brightness=.9, jets=0):
    """Droplets or clods thrown from the origin that fall under gravity, drawn as short streaks over the smoke.
    With jets, drops leave in that many narrow strands that stretch and break up instead of an even spray.
    speed (m/s), steep (radians above the ground), size (m) and life (s) are (low, high)."""
    r = np.random.default_rng(len(DROPS) + 5); a, e, v = r.random(n) * 2 * math.pi, r.uniform(*steep, n), r.uniform(*speed, n)
    if jets:
        j = r.integers(0, jets, n); top = r.uniform(.55, 1, jets)[j]
        a = (r.random(jets) * 2 * math.pi)[j] + r.normal(0, .05, n); e = r.uniform(*steep, jets)[j] + r.normal(0, .035, n)
        v = speed[0] + (speed[1] * top - speed[0]) * r.random(n) ** .7
    DROPS.append(dict(vx=np.cos(a) * np.cos(e) * v, vz=np.sin(e) * v, size=np.exp(r.uniform(math.log(size[0]), math.log(size[1]), n)),
                      life=r.uniform(*life, n), x=r.normal(0, .12, n), start=start, drag=drag, light=brightness * r.uniform(.6, 1.1, n)))


def draw_drops(f, i):
    """Add the droplets of shown frame i to a rendered frame."""
    big = 3; cov = np.zeros((PX * big,) * 2, np.float32); lit = cov.copy(); px = SIZE / PX / big
    for d in DROPS:
        t1 = STARTS[i] - (d["start"] - 1) / SPEC["fps"]
        for t in np.linspace(max(t1 - min(.8 * (STARTS[i + 1] - STARTS[i]), .035), 0), max(t1, 0), 6):
            k = (1 - np.exp(-d["drag"] * t)) / d["drag"]; x = d["x"] + d["vx"] * k; z = .05 + (d["vz"] + 9.81 / d["drag"]) * k - 9.81 / d["drag"] * t
            on = (t1 > 0) & (z > 0) & (t < d["life"]); c = np.round((x + SIZE / 2) / px).astype(int); q = np.round((SIZE - SPEC["groundOffset"] - z) / px).astype(int)
            w = np.clip(d["size"] / px, .35, 6) * np.clip((d["life"] - t) / .15, 0, 1); n = np.ceil(w / 2).astype(int)
            for ox in range(-3, 4):
                for oy in range(-3, 4):
                    m = on & (np.hypot(ox, oy) <= np.maximum(w / 2, .5)) & (c + ox >= 0) & (c + ox < PX * big) & (q + oy >= 0) & (q + oy < PX * big)
                    v = np.minimum(w, 1)[m] * .5; np.maximum.at(cov, (q[m] + oy, c[m] + ox), v); np.maximum.at(lit, (q[m] + oy, c[m] + ox), v * d["light"][m])
    cov, lit = (g.reshape(PX, big, PX, big).mean((1, 3)) for g in (np.minimum(cov * 1.6, 1), np.minimum(lit * 1.6, 1)))
    f *= (1 - cov)[..., None]; f[..., :4] += (lit[..., None] * np.array([.75, .75, .95, .45])); f[..., 4] += cov


def save(name, g, bits=8):
    d = np.round(np.clip(g, 0, 1) * (2 ** bits - 1)).astype(np.uint8 if bits == 8 else np.uint16)
    p = os.path.join(OUT, name); o = oiio.ImageOutput.create(p)
    sp = oiio.ImageSpec(d.shape[1], d.shape[0], d.shape[2], d.dtype.name); sp.attribute("oiio:UnassociatedAlpha", 1)      # write the values as they are; otherwise it divides the light by the coverage
    o.open(p, sp); o.write_image(np.ascontiguousarray(d)); o.close()


def resize(f, n):
    """Bilinear resize of a square image."""
    s = f.shape[0]
    if s == n:
        return f
    p = np.clip((np.arange(n) + .5) * s / n - .5, 0, s - 1); i = np.minimum(p.astype(int), s - 2); w = (p - i)[:, None, None]
    f = f[i] * (1 - w) + f[i + 1] * w; w = (p - i)[None, :, None]
    return f[:, i] * (1 - w) + f[:, i + 1] * w


def finish():
    if not REUSE:
        shutil.rmtree(CACHE, ignore_errors=True)
        bpy.context.view_layer.objects.active = DOMAIN; DOMAIN.select_set(True)
        bpy.ops.fluid.bake_all(); print(f"simulated {time.time() - t0:.0f}s", flush=True)
    files = sorted(glob.glob(os.path.join(CACHE, "noise", "*.vdb")))
    if len(files) != TOTAL:
        raise SystemExit(f"{len(files)} simulated frames, expected {TOTAL}")
    n = RES * 2; ds = SPACE / n; keep = round(n / ROOM); side = (n - keep) // 2; names = {g.name for g in openvdb.readAll(files[min(TOTAL - 1, WARM + 4)])[0]}

    def dense(f, name):
        a = np.zeros((n,) * 3, np.float32)
        if name in names:
            openvdb.read(f, name).copyToArray(a)
        return np.maximum(a, 0)

    def frame(i):
        s, fl = dense(files[i], "density_noise") * SPEC["density"] * ds, dense(files[i], "flame_noise")
        def through(ax, rev):
            """Smoke between each point and a light on that side."""
            return (np.flip(np.cumsum(np.flip(s, ax), ax), ax) if rev else np.cumsum(s, ax)) - s * .5
        soft = lambda t: .65 * np.exp(-t) + .35 * np.exp(-t * .22)                 # light also scatters round
        view = through(1, False); w = np.exp(-view) * (1 - np.exp(-s))
        light = [(w * soft(through(ax, rev))).sum(1) for ax, rev in ((0, True), (0, False), (2, True), (2, False))]
        heat = (np.exp(-view * SPEC.get("sootHides", .5)) * fl ** 1.5).sum(1) * ds
        return resize(np.stack(light + [1 - np.exp(-s.sum(1)), heat], -1).transpose(1, 0, 2)[:keep, side:side + keep][::-1], PX)

    with ThreadPoolExecutor(3) as pool:
        F = np.stack(list(pool.map(frame, range(WARM, TOTAL, STEP))))
    # Haze too thin to see still costs a full card: fade it out.
    a = F[..., 4:5]; low = SPEC.get("hazeFloor", .025); k = np.clip((a - low) / (low * 2), 0, 1); k = np.maximum(k * k * (3 - 2 * k), np.clip((F[..., 5:6] - .004) / .01, 0, 1)); F[..., :5] *= k; F[..., 5:6] *= np.clip((F[..., 5:6] - .003) / .006, 0, 1)
    for i in range(len(F)):
        draw_puffs(F[i], i)
        if DROPS:
            draw_drops(F[i], i)
    if OVERLAP:                                                                   # first frames continue where the last ones stop
        k = (np.arange(OVERLAP) / OVERLAP)[:, None, None, None]; F[:OVERLAP] = F[FRAMES:] * (1 - k) + F[:OVERLAP] * k; F = F[:FRAMES]
    if SPEC.get("climb"):                                                         # bulges that travel up the sides, one frame height per loop; the size of the push in metres
        fx_, fy = np.meshgrid(np.fft.fftfreq(PX) * PX, np.fft.fftfreq(PX) * PX); r = np.hypot(fx_, fy)
        push = np.fft.ifft2(np.fft.fft2(np.random.default_rng(9).normal(size=(PX, PX))) * np.where((r > .9) & (r < 4.5), 1 / np.maximum(r, 1), 0)).real; push *= SPEC["climb"] / SIZE * PX / push.std()
        up = (SIZE - SPEC["groundOffset"] - (np.arange(PX)[:, None] + .5) / PX * SIZE) / SIZE; up = np.clip((up - .12) / .3, 0, 1); rows = np.arange(PX)[:, None]
        for i in range(len(F)):
            x = np.clip(np.arange(PX)[None] + np.roll(push, -round(i * PX / len(F)), 0) * up, 0, PX - 1.001); a = x.astype(int); k = (x - a)[..., None].astype(np.float32); F[i] = F[i][rows, a] * (1 - k) + F[i][rows, a + 1] * k
        if SPEC.get("column"):                                                    # half width at the foot and at the top, as parts of the frame: trims stray wisps that hang still beside a plume
            lo, hi = SPEC["column"]; tall = np.clip((SIZE - SPEC["groundOffset"] - (rows + .5) / PX * SIZE) / SIZE, 0, 1); side = abs((np.arange(PX)[None] + .5) / PX - .5 + SPEC.get("columnShift", 0)); edge = push / push.std() * .030
            for i in range(len(F)):
                k = np.clip((lo + (hi - lo) * tall ** .7 + np.roll(edge, -round(i * PX / len(F)), 0) - side) / .075, 0, 1); F[i, ..., :5] *= (k * k * (3 - 2 * k))[..., None]
    # Fade out toward the frame edge, so nothing is cut off and small mips do not bleed into the next frame.
    e = np.minimum(np.arange(PX), np.arange(PX)[::-1]) / PX; ramp = np.clip((e - .012) / .07, 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)
    lost = float((F[..., 4] * (1 - ramp[None, :, None] * ramp[None, None])).max((1, 2)).max())
    F *= (ramp[:, None] * ramp[None])[None, ..., None]
    g = np.random.default_rng(3); fx_, fy = np.meshgrid(np.fft.fftfreq(PX) * PX, np.fft.fftfreq(PX) * PX); r = np.hypot(fx_, fy)
    puffs = np.fft.ifft2(np.fft.fft2(g.normal(size=(PX, PX))) * np.where((r > 1.5) & (r < 40), np.maximum(r, 1) ** -1.7, 0)).real; puffs /= puffs.std()
    if SPEC.get("topFade"):                                                       # a column that leaves the frame thins out on its way up
        y = (np.arange(PX) + .5) / PX
        for i in range(len(F)):                                                   # ragged edge that rises one frame height per loop, so the loop still closes
            k = np.clip((y[:, None] + .05 * np.roll(puffs, -round(i * PX / len(F)), 0) - .05) / SPEC["topFade"], 0, 1); F[i, ..., :5] *= (k * k * (3 - 2 * k))[..., None]
    foot = SPEC.get("foot", .14)                                                  # soft, uneven foot instead of a ruled line on the ground
    z = np.clip((SIZE - SPEC["groundOffset"] - (np.arange(PX)[:, None] + .5) / PX * SIZE) / (foot * np.clip(1 + .55 * puffs, .35, 2.4)), 0, 1)
    F *= (z * z * (3 - 2 * z))[None, ..., None]
    if SPEC.get("smokeFrom"):                                                     # smoke starts above the flames' foot instead of standing round it; metres
        k = np.clip((SIZE - SPEC["groundOffset"] - (np.arange(PX)[:, None] + .5) / PX * SIZE) / SPEC["smokeFrom"] + .25 * puffs, 0, 1)[None, ..., None]; k = np.maximum(k * k * (3 - 2 * k), np.clip(F[..., 5:6] / (np.percentile(F[..., 5], 99.5) * .3 + 1e-9), 0, 1)); F[..., :5] *= k
    if SPEC.get("fadeLast"):                                                      # the last frames thin out to nothing
        k = SPEC["fadeLast"]; F[-k:] *= np.linspace(1, 0, k + 1)[1:, None, None, None] ** 1.3
    peak = float(np.percentile(F[..., 5][F[..., 5] > 1e-4], 99.9)) if (F[..., 5] > 1e-4).any() else 1.0
    F[..., 5] = np.clip(F[..., 5] / peak, 0, 1) ** SPEC.get("heatGamma", .9)
    cut = SPEC.get("heatCut", 0); F[..., 5] = np.clip((F[..., 5] - cut) / (1 - cut), 0, 1)      # flame ends in a tip instead of a thin veil
    for i, s in enumerate(SPEC.get("flash", [])):                                 # white-hot first frames; each number is a radius in metres
        u, v = np.meshgrid((np.arange(PX) + .5) / PX * SIZE - SIZE / 2, SIZE - SPEC["groundOffset"] - (np.arange(PX) + .5) / PX * SIZE - s * .45)
        a = np.arctan2(v, u); r = np.hypot(u, v) / (s * (1 + .16 * np.sin(a * 5 + 1) + .12 * np.sin(a * 11 + i))); g = np.clip(1.25 - r * r * 1.1, 0, 1) * np.clip((v + s * .45) / .06, 0, 1); F[i, ..., 5] = np.maximum(F[i, ..., 5], g); F[i, ..., 4] = np.maximum(F[i, ..., 4], g * .6)
    sheet = F.reshape(ROWS, COLS, PX, PX, 6).transpose(0, 2, 1, 3, 4).reshape(ROWS * PX, COLS * PX, 6)
    save("light.png", sheet[..., [0, 1, 2, 4]]); save("heat.png", np.repeat(sheet[..., 5:6], 3, -1))

    def shade(f, sun, amb, bg):
        """The reference look: lit smoke, fire added on top."""
        h = f[..., 5:6]; col = np.array(SPEC.get("smokeColour", [.19, .175, .16]))
        c = (sum(f[..., i:i + 1] * sun[i] for i in range(4)) + f[..., :4].mean(-1, keepdims=True) * amb) * col
        c = c + np.concatenate([h ** 1.5 * 5.5, h ** 2.6 * 2.6, h ** 4.5 * .9], -1)
        c = 1 - np.exp(-1.25 * (np.array(bg) * (1 - f[..., 4:5]) + c)); return np.clip(c, 0, 1) ** (1 / 2.2)
    pick = [round(x) for x in np.linspace(0, 1, 16) ** (1 if OVERLAP else 1.5) * (FRAMES - 1)]
    grid = lambda *a: np.concatenate([np.concatenate([shade(F[i], *a) for i in pick[r * 4:r * 4 + 4]], 1) for r in range(4)], 0)
    save("review_day.png", grid((2.6, 0, 2.6, 0), 1.3, (.16, .22, .28))); save("review_night.png", grid((0, .12, .15, 0), .10, (.006, .008, .012)))
    hot = np.nonzero(F[..., 5].max((1, 2)) > .08)[0]
    def bounds(f):
        """Used part of a frame: left, top, right, bottom from 0 to 1, with one pixel to spare."""
        on = f[..., 4:6].max(-1) > .012; c, r = np.nonzero(on.any(0))[0], np.nonzero(on.any(1))[0]
        return [round(float(x), 3) for x in (max(c[0] - 1, 0) / PX, max(r[0] - 1, 0) / PX, min(c[-1] + 2, PX) / PX, min(r[-1] + 2, PX) / PX)] if len(c) else [0, 0, 0, 0]
    used = [bounds(f) for f in F]
    rep = {"bounds": used, "frameStarts": [round(x, 4) for x in STARTS[:-1]], "duration": round(STARTS[-1], 4), "usedArea": round(float(np.mean([(b[2] - b[0]) * (b[3] - b[1]) for b in used])), 3), "frames": FRAMES, "framePixels": PX, "heatPeak": round(peak, 4), "heatEndFrame": int(hot[-1]) + 1 if len(hot) else 0, "edgeCoverage": round(lost, 3),
           "maxCoverage": round(float(F[..., 4].max()), 3), "seconds": round(time.time() - t0)}
    json.dump(rep, open(os.path.join(OUT, "report.json"), "w"), indent=1); print("REPORT", json.dumps({k: v for k, v in rep.items() if k not in ("bounds", "frameStarts")}))
