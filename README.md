# cv-cnr-multicam-parking-map

**Nine cameras, one parking lot, one 2D occupancy map.**
Every camera decides *occupied / free* for the slots it sees (YOLO11x with 2×2 tiled inference); slots seen by several
cameras are fused, and all 164 slots are drawn on one schematic map of the lot. Data: CNRPark+EXT (Pisa, 9 cameras,
sunny / overcast / rainy days, per-camera slot labels).

Split out of [cv-parking-occupancy-map](https://github.com/jiajiehsu/cv-parking-occupancy-map) (single camera →
2D map, PKLot), which this project extends to multiple cameras.

![one day, 9 cameras and the fused map](report/demo_fused.gif)

*2015-11-27 (a test day), one frame per 30 min. Left: the 9 cameras, each slot box coloured by that camera's own
decision (red occupied, green free). Right: all 164 slots on one map, decided by majority vote; X marks a slot where
the fused decision disagrees with the labels. Made by `tools/make_fused_video.py` from cached detections.*

## The lot and the cameras
![2D plan with camera positions](report/fig_plan_cameras.png)

*Schematic 2D plan of all 164 slots (colour = how many cameras see the slot) and the 9 cameras on the building, with
a fan to the slots each one sees. Camera positions are approximate: they are inferred from which slots appear near
the centre of each image (cameras 1, 2 and 9 look obliquely along the rows), not surveyed.*

![coverage of each camera](report/fig_camera_coverage.png)

*Coverage per camera. Camera 8 sees the most slots (54), camera 2 the fewest (9).*
![the nine camera views](report/fig_cameras.jpg)

*The 9 views with the dataset's slot boxes and global slot ids. The same id appears in several cameras.*

## Results
Slide deck: [report/CV_multicam_results.pptx](report/CV_multicam_results.pptx) (14 slides, built by `tools/make_slides.py`).

Threshold chosen on **3 selection days** (2015-11-12 sunny, 11-16 overcast, 11-21 rainy) and frozen for the other
**20 test days** (144,965 camera-slot labels, 4,081 full images).

| On slots seen by ≥ 2 cameras (test days) | Accuracy |
|---|---|
| One camera view (average) | 98.50 % |
| Nearest camera | 99.36 % |
| Most accurate camera per slot (chosen on selection days) | 99.44 % |
| Highest score / mean score | 99.13 % / 99.19 % |
| **Majority vote** | **99.50 %** (errors −67 %) |

- Single camera, all slots: 98.62 % (sunny 98.5, overcast 98.8, rainy 98.6). Camera 1, which looks along the rows,
  is the weakest (95.5 %); the others are 98.4–99.4 %.
- More views help: majority vote is 99.44 / 99.61 / 99.74 % for slots seen by 2 / 3 / 4 cameras; on rainy days
  fusion lifts 98.6 → 99.42 %.
- Upper bound: the cameras do not fire at the same moment, and their labels for the same slot in the same 30-min
  window disagree 1.7 % of the time (cars arriving / leaving between shots).
- The fused ground truth is the majority of the per-camera labels of a slot in a 30-min window (ties dropped).

![fusion results](report/fig_cnr_fusion.png)

## The map
The dataset has no plan of the lot. `tools/build_cnr_map.py` builds a schematic one from the shared slot ids:
5 rows (A along the building, B–E perpendicular slots), rows aligned with each other from what the cameras see near
their image centre (residual 0.2–0.4 slot widths). One ground-plane homography per camera does **not** work here —
the wide-angle lenses give errors up to ~200 px at the image corners (`tools/fit_cnr_map.py`, kept as the negative
result). Fusion itself only needs the shared slot ids, not the map geometry.

`experiments/cnr_check_shared_ids.py` checks that one id is one physical slot across cameras: crops of the same id
from 3–4 cameras show the same car, and the dataset's labels for the same id agree in 98.3 % of 51,160 multi-view
slot-windows.

<img src="report/fig_same_slot.jpg" width="420">

*Each row is one slot id seen by 3–4 cameras in the same 30-min window: the same car (or empty space) from different
angles. Slots 192 / 193 are hidden behind a tree in two cameras but visible in another — the case fusion is for.*


## Run
```bash
# Python 3.12; install PyTorch for your CUDA first, then
pip install -r requirements.txt
# data: CNRPark+EXT from http://cnrpark.it/ (also mirrored as releases of github.com/fabiocarrara/deep-parking):
#   data/cnrpark/CNRPark+EXT.csv, camera1..9.csv, FULL_IMAGE_1000x750/  (~1.1 GB)
python tools/build_cnr_map.py                       # schematic map -> configs/cnr_map.json
python experiments/cnr_detect.py --det yolo11x_tile # detections for all 4,081 images, cached, resumable (~1.5 h, 8 GB GPU)
python experiments/cnr_eval.py --det yolo11x_tile   # single camera + 5 fusion rules -> outputs/cnr/eval_*.json
python tools/make_figures.py                        # report figures
python tools/make_plan_figure.py                    # 2D plan with camera positions and coverage
python tools/make_fused_video.py --day 2015-11-27   # demo video / GIF (needs ffmpeg)
```

## Layout
```
src/detector.py   YOLO11 / OBB / SAM 3 detectors with optional 2x2 tiling (shared with cv-parking-occupancy-map)
tools/            schematic map, (failed) homography fit, figures
experiments/      detection cache, evaluation and fusion, slot-id check, camera contact sheet
configs/          cnr_map.json: slot positions, cameras that see each slot, approximate camera positions
report/           figures
```

## Licences
- Code: **AGPL-3.0** (uses Ultralytics YOLO, AGPL-3.0).
- **CNRPark+EXT**: G. Amato, F. Carrara, F. Falchi, C. Gennaro, C. Meghini, C. Vairo, *Deep learning for decentralized
  parking lot occupancy detection*, Expert Systems with Applications 72, 2017. ODbL v1.0. The figures and
  the demo GIF in `report/` contain a few frames of the dataset (produced works, attribution as above); the dataset
  itself is not redistributed here. `configs/cnr_map.json` is derived from the dataset's slot coordinates and is shared under
  ODbL v1.0.

Built with the help of an AI coding assistant; experiments, results and decisions were reviewed by the author.
