#!/usr/bin/env bash
# Fetch the public data used by the demo (no registration needed).
#  - CenterPoint nuScenes val detections (Google Drive link given in the IMM-MOT / Poly-MOT README), 312 MB
#  - nuScenes v1.0-mini metadata tables, streamed out of the public v1.0-mini.tgz (4.2 GB stream,
#    only v1.0-mini/*.json, ~40 MB, is written to disk)
set -euo pipefail
OUT=${1:-./imm_data}
mkdir -p "$OUT/nuscenes"
DET="$OUT/infos_val_10sweeps_withvelo_filter_True.json"
[ -s "$DET" ] || curl -L "https://drive.usercontent.google.com/download?id=1nh1qBQXhADPtMjK2QOsPGAcGzdvqZzme&export=download&confirm=t" -o "$DET"
[ -s "$OUT/nuscenes/v1.0-mini/sample.json" ] || \
  curl -sL https://www.nuscenes.org/data/v1.0-mini.tgz | tar -xzf - -C "$OUT/nuscenes" --wildcards 'v1.0-mini/*'
ls -la "$OUT" "$OUT/nuscenes/v1.0-mini"
