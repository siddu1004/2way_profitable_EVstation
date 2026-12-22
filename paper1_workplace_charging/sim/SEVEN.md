# Seven-year discounted recovery with ten starting student visits a day

Run python seven.py in sim/ with the [existing assumptions](OUTLOOK.md). See [the results](results/seven.json). Each case retains 15 sockets, ₹140,000 gross investment, 100% pooled employee energy, solar discount, dynamic student pricing, 9% discount rate and 300 paired paths. Student visits start at 10 per day before price response and grow with the same 21.81% proxy and shocks. They are not flat for seven years.

| Change from baseline | Median year | Paths recovered by year 7 |
|---|---:|---:|
| None | 12 | 0 |
| ₹19,800 annual net support for seven years | 7 | 292 |
| 2.5 kWh potential per visit, six-hour window | 7 | 292 |
| 2.1 kWh potential plus ₹4,800 annual net support | 7 | 280 |
| Reduce upfront outlay by ₹90,000 | 7 | 161 |

For each path take the largest cumulative discounted deficit from year 7 through 15, floored at zero. Its median is ₹89,472. Dividing by the 7-year annuity factor gives ₹17,777 per year at the median and ₹19,247 at the 90th percentile. Test ₹1,650/month net from a potential sponsor, modeled as ₹19,800 paid at each year-end for seven years. This offsets the campus outlay. It is external funding and no sponsor has committed.

Numeric rows in the JSON use a uniform 09:30–15:30 demand window. At 0.5 kW, 2.5 kWh needs five hours per vehicle. Requests are potential energy at ₹6 before price response. The 1.05 kWh six-hour control still takes 12 years. Larger energy requests are equivalent to higher volume, with unchanged assumed elasticity. No evidence yet shows riders need these amounts. Verify actual plug duration, kWh and weekend turnout before counting the benefit. With half weekend demand each of the three non-capital interventions takes nine years. Under high price sensitivity the sponsor case takes 12 years and both higher-energy cases exceed 15.

## Can scheduling alone reach seven years?

Run python ceiling.py. For the existing 15-socket design with full employee energy, 10 initial potential visits/day, 1.05 kWh each and the reference growth paths, the existing controller supports about ₹50,528 upfront at the median, or ₹43,129 at the 90% recovery target. Both assume unchanged maintenance. These thresholds require existing suitable infrastructure or a much lower installed quote. They are not vendor estimates.

We also tested a deliberately optimistic bound. Give employees their maximum physically available pooled solar energy each day. Independently give students unlimited sockets and unlimited solar at ₹3.30/kWh on any day with even one surplus interval, otherwise use ₹8.50 grid power. This even allows double counting available solar in favor of the project. Optimize student price continuously under the same linear demand loss and keep employee prices fixed by source. Discount seven annual margins at 9%.

Even this upper bound yielded ₹108,691 median and ₹138,810 maximum across 300 paths, below the ₹140,000 investment. The result is conditional on the model and sampled paths. A longer parking window alone cannot justify raising energy requests. Measure demand and the actual incremental cost of using existing electrical infrastructure before proposing new construction.

