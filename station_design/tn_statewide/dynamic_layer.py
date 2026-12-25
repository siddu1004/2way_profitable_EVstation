"""Dynamic layer: what an operator can still change once the hardware is fixed.

Hardware fixed at the foundation's decay pick (10 sockets, 10 kWp, 10 kWh, 15 kW).
Levers that need no new hardware: price, battery reserve, and what the controller
believes about customers. Real-data findings that shape this study (real_data.py):
  - Within-day demand noise is large and persistent: σ 0.30 per 15 min, lag-1 autocorrelation 0.94.
  - Customers respond to price about half as much as assumed: 0.035 per ₹ (CI 0.018-0.055), not 0.08.

Part 1 (forecasting): does learning today's demand level help pricing?
  lookup (average profile) vs adaptive (cumulative) vs EWMA vs DAC demand kernel vs oracle.
Part 2 (novelty, learning the price response online): the year runs week by week.
  Controllers compared, for several true price sensitivities:
    - Lookup, assumed 0.08 (what a designer would ship)
    - Lookup, told the truth (upper bound)
    - DAC-L, the decay-adaptive learner: nudges price ±₹1 on alternate 15-min steps (every day for 3 weeks, then one day a week), estimates the
      price response from neighbouring-step pairs, and combines its weekly estimates with Siddu's
      decay weights c_m² (m = 1..4 weeks back; 0.75, 0.19, 0.05, 0.01). Battery reserve from the
      decay score of the solar forecast instead of a fixed 20%.
    - Running-mean learner (same experiments, equal weight to all past weeks): ablation of the decay kernel.
Run: python dynamic_layer.py  (~6 min on 4 cores). Writes results/dynamic_layer.json.
"""
import json
from multiprocessing import Pool

import numpy as np

import tn_station as tn

KIT, KW = (10, 0, 10, 10), 15.0
CAL = json.loads((tn.OUT.parent / "data" / "calibration.json").read_text())
SZ = CAL["shenzhen"]
WORLD = dict(month_yield=CAL["solar"]["state_month_yield"], sigma=0.20,
             intraday_sigma=SZ["intraday_sigma"], intraday_phi=SZ["intraday_phi"])
SEEDS = range(1, 9)
TRUTHS = [0.018, 0.035, 0.055, 0.08]
PRIOR = 0.08
KERN = tn.ORDER_C ** 2
GRID_S = np.linspace(0.005, 0.20, 196)


def estimate_slope(log, expected, menu_ref=tn.REF):
    """Least squares over neighbouring-step pairs: log(a_t/a_t-1) - log(e_t/e_t-1) = log df(p_t) - log df(p_t-1)."""
    ys, ps, refs = [], [], []
    for c in ("flex", "pub"):
        a, p, e = log[f"arr_{c}"], log[f"p_{c}"], expected[c]
        ok = (a[:, 1:] > 1e-3) & (a[:, :-1] > 1e-3) & (e[None, 1:] > 1e-6) & (e[None, :-1] > 1e-6) & (p[:, 1:] != p[:, :-1])
        y = np.log(np.where(ok, a[:, 1:], 1) / np.where(ok, a[:, :-1], 1)) - np.log(
            np.where(ok, e[None, 1:], 1) / np.where(ok, e[None, :-1], 1))
        ys.append(y[ok]), ps.append(np.stack([p[:, 1:][ok], p[:, :-1][ok]], 1)), refs.append(np.full(ok.sum(), menu_ref[c]))
    y, pp, rf = np.concatenate(ys), np.concatenate(ps), np.concatenate(refs)
    if len(y) < 20:
        return None
    sse = [((y - (np.log(np.clip(1 - s * (pp[:, 0] - rf), 1e-3, 1.3)) -
                  np.log(np.clip(1 - s * (pp[:, 1] - rf), 1e-3, 1.3)))) ** 2).sum() for s in GRID_S]
    return float(GRID_S[int(np.argmin(sse))])


def run_year(args):
    controller, truth, seed, price_max = args
    drift = isinstance(truth, (tuple, list))                # (before, after): customers change at mid-year
    truth_at = (lambda day: truth[0] if day < tn.DAYS // 2 else truth[1]) if drift else (lambda day: truth)
    w = tn.world(seed=seed, **WORLD)
    expected = {c: w["base"][c].mean(0) for c in ("flex", "pub")}   # long-run profile from history
    cfg0 = dict(algo="lookup", grid_kw=KW, slope=truth_at(0), price_max=price_max, expected=expected)
    if controller.startswith("DAC") or controller == "Running-mean learner":
        cfg0["rules"] = {"orders", "maccready", "triangle"}
    tot = {k: 0.0 for k in ("rev", "grid_cost", "export", "served", "wanted", "lost", "reg_served", "reg_wanted",
                            "pv_used", "pv_all", "dis", "unmet")}
    belief, ests, path = (truth_at(0) if controller == "Lookup, told the truth" else PRIOR), [], []
    for a in range(0, tn.DAYS, 7):
        b = min(a + 7, tn.DAYS)
        learn = controller in ("DAC-L (decay-adaptive learner)", "Running-mean learner")
        # explore: every day for the first 3 weeks, then one day a week
        mask = np.ones(b - a, bool) if a < 21 else (np.arange(b - a) == 0)
        if controller == "Lookup, told the truth":
            belief = truth_at(a)
        cfg0["slope"] = truth_at(a)
        cfg = {**cfg0, "belief_slope": belief, "dither": mask if learn else False, "log": learn}
        r = tn.simulate(KIT, tn.slice_world(w, a, b), cfg)
        for k in tot:
            tot[k] += r[k]
        if learn:
            e = estimate_slope(r["log"], expected)
            if e is not None:
                ests.append(e)
                if controller.startswith("DAC"):
                    recent = ests[::-1][:4]
                    k_ = KERN[:len(recent)] / KERN[:len(recent)].sum()
                    belief = float(np.dot(k_, recent))
                else:
                    belief = float(np.mean(ests))
        path.append(belief)
    f = tn.finance(KIT, tot, cfg0)
    return dict(controller=controller, truth=truth, seed=seed, price_max=price_max, cash1=f["cash1"],
                disc=f["disc"], simple=f["simple"], served=f["served"], price=f["price"], belief_path=path)


def part1(seed):
    """Demand-level forecasting for pricing, full-year runs, with real within-day noise."""
    out = {}
    for algo in ("static", "lookup", "adaptive", "ewma", "dac", "oracle"):
        cfg = dict(algo=algo, grid_kw=KW, slope=0.035)
        if algo == "dac":
            cfg["rules"] = {"orders", "maccready", "triangle"}
        r = tn.finance(KIT, tn.simulate(KIT, tn.world(seed=seed, **WORLD), cfg), cfg)
        out[algo] = r["cash1"]
    return out


CONTROLLERS = ["Lookup, assumed 0.08", "Lookup, told the truth", "DAC-L (decay-adaptive learner)",
               "Running-mean learner"]


def main():
    with Pool() as pool:
        p1 = pool.map(part1, SEEDS)
        jobs = [(c, t, s, pm) for pm in (15, 20) for t in TRUTHS for c in CONTROLLERS for s in SEEDS]
        rows = pool.map(run_year, jobs, chunksize=2)
    forecast = {a: float(np.mean([r[a] for r in p1])) for a in p1[0]}
    summ = {}
    for pm in (15, 20):
        for t in TRUTHS:
            for c in CONTROLLERS:
                rs = [r for r in rows if r["controller"] == c and r["truth"] == t and r["price_max"] == pm]
                summ[f"{pm}|{t}|{c}"] = dict(cash1=float(np.mean([r["cash1"] for r in rs])),
                                             disc=float(np.median([r["disc"] or 20 for r in rs])),
                                             served=float(np.mean([r["served"] for r in rs])),
                                             price=float(np.mean([r["price"] for r in rs])),
                                             belief_path=np.mean([r["belief_path"] for r in rs], 0).round(4).tolist())
    gap = {}
    for pm in (15, 20):
        for t in TRUTHS:
            lo = summ[f"{pm}|{t}|Lookup, assumed 0.08"]["cash1"]
            hi = summ[f"{pm}|{t}|Lookup, told the truth"]["cash1"]
            for c in ("DAC-L (decay-adaptive learner)", "Running-mean learner"):
                v = summ[f"{pm}|{t}|{c}"]["cash1"]
                gap[f"{pm}|{t}|{c}"] = None if abs(hi - lo) < 500 else float((v - lo) / (hi - lo))
    # Drift: customers become more price-sensitive at mid-year (a rival opens nearby), and the reverse
    drifts = [(0.035, 0.08), (0.08, 0.035)]
    with Pool() as pool:
        drows = pool.map(run_year, [(c, d, s, 20) for d in drifts for c in CONTROLLERS for s in SEEDS], chunksize=2)
    drift = {}
    for d in drifts:
        for c in CONTROLLERS:
            rs = [r for r in drows if r["controller"] == c and tuple(r["truth"]) == d]
            drift[f"{d[0]}->{d[1]}|{c}"] = dict(cash1=float(np.mean([r["cash1"] for r in rs])),
                                                 belief_path=np.mean([r["belief_path"] for r in rs], 0).round(4).tolist())
    for d in drifts:
        print(f"drift {d}: " + " | ".join(f"{c.split(' (')[0][:22]} {drift[f'{d[0]}->{d[1]}|{c}']['cash1']/1e3:.1f}k" for c in CONTROLLERS))
    out = dict(drift=drift, kit=KIT, kw=KW, world=WORLD, prior=PRIOR, truths=TRUTHS, forecast_part1=forecast, summary=summ,
               gap_closed=gap)
    (tn.OUT / "dynamic_layer.json").write_text(json.dumps(tn.clean(out), indent=1))
    print("Part 1, yearly cash by forecaster:", {k: round(v) for k, v in forecast.items()})
    for pm in (15, 20):
        for t in TRUTHS:
            line = " | ".join(f"{c.split(' (')[0][:22]} {summ[f'{pm}|{t}|{c}']['cash1']/1e3:.0f}k "
                              f"{summ[f'{pm}|{t}|{c}']['disc']:.1f}y" for c in CONTROLLERS)
            g = gap[f"{pm}|{t}|DAC-L (decay-adaptive learner)"]
            print(f"cap ₹{pm} truth {t}: {line} | DAC-L closes {('n/a' if g is None else f'{100*g:.0f}%')}")


if __name__ == "__main__":
    main()
