"""Aviation-inspired algorithms to shorten the payback of solar workplace E2W charging.

Three ideas borrowed from how pilots deal with unpredictable wind:

1. F-factor wind-shear alert (NASA, Bowles 1990) -> "solar-shear" dispatch.
   Pilots compute F = (dWx/dt)/g - w_h/V and react when F >= 0.1.
   Here: F = -(dk/dt)*tau + beta*deficit, where k is the PV clearness ratio.
   When F >= 0.1 (a cloud front is arriving), employees "bank" solar at full
   rate and opportunistic (student) sessions pause, so less grid backup is needed.

2. MacCready speed-to-fly (glider racing, 1954) -> staged charger build-out.
   A glider pilot picks cruise speed by drawing a tangent from the expected climb
   rate to the glider's speed polar. Here the "polar" is annual net margin vs
   number of sockets, and the "climb rate" m is the capital recovery factor:
   choose S maximising M(S, forecast users) - m * CAPEX(S added).

3. Wind-triangle drift correction (crab angle) -> adoption forecast update.
   Pilots observe drift and correct heading. Here the forecast growth rate is
   corrected each year toward the observed growth (gain 0.5).

4. Bingo-fuel rule -> solar-only service with home charging as the "alternate".
   Pilots fix in advance the fuel level at which they divert to an alternate.
   Here grid backup is never sold below its cost (₹8.5 > ₹6): when solar runs
   out, the employee tops up at home, which under TN's 200 free units is cheap.

ALL INPUTS ARE ILLUSTRATIVE (synthetic Coimbatore-like weather, assumed tariffs
and costs). Replace them with measured campus data before quoting any result.
"""
import json
import pathlib

import numpy as np

OUT = pathlib.Path(__file__).parent / "results"
OUT.mkdir(exist_ok=True)

# ---------------- Assumptions (illustrative) ----------------
DT = 0.25                       # h, 15-minute steps
T0, T1 = 8.0, 18.0              # charging window
STEPS = int((T1 - T0) / DT)
P_SOCKET = 0.5                  # kW per socket
N_EMP = 25                      # employees with E2Ws (draft case)
ATTEND = 0.9
TARIFF = 6.0                    # ₹/kWh charged to users
OPP_COST = 3.0                  # ₹/kWh value of exported solar given up
GRID_COST = 8.5                 # ₹/kWh institutional grid energy (assumed HT rate)
CAPEX_FIXED, CAPEX_PER_SOCKET = 50_000, 6_000   # 25 sockets -> ₹2,00,000 (draft)
DISC, YEARS = 0.09, 15


def capex(s):
    return CAPEX_FIXED + CAPEX_PER_SOCKET * s


def opex(s):
    return 2_000 + 120 * s      # 25 sockets -> ₹5,000/yr (draft)


PV_PEAK = 156.0                 # kW, 200 kWp clear-sky peak
K_MONTH = [0.78, 0.80, 0.78, 0.72, 0.65, 0.55, 0.52, 0.55, 0.60, 0.55, 0.50, 0.65]
CONV_MONTH = [0.05, 0.05, 0.15, 0.35, 0.40, 0.30, 0.30, 0.30, 0.40, 0.50, 0.45, 0.15]
F_ALERT, F_TAU, F_BETA, F_LATCH_H = 0.10, 1.0, 0.10, 1.0

t_grid = T0 + DT * np.arange(STEPS)
pv_shape = np.maximum(0, np.sin(np.pi * (t_grid - 6) / 12))


def load_profile(scale):
    bump = 1 / (1 + np.exp(-(t_grid - 8.5) * 4)) / (1 + np.exp((t_grid - 17.5) * 4))
    return scale * (55 + 90 * bump)


def calibrate_load(target_surplus=118.0, k=0.8):
    """Scale campus load so a typical clear day leaves ~118 kWh surplus (as in the draft)."""
    lo, hi = 0.3, 3.0
    for _ in range(60):
        mid = (lo + hi) / 2
        surplus = np.maximum(0, k * PV_PEAK * pv_shape - load_profile(mid)).sum() * DT
        lo, hi = (mid, hi) if surplus > target_surplus else (lo, mid)
    return mid


LOAD = load_profile(calibrate_load())


def make_weather(seed=42):
    """Weekday PV clearness k[day, step] with daily variation and afternoon convection."""
    rng = np.random.default_rng(seed)
    days = list(range(365))
    k = np.zeros((len(days), STEPS))
    for i, d in enumerate(days):
        m = min(11, d * 12 // 365)
        kd = np.clip(rng.normal(K_MONTH[m], 0.12), 0.15, 0.95)
        prof = np.full(STEPS, kd)
        if rng.random() < CONV_MONTH[m]:          # afternoon cloud build-up
            onset, depth = rng.uniform(11.5, 15), rng.uniform(0.4, 0.85)
            prof *= 1 - depth / (1 + np.exp(-(t_grid - onset) / 0.5))
        noise = np.zeros(STEPS)
        for j in range(1, STEPS):
            noise[j] = 0.7 * noise[j - 1] + rng.normal(0, 0.03)
        k[i] = np.clip(prof + noise, 0.05, 1.0)
    return k


WEATHER = make_weather()
WEEKDAY = np.array([d % 7 < 5 for d in range(365)])
WEEKDAY[np.where(WEEKDAY)[0][250:]] = False      # 250 working days, rest = holidays
WEEKEND_LOAD_FACTOR = 0.4                        # campus load on weekends/holidays


def simulate_year(S, n_opp, policy, weekends=False, seed=7, *, detailed=False):
    """One year of weekday charging. Returns annual net margin (₹) and energy stats."""
    rng = np.random.default_rng(seed)
    solar_used = grid_used = delivered = unmet = need_emp = deliv_emp = 0.0
    solar_only = policy.startswith("bingo")
    for day, (kday, workday) in enumerate(zip(WEATHER, WEEKDAY)):
        if detailed:
            rng = np.random.default_rng([seed, day])
        if not workday and not weekends:
            continue
        pv = kday * PV_PEAK * pv_shape
        surplus = np.maximum(0, pv - LOAD * (1 if workday else WEEKEND_LOAD_FACTOR))
        emp = (rng.random(N_EMP) < ATTEND) & workday
        ne, no = int(emp.sum()), int(rng.poisson(n_opp))
        arr = np.concatenate([np.clip(rng.normal(9, .5, ne), 8, 10.5), rng.uniform(9, 14, no)])
        dep = np.concatenate([np.clip(rng.normal(17, .4, ne), 16, 18), np.zeros(no)])
        dep[ne:] = np.minimum(arr[ne:] + rng.uniform(1.5, 4, no), T1)
        rem = np.concatenate([np.clip(rng.normal(1.17, .2, ne), .5, 2), rng.uniform(.6, 1.5, no)])
        is_e = np.arange(ne + no) < ne
        need_emp += rem[:ne].sum()
        latch_until = -1.0
        for j, t in enumerate(t_grid):
            s = surplus[j]
            present = (arr <= t) & (dep > t) & (rem > 1e-6)
            if not present.any():
                continue
            hours_left = np.maximum(dep - t, DT)
            alloc = np.zeros_like(rem)
            cap = S
            # 1) mandatory: employees who can no longer wait (uncontrolled: everyone on arrival)
            if policy == "uncontrolled":
                mand = present & is_e
            elif solar_only:
                mand = np.zeros_like(present)
            else:
                mand = present & is_e & (rem >= P_SOCKET * (hours_left - DT) * 0.999)
            idx = np.where(mand)[0]
            for i in idx[np.argsort((dep - rem / P_SOCKET)[idx])]:
                if cap == 0:
                    break
                alloc[i] = min(P_SOCKET, rem[i] / DT)
                cap -= 1
            sl = max(0.0, s - alloc.sum())
            # F-factor (wind-shear) check
            bank = False
            if policy in ("ffactor", "bingo_ff"):
                dk = (kday[j] - kday[max(0, j - 2)]) / (2 * DT)
                pace_need = (rem / hours_left)[present & is_e & ~mand].sum()
                F = -dk * F_TAU + F_BETA * max(0.0, pace_need - sl) / max(pace_need, 1e-6)
                if F >= F_ALERT:
                    latch_until = t + F_LATCH_H
                bank = t < latch_until
            # 2) employees, paced (or full rate when banking), from solar only
            if policy != "uncontrolled":
                cand = np.where(present & is_e & (alloc == 0))[0]
                cand = cand[np.argsort((dep - rem / P_SOCKET)[cand])]
                for i in cand:
                    if cap == 0 or sl <= 1e-9:
                        break
                    rate = P_SOCKET if bank else min(P_SOCKET, rem[i] / hours_left[i])
                    give = min(rate, rem[i] / DT, sl)
                    alloc[i] = give
                    sl -= give
                    cap -= 1
            # 3) opportunistic users, solar only (during a shear alert they get only what is left)
            if True:
                for i in np.where(present & ~is_e & (alloc == 0))[0]:
                    if cap == 0 or sl <= 1e-9:
                        break
                    give = min(P_SOCKET, rem[i] / DT, sl)
                    alloc[i] = give
                    sl -= give
                    cap -= 1
            # 4) leftover solar tops up employees already plugged in
            for i in np.where(present & is_e & (alloc > 0))[0]:
                if sl <= 1e-9:
                    break
                extra = max(0.0, min(P_SOCKET - alloc[i], rem[i] / DT - alloc[i], sl))
                alloc[i] += extra
                sl -= extra
            e = alloc * DT
            total = e.sum()
            sol = min(total, s * DT)
            solar_used += sol
            grid_used += total - sol
            delivered += total
            deliv_emp += e[:ne].sum()
            rem -= e
        unmet += rem[:ne].sum() if solar_only else 0.0
    if detailed:
        return deliv_emp, delivered - deliv_emp, solar_used, grid_used, need_emp
    return dict(delivered_kwh=round(delivered), emp_kwh=round(deliv_emp), solar_kwh=round(solar_used),
                grid_kwh=round(grid_used), employee_solar_coverage=round(1 - unmet / need_emp, 3))


# ---------------- "Glider polar": cached annual margins ----------------
S_GRID = [15, 25, 35, 50, 65, 80]
O_GRID = [0, 10, 20, 40, 60, 80, 100]
CACHE = {}


def margin(r, S, opp=None, t_stu=None):
    """Annual margin; employees pay TARIFF, students pay t_stu (defaults to TARIFF)."""
    opp = OPP_COST if opp is None else opp
    t_stu = TARIFF if t_stu is None else t_stu
    stu = r["delivered_kwh"] - r["emp_kwh"]
    return (TARIFF * r["emp_kwh"] + t_stu * stu - opp * r["solar_kwh"]
            - GRID_COST * r["grid_kwh"] - opex(S))


def polar(S, O, policy, weekends=False, opp=None, t_stu=None):
    """Annual margin for S sockets and O daily opportunistic users (interpolated over O)."""
    def at(o):
        key = (S, o, policy, weekends)
        if key not in CACHE:
            CACHE[key] = simulate_year(S, o, policy, weekends)
        return margin(CACHE[key], S, opp, t_stu)
    O = float(np.clip(O, 0, O_GRID[-1]))
    hi = next(o for o in O_GRID if o >= O)
    lo = O_GRID[max(0, O_GRID.index(hi) - 1)]
    if hi == lo:
        return at(hi)
    w = (O - lo) / (hi - lo)
    return (1 - w) * at(lo) + w * at(hi)


def adoption_path(rng):
    """Daily opportunistic users per year: logistic growth with uncertain rate and ceiling."""
    K, r, o1 = rng.uniform(40, 100), rng.uniform(0.3, 0.9), rng.uniform(5, 15)
    y = np.arange(YEARS)
    path = K / (1 + (K - o1) / o1 * np.exp(-r * y))
    return np.clip(path * rng.normal(1, 0.08, YEARS), 0, None)


def finance(capex_by_year, margins):
    """capex_by_year[y] paid at start of year y+1 (t=y); margins[y] earned at t=y+1."""
    cf = np.zeros(YEARS + 1)
    cf[:YEARS] -= capex_by_year
    cf[1:] += margins
    cum = np.cumsum(cf * (1 + DISC) ** -np.arange(YEARS + 1))
    pb = np.nan
    for t in range(1, YEARS + 1):
        if cum[t] >= 0 > cum[t - 1]:
            pb = t - 1 + (-cum[t - 1]) / (cum[t] - cum[t - 1])
            break
    return cum[-1], pb


def run_strategy(name, path, weekends=False, opp=None, t_stu=None):
    m_crf = DISC / (1 - (1 + DISC) ** -5)        # MacCready setting: 5-year capital recovery
    S_prev, g_hat, o_prev = 0, 0.5, None
    capex_y, margins = [], []
    for y in range(YEARS):
        O_true = path[y]
        if name == "draft":
            S, O_used, pol = 25, 0.0, "sawec"
        elif name == "bingo":
            S, O_used, pol = 25, 0.0, "bingo"
        elif name == "bingo+students":
            S, O_used, pol = 25, O_true, "bingo"
        elif name == "bingo+students+ffactor":
            S, O_used, pol = 25, O_true, "bingo_ff"
        elif name == "big_upfront":
            S, O_used, pol = 65, O_true, "bingo_ff"
        else:  # maccready (+ bingo + students + ffactor)
            O_fc = 10.0 if o_prev is None else o_prev * (1 + g_hat)
            opts = [s for s in S_GRID if s >= S_prev]
            S = max(opts, key=lambda s: polar(s, O_fc, "bingo_ff", weekends, opp, t_stu)
                    - m_crf * CAPEX_PER_SOCKET * (s - S_prev)
                    - (m_crf * CAPEX_FIXED if S_prev == 0 else 0))
            O_used, pol = O_true, "bingo_ff"
        capex_y.append(capex(S) if S_prev == 0 else CAPEX_PER_SOCKET * max(0, S - S_prev))
        margins.append(polar(S, O_used, pol, weekends, opp, t_stu))
        if name == "maccready":                   # wind-triangle drift correction
            if o_prev:
                g_hat += 0.5 * ((O_true / o_prev - 1) - g_hat)
            o_prev = O_true
        S_prev = max(S_prev, S)
    npv, pb = finance(np.array(capex_y, float), np.array(margins, float))
    return npv, pb, S_prev


def main():
    disp = {}
    for p in ["uncontrolled", "sawec", "ffactor", "bingo", "bingo_ff"]:
        r = simulate_year(25, 40, p)
        disp[p] = dict(r, margin=round(margin(r, 25)))
    dy = simulate_year(25, 0, "sawec")
    draft_year = dict(dy, margin=round(margin(dy, 25)))

    strategies = ["draft", "bingo", "bingo+students", "bingo+students+ffactor", "big_upfront", "maccready"]
    rng = np.random.default_rng(2026)
    paths = [adoption_path(rng) for _ in range(300)]
    res = {s: np.array([run_strategy(s, p) for p in paths]) for s in strategies}
    # structural levers on top of the best algorithm (MacCready + bingo + F-factor + students)
    for wk in (False, True):
        for opp in (3.0, 1.5, 0.0):
            tag = f"maccready{'+weekends' if wk else ''}@export{opp:g}"
            res[tag] = np.array([run_strategy("maccready", p, wk, opp) for p in paths])
    strategies = list(res)

    summary = {}
    for s, a in res.items():
        pb = a[:, 1]
        fin = np.isfinite(pb)
        q = np.percentile(np.where(fin, pb, 99.0), [10, 50, 90])
        lab = [round(float(v), 2) if v < 99 else ">15" for v in q]
        summary[s] = dict(
            payback_p10=lab[0], payback_median=lab[1], payback_p90=lab[2],
            share_paid_back_within_15y=round(float(fin.mean()), 3),
            npv15_median=round(float(np.median(a[:, 0]))),
            final_sockets_median=float(np.median(a[:, 2])),
        )
    curve = {}
    for o in range(0, 101, 10):
        m = polar(25, o, "bingo_ff")
        curve[N_EMP + o] = round(capex(25) / m, 2) if m > 0 else None
    out = dict(draft_year_25_employees=draft_year,
               dispatch_25sockets_40students=disp, strategies=summary,
               utilisation_curve_simple_payback_25sockets=curve)
    (OUT / "summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels = [s.replace("+", "\n+").replace("@", "\n@") for s in strategies]
    fig, ax = plt.subplots(1, 2, figsize=(16, 5.5))
    data = [np.where(np.isfinite(res[s][:, 1]), res[s][:, 1], YEARS + 1) for s in strategies]
    ax[0].boxplot(data, tick_labels=labels, showfliers=False)
    ax[0].axhline(11.85, ls="--", c="grey")
    ax[0].text(0.6, 12.1, "draft claim 11.85 y (simple)", color="grey")
    ax[0].set_ylabel("Discounted payback, years (16 = not within 15)")
    ax[0].set_title("Payback over 300 adoption paths (simulated)")
    ax[0].tick_params(axis="x", labelsize=6)
    ax[1].bar(range(len(strategies)), [summary[s]["npv15_median"] / 1e5 for s in strategies])
    ax[1].set_xticks(range(len(strategies)), labels, fontsize=6)
    ax[1].set_ylabel("Median 15-year NPV (₹ lakh)")
    ax[1].axhline(0, c="k", lw=.8)
    ax[1].set_title("Value created (simulated)")
    fig.tight_layout()
    fig.savefig(OUT / "payback_strategies.png", dpi=150)

    fig, ax = plt.subplots(figsize=(6, 4))
    xs = list(curve)
    ax.plot(xs, [curve[x] if curve[x] is not None else np.nan for x in xs], marker="o")
    ax.set_xlabel("Total daily users (25 employees + students)")
    ax.set_ylabel("Simple payback (years)")
    ax.set_title("Utilisation curve, 25 sockets, bingo + F-factor (simulated)")
    fig.tight_layout()
    fig.savefig(OUT / "utilisation_curve.png", dpi=150)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

