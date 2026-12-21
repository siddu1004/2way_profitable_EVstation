"""Incremental cost model: TN free power 100 -> 200 units per bi-monthly bill.

ALL INPUTS BELOW ARE PLACEHOLDERS. Replace them with verified figures
(see ../data_sources.md and TRACKER task 2.4) before quoting any output.

Direct cost for an eligible consumer (<= 500 units per bill)
  = units in the 101-200 band that were previously paid for
    x the consumer-paid rate on those units before the change.
Rebound: free marginal units raise consumption, which adds power-purchase
cost for units that still fall within the 200 free units.
"""

BILLS_PER_YEAR = 6

# Domestic consumers by bi-monthly consumption band:
# (low, high, consumers in lakh, mean units per bill). PLACEHOLDER: replace with TNPDCL data (task 2.3).
BANDS = [
    (0, 100, 70.0, 70),
    (101, 200, 80.0, 150),
    (201, 400, 55.0, 290),
    (401, 500, 15.0, 450),
    (501, 10_000, 15.0, 700),  # ineligible for the extra 100 units
]

RATE_101_200_OLD = 2.35   # ₹/unit consumer previously paid in the 101-200 band (PLACEHOLDER)
POWER_COST = 6.50         # ₹/unit marginal power purchase + network cost (PLACEHOLDER)
ELIGIBLE_CAP = 500
CRORE = 1e7


def incremental_cost(rebound_pct: float = 0.0) -> dict:
    """Annual incremental cost in ₹ crore for a given demand rebound (% extra units)."""
    direct = rebound = 0.0
    for low, _high, lakh, mean_units in BANDS:
        if low > ELIGIBLE_CAP:
            continue
        consumers = lakh * 1e5
        newly_free = max(0, min(mean_units, 200) - 100)
        direct += consumers * newly_free * RATE_101_200_OLD * BILLS_PER_YEAR
        extra = mean_units * rebound_pct / 100
        free_extra = max(0, min(mean_units + extra, 200) - mean_units)
        rebound += consumers * free_extra * POWER_COST * BILLS_PER_YEAR
    return {"direct_cr": direct / CRORE, "rebound_cr": rebound / CRORE,
            "total_cr": (direct + rebound) / CRORE}


if __name__ == "__main__":
    print("PLACEHOLDER INPUTS: illustrative only\n")
    print(f"{'Rebound %':>10} {'Direct ₹cr':>12} {'Rebound ₹cr':>12} {'Total ₹cr':>12}")
    for r in (0, 5, 10, 20):
        c = incremental_cost(r)
        print(f"{r:>10} {c['direct_cr']:>12,.0f} {c['rebound_cr']:>12,.0f} {c['total_cr']:>12,.0f}")
