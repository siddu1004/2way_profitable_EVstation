"""State-wide Tamil Nadu solar + battery micro-hub for two- and three-wheelers.

One year at 15-minute steps (365 days computed side by side). Four base models,
six pricing algorithms, three pilot-style control rules, a size search for the
shortest discounted payback, and 24 stress tests on each model's design.

Run:  python tn_station.py         (a few minutes on 4 cores; writes results/)
Every number below is an assumption unless a comment names a source.
"""
import json
import pathlib
from itertools import product
from multiprocessing import Pool

import numpy as np

OUT = pathlib.Path(__file__).parent / "results"
DT, STEPS, DAYS = 0.25, 96, 365
T = np.arange(STEPS) * DT                       # step start, hours

# ---------- Sun: state-wide average, not one city ----------
# Team's state average 4.25 kWh/kWp/day (Chennai ~4.3, Coimbatore ~4.2,
# Madurai ~4.4, Trichy ~4.3; November lowest ~3.4). Monthly shape assumed.
MONTH_YIELD = np.array([4.6, 5.2, 5.6, 5.6, 5.3, 4.4, 4.0, 4.1, 4.3, 3.8, 3.3, 3.6])
MONTH_YIELD *= 4.25 / MONTH_YIELD.mean()
MONTH_SIGMA = np.array([.12, .10, .10, .14, .18, .28, .30, .28, .26, .32, .34, .28])
MONTH_OF_DAY = np.minimum(11, (np.arange(DAYS) / 30.42).astype(int))
SHAPE = np.clip(np.sin(np.pi * (T + DT / 2 - 6.25) / 12), 0, None)
SHAPE /= SHAPE.sum() * DT                       # one kWh per kWp-day unit

# ---------- Grid: TNERC EV time-of-day tariff (from the team's message; verify) ----------
SLOT = np.where((T >= 9) & (T < 16), 0, np.where(((T >= 6) & (T < 9)) | ((T >= 18) & (T < 22)), 2, 1))
TARIFF = np.array([6.50, 8.10, 9.75])[SLOT]     # solar / normal / peak, ₹/kWh
TAX = 1.05                                      # 5% electricity tax on imports
FIXED = 55                                      # ₹/kW/month, 0-50 kW tier
EXPORT = 3.3                                    # ₹/kWh credit for exported solar (assumed)

# ---------- Equipment ----------
P2W, P3W_AC, UTIL = 1.2, 3.0, 0.85              # kW drawn per vehicle; plug-swap losses
DC_KW = 12.0                                    # dual-gun light-EV DC charger
ETA = 0.95                                      # one-way battery efficiency
C_AC, C_DC, C_PV, C_BESS = 18_000, 200_000, 40_000, 28_000
C_FIXED = 85_000 + 135_000                      # grid tie, DB, protection + cabling, canopy, OCPP, CEIG
SOFTWARE, OM, FEES = 12_000, 0.015, 0.02
YEARS, RATE = 15, 0.09

# ---------- Customers ----------
# Daily energy at the reference price (team's profile): commuters 30 kWh on
# 260 days, flexible day users 60 kWh on 340 days, evening/weekend public
# (delivery two-wheelers and autos) 95 kWh every day. 40% of public energy is autos.
DAILY = {"reg": 30.0, "flex": 60.0, "pub": 95.0}
REF = {"flex": 9.5, "pub": 11.5}                # price at which that demand is willing
SLOPE = 0.08                                    # demand falls 8% per ₹ above REF
PATIENCE = 1.5                                  # h, mean wait before a walk-in leaves
REG_PRICE = 6.0
PRICES = np.arange(8, 16)                       # menu for dynamic algorithms


def _tri(a, peak, b):
    x = np.where(T < peak, (T - a) / (peak - a), (b - T) / (b - peak))
    return np.clip(x, 0, None) * ((T >= a) & (T < b))


def _norm(x):
    return x / x.sum()


PROFILE = {
    "reg": _norm(((T >= 9) & (T < 10)).astype(float)),
    "flex": _norm(_tri(9, 12.5, 17)),
    "pub": .15 * _norm(_tri(6, 7.5, 9)) + .25 * _norm(_tri(11, 13, 15)) + .60 * _norm(_tri(17, 19.5, 23)),
}


def world(seed=1, sun=1.0, demand=1.0, sigma=0.25, zero_days=0.0, flex_days=340,
          gloomy=0.0, outage_h=0.0, outage_start=None, dead_days=0, pub=1.0, flex=1.0, month_yield=None,
          intraday_sigma=0.0, intraday_phi=0.0):
    """Weather, demand and grid availability for one year: arrays of (DAYS, STEPS)."""
    rng = np.random.default_rng(seed)
    my = MONTH_YIELD if month_yield is None else np.asarray(month_yield, float)   # kWh/kWp/day by month
    k = np.clip(rng.normal(1, MONTH_SIGMA[MONTH_OF_DAY]), 0.15, 1.25)
    if gloomy:                                  # extra overcast days
        k = np.where(rng.random(DAYS) < gloomy, k * 0.3, k)
    noise = np.clip(1 + rng.normal(0, 1, (DAYS, STEPS)) * MONTH_SIGMA[MONTH_OF_DAY, None] * 0.5, 0, 1.6)
    noise /= noise.mean(1, keepdims=True)
    pv1 = (my[MONTH_OF_DAY] * k * sun)[:, None] * SHAPE[None] * noise * DT  # kWh per kWp per step
    forecast_err = np.clip(rng.normal(1, 0.2, DAYS), 0.4, 1.6)

    weekday = np.arange(DAYS) % 7 < 5
    reg_on = weekday.copy()
    reg_on[rng.choice(np.flatnonzero(weekday), 1, replace=False)] = False
    flex_on = np.ones(DAYS, bool)
    flex_on[rng.choice(DAYS, DAYS - flex_days, replace=False)] = False
    level = np.exp(rng.normal(-sigma ** 2 / 2, sigma, DAYS)) * demand
    if zero_days:
        level *= rng.random(DAYS) >= zero_days
    if dead_days:                               # a block with no customers (road works, lockdown)
        level[100:100 + dead_days] = 0
    base = {"reg": DAILY["reg"] * (reg_on * level)[:, None] * PROFILE["reg"],
            "flex": DAILY["flex"] * flex * (flex_on * level)[:, None] * PROFILE["flex"],
            "pub": DAILY["pub"] * pub * level[:, None] * PROFILE["pub"]}
    if intraday_sigma:
        # Within-day demand noise, AR(1) in logs (Shenzhen: sigma 0.30, phi 0.94 at 15 min)
        e = np.zeros((DAYS, STEPS))
        e[:, 0] = rng.normal(0, intraday_sigma, DAYS)
        innov = intraday_sigma * np.sqrt(1 - intraday_phi ** 2)
        for j in range(1, STEPS):
            e[:, j] = intraday_phi * e[:, j - 1] + rng.normal(0, innov, DAYS)
        mult = np.exp(e - intraday_sigma ** 2 / 2)
        base["flex"], base["pub"] = base["flex"] * mult, base["pub"] * mult
    grid_ok = np.ones((DAYS, STEPS), bool)
    if outage_h:
        n = int(outage_h / DT)
        start = (np.full(DAYS, int(outage_start / DT)) if outage_start is not None
                 else rng.integers(0, STEPS - n, DAYS))
        for d in range(DAYS):
            grid_ok[d, start[d]:start[d] + n] = False
    return dict(pv1=pv1, fc=forecast_err, base=base, grid_ok=grid_ok, my=my, months=MONTH_OF_DAY)


def slice_world(w, a, b):
    """Days a..b-1 of a world, for running the year in blocks (online learning)."""
    out = {k: (v[a:b] if isinstance(v, np.ndarray) and k != "my" else v) for k, v in w.items() if k != "base"}
    out["base"] = {c: v[a:b] for c, v in w["base"].items()}
    return out


# ---------- Siddu's dimension (negative-order) decomposition ----------
# F = sum_m c_m x^(-m), m = 1..4, c_m proportional to (1/2)^(m-1), normalised so
# sum c_m^2 = 1. The score sum_m (c_m x^(-m))^2 is the share of "intensity" left in
# the orders: 1 when x = 1 (nothing spare), falling towards 0 as x grows.
# Here x = 1 + spare fraction (solar over load, or forecast over clear sky).
ORDER_C = 0.5 ** np.arange(4)
ORDER_C /= np.sqrt((ORDER_C ** 2).sum())


def order_score(x):
    return sum((c * x ** -(m + 1)) ** 2 for m, c in enumerate(ORDER_C))


# ---------- Pricing algorithms ----------
def demand_factor(p, cls, slope):
    return np.clip(1 - slope * (p - REF[cls]), 0, 1.3)


def bandit_state(j, surplus, queue_frac):
    return SLOT[j] * 4 + (surplus > 0) * 2 + (queue_frac > 0.5)


def train_bandit(design, cfg, seed=99, epochs=6, eps=0.25):
    """Offline epsilon-greedy bandit on a separate training year.
    States = TNERC slot x solar surplus x queue; actions = ₹8-15."""
    w = world(seed=seed, **cfg.get("world", {}))
    q = np.zeros((2, 12, len(PRICES)))
    n = np.zeros_like(q)
    rng = np.random.default_rng(seed)
    for _ in range(epochs):
        simulate(design, w, {**cfg, "algo": "bandit_train"}, bandit=(q, n, rng, eps))
    return PRICES[q.argmax(2)]                  # (class, state) -> price


def set_prices(algo, j, cls, ci, ctx, bandit, table):
    """Price (₹/kWh) for class cls at step j, shape (days,)."""
    DAYS = ctx["surplus"].shape[0]
    if algo == "static":
        return np.full(DAYS, 13.0)
    if algo == "static_tiered":
        return np.full(DAYS, {"flex": 10.5, "pub": 12.5}[cls])
    if algo == "tod_mirror":
        return np.full(DAYS, TARIFF[j] * TAX + {"flex": 3.0, "pub": 4.5}[cls])
    if algo == "scarcity":
        return np.clip(9 + 4.5 * (1 - ctx["sun_frac"]) + 1.5 * ctx["queue_frac"] + (cls == "pub"), 8, 15)
    if algo == "orders":
        # Dimension decomposition of spare solar: score 1 = no sun spare -> dear, ~0.2 = sun to spare -> cheap
        v = (order_score(1 + ctx["sun_frac"]) - 0.2) / 0.8
        return np.rint(np.clip(9 + 4 * v + 2 * ctx["queue_frac"] + (cls == "pub"), 8, 15))
    if algo in ("bandit", "bandit_train"):
        s = bandit_state(j, ctx["surplus"], ctx["queue_frac"])
        if algo == "bandit":
            return table[ci][s].astype(float)
        q, _, rng, eps = bandit
        greedy = PRICES[q[ci][s].argmax(1)]
        explore = PRICES[rng.integers(len(PRICES), size=DAYS)]
        return np.where(rng.random(DAYS) < eps, explore, greedy).astype(float)
    if algo in ("lookup", "adaptive", "ewma", "dac", "oracle"):
        # Expected-margin lookup over (TNERC slot, solar surplus, battery, queue).
        # lookup: average demand profile. adaptive / ewma / dac: profile x today's demand level as learned
        # so far (cumulative, EWMA, or the decay kernel). oracle: knows this step's true demand (upper bound).
        exp_d = ctx["actual"][cls] if algo == "oracle" else ctx["expected"][cls][j] * ctx.get("level", 1.0)
        best, best_val = np.full(DAYS, 13.0), np.full(DAYS, -1e18)
        mc = np.where(ctx["surplus"] > 0, EXPORT, np.where(ctx["soc_free"] > 0.5, 7.0, TARIFF[j] * TAX))
        for p in ctx.get("menu", PRICES):
            e = np.minimum(ctx["queue"] + exp_d * demand_factor(p, cls, ctx["slope"]), ctx["cap_share"])
            val = (p * (1 - FEES) - mc) * e
            better = val > best_val
            best, best_val = np.where(better, p, best), np.where(better, val, best_val)
        return best.astype(float)
    raise ValueError(algo)


# ---------- One year ----------
def simulate(design, w, cfg, bandit=None, table=None, trace_day=None):
    n_ac, n_dc, kwp, kwh = design
    algo, slope = cfg["algo"], cfg.get("slope", SLOPE)       # slope = how customers really respond
    belief = cfg.get("belief_slope", slope)                   # what the price controller assumes
    DAYS = w["pv1"].shape[0]                                  # a whole year, or a block of days
    months = w.get("months", MONTH_OF_DAY)
    grid_kw = cfg.get("grid_kw", 45.0)
    rules = cfg.get("rules", {"bingo", "maccready", "triangle"})
    export = 0.0 if cfg.get("export0") else cfg.get("export", EXPORT)
    p2w = cfg.get("p2w", P2W)                   # kW a two-wheeler actually draws
    auto = cfg.get("auto_share", 0.4)           # share of public energy from autos
    patience = cfg.get("patience", PATIENCE)
    floor = 0.2 * kwh if "bingo" in rules else 0.0
    clear = w.get("my", MONTH_YIELD)[months] * 1.2 * kwp * cfg.get("pv_derate", 1.0)
    score = np.ones(DAYS)
    if "orders" in rules and kwh:
        # Dimension-decomposition reserve: decompose tomorrow's forecast (x = 1 + forecast/clear sky).
        # Sunny outlook -> small reserve, sell the battery; gloomy outlook -> hold more for the evening.
        fc = w["pv1"].sum(1) * kwp * cfg.get("pv_derate", 1.0) * w["fc"]
        score = order_score(1 + np.clip(fc / np.maximum(clear, 1e-9), 0, 1.5))
        floor = (0.1 + 0.3 * score) * kwh
    p_bess = 0.5 * kwh
    pv = w["pv1"] * kwp * cfg.get("pv_derate", 1.0)
    base = w["base"]
    expected = cfg.get("expected") or {c: base[c].mean(0) for c in ("flex", "pub")}
    log = {k: np.zeros((DAYS, STEPS)) for k in ("arr_flex", "arr_pub", "p_flex", "p_pub", "grid_kw", "export_kw")} \
        if cfg.get("log") else None

    soc = np.full(DAYS, floor + 0.3 * (kwh - floor))
    q = {c: np.zeros(DAYS) for c in ("reg", "flex", "pub2", "pub3")}
    tot = {k: 0.0 for k in ("rev", "grid_cost", "export", "served", "wanted", "lost",
                            "reg_served", "reg_wanted", "pv_used", "pv_all", "dis", "unmet")}
    forecast = pv.sum(1) * w["fc"]
    cum_pv = np.zeros(DAYS)
    fc_cum = np.zeros(DAYS)
    evening_need = expected["pub"][T >= 16].sum() * 0.6
    ac_cap_h = n_ac * UTIL * DT                 # socket-hours per step
    cap_e = ac_cap_h * p2w + n_dc * DC_KW * DT
    trace = []
    menu = np.arange(8, cfg.get("price_max", 15) + 1)          # ₹/kWh menu for dynamic prices
    # Demand-level belief for the adaptive family. DAC uses Siddu's decay weights c_m^2
    # (m = 1..4 steps back, Σ c_m^2 = 1) as the memory kernel: 0.75, 0.19, 0.05, 0.01.
    hist = np.ones((DAYS, 4))
    seen = np.zeros(DAYS)
    cum_b, cum_e = np.zeros(DAYS), np.zeros(DAYS)
    ewma = np.ones(DAYS)
    kern = ORDER_C ** 2

    for j in range(STEPS):
        ok = w["grid_ok"][:, j]
        pv_j = pv[:, j]
        queue_all = q["flex"] + q["pub2"] + q["pub3"]
        ctx = dict(surplus=pv_j - 0.5 * cap_e, sun_frac=np.clip(pv_j / max(cap_e, 1e-6), 0, 1),
                   queue_frac=np.clip(queue_all / max(cap_e, 1e-6), 0, 1), soc_free=soc - floor,
                   expected=expected, slope=belief, menu=menu)
        if algo == "dac":
            wts = kern[None, :] * (np.arange(4)[None, :] < seen[:, None])
            ctx["level"] = np.where(seen > 0, (hist * wts).sum(1) / np.maximum(wts.sum(1), 1e-12), 1.0)
        elif algo == "adaptive":
            ctx["level"] = np.where(cum_e > 0, cum_b / np.maximum(cum_e, 1e-12), 1.0)
        elif algo == "ewma":
            ctx["level"] = ewma
        elif algo == "oracle":
            ctx["actual"] = {c: base[c][:, j] for c in ("flex", "pub")}
        price = {}
        for ci, cls in enumerate(("flex", "pub")):
            ctx["queue"] = q["flex"] if cls == "flex" else q["pub2"] + q["pub3"]
            ctx["cap_share"] = cap_e * (0.4 if cls == "flex" else 0.6)
            price[cls] = set_prices(algo, j, cls, ci, ctx, bandit, table)
        if algo not in ("static", "static_tiered") and "maccready" in rules:
            # MacCready throttle: when the queue outruns supply, raise price to slow arrivals
            press = ctx["queue_frac"] > 0.8
            price = {c: np.where(press, np.minimum(price[c] + 1.0, menu[-1]), price[c]) for c in price}

        if np.any(cfg.get("dither", False)):
            # ±₹1 on alternate steps: neighbouring 15-min slots see almost the same demand
            # (Shenzhen lag-1 autocorrelation 0.94), so the pair is a natural price experiment
            nudge = (1.0 if j % 2 == 0 else -1.0) * np.asarray(cfg["dither"], float)   # bool or per-day mask
            price = {c: np.clip(price[c] + nudge, menu[0], menu[-1]) for c in price}
        arr = {"reg": base["reg"][:, j],
               "flex": base["flex"][:, j] * demand_factor(price["flex"], "flex", slope)}
        pub = base["pub"][:, j] * demand_factor(price["pub"], "pub", slope)
        arr["pub2"], arr["pub3"] = (1 - auto) * pub, auto * pub
        if log is not None:
            log["arr_flex"][:, j], log["arr_pub"][:, j] = arr["flex"], pub
            log["p_flex"][:, j], log["p_pub"][:, j] = price["flex"], price["pub"]
        # observe: arrivals / price response = demand that came; compare with the average profile
        b_now = base["flex"][:, j] + base["pub"][:, j]
        e_now = expected["flex"][j] + expected["pub"][j]
        if e_now > 1e-9:
            r_now = b_now / e_now
            hist = np.concatenate([r_now[:, None], hist[:, :3]], 1)
            seen = np.minimum(seen + 1, 4)
            cum_b, cum_e = cum_b + b_now, cum_e + e_now
            ewma = 0.5 * r_now + 0.5 * ewma
        for c in q:
            q[c] += arr[c]
            tot["wanted"] += arr[c].sum()
        tot["reg_wanted"] += arr["reg"].sum()

        # charger limit: socket-hours on AC; autos use DC if present, else AC at 3 kW
        want = {"pub3": np.minimum(q["pub3"], n_dc * DC_KW * DT)}
        want["reg"] = np.minimum(q["reg"], ac_cap_h * p2w)
        hours_left = ac_cap_h - want["reg"] / p2w
        e3_ac = np.minimum(q["pub3"] - want["pub3"], hours_left * P3W_AC * 0.5)
        hours_left = hours_left - e3_ac / P3W_AC
        want["pub3"] = want["pub3"] + e3_ac
        two = q["pub2"] + q["flex"]
        share = np.where(two > 0, np.minimum(1, hours_left * p2w / np.maximum(two, 1e-9)), 0)
        want["pub2"], want["flex"] = q["pub2"] * share, q["flex"] * share
        load = sum(want.values())

        # supply: sun first, then battery (outside solar hours, or always without rules), then grid
        pv_used = np.minimum(pv_j, load)
        need = load - pv_used
        tod_aware = "triangle" in rules or "bingo" in rules
        # optional peak-slot import cap (transformer relief): battery and throttle cover the rest
        gk = cfg.get("grid_kw_peak", grid_kw) if SLOT[j] == 2 else grid_kw
        may_dis = (SLOT[j] != 0) | (~ok) | (not tod_aware) | (need > gk * DT)
        dis_floor = np.where(ok, floor, 0.0)    # bingo reserve is kept for outages
        dis = np.where(may_dis, np.minimum(need, np.minimum(p_bess * DT, np.maximum(soc - dis_floor, 0) * ETA)), 0)
        soc = soc - dis / ETA
        need = need - dis
        grid = np.where(ok, np.minimum(need, gk * DT), 0)
        unmet = need - grid
        # throttle: flexible users cut first, commuters last
        cut = unmet.copy()
        for c in ("flex", "pub2", "pub3", "reg"):
            take = np.minimum(want[c], cut)
            want[c] = want[c] - take
            cut = cut - take
        tot["unmet"] += unmet.sum()

        # surplus sun -> battery -> export; wind-triangle grid top-up before the evening peak
        surplus = pv_j - pv_used
        chg = np.minimum(surplus, np.minimum(p_bess * DT, (kwh - soc) / ETA))
        soc = soc + chg * ETA
        exported = surplus - chg
        topup = np.zeros(DAYS)
        cum_pv += pv_j
        fc_cum += forecast * SHAPE[j] * DT
        if "triangle" in rules and kwh > 0 and 13 <= T[j] < 16:
            corr = np.where(fc_cum > 0, cum_pv / np.maximum(fc_cum, 1e-9), 1)  # forecast drift so far
            rest = forecast * SHAPE[T > T[j]].sum() * DT * corr * 0.3
            target = np.minimum(evening_need * (0.5 + score), kwh - floor)
            gap = np.clip(target - (soc - floor) - rest, 0, None)
            room = np.minimum(np.minimum(p_bess * DT, (kwh - soc) / ETA), grid_kw * DT - grid)
            topup = np.where(ok, np.clip(np.minimum(gap / max(1, (16 - T[j]) / DT), room), 0, None), 0)
            soc = soc + topup * ETA

        for c in q:
            q[c] -= want[c]
        rev = (REG_PRICE * want["reg"] + price["flex"] * want["flex"]
               + price["pub"] * (want["pub2"] + want["pub3"])) * (1 - FEES)
        cost = (grid + topup) * TARIFF[j] * TAX
        if bandit is not None:
            qtab, ntab, _, _ = bandit
            s = bandit_state(j, ctx["surplus"], ctx["queue_frac"])
            for ci, cls in enumerate(("flex", "pub")):
                e = want["flex"] if cls == "flex" else want["pub2"] + want["pub3"]
                r = (price[cls] * (1 - FEES) - np.where(surplus > 0, export, TARIFF[j] * TAX)) * e
                a = np.searchsorted(PRICES, price[cls])
                np.add.at(ntab[ci], (s, a), 1)
                np.add.at(qtab[ci], (s, a), (r - qtab[ci][s, a]) / np.maximum(ntab[ci][s, a], 1))
        # walk-ins leave if kept waiting; commuters leave at 17:30
        for c in ("flex", "pub2", "pub3"):
            gone = q[c] * (1 - np.exp(-DT / patience))
            q[c] -= gone
            tot["lost"] += gone.sum()
        if abs(T[j] - 17.5) < 1e-9:
            tot["lost"] += q["reg"].sum()
            q["reg"][:] = 0
        if log is not None:
            log["grid_kw"][:, j], log["export_kw"][:, j] = (grid + topup) / DT, exported / DT
        tot["rev"] += rev.sum()
        tot["grid_cost"] += cost.sum()
        tot["export"] += exported.sum() * export
        tot["served"] += sum(v.sum() for v in want.values())
        tot["reg_served"] += want["reg"].sum()
        tot["pv_used"] += pv_used.sum()
        tot["pv_all"] += pv_j.sum()
        tot["dis"] += dis.sum()
        if trace_day is not None:
            d = trace_day
            trace.append([float(T[j]), pv_j[d], pv_used[d], dis[d], grid[d] + topup[d], chg[d],
                          sum(v[d] for v in want.values()), soc[d], price["pub"][d], price["flex"][d]])
    tot["lost"] += sum(v.sum() for v in q.values())
    tot["trace"] = trace
    tot["soc_end"] = soc
    if log is not None:
        tot["log"] = log
    return tot


def stage1(design):
    n_ac, n_dc, kwp, kwh = design
    return (max(4, n_ac // 2), n_dc, 5 * round(kwp / 10), kwh)   # battery on day 1, half the rest


def finance(design, tot, cfg, capex_late=0.0, tot_late=None):
    n_ac, n_dc, kwp, kwh = design
    c_bess = cfg.get("c_bess", C_BESS)
    capex = (n_ac * C_AC + n_dc * C_DC + kwp * C_PV + kwh * c_bess + C_FIXED) * cfg.get("capex_x", 1.0)
    capex -= cfg.get("subsidy", 0.0) * (n_ac * C_AC + n_dc * C_DC + kwp * C_PV)
    grid_kw = cfg.get("grid_kw", 45.0)
    opex = OM * capex + SOFTWARE + FIXED * grid_kw * 12
    margin = tot["rev"] + tot["export"] - tot["grid_cost"] * cfg.get("tariff_x", 1.0) + cfg.get("lease", 0.0)
    rate = cfg.get("rate", RATE)
    cash = np.array([margin * 0.995 ** y - opex for y in range(YEARS)])
    if tot_late is not None:                    # stage 2 bought at the end of year 1
        m2 = tot_late["rev"] + tot_late["export"] - tot_late["grid_cost"] * cfg.get("tariff_x", 1.0) + cfg.get("lease", 0.0)
        opex2 = opex + OM * capex_late
        cash[1:] = [m2 * 0.995 ** y - opex2 for y in range(1, YEARS)]
        cash[0] -= capex_late
    if kwh:
        cash[9] -= 0.5 * kwh * c_bess          # battery replacement in year 10
    disc = cash / (1 + rate) ** np.arange(1, YEARS + 1)

    def payback(flows):
        cum = -capex + np.cumsum(flows)
        hit = np.flatnonzero(cum >= 0)
        if not len(hit):
            return None
        y = hit[0]
        prev = cum[y - 1] if y else -capex
        return round(float(y + (-prev) / flows[y]), 2)

    return dict(capex=round(capex), cash1=round(cash[0]), simple=payback(cash), disc=payback(disc),
                npv=round(float(disc.sum() - capex)),
                served=round(tot["served"] / max(tot["wanted"], 1e-9), 3),
                reg_served=round(tot["reg_served"] / max(tot["reg_wanted"], 1e-9), 3),
                kwh_sold=round(tot["served"]), solar_share=round(tot["pv_used"] / max(tot["served"], 1e-9), 3),
                self_use=round(tot["pv_used"] / max(tot["pv_all"], 1e-9), 3),
                bess_kwh=round(tot["dis"]), price=round(tot["rev"] / max(tot["served"], 1e-9) / (1 - FEES), 2),
                rev=round(tot["rev"]), grid_cost=round(tot["grid_cost"]), opex=round(opex))


# ---------- Four base models ----------
MODELS = {
    "M1 Dynamic tariff": dict(algo="lookup"),
    "M2 Static tariff": dict(algo="static", rules={"bingo"}),
    "M3 Busy area, weak grid": dict(algo="lookup", grid_kw=15.0, world=dict(demand=1.6)),
    "M4 Uncertain customers": dict(algo="lookup", world=dict(demand=0.8, sigma=0.6, zero_days=0.1)),
    # Built after the first stress round: staged build, 20 kW sanction, swap-kiosk lease
    "M5 Robust staged hub": dict(algo="lookup", grid_kw=20.0, lease=48_000, staged=True),
}
ALGOS = ["static", "static_tiered", "tod_mirror", "scarcity", "orders", "bandit", "lookup"]
GRID = dict(ac=[4, 6, 8, 10, 12, 16, 20, 24], dc=[0, 1], pv=[0, 10, 15, 20, 25, 30, 40], bess=[0, 10, 15, 25, 35, 50])
TEAM = (8, 1, 20, 25)                           # Chandini's recommended design


def capex_of(d):
    return d[0] * C_AC + d[1] * C_DC + d[2] * C_PV + d[3] * C_BESS


def staged_year(design, w, cfg):
    """Year 1 on the stage-1 kit; expand at year end only if sockets were >35% used."""
    s1 = stage1(design)
    tot1 = simulate(s1, w, cfg)
    cap_kwh = s1[0] * P2W * UTIL * 17 * DAYS
    if tot1["served"] / cap_kwh > 0.35 and s1 != tuple(design):
        late = (capex_of(design) - capex_of(s1)) * cfg.get("capex_x", 1.0)
        return finance(s1, tot1, cfg, capex_late=late, tot_late=simulate(tuple(design), w, cfg)) | {"expanded": True}
    return finance(s1, tot1, cfg) | {"expanded": False}


def run(design, cfg, seed=1, wkw=None, trace_day=None):
    w = world(seed=seed, **{**cfg.get("world", {}), **(wkw or {})})
    if cfg.get("staged") and trace_day is None:
        return staged_year(design, w, cfg)
    table = train_bandit(design, cfg) if cfg["algo"] == "bandit" else None
    tot = simulate(design, w, cfg, table=table, trace_day=trace_day)
    out = finance(design, tot, cfg)
    if trace_day is not None:
        out["trace"] = tot["trace"]
    return out


def feasible(design, cfg):
    n_ac, n_dc, kwp, kwh = design
    # Net-metering cap: solar no larger than sanctioned load. Sockets may exceed it:
    # the controller (dynamic load management) never draws more than grid_kw.
    return kwp <= cfg.get("grid_kw", 45.0)


def _search(args):
    name, design = args
    return name, design, run(design, MODELS[name])


def ok(r):
    return r["served"] >= 0.9 and r["reg_served"] >= 0.95


def key(r):
    return (r["disc"] if r["disc"] is not None else 99, -r["npv"])


# ---------- 24 stress tests ----------
STRESS = {
    "01 Base case": {},
    "02 Monsoon year (-25% sun)": dict(world=dict(sun=0.75)),
    "03 Gloomy: 30% of days overcast": dict(world=dict(gloomy=0.3)),
    "04 Zero solar (panels down)": dict(pv_derate=0.0),
    "05 Fewer customers (-20%)": dict(world=dict(demand=0.8)),
    "06 Half the customers (-50%)": dict(world=dict(demand=0.5)),
    "07 No customers for 60 days": dict(world=dict(dead_days=60)),
    "08 No customers at all": dict(world=dict(demand=0.0)),
    "09 Busier (+30% customers)": dict(world=dict(demand=1.3)),
    "10 Evening outage 2 h daily (18-20)": dict(world=dict(outage_h=2, outage_start=18)),
    "11 Random outage 4 h daily": dict(world=dict(outage_h=4)),
    "12 Weak grid: 20 kW only": dict(grid_kw=20.0),
    "13 Weak grid + 3 h outages": dict(grid_kw=20.0, world=dict(outage_h=3)),
    "14 Battery aged to 60%": dict(bess_x=0.6),
    "15 Battery failed": dict(bess_x=0.0),
    "16 Grid tariff +20%": dict(tariff_x=1.2),
    "17 No export credit": dict(export0=True),
    "18 Price-sensitive (16%/₹)": dict(slope=0.16),
    "19 Competitor: walk-ins -40%": dict(world=dict(pub=0.6, flex=0.8)),
    "20 Delivery fleet lost (public -60%)": dict(world=dict(pub=0.4)),
    "21 Semester break: no day users 4 months": dict(world=dict(flex_days=220)),
    "22 Heatwave: PV -10%, demand +10%": dict(pv_derate=0.9, world=dict(demand=1.1)),
    "23 Capex +25%": dict(capex_x=1.25),
    "24 Wild demand swings (sigma 0.8)": dict(world=dict(sigma=0.8)),
}


def stress_cfg(base, s):
    cfg = {**base, **{k: v for k, v in s.items() if k != "world"}}
    cfg["world"] = {**base.get("world", {}), **s.get("world", {})}
    for k in ("demand",):
        if k in base.get("world", {}) and k in s.get("world", {}):
            cfg["world"][k] = base["world"][k] * s["world"][k]
    if "grid_kw" in s and "grid_kw" in base:
        cfg["grid_kw"] = min(s["grid_kw"], base["grid_kw"])
    return cfg


def _stress(args):
    name, design, sname = args
    cfg = stress_cfg(MODELS[name], STRESS[sname])
    d = list(design)
    d[3] = d[3] * cfg.get("bess_x", 1.0)
    w = world(seed=7, **cfg["world"])
    if cfg.get("staged"):
        r = staged_year(tuple(d), w, cfg)
    else:
        table = train_bandit(tuple(d), cfg) if cfg["algo"] == "bandit" else None
        tot = simulate(tuple(d), w, cfg, table=table)
        r = finance(design, tot, cfg)           # you still paid for the battery that failed
    r["pass"] = bool(r["simple"] is not None and r["simple"] <= 7 and r["disc"] is not None
                     and r["disc"] <= 10 and r["served"] >= 0.85)
    return name, tuple(design), sname, r


def _algo(args):
    algo, design, rules, seed = args
    cfg = {"algo": algo}
    if rules is not None:
        cfg["rules"] = set(rules)
    return algo, rules, seed, dict(design=design, **run(design, cfg, seed=seed))


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [clean(v) for v in x]
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 4)
    return x


def main():
    OUT.mkdir(exist_ok=True)
    designs = list(product(*GRID.values()))
    with Pool() as pool:
        # 1. Size search per model
        jobs = [(m, d) for m in MODELS for d in designs if feasible(d, MODELS[m])]
        found = pool.map(_search, jobs, chunksize=8)
        best, best_batt, best_npv, curve = {}, {}, {}, {}
        for m in MODELS:
            allr = [(d, r) for mm, d, r in found if mm == m]
            rows = [x for x in allr if ok(x[1])]
            if not rows:                        # nothing meets service: keep the best-served designs
                top = max(r["served"] for _, r in allr)
                rows = [x for x in allr if x[1]["served"] >= top - 0.03]
            rows.sort(key=lambda x: key(x[1]))
            solar_batt = [x for x in rows if x[0][2] >= 10 and x[0][3] >= 15]
            best_npv[m] = {"design": max(solar_batt, key=lambda x: x[1]["npv"])[0],
                           **max(solar_batt, key=lambda x: x[1]["npv"])[1]}
            best[m] = {"design": rows[0][0], **rows[0][1]}
            withb = solar_batt
            best_batt[m] = {"design": withb[0][0], **withb[0][1]}
            curve[m] = {b: {"design": c[0][0], **c[0][1]} for b in GRID["bess"]
                        if (c := [x for x in rows if x[0][3] == b])}
            print(f"{m}: best {best[m]['design']} disc {best[m]['disc']} simple {best[m]['simple']}"
                  f" | solar+battery {best_batt[m]['design']} disc {best_batt[m]['disc']} served {best_batt[m]['served']}"
                  f" | max NPV {best_npv[m]['design']} disc {best_npv[m]['disc']} npv {best_npv[m]['npv']}", flush=True)
        # 2. Algorithms and rule ablation on the team design, 5 years of weather/demand each
        m1 = best_batt["M1 Dynamic tariff"]["design"]
        ajobs = [(a, dsg, None, s) for a in ALGOS for s in range(1, 6) for dsg in (TEAM, m1)]
        rule_sets = [(), ("bingo",), ("bingo", "maccready"), ("bingo", "triangle"),
                     ("bingo", "maccready", "triangle"), ("orders", "maccready", "triangle")]
        ajobs += [("lookup", dsg, r, s) for r in rule_sets for s in range(1, 6) for dsg in (TEAM, m1)]
        algo_rows = pool.map(_algo, ajobs)
        # 3. Stress tests on each model's battery design, plus the team design
        sjobs = [(m, best_batt[m]["design"], s) for m in MODELS for s in STRESS]
        sjobs += [("M1 Dynamic tariff", TEAM, s) for s in STRESS]
        stress_rows = pool.map(_stress, sjobs)
    # Reserve face-off: fixed 20% (bingo) vs dimension-decomposition reserve, on the M1 battery design
    reserve = []
    for sname in ("01 Base case", "03 Gloomy: 30% of days overcast", "02 Monsoon year (-25% sun)",
                  "10 Evening outage 2 h daily (18-20)", "11 Random outage 4 h daily", "13 Weak grid + 3 h outages"):
        for lab, rules in (("Fixed 20% reserve", {"bingo", "maccready", "triangle"}),
                           ("Dimension-decomposition reserve", {"orders", "maccready", "triangle"})):
            cfg = stress_cfg({**MODELS["M1 Dynamic tariff"], "rules": rules}, STRESS[sname])
            vals = [finance(m1, simulate(m1, world(seed=sd, **cfg["world"]), cfg), cfg) for sd in range(1, 6)]
            reserve.append(dict(scenario=sname, rule=lab, cash1=float(np.median([v["cash1"] for v in vals])),
                                disc=float(np.median([v["disc"] or 99 for v in vals])),
                                served=float(np.median([v["served"] for v in vals]))))
    team = run(TEAM, MODELS["M1 Dynamic tariff"])
    team_static = run(TEAM, MODELS["M2 Static tariff"])
    traces = {lab: run(m1, MODELS["M1 Dynamic tariff"], trace_day=d)["trace"]
              for lab, d in (("Sunny March day", 75), ("Cloudy November day", 318))}
    out = dict(best=best, best_with_battery=best_batt, best_npv=best_npv, battery_curve=curve, team_design=TEAM,
               team_dynamic=team, team_static=team_static, reserve=reserve,
               algorithms=[dict(algo=a, rules=r, seed=s, **x) for a, r, s, x in algo_rows],
               stress=[dict(model=m, design=d, scenario=s, **r) for m, d, s, r in stress_rows],
               traces=traces,
               assumptions=dict(month_yield=MONTH_YIELD.round(2).tolist(), tariff=[6.5, 8.1, 9.75],
                                tax=TAX, fixed=FIXED, export=EXPORT, daily=DAILY, ref=REF, slope=SLOPE,
                                capex=dict(ac=C_AC, dc=C_DC, pv=C_PV, bess=C_BESS, fixed=C_FIXED),
                                rate=RATE, years=YEARS))
    (OUT / "tn_results.json").write_text(json.dumps(clean(out), indent=1))
    print("team design dynamic:", {k: team[k] for k in ("capex", "cash1", "simple", "disc", "served", "kwh_sold", "price")})
    print("team design static:", {k: team_static[k] for k in ("capex", "cash1", "simple", "disc", "served", "kwh_sold", "price")})


if __name__ == "__main__":
    main()
