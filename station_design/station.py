"""Minimum-payback EV charging station design for Indian conditions.

Searches every combination of
  * vehicle mix   - share of two-wheelers (2W), three-wheelers (3W) and cars,
  * daily volume  - vehicles arriving per weekday,
  * design        - LEV points (3.3 kW AC, for 2W/3W), car AC points (7.4 kW),
                    DC fast chargers (30 kW), solar kWp, battery kWh,
  * operation     - first-come, solar-following, or an agent that picks one
                    of those two each morning from the weather forecast,
and reports the design with the shortest discounted payback that still serves
employees and walk-in customers well.

Customers: employees (park all day, pay ₹6/kWh), walk-in public 2W and car
drivers (short stays, higher prices) and 3W (e-auto/e-rickshaw) drivers.

ALL NUMBERS ARE ASSUMPTIONS for screening; see README.md for sources and the
inputs to replace with measured data. Run: python station.py
"""
import heapq
import json
import math
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT.parent / "paper1_workplace_charging" / "sim"))
from wind_algorithms import CONV_MONTH, K_MONTH  # noqa: E402  Coimbatore-like monthly clearness

import agents  # noqa: E402

# ---------------- time and solar ----------------
DT = 0.25
STEPS = 96
T = np.arange(STEPS) * DT
PV_SHAPE = 0.78 * np.maximum(0, np.sin(np.pi * (T - 6) / 12))  # kW per kWp, clear-sky
PEAK = (T >= 18) & (T < 22)                                     # evening peak hours

# ---------------- vehicles and customers (assumed) ----------------
EMP_SHARE = {"2w": 0.6, "car": 0.6, "3w": 0.0}  # share of arrivals that are employees
P_LEV = {"2w": 0.75, "3w": 2.5}                 # kW drawn on a 3.3 kW LEV point
P_AC, P_DC = 7.2, 30.0                          # kW drawn by a car
NEED = {("2w", "emp"): (1.2, 1.8), ("2w", "pub"): (1.0, 2.5), ("3w", "pub"): (4.0, 7.0),
        ("car", "emp"): (8.0, 12.0), ("car", "pub"): (10.0, 20.0)}  # kWh per visit
PRICE = {"emp": 6.0, ("2w", "pub"): 12.0, ("3w", "pub"): 10.0, "ac_pub": 14.0, "dc": 20.0}
GRACE = {"emp": 0.5, "pub": 0.1}                # h a vehicle stays plugged after it is full
SOLAR_START = 10.5                              # solar-following start for parked vehicles
WEEKEND_PUBLIC = 0.8                            # public demand on weekends vs weekdays

# ---------------- money (assumed, ₹) ----------------
CAPEX = {"lev": 15_000, "ac": 50_000, "dc": 9_00_000, "pv": 42_000, "bat": 22_000, "site": 50_000}
OPEX = {"lev": 800, "ac": 2_500, "dc": 50_000, "pv": 600, "bat": 0.015, "software": 12_000}
GRID, PEAK_MULT, EXPORT = 8.0, 1.25, 3.3        # ₹/kWh import, evening uplift, export credit
DEMAND_CHARGE = 150                             # ₹/kW/month on the high grid draw
FEES = 0.02                                     # payment-gateway share of revenue
RATE, YEARS = 0.09, 15
BAT_ETA = 0.95                                  # one-way battery efficiency

# ---------------- design space ----------------
LEV_GRID = [0, 4, 8, 12, 16, 24, 32, 48, 64, 96]
AC_GRID = [0, 2, 4, 6, 8, 12, 16]
DC_GRID = [0, 1, 2, 3]
PV_GRID = [0, 20, 40, 60, 100, 150, 200, 300]
BAT_GRID = [0, 30, 60]
POLICIES = ["no_agent", "agent_queue", "agent_queue_solar"]
KW = {"lev": 3.3, "ac": 7.4, "dc": 30.0}       # rated kW, sets sanctioned load and the solar cap
SERVICE = {"emp_energy": 0.90, "public_turned_away": 0.10}

MIXES = {"Workplace today": (0.85, 0.00, 0.15), "India EV sales 2025": (0.57, 0.35, 0.08),
         "Urban public hub": (0.50, 0.30, 0.20), "Two-wheeler city": (0.80, 0.15, 0.05),
         "Car-heavy 2030": (0.45, 0.15, 0.40)}
VOLUMES = [60, 120, 240]


def make_weather(seed=42):
    """Daily clearness k[day, step] over 24 h (same model as the Paper 1 simulator)."""
    rng = np.random.default_rng(seed)
    k = np.zeros((365, STEPS))
    for d in range(365):
        m = min(11, d * 12 // 365)
        prof = np.full(STEPS, np.clip(rng.normal(K_MONTH[m], 0.12), 0.15, 0.95))
        if rng.random() < CONV_MONTH[m]:
            onset, depth = rng.uniform(11.5, 15), rng.uniform(0.4, 0.85)
            prof *= 1 - depth / (1 + np.exp(-(T - onset) / 0.5))
        k[d] = np.clip(prof + np.convolve(rng.normal(0, 0.03, STEPS), np.ones(6) / 6, "same"), 0.05, 1)
    return k


WEATHER = make_weather()
_rng = np.random.default_rng(3)
WEEKDAYS = np.sort(_rng.choice([d for d in range(365) if d % 7 < 5], 28, replace=False))
WEEKENDS = np.sort(_rng.choice([d for d in range(365) if d % 7 >= 5], 12, replace=False))
DAYS = np.r_[WEEKDAYS, WEEKENDS]
WEIGHT = np.r_[np.full(28, 261 / 28), np.full(12, 104 / 12)]   # days per year each sample stands for
IS_WEEKEND = np.r_[np.zeros(28, bool), np.ones(12, bool)]
# Forecast seen by the operator each morning: true mean clearness plus error.
FORECAST = np.clip(WEATHER[DAYS][:, 24:72].mean(1)
                   + np.random.default_rng(11).normal(0, 0.12, len(DAYS)), 0, 1)


def vehicles(mix, volume, i):
    """Arrivals for sample day i. Same random draws for every mix (common random numbers)."""
    rng = np.random.default_rng((int(DAYS[i]), volume))
    n = rng.poisson(volume)
    u = rng.random((n, 8))
    cum = np.cumsum(mix)
    out = []
    for r in u:
        typ = "2w" if r[0] < cum[0] else "3w" if r[0] < cum[1] else "car"
        role = "emp" if r[1] < EMP_SHARE[typ] else "pub"
        if IS_WEEKEND[i] and (role == "emp" or r[2] > WEEKEND_PUBLIC):
            continue
        z = math.sqrt(-2 * math.log(max(r[3], 1e-9))) * math.cos(2 * math.pi * r[4])  # N(0,1)
        if role == "emp":
            arr, dep = min(max(9.25 + 0.35 * z, 7.5), 11), 17.75 + 0.8 * (r[5] - 0.5)
            # Parked all day: the agent queues the vehicle and plugs it in when a socket frees up,
            # as long as there is still time to finish before the employee leaves.
            p = P_LEV["2w"] if typ == "2w" else P_AC
            lo, hi = NEED[(typ, role)]
            pat = max(0.5, dep - arr - hi / p)
        elif typ == "3w":
            arr = 13.5 + 1.3 * z if r[6] < 0.7 else 7.5 + 0.7 * z
            dep, pat = arr + 1.5 + 1.5 * r[5], 0.33
        else:
            arr = 12.5 + 1.5 * z if r[6] < 0.5 else 18.5 + 1.2 * z
            dep, pat = arr + (0.75 + 0.75 * r[5] if typ == "2w" else 0.5 + 1.5 * r[5]), 0.17
        arr = min(max(arr, 6.0), 22.0)
        lo, hi = NEED[(typ, role)]
        out.append((arr, min(dep, 23.9), lo + (hi - lo) * r[7], typ, role, pat))
    out.sort()
    return out


def _add(load, start, end, p):
    i0, i1 = int(start / DT), min(int(math.ceil(end / DT)), STEPS)
    for j in range(i0, i1):
        load[j] += p * (min(end, (j + 1) * DT) - max(start, j * DT)) / DT


def _plug(v, free, p, solar, managed=True):
    """Charge vehicle v on a point free at time `free`. Returns (kWh, release time, start, end).

    managed=False: nobody tells employees their vehicle is full, so it stays plugged until they leave.
    """
    arr, dep, need, typ, role, _ = v
    plug = max(arr, free)
    start = plug
    if solar and role == "emp":
        start = min(max(plug, SOLAR_START), max(plug, dep - need / p))
    e = min(need, p * max(0.0, dep - start))
    end = start + e / p
    release = end + GRACE[role] if managed or role == "pub" else dep
    return e, release, start, end


def serve(vs, pools, solar, managed=True):
    """Queue simulation. pools: list of (name, sockets). Returns stats per pool combination."""
    res = {"load": np.zeros(STEPS), "rev": 0.0, "emp_req": 0.0, "emp_del": 0.0,
           "pub_n": 0, "pub_away": 0, "served": 0}
    heaps = {name: [0.0] * n for name, n in pools}
    for v in vs:
        arr, dep, need, typ, role, pat = v
        if role == "emp" and not managed:
            pat = 0.75                    # no virtual queue: give up if no socket within 45 min
        if role == "emp":
            res["emp_req"] += need
        else:
            res["pub_n"] += 1
        if typ == "car":
            order = ["dc", "ac"] if role == "pub" else ["ac", "dc"]
        else:
            order = ["lev"]
        done = False
        for name in order:
            h = heaps.get(name)
            if not h or h[0] > arr + pat:
                continue
            p = P_LEV[typ] if name == "lev" else P_AC if name == "ac" else P_DC
            e, release, start, end = _plug(v, heapq.heappop(h), p, solar and name != "dc", managed)
            heapq.heappush(h, release if e > 0 else arr)
            if e <= 0:
                continue
            _add(res["load"], start, end, p)
            price = (PRICE["emp"] if role == "emp" else PRICE["dc"] if name == "dc"
                     else PRICE["ac_pub"] if name == "ac" else PRICE[(typ, role)])
            res["rev"] += e * price
            res["served"] += 1
            if role == "emp":
                res["emp_del"] += e
            done = True
            break
        if not done and role == "pub":
            res["pub_away"] += 1
    return res


def service_tables(args):
    """All queue results for one scenario: keyed by (mode, day, pool size)."""
    mix, volume = args
    lev, car = {}, {}
    for i in range(len(DAYS)):
        vs = vehicles(mix, volume, i)
        two = [v for v in vs if v[3] != "car"]
        cars = [v for v in vs if v[3] == "car"]
        for m, solar, managed in (("no_agent", False, False), ("first_come", False, True),
                                  ("solar_follow", True, True)):
            for n in LEV_GRID:
                lev[m, i, n] = serve(two, [("lev", n)], solar, managed)
            for a in AC_GRID:
                for d in DC_GRID:
                    car[m, i, a, d] = serve(cars, [("ac", a), ("dc", d)], solar, managed)
    return lev, car


def finance(capex, annual, bat_capex):
    """Discounted and simple payback (years), and 15-year NPV."""
    flows = np.full(YEARS, annual, float)
    flows[9] -= 0.5 * bat_capex                    # battery replacement in year 10
    disc = flows / (1 + RATE) ** np.arange(1, YEARS + 1)
    cum = -capex + np.cumsum(disc)
    npv = cum[-1]
    pay = np.inf
    if (cum >= 0).any():
        y = int(np.argmax(cum >= 0))
        prev = -capex if y == 0 else cum[y - 1]
        pay = y + (-prev) / disc[y]
    simple = capex / annual if annual > 0 else np.inf
    return pay, simple, npv


def dispatch(load, pv, bat):
    """Daily energy flows. load (D,96); pv (P,D,96). Returns grid (P,D,96), export (P,D,96)."""
    if bat == 0:
        net = load[None] - pv
        return np.maximum(net, 0), np.maximum(-net, 0)
    soc = np.full(pv.shape[:2], 0.2 * bat)
    grid, exp = np.zeros_like(pv), np.zeros_like(pv)
    for t in range(STEPS):
        net = load[None, :, t] - pv[:, :, t]
        charge = np.minimum(np.maximum(-net, 0) * DT * BAT_ETA, bat - soc)
        dis = np.minimum(np.maximum(net, 0) * DT / BAT_ETA, soc - 0.1 * bat).clip(0)
        soc += charge - dis
        grid[:, :, t] = np.maximum(net, 0) - dis * BAT_ETA / DT
        exp[:, :, t] = np.maximum(-net, 0) - charge / BAT_ETA / DT
    return grid, exp


def evaluate(scenario, tables):
    """Score every design for one scenario. Returns a list of result dicts."""
    lev, car = tables
    D = len(DAYS)
    pv_unit = PV_SHAPE[None] * WEATHER[DAYS]                      # (D,96) per kWp
    pv = np.array(PV_GRID, float)[:, None, None] * pv_unit[None]  # (P,D,96)
    price_t = np.where(PEAK, GRID * PEAK_MULT, GRID)
    modes = {"no_agent": ["no_agent"] * D, "agent_queue": ["first_come"] * D,
             "agent_queue_solar": [agents.operator_offline(f) for f in FORECAST]}
    rows = []
    for nl in LEV_GRID:
        for na in AC_GRID:
            for nd in DC_GRID:
                if nl + na + nd == 0:
                    continue
                for pol, ms in modes.items():
                    day = [(lev[m, i, nl], car[m, i, na, nd]) for i, m in enumerate(ms)]
                    load = np.array([a["load"] + b["load"] for a, b in day])
                    rev = np.array([a["rev"] + b["rev"] for a, b in day])
                    w = WEIGHT
                    emp_req = sum(w[i] * (a["emp_req"] + b["emp_req"]) for i, (a, b) in enumerate(day))
                    emp_del = sum(w[i] * (a["emp_del"] + b["emp_del"]) for i, (a, b) in enumerate(day))
                    pub_n = sum(w[i] * (a["pub_n"] + b["pub_n"]) for i, (a, b) in enumerate(day))
                    away = sum(w[i] * (a["pub_away"] + b["pub_away"]) for i, (a, b) in enumerate(day))
                    served = sum(w[i] * (a["served"] + b["served"]) for i, (a, b) in enumerate(day))
                    kwh = (load.sum(1) * DT) @ w
                    charger_capex = CAPEX["lev"] * nl + CAPEX["ac"] * na + CAPEX["dc"] * nd + CAPEX["site"]
                    charger_opex = OPEX["lev"] * nl + OPEX["ac"] * na + OPEX["dc"] * nd + OPEX["software"]
                    for b in BAT_GRID:
                        grid, exp = dispatch(load, pv, b)
                        energy = (grid * price_t).sum(2) * DT - exp.sum(2) * DT * EXPORT   # (P,D)
                        peak = np.percentile(grid.max(2), 90, axis=1)                        # (P,)
                        solar_kwh = ((load[None] - grid).clip(0).sum(2) * DT) @ w
                        for p, kwp in enumerate(PV_GRID):
                            if kwp > KW["lev"] * nl + KW["ac"] * na + KW["dc"] * nd:
                                continue          # rooftop solar capped at sanctioned load
                            annual = ((rev - energy[p]) @ w - FEES * (rev @ w) - DEMAND_CHARGE * 12 * peak[p]
                                      - charger_opex - OPEX["pv"] * kwp - OPEX["bat"] * CAPEX["bat"] * b)
                            capex = charger_capex + CAPEX["pv"] * kwp + CAPEX["bat"] * b
                            pay, simple, npv = finance(capex, annual, CAPEX["bat"] * b)
                            rows.append(dict(
                                scenario=scenario, lev=nl, ac=na, dc=nd, pv_kwp=kwp, battery_kwh=b,
                                policy=pol, capex=round(capex), annual_cash=round(annual),
                                payback=round(pay, 2), simple_payback=round(simple, 2), npv=round(npv),
                                emp_energy=round(emp_del / emp_req, 3) if emp_req else 1.0,
                                public_turned_away=round(away / pub_n, 3) if pub_n else 0.0,
                                served_per_day=round(served / 365, 1), kwh_per_year=round(kwh),
                                solar_share=round(solar_kwh[p] / kwh, 3) if kwh else 0.0))
    return rows


def ok(r):
    return r["emp_energy"] >= SERVICE["emp_energy"] and r["public_turned_away"] <= SERVICE["public_turned_away"]


def best(rows):
    """Shortest payback among designs meeting service (ties and >15 y broken by NPV)."""
    good = [r for r in rows if ok(r)]
    return min(good, key=lambda r: (r["payback"], -r["npv"])) if good else None


def run_scenario(args):
    name, mix, volume = args
    rows = evaluate(name, service_tables((mix, volume)))
    return name, mix, volume, rows


def main():
    jobs = [(f"{m} | {v}/day", MIXES[m], v) for m in MIXES for v in VOLUMES]
    simplex = [(round(a / 10, 1), round(b / 10, 1), round((10 - a - b) / 10, 1))
               for a in range(11) for b in range(11 - a)]
    jobs += [(f"mix {a:.1f}/{b:.1f}/{c:.1f} | 120/day", (a, b, c), 120) for a, b, c in simplex]
    with Pool() as pool:
        results = pool.map(run_scenario, jobs)

    import pandas as pd   # every design of the named scenarios, for charts and checks
    pd.DataFrame([r for name, _, _, rows in results if not name.startswith("mix ") for r in rows]
                 ).to_csv(OUT / "all_designs.csv.gz", index=False)

    summary, sweep, policy_cmp, top = [], [], [], {}
    for name, mix, volume, rows in results:
        b = best(rows)
        rec = dict(scenario=name, mix_2w_3w_car=mix, vehicles_per_day=volume, best=b,
                   designs_tested=len(rows), designs_meeting_service=sum(map(ok, rows)))
        (sweep if name.startswith("mix ") else summary).append(rec)
        if name.startswith("mix "):
            continue
        top[name] = sorted([r for r in rows if ok(r)],
                           key=lambda r: (r["payback"], -r["npv"]))[:10]
        if b:   # same hardware, three ways of operating it
            same = [r for r in rows if all(r[k] == b[k] for k in ("lev", "ac", "dc", "pv_kwp", "battery_kwh"))]
            policy_cmp.append({"scenario": name, **{r["policy"]: r for r in same}})
    def clean(x):
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return [clean(v) for v in x]
        if isinstance(x, np.integer):
            return int(x)
        if isinstance(x, (float, np.floating)):
            return None if not math.isfinite(x) else float(x)
        return x

    summary, sweep, policy_cmp, top = clean(summary), clean(sweep), clean(policy_cmp), clean(top)
    json.dump(dict(summary=summary, policy_comparison=policy_cmp, top10=top,
                   assumptions=dict(price=dict((str(k), v) for k, v in PRICE.items()), capex=CAPEX,
                                    opex=OPEX, grid=GRID, export=EXPORT, service=SERVICE)),
              open(OUT / "best_designs.json", "w"), indent=1)
    json.dump(sweep, open(OUT / "mix_sweep.json", "w"), indent=1)
    for s in summary:
        b = s["best"]
        print(f"{s['scenario']:<34}", "no design meets service" if not b else
              f"LEV {b['lev']:>2} AC {b['ac']:>2} DC {b['dc']} PV {b['pv_kwp']:>3} B {b['battery_kwh']:>2} "
              f"{b['policy']:<12} payback {b['payback'] or '>15':>5} y (simple {b['simple_payback']}) "
              f"NPV ₹{b['npv']:>10,} served {b['served_per_day']}")


if __name__ == "__main__":
    main()
