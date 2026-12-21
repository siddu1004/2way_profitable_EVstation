# Aviation algorithms for payback: results (simulated, illustrative inputs)

Run: `python3 wind_algorithms.py` (~45 s). Outputs: `results/summary.json`, `results/payback_strategies.png`, `results/utilisation_curve.png`.
Setup: 200 kWp PV, campus load calibrated so a clear day leaves the draft's 118 kWh of surplus, synthetic Coimbatore-like weather for a year (monthly clearness, afternoon convection), 25 employees, students growing on uncertain logistic paths (300 Monte Carlo paths), ₹6/kWh tariff, ₹8.5/kWh grid, 9% discount, 15 years.

## Algorithms (pilot → charging)
| Pilot method | What it does in the model |
|---|---|
| **NASA F-factor wind-shear alert** (Bowles 1990, alert at F ≥ 0.1) | Detects a "solar downdraft" (PV clearness falling fast); employees bank solar at full rate, students get what's left |
| **Bingo-fuel rule** | Never sells grid power below cost; when solar runs out, employees "divert" to home charging (cheap under TN's 200 free units) |
| **MacCready speed-to-fly** (glider racing) | Tangent to the "polar" (annual margin vs sockets) at a 5-year capital-recovery "climb rate" sets how many sockets to build each year |
| **Wind-triangle drift correction** | Corrects the student-growth forecast each year toward what's observed |

## Findings
1. **The draft's 11.85-year payback doesn't survive a realistic year.** Its campus already consumes ~89% of its own PV, so spare solar exists mainly on clear days. In a full year, 58% of charging comes from the grid (₹8.5 cost vs ₹6 price): margin −₹6.2k/yr, never pays back.
2. **Bingo-fuel rule turns the margin positive** (+₹8.7k/yr), at the price of employees getting ~41% of their energy at work and the rest at home.
3. **MacCready picks 15 sockets, not 25.** It halves the 15-year loss versus the draft (NPV −₹0.9 L vs −₹2.5 L). Building big upfront (65 sockets) is the worst option (−₹4.0 L).
4. **F-factor: small effect here** (+0.8 pp employee solar coverage, margin unchanged). The limit is whole cloudy days, not intra-day shear.
5. **Utilisation S-curve saturates:** with 25 sockets on weekdays, simple payback falls from ~60 y (25 users) to ~20 y and flattens beyond ~85 users. The solar surplus is the ceiling (haemoglobin fully saturated).
6. **Structural levers are what cut the years:**

| Best algorithm stack + lever | Median discounted payback | P10–P90 | 15-y NPV |
|---|---|---|---|
| Weekdays only, export value ₹3 | > 15 y | — | −₹0.9 L |
| + weekend/holiday hostel charging, export ₹3 | > 15 y (16% of paths < 15) | 14.6 – >15 | −₹0.1 L |
| + weekends, export worth ₹1.5 | **9.1 y** | 8.1 – 10.8 | +₹0.7 L |
| + weekends, export worth ₹0 (no export payment) | **7.0 y** | 6.2 – 8.1 | +₹1.7 L |

## What this means for the paper
- Payback is bounded by **(usable solar surplus kWh) × (tariff − value of exported solar)**. The algorithms get close to that bound, but only structure moves the bound itself.
- The surplus is a **small difference between two large numbers** (PV − campus load), so it's extremely sensitive. **Measure it first** (one year of campus data).
- Key fact to verify: **what TN actually pays this campus for exported solar.** If it's little or nothing, the business case is much stronger.

## Caveats
Synthetic weather and load; idealised socket rotation; assumed tariffs and costs; students' willingness to pay ₹6 assumed. Simulation results, not measurements.
