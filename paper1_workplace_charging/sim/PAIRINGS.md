# Live planning model comparison

Two live agent models ran in this session. GPT-6.2-Sol (sol) and GPT-5.6-Luna (luna) each proposed five growth scenarios. The simulator scored these proposals. Each advisor model received both sets of five median NPVs and chose a configuration for each set in one response. The assistant passed JSON between stages. There is no persistent hosted model connection. The scripts replay the captured decisions without model credentials. See live_cases.json for forecast triples and pairing.py for the four decisions.

| Forecast | Advisor | Sockets | Employee discount on solar | Student policy | Median discounted year | Median NPV ₹ |
|---|---|---:|---:|---|---:|---:|
| sol | luna | 15 | 0.50 | fast_math | 12 | 68,903 |
| sol | sol | 10 | 0 | fast_math | 13 | 29,547 |
| luna | luna | 15 | 0.50 | tier | 13 | 40,223 |
| luna | sol | 9 | 0 | tier | >15 | −14,447 |

All decisions were evaluated on identical paths from OUTLOOK.md, with 10 initial potential visits daily, 21.81% annual growth proxy and 93% aggregate employee energy. This compares decisions from one live run, without evidence of forecasting accuracy or a statistically superior model. Best pairing kept the baseline. Among 30 configurations, the fastest median recovery at unchanged demand was year 11 with 15 sockets, fast_math and flat ₹6 employees. Removing the employee discount changes the offer.

## Timing

Single observed planning windows, seconds rounded up, including orchestration, prompt entry and observation delay, were at most about 18 and 25 seconds for sol and luna forecasting, 23 and 28 for sol and luna advisory respectively. The calls overlapped. Advice was batched over two cases. These windows are not inference benchmarks or measured sequential pair latencies. Pricing remains local with the previously measured fast_math median 1.883 µs and p95 2.143 µs from latency.json. No model call, network, metering or billing in the quote time.

## Seven-year sensitivity

Run python pairing.py then python targets.py with the OUTLOOK.md dependencies. See results/pairs.json and results/targets.json. The first script screens starts 11–40 using shared interpolation knots. The second adds the starting demand as a knot and repeats selected points with identical random seeds. Count potential daily visits at the ₹6 reference price before demand response, not completed sales.

With both tariffs dynamic and 15 sockets, 148/300 paths recovered by year 7 at 20 initial visits, 222 at 21, 274 at 22 and 297 at 24. At 22 visits, half weekend demand pushed median recovery to year 9. High price sensitivity pushed recovery beyond 15 years. These are conditional scenarios. Confirm demand with a pilot. No marketing costs, LLM operating charges, equipment replacement or extra staffing are included.
