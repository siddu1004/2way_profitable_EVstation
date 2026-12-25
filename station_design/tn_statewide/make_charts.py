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
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK,
                     "savefig.dpi": 300})
# Rule: inputs (designs, algorithms, scenarios) on x; outputs (payback, cash, service) on y.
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
names = {"lookup": "Lookup table\n(slot, sun,\nbattery, queue)", "bandit": "Learning bandit",
         "scarcity": "Scarcity rule", "static": "Fixed ₹13", "orders": "Dimension-decomposition\nprice",
         "tod_mirror": "Grid price + markup", "static_tiered": "Fixed ₹10.5 / ₹12.5"}
fig, ax = frame("The lookup table prices best",
                f"Discounted payback by pricing algorithm, same kit\n({M1D[0]} sockets, {M1D[2]} kWp solar, "
                f"{M1D[3]} kWh battery). Median of 5 years.")
fig.subplots_adjust(left=0.13, bottom=0.25)
g = g.sort_values()
cols = [S1 if k == "lookup" else LIGHT for k in g.index]
ax.bar(range(len(g)), g.values, color=cols, width=0.62)
for i, v in enumerate(g.values):
    ax.text(i, v + 0.15, yrs(v), ha="center", fontsize=11)
ax.set_xticks(range(len(g)), [(names[k] if k == "lookup" else names[k].replace("\n", " ").replace(" (", "\n(")).replace("Dimension-decomposition ", "Dimension-\ndecomposition\n").replace("Learning ", "Learning\n").replace("Scarcity ", "Scarcity\n").replace("Grid price ", "Grid price\n").replace("Fixed ₹10.5 ", "Fixed\n₹10.5 ") for k in g.index], fontsize=9.5)
ax.set_xlabel("Pricing algorithm (input)")
ax.set_ylabel("Discounted payback (years)")
ax.set_ylim(0, g.max() * 1.2)
ax.grid(axis="y", color=GRID_C)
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
                "Fastest kit vs the best kit with solar and a battery\n(at least 10 kWp and 15 kWh).", size=(12, 7))
fig.subplots_adjust(left=0.07, bottom=0.2, top=0.76)
ms = list(R["best"])
y = np.arange(len(ms))
fast = [R["best"][m]["disc"] or 99 for m in ms]
sb = [R["best_with_battery"][m]["disc"] or 99 for m in ms]
ax.bar(y - 0.2, fast, width=0.38, color=LIGHT, label="Fastest kit (often grid only)")
ax.bar(y + 0.2, sb, width=0.38, color=S1, label="Solar + battery kit")
for i in range(len(ms)):
    ax.text(i - 0.2, min(fast[i], 16) + 0.2, yrs(fast[i]), ha="center", fontsize=10.5)
    d = R["best_with_battery"][ms[i]]["design"]
    ax.text(i + 0.2, min(sb[i], 16) + 0.2, f"{yrs(sb[i])}\n{d[0]} sockets\n{d[2]} kWp\n{d[3]} kWh",
            ha="center", fontsize=9.5)
ax.set_xticks(y, ["\n".join(__import__("textwrap").wrap(m, 12)) for m in ms], fontsize=12)
ax.set_ylim(0, 19)
ax.set_xlabel("Model (input scenario)")
ax.set_ylabel("Discounted payback (years)")
ax.legend(loc="upper left", frameon=False, fontsize=11)
ax.grid(axis="y", color=GRID_C)
ax.set_axisbelow(True)
save(fig, "3_five_models.png")

# 4. Stress tests ---------------------------------------------------------------
s = pd.DataFrame(R["stress"])
s["col"] = s["model"].str.slice(0, 2)
s.loc[s["design"].apply(tuple) == tuple(R["team_design"]), "col"] = "Team"
order = ["M1", "M2", "M3", "M4", "M5", "Team"]
scen = list(tn.STRESS)
fig, ax = plt.subplots(figsize=(14, 8), dpi=150)
fig.subplots_adjust(left=0.08, right=0.99, top=0.84, bottom=0.36)
fig.text(0.03, 0.96, "24 stress tests", fontsize=21, weight="bold", va="top")
fig.text(0.03, 0.91, "Pass (green) = simple payback ≤7 y, discounted ≤10 y and ≥85% of customers served. "
         "Cell shows discounted payback in years.", fontsize=12, color=INK2, va="top")
fig.text(0.03, 0.02, "Team = WhatsApp design (8 sockets, 1 DC, 20 kWp, 25 kWh). M3/M5 'Busier' fail on service "
         "(too many customers turned away), not money. Simulated, assumed prices and demand.", fontsize=9, color=INK2)
for i, sc in enumerate(scen):
    for j, c in enumerate(order):
        row = s[(s["scenario"] == sc) & (s["col"] == c)].iloc[0]
        ax.add_patch(plt.Rectangle((i, j), 0.92, 0.9, color=S3 if row["pass"] else S2,
                                   alpha=0.85 if row["pass"] else 0.75))
        ax.text(i + 0.46, j + 0.45, yrs(row["disc"]).replace(" y", ""), ha="center", va="center",
                fontsize=8.5, color="white", weight="bold")
ax.set_xlim(0, len(scen))
ax.set_ylim(len(order), 0)
ax.set_yticks(np.arange(len(order)) + 0.45,
              [f"{c}  {int(s[s['col'] == c]['pass'].sum())}/24" for c in order], fontsize=11)
ax.set_xticks(np.arange(len(scen)) + 0.46, [x[3:] for x in scen], fontsize=9, rotation=55, ha="right",
              rotation_mode="anchor")
ax.set_xlabel("Stress scenario (input)")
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
fig, axes = plt.subplots(1, 3, figsize=(7.2, 9), dpi=150)
fig.subplots_adjust(left=0.10, right=0.97, top=0.78, bottom=0.2, wspace=0.55)
fig.text(0.05, 0.94, "The WhatsApp design, re-checked", fontsize=21, weight="bold", va="top")
fig.text(0.05, 0.875, "8 sockets, 1 DC, 20 kWp, 25 kWh, same prices.\nClaimed figures vs this simulation.",
         fontsize=13, color=INK2, va="top")
fig.text(0.05, 0.025, FOOT, fontsize=10, color=INK2)
labels = ["kWh sold per year\n(thousands)", "Simple payback\n(years)", "Discounted payback\n(years)"]
claim = [67.3, 5.04, 7.36]
sim = [team["kwh_sold"] / 1000, team["simple"], team["disc"]]
for ax, lab, c_, s_ in zip(axes, labels, claim, sim):
    ax.bar([0, 1], [c_, s_], color=[LIGHT, S2], width=0.6)
    for xx, v in ((0, c_), (1, s_)):
        ax.text(xx, v * 1.02, f"{v:.1f}", ha="center", va="bottom", fontsize=12)
    ax.set_xticks([0, 1], ["Claimed", "Simulated"], fontsize=10.5)
    ax.set_ylabel(lab)
    ax.set_ylim(0, max(c_, s_) * 1.18)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis="y", color=GRID_C)
    ax.set_axisbelow(True)
fig.text(0.05, 0.08, "Why: a two-wheeler draws ~1.2 kW, not the socket's 3.3 kW, so 8 sockets\n"
         "cannot deliver 67,000 kWh. Both discounted at 10%.", fontsize=10.5, color=INK2)
save(fig, "6_team_design_check.png")

# 7. Dimension decomposition ----------------------------------------------------
fig, axes = plt.subplots(2, 1, figsize=(7.2, 9), dpi=150)
fig.subplots_adjust(left=0.15, right=0.95, top=0.80, bottom=0.17, hspace=0.45)
fig.text(0.05, 0.95, "Dimension decomposition at work", fontsize=21, weight="bold", va="top")
fig.text(0.05, 0.89, "F = Σ cₘ x⁻ᵐ (m = 1–4, cₘ ∝ ½ᵐ⁻¹, Σcₘ² = 1); score = Σ (cₘ x⁻ᵐ)².\n"
         "x = 1 + spare sun. Score sets the price and the battery reserve.", fontsize=12, color=INK2, va="top")
x = np.linspace(1, 2.5, 100)
sc = tn.order_score(x)
ax = axes[0]
ax.plot(x - 1, sc, color=S1, lw=3, label="Score")
ax.plot(x - 1, 0.1 + 0.3 * sc, color=S2, lw=3, label="Battery reserve (share of kWh)")
ax.set_xlabel("Spare sun, input (forecast ÷ clear sky, or solar ÷ load)")
ax.set_ylabel("Score / reserve share")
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
ax.bar(range(len(gain)), gain.values, color=[S3 if v >= 0 else S2 for v in gain.values], width=0.6)
for i, v in enumerate(gain.values):
    ax.text(i, v + (40 if v >= 0 else -40), f"₹{v:+,.0f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=10)
ax.axhline(0, color=INK2, lw=1)
ax.set_ylim(-1000, 1100)
ax.set_xticks(range(len(gain)), ["\n".join(__import__("textwrap").wrap(k[3:], 12)) for k in gain.index], fontsize=9)
ax.set_xlabel("Weather / outage scenario (input)")
ax.set_ylabel("₹ per year")
ax.set_title("Yearly cash vs a fixed 20% reserve", loc="left", fontsize=13, weight="bold")
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
save(fig, "7_dimension_decomposition.png")
print("charts written to", OUT)
