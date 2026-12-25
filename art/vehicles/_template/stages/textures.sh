#!/usr/bin/env bash
# Stage 07: paint the sheets side by side, then build the textured .blend. Usage: textures.sh [bake] [half]
#   bake   redo the UVs and data bakes first (needed after any geometry change)
# ASSET_DIR names the asset. The painter is the vehicle's own; a wreck has one sheet and paint_wreck.py.
S="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"; cd "${ASSET_DIR:?set ASSET_DIR to the asset folder}"; M="$(node "$S/model_dir.mjs" .)"; n=$(basename "$PWD"); t=$(mktemp -d)
b() { "$BLENDER" -b "${@:2}" >"$t/$1" 2>&1 || { grep -vE "INFO|Info" "$t/$1" | tail -8; echo "failed: $1"; exit 1; }; grep -E "^\[" "$t/$1" | grep -v INFO || true; }
case " $* " in *" bake "*) b bake source/$n.blend --python-exit-code 1 --python "$S/uv_bake.py" -- . ;; esac
if grep -q '"wreck"' vehicle.json; then b burnt --python-exit-code 1 --python "$M/paint_wreck.py" -- .
elif [ "$(node -p "(require('./vehicle.json').texture?.sheets ?? []).length")" = 1 ]; then b body --python-exit-code 1 --python "$M/paint.py" -- . "$@"
else b ext --python-exit-code 1 --python "$M/paint.py" -- . ext "$@" & b int --python-exit-code 1 --python "$M/paint.py" -- . int "$@" & wait; fi
b blend source/${n}_uv.blend --python-exit-code 1 --python "$S/export.py" -- . preview
