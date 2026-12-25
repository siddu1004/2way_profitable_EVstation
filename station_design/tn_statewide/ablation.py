"""Five-case ablation (assumed-input world, 100 random years each): what each layer of the method adds.
Writes results/ablation.json."""
import json
from multiprocessing import Pool

import numpy as np

import foundation as fd
import tn_station as tn

CASES = [
    ("C1 Deterministic MILP kit, fixed ₹13", (17, 0, 30, 0), 30.0, "static"),
    ("C2 MILP kit + lookup pricing", (17, 0, 30, 0), 30.0, "lookup"),
    ("C3 Coarse-grid decay kit + lookup", (10, 0, 10, 10), 15.0, "lookup"),
    ("C4 GA fine-grid kit + lookup", (10, 0, 4, 0), 12.5, "lookup"),
    ("C5 GA kit + 10 kWh battery + lookup", (10, 0, 4, 10), 12.5, "lookup"),
]
N = 100


def run(args):
    name, kit, kw, algo, i, st = args
    fd.BASE["algo"] = algo
    r = fd.one(kit, kw, st, seed=1000 + i)
    return name, fd.pb(r["disc"]), r["served"], r["capex"]


def main():
    rng = np.random.default_rng(1000)
    draws = [fd.random_settings(rng) for _ in range(N)]
    jobs = [(n, k, kw, a, i, st) for n, k, kw, a in CASES for i, st in enumerate(draws)]
    with Pool() as p:
        rows = p.map(run, jobs, chunksize=4)
    out = {}
    for n, k, kw, a in CASES:
        d = np.array([r[1] for r in rows if r[0] == n])
        sv = np.array([r[2] for r in rows if r[0] == n])
        base = fd.one(k, kw, {}) if fd.BASE.update(algo=a) is None else None
        out[n] = dict(kit=k, kw=kw, algo=a, capex=base["capex"], base_disc=base["disc"], p50=float(np.median(d)),
                      p90=float(np.percentile(d, 90)), p_le7=float((d <= 7).mean()), served_p10=float(np.percentile(sv, 10)))
        print(n, out[n])
    (tn.OUT / "ablation.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
