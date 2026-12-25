# Conference readiness: TN hub foundation study

Run `python conference_check.py` after `foundation.py` and the chart scripts. Full results are in `results/conference_check.json`.

## Result

| Part | Passed | What it checks |
|---|---:|---|
| A. Reproducibility | 3/3 | Same seed gives the same payback and the same Monte Carlo; matches the stored result |
| B. Physical sanity | 6/6 | PV yield 1,497 kWh/kWp/yr; energy balance; solar used ≤ generated; battery life; price ₹12.96/kWh |
| C. Statistical precision | 4/4 | Median payback 6.95 y (95% CI 6.75–7.06); P(≤7 y discounted) 53% (CI 47–59%); n = 300 |
| D. Robustness of the decay method | 3/3 | Same pick under ½, ⅓, ⅔ and uniform weights; 163/200 with shuffled factor ranks; clear gap to runner-up |
| E. Fair comparison | 3/3 | Not worse than shortest-payback pick (+0.05 y); beats highest-NPV pick by 0.20 y (CI +0.15 to +0.25); beats chat design in 100% of years |
| F. Figures | 3/3 | 300 dpi; inputs on x, outputs on y; "simulated" footnote |
| **Technical total** | **22/22** | |
| G. Data and validation | **2/7** | Demand, tariff, solar data, real-station validation and literature baseline are missing |

Weighted readiness score: **73%**. Missing data counts double.

Two notes:
- **Battery.** It cycles 1.23 times a day, which is about 4,500 cycles by the year-10 replacement. That is within the LFP rating (about 6,000), but it is heavy use. Say so in the paper.
- **Manual checks.** The figure-convention checks were done by eye, not by the script.

## Verdict by venue

| Venue | Verdict today | Why |
|---|---|---|
| NPSC / ITEC-India (applied, Indian case studies) | **Borderline accept** if written as a methods paper with a clearly simulated case study | The engine is sound and reproducible. The decay-fragility selection is new and its robustness is shown. Reviewers will still ask for real demand and a verified tariff. |
| PEDES / ISGT Asia (IEEE, more competitive) | **Likely reject now** | No real data, no validation and no comparison with a published sizing method. "Synthetic demand" is the most common reason simulation papers are rejected. |

**The engine passes; the fuel does not yet.** The method is ready. What it runs on (demand, tariff, sun) is still assumed.

## What turns the verdict to accept (in order)

1. **Real demand.** Count arrivals by hour at one or two sites for 2–4 weeks, or use a published Indian charging dataset. Rerun with those numbers. This fixes the biggest reviewer objection, and customer numbers are the m = 1 factor.
2. **Verify the TNERC EV tariff** against the current tariff order and cite it.
3. **Solar from PVGIS** for Chennai, Coimbatore, Madurai and Tiruchirappalli instead of one state average.
4. **One published baseline.** Size the same station with a standard MILP or robust-optimisation formulation and show where the decay pick differs. That makes it a comparison, not only a claim.
5. **Related work and a sensitivity statement.** Cite 15–20 recent station-sizing papers and state the decay-weight robustness result (part D) as a contribution.

Items 2, 3 and 5 are desk work. Item 1 needs a site visit or a dataset. Item 4 is a few days of modelling.
