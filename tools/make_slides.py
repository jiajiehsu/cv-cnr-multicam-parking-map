"""Build report/CV_multicam_results.pptx (16:9) from report/ figures and outputs/cnr results.
usage: python tools/make_slides.py"""
import json
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

R = "report/"
E = json.load(open("outputs/cnr/eval_yolo11x_tile.json")); B = json.load(open("outputs/cnr/error_breakdown.json"))
pct = lambda v: "%.2f%%" % (100 * v)
p = Presentation(); p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
BL = p.slide_layouts[6]

def slide(title, notes=""):
    s = p.slides.add_slide(BL)
    tf = s.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.9)).text_frame
    tf.text = title; r = tf.paragraphs[0].runs[0]; r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = RGBColor(0x1f, 0x3a, 0x5f)
    if notes: s.notes_slide.notes_text_frame.text = notes
    return s

def bullets(s, items, x, y, w, h, size=18):
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame; tf.word_wrap = True
    for i, t in enumerate(items):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); lvl = 1 if t.startswith("  ") else 0
        para.text = ("– " if lvl else "• ") + t.strip(); para.level = lvl
        para.runs[0].font.size = Pt(size - 3 * lvl); para.space_after = Pt(6)

def table(s, rows, x, y, w, colw=None, size=14, bold_row=None):
    t = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.4 * len(rows))).table
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = str(v)
            for para in c.text_frame.paragraphs:
                for run in para.runs: run.font.size = Pt(size); run.font.bold = (i == 0 or i == bold_row)
    if colw:
        for j, cw in enumerate(colw): t.columns[j].width = Inches(cw)

def img(s, path, x, y, w=None, h=None):
    s.shapes.add_picture(R + path, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)

sc = E["single_camera"]; fu = E["fusion"]; so = E["single_on_multi_view"]; nv = E["by_n_views_majority"]

# 1
s = slide("Many Cameras → One 2D Parking Map")
bullets(s, ["Group 1 · CV Term Project · extension of the single-camera system (video → per-slot occupancy → 2D map)",
            "One parking lot watched by 9 cameras: each camera decides occupied / free for the slots it sees, slots seen by several cameras are fused, all 164 slots shown on one map",
            "Data: CNRPark+EXT (CNR Pisa), 23 days, sunny / overcast / rainy, per-camera slot labels",
            "Result: majority vote of 2–4 cameras cuts slot errors by 67 % (98.50 % → 99.50 %) on 20 unseen days"], 0.6, 1.6, 12, 5, 22)

# 2
s = slide("Why several cameras?", "In the single-camera PKLot experiment the main residual errors were far, small cars and occlusion. "
          "A real lot is usually covered by several cameras with overlapping views; the question is how much fusing them helps and which rule to use.")
img(s, "fig_same_slot.jpg", 8.6, 1.2, h=5.9)
bullets(s, ["One camera cannot see everything: trees, other cars and the viewing angle hide some slots",
            "In this lot 114 of 164 slots are seen by 2–4 cameras, so their decisions can be compared and combined",
            "Right: each row is one slot id seen by 3–4 cameras in the same 30-min window — the same car (or empty space) from different angles",
            "  Slots 192 / 193 are hidden behind a tree in two cameras but visible in a third",
            "Questions: (1) how good is one camera? (2) which fusion rule works? (3) does it hold in rain?"], 0.5, 1.4, 7.9, 5.6, 18)

# 3
s = slide("Data & protocol")
table(s, [["", "Value"],
          ["Dataset", "CNRPark+EXT (Amato et al., ESWA 2017, ODbL v1.0)"],
          ["Cameras / slots", "9 cameras, 164 slots (global slot ids shared by all cameras)"],
          ["Images", "4,081 full images 1000×750, one per camera about every 30 min"],
          ["Labels", "144,965 camera-slot labels (occupied / free)"],
          ["Selection days (tuning)", "2015-11-12 sunny, 11-16 overcast, 11-21 rainy"],
          ["Test days (frozen settings)", "20 days: 9 sunny, 6 overcast, 5 rainy"]], 0.5, 1.3, 12.3, colw=[3.3, 9.0], size=15)
bullets(s, ["Only the occupancy threshold is chosen, on the 3 selection days; everything then runs unchanged on the 20 test days",
            "Cameras are not synchronised: frames are grouped into 30-min windows (one frame per camera per window)",
            "Fused ground truth = majority of the per-camera labels of a slot in a window (ties dropped)"], 0.6, 4.6, 12.2, 2.6, 17)

# 4
s = slide("The nine camera views")
img(s, "fig_cameras.jpg", 0.5, 1.1, h=6.2)
bullets(s, ["Yellow: dataset slot boxes", "Red: global slot id", "Cameras 1–9, one frame of 2015-11-12", "Wide-angle lenses, oblique views, trees, lamp posts"], 9.0, 1.6, 4.1, 4, 15)

# 5
s = slide("2D plan of the lot and camera positions",
          "The dataset gives only small square boxes per slot and no plan of the lot. A single ground-plane homography per camera fails: the wide-angle lenses give "
          "reprojection errors up to ~200 px at the image corners (tools/fit_cnr_map.py). The schematic plan uses straight rows of equal-width slots, ordered by slot id, "
          "and aligns the rows with what each camera sees near its image centre (residual 0.2–0.4 slot widths). Camera positions are inferred, not surveyed.")
img(s, "fig_plan_cameras.png", 0.4, 1.1, w=12.5)
bullets(s, ["Schematic plan built from the shared slot ids: 5 rows, 164 slots; colour = number of cameras that see a slot",
            "Camera positions are approximate (inferred from which slots sit at each image centre); fusion only needs the slot ids, not the geometry",
            "One homography per camera failed (lens distortion, errors up to ~200 px) → kept as a negative result"], 0.5, 6.15, 12.3, 1.3, 13)

# 6
s = slide("What each camera covers")
img(s, "fig_camera_coverage.png", 0.4, 1.1, w=9.3)
bullets(s, ["Camera 8 sees the most slots (54), camera 2 the fewest (9)",
            "Cameras 1, 2 and 9 look along the rows from the ends (steep angle)",
            "Every slot is seen by at least one camera; 70 % by two or more"], 9.9, 1.6, 3.2, 5, 15)

# 7
s = slide("Method", "Detector and tiling are the same as in the single-camera project (src/detector.py). Score per slot = max over the detections assigned to it of "
          "(fraction of the slot box covered) × confidence; each detection is assigned only to the slot it covers most. Threshold 0.14 chosen on the selection days.")
bullets(s, ["Per camera, per frame",
            "  YOLO11x (COCO car / truck / bus), 1920 px input, 2×2 overlapping tiles + full frame, NMS",
            "  Each detection goes to the one slot box it covers most; slot score = cover × confidence",
            "  Occupied if score ≥ τ (τ = %.2f, chosen on the selection days)" % E["tau_single"],
            "Fusion, per slot and 30-min window, over the cameras that see the slot",
            "  Nearest camera: the camera with the largest slot box",
            "  Best camera: the camera that was most accurate for this slot on the selection days",
            "  Majority vote of the cameras' decisions (tie → mean score ≥ τ)",
            "  Max score / mean score ≥ τ' (τ' chosen on the selection days)",
            "Detections are computed once and cached (4,081 images, ~1.5 h on an RTX 4060 Ti); fusion runs on CPU in seconds"], 0.6, 1.3, 12.2, 6, 18)

# 8
s = slide("Result 1 – one camera")
img(s, "fig_per_camera.png", 0.3, 1.2, w=7.6)
bullets(s, ["All slots, test days: %s  (selection days %s)" % (pct(sc["test"]), pct(sc["selection"])),
            "Weather barely matters: sunny %s, overcast %s, rainy %s" % (pct(sc["per_weather_test"]["S"]), pct(sc["per_weather_test"]["O"]), pct(sc["per_weather_test"]["R"])),
            "Camera 1 is the weak one (%s): it looks along the rows, so neighbouring cars overlap" % pct(sc["per_camera_test"]["1"]),
            "On the slots seen by ≥ 2 cameras one view is right %s of the time — the baseline for fusion" % pct(so["all"])], 8.1, 1.4, 5.0, 5.5, 16)

# 9
s = slide("Result 2 – fusing the cameras")
img(s, "fig_cnr_fusion.png", 1.6, 1.1, w=10.0)
table(s, [["Slots seen by ≥ 2 cameras (test days)", "Accuracy", "Error rate"],
          ["One camera view (average)", pct(so["all"]), pct(1 - so["all"])],
          ["Nearest camera", pct(fu["nearest"]["test_multi_view_slots"]), pct(1 - fu["nearest"]["test_multi_view_slots"])],
          ["Best camera per slot (from selection days)", pct(fu["best_single"]["test_multi_view_slots"]), pct(1 - fu["best_single"]["test_multi_view_slots"])],
          ["Max score / mean score", "%s / %s" % (pct(fu["max_score"]["test_multi_view_slots"]), pct(fu["mean_score"]["test_multi_view_slots"])), ""],
          ["Majority vote", pct(fu["majority"]["test_multi_view_slots"]), pct(1 - fu["majority"]["test_multi_view_slots"])]],
      0.5, 4.75, 8.2, colw=[4.6, 1.8, 1.8], size=12, bold_row=5)
bullets(s, ["Majority vote: errors −67 %", "Simple vote beats score-based rules", "More views → fewer errors: 2 / 3 / 4 cameras → %s / %s / %s" %
            (pct(nv["2"]["majority"]), pct(nv["3"]["majority"]), pct(nv["4"]["majority"]))], 8.9, 4.8, 4.3, 2.4, 14)

# 10
s = slide("Result 3 – weather")
img(s, "fig_weather.png", 0.3, 1.2, w=7.6)
w1, w2 = so["by_weather"], fu["majority"]["test_by_weather_multi"]
bullets(s, ["Fusion helps in every weather: sunny %s → %s, overcast %s → %s, rainy %s → %s" % (pct(w1["S"]), pct(w2["S"]), pct(w1["O"]), pct(w2["O"]), pct(w1["R"]), pct(w2["R"])),
            "Tiled YOLO11x is already robust to rain here (single camera 98.5 %)",
            "Test split: 9 sunny, 6 overcast, 5 rainy days (no night images in the dataset)"], 8.1, 1.4, 5.0, 5.5, 16)

# 11
s = slide("Demo – one test day (2015-11-27), 9 cameras and the fused map",
          "One frame per 30-min window. Left: the nine cameras, each slot box coloured by that camera's own decision. Right: all 164 slots on the plan, decided by majority vote; "
          "X = fused decision disagrees with the labels. Most frames have 0–2 errors out of ~164. Click to play in slideshow mode.")
s.shapes.add_movie(R + "demo_fused_day.mp4", Inches(0.9), Inches(1.15), Inches(11.5), Inches(4.93),
                   poster_frame_image=R + "fused_poster.jpg", mime_type="video/mp4")
bullets(s, ["Left: each camera's own decision per slot (red occupied, green free)   Right: fused map; X = wrong vs labels; white dot = seen by 2+ cameras"], 0.6, 6.25, 12.2, 1, 14)

# 12
s = slide("Error analysis – what is left",
          "Breakdown of the %d majority-vote errors on the test days (slots seen by >= 2 cameras). The row effect is a hypothesis: rows B and C form a double row seen "
          "obliquely, where a car's box can spill into the slot behind it." % B["errors"])
bullets(s, ["%d errors in %s slot-windows (seen by ≥ 2 cameras, test days)" % (B["errors"], format(B["multi_view_slot_windows"], ",")),
            "Mostly false 'occupied' (%d) rather than missed cars (%d)" % (B["false_occupied"], B["missed_cars"]),
            "Only %d (%d %%) are in windows where the cameras' own labels disagree (car arrived / left between shots) → timing is not the main cause" %
            (B["errors_where_camera_labels_disagree"], round(100 * B["errors_where_camera_labels_disagree"] / B["errors"])),
            "Error rate by row: A %s, B %s, C %s, D %s, E %s" % tuple(pct(B["error_rate_by_row"][k]) for k in "ABCDE"),
            "  The middle double row (B, C) is worst; hypothesis: seen obliquely, a car's box spills into the slot behind it → false 'occupied'",
            "  Next step to test it: score only the lower part of each box (ground footprint), as in the PKLot pipeline"], 0.6, 1.4, 12.2, 5.8, 18)

# 13
s = slide("Limitations")
bullets(s, ["Fused ground truth comes from the same per-camera labels (majority); 30-min windows mix frames taken minutes apart",
            "The 2D plan is schematic; camera positions are inferred, not surveyed — fine for display and fusion by id, not for measuring distances",
            "Slot ids shared across cameras are given by the dataset; a new site needs this association (or a calibrated map) to be built",
            "One site, daytime only; only the threshold was tuned — no training on this lot",
            "Detection is slow (YOLO11x tiled ≈ 1 image/s on 8 GB GPU) — fine for 30-min snapshots, not for video rates"], 0.6, 1.4, 12.2, 5.8, 19)

# 14
s = slide("Conclusions")
bullets(s, ["Nine cameras fused into one 2D map of 164 slots, settings frozen on 3 days, tested on 20 unseen days",
            "One camera: %s; majority vote of 2–4 cameras: %s on the shared slots (errors −67 %%)" % (pct(so["all"]), pct(fu["majority"]["test_multi_view_slots"])),
            "A simple majority vote beats choosing the nearest or the 'best' camera and score averaging",
            "More cameras per slot → fewer errors; fusion helps most where one view is weak (camera 1, occlusions)",
            "Remaining errors are mostly false 'occupied' in the obliquely seen middle rows, not camera timing",
            "Code and figures: github.com/jiajiehsu/cv-cnr-multicam-parking-map"], 0.6, 1.4, 12.2, 5.8, 20)

p.save(R + "CV_multicam_results.pptx"); print("saved", R + "CV_multicam_results.pptx", len(p.slides), "slides")
