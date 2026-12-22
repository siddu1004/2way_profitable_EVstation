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

### Export value: what we found online (2026-12-21)
- An institution with a 200 kWp rooftop system falls under **net feed-in** (open to all consumers up to 999 kW; net metering is for domestic consumers only). Exports are **credited at the generic feed-in tariff**, imports debited at the retail tariff.
- **TNERC Order No. 8 of 2021:** ₹3.61/kWh for 1–10 kW, falling with size to about **₹3.10/kWh** for the larger bands (draft: ₹3.51 for 101–500 kW). Valid to 31 Mar 2023. No newer per-unit rate found; new RE tariff rules for FY 2027-28 are still in draft.
- A network charge on HT rooftop generation (reported ₹0.83–₹0.96/kWh, unverified, under litigation) applies to generation whether exported or used, so it doesn't change the export-vs-EV choice.
- **Conclusion:** the export value is likely **≈ ₹3.1–3.5/kWh**, so the model's ₹3 is about right and the 7–9-year scenarios (₹0–1.5) are **unlikely**. Payback stays > 15 years unless the setup changes: higher student tariff (public charging costs more than ₹6), more spare solar (weekends, holidays, more PV), cheaper hardware, or a sponsor pays the CAPEX.
- Sources: https://mercomindia.com/tamil-nadu-sets-generic-tariff-₹3-61-kwh-for-rooftop-solar-10-kw · https://www.dtnext.in/news/tamilnadu/tnerc-hikes-tariff-for-rooftop-solar-systems · https://renewablewatch.in/2021/08/24/generic-tariff-of-rs-3-99-per-kwh-proposed-for-rooftop-solar-systems-in-tamil-nadu/ · https://www.tnebltd.gov.in/usrp/files/policiesadopted.pdf · https://arantec.in/blog/selling-solar-power-to-tneb/ · https://pwrnxt.in/blog/tamil-nadu-ci-tariff-decoded

## Caveats
Synthetic weather and load; idealised socket rotation; assumed tariffs and costs; students' willingness to pay ₹6 assumed. Simulation results, not measurements.

## Student tariff (employees stay at ₹6, export value ₹3.3) — `student_tariff.py`
Student demand assumed to fall 4 / 8 / 12% per ₹1 above ₹6 (replace with a campus survey). Median discounted payback (P10–P90) and median 15-y NPV:

| Student price | Weekdays only | + weekends, low sensitivity | + weekends, mid | + weekends, high |
|---|---|---|---|---|
| ₹6 | > 15 y (−₹1.0 L) | > 15 y (−₹0.3 L) | > 15 y (−₹0.3 L) | > 15 y (−₹0.3 L) |
| ₹8 | > 15 y | 11.5 y (+₹0.3 L) | 12.2 y (+₹0.2 L) | 13.1 y (+₹0.2 L) |
| ₹10 | > 15 y | 9.1 y (+₹1.0 L) | 10.1 y (+₹0.6 L) | **12.1 y (+₹0.3 L)** |
| ₹12 | > 15 y | 8.0 y (+₹1.5 L) | **9.7 y (+₹0.7 L)** | > 15 y (−₹0.1 L) |
| ₹14 | > 15 y | **7.3 y (+₹1.9 L)** | 10.4 y (+₹0.5 L) | > 15 y (−₹0.9 L) |

Findings:
- **Weekday-only service never pays back**, whatever students are charged: there isn't enough spare solar on working days.
- **Weekends + a student price of ₹10–12 is the sweet spot**: payback ~8–12 years and positive NPV in every sensitivity case. Bold = best price for each sensitivity.
- **The best price is a hump:** too low earns too little per kWh; too high drives students away. The peak moves with how price-sensitive students are, so a **survey of student willingness to pay** is the next data to collect.
- Students still pay less than typical public E2W charging at ₹10–12, and employees keep ₹6.

## Full factorial sweep — `sweep.py` (1,200 decisions × 9 scenarios × 300 paths)
Decisions: dispatch (uncontrolled, SAWEC, F-factor, bingo, bingo+F-factor) × build (fixed 15/25/35/50/65, MacCready with wind-triangle / naive / perfect-foresight forecast) × employee price (₹4/5/6) × student price (₹6–14) × weekend operation. Scenarios: student price sensitivity (4/8/12% per ₹) × export value (₹3.1/3.3/3.6). Full table: `results/sweep_all.csv`; chart: `results/sweep_main_effects.png`.

**Best and most robust decision (rank 1 on both mean NPV and minimax regret):**
bingo-fuel dispatch + MacCready build with wind-triangle forecast + weekend operation + employees ₹6 + students ₹12.
- Median discounted payback: **7.8–8.4 y** (students not very price-sensitive), **9.3–10.3 y** (moderately), **~15 y or more** (very sensitive).
- Mean NPV +₹0.68 L; worst scenario −₹0.16 L.

**What matters, in order (main effects on mean NPV):**
1. **Build size:** fixed 65 sockets −₹4.0 L vs MacCready/15 sockets −₹1.1 L. Over-building is the biggest mistake.
2. **Weekend operation:** +₹1.3 L.
3. **Dispatch:** bingo rule +₹1.0–1.2 L vs grid-backed strategies. F-factor adds nothing on top.
4. **Student price:** best at ₹10–12; ₹6 is the worst.
5. **Employee price:** higher is better for the campus, but ₹6 is above many employees' home cost under 200 free units (see REMAINING_20 A1).

**Notes for the paper**
- Only **1.3%** of all 1,200 decisions have positive NPV in every scenario: viability is narrow and depends on the setup.
- MacCready with a perfect-foresight forecast is barely better than with the wind-triangle forecast: the simple forecast captures almost all the value.
- The F-factor's effect is negligible in every combination. Report it as a negative result: the risk is whole cloudy days, not intra-day shear.
- The export value (₹3.1–3.6) moves payback by under 1 year; student price sensitivity moves it by 6+ years. **The student willingness-to-pay survey is the key data.**
