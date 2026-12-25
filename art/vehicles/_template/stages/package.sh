#!/usr/bin/env bash
# Stage 08: LODs, paint schemes and manifest from the textured model. Usage: package.sh   (ASSET_DIR as in textures.sh)
S="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"; cd "${ASSET_DIR:?set ASSET_DIR to the asset folder}"; n=$(basename "$PWD"); t=$(mktemp -d); repo=../../..
ex() { "$BLENDER" -b "source/${n}_uv.blend" --python-exit-code 1 --python "$S/export.py" -- . $1 >"$t/$1" 2>&1 || { grep -v INFO "$t/$1" | tail -12; echo "failed: $1"; return 1; }; grep -E "^optimize|^\[(lod|man)" "$t/$1"; }
rm -f export/*.ktx2
sheets=$(node -p "(require('./vehicle.json').texture?.sheets ?? ['ext', 'int']).join(' ')"); lods=$(node -p "[...(require('./vehicle.json').lods?.simplify ?? [0, 0, 0]).keys()].join(' ')")
for s in $(node -p "Object.keys(require('./vehicle.json').schemes).slice(1).join(' ')"); do for k in $sheets; do
  node $repo/node_modules/tsx/dist/cli.mjs $repo/scripts/encode-texture.ts textures_master/${k}_$s.png export/${n}_${s}_$k.ktx2 $([ $k = int ] && echo 1024 || echo 2048) | grep encode-texture &
done; done
for l in $lods; do ex $l & done; wait
for l in $lods; do grep -E "^optimize" "$t/$l"; done >source/lods.txt; ex manifest; ls -la export
