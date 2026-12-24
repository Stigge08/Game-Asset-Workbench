"""Build one sound package for the game (docs/sound-contract.md).

  python pack.py <package folder> gen     # make the candidates that are missing, in source/ (git-ignored)
  python pack.py <package folder> pack    # pick, trim, level and export
  python pack.py <package folder> check   # read the exported files back and test them

gen makes more candidates than needed. pack keeps the cleanest: one clear
start, nothing left over after the cut, no constant noise, and a tone close to
the rest of its set. "skip" in sounds.json drops candidates by ear.
"""
import argparse
import datetime
import json
import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import av
import numpy as np
import soundfile as sf
from generate import LICENCE, LICENCE_URL, MODEL, TOOL, drive

SR = 48000
START_S = 0.003
PEAK = 10 ** (-1 / 20)


def db(x):
    return 20 * np.log10(max(float(x), 1e-9))


def candidates(s):
    """(prompt, seed) of every candidate, spread over the sound's prompts."""
    n = s.get("candidates", 3 * s["count"])
    return [(i % len(s["prompts"]), s["seed"] + i) for i in range(n)]


def gen(folder, spec, only):
    from audio_studio_mcp import prompts
    from audio_studio_mcp.backends.base import GenerationRequest
    from audio_studio_mcp.backends.sa3_torch import SA3TorchBackend

    backend = None
    for id, s in spec["sounds"].items():
        if s.get("synth") or (only and id not in only):
            continue
        if s["seconds"] != int(s["seconds"]):
            sys.exit(f"{id}: seconds must be whole; the model returns noise for 1.5")
        out = folder / "source" / id
        out.mkdir(parents=True, exist_ok=True)
        for p, prompt in enumerate(s["prompts"]):
            seeds = [seed for q, seed in candidates(s) if q == p and not (out / f"{p}_{seed}.wav").exists()]
            if not seeds:
                continue
            backend = backend or SA3TorchBackend(model="sm-sfx")
            text, _ = prompts.prepare_prompt(prompt, "sfx", s["seconds"])
            req = GenerationRequest(prompt=text, seconds=s["seconds"])
            if "from" in s:  # another take of the same thing, faster or slower
                req.init_audio, req.init_strength = str(respeed(folder, s, out)), s["from"]["strength"]
            res = backend._generate(seeds, req)
            for seed, audio in zip(seeds, res.audios):
                sf.write(out / f"{p}_{seed}.wav", audio.T, backend.sample_rate, subtype="FLOAT")
        print(id, "ready", flush=True)


def respeed(folder, s, out):
    """The take this one starts from, played at another speed and repeated to fill the length."""
    f = s["from"]
    x, sr = sf.read(folder / "source" / f["take"], dtype="float32", always_2d=True)
    x = x[sr: -sr]  # the model fades at the ends
    at = np.arange(int(len(x) / f["speed"])) * f["speed"]
    y = np.stack([np.interp(at, np.arange(len(x)), c) for c in x.T], 1)
    k = sr // 2
    a = np.linspace(0, 1, k)[:, None]
    while len(y) < s["seconds"] * sr:
        y = np.concatenate([y[:-k], y[-k:] * np.sqrt(1 - a) + y[:k] * np.sqrt(a), y[k:]])
    path = out / "start.wav"
    sf.write(path, y[: int(s["seconds"] * sr)], sr, subtype="FLOAT")
    return path


def load(path, stereo=False):
    import torch
    from torchaudio.functional import resample

    a, sr = sf.read(path, dtype="float32", always_2d=True)
    if stereo:
        return resample(torch.from_numpy(np.ascontiguousarray(a.T)), sr, SR).numpy()
    mono = a.mean(1)
    if np.sqrt((mono ** 2).mean()) < 0.5 * np.sqrt((a[:, 0] ** 2).mean()):
        mono = a[:, 0]  # the two sides cancel out: keep one
    return resample(torch.from_numpy(np.ascontiguousarray(mono)), sr, SR).numpy()


def band(x, low, high):
    """Zero-phase filter, 24 dB per octave at each end."""
    pad = SR // 4
    f = np.fft.rfftfreq(len(x) + pad, 1 / SR)
    g = 1 / np.sqrt(1 + (low / np.maximum(f, 1e-3)) ** 8)
    if high:
        g = g / np.sqrt(1 + (f / high) ** 8)
    return np.fft.irfft(np.fft.rfft(x, len(x) + pad) * g, len(x) + pad)[: len(x)]


def envelope(x, ms):
    n = int(SR * ms / 1000)
    k = len(x) // n
    return np.abs(x[: k * n]).reshape(k, n).max(1), n


def tone(x):
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    edges = np.geomspace(50, 16000, 13)
    v = np.array([p[(f >= a) & (f < b)].sum() for a, b in zip(edges, edges[1:])])
    return 10 * np.log10(v / v.sum() + 1e-5)


def loudness(x):
    """Loudest 60 ms, with the deep bass that small speakers lose left out."""
    n = int(0.06 * SR)
    x = x.mean(0) if x.ndim == 2 else x
    y = band(x, 90, None) ** 2
    c = np.concatenate([[0], np.cumsum(y)])
    return float(np.sqrt(max((c[n:] - c[:-n]).max(), 1e-12) / n)) if len(y) > n else float(np.sqrt(y.mean()))


def cut(x, s, full=False, start=None):
    """Trim to the event: from just before it starts, for the wanted length. Returns (clip, faults)."""
    x = band(x, s.get("low_hz", 30), s.get("high_hz"))
    env, n = envelope(x, 2)
    top = int(env.argmax())
    quiet = env[top] * (0.05 if s.get("texture") else 0.1)
    if s.get("texture"):
        first = int(np.argmax(env > quiet))
    else:
        first = top
        gap = 0
        for i in range(top, -1, -1):  # walk back to the start of this event, over dips shorter than 12 ms
            gap = 0 if env[i] > quiet else gap + 1
            if gap > 6:
                break
            if env[i] > quiet:
                first = i
    if start is None:
        start = max(0, first * n - int(START_S * SR))
    want = int(s["length"] * SR)
    clip = x[start: start + want].astype(np.float64)
    clip = np.pad(clip, (0, want - len(clip)))
    inside = (clip ** 2).sum()
    faults = {}
    if not s.get("texture"):
        after = (x[start + want:] ** 2).sum() + (x[: start] ** 2).sum()
        faults["leftover"] = 10 * min(after / inside, 1)
        faults["slow"] = max(0, np.argmax(np.abs(clip)) / SR - s.get("rise", 0.03)) * 40
        e, _ = envelope(clip, max(10, 25 * s["length"]))
        e = e / e.max()
        hits = sum(e[i] > 0.4 and e[i] > 2 * e[max(0, i - 3): i].min() for i in range(3, len(e)))
        faults["repeats"] = 1.5 * hits
    tail = np.sqrt((clip[want * 3 // 4:] ** 2).mean()) / np.sqrt((clip ** 2).mean())
    faults["noise"] = 4 * max(0, (0.5 if s.get("texture") else 0.25) - 0) if tail > (1.1 if s.get("texture") else 0.8) else 0
    faults["squashed"] = 40 * float((np.abs(x) > 0.985 * np.abs(x).max()).mean())
    fade = int(want * s.get("fade", 0.5))
    clip[: int(0.001 * SR)] *= np.linspace(0, 1, int(0.001 * SR))
    clip[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade)) ** 2
    return (clip, faults, start) if full else (clip, faults)


def steady(x, seconds=0.35):
    """The gain that takes slow swells away, at most 9 dB either way."""
    n = int(seconds * SR)
    w = np.hanning(n)
    size = len(x) + n
    power = np.fft.irfft(np.fft.rfft(x ** 2, size) * np.fft.rfft(w / w.sum(), size), size)[n // 2: n // 2 + len(x)]
    loud = np.sqrt(np.maximum(power, 1e-10))
    return np.clip(np.median(loud) / loud, 0.355, 2.8)


def loop(x, s, full=False, plan=None):
    """Steadiest stretch of a take, its end folded into its start. Returns (clip, faults).

    The length is moved by up to 40 ms so the two ends line up in phase, and the
    fade follows how alike they are, so the level does not dip or swell there."""
    x = band(x, s.get("low_hz", 30), s.get("high_hz")).astype(np.float64)
    want, fold, slack = int(s["length"] * SR), int(s.get("fold", 0.4) * SR), int(0.04 * SR)
    need = want + fold + slack
    hop = SR // 20
    c = np.concatenate([[0], np.cumsum(x ** 2)])
    rms = np.sqrt((c[hop::hop] - c[:-hop:hop]) / hop) + 1e-9
    k = need // hop
    if len(rms) <= k:
        raise SystemExit("a loop take must be longer than the loop plus its fold")
    starts = range(0, len(rms) - k)
    wobble = [np.std(20 * np.log10(rms[i: i + k])) for i in starts]
    at = plan[0] if plan else int(np.argmin(wobble))
    ride = plan[1] if plan else steady(x)
    x = x * ride
    seg = x[at * hop: at * hop + need]
    head = seg[:fold]
    best, r = 0, -1.0
    for d in range(0, slack, 4):
        tail = seg[want + d - slack // 2: want + d - slack // 2 + fold]
        q = float((head * tail).sum() / np.sqrt((head ** 2).sum() * (tail ** 2).sum()))
        if q > r:
            best, r = d - slack // 2, q
    if plan:
        best = plan[2]
        tail = seg[want + best: want + best + fold]
        r = float((head * tail).sum() / np.sqrt((head ** 2).sum() * (tail ** 2).sum()))
    n = want + best
    a = np.linspace(0, 1, fold)
    blend = (head * a + seg[n: n + fold] * (1 - a)) / np.sqrt(a ** 2 + (1 - a) ** 2 + 2 * r * a * (1 - a))
    out = np.concatenate([blend, seg[fold: n]]), {"wobble": 3 * max(0.0, wobble[at] - 0.5)}
    return (*out, (at, ride, best)) if full else out


def even(x, amount):
    """Bring the quiet parts closer to the loud ones: 0 changes nothing, 0.5 halves the difference in dB."""
    n = int(0.03 * SR)
    w = np.hanning(n)
    mono = np.atleast_2d(x).mean(0)
    size = len(mono) + n
    power = np.fft.irfft(np.fft.rfft(mono ** 2, size) * np.fft.rfft(w / w.sum(), size), size)[n // 2: n // 2 + len(mono)]
    env = np.sqrt(np.maximum(power, 0))
    return x * np.maximum(env / env.max(), 0.01) ** -amount


def both(sides, s):
    """Stereo clip: every decision is made on the mono sum, then applied to each side alike."""
    mono = sides.mean(0)
    if s.get("loop"):
        _, faults, plan = loop(mono, s, True)
        return np.stack([loop(x, s, True, plan)[0] for x in sides]), faults
    _, faults, start = cut(mono, s, True)
    return np.stack([cut(x, s, True, start)[0] for x in sides]), faults


def ring(s, seed):
    """Ringing ears: a few close high tones that beat against each other and fade."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(s["length"] * SR)) / SR
    base = rng.uniform(4200, 5200)
    x = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) for f, a in ((base, 1), (base * 1.0011, 0.5), (base * 1.37, 0.22)))
    x *= np.minimum(t / 0.02, 1) * np.exp(-t / (s["length"] * 0.4)) * np.cos(np.pi / 2 * t / t[-1])
    return x / np.abs(x).max()


def level(clips):
    """Same loudness for the whole set, peaks at -1 dB at most (a soft limiter takes the rest)."""
    clips = [c / np.abs(c).max() for c in clips]
    target = float(np.median([loudness(c) for c in clips]))
    out = []
    for c in clips:
        for _ in range(4):
            c = c * target / loudness(c)
            over = np.abs(c) > 0.7
            c = np.where(over, np.sign(c) * (0.7 + 0.3 * np.tanh((np.abs(c) - 0.7) / 0.3)), c)
        out.append(c)
    k = PEAK / max(np.abs(c).max() for c in out)
    return [c * k for c in out]


def heard(path):
    """Loudest sample after decoding: lossy files overshoot the master."""
    if path.suffix == ".ogg":
        return float(np.abs(sf.read(path)[0]).max())
    with av.open(str(path)) as f:
        return max(float(np.abs(fr.to_ndarray()).max()) for fr in f.decode(audio=0))


def write_m4a(path, x, title, note):
    with av.open(str(path), "w", format="ipod") as f:
        f.metadata.update({"title": title, "comment": note, "copyright": LICENCE})
        x = np.atleast_2d(x)
        layout = "stereo" if len(x) == 2 else "mono"
        st = f.add_stream("aac", rate=SR, layout=layout, bit_rate=192000)
        frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(x.astype(np.float32)), format="fltp", layout=layout)
        frame.sample_rate = SR
        frame.pts = 0
        for p in st.encode(frame):
            f.mux(p)
        for p in st.encode(None):
            f.mux(p)


def tagged(path, x, title, note, **kind):
    x = np.atleast_2d(x).T
    with sf.SoundFile(path, "w", SR, x.shape[1], **kind) as f:
        f.title, f.software, f.license, f.comment = title, TOOL, LICENCE, note
        for i in range(0, len(x), 16384):
            f.write(x[i: i + 16384])


def pack(folder, spec, only=None):
    masters, exp = folder / "audio", folder / "export"
    old = {}
    if only:  # leave every other sound as it is, byte for byte
        old = json.loads((exp / "manifest.json").read_text(encoding="utf-8"))["sounds"]
        for id in only:
            for name in old.get(id, {}).get("files", []):
                for f in (masters / f"{name}.wav", exp / f"{name}.ogg", exp / f"{name}.m4a"):
                    f.unlink(missing_ok=True)
    else:
        for d in (masters, exp):
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir()
    sounds, tones, stereo = {}, {}, spec.get("channels", 1) == 2
    for id, s in spec["sounds"].items():
        if only and id not in only:
            sounds[id] = old[id]
            continue
        pool = []
        if s.get("synth") == "ring":
            pool = [{"p": 0, "seed": s["seed"] + i, "clip": ring(s, s["seed"] + i), "faults": {}} for i in range(s["count"])]
            for c in pool:
                c["tone"] = tone(c["clip"])
        for p, seed in [] if s.get("synth") else candidates(s):
            if f"{p}_{seed}" in s.get("skip", []):
                continue
            x = load(folder / "source" / id / f"{p}_{seed}.wav", stereo)
            if not np.isfinite(x).all() or np.abs(x).max() < 1e-3:
                continue
            if "even" in s:
                x = even(band(x, s.get("low_hz", 30), s.get("high_hz")) if x.ndim == 1 else np.stack([band(c, s.get("low_hz", 30), s.get("high_hz")) for c in x]), s["even"])
            clip, faults = both(x, s) if stereo else loop(x, s) if s.get("loop") else cut(x, s)
            pool.append({"p": p, "seed": seed, "clip": clip, "faults": faults, "tone": tone(clip.mean(0) if stereo else clip)})
        middle = tones[s["like"]] if "like" in s else np.median([c["tone"] for c in pool], axis=0)
        for c in pool:
            c["faults"]["tone"] = 0.0 if s.get("varied") else float(np.abs(c["tone"] - middle).mean()) / 5
            c["score"] = sum(c["faults"].values())
        pool.sort(key=lambda c: c["score"])
        best = pool[: s["count"]]
        if len(best) < s["count"]:
            sys.exit(f"{id}: only {len(best)} usable candidates of {s['count']}")
        tones[id] = best[0]["tone"]
        clips = [c["clip"] if s.get("drive_db") is None else drive(c["clip"][None], s["drive_db"])[0] for c in best]
        names, source = [], []
        clips = level(clips)
        for _ in range(4):  # turn the whole set down until no decoded file clips
            top = 0.0
            for x in clips:
                tagged(exp / "try.ogg", x, "try", "try", subtype="VORBIS", format="OGG", compression_level=0.5)
                write_m4a(exp / "try.m4a", x, "try", "try")
                top = max(top, heard(exp / "try.ogg"), heard(exp / "try.m4a"))
            if top < 0.98:
                break
            clips = [x * 0.95 / top for x in clips]
        for f in ("try.ogg", "try.m4a"):
            (exp / f).unlink()
        for n, (c, x) in enumerate(zip(best, clips), 1):
            name, prompt = f"{id}_{n}", s["prompts"][c["p"]]
            note = prompt if s.get("synth") else f"AI-generated. {MODEL}; seed {c['seed']}; {prompt}"
            tagged(masters / f"{name}.wav", x, name, note, subtype="PCM_24", format="WAV")
            tagged(exp / f"{name}.ogg", x, name, note, subtype="VORBIS", format="OGG", compression_level=0.5)
            write_m4a(exp / f"{name}.m4a", x, name, note)
            names.append(name)
            source.append({"prompt": prompt, "seed": c["seed"]})
        sounds[id] = {"files": names, "gain": s.get("gain", 1), "offset": 0, "rate": s.get("rate", 0.04), "spread": s.get("spread", 0.1),
                      "seconds": s["length"], "use": s["use"], "source": source, **({"alternativeTo": s["alternativeTo"]} if "alternativeTo" in s else {})}
        if s.get("loop"):
            sounds[id].update(loop=True, samples=[x.shape[-1] for x in clips])
            if "revs" in s:
                sounds[id]["revs"] = s["revs"]
        print(f"{id:18} faults of picks {' '.join('%.1f' % c['score'] for c in best)} | next {pool[s['count']]['score']:.1f}" if len(pool) > s["count"] else id)
    manifest = {
        "manifestVersion": 1, "id": spec["id"], "type": "sounds", "version": spec["version"],
        "files": {}, "formats": ["ogg", "m4a"], "sampleRate": SR, "channels": 2 if stereo else 1, "sounds": sounds,
        "provenance": {"sources": [f"AI-generated in this repo with {TOOL}, model {MODEL} (art/sounds)"], "license": LICENCE, "licenseUrl": LICENCE_URL,
                       "credit": "Powered by Stability AI", "aiGenerated": True, "date": datetime.date.today().isoformat()},
    }
    (exp / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")


def check(folder):
    exp = folder / "export"
    m = json.loads((exp / "manifest.json").read_text(encoding="utf-8"))
    bad, total = [], 0.0
    for id, s in m["sounds"].items():
        loud = []
        for name in s["files"]:
            ogg, sr = sf.read(exp / f"{name}.ogg")
            wide = ogg.ndim == 2
            if wide and np.corrcoef(ogg.T)[0, 1] < -0.2:
                bad.append(f"{name}: the sides cancel each other out in mono")
            channels = ogg.shape[1] if wide else 1
            ogg = ogg[:, 0] if wide else ogg
            with av.open(str(exp / f"{name}.m4a")) as f:
                m4a = np.concatenate([fr.to_ndarray()[0] for fr in f.decode(audio=0)])
            total += len(ogg) / sr
            loud.append(db(loudness(ogg)))
            for kind, x in (("ogg", ogg), ("m4a", m4a)):
                peak = np.abs(x).max()
                first = np.argmax(np.abs(x) > 0.02 * peak) / SR
                if peak >= 1:
                    bad.append(f"{name}.{kind}: clips ({peak:.2f})")
                if kind == "ogg" and first > 0.005 and not s.get("loop"):
                    bad.append(f"{name}.{kind}: starts after {first * 1000:.0f} ms")
                if abs(len(x) / SR - s["seconds"]) > 0.06:
                    bad.append(f"{name}.{kind}: {len(x) / SR:.2f} s instead of {s['seconds']}")
            if sr != SR or channels != m["channels"]:
                bad.append(f"{name}: not 48 kHz with {m['channels']} channel(s)")
            if s.get("loop"):
                if len(ogg) != s["samples"][s["files"].index(name)]:
                    bad.append(f"{name}: the ogg is not exactly as long as the loop")
                step, inside = abs(ogg[0] - ogg[-1]), np.quantile(np.abs(np.diff(ogg)), 0.999)
                if step > 1.5 * inside:
                    bad.append(f"{name}: step at the loop point")
                parts = [np.sqrt((q ** 2).mean()) for q in np.array_split(np.roll(ogg, len(ogg) // 8), 8)]
                if db(max(parts)) - db(min(parts)) > 3:
                    bad.append(f"{name}: loudness moves {db(max(parts)) - db(min(parts)):.1f} dB around the loop")
            elif np.abs(ogg[-96:]).max() > 0.01:
                bad.append(f"{name}: does not end in silence")
        if max(loud) - min(loud) > 2:
            bad.append(f"{id}: loudness differs {max(loud) - min(loud):.1f} dB within the set")
    size = {k: sum(p.stat().st_size for p in exp.glob(f"*.{k}")) / 1e6 for k in ("ogg", "m4a")}
    print(f"{sum(len(s['files']) for s in m['sounds'].values())} files, {total:.0f} s, ogg {size['ogg']:.2f} MB, m4a {size['m4a']:.2f} MB")
    print("\n".join(bad) or "all files pass")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("package", type=Path)
    ap.add_argument("step", choices=["gen", "pack", "check"])
    ap.add_argument("--only", nargs="+")
    a = ap.parse_args()
    root = a.package.resolve()
    data = json.loads((root / "sounds.json").read_text(encoding="utf-8"))
    if a.step == "gen":
        gen(root, data, a.only)
    elif a.step == "pack":
        pack(root, data, a.only)
    else:
        sys.exit(check(root))
