# When does workplace solar charging benefit both employees and the campus?

**A simulation study of electric two-wheelers in Coimbatore, Tamil Nadu**

[Original IEEE draft](https://chatgpt.com/share/6b27cb0c-9328-83ee-9044-d27caf9e4612) · [Manuscript map: keep / revise / add](MANUSCRIPT_MAP.md) · [Reproduce the comparisons](sim/integrated.py) · [Numerical results](sim/results/integrated.json)

## Original question

Hold the commute constant. A rider travels 30 km/day at 35 Wh/km with 90% charging efficiency. That requires 1.167 kWh at the meter, or 29.17 kWh for 25 employees. Can an existing 200 kWp rooftop plant support cheaper commuting while the campus recovers the cost of charging equipment?

On the draft's clear day, the campus exported 118 kWh without charging. Scheduling reduced export to 88.83 kWh and left imports unchanged. The draft's 11.85 years is simple payback assuming this repeats 250 times annually. At ₹200,000 capital cost and ₹16,877.50 annual net operating cash, 15-year NPV at 9% is approximately −₹63,956. The ₹3.69 operating floor rises to ₹7.09/kWh when capital recovery is included. Retain this example as an illustration in the introduction.

## Extend the original tariff condition

For each billing cycle let H be household consumption excluding the bike, Q the bike's meter energy, W the energy moved to work and B the applicable household bill. Assuming equal charging efficiency, the employee saves

$$S=B(H+Q)-B(H+Q-W)-\sum_t p_{e,t}W_t.$$

This includes residual home charging. Use an appropriate alternative cost for riders with home solar or no home charging. The [free-power research track](../paper2_free_power/README.md) can supply billing scenarios once tariff rules are verified.

Let C be discounted charging equipment, maintenance, grid purchases and forgone export revenue, R the discounted student revenue and D the discounted employee kWh. For a fixed schedule and fixed uptake, the original two-sided test becomes

$$\frac{C-R}{D}<\bar p_e<\frac{\text{discounted avoided household bills}}{D}.$$

The left side is the campus cost per employee kWh after crediting student revenue. The right side varies by household. Changing the employee price could change participation. Recompute the schedule when that happens.

## Annual comparison

The extension uses the same synthetic weather and adoption paths across alternatives. Employee charging receives priority. Dynamic employee prices blend ₹5.50 solar with ₹6 grid. Student prices maximize modeled interval margin over ₹6–14 using residual capacity and may include grid sales. The forecast starts with potential daily student visits at ₹6, before price response. All money figures below are medians over 300 synthetic paths.

| Campus design | Employee energy served | Initial student visits/day | 15-year NPV | Discounted recovery | Recovered by year 7 |
|---|---:|---:|---:|---:|---:|
| 25 sockets, ₹6 employees only | 100% | 0 | −₹245,417 | >15 | 0 |
| 15 sockets, ₹6 employees only | 100% | 0 | −₹182,180 | >15 | 0 |
| 15 sockets, dynamic employees only | 100% | 0 | −₹193,830 | >15 | 0 |
| Shared, dynamic | 93% | 10 | ₹68,903 | 12 | 0 |
| Shared, dynamic | 93% | 22 | ₹204,109 | 7 | 274 |
| Shared, dynamic | 100% | 22 | ₹186,628 | 7 | 212 |
| Shared, dynamic | 100% | 25 | ₹207,387 | 7 | 296 |

In the 22-visit full-service case the modeled campus floor is ₹2.27/kWh after student revenue, compared with ₹9.43 without students. Employees pay an energy-weighted ₹5.78/kWh. At an assumed ₹8/kWh avoided home cost the annual saving averages about ₹584 per rider. At ₹5 the same rider loses about ₹206. The 25-visit case changes campus returns while preserving the employee result. A uniform claim of employee savings would be unsupported.

Only about 44% of employee electricity comes directly from surplus solar in this full-service schedule. Student sales and weekend access fund the investment. The marginal emissions effect requires a separate grid counterfactual.

## Which development changed the result?

1. The [aviation-inspired study](sim/RESULTS.md) and [factorial sweep](sim/SWEEP.md) show how solar-only service can sacrifice fulfilment. Preserve the solar-aware scheduling principle of the original SAWEC design. The annual implementation uses a pooled deadline rule rather than a full vehicle-level optimizer.
2. The [price benchmark](sim/DYNAMIC.md) compares mathematical, negative-order, RL and ML approaches. Replaying four policies at 22 initial visits and 100% employee energy gives the following comparison. The employee tariff stays identical. The negative-order rule uses normalized reciprocal powers as a scarcity signal.

| Student policy | Median NPV | Paths recovered by year 7 |
|---|---:|---:|
| Fixed ₹13 | ₹166,149 | 129/300 |
| Negative-order pricing | ₹170,517 | 155/300 |
| Contextual bandit | ₹180,863 | 207/300 |
| Mathematical lookup | ₹186,628 | 212/300 |

3. The [forecast simulator](sim/OUTLOOK.md) tests growth. The [LLM comparison](sim/PAIRINGS.md) advises on planning. Its best pairing reproduced the baseline. The local mathematical lookup handles live quotes every 15 minutes. The earlier 1.88 µs median measures Python lookup only.
4. In the full-service 22-visit case, halving weekend demand pushes recovery to year 10. Closing on weekends makes NPV −₹35,154. Increasing demand loss from 8% to 12% per extra rupee makes NPV −₹32,892. No seven-year guarantee follows from the trial counts.

## Reproduction and evidence needed

From paper1_workplace_charging/sim run python -m unittest test_outlook and python integrated.py with the [benchmark dependencies](sim/DYNAMIC.md) and included prices.npz. The script checks earlier results and the separation of employee and campus cash flows. See [scenario assumptions](sim/OUTLOOK.md). The annual model uses 1.17 kWh per attending employee, 90% attendance, 250 workdays, ₹3.30 export, ₹8.50 grid, 9% discounting, 21.81% growth as a proxy, 80 potential visits/day ceiling and ₹140,000 investment for 15 sockets. Household prices are sensitivities. The equivalent campus floor comes from subtracting NPV per discounted employee kWh from the discounted employee tariff for each path.

The sum of employee energy is the service metric. Instant rotation and flexible student demand make this optimistic. Before submission, verify each departure against logged charging sessions, meter campus PV and load, check procurement and replacement costs, document export settlement, test actual household bills and measure weekend demand at posted prices. Keep all synthetic findings labelled. The [original checklist](REMAINING_20.md) records earlier draft issues.
