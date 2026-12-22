# Solar-responsive pricing experiment

Run with Python 3.12, numpy 2.3.5, scikit-learn 1.8 and pandas. Use the existing wind_algorithms.py in this folder.

    OPENBLAS_NUM_THREADS=1 python dynamic.py
    python report.py
    python quote.py > results/latency.json

The benchmark compares 18 student policies and two employee plans. Seeds 11–13 train ML and bandit policies, 100–129 screen fixed socket counts and prices, and 200–249 evaluate held-out synthetic years and adoption curves. For each seed, repeat its 365-day profile across 15 years with varying uptake. All policies see the same inputs per trial. The ranking file reports median simple and discounted payback in years (99 is censored beyond year 15), median NPV in rupees, positive NPV frequency and median energy-weighted prices. Quantiles crossing the censoring boundary should be read as censored. The 15-socket case includes six one-factor sensitivity tests. Re-run to generate raw trials.

## Dispatch and billing

Every 15 minutes employees get first access to surplus after campus consumption. They are present 09–17 on 250 workdays with 90% attendance. The controller buys grid energy when further delay would miss the chosen aggregate target. It reserves full sockets for partial intervals. This idealized pool permits immediate rotation, divisible charging and identical 1.17 kWh needs. A 93% aggregate target does not guarantee individual departures. Employee tariff is ₹6 flat or ₹5.50 for solar and ₹6 for grid, blended by employee energy mix each interval. No employee demand response was assumed.

Students can purchase remaining capacity on all 365 days. At each interval estimate pre-price kWh from active flexible requests. In the simulation this potential demand is known. Delivered kWh is limited by capacity and potential demand times max(0, 1 − slope × (price − 6)). Unserved bids expire. Student grid sales are allowed only above the assumed ₹8.50 grid cost. This differs from the older solar-only student simulations. Constant export value ₹3.30, slope 8% per rupee, discount rate 9%, equal average student demand on weekends and weekdays, no extra staffing, payment or demand charges. All are assumptions. Validate permission to charge, billing rules, metering, demand response and simultaneous socket occupancy before use. No campus measurements or home-bill savings are claimed.

## Models

The analytic reference evaluates all nine integer prices ₹6–14 each interval. For accepted energy e and residual solar s it maximizes (p − 8.5)e + (8.5 − 3.3)min(e,s). Under the assumed response, no inter-interval student backlog and fixed employee dispatch, maximizing each interval maximizes total cash flow. This is a model-informed benchmark, not an empirical optimum. fast_math stores this decision on a grid. ExtraTrees and a two-hidden-layer neural network regress all nine rewards. The contextual bandit learns chosen-action rewards with 25% exploration offline. LLM_table is a static 16-entry heuristic written by the assistant. No live LLM was run. All deployed tables exclude training and communications latency. latency.json lists median, p95 and p99 microseconds for 20,000 local Python calls per policy, including validation and lookup.

For orders, set x = 1 + surplus fraction, F = 1 and use four channels c_m x^(-m) with c_m proportional to (1/2)^(m−1), normalized to unit squared norm. Summed squared amplitudes give a bounded scarcity score. Mapping this score to price is an experimental design choice. Compare against a reciprocal baseline. This uses scaling orders and normalized intensity only. No physical negative dimensions are assumed.

Use quote.py with a loaded table, free capacity, residual solar and pre-price requested energy in kWh for the coming interval plus the employee solar fraction. Post prices before each interval and obtain acceptance. No live charger is connected.

## Results from 50 held-out cases

At 15 sockets (₹140,000), 93% employee energy served, dynamic employee pricing, central student response and all days open, median discounted payback was 8.66 years for exact optimization, 8.67 for fast_math, trees and neural net, 8.71 for the bandit, 8.85 for reciprocal, 8.92 for orders, 9.05 for the LLM-written table, 9.09 for the best fixed student price (₹13) and 9.43 for the two-tier rule. Close rankings are descriptive. Uncertainty in demand matters more than hundredths of a year.

With fast_math the median simple recovery was 6.53 years, discounted 8.67 (10th–90th percentiles 6.65–11.89), median 15-year NPV ₹118,393. For 100% pooled employee energy the discounted median was 9.10 years. Halving weekend demand raised it to 12.27. When student demand fell 12% per additional rupee the central lookup failed to recover within 15 years on all 50 paths. Re-estimate demand before deployment. Keeping employees at a flat ₹6 while optimizing student prices exactly gave 6.30 years simple and 8.31 discounted. These are simulations, with no guarantee that charging at work saves money compared to home.
