"""Headless IMM-MOT demo: track CenterPoint detections on nuScenes mini_val and evaluate
with the official nuScenes tracking metrics (v1.0-mini ground truth)."""
import argparse, copy, json, math, os, sys, time, yaml

ap = argparse.ArgumentParser()
ap.add_argument('--data', default='/data')
ap.add_argument('--out', default='/tmp/immmot')
ap.add_argument('--variants', default='imm,baseline', help='comma list of imm,baseline')
ap.add_argument('--min_amota', type=float, default=0.3)
a = ap.parse_args()

sys.path.insert(0, '/opt/imm'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir('/opt/imm')
sys.argv = ['test.py']                                # test.py parses argv at import time
import test as immtest                                # upstream entry point (main = tracking loop)
from dataloader.nusc_loader import NuScenesloader
from nuscenes.nuscenes import NuScenes
import nuscenes.nuscenes as _nn
_nn.MapMask = lambda *a, **k: None   # map rasters are not used by tracking/eval; only metadata tables are fetched
from nuscenes.eval.tracking.evaluate import TrackingEval
from nuscenes.eval.common.config import config_factory
from prepare_mini import prepare

nusc_root = os.path.join(a.data, 'nuscenes')
nusc = NuScenes(version='v1.0-mini', dataroot=nusc_root, verbose=True)
det_path, ft_path, nsamp = prepare(nusc, os.path.join(a.data, 'infos_val_10sweeps_withvelo_filter_True.json'),
                                   os.path.join(a.out, 'inputs'))
base_cfg = yaml.load(open('config/nusc_config.yaml'), Loader=yaml.Loader)


def make_cfg(variant):
    cfg = copy.deepcopy(base_cfg)
    if variant == 'baseline':        # ablation row 1: no DBSE, single-model EKF/LKF, count-based life cycle
        cfg['preprocessing']['DBSE'] = False
        cfg['motion_model']['filter'] = {k: ('ExtendKalmanFilter' if v == 'IMMFilter' else v)
                                         for k, v in cfg['motion_model']['filter'].items()}
        cfg['life_cycle']['algorithm'] = {k: 'CB' for k in cfg['life_cycle']['algorithm']}
    return cfg


summary, ok = {}, True
for variant in a.variants.split(','):
    cfg = make_cfg(variant)
    res_dir = os.path.join(a.out, variant); os.makedirs(res_dir, exist_ok=True)
    json.dump(cfg, open(os.path.join(res_dir, 'config.json'), 'w'))
    loader = NuScenesloader(det_path, ft_path, nusc if cfg['preprocessing']['DBSE'] else None, cfg)
    t0 = time.time()
    immtest.main(res_dir, 0, 1, loader)
    dt = time.time() - t0
    res = json.load(open(os.path.join(res_dir, 'results.json')))['results']
    ntr = sum(len(v) for v in res.values()); nid = len({b['tracking_id'] for v in res.values() for b in v})
    ev = TrackingEval(config=config_factory('tracking_nips_2019'), result_path=os.path.join(res_dir, 'results.json'),
                      eval_set='mini_val', output_dir=res_dir, verbose=True,
                      nusc_version='v1.0-mini', nusc_dataroot=nusc_root)
    m = ev.main(render_curves=False)
    summary[variant] = dict(frames=len(res), boxes=ntr, track_ids=nid, sec=round(dt, 1), fps=round(len(res) / dt, 1),
                            amota=m['amota'], amotp=m['amotp'], mota=m['mota'], recall=m['recall'],
                            ids=m['ids'], fp=m['fp'], fn=m['fn'], tp=m['tp'],
                            per_class_amota=m.get('label_metrics', {}).get('amota'))
    good = len(res) == nsamp and math.isfinite(m['amota']) and m['amota'] >= a.min_amota
    ok &= good

print('\n[demo] ===== IMM-MOT on nuScenes mini_val (CenterPoint detections, CPU) =====')
for k, s in summary.items():
    print(f"[demo] {k:8s}: frames={s['frames']} boxes={s['boxes']} ids={s['track_ids']} time={s['sec']}s ({s['fps']} fps) "
          f"AMOTA={s['amota']:.4f} AMOTP={s['amotp']:.4f} MOTA={s['mota']:.4f} recall={s['recall']:.4f} "
          f"TP={s['tp']} FP={s['fp']} FN={s['fn']} IDS={s['ids']}")
    print(f"[demo] {k:8s}: per-class AMOTA " + ' '.join(f"{c}={v:.3f}" for c, v in (s['per_class_amota'] or {}).items()))
json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1)
print(f"[demo] RESULT: {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
