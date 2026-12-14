"""Where do the remaining majority-vote errors come from? (test days, slots seen by >= 2 cameras)
Splits errors into: cameras' own labels disagree in that window (timing: car arrived/left between shots) vs labels agree.
Also: errors by row (A near building ... E far)."""
import json, runpy, sys, collections
sys.argv = ["cnr_eval.py"]
ns = runpy.run_path("experiments/cnr_eval.py")
items, SEL, tau, fused = ns["items"], ns["SEL_DAYS"], ns["tau"], ns["fused"]
row = {int(k): v["row"] for k, v in json.load(open("configs/cnr_map.json"))["slots"].items()}
n = err = err_dis = n_dis = 0; by_row = collections.defaultdict(lambda: [0, 0]); fp = fn = 0
for (day, b, sid), views, y in items:
    if day in SEL or len(views) < 2: continue
    ns["sid_cur"] = sid
    p = bool(fused(views, "majority", tau)); dis = len({l for s, l in views.values()}) > 1
    n += 1; n_dis += dis; by_row[row[sid]][0] += 1
    if p != y:
        err += 1; err_dis += dis; by_row[row[sid]][1] += 1; fp += p and not y; fn += (not p) and y
out = {"multi_view_slot_windows": n, "errors": err, "errors_where_camera_labels_disagree": err_dis,
       "share_windows_with_label_disagreement": round(n_dis / n, 4), "false_occupied": fp, "missed_cars": fn,
       "error_rate_by_row": {r: round(v[1] / v[0], 4) for r, v in sorted(by_row.items())}}
print(out); json.dump(out, open("outputs/cnr/error_breakdown.json", "w"), indent=1)
