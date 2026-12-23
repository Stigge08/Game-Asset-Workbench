#!/usr/bin/env bash
# Render the wreck's review views, three processes side by side: wreck_views.sh <asset dir> <tag> [_final]
X="${3:-}"; S="$(cd "$(dirname "$0")" && pwd)"; cd "$1"; N=$(basename "$PWD"); L=$(mktemp -d)
r() { "$BLENDER" -b "source/$N$X.blend" --python-exit-code 1 --python "$S/wreck_render.py" -- . "$2" "$3" "$4" ship >"$L/$1" 2>&1 || tail -8 "$L/$1"; grep -E '^\[(settle|clear)' "$L/$1"; }
T=$2; r 1 "$T" off hero,rear34,blast,low,engine & r 2 "$T" off hero_l,top,cab,parts,rim & r 3 "$T" on hero,rear34,right,roof & wait
