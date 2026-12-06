# IMM-MOT (IROS 2025) -- CPU-only Docker replication
#
# Pure-Python 3D MOT (tracking-by-detection) on nuScenes. No GPU / no neural network:
# it consumes published CenterPoint detections and runs the IMM-MOT tracker + the official
# nuScenes tracking evaluation (AMOTA etc.).
#
# 1) fetch public data on the host (no account needed; ~312 MB + ~4.2 GB streamed, ~0.4 GB kept):
#      bash docker/fetch_data.sh /path/to/imm_data
#    -> /path/to/imm_data/nuscenes/v1.0-mini/*.json   (metadata tables only, streamed out of v1.0-mini.tgz)
#    -> /path/to/imm_data/infos_val_10sweeps_withvelo_filter_True.json (CenterPoint val detections, Poly-MOT link)
# 2) build + run (tracks the 2 nuScenes mini_val scenes, evaluates with v1.0-mini GT,
#    full IMM-MOT config and the Poly-MOT-like ablation baseline [no DBSE, no IMM, no DW]):
#      docker build -t osrr/ap01lo__imm-mot:demo .
#      docker run --rm --name osrr_immmot -v /path/to/imm_data:/data:ro osrr/ap01lo__imm-mot:demo
#    prints "[demo] RESULT: PASS|FAIL".
#    Variants:  ... osrr/ap01lo__imm-mot:demo python /opt/demo/run_demo.py --variants imm
#    Full val set (needs nuScenes v1.0-trainval metadata, account required) : mount it and run
#      python test.py --nusc_path /data/nuscenes ... (see CLAUDE.md)
FROM python:3.7-slim-bullseye

ENV DEBIAN_FRONTEND=noninteractive PIP_NO_CACHE_DIR=1 MPLBACKEND=Agg PYTHONUNBUFFERED=1
# versions contemporary with python 3.7 / motmetrics 1.1.3 (required by nuScenes tracking eval)
RUN pip install numpy==1.21.6 && pip install scipy==1.7.3 pandas==1.3.5 numba==0.56.4 sympy==1.10.1 \
        motmetrics==1.1.3 shapely==1.8.5.post1 pyquaternion==0.9.9 pyyaml==6.0.1 tqdm filterpy==1.4.5 lap==0.5.14 \
        matplotlib==3.5.3 opencv-python-headless==4.8.1.78 \
    && pip install --no-deps nuscenes-devkit==1.1.10 \
    && pip install descartes fire scikit-learn==1.0.2 Pillow==9.5.0 cachetools

COPY . /opt/imm
COPY docker/run_demo.py docker/prepare_mini.py /opt/demo/
WORKDIR /opt/imm
CMD ["python", "/opt/demo/run_demo.py"]
