"""Demo video: one day of CNR-EXT, 9 cameras (3x3, slot boxes coloured by each camera's own decision) next to the
fused 2D map (majority vote). One frame per 30-min window. Uses cached detections and the frozen threshold.
usage: python tools/make_fused_video.py [--day 2015-11-27]   -> outputs/fused_<day>.mp4, report/demo_fused.gif"""
import csv, json, argparse, collections, os, subprocess
import numpy as np
import cv2

ap = argparse.ArgumentParser(); ap.add_argument("--day", default="2015-11-27"); ap.add_argument("--det", default="yolo11x_tile")
ap.add_argument("--ffmpeg", default="ffmpeg"); a = ap.parse_args()
R = "data/cnrpark"; S = 1000 / 2592; WD = {"S": "SUNNY", "O": "OVERCAST", "R": "RAINY"}
tau = json.load(open(f"outputs/cnr/eval_{a.det}.json"))["tau_single"]
M = json.load(open("configs/cnr_map.json"))["slots"]
boxes = {c: {int(r["SlotId"]): np.array([float(r[k]) for k in ("X", "Y", "W", "H")]) * S for r in csv.DictReader(open(f"{R}/camera{c}.csv"))} for c in range(1, 10)}
gt = {}
for r in csv.DictReader(open(f"{R}/CNRPark+EXT.csv")):
    if r["image_url"].startswith("CNR-EXT") and r["datetime"].startswith(a.day):
        gt[(int(r["camera"]), r["datetime"], int(r["slot_id"]))] = int(r["occupancy"])
dets = {}
for l in open(f"outputs/cnr/dets_{a.det}.jsonl", encoding="utf-8"):
    d = json.loads(l)
    if d["datetime"].startswith(a.day): dets[(d["camera"], d["datetime"])] = (d["weather"], np.array(d["boxes"]).reshape(-1, 5))

def scores(cam, B):                      # same rule as experiments/cnr_eval.py
    ids = sorted(boxes[cam]); Sb = np.array([[b[0], b[1], b[0] + b[2], b[1] + b[3]] for b in (boxes[cam][i] for i in ids)])
    area = (Sb[:, 2] - Sb[:, 0]) * (Sb[:, 3] - Sb[:, 1]); sc = np.zeros(len(ids))
    if len(B):
        ix = np.clip(np.minimum(B[:, None, 2], Sb[None, :, 2]) - np.maximum(B[:, None, 0], Sb[None, :, 0]), 0, None)
        iy = np.clip(np.minimum(B[:, None, 3], Sb[None, :, 3]) - np.maximum(B[:, None, 1], Sb[None, :, 1]), 0, None)
        cover = ix * iy / area[None]; best = cover.argmax(1)
        for k, j in enumerate(best):
            if cover[k, j] > 0: sc[j] = max(sc[j], cover[k, j] * B[k, 4])
    return dict(zip(ids, sc))

def binkey(dt):
    h, m = map(int, dt.split("_")[1].split(".")); return (h * 60 + m) // 30
bins = collections.defaultdict(dict)                       # bin -> cam -> datetime
for cam, dt in dets: bins[binkey(dt)][cam] = dt
OCC, FREE, UNK = (60, 60, 220), (70, 180, 70), (160, 160, 160)
PX = 9; xs = [s["x"] for s in M.values()]; MW = int((max(xs) + 6) * PX); MH = int(44 * PX)
frames = []; os.makedirs("outputs", exist_ok=True)
for b in sorted(bins):
    tiles = []; views = collections.defaultdict(dict); wthr = "S"
    for cam in range(1, 10):
        dt = bins[b].get(cam)
        if dt is None:
            tiles.append(np.full((300, 400, 3), 40, np.uint8)); continue
        wthr, B = dets[(cam, dt)]; d, hm = dt.split("_")
        im = cv2.imread(f"{R}/FULL_IMAGE_1000x750/{WD[wthr]}/{d}/camera{cam}/{d}_{hm.replace('.', '')}.jpg")
        for sid, s in scores(cam, B).items():
            occ = s >= tau; views[sid][cam] = occ
            x, y, w, h = boxes[cam][sid].astype(int)
            cv2.rectangle(im, (x, y), (x + w, y + h), OCC if occ else FREE, 3)
        cv2.putText(im, "cam %d  %s" % (cam, hm), (12, 46), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 255, 255), 4)
        tiles.append(cv2.resize(im, (400, 300)))
    grid = np.concatenate([np.concatenate(tiles[i:i + 3], 1) for i in (0, 3, 6)], 0)          # 1200 x 900
    mp = np.full((MH, MW, 3), 245, np.uint8); n_occ = n_err = n_gt = 0
    for sid_s, s in M.items():
        sid = int(sid_s); v = views.get(sid, {})
        x1 = int((s["x"] - s["w"] / 2) * PX); x2 = int((s["x"] + s["w"] / 2) * PX)
        y1 = int((40 - s["y"] - s["d"] / 2) * PX); y2 = int((40 - s["y"] + s["d"] / 2) * PX)
        if v:
            k = sum(v.values()); occ = k * 2 > len(v) or (k * 2 == len(v) and k > 0)
            col = OCC if occ else FREE; n_occ += occ
        else:
            occ = None; col = UNK
        cv2.rectangle(mp, (x1, y1), (x2, y2), col, -1); cv2.rectangle(mp, (x1, y1), (x2, y2), (90, 90, 90), 1)
        labs = [gt[(c, bins[b][c], sid)] for c in v if (c, bins[b][c], sid) in gt]
        if labs and occ is not None and sum(labs) * 2 != len(labs):
            n_gt += 1; g = sum(labs) * 2 > len(labs)
            if g != occ:
                n_err += 1; cv2.line(mp, (x1, y1), (x2, y2), (0, 0, 0), 2); cv2.line(mp, (x1, y2), (x2, y1), (0, 0, 0), 2)
        if len(v) >= 2: cv2.circle(mp, (x2 - 6, y1 + 6), 3, (255, 255, 255), -1)
    mp = cv2.resize(mp, (900, int(900 * MH / MW)))
    panel = np.full((900, 900, 3), 255, np.uint8); oy = 170; panel[oy:oy + mp.shape[0]] = mp
    hh, mm = divmod(b * 30, 60)
    for k, (t, sz) in enumerate([("Fused 2D map (majority vote of 9 cameras)", 0.85), ("%s  %02d:%02d-%02d:%02d  %s" % (a.day, hh, mm, hh + (mm + 30) // 60, (mm + 30) % 60, WD[wthr].lower()), 0.8),
                                 ("occupied %d / 164    errors vs labels: %d / %d" % (n_occ, n_err, n_gt), 0.8)]):
        cv2.putText(panel, t, (20, 45 + 40 * k), cv2.FONT_HERSHEY_SIMPLEX, sz, (20, 20, 20), 2)
    ly = oy + mp.shape[0] + 50
    for k, (c, t) in enumerate([(OCC, "occupied"), (FREE, "free"), (UNK, "no view")]):
        cv2.rectangle(panel, (20 + 210 * k, ly - 18), (45 + 210 * k, ly + 4), c, -1); cv2.putText(panel, t, (55 + 210 * k, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (20, 20, 20), 2)
    cv2.putText(panel, "white dot = seen by 2+ cameras, X = wrong", (20, ly + 45), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (20, 20, 20), 2)
    cv2.putText(panel, "bottom row (A) = along the building, cameras on the building", (20, ly + 85), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (90, 90, 90), 1)
    frames.append(np.concatenate([grid, panel], 1))
    print("%02d:%02d occupied %d, errors %d/%d" % (hh, mm, n_occ, n_err, n_gt), flush=True)
out = f"outputs/fused_{a.day}.mp4"
vw = cv2.VideoWriter("outputs/_fused_raw.mp4", cv2.VideoWriter_fourcc(*"mp4v"), 1.5, (frames[0].shape[1], frames[0].shape[0]))
for f in frames: vw.write(f)
vw.release()
subprocess.run([a.ffmpeg, "-y", "-loglevel", "error", "-i", "outputs/_fused_raw.mp4", "-vf", "scale=1400:-2", "-c:v", "libx264", "-crf", "26",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
subprocess.run([a.ffmpeg, "-y", "-loglevel", "error", "-i", "outputs/_fused_raw.mp4", "-vf",
                "fps=1.5,scale=900:-1:flags=lanczos,split[x][y];[x]palettegen=max_colors=96[p];[y][p]paletteuse=dither=bayer", "report/demo_fused.gif"], check=True)
os.remove("outputs/_fused_raw.mp4"); cv2.imwrite("report/fig_fused_frame.jpg", cv2.resize(frames[len(frames) // 2], (1400, 600)), [cv2.IMWRITE_JPEG_QUALITY, 85])
print("written", out, "report/demo_fused.gif", len(frames), "frames")
