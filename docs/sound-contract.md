# Sound contract

**Version 0.1 (draft)**

A sound package is `art/sounds/<name>/export/`: a `manifest.json` and, for every
file name in it, one `.ogg` and one `.m4a` (for browsers without Ogg). The
manifest can be given as it is to the game's sample player, which reads
`formats` and `sounds` and ignores the rest.

| Field | Meaning |
|---|---|
| `id`, `type`, `version` | `sounds.<name>`, `sounds`, semver. Sound ids stay stable within a compatible version |
| `formats` | `["ogg", "m4a"]`, in the order the player tries them |
| `sampleRate`, `channels` | 48000; 1 for sounds placed in the world, 2 for ambience |
| `sounds.<id>.files` | file names without extension; the player picks one at random |
| `sounds.<id>.gain`, `rate`, `spread` | linear gain, random pitch spread, random loudness spread |
| `sounds.<id>.offset` | seconds skipped at the start |
| `sounds.<id>.samples` | loops only: the exact length of each file in samples, so a player can loop past encoder padding |
| `sounds.<id>.loop` | `true` on loops: play round and round without a gap |
| `sounds.<id>.revs` | engine loops: speed relative to `engine_mid`. At engine speed `v`, play each loop at rate `v / revs` and blend the nearest two |
| `sounds.<id>.seconds`, `use` | length of each file, and what the sound is for |
| `sounds.<id>.alternativeTo` | another take on the named sound, kept so other weapons or blasts can use it |
| `sounds.<id>.source` | prompt and seed of each file, in the order of `files`. Speech has no seed: the words as `prompt`, and `voice` and `speed`, which always give the same file |
| `provenance` | tool, model, licence, date and the credit line the game must show |

Rules:

- Dry: no reverb or echo. The game adds room and distance. Far versions are
  separate sounds with only what carries that far.
- One-shots start within 5 ms and end in silence. No clipping after decoding.
- Loops have no step at the join and stay within 3 dB all the way round.
- Files of one sound have the same loudness (within 2 dB). Loudness between
  sounds is set by the game, starting from `gain`.
- Budget for all packages together: 5 MB of ogg and 250 s. Decoded sound takes
  about 0.2 MB of memory per second in mono. The radio voices (`sounds.radio`)
  have a budget of their own: 3 MB of ogg and 300 s. The game keeps them
  compressed and decodes a line when it is about to be heard.
- Every package records how each file was made. The approved generators, one for
  sounds and one for speech, and their limits are in AGENTS.md.
