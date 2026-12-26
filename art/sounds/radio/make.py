"""Build the radio voices for the game (docs/sound-contract.md).

  python make.py <folder with kokoro.onnx and voices.bin> gen    # speak the lines that are missing, in source/ (git-ignored)
  python make.py - pack                                          # radio filter, level, export; lines already exported stay as they are
  python make.py - check                                         # read the exported files back and test them

The words are in lines.json. One line is spoken after the other: the library fails with several threads.
"""
import datetime
import json
import re
import sys
import zlib
from pathlib import Path

import av
import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

HERE = Path(__file__).resolve().parent
SOURCE, EXPORT = HERE / "source", HERE / "export"
SPEAK, SR, LOUD = 24000, 48000, -14.3
TOOL, MODEL = "kokoro-onnx", "Kokoro 82M"
LICENCE, LICENCE_URL = "Apache-2.0", "https://huggingface.co/hexgrad/Kokoro-82M"
SPEC = json.loads((HERE / "lines.json").read_text(encoding="utf-8"))


def jobs():
    """(sound id, file name, who, words) of every file."""
    for who, lines in SPEC["lines"].items():
        for line, texts in lines.items():
            for flag in SPEC["flags"] if "{flag}" in texts[0] else [""]:
                id = f"{who}_{line}" + (f"_{flag.lower()}" if flag else "")
                for n, text in enumerate(texts, 1):
                    yield id, f"{id}_{n}", who, text.replace("{flag}", flag)


def lang(voice):
    return "en-gb" if voice[0] == "b" else "en-us"


def spell(tokenizer, text, voice):
    """The words as sounds. In mid-sentence flag A would be read as the article: "objective uh secured"."""
    return re.sub(r"(dʒˈɛktɪv) ɐ(?= )", r"\1 ˈeɪ", tokenizer.phonemize(text, lang(voice)))


def packed():
    """What is exported already, by file name: the words, voice and speed it was made with."""
    f = EXPORT / "manifest.json"
    sounds = json.loads(f.read_text(encoding="utf-8"))["sounds"] if f.exists() else {}
    return {n: s["source"][i] for s in sounds.values() for i, n in enumerate(s["files"]) if all((EXPORT / f"{n}.{k}").exists() for k in ("ogg", "m4a"))}


def made_with(who, text):
    v = SPEC["voices"][who]
    return {"prompt": text, "voice": v["voice"], "speed": v["speed"]}


def gen(model):
    from kokoro_onnx import Kokoro

    k = Kokoro(str(model / "kokoro.onnx"), str(model / "voices.bin"))
    SOURCE.mkdir(exist_ok=True)
    done = packed()
    for _, name, who, text in jobs():
        out, v = SOURCE / f"{name}.wav", SPEC["voices"][who]
        if out.exists() or done.get(name) == made_with(who, text):
            continue
        x, sr = k.create(spell(k.tokenizer, text, v["voice"]), voice=v["voice"], speed=v["speed"], is_phonemes=True)
        assert sr == SPEAK
        sf.write(out, x, sr, subtype="FLOAT")
        print(name, f"{len(x) / sr:.2f} s", flush=True)


def band(x, lo, hi, n=4):
    return sosfilt(butter(n, [lo, hi], "band", fs=SPEAK, output="sos"), x)


def radio(x, rng):
    """A field radio with a moderate amount of static, a click as the key goes down and a rush as it is let go."""
    lo, hi, drive, hiss = 380, 3000, 4.5, 0.028
    x = band(x / max(1e-6, np.abs(x).max()), lo, hi)
    env = np.sqrt(sosfilt(butter(1, 12, fs=SPEAK, output="sos"), x * x).clip(1e-6))
    x = band(np.tanh(x / (env + 0.09) * 0.32 * drive) / np.tanh(drive), lo, hi, 2)
    pre, post = int(0.16 * SPEAK), int(0.24 * SPEAK)
    y = np.concatenate([np.zeros(pre), x * 0.62, np.zeros(post)])
    n = len(y)
    noise = band(rng.normal(size=n), lo, hi + 900, 2)
    noise /= np.abs(noise).max() / 3
    y += noise * hiss * (1 + 0.5 * np.interp(np.arange(n), np.linspace(0, n, 24), rng.normal(size=24)).clip(-1, 1))
    for _ in range(2 + 4 * (n // SPEAK + 1) // 3):  # crackle
        i, w = rng.integers(pre, max(pre + 1, n - post)), int(rng.uniform(0.004, 0.014) * SPEAK)
        y[i: i + w] += noise[i: i + w] * 0.16
    for at, secs, a in ((0, 0.11, 0.30), (n - int(0.23 * SPEAK), 0.2, 0.42)):
        m = int(secs * SPEAK)
        y[at: at + m] += noise[at: at + m] * a * np.exp(-np.linspace(0, 5, m))
    t = np.arange(int(0.012 * SPEAK)) / SPEAK
    y[: len(t)] += np.sin(2 * np.pi * 1500 * t) * 0.25 * np.exp(-t * 260)
    y[-int(0.02 * SPEAK):] *= np.linspace(1, 0, int(0.02 * SPEAK))
    return np.concatenate([y, np.zeros(int(0.01 * SPEAK))])


def loudness(x, sr=SR):
    """Of the words, not the pauses: the mean of the louder half of all 50 ms pieces."""
    n = int(0.05 * sr)
    p = (x[: len(x) // n * n].reshape(-1, n) ** 2).mean(1)
    return float(np.sqrt(np.sort(p)[len(p) // 2:].mean()))


def level(x):
    """The loudness of the lines the owner approved, by gain alone, so nothing about the sound changes."""
    return x * min(10 ** (LOUD / 20) / loudness(x), 0.93 / np.abs(x).max())


def write(name, x, note):
    with sf.SoundFile(EXPORT / f"{name}.ogg", "w", SR, 1, subtype="VORBIS", format="OGG", compression_level=0.7) as f:
        f.title, f.software, f.license, f.comment = name, TOOL, LICENCE, note
        for i in range(0, len(x), 16384):
            f.write(x[i: i + 16384])
    with av.open(str(EXPORT / f"{name}.m4a"), "w", format="ipod") as f:
        f.metadata.update({"title": name, "comment": note, "copyright": LICENCE})
        st = f.add_stream("aac", rate=SR, layout="mono", bit_rate=64000)
        frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(x[None].astype(np.float32)), format="fltp", layout="mono")
        frame.sample_rate, frame.pts = SR, 0
        for p in [*st.encode(frame), *st.encode(None)]:
            f.mux(p)


def peak(name):
    with av.open(str(EXPORT / f"{name}.m4a")) as f:
        return max(np.abs(fr.to_ndarray()).max() for fr in f.decode(audio=0))


def pack():
    EXPORT.mkdir(exist_ok=True)
    all_, clips, done = list(jobs()), {}, packed()
    keep = {name for _, name, who, text in all_ if done.get(name) == made_with(who, text)}
    for f in EXPORT.iterdir():
        if f.suffix in (".ogg", ".m4a") and f.stem not in keep:
            f.unlink()
    for _, name, _, _ in all_:
        if name in keep:
            clips[name], sr = sf.read(EXPORT / f"{name}.ogg")
            assert sr == SR
            continue
        x, sr = sf.read(SOURCE / f"{name}.wav")
        assert sr == SPEAK
        clips[name] = level(resample_poly(radio(x, np.random.default_rng(zlib.crc32(name.encode()))), SR // SPEAK, 1))
    sounds = {}
    for id, name, who, text in all_:
        v = SPEC["voices"][who]
        if name not in keep:
            note = f"AI-generated speech. {MODEL}, voice {v['voice']}; {text}"
            write(name, clips[name], note)
            while peak(name) >= 1:  # packing can push a peak over the top
                clips[name] = clips[name] * 0.96
                write(name, clips[name], note)
        s = sounds.setdefault(id, {"files": [], "gain": 1, "offset": 0, "rate": 0, "spread": 0, "seconds": 0, "use": f"radio, {v['who']}", "source": []})
        s["files"].append(name)
        s["seconds"] = max(s["seconds"], round(len(clips[name]) / SR, 2))
        s["source"].append(made_with(who, text))
    manifest = {
        "manifestVersion": 1, "id": SPEC["id"], "type": "sounds", "version": SPEC["version"], "files": {},
        "formats": ["ogg", "m4a"], "sampleRate": SR, "channels": 1, "sounds": sounds,
        "provenance": {"sources": [f"AI-generated speech made in this repo with {TOOL}, model {MODEL} (art/sounds/radio)"], "license": LICENCE,
                       "licenseUrl": LICENCE_URL, "credit": "Voices: Kokoro 82M by hexgrad", "aiGenerated": True, "date": datetime.date.today().isoformat()},
    }
    (EXPORT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")


def check():
    m, bad, loud, total = json.loads((EXPORT / "manifest.json").read_text(encoding="utf-8")), [], {}, 0.0
    if {f for s in m["sounds"].values() for f in s["files"]} != {j[1] for j in jobs()}:
        bad.append("not the lines of lines.json")
    for s in m["sounds"].values():
        for name in s["files"]:
            ogg, sr = sf.read(EXPORT / f"{name}.ogg")
            with av.open(str(EXPORT / f"{name}.m4a")) as f:
                m4a = np.concatenate([fr.to_ndarray()[0] for fr in f.decode(audio=0)])
            total += len(ogg) / sr
            loud[name] = 20 * np.log10(loudness(ogg))
            if sr != SR or ogg.ndim != 1:
                bad.append(f"{name}: not 48 kHz mono")
            if max(np.abs(ogg).max(), np.abs(m4a).max()) >= 1:
                bad.append(f"{name}: clips")
            if np.argmax(np.abs(ogg) > 0.02 * np.abs(ogg).max()) / SR > 0.005:
                bad.append(f"{name}: starts late")
            if np.abs(ogg[-96:]).max() > 0.01:
                bad.append(f"{name}: does not end in silence")
            if abs(len(m4a) - len(ogg)) / SR > 0.06 or len(ogg) / SR > s["seconds"] + 0.02:
                bad.append(f"{name}: wrong length")
    if max(loud.values()) - min(loud.values()) > 2:
        bad.append(f"loudness differs {max(loud.values()) - min(loud.values()):.1f} dB: {min(loud, key=loud.get)} to {max(loud, key=loud.get)}")
    size = {k: sum(p.stat().st_size for p in EXPORT.glob(f"*.{k}")) / 1e6 for k in ("ogg", "m4a")}
    print(f"{len(loud)} files, {total:.0f} s, ogg {size['ogg']:.2f} MB, m4a {size['m4a']:.2f} MB")
    print("\n".join(bad) or "all files pass")
    return 1 if bad else 0


if __name__ == "__main__":
    step = sys.argv[2]
    sys.exit(gen(Path(sys.argv[1])) if step == "gen" else pack() if step == "pack" else check())
