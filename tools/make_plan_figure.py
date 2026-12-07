"""2D plan of the CNR-EXT lot with the 9 cameras: slots coloured by how many cameras see them, each camera drawn at its
approximate position on the building with a fan to the slots it covers.
usage: python tools/make_plan_figure.py   -> report/fig_plan_cameras.png (+ one small fan plot per camera)"""
import json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

M = json.load(open("configs/cnr_map.json")); S = M["slots"]; C = M["cameras_approx"]
COL = {1: "#e66b5b", 2: "#f2c14e", 3: "#5cbf60", 4: "#3d8fd1"}
CAMC = plt.cm.tab10(np.linspace(0, 1, 10))
# camera marker positions: spread cameras that would sit on top of each other
pos = {}
for c in sorted(C, key=lambda k: C[k]["x"]):
    x, y = C[c]["x"], -6.0
    while any(abs(x - px) < 4 and abs(y - py) < 1 for px, py in pos.values()): y -= 3.2
    pos[c] = (x, y)

def draw(ax, cams, fans=True, labels=True, only=None):
    for sid, s in S.items():
        n = min(len(s["cameras"]), 4)
        fc = COL[n] if only is None else (CAMC[only] if only in s["cameras"] else "#eeeeee")
        ax.add_patch(Rectangle((s["x"] - s["w"] / 2, s["y"] - s["d"] / 2), s["w"], s["d"], fc=fc, ec="#555", lw=0.4))
        if labels and s["row"] != "A": ax.text(s["x"], s["y"], sid, ha="center", va="center", fontsize=3.6, rotation=90)
        elif labels: ax.text(s["x"], s["y"], sid, ha="center", va="center", fontsize=5)
    xs = [s["x"] for s in S.values()]
    ax.add_patch(Rectangle((min(xs) - 6, -16), max(xs) - min(xs) + 12, 12.5, fc="#d9d9d9", ec="none", zorder=0))
    ax.text(min(xs) - 4, -15, "building (cameras mounted on it)", fontsize=8, color="#444")
    for c in cams:
        k = int(c); px, py = pos[c]; seen = [S[sid] for sid in S if k in S[sid]["cameras"]]
        if fans and seen:
            pts = np.array([[s["x"], s["y"]] for s in seen]); ang = np.arctan2(pts[:, 1] - py, pts[:, 0] - px)
            far = pts[np.argsort(ang)]; poly = np.vstack([[px, py], far[0], far[-1]])
            ax.add_patch(Polygon(poly, closed=True, fc=CAMC[k], alpha=0.12, ec=CAMC[k], lw=1.0, zorder=3))
        ax.plot(px, py, "o", ms=15, color=CAMC[k], mec="white", mew=1.5, zorder=5)
        ax.text(px, py, str(k), ha="center", va="center", color="white", fontsize=9, weight="bold", zorder=6)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(min(xs) - 7, max(xs) + 7); ax.set_ylim(-17 if len(cams) > 1 else -17, 37)

fig, ax = plt.subplots(figsize=(15, 6.6), dpi=150)
draw(ax, list(C), fans=True)
for n, t in [(1, "seen by 1 camera"), (2, "2 cameras"), (3, "3 cameras"), (4, "4 cameras")]:
    ax.add_patch(Rectangle((0, 0), 0, 0, fc=COL[n], label=t))
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=4, frameon=False, fontsize=9)
ax.set_title("CNR-EXT lot: 164 slots (schematic, metres) and the 9 cameras (approximate positions, fan = slots each camera sees)",
             fontsize=10, pad=24)
fig.tight_layout(); fig.savefig("report/fig_plan_cameras.png"); plt.close(fig)

fig, axs = plt.subplots(3, 3, figsize=(15, 8), dpi=120)
for ax, c in zip(axs.ravel(), sorted(C, key=int)):
    draw(ax, [c], fans=True, labels=False, only=int(c)); n = sum(int(c) in s["cameras"] for s in S.values())
    ax.set_title("camera %s: %d slots" % (c, n), fontsize=10)
fig.tight_layout(); fig.savefig("report/fig_camera_coverage.png"); plt.close(fig)
print("saved report/fig_plan_cameras.png, report/fig_camera_coverage.png")
