"""Phone-sized charts of the station-design results. Run after station.py."""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

ROOT = pathlib.Path(__file__).parent
RES, OUT = ROOT / "results", ROOT / "charts"
OUT.mkdir(exist_ok=True)
INK, INK2, GRID_C = "#191919", "#666666", "#eeeeee"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"          # validated categorical slots 1-3
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
NEVER = "#d9d9d9"
plt.rcParams.update({"font.size": 14, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK})
FOOT = "Simulated, assumed prices and demand · 15-yr discounted payback at 9%"


def frame(title, subtitle, foot=FOOT):
    fig, ax = plt.subplots(figsize=(7.2, 9), dpi=150)
    fig.subplots_adjust(left=0.16, right=0.95, top=0.78, bottom=0.13)
    fig.text(0.05, 0.94, title, fontsize=21, weight="bold", va="top")
    fig.text(0.05, 0.875, subtitle, fontsize=13, color=INK2, va="top", linespacing=1.4)
    fig.text(0.05, 0.025, foot, fontsize=10.5, color=INK2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def pb(b):
    return 99 if b is None or b["payback"] is None else b["payback"]


# 1. Payback across every vehicle mix (120 vehicles/day)
sweep = json.load(open(RES / "mix_sweep.json"))
fig, ax = frame("1. Which vehicle mix pays back fastest?",
                "Shortest payback for every mix, 120 vehicles a day.\n"
                "Three-wheeler share = what is left. Darker = slower.")
bounds = [4, 5, 6, 7, 8, 10, 12, 15]
cmap = ListedColormap(SEQ)
for r in sweep:
    w2, w3, wc = r["mix_2w_3w_car"]
    b = r["best"]
    v = pb(b)
    x, y = round(w2 * 10), round(wc * 10)
    if b is None:
        color, label = "white", "n/a"
    elif v >= 15:
        color, label = NEVER, ">15"
    else:
        color, label = SEQ[min(np.searchsorted(bounds, v, side="right") - 1, 6)], f"{v:.1f}"
    ax.add_patch(plt.Rectangle((x - 0.47, y - 0.47), 0.94, 0.94, color=color, lw=0))
    dark = color in SEQ[3:]
    ax.text(x, y, label, ha="center", va="center", fontsize=10.5, color="white" if dark else INK)
for (w2, wc), name in [((0.6, 0.1), "India 2025\nsales mix"), ((0.8, 0.2), "Workplace\ntoday")]:
    x, y = w2 * 10, wc * 10
    ax.add_patch(plt.Rectangle((x - 0.5, y - 0.5), 1.0, 1.0, fill=False, ec=S2, lw=2.5))
for (x, y, t, tx, ty) in [(6, 1, "India 2025\nsales mix", 6.6, 6.2), (8, 2, "Workplace\ntoday", 8.6, 4.6)]:
    ax.annotate(t, (x + 0.35, y + 0.5), (tx, ty), fontsize=12, color=INK,
                arrowprops=dict(arrowstyle="-", color=S2, lw=1.5))
ax.set_xlim(-0.6, 10.6)
ax.set_ylim(-0.6, 10.6)
ax.set_xticks(range(0, 11, 2), [f"{i * 10}%" for i in range(0, 11, 2)])
ax.set_yticks(range(0, 11, 2), [f"{i * 10}%" for i in range(0, 11, 2)])
ax.set_xlabel("Two-wheeler share")
ax.set_ylabel("Car share")
ax.set_aspect("equal")
fig.subplots_adjust(bottom=0.17)
fig.text(0.05, 0.06, "Years. Grey = over 15. n/a = no design in the grid serves 120 cars/day.",
         fontsize=11, color=INK2)
fig.savefig(OUT / "1_mix_heatmap.png")

# 2. Best payback by mix and daily volume
best = json.load(open(RES / "best_designs.json"))
summ = {s["scenario"]: s for s in best["summary"]}
mixes = ["Car-heavy 2030", "Urban public hub", "India EV sales 2025", "Two-wheeler city", "Workplace today"]
vols = [60, 120, 240]
fig, ax = frame("2. Busier stations pay back faster",
                "Shortest payback for each vehicle mix and number\nof vehicles a day (capped at 15 years).")
fig.subplots_adjust(left=0.33)
h = 0.26
for k, (vol, col) in enumerate(zip(vols, [S1, S2, S3])):
    ys = np.arange(len(mixes))[::-1] + (1 - k) * h
    vals = [pb(summ[f"{m} | {vol}/day"]["best"]) for m in mixes]
    ax.barh(ys, [min(v, 15) for v in vals], height=h - 0.03, color=col, label=f"{vol} vehicles/day")
    for y, v in zip(ys, vals):
        ax.text(min(v, 15) + 0.2, y, ">15" if v >= 15 else f"{v:.1f}", va="center", fontsize=11)
ax.set_yticks(np.arange(len(mixes))[::-1], ["Car-heavy\n(2030)", "Urban public\nhub", "India 2025\nsales mix",
                                             "Two-wheeler\ncity", "Workplace\ntoday"])
ax.tick_params(axis="y", length=0)
ax.set_xlim(0, 17)
ax.set_xlabel("Discounted payback (years)")
ax.grid(axis="x", color=GRID_C)
ax.set_axisbelow(True)
fig.subplots_adjust(top=0.72)
ax.legend(loc="lower left", bbox_to_anchor=(-0.45, 1.01), ncol=3, frameon=False, fontsize=11.5,
          handlelength=1.2, columnspacing=1.0)
fig.savefig(OUT / "2_payback_by_scenario.png")

# 3. What the agent is worth (120 vehicles/day)
d = pd.read_csv(RES / "all_designs.csv.gz")
d = d[(d.emp_energy >= 0.9) & (d.public_turned_away <= 0.10)]
d["pb"] = d.payback.fillna(99)
pols = [("no_agent", "No agent", "#9a9a9a"), ("agent_queue", "Agent manages queue", S1),
        ("agent_queue_solar", "Queue + chase the sun", S2)]
fig, ax = frame("3. An agent running the queue wins",
                "Shortest payback at 120 vehicles a day, with and\nwithout an agent running the queue.")
fig.subplots_adjust(left=0.33)
for k, (pol, label, col) in enumerate(pols):
    ys = np.arange(len(mixes))[::-1] + (1 - k) * h
    vals = []
    for m in mixes:
        x = d[(d.scenario == f"{m} | 120/day") & (d.policy == pol)]
        vals.append(x.pb.min() if len(x) else 99)
    ax.barh(ys, [min(v, 15) for v in vals], height=h - 0.03, color=col, label=label)
    for y, v in zip(ys, vals):
        ax.text(min(v, 15) + 0.2, y, ">15" if v >= 15 else f"{v:.1f}", va="center", fontsize=11)
ax.set_yticks(np.arange(len(mixes))[::-1], ["Car-heavy\n(2030)", "Urban public\nhub", "India 2025\nsales mix",
                                             "Two-wheeler\ncity", "Workplace\ntoday"])
ax.tick_params(axis="y", length=0)
ax.set_xlim(0, 17)
ax.set_xlabel("Discounted payback (years)")
ax.grid(axis="x", color=GRID_C)
ax.set_axisbelow(True)
fig.subplots_adjust(top=0.72)
ax.legend(loc="lower left", bbox_to_anchor=(-0.45, 1.01), ncol=2, frameon=False, fontsize=11.5,
          handlelength=1.2, columnspacing=1.0)
fig.savefig(OUT / "3_agent_value.png")
print("charts in", OUT)
