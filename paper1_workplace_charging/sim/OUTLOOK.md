# Price now, plan ahead

1. The existing quote.py and prices.npz fast_math table price each 15-minute interval locally. Neither language model has write access to the price table.
2. A scenario model proposes growth, weekend attendance and price response. outlook.py validates bounded JSON and computes 300 paired 15-year paths for each scenario. The LLM supplies assumptions, never executable simulation code.
3. An advisory model reads the numerical summary and returns a recommendation, a risk and the next measurement. Humans review advice. No tariff or equipment change is automatic.

## Run from sim/

Use the DYNAMIC.md dependencies and existing results/prices.npz. Run python outlook.py for the saved scenario definitions, python -m unittest test_outlook for checks. Use --start 15 or --ceiling 100 to test alternative initial daily demand or growth limits. The offline command writes results/outlook.json. It uses preset cases with no external inference.

For optional live mode set FORECAST_URL and ADVISOR_URL to trusted full chat-completions endpoints, FORECAST_MODEL and ADVISOR_MODEL to served model IDs, and optionally FORECAST_KEY and ADVISOR_KEY via environment variables. Use python outlook.py --live. Only aggregate assumptions and simulated results are sent. This writes results/live_outlook.json. Invalid forecasts stop the planning run. If advice fails the simulation remains saved. The integrations were tested using mocked responses only. No credentials or external inference are needed for offline mode.

## What drives the result?

[India FY26 electric two-wheeler retail growth](https://www.business-standard.com/industry/auto/ev-retail-sales-in-india-rises-24-6-to-2-45-million-units-in-fy26-fada-126040700784_1.html) of 21.81% is a proxy scenario. Campus bookings have no measured growth series here. Each year potential visits become min(80, prior visits × max(0, 1 + growth + shock)), starting at 10. Independent Gaussian shocks have standard deviation 0.06. Each path resamples 12 synthetic weather years with replacement. Annual margins are interpolated on a demand grid. The campus has 15 sockets, ₹140,000 initial cost, 93% aggregate employee fulfilment, dynamic employee and student pricing, and 9% discounting. See DYNAMIC.md for constraints. Recovery means the first year-end with nonnegative cumulative discounted cash through year 15. This replaces the previous logistic adoption assumption and fractional-year reporting.

| Scenario | Median recovery year | Median NPV (₹) |
|---|---:|---:|
| 8% growth | >15 | −67,758 |
| 21.81% growth | 12 | 68,903 |
| 35% growth | 9 | 142,040 |
| Reference growth, half weekend demand | >15 | −437 |
| Reference growth, 12% demand loss per extra rupee | >15 | −74,195 |

## Advisory review of the offline run

Prioritize a booking pilot before committing to expansion. At reference growth, changing starting potential visits per day from 5 to 10, 15 and 20 gives median recovery beyond 15 years, in year 12, 9 and 8 respectively. Record posted prices, potential requests, accepted kWh and unmet demand separately for working days and holidays. Demand at the reference price is different from completed bookings. Fit growth and price response to these records and backtest against a held-out period. Simulated path frequencies do not establish real investment probabilities.
