# Animation packages

One package per body class (asset contract 0.9): `<class>/export/` holds `<class>_anims.glb` and `<class>_anims_later.glb` (the
class skeleton plus every clip, no meshes) and `manifest.json` (clip fields: loops, reference speeds,
markers, traversal data). Every character of the class names its package in its manifest and plays
these clips.

The packages are built, never edited here: stage 09 of the class's reference character writes them
(see [art/characters/_template/README.md](../characters/_template/README.md)).

| Package | Body class | Reference character |
|---|---|---|
| `animations.male_operator` | `male_operator` | `rugged_operator` |
