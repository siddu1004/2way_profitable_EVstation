"""Grid-side checks suggested by the research blueprint (queuing, transformer ageing, harmonics).

1. M/M/s/K queue (Erlang, finite waiting room) at the busiest hour: probability a rider is turned
   away and expected wait, for 6-20 sockets. This cross-checks the simulator's fluid queue.
2. IEEE C57.91 thermal ageing of the shared distribution transformer the hub hangs on, with the
   IEEE C57.110 harmonic loss factor for charger current. Exponential top-oil model at 15-min steps,
   hot-spot reference 110 °C, normal insulation life 180,000 h.
Inputs that are assumptions (not measured): residential base-load shape, 100 kVA transformer,
transformer replacement cost, charger harmonic spectra, session sizes. Ambient: NASA POWER Chennai.
Writes results/grid_physics.json.
"""
import json
import math
import pathlib

import numpy as np

import tn_station as tn

ROOT = pathlib.Path(__file__).parent
KIT, KW = (10, 0, 10, 10), 15.0
# --- sessions (assumed): 2W 2 kWh at 1.2 kW, auto 6 kWh at 3 kW ---------------------------------
E2W, P2W, E3W, P3W = 2.0, 1.2, 6.0, 3.0
WAIT_BAYS = 4


def mmsk(lam, mu, s, K):
    """M/M/s/K: returns (P_block, Wq hours, utilisation)."""
    a = lam / mu
    p = np.zeros(K + 1)
    for n in range(K + 1):
        p[n] = a ** n / math.factorial(n) if n <= s else a ** s / math.factorial(s) * (a / s) ** (n - s)
    p /= p.sum()
    lq = sum((n - s) * p[n] for n in range(s + 1, K + 1))
    lam_eff = lam * (1 - p[K])
    return float(p[K]), float(lq / lam_eff) if lam_eff > 0 else 0.0, float(lam_eff / (s * mu))


def queue_study():
    w = tn.world(seed=1)
    cfg = dict(algo="lookup", grid_kw=KW, log=True)
    r = tn.simulate(KIT, w, cfg)
    log = r["log"]
    auto = 0.4
    hr = lambda x: x.mean(0).reshape(24, 4).sum(1)                      # kWh per hour (mean day)
    e_reg = w["base"]["reg"].mean(0).reshape(24, 4).sum(1)
    e_flex, e_pub = hr(log["arr_flex"]), hr(log["arr_pub"])
    # walk-in riders only: commuters are parked all day and leave at 17:30, before the evening peak
    n2w = (e_flex + (1 - auto) * e_pub) / E2W                            # sessions per hour
    n3w = auto * e_pub / E3W
    lam = n2w + n3w
    t_srv = (n2w * E2W / P2W + n3w * E3W / P3W) / np.maximum(lam, 1e-9)  # hours per session
    peak = int(np.argmax(lam))
    out = dict(hourly_sessions=lam.round(3).tolist(), peak_hour=peak, peak_lambda=float(lam[peak]),
               service_h=float(t_srv[peak]), sessions_per_day=float(lam.sum()), curves={})
    for name, mult in (("Base demand", 1.0), ("+30% customers", 1.3), ("+60% customers", 1.6)):
        rows = []
        for s in range(6, 21):
            pb, wq, util = mmsk(lam[peak] * mult, 1 / t_srv[peak], s, s + WAIT_BAYS)
            rows.append(dict(sockets=s, p_block=pb, wq_min=wq * 60, util=util))
        out["curves"][name] = rows
    return out


# --- transformer --------------------------------------------------------------------------------
S_RATED = 100.0                      # kVA distribution transformer shared with homes (assumed)
D_TO_R, D_H_R, R_LOSS, N_EXP, M_EXP, TAU_TO = 55.0, 25.0, 4.5, 0.8, 0.8, 180.0   # ONAN, C57.91 Cl.7
PEC_R = 0.08                         # winding eddy-loss share at rated load (C57.110)
L_NORM = 180_000.0                   # h
C_XFMR = 300_000.0                   # ₹ replacement (assumed)


def residential_kva(days):
    """Assumed TN residential feeder shape (kVA): night 0.35 pu, morning 0.55, evening peak 0.80, summer +12%."""
    h = np.arange(96) / 4
    shape = (0.33 + 0.18 * np.exp(-((h - 7.5) / 1.5) ** 2) + 0.10 * np.exp(-((h - 13) / 2.5) ** 2)
             + 0.47 * np.exp(-((h - 20.5) / 2.0) ** 2) + 0.10 * np.exp(-((h - 1.5) / 2.0) ** 2))
    summer = np.isin(tn.MONTH_OF_DAY[:days], [3, 4, 5]) * 0.12 + 1.0
    rng = np.random.default_rng(7)
    return S_RATED * shape[None, :] * summer[:, None] * rng.lognormal(0, 0.05, (days, 1))


def ambient(days):
    p = json.loads((ROOT / "data" / "raw" / "nasa_chennai_t2m.json").read_text())["properties"]["parameter"]
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    tmax = np.array([p["T2M_MAX"][m] for m in months])[tn.MONTH_OF_DAY[:days]]
    tmin = np.array([p["T2M_MIN"][m] for m in months])[tn.MONTH_OF_DAY[:days]]
    h = np.arange(96) / 4
    cyc = 0.5 + 0.5 * np.cos(2 * np.pi * (h - 15) / 24)                  # warmest at 15:00
    return tmin[:, None] + (tmax - tmin)[:, None] * cyc[None, :]


def f_hl(spec):
    """C57.110 harmonic loss factor from {h: I_h/I_1}."""
    num = sum(v ** 2 * h ** 2 for h, v in spec.items())
    den = sum(v ** 2 for h, v in spec.items())
    return num / den


SPECTRA = {"AFE / PFC chargers (THDi ≈ 5%)": {1: 1.0, 5: 0.03, 7: 0.025, 11: 0.015, 13: 0.01},
           "Low-cost chargers (THDi ≈ 30%)": {1: 1.0, 3: 0.25, 5: 0.13, 7: 0.07, 9: 0.04, 11: 0.03}}


def ageing(s_res, s_st, theta_a, fhl=1.0):
    k_tot = (s_res + s_st) / S_RATED
    k_st = s_st / S_RATED
    k2 = k_tot ** 2 + k_st ** 2 * PEC_R * (fhl - 1) / (1 + PEC_R)       # extra eddy loss of charger current
    k2, ta = k2.ravel(), theta_a.ravel()
    dt = 15.0
    d_to_u = D_TO_R * ((k2 * R_LOSS + 1) / (R_LOSS + 1)) ** N_EXP
    d_to = np.empty_like(d_to_u)
    x = d_to_u[0]
    a = math.exp(-dt / TAU_TO)
    for i, u in enumerate(d_to_u):
        x = u + (x - u) * a
        d_to[i] = x
    hs = ta + d_to + D_H_R * k2 ** M_EXP
    faa = np.exp(15000 / 383 - 15000 / (hs + 273))
    lol_h = float(faa.sum() * dt / 60)                                     # equivalent ageing hours in the year
    return dict(hot_spot=hs, faa=faa, lol_h=lol_h, pct_lol=100 * lol_h / L_NORM,
                life_years=L_NORM / lol_h if lol_h > 0 else float("inf"),
                peak_hs=float(hs.max()), peak_k=float(np.sqrt(k2.max())))


def transformer_study(load_scale=1.0):
    days = tn.DAYS
    s_res = residential_kva(days) * load_scale
    ta = ambient(days)
    w = tn.world(seed=1)
    cases = {}
    base = ageing(s_res, np.zeros_like(s_res), ta)
    cases["Homes only"] = base
    runs = {"Hub, fixed ₹13, no battery": ((10, 0, 10, 0), dict(algo="static")),
            "Hub, lookup pricing + 10 kWh": (KIT, dict(algo="lookup")),
            "Hub, lookup + 10 kWh, peak cap 8 kW": (KIT, dict(algo="lookup", peak_cap=8.0))}
    draws = {}
    for name, (kit, c) in runs.items():
        cfg = dict(grid_kw=KW, log=True, **{k: v for k, v in c.items() if k != "peak_cap"})
        if "peak_cap" in c:      # TNERC evening slots: controller holds grid draw to 8 kW, battery and price fill the rest
            cfg["grid_kw_peak"] = c["peak_cap"]
        r = tn.simulate(kit, w, cfg)
        p = r["log"]["grid_kw"] / 0.98                                     # kVA at pf 0.98
        draws[name] = p
        cases[name] = ageing(s_res, p, ta) | dict(fin=tn.finance(kit, r, cfg))
    for sp_name, sp in SPECTRA.items():
        cases[f"Hub, lookup + 10 kWh, {sp_name}"] = ageing(s_res, draws["Hub, lookup pricing + 10 kWh"], ta, f_hl(sp))
    out = {}
    for n, c in cases.items():
        out[n] = dict(pct_lol=c["pct_lol"], lol_h=c["lol_h"], life_years=c["life_years"], peak_hs=c["peak_hs"],
                      peak_k=c["peak_k"], cost_per_year=C_XFMR * c["lol_h"] / L_NORM,
                      hs_may_day=c["hot_spot"].reshape(days, 96)[tn.MONTH_OF_DAY == 4].mean(0).round(2).tolist(),
                      cash1=c.get("fin", {}).get("cash1"), served=c.get("fin", {}).get("served"))
    out["_f_hl"] = {k: f_hl(v) for k, v in SPECTRA.items()}
    out["_station_may_kva"] = {n: d[tn.MONTH_OF_DAY == 4].mean(0).round(2).tolist() for n, d in draws.items()}
    out["_res_may_kva"] = s_res[tn.MONTH_OF_DAY == 4].mean(0).round(2).tolist()
    return out


def sweep():
    """Ageing vs how loaded the transformer already is (homes' peak as a share of rating)."""
    out = {}
    for sc in (0.8, 0.9, 1.0, 1.1, 1.2):
        t = transformer_study(sc)
        out[str(sc)] = {n: dict(lol_h=c["lol_h"], peak_hs=c["peak_hs"]) for n, c in t.items() if not n.startswith("_")}
    return out


def main():
    res = dict(queue=queue_study(), transformer=transformer_study(), sweep=sweep())
    (tn.OUT / "grid_physics.json").write_text(json.dumps(tn.clean(res), indent=1, ensure_ascii=False))
    q = res["queue"]
    print(f"peak hour {q['peak_hour']}:00, λ={q['peak_lambda']:.2f}/h, service {q['service_h']:.2f} h, "
          f"{q['sessions_per_day']:.0f} sessions/day")
    for n, rows in q["curves"].items():
        print(n, [(r["sockets"], round(r["p_block"], 3), round(r["wq_min"], 1)) for r in rows if r["sockets"] in (8, 10, 12, 14, 16)])
    for n, c in res["transformer"].items():
        if not n.startswith("_"):
            print(f"{n}: peak HS {c['peak_hs']:.1f} °C, K {c['peak_k']:.2f}, LOL {c['lol_h']:.0f} h/yr, "
                  f"₹{c['cost_per_year']:.0f}/yr, cash {c['cash1']}")
    print(res["transformer"]["_f_hl"])
    for sc, d in res["sweep"].items():
        print(sc, {n[:28]: round(v["lol_h"]) for n, v in d.items()})


if __name__ == "__main__":
    main()
