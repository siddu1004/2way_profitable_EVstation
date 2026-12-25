"""Charts for the real-data, sizing-algorithm and dynamic-layer studies (R1-R4, S1-S2, D1-D2).
Inputs on x, outputs on y. Run after real_data.py, foundation.py (all three modes),
sizing_algorithms.py and dynamic_layer.py. Each chart is skipped if its results file is missing."""
import json
import pathlib

import numpy as np

import foundation_charts as fc
import tn_station as tn
from foundation_charts import INK2, LIGHT, S1, S2, S3, S4, TALL, WIDE, frame, save, wrap

ROOT = pathlib.Path(__file__).parent
RES = ROOT / "results"
CAL = json.loads((ROOT / "data" / "calibration.json").read_text())
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load(name):
    p = RES / name
    return json.loads(p.read_text()) if p.exists() else None


def foot(fig, text):
    for t in fig.texts:
        if t.get_text() == fc.FOOT:
            t.set_text(text)


# R1. When people charge: hour on x, share of the day's energy on y ------------------
sz = np.array(CAL["shenzhen"]["hourly_profile"])
model = tn.PROFILE["pub"].reshape(24, 4).sum(1)
fig, axes = frame("Real chargers are busy all night",
                  "Share of each day's public charging energy by hour.\n"
                  f"Real: {CAL['shenzhen']['piles']:,} chargers in Shenzhen, 30 days. Model: our assumed public-customer curve.",
                  size=WIDE)
ax = axes[0, 0]
h = np.arange(24)
ax.bar(h - 0.2, model * 100, 0.4, color=LIGHT, label="Model assumption")
ax.bar(h + 0.2, sz * 100, 0.4, color=S1, label="Shenzhen, real")
ax.set_xticks(h)
ax.set_xlabel("Hour of day")
ax.set_ylabel("Share of the day's energy (%)")
ax.legend(frameon=False, loc="upper left")
ax.annotate("Model has no night charging;\nreal fleets charge 43% of energy 23:00-07:00",
            xy=(2, 6.0), xytext=(8.5, 15), fontsize=11, color=INK2, arrowprops=dict(arrowstyle="->", color=INK2))
foot(fig, "Source: ST-EVCDP (Qu et al. 2024), Shenzhen Jun-Jul 2022. Night share is high for taxi/ride-hail fleets.")
save(fig, "R1_hourly_profile.png")

# R2. Sun by month: month on x, PV yield on y ---------------------------------------
fig, axes = frame("Measured sun is 4% better than assumed",
                  "Expected solar output per kWp per day (NASA POWER satellite irradiance x 0.77 performance ratio x 1.03 tilt).",
                  size=WIDE)
ax = axes[0, 0]
x = np.arange(12)
for (city, v), c in zip(CAL["solar"]["cities"].items(), (S1, S3, S4, S2)):
    ax.plot(x, v["pv_yield"], marker="o", color=c, lw=1.6, label=city)
ax.plot(x, tn.MONTH_YIELD, color="#191919", ls="--", lw=2, label="Model (TN average, 1,497 kWh/kWp/yr)")
ax.set_xticks(x, MONTHS)
ax.set_xlabel("Month")
ax.set_ylabel("PV output (kWh per kWp per day)")
ax.legend(frameon=False, ncol=3, loc="lower left")
ax.set_ylim(2.5, 5.6)
foot(fig, f"Source: NASA POWER climatology. 4-city mean {CAL['solar']['state_annual_kwh_per_kwp']:,.0f} kWh/kWp/yr vs model 1,497.")
save(fig, "R2_solar_by_city.png")

# R3. Price assumption vs market: price on x, number of stations on y ----------------
import pandas as pd
import re

raw = ROOT / "data" / "raw" / "india_stations.csv"
if raw.exists():
    d = pd.read_csv(raw, low_memory=False)
    tn_ = d[d["state"].astype(str).str.contains("Tamil", case=False)].copy()

    def first_price(s):
        m = re.findall(r"(?:Rs\.?|₹|INR)\s*([0-9]+(?:\.[0-9]+)?)", str(s), flags=re.I)
        return float(m[0]) if m and "kwh" in str(s).lower() else np.nan

    tn_["p"] = tn_["pricing"].map(first_price)
    ac = tn_[(tn_["max_power_kw"] <= 22)]["p"].dropna()
    dc = tn_[(tn_["max_power_kw"] > 22)]["p"].dropna()
    fig, axes = frame("Our price is below the TN market",
                      f"Advertised price per kWh at {len(ac) + len(dc):,} Tamil Nadu public stations, by charger type.",
                      size=WIDE)
    ax = axes[0, 0]
    bins = np.arange(5, 32, 1)
    ax.hist([ac.clip(5, 31), dc.clip(5, 31)], bins=bins, color=[S3, S1], label=[f"AC (≤22 kW), median ₹{ac.median():.1f}",
                                                                              f"DC (>22 kW), median ₹{dc.median():.1f}"], stacked=True)
    ax.axvline(13, color=S2, lw=2, ls="--")
    ax.text(12.8, ax.get_ylim()[1] * 0.6, "Model's walk-in\nprice ≈ ₹13", color=S2, fontsize=11, ha="right")
    ax.set_xlabel("Advertised price (₹ per kWh)")
    ax.set_ylabel("Number of stations")
    ax.legend(frameon=False, loc="upper right")
    foot(fig, "Source: India EV Charging Dataset (reclaimchennai, 12 sources). Advertised prices, not paid prices.")
    save(fig, "R3_tn_prices.png")

# R4. Assumed vs real-data worlds: world on x, payback on y --------------------------
worlds = [("Assumed", load("foundation.json")), ("Real sun + real\nprice response", load("foundation_calibrated.json")),
          ("…and TN market\nprices (cap ₹20)", load("foundation_market.json"))]
worlds = [(n, f) for n, f in worlds if f]
if len(worlds) > 1:
    fig, axes = frame("Real data makes the 7-year rule easier",
                      "Median discounted payback across 300 random years (bar) and the 10-90% range (line), "
                      "for each world's decay-formula winner.", size=WIDE, bottom=0.19)
    ax = axes[0, 0]
    for i, (n, f) in enumerate(worlds):
        r = f["rivals"]["Decay formula (lowest fragility)"]
        m = r["final"]
        ax.bar(i, m["disc_p50"], 0.55, color=S1)
        ax.plot([i, i], [m["disc_p10"], m["disc_p90"]], color="#191919", lw=2)
        k = r["kit"]
        ax.text(i, 0.3, f"{k[0]} sockets\n{k[2]} kWp · {k[3]} kWh\n{r['kw']:g} kW", ha="center", color="white", fontsize=10.5)
        ax.text(i + 0.3, m["disc_p50"], f"{m['disc_p50']:.1f} y\nP(≤7 y) {100 * m['p_disc_7']:.0f}%", va="center", fontsize=11)
    fc.F["target"] = 7
    fc.seven(ax, x=-0.45)
    ax.set_xticks(range(len(worlds)), [n for n, _ in worlds])
    ax.set_xlabel("Input world")
    ax.set_ylabel("Discounted payback (years)")
    ax.set_xlim(-0.5, len(worlds) - 0.3)
    foot(fig, "Real sun: NASA POWER. Price response: Shenzhen elasticity -0.40 (0.035 per ₹). Market prices: TN station dataset.")
    save(fig, "R4_worlds.png")

# S1. Search effort on x, best objective found on y ----------------------------------
S = load("sizing_algorithms.json")
if S:
    fig, axes = frame("Which search finds the robust kit",
                      f"Best fragility score found vs number of kits tried, out of {S['space']:,} possible kits.\n"
                      "Line: mean of 3 seeds. Lower is better. Dotted: exhaustive search on a coarse 680-kit grid.",
                      size=WIDE)
    ax = axes[0, 0]
    for (n, runs), c in zip(S["runs"].items(), (INK2, S1, S3, S4)):
        L = max(len(r["trace"]) for r in runs)
        tr = np.array([r["trace"] + [r["trace"][-1]] * (L - len(r["trace"])) for r in runs])
        ax.plot(np.arange(1, L + 1), tr.mean(0), color=c, lw=2, label=n)
    ax.axhline(S["exhaustive_coarse"]["J"], color=S2, ls=":", lw=2, label="Exhaustive coarse grid (680 kits)")
    ax.axhline(S["milp"]["eval"]["J"], color="#191919", ls="--", lw=1.4, label="Deterministic MILP kit")
    ax.set_yscale("log")
    ax.set_xlabel("Kits evaluated")
    ax.set_ylabel("Best objective so far (fragility + payback penalty)")
    ax.legend(frameon=True, framealpha=1, edgecolor="white", loc="upper right")
    foot(fig, "Simulated, Tamil Nadu assumed world. Objective = decay fragility + penalty if median payback > 7 y or P90 simple > 7 y.")
    save(fig, "S1_search_convergence.png")

    # S2. Method on x, payback distribution on y
    fin = S["final"]
    names = list(fin)
    fig, axes = frame("The robust kit vs the textbook MILP",
                      "Discounted payback across 300 random years for each method's chosen kit. "
                      "Box: 25-75%, whiskers: 10-90%.", size=WIDE, bottom=0.2)
    ax = axes[0, 0]
    data = [np.clip(fin[n]["disc_all"], 0, 20) for n in names]
    bp = ax.boxplot(data, positions=range(len(names)), widths=0.5, whis=(10, 90), showfliers=False, patch_artist=True)
    for i, b in enumerate(bp["boxes"]):
        b.set(facecolor=S2 if "MILP" in names[i] else LIGHT, edgecolor=S1)
    ax.set_ylim(2.2, None)
    for i, n in enumerate(names):
        k = fin[n]["kit"]
        ax.text(i, 2.35, f"{k[0]}/{k[2]}/{k[3]} · {fin[n]['kw']:g} kW\nstress {fin[n]['stress_pass']}/24",
                ha="center", va="bottom", fontsize=9.5, color=INK2)
    fc.seven(ax, x=-0.45)
    ax.set_xticks(range(len(names)), [wrap(n, 14) for n in names])
    ax.set_xlabel("Sizing method (label: sockets / kWp / kWh, sanctioned load)")
    ax.set_ylabel("Discounted payback (years)")
    foot(fig, "Simulated, Tamil Nadu assumed world, dynamic lookup pricing. MILP: fixed ₹13, 3 representative days, profit-maximising.")
    save(fig, "S2_methods_payback.png")

# D1/D2. Dynamic layer -----------------------------------------------------------------
D = load("dynamic_layer.json")
if D:
    cols = {"Lookup, assumed 0.08": INK2, "Lookup, told the truth": S3, "DAC-L (decay-adaptive learner)": S1,
            "Running-mean learner": S4}
    for pm, nm in ((15, "D1_learning_cap15.png"), (20, "D2_learning_cap20.png")):
        fig, axes = frame(f"Learning price response pays (cap ₹{pm})",
                          "Yearly cash after costs for the fixed kit (10 sockets, 10 kWp, 10 kWh, 15 kW) when customers' "
                          "true price response\ndiffers from the 0.08-per-₹ design assumption. Mean of 8 random years with real within-day noise.",
                          size=WIDE, bottom=0.19)
        ax = axes[0, 0]
        T = D["truths"]
        x = np.arange(len(T))
        wdt = 0.2
        for i, (c, col) in enumerate(cols.items()):
            v = [D["summary"][f"{pm}|{t}|{c}"]["cash1"] / 1e5 for t in T]
            ax.bar(x + (i - 1.5) * wdt, v, wdt, color=col, label=c)
        ax.set_xticks(x, [f"{t}\n{'(Shenzhen)' if t == 0.035 else '(assumed)' if t == 0.08 else ''}" for t in T])
        ax.set_xlabel("True price sensitivity of customers (share of demand lost per ₹ above reference)")
        ax.set_ylabel("Cash after costs, year 1 (₹ lakh)")
        lo = min(D["summary"][f"{pm}|{t}|{c}"]["cash1"] for t in T for c in cols) / 1e5
        hi = max(D["summary"][f"{pm}|{t}|{c}"]["cash1"] for t in T for c in cols) / 1e5
        ax.set_ylim(lo * 0.9, hi * 1.08)
        ax.legend(frameon=False, ncol=2, loc="upper right")
        foot(fig, "Simulated. Learners nudge price ±₹1 on alternate 15-min steps (daily for 3 weeks, then 1 day/week).")
        save(fig, nm)

    # D3. Week on x, learned sensitivity on y
    fig, axes = frame("How fast the learner finds the truth",
                      "Price sensitivity the controller believes, week by week (mean of 8 years, cap ₹20). "
                      "Dashed: the truth.", size=WIDE)
    ax = axes[0, 0]
    for t, col in zip(D["truths"], (S3, S1, S4, S2)):
        p1 = D["summary"][f"20|{t}|DAC-L (decay-adaptive learner)"]["belief_path"]
        p2 = D["summary"][f"20|{t}|Running-mean learner"]["belief_path"]
        wk = np.arange(1, len(p1) + 1)
        ax.plot(wk, p1, color=col, lw=2, label=f"truth {t}: DAC-L")
        ax.plot(wk, p2, color=col, lw=1, alpha=0.6, label=f"truth {t}: running mean")
        ax.axhline(t, color=col, ls="--", lw=1)
    ax.set_xlabel("Week of operation")
    ax.set_ylabel("Believed price sensitivity (per ₹)")
    ax.legend(frameon=False, ncol=4, fontsize=10, loc="upper right")
    ax.set_ylim(0, 0.12)
    foot(fig, "Simulated. DAC-L weights its last 4 weekly estimates by Siddu's decay kernel c_m² = 0.75, 0.19, 0.05, 0.01.")
    save(fig, "D3_learning_path.png")
print("charts done")

# D4. Week on x, believed sensitivity on y, when customers change at mid-year ---------
if D and "drift" in D:
    fig, axes = frame("When customers change, short memory wins",
                      "Believed price sensitivity week by week when customers turn more price-sensitive at mid-year "
                      "(a rival opens).\nDAC-L weights recent weeks by the decay kernel; the running mean weights all weeks equally. "
                      "Mean of 8 years, cap ₹20.", size=WIDE)
    ax = axes[0, 0]
    key = "0.035->0.08"
    for c, col, lw in (("DAC-L (decay-adaptive learner)", S1, 2.4), ("Running-mean learner", S4, 2.0),
                       ("Lookup, assumed 0.08", INK2, 1.4)):
        path = D["drift"][f"{key}|{c}"]["belief_path"]
        cash = D["drift"][f"{key}|{c}"]["cash1"] / 1e5
        ax.plot(np.arange(1, len(path) + 1), path, color=col, lw=lw, label=f"{c}: ₹{cash:.2f} lakh/yr")
    wk = np.arange(1, len(path) + 1)
    truth = np.where(wk <= 26, 0.035, 0.08)
    ax.step(wk, truth, where="post", color=S2, ls="--", lw=1.6,
            label=f"Truth (told-the-truth controller: ₹{D['drift'][key + '|Lookup, told the truth']['cash1'] / 1e5:.2f} lakh/yr)")
    ax.set_xlabel("Week of operation")
    ax.set_ylabel("Believed price sensitivity (per ₹)")
    ax.set_ylim(0, 0.11)
    ax.legend(frameon=False, loc="upper left", fontsize=11)
    foot(fig, "Simulated, fixed kit 10 sockets / 10 kWp / 10 kWh / 15 kW. Sensitivity 0.035 (Shenzhen) to 0.08 at week 26.")
    save(fig, "D4_drift.png")
    print("D4 done")
