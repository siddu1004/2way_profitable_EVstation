"""Paper figures at IEEE column width (3.5 in), 8-pt text, 300 dpi. Inputs on x, outputs on y.
Run from station_design/tn_statewide: python paper/figs.py"""
import json
import pathlib
import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tn_station as tn  # noqa: E402

OUT = ROOT / "paper" / "figs"
R = lambda n: json.loads((ROOT / "results" / n).read_text())
CAL = json.loads((ROOT / "data" / "calibration.json").read_text())
B, O, G, P, K, GR, LB = "#1f6fd1", "#e8702a", "#1a9e77", "#7b5cc4", "#222222", "#777777", "#c9dcf5"
W = 3.5
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
                     "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "lines.linewidth": 1.3,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.5, "axes.axisbelow": True,
                     "legend.frameon": False})


DATA, EXTRA = {}, {}        # numbers behind every figure -> figs/figure_data.json (used by make_calcs.py)


def _num(v):
    return [round(float(x), 6) for x in np.asarray(v, float).ravel()]


def capture(fig, name):
    """Record exactly what is drawn: axis labels, every labelled line and bar series, tick labels."""
    out = []
    for ax in fig.axes:
        a = dict(xlabel=ax.get_xlabel(), ylabel=ax.get_ylabel(),
                 xticklabels=[t.get_text().replace("\n", " ") for t in ax.get_xticklabels()],
                 xticks=_num(ax.get_xticks()), lines=[], bars=[], refs=[])
        for ln in ax.get_lines():
            x, y = np.asarray(ln.get_xdata(), float), np.asarray(ln.get_ydata(), float)
            if ln.get_transform() != ax.transData:          # axhline / axvline
                v = y[0] if np.allclose(y, y[0]) else x[0]
                a["refs"].append(dict(label=ln.get_label(), axis="y" if np.allclose(y, y[0]) else "x", value=float(v)))
                continue
            a["lines"].append(dict(label=ln.get_label(), x=_num(x), y=_num(y)))
        for c in ax.containers:
            if hasattr(c, "patches"):
                xs = [r.get_x() + r.get_width() / 2 for r in c.patches]
                a["bars"].append(dict(label=c.get_label(), x=_num(xs), height=_num([r.get_height() for r in c.patches]),
                                      bottom=_num([r.get_y() for r in c.patches])))
        out.append(a)
    DATA[name.replace(".png", "")] = dict(axes=out, **EXTRA.pop(name, {}))


def save(fig, name):
    capture(fig, name)
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def seven(ax, txt=True, x=None):
    ax.axhline(7, color=O, ls="--", lw=0.9)
    if txt:
        ax.text(ax.get_xlim()[0] if x is None else x, 7.1, "7-year target", color=O, fontsize=6.5, va="bottom")



def one(h=2.4):
    return plt.subplots(figsize=(W, h))


import pandas as pd  # noqa: E402

# tariff ------------------------------------------------------------------------------------
fig, a1 = one(2.0)
h = np.arange(0, 24, 0.25)
a1.step(np.r_[h, 24], np.r_[tn.TARIFF, tn.TARIFF[-1]], where="post", color=K)
a1.set_ylabel("Grid tariff (₹/kWh)")
a1.set_xlabel("Hour of day")
a1.set_ylim(5.5, 10.7)
a1.set_xticks(range(0, 25, 3))
a1.set_xlim(0, 24)
for x0, x1, lab in ((9, 16, "solar ₹6.50"), (18, 22, "peak ₹9.75")):
    a1.axvspan(x0, x1, color=LB if x0 == 9 else "#fbe1cf", alpha=0.6, lw=0)
    a1.text((x0 + x1) / 2, 10.1, lab, ha="center", fontsize=6.8)
a1.text(0.6, 8.35, "normal ₹8.10", fontsize=6.8)
save(fig, "tariff.png")

# demand profile ------------------------------------------------------------------------------
fig, a2 = one(2.4)
hh = np.arange(24)
sz = np.array(CAL["shenzhen"]["hourly_profile"]) * 100
model = tn.PROFILE["pub"].reshape(24, 4).sum(1) * 100
a2.bar(hh + 0.3, model, 0.4, color=LB, label="Model: public riders (assumed)")
a2.bar(hh + 0.7, sz, 0.4, color=B, label="Measured: 18,061 chargers, Shenzhen")
a2.set_xlabel("Hour of day")
a2.set_ylabel("Share of daily energy (%)")
a2.set_xticks(range(0, 25, 3))
a2.set_xlim(0, 24)
a2.set_ylim(0, 21)
a2.legend(loc="upper left")
save(fig, "demand_profile.png")

# solar --------------------------------------------------------------------------------------
fig, a1 = one(2.4)
m = np.arange(12)
for (city, v), c in zip(CAL["solar"]["cities"].items(), (B, G, P, O)):
    a1.plot(m, v["pv_yield"], marker="o", ms=2.5, color=c, lw=1, label=city)
a1.plot(m, tn.MONTH_YIELD, color=K, ls="--", lw=1.3, label="Model assumption")
a1.set_xticks(m, ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
a1.set_xlabel("Month")
a1.set_ylabel("PV yield (kWh/kWp/day)")
a1.set_ylim(1.5, 5.9)
a1.legend(ncol=3, loc="lower center", columnspacing=0.8, handlelength=1.4, fontsize=6.3)
save(fig, "solar.png")

# TN prices ----------------------------------------------------------------------------------
d = pd.read_csv(ROOT / "data" / "raw" / "india_stations.csv", low_memory=False)
t = d[d["state"].astype(str).str.contains("Tamil", case=False)].copy()


def first_price(s):
    mm = re.findall(r"(?:Rs\.?|₹|INR)\s*([0-9]+(?:\.[0-9]+)?)", str(s), flags=re.I)
    return float(mm[0]) if mm and "kwh" in str(s).lower() else np.nan


t["p"] = t["pricing"].map(first_price)
ac, dc = t[t["max_power_kw"] <= 22]["p"].dropna(), t[t["max_power_kw"] > 22]["p"].dropna()
fig, a2 = one(2.3)
a2.hist([ac.clip(5, 30), dc.clip(5, 30)], bins=np.arange(5, 31, 1), stacked=True, color=[G, B],
        label=[f"AC ≤22 kW: n={len(ac)}, median ₹{ac.median():.1f}", f"DC >22 kW: n={len(dc)}, median ₹{dc.median():.0f}"])
a2.axvline(13, color=O, ls="--", lw=1)
a2.text(12.6, 150, "model\n≈ ₹13", color=O, fontsize=6.5, ha="right")
a2.set_ylim(0, 450)
a2.set_xlabel("Advertised price in Tamil Nadu (₹/kWh)")
a2.set_ylabel("Stations")
a2.legend(loc="upper right")
save(fig, "tn_prices.png")
# Fig 4: pricing algorithms ----------------------------------------------------------------
tr = R("tn_results.json")
lab = {("static_tiered", "None"): "Fixed\n2-tier", ("tod_mirror", "None"): "Grid +\nmarkup",
       ("orders", "None"): "Decay\nprice", ("static", "None"): "Fixed\n₹13", ("scarcity", "None"): "Scarcity\nrule",
       ("bandit", "None"): "Bandit", ("lookup", "['bingo', 'maccready', 'triangle']"): "Lookup\n+ rules"}
vals = {}
for r in tr["algorithms"]:
    k = (r["algo"], str(r["rules"]))
    if tuple(r["design"]) == (12, 0, 15, 15) and k in lab:
        vals.setdefault(k, []).append(r["disc"] if r["disc"] is not None else 20)
order = sorted(vals, key=lambda k: -np.median(vals[k]))
fig, ax = plt.subplots(figsize=(W, 2.4))
y = [np.median(vals[k]) for k in order]
ax.bar(range(len(order)), y, 0.62, color=[B if "lookup" in k[0] or "bandit" in k[0] else LB for k in order])
for i, v in enumerate(y):
    ax.text(i, v + 0.15, f"{v:.1f}", ha="center", fontsize=6.8)
ax.set_xticks(range(len(order)), [lab[k] for k in order], fontsize=6.6)
ax.set_xlabel("Pricing algorithm (same kit: 12 sockets, 15 kWp, 15 kWh)")
ax.set_ylabel("Discounted payback (years)")
ax.set_ylim(0, 11.5)
seven(ax, x=-0.45)
EXTRA["pricing.png"] = dict(per_seed={lab[k].replace("\n", " "): _num(vals[k]) for k in order})
save(fig, "pricing.png")

# Fig 5: factor ranking --------------------------------------------------------------------
fj = R("foundation.json")
names = sorted(fj["orders"], key=lambda k: fj["orders"][k]["order"])
short = {"Overall customer numbers": "Customers", "Capex (x quotes)": "Capex", "Price sensitivity (%/₹)": "Price\nsens.",
         "Delivery / public customers": "Public\nriders", "Day users (students, staff)": "Day\nusers",
         "Battery cost (₹/kWh)": "BESS\ncost", "Grid tariff (x TNERC)": "Grid\ntariff",
         "Two-wheeler charger draw (kW)": "2W\nkW", "Sun (share of TN average)": "Sun", "Grid outage (h/day)": "Outage",
         "Customer patience (h)": "Patience", "Auto share of public energy": "Auto\nshare", "Export credit (₹/kWh)": "Export"}
fig, ax = plt.subplots(figsize=(W, 2.6))
for i, n in enumerate(names):
    lo, hi = fj["swings"][n]["low"], fj["swings"][n]["high"]
    ax.plot([i, i], [min(lo, hi), max(lo, hi)], color=B if i < 4 else LB, lw=5.5, solid_capstyle="butt")
    if i < 5:
        ax.text(i, max(lo, hi) + 0.15, f"{fj['orders'][n]['weight']:.2f}", ha="center", fontsize=6, va="bottom")
ax.axhline(fj["ref_base"]["disc"] if isinstance(fj["ref_base"], dict) else fj["ref_base"], color=GR, lw=0.7, ls=":")
ax.set_xticks(range(len(names)), [f"{short[n].replace(chr(10), ' ')} ({i + 1})" for i, n in enumerate(names)],
              fontsize=6.3, rotation=45, ha="right", rotation_mode="anchor")
ax.set_xlabel("Factor (order m), ranked by payback swing; label above bar: weight cₘ")
ax.set_ylabel("Discounted payback (years)")
ax.set_ylim(4.5, 10.4)
EXTRA["factors.png"] = dict(table=[dict(factor=n, order=i + 1, weight=fj["orders"][n]["weight"],
                                       low=fj["swings"][n]["low"], high=fj["swings"][n]["high"]) for i, n in enumerate(names)])
save(fig, "factors.png")

# Fig 6: three worlds ----------------------------------------------------------------------
worlds = [("Assumed\ninputs", R("foundation.json")), ("Measured sun +\nprice response", R("foundation_calibrated.json")),
          ("…and prices\nup to ₹20", R("foundation_market.json"))]
fig, ax = plt.subplots(figsize=(W, 2.5))
data = [np.clip(f["rivals"]["Decay formula (lowest fragility)"]["final"]["disc_all"], 0, 20) for _, f in worlds]
bp = ax.boxplot(data, positions=range(3), widths=0.45, whis=(10, 90), showfliers=False, patch_artist=True,
                medianprops=dict(color=O, lw=1.2))
for b_ in bp["boxes"]:
    b_.set(facecolor=LB, edgecolor=B, lw=0.8)
for i, (_, f) in enumerate(worlds):
    r = f["rivals"]["Decay formula (lowest fragility)"]
    k = r["kit"]
    ax.text(i + 0.28, np.median(data[i]), f"{np.median(data[i]):.1f} y\n{100 * r['final']['p_disc_7']:.0f}% ≤7 y",
            fontsize=6.3, va="center")
    ax.text(i, 1.0, f"{k[0]}/{k[2]}/{k[3]}\n{r['kw']:g} kW", ha="center", fontsize=6, color=GR)
ax.set_xticks(range(3), [n for n, _ in worlds], fontsize=6.8)
ax.set_xlabel("Input world (kit: sockets/kWp/kWh, sanction)")
ax.set_ylabel("Discounted payback (years)")
ax.set_ylim(0, 11.5)
ax.set_xlim(-0.5, 2.85)
seven(ax, x=1.42)
EXTRA["worlds.png"] = dict(box={n.replace("\n", " "): dict(kit=f["rivals"]["Decay formula (lowest fragility)"]["kit"],
                                                          values=_num(v)) for (n, f), v in zip(worlds, data)})
save(fig, "worlds.png")

# battery -----------------------------------------------------------------------------------
res = fj["resilience"]
bess = sorted({r["bess"] for r in res})
fig, a1 = one(2.2)
pb = [next(r["disc"] for r in res if r["bess"] == b and r["outage_h"] == 0) for b in bess]
a1.plot(bess, np.clip(np.array([p if p else 16 for p in pb], float), 0, 16), marker="o", ms=3, color=B)
a1.set_xlabel("Battery size (kWh), kit 10 sockets, 10 kWp, 15 kW")
a1.set_ylabel("Discounted payback (years)")
a1.set_ylim(0, 16.5)
seven(a1, x=0)
save(fig, "battery_payback.png")
fig, a2 = one(2.3)
for oh, c in zip(sorted({r["outage_h"] for r in res}), (K, B, G, O)):
    sv = [100 * next(r["served"] for r in res if r["bess"] == b and r["outage_h"] == oh) for b in bess]
    a2.plot(bess, sv, marker="o", ms=2.5, color=c, label=f"{oh} h/day outage")
a2.set_xlabel("Battery size (kWh), kit 10 sockets, 10 kWp, 15 kW")
a2.set_ylabel("Customers served (%)")
a2.legend(ncol=2, loc="lower right")
a2.set_ylim(70, 93)
save(fig, "battery_served.png")

# Fig 8/9: sizing --------------------------------------------------------------------------
S = R("sizing_algorithms.json")
fig, ax = plt.subplots(figsize=(W, 2.5))
for (n, runs), c in zip(S["runs"].items(), (GR, B, G, P)):
    L = max(len(r["trace"]) for r in runs)
    trc = np.array([r["trace"] + [r["trace"][-1]] * (L - len(r["trace"])) for r in runs])
    ax.plot(np.arange(1, L + 1), trc.mean(0), color=c, label=n)
ax.axhline(S["exhaustive_coarse"]["J"], color=O, ls=":", lw=1.1, label="Exhaustive, coarse 680-kit grid")
ax.axhline(S["milp"]["eval"]["J"], color=K, ls="--", lw=0.9, label="Deterministic MILP kit")
ax.set_yscale("log")
ax.set_yticks([0.15, 0.2, 0.3, 0.5, 1, 2, 3], ["0.15", "0.2", "0.3", "0.5", "1", "2", "3"])
ax.minorticks_off()
ax.set_xlabel("Kits evaluated (of 292,144)")
ax.set_ylabel("Best objective J (log)")
ax.legend(loc="upper right", fontsize=6.3, framealpha=1, frameon=True, edgecolor="white")
save(fig, "convergence.png")

fin = S["final"]
nm = {"Random search": "Random", "Genetic algorithm": "GA", "Particle swarm": "PSO", "Simulated annealing": "SA",
      "Exhaustive coarse grid": "Coarse\ngrid", "Deterministic MILP": "MILP"}
fig, ax = plt.subplots(figsize=(W, 2.6))
keys = list(fin)
bp = ax.boxplot([np.clip(fin[k]["disc_all"], 0, 20) for k in keys], positions=range(len(keys)), widths=0.5,
                whis=(10, 90), showfliers=False, patch_artist=True, medianprops=dict(color=O, lw=1.2))
for i, b_ in enumerate(bp["boxes"]):
    b_.set(facecolor="#fbe1cf" if "MILP" in keys[i] else LB, edgecolor=B, lw=0.8)
for i, k in enumerate(keys):
    kt = fin[k]["kit"]
    ax.text(i, 1.6, f"{kt[0]}/{kt[2]}/{kt[3]}\n{100 * fin[k]['mc']['p_disc_7']:.0f}%", ha="center", fontsize=5.8, color=K)
ax.set_xticks(range(len(keys)), [nm[k] for k in keys], fontsize=6.8)
ax.set_xlabel("Sizing method (label: kit sockets/kWp/kWh; share of years ≤ 7 y)")
ax.set_ylabel("Discounted payback (years)")
ax.set_ylim(1, 11)
seven(ax, x=-0.45)
EXTRA["methods.png"] = dict(box={nm[k].replace("\n", " "): dict(kit=fin[k]["kit"], values=_num(np.clip(fin[k]["disc_all"], 0, 20)))
                                 for k in keys})
save(fig, "methods.png")


# queue -------------------------------------------------------------------------------------
gp = R("grid_physics.json")
for key, fname, ylab in (("p_block", "queue_block.png", "Riders turned away (%)"), ("wq_min", "queue_wait.png", "Mean wait in queue (min)")):
    fig, a = one(2.3)
    for (n, rows), c in zip(gp["queue"]["curves"].items(), (B, G, O)):
        a.plot([r["sockets"] for r in rows], [(100 if key == "p_block" else 1) * r[key] for r in rows], marker="o", ms=2.5, color=c, label=n)
    a.axvline(10, color=GR, lw=0.7, ls=":")
    a.set_ylabel(ylab)
    a.set_xlabel(f"Sockets (M/M/s/K, K = s + 4, busiest hour λ = {gp['queue']['peak_lambda']:.1f}/h)")
    a.legend(loc="upper right")
    save(fig, fname)

# transformer --------------------------------------------------------------------------------
T = gp["transformer"]
CASES = (("Homes only", K, ":"), ("Hub, fixed ₹13, no battery", O, "-"),
         ("Hub, lookup pricing + 10 kWh", B, "-"), ("Hub, lookup + 10 kWh, peak cap 8 kW", G, "--"))
fig, a1 = one(2.4)
hh = np.arange(96) / 4
for n, c, ls in CASES:
    a1.plot(hh, T[n]["hs_may_day"], color=c, ls=ls, lw=1.1, label=n.replace("Hub, ", "").replace("lookup pricing", "lookup"))
a1.set_xlabel("Hour of day (mean May day, Chennai ambient)")
a1.set_ylabel("Transformer hot-spot (°C)")
a1.set_xticks(range(0, 25, 3))
a1.set_xlim(0, 24)
a1.set_ylim(50, 112)
a1.legend(loc="upper left", fontsize=6.3)
save(fig, "hotspot.png")

fig, a2 = one(2.4)
sw = gp["sweep"]
xs = [float(k) for k in sw]
for n, c, ls in CASES:
    a2.plot(xs, [sw[k][n]["lol_h"] for k in sw], marker="o", ms=2.5, color=c, ls=ls,
            label=n.replace("Hub, ", "").replace("lookup pricing", "lookup"))
a2.set_yscale("log")
a2.set_yticks([20, 50, 100, 200, 500], ["20", "50", "100", "200", "500"])
a2.minorticks_off()
a2.set_xlabel("Existing transformer loading (homes' peak, p.u. of 100 kVA)")
a2.set_ylabel("Insulation ageing (equiv. h/yr)")
a2.legend(loc="upper left", fontsize=6.3)
save(fig, "ageing.png")
# Fig 12/13: DAC-L -------------------------------------------------------------------------
D = R("dynamic_layer.json")
cols = {"Lookup, assumed 0.08": (GR, "Fixed belief 0.08"), "Lookup, told the truth": (G, "Told the truth"),
        "DAC-L (decay-adaptive learner)": (B, "DAC-L"), "Running-mean learner": (P, "Running mean")}
fig, ax = plt.subplots(figsize=(W, 2.5))
Tt = D["truths"]
x = np.arange(len(Tt))
for i, (c, (col, lb)) in enumerate(cols.items()):
    ax.bar(x + (i - 1.5) * 0.2, [D["summary"][f"20|{t}|{c}"]["cash1"] / 1e5 for t in Tt], 0.2, color=col, label=lb)
ax.set_xticks(x, [f"{t}" + ("\n(measured)" if t == 0.035 else "\n(assumed)" if t == 0.08 else "") for t in Tt])
ax.set_xlabel("True price sensitivity (share of demand lost per ₹)")
ax.set_ylabel("Year-1 cash (₹ lakh)")
ax.set_ylim(2.4, 5.4)
ax.legend(ncol=2, loc="upper right")
save(fig, "dacl_cash.png")

fig, ax = plt.subplots(figsize=(W, 2.5))
key = "0.035->0.08"
for c, (col, lb) in cols.items():
    if c == "Lookup, told the truth":
        continue
    pth = D["drift"][f"{key}|{c}"]["belief_path"]
    ax.plot(np.arange(1, len(pth) + 1), pth, color=col, label=f"{lb}: ₹{D['drift'][key + '|' + c]['cash1'] / 1e5:.2f} L/yr")
wk = np.arange(1, 54)
ax.step(wk, np.where(wk <= 26, 0.035, 0.08), where="post", color=O, ls="--", lw=1,
        label=f"Truth (told-truth: ₹{D['drift'][key + '|Lookup, told the truth']['cash1'] / 1e5:.2f} L/yr)")
ax.set_xlabel("Week of operation (customers change at week 26)")
ax.set_ylabel("Believed sensitivity (per ₹)")
ax.set_ylim(0, 0.115)
ax.legend(loc="upper left", fontsize=6.2)
save(fig, "dacl_drift.png")
(OUT / "figure_data.json").write_text(json.dumps(DATA, ensure_ascii=False))
print("figures:", sorted(p.name for p in OUT.glob("*.png")))
