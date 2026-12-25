"""Charts for the foundation study. Run after foundation.py.
Rule for every chart: inputs (what we choose or what the world throws at us) on x,
outputs (payback, service, cash) on y. Long category lists use wide layouts."""
import json
import pathlib
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).parent
F = json.loads((ROOT / "results" / "foundation.json").read_text())
OUT = ROOT / "charts"
INK, INK2, GRID_C = "#191919", "#666666", "#eeeeee"
S1, S2, S3, S4 = "#257de0", "#f47230", "#00b894", "#8e6bd8"
LIGHT, GREY = "#cce3fd", "#d0d0d0"
plt.rcParams.update({"font.size": 13, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK, "savefig.dpi": 300})
FOOT = "Simulated, Tamil Nadu average sun, assumed demand and prices · discounted at 9% over 15 years"
W = F["winner"]
KIT = f"{W['kit'][0]} sockets, {W['kit'][2]} kWp, {W['kit'][3]} kWh, {W['kw']:g} kW"
WIDE, TALL = (12, 7), (7.2, 9)


def frame(title, subtitle, size=TALL, rows=1, cols=1, sharex=False, top=0.78, bottom=0.12, left=0.12, **kw):
    fig, axes = plt.subplots(rows, cols, figsize=size, dpi=150, sharex=sharex, squeeze=False)
    fig.subplots_adjust(left=left, right=0.96, top=top, bottom=bottom, **kw)
    fig.text(0.04, 0.955, title, fontsize=21, weight="bold", va="top")
    fig.text(0.04, 0.895 if size == TALL else 0.875, subtitle, fontsize=12.5, color=INK2, va="top", linespacing=1.4)
    fig.text(0.04, 0.018, FOOT, fontsize=9.5, color=INK2)
    for ax in axes.flat:
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(color=GRID_C)
        ax.set_axisbelow(True)
    return fig, axes


def seven(ax, label=True, x=None):
    ax.axhline(F["target"], color=S2, ls="--", lw=1.4)
    if label:
        ax.text(ax.get_xlim()[0] if x is None else x, F["target"], " 7-year line", color=S2, fontsize=10, va="bottom")


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)


def wrap(s, n=14):
    return "\n".join(textwrap.wrap(s, n))


# F1. Charging factors: factor on x, payback range on y (wide) ---------------------
orders = sorted(F["orders"], key=lambda k: F["orders"][k]["order"])
fig, axes = frame("Which charging factors matter",
                   "Discounted payback of the reference kit (12 sockets, 15 kWp, 15 kWh, 20 kW) as each factor moves "
                   "from its low to its high value.\nRanked left to right; rank = order m in the decay formula, "
                   "weight cₘ halves with each order.", size=WIDE, bottom=0.27, left=0.07)
ax = axes[0, 0]
for i, k in enumerate(orders):
    s = F["swings"][k]
    lo, hi = sorted((s["low"], s["high"]))
    ax.bar(i, hi - lo, bottom=lo, color=S1 if i < 4 else LIGHT, width=0.62)
    ax.text(i, 11.3, f"m={F['orders'][k]['order']}\nc={F['orders'][k]['weight']:.2g}", ha="center",
            fontsize=9, color=INK2)
ax.axhline(F["ref_base"], color=INK2, lw=1)
ax.text(len(orders) - 0.5, F["ref_base"], "base case ", color=INK2, fontsize=10, va="top", ha="right")
ax.set_xticks(range(len(orders)), [wrap(k, 11) for k in orders], fontsize=9)
ax.set_xlim(-0.6, len(orders) - 0.4)
ax.set_ylim(0, 12.5)
seven(ax, x=-0.6)
ax.set_xlabel("Charging factor (input), most influential first")
ax.set_ylabel("Discounted payback (years)")
save(fig, "F1_factor_orders.png")

# F2. Investment on x; payback and fragility on y --------------------------------
sc = F["screened"]
fig, axes = frame("The decay formula picks the kit",
                  "Every kit that pays back within 7 years on the base case,\nplotted against what it costs to build.",
                  rows=2, sharex=True, hspace=0.12, left=0.15)
ax1, ax2 = axes[:, 0]
cap = np.array([r["capex"] for r in sc]) / 1e5
p50 = np.array([r["mc"]["disc_p50"] for r in sc])
frag = np.array([r["fragility"] for r in sc])
col = [S1 if r["in_pocket"] else GREY for r in sc]
ax1.scatter(cap, p50, s=16, c=col, lw=0, alpha=0.8)
ax2.scatter(cap, frag, s=16, c=col, lw=0, alpha=0.8)
marks = {"Decay formula (lowest fragility)": (S3, "Decay pick"), "Classic: shortest base payback": (S2, "Shortest payback"),
         "Classic: highest NPV": (INK, "Highest NPV"), "Classic: lowest capex": (S3, "Lowest capex")}
groups = {}
for k, (c, lab) in marks.items():
    r = F["rivals"][k]
    groups.setdefault((tuple(r["kit"]), r["kw"]), []).append((c, lab))
for n, ((kit, kw), items) in enumerate(groups.items()):
    m = next(s for s in sc if tuple(s["kit"]) == kit and s["kw"] == kw)
    c = items[0][0]
    lab = " = ".join(l for _, l in items) + f"\n{kit[0]} sockets, {kit[2]} kWp, {kit[3]} kWh, {kw:g} kW"
    for ax, yv in ((ax1, m["mc"]["disc_p50"]), (ax2, m["fragility"])):
        ax.scatter([m["capex"] / 1e5], [yv], s=130, color=c, edgecolor="white", lw=1.5, zorder=3)
    ax2.annotate(lab, (m["capex"] / 1e5, m["fragility"]), xytext=[(13.0, 0.93), (14.2, 0.66), (15.2, 0.42)][n],
                 textcoords="data", fontsize=9.5, color=c, weight="bold", va="center",
                 bbox=dict(fc="white", ec="none", alpha=0.9, pad=1.5),
                 arrowprops=dict(arrowstyle="-", color=c, lw=0.8, shrinkB=6))
ax1.set_ylim(5.5, 12)
seven(ax1, x=cap.min())
ax1.set_ylabel("Median discounted\npayback (years)")
ax2.set_ylabel("Fragility  Σ (cₘ xₘ⁻ᵐ)²")
ax2.set_xlabel("Capital invested (₹ lakh, input)")
ax1.text(0.99, 0.04, "Blue: money back in 7 y across random years\nGrey: only on the base case",
         transform=ax1.transAxes, ha="right", fontsize=9.5, color=INK2)
save(fig, "F2_decay_selection.png")

# F3. Uncertainty bands: year on x, cash on y ------------------------------------
fig, axes = frame("Uncertainty bands",
                   "Cumulative discounted cash over 300 random years:\nband = 10th–90th percentile, line = median.",
                   left=0.15)
ax = axes[0, 0]
yrs = np.arange(16)
for lab, fin, c in (("Decay pick: " + KIT, F["rivals"]["Decay formula (lowest fragility)"]["final"], S1),
                    ("Chat design: 8 sockets, 1 DC, 20 kWp, 25 kWh, 45 kW", F["team_final"], S2)):
    fan = {k: np.array(v) / 1e5 for k, v in fin["fan"].items()}
    ax.fill_between(yrs, fan["10"], fan["90"], color=c, alpha=0.18, lw=0)
    ax.plot(yrs, fan["50"], color=c, lw=3, label=lab)
ax.axhline(0, color=INK, lw=1)
ax.axvline(F["target"], color=INK2, ls="--", lw=1.2)
ax.text(F["target"] + 0.15, -24, "7 years", color=INK2, fontsize=11)
ax.set_xlabel("Years after opening (input)")
ax.set_ylabel("Money back, ₹ lakh (discounted)")
ax.legend(loc="upper left", frameon=False, fontsize=10)
save(fig, "F3_uncertainty_bands.png")

# F4. Resilience: battery size on x; payback and service on y --------------------
res = F["resilience"]
sizes = sorted({r["bess"] for r in res})
fig, axes = frame("The price of resilience",
                  f"Battery size on the decay pick ({W['kit'][0]} sockets, {W['kit'][2]} kWp, {W['kw']:g} kW).\n"
                  "Top: what it costs. Bottom: what it buys when the grid fails.",
                  rows=2, sharex=True, hspace=0.15, left=0.15)
ax1, ax2 = axes[:, 0]
base = sorted([r for r in res if r["outage_h"] == 0], key=lambda r: r["bess"])
ax1.plot(sizes, [min(r["disc"] or 20, 16) for r in base], color=S1, lw=3, marker="o")
for r in base:
    ax1.text(r["bess"], min(r["disc"] or 20, 16) + 0.5, ">15" if not r["disc"] or r["disc"] > 15 else f"{r['disc']:.1f}",
             ha="center", fontsize=9.5, color=S1)
ax1.set_ylim(0, 18)
seven(ax1, x=0)
ax1.set_ylabel("Discounted payback,\nnormal grid (years)")
for h, c in ((0, GREY), (2, S3), (4, S1), (6, S2)):
    pts = sorted([r for r in res if r["outage_h"] == h], key=lambda r: r["bess"])
    ax2.plot(sizes, [100 * r["served"] for r in pts], color=c, lw=2.5, marker="o",
             label="No outage" if h == 0 else f"{h} h outage a day")
ax2.set_ylabel("Customers served (%)")
ax2.set_xlabel("Battery size (kWh, input)")
ax2.legend(loc="lower right", frameon=False, fontsize=10, ncol=2)
ax2.set_xticks(sizes)
save(fig, "F4_resilience_curve.png")

# F5. Random years: each top factor on x, payback on y (2 x 2) --------------------
fin = F["rivals"]["Decay formula (lowest fragility)"]["final"]
d = np.minimum(np.array(fin["disc_all"]), 16)
npass = sum(v["pass"] for v in F["stress"].values())
top4 = orders[:4]
fig, axes = frame("How sure is the 7-year promise?",
                  f"Decay pick ({KIT}). 300 random years, all 13 factors drawn together; each dot is one year.\n"
                  f"Money back ≤7 y: {100*fin['p_simple_7']:.0f}% of years (simple), {100*fin['p_disc_7']:.0f}% "
                  f"(discounted). Payback P10 / P50 / P90 = {fin['disc_p10']:.1f} / {fin['disc_p50']:.1f} / "
                  f"{fin['disc_p90']:.1f} y. Stress tests passed: {npass}/24.",
                  size=WIDE, rows=1, cols=4, top=0.74, bottom=0.17, left=0.06, wspace=0.12)
KEYS = {"Two-wheeler charger draw (kW)": "p2w", "Overall customer numbers": "demand", "Delivery / public customers": "pub",
        "Day users (students, staff)": "flex", "Auto share of public energy": "auto_share",
        "Price sensitivity (%/₹)": "slope", "Customer patience (h)": "patience", "Sun (share of TN average)": "sun",
        "Grid outage (h/day)": "outage_h", "Capex (x quotes)": "capex_x", "Grid tariff (x TNERC)": "tariff_x",
        "Battery cost (₹/kWh)": "c_bess", "Export credit (₹/kWh)": "export"}
for j, (ax, name) in enumerate(zip(axes[0], top4)):
    xv = np.array(fin["inputs_all"][KEYS[name]])
    if KEYS[name] == "slope":
        xv = xv * 100
    ax.scatter(xv, d, s=12, c=[S1 if v <= F["target"] else S2 for v in d], lw=0, alpha=0.75)
    b = np.polyfit(xv, d, 1)
    xs = np.linspace(xv.min(), xv.max(), 10)
    ax.plot(xs, np.polyval(b, xs), color=INK, lw=1.2)
    ax.set_ylim(3, 16.5)
    seven(ax, label=j == 0, x=xv.min())
    ax.set_xlabel(f"m={j+1}: {name}", fontsize=10.5)
    if j:
        ax.tick_params(labelleft=False)
axes[0, 0].set_ylabel("Discounted payback (years)")
save(fig, "F5_winner_robustness.png")

# F6. Vehicle mix on x, payback and service on y ----------------------------------
mx = F["mixes"]
names = list(mx)
fig, axes = frame("Which vehicles to target",
                  f"Decay pick ({KIT}) under five customer mixes.",
                  rows=2, sharex=True, hspace=0.15, left=0.15, bottom=0.16)
ax1, ax2 = axes[:, 0]
vals = [mx[k]["disc"] or 20 for k in names]
ax1.bar(range(len(names)), vals, color=[S1 if v <= F["target"] else S2 for v in vals], width=0.6)
for i, v in enumerate(vals):
    ax1.text(i, v - 0.25, f"{v:.1f} y", ha="center", va="top", fontsize=11, color="white", weight="bold")
ax1.set_ylim(0, 9)
seven(ax1, x=-0.5)
ax1.set_ylabel("Discounted payback (years)")
srv = [100 * mx[k]["served"] for k in names]
ax2.bar(range(len(names)), srv, color=LIGHT, width=0.6)
for i, v in enumerate(srv):
    ax2.text(i, v + 0.5, f"{v:.0f}%", ha="center", fontsize=10.5)
ax2.set_ylim(70, 102)
ax2.set_ylabel("Customers served (%)")
ax2.set_xticks(range(len(names)), [wrap(k, 13) for k in names], fontsize=10)
ax2.set_xlabel("Customer mix (input)")
save(fig, "F6_vehicle_mixes.png")
print("foundation charts written")
