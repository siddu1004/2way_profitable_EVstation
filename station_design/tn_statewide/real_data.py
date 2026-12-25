"""Real-data calibration for the TN hub study (desk-work fixes).

Sources (downloaded on first run into data/raw/, which is not committed):
  1. NASA POWER climatology (satellite-measured irradiance), 4 TN cities.
       https://power.larc.nasa.gov  (PVGIS was offline until 4 Jan 2027)
  2. ST-EVCDP: 18,061 public chargers in Shenzhen, 30 days at 5 min, with prices;
       57 zones on time-of-use prices. github.com/IntelligentSystemsLab/ST-EVCDP
       (Qu et al., Sustainable Cities and Society, 2024). Used for the shape of
       public demand over the day, day-to-day spread and price response.
  3. India EV charging dataset, 30,601 stations from 12 sources (Dec 2026),
       github.com/reclaimchennai/india-ev-charging-dataset. Used for what TN
       public chargers actually charge per kWh and their AC/DC mix.
  4. TNERC Tariff Order No. 6 of 2025 (from 1 Jul 2025): EV charging ToD rates
       ₹6.50 (09-16), ₹8.10 (16-18, 22-06), ₹9.75 (06-09, 18-22). Matches the model.
Writes data/calibration.json.
"""
import json
import pathlib
import re
import subprocess

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).parent
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
CITIES = {"Chennai": (13.08, 80.27), "Coimbatore": (11.02, 76.96), "Madurai": (9.93, 78.12),
          "Tiruchirappalli": (10.79, 78.70)}
EVCDP = "https://raw.githubusercontent.com/IntelligentSystemsLab/ST-EVCDP/main/datasets/"
INDIA = "https://raw.githubusercontent.com/reclaimchennai/india-ev-charging-dataset/main/data/charging_stations.csv"
PR = 0.77          # performance ratio of a small rooftop system (inverter, heat, soiling, wiring)
TILT_GAIN = 1.03   # 10-13° south tilt over horizontal at TN latitudes


def fetch(url, name):
    path = RAW / name
    if not path.exists():
        subprocess.run(["curl", "-sL", "-m", "300", "-o", str(path), url], check=True)
    return path


def solar():
    out = {}
    for city, (lat, lon) in CITIES.items():
        p = fetch(f"https://power.larc.nasa.gov/api/temporal/climatology/point?parameters=ALLSKY_SFC_SW_DWN"
                  f"&community=RE&longitude={lon}&latitude={lat}&format=JSON", f"nasa_{city.lower()}.json")
        ghi = json.loads(p.read_text())["properties"]["parameter"]["ALLSKY_SFC_SW_DWN"]
        months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        out[city] = dict(ghi=[ghi[m] for m in months], pv_yield=[round(ghi[m] * PR * TILT_GAIN, 3) for m in months])
    state = np.mean([v["pv_yield"] for v in out.values()], axis=0)
    return dict(cities=out, state_month_yield=state.round(3).tolist(),
                state_annual_kwh_per_kwp=float(state.mean() * 365), pr=PR, tilt_gain=TILT_GAIN)


def shenzhen():
    vol = pd.read_csv(fetch(EVCDP + "volume.csv", "evcdp_volume.csv")).drop(columns="timestamp")
    price = pd.read_csv(fetch(EVCDP + "price.csv", "evcdp_price.csv")).drop(columns="timestamp")
    tm = pd.read_csv(fetch(EVCDP + "time.csv", "evcdp_time.csv"))
    info = pd.read_csv(fetch(EVCDP + "information.csv", "evcdp_information.csv"))
    tm.columns = [c.strip("\ufeff") for c in tm.columns]
    hour = tm["hour"].to_numpy()
    day = (pd.to_datetime(dict(year=tm.year, month=tm.month, day=tm.day)) - pd.Timestamp("2022-06-19")).dt.days.to_numpy()
    weekday = pd.to_datetime(dict(year=tm.year, month=tm.month, day=tm.day)).dt.dayofweek.to_numpy()

    total = vol.sum(axis=1).to_numpy()
    prof = pd.Series(total).groupby(hour).sum()
    prof = (prof / prof.sum()).to_numpy()
    daily = pd.DataFrame(vol.to_numpy()).groupby(day).sum()            # (30 days, zones)
    per_pile = daily / info.set_index("grid").loc[[int(c) for c in vol.columns], "count"].to_numpy()
    cv = (daily.std(axis=0) / daily.mean(axis=0)).replace([np.inf], np.nan).dropna()
    city_daily = daily.sum(axis=1)
    wk = city_daily[pd.Series(weekday).groupby(day).first() >= 5].mean() / city_daily[pd.Series(weekday).groupby(day).first() < 5].mean()
    sigma_city = float(np.std(np.log(city_daily)))
    sigma_zone = float(np.median(np.std(np.log(daily.clip(lower=1e-3)), axis=0)))

    # Price response: hourly panel zone x hour-of-day (averaged over 30 days), two-way fixed effects.
    # Identification: zones on time-of-use prices move price at different hours than fixed-price zones,
    # against a common hourly demand pattern.
    V = pd.DataFrame(vol.to_numpy()).groupby(hour).mean().to_numpy()   # (24, zones)
    P = pd.DataFrame(price.to_numpy()).groupby(hour).mean().to_numpy()
    keep = (V.min(0) > 0) & (P.min(0) > 0)
    y, x = np.log(V[:, keep]), np.log(P[:, keep])

    def fe(a):
        return a - a.mean(0, keepdims=True) - a.mean(1, keepdims=True) + a.mean()

    yy, xx = fe(y), fe(x)
    eps = float((xx * yy).sum() / (xx * xx).sum())
    rng = np.random.default_rng(0)
    boots = []
    nz = y.shape[1]
    for _ in range(500):                                             # cluster bootstrap over zones
        k = rng.integers(0, nz, nz)
        a, b = fe(y[:, k]), fe(x[:, k])
        boots.append((a * b).sum() / (b * b).sum())
    lo, hi = np.percentile(boots, [2.5, 97.5])
    # Within-day noise at 15 min: log(volume / (day total x zone's mean daily shape)), and its lag-1 autocorrelation
    v15 = vol.to_numpy().reshape(-1, 3, vol.shape[1]).sum(1)            # (2880, zones)
    d15 = day[::3]
    sigs, phis = [], []
    for z in range(v15.shape[1]):
        x = v15[:, z].reshape(-1, 96)                                  # (30, 96)
        if (x.sum(1) <= 0).any() or x.mean() < 1:
            continue
        shape = x.sum(0) / x.sum()
        exp_ = x.sum(1, keepdims=True) * shape[None]
        ok = (x > 0) & (exp_ > 0)
        r = np.where(ok, np.log(np.where(ok, x, 1) / np.where(ok, exp_, 1)), np.nan)
        sigs.append(np.nanstd(r))
        a1, a2 = r[:, 1:].ravel(), r[:, :-1].ravel()
        m = ~np.isnan(a1) & ~np.isnan(a2)
        if m.sum() > 50:
            phis.append(np.corrcoef(a1[m], a2[m])[0, 1])
    intraday = dict(intraday_sigma=float(np.median(sigs)), intraday_phi=float(np.median(phis)), zones=len(sigs))
    dyn = info.set_index("grid").loc[[int(c) for c in vol.columns], "dynamic_pricing"].to_numpy()[keep]
    return dict(hourly_profile=prof.round(5).tolist(), day_cv_median_zone=float(cv.median()),
                sigma_log_daily_city=sigma_city, sigma_log_daily_zone=sigma_zone, weekend_ratio=float(wk),
                elasticity=eps, elasticity_ci=[float(lo), float(hi)], zones_used=int(keep.sum()),
                zones_tou=int(dyn.sum()), kwh_per_pile_day_median=float(np.median(per_pile.mean(axis=0))),
                piles=int(info["count"].sum()), days=int(day.max() + 1), **intraday)


def tamil_nadu_prices():
    d = pd.read_csv(fetch(INDIA, "india_stations.csv"), low_memory=False)
    tn = d[d["state"].astype(str).str.contains("Tamil", case=False)].copy()

    def first_price(s):
        m = re.findall(r"(?:Rs\.?|₹|INR)\s*([0-9]+(?:\.[0-9]+)?)", str(s), flags=re.I)
        return float(m[0]) if m and "kwh" in str(s).lower() else np.nan

    tn["p"] = tn["pricing"].map(first_price)
    ac = tn[(tn["max_power_kw"] <= 22) & tn["p"].notna()]["p"]
    dc = tn[(tn["max_power_kw"] > 22) & tn["p"].notna()]["p"]
    allp = tn["p"].dropna()
    q = lambda s: [float(np.percentile(s, 10)), float(np.median(s)), float(np.percentile(s, 90))] if len(s) else None
    return dict(stations=int(len(tn)), priced=int(len(allp)), price_p10_p50_p90=q(allp),
                ac_priced=int(len(ac)), ac_price_p10_p50_p90=q(ac), dc_priced=int(len(dc)),
                dc_price_p10_p50_p90=q(dc), cities=tn["city"].value_counts().head(6).to_dict(),
                ac_points=int(tn["ac_points"].sum()), dc_points=int(tn["dc_points"].sum()))


def main():
    cal = dict(solar=solar(), shenzhen=shenzhen(), tamil_nadu=tamil_nadu_prices(),
               tariff=dict(order="TNERC Tariff Order No. 6 of 2025, effective 1 Jul 2025",
                           tod=dict(solar_09_16=6.50, normal=8.10, peak_06_09_18_22=9.75), matches_model=True))
    s = cal["shenzhen"]
    s["slope_per_rupee_at_ref"] = float(-s["elasticity"] / 11.5)       # model slope at the ₹11.5 reference price
    (ROOT / "data" / "calibration.json").write_text(json.dumps(cal, indent=1, ensure_ascii=False))
    print("PV yield (NASA, 4-city mean):", round(cal["solar"]["state_annual_kwh_per_kwp"]), "kWh/kWp/yr vs model 1,497")
    print("Shenzhen: elasticity", round(s["elasticity"], 3), "CI", np.round(s["elasticity_ci"], 3),
          "-> slope", round(s["slope_per_rupee_at_ref"], 3), "/₹ (model 0.08)")
    print("Shenzhen: day-to-day sigma zone", round(s["sigma_log_daily_zone"], 3), "city", round(s["sigma_log_daily_city"], 3),
          "(model 0.25); weekend ratio", round(s["weekend_ratio"], 2))
    print("Shenzhen: within-day noise (15 min) sigma", round(s["intraday_sigma"], 3), "lag-1 autocorrelation", round(s["intraday_phi"], 3))
    t = cal["tamil_nadu"]
    print("TN public prices: all", t["price_p10_p50_p90"], "AC", t["ac_price_p10_p50_p90"], f"(n={t['ac_priced']})",
          "DC", t["dc_price_p10_p50_p90"], f"(n={t['dc_priced']})")


if __name__ == "__main__":
    main()
