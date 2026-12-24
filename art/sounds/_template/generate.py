"""Make the sounds of one batch with Stable Audio 3 (small-sfx) and label every file.

Run with the Python of the Audio Studio install (see README.md):
  python generate.py <batch folder> [--only name] [--check]

Reads <batch>/sounds.json. Writes <batch>/audio/<name>_v<n>.wav (24-bit), a
label <name>_v<n>.wav.json beside each, and the untouched model output in
<batch>/source/ (git-ignored). --check only verifies the files and labels.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import numpy as np
import soundfile as sf
from audio_studio_mcp import post, prompts

TOOL = "Audio Studio MCP 1.3.1"
MODEL = "stabilityai/stable-audio-3-small-sfx"
LICENCE = "Stability AI Community License (July 5, 2024). Powered by Stability AI"
LICENCE_URL = "https://stability.ai/community-license-agreement"
NEEDED = ("tool", "model", "prompt", "seed", "steps", "cfg", "date", "licence", "licenceUrl", "aiGenerated", "sha256")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seam_jump(audio):
    """Step across the loop point, relative to the largest step inside the clip."""
    inside = np.abs(np.diff(audio, axis=1)).max()
    return float(np.abs(audio[:, 0] - audio[:, -1]).max() / max(inside, 1e-9))


def drive(audio, db):
    """More body: push the clip into a soft limiter. Peaks round off, the rest gets louder."""
    k = post.db_to_lin(db)
    return np.tanh(k * post.peak_normalize(audio, 0.0)[0]) / np.tanh(k)


def edit(audio, sr, s):
    if s.get("drive_db") is not None:
        audio = drive(audio, s["drive_db"])
    if s.get("loop_crossfade_ms"):
        # Leave out the fades the model puts at the ends, then fold the end into the start.
        cut = s.get("cut_ends_s", 1.0)
        audio = post.trim(audio, sr, cut, audio.shape[1] / sr - cut)
        audio = post.make_loop(audio, sr, s["loop_crossfade_ms"])
    else:
        audio = post.trim_silence(audio, sr, s.get("silence_db", -55), 5)
        audio = post.fade(audio, sr, 1, s.get("fade_out_ms", 30))
    return post.peak_normalize(audio, s.get("peak_db", -1.0))[0]


def make(batch, spec, only):
    from audio_studio_mcp.backends.base import GenerationRequest
    from audio_studio_mcp.backends.sa3_torch import SA3TorchBackend

    out, raw = batch / "audio", batch / "source"
    out.mkdir(exist_ok=True)
    raw.mkdir(exist_ok=True)
    backend = SA3TorchBackend(model="sm-sfx")
    for s in spec["sounds"]:
        if only and s["name"] not in only:
            continue
        if s["seconds"] != int(s["seconds"]):
            sys.exit(f"{s['name']}: seconds must be whole; the model returns noise for 1.5")
        prompt, _ = prompts.prepare_prompt(s["prompt"], "sfx", s["seconds"])
        req = GenerationRequest(prompt=prompt, seconds=s["seconds"], steps=s.get("steps", 8), cfg=s.get("cfg", 1.0),
                                negative_prompt=s.get("negative_prompt", ""))
        res = backend._generate(s["seeds"], req)
        for n, (seed, audio) in enumerate(zip(s["seeds"], res.audios), 1):
            sr = backend.sample_rate
            if not np.isfinite(audio).all() or np.abs(audio).max() < 1e-4:
                sys.exit(f"{s['name']} seed {seed}: the model returned silence or broken numbers")
            name = f"{s['name']}_v{n}.wav"
            sf.write(raw / name, audio.T, sr, subtype="FLOAT")
            audio = edit(audio, sr, s)
            date = datetime.date.today().isoformat()
            with sf.SoundFile(out / name, "w", sr, audio.shape[0], subtype="PCM_24", format="WAV") as f:
                f.title, f.software, f.date = name, TOOL, date
                f.license, f.comment = LICENCE, f"AI-generated. {MODEL}; seed {seed}; {prompt}"
                f.write(np.clip(audio, -1, 1).T)
            label = {
                "aiGenerated": True, "tool": TOOL, "model": MODEL, "prompt": prompt,
                "negativePrompt": s.get("negative_prompt", ""), "seed": seed, "steps": req.steps, "cfg": req.cfg,
                "driveDb": s.get("drive_db"),
                "date": date, "licence": LICENCE, "licenceUrl": LICENCE_URL,
                "seconds": round(audio.shape[1] / sr, 3), "sampleRate": sr, "loop": bool(s.get("loop_crossfade_ms")),
                "sha256": digest(out / name),
            }
            (out / f"{name}.json").write_text(json.dumps(label, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"{s['name']}: {len(res.audios)} versions in {res.wall_seconds:.1f} s", flush=True)


def check(batch, spec):
    bad = []
    for s in spec["sounds"]:
        for n in range(1, len(s["seeds"]) + 1):
            path = batch / "audio" / f"{s['name']}_v{n}.wav"
            if not path.is_file() or not Path(f"{path}.json").is_file():
                bad.append(f"{path.name}: file or label missing")
                continue
            label = json.loads(Path(f"{path}.json").read_text(encoding="utf-8"))
            audio, sr = post.read(path)
            bad += [f"{path.name}: label has no {k}" for k in NEEDED if label.get(k) in (None, "")]
            if label.get("sha256") != digest(path):
                bad.append(f"{path.name}: does not match its label")
            peak, seconds = post.lin_to_db(np.abs(audio).max()), audio.shape[1] / sr
            rms = post.lin_to_db(np.sqrt((audio ** 2).mean()))
            line = f"{path.name:22} {seconds:6.2f} s  peak {peak:6.2f} dB  rms {rms:6.1f} dB"
            if label["loop"]:
                jump = seam_jump(audio)
                line += f"  loop step {jump:.2f}"
                if jump > 1:
                    bad.append(f"{path.name}: audible step at the loop point")
            if not -3 < peak <= 0 or seconds < 0.05:
                bad.append(f"{path.name}: level or length out of range")
            flat = float((np.abs(audio) >= 0.98 * np.abs(audio).max()).mean())
            if flat > 0.05:
                bad.append(f"{path.name}: {flat:.0%} of it is squashed against the ceiling, likely noise")
            print(line)
    print("\n".join(bad) if bad else "all sounds labelled and in range")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("batch", type=Path)
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    folder = a.batch.resolve()
    spec = json.loads((folder / "sounds.json").read_text(encoding="utf-8"))
    if not a.check:
        make(folder, spec, a.only)
    sys.exit(check(folder, spec))
