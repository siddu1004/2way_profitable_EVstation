# How much employee charging can a profitable campus offer?

This simulation compares 1,200 designs under nine assumptions about demand and solar export revenue. The campus can earn more by offering partial charging. That choice leaves employees responsible for most of their energy elsewhere. The study measures campus returns and service, and cannot yet establish savings for both parties.

![Tariff sensitivity and employee energy coverage](results/sweep_main_effects.png)

## Results for the paper

With an assumed ₹3.30/kWh export credit and an 8% reduction in potential student visits per rupee above ₹6, each dispatch rule achieved its highest median campus NPV with 15 fixed sockets (₹1.40 lakh), ₹6/kWh for employees, ₹12/kWh for students and weekend/holiday access. These are the best tested values on a discrete grid. Employee participation is fixed, so ₹6 has a built-in advantage over lower employee prices.

| Dispatch | Median 15-year NPV | Discounted payback | Positive NPV paths | Employee energy served |
|---|---:|---:|---:|---:|
| Solar only | ₹74,139 | 9.15 years | 98.3% | 40.0% |
| Solar only with alert | ₹74,027 | 9.16 | 98.3% | 40.1% |
| Deadline grid backup with alert | ₹4,122 | 14.52 | 53.3% | 92.7% |
| Deadline grid backup | ₹4,101 | 14.53 | 53.3% | 92.8% |
| Immediate employee charging | −₹4,246 | >15 | 47.7% | 100.0% |

The best weekday-only median was −₹80,486 in this scenario. The solar-only winner's 10th–90th percentile range was ₹26,485 to ₹1,27,435. Grid backup with alerts ranged from −₹43,427 to ₹57,304. A ₹21 median difference between backup rules provides little basis for preferring the alert. The alert and expansion algorithms are aviation-inspired heuristics. These results do not demonstrate superiority over simpler rules.

## Which risk matters?

At ₹3.30 export credit the highest median NPV shifts with student demand loss per rupee. Each winner uses solar only, weekend access and ₹6 employee pricing.

| Assumed loss | Student ₹/kWh | Fixed sockets | Median NPV | Median discounted years |
|---|---:|---:|---:|---:|
| 4% | 14 | 25 | ₹1,92,171 | 7.48 |
| 8% | 12 | 15 | ₹74,139 | 9.15 |
| 12% | 10 | 15 | ₹31,077 | 11.58 |

The same winning configurations hold at ₹3.10 and ₹3.60. ₹14 is the upper price boundary. The optimum beyond it is unknown.

* To maximize the lowest scenario median, choose ₹10 and 15 fixed sockets. The lowest median is ₹18,235, with 75.7% of paths positive in that scenario.
* To minimize the largest gap from each scenario's best median, choose ₹12 and staged expansion with drift correction. Its largest gap is ₹44,215. Its lowest median is −₹13,963. A small gap from the winner does not guarantee profitability.

## Reproduction and interpretation

Run `python sweep.py` here with Python 3, NumPy, pandas and Matplotlib. The script generates a local annual.npy cache, [all scenarios](results/sweep_all.csv), [rankings](results/sweep_summary.json) and the figure. Positive is a fraction. NPV and percentiles are in rupees. Served is the median across paths of delivered employee kWh divided by requested employee kWh over 15 years. It does not measure completed sessions.

1. Simulate 350 annual profiles at 15-minute resolution using wind_algorithms.py, weather seed 42 and daily attendance seeds [7, day]. Matching weekdays across schedules isolates the weekend effect. The detailed mode preserves unrounded energy and measures unmet requests under every policy. Earlier runs used a continuous random stream and rounded annual totals, so exact payback estimates differ.
2. Cross immediate, paced backup, alert backup, solar only and solar with alert with five fixed sizes (15, 25, 35, 50, 65) and three irreversible staged plans. These maximize forecast annual margin less a five-year capital recovery charge at 9%. Naive uses prior visits, drift updates expected growth with gain 0.5, and both start with 10 predicted visits. Oracle sees current-year demand and is excluded from decision rankings. It remains a greedy benchmark without full future knowledge.
3. Cross employee prices ₹4/5/6, student prices ₹6/8/10/12/14 and two operating calendars. Apply demand multipliers max(0, 1 − slope × (student price − 6)) using three slopes and three export credits. Reuse 300 logistic adoption trajectories (seed 2026) throughout. Interpolate energy linearly at 0, 10, 20, 40, 60, 80 and 100 expected student visits/day, capping above 100. The 3.24 million evaluations share one weather year and are correlated.
4. Discount investment at each year's start and operating cash at year-end at 9%. Deduct forgone export revenue, ₹8.50/kWh grid purchases and annual upkeep. Payback interpolates the final recovery of discounted cumulative cash, counting unrecovered paths as beyond year 15. Regret compares rounded scenario medians against the best feasible median including a zero baseline.

## Evidence needed before submission

Measure campus load and PV across multiple years, verify export settlement and equipment costs, and record weekend attendance separately. The simulation assumes identical daily student demand on open days, 40% campus load on nonworking days, instant socket reassignment and no incremental weekend staffing or replacement cost. Even ₹4,122 of NPV corresponds to only about ₹511/year of extra recurring cost over 15 years at 9%. Test charging losses, swap delays and demand charges.

For employee savings, compare the household bill with all EV energy at home against the bill with only residual home charging plus workplace fees. Use verified billing slabs and anonymized household baselines. Survey willingness to pay and willingness to accept partial sessions. Validate the selected design on held-out days and compare at matched service levels before claiming a dual benefit.
