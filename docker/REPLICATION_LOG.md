---
venue: IROS
year: 2025
repo: Ap01lo__IMM-MOT
url: https://github.com/Ap01lo/IMM-MOT
commit: 2494f0d
paper: "IMM-MOT: A Novel 3D Multi-object Tracking Framework with Interacting Multiple Model Filter"
languages: Python
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, .dockerignore, docker/fetch_data.sh, docker/prepare_mini.py, docker/run_demo.py
base_image: python:3.7-slim-bullseye
gpu_required: "no"
data: downloaded CenterPoint nuScenes val detections (312 MB, public Google Drive link from README) + nuScenes v1.0-mini metadata tables (33 MB, streamed out of the public v1.0-mini.tgz, no account)
demo: IMM-MOT tracker (DBSE + IMM filter + Damping Window) on CenterPoint detections for the 2 nuScenes mini_val scenes, official nuScenes tracking eval, plus ablation baseline (no DBSE/IMM/DW)
run_command: bash docker/fetch_data.sh /path/imm_data && docker build -t osrr/ap01lo__imm-mot:demo . && docker run --rm --name osrr_immmot -v /path/imm_data:/data:ro osrr/ap01lo__imm-mot:demo
result: partial
result_detail: "nuScenes mini_val (2 scenes, 81 frames, 13073 CenterPoint boxes): IMM-MOT AMOTA 0.825 AMOTP 0.326 IDS 4; baseline AMOTA 0.830 IDS 7; RESULT: PASS (full val set not run: trainval metadata needs an account)"
fixes: add missing filterpy dependency; lap 0.5.14 wheel for py3.7; stub nuscenes MapMask (only JSON tables fetched); build mini_val ordered detection file + first-token table without trainval metadata; eval with v1.0-mini/mini_val instead of hard-coded trainval/val
image_size: 880 MB
build_minutes: 2
work_minutes: 30
date: "2026-12-06"
---

## Summary

IMM-MOT is a pure-Python (NumPy/numba) tracking-by-detection 3D MOT for nuScenes built on Poly-MOT; it needs no GPU
and no network inference. It was containerized on `python:3.7-slim-bullseye` (the `environment.yaml` Python version)
and run end-to-end CPU-only: published CenterPoint val detections -> DBSE score enhancement, score filter, NMS ->
IMM-filter tracker with Damping-Window life cycle -> official nuScenes `TrackingEval`. Because nuScenes trainval
metadata requires an account (not registered, per instructions), evaluation was done on the publicly downloadable
nuScenes **v1.0-mini** split: its 2 `mini_val` scenes are part of the val split, so the CenterPoint val detection file covers them.
Result: AMOTA 0.825 for IMM-MOT (0.830 for the ablation baseline), `[demo] RESULT: PASS`.

## Repository

- Entry point `test.py` (argparse at import time; loops over detection files, `main()` = tracking loop, `eval()` = nuScenes
  `TrackingEval` hard-coded to `v1.0-trainval`/`val`). Config `config/nusc_config.yaml`.
- Contributions: `pre_processing/dbse.py` (DBSE), `motion_module/kalman_filter.py::IMMFilter` (IMM over CV/CA/CTRA/BICYCLE),
  `tracking/nusc_score_manage.py` + `nusc_trajectory.py` (Damping Window, `life_cycle.algorithm: DW`).
- `data/script/first_frame.py` / `reorder_detection.py` prepare the ordered detection file + first-frame token table
  (need nuScenes trainval metadata). No Docker files, no tests.

## Steps

1. Read README/code. Detection source: Google Drive folder from the README contains one file,
   `infos_val_10sweeps_withvelo_filter_True.json` (311,732,578 bytes, 6019 val samples), directly downloadable.
   nuScenes `v1.0-mini.tgz` is served publicly (HTTP 200, 4.17 GB) without login; the JSON tables are at the start
   of the archive, so `curl | tar -x --wildcards 'v1.0-mini/*'` extracts them (33 MB) and the stream can be stopped.
2. Wrote `Dockerfile` (python 3.7, numpy 1.21.6, pandas 1.3.5, numba 0.56.4, motmetrics 1.1.3, nuscenes-devkit 1.1.10 with
   `--no-deps` + its light deps, opencv-headless). A first attempt with `apt-get install libgl1` hit a transient
   `404 Not Found` on bullseye-security (`libglapi-mesa`); dropped apt entirely (headless opencv suffices).
3. `docker/prepare_mini.py`: orders the CenterPoint detections of the `mini_val` scenes chronologically and writes the
   first-token table (same format as the upstream scripts). `docker/run_demo.py`: imports upstream `test.py`
   (`main()` tracking loop unchanged), runs it single-process, then `TrackingEval(eval_set='mini_val', nusc_version='v1.0-mini')`.
4. First run: `ModuleNotFoundError: No module named 'filterpy'` (used by `kalman_filter.py`, not in `requirements.txt`);
   `lap` (imported by `utils/matching.py`) also not installed -> added `filterpy==1.4.5`, `lap==0.5.14` (cp37 wheel).
5. Second run: `AssertionError: map mask /data/nuscenes/maps/....png does not exist` (devkit 1.1.10 loads map rasters
   in `NuScenes.__init__`) -> stubbed `nuscenes.nuscenes.MapMask` in the demo driver (maps unused).
6. Third run: tracking + eval completed (AMOTA 0.825); fixed a KeyError in my summary code (`label_metrics[metric][class]`).
7. Final run PASS, also running an ablation `baseline` variant (DBSE off, IMMFilter -> ExtendKalmanFilter, DW -> CB,
   i.e. ablation row 1 ~ Poly-MOT).

## Result

Host load during run: `load average: 9.27, 9.24, 8.75` (16 cores, other replications running); container wall time 231 s.

```
[demo] mini_val: 2 scenes, 81 samples, 13073 CenterPoint boxes (of 6019 val samples in the detection file)
[demo] ===== IMM-MOT on nuScenes mini_val (CenterPoint detections, CPU) =====
[demo] imm     : frames=81 boxes=8303 ids=852 time=97.4s (0.8 fps) AMOTA=0.8251 AMOTP=0.3257 MOTA=0.7684 recall=0.8303 TP=3340.0 FP=456.0 FN=325.0 IDS=4.0
[demo] imm     : per-class AMOTA bicycle=0.454 bus=1.000 car=0.856 motorcycle=0.866 pedestrian=0.860 trailer=nan truck=0.916
[demo] baseline: frames=81 boxes=8114 ids=794 time=57.0s (1.4 fps) AMOTA=0.8303 AMOTP=0.3268 MOTA=0.7723 recall=0.8224 TP=3321.0 FP=445.0 FN=341.0 IDS=7.0
[demo] baseline: per-class AMOTA bicycle=0.482 bus=1.000 car=0.862 motorcycle=0.855 pedestrian=0.869 trailer=nan truck=0.914
[demo] RESULT: PASS
```

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/Ap01lo__IMM-MOT.git
cd Ap01lo__IMM-MOT
bash docker/fetch_data.sh /path/imm_data        # 312 MB download + 4.2 GB stream (stop-able after the JSON tables)
docker build --progress=plain -t osrr/ap01lo__imm-mot:demo .
docker run --rm --name osrr_immmot -v /path/imm_data:/data:ro osrr/ap01lo__imm-mot:demo
# only IMM-MOT:  ... osrr/ap01lo__imm-mot:demo python /opt/demo/run_demo.py --variants imm
```
Data used here: `/data/ecervera/replication_scratch/Ap01lo__IMM-MOT/imm_data`.

## Limitations / notes

- Paper numbers (val AMOTA 73.8 on 150 scenes) were not reproduced: the full val evaluation needs nuScenes v1.0-trainval
  metadata, which requires a nuScenes account (not registered). mini_val is only 2 scenes / 81 frames, no trailers, so
  AMOTA is not comparable and the IMM vs. baseline difference (0.825 vs 0.830) is within noise; the ablation gains in the
  paper (+0.7 AMOTA) cannot be checked at this scale.
- The v1.0-mini download is public (no sign-up) but nuScenes data is under CC BY-NC-SA terms; only metadata tables were kept.
- `docker/fetch_data.sh` streaming of the 4.2 GB tarball runs to completion; in this replication it was stopped after
  the JSON tables had been extracted.
- CPU throughput ~0.8 fps single process with IMM (1.4 fps baseline) under host load ~9; `test.py --process N` parallelises.
- No upstream files modified; `test.py`'s `eval()` is bypassed only because it hard-codes trainval/val.
- Reviewer note (result changed from success to partial): the tracker runs on public CenterPoint detections, but only on nuScenes mini_val (2 scenes, 81 frames), because the full trainval metadata needs an account. At that scale the ablation baseline scores as well as IMM-MOT (AMOTA 0.830 vs 0.825), so the paper's main claim (that the IMM filter, DBSE and DW improve tracking, giving AMOTA 73.8 on val) was not checked.
