"""Full-factorial sweep: every algorithm x tariff x operating choice, under uncertainty.

DECISIONS (what the campus chooses), 1,200 combinations:
  dispatch : uncontrolled | sawec | ffactor | bingo | bingo_ff
  build    : fixed 15/25/35/50/65 sockets | maccready_wind | maccready_naive | maccready_oracle
  t_emp    : employee price ₹4 / ₹5 / ₹6 per kWh
  t_stu    : student price ₹6 / 8 / 10 / 12 / 14 per kWh
  weekends : operate on weekends/holidays (hostel students) or not
SCENARIOS (what the campus can't control), 9 combinations:
  elasticity   : student demand drop of 4 / 8 / 12 % per ₹1 above ₹6
  export value : ₹3.1 / 3.3 / 3.6 per kWh (TNERC net feed-in range)
Each (decision, scenario) is evaluated on the same 300 student-adoption paths
(common random numbers), 15 years, 9% discount rate.

Ranking: (1) mean over scenarios of the median NPV; (2) minimax regret, i.e.
the decision whose worst-case shortfall vs the best decision in each scenario
is smallest (robust choice). ALL INPUTS ARE ILLUSTRATIVE.
"""
import csv
import itertools
import json

import numpy as np

import wind_algorithms as wa

DISPATCH = ["uncontrolled", "sawec", "ffactor", "bingo", "bingo_ff"]
FIXED = [15, 25, 35, 50, 65]
BUILDS = [f"fixed_{s}" for s in FIXED] + ["maccready_wind", "maccready_naive", "maccready_oracle"]
T_EMP = [4, 5, 6]
T_STU = [6, 8, 10, 12, 14]
WEEKENDS = [False, True]
ELASTICITY = [0.04, 0.08, 0.12]
EXPORT = [3.1, 3.3, 3.6]
N_PATHS = 300
S_OPTS = np.array(wa.S_GRID)
O_GRID = np.array(wa.O_GRID, float)
M_CRF = wa.DISC / (1 - (1 + wa.DISC) ** -5)


def build_tables():
    """kWh components over O_GRID for each (dispatch, sockets, weekends)."""
    tab = {}
    for pol, S, wk in itertools.product(DISPATCH, wa.S_GRID, WEEKENDS):
        rows = []
        for o in wa.O_GRID:
            key = (S, o, pol, wk)
            if key not in wa.CACHE:
                wa.CACHE[key] = wa.simulate_year(S, o, pol, wk)
            r = wa.CACHE[key]
            rows.append([r["emp_kwh"], r["delivered_kwh"] - r["emp_kwh"], r["solar_kwh"], r["grid_kwh"]])
        tab[(pol, S, wk)] = np.array(rows, float).T          # shape (4, len(O_GRID))
    return tab


def margin(tab, pol, S, wk, O, t_emp, t_stu, exp_v):
    """Vectorised annual margin for array O of daily student users."""
    O = np.clip(O, 0, O_GRID[-1])
    e, s, sol, g = (np.interp(O, O_GRID, row) for row in tab[(pol, S, wk)])
    return t_emp * e + t_stu * s - exp_v * sol - wa.GRID_COST * g - wa.opex(S)


def evaluate(tab, paths, pol, build, wk, t_emp, t_stu, exp_v, d):
    """Return NPV and discounted payback arrays over paths for one decision+scenario."""
    O_true = paths * d                                   # (P, Y) students after price response
    P, Y = O_true.shape
    capex = np.zeros((P, Y + 1))
    marg = np.zeros((P, Y))
    if build.startswith("fixed_"):
        S = int(build.split("_")[1])
        capex[:, 0] = wa.capex(S)
        marg[:] = margin(tab, pol, S, wk, O_true, t_emp, t_stu, exp_v)
    else:
        mode = build.split("_")[1]
        S_prev = np.zeros(P, int)
        g_hat = np.full(P, 0.5)
        o_prev = None
        for y in range(Y):
            if mode == "oracle":
                O_fc = O_true[:, y]
            elif o_prev is None:
                O_fc = np.full(P, 10.0 * d)
            elif mode == "wind":
                O_fc = o_prev * (1 + g_hat)
            else:                                          # naive persistence
                O_fc = o_prev
            obj = np.stack([margin(tab, pol, s, wk, O_fc, t_emp, t_stu, exp_v)
                            - M_CRF * wa.CAPEX_PER_SOCKET * (s - S_prev)
                            - np.where(S_prev == 0, M_CRF * wa.CAPEX_FIXED, 0.0)
                            for s in S_OPTS], axis=1)
            obj[S_OPTS[None, :] < S_prev[:, None]] = -np.inf
            S_new = S_OPTS[np.argmax(obj, axis=1)]
            capex[:, y] = np.where(S_prev == 0, wa.capex(S_new), wa.CAPEX_PER_SOCKET * (S_new - S_prev))
            for s in S_OPTS:
                m = S_new == s
                if m.any():
                    marg[m, y] = margin(tab, pol, int(s), wk, O_true[m, y], t_emp, t_stu, exp_v)
            if mode == "wind" and o_prev is not None:
                safe = np.where(o_prev > 0, o_prev, 1)
                g_hat += 0.5 * ((O_true[:, y] / safe - 1) - g_hat)
            o_prev = O_true[:, y]
            S_prev = S_new
    cf = -capex
    cf[:, 1:] += marg
    cum = np.cumsum(cf * (1 + wa.DISC) ** -np.arange(Y + 1), axis=1)
    npv = cum[:, -1]
    pb = np.full(P, np.nan)
    for t in range(1, Y + 1):
        hit = np.isnan(pb) & (cum[:, t] >= 0) & (cum[:, t - 1] < 0)
        pb[hit] = t - 1 + (-cum[hit, t - 1]) / (cum[hit, t] - cum[hit, t - 1])
    return npv, pb


def main():
    tab = build_tables()
    rng = np.random.default_rng(2026)
    paths = np.array([wa.adoption_path(rng) for _ in range(N_PATHS)])

    decisions = list(itertools.product(DISPATCH, BUILDS, WEEKENDS, T_EMP, T_STU))
    scenarios = list(itertools.product(ELASTICITY, EXPORT))
    med_npv = np.zeros((len(decisions), len(scenarios)))
    med_pb = np.zeros_like(med_npv)
    p10_npv = np.zeros_like(med_npv)
    for i, (pol, build, wk, te, ts) in enumerate(decisions):
        for j, (el, ex) in enumerate(scenarios):
            d = max(0.0, 1 - el * (ts - 6))
            npv, pb = evaluate(tab, paths, pol, build, wk, te, ts, ex, d)
            med_npv[i, j] = np.median(npv)
            p10_npv[i, j] = np.percentile(npv, 10)
            med_pb[i, j] = np.median(np.where(np.isnan(pb), 99, pb))

    regret = med_npv.max(axis=0, keepdims=True) - med_npv
    max_regret = regret.max(axis=1)
    mean_npv = med_npv.mean(axis=1)
    worst_npv = med_npv.min(axis=1)

    with open(wa.OUT / "sweep_all.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dispatch", "build", "weekends", "t_emp", "t_stu", "mean_median_npv", "worst_median_npv",
                    "mean_p10_npv", "max_regret", "median_payback_mean_over_scenarios"])
        for i, (pol, build, wk, te, ts) in enumerate(decisions):
            pbm = np.mean(med_pb[i])
            w.writerow([pol, build, wk, te, ts, round(mean_npv[i]), round(worst_npv[i]),
                        round(p10_npv[i].mean()), round(max_regret[i]), round(pbm, 2) if pbm < 99 else ">15"])

    def describe(i):
        pol, build, wk, te, ts = decisions[i]
        pb = med_pb[i]
        return dict(dispatch=pol, build=build, weekends=wk, t_emp=te, t_stu=ts,
                    mean_median_npv_lakh=round(mean_npv[i] / 1e5, 2),
                    worst_scenario_npv_lakh=round(worst_npv[i] / 1e5, 2),
                    max_regret_lakh=round(max_regret[i] / 1e5, 2),
                    median_payback_by_scenario=[round(float(x), 1) if x < 99 else ">15" for x in pb])

    top_npv = np.argsort(-mean_npv)[:15]
    top_robust = np.argsort(max_regret)[:10]
    effects = {}
    for k, name in enumerate(["dispatch", "build", "weekends", "t_emp", "t_stu"]):
        levels = sorted({dd[k] for dd in decisions}, key=lambda v: str(v))
        effects[name] = {str(lv): round(float(np.mean([mean_npv[i] for i, dd in enumerate(decisions)
                                                       if dd[k] == lv])) / 1e5, 2) for lv in levels}
    best_per_scen = {f"elasticity {el:.2f}, export ₹{ex}": describe(int(np.argmax(med_npv[:, j])))
                     for j, (el, ex) in enumerate(scenarios)}
    out = dict(n_decisions=len(decisions), n_scenarios=len(scenarios), n_paths=N_PATHS,
               top15_by_mean_npv=[describe(i) for i in top_npv],
               top10_minimax_regret=[describe(i) for i in top_robust],
               best_per_scenario=best_per_scen, main_effects_mean_npv_lakh=effects,
               share_decisions_positive_in_all_scenarios=round(float((worst_npv > 0).mean()), 3))
    (wa.OUT / "sweep_summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 5, figsize=(20, 4.2), sharey=True)
    for a, (name, lv) in zip(ax, effects.items()):
        a.bar(range(len(lv)), list(lv.values()))
        a.set_xticks(range(len(lv)), list(lv), rotation=45, ha="right", fontsize=8)
        a.axhline(0, c="k", lw=.8)
        a.set_title(name)
    ax[0].set_ylabel("Mean NPV over all other factors (₹ lakh)")
    fig.suptitle("Main effects across 1,200 decisions x 9 scenarios x 300 paths (simulated)")
    fig.tight_layout()
    fig.savefig(wa.OUT / "sweep_main_effects.png", dpi=150)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
