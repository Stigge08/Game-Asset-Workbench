#!/usr/bin/env bash
# Seat check for every seat in the vehicle's `seating`: measuring runs all at once, rendering two at a time (more gave broken images). Usage: seat_check.sh [measure|render] [character glb]
S="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"; cd "${ASSET_DIR:?set ASSET_DIR to the asset folder}"
mode=${1:-measure}; char=${2:-../../characters/rugged_operator/export/rugged_operator_lod0.glb}; tmp=$(mktemp -d)
seats=$(node -p "Object.keys(require('./vehicle.json').seating).filter((k) => k !== 'comment').join(' ')")
i=0
for s in $seats; do
  i=$((i + 1))
  "$BLENDER" -b "source/$(basename "$PWD").blend" --python-exit-code 1 --python "$S/seat_check.py" -- . "$char" $s "$mode" >"$tmp/$s" 2>&1 || echo "failed: $s" >>"$tmp/$s" &
  [ "$mode" = render ] && [ $((i % 2)) = 0 ] && wait
done; wait
for s in $seats; do if grep -q "^failed" "$tmp/$s"; then tail -15 "$tmp/$s"; else sed -n '/^===/,/result:/p' "$tmp/$s"; fi; done
