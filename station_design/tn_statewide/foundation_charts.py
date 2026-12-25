"""Charts for the foundation study. Run after foundation.py."""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).parent
F = json.loads((ROOT / "results" / "foundation.json").read_text())
OUT = ROOT / "charts"
INK, INK2, GRID_C = "#191919", "#666666", "#eeeeee"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
LIGHT, GREY = "#cce3fd", "#d9d9d9"
plt.rcParams.update({"font.size": 14, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK})
FOOT = "Simulated, Tamil Nadu average sun, assumed demand and prices · discounted at 9%"
W = F["winner"]
KIT = f"{W['kit'][0]} sockets, {W['kit'][2]} kWp, {W['kit'][3]} kWh, {W['kw']:g} kW"


def frame(title, subtitle, left=0.16, size=(7.2, 9)):
    fig, ax = plt.subplots(figsize=size, dpi=150)
    fig.subplots_adjust(left=left, right=0.94, top=0.78, bottom=0.12)
    fig.text(0.05, 0.94, title, fontsize=21, weight="bold", va="top")
    fig.text(0.05, 0.875, subtitle, fontsize=12.5, color=INK2, va="top", linespacing=1.4)
    fig.text(0.05, 0.025, FOOT, fontsize=10, color=INK2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)


# F1. Charging factors ranked into orders ---------------------------------------
orders = sorted(F["orders"], key=lambda k: F["orders"][k]["order"])
fig, ax = frame("Which charging factors matter",
                "Payback swing on the reference kit when each factor goes\nlow → high. "
                "Rank = order m; weight cₘ halves each order.", left=0.44)
base = F["ref_base"]
for i, k in enumerate(orders):
    s = F["swings"][k]
    lo, hi = sorted((s["low"], s["high"]))
    ax.barh(i, hi - lo, left=lo, color=S1 if i < 4 else LIGHT, height=0.62)
    ax.text(11.2, i, f"m = {F['orders'][k]['order']}   c = {F['orders'][k]['weight']:.2g}",
            va="center", fontsize=9.5, color=INK2)
ax.axvline(base, color=INK2, lw=1)
ax.axvline(F["target"], color=S2, lw=1.5, ls="--")
ax.text(F["target"], len(orders) - 0.3, " 7-year line", color=S2, fontsize=10, va="top")
ax.set_yticks(range(len(orders)), orders, fontsize=10.5)
ax.invert_yaxis()
ax.set_xlabel("Discounted payback (years)")
ax.set_xlim(0, 15)
ax.grid(axis="x", color=GRID_C)
ax.set_axisbelow(True)
save(fig, "F1_factor_orders.png")

# F2. Decay formula picks the kit ------------------------------------------------
fig, ax = frame("The decay formula picks the kit",
                "Every kit that pays back in 7 years on the base case.\n"
                "Lower fragility = safer margin on the factors that matter.")
sc = F["screened"]
x = [r["mc"]["disc_p50"] for r in sc]
y = [r["fragility"] for r in sc]
col = [S1 if r["in_pocket"] else GREY for r in sc]
ax.scatter(x, y, s=18, c=col, alpha=0.7, lw=0)
marks = {"Decay formula (lowest fragility)": (S3, "Decay pick"), "Classic: shortest base payback": (S2, "Shortest payback"),
         "Classic: highest NPV": (INK, "Highest NPV"), "Classic: lowest capex": (INK2, "Lowest capex")}
groups = {}
for k, (c, lab) in marks.items():
    r = F["rivals"][k]
    groups.setdefault((tuple(r["kit"]), r["kw"]), []).append((c, lab))
offsets = [(10, -4), (10, 14), (10, 30)]
for n, ((kit, kw), items) in enumerate(sorted(groups.items(), key=lambda g: -len(g[1]))):
    m = next(s for s in sc if tuple(s["kit"]) == kit and s["kw"] == kw)
    c = items[0][0]
    lab = " = ".join(l for _, l in items) + f"\n{kit[0]} sockets, {kit[2]} kWp, {kit[3]} kWh, {kw:g} kW"
    ax.scatter([m["mc"]["disc_p50"]], [m["fragility"]], s=140, color=c, edgecolor="white", lw=1.5, zorder=3)
    ax.annotate(lab, (m["mc"]["disc_p50"], m["fragility"]), xytext=offsets[n % 3], textcoords="offset points",
                fontsize=10, color=c, weight="bold", arrowprops=dict(arrowstyle="-", color=c, lw=0.8))
ax.axvline(F["target"], color=S2, ls="--", lw=1.2)
ax.set_xlabel("Median discounted payback over random years (y)")
ax.set_xlim(6.4, 10.5)
ax.set_ylabel("Fragility  Σ (cₘ xₘ⁻ᵐ)²")
ax.grid(color=GRID_C)
ax.text(0.02, 0.98, "Blue: money back in 7 y across random years\nGrey: only on the base case",
        transform=ax.transAxes, va="top", fontsize=10, color=INK2)
save(fig, "F2_decay_selection.png")

# F3. Uncertainty bands ---------------------------------------------------------
fig, ax = frame("Uncertainty bands",
                "Cumulative discounted cash over 300 random years:\nband = 10th–90th percentile, line = median.")
yrs = np.arange(16)
for (lab, fin, c) in (("Decay pick: " + KIT, F["rivals"]["Decay formula (lowest fragility)"]["final"], S1),
                      ("Chat design: 8 sockets, 1 DC, 20 kWp, 25 kWh", F["team_final"], S2)):
    fan = {k: np.array(v) / 1e5 for k, v in fin["fan"].items()}
    ax.fill_between(yrs, fan["10"], fan["90"], color=c, alpha=0.18, lw=0)
    ax.plot(yrs, fan["50"], color=c, lw=3, label=lab)
ax.axhline(0, color=INK, lw=1)
ax.axvline(F["target"], color=INK2, ls="--", lw=1.2)
ax.text(F["target"] + 0.15, ax.get_ylim()[0] * 0.92, "7 years", color=INK2, fontsize=11)
ax.set_xlabel("Year")
ax.set_ylabel("Money back, ₹ lakh (discounted)")
ax.legend(loc="upper left", frameon=False, fontsize=10)
ax.grid(color=GRID_C)
save(fig, "F3_uncertainty_bands.png")

# F4. Resilience curve ----------------------------------------------------------
fig, ax = frame("The price of resilience",
                f"Battery size on the decay pick ({W['kit'][0]} sockets, {W['kit'][2]} kWp).\n"
                "Each step right buys outage service; each step up costs payback.")
res = F["resilience"]
for h, c in ((2, S3), (4, S1), (6, S2)):
    pts = sorted([r for r in res if r["outage_h"] == h], key=lambda r: r["bess"])
    xs = [100 * r["served"] for r in pts]
    ys = [min(r["disc"] or 20, 16) for r in pts]
    ax.plot(xs, ys, color=c, lw=2.5, marker="o", label=f"{h} h outage a day")
    for r, xx, yy in zip(pts, xs, ys):
        if h == 4:
            ax.annotate(f"{r['bess']} kWh", (xx, yy), xytext=(6, -12), textcoords="offset points", fontsize=9.5, color=c)
ax.axhline(F["target"], color=INK2, ls="--", lw=1.2)
ax.text(ax.get_xlim()[0] if False else min(100 * r["served"] for r in res), F["target"] + 0.2, "7-year line",
        color=INK2, fontsize=10)
ax.set_xlabel("Customers served on outage days (%)")
ax.set_ylabel("Discounted payback, normal grid (years)")
ax.set_ylim(0, 17)
ax.legend(loc="upper left", frameon=False, fontsize=11)
ax.grid(color=GRID_C)
save(fig, "F4_resilience_curve.png")

# F5. Winner robustness ---------------------------------------------------------
fin = F["rivals"]["Decay formula (lowest fragility)"]["final"]
npass = sum(v["pass"] for v in F["stress"].values())
fig, ax = frame("How sure is the 7-year promise?",
                f"Decay pick ({KIT}).\n300 random years with all 13 factors varied together.")
d = np.minimum(np.array(fin["disc_all"]), 16)
ax.hist(d, bins=np.arange(0, 16.5, 0.5), color=LIGHT, edgecolor="white")
for q, lab in (("disc_p10", "P10"), ("disc_p50", "P50"), ("disc_p90", "P90")):
    ax.axvline(fin[q], color=S1, lw=2 if lab == "P50" else 1.2, ls="-" if lab == "P50" else ":")
    ax.text(fin[q], ax.get_ylim()[1] * 0.97, f" {lab} {fin[q]:.1f} " , color=S1, fontsize=11, va="top",
            ha="right" if lab == "P10" else "left")
ax.axvline(F["target"], color=S2, ls="--", lw=1.5)
ax.set_xlabel("Discounted payback (years)")
ax.set_ylabel("Random years")
ax.text(0.98, 0.70, f"Money back ≤ 7 y\n(discounted): {100*fin['p_disc_7']:.0f}% of years\n"
        f"(simple): {100*fin['p_simple_7']:.0f}% of years\n\nStress tests passed: {npass}/24",
        transform=ax.transAxes, ha="right", va="top", fontsize=12)
save(fig, "F5_winner_robustness.png")

# F6. Vehicle mixes -------------------------------------------------------------
mx = F["mixes"]
names = list(mx)
fig, ax = frame("Which vehicles to target",
                f"Decay pick ({KIT}) under five customer mixes.", left=0.38)
vals = [mx[k]["disc"] or 20 for k in names]
ax.barh(names, vals, color=[S1 if v <= F["target"] else S2 for v in vals], height=0.6)
for i, k in enumerate(names):
    ax.text(vals[i] + 0.2, i, f"{vals[i]:.1f} y · {100*mx[k]['served']:.0f}% served · ₹{mx[k]['price']:.1f}/kWh",
            va="center", fontsize=10)
ax.axvline(F["target"], color=INK2, ls="--", lw=1.2)
ax.invert_yaxis()
ax.set_xlim(0, 20)
ax.set_xlabel("Discounted payback (years)")
ax.grid(axis="x", color=GRID_C)
ax.set_axisbelow(True)
save(fig, "F6_vehicle_mixes.png")
print("foundation charts written")
