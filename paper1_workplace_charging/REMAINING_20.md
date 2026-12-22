> **Historical draft review.** Start with the [integrated paper and results](README.md). The original notes below predate the annual simulation. Tariff and subsidy figures in these notes are unverified and should not be used for billing.

# Paper 1 — what's left (the remaining 20%)

Draft reviewed: ChatGPT share (IEEE-format manuscript, sections I–XI + 8 refs + 5 plots).
Case: Coimbatore campus, 200 kWp rooftop PV, 25 employee E2Ws, 29.17 kWh/day fleet demand.

## A. Must fix (paper is wrong or inconsistent without these)

1. **Residential tariff of ₹8/kWh is now wrong for most employees.** Since May 2026, TN gives 200 free units per bill to households using ≤500 units.
   - One E2W adds ~49 units per bill (291.75 kWh/yr ÷ 6).
   - A household at ~150 units/bill: the EV units are **free at home**, so charging at work for ₹6 makes the employee **worse off**.
   - A household at 201–400 units/bill: marginal rate ≈ ₹4.70 (verify), which is still below ₹6.
   - A household near 500: adding 49 units pushes it over the cliff and **loses the extra 100 free units**. Workplace charging avoids that, so the saving is large.
   - **Action:** replace the flat ₹8 with a slab-based incremental bill per household band. This is also the strongest new result and the link to Paper 2.
2. **Numbers don't match across sections.**
   - The feasible tariff range is ₹4–8 in the abstract and Results but ₹3.69–8 in the Conclusion and Fig. 4. Pick one.
   - The abstract leaves out the 11.85-year payback and the ₹584/employee saving.
3. **Accounting conflict:** an earlier section uses ₹1/kWh for infrastructure + O&M; the payback section uses ₹5,000/yr O&M with CAPEX separate. Keep only the second and remove ₹1/kWh everywhere.
4. **Tariff reference:** TNERC Order No. 6 of 2025 needs replacing with the 2026–27 order plus the campus's actual HT category (HT-II(B)?).
5. **Carbon claim:** solar diverted from export is not a net system-wide CO₂ cut. Either use consequential accounting or reword it as "local renewable utilisation".

## B. Must add (analysis the draft only promises)

6. **365-day hourly simulation**: seasonal profiles for Coimbatore (summer / SW monsoon / NE monsoon / winter), cloudy days, 250 working days. Currently based on one clear-sky day.
7. **Employee-specific arrival and departure times** (stochastic), not one shared window.
8. **15-year cash flow: NPV, IRR, discounted payback** (11.85 years is simple payback, assuming 100% solar every day).
9. **Pareto frontier:** employee saving vs institutional profit across tariffs.
10. **Fleet scaling:** 10 / 25 / 50 / 100 E2Ws.
11. **Seasonal-figure set** to go with the 5 existing plots.

## C. Paper hygiene

12. Literature review: 5 papers is thin for IEEE. Add ~10–15 more, including Indian E2W, TOU and workplace-charging studies. Verify every reference exists (ChatGPT can invent citations).
13. Label all results as **simulation** in the title, abstract and figure captions until campus data exist.
14. Get real data from the campus: PV generation, building load, bills, and an employee survey (vehicle, commute, home consumption band).
15. Write the simulation as reproducible code (Python) in this repo so results can be regenerated.

## Payback work (Sir: bring payback down)
See `sim/RESULTS.md`: aviation-inspired algorithms (F-factor, bingo fuel, MacCready, wind-triangle) plus structural levers. Best simulated case: ~7–9 years, if weekend charging is added and exported solar is worth ≤ ₹1.5/kWh.

## Suggested order
A1 → A2–A5 → B6 (code) → B7–B10 → C12–C14. A1 is the biggest change.

