"""Student tariff sweep: employees pay ₹6/kWh, students pay a separate price.

Uses the best algorithm stack from wind_algorithms.py (MacCready build-out +
bingo-fuel solar-only service + F-factor dispatch + wind-triangle forecast).
Export value of solar = ₹3.3/kWh (TNERC net feed-in, larger systems ≈ ₹3.10-3.61).

Student demand responds to price (ASSUMPTION, to be replaced by a campus survey):
daily student users = potential * max(0, 1 - e * (price - 6)), with e the drop
per ₹1 above ₹6. Public E2W charging typically costs well above ₹6/kWh, so a
moderate e is plausible; three values are tested.
"""
import json

import numpy as np

import wind_algorithms as wa

EXPORT_VALUE = 3.3
PRICES = [6, 8, 10, 12, 14]
ELASTICITY = {"low (-4%/₹)": 0.04, "mid (-8%/₹)": 0.08, "high (-12%/₹)": 0.12}


def main():
    rng = np.random.default_rng(2026)
    paths = [wa.adoption_path(rng) for _ in range(300)]
    rows = []
    for weekends in (False, True):
        for el_name, e in ELASTICITY.items():
            for price in PRICES:
                d = max(0.0, 1 - e * (price - 6))
                res = np.array([wa.run_strategy("maccready", p * d, weekends, EXPORT_VALUE, price)
                                for p in paths])
                pb = res[:, 1]
                fin = np.isfinite(pb)
                q = np.percentile(np.where(fin, pb, 99.0), [10, 50, 90])
                rows.append(dict(
                    weekends=weekends, elasticity=el_name, student_price=price,
                    demand_kept=round(d, 2),
                    payback_p10=round(float(q[0]), 1) if q[0] < 99 else ">15",
                    payback_median=round(float(q[1]), 1) if q[1] < 99 else ">15",
                    payback_p90=round(float(q[2]), 1) if q[2] < 99 else ">15",
                    paid_back_within_15y=round(float(fin.mean()), 2),
                    npv15_median_lakh=round(float(np.median(res[:, 0])) / 1e5, 2),
                    sockets_median=float(np.median(res[:, 2])),
                ))
                print(rows[-1])
    (wa.OUT / "student_tariff.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for k, weekends in enumerate((False, True)):
        for el_name in ELASTICITY:
            r = [x for x in rows if x["weekends"] == weekends and x["elasticity"] == el_name]
            ax[k].plot([x["student_price"] for x in r], [x["npv15_median_lakh"] for x in r],
                       marker="o", label=el_name)
        ax[k].axhline(0, c="k", lw=.8)
        ax[k].set_title(f"{'Weekdays + weekends' if weekends else 'Weekdays only'} (export ₹{EXPORT_VALUE})")
        ax[k].set_xlabel("Student price (₹/kWh); employees stay at ₹6")
    ax[0].set_ylabel("Median 15-year NPV (₹ lakh)")
    ax[1].legend(title="Student price sensitivity")
    fig.suptitle("Student tariff vs value created (simulated, illustrative inputs)")
    fig.tight_layout()
    fig.savefig(wa.OUT / "student_tariff.png", dpi=150)


if __name__ == "__main__":
    main()
