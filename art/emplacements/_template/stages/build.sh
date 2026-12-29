#!/usr/bin/env bash
# Build one state of a fixed gun: shape, runtime mesh, bakes, paint. Usage: build.sh <gun> [wreck] [from stage 1-4]
# The stages are the weapon template's. BLENDER names the binary. Package both states with package.py afterwards.
set -e
cd "$(dirname "$0")/../../../.."; S=art/weapons/_template/stages; t=$(mktemp -d)
export WEAPON=../emplacements/$1 VARIANT=$2; from=${3:-1}
r() { local n=$1; shift; env "$@" "$BLENDER" -b --factory-startup --python-exit-code 1 --python $S/$n.py >"$t/$n" 2>&1 || { tail -12 "$t/$n"; exit 1; }; grep -E "^\[0" "$t/$n" || true; }
[ "$from" -gt 1 ] || r 01_model NO_RENDER=${NO_RENDER:-1}
[ "$from" -gt 2 ] || { r 02_runtime A=; rm -f art/emplacements/$1/source/$2/maps/*; }
if [ "$from" -le 3 ]; then r 03_bake MAPS=ao SIZE=1024; r 03_bake MAPS=id SIZE=$([ -n "$2" ] && echo 2048 || echo 4096); r 03_bake MAPS=normal,wear,pos,nrm SIZE=2048; fi
r 04_texture VIEWS=$VIEWS
