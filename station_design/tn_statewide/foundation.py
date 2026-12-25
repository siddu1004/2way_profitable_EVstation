"""Foundation: pick the best TN hub with the negative-dimension decay formula,
then test it hard (uncertainty bands, resilience curve, 24 stress tests).
Reuses the simulator, pricing and stress tests in tn_station.py.

Steps
1. Screen 13 charging factors on a reference kit; rank them by how far they swing payback.
2. Rank r becomes order m = r. Weights c_m ∝ (1/2)^(m-1), normalised so Σ c_m² = 1.
3. For each candidate kit, x_m = 1 + slack below the 7-year line when factor m turns bad.
   Fragility F = Σ (c_m x_m^-m)²: 1 = breaks on every factor, → 0 = safe margin on all.
4. Best model = lowest F among kits whose money is back within 7 years
   (median discounted payback ≤ 7 and 90th-percentile simple payback ≤ 7, over random years).
5. Test the winner: 300 random years, 24 stress tests, resilience curve, vehicle mixes.

Run: python foundation.py     (a few minutes on 4 cores; writes results/foundation.json)
"""
import json
from itertools import product
from multiprocessing import Pool

import numpy as np

import tn_station as tn

TARGET = 7.0
BASE = dict(algo="lookup")                      # dynamic lookup pricing + bingo/MacCready/triangle
MODE = __import__("os").environ.get("FOUNDATION_MODE", "assumed")   # assumed | calibrated | market

# name: (key, low, base, high, where)   where = "cfg" or "world"
FACTORS = {
    "Two-wheeler charger draw (kW)": ("p2w", 0.8, 1.2, 1.6, "cfg"),
    "Overall customer numbers": ("demand", 0.6, 1.0, 1.3, "world"),
    "Delivery / public customers": ("pub", 0.6, 1.0, 1.3, "world"),
    "Day users (students, staff)": ("flex", 0.5, 1.0, 1.2, "world"),
    "Auto share of public energy": ("auto_share", 0.2, 0.4, 0.6, "cfg"),
    "Price sensitivity (%/₹)": ("slope", 0.04, 0.08, 0.14, "cfg"),
    "Customer patience (h)": ("patience", 0.75, 1.5, 2.5, "cfg"),
    "Sun (share of TN average)": ("sun", 0.8, 1.0, 1.05, "world"),
    "Grid outage (h/day)": ("outage_h", 0.0, 0.0, 4.0, "world"),
    "Capex (x quotes)": ("capex_x", 0.9, 1.0, 1.25, "cfg"),
    "Grid tariff (x TNERC)": ("tariff_x", 0.95, 1.0, 1.2, "cfg"),
    "Battery cost (₹/kWh)": ("c_bess", 20_000, 28_000, 35_000, "cfg"),
    "Export credit (₹/kWh)": ("export", 2.0, 3.3, 3.5, "cfg"),
}
WHERE = {f[0]: f[4] for f in FACTORS.values()}
if MODE in ("calibrated", "market"):
    # Real-data inputs (real_data.py): NASA POWER solar for 4 TN cities, Shenzhen price response
    # (elasticity -0.40, CI -0.64 to -0.21 -> 0.035 per ₹, range 0.018-0.055) and day-to-day spread 0.20.
    _cal = __import__("json").loads((__import__("pathlib").Path(__file__).parent / "data" / "calibration.json").read_text())
    BASE["world"] = dict(month_yield=_cal["solar"]["state_month_yield"], sigma=0.20)
    FACTORS["Price sensitivity (%/₹)"] = ("slope", 0.018, 0.035, 0.055, "cfg")
    BASE["slope"] = 0.035
    if MODE == "market":                        # allow prices up to what TN AC chargers charge (median ₹19.5)
        BASE["price_max"] = 20
REF_KIT, REF_KW = (12, 0, 15, 15), 20.0
CANDIDATES = [(ac, dc, pv, b, kw) for ac, dc, pv, b, kw in
              product([8, 10, 12, 16, 20], [0, 1], [5, 10, 15, 20, 25], [10, 15, 20, 25], [15, 20, 30, 45])
              if pv <= kw]
MC_SCREEN, MC_FINAL = 40, 300


def cfg_for(kw, settings):
    cfg = {**BASE, "grid_kw": kw, "world": dict(BASE.get("world", {}))}
    for key, val in settings.items():
        (cfg["world"] if WHERE[key] == "world" else cfg)[key] = val
    return cfg


def cum_cash(kit, tot, cfg, f):
    """Cumulative discounted cash, years 0-15 (for the uncertainty fan)."""
    margin = tot["rev"] + tot["export"] - tot["grid_cost"] * cfg.get("tariff_x", 1.0)
    cash = np.array([margin * 0.995 ** y - f["opex"] for y in range(tn.YEARS)])
    if kit[3]:
        cash[9] -= 0.5 * kit[3] * cfg.get("c_bess", tn.C_BESS)
    disc = cash / (1 + tn.RATE) ** np.arange(1, tn.YEARS + 1)
    return np.r_[-f["capex"], -f["capex"] + np.cumsum(disc)].round().tolist()


def one(kit, kw, settings, seed=1):
    cfg = cfg_for(kw, settings)
    tot = tn.simulate(kit, tn.world(seed=seed, **cfg["world"]), cfg)
    f = tn.finance(kit, tot, cfg)
    return f | {"cash_cum": cum_cash(kit, tot, cfg, f)}


def pb(v):
    return 20.0 if v is None else v


def random_settings(rng):
    s = {}
    for key, lo, base, hi, _ in FACTORS.values():
        # triangular around the base value: the typical year is the base case, tails reach the stress ends
        s[key] = float(rng.choice([0, 0, 0, 1, 2, 4])) if key == "outage_h" else float(rng.triangular(lo, base, hi))
    return s


def adverse(kit, kw):
    """Discounted payback when each factor sits at its worse end (others at base)."""
    return {name: max(pb(one(kit, kw, {key: v})["disc"]) for v in (lo, hi) if v != base)
            for name, (key, lo, base, hi, _) in FACTORS.items()}


def monte_carlo(kit, kw, n, seed0=1000):
    rng = np.random.default_rng(seed0)
    draws = [random_settings(rng) for _ in range(n)]
    rows = [one(kit, kw, st, seed=seed0 + i) for i, st in enumerate(draws)]
    d = np.array([pb(r["disc"]) for r in rows])
    s = np.array([pb(r["simple"]) for r in rows])
    cash = np.array([r["cash_cum"] for r in rows])
    return dict(disc_p10=float(np.percentile(d, 10)), disc_p50=float(np.median(d)), disc_p90=float(np.percentile(d, 90)),
                simple_p50=float(np.median(s)), simple_p90=float(np.percentile(s, 90)),
                p_disc_7=float((d <= TARGET).mean()), p_simple_7=float((s <= TARGET).mean()),
                served_p10=float(np.percentile([r["served"] for r in rows], 10)),
                fan={str(q): np.percentile(cash, q, axis=0).round().tolist() for q in (10, 50, 90)},
                disc_all=d.round(2).tolist(), simple_all=s.round(2).tolist(),
                inputs_all={k: [round(st[k], 3) for st in draws] for k in draws[0]})


def tolerance(base, worst):
    """Share of a factor's bad range the kit absorbs before payback crosses 7 years
    (linear between base and the bad end); above 1 = survives the whole range with slack."""
    if worst <= TARGET:
        return 1 + (TARGET - worst) / TARGET
    return max(0.0, (TARGET - base) / max(worst - base, 1e-9))


def fragility(base, adv, weights):
    """Negative-dimension decay score. x_m = 1 + tolerance_m; F = Σ (c_m x_m^-m)²."""
    terms = {}
    for name, (m, c) in weights.items():
        x = 1 + tolerance(base, adv[name])
        terms[name] = (c * x ** (-m)) ** 2
    return float(sum(terms.values())), terms


def _screen(kit5):
    kit, kw = kit5[:4], kit5[4]
    base = one(kit, kw, {})
    if base["disc"] is None or base["disc"] > TARGET or base["served"] < 0.9 or base["reg_served"] < 0.95:
        return None
    return dict(kit=kit, kw=kw, base=base["disc"], simple=base["simple"], capex=base["capex"], npv=base["npv"],
                served=base["served"], adverse=adverse(kit, kw), mc=monte_carlo(kit, kw, MC_SCREEN))


def _final(args):
    kit, kw = args
    return monte_carlo(tuple(kit), kw, MC_FINAL, seed0=5000)


def _stress(args):
    kit, kw, sname = args
    cfg = tn.stress_cfg({**BASE, "grid_kw": kw}, tn.STRESS[sname])
    d = list(kit)
    d[3] = d[3] * cfg.get("bess_x", 1.0)
    r = tn.finance(tuple(kit), tn.simulate(tuple(d), tn.world(seed=7, **cfg["world"]), cfg), cfg)
    r["pass"] = bool(r["simple"] is not None and r["simple"] <= TARGET and r["disc"] is not None
                     and r["disc"] <= 10 and r["served"] >= 0.85)
    return sname, r


def _resilience(args):
    ac, pv, kw, b, hours = args
    kit = (ac, 0, pv, b)
    normal = one(kit, kw, {})
    out = one(kit, kw, {"outage_h": hours}) if hours else normal
    return dict(bess=b, outage_h=hours, disc=normal["disc"], simple=normal["simple"], served=out["served"],
                capex=normal["capex"])


VEHICLE_MIXES = {
    "Balanced (team profile)": {},
    "Commuter-heavy campus": {"pub": 0.5, "flex": 1.2, "auto_share": 0.2},
    "Delivery two-wheeler hub": {"pub": 1.3, "flex": 0.5, "auto_share": 0.15},
    "Auto stand": {"pub": 1.2, "flex": 0.5, "auto_share": 0.7},
    "Quiet small town": {"demand": 0.7, "auto_share": 0.5},
}


def main():
    # 1-2. Factor screening on the reference kit -> orders and decay weights
    ref_base = pb(one(REF_KIT, REF_KW, {})["disc"])
    swings = {}
    for name, (key, lo, base, hi, _) in FACTORS.items():
        vals = {v: pb(one(REF_KIT, REF_KW, {key: v})["disc"]) for v in (lo, hi)}
        swings[name] = dict(low=vals[lo], high=vals[hi], swing=abs(vals[hi] - vals[lo]))
    ranked = sorted(swings, key=lambda k: -swings[k]["swing"])
    c = 0.5 ** np.arange(len(ranked))
    c /= np.sqrt((c ** 2).sum())
    weights = {name: (m + 1, float(c[m])) for m, name in enumerate(ranked)}
    print("factor orders:", [(weights[k][0], k, round(swings[k]["swing"], 2)) for k in ranked], flush=True)

    with Pool() as pool:
        # 3-4. Candidate kits
        screened = [r for r in pool.map(_screen, CANDIDATES, chunksize=4) if r]
        for r in screened:
            r["fragility"], r["terms"] = fragility(r["base"], r["adverse"], weights)
            r["in_pocket"] = r["mc"]["disc_p50"] <= TARGET and r["mc"]["simple_p90"] <= TARGET
        print(f"{len(CANDIDATES)} kits, {len(screened)} pay back within 7 y on base,"
              f" {sum(r['in_pocket'] for r in screened)} keep it across random years", flush=True)
        pocket = [r for r in screened if r["in_pocket"]] or screened
        win = min(pocket, key=lambda r: (r["fragility"], -r["mc"]["p_disc_7"], -r["npv"]))
        rivals = {
            "Decay formula (lowest fragility)": win,
            "Classic: shortest base payback": min(pocket, key=lambda r: r["base"]),
            "Classic: highest NPV": max(pocket, key=lambda r: r["npv"]),
            "Classic: lowest capex": min(pocket, key=lambda r: r["capex"]),
        }
        # 5. Intense tests on the winner, the rivals and the chat design
        finals = pool.map(_final, [(r["kit"], r["kw"]) for r in rivals.values()] + [((8, 1, 20, 25), 45.0)])
        stress = dict(pool.map(_stress, [(win["kit"], win["kw"], s) for s in tn.STRESS]))
        ac, _, pv, _ = win["kit"]
        res = pool.map(_resilience, [(ac, pv, win["kw"], b, h) for b in (0, 5, 10, 15, 20, 25, 35, 50)
                                     for h in (0, 2, 4, 6)])
    mixes = {k: one(win["kit"], win["kw"], v) for k, v in VEHICLE_MIXES.items()}
    out = dict(target=TARGET, ref_kit=REF_KIT, ref_kw=REF_KW, ref_base=ref_base, swings=swings,
               orders={k: dict(order=weights[k][0], weight=weights[k][1]) for k in ranked},
               n_candidates=len(CANDIDATES), n_screened=len(screened),
               n_in_pocket=sum(r["in_pocket"] for r in screened),
               screened=[{k: v for k, v in r.items() if k != "mc"}
                         | {"mc": {k: v for k, v in r["mc"].items() if k not in ("fan", "disc_all", "simple_all", "inputs_all")}}
                         for r in screened],
               winner={k: v for k, v in win.items() if k != "mc"},
               rivals={k: dict(kit=r["kit"], kw=r["kw"], base=r["base"], capex=r["capex"], npv=r["npv"],
                               fragility=r["fragility"], final=f)
                       for (k, r), f in zip(rivals.items(), finals)},
               team_final=finals[-1], stress=stress, resilience=res,
               mixes={k: {kk: v[kk] for kk in ("disc", "simple", "served", "kwh_sold", "price")}
                      for k, v in mixes.items()})
    (tn.OUT / ("foundation.json" if MODE == "assumed" else f"foundation_{MODE}.json")).write_text(json.dumps(tn.clean(out), indent=1))
    w = out["winner"]
    print("WINNER", w["kit"], "kW", w["kw"], "base disc", w["base"], "simple", w["simple"], "capex", w["capex"],
          "fragility", round(w["fragility"], 3))
    for k, r in out["rivals"].items():
        f = r["final"]
        print(f"{k}: {r['kit']} {r['kw']} kW frag {r['fragility']:.3f} | P10/50/90 disc {f['disc_p10']:.1f}/"
              f"{f['disc_p50']:.1f}/{f['disc_p90']:.1f}  P(disc<=7) {f['p_disc_7']:.2f}  P(simple<=7) {f['p_simple_7']:.2f}")
    f = out["team_final"]
    print(f"Chat design: P50 disc {f['disc_p50']:.1f}  P(disc<=7) {f['p_disc_7']:.2f}")
    print("stress pass", sum(v["pass"] for v in stress.values()), "/ 24")


if __name__ == "__main__":
    main()
