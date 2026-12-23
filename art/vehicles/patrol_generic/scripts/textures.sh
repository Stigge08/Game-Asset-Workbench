#!/usr/bin/env bash
# Stage 07: paint both sheets side by side, then build the textured .blend. Usage: textures.sh [bake] [half]
#   bake   redo the UVs and data bakes first (needed after any geometry change)
cd "$(dirname "$0")/.."; n=$(basename "$PWD"); t=$(mktemp -d)
b() { "$BLENDER" -b "${@:2}" >"$t/$1" 2>&1 || { grep -vE "INFO|Info" "$t/$1" | tail -8; echo "failed: $1"; exit 1; }; grep -E "^\[" "$t/$1" | grep -v INFO; }
case " $* " in *" bake "*) b bake source/$n.blend --python-exit-code 1 --python scripts/uv_bake.py -- . ;; esac
b ext --python-exit-code 1 --python scripts/paint.py -- . ext "$@" & b int --python-exit-code 1 --python scripts/paint.py -- . int "$@" & wait
b blend source/${n}_uv.blend --python-exit-code 1 --python scripts/export.py -- . preview
