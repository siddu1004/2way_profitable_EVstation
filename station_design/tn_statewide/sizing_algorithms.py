"""Which algorithm should fix the station's hardware? (sizing comparison)

Same objective for every search method: the negative-dimension decay fragility
F = Σ(cₘ xₘ⁻ᵐ)² from foundation.py, plus a penalty when the money is not back within
7 years across random years (median discounted ≤ 7, 90th-percentile simple ≤ 7).
Kits that fail on the base case get a large penalty.

Search space (fine grid, ~290,000 kits): sockets 6-24, DC 0/1, solar 0-30 kWp (1 kWp steps),
battery 0-30 kWh (1 kWh steps), sanctioned load 10-45 kW (8 levels), solar ≤ sanction.

Methods, same budget of objective evaluations, 3 seeds each:
  random search, genetic algorithm, particle swarm, simulated annealing.
References: exhaustive coarse grid (foundation.py, 680 kits) and a standard deterministic
MILP (profit-maximising sizing on representative days at a fixed ₹13 price; the textbook
formulation), whose kit is then put through the same random years.
Run: python sizing_algorithms.py   (~15 min on 4 cores). Writes results/sizing_algorithms.json.
"""
import json
from multiprocessing import Pool

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

import foundation as fd
import tn_station as tn

FJ = json.loads((tn.OUT / "foundation.json").read_text())
WEIGHTS = {k: (v["order"], v["weight"]) for k, v in FJ["orders"].items()}
AC = np.arange(6, 25)
DC = np.array([0, 1])
PV = np.arange(0, 31)
BESS = np.arange(0, 31)
KW = np.array([10, 12.5, 15, 17.5, 20, 25, 30, 45])
DIMS = [AC, DC, PV, BESS, KW]
BUDGET, SEEDS, MC_N = 200, (1, 2, 3), 20


def decode(idx):
    v = [int(d[min(max(int(round(i)), 0), len(d) - 1)]) if k < 4 else float(d[min(max(int(round(i)), 0), len(d) - 1)])
         for k, (d, i) in enumerate(zip(DIMS, idx))]
    v[2] = min(v[2], int(v[4]))                    # solar cannot exceed the sanction
    return (v[0], v[1], v[2], v[3]), v[4]


def objective(key):
    kit, kw = key
    base = fd.one(kit, kw, {})
    if base["disc"] is None or base["disc"] > fd.TARGET or base["served"] < 0.9 or base["reg_served"] < 0.95:
        return dict(J=2.0 + (base["disc"] or 20) / 10 + max(0, 0.9 - base["served"]) * 10, feasible=False,
                    disc=base["disc"], capex=base["capex"])
    frag, _ = fd.fragility(base["disc"], fd.adverse(kit, kw), WEIGHTS)
    mc = fd.monte_carlo(kit, kw, MC_N, seed0=1000)
    pen = max(0, mc["disc_p50"] - 7) + max(0, mc["simple_p90"] - 7)
    return dict(J=frag + pen, feasible=True, frag=frag, disc=base["disc"], capex=base["capex"],
                p50=mc["disc_p50"], p90s=mc["simple_p90"])


class Evaluator:
    """Counts unique evaluations (the budget) and caches repeats for free."""

    def __init__(self, pool):
        self.pool, self.cache, self.trace, self.calls = pool, {}, [], 0

    def __call__(self, keys):
        self.calls += len(keys)
        new = [k for k in dict.fromkeys(keys) if k not in self.cache]
        new = new[:max(0, BUDGET - len(self.cache))]
        for k, r in zip(new, self.pool.map(objective, new)):
            self.cache[k] = r
            best = min(self.cache.values(), key=lambda x: x["J"])["J"]
            self.trace.append(best)
        return [self.cache.get(k, dict(J=9.0))["J"] for k in keys]

    @property
    def done(self):
        # budget spent, or the search has stopped finding new kits (repeat calls are free but must end)
        return len(self.cache) >= BUDGET or self.calls >= 40 * BUDGET

    def best(self):
        k = min(self.cache, key=lambda x: self.cache[x]["J"])
        return k, self.cache[k]


def rand_idx(rng):
    return [rng.integers(0, len(d)) for d in DIMS]


def random_search(ev, rng):
    while not ev.done:
        ev([decode(rand_idx(rng)) for _ in range(20)])


def genetic(ev, rng, pop=20):
    P = [rand_idx(rng) for _ in range(pop)]
    f = ev([decode(p) for p in P])
    while not ev.done:
        kids = []
        for _ in range(pop):
            a, b = [min(rng.choice(pop, 2, replace=False), key=lambda i: f[i]) for _ in range(2)]
            child = [P[a][k] if rng.random() < 0.5 else P[b][k] for k in range(5)]
            for k in range(5):
                if rng.random() < 0.25:
                    child[k] = int(np.clip(child[k] + rng.integers(-3, 4), 0, len(DIMS[k]) - 1))
            kids.append(child)
        fk = ev([decode(c) for c in kids])
        allp, allf = P + kids, f + fk
        order = np.argsort(allf)[:pop]                     # elitist (mu + lambda)
        P, f = [allp[i] for i in order], [allf[i] for i in order]


def swarm(ev, rng, n=20):
    hi = np.array([len(d) - 1 for d in DIMS], float)
    X = rng.random((n, 5)) * hi
    V = (rng.random((n, 5)) - 0.5) * hi * 0.2
    fx = np.array(ev([decode(x) for x in X]))
    pb, pbf = X.copy(), fx.copy()
    g = pb[pbf.argmin()].copy()
    while not ev.done:
        r1, r2 = rng.random((n, 5)), rng.random((n, 5))
        V = 0.6 * V + 1.5 * r1 * (pb - X) + 1.5 * r2 * (g - X)
        X = np.clip(X + V, 0, hi)
        kick = rng.random(n) < 0.15                        # turbulence: keeps a collapsed swarm exploring
        X[kick] = rng.random((kick.sum(), 5)) * hi
        fx = np.array(ev([decode(x) for x in X]))
        better = fx < pbf
        pb[better], pbf[better] = X[better], fx[better]
        g = pb[pbf.argmin()].copy()


def annealing(ev, rng, chains=8):
    X = [rand_idx(rng) for _ in range(chains)]
    f = ev([decode(x) for x in X])
    T, step = 0.5, 0
    while not ev.done:
        Y = []
        for x in X:
            y = list(x)
            k = rng.integers(0, 5)
            y[k] = int(np.clip(y[k] + rng.choice([-3, -2, -1, 1, 2, 3]), 0, len(DIMS[k]) - 1))
            Y.append(y)
        fy = ev([decode(y) for y in Y])
        for i in range(chains):
            if fy[i] < f[i] or rng.random() < np.exp(-(fy[i] - f[i]) / max(T, 1e-6)):
                X[i], f[i] = Y[i], fy[i]
        step += 1
        T *= 0.85


METHODS = {"Random search": random_search, "Genetic algorithm": genetic, "Particle swarm": swarm,
           "Simulated annealing": annealing}


def milp_sizing(price=13.0):
    """Textbook deterministic MILP: maximise annual profit minus annualised capex on 3 representative
    days (Feb-May, Jun-Sep, Oct-Jan) with a fixed price and average demand. N sockets integer."""
    w = tn.world(seed=1)
    clusters = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 0]]
    S, DT = tn.STEPS, tn.DT
    nv = 8                                         # per step: sr, so, pvu, pvc, ex, g, dis, soc
    D = len(clusters)
    n = D * S * nv + 4                             # + N, P, B, K
    iN, iP, iB, iK = n - 4, n - 3, n - 2, n - 1
    idx = lambda d, t, v: (d * S + t) * nv + v
    crf = tn.RATE / (1 - (1 + tn.RATE) ** -tn.YEARS)
    c = np.zeros(n)
    A = lil_matrix((D * S * 9 + 2, n))
    lo, hi = [], []
    ub_oth = {}
    r = 0
    for d, months in enumerate(clusters):
        days = np.isin(tn.MONTH_OF_DAY, months)
        wd = days.sum()
        reg = w["base"]["reg"][days].mean(0)
        oth = (w["base"]["flex"][days].mean(0) * tn.demand_factor(price, "flex", tn.SLOPE)
               + w["base"]["pub"][days].mean(0) * tn.demand_factor(price, "pub", tn.SLOPE))
        pv1 = w["pv1"][days].mean(0)
        for t in range(S):
            c[idx(d, t, 0)] -= wd * tn.REG_PRICE * (1 - tn.FEES)
            c[idx(d, t, 1)] -= wd * price * (1 - tn.FEES)
            c[idx(d, t, 4)] -= wd * tn.EXPORT
            c[idx(d, t, 5)] += wd * tn.TARIFF[t] * tn.TAX
            rows = [  # (coeffs, lo, hi)
                ({idx(d, t, 2): 1, idx(d, t, 3): 1, idx(d, t, 4): 1, iP: -pv1[t]}, 0, 0),
                ({idx(d, t, 2): 1, idx(d, t, 5): 1, idx(d, t, 6): 1, idx(d, t, 0): -1, idx(d, t, 1): -1}, 0, 0),
                ({idx(d, (t + 1) % S, 7): 1, idx(d, t, 7): -1, idx(d, t, 3): -tn.ETA, idx(d, t, 6): 1 / tn.ETA}, 0, 0),
                ({idx(d, t, 7): 1, iB: -1}, -np.inf, 0),
                ({idx(d, t, 3): 1, iB: -0.5 * DT}, -np.inf, 0),
                ({idx(d, t, 6): 1, iB: -0.5 * DT}, -np.inf, 0),
                ({idx(d, t, 5): 1, iK: -DT}, -np.inf, 0),
                ({idx(d, t, 0): 1, idx(d, t, 1): 1, iN: -tn.P2W * tn.UTIL * DT}, -np.inf, 0),
                ({idx(d, t, 0): 1}, -np.inf, reg[t]),
            ]
            for coef, l, h in rows:
                for k, v in coef.items():
                    A[r, k] = v
                lo.append(l), hi.append(h)
                r += 1
            ub_oth[idx(d, t, 1)] = oth[t]          # demand cap for walk-ins at the fixed price
    A[r, iP], A[r, iK] = 1, -1
    lo.append(-np.inf), hi.append(0)
    r += 1
    A = A[:r]
    capex_coef = {iN: tn.C_AC, iP: tn.C_PV, iB: tn.C_BESS}
    for k, v in capex_coef.items():
        c[k] += v * (crf + tn.OM)
    c[iK] += tn.FIXED * 12
    ub = np.full(n, np.inf)
    for k, v in ub_oth.items():
        ub[k] = v
    ub[iN], ub[iP], ub[iB], ub[iK] = 24, 30, 30, 45
    lb = np.zeros(n)
    lb[iN], lb[iK] = 6, 10
    integ = np.zeros(n)
    integ[iN] = 1
    res = milp(c, constraints=LinearConstraint(A.tocsr(), lo, hi), integrality=integ, bounds=Bounds(lb, ub),
               options=dict(time_limit=120))
    x = res.x
    N, P, B, K = int(round(x[iN])), x[iP], x[iB], x[iK]
    kw = float(KW[np.argmin(np.abs(KW - K)) if (KW >= K).sum() == 0 else np.flatnonzero(KW >= K - 1e-6)[0]])
    kit = (N, 0, int(min(round(P), kw)), int(round(B)))
    return dict(kit=kit, kw=kw, raw=dict(N=N, P=round(P, 2), B=round(B, 2), K=round(K, 2)),
                status=res.message, annual_value=-res.fun)


def main():
    out = dict(budget=BUDGET, seeds=list(SEEDS), space=int(np.prod([len(d) for d in DIMS])), runs={})
    with Pool() as pool:
        for name, fn in METHODS.items():
            for s in SEEDS:
                ev = Evaluator(pool)
                fn(ev, np.random.default_rng(s))
                k, r = ev.best()
                out["runs"].setdefault(name, []).append(dict(seed=s, kit=k[0], kw=k[1], trace=ev.trace, **r))
                (tn.OUT / "sizing_partial.json").write_text(json.dumps(tn.clean(out), indent=1))
                print(f"{name} seed {s}: {k} J={r['J']:.3f} disc={r['disc']} evals={len(ev.cache)}", flush=True)
        ref_key = (tuple(FJ["winner"]["kit"]), FJ["winner"]["kw"])
        ref = objective(ref_key)
        out["exhaustive_coarse"] = dict(kit=ref_key[0], kw=ref_key[1], evals=FJ["n_candidates"], **ref)
        m = milp_sizing()
        m["eval"] = objective((m["kit"], m["kw"]))
        out["milp"] = m
        print("MILP:", m["kit"], m["kw"], m["raw"], "J", round(m["eval"]["J"], 3), "disc", m["eval"]["disc"], flush=True)
        # final 300-year test on each method's best kit (best over seeds) + MILP + exhaustive
        finals = {n: min(rs, key=lambda x: x["J"]) for n, rs in out["runs"].items()}
        finals["Exhaustive coarse grid"] = out["exhaustive_coarse"]
        finals["Deterministic MILP"] = dict(kit=m["kit"], kw=m["kw"], **m["eval"])
        res = pool.map(fd._final, [(f["kit"], f["kw"]) for f in finals.values()])
        st = {n: dict(pool.map(fd._stress, [(f["kit"], f["kw"], s) for s in tn.STRESS])) for n, f in finals.items()}
    out["final"] = {n: dict(kit=f["kit"], kw=f["kw"], J=f["J"], capex=f.get("capex"),
                            mc={k: v for k, v in r.items() if k not in ("fan", "disc_all", "simple_all", "inputs_all")},
                            disc_all=r["disc_all"], stress_pass=sum(v["pass"] for v in st[n].values()))
                    for (n, f), r in zip(finals.items(), res)}
    (tn.OUT / "sizing_algorithms.json").write_text(json.dumps(tn.clean(out), indent=1))
    for n, f in out["final"].items():
        print(f"{n}: {f['kit']} {f['kw']} kW  J={f['J']:.3f}  P50 {f['mc']['disc_p50']:.2f}  "
              f"P(disc≤7) {f['mc']['p_disc_7']:.2f}  stress {f['stress_pass']}/24")


if __name__ == "__main__":
    main()
