"""Report figures for the slide deck: per-camera accuracy, and single camera vs fusion by weather.
usage: python tools/make_report_figures.py -> report/fig_per_camera.png, report/fig_weather.png"""
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

r = json.load(open("outputs/cnr/eval_yolo11x_tile.json"))
pc = r["single_camera"]["per_camera_test"]
cams = sorted(pc, key=int); v = [100 * pc[c] for c in cams]
fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
b = ax.bar(["cam %s" % c for c in cams], v, color=["#d9653b" if x < 97 else "#6a9fd4" for x in v])
for x, y in zip(b, v): ax.text(x.get_x() + x.get_width() / 2, y + 0.08, "%.1f" % y, ha="center", fontsize=8)
ax.set_ylim(94, 100.3); ax.set_ylabel("slot accuracy %  (20 test days)"); ax.grid(axis="y", alpha=.3)
ax.set_title("Single camera, per camera (YOLO11x, 2x2 tiles, threshold frozen)")
fig.tight_layout(); fig.savefig("report/fig_per_camera.png"); plt.close(fig)

W = {"S": "sunny", "O": "overcast", "R": "rainy"}
s = r["single_on_multi_view"]["by_weather"]; f = r["fusion"]["majority"]["test_by_weather_multi"]
fig, ax = plt.subplots(figsize=(7, 3.6), dpi=150)
xs = range(3); w = 0.38
b1 = ax.bar([x - w / 2 for x in xs], [100 * s[k] for k in "SOR"], w, color="#999", label="one camera view")
b2 = ax.bar([x + w / 2 for x in xs], [100 * f[k] for k in "SOR"], w, color="#d9653b", label="majority vote of 2-4 cameras")
for bb in list(b1) + list(b2): ax.text(bb.get_x() + bb.get_width() / 2, bb.get_height() + 0.04, "%.2f" % bb.get_height(), ha="center", fontsize=8)
ax.set_xticks(list(xs)); ax.set_xticklabels([W[k] for k in "SOR"]); ax.set_ylim(97.5, 100.2)
ax.set_ylabel("slot accuracy %"); ax.legend(loc="lower right", fontsize=8); ax.grid(axis="y", alpha=.3)
ax.set_title("Slots seen by >= 2 cameras, by weather (test days)")
fig.tight_layout(); fig.savefig("report/fig_weather.png"); plt.close(fig)
print("saved")
