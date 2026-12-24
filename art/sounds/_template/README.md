# Sound template

Makes the game's sounds with Stable Audio 3 (small-sfx) through Audio Studio
MCP 1.3.1, on our own computer. This is the one approved exception to the
free-tools rule; its limits are in AGENTS.md.

A batch folder holds a `sounds.json` (name, prompt, seconds, seeds, optional
edits) and the finished files in `audio/`. The script writes a label beside
every WAV with tool, model, prompt, seed, date and licence, and puts the main
points inside the WAV too. `drive_db` in `sounds.json` gives a sound more body. Never remove the labels.

```
D:/AudioStudio/audio-studio-mcp/.venv/Scripts/python.exe art/sounds/_template/generate.py art/sounds/<batch>
```

Set `HF_HOME=D:/AudioStudio/hf` first. Add `--only <name>` for chosen sounds or
`--check` to only verify files and labels.

## Game packages

`pack.py <package> gen|pack|check` builds a package for the game
(`docs/sound-contract.md`): it makes about three candidates per file, keeps the
cleanest, trims, levels and exports ogg and m4a. Lengths asked of the model must
be whole seconds: 1.5 returns loud noise. `pack --only <id>` leaves every other
sound in the package untouched. `"channels": 2` in `sounds.json` makes a stereo
package, and `"even": 0.4` on a sound lifts its quiet parts towards its loud ones.

## Install

- Audio Studio MCP 1.3.1 (MIT), commit `1ae03be`, dependencies from its lock file.
- Stable Audio 3 code (MIT), commit `77e0398`, in `vendor/stable-audio-3`.
- Weights: `stabilityai/stable-audio-3-small-sfx`, Stability AI Community
  License. The text encoder (T5Gemma) is under the Gemma Terms of Use.
  Never put weights in this repo.

- PyAV 18.1.1 (BSD-3-Clause, bundles FFmpeg) writes the m4a files. Only a tool:
  nothing of it ships.

## Licence in short

Read on 2026-12-23; the licence text is dated July 5, 2024. Not legal advice.

- We own the outputs as far as the law allows.
- Register with Stability AI before any commercial use.
- The licence ends when total yearly revenue, from any source, passes USD 1 million.
- Outputs may not be used to build foundation AI models.
- Show "Powered by Stability AI". Never present the sounds as made by a person.
