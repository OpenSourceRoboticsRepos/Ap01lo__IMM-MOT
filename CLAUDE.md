# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

IMM-MOT (IROS 2025): a tracking-by-detection 3D multi-object tracker for nuScenes, built on top of
Poly-MOT. Pure Python/NumPy (+numba), CPU only, no neural network. It consumes a detector result file
(CenterPoint for val, LargeKernel3D for test) and outputs a nuScenes tracking submission, then runs the
official nuScenes tracking evaluation (AMOTA/AMOTP/IDS...).

Three contributions on top of Poly-MOT, all switched in `config/nusc_config.yaml`:
- **DBSE** (Distance-Based Score Enhancement) – `pre_processing/dbse.py`, called in `dataloader/nusc_loader.py`
  when `preprocessing.DBSE: True`; rescales detection scores by distance to the ego pose (needs a `NuScenes` object).
- **IMM filter** – `motion_module/kalman_filter.py::IMMFilter`, mixes 4 motion models (CV/CA/CTRA/BICYCLE via
  `motion_module/motion_model.py`) with per-class initial probabilities `motion_model.mu` and transition matrix `motion_model.M`.
  Selected per class with `motion_model.filter` (`IMMFilter` / `ExtendKalmanFilter` / `LinearKalmanFilter`).
- **Damping Window (DW)** life-cycle – `tracking/nusc_score_manage.py`, `tracking/nusc_trajectory.py`, selected per class
  with `life_cycle.algorithm` (`DW` or Poly-MOT's count-based `CB`).

Class ids (`data/script/NUSC_CONSTANT.py`): 0 bicycle, 1 bus, 2 car, 3 motorcycle, 4 pedestrian, 5 trailer, 6 truck.

## Pipeline

```
test.py  (argparse at import: --nusc_path --detection_path DIR --first_token_path --process)
 └─ for each file in detection_path:
      NuScenesloader(det.json, first_token.json, nusc, cfg)   # per frame: DBSE -> score filter -> NMS
      main(): Tracker(cfg).tracking(frame) per frame          # tracking/nusc_tracker.py: predict, 2-stage assoc., update, life cycle, output
      eval(): nuscenes TrackingEval(tracking_nips_2019, eval_set='val', v1.0-trainval)   (hard-coded)
```
Detection files must be chronologically ordered (`data/script/first_frame.py`, `reorder_detection.py`
produce the ordered file + first-frame token table; both need the full nuScenes trainval metadata).
`test.py` writes `./log/all.log` and `result/<time>/`.

## Docker (replication)

Added files (untracked): `Dockerfile`, `.dockerignore`, `docker/fetch_data.sh`, `docker/prepare_mini.py`, `docker/run_demo.py`.

```bash
bash docker/fetch_data.sh /path/imm_data           # public, no account: CenterPoint val dets (312 MB) + v1.0-mini metadata
docker build -t osrr/ap01lo__imm-mot:demo .
docker run --rm --name osrr_immmot -v /path/imm_data:/data:ro osrr/ap01lo__imm-mot:demo
```
The demo restricts the CenterPoint val detections to the 2 `mini_val` scenes (81 samples), orders them, runs the
upstream `test.main()` tracking loop and evaluates with `TrackingEval(eval_set='mini_val', v1.0-mini)` for
the full IMM-MOT config (`imm`) and an ablation baseline (`baseline`: DBSE off, IMM->EKF, DW->CB), then prints
`[demo] RESULT: PASS|FAIL`. The full val evaluation (paper numbers) needs nuScenes v1.0-trainval metadata (account required):
mount it at `/data/nuscenes` and run `python test.py --nusc_path /data/nuscenes --detection_path <dir>/ --first_token_path <json>`.

Notes: `filterpy` (used by `motion_module/kalman_filter.py`) is missing from `requirements.txt` and is installed in the Dockerfile;
`lap` is pinned to 0.5.14 (cp37 wheel). The demo stubs `nuscenes.nuscenes.MapMask` because only the v1.0-mini JSON tables
are fetched (map rasters are not needed for tracking/eval). Tracking runs ~1 fps per process on CPU (`test.py --process N` parallelises over sequences).
