"""Phone-sized charts, one per conclusion. Run after tn_station.py."""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import tn_station as tn

ROOT = pathlib.Path(__file__).parent
R = json.loads((ROOT / "results" / "tn_results.json").read_text())
OUT = ROOT / "charts"
OUT.mkdir(exist_ok=True)
INK, INK2, GRID_C = "#191919", "#666666", "#eeeeee"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
LIGHT = "#cce3fd"
plt.rcParams.update({"font.size": 14, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK})
FOOT = "Simulated year, Tamil Nadu average sun and assumed demand · discounted at 9% over 15 yr"


def frame(title, subtitle, foot=FOOT, size=(7.2, 9)):
    fig, ax = plt.subplots(figsize=size, dpi=150)
    fig.subplots_adjust(left=0.30, right=0.93, top=0.78, bottom=0.12)
    fig.text(0.05, 0.94, title, fontsize=21, weight="bold", va="top")
    fig.text(0.05, 0.875, subtitle, fontsize=13, color=INK2, va="top", linespacing=1.4)
    fig.text(0.05, 0.025, foot, fontsize=10, color=INK2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)


def yrs(v):
    return ">15" if v is None or not np.isfinite(v) or v >= 15 else f"{v:.1f} y"


M1D = tuple(R["best_with_battery"]["M1 Dynamic tariff"]["design"])

# 1. Pricing algorithms ---------------------------------------------------------
a = pd.DataFrame(R["algorithms"])
a = a[a["rules"].isna() & (a["design"].apply(tuple) == M1D)]
g = a.groupby("algo")["disc"].median().sort_values(ascending=False)
names = {"lookup": "Lookup table (TNERC slot,\nsun, battery, queue)", "bandit": "Learning bandit",
         "scarcity": "Scarcity rule", "static": "Fixed ₹13", "orders": "Dimension-decomposition\nprice",
         "tod_mirror": "Grid price + markup", "static_tiered": "Fixed ₹10.5 / ₹12.5"}
fig, ax = frame("The lookup table prices best",
                f"Discounted payback by pricing algorithm, same kit\n({M1D[0]} sockets, {M1D[2]} kWp solar, "
                f"{M1D[3]} kWh battery). Median of 5 years.")
fig.subplots_adjust(left=0.40)
cols = [S1 if k == "lookup" else LIGHT for k in g.index]
ax.barh([names[k] for k in g.index], g.values, color=cols, height=0.62)
for i, v in enumerate(g.values):
    ax.text(v + 0.15, i, yrs(v), va="center", fontsize=13)
ax.set_xlabel("Discounted payback (years)")
ax.set_xlim(0, g.max() * 1.25)
ax.grid(axis="x", color=GRID_C)
ax.set_axisbelow(True)
save(fig, "1_pricing_algorithms.png")

# 2. Battery: cost vs protection ------------------------------------------------
sizes = [0, 10, 15, 25, 35, 50]
rows = []
base_cfg = tn.MODELS["M1 Dynamic tariff"]
for b in sizes:
    d = (M1D[0], 0, M1D[2], b)
    normal = tn.run(d, base_cfg)
    cfg = tn.stress_cfg(base_cfg, tn.STRESS["11 Random outage 4 h daily"])
    out = tn.finance(d, tn.simulate(d, tn.world(seed=1, **cfg["world"]), cfg), cfg)
    rows.append((b, normal["disc"] or 99, out["served"], normal["served"]))
fig, ax = frame("Battery: insurance, not profit",
                "Each kWh of battery lengthens payback, but keeps\nmore customers charging when the grid fails.",
                size=(7.2, 9))
fig.subplots_adjust(left=0.16, right=0.86)
bs = [r[0] for r in rows]
pbv = [min(r[1], 15.5) for r in rows]
ax.plot(bs, pbv, color=S1, lw=3, marker="o")
for b, v, raw in zip(bs, pbv, [r[1] for r in rows]):
    ax.text(b, v + 0.5, yrs(raw), ha="center", fontsize=11, color=S1)
ax.set_xlabel("Battery size (kWh)")
ax.set_ylabel("Discounted payback (years)", color=S1)
ax.set_ylim(0, 17)
ax2 = ax.twinx()
ax2.plot(bs, [100 * r[2] for r in rows], color=S2, lw=3, marker="s")
ax2.set_ylabel("Customers served during 4 h daily outages (%)", color=S2)
ax2.set_ylim(70, 100)
ax2.spines["top"].set_visible(False)
ax.grid(axis="y", color=GRID_C)
save(fig, "2_battery_tradeoff.png")

# 3. Five models ----------------------------------------------------------------
fig, ax = frame("Five models, two kits each",
                "Fastest kit vs the best kit with solar and a battery\n(at least 10 kWp and 15 kWh).")
ms = list(R["best"])
y = np.arange(len(ms))
fast = [R["best"][m]["disc"] or 99 for m in ms]
sb = [R["best_with_battery"][m]["disc"] or 99 for m in ms]
ax.barh(y + 0.2, fast, height=0.38, color=LIGHT, label="Fastest kit (often grid only)")
ax.barh(y - 0.2, sb, height=0.38, color=S1, label="Solar + battery kit")
for i in range(len(ms)):
    ax.text(fast[i] + 0.15, i + 0.2, yrs(fast[i]), va="center", fontsize=11)
    d = R["best_with_battery"][ms[i]]["design"]
    ax.text(sb[i] + 0.15, i - 0.2, f"{yrs(sb[i])}  ({d[0]} sockets, {d[2]} kWp, {d[3]} kWh)",
            va="center", fontsize=10.5)
ax.set_yticks(y, [m.replace(" ", "\n", 1) for m in ms])
ax.invert_yaxis()
ax.set_xlim(0, 22)
ax.set_xlabel("Discounted payback (years)")
ax.legend(loc="lower right", frameon=False, fontsize=11)
ax.grid(axis="x", color=GRID_C)
ax.set_axisbelow(True)
save(fig, "3_five_models.png")

# 4. Stress tests ---------------------------------------------------------------
s = pd.DataFrame(R["stress"])
s["col"] = s["model"].str.slice(0, 2)
s.loc[s["design"].apply(tuple) == tuple(R["team_design"]), "col"] = "Team"
order = ["M1", "M2", "M3", "M4", "M5", "Team"]
scen = list(tn.STRESS)
fig, ax = plt.subplots(figsize=(7.2, 12), dpi=150)
fig.subplots_adjust(left=0.47, right=0.97, top=0.86, bottom=0.06)
fig.text(0.04, 0.965, "24 stress tests", fontsize=21, weight="bold", va="top")
fig.text(0.04, 0.935, "Pass = simple payback ≤7 y, discounted ≤10 y and ≥85% of\ncustomers served. "
         "Cell shows discounted payback.", fontsize=12, color=INK2, va="top")
fig.text(0.04, 0.015, "Team = WhatsApp design (8 sockets, 1 DC, 20 kWp, 25 kWh). M3/M5 'Busier' fail on\n"
         "service (too many customers turned away), not money. Simulated, assumed prices and demand.",
         fontsize=9, color=INK2)
for i, sc in enumerate(scen):
    for j, c in enumerate(order):
        row = s[(s["scenario"] == sc) & (s["col"] == c)].iloc[0]
        ax.add_patch(plt.Rectangle((j, i), 0.95, 0.9, color=S3 if row["pass"] else S2,
                                   alpha=0.85 if row["pass"] else 0.75))
        ax.text(j + 0.475, i + 0.45, yrs(row["disc"]).replace(" y", ""), ha="center", va="center",
                fontsize=9.5, color="white", weight="bold")
for j, c in enumerate(order):
    n = int(s[s["col"] == c]["pass"].sum())
    ax.text(j + 0.475, -0.4, f"{c}\n{n}/24", ha="center", va="bottom", fontsize=11, weight="bold")
ax.set_xlim(0, len(order))
ax.set_ylim(len(scen), -1.6)
ax.set_yticks(np.arange(len(scen)) + 0.45, [x[3:] for x in scen], fontsize=10)
ax.set_xticks([])
for sp in ax.spines.values():
    sp.set_visible(False)
ax.tick_params(length=0)
save(fig, "4_stress_tests.png")

# 5. A day in the life ----------------------------------------------------------
fig, axes = plt.subplots(2, 1, figsize=(7.2, 9), dpi=150, sharex=True)
fig.subplots_adjust(left=0.13, right=0.95, top=0.80, bottom=0.10, hspace=0.32)
fig.text(0.05, 0.95, "Where each kWh comes from", fontsize=21, weight="bold", va="top")
fig.text(0.05, 0.89, "Sun first, battery in the evening peak, grid fills the gap.\n"
         f"M1 kit ({M1D[0]} sockets, {M1D[2]} kWp, {M1D[3]} kWh), dynamic prices.",
         fontsize=13, color=INK2, va="top")
for ax, (lab, tr) in zip(axes, R["traces"].items()):
    tr = np.array(tr)
    t = tr[:, 0]
    k = 1 / tn.DT
    ax.stackplot(t, tr[:, 2] * k, tr[:, 3] * k, tr[:, 4] * k, colors=[S3, S2, LIGHT],
                 labels=["Solar to vehicles", "Battery to vehicles", "Grid"], step="post")
    ax.plot(t, tr[:, 1] * k, color=INK2, lw=1.2, ls="--", label="Solar available")
    ax.set_title(lab, loc="left", fontsize=14, weight="bold")
    ax.set_ylabel("kW")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="y", color=GRID_C)
axes[0].legend(loc="upper left", frameon=False, fontsize=10, ncol=2)
axes[1].set_xticks(range(0, 25, 3), [f"{h:02d}:00" for h in range(0, 25, 3)], fontsize=10)
save(fig, "5_day_in_the_life.png")

# 6. Team design check ----------------------------------------------------------
team = tn.run(tuple(R["team_design"]), {**tn.MODELS["M1 Dynamic tariff"], "rate": 0.10})
fig, ax = frame("The WhatsApp design, re-checked",
                "8 sockets, 1 DC, 20 kWp, 25 kWh, same prices.\nClaimed figures vs this simulation.",
                size=(7.2, 9))
fig.subplots_adjust(left=0.36, bottom=0.2)
labels = ["kWh sold per year\n(thousands)", "Simple payback (y)", "Discounted payback (y)"]
claim = [67.3, 5.04, 7.36]
sim = [team["kwh_sold"] / 1000, team["simple"], team["disc"]]
yy = np.arange(3)
ax.barh(yy + 0.2, claim, height=0.38, color=LIGHT, label="Claimed")
ax.barh(yy - 0.2, sim, height=0.38, color=S2, label="Simulated")
for i in range(3):
    ax.text(claim[i] + 0.6, i + 0.2, f"{claim[i]:g}", va="center", fontsize=12)
    ax.text(sim[i] + 0.6, i - 0.2, f"{sim[i]:.1f}", va="center", fontsize=12)
ax.set_yticks(yy, labels)
ax.invert_yaxis()
ax.set_xlim(0, 80)
ax.legend(loc="lower right", frameon=False)
fig.text(0.05, 0.07, "Why: a two-wheeler draws ~1.2 kW, not the socket's 3.3 kW, so 8 sockets\n"
         "cannot deliver 67,000 kWh. Both discounted at 10%.", fontsize=10.5, color=INK2)
save(fig, "6_team_design_check.png")

# 7. Dimension decomposition ----------------------------------------------------
fig, axes = plt.subplots(2, 1, figsize=(7.2, 9), dpi=150)
fig.subplots_adjust(left=0.40, right=0.95, top=0.80, bottom=0.08, hspace=0.45)
fig.text(0.05, 0.95, "Dimension decomposition at work", fontsize=21, weight="bold", va="top")
fig.text(0.05, 0.89, "F = Σ cₘ x⁻ᵐ (m = 1–4, cₘ ∝ ½ᵐ⁻¹, Σcₘ² = 1); score = Σ (cₘ x⁻ᵐ)².\n"
         "x = 1 + spare sun. Score sets the price and the battery reserve.", fontsize=12, color=INK2, va="top")
x = np.linspace(1, 2.5, 100)
sc = tn.order_score(x)
ax = axes[0]
ax.plot(x - 1, sc, color=S1, lw=3, label="Score")
ax.plot(x - 1, 0.1 + 0.3 * sc, color=S2, lw=3, label="Battery reserve (share of kWh)")
ax.set_xlabel("Spare sun (forecast ÷ clear sky, or solar ÷ load)")
ax.set_ylim(0, 1.05)
ax.legend(frameon=False, fontsize=11)
ax.grid(color=GRID_C)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
ax = axes[1]
res = pd.DataFrame(R["reserve"])
piv = res.pivot(index="scenario", columns="rule", values="cash1")
gain = (piv["Dimension-decomposition reserve"] - piv["Fixed 20% reserve"]).reindex(
    [k for k in tn.STRESS if k in piv.index])
ax.barh([k[3:] for k in gain.index], gain.values, color=[S3 if v >= 0 else S2 for v in gain.values], height=0.6)
for i, v in enumerate(gain.values):
    ax.text(v + (30 if v >= 0 else -30), i, f"₹{v:+,.0f}", va="center", ha="left" if v >= 0 else "right", fontsize=11)
ax.axvline(0, color=INK2, lw=1)
ax.set_xlim(-1500, 1500)
ax.invert_yaxis()
ax.set_title("Yearly cash vs a fixed 20% reserve", loc="left", fontsize=13, weight="bold")
ax.tick_params(axis="y", labelsize=10)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
save(fig, "7_dimension_decomposition.png")
print("charts written to", OUT)
