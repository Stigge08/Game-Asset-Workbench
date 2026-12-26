# Radio voices

What the command and the squad say over the radio: `sounds.radio`. Format and
rules: `docs/sound-contract.md`.

- Speech made with **Kokoro 82M** (Apache 2.0, https://huggingface.co/hexgrad/Kokoro-82M)
  through `kokoro-onnx`, on our own computer. The voices are the model's own
  (`am_michael`, `am_fenrir`, `am_onyx`, `bm_george`), not copies of real people
  we chose. Approved by the owner,
  who also chose the voices, their speeds and the medium static: change none of
  them, make new lines the same way.
- `lines.json` has every word. File names are `<who>_<line>[_<flag>]_<n>`.
  `command` is the command; `fenrir`, `onyx` and `george` are squad mates.
- `make.py` speaks, filters, levels and checks. The static is part of the files:
  play them without position, echo or a change of pitch (`rate` is 0).
- `seconds` is the longest of a sound's files; wordings differ in length.
- `pack` leaves every line alone that is exported already with the same words, voice
  and speed, so new lines need neither the old recordings nor new speech for them.
- `command_base_*`, `command_heli_fuel_*` and `command_vehicle_fuel_*` (1.1.0) tell
  about the home base: attacked, half and few guns left, all gone, a fuel depot
  destroyed (`_lost`) or repaired (`_back`).
- A new thing to say (enemies called out, say) is a new line in `lines.json` and
  one in the game's `public/js/radio.js`.

```
python -m venv venv && venv/bin/pip install kokoro-onnx soundfile scipy av
# model: kokoro-v1.0.onnx and voices-v1.0.bin from the release model-files-v1.0 of github.com/thewh1teagle/kokoro-onnx, renamed
venv/bin/python make.py <folder with kokoro.onnx and voices.bin> gen
venv/bin/python make.py - pack && venv/bin/python make.py - check
```
