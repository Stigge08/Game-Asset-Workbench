#!/usr/bin/env bash
# Stage 08: LODs, paint schemes and manifest from the textured model. Usage: package.sh   (ASSET_DIR as in textures.sh)
S="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"; cd "${ASSET_DIR:?set ASSET_DIR to the asset folder}"; n=$(basename "$PWD"); t=$(mktemp -d); repo=../../..
ex() { "$BLENDER" -b "source/${n}_uv.blend" --python-exit-code 1 --python "$S/export.py" -- . $1 >"$t/$1" 2>&1 || { grep -v INFO "$t/$1" | tail -12; echo "failed: $1"; return 1; }; grep -E "^optimize|^\[(lod|man)" "$t/$1"; }
rm -f export/*.ktx2
for s in $(node -p "Object.keys(require('./vehicle.json').schemes).slice(1).join(' ')"); do for k in ext int; do
  node $repo/node_modules/tsx/dist/cli.mjs $repo/scripts/encode-texture.ts textures_master/${k}_$s.png export/${n}_${s}_$k.ktx2 $([ $k = ext ] && echo 2048 || echo 1024) | grep encode-texture &
done; done
ex 0 & ex 1 & ex 2 & wait
cat $t/0 $t/1 $t/2 | grep -E "^optimize" >source/lods.txt; ex manifest; ls -la export
