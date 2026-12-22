# Manuscript map: ChatGPT IEEE draft → what to keep, revise, add

Source: the [ChatGPT draft](https://chatgpt.com/share/6b27cb0c-9328-83ee-9044-d27caf9e4612), working title
*"A Dual-Beneficiary Economic Framework for Solar-Powered Workplace Charging of Electric Two-Wheelers: A Case Study Framework for Tamil Nadu, India"*.
The draft's model is the **DB-WSCEM** (Dual-Beneficiary Workplace Solar Charging Economic Model) with the **SAWEC** (Solar-Aware Workplace E2W Charging) strategy.

## Section-by-section status
| Section | In the draft | Status | What to do |
|---|---|---|---|
| Abstract | One clear day; 100% solar; self-consumption 88.63→91.44%; ₹6 tariff works | **Rewrite** | Replace with annual results: clear-day claim fails; shared + student + weekend design recovers in ~7 y on 212/300 paths |
| I. Introduction | E2W context, parking-PV coincidence, opportunity cost of solar, 5 contributions | **Keep, reframe** | Add: TN's 200 free units change the employee side; annual uncertainty; students as a second beneficiary |
| II. Related work | 5 refs (van der Meer, Mouli, Welzel, Fachrizal, Kiran) | **Expand** | Add 10–15 verified refs: Indian E2W charging, TOU, real options / staged investment, dynamic pricing |
| III. System & case | Tables I–II (below), scenarios S0–S4 | **Keep params, extend** | Add annual weather, attendance, students, weekend load, socket sharing |
| IV. Model | Eqs (1)–(14), below | **Keep** | Add household-bill term B(H+Q) from `README.md` |
| V. SAWEC | Priority rules + LP objective (15) | **Keep as baseline** | Add bingo-fuel, MacCready, F-factor, pricing policies (`sim/`) |
| VI. Economic model | Eqs (16)–(27), tariff band ₹3.69–8 | **Keep, extend** | Add capital recovery (floor rises to ₹7.09) and student revenue (floor falls to ₹2.27) |
| VII. Results | One clear day: Tables IV–VIII, payback 11.85 y | **Replace** | Use `README.md` annual table, `sim/SWEEP.md`, `sim/DYNAMIC.md`, `sim/RESULTS.md`. Keep the clear day only as an illustration in the introduction |
| VIII. Environment | 0.727 kg/kWh (CEA v19); warns about consequential accounting | **Revise** | Do the consequential calculation or drop the CO₂ claim |
| IX. Discussion | PV use, employee benefit, institution, grid, TN policy | **Rewrite** | Around the new results: narrow viability, students and weekends, 200 free units |
| X. Limitations | 10 items (all still valid) | **Update** | Most are now addressed in simulation; real-data validation remains |
| XI. Conclusion | Clear-day numbers, 11.85 y | **Rewrite** | — |
| References | 8 | **Expand + verify** | Replace TNERC Order 6/2025 with the 2026-27 order |

## Errors found in the draft (fix in the rewrite)
- Tariff band is ₹4–8 in abstract/results but ₹3.69–8 in conclusion (₹3.69 = (21,877.5 + 5,000) / 7,292.5 is correct).
- "For 25 participating employees: ₹587.50" should be **₹14,587.50** (25 × ₹583.50).
- Two cost methods mixed (₹1/kWh infrastructure allocation vs CAPEX + ₹5,000 O&M).
- ₹8/kWh home tariff conflicts with TN's 200 free units (see `REMAINING_20.md` A1).
- The draft's own Table VIII shows spare solar falls from 118 kWh (clear) to 16.8 kWh (85% PV) and 0.2 kWh (80% PV), yet the payback assumes 250 clear days.

## Reusable material

### Parameters (Tables I–II)
| Parameter | Value |
|---|---|
| Rooftop PV | 200 kWp; 1,037.85 kWh/day clear-sky; peak 140.25 kW |
| Building | 1,560 kWh/day; peak 112 kW |
| Before EVs (clear day) | grid import 640.15 kWh; export = surplus = 118 kWh |
| Fleet | 25 E2Ws, 3 kWh battery, 30 km/day, 0.035 kWh/km, η = 90%, 0.5 kW/socket (12.5 kW total) |
| Schedule | 09:00–17:00, 250 working days, 1-hour resolution |
| Economics | home ₹8/kWh (to replace), work ₹6/kWh, export opportunity ₹3/kWh (TN feed-in ≈ ₹3.1–3.6), O&M ₹5,000/yr, CAPEX ₹2,00,000 |
| Emission factor | 0.727 kg CO₂/kWh (CEA CO₂ Baseline v19, FY 2023-24) |

Scenarios: S0 no workplace charging · S1 home charging · S2 workplace, grid · S3 workplace, PV surplus only · S4 SAWEC with grid backup (proposed).

### Equations (reconstructed from the draft)
1. $E^{batt}_i = D_i \cdot SEC_i$
2. $E^{req}_i = D_i \cdot SEC_i / \eta_i$ → $30 \times 0.035 / 0.9 = 1.167$ kWh/day
3. $E_{fleet} = \sum_i E^{req}_i = 29.17$ kWh/day
4. $P_{sur}(t) = \max\{0,\ P_{PV}(t) - P_L(t)\}$
5. $P_{EV}(t) = P^{S}_{EV}(t) + P^{G}_{EV}(t)$
6. $0 \le P^{S}_{EV}(t) \le P_{sur}(t)$
7. $\sum_t P_{EV}(t)\,\Delta t = E_{fleet}$
8–9. $a_i(t) \in \{0,1\}$ (parked); $0 \le P_i(t) \le a_i(t)\,P^{max}_i$
10–12. $SOC_i(t{+}1) = SOC_i(t) + \eta P_i(t)\Delta t / E^{cap}_i$; $SOC^{min} \le SOC_i(t) \le SOC^{max}$; $SOC_i(t^{dep}_i) \ge SOC^{target}_i$
13–14. $P_{imp}(t) = \max\{0,\ P_L + P_{EV} - P_{PV}\}$; $P_{exp}(t) = \max\{0,\ P_{PV} - P_L - P_{EV}\}$
15. $\min \sum_t \big[c_g(t) P_{imp}(t) - c_{exp} P_{exp}(t)\big]\Delta t + \lambda P^{max}_{imp}$
16–21. $C^{home} = E\,p_{res}$; $C^{work} = E\,p_{work}$; $B_{emp} = C^{home} - C^{work}$; reduction $= B_{emp}/C^{home}$
22–25. $C_{inst} = c_{opp}E^{S} + c_g E^{G} + C_{O\&M}$; $R = p_{work}E$; $B_{inst} = R - C_{inst}$
26–27. $p_{work} < p_{res}$ and $p_{work} > p_{min} = C_{inst}/E$ ⇒ **$p_{min} < p_{work} < p_{res}$** (dual-beneficiary condition)

Extended version (household bills, capital, student revenue): see `README.md`.

### References in the draft (verify each before submission)
1. D. van der Meer et al., "Energy management system with PV power forecast to optimally charge EVs at the workplace," *IEEE Trans. Ind. Informat.*, 14(1), 311–320, 2018.
2. G. R. C. Mouli et al., "Integrated PV charging of EV fleet based on energy prices, V2G, and offer of reserves," *IEEE Trans. Smart Grid*, 10(2), 1313–1325, 2019.
3. F. Welzel et al., "Grid and user-optimized planning of charging processes of an electric vehicle fleet using a quantitative optimization model," *Applied Energy*, 290, 116717, 2021.
4. R. Fachrizal et al., "Optimal PV-EV sizing at solar powered workplace charging stations with smart charging schemes considering self-consumption and self-sufficiency balance," *Applied Energy*, 307, 118139, 2022.
5. Kiran, S. Chaurasia, H. R. Kamath, "A sustainable approach to design and optimize a solar powered E2W charging station for Manipal University Jaipur," *Proc. IEEE ICPEICES*, 2024, doi:10.1109/ICPEICES62430.2024.10719174.
6. CEA, *CO₂ Baseline Database for the Indian Power Sector*, v19.0, FY 2023-24.
7. Government of Tamil Nadu, *Tamil Nadu Electric Vehicles Policy 2023*.
8. TNERC, *Tariff Order No. 6 of 2025*, TNPDCL, June 2025 (replace with 2026-27).
